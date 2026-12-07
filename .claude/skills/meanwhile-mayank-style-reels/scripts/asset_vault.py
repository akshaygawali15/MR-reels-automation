#!/usr/bin/env python3
"""Persistent external Asset Vault & Pixabay-first asset helper for MM-Reels.

Stores reusable transparent PNG cut-outs, 1080x1920 backdrop plates, and SFX in a
user-selected storage folder (for example H:\\mm_assets_vault) along with structured
metadata describing what each asset shows and all topics/scenes where it can be reused.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CATEGORIES = {
    "png": "png",
    "prop": "png",
    "props": "png",
    "backdrop": "backdrops",
    "plate": "backdrops",
    "plates": "backdrops",
    "backdrops": "backdrops",
    "sfx": "sfx",
    "sound": "sfx",
    "audio": "sfx",
}


def load_catalog(vault: Path) -> dict:
    cat_file = vault / "asset_catalog.json"
    if cat_file.exists():
        return json.loads(cat_file.read_text(encoding="utf-8"))
    return {
        "schema_version": 1,
        "vault_root": str(vault),
        "updated_at": "",
        "assets": [],
    }


def _file_dimensions_or_duration(path: Path, cat_dir: str) -> str:
    if cat_dir in ("png", "backdrops"):
        try:
            with Image.open(path) as im:
                return f"{im.width}x{im.height} ({im.mode})"
        except Exception:
            return "image"
    if cat_dir == "sfx":
        try:
            out = subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                text=True,
            ).strip()
            return f"{float(out):.2f} s"
        except Exception:
            return "audio"
    return ""


def save_catalog(vault: Path, data: dict):
    data["vault_root"] = str(vault)
    data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    (vault / "asset_catalog.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    render_markdown_catalog(vault, data)


def render_markdown_catalog(vault: Path, data: dict):
    assets = data.get("assets", [])
    lines = [
        "# Persistent MM-Reels Asset Vault Catalog",
        "",
        f"- **Vault Root:** `{vault}`",
        f"- **Last Updated:** `{data.get('updated_at', '')}`",
        f"- **Total Indexed Assets:** `{len(assets)}`",
        "- **Rule:** Always search this vault before downloading from Pixabay or generating new AI art. Register every newly kept PNG, backdrop, or SFX immediately after use.",
        "",
    ]
    for label, cat_key in [
        ("Transparent PNGs & Cut-out Props (`png/`)", "png"),
        ("Backdrop Plates & Reference Screens (`backdrops/`)", "backdrops"),
        ("Sound Effects (`sfx/`)", "sfx"),
    ]:
        items = [a for a in assets if a.get("category") == cat_key]
        lines.append(f"## {label}")
        lines.append("")
        if not items:
            lines.append("_No assets registered yet._")
            lines.append("")
            continue
        lines.append("| ID / File | Size / Len | Source | What it shows | Reusable for (topics & scenes) | Tags |")
        lines.append("|---|---|---|---|---|---|")
        for a in sorted(items, key=lambda x: x["filename"].lower()):
            tags = ", ".join(a.get("tags", []))
            what = a.get("what_it_is", "").replace("|", "/")
            uses = a.get("reusable_for", "").replace("|", "/")
            lines.append(
                f"| `{a['filename']}` | {a.get('spec', '')} | {a.get('source', '')} | {what} | {uses} | {tags} |"
            )
        lines.append("")

    (vault / "ASSET_VAULT_CATALOG.md").write_text("\n".join(lines), encoding="utf-8")


def init_vault(vault: Path):
    for sub in ("png", "backdrops", "sfx"):
        (vault / sub).mkdir(parents=True, exist_ok=True)
    if not (vault / "asset_catalog.json").exists():
        save_catalog(vault, load_catalog(vault))


def cmd_init(args):
    vault = Path(args.vault).resolve()
    init_vault(vault)
    print(f"Initialized asset vault -> {vault}")


def cmd_register(args):
    vault = Path(args.vault).resolve()
    init_vault(vault)
    src = Path(args.src).resolve()
    if not src.exists():
        sys.exit(f"Source file not found: {src}")

    cat_dir = CATEGORIES.get(args.category.lower())
    if not cat_dir:
        sys.exit(f"Unsupported category '{args.category}'. Use png, backdrop, or sfx.")

    dest_name = args.name if args.name else src.name
    dest = vault / cat_dir / dest_name
    if src != dest:
        shutil.copy2(src, dest)

    data = load_catalog(vault)
    tags = [t.strip().lower() for t in (args.tags or "").split(",") if t.strip()]
    spec = _file_dimensions_or_duration(dest, cat_dir)
    entry = {
        "id": dest.stem,
        "filename": dest.name,
        "category": cat_dir,
        "rel_path": f"{cat_dir}/{dest.name}",
        "spec": spec,
        "source": args.source,
        "source_url": args.url or "",
        "what_it_is": args.what.strip(),
        "reusable_for": args.uses.strip(),
        "tags": tags,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    assets = [a for a in data["assets"] if not (a["category"] == cat_dir and a["filename"].lower() == dest.name.lower())]
    assets.append(entry)
    data["assets"] = assets
    save_catalog(vault, data)
    print(f"Registered [{cat_dir}] {dest.name} ({spec}) -> {vault / 'ASSET_VAULT_CATALOG.md'}")


def cmd_list(args):
    vault = Path(args.vault).resolve()
    data = load_catalog(vault)
    q = (args.query or "").strip().lower()
    cat_filter = CATEGORIES.get(args.category.lower(), "") if args.category else ""
    matches = []
    for a in data.get("assets", []):
        if cat_filter and a.get("category") != cat_filter:
            continue
        blob = " ".join([
            a.get("filename", ""),
            a.get("what_it_is", ""),
            a.get("reusable_for", ""),
            " ".join(a.get("tags", [])),
            a.get("source", ""),
        ]).lower()
        if not q or all(tok in blob for tok in q.split()):
            matches.append(a)
    print(f"Vault: {vault} | Matches: {len(matches)}")
    for a in matches:
        print(f"  [{a['category']:<9}] {a['filename']:<30} | {a.get('spec',''):<18} | {a['what_it_is']} -> {a['reusable_for']}")


def cmd_use(args):
    vault = Path(args.vault).resolve()
    data = load_catalog(vault)
    target = args.asset.lower()
    hits = [a for a in data.get("assets", []) if a["filename"].lower() == target or a["id"].lower() == target]
    if not hits:
        sys.exit(f"Asset '{args.asset}' not found in {vault}")
    a = hits[0]
    src = vault / a["rel_path"]
    out_dir = Path(args.dest_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    dst_name = args.rename if args.rename else a["filename"]
    shutil.copy2(src, out_dir / dst_name)
    print(f"Copied {src} -> {out_dir / dst_name}")


def cmd_pixabay(args):
    q = urllib.parse.quote_plus(args.query.strip())
    urls = {
        "pixabay_png_vectors": f"https://pixabay.com/vectors/search/{q}/?colors=transparent",
        "pixabay_illustrations": f"https://pixabay.com/illustrations/search/{q}/?colors=transparent",
        "pixabay_photos": f"https://pixabay.com/images/search/{q}/",
        "pixabay_sfx": f"https://pixabay.com/sound-effects/search/{q}/",
        "wikimedia_commons": f"https://commons.wikimedia.org/w/index.php?search={q}&title=Special:MediaSearch&type=image",
    }
    print(f"Free-stock & Pixabay search URLs for '{args.query}':")
    for k, u in urls.items():
        if args.kind == "png" and "sfx" in k:
            continue
        if args.kind == "sfx" and "sfx" not in k:
            continue
        print(f"  {k:<22}: {u}")

    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if api_key and args.kind in ("all", "png"):
        api_url = (
            f"https://pixabay.com/api/?key={urllib.parse.quote_plus(api_key)}&q={q}"
            f"&image_type=vector&colors=transparent&safesearch=true&per_page={args.limit}"
        )
        try:
            with urllib.request.urlopen(api_url, timeout=10) as r:
                res = json.loads(r.read().decode("utf-8"))
            hits = res.get("hits", [])
            print(f"\nPixabay Official API hits ({len(hits)}):")
            for h in hits:
                print(f"  id={h['id']} ({h['imageWidth']}x{h['imageHeight']}) tags=[{h['tags']}] -> {h['largeImageURL']}")
        except Exception as e:
            print(f"\nPixabay API query skipped/failed: {e}")


def cmd_previews(args):
    vault = Path(args.vault).resolve()
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for sub, out_name, bg in [
        ("png", "_preview_vault_png.jpg", (235, 198, 92)),
        ("backdrops", "_preview_vault_backdrops.jpg", (30, 30, 34)),
    ]:
        files = sorted([p for p in (vault / sub).iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")])
        if not files:
            continue
        cols = 4
        cell_w, cell_h, pad = 260, 260, 14
        rows = (len(files) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * (cell_h + 32) + pad), bg)
        draw = ImageDraw.Draw(canvas)
        for i, f in enumerate(files):
            r, c = divmod(i, cols)
            x0 = pad + c * (cell_w + pad)
            y0 = pad + r * (cell_h + 32)
            try:
                with Image.open(f) as im:
                    im = im.convert("RGBA")
                    im.thumbnail((cell_w, cell_h - 8), Image.Resampling.LANCZOS)
                    px = x0 + (cell_w - im.width) // 2
                    py = y0 + (cell_h - im.height) // 2
                    canvas.paste(im, (px, py), im if im.mode == "RGBA" else None)
            except Exception:
                pass
            txt_col = (20, 20, 20) if sub == "png" else (235, 235, 235)
            draw.text((x0 + 4, y0 + cell_h + 2), f.name[:26], fill=txt_col, font=font)
        out_path = vault / out_name
        canvas.save(out_path, quality=88)
        print(f"Wrote preview sheet: {out_path} ({len(files)} items)")


def main():
    ap = argparse.ArgumentParser(description="Persistent External Asset Vault & Pixabay Finder")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--vault", required=True)
    p_init.set_defaults(func=cmd_init)

    p_reg = sub.add_parser("register")
    p_reg.add_argument("--vault", required=True)
    p_reg.add_argument("--src", required=True)
    p_reg.add_argument("--category", required=True, choices=["png", "backdrop", "sfx"])
    p_reg.add_argument("--what", required=True, help="What this asset depicts")
    p_reg.add_argument("--uses", required=True, help="Where and on what topics it can be reused")
    p_reg.add_argument("--source", default="local")
    p_reg.add_argument("--url", default="")
    p_reg.add_argument("--tags", default="")
    p_reg.add_argument("--name", default="")
    p_reg.set_defaults(func=cmd_register)

    p_ls = sub.add_parser("list")
    p_ls.add_argument("--vault", required=True)
    p_ls.add_argument("--query", default="")
    p_ls.add_argument("--category", default="")
    p_ls.set_defaults(func=cmd_list)

    p_use = sub.add_parser("use")
    p_use.add_argument("--vault", required=True)
    p_use.add_argument("asset")
    p_use.add_argument("dest_dir")
    p_use.add_argument("--rename", default="")
    p_use.set_defaults(func=cmd_use)

    p_px = sub.add_parser("pixabay")
    p_px.add_argument("query")
    p_px.add_argument("--kind", default="all", choices=["all", "png", "sfx"])
    p_px.add_argument("--limit", type=int, default=8)
    p_px.set_defaults(func=cmd_pixabay)

    p_pr = sub.add_parser("previews")
    p_pr.add_argument("--vault", required=True)
    p_pr.set_defaults(func=cmd_previews)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
