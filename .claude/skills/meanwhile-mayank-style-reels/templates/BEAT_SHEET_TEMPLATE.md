# <Topic> — beat sheet (skill: meanwhile-mayank-style-reels)

Voice: `assets/audio/voiceover.mp3` (<length> s). Word times: `transcript/words.tsv` (scripts/transcribe.sh).
1080x1920, 30 fps. Image IDs: B = background plate, P = cut-out prop, see `IMAGES_NEEDED.md`.
"code" = drawn in HTML/SVG (counters, cards, arrows, ticks, rings, steam, bubbles), no image needed.

| # | Time (s) | Spoken | Title L1 / **L2** (colour) | Set | What moves (beat) | Camera | SFX | Rest box (x, y, w) |
|---|---|---|---|---|---|---|---|---|
| A1 | 0.00–1.30 | <6–9 word instant hook> | **<L1 + L2 at 0.00s>** (`instant: true`) | B1 | hero prop snaps (`0.00`) + `hook_badge` pops | drift 1.00→1.05 | whoosh_soft, boom_low | P1: 180, 830, 720; Badge: 97, 635, 320 |
| A2 | 1.30–2.40 | <...> | <follow-up highlight> | B1 | <punch-in / state swap> | push → P1 (on "<word>") | metal_click | |
| B1 | 2.40–3.10 | <...> | <L1> | B2 | whip-pan in | whip | whoosh | |
| … | | | | | | | | |
| **MUSIC SWITCH** | <t> | <first "fix" words> | | | dark bed → calm lo-fi (scripts/music_bed.sh) | | | |

**Title colours:** pink = danger / big number, peach = story / time / place, gold = question / fact,
cyan = science / mechanism, violet = brain / calm, lime = the fix / good news.

**Check before making any image:**
- [ ] No gap over 2 s without a beat (the lower 70% of the frame changes).
- [ ] A new set or camera framing about every 3 s.
- [ ] Every camera move points at what the words name, landing on that word (`references/camera_to_explain.md`);
      cause → effect = travel, how many = pull-back, a hit = shake; at least 5 kinds of move across the reel.
- [ ] **Hook Gate (`0.00 s`):** Prop (`snap` or 3D `instantFrame0`) + full L1 & L2 title (`instant: true`) + optional `hook_badge` appear immediately at `t = 0.00 s` (never empty backdrop), plus 2+ beats in the first 4 s.
- [ ] **Re-Hooks & Zero-Drop Ending:** Mid-video curiosity re-hooks appear every `8–12 s`, and closing Subscribe CTA overlays cleanly in the last `1.5–2 s` without stalling.
- [ ] One title pair per spoken phrase; every line fits (`scripts/fit_titles.py`).
- [ ] Every resting object has its own box; no box crosses another or the top 30% (titles).
- [ ] Every number on screen has a source, or no source card.
- [ ] The music switch row is marked.

**Facts on screen:** <each number, and the source the card will quote word for word>
