# Doki Doki Suikoden English translation

An unofficial English translation project for **どきどきすいこでん** (PSP, Irem, 2011, ULJS00380).

**No English patch is available yet.** The setup below checks your own dump and boots the Japanese game.
See [project status](docs/status.md) for progress and [translation decisions](docs/decisions.md) for scope.

## Check the Japanese disc

Use Python 3.12 or later and pytest. Put your original 781,254,656-byte dump at
`rom/Doki Doki Suikoden.iso`. The supported SHA-1 is `907b15ce85f92f6cf19974475cd56feaca91a085`.

~~~sh
git config core.hooksPath tools/hooks
python -X utf8 tools/check_rom.py
python -X utf8 tools/check.py
~~~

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
```

The rebuilt disc's smoke test saves the title screen in
`work/qa/smoke/identity/final.png`.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

The project's tools and translation are MIT licensed. Doki Doki Suikoden is © 2011 Irem Software Engineering Inc.
This project is unaffiliated with Irem. Do not share disc images.

This project uses AI assistance. Corrections are welcome.
