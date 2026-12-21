# Agent instructions (Antigravity, Codex, Gemini CLI, any agent that reads AGENTS.md)

This repo holds one skill: `.claude/skills/meanwhile-mayank-style-reels/`.
When the user starts a session with this repo (or provides its ZIP + `MM_REELS_WORKFLOW_SOP.md`), or types `start` / `continue`:

1. Read `.claude/skills/meanwhile-mayank-style-reels/SKILL.md` and `MM_REELS_WORKFLOW_SOP.md` (if provided) and follow them strictly.
2. **Always ask the user first where their persistent reusable Asset Vault should live** (based on their storage drives; recommended/seeded vault: `H:\mm_assets_vault`), read `<vault>\ASSET_VAULT_CATALOG.md` / `asset_catalog.json` before creating any image or SFX, and search **Pixabay (`https://pixabay.com/`)** / free stock via `scripts/asset_vault.py pixabay` before falling back to AI image generation.
3. **Fast, low-credit workflow tools (use on Windows):**
   - `python .claude/skills/meanwhile-mayank-style-reels/scripts/win_pipeline.py` (`check`, `new`, `vo-master`, `transcribe`, `cutout`, `music-bed`, `loudnorm`, `audio-remix`, `contact-sheet`) — `cutout` runs local CUDA **BiRefNet-V2-DIS5K** (`ZhengPeng7/BiRefNet-V2-DIS5K`, cached in `H:\mm_models\hf_cache`) via `--all` batch mode (`~0.4 s`/prop after initial load, `--mode color` fallback for pale flat sheets)
   - `python .claude/skills/meanwhile-mayank-style-reels/scripts/asset_vault.py` (`init`, `list`, `register`, `normalize-names`, `sync-reel`, `use`, `fetch-free`, `pixabay`, `previews`)
   - `python .claude/skills/meanwhile-mayank-style-reels/scripts/build_reel.py` (`init-plan [--with-3d]`, `build` from compact `reel_plan.json` -> `index.html` with `0` lint errors, `fit_titles.py` validation, and optional local **Three.js `v0.187.0`** deterministic 3D scenes via `references/threejs_guide.md`)
   - `npx hyperframes lint / snapshot --at <sec> / preview / check / render` (use selective `--at` snapshots during edits; reserve full `check` for pre-render).
4. **Shorts Stay-Rate & Hook Gate (preserve natural reel duration — never artificially shorten length):**
   - Enforce **Zero-Empty Frame 0**: hero prop (`snap` or Three.js `instantFrame0`) + full 2-line title (`instant: true`) + optional `hook_badge` visible at `0.00 s`, backed by `vo-master` leading silence trim so speech starts at `0.00 s`.
   - Open scripts in the first `2–3 s` with a daily-life/utility warning, shocking fact, or direct question, insert mid-video re-hooks every `8–12 s`, and use compact `1.5–2 s` Zero-Drop Subscribe endings. Verify `npx hyperframes snapshot --at 0.0,0.25,1.20 --no-end` before preview.
5. **Audio balance for outdoor YouTube Shorts clarity:** master voiceover (`vo-master` with opening silence trim + `-12.0 LUFS` compression + presence EQ), keep SFX subtle at `0.10–0.16`, and normalize final MP4 via `win_pipeline.py loudnorm` to `-12.0 LUFS / -1.0 dBTP`.
6. **Post-Render YouTube Launch Pack (mandatory whenever user says `render`):** output (a) clean standalone **Titles** without prefix labels using `[Marathi Hook + Number] | [English Keyword] #shorts` (single lowercase viral-style tag, optional `#shorts #marathi` variant), (b) **Description** with verified sources/disclaimers and **strictly all-lowercase hashtags**, (c) ready-to-paste **Best AI Thumbnail Generation Prompt** (`9:16` dark studio high-contrast, `3–5` safe-zone words), (d) **`<= 500`-char Tags** (English + Devanagari + Romanized Marathi), plus a `1 / 2` Pinned Poll.
7. Mixed Marathi + English titles are supported via bundled `assets/fonts/Khand-Bold.ttf` and `.title.mr` CSS in `templates/starter/index.html`.
8. Free and local only: no paid credits, no cloud render, no generated voices.
