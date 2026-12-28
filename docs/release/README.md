# Doki Doki Suikoden English patch v{VERSION}

An unofficial English translation of Irem's Japanese PSP game, ULJS-00380, UMD version 1.02.
Use your own clean disc dump. This package contains only a patch and instructions. Do not share
pre-patched disc images.

## Installation

1. Extract the ZIP beside your Japanese ISO. Check its size and checksum below.
2. Use xdelta3 to write a new ISO. Keep your original.
3. Check the new file against the English checksum. Back up your saves.
4. Cold boot english.iso with a fresh memory stick. Leave Data Install off. Never resume an
   emulator state from a different build.

```sh
xdelta3 -d -B 781254656 -s "Doki Doki Suikoden.iso" Doki_Doki_Suikoden_EN_v{VERSION}.xdelta english.iso
```

| Image | Expected result |
|---|---|
| Doki Doki Suikoden.iso | {BASE} |
| english.iso | {PATCHED} |

The original MD5 is `6d4a0b6e7f17999e394b441d51cef09d`. See also the [Redump catalogue](http://redump.org/).

## Translation status

| Part | Status |
|---|---|
| Story, dates and choices | English with honorifics and given names first |
| Menus, battles, items and skills | English |
| Name entry | Latin letters, up to four characters per field |
| Artwork | English labels and chapter cards. Original Japanese game logo |
| Opening and credits | English cast names and staff roll. Voices and music unchanged |

Circle confirms and advances dialogue. Cross goes back. If a line is still typing,
Circle finishes the line first.

## Known issues

- Data Install can load original Japanese resources. Use the UMD path without installed data.
- In PPSSPPHeadless qa-4, an original school save loaded with its existing Japanese description.
  Test coverage includes representative chapter scenes and menus. Multiplayer, the later update
  and PSP hardware remain untested.
- Headless playback can skip a cast plate on either ISO. The IR CPU setting showed all eight.
- The original Mountain Storm descriptions disagree about an action penalty. The English text
  preserves both descriptions.

## Credits

Doki Doki Suikoden © 2011 Irem Software Engineering Inc. This project is unaffiliated with Irem.
Minh-Nhat Ton-That Localization used AI assistance for translation, lettering, engineering and QA.
Graphics use Liberation Sans Bold. Thanks to the PPSSPP and xdelta3 developers.
