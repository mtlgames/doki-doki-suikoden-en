# Status

- **Phase:** 2. Debug tool pending (2026-12-28). Only the Japanese UMD has been tested.
- **Done:** Setup passed all ten doctor checks. Phase 1 passed `python -X utf8 tools/recon.py check`. The [research index](re/README.md) covers 152 scripts, 224 branch targets, 17 BDPC tables, the ELF, install map and XapA compression. The survey lists 326 text and candidate images at 484 disc locations.
- **Boot proof:** PPSSPPHeadless qa-4 reached the title, both name inputs, prologue, first episode card and first narration in 3,374 frames. See [route and screenshots](re/graphics.md), `work/qa/survey/` and `work/states/survey.ppst`. The original setup self-check and smoke shots remain in `work/qa/setup/` and `work/qa/smoke/`.
- **Next:** Build the scene warp and in-box string viewer. Start with the observed script pointer at 0x09d9a864 and [first-dialogue RAM map](re/text.md#first-dialogue-in-memory-verified). Recheck with `python -X utf8 tools/survey_state.py`. Generate proof states from cold boot. Confirm font use, installation behavior and the 164 [other resource paths](re/additional.tsv) on reachable screens. Repeat the survey with markers. See [decisions](decisions.md) for scope.
- **Open bugs:** No English build yet. Preserve the original dangling byte in system_load member 0 row 78 during extraction.
- **Waiting on the user:** None.
