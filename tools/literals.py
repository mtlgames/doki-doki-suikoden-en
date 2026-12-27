"""B4 literal references. All offsets here are in the plain ELF file."""
from collections import defaultdict
import re
import struct

# The OSK headings and default pack name and numbers are wide strings.
# The second name prompt is reached relative to the first.
WIDE = (0x1769a8, 0x1769b4, 0x1769b8, 0x1769bc, 0x1a30c0, 0x1a30ca, 0x1a31ac)
ASCII = (0x172c7c, 0x172c88, 0x172c94, 0x172ca0, 0x172cac, 0x172cb8,
         0x172cc8, 0x172cd4, 0x174f88, 0x176868, 0x176884, 0x17689c,
         0x1768ac, 0x190790)
JAPANESE = re.compile("[　-ヿ一-龠！-～]")


def references(elf):
    """Index R_MIPS_32 and HI16/LO16 sites by file offset of the target.

    A shared HI can serve several LO instructions. Keep both sites so a
    later relocator can detect when changing one would break its siblings.
    """
    refs = defaultdict(list)
    loads = []
    for index in range(3):
        kind, base, _, _, size = struct.unpack_from("<5I", elf, 52 + 32 * index)
        if kind == 1:
            loads.append((base, size))
        elif kind == 0x700000a0:
            records = struct.iter_unpack("<II", elf[base:base + size])
    pending = high = []
    for offset, flags in records:
        kind = flags & 255
        site = loads[flags >> 8 & 255][0] + offset
        base, size = loads[flags >> 16]
        if kind == 4:  # J/JAL
            continue
        if kind == 2:
            value, = struct.unpack_from("<I", elf, site)
            if value < size:
                refs[base + value].append([site])
        elif kind == 5:
            pending.append(site)
        elif kind == 6:
            if pending:
                high = pending
                pending = []
            low, = struct.unpack_from("<h", elf, site)
            for upper in high:
                hi, = struct.unpack_from("<H", elf, upper)
                value = (hi << 16) + low
                if 0 <= value < size:
                    refs[base + value].append([upper, site])
        else:
            raise ValueError(f"unknown B4 relocation {kind}")
    if pending:
        raise ValueError("unpaired HI16")
    return refs


def literals(elf):
    """Yield start, end (before NUL), encoding and all relocation sites.

    The two nonzero offsets within 172b2c are indexed byte loads. Record
    these as potential interior references, never as separate suffixes.
    """
    refs = references(elf)
    words = {site[0] for group in refs.values() for site in group if len(site) == 1}
    end = 0
    for pos in sorted(refs.keys() | set(WIDE)):
        if pos < end or pos in words:
            continue
        if pos in WIDE:
            stop = next(i for i in range(pos, len(elf), 2) if elf[i:i+2] == b"\0\0")
            enc = "utf-16le"
        elif 0x16ac00 <= pos < 0x19f500:
            stop = elf.index(b"\0", pos)
            raw = elf[pos:stop]
            if pos in ASCII:
                enc = "cp932"
            else:
                if raw.isascii():
                    continue
                for enc in ("utf-8", "cp932"):
                    try:
                        text = raw.decode(enc)
                    except UnicodeDecodeError:
                        continue
                    if JAPANESE.search(text) and all(c.isprintable() or c in "\n\r\t　" for c in text):
                        break
                else:
                    continue
        else:
            continue
        end = stop
        sites = {str(i-pos): refs[i] for i in range(pos, stop) if i in refs}
        yield pos, stop, enc, sites
