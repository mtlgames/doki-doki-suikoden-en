# UMD and archives

## Disc map (verified)

`python -X utf8 tools/recon.py check` reads the ISO identified by `rom.sha1`. It uses the local `tools/iso9660.py` reader and Python package `pyeboot` (tested with 0.3.0). The latter reads the standard PSP executable in a temporary directory. Keep dumps and art out of git.

* ISO9660, 381,472 sectors of 2,048 bytes (781,254,656 bytes), 8,226 files. UMD_DATA reports ULJS-00380. PARAM.SFO reports ULJS00380, disc version 1.02, firmware 6.37, title UTF-8 at file offset 428 in a 128-byte slot. XMB art is in PSP_GAME. The SYSDIR/UPDATE files are firmware.
* All relative asset names in these notes start in `/PSP_GAME/USRDIR/data/`. Counts across the disc by suffix are 3,619 at3, 3,450 xap, 983 BIN, 165 dat, 3 PNG, 2 SFO and one each of gim, pmf, bin and prx. The standalone GIM is a colour chart. The one movie is `movie/opening.pmf`. `module/libfont.prx` lives one directory above data.
* `/PSP_GAME/SYSDIR/EBOOT.BIN` starts at LBA 864, length 2,191,840, ~PSP module B4. Use the ELF returned by the library (2,191,497 bytes). BOOT.BIN at 54688 starts with zeros. Don't treat it as a second executable.
* ELF program headers at 52. First load is file [0xc0,0x1b4cd4), vaddr 0. Second load starts at 0x1b4d00, vaddr 0x1b4c18, filesz 0x1404, memsz 0x1e2e0. Relocations at 0x1b7118, size 0x5ff60. These are file offsets before loading. See [text](text.md) for the pointer examples.
* The ELF has 976 sequential `data/path NUL... number.BIN` pairs. Every path and corresponding `PSP_GAME/INSDIR/N.BIN` exists. The numbered resources use PGD containers. Examples include 1 = menu/2D/map_bg_01_c.xap, 49/50 = menu_save/menu_select, 976 = common/000.BIN. No script DAT in the list. This proves the index, not byte identity of installed copies. Test on a fresh memstick. Treat the optional install as a second asset source and check for stale Japanese copies before release.

## Identity build (verified)

`python -X utf8 -m pytest -q tests/test_identity.py` runs the build in a temporary directory and compares every byte to the pinned disc. The builder walks all 8,226 files in physical order, preserving directory sectors, inter-file gaps and final padding. It writes both byte orders of the volume size and each file's LBA and length. The fixed-layout writer rejects resized files.

For all 3,288 XapA archives, `tools/xap.py` rebuilds the 4,309 directory entries from the stored member streams. It preserves 743 gaps before members and trailing bytes in 1,701 archives. Unchanged LZ streams keep their original encoding. Other formats, including XapQ, the installed copies and EBOOT, pass through intact. This test does not establish how the game handles edited streams or relocated files.

## Free space

**Verified candidates only.** The 40,894,464 bytes of `common/000.BIN` at LBA 108848 are zero, but that file is explicitly named by the installer. Keep it intact. ELF zero run [0x1b6103,0x1b6678) overlaps the end of a load and the gap before relocations. Neither this nor BSS is permission to store data. Most script starts are spaced 16 sectors apart. Sector gaps are not part of their file sizes. No existing slack is proven safe. Prefer replacing within the current sector allocation, then appending at or beyond LBA 381472 with updated ISO metadata if needed. Prove that the loader uses the new LBA and accepts the new size on a cold boot. Keep each untouched file in place.

## XapA and LZ (verified)

`tools/xap.py` reads the 3,288 XapA files. The 16-byte header is little-endian magic, u16 count, u16 version 4, u32 reserved, u32 directory end. Each 16-byte entry holds tag[4], stored length, expanded length and absolute member offset (three u32s). Tags have reversed extensions, including MIG (GIM), OMG (GMO), TAD (DAT) and GNP (PNG). Use the entry's offset, never the end of its predecessor.

Method ASCII 0 is plain. Method ASCII 2 starts with u32 total compressed length including itself. Read flag bytes low bit first. Zero copies one literal. One consumes a little-endian word, low 12 bits backward distance, high nibble plus two bytes to copy. High nibble zero instead takes another byte plus 18 for length. Overlap repeats. No terminator. The decoder at ELF file 0xb7ab4 agrees with all 1,077 MIG2s. `survey.py` expanded every ordinary member including 1,857 PPM2s. The test recompresses a real title image and checks decoded bytes. A new compressed stream need not match the old one. Reuse originals in the identity build.

**Separate formats.** Of 4,309 XapA entries, common/deck_card_info.xap has one unknown method (0xb2). 161 other .xap files and system/dummy_card.bin have XapQ headers. common/deck_chache_data.xap has neither header. [Additional inventory](additional.tsv) includes all 164 paths and their installed slot if present. No assumption that these are plain LZ. Several have names and themes matching older war-game material in the ELF. Reachability is unproven, so they remain in the graphics survey.
