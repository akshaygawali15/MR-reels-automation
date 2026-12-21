#!/usr/bin/env python3
"""Cut a prop out of its background -> transparent PNG (free, local, CUDA-accelerated).

Modes:
  auto      (default) uses local BiRefNet-V2-DIS5K (from not-lain/background-removal) on CUDA GPU,
            falling back to `rembg` CLI, then `color` distance cutout.
  birefnet  BiRefNet-V2-DIS5K via HuggingFace transformers on CUDA (fast, hair/needle-sharp edges).
            Caches weights in `MM_BIREFNET_CACHE` or `H:\\mm_models\\hf_cache` when H:\\ exists.
  rembg     uses installed `rembg` CLI ($REMBG or PATH).
  color     cuts by colour distance from the 4 corners (for pale trays, printed maps, flat paper).

Single file:
  python cutout.py IN.jpg OUT.png [--mode auto|birefnet|rembg|color] [--check]

Batch folder (loads GPU model ONCE -> ~0.35s per prop after warm-up):
  python cutout.py IN_DIR OUT_DIR --all [--check] [--prefix P]
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BIREFNET_REPO = "ZhengPeng7/BiRefNet-V2-DIS5K"
_MODEL_BUNDLE = None


def default_birefnet_cache() -> str | None:
    env = os.environ.get("MM_BIREFNET_CACHE", "").strip()
    if env:
        return env
    if os.path.exists("H:\\"):
        p = Path(r"H:\mm_models\hf_cache")
        p.mkdir(parents=True, exist_ok=True)
        return str(p)
    return None


def birefnet_available() -> bool:
    try:
        import timm  # noqa: F401
        import torch  # noqa: F401
        import torchvision  # noqa: F401
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


def _load_birefnet():
    global _MODEL_BUNDLE
    if _MODEL_BUNDLE is not None:
        return _MODEL_BUNDLE

    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    import torch
    from torchvision import transforms
    from transformers import AutoModelForImageSegmentation

    torch.set_float32_matmul_precision("high")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    cache_dir = default_birefnet_cache()

    kw = {"trust_remote_code": True}
    if cache_dir:
        kw["cache_dir"] = cache_dir

    try:
        model = AutoModelForImageSegmentation.from_pretrained(BIREFNET_REPO, local_files_only=True, **kw)
    except Exception:
        model = AutoModelForImageSegmentation.from_pretrained(BIREFNET_REPO, **kw)

    model = model.to(device).eval()
    target_hw = tuple(model.config.size[::-1])
    tfm = transforms.Compose([
        transforms.Resize(target_hw),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    _MODEL_BUNDLE = (model, tfm, device)
    return _MODEL_BUNDLE


def birefnet_cut(src: str, dst: str):
    import torch
    from torchvision import transforms

    model, tfm, device = _load_birefnet()
    im = Image.open(src).convert("RGB")
    orig_size = im.size
    inp = tfm(im).unsqueeze(0).to(device)

    with torch.no_grad():
        if device == "cuda":
            with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                preds = model(inp)[-1].sigmoid().float().cpu()
        else:
            preds = model(inp)[-1].sigmoid().cpu()

    if device == "cuda":
        torch.cuda.synchronize()

    mask = transforms.ToPILImage()(preds[0].squeeze()).resize(orig_size, Image.Resampling.BILINEAR)
    out = im.convert("RGBA")
    out.putalpha(mask)
    bbox = mask.point(lambda x: 255 if x > 8 else 0).getbbox()
    out.crop(bbox).save(dst) if bbox else out.save(dst)


def rembg_cut(src: str, dst: str):
    exe = os.environ.get("REMBG") or shutil.which("rembg")
    if not exe:
        sys.exit("rembg not found: install it (pip install 'rembg[cli]') or use --mode birefnet/color")
    subprocess.run([exe, "i", src, dst], check=True)


def color_cut(src: str, dst: str, tol: float, feather: float):
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(float)
    h, w, _ = a.shape
    k = max(4, min(h, w) // 40)
    corners = np.concatenate([
        a[:k, :k].reshape(-1, 3), a[:k, -k:].reshape(-1, 3),
        a[-k:, :k].reshape(-1, 3), a[-k:, -k:].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))
    obj = dist > tol
    m = Image.fromarray(np.where(obj, 0, 255).astype(np.uint8))
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    seed = Image.new("L", (w + 2, h + 2), 255)
    seed.paste(m, (1, 1))
    ImageDraw.floodfill(seed, (0, 0), 128)
    outside = np.asarray(seed)[1:-1, 1:-1] == 128
    alpha = Image.fromarray(np.where(outside, 0, 255).astype(np.uint8))
    if feather:
        alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(feather))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    bbox = alpha.getbbox()
    out.crop(bbox).save(dst) if bbox else out.save(dst)


def resolve_mode(mode: str) -> str:
    if mode != "auto":
        return mode
    if birefnet_available():
        return "birefnet"
    if os.environ.get("REMBG") or shutil.which("rembg"):
        return "rembg"
    return "color"


def make_check_sheet(dst: str):
    im = Image.open(dst).convert("RGBA")
    w, h = im.size
    sheet = Image.new("RGBA", (w * 2 + 30, h + 20), (255, 255, 255, 255))
    for i, col in enumerate([(25, 18, 12, 255), (228, 190, 66, 255)]):
        tile = Image.new("RGBA", (w, h), col)
        tile.alpha_composite(im)
        sheet.paste(tile, (10 + i * (w + 10), 10))
    p = os.path.splitext(dst)[0] + "_check.png"
    sheet.convert("RGB").save(p)
    print("check sheet:", p)


def cut_one(src: str, dst: str, mode: str, tol: float, feather: float, check: bool):
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    eff = resolve_mode(mode)
    t0 = time.perf_counter()
    if eff == "birefnet":
        birefnet_cut(src, dst)
    elif eff == "rembg":
        rembg_cut(src, dst)
    else:
        color_cut(src, dst, tol, feather)
    dt = time.perf_counter() - t0
    print(f"wrote {dst} [{eff}] ({dt:.2f}s)")
    if check:
        make_check_sheet(dst)


def cut_batch(in_dir: str, out_dir: str, mode: str, tol: float, feather: float, check: bool, prefix: str = ""):
    src_root = Path(in_dir).resolve()
    dst_root = Path(out_dir).resolve()
    dst_root.mkdir(parents=True, exist_ok=True)
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    files = sorted([
        p for p in src_root.iterdir()
        if p.is_file()
        and p.suffix.lower() in exts
        and not p.stem.endswith("_check")
        and (not prefix or p.name.startswith(prefix))
    ])
    if not files:
        print(f"No matching images found in {src_root}")
        return
    t0 = time.perf_counter()
    for p in files:
        out_path = dst_root / (p.stem + ".png")
        cut_one(str(p), str(out_path), mode, tol, feather, check)
    print(f"Batch finished: {len(files)} file(s) in {time.perf_counter() - t0:.2f}s")


def main():
    ap = argparse.ArgumentParser(description="Background removal cutout tool (BiRefNet-V2-DIS5K / rembg / color)")
    ap.add_argument("src", help="Input image path (or input folder with --all)")
    ap.add_argument("dst", help="Output PNG path (or output folder with --all)")
    ap.add_argument("--mode", choices=["auto", "birefnet", "rembg", "color"], default="auto")
    ap.add_argument("--all", action="store_true", help="Batch-process all images in SRC folder -> PNGs in DST folder")
    ap.add_argument("--prefix", default="", help="Optional filename prefix filter in --all mode (e.g. P)")
    ap.add_argument("--tol", type=float, default=38)
    ap.add_argument("--feather", type=float, default=1.5)
    ap.add_argument("--check", action="store_true", help="Write *_check.png preview on dark + yellow")
    a = ap.parse_args()

    if a.all or Path(a.src).is_dir():
        cut_batch(a.src, a.dst, a.mode, a.tol, a.feather, a.check, a.prefix)
    else:
        cut_one(a.src, a.dst, a.mode, a.tol, a.feather, a.check)


if __name__ == "__main__":
    main()
