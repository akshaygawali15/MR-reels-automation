#!/usr/bin/env python3
"""Persistent external Asset Vault & Free/Pixabay-first asset helper for MM-Reels.

Features:
- Stores reusable transparent PNGs, backdrops, and SFX in a user-chosen vault folder
  (for example H:\\mm_assets_vault) with rich metadata (`what_it_is`, `reusable_for`, `tags`)
  in both `asset_catalog.json` and `ASSET_VAULT_CATALOG.md`.
- Automatically strips temporary scene prefixes (P1_, P1b_, B5_) on registration and
  rebuilds `_preview_vault_*.jpg` visual contact sheets so previews are never stale.
- `sync-reel`: MD5-deduplicated backfill/sync from any reel folder into the vault.
- `fetch-free`: Zero-API-key Wikimedia Commons transparent SVG->PNG / bitmap / audio search
  and downloader, plus optional Pixabay Official REST API (`PIXABAY_API_KEY`) and direct
  Pixabay search URLs before falling back to AI image generation.
"""
import argparse
import hashlib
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

UA = "MR-Reels-Automation/1.0 (https://github.com/akshaygawali15/MR-reels-automation)"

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

REEL_PREFIX_RE = re.compile(r"^[PB]\d+[a-zA-Z]?_")
SKIP_STARTER_ASSETS = {"demo_coin.png", "grain.png"}


def canonical_vault_name(filename: str, keep_name: bool = False) -> str:
    if keep_name:
        return filename
    stem = Path(filename).stem
    ext = Path(filename).suffix.lower()
    cleaned = REEL_PREFIX_RE.sub("", stem)
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", cleaned).strip("_").lower()
    return f"{cleaned or stem.lower()}{ext}"


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_catalog(vault: Path) -> dict:
    cat_file = vault / "asset_catalog.json"
    if cat_file.exists():
        return json.loads(cat_file.read_text(encoding="utf-8"))
    return {
        "schema_version": 2,
        "vault_root": str(vault),
        "updated_at": "",
        "assets": [],
    }


def _file_spec(path: Path, cat_dir: str) -> str:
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
    data["schema_version"] = 2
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
        "- **Rule:** Always search this vault before downloading from Wikimedia/Pixabay or generating new AI art. Register every newly kept PNG, backdrop, or SFX immediately after use.",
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


def rebuild_previews(vault: Path):
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for sub, out_name, bg in [
        ("png", "_preview_vault_png.jpg", (235, 198, 92)),
        ("backdrops", "_preview_vault_backdrops.jpg", (30, 30, 34)),
    ]:
        files = sorted([
            p for p in (vault / sub).iterdir()
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        ])
        if not files:
            continue
        cols, cell_w, cell_h, pad = 4, 260, 260, 14
        rows = (len(files) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * (cell_h + 32) + pad), bg)
        draw = ImageDraw.Draw(canvas)
        for i, f in enumerate(files):
            r, c = divmod(i, cols)
            x0, y0 = pad + c * (cell_w + pad), pad + r * (cell_h + 32)
            try:
                with Image.open(f) as im:
                    im = im.convert("RGBA")
                    im.thumbnail((cell_w, cell_h - 8), Image.Resampling.LANCZOS)
                    px = x0 + (cell_w - im.width) // 2
                    py = y0 + (cell_h - im.height) // 2
                    canvas.paste(im, (px, py), im)
            except Exception:
                pass
            txt_col = (20, 20, 20) if sub == "png" else (235, 235, 235)
            draw.text((x0 + 4, y0 + cell_h + 2), f.name[:26], fill=txt_col, font=font)
        out_path = vault / out_name
        canvas.save(out_path, quality=88)
        print(f"Wrote preview sheet: {out_path} ({len(files)} items)")


def vault_md5_index(vault: Path) -> dict:
    idx = {}
    for sub in ("png", "backdrops", "sfx"):
        d = vault / sub
        if not d.exists():
            continue
        for p in d.iterdir():
            if p.is_file():
                idx[md5_file(p)] = (sub, p)
    return idx


def register_one(
    vault: Path,
    src: Path,
    cat_dir: str,
    what: str,
    uses: str,
    source: str = "local",
    url: str = "",
    tags: list | None = None,
    name: str = "",
    keep_name: bool = False,
    aliases: list | None = None,
):
    init_vault(vault)
    dest_name = name if name else canonical_vault_name(src.name, keep_name=keep_name)
    dest = vault / cat_dir / dest_name
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)

    data = load_catalog(vault)
    file_hash = md5_file(dest)
    spec = _file_spec(dest, cat_dir)
    all_aliases = sorted(set((aliases or []) + ([src.name] if src.name != dest.name else [])))
    existing = next(
        (a for a in data["assets"] if a["category"] == cat_dir and a["filename"].lower() == dest.name.lower()),
        None,
    )
    if existing and existing.get("aliases"):
        all_aliases = sorted(set(all_aliases + existing["aliases"]))

    entry = {
        "id": dest.stem,
        "filename": dest.name,
        "category": cat_dir,
        "rel_path": f"{cat_dir}/{dest.name}",
        "spec": spec,
        "md5": file_hash,
        "source": source,
        "source_url": url or "",
        "what_it_is": what.strip(),
        "reusable_for": uses.strip(),
        "tags": sorted(set(t.strip().lower() for t in (tags or []) if t.strip())),
        "aliases": all_aliases,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    assets = [
        a for a in data["assets"]
        if not (a["category"] == cat_dir and a["filename"].lower() == dest.name.lower())
    ]
    assets.append(entry)
    data["assets"] = assets
    save_catalog(vault, data)
    print(f"Registered [{cat_dir}] {dest.name} ({spec}) -> {vault / 'ASSET_VAULT_CATALOG.md'}")
    return entry


def cmd_init(args):
    vault = Path(args.vault).resolve()
    init_vault(vault)
    print(f"Initialized asset vault -> {vault}")


def cmd_register(args):
    vault = Path(args.vault).resolve()
    src = Path(args.src).resolve()
    if not src.exists():
        sys.exit(f"Source file not found: {src}")
    cat_dir = CATEGORIES.get(args.category.lower())
    if not cat_dir:
        sys.exit(f"Unsupported category '{args.category}'. Use png, backdrop, or sfx.")
    tags = [t.strip().lower() for t in (args.tags or "").split(",") if t.strip()]
    register_one(
        vault,
        src,
        cat_dir,
        args.what,
        args.uses,
        source=args.source,
        url=args.url,
        tags=tags,
        name=args.name,
        keep_name=args.keep_name,
    )
    if not args.no_preview and cat_dir in ("png", "backdrops"):
        rebuild_previews(vault)


def cmd_normalize_names(args):
    vault = Path(args.vault).resolve()
    data = load_catalog(vault)
    renamed = 0
    for a in data.get("assets", []):
        old_name = a["filename"]
        new_name = canonical_vault_name(old_name, keep_name=False)
        if old_name == new_name:
            continue
        cat_dir = a["category"]
        old_path = vault / cat_dir / old_name
        new_path = vault / cat_dir / new_name
        if new_path.exists() and old_path.exists() and md5_file(old_path) != md5_file(new_path):
            print(f"Skip rename conflict: {old_name} -> {new_name}")
            continue
        if old_path.exists():
            old_path.rename(new_path)
        aliases = sorted(set((a.get("aliases") or []) + [old_name]))
        a["aliases"] = aliases
        a["filename"] = new_name
        a["id"] = Path(new_name).stem
        a["rel_path"] = f"{cat_dir}/{new_name}"
        if new_path.exists():
            a["md5"] = md5_file(new_path)
        renamed += 1
        print(f"Normalized: {old_name} -> {new_name} (alias preserved)")
    if renamed:
        save_catalog(vault, data)
    rebuild_previews(vault)
    print(f"Normalized {renamed} vault entries and refreshed previews.")


def _parse_images_needed_descriptions(reel_dir: Path) -> dict:
    """Extract prompt descriptions from IMAGES_NEEDED.md when syncing an older reel."""
    hints = {}
    p = reel_dir / "IMAGES_NEEDED.md"
    if not p.exists():
        return hints
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|", line.strip())
        if m:
            stem = Path(m.group(1).strip()).stem
            desc = re.sub(r"\s+", " ", m.group(2).strip())
            if len(desc) > 20 and "Single " in desc:
                desc = desc.split(",")[0]
            hints[stem] = desc[:180]
    return hints


def _infer_uses_from_name(stem: str) -> tuple[str, str, list[str]]:
    clean = REEL_PREFIX_RE.sub("", stem).replace("_", " ").replace("-", " ").strip()
    words = [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", clean) if len(w) > 1]
    what = f"Reusable visual asset: {clean}"
    uses = f"Any explainer reel involving {', '.join(words[:5])}"
    return what, uses, words


def cmd_sync_reel(args):
    vault = Path(args.vault).resolve()
    reel = Path(args.reel_dir).resolve()
    init_vault(vault)
    existing_hashes = vault_md5_index(vault)
    md_hints = _parse_images_needed_descriptions(reel)
    added = 0

    candidates = []
    img_dir = reel / "assets" / "img"
    if img_dir.exists():
        for p in sorted(img_dir.iterdir()):
            if not p.is_file() or p.name in SKIP_STARTER_ASSETS or p.name.endswith("_check.png"):
                continue
            ext = p.suffix.lower()
            if ext == ".png":
                candidates.append(("png", p))
            elif ext in (".jpg", ".jpeg", ".webp"):
                candidates.append(("backdrops", p))

    aud_dir = reel / "assets" / "audio"
    if aud_dir.exists():
        for p in sorted(aud_dir.iterdir()):
            if not p.is_file() or p.name.startswith(("voiceover", "bgm")):
                continue
            if p.suffix.lower() in (".mp3", ".wav"):
                candidates.append(("sfx", p))

    for cat_dir, p in candidates:
        h = md5_file(p)
        if h in existing_hashes:
            continue
        inferred_what, inferred_uses, tags = _infer_uses_from_name(p.stem)
        what = md_hints.get(p.stem, inferred_what)
        src_type = "photo-or-ai" if cat_dir != "sfx" else "audio-sfx"
        entry = register_one(
            vault,
            p,
            cat_dir,
            what=what,
            uses=inferred_uses,
            source=f"reel-sync:{reel.name}" if not args.source else args.source,
            tags=tags + [reel.name.lower()],
            keep_name=False,
        )
        existing_hashes[entry["md5"]] = (cat_dir, vault / entry["rel_path"])
        added += 1

    if added or args.force_preview:
        rebuild_previews(vault)
    print(f"Synced reel '{reel.name}' -> added {added} new asset(s) into {vault}")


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
            " ".join(a.get("aliases", [])),
            a.get("what_it_is", ""),
            a.get("reusable_for", ""),
            " ".join(a.get("tags", [])),
            a.get("source", ""),
        ]).lower()
        if not q or all(tok in blob for tok in q.split()):
            matches.append(a)
    print(f"Vault: {vault} | Matches: {len(matches)}")
    for a in matches:
        print(f"  [{a['category']:<9}] {a['filename']:<32} | {a.get('spec',''):<18} | {a['what_it_is']} -> {a['reusable_for']}")


def cmd_use(args):
    vault = Path(args.vault).resolve()
    data = load_catalog(vault)
    target = args.asset.lower()
    hits = [
        a for a in data.get("assets", [])
        if a["filename"].lower() == target
        or a["id"].lower() == target
        or target in [al.lower() for al in a.get("aliases", [])]
    ]
    if not hits:
        sys.exit(f"Asset '{args.asset}' not found in {vault}")
    a = hits[0]
    src = vault / a["rel_path"]
    out_dir = Path(args.dest_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    dst_name = args.rename if args.rename else a["filename"]
    shutil.copy2(src, out_dir / dst_name)
    print(f"Copied {src} -> {out_dir / dst_name}")


def _search_wikimedia(query: str, kind: str, limit: int) -> list[dict]:
    if kind == "sfx":
        queries = [f"{query} filetype:audio"]
    elif kind == "png":
        queries = [f"{query} filetype:drawing", f"{query} png transparent"]
    else:
        queries = [f"{query} filetype:bitmap|drawing"]

    results = []
    seen_titles = set()
    for gsr in queries:
        if len(results) >= limit:
            break
        params = urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": gsr,
            "gsrlimit": str(max(12, limit * 3)),
            "prop": "imageinfo",
            "iiprop": "url|mime|size|extmetadata",
            "iiurlwidth": "960",
            "format": "json",
        })
        url = f"https://commons.wikimedia.org/w/api.php?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode("utf-8"))

        for p in sorted(data.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 999)):
            title = p.get("title", "").replace("File:", "")
            if title in seen_titles:
                continue
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            dl_url = ii.get("thumburl") or ii.get("url") or ""
            if not dl_url:
                continue
            if kind == "png" and mime not in ("image/svg+xml", "image/png", "image/webp"):
                continue
            if kind == "sfx" and not (mime.startswith("audio/") or mime == "application/ogg"):
                continue
            seen_titles.add(title)
            ext_meta = ii.get("extmetadata", {})
            lic = (ext_meta.get("LicenseShortName") or {}).get("value", "")
            results.append({
                "provider": "wikimedia",
                "title": title,
                "mime": mime,
                "license": lic,
                "download_url": dl_url,
                "page_url": ii.get("descriptionurl", ""),
            })
            if len(results) >= limit:
                break
    return results


def _search_pixabay_api(query: str, kind: str, limit: int) -> list[dict]:
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not api_key or kind == "sfx":
        return []
    img_type = "vector" if kind == "png" else "photo"
    extra = "&colors=transparent" if kind == "png" else ""
    api_url = (
        f"https://pixabay.com/api/?key={urllib.parse.quote_plus(api_key)}&q={urllib.parse.quote_plus(query)}"
        f"&image_type={img_type}{extra}&safesearch=true&per_page={limit}"
    )
    with urllib.request.urlopen(urllib.request.Request(api_url, headers={"User-Agent": UA}), timeout=10) as r:
        res = json.loads(r.read().decode("utf-8"))
    out = []
    for h in res.get("hits", []):
        out.append({
            "provider": "pixabay-api",
            "title": f"pixabay_{h['id']}_{h.get('tags', '').split(',')[0].strip()}",
            "mime": "image/png" if kind == "png" else "image/jpeg",
            "license": "Pixabay Content License",
            "download_url": h["largeImageURL"],
            "page_url": h.get("pageURL", ""),
        })
    return out


def _download_asset_file(url: str, out_path: Path, kind: str) -> Path:
    tmp = out_path.with_suffix(".dl.tmp")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        tmp.write_bytes(r.read())

    if kind == "sfx":
        final = out_path.with_suffix(".mp3")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-ar", "48000", "-b:a", "192k", str(final)],
            check=True,
        )
        tmp.unlink(missing_ok=True)
        return final

    with Image.open(tmp) as im:
        if kind == "png":
            im = im.convert("RGBA")
            if min(im.size) < 160:
                tmp.unlink(missing_ok=True)
                raise ValueError(f"Downloaded image too small ({im.size})")
            final = out_path.with_suffix(".png")
            im.save(final, "PNG")
        else:
            im = im.convert("RGB")
            final = out_path.with_suffix(".jpg")
            im.save(final, "JPEG", quality=92)
    tmp.unlink(missing_ok=True)
    return final


def cmd_pixabay(args):
    q = urllib.parse.quote_plus(args.query.strip())
    urls = {
        "pixabay_png_vectors": f"https://pixabay.com/vectors/search/{q}/?colors=transparent",
        "pixabay_illustrations": f"https://pixabay.com/illustrations/search/{q}/?colors=transparent",
        "pixabay_photos": f"https://pixabay.com/images/search/{q}/",
        "pixabay_sfx": f"https://pixabay.com/sound-effects/search/{q}/",
        "wikimedia_commons": f"https://commons.wikimedia.org/w/index.php?search={q}&title=Special:MediaSearch&type=image",
    }
    print(f"Free-stock & Pixabay URLs for '{args.query}':")
    for k, u in urls.items():
        if args.kind == "png" and "sfx" in k:
            continue
        if args.kind == "sfx" and "sfx" not in k:
            continue
        print(f"  {k:<22}: {u}")

    if args.kind in ("all", "png"):
        hits = _search_pixabay_api(args.query, "png", args.limit)
        if hits:
            print(f"\nPixabay Official API hits ({len(hits)}):")
            for i, h in enumerate(hits):
                print(f"  [px:{i}] {h['title']} -> {h['download_url']}")


def cmd_fetch_free(args):
    kind = args.kind
    hits = []
    if os.environ.get("PIXABAY_API_KEY", "").strip():
        try:
            hits.extend(_search_pixabay_api(args.query, kind, args.limit))
        except Exception as e:
            print(f"Pixabay API note: {e}")

    try:
        hits.extend(_search_wikimedia(args.query, kind, args.limit))
    except Exception as e:
        print(f"Wikimedia search error: {e}")

    if not hits:
        print(f"No direct API results for '{args.query}' ({kind}). Try browser search on Pixabay:")
        cmd_pixabay(args)
        return

    print(f"Free downloadable candidates for '{args.query}' ({kind}):")
    for idx, h in enumerate(hits):
        print(f"  [{idx}] [{h['provider']}] {h['title']} ({h['mime']}, {h['license']})")
        print(f"      {h['download_url']}")

    if args.download:
        out_dir = Path(args.out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        indices = [int(x.strip()) for x in args.download.split(",") if x.strip().isdigit()]
        for idx in indices:
            if idx < 0 or idx >= len(hits):
                print(f"Index {idx} out of range, skipping.")
                continue
            h = hits[idx]
            slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(h["title"]).stem).strip("_").lower()[:48] or f"asset_{idx}"
            target = out_dir / slug
            saved = _download_asset_file(h["download_url"], target, kind)
            print(f"Downloaded -> {saved}")
            if args.vault:
                cat_dir = "png" if kind == "png" else ("sfx" if kind == "sfx" else "backdrops")
                what = args.what or f"Free stock {cat_dir}: {h['title']}"
                uses = args.uses or f"Explainer reels matching '{args.query}'"
                register_one(
                    Path(args.vault).resolve(),
                    saved,
                    cat_dir,
                    what=what,
                    uses=uses,
                    source=h["provider"],
                    url=h.get("page_url") or h["download_url"],
                    tags=[w.lower() for w in re.findall(r"[a-zA-Z0-9]+", args.query)],
                    keep_name=True,
                )
        if args.vault and kind in ("png", "backdrop"):
            rebuild_previews(Path(args.vault).resolve())


def cmd_previews(args):
    rebuild_previews(Path(args.vault).resolve())


def main():
    ap = argparse.ArgumentParser(description="Persistent External Asset Vault & Free/Pixabay Finder")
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
    p_reg.add_argument("--keep-name", action="store_true")
    p_reg.add_argument("--no-preview", action="store_true")
    p_reg.set_defaults(func=cmd_register)

    p_norm = sub.add_parser("normalize-names")
    p_norm.add_argument("--vault", required=True)
    p_norm.set_defaults(func=cmd_normalize_names)

    p_sync = sub.add_parser("sync-reel")
    p_sync.add_argument("reel_dir")
    p_sync.add_argument("--vault", required=True)
    p_sync.add_argument("--source", default="")
    p_sync.add_argument("--force-preview", action="store_true")
    p_sync.set_defaults(func=cmd_sync_reel)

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

    p_ff = sub.add_parser("fetch-free")
    p_ff.add_argument("query")
    p_ff.add_argument("--kind", default="png", choices=["png", "backdrop", "sfx"])
    p_ff.add_argument("--limit", type=int, default=6)
    p_ff.add_argument("--out-dir", default=".")
    p_ff.add_argument("--download", default="", help="Comma-separated candidate indices to download, e.g. 0,2")
    p_ff.add_argument("--vault", default="", help="Optional vault root to auto-register downloaded assets")
    p_ff.add_argument("--what", default="")
    p_ff.add_argument("--uses", default="")
    p_ff.set_defaults(func=cmd_fetch_free)

    p_pr = sub.add_parser("previews")
    p_pr.add_argument("--vault", required=True)
    p_pr.set_defaults(func=cmd_previews)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
