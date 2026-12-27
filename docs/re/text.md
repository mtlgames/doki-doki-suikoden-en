# Text, controls and addressing

File offsets are hexadecimal unless shown in decimal. `python -X utf8 tools/recon.py check` validates the script map and table, BDPC references, and two ELF pointer examples against the pinned disc. Relative paths start at USRDIR/data. See [extraction](extraction.md) for the verified JSON ranges and further executable strings.

## Scenario VM (verified by parsing all 152 DATs)

[scripts.tsv](scripts.tsv) gives the exact range of every script including stubs. Start at LBA × 2048 and take exactly the indicated byte count (748,317 total). No archive compression. The first main script is `script/main/main_start.dat`, 21,534 bytes at LBA 229360. Its first narration begins 重いまぶた. Several dates and main_02 through main_05 are short filename-like placeholders. Preserve the filenames, including `deta_har` and `bat_befor`.

* CP932 (Windows Shift-JIS), literal LF, no BOM. Each body decodes and re-encodes byte-exactly. [jp.tbl](../../tbl/jp.tbl) covers command and BDPC characters plus printable ASCII. Use field boundaries for decoding. Treat LF as {lf} and NUL as {end} in a Thingy reader. This is a character inventory, not a font ordering.
* `lbst LF`, then zero or more `label,decimal LF`, then `lbed LF`. A label points to a **byte offset from the first byte after lbed LF**. All 224 destinations hit command starts. Example in youko/youko_bat_after.dat, youko_touch01 points to 943 in the body, opcode 60. Keep label names, rebuild decimal offsets after wrapping/encoding, exclude the variable-length header. Opcodes 72/73 reference names. Do not turn them into dialogue.
* Each of 27,639 records has an opcode plus seven comma-separated arguments including empty ones. Match starts with `^\d+,` in multiline mode. A field can span lines, especially credits and choices. Preserve blank lines, spaces, and trailing commas. An ASCII comma or LF followed by digits and comma in English would be ambiguous. Establish an escape mechanism or disallow them before insertion.
* Non-ASCII fields exhaustively, using argument numbers 1–7. 5 (8,071 records) and 7 (152) have text in 1. 6 (56) has choice text in 1–3. 80 (37) carries credits in 2 in main/ending.dat. 999 (2) has text in 1, possibly unused. Keep ASCII-only fields such as English credits in scope for layout. Leave numeric fields and voice commands unchanged.
* Inline `@pl` (48) and `@p` (187) take no following bytes. Match the longer token first. They occur in forms of address. **Guess** they select parts of the entered name. Test with two distinct names. ELF literals also use three-byte `@c1` and `@c2` prefixes, likely formatting. Preserve these, printf specifiers in order, and real LF. Do not interpret the literal backslash-n in a 999 row as two new records.
* **Verified static leads.** ELF 0x177eec and 0x177ef4 hold the delimiters. The former has a lui pair at file 0xa3620/0xa3630. A 92-entry table immediately before them at 0x177c10 has eight-byte entries. First words for indices 5, 6, 7, 80, 91 are 0xa4f30, 0xa526c, 0x9e718, 0xa25d4, 0xa30e4 (module addresses). **Guess** these dispatch the VM. Confirm on a live script before using them for warps. Look for script paths around 0x173e18 and the background/event format strings near 0x177bc0.

## BDPC (verified)

Twelve loose `common/*.dat` tables plus five members of `system/system_load.xap`. Little-endian u16 header size at +4 (32), count at +8 and stride at +10. Row i starts at 32 + i × stride. The u32 at +16, where present, equals count × stride. Add 32 for the pool base. For each listed reference use u32 **relative to pool**, 0xffffffff absent, zero valid. All 3,551 nonempty NUL-terminated CP932 pool entries have references. Each starts on a four-byte boundary. No unreferenced strings were dropped. The 1,956 inline slots start inside rows. Preserve padding and unknown tail fields. Limits on actual writes still need tracing.

| Table | Rows × stride (decimal) | Pool [base,end) | Pointer columns (hex) | Inline starts (hex) |
|---|---|---|---|---|
| card_param | 180 × 48 | 21e0–4858 | 1c,20 | — |
| card_param_equip | 176 × 48 | 2120–5c78 | 20,24 | — |
| card_param_event | 91 × 32 | b80–23e8 | 14,18,1c | — |
| card_param_orderly | 61 × 64 | f60–3934 | c,10,14,18 | 1c |
| card_param_tactics | 91 × 64 | 16e0–5304 | 8,c,10,14 | 18 |
| cmn_param | 351 × 80 | — | — | 8,28 |
| skilll_parameter | 59 × 176 | 28b0–3e00 | 14,18 | 1c,3c |
| wload_profile | 451 × 16 | 1c50–14030 | 0 | — |
| wload_special_parameter | 366 × 64 | 5ba0–e9b4 | 10,14 | 18 |
| system_load #0 at 60 | 278 × 80 | — | — | 8,28 |
| system_load #2 at 5880 | 179 × 48 | 21b0–4828 | 1c,20 | — |
| system_load #3 at a0a8 | 91 × 32 | b80–2a98 | 8,c,10 | — |
| system_load #4 at cb40 | 62 × 64 | fa0–1df0 | 14,18 | 1c |

**Original defect.** Member 0 row 78 (zero-based) at +8 has 30 bytes of valid text then a lone 0x91 before NUL. Preserve it as a raw byte on roundtrip. Never silently insert U+FFFD. Member 4 column 18 is all sentinel values. Entries with no identified text are card_param_chara, card_param_chara__, equip_parameter, system_load #1 and the unrelated menu/campaign/locate_list.dat. Warring States biographies in wload_profile and many table entries appear to be inherited material. Confirm usage in the debugger before excluding anything. Loose and embedded copies differ.

## Executable and system text

**Verified** in the plain B4 ELF and original PPSSPP mode and OSK screens. In segment zero, module address = file offset minus 0xc0. Two little-endian u32 pointers at file 0x1a30d4 and 0x1a73b0 contain 0x173268 and 0x190534, targeting CP932 学園モード at 0x173328 and ハイゼル at 0x1905f4. Use the relocation records described in [disc.md](disc.md), including split code references and interior pointers. Do not add 0xc0 to second-segment values.

* Scan both load segments, especially [0x16a000,0x1b4cd4) and [0x1b4d00,0x1b6104). CP932 debug text and game text coexist. Mode options start at 0x173328, description 0x173340, name prompts 0x1733c4 and 0x1733e4, name confirmation 0x173404. Speaker names around 0x1905f4, full names from 0x19070c. Trace callers to sort out developer logs.
* UTF-8 system messages include 0x172950, 0x175f90, 0x1768f8, 0x177f68–0x178034, 0x190cc4–0x190eb0 and install titles 0x19e0e4/0x19e100/0x19e11c. Some refer to 不如帰. UTF-16LE OSK headings 名字入力, 名前入力 and パック名入力 are at 0x1a30c0, 0x1a30ca and 0x1a31ac. The keyboard itself is firmware. See disc notes for PARAM.SFO.
* **Font leads, usage unconfirmed.** Horizontal text. The ELF references libfont.prx, two CCC conversion tables, and sizes 12 through 30 of df_gyosho5_72. Only 16, 22, 24 and 30 exist as font XAPs. Confirm by breaking at glyph submission for dialogue and menus separately before deciding widths or Latin coverage. No font license inferred from a filename.

## First dialogue in memory (verified)

After the [cold-boot route](graphics.md), run `python -X utf8 tools/survey_state.py` with the zstandard package. This checks the original qa-4 survey.ppst locally. The version 5, method 2 state has a Zstd payload with 32 MiB of RAM at decompressed offset 0x64. Addresses below are observations in this state, not invariants for a different scene or build.

* B4 loads at 0x08804000. The mode pointer resolves to 0x08977268. The opcode 5 table word resolves to 0x088a8f30.
* main_start.dat is intact at 0x09bc3880. The pointer at 0x09d9a864 is followed by 0x11f, the file offset of the next command (61). The first line is copied without its delimiters to 0x09d9a974. This is a promising VM cursor. Verify by stepping on to a second line before writing it. A separate pointer at 0x08f18028 precedes the full disc path.
* The five resident BDPCs match **loose** files. card_param_chara at 0x08e76a80 and cmn_param at 0x08e77ac0 match exactly. card_param_equip at 0x08a56ec0, card_param_event at 0x08a60f40 and skilll_parameter at 0x08a5cf00 match after resolving every listed pointer to its absolute RAM address and changing 0xffffffff to zero. None of the five requires system_load data to reproduce this state.
* The PGF headers identify DFPOPMix-W3 at 0x08db2e00 and DFGyoSho-Lt at 0x08da4100, 0x08e86040 and 0x08e923c0. Presence alone does not establish which face draws a given string.
