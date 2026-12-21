# MM-Reels Future Workflow SOP & Master Handoff Guide

## 1. Purpose & New-Chat Startup Protocol (For the AI Agent)

When the user starts a fresh conversation by providing:
1. The `mm-reels` repository folder or ZIP (`mm-reels.zip`), and
2. This SOP file (`MM_REELS_WORKFLOW_SOP.md`),

follow this exact startup sequence immediately:
1. Extract `mm-reels.zip` into the active workspace (if zipped) and read:
   - `.claude/skills/meanwhile-mayank-style-reels/SKILL.md`
   - `.claude/skills/meanwhile-mayank-style-reels/scripts/win_pipeline.py`
   - `.claude/skills/meanwhile-mayank-style-reels/assets/library/CATALOG.md`
2. Silently run the environment check:
   ```powershell
   python .claude/skills/meanwhile-mayank-style-reels/scripts/win_pipeline.py check
   ```
   Report missing items only if a required tool fails.
3. Immediately greet the user (in Marathi, per user language rules) and ask **both**:
   - **Storage Location for Persistent Asset Vault:** Where should reusable PNGs, backdrops, and Sound Effects be read from and saved across future chats based on their storage (check existing `H:\mm_assets_vault` or ask for their preferred folder path), so previously created/downloaded assets never need to be recreated?
   - **Reel Inputs:** Ask for their voice-over audio file and written script so work can begin right away, while also confirming mixed Marathi+English titles (or English-only), ending channel screenshot, or custom BGM tracks.

---

## 2. Division of Work: AI vs. User (End-to-End Flow)

| Phase | What the AI Does | What the User Does |
|---|---|---|
| **1. Input, Vault Setup & Transcription** | Checks available drives and asks user for their **Persistent Asset Vault** location (default `H:\mm_assets_vault`), inspects `<vault>\ASSET_VAULT_CATALOG.md`, runs `win_pipeline.py new` (creates `<reel>_v1`, trims opening/trailing dead air to `0.00 s` and masters VO via `vo-master` to `-12.0 LUFS` outdoor clarity without cutting speech length), and runs `win_pipeline.py transcribe --lang mr --script <ref>` on CUDA GPU. | Confirms the Asset Vault storage folder and provides the voice-over audio file + written script (plus optional channel screenshot or BGM paths). |
| **2. Fact Check, Hook & Beat Sheet** | Verifies any statistics/govt schemes via web search, frames the opening `2–3 s` (`6–9` words) as a direct daily-life warning/question/fact with zero intro buildup, adds mid-video re-hooks every `8–12 s` (preserving natural topic/audio duration), plans **Zero-Empty Frame 0** (`snap` / 3D `instantFrame0` + instant L1/L2 title at `0.00 s` + compact `1.5–2 s` Zero-Drop Subscribe overlay), measures all titles via `fit_titles.py --font khand` (`<= 862 px`), and presents the plan. | Reviews the Beat Sheet plan and approves or requests changes. |
| **3. Visual Assets, 3D & SFX (Vault -> Free/Pixabay -> Three.js -> AI)** | **1st:** Searches `<vault>\ASSET_VAULT_CATALOG.md` (`asset_vault.py list`) and `assets/library/`. **2nd:** Searches `asset_vault.py fetch-free` (zero-key Wikimedia SVG->PNG/audio + optional Pixabay API/URLs). **3rd:** Uses bundled **Three.js (`assets/vendor/three/mm_three.js`)** tactile 3D WebGL presets (`globe`, `bar_chart`, `atom_molecule`, `virus_cell`, `shield_badge`, `coin_stack`, `pill_capsule`) cleanly inside `reel_plan.json`. **4th:** Generates custom props with AI only when needed, runs `win_pipeline.py cutout <in_dir> <out_dir> --all --check` (local GPU **BiRefNet-V2-DIS5K**, `~0.4 s`/prop), then runs `asset_vault.py sync-reel`. | Picks/approves free-stock/Pixabay PNGs/SFX, 3D concepts, or shares custom photos/screenshots. |
| **4. JSON Factory Build, Hook Gate & Localhost Preview** | Writes a compact `2-3 KB` `reel_plan.json` and runs `scripts/build_reel.py build <reel> --vault <vault>` to generate lint-clean `index.html` in `1 s` (auto-validating titles via `fit_titles.py`, auto-copying vault assets, grounded `.pw-shadow` shadows, `0` duplicate-media lint warnings). Runs **Mandatory Hook Gate (`npx hyperframes snapshot --at 0.0,0.25,1.20 --no-end`)** verifying Frame `0.00 s` looks thumb-stopping even on mute before starting `localhost:3002` preview. **Does NOT render yet.** | Watches the entire reel live in the browser at `http://localhost:3002/#project/<reel_name>` (audio + visuals synced). |
| **5. Timecoded Review & Selective Checks** | Applies requested visual, photo, screenshot, or title tweaks cleanly (`reel_plan.json` -> `build_reel.py` or direct edit), runs selective `npx hyperframes snapshot --at <sec>` on changed timestamps only (re-running full `check` once before final render). | Gives timecoded review notes (e.g., `"at 1:02 show this hospital photo"`, `"at the end add subscribe screenshot"`) and finally says **"render"**. |
| **6. Final Render, Fast Audio-Remix & Mastering** | Renders MP4 once (`npx hyperframes render --output renders/<reel>_raw.mp4 --fps 30`), passes `qc_motion.py`, masters audio (`win_pipeline.py loudnorm`, `-12.0 LUFS` / `-1.0 dBTP`), and uses `win_pipeline.py audio-remix` (`~5 s`, `-c:v copy`) for any later Voice/SFX volume tweaks. Inspects final 1-fps contact sheets and runs `asset_vault.py sync-reel` so new assets enter `<vault>` permanently. | Approves the final mastered `renders/<reel>.mp4`. |
| **7. Post-Render YouTube Launch Pack & Cadence Plan (Mandatory)** | Researches live web/Google Trends and applies the 18-Short telemetry learnings (`e5cdc125`), delivering **4 copy-ready upload assets + Pinned Poll**: (1) **Title** — clean standalone lines without `"Option:"`/numbers, matching the proven viral hook + English keyword + lowercase `#shorts` tag (`#shorts #marathi` variant optional for bilingual discovery), (2) **Description** — high-search Marathi+English summary + official sources/disclaimers (never in Pinned Comment) + WhatsApp Share nudge + **all hashtags strictly lowercase**, (3) **Best AI Thumbnail Generation Prompt** (9:16 dark high-contrast studio prompt + `3-5` safe-zone text words + `0.20 s` frame tip), (4) **Tags** (`<= 500` chars mixing English, Devanagari Marathi & Romanized Marathi searches), plus a copy-paste **`1 = Yes / 2 = No` Marathi Pinned Poll** and `2-3` daily-life follow-up topics. | Pastes the verified Title, Description, Thumbnail prompt output, Tags, and Pinned Poll into YouTube Studio alongside `renders/<reel>.mp4`. |

---

## 3. Performance & Compatibility Upgrades Built Into This `mm-reels` Package

To eliminate every bottleneck encountered during the first build on native Windows, the following upgrades are already inside `mm-reels`:

1. **Native Windows Pipeline (`scripts/win_pipeline.py`) — No WSL2 Required:**
   - Replaces the `zsh`/`bc`-only shell scripts (`check_setup.sh`, `new_reel.sh`, `transcribe.sh`, `music_bed.sh`, `loudnorm.sh`, `contact_sheet.sh`) with one cross-platform Python CLI:
     - `win_pipeline.py check` — verifies `ffmpeg`, `ffprobe`, `node`, `npx`, `PIL`, `numpy`, `scipy`, CUDA `torch` + `torchvision` + `transformers` + `timm` + `einops` + `kornia`, and cached `BiRefNet-V2-DIS5K` (`H:\mm_models\hf_cache`).
     - `win_pipeline.py new <dir> --audio <path>` — initializes the reel folder, converts audio, runs `vo-master` (trims leading/trailing dead air to `0.00 s`, `-12.0 LUFS` speech EQ/compression), and sets composition duration.
     - `win_pipeline.py vo-master <in> <out.mp3>` — standalone broadcast mobile speech mastering (`silenceremove` opening/ending trim, `highpass 85 Hz`, `2.8 kHz` presence boost, `3:1` compression, `-12.0 LUFS`). Pass `--no-trim` only if exact raw silence must be kept.
     - `win_pipeline.py transcribe <audio> <out_dir> --lang mr --script <file>` — runs silence-bounded `openai/whisper-medium` on CUDA GPU directly (`~30-45 s` for an 88 s track, producing `words.tsv` and `align.json`).
     - `win_pipeline.py cutout <src> <dst> [--all] [--mode auto|birefnet|rembg|color] [--prefix ...] [--check]` — runs local CUDA **`ZhengPeng7/BiRefNet-V2-DIS5K`** (from `not-lain/background-removal`, cached offline on `H:\mm_models\hf_cache`) via `--all` single-load batching (`~1.4 s` model load + `~0.4 s`/prop with RTX 4060 `bfloat16` autocast), falling back to `--mode rembg` or `--mode color` only for flat pale trays/maps.
     - `win_pipeline.py music-bed <dark> <calm> <vo> <switch_s> <end_s> <out.wav>` — builds the dark-to-calm sidechain-ducked BGM + preview MP3.
     - `win_pipeline.py loudnorm <in.mp4> <out.mp4>` — two-pass `-12.0 LUFS / -1.0 dBTP` outdoor-ready loudness mastering with `-c:v copy`.
     - `win_pipeline.py audio-remix <reel_dir> <in.mp4> <out.mp4>` — fast `~5 s` audio-only remix (`-c:v copy`) directly from HTML `<audio>` timings without re-rendering video frames.
     - `win_pipeline.py contact-sheet <video.mp4>` — generates `1 fps`, `10x4` review contact sheets.
2. **JSON-Driven Reel Factory, Zero-Empty Frame 0 Hook & Seek-Safe Three.js 3D (`scripts/build_reel.py` + `assets/vendor/three/mm_three.js`):**
   - Converts a compact `2-3 KB` `reel_plan.json` into a clean `index.html` (pre-validates Marathi/English line widths via `fit_titles.py`, auto-copies missing vault assets, grounded `.pw-shadow` contact shadows under props).
   - Enforces **Zero-Empty Frame 0 (`0.00 s` Hook Gate)** via `anim: "snap"`, `hook_badge` pill stamps (`top >= 610 px`), auto `instant: true` opening 2-line titles visible from `0.00 s`, Three.js `instantFrame0: true`, and `compact: true` Zero-Drop phone endings while preserving natural reel duration.
   - Supports local bundled **Three.js `v0.187.0`** (`three.module.min.js`, `three.core.min.js`, `mm_three.js`) with seek-safe `hf-seek` + `preserveDrawingBuffer: true` + three-point PBR studio shadows directly from `"three3d"` entries (`globe`, `bar_chart`, `atom_molecule`, `virus_cell`, `shield_badge`, `coin_stack`, `pill_capsule`, or `custom`).
3. **Zero-Key Free PNG/SFX Downloader & Auto-Synced Vault (`scripts/asset_vault.py`):**
   - Stores reusable PNGs (`51+`), backdrops (`17+`), and SFX (`8+`) inside `H:\mm_assets_vault` with `asset_catalog.json`, `ASSET_VAULT_CATALOG.md`, and `_preview_vault_*.jpg` (auto-rebuilt on every `register` / `sync-reel`).
   - `asset_vault.py fetch-free <query> --kind png|backdrop|sfx --download 0 --vault <vault>` pulls transparent Wikimedia SVG->PNGs/audio without any API key (plus supports `PIXABAY_API_KEY` and direct Pixabay browser links) before falling back to AI image generation.
   - `asset_vault.py sync-reel <reel_dir> --vault <vault>` performs MD5-deduplicated syncing and strips temporary `P1_`/`B5_` prefixes cleanly.
4. **Marathi + English Mixed Typography (`Khand-Bold.ttf` + `fit_titles.py --font khand`):**
   - `Khand-Bold.ttf` (`442` glyphs: `104` Devanagari + `52` Latin letters) is bundled in `assets/fonts/` and `templates/starter/assets/fonts/`.
   - `templates/starter/index.html` includes `.title.mr` (`letter-spacing: 0` so Devanagari conjuncts and vowel signs never break; `line-height: 1.16/1.18` and generous `.l2-mask` vertical padding so matras never clip under `background-clip: text` gradients), and sets outdoor-friendly subtle SFX default volumes (`0.10–0.16`).
   - `scripts/fit_titles.py --font khand` measures mixed Marathi+English lines accurately against the `862 px` frame limit.
5. **Expanded Reusable Asset Library (`27` Props, `14` Backdrops/Screens, `8` SFX):**
   - Added `hpv_virus_3d.png`, `vaccine_vial_amber.png`, `medical_syringe.png`, `uterus_cervix_3d.png`, `immune_shield_3d.png`, `india_map_paper_green.png`, `biology_burgundy.jpg`, and `immune_indigo.jpg` to `assets/library/` with updated `CATALOG.md` and `_preview_*.jpg` sheets, and mirrored everything plus `dushkal_v1`, `hospital_clinic.jpg`, and `marathi_factopedia_subscribe_screen.jpg` into `H:\mm_assets_vault` (`76` total indexed assets).
6. **Updated Agent Discovery (`AGENTS.md` / `GEMINI.md`):**
   - Points any AI agent (`Antigravity`, `Claude Code`, `Gemini CLI`, `Codex`) directly to `win_pipeline.py` (including GPU `cutout`), `asset_vault.py` (`H:\mm_assets_vault` default), `build_reel.py` + `threejs_guide.md`, Pixabay-first sourcing, `-12 LUFS` outdoor audio balance, and `SKILL.md`.
7. **Mandatory Post-Render YouTube Upload Launch Pack & Daily-Life Topic Cadence:**
   - Every final video delivery after saying `"render"` must include live web/Google Trends research + telemetry-calibrated regional audience psychology delivering **4 exact upload assets + Pinned Poll**:
     1. **Title:** Clean standalone copy-ready lines (zero `"Option:"` or numeric prefixes), `<= 85–90` chars (`45–55` chars core hook before `|`), structured as `[Personal Money/Family-Safety/Rule Hook + Concrete Number] | [English Search Keyword] #shorts` (single lowercase `#shorts` tag modeled on top viral Shorts, with optional `#shorts #marathi` variant for regional Shorts shelf boost).
     2. **Description:** High-intent searchable opening lines + concise actionable bullets + official sources, helplines, and eligibility disclaimers (placed in Description rather than Pinned Comment) + WhatsApp Family-Share prompt, ending with **all hashtags strictly in lowercase (`small letters`)** (`#shorts #marathi #marathifactopedia ...`).
     3. **Best AI Thumbnail Generation Prompt:** Full copy-paste prompt (4K vertical `9:16` dark high-contrast studio lighting, `2–3` crisp subjects/props, `3–5` large safe-zone overlay words avoiding bottom/right Shorts UI, plus best `0.00–0.25 s` Shorts cover frame note).
     4. **Tags (`<= 500` chars):** Comma-separated YouTube Studio tags mixing English search terms, common spelling variations, Devanagari Marathi, and Romanized Marathi typing queries.
     5. **Pinned Poll & Follow-Ups:** 1-keystroke Marathi `1 / 2` poll (never policy disclaimers in Pinned Comment) + `2–3` daily-life/utility follow-up ideas on a consistent upload schedule.

---

## 4. Reference Case Study: How `hpv_vaccine_v1` Was Built

1. **Setup & Transcription:** Cloned `mm-reels`, verified CUDA Whisper + HyperFrames `0.10.15` + Chrome + FFmpeg, converted `Timeline 13hpv.wav` (`87.63 s`), and aligned `18` phrases / `221` Marathi words.
2. **Beat Planning & Fact Verification:** Verified India's Feb 28, 2026 free HPV vaccination drive for 14-year-old girls via PIB/MoHFW, mapped `18` scenes (`sA`–`sR`) and `21` titles, and waited for user direction on images.
3. **Asset Creation:** Reused `11` library items; generated `P1_virus_hpv`, `P2_vaccine_vial`, `P3_syringe` (cut out cleanly via `cutout.py --mode color`); synthesized `B2_biology_burgundy`, `B5_immune_indigo`, `P4_uterus_cervix`, `P5_immune_shield`, and `india_map_paper_green` locally after image-gen quota hit cooldown.
4. **Live Localhost Review & Revisions:**
   - Started live preview at `http://localhost:3002/#project/hpv_vaccine_v1` before rendering.
   - User requested **Marathi Factopedia** YouTube screenshot at the closing Subscribe beat (`84.55–87.65 s`) -> added inside tactile phone frame with animated gold highlight halo on `Subscribed`.
   - User requested `pg2-hospital.jpg` at `1:02` -> downloaded locally as `hospital_clinic.jpg` and pinned in Scene M with `100% FREE` rubber stamp and zero title overlap.
   - User asked to test mixed Marathi + English titles on `00:00–00:09` first (opening question in Devanagari + English) -> verified `Khand-Bold.ttf` shaping & gradient rendering -> user approved -> converted all `21` titles.
5. **Final Render, Outdoor Audio Remaster & QC:** Rendered `30 fps`, passed `qc_motion.py`, upgraded VO mastering (`vo-master` opening/trailing trim + highpass + `2.8 kHz` presence + compression -> `-12.0 LUFS` sustained outdoor punch), dialed SFX down by ~65% (`0.10–0.16`), and normalized final output to `-12.0 LUFS` / `-1.0 dBTP`.
6. **Persistent Asset Vault Seeded:** Initialized `H:\mm_assets_vault` with `27` transparent PNGs, `14` backdrops/screens, `8` SFX, `asset_catalog.json`, `ASSET_VAULT_CATALOG.md`, and `_preview_vault_*.jpg` sheets (later expanded to `76` total indexed assets).
7. **YouTube Launch Pack:** Researched 2026 Maharashtra HPV vaccination search trends and parent/health-awareness psychology to generate high-CTR Thumbnail, Title, Description, and Tag packages for Marathi Factopedia.
