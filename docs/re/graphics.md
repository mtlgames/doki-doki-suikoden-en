# Graphics text survey

## Evidence and limits

**Verified static locations.** [graphics.tsv](graphics.tsv) indexes 326 distinct text, logo and candidate textures at 484 locations. The ID is the four-digit sheet label. Each row names the disc path (relative to USRDIR/data unless absolute), zero-based XapA member, decimal byte offset inside its expanded payload, and SHA-256 of the original GIM or PNG. Apply each approved redraw to every copy, including glow masks and palette variants. For installed alternatives consult the ELF map in [disc.md](disc.md).

Reproduce with `python -X utf8 tools/survey.py` (Pillow and skill installed). The full local work/recon/textures.tsv indexes 12,122 occurrences of 3,582 unique images, including PNG, GIM, nested GIM inside model/portrait data and a nested 22-image XapA in menu_tuto. Each image has a sheet ID. GIMs are in work/gim. Use `python -X utf8 tools/skill.py showgim.py work/recon/one.png "1165_*" --zoom 2` for a close view. Indexed 16/32-bit textures use a low-bit CLUT preview. Test the actual texture before editing. No embedded PNG/GIM signatures or substantial standard zlib streams found in B4.ELF. Audio and firmware excluded.

**Independent survey.** The harness's antigravity:gemini-helium-high via review_agent.py read 7 UI, 3 BG, 4 event and 90 model sheets and the film sample. Local reports are work/recon/{ui,art,models0,models10,…,models80}.txt. The table below records the resulting classifications. Treat transcribed names and very small writing as tentative. The reviewer shifted some uniform numbers on sheets 52, 59 and 72. Direct GIM checks put the lettering on m1upp_36 and _37. The art survey includes signs even when only a few pixels tall. Do not turn indistinct decorations into invented dialogue.

**Verified on the Japanese cold boot.** From the root run

```
python -X utf8 tools/skill.py emu.py "rom/Doki Doki Suikoden.iso" --emu tools/ppsspp-headless/PPSSPPHeadless.exe --out work/qa/survey --route tools/routes/recon.txt --shots 1146,1310,1480,1670,1800,1980,2120,2300,2490,2750,3000,3250 --state-out work/states/survey.ppst --timeout 1800 --smoke
```

The opening route ends at frame 3374 in the first narration. work/states/recon.ppst is a separate earlier run stopped at family-name entry. The survey route is reproducible without either state. In work/qa/survey, 1146 shows the title logo, 1310 the ELF mode strings, 1480–2120 the CP932 prompts and firmware keyboard with UTF-16LE headings. 2300 and 2490 match backgrounds 057 and 066. 3000 through final show main_start.dat opcode 5, in a horizontal dialogue box. This distinction matters for the marker test.

## Work list

All numeric IDs below refer to [graphics.tsv](graphics.tsv). Each range covers all its members. The layer is the static source type. Outside the opening, screen placement is a **guess** until the indicated scene has a phase 2 state and a phase 5 marker comparison. D5 retains only the Japanese logo. Redraw other readable Japanese, including labels around a retained logo.

| Screen or scene | Layer and IDs | Verdict |
|---|---|---|
| XMB, install and savedata | PNG 0000–0002, 3579–3581 | Keep logos. Translate インストール on INSDIR/ICON0.PNG (0001). NEW DATA already English. |
| Start, coin back and ending | Logo sprites 1098 in both title archives, 0586, 1167, 1314 | Keep logo. Press Start and copyright already English. Check the ending event and BG independently. |
| Prologue and finale | Full screens 1165–1166 | 序章 and 最終章. |
| Episode cards | Backgrounds 1171–1181, adv_bg_066 through 076 | In order, school welcome, newspaper club, pool, science room, tennis court, footprints, soccer goal, tea, old school, umbrella and romance. Translate both lines of each card. |
| Shop and item details | Menu headers 1027–1029 | Store name, cost, durability, turn count and concentration cost. |
| Party, options, packs | Menu sprites 1041, 1064, 1068, 1072, 1076, 1081 | Member check, durability and stats, member selection, skill selection, options, pack selection. |
| Battle setup and results | Headers 1096, 1085, 1091 | Setup, result and acquired items. |
| Battle sample and slot effects | Overlay 0056, sprites 0128–0131 | Player, rival, skills and four battle quotes. Overlay may be a mockup. |
| Initiative, HUD and unit detail | Cards 0584–0585, panels 0615, 0620, 0623, 0624 | First/second attack, two separate name graphics, 文 badge, check gold symbol on 0623. |
| Battle phase effects | Embedded GIM 0176–0177, 0181, 0184–0191, 0230–0231, 0235 | Battle start, both leader variants, member action, rotation and end. Include masks. End copies span ef_slg_11, 42, 43 and 44. |
| Skill activation | Model texture pairs 0464–0581 | 59 names plus 59 glow masks, ef_btlskl_00 through 58. Match final skill terms. |
| Unit names | Sprite list 0737–0794 | All 58 entries of slg_unit_name, 176×24 each. Use glossary and game names in preference to sheet transcription. |
| Outfits | MotionPortrait textures 1505–06, 1782–83, 2024–25, 2264–65, 2502–03, 2744–45, 2993 and 2995, 3245–46 | White and dark gi marked 梁山. chr05/13 use substitute blazers. Existing RYOZAN ACADEMY lettering is a romanization lead. Check school crests, nametags and sleeve stripes in battle, no readable Japanese identified on those. |
| Battle maps and school buildings | Model surfaces in signs and inspect groups, 0274–0455 | Classroom charts, posters, health notices, wall and door plates, principal sign, scroll and school plaque. Check shared sources across maps. |
| Town, school, shops and office | 1109–1157, 1168, 1182 in signs and inspect | Notices, utility and store signs, café and packaging, statue inscription, office calligraphy including 色即是空, hanging scroll. |
| Event illustrations | Candidates 1184, 1201–02, 1204–05, 1217, 1248–49, 1252, 1313 | Newspaper, framed plaque, magazines, shelf labels, posters and badge. Confirm legibility at native size. |
| Legacy tactical tutorial | Nested sprites 1327–1341 | Six-step diagram, hand phase, stat and card text, tactical arrows, example labels, new badge and nine numeral badges. Reachability unknown. |

## Phase 8 verification

The [paired tour](qa.md) covers 326 unique survey entries and eight cast plates, indexed by work/qa/gallery/en/frames.tsv. The art sheets show complete textures through the live PSP background renderer. Use the native menu, scene, movie and staff roll sheets for actual layout. See the [redraw review](translation.md#phase-6-graphics-review) for source readings and uncertain details.

At native size the chalkboard near the shopping arch in rei_04 and the red vertical sign in rosanna_05 contain decorative strokes too indistinct to transcribe. The visible RAN lettering reaches the edge of its sign and remains intact. No new legible Japanese label was identified in these scenes. The additional wrappers below and individual 3D camera angles remain limitations.

## Movie and remaining screen checks at the initial survey

* **Verified sample** of movie/opening.pmf (PSMF, 480×272, about 104 seconds). The work/recon/op.png filmstrip used ffmpeg filter `fps=1/2,scale=192:108,tile=6x9`. The opening and closing logos stay. Translate the eight cast name overlays in the middle, in order ハイゼル祐子, 江口礼, 八王子那々, ロザンナ, 関遥, 星野よう子, 小川五月, 八雲公佳. Check passing school signage, exact cuts and any voiced dialogue in the full movie before editing. A two-second sample cannot exclude brief captions.
* **String candidates.** End credits are multiline opcode 80 text in main/ending.dat. Check menu_credit backdrops and the final logo. No separate identifiable game over or continued card in the reviewed sheets. Warp to defeat, retry, chapter transitions, save/load, options, communication, campaign map, tutorial, name entry, ending and credits. Check area labels, button legends, any remaining text on menu panels, and phase banners against markers. The Japanese opening is the only live route so far.
* **Additional inventory.** [additional.tsv](additional.tsv) records all other wrappers individually. Reserve entire assets for inspection on relevant screens. These include menu/main comm_battle, comm_common, menu_save and menu_select (install 36, 37, 49, 50), the other 46 tutorial files, common deck/card sheets and caches, system contents icons/PIC1 and dummy card, 83 scene files, two weather effects, four fonts and two CCC tables. File presence is verified. The contents of these wrappers have not been visually classified. A filename alone cannot establish a Japanese label or that it ever renders. No inference that a file is safe to skip. Identify loaded textures through the game's normal rendering when warps are available.
