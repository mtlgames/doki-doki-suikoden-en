# English text and offline redraws

Run `python -X utf8 -m tools.translation check` from the root. It checks English, compares 9,653 reviewed JP and EN pairs against the merged script, regenerates the 17 chapter files, checks the story manifest and current independent verdicts, then redraws the graphics. The 197 batches were reviewed in 32 groups. Each group begins at the first batch in a range in `tools.translation.SPANS`. The initial b076 pilot is covered by the final b071–077 review. The selected reviewer was antigravity:gemini-helium-high through review_agent.py. Its remaining Minor notes go to [polish](../polish.md) in phase 7.

## Reproduction

The Japanese UMD, skill, work/gim, work/tl, work/review and work/qa/story are local. Keep the reviews and hashes when pruning frames. To rebuild missing decoded textures run `python -X utf8 tools/survey.py`. Install Pillow, NumPy and OpenCV for the redraws. On a fresh checkout, `python -X utf8 tools/batches.py split --all` recreates the original batch boundaries. The merged JSON contains the canonical translations. Do not restore older translator outputs over later fixes.

For an edit, use `python -X utf8 tools/batches.py fix work/review/fix_b001.tsv` with the appropriate reviewed file name, two columns (full ID and English). Inspect fits with `python -X utf8 tools/batches.py fit --id main_start:21 "Morning already."`. Re-run the relevant spans with e.g. `python -X utf8 -m tools.review_translation 1-2 3-4`, then `python -X utf8 -m tools.translation refresh` and `python -X utf8 -m tools.review_translation story 17`. The latter checks one whole chapter in order, placing each morning before its incident. Dialogue options and replies are alternatives. The review wrapper reuses exact input hashes. Inspect the reports and fix findings before accepting a changed chapter.

## Insertion contract

* The source `max`, original speaker, labels and Japanese bytes are archival. Use `tools.english.scenario(source, entries)` to fit, encode and rebuild each DAT. Author text is a paragraph. The fitter balances words across the [measured limits](../boxes.tsv) and accounts for player names, two-cell commas and the narrow third line. Explicit {lf} breaks stay fixed. Check credits with blank rows intact.
* For D1, both prompt and keyboard now request the given name first. The existing speaker and confirmation formatters put the first buffer first. The English adapter swaps the two name tokens in scenario text only. The autosave notice uses @p10 and @p16 for type size. Verify new names, loaded names and the default name on cold boot. An old Japanese save may show family name first.
* The principal asks Hizel for clothes at mob_bat_after:168. Hizel teases the player at date_ros_02:118. The adjacent narration identifies each speaker. The English DAT writer corrects argument three to 14 and 1 respectively, with a source-byte check. No voice asset is changed.
* Use `tools.english.payload(row)` for other display fields and `tools.english.sort_keys(entries)` for all 351 matching cmn_param readings. BDPC pools and ELF literals need relocation in phase 7. Apply the marker popup patch. Inspect the @p size commands, printf expansions, narrow labels and old-save compatibility in game. All exclusions retain the phase 5 [classification](marker.md). Verify legacy hits at runtime.

## Artwork

The [survey](graphics.tsv) has 484 locations. The phase check regenerates 271 unique replacements, keeps the nine logo or English textures in D5, and checks explicit reasons for 46 nontext, unreadable or English candidates in gfx/inspect.tsv and gfx/signs.tsv. Reopen any readable in-game hit. Use the OFL font from [fonts](../fonts.md). Name plates and skill pairs read the final English terms directly. The menu, sign, battle and tutorial art uses the group's TSV and draw function. Call `gfx.render(group, draw)` to get GIM replacements and inspect the quantized previews under work/gfx/en. The installer icon is separate PNG art. Re-import all copies, including masks and the nested tutorial. Only the chapter archive path has been exercised in the pilot.

The eight movie cast plates are under work/gfx/en/movie. The approximate seconds in gfx/movie.tsv are from quarter-second filmstrips of the original opening. Verify frame boundaries and moving text before compositing in phase 7. The original opening and closing logos remain. Check for additional captions or spoken lines. No movie audio is distributed.

Uncertain readings include the small signs, the 文 badge, legacy tutorial examples, and several staff names. Check these and the smaller card labels at native game scale. Source discrepancies include committee bottoms vs skirt, green vs blue beret and the Class 3-D / 3-B switch. The compact terms are listed in the [translator brief](../translator-brief.md).

### Phase 6 graphics review

* **0390, 1157 and 1202.** The map packs the two halves of a long plaque on separate rows. The office background crops the top of the lettering. The Principal's hair obscures the middle in the event illustration. Comparing all three with the independent reading in `work/qa/reading6.md` supports an opening 大和. The next two characters cannot be resolved confidently. “Yamato's Sun” is an interpretation based on the existing Amaterasu reading of the second half. Keep the red seal and the separate “FORM IS VOID” scroll.
* **1204.** The orange 週刊 badge belongs to the green magazine. It reads “Weekly”. “Monthly” now sits under Moburun on the blue cover. The green cover's lower ribbon is too small to transcribe independently at 480×272. “Irem News” follows the review's reading of アイレム通信.
* **0056.** The black labels on the transparent battle overlay are developer names. “Irem” ends before all four stars. “IN-GLOVE” follows the production credit in `script/main/ending.json`.

The phase check runs `rectcover` on 21 regions across these five decoded replacements. Each region must change and all pixels outside the regions must match. Visually checked joins include the map seal, the scroll border, hair and frame, and the magazine illustrations. OCR mistakes the unchanged battle stars for 青. Verify the art again at its in-game scale during the cold-boot tour.
