# Release candidate playtests

Candidate SHA-1 `d57d10c62d0e6b47280c5bc3ff0420f05bba4e49`

The numbered chapters match work/qa/story/manifest.tsv. Playtesters resumed the
English cold-boot states with play.py on PPSSPPHeadless qa-4. Each session starts
at step 0000 in work/playtest/NN. See log.tsv, the numbered frames and states and
the playtester's report there. The tests sample exchanges and transitions in each
chapter. They do not cover every choice or a continuous new game through the ending.

| Chapter | Entry state | Last step | Observations |
|---|---|---|---|
| 01_prologue | main_start | 0004 | Waking up, moving back and unpacking |
| 02_newspaper_club | hizel_01 | 0003 | Rooftop tour to Building 1 on the map |
| 03_hizel_dates | date_hiz_00 | 0003 | Buying supplies and walking through the shopping district |
| 04_satsuki | satuki_01 | 0004 | Street greeting to arrival at school before the bell |
| 05_rei | rei_01 | 0004 | Classmates and Eguchi-san, then Hizel on the street |
| 06_haruka | haruka_01 | 0003 | The shortcut leads to the playground |
| 07_rosanna | rosanna_01 | 0004 | Hizel's greeting and the narrator's thoughts about studying |
| 08_rosanna_dates | date_ros_01 | 0004 | Snowy street and Christmas narration, see ruling below |
| 09_yoko | youko_01 | 0006 | Gate greeting through the collision. Punctuation animations briefly delay advancement |
| 10_kimika | kimika_01 | 0006 | The Newspaper Club searches for a lead story and Hizel runs out of ideas |
| 11_kimika_battle_and_dates | kimika_bat_befor | 0004 | Tea Ceremony Club plan and conversation with Knight-senpai |
| 12_nana | nana_01 | 0019 | Haruka-sensei's job ad leads to a three-way choice. Selected the second answer and got the matching reply |
| 13_nana_battle_and_dates | nana_bat_befor | 0004 | Chasing Nana-chan and wondering if someone controls her |
| 14_other_students | mob | 0005 | Rooftop lunch fades into the Principal's office |
| 15_credits | ending | 0001 | 600 frames through the staff and first two cast names |
| 16_interface | school | 0007 | Bought Honey Lemon for 250. Balance fell from 500 to 250, inventory rose from 0 to 1. Sell showed 130. Returned to the map |
| 17_items_and_skills | equipment | 0004 | Inspected Kettle Water and Party Popper. Removing and restoring the latter changed cost from 13 to 9 and back to 13 |

In 12 the menu appeared at 0013. Once it settled, Down highlighted “What's that supposed
to mean?” at 0016. Circle selected it. The protest at 0018 and Hizel's “Wow. Desperate
much?” at 0019 followed. The forced state has the short name I, hence I-kun. In 10, 16
and 17 emulator timeouts cleared on retry from the same state. No in-game stalls remained.
The complete credit trace and stress profiles are in the [paired tour](re/qa.md).

## 2026-12-28 playtest - english.iso sha1 d57d10c62d0e
The exported frames and state are in `work/playtest/08-bugs/` with presses in `log.tsv`.

- [x] (waived: source wording confirmed) Session 08, step 0004. “December 24.” is followed by “Christmas.” Replayed the step 0000–0004 route from the original date_ros_01 state. Frames 546 and 630 in work/playtest/ros_jp show 12月24日 and クリスマス in that order. The date is explicit in date_ros_01:18. Lines 19 and 30 call the couple's occasion Christmas, including the narrator's recollection of arranging the date. Keep the date and the narrator's term for the celebration.
