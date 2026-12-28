# Cold-boot scene library

Run these from the root with the pinned UMD, the local qa-4 emulator, the translation skill and Pillow. The phase check is

```
python -X utf8 tools/debug/scene_states.py regen tools/debug/scenes.tsv --resume
```

For a small run, a list of available script IDs, or a viewer block, use

```
python -X utf8 tools/debug/scene_states.py regen --only shop haruka_01 episode4 win defeat closing
python -X utf8 tools/debug/scene_states.py list
python -X utf8 tools/debug/scene_states.py view --ids date_har_01:13 date_har_01:93:1 ending:13 db:card_param_equip:1:20 elf:173328
```

Use `--rom "build/NAME.iso" --out work/qa/marker` for a new build. Always regenerate from the image you are testing. A state contains the old executable, scripts and textures. Every run starts with a fresh temporary memory stick. No game save is required or edited. The process branches from states made by that boot, including the confirmation of the two names entered by [the opening route](../../tools/routes/recon.txt). Each named state is in `work/states/debug/NAME.ppst` with a matching PNG by default.

Omit `--resume` for a full refresh. With it the driver can reuse individual verified scenario pairs. The receipt checks SHA-256 of the image, emulator, launch configuration, driver and scenario routines plus the state and shot. It still boots through the title, regenerates main_start and replays menus and viewer cases. Do not share an output directory across concurrent jobs.

## What to warp to

* Use the basename without .dat of any [scenario](scripts.tsv), including date routes, before and after battle, chapter intros and ending. Names come from the ISO directory so a changed sector number is fine. 150 scripts have a first opcode 5, including the filename placeholders. The credits use opcode 80. The remaining file, deta_har_06, ends after 68 bytes immediately after opening a box. It has no message or termination command. Preserve it on disc. Do not execute past its end.
* [scenes.tsv](../../tools/debug/scenes.tsv) adds the cold route stops and menu branches. Use prologue, episode1 through episode11 and finale for the cards. Use ending for the live staff roll and closing for the final logo. Use school for the map, pause for save/load/quit, packs for members and gear, and shop for buy/sale/details. Options and the data install notice are accessible from mode. The driver stops before writing installed data.
* Use battlemap, battlepacks, ready, battle, initiative, turn, items, inspect, attack and target for combat. Win leads to rewards and results. Defeat leads back to the map for retry. These are representative school battles. Check the skill selection and unit windows with skills and unit. These routes do not claim to show all 59 skill animations, all equipment or every possible party.
* A menu row specifies its parent, a route, a hexadecimal screen ID and an optional 12 × 8 luminance sample of a checked Japanese frame. A button lasts five frames followed by 25 neutral frames. Bare numbers mean extra neutral frames. Some rows start with an in-memory action. The driver checks screen ID, nonblank output and layout distance. A new UI design may need new layout references. Compare the shot before accepting a change. The episode cards also require the requested background number and the correct display wait in the live VM.

## Verified RAM addresses

The original B4 module loads at 08804000. Values below are hexadecimal except frame numbers. Use `python -X utf8 tools/debug/inspect_vm.py work/states/debug/main_start.ppst 9d9a840 40` with zstandard to inspect a snapshot. The optional dis command uses capstone. `tools/debug/probe.py --help` describes the interactive research route syntax.

* At frame 2174 the confirmation handler still owns the screen. The selector at 08885398 uses a table at 089a71a0, indexed by chapter and phase, or 089a72d0 for dates. Temporarily writing the requested path at 08977d58 makes the game load the chosen DAT. The driver restores the entire overwritten range after 100 frames. It checks the VM path at 09d9a7c0, the full loaded bytes through 09d9a864, and the file-relative next-command offset at 09d9a868. The first narration moves from 011f to 017e on advancing one line. Text is copied to 09d9a974. The first two choices were found at 09d9abac and 09d9acac.
* The active screen is at 08e98a64. Follow the pointer at 089b5660, then its +14 pointer, then read +24. Examples include 11 for mode selection, 1e for scenario, 1c for school, 1f for shop, 04 for battle and 1a for rewards. The day, chapter and phase are consecutive words at 089a745c. Skipping to opcode 91 lets the game perform the transition. Day 4, chapter 1, phase 2 before the transition selects battle preparation. Values are zero-based where the path builder adds one.
* In that battle only, the two HP words at 09d953d4 start at 10 decimal and the rival pair at 09d97eb4 at 7. Setting one pair to zero before the turn resolves triggers the game's win or loss handling. The initiative card can vary across boots. The driver retries the opposite card when the expected menu is missing.

## Viewer

The viewer indexes 8,429 nonempty scenario fields. IDs use the file stem, one-based command number and, for a choice, the one-based argument. Empty fields are omitted. The viewer supplies a temporary opcode at the waiting narration cursor and restores the original bytes and cursor after consumption. Each ID starts from a clean branch. Conditional replies use the regular speech command, preserving the speaker. A choice shows all options. The two 999 records are previewed as text without executing that opcode. Credits use the first scrolling credit slot. The viewer proves text submission in isolation. It does not exercise the surrounding branch logic.

For CP932 data, use `db:TABLE:ROW:COLUMN` with a zero-based decimal row and hexadecimal column from [the table map](text.md), or `elf:OFFSET` with the original hexadecimal file offset from script/system/elf.json. The viewer follows the live pointer or LUI/ADDIU pair to the relocated string. These previews show raw text in the game's dialogue box. Use the matching native menu for its real layout. Unterminated, damaged or empty data is rejected. The preview escapes ASCII commas as fullwidth commas to keep the field intact. Firmware strings and UTF-8/UTF-16 prompts require their native routes.

`viewer.tsv` logs ID, local offset and snapshot stem. `strings.tsv` and `log.txt` give textcover.py the scenario field offsets in the ISO and the requested scenario IDs that reached their display handlers. Database and ELF previews do not count toward scenario coverage. Use a separate output directory for each block to preserve logs.

The phase gate tests entry to every runnable DAT, the named UI routes and representative viewer IDs. It cannot establish that every branch plays to completion or that every translated asset fits. Multiplayer update content, inherited tutorial resources, the full installation path and the complete graphics and font checks remain outside this test.
