"""Search unmasked game data for Japanese runs and padded speaker names."""
from collections import Counter
import re

from recon import DATA, ISO, check_rom, iso9660, plain_elf, xap


def blocks(disc):
    for path, sector, length, _ in iso9660.listing(disc):
        if not path.startswith(DATA) or not path.endswith((".dat", ".bin", ".xap", ".gim")):
            continue
        name = path.removeprefix(DATA)
        disc.seek(sector * 2048)
        data = disc.read(length)
        if data.startswith(b"XapA"):
            for i, entry in enumerate(xap.directory(data)):
                tag, size, _, start = entry
                if tag[-1:] in (b"0", b"2"):
                    raw = xap.payload(data, entry)
                else:
                    raw = data[start:start + size]
                yield f"{name}#{i}", tag.decode("ascii", "replace"), raw
        else:
            yield name, "loose", data


def patterns(elf):
    names = [s.decode("cp932") for start, end in ((0x1905f4, 0x190648), (0x19070c, 0x190790))
             for s in elf[start:end].split(b"\0") if s]
    yield "kana", re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){4,}")
    yield "unicode", re.compile(rb"(?:\xe3[\x81-\x83][\x80-\xbf]){3,}|(?:[\x41-\x96\xa1-\xf6]\x30){4,}")
    for encoding in ("cp932", "utf8", "utf-16le"):
        pad = b"\0\0" if encoding == "utf-16le" else b"\0"
        # Extra padding distinguishes a single kanji from most binary matches.
        keys = [re.escape(n.encode(encoding)) + (pad if len(n) > 1 else b"\0" * 4)
                for n in names]
        yield encoding, re.compile(b"|".join(keys))


def main():
    check_rom.check()
    with ISO.open("rb") as disc:
        _, lba, size, _ = next(e for e in iso9660.listing(disc) if e[0].endswith("/SYSDIR/EBOOT.BIN"))
        disc.seek(lba * 2048)
        scans = list(patterns(plain_elf(disc.read(size))))
        kinds = Counter()
        hits = Counter()
        for name, tag, raw in blocks(disc):
            kinds[tag] += 1
            for label, regex in scans:
                first = regex.search(raw)
                if first:
                    mapped = name.startswith(("script/", "system/system_load.xap#")) or (
                        name.startswith("common/") and name.endswith(".dat"))
                    if not mapped:
                        print(name, tag, label, hex(first.start()), first.group()[:24].hex())
                    hits[tag, label] += 1
    print(kinds)
    print(hits)


if __name__ == "__main__":
    main()
