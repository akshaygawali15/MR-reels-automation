---
name: meanwhile-mayank-style-reels
description: >-
  Makes 9:16 science / myth-buster explainer Reels and Shorts in the tactile 3D-studio style of Meanwhile
  Mayank's new reels, the way the approved "Chai & Iron" demo was built: layered sets of cut-out props, a beat
  every 2 s, a camera that never stops, props that drop and stack, split-flap counters, pinned source cards,
  big two-line Anton titles, the notebook crease and holes, tactile SFX and a dark-to-calm music switch. Free
  and local (HyperFrames, BiRefNet-V2-DIS5K / rembg, whisper, ffmpeg), no paid credits. "/meanwhile-mayank-style-reels start"
  runs a guided start for beginners: setup check and install, then all questions at once (topic, script or
  voice-over, length, images, music); "continue" resumes a reel from its PROGRESS.md. Use it whenever the user
  says "Meanwhile Mayank style", "MM style", "like the chai video", "tactile 3D explainer reel", "science reel
  with props", or wants a Hindi/Hinglish voice-over or topic turned into a reel like this, or to fix a reel in
  this style that looks like a slideshow.
---

# Meanwhile Mayank style reels

Turn a voice-over into a reel that looks like a small physical science set filmed on a table: things land,
stack, light up and get pushed while the camera keeps moving and a two-line title names each phrase.

## 0. `start` and `continue`: the guided way in (assume a beginner)

The user may have never used a terminal. Explain each step in one or two plain sentences, say what happens next
and exactly what you need from them, and never leave them guessing which file or folder you mean (give full paths).

**`/meanwhile-mayank-style-reels start`** (or any first request for a reel in this style):
1. **Setup check.** Run `scripts/check_setup.sh` (from this skill's folder; `scripts/` paths below are relative to it).
   It prints a table and writes `~/.mm-reels/env.sh`.
   - **READY:** say so in one line and go on.
   - **Something missing:** show the user the missing items in plain words, what each is for, and the total
     download (about 1.5 GB if everything is missing), and **ask: "Can I install these now?"** Only after a clear
     yes, run `scripts/check_setup.sh --install` (in the background if it is slow), then run the check again.
   - **Homebrew missing** (macOS): it needs the user's Mac password, so you cannot install it. Give them the one
     command the script prints, ask them to paste it into Terminal and tell you when it's done, then re-run the check.
   - **Linux / Windows (WSL2):** `check_setup.sh` has an apt branch (ffmpeg, Node 22 via NodeSource, python3-venv,
     whisper.cpp built from source). It needs zsh (`sudo apt install -y zsh`) and a sudo password the user types
     themselves. **Native Windows (PowerShell) cannot run the scripts:** tell them to open **Ubuntu in WSL2**
     (`wsl --install -d Ubuntu` in an admin PowerShell, once, then restart) and run the skill from there; their
     Windows files are under `/mnt/c/Users/<name>/`. Say plainly that Linux/WSL is less tested than macOS.
   - **Phone only (Gemini app, Claude app without a computer):** the render cannot run on a phone. Offer what a
     phone can do (script, beat sheet, image prompts: see `gemini-mobile/GEM_INSTRUCTIONS.md` in the repo) and
     tell them the render needs a computer or a cloud Linux session.
   - **Other agents (Gemini CLI, Antigravity, Codex):** this same SKILL.md works; `AGENTS.md` / `GEMINI.md` at the
     repo root point to it. Where a step says "ask the user", ask in chat; where it says "background", use that
     agent's own way of running a long command.
   - Before running any script later in the session: `source ~/.mm-reels/env.sh`, and run Python scripts with
     `"$MMPY" scripts/<name>.py` (that Python has Pillow + numpy).
2. **Ask all the start questions in ONE message:** copy the message in `references/start_questions.md`. Wait
   for the answers. Don't ask again for what they answered; use the defaults for what they skipped and say so.
3. **Restate the plan** in 3–4 lines, create the reel folder with `scripts/new_reel.sh <folder> <length>`, and
   write the answers into its `PROGRESS.md`.
4. **Branch on what they have** (`references/start_questions.md`, "After the answers"):
   - topic only → write the script (`references/script_writing.md`), get an OK, ask them to record it;
   - a script → check it and suggest fixes, then ask them to record it;
   - a voice-over → convert it into the reel and continue with Workflow step 2 below.
5. From here follow **§4 Workflow**. After every step, tick it in `PROGRESS.md` and write what you are waiting for
   under "Waiting on the user". Stop and wait at each user step: script OK, recording, beat sheet OK, missing
   images, music preview, review notes, "render".

**`/meanwhile-mayank-style-reels continue`**: ask for the reel folder if it isn't clear, read its `PROGRESS.md`,
re-run the setup check quickly (silently if READY), say in two lines where it stands, and carry on from the
first unticked step.

**What is in this skill**

| Path | What it is | When to open it |
|---|---|---|
| `GUIDE.md` | The same workflow as a plain step-by-step guide for the user (what the user does, what Claude does) | When the user asks how the skill works |
| `examples/chai_v4/` | The approved V4 chai demo: full `index.html`, images, SFX, silent voice + music placeholders, beat sheet, image prompts | Before building: copy moves from it |
| `templates/starter/` | A clean 10 s composition with every helper used once (via `scripts/new_reel.sh`) | Start of every new reel |
| `templates/*_TEMPLATE.md` | Script, beat sheet, image-prompt list and progress checklist (copied in by `new_reel.sh`) | Start, then workflow steps 3–4 |
| `references/start_questions.md` | The one message of start questions, and what to do with each answer | `start` |
| `references/script_writing.md` | How to write or check the script: length → words, the 6 steps, the ★ Fix line | When the user has no voice-over yet |
| `references/motion_vocabulary.md` | Every camera move, prop move and counter, with GSAP values | While writing the beat sheet and the timeline |
| `references/camera_to_explain.md` | Which camera move explains which kind of line (push = name it, travel = cause → effect, pull-back = how many…), rules, the `look`/`follow`/`shake`/`rack`/`depth` helpers | While filling the beat sheet's Camera column |
| `references/titles_overlay_worlds.md` | Title sizes, colours and entrance; notebook overlay; the background worlds | Titles and overlay |
| `references/sound_and_music.md` | SFX placement, levels, the dark → calm music switch | Sound |
| `references/threejs_guide.md` | Seek-safe Three.js (`v0.187.0`) 3D studio engine, built-in presets (`globe`, `bar_chart`, `atom_molecule`, `virus_cell`, `shield_badge`, `coin_stack`, `pill_capsule`), and HyperFrames determinism rules | When adding real 3D WebGL objects or lighting |
| `references/mistakes_and_layout.md` | The user's 5 review notes, layout rules, every mistake already made once | **Before building and again before showing** |
| `references/reference_reels.md` | What each of the 12 reference reels teaches, and where to look | When you need an idea for a beat |
| `references/style_analysis.md`, `reference_gaps.md` | The first study of the style, and why the slideshow version failed | Background reading |
| `assets/library/` | **Every plate and prop already made** (10 plates, 21 cut-out props, 7 old baked scenes, 24 uncut originals) with `CATALOG.md` and preview sheets | Workflow step 4, before asking for any image |
| `scripts/` | `win_pipeline.py` (native Windows check/new/vo-master/transcribe/cutout/music-bed/loudnorm/audio-remix/contact-sheet), `asset_vault.py`, `build_reel.py`, `cutout.py` (`BiRefNet-V2-DIS5K` batch GPU), `fit_titles.py` (`--font khand`), `prep_plate.py`, `qc_motion.py`, `library_preview.py`, plus `.sh` scripts | At their workflow step |
| `assets/` | Anton font (OFL), grain, 4 world plates, 8 SFX made in code (`scripts/make_sfx.sh`), no music: the user brings their own (licences: `assets/LICENSES.md`) | Copied in by `new_reel.sh` |

---

## 1. The three rules (why the first attempt failed and V4 passed)

The first attempt was 7 still pictures with a slow zoom: it played like a slideshow. The reference reels are
**small sets where objects and the camera move on every phrase.** So:

1. **A scene is layers, never one image.** A *plate* (empty background, nothing in the top 30%, ideally bigger
   than the frame so the camera can travel), *props* (each object generated alone on flat grey, then cut out
   into a transparent PNG), and *states* (the same plate or prop with one thing changed: lit/dead coal,
   open/closed padlock, plain/red map). Moving separate layers is what makes it feel physical.
2. **Something in the picture changes every 2 seconds or less.** A prop lands, a state swaps, a hand acts, a
   fill spreads, a counter rolls, the camera reframes. A slow zoom alone is not a beat.
3. **The camera is alive.** Every scene sits in a `.cam` wrapper that always drifts (1.00 → 1.05) and makes at
   least one deliberate move (punch-in, reframe, whip, tilt, zoom-through). Shots join by a camera move or an
   object that carries across the cut, rarely by a plain cut, never by a crossfade.
   **And the camera explains:** each deliberate move goes to what the voice names, on that word (push in on
   "tannin", ride the arrow from cause to effect, pull back on "57% log", shake on "lock").
   Plan it per phrase as `move → target (on "word")` with `references/camera_to_explain.md`.

**Motion gate:** `"$MMPY" scripts/qc_motion.py out.mp4` must PASS (median picture motion per 2 s >= **8.0** with the
title zone ignored, <= **3%** still windows — upgraded from `6.0 / 5%` after 18-Short telemetry review showed strong
retention reels scoring `8.9–12.8`, whereas `6.0–6.7` reels felt flat). The gate catches a slideshow; rules 1–3 and the review still apply.

## 2. Pacing

| | Reference (per 40 s) | Rule |
|---|---|---|
| New set or camera framing | 12–13 | one every ~3 s |
| Title pairs | 9–15 | one pair per spoken phrase |
| Longest time with no picture change | ~1.5 s | ≤ 2 s |
| Hook | **Zero-Empty Frame 0 + 3 quick beats inside 4 s** | Main prop (`snap` or 3D `instantFrame0`) + Title L1 & L2 **visible at `t = 0.00 s`** (`instant: true`), followed by 2 rapid moves/reveals |

Clear the title (0.12 s fade) just before a transition; the next Line 1 comes 0.1–0.3 s after the new shot settles.

## 3. The look in one screen (details in `references/titles_overlay_worlds.md`)

- **Titles:** Anton, top-left at x = 97 px, cap top y ≈ 280 px. Line 1 = 92 px warm cream. Line 2 = 140 px,
  a vertical gradient with a glow of the same hue: pink (danger / big number), peach (story / time / place),
  gold (question / fact), cyan (science), violet (brain / calm), lime (the fix). Line 2 rises from a mask,
  blurred → sharp, on the stressed word. 2–4 words per line, Hinglish fine, never subtitles. Each line must fit
  in 80% of the width: `scripts/fit_titles.py`.
- **Notebook overlay on every frame:** a strong top vignette, soft fold crease at x = 62.5%, 7 punched holes at
  x = 4%, grain at 7%. Copy the `#vig` + `#overlay` block from the starter; don't redraw it.
- **Worlds:** mustard notebook paper (with faint ruled lines), walnut desk, jewel-tone biology (emerald,
  burgundy, indigo, teal), story sets (room, bed from above, window, street at dusk), real people only from
  behind, from above or hands only.
- **Numbers are objects:** a cream split-flap plate with a red double border and a red unit printed on it, or a
  brass date plate; a fact gets a pinned cream evidence card with real serif text and its real source.

---

## 4. Workflow

Everything is free and local. Run scripts from the skill folder (paths below are relative to it).

1. **Start the reel** (done by `start`, §0). `scripts/new_reel.sh <reel_folder> <seconds>` or `win_pipeline.py new <reel_folder> --audio <path>` copies the starter templates and runs `vo-master` (trims opening/trailing dead air to `0.00 s` and levels speech to `-12.0 LUFS` for outdoor mobile clarity). Never reuse an old folder: each attempt is a new `_vN`. Preserve the creator's natural reel duration — do not artificially shorten content.
2. **Voice first.** `scripts/transcribe.sh` / `win_pipeline.py transcribe` writes `words.tsv` (start, end, word). Find the pauses between phrases; they are the beat boundaries. If any word spans `> 1.5 s`, re-run that span.
3. **Beat sheet before any image** (`BEAT_SHEET.md`, one row per beat): time, spoken words, title L1 / L2 and colour, set, what moves, camera (`move → target (on "word")`), SFX, and rest box (`x, y, width`). Plan an **instant Frame-0 visual + bold L1/L2 title at `0.00 s`** (for mute Shorts scrollers), insert **mid-video re-hooks every `8–12 s`**, mark **★ Music Switch** on the first Fix line, and keep the closing subscribe card compact (`1.5–2 s` over final payoff — Zero-Drop Ending). Show the beat sheet and wait for an OK before making images.
4. **Images & SFX: Persistent Asset Vault first, then Pixabay (`https://pixabay.com/`), AI last.**
   - **Step 4a (User Vault First):** Ask the user where their central Asset Vault lives (default `H:\mm_assets_vault`, based on their available storage) if not confirmed in this chat yet. Inspect `<vault>/ASSET_VAULT_CATALOG.md`, `asset_catalog.json`, and `_preview_vault_*.jpg` via `scripts/asset_vault.py list --vault <vault>`, AND inspect `assets/library/_preview_props.jpg`, `_preview_plates.jpg`, and `CATALOG.md`. Copy matching PNGs/backdrops/SFX cleanly (`asset_vault.py use ...`) before looking externally.
    - **Step 4b (Zero-Key Free Stock & Pixabay Before AI):** For every missing PNG cut-out or SFX, FIRST run `scripts/asset_vault.py fetch-free "<query>" --kind png|sfx --limit 6` (downloads CC0/Public-Domain transparent Wikimedia SVG->PNGs and audio with zero API key, plus queries `PIXABAY_API_KEY` if set and prints `https://pixabay.com/` browser search URLs). Check approved picks with the user, download via `--download 0 --vault <vault>`, and register them immediately.
    - **Step 4c (Three.js 3D Studio Presets Before AI):** Whenever a scene needs a spinning globe, 3D bar chart, molecule/atom, virus sphere, shield badge, stacking coins, or capsule bottle, prefer built-in seek-safe **Three.js (`v0.187.0`)** 3D WebGL scenes (`"three3d"` in `reel_plan.json`, documented in `references/threejs_guide.md`) before calling AI image generators — zero image-gen credits and real 3D PBR lighting + ground shadows.
    - **Step 4d (AI / Code Fallback, Mandatory GPU `BiRefNet` Batch Cutout & Auto-Sync):** Only run AI image generators when neither the Vault, free stock, nor Three.js covers the object. Run `scripts/prep_plate.py` (`1080x1920`). For ALL props (including objects with enclosed holes/handles/cords/people), **always run local CUDA `BiRefNet-V2-DIS5K` (`not-lain/background-removal`, cached offline on `H:\mm_models\hf_cache`) FIRST in `--all` batch mode**: `win_pipeline.py cutout <in_dir> <out_dir> --all --check` (or `python scripts/cutout.py <in_dir> <out_dir> --all --check`, defaults to `--mode auto` -> `[birefnet]`, `~0.4 s`/prop with zero manual BFS flood-fill patches). **Do NOT default to `--mode color`!** Only pass `--mode color` on an individual flat pale wooden tray or paper map if `[birefnet]` erased interior pale areas. Finish with `scripts/asset_vault.py sync-reel <reel_dir> --vault <vault>` (strips `P1_`/`B5_` prefixes, avoids MD5 duplicates, and auto-rebuilds `_preview_vault_*.jpg`).
5. **Build** `index.html` (1080x1920, 30 fps) from the beat sheet — **prefer writing a compact `2-3 KB` `reel_plan.json` and generating `index.html` with `scripts/build_reel.py build <reel> --vault <vault>`** (auto-validates titles, resolves vault assets, eliminates duplicate-media lint warnings, and adds soft `.pw-shadow` contact shadows), or customize directly from `templates/starter/index.html` + `examples/chai_v4/index.html`. Layer order inside a scene: plate → back props → `.pw-shadow` contact shadows → front props → hands → particles. Above all scenes: `#vig`, titles, `#overlay`. All randomness seeded. Before finalizing, reread `references/mistakes_and_layout.md`.
6. **Music bed (MANDATORY unless source WAV already carries baked-in `-music-10p`).** Check `H:\mm_assets_vault\music\`
   for `bgm_dark.mp3` + `bgm_calm.mp3` (or user-supplied dark/calm tracks) and run `win_pipeline.py music-bed` / `scripts/music_bed.sh <dark> <calm> <reel>/assets/audio/voiceover.mp3 <switch_s> <length_s> <reel>/assets/audio/bgm_mix.wav` (ducked `-22 to -26 dB` under voice; check the calm track's first 10 s for a quiet intro and pass its beat as CALM_START). **Do not silently ship dry voiceover + quiet SFX**: if both vault music and user music are missing, ask the user for two royalty-free tracks before rendering. Keep tactile SFX at **`0.12–0.16`** (not `0.06–0.08`). Add `<audio id="bgm" src="assets/audio/bgm_mix.wav" … data-volume="1.0">`. Send `_preview.mp3` so the user can hear the music mix.
7. **Hook Gate & Selective Checks (before showing preview or rendering).**
   - `npx hyperframes lint` must report `0` errors (`0` warnings with `build_reel.py`).
   - **Mandatory Hook Gate (`0–3 s` Mute Scroller Test):** Run `npx hyperframes snapshot --at 0.0,0.25,1.20 --no-end` and inspect visually: Frame `0.0 s` MUST already display the hero prop (`snap` or 3D `instantFrame0`), full 2-line hook title (`instant: true`), and clear `hook_badge` if used — never empty paper!
   - After minor timecoded edits (`"at 1:02..."`), inspect only the changed second via `npx hyperframes snapshot --at <sec>` to save time; run full `npx hyperframes check --json > check.json` (UTF-8 `.hyperframes/artifacts/checks/*.json`) once right before final render.
   - Go through `references/mistakes_and_layout.md` item by item.
8. **Review, then render once + Post-Render YouTube Launch Pack.** Open the live preview for the user: VideoHub `hub_live` if its tools are
   available (AST_BTS, §6), otherwise `npx hyperframes preview` in the reel folder (it opens in the browser; tell
   the user to write notes as "at 0:12, …"). Wait for notes, fix them in code, mark them done. Render only when the user asks. Then:
   `"$MMPY" scripts/qc_motion.py <render>.mp4` (must PASS), `scripts/contact_sheet.sh <render>.mp4` (or `win_pipeline.py contact-sheet`), and `win_pipeline.py loudnorm <render>.mp4 <final>.mp4` (`-12.0 LUFS` / `-1.0 dBTP` for clear outdoor mobile Shorts playback, with mastered VO `vo-master` and SFX at `0.10–0.16`). For post-render audio/SFX level adjustments without changing video frames, use `win_pipeline.py audio-remix <reel_dir> <render>.mp4 <final>.mp4` (`~5 s`, `-c:v copy`).
   - **Mandatory Post-Render Launch Pack (`e5cdc125` Telemetry Standard):** Immediately after render + `asset_vault.py sync-reel`, research live web/Google Trends and deliver:
     1. **Title (standalone clean lines, zero labels/numbers):** `[Marathi Money/Family-Safety/Rule Hook + Number] | [English Search Keyword] #shorts` (`<= 85–90` chars, single lowercase viral-pattern tag `#shorts` + optional `#shorts #marathi` variant).
     2. **Description:** Search-friendly summary + official sources/disclaimers (keep citations out of Pinned Comment) + WhatsApp Family-Share trigger + **ALL hashtags strictly lowercase (`small letters`)**.
     3. **Best AI Thumbnail Generation Prompt:** Ready-to-paste vertical `9:16` dark high-contrast studio prompt with `2–3` focal elements, `3–5` safe-zone text words, and zero clutter (plus matching `0.00–0.25 s` Shorts cover frame cue).
     4. **Tags (`<= 500` chars):** Comma-separated English + spelling-variant + Devanagari Marathi + Romanized Marathi search terms, paired with a quick 1-keystroke Marathi `1 / 2` Pinned Comment Poll.

`source ~/.mm-reels/env.sh` puts Node 22 first for the HyperFrames CLI. Render locally only
(`npx hyperframes render --output <reel>/<topic>_v1.mp4 --fps 30` in the reel folder, or `hub_render` in AST_BTS), never in the cloud.

## 5. Facts and honesty

- Put a source card only on a number you can source, and quote the source exactly (V4: NFHS-5, "57.0% of women
  aged 15–49 in India are anaemic"). A number from the user's script with no study gets no card.
- Some reference hook shots are real footage (a foot splashing, water pouring). Without paid image-to-video,
  build them as layered cut-out actions or use a free stock clip, and tell the user it is not 1:1.
- The style is studied from another creator. Build original sets and words; never use their footage, images,
  titles or voice, and never present a reel as theirs.

## 6. In the AST_BTS project (Grow With AST)

- Reel folders go in the video's folder (`09_Videos/<ID_Name>/06_Edit/<reel>_vN/`), not inside the skill.
- Review: `hub_live({project: "<reel folder>"})`, then stop and ask the user to leave notes in VideoHub and
  press "Send to Claude". Notes: `hub_notes` → fix the code → `hub_note_update`. Render only on request with
  `hub_render({project, mode: "full"})`; HyperFrames projects need no render script. Copy the render into the
  delivery folder under a new `_vN` name.
- BiRefNet-V2-DIS5K runs locally on CUDA via `win_pipeline.py cutout` / `cutout.py` (`H:\mm_models\hf_cache`); legacy AST_BTS fallback `rembg` is at `07_Scripts/rembg_venv/bin/rembg`. Whisper model: `~/.whisper-models/ggml-large-v3-turbo-q5_0.bin`. More SFX and music: `02_Audio/Edit sound/`.
- Scripts follow `08_Styles/00_SCRIPT_RULES.md` (Pain → Poke → Fix → Payoff → Recap → CTA). The music switch sits on the first Fix line.
- `.hyperframes/credit-limit.json` stays `{"credits": 0}`; `media-use` only with `--local-only`. No captions unless asked.

---

## 7. Production & Telemetry Guardrails (Dec 2026 — 18-Short Telemetry Calibration)

Apply these overrides whenever building Reels/Shorts for **Marathi Factopedia** (calibrated from 18 uploaded Shorts):

1. **Tight `0–4 s` 3-Action Hook & `> 58 s` Runtime Alert (`Phase 1`):**
   - Trim opening hook gaps aggressively to `0.10–0.14 s`, deliver **3 distinct prop/camera actions in the first 4 s** with instant Frame-0 hero visuals + bold `Khand-Bold` 2-line title by `0.00–0.05 s`, and do not let `S1` drag to `7–8 s`.
   - If `clean_vo > 58.0 s`, stop at Phase 1 Gate and ask the user whether to trim filler lines or explicitly keep full duration (`<= 61 s` averaged `70.6%` APV vs `49.2%` at `62–80 s`).
2. **NO Full-Screen `S2` Subscribe Scene Interrupt:**
   - Do not cut away to a separate `2 s` `walnut_desk_top.jpg` phone-mockup scene for `"subscribe"`, which broke `7–9 s` retention (`63.06% -> 58.53%`).
   - Instead, render the `1.0–1.2 s` early subscribe beat as a **compact floating pill/badge overlay directly over active story visuals** so Fact #1 starts by `5.0–5.5 s`.
3. **Audio QA Hard-Stop Gate (`Phase 1`, Zero Leaked Errors):**
   - Cut every spoken retake/false start before Phase 2.
   - If a spoken line reverses a fact (fact-flip), trigger a **HARD STOP** and ask the user for a 1-line re-record before building visuals.
   - For mispronounced technical terms, surface a clear corrected on-screen authoritative badge (`SATURATED FAT`, `FSSAI`, `OMBUDSMAN`) if the user skips re-recording.
4. **Audio Mix, Bitrate & GPU Batch Cutout (`Phase 2–3`):**
   - Enforce **GPU `BiRefNet-V2-DIS5K` batch cutout** (`win_pipeline.py cutout <in_dir> <out_dir> --all --check` / `cutout.py --all`) instead of `--mode color` + manual grey-pocket flood-fills (`--mode color` only if BiRefNet thins a flat pale tray/map).
   - Enforce **Dark -> Calm BGM** (`H:\mm_assets_vault\music\bgm_dark.mp3` + `bgm_calm.mp3`, ducked `-22 to -26 dB`, skipped only for `-music-10p`), **SFX `0.12–0.16`**, **`-12.0 LUFS / -1.0 to -1.5 dBTP`**, **`16–20 Mbps` H.264**, and `qc_motion.py` **`median/2s >= 8.0`** / **`still <= 3%`**.
5. **Post-Render YouTube Launch Pack Standards (`e5cdc125` Calibration):**
   - **Title Options:** Standalone clean lines with zero labels/numbers and viral tag format (`[Marathi Hook + Number] | [English Keyword] #shorts`, plus optional `#shorts #marathi` variant), core hook in `45–55` chars, total `<= 85–90` chars.
   - **Description:** High-search summary + official sources/disclaimers (keep citations out of Pinned Comment) + WhatsApp share nudge + **ALL hashtags strictly lowercase (`small letters`)**.
   - **Best AI Thumbnail Prompt:** Full copy-paste `9:16` dark high-contrast studio prompt with `2–3` focal objects, `3–5` safe-zone overlay words, zero clutter + `0.20 s` frame cue.
   - **Tags (`<= 500` chars):** Comma-separated English, spelling variants, Devanagari Marathi & Romanized Marathi searches.
   - **Pinned Comment & Publish Guard:** Copy-paste 1-keystroke `1 / 2` Marathi Poll in Pinned Comment + `[PUBLISH GUARD]` warning for any corrected claims.
