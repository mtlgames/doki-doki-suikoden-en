# Local English release

Run from the repository root after [insertion](insertion.md), the [paired tour](qa.md)
and the [chapter playtests](../bugs.md). Keep the project-local xdelta3 executable
in tools/xdelta3. The verified tool here is xdelta3 3.1.0 for Windows x64.

```sh
python -X utf8 tools/release.py --version 1.0
```

Use `--force` to repeat the checks and replace the local files for the same version.
Keep the emulator closed while building. The tool does not publish anything.
The output directory is gitignored. Keep the original UMD and build/english.iso local.

## Evidence and checks

1. tools/check.py runs the tests, batch checks, lint and fit. Its final step rebuilds
   the English ISO and verifies the write log. The release requires the local survey,
   translation, artwork and review inputs referenced by those checks.
2. The release checks the paired inventory, panel measurements, credit alignment,
   cold boot and mapped display scan. The scan is limited to the live fields verified
   during insertion. It does not read artwork or infer strings assembled at runtime.
3. The release refreshes the story parts and checks every work/qa manifest. The visual
   manifest must name build/english.iso. A nonempty re-tour list stops packaging even
   when the scope command exits successfully. Text coverage, the window checks, the four
   committed screenshots and the polish and issue lists are required.
4. Chapter tests use the same-build states in work/qa/cold. Run
   `python -X utf8 tools/skill.py play.py work/playtest/NN --rom build/english.iso --state work/qa/cold/SCENE.ppst --wait 160`
   for a new session, using the two-digit chapter and scene in the playtest table.
   For 01 use 150 frames and for 15–17 use 20. Check the first shot before handing
   the session to a playtester. Keep its log, final shot and state. Export each issue
   with play.py and rule on it after replay. A different ISO requires new playtests.
5. Warps and the viewer run through the host debugger. The release reads EBOOT.BIN
   from the UMD and compares all bytes with the production module rebuilt from the
   Japanese executable and English fields. The patch audit independently checks the
   PSP module type and looks for original data carried by the patch.
6. The encoder uses the full UMD as the source window. The decoder applies the patch
   to a temporary clean copy. The tool compares every output byte with the tested ISO.
   It writes the audited patch and a checksum-filled README to a temporary ZIP, checks
   both entries by reading them back, then moves the archive into release/.

For repeat runs preserve work/playtest, work/review, work/tl, work/gim, work/gfx, the QA manifests with
their sheets and text records, and the work/qa/cold states named in the playtest table. The skill's
clean.py would delete work/playtest, work/gim, work/gfx and those states, so hold them back.
The repository and a Japanese ISO alone do not contain the review evidence.
