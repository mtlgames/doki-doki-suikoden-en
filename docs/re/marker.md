# Diagnostic UMD and English limits

Run `python -X utf8 -m tools.marker check` at the repository root with the
phase 2 emulator and pyeboot. This rebuilds `build/marker.iso` from the pinned
disc, checks the source inventory, smoke boots it and runs the scene and
width gates. A successful tour leaves `work/qa/marker/tour.sha256`. The
driver reuses measured shots only if the image, emulator, routes, scripts,
window data and listed PNGs match the receipt. Remove the receipt to repeat
the tour. The standalone `build` action needs no emulator. Keep diagnostic
images, states, executables and disc files local.

## What to use for translation

* Read [boxes.tsv](../boxes.tsv) and [fonts](../fonts.md). Columns three
  and five give **half cells per line** and **lines per field**. Use
  `tools.layout.groups(row)` on the original JSON. Space-separated names
  mean every listed limit applies. A leading minus identifies a separate
  handling category below. Freeze these assignments before changing source
  metadata. Keep the original `max` as a byte count.
* Use explicit breaks. No automatic word wrapping was proven for DAT or
  BDPC. Allow 48/48/45 for messages, including expanded names. The page
  arrow starts near x380 on the third line. A single choice takes 42
  ASCII cells. Keep the number of credit rows and blank rows per command.
  The six-row narrow skill panel has 115 bytes available before its NUL.
  Five 22-cell rows plus four LFs fit, six full rows do not. Treat each
  row of a shared button legend as one line when fitting the final text.
* Preserve the longest match first. In `name_test.png`, writing Last and
  Alex to 089c8460 and 089c846a before a viewer command gives Alex for
  `@pl` and Last for `@p`. Count up to four wide characters each. The
  engine still displays Last Alex in the tag. Swap presentation order
  where needed for D1 during insertion. Preserve printf types/order and
  color commands. Check actual expansion lengths for translated prompts.
* `index.tsv` in the local QA folder maps compact base-36 IDs to source
  fields. ELF indices have two digits, other IDs three. Short slots omit
  brackets. `sources.tsv` classifies all 14,433 rows. `text.tsv` has 10,404
  per-window checks for 9,632 display fields. Metadata adds 21 records
  to the build inventory. Some pure format templates need no change.
* The measured limits are conservative. `jp-tight.tsv` records 115 original
  field/window pairs outside the English budgets. They include 44 dialogue
  cases (one four-line record, maximum name expansions, line ends and the
  wait arrow), padded credits, narrow item/detail/reward cells, original
  footer and sort labels, one effect and multiline notices. Keep those
  translations within budget too. For `px` windows the project checks
  doubled pixel advances, line count and the cursor in `layout.fits`.
  The other windows use that check plus the skill's cell check. Firmware
  line breaks can vary by system font, so keep explicit breaks there too.

## Evidence and reuse

* Marker construction changes the signed EBOOT, SFO, four loose DBs and
  the scenario files containing text. The ELF is re-signed and read back
  before use. The builder preserves unrelated extents and appends enlarged
  files. In this build 98 files moved. The boot loaded the expanded
  main_start (23,211 bytes at sector 381560) and compared all bytes in RAM.
  The largest rebuilt DAT is 27,541 bytes. This proves relocation for
  the tested assets, not an unlimited script allocation. The regression
  test verifies all 224 jumps by command number and all non-text fields.
* The unmodified popup size loop at module +92e98 counts decoded UTF-16
  characters, skipping inline controls. It multiplied the count by 16
  even for 8 px letters. A 32-letter choice lost its start off screen.
  `popup_width` counts ordinary ASCII as one half cell, other characters
  as two, rounds up once and preserves the confirmation minimum. The two
  original return sequences now share an epilogue. Inspect the live code
  at 08896f10 and 08896fc8. The signed version fits a 42-letter choice
  from x72 to x408 and all three lines of the title-return question.
* The pack initializer at 08899cd0 copies nine bytes with a byte-oriented
  routine. A UTF-16LE ASCII prefix stopped at the first zero high byte.
  Full-width Ｐａｃｋ and the original number suffixes avoid this. The marker
  uses ［９Ｘ］ in the same four code units.
* Inspect `shop`, `details`, `garment`, `skills`, `look_other`, `turn`,
  `target` and `results`. Items and character names come from cmn_param
  column 8. `1C7` on the turn bar and `BC` in results are different
  sources. Speaker 1 also draws `BC` and 5 draws `BG` (the full names at
  19070c and 19073c). Speaker 12 uses the player name. `1WK` on
  inspection comes from skilll_parameter column 3c,
  `1ZX` on setup from 14, `1VQ` on gear from 18. The large outlined
  battle name and illustrated headings that remain Japanese are separate
  graphics work. See the [survey](graphics.md).

## Scope and cautions

The driver checks representative native windows and the viewer, not all
possible events. Related prompts share the measured popup envelope. System
notice limits use that conservative envelope pending rare error paths.
The OSK, save selector and install prompt were toured on a fresh memory
stick. XMB and save metadata have storage constraints outside the in-game
layout gate. The driver does not install data, contact a network, complete
all story branches or prove hardware behavior.

| Category | Handling |
|---|---|
| -metadata | Translate visible SFO, install and savedata strings within their slots. Retain formatting templates. |
| -sort-key | Replace kana readings with English sort keys together with the display names. Preserve row indices. |
| -operator, -pack-number, -format, -spacing | Keep arithmetic symbols, numeric suffixes, format skeleton, empty slots and vertical spacing. |
| -trace | Diagnostic calls, test strings and utility error names. For example 0880d4d0 returns without drawing. |
| -placeholder, -unused-op | Generic short-description placeholders and opcode 999. Keep filename-like opcode 5 messages in scope because the VM does display them. |
| -legacy-db, -legacy-ui | Older war-game, communications and test resources. The executable names only five loose common DATs, including card_param_chara without strings. No references by filename to system_load or other legacy BDPCs were found. |

These exclusions are evidence-based candidates, not a proof of dead code.
Reopen any hit in the text coverage or graphics tours. Installed copies,
opaque resources in [additional.tsv](additional.tsv), later updates and
hardware-only dialogs are outside this measurement.
