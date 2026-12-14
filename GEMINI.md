# Agent instructions (Antigravity, Codex, Gemini CLI, any agent that reads GEMINI.md)

This repo holds one skill: `.claude/skills/meanwhile-mayank-style-reels/`.
When the user starts a session with this repo (or provides its ZIP + `MM_REELS_WORKFLOW_SOP.md`), or types `start` / `continue`:

1. Read `.claude/skills/meanwhile-mayank-style-reels/SKILL.md` and `MM_REELS_WORKFLOW_SOP.md` (if provided) and follow them strictly.
2. **Always ask the user first where their persistent reusable Asset Vault should live** (based on their storage drives; recommended/seeded vault: `H:\mm_assets_vault`), read `<vault>\ASSET_VAULT_CATALOG.md` / `asset_catalog.json` before creating any image or SFX, and search **Pixabay (`https://pixabay.com/`)** / free stock via `scripts/asset_vault.py pixabay` before falling back to AI image generation.
3. **Fast, low-credit workflow tools (use on Windows):**
   - `python .claude/skills/meanwhile-mayank-style-reels/scripts/win_pipeline.py` (`check`, `new`, `vo-master`, `transcribe`, `music-bed`, `loudnorm`, `audio-remix`, `contact-sheet`)
   - `python .claude/skills/meanwhile-mayank-style-reels/scripts/asset_vault.py` (`init`, `list`, `register`, `normalize-names`, `sync-reel`, `use`, `fetch-free`, `pixabay`, `previews`)
   - `python .claude/skills/meanwhile-mayank-style-reels/scripts/build_reel.py` (`init-plan [--with-3d]`, `build` from compact `reel_plan.json` -> `index.html` with `0` lint errors, `fit_titles.py` validation, and optional local **Three.js `v0.187.0`** deterministic 3D scenes via `references/threejs_guide.md`)
   - `npx hyperframes lint / snapshot --at <sec> / preview / check / render` (use selective `--at` snapshots during edits; reserve full `check` for pre-render).
4. **Audio balance for outdoor YouTube Shorts clarity:** master voiceover (`vo-master` at `-12.0 LUFS` compression + presence EQ), keep SFX subtle at `0.10–0.16`, and normalize final MP4 via `win_pipeline.py loudnorm` to `-12.0 LUFS / -1.0 dBTP`.
5. Mixed Marathi + English titles are supported via bundled `assets/fonts/Khand-Bold.ttf` and `.title.mr` CSS in `templates/starter/index.html`.
6. Free and local only: no paid credits, no cloud render, no generated voices.
