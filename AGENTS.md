# Doki Doki Suikoden (PSP, ULJS00380) English translation

Read the translate-retro-game skill before ROM, text or QA work. `python tools/skill.py` prints the directory containing SKILL.md. Use `python -X utf8 tools/skill.py SCRIPT.py ...` for its scripts.

## Commands (run from repo root)
- English build: `python -X utf8 -m tools.disc` checks the source SHA-1 and writes `build/english.iso`. See [insertion](docs/re/insertion.md).
- Identity: `python -X utf8 build.py` writes `build/identity.iso`. Compare every byte with `python -X utf8 -m pytest -q tests/test_identity.py`.
- Check: `python -X utf8 tools/check.py` (enable on commit with `git config core.hooksPath tools/hooks`).
- Recon: `python -X utf8 tools/recon.py check` with pyeboot. See `docs/re/README.md` for the text map and graphics survey.
- Smoke: `python -X utf8 tools/smoke.py` boots the original. Pass the built ISO path explicitly to test changes.
- Marker: `python -X utf8 -m tools.marker check` builds the signed diagnostic ISO and checks [measured windows](docs/re/marker.md).
- Warp: `python -X utf8 tools/debug/scene_states.py regen tools/debug/scenes.tsv --resume`. See [scene names, viewer and limits](docs/re/debug.md). Never ask the user to play to a scene.
- Release: `python -X utf8 tools/release.py --version 1.0` (add `--force` for a repeat local verification). See [release](docs/re/release.md). Never publish or change visibility.
- Clean: `python -X utf8 tools/skill.py clean.py` lists rebuildable files after publication.

## Paths
- Original: `rom/Doki Doki Suikoden.iso` (gitignored, SHA-1 in `rom.sha1`). Savestates in `work/states/`, QA in `work/qa/`. Keep only four project-page images in `docs/screenshots/`.
- Emulator: [PPSSPPHeadless qa-4](https://github.com/mtlgames/ppsspp/releases/download/qa-4/ppsspp-headless-qa-4-win64.zip) in `tools/ppsspp-headless/`. For emu.py pass `--emu tools/ppsspp-headless/PPSSPPHeadless.exe`. GUI [v2.0.2](https://github.com/hrydgard/ppsspp/releases/download/v2.0.2/PPSSPP-v2.0.2-Windows-x64.zip) in `tools/ppsspp/`.
- Text in `script/`, tables in `tbl/`. See `glossary.md`, `docs/re/README.md` and `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Close your emulator before rebuilding. Cold boot after code, font or graphics changes. PPSSPP has no Lua.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
