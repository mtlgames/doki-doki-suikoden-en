# Skill notes

- `references/platform-psp.md` — On Windows, the default destination for PPSSPPHeadless is shared. Use `fetch_emu.py ppsspp-headless --dest ./tools` and an explicit `--emu` path for a repo-local installation. A literal `--dest tools` still selects the shared directory.
- `references/platform-psp.md` — pyeboot 0.3.0 on Windows takes two path strings for decrypt(input, output) and returns a success flag. Read the output file for the ELF bytes.
- `references/platform-psp.md` — gim.py parses idx32 GIM headers inside GMO models but to_rgba rejects them. tools/survey.py previews the low CLUT bits. Confirm the actual palette before editing.
- `references/emulator-qa.md` — A busy shared emulator pool can make a 1,430-frame PSP route exceed 300 seconds. The complete 3,374-frame survey used --timeout 1800.
- `references/emulator-qa.md` — When reusing psp.Run after game.state.load, reset Run.base from cpu.status.us and clear Run.keys. Without these the next branch can skip frames or keep the prior input.
- `references/platform-psp.md` — A single run_to can exceed the default 30-second WebSocket timeout on a busy Windows host. The local driver allows 180 seconds per stop.
- `references/platform-psp.md` — Check whether a candidate literal starts on an R_MIPS_32 word. B4 has three jump table words that decode as short CP932 strings. Some real messages begin at odd offsets or directly after binary data.
