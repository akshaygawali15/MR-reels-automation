# MM Style Reels: AI agent skill

Make 9:16 tactile science / myth-buster reels (the "chai video" style) with an AI agent, free and local
(HyperFrames, BiRefNet-V2-DIS5K / rembg, whisper, ffmpeg). Works with **Claude, Gemini CLI, Antigravity, Codex** and any agent that
reads `AGENTS.md`. By Grow With AST.

## Where it runs (read this first)

The render needs Chrome, ffmpeg, Node 22 and Python, so it must run on a computer or a cloud Linux box. A phone can do the planning half only.

| Where | Planning (script, beats, image prompts) | Render | Tested |
|---|---|---|---|
| **Mac** + Claude desktop (Code tab) | yes | yes | **yes (main path)** |
| **Mac** + Gemini CLI / Antigravity | yes | yes | scripts tested; agent paths below not tested |
| **Windows**, via **WSL2 Ubuntu** | yes | yes | not tested, same scripts as Linux |
| **Windows native** (PowerShell) | yes | **yes** (via `scripts/win_pipeline.py`) | **yes (verified)** |
| **Linux** | yes | yes | not tested |
| **Claude phone app** → Code → this repo (cloud Linux) | yes | yes, slow first setup | see `steps.md` |
| **Gemini app on phone** | yes, with the Gem in `gemini-mobile/` | **no** | n/a |

## Key Enhancements (MR Reels Automation Fork)
- **Native Windows Pipeline (`scripts/win_pipeline.py`):** Zero-WSL2 workflow (`check`, `new`, `vo-master`, `transcribe` on CUDA Whisper, `music-bed`, `loudnorm`, `audio-remix`, `contact-sheet`).
- **JSON Reel Factory (`scripts/build_reel.py`):** Generates full `1080x1920` lint-clean HyperFrames compositions in `1 s` from a `2-3 KB` `reel_plan.json`, validating Marathi/English titles and pulling vault assets automatically.
- **Zero-Empty Frame 0 Hook & Zero-Opening-Silence Audio:** `vo-master` trims opening/trailing dead air cleanly to `0.00 s`, while `build_reel.py` supports instant `snap` props / `instantFrame0` 3D hero objects, `hook_badge` pills, full `0.00 s` 2-line titles, mid-video re-hooks, and compact Zero-Drop endings (preserving natural topic duration).
- **Seek-Safe Three.js 3D Studio (`assets/vendor/three/mm_three.js`):** Local **Three.js `v0.187.0`** with deterministic `hf-seek` timing, PBR studio lighting, `ShadowMaterial` cast shadows onto paper/desk backdrops, and 7 built-in presets (`globe`, `bar_chart`, `atom_molecule`, `virus_cell`, `shield_badge`, `coin_stack`, `pill_capsule`).
- **5-Second Audio Remix (`win_pipeline.py audio-remix`):** Remixes Voice/SFX/BGM changes directly onto rendered MP4 (`-c:v copy`) without re-rendering video frames.
- **Outdoor YouTube Shorts Audio Balance:** `vo-master` applies highpass, presence EQ (`2.8 kHz`), compression, and `-12.0 LUFS` loudness; SFX stay subtle (`0.10–0.16`) and final renders master to `-12.0 LUFS / -1.0 dBTP`.
- **Mixed Marathi + English Titles:** Bundled `Khand-Bold.ttf` (`442` Devanagari + Latin glyphs), `.title.mr` CSS, and `fit_titles.py --font khand`.
- **Persistent Asset Vault & Free/Pixabay Downloader (`scripts/asset_vault.py`):** Stores reusable PNGs, backdrops, and SFX in a user-selected directory (e.g. `H:\mm_assets_vault`) with auto-rebuilt previews, `sync-reel` MD5 deduplication, zero-key Wikimedia SVG->PNG/audio download (`fetch-free`), and optional `PIXABAY_API_KEY`.
- **Full Agent SOP (`MM_REELS_WORKFLOW_SOP.md`):** Step-by-step new-chat startup protocol including mandatory post-render YouTube Launch Pack (viral-tagged clean Titles, Description with all-lowercase hashtags, Best AI Thumbnail Prompt, bilingual Tags, and `1/2` Pinned Poll).

## Install

**Fastest (any agent):** open this repo folder in your agent. `AGENTS.md` / `GEMINI.md` tell it to use the skill.

**Install once for everywhere** (copies to `~/.claude/skills`, `~/.gemini/skills`, `~/.gemini/antigravity/skills`):
```bash
./install.sh            # Mac / Linux / WSL2 (or: ./install.sh gemini)
```
```powershell
.\install.ps1           # Windows PowerShell
```
Skill folder names synced by `.\install.ps1`: Claude `~/.claude/skills/`, Gemini CLI `~/.gemini/skills/`, Antigravity `~/.gemini/antigravity/skills/` and `~/.gemini/config/skills/` (global), or `.agent/skills/` (per project). If your agent looks elsewhere, copy `.claude/skills/meanwhile-mayank-style-reels/` to that folder.

## Use it
1. Open the repo (or any project, after `install`) in your agent.
2. Type `/meanwhile-mayank-style-reels start` (if the agent has no slash commands, say: "use the meanwhile-mayank-style-reels skill, start").
3. It checks your setup, **asks before installing**, then asks all the reel questions at once.
   `continue` resumes a reel from its `PROGRESS.md`.

## Windows: one-time WSL2 setup
Admin PowerShell: `wsl --install -d Ubuntu`, restart, open **Ubuntu**, then:
```bash
sudo apt update && sudo apt install -y zsh git
git clone https://github.com/growithAST/mm-reels && cd mm-reels
```
Run your agent (Gemini CLI, Claude Code, Antigravity's WSL remote) inside that folder. Your Windows files are at `/mnt/c/Users/<you>/`.
The first `check_setup.sh --install` builds whisper.cpp (5-10 min) and asks for your sudo password.

## Phone
- **Claude app → Code**: cloud session, see `steps.md` (Hinglish).
- **Gemini app**: build the free "MM Reel Planner" Gem from `gemini-mobile/GEM_INSTRUCTIONS.md`, plan the reel on the phone, render on a computer.

The skill lives in `.claude/skills/meanwhile-mayank-style-reels/` (start with its `GUIDE.md`). Phone / computer steps in Hinglish: `steps.md`.

---
**Note:** this skill recreates a *style* of reel inspired by Meanwhile Mayank's science reels. It is not affiliated
with or endorsed by Meanwhile Mayank, and it contains no content from his videos: all images are our own,
all sounds are made in code, and you bring your own topic, voice and music.
