# Doki Doki Suikoden English translation

An unofficial English translation project for **どきどきすいこでん** (PSP, Irem, 2011, ULJS00380).

Join the Newspaper Club at Ryozan Academy and investigate the school's Seven Mysteries.
This project produces a patch for your own Japanese UMD dump. No pre-patched disc images are included.

![Hizel and the Newspaper Club](docs/screenshots/02-dialogue.png)

## Applying the English patch

Download the [v1.0 ZIP](https://github.com/mtlgames/doki-doki-suikoden-en/releases/tag/v1.0), extract it and run xdelta3 in the directory containing the patch and your clean ISO.
Keep the original intact.

```sh
xdelta3 -d -B 781254656 -s "Doki Doki Suikoden.iso" Doki_Doki_Suikoden_EN_v1.0.xdelta english.iso
```

Use **ULJS-00380, Japanese UMD version 1.02**. Check your dump against the values below
before patching. See also the [Redump catalogue](http://redump.org/).

| Image | Bytes | CRC32 | SHA-1 |
|---|---:|---|---|
| Doki Doki Suikoden.iso | 781,254,656 | E249E447 | `907b15ce85f92f6cf19974475cd56feaca91a085` |
| english.iso v1.0 | 788,246,528 | 5EE7BA15 | `d57d10c62d0e6b47280c5bc3ff0420f05bba4e49` |

The original MD5 is `6d4a0b6e7f17999e394b441d51cef09d`.

**Cold boot english.iso with a fresh memory stick and leave Data Install off.** Existing
install files may load Japanese graphics. Avoid resuming an emulator state from another
build. Back up saves first. Original school saves loaded in PPSSPPHeadless qa-4, with
their original slot descriptions. Circle confirms and advances text. Cross goes back.

## Translation status

| Part | Status |
|---|---|
| Story, choices and dates | English, with honorifics and given names first |
| Menus, battles, items and skills | English for the mapped interface and database text |
| Player name | Latin input, four characters per field |
| Artwork | English menus, banners, cards and signs. Original Japanese game logo retained |
| Opening and credits | English cast plates and staff roll. Original Japanese voices and music |

The tests cover 9,653 edited fields. The viewer can show isolated lines without playing
their branches. Opaque resources, multiplayer, the later update and physical PSP hardware
remain unverified. The opening can skip a cast plate in headless playback on both discs.
The IR CPU setting showed all eight. The two lengths of the Mountain Storm description
disagree on an action penalty in the original. The translation preserves that discrepancy.
See [playtest results](docs/bugs.md), [QA coverage](docs/re/qa.md) and [project status](docs/status.md).

## Check the Japanese disc

Use Python 3.12 or later and pytest. Put your original 781,254,656-byte dump at
`rom/Doki Doki Suikoden.iso`. The supported SHA-1 is `907b15ce85f92f6cf19974475cd56feaca91a085`.

~~~sh
git config core.hooksPath tools/hooks
python -X utf8 tools/check_rom.py
~~~

## Building locally

The English build uses the [translation skill](https://github.com/mtlgames/translate-retro-game),
pyeboot, Pillow, NumPy, OpenCV, ffmpeg with libx264 and the project's local survey material.
See the [artwork and review setup](docs/re/translation.md) and [insertion notes](docs/re/insertion.md).
Run `python -X utf8 -m tools.disc` to build `build/english.iso`.
The full `python -X utf8 tools/check.py` also needs the local translation and review files.
For packaging and local evidence requirements see the [release notes](docs/re/release.md).

## Rebuild the Japanese disc

`python -X utf8 build.py` checks the dump, then writes `build/identity.iso`.
This is an unchanged Japanese image. The test suite builds a separate temporary copy and
compares every byte with the original. To run just that test, use
`python -X utf8 -m pytest -q tests/test_identity.py`. Allow about 782 MB per copy.

## Boot test on Windows x64

Install the [translate-retro-game skill](https://github.com/mtlgames/translate-retro-game).
If installed outside the Claude marketplace, set `TRANSLATE_SKILL` to the directory containing its SKILL.md.
The headless test runs with a fresh memory stick and writes `work/qa/smoke/Doki Doki Suikoden/final.png`.
The GUI build is optional for this test.

```sh
python -X utf8 tools/skill.py fetch_emu.py ppsspp-headless --dest ./tools --version qa-4
python -X utf8 tools/skill.py fetch_emu.py ppsspp --version v2.0.2
python -X utf8 tools/smoke.py
python -X utf8 tools/smoke.py build/identity.iso
python -X utf8 tools/smoke.py build/english.iso
```

The rebuilt disc's smoke test saves the title screen in
`work/qa/smoke/identity/final.png`.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

The project's tools and translation are MIT licensed. Doki Doki Suikoden is © 2011 Irem Software Engineering Inc.
This project is unaffiliated with Irem. Do not share disc images.

Minh-Nhat Ton-That Localization used AI assistance for translation, lettering, engineering and testing.
The graphics use [Liberation Sans Bold](docs/fonts.md). Corrections are welcome.
