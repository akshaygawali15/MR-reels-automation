#!/usr/bin/env python3
"""JSON-driven HyperFrames composition factory for MM-Reels.

Turns a compact ~2-3 KB `reel_plan.json` into a full 1080x1920, 30 fps `index.html`
with:
- Validated Marathi+English (Khand) or English (Anton) 2-line titles via `fit_titles.py`
- Grounded soft CSS contact shadows under props (fast, clean compositing)
- Distinct `data-start` / `data-duration` attributes on reused images (zero duplicate-media lint warnings)
- Subtle outdoor-friendly SFX defaults (0.10-0.16) paired with `-12 LUFS` mastered VO
- Automatic asset lookup/copy from `--vault` and skill library folders when missing in the reel folder
"""
import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import fit_titles  # noqa: E402

SAMPLE_PLAN = {
    "title": "sample_reel_v1",
    "duration": 6.0,
    "title_mode": "mr",
    "sfx_volume": 0.13,
    "bgm": "",
    "scenes": [
        {
            "id": "sA",
            "cam": "camA",
            "start": 0.0,
            "end": 3.2,
            "bg": "mustard_paper.jpg",
            "ruled": True,
            "transition_in": "none",
            "transition_out": "whip",
            "cam_origin": [540, 1240],
            "props": [
                {
                    "id": "pMap",
                    "src": "maharashtra_map.png",
                    "left": 180,
                    "top": 830,
                    "width": 720,
                    "anim": "snap",
                    "start": 0.0,
                    "rot": -3,
                    "dur": 0.34,
                }
            ],
            "hook_badge": {
                "id": "badgeA",
                "text": "ALERT • 2026",
                "left": 97,
                "top": 635,
                "start": 0.0,
            },
            "cam_moves": [
                {"type": "drift", "t0": 0.0, "t1": 2.0, "x": 540, "y": 1240, "s0": 1.0, "s1": 1.05},
                {"type": "look", "t": 2.0, "x": 540, "y": 1180, "s": 1.24, "dur": 0.45, "ease": "expo.out"},
            ],
        },
        {
            "id": "sB",
            "cam": "camB",
            "start": 3.0,
            "end": 6.0,
            "bg": "emerald_tiles.jpg",
            "transition_in": "whip",
            "transition_out": "none",
            "counters": [
                {"id": "cntB", "left": 290, "top": 780, "digits": [5, 7], "unit": "%", "roll_start": 3.4, "roll_dur": 0.85}
            ],
            "cards": [
                {
                    "id": "cardB",
                    "left": 230,
                    "top": 1120,
                    "src_label": "SOURCE · 2026",
                    "headline": "Verified example headline card",
                    "by": "Official Survey Data",
                    "start": 3.9,
                    "rot": -1.5,
                }
            ],
            "cam_moves": [
                {"type": "drift", "t0": 3.0, "t1": 4.4, "x": 540, "y": 1180, "s0": 1.0, "s1": 1.05},
                {"type": "look", "t": 4.4, "x": 540, "y": 1280, "s": 1.18, "dur": 0.65, "ease": "power3.inOut"},
            ],
        },
    ],
    "titles": [
        {"id": "T1", "l1": "महाराष्ट्रासाठी", "l2": "मोठी बातमी!", "color": "gold", "t_in": 0.0, "t_l2": 0.75, "t_out": 2.95, "instant": True},
        {"id": "T2", "l1": "आकडेवारी पहा", "l2": "57% यशस्वी!", "color": "lime", "t_in": 3.25, "t_l2": 3.95, "t_out": None},
    ],
    "sfx": [
        {"src": "whoosh_soft.mp3", "start": 0.05, "dur": 0.9, "vol": 0.13},
        {"src": "boom_impact.mp3", "start": 0.95, "dur": 1.0, "vol": 0.15},
        {"src": "metal_click.mp3", "start": 3.45, "dur": 0.4, "vol": 0.13},
        {"src": "ding_bell.mp3", "start": 4.15, "dur": 1.0, "vol": 0.14},
    ],
}


def resolve_and_copy_asset(filename: str, dest_dir: Path, vault_dir: Path | None, kind: str) -> str:
    """Ensure asset exists in dest_dir, fetching from vault or skill library if needed."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / filename
    if target.exists():
        return filename

    candidates = []
    if vault_dir:
        if kind in ("img", "bg", "prop"):
            candidates.extend([vault_dir / "png" / filename, vault_dir / "backdrops" / filename])
            cat_file = vault_dir / "asset_catalog.json"
            if cat_file.exists():
                cat = json.loads(cat_file.read_text(encoding="utf-8"))
                low = filename.lower()
                for a in cat.get("assets", []):
                    if a["filename"].lower() == low or low in [al.lower() for al in a.get("aliases", [])]:
                        candidates.insert(0, vault_dir / a["rel_path"])
        elif kind == "sfx":
            candidates.append(vault_dir / "sfx" / filename)

    if kind in ("img", "bg", "prop"):
        candidates.extend([
            SKILL_DIR / "assets" / "library" / "props" / filename,
            SKILL_DIR / "assets" / "library" / "plates" / filename,
            SKILL_DIR / "assets" / "plates" / filename,
            SKILL_DIR / "templates" / "starter" / "assets" / "img" / filename,
        ])
    else:
        candidates.extend([
            SKILL_DIR / "assets" / "sfx" / filename,
            SKILL_DIR / "templates" / "starter" / "assets" / "audio" / filename,
        ])

    for cand in candidates:
        if cand.exists():
            shutil.copy2(cand, target)
            return filename

    sys.exit(f"Missing asset '{filename}' (checked reel folder, vault={vault_dir}, and skill library)")


def copy_three_vendor(reel_dir: Path):
    src_dir = SKILL_DIR / "assets" / "vendor" / "three"
    dst_dir = reel_dir / "assets" / "vendor" / "three"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for fname in ("three.module.min.js", "three.core.min.js", "mm_three.js", "LICENSE"):
        src = src_dir / fname
        if src.exists():
            shutil.copy2(src, dst_dir / fname)


def validate_titles(titles: list[dict], title_mode: str) -> dict:
    font_key = "khand" if title_mode == "mr" else "anton"
    font_path, ls1, ls2 = fit_titles.FONT_MAP[font_key]
    l2_sizes = {}
    for t in titles:
        l1 = t.get("l1", "")
        l2 = t.get("l2", "")
        w1 = fit_titles.width(l1, font_path, fit_titles.L1_SIZE, ls1) if l1 else 0.0
        if w1 > fit_titles.MAX_W:
            sys.exit(f"Title {t['id']} L1 '{l1}' exceeds {fit_titles.MAX_W} px ({w1:.0f} px). Shorten to 2-4 words.")
        s = fit_titles.L2_SIZE
        while s > fit_titles.L2_MIN and l2 and fit_titles.width(l2, font_path, s, ls2) > fit_titles.MAX_W:
            s -= 2
        w2 = fit_titles.width(l2, font_path, s, ls2) if l2 else 0.0
        if w2 > fit_titles.MAX_W:
            sys.exit(f"Title {t['id']} L2 '{l2}' still exceeds {fit_titles.MAX_W} px at {fit_titles.L2_MIN}px ({w2:.0f} px). Reword L2.")
        l2_sizes[t["id"]] = s
    return l2_sizes


def _anim_prop_js(p: dict) -> str:
    sel = f"#{p['id']}"
    anim = p.get("anim", "drop")
    st = float(p.get("start", 0.0))
    dur = float(p.get("dur", 0.42))
    rot = float(p.get("rot", 0.0))
    if anim == "snap":
        return f'snap("{sel}", {st:.2f}, {rot:.2f}, {dur:.2f});'
    if anim == "drop":
        return f'drop("{sel}", {st:.2f}, {rot:.2f}, {dur:.2f});'
    if anim == "pop":
        return f'tl.fromTo("{sel}", {{ scale: 0, opacity: 0, rotation: {rot:.2f} }}, {{ scale: 1, opacity: 1, rotation: 0, duration: {dur:.2f}, ease: "back.out(2)" }}, {st:.2f});'
    if anim == "slideLeft":
        return f'tl.fromTo("{sel}", {{ x: -1200, opacity: 0 }}, {{ x: 0, opacity: 1, duration: {dur:.2f}, ease: "power3.out" }}, {st:.2f});'
    if anim == "slideRight":
        return f'tl.fromTo("{sel}", {{ x: 1200, opacity: 0 }}, {{ x: 0, opacity: 1, duration: {dur:.2f}, ease: "power3.out" }}, {st:.2f});'
    if anim == "rise":
        return f'tl.fromTo("{sel}", {{ y: 900, opacity: 0 }}, {{ y: 0, opacity: 1, duration: {dur:.2f}, ease: "expo.out" }}, {st:.2f});'
    return f'tl.set("{sel}", {{ opacity: 1 }}, {st:.2f});'


def build_html(plan: dict, reel_dir: Path, vault_dir: Path | None) -> str:
    dur = float(plan["duration"])
    title_mode = plan.get("title_mode", "mr")
    is_mr = title_mode == "mr"
    img_dir = reel_dir / "assets" / "img"
    aud_dir = reel_dir / "assets" / "audio"

    # Copy starter utility fonts/grain if absent
    for f_src in (SKILL_DIR / "assets" / "fonts").glob("*.ttf"):
        f_dst = reel_dir / "assets" / "fonts" / f_src.name
        if not f_dst.exists():
            f_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f_src, f_dst)
    resolve_and_copy_asset("grain.png", img_dir, vault_dir, "img")

    l2_sizes = validate_titles(plan.get("titles", []), title_mode)

    scenes_html = []
    js_lines = []
    three_specs = []
    img_idx = 0

    for sc in plan.get("scenes", []):
        sid = sc["id"]
        cam = sc.get("cam", f"cam_{sid}")
        st, en = float(sc["start"]), sc["end"]
        sc_dur = max(0.2, (float(en) if en is not None else dur) - st)
        bg_file = resolve_and_copy_asset(sc["bg"], img_dir, vault_dir, "bg")

        inner = [f'  <img class="bg" id="{sid}_bg" src="assets/img/{html.escape(bg_file)}" data-start="{st:.2f}" data-duration="{sc_dur:.2f}" alt="">']
        if sc.get("ruled"):
            inner.append('  <div class="ruled"></div>')

        spot = sc.get("spotlight")
        if spot:
            sz = int(spot.get("size", 640))
            inner.append(
                f'  <div class="spot" id="spot_{sid}" style="left:{int(spot["left"])}px; top:{int(spot["top"])}px; width:{sz}px; height:{sz}px;"></div>'
            )
            js_lines.append(
                f'tl.fromTo("#spot_{sid}", {{ scale: 0.3, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.5, ease: "power2.out" }}, {float(spot["start"]):.2f});'
            )

        for p in sc.get("props", []):
            p_file = resolve_and_copy_asset(p["src"], img_dir, vault_dir, "prop")
            img_idx += 1
            extra_style = ""
            if p.get("anim") in ("pop", "slideLeft", "slideRight", "rise"):
                extra_style = " opacity:0;"
            shadow_html = '<div class="pw-shadow"></div>' if p.get("shadow", True) else ""
            inner.append(
                f'  <div class="pw" id="{p["id"]}" style="left:{int(p["left"])}px; top:{int(p["top"])}px; width:{int(p["width"])}px;{extra_style}">'
                f'{shadow_html}<img id="{p["id"]}_img" src="assets/img/{html.escape(p_file)}" data-start="{st:.2f}" data-duration="{sc_dur:.2f}" alt=""></div>'
            )
            js_lines.append(_anim_prop_js(p))

        for c in sc.get("counters", []):
            cid = c["id"]
            digits = c["digits"]
            tiles = "".join(
                f'<div class="tile"><div class="strip" id="{cid}_d{i}" data-layout-ignore></div></div>'
                for i in range(len(digits))
            )
            inner.append(
                f'  <div class="plate" id="{cid}" style="left:{int(c["left"])}px; top:{int(c["top"])}px;">{tiles}'
                f'<span class="unit">{html.escape(str(c.get("unit", "%")))}</span></div>'
            )
            rst = float(c.get("roll_start", st + 0.3))
            rdur = float(c.get("roll_dur", 0.85))
            js_lines.append(f'tl.fromTo("#{cid}", {{ y: -1400, rotation: -6 }}, {{ y: 0, rotation: -1.5, duration: 0.42, ease: "power4.in" }}, {max(st, rst - 0.35):.2f});')
            for i, d_val in enumerate(digits):
                js_lines.append(f'roll("#{cid}_d{i}", {10 + int(d_val)}, {rst + i * 0.07:.2f}, {rdur:.2f});')

        for card in sc.get("cards", []):
            cd_id = card["id"]
            inner.append(
                f'  <div class="card" id="{cd_id}" style="left:{int(card["left"])}px; top:{int(card["top"])}px;"><div class="pin"></div>'
                f'<div class="src">{html.escape(card.get("src_label", "SOURCE"))}</div>'
                f'<div class="hl">{html.escape(card.get("headline", ""))}</div>'
                f'<div class="by">{html.escape(card.get("by", ""))}</div></div>'
            )
            cst = float(card.get("start", st + 0.6))
            crot = float(card.get("rot", -1.5))
            js_lines.append(f'tl.fromTo("#{cd_id}", {{ y: 900, rotation: -3, opacity: 0 }}, {{ y: 0, rotation: {crot:.2f}, opacity: 1, duration: 0.5, ease: "expo.out" }}, {cst:.2f});')
            js_lines.append(f'tl.fromTo("#{cd_id} .pin", {{ scale: 1.4, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.2, ease: "back.out(3)" }}, {cst + 0.42:.2f});')

        arrows = sc.get("arrows", [])
        if arrows:
            svg_items = []
            for ar in arrows:
                col = html.escape(ar.get("color", "#E3243B"))
                sw = int(ar.get("width", 18))
                svg_items.append(
                    f'    <path class="draw" id="{ar["id"]}" d="{html.escape(ar["d"])}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"/>'
                )
                ast = float(ar.get("start", st + 0.5))
                adur = float(ar.get("dur", 0.5))
                js_lines.append(f'draw("#{ar["id"]}", {ast:.2f}, {adur:.2f});')
                if ar.get("head"):
                    hx, hy, hrot = ar["head"]
                    svg_items.append(
                        f'    <g transform="translate({hx} {hy}) rotate({hrot})"><polygon id="{ar["id"]}_head" points="34,0 -18,-26 -18,26" fill="{col}" opacity="0"/></g>'
                    )
                    js_lines.append(f'tl.fromTo("#{ar["id"]}_head", {{ scale: 0, opacity: 0, transformOrigin: "50% 50%" }}, {{ scale: 1, opacity: 1, duration: 0.15, ease: "back.out(3)" }}, {ast + adur:.2f});')
            inner.append('  <svg style="position:absolute; inset:0; width:1080px; height:1920px; overflow:visible;" viewBox="0 0 1080 1920">\n' + "\n".join(svg_items) + "\n  </svg>")

        hb = sc.get("hook_badge")
        if hb:
            hb_id = hb.get("id", f"badge_{sid}")
            hb_st = float(hb.get("start", st))
            hb_bg = html.escape(hb.get("bg", "#D91E36"))
            hb_col = html.escape(hb.get("color", "#FFF8E7"))
            hb_bd = html.escape(hb.get("border", "#FCBE51"))
            hb_rot = float(hb.get("rot", -2.0))
            inner.append(
                f'  <div class="hook-badge" id="{html.escape(hb_id)}" '
                f'style="left:{int(hb.get("left", 97))}px; top:{max(610, int(hb.get("top", 635)))}px; '
                f'background:{hb_bg}; color:{hb_col}; border-color:{hb_bd};">{html.escape(hb.get("text", ""))}</div>'
            )
            js_lines.append(
                f'tl.fromTo("#{hb_id}", {{ scale: 0.85, rotation: {hb_rot:.2f}, opacity: 1 }}, '
                f'{{ scale: 1.05, rotation: {hb_rot:.2f}, duration: 0.24, yoyo: true, repeat: 1, ease: "back.out(2)" }}, {hb_st:.2f});'
            )

        th_items = sc.get("three3d") or []
        if isinstance(th_items, dict):
            th_items = [th_items]
        for th_i, th in enumerate(th_items):
            th_id = th.get("id", f"th_{sid}_{th_i}")
            th_st = float(th.get("start", st))
            th_en = float(th.get("end", en if en is not None else dur))
            th_dur = max(0.1, th_en - th_st)
            th_l = int(th.get("left", 90))
            th_t = int(th.get("top", 640))
            th_w = int(th.get("width", 900))
            th_h = int(th.get("height", 900))
            th_opts = dict(th.get("options", {}))
            if th_st <= 0.05 and "instantFrame0" not in th_opts:
                th_opts["instantFrame0"] = True
            inner.append(
                f'  <canvas class="three-layer clip" id="{html.escape(th_id)}" data-start="{th_st:.2f}" data-duration="{th_dur:.2f}" '
                f'style="position:absolute; left:{th_l}px; top:{th_t}px; width:{th_w}px; height:{th_h}px; pointer-events:none;"></canvas>'
            )
            three_specs.append({
                "id": th_id,
                "preset": th.get("preset", "globe"),
                "start": th_st,
                "end": th_en,
                "width": th_w,
                "height": th_h,
                "options": th_opts,
            })

        ph = sc.get("phone_screen")
        if ph:
            ph_src = resolve_and_copy_asset(ph["src"], img_dir, vault_dir, "bg")
            ring_html = (
                f'<div class="sub-ring" id="{ph["id"]}_ring" style="top:{ph.get("ring_top","46%")}; left:{ph.get("ring_left","16%")}; '
                f'width:{ph.get("ring_width","68%")}; height:{ph.get("ring_height","9%")};"></div>'
            )
            inner.append(
                f'  <div class="phone-frame" id="{ph["id"]}" style="left:{int(ph.get("left",320))}px; top:{int(ph.get("top",670))}px; width:{int(ph.get("width",440))}px;">'
                f'<img id="{ph["id"]}_img" src="assets/img/{html.escape(ph_src)}" data-start="{st:.2f}" data-duration="{sc_dur:.2f}" style="width:100%; display:block; border-radius:28px;" alt="">'
                f'{ring_html}</div>'
            )
            pst = float(ph.get("start", st + 0.15))
            rise_dur = 0.30 if ph.get("compact") else 0.45
            ring_delay = 0.32 if ph.get("compact") else 0.45
            js_lines.append(f'tl.fromTo("#{ph["id"]}", {{ y: 950, opacity: 0 }}, {{ y: 0, opacity: 1, duration: {rise_dur:.2f}, ease: "expo.out" }}, {pst:.2f});')
            js_lines.append(f'tl.fromTo("#{ph["id"]}_ring", {{ scale: 0.7, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.30, ease: "back.out(2)" }}, {pst + ring_delay:.2f});')

        inner_block = "\n".join(inner)
        if sc.get("shake_wrap", True):
            scenes_html.append(f'<div id="{sid}" class="scene"><div class="cam" id="{cam}"><div class="shake" style="position:absolute; inset:0;">\n{inner_block}\n</div></div></div>')
        else:
            scenes_html.append(f'<div id="{sid}" class="scene"><div class="cam" id="{cam}">\n{inner_block}\n</div></div>')

        en_js = f"{float(en):.2f}" if en is not None else "null"
        js_lines.append(f'show("#{sid}", {st:.2f}, {en_js});')
        t_in = sc.get("transition_in", "none")
        if t_in == "whip":
            js_lines.append(f'whipIn("#{sid}", {st:.2f});')
        elif t_in == "tiltTop":
            js_lines.append(f'tiltIn("#{sid}", {st:.2f}, -1920);')
        elif t_in == "tiltBottom":
            js_lines.append(f'tiltIn("#{sid}", {st:.2f}, 1920);')

        moves = sc.get("cam_moves")
        if not moves:
            cx, cy = sc.get("cam_origin", [540, 1240])
            en_val = float(en) if en is not None else dur
            moves = [{"type": "drift", "t0": st, "t1": en_val, "x": cx, "y": cy, "s0": 1.0, "s1": 1.05}]
        for mv in moves:
            mt = mv["type"]
            if mt == "drift":
                js_lines.append(f'drift("#{cam}", {float(mv["t0"]):.2f}, {float(mv["t1"]):.2f}, {mv.get("x",540)}, {mv.get("y",1240)}, {mv.get("s0",1.0)}, {mv.get("s1",1.05)});')
            elif mt == "look":
                js_lines.append(f'look("#{cam}", {float(mv["t"]):.2f}, {mv["x"]}, {mv["y"]}, {mv["s"]}, {float(mv.get("dur",0.45)):.2f}, "{mv.get("ease","power3.inOut")}");')
            elif mt == "follow":
                js_lines.append(f'follow("#{cam}", {float(mv["t"]):.2f}, {json.dumps(mv["pts"])}, {mv["s"]}, {float(mv["dur"]):.2f});')
            elif mt == "shake":
                js_lines.append(f'shake("#{cam}", {float(mv["t"]):.2f}, {mv.get("px",9)}, {float(mv.get("dur",0.24)):.2f});')

        t_out = sc.get("transition_out", "none")
        if t_out == "whip" and en is not None:
            js_lines.append(f'whipOut("#{sid}", {max(st, float(en) - 0.28):.2f});')
        elif t_out == "tiltBottom" and en is not None:
            js_lines.append(f'tiltOut("#{sid}", {max(st, float(en) - 0.30):.2f}, 1920);')
        elif t_out == "tiltTop" and en is not None:
            js_lines.append(f'tiltOut("#{sid}", {max(st, float(en) - 0.30):.2f}, -1920);')

    titles_html = []
    for t in plan.get("titles", []):
        tid = t["id"]
        cls = "title mr" if is_mr else "title"
        col = t.get("color", "gold")
        l1 = html.escape(t.get("l1", ""))
        l2 = html.escape(t.get("l2", ""))
        sz = l2_sizes.get(tid, fit_titles.L2_SIZE)
        l2_style = f' style="font-size:{sz}px"' if sz != fit_titles.L2_SIZE else ""
        titles_html.append(
            f'  <div class="{cls}" id="{tid}"><div class="l1">{l1}</div>'
            f'<div class="l2-glow g-{col}"><div class="l2-mask"><div class="l2"{l2_style}>{l2}</div></div></div></div>'
        )
        t_in = float(t["t_in"])
        t_out_js = f"{float(t['t_out']):.2f}" if t.get("t_out") is not None else "null"
        is_instant = bool(t.get("instant", t_in <= 0.05))
        instant_js = "true" if is_instant else "false"
        js_lines.append(f'title("#{tid}", {t_in:.2f}, {float(t["t_l2"]):.2f}, {t_out_js}, {instant_js});')

    audio_tags = []
    if (aud_dir / "voiceover.mp3").exists():
        audio_tags.append(f'<audio id="vo" src="assets/audio/voiceover.mp3" data-start="0" data-duration="{dur:.2f}" data-volume="1.0"></audio>')
    if plan.get("bgm"):
        audio_tags.append(f'<audio id="bgm" src="{html.escape(plan["bgm"])}" data-start="0" data-duration="{dur:.2f}" data-volume="1.0"></audio>')
    default_sfx_vol = float(plan.get("sfx_volume", 0.13))
    for i, sfx in enumerate(plan.get("sfx", []), 1):
        s_file = resolve_and_copy_asset(sfx["src"], aud_dir, vault_dir, "sfx")
        vol = min(0.18, max(0.05, float(sfx.get("vol", default_sfx_vol))))
        ms = f' data-media-start="{sfx["media_start"]}"' if "media_start" in sfx else (' data-media-start="1.3"' if s_file == "riser_clean.mp3" else "")
        audio_tags.append(
            f'<audio id="x{i:02d}" src="assets/audio/{html.escape(s_file)}"{ms} '
            f'data-start="{float(sfx["start"]):.2f}" data-duration="{float(sfx.get("dur", 0.9)):.2f}" data-volume="{vol:.2f}"></audio>'
        )

    three_module_block = ""
    if three_specs:
        copy_three_vendor(reel_dir)
        specs_json = json.dumps(three_specs, ensure_ascii=False)
        three_module_block = (
            '\n<script type="module">\n'
            'import { initThreeSpecs } from "./assets/vendor/three/mm_three.js";\n'
            f'initThreeSpecs({specs_json});\n'
            '</script>'
        )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1080, height=1920">
<!-- Generated automatically from reel_plan.json via scripts/build_reel.py -->
<script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Anton"; src: url("assets/fonts/Anton-Regular.ttf") format("truetype"); font-display: block; }}
@font-face {{ font-family: "Khand"; src: url("assets/fonts/Khand-Bold.ttf") format("truetype"); font-weight: 700; font-display: block; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #120b06; }}
#root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; background: #120b06; font-family: "Anton", sans-serif; }}

.scene {{ position: absolute; inset: 0; opacity: 0; overflow: hidden; }}
.cam {{ position: absolute; inset: 0; }}
.bg {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; }}
.ruled {{ position: absolute; inset: 0; background: repeating-linear-gradient(180deg, rgba(0,0,0,0) 0 40px, rgba(70,45,0,.07) 40px 41px); }}
.pw {{ position: absolute; }}
.pw-shadow {{ position: absolute; left: 12%; right: 12%; bottom: -6%; height: 16%; border-radius: 50%;
              background: radial-gradient(ellipse at center, rgba(0,0,0,.48) 0%, rgba(0,0,0,0) 72%); pointer-events: none; }}
.pw img {{ position: relative; display: block; width: 100%; height: auto; }}

#titles {{ position: absolute; inset: 0; z-index: 85; pointer-events: none; }}
.title {{ position: absolute; left: 97px; top: 272px; opacity: 0; }}
.l1 {{ font-size: 92px; letter-spacing: .015em; line-height: .95; color: #FCEEDA; white-space: nowrap;
      text-shadow: 0 0 18px rgba(255,214,160,.55), 0 2px 6px rgba(0,0,0,.45); }}
.l2-mask {{ overflow: hidden; padding: 4px 40px 10px 0; margin-right: -40px; }}
.l2 {{ font-size: 140px; letter-spacing: .03em; line-height: .98; white-space: nowrap; color: transparent;
      -webkit-background-clip: text; background-clip: text; opacity: 0; }}
.title.mr .l1, .title.mr .l2 {{ font-family: "Khand", "Anton", sans-serif; letter-spacing: 0; }}
.title.mr .l1 {{ line-height: 1.16; }}
.title.mr .l2-mask {{ padding: 14px 40px 18px 0; margin-top: -10px; }}
.title.mr .l2 {{ line-height: 1.18; }}
.g-pink   {{ filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(253,98,114,.55)); }}  .g-pink .l2   {{ background-image: linear-gradient(180deg,#FE949F 12%,#FD6272 88%); }}
.g-peach  {{ filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(253,123,47,.5)); }}   .g-peach .l2  {{ background-image: linear-gradient(180deg,#FEAC70 12%,#FD7B2F 88%); }}
.g-gold   {{ filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(252,190,81,.5)); }}   .g-gold .l2   {{ background-image: linear-gradient(180deg,#FDDE99 12%,#FCBE51 88%); }}
.g-cyan   {{ filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(113,250,253,.45)); }} .g-cyan .l2   {{ background-image: linear-gradient(180deg,#D4F9F9 12%,#71FAFD 88%); }}
.g-lime   {{ filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(155,232,48,.45)); }}  .g-lime .l2   {{ background-image: linear-gradient(180deg,#E6FF9E 12%,#9BE830 88%); }}
.g-violet {{ filter: drop-shadow(0 3px 5px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(142,107,255,.5)); }} .g-violet .l2 {{ background-image: linear-gradient(180deg,#D9C8FF 12%,#8E6BFF 88%); }}

.plate {{ position: absolute; display: flex; align-items: center; gap: 10px; padding: 16px 22px; background: #F3E6CC;
         border: 3px solid #C8202F; outline: 2px solid #C8202F; outline-offset: -11px; border-radius: 10px;
         box-shadow: 0 18px 30px rgba(0,0,0,.45), inset 0 2px 0 rgba(255,255,255,.6); }}
.tile {{ width: 86px; height: 120px; overflow: hidden; background: linear-gradient(#3a2c20,#211810); border-radius: 6px;
        box-shadow: inset 0 0 0 2px rgba(0,0,0,.5), inset 0 -2px 0 rgba(255,255,255,.08); position: relative; }}
.tile::after {{ content: ""; position: absolute; left: 0; right: 0; top: 59px; height: 2px; background: rgba(0,0,0,.6); }}
.strip div {{ height: 120px; line-height: 120px; text-align: center; font-size: 96px; color: #F3E6CC; }}
.unit {{ font-size: 100px; color: #C8202F; line-height: 1; padding-left: 6px; }}

.card {{ position: absolute; width: 620px; padding: 30px 34px 28px; background: #F6EEDC; color: #2a1d12; opacity: 0;
        font-family: Georgia, "Times New Roman", serif; box-shadow: 0 24px 40px rgba(0,0,0,.5); border-radius: 4px; }}
.card .src {{ font-size: 28px; letter-spacing: .08em; text-transform: uppercase; color: #8a2b1e; font-weight: bold; }}
.card .hl  {{ font-size: 38px; line-height: 1.15; margin-top: 10px; font-weight: bold; }}
.card .by  {{ font-size: 28px; margin-top: 12px; color: #6b5a48; }}
.pin {{ position: absolute; left: 290px; top: -22px; width: 44px; height: 44px; border-radius: 50%;
       background: radial-gradient(circle at 35% 35%, #ff8a8a, #d0182b 55%, #7a0613); box-shadow: 0 8px 10px rgba(0,0,0,.45); }}
.spot {{ position: absolute; border-radius: 50%; opacity: 0; background: radial-gradient(closest-side, rgba(255,226,140,.55), rgba(255,200,80,0)); }}
.hook-badge {{ position: absolute; display: inline-block; padding: 10px 26px; border-radius: 14px; font-family: "Khand", "Anton", sans-serif;
              font-size: 46px; font-weight: 700; letter-spacing: .04em; line-height: 1.1; color: #FFF8E7; background: #D91E36;
              border: 3px solid #FCBE51; box-shadow: 0 12px 24px rgba(0,0,0,.45); transform: rotate(-2deg); pointer-events: none; }}

.phone-frame {{ position: absolute; padding: 14px; background: #141418; border-radius: 38px;
                box-shadow: 0 28px 50px rgba(0,0,0,.65), inset 0 0 0 2px rgba(255,255,255,.12); opacity: 0; }}
.sub-ring {{ position: absolute; border: 5px solid #FCBE51; border-radius: 999px;
             box-shadow: 0 0 24px rgba(252,190,81,.75); pointer-events: none; opacity: 0; }}

#vig {{ position: absolute; inset: 0; z-index: 70; pointer-events: none;
       background: linear-gradient(180deg, rgba(20,10,0,.78) 0%, rgba(20,10,0,.55) 18%, rgba(0,0,0,0) 34%),
                   radial-gradient(ellipse at 50% 55%, rgba(0,0,0,0) 58%, rgba(0,0,0,.42) 100%); }}
#overlay {{ position: absolute; inset: 0; z-index: 90; pointer-events: none; }}
.crease {{ position: absolute; top: 0; bottom: 0; left: 660px; width: 30px;
          background: linear-gradient(90deg, rgba(0,0,0,0) 0px, rgba(0,0,0,.16) 4px, rgba(0,0,0,.16) 11px, rgba(0,0,0,0) 15px,
                                             rgba(255,255,255,0) 17px, rgba(255,255,255,.14) 20px, rgba(255,255,255,.14) 25px, rgba(255,255,255,0) 28px); }}
.hole {{ position: absolute; left: 31px; width: 24px; height: 24px; border-radius: 50%; background: rgba(20,12,6,.78);
        box-shadow: inset 0 3px 4px rgba(0,0,0,.7), 0 1px 0 rgba(255,255,255,.2); }}
.grain {{ position: absolute; inset: 0; background: url("assets/img/grain.png"); opacity: .07; mix-blend-mode: overlay; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur:.2f}" data-width="1080" data-height="1920">

{chr(10).join(scenes_html)}

<div id="vig" data-layout-allow-occlusion></div>

<div id="titles">
{chr(10).join(titles_html)}
</div>

<div id="overlay" data-layout-allow-occlusion>
  <div class="crease"></div>
  <div class="hole" style="top:288px"></div><div class="hole" style="top:508px"></div><div class="hole" style="top:728px"></div>
  <div class="hole" style="top:948px"></div><div class="hole" style="top:1168px"></div><div class="hole" style="top:1388px"></div>
  <div class="hole" style="top:1608px"></div>
  <div class="grain"></div>
</div>

{chr(10).join(audio_tags)}

</div>

<script>
window.__timelines = window.__timelines || {{}};
const END = {dur:.2f};

document.querySelectorAll(".strip").forEach(s => {{ for (let i = 0; i < 20; i++) {{ const d = document.createElement("div"); d.textContent = i % 10; s.appendChild(d); }} }});
document.querySelectorAll(".draw").forEach(p => {{ const L = p.getTotalLength(); p.style.strokeDasharray = L; p.style.strokeDashoffset = L; p.style.opacity = 0; }});

const tl = gsap.timeline({{ paused: true }});
const ROW = 120;
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

function show(sel, t0, t1) {{ tl.set(sel, {{ opacity: 1 }}, t0); if (t1 != null) tl.set(sel, {{ opacity: 0 }}, t1); }}
function whipIn(sel, t)  {{ tl.fromTo(sel, {{ x: 1080, filter: "blur(16px)" }}, {{ x: 0, filter: "blur(0px)", duration: 0.28, ease: "power3.out" }}, t); }}
function whipOut(sel, t) {{ tl.to(sel, {{ x: -1080, filter: "blur(16px)", duration: 0.28, ease: "power3.in" }}, t); }}
function tiltIn(sel, t, from) {{ tl.fromTo(sel, {{ y: from }}, {{ y: 0, duration: 0.45, ease: "power2.inOut" }}, t); }}
function tiltOut(sel, t, to) {{ tl.to(sel, {{ y: to, duration: 0.45, ease: "power2.inOut" }}, t); }}
function drop(sel, t, rot, dur) {{
  dur = dur || 0.45;
  tl.fromTo(sel, {{ y: -2300, rotation: rot }}, {{ y: 0, rotation: 0, duration: dur, ease: "power4.in" }}, t);
  tl.fromTo(sel + " img", {{ filter: "blur(6px)" }}, {{ filter: "blur(0px)", duration: dur, ease: "power4.in" }}, t);
  tl.fromTo(sel, {{ scaleY: 0.86, scaleX: 1.06 }}, {{ scaleY: 1, scaleX: 1, duration: 0.16, ease: "power2.out" }}, t + dur);
}}
function snap(sel, t, rot, dur) {{
  dur = dur || 0.34;
  tl.fromTo(sel, {{ scale: 0.88, rotation: rot || 0, opacity: 1 }}, {{ scale: 1.04, rotation: 0, duration: dur, ease: "back.out(1.7)" }}, t);
  tl.to(sel, {{ scale: 1, duration: 0.18, ease: "power2.out" }}, t + dur);
}}
function roll(sel, idx, t, dur) {{
  tl.set(sel, {{ filter: "blur(4px)" }}, t);
  tl.to(sel, {{ y: -idx * ROW, duration: dur, ease: "power3.out" }}, t);
  tl.to(sel, {{ filter: "blur(0px)", duration: 0.12 }}, t + dur - 0.12);
}}
function draw(sel, t, dur, ease) {{ tl.set(sel, {{ opacity: 1 }}, t); tl.to(sel, {{ strokeDashoffset: 0, duration: dur, ease: ease || "power2.inOut" }}, t); }}
function title(id, tIn, tL2, tOut, instant) {{
  tl.set(id, {{ opacity: 1 }}, tIn);
  if (instant) {{
    tl.set(id + " .l1", {{ opacity: 1, y: 0 }}, tIn);
    tl.set(id + " .l2", {{ opacity: 1, yPercent: 0, filter: "blur(0px)" }}, tIn);
    if (tL2 > tIn + 0.05) {{
      tl.fromTo(id + " .l2", {{ scale: 1, transformOrigin: "0% 50%" }}, {{ scale: 1.05, duration: 0.14, yoyo: true, repeat: 1, ease: "power2.out" }}, tL2);
    }}
  }} else {{
    tl.from(id + " .l1", {{ opacity: 0, y: 8, duration: 0.2, ease: "power2.out" }}, tIn);
    tl.fromTo(id + " .l2", {{ yPercent: 140, opacity: 0, filter: "blur(8px)" }}, {{ yPercent: 0, opacity: 1, filter: "blur(0px)", duration: 0.16, ease: "power3.out" }}, tL2);
  }}
  if (tOut) tl.to(id, {{ opacity: 0, duration: 0.12 }}, tOut);
}}

const FOCUS = [540, 1240];
function camFrame(cam, x, y, s) {{
  const el = document.querySelector(cam), W = el.offsetWidth || 1080, H = el.offsetHeight || 1920;
  const cx = Math.min(0, Math.max(1080 - W * s, FOCUS[0] - x * s));
  const cy = Math.min(0, Math.max(1920 - H * s, FOCUS[1] - y * s));
  return {{ x: cx, y: cy, scale: s }};
}}
function look(cam, t, x, y, s, dur, ease) {{
  tl.set(cam, {{ transformOrigin: "0px 0px" }}, 0);
  tl.to(cam, {{ ...camFrame(cam, x, y, s), duration: dur || 0.001, ease: ease || "power3.inOut" }}, t);
}}
function drift(cam, t0, t1, x, y, s0, s1) {{
  tl.set(cam, {{ transformOrigin: "0px 0px" }}, 0);
  tl.fromTo(cam, camFrame(cam, x, y, s0 || 1), {{ ...camFrame(cam, x, y, s1 || 1.05), duration: t1 - t0, ease: "none", immediateRender: false }}, t0);
}}
function follow(cam, t, pts, s, dur) {{
  const step = dur / (pts.length - 1);
  look(cam, t - 0.001, pts[0][0], pts[0][1], s, 0);
  pts.slice(1).forEach((p, i) => look(cam, t + i * step, p[0], p[1], s, step, i === pts.length - 2 ? "power2.out" : "none"));
}}
function shake(cam, t, px, dur) {{
  const n = 6, d = (dur || 0.25) / n, k = cam + " > .shake";
  for (let i = 0; i < n; i++) tl.to(k, {{ x: (rnd() - 0.5) * 2 * px * (1 - i / n), y: (rnd() - 0.5) * 2 * px * (1 - i / n), duration: d, ease: "none" }}, t + i * d);
  tl.to(k, {{ x: 0, y: 0, duration: d, ease: "power2.out" }}, t + n * d);
}}

{chr(10).join(js_lines)}

tl.set({{}}, {{}}, END);
tl.eventCallback("onUpdate", () => {{ if (window.MM3D_SEEK) window.MM3D_SEEK(tl.time()); }});
tl.seek(0);
window.__timelines["main"] = tl;
</script>{three_module_block}
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Build HyperFrames index.html from a compact reel_plan.json")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-plan")
    p_init.add_argument("out_json", nargs="?", default="reel_plan.json")
    p_init.add_argument("--with-3d", action="store_true", help="Include Three.js 3D preset scenes in sample plan")

    p_build = sub.add_parser("build")
    p_build.add_argument("reel_dir")
    p_build.add_argument("--plan", default="")
    p_build.add_argument("--vault", default=r"H:\mm_assets_vault")

    args = ap.parse_args()
    if args.cmd == "init-plan":
        plan_out = json.loads(json.dumps(SAMPLE_PLAN))
        if args.with_3d:
            plan_out["scenes"][0]["props"] = []
            plan_out["scenes"][0]["three3d"] = {
                "id": "thGlobeA",
                "preset": "globe",
                "start": 0.0,
                "end": 3.2,
                "left": 90,
                "top": 720,
                "width": 900,
                "height": 840,
                "options": {"color": "#1c6e8c", "wireColor": "#fcbe51", "ringColor": "#71fafd", "instantFrame0": True},
            }
            plan_out["scenes"][1]["counters"] = []
            plan_out["scenes"][1]["cards"][0]["top"] = 1380
            plan_out["scenes"][1]["three3d"] = {
                "id": "thBarsB",
                "preset": "bar_chart",
                "start": 3.0,
                "end": 6.0,
                "left": 90,
                "top": 610,
                "width": 900,
                "height": 700,
                "options": {"values": [0.35, 0.72, 1.0], "colors": ["#e3243b", "#fcbe51", "#3be07a"]},
            }
        Path(args.out_json).write_text(json.dumps(plan_out, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote sample plan -> {args.out_json}")
        return

    reel_dir = Path(args.reel_dir).resolve()
    plan_path = Path(args.plan).resolve() if args.plan else (reel_dir / "reel_plan.json")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    vault = Path(args.vault).resolve() if args.vault and Path(args.vault).exists() else None
    out_html = build_html(plan, reel_dir, vault)
    (reel_dir / "index.html").write_text(out_html, encoding="utf-8")
    print(f"Built {reel_dir / 'index.html'} ({len(out_html.splitlines())} lines) from {plan_path.name}")


if __name__ == "__main__":
    main()
