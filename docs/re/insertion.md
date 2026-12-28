# English UMD

Run `python -X utf8 tools/check.py` from the root with the pinned disc, the local survey and review folders, pyeboot, the graphics dependencies and ffmpeg with libx264. The final stage rebuilds `build/english.iso`. Use `python -X utf8 -m tools.disc` for just the build and its binary checks. The no-argument identity builder is unchanged. Run `python -X utf8 tools/smoke.py build/english.iso` after building. Keep local images and dumps out of git.

## Text

* The build starts with the SHA-1-checked UMD. It reinserts 9,653 display fields, including the SFO title. The DAT reader checks every rewritten field, speaker and label destination by command number. The two name buffers now mean given and family, respectively. Author tokens retain their Japanese meanings. Only the scenario writer exchanges them.
* B4 has 283 active fields. The allocator uses the bytes of the original active strings and terminators, including tails freed by shorter translations. Every moved target is four-byte aligned in the first load. Recompute the complete relocation map and compare against the expected map including untouched references. A shared LUI limits its targets to the same signed-low page. Moving 16c178 without this constraint also moved a reference to 171680.
* The OSK uses the pair of adjacent headings at 1a30c0 as an array. Change the shift at ELF file offset 6e584 from 3 to 5. The two adds following it make the new stride 34 instead of 10. The Latin input mask at 61d5c keeps the four-character buffer. Keep the original four fullwidth characters of storage for the default Pack prefix. The popup patch still counts ASCII in half cells. The signed module is read back and compared before insertion.
* Rebuild the pools of card_param_equip, card_param_event and skilll_parameter in source order, including placeholder values. Leave absent pointers at ffffffff. Zero is a valid pool offset. Verify inline names, 351 lowercase readings and the narrow skill descriptions against their slot boundaries. Re-read all four tables, including cmn_param, by following the rebuilt pointers.
* The width export in work/qa/insert/text.tsv covers 45 measured windows. It expands names, format arguments and controls for fit. The JP scan of display.sjis covers values checked by the insert readers, normalized to CP932. It excludes the [marker classifications](marker.md), including the unused damaged system_load field, and cannot certify code-built strings or unvisited menus.

## Artwork and storage

* Rebuild 149 XapA archives. Compare the full decoded payload of every member, including untouched ones, with the original plus the mapped replacements. The 270 GIMs occupy 296 locations. The install icon is the 271st image. The opening has eight additional plates.
* The opening runs at 30000/1001 fps. The original name zoom fills much of each frame, so dissolve from the last clean picture to the translated plate, then hold through the outgoing wipe. See tools/opening.py for exact frame ranges. Use per-frame x264 zones only in affected groups of pictures. Preserve access-unit lengths, keyframe indices, timestamps, pack structure, private streams, audio and all other GOPs. Decode all 3,115 frames after insertion. The elementary-stream helpers in tools/pmf.py are from the local Tokyo Mono Hara Shi translation tools. The frame-size cache in work/qa/opening is keyed by input movie, code, labels and placement.
* Keep files that fit in their existing extents. Append growing files on sector boundaries and update both byte orders in the directory and volume descriptor. Verify the full ISO directory and read back every replacement. tools/romdiff.py checks the disc against work/qa/insert/writes.txt with no blanket allowed ranges. Old extents of moved files are unreferenced.
* The 23 optional install aliases are listed in work/qa/insert/install.tsv. No installed container was changed. Use a fresh memory stick without Data Install. Check the installed path separately before claiming compatibility. The [additional inventory](additional.tsv) includes 164 unclassified or opaque resources, separate from the live XapA paths. No change to these paths is authorized by a match on a filename alone.

## Editorial decisions

* The pilot keeps the sleepy opening and the abrupt 8:20 reveal. The narrator had lived there as a child. The script leaves Dad's reason for moving unspecified. The school is under ten years old. Keep the teacher's reference to his father in context. The player mentions the antennae before Satsuki asks which antennae he means. This resolves a source slip where he originally called them a hair accessory.
* The speaker corrections cover the Principal and Hizel, the player's and Hizel's continuation lines, Knight's diary heading, an unspoken narration line and Rosanna's question. The Japanese JSON values remain archival. Verify these seven cases with the viewer. Original class, location, timeline and repeated-choice inconsistencies remain where there is no decisive correction. Filename stubs are real displayable VM commands under a forced warp. Keep their original identifiers and do not infer that they occur in normal play.
* Use the battle terms EXP and Durability, spell out the two-turn skip, distinguish targeting from immunity and keep common descriptions consistent across color variants. Keep SET as in the instructions. Preserve the narrow 14-cell skill and 16-cell item names when longer proposals exceed the shared cells. Home Ec Book, Striped Overknee, Tea Club Member, yr and the compact equipment and effect labels are fit compromises. The longer descriptions carry detail. Check simultaneous footer captions and save-slot formatting in the tour.
* Prefer natural spoken lines to literal alternatives when the meaning and joke are intact. Preserve nested single quotes in speech, character-specific tics, the existing muffled alien confession and the regional flavor without phonetic accents. Keep Director for the credits roles. Staff readings remain provisional. Check the credit roll's blank rows and centering at native scale.

## Repeating the insertion probes

Run these after rebuilding. The second command checks the cold-boot state against the current image before testing distinct name buffers.

```
python -X utf8 -u tools/debug/scene_states.py regen --rom build/english.iso --out work/qa/insert/tour --only options install shop details skills quit --ids date_hiz_01:133 date_hiz_03:262 mob:628 date_ros_02:386 date_ros_03:87 mob_bat_after:168 date_ros_02:118
python -X utf8 tools/debug/english_names.py
```

The English confirmation and quit windows have shorter text and their own verified luma samples. Keep the Japanese signatures in scenes.tsv. The name probe writes Alex and West to separate buffers. It checks the displayed strings for Alex-kun and West-kun respectively. This does not verify a pre-existing save.

The independent cast sheet review in work/qa/insert/cast.md covers the settled plates, middle, outgoing wipes and first clean frames. All eight passed. The thin decorative markings on the portrait borders are too small to identify as lettering.

For playback, run emu.py with the headless emulator, no input, 4,500 frames and shots every 50 frames from 1,800 through 4,300. See work/qa/insert/movie.png and movie-jp.png. Both the source and translated playback jumped from the hearts to Rei's scene and held a frame before resuming. The translated sheet shows seven English captions. A second pass every ten frames from 1,960 through 2,600 also skipped Yuko. The direct movie decoder shows all eight, including Yuko. Recheck playback on another backend during QA. This sampling does not establish hardware playback or exclude brief spoken lines.
