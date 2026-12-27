# Japanese text inventory

Run `python -X utf8 -m pytest -q tests/test_extract.py` from the root with the original UMD and pyeboot. It checks the committed [script files](../../script/) against a fresh read of the disc identified by rom.sha1. No emulator, pre-existing dump or skill installation is needed.

On a clean tree without script files, `python -X utf8 -m tools.extract` writes the JSON. It refuses existing files before writing anything. **Using --force erases translations.** The target field defaults to `en` and can be set with `--lang`.

| Source | Files | Rows | Text bytes |
|---|---:|---:|---:|
| Scenario DAT | 152 | 8,429 | 401,362 |
| BDPC | 17 | 5,507 | 210,475 |
| Plain B4 ELF | 1 | 496 | 13,598 |
| PARAM.SFO title | 1 | 1 | 27 |
| Total | 171 | 14,433 | 625,462 |

## Fields

* IDs agree with the [debug viewer](debug.md#viewer) where it supports the encoding and box. Keep IDs distinct even for identical text. The original byte offset is local to the DAT, unpacked member, ELF or SFO. JSON numbers are decimal. The `max` field gives the original payload byte count without the delimiter or terminator. It says nothing about the width on screen or permission to use padding. Keep this source length when adding measured widths.
* The original `jp` field uses `{lf}` for each line feed. Literal backslash followed by n stays literal, including in opcode 999. Preserve spaces, names such as `@pl` and `@p`, format arguments and colour controls in context. The scenario and BDPC codec uses [jp.tbl](../../tbl/jp.tbl). System codecs use separate character tables built from the ELF repertoire for each encoding. The only raw escape is the incomplete CP932 lead byte in `db:system_load.0:78:8`.
* Empty arrays preserve source coverage for the scenario stub and four BDPCs without text. Empty inline slots and two fullwidth spacing constants are marked `data`. The initial `box` values group candidates for investigation. Confirm real display paths before assigning pixel limits. The ELF includes suspected logs and inherited content, and some opcode 5 fields appear to be placeholders.

## Coverage and addressing

The test walks all 748,317 scenario bytes independently of the [viewer index](../../tools/debug/catalog.py), validating 224 body-relative jumps and all seven arguments of 27,639 commands. It matches the exact offsets and lengths of every nonempty text argument, including the newline-only credit. The ID includes the original command number and the choice argument where applicable. The `speaker` field preserves argument 3 of opcodes 5 and 7 as written. Verify its interpretation on screen. Recalculate the jump destinations after resizing fields.

In the [BDPC map](text.md#bdpc-verified), `ptr` is the offset of the pool-relative u32. All 3,551 distinct pool strings are referenced once. The test checks each nonzero run in the pool, including target zero, and consumes each entry exactly once. The other 1,956 records are inline, including 174 empty slots. Preserve the other bytes in each row and the 0xffffffff sentinels. Use `system_load.N` for the zero-based XapA member.

The [literal reader](../../tools/literals.py) indexes the two load segments and checks references in the B4 literal area. Each ELF `ptr` key is a byte displacement into its string. Values are lists of sites, each either a single R_MIPS_32 file offset or a HI16 and LO16 pair. Treat split references as candidates. Check the instructions before repointing, including shared high halves and indexed loads at +21 and +22 into the message at 0x172b2c. Keep the adjacent OSK headings at 0x1a30c0 and 0x1a30ca together until the second address calculation is verified. The SFO `ptr` identifies the offset word in the TITLE directory entry. Its 128-byte storage includes the terminator.

The ELF has 433 CP932 entries including selected ASCII menu labels and formatting strings, 56 UTF-8 entries and seven UTF-16LE entries. The pointer at 0x178000 targets 0x177f68, immediately after a binary 0x22. A separate CP932 message begins at 0x1908ff. Do not assume four-byte alignment. Exclude jump table words at 0x16b220, 0x16b330 and 0x1767c0, the character conversion table near 0x190a70, numeric data around 0x1a2a45, pathnames, module names, firmware update files and save identifiers.

## Limits

The test also searches unmasked bytes for kana runs in the source banks and both ELF loads. For a slower resource survey, run `python -X utf8 tools/text_sweep.py`. It checks loose game data and XapA members for kana and padded speaker names. It expands methods 0 and 2 and scans unknown wrappers as stored. Repeated pixel values in textures and models can look like strings. These scans cannot prove the absence of code-built text, graphics text or text inside opaque resources and optional installed copies. Review [additional resources](additional.tsv) and the [graphics survey](graphics.md) during the marker and QA tours.

The phase 4 sweep read 329 loose resources and 4,309 top-level XapA members. Outside the mapped DAT and BDPC banks the only padded name matches were single characters in nine ITOM motion resources (BPM2). The matching bytes end binary words surrounded by numeric data, for example at 0x31f62 in member 1 of mp/adv/mp_adv04_ogw_1_1.xap. Leave them intact. The tutorial's nested archive contains 22 plain MIG0 images.
