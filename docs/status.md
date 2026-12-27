# Status

- **Phase:** 3. Identity build pending (2026-12-28). Only the Japanese UMD has been tested.
- **Done:** Setup passed all ten doctor checks. Phase 1 passed `python -X utf8 tools/recon.py check`. The [research index](re/README.md) covers 152 scripts, 224 branch targets, 17 BDPC tables, the ELF, install map and XapA compression. The survey lists 326 text and candidate images at 484 disc locations.
- **Boot proof:** PPSSPPHeadless qa-4 reached the title, both name inputs, prologue, first episode card and first narration in 3,374 frames. See [route and screenshots](re/graphics.md), `work/qa/survey/` and `work/states/survey.ppst`. The original setup self-check and smoke shots remain in `work/qa/setup/` and `work/qa/smoke/`.
- **Debug tool:** Phase 2 passed `python -X utf8 tools/debug/scene_states.py regen tools/debug/scenes.tsv --resume` with 151 scenario entries, 58 other screens and 8 viewer cases. Verified all 217 state/PNG pairs under `work/states/debug/`. See [routes and IDs](re/debug.md), including the 8,429-field scenario index. The 68-byte deta_har_06 stub contains no dialogue or exit and is excluded from execution. No edited saves. The menu routes cover representative battles, not every skill activation or party combination.
- **Next:** Implement the identity build and byte-for-byte test. Keep the original SHA-1 guard first. Confirm font use, installation behavior and the 164 [other resource paths](re/additional.tsv) on reachable screens during the marker and QA passes. See [decisions](decisions.md) for scope.
- **Open bugs:** No English build yet. Preserve the original dangling byte in system_load member 0 row 78 during extraction.
- **Waiting on the user:** None.
