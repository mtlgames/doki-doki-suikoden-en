# Status

- **Phase:** 1. Research and recon pending. Only the original Japanese PSP disc has been tested (2026-12-28).
- **Done:** Phase 0 passed all ten doctor checks. The hook rejects a failing test, the guard blocks the canary and the ISO matches `rom.sha1`. Local tools include PPSSPPHeadless qa-4, PPSSPP v2.0.2 and xdelta3 v3.1.0.
- **Boot proof:** The headless self-check compared idle and Start at frame 1146 in `work/qa/setup/`. Pressing Start at frame 900 reaches the title in `work/qa/smoke/Doki Doki Suikoden/final.png`. In the GUI, F2 wrote `ULJS00380_1.02_0.ppst` in the local memstick. The hidden GUI window did not confirm an in-game Start press. Use headless routes for gameplay tests.
- **Next:** Research prior releases and document PSP disc layout, encoding, pointers, text ranges, free space and graphics text in `docs/re/`. Set a reproducible phase 1 check in `docs/status.json`. Scope and review settings are in `docs/decisions.md`.
- **Open bugs:** None identified during setup. No English build yet.
- **Waiting on the user:** None.
