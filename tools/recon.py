"""Check the phase 1 map against the supported disc. Run from the repo root."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import struct
import tempfile

if __package__:
    from . import check_rom, iso9660, xap
else:
    import check_rom
    import iso9660
    import xap

DOC = Path("docs/re")
DATA = "/PSP_GAME/USRDIR/data/"
ISO = Path("rom/Doki Doki Suikoden.iso")
# BDPC record offsets, in bytes. Slot ends are upper bounds, not safe write limits.
# Each row describes pool references, then inline string starts.
LAYOUT = {
    "card_param": ((28, 32), ()),
    "card_param_chara": ((), ()),
    "card_param_chara__": ((), ()),
    "card_param_equip": ((32, 36), ()),
    "card_param_event": ((20, 24, 28), ()),
    "card_param_orderly": ((12, 16, 20, 24), (28,)),
    "card_param_tactics": ((8, 12, 16, 20), (24,)),
    "cmn_param": ((), (8, 40)),
    "equip_parameter": ((), ()),
    "skilll_parameter": ((20, 24), (28, 60)),
    "wload_profile": ((0,), ()),
    "wload_special_parameter": ((16, 20), (24,)),
    "system_load.0": ((), (8, 40)),
    "system_load.1": ((), ()),
    "system_load.2": ((28, 32), ()),
    "system_load.3": ((8, 12, 16), ()),
    "system_load.4": ((20, 24), (28,)),
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def database(name, data, chars):
    magic, offset, _, count, stride, _, pool = struct.unpack_from("<4s4HII", data)
    require(magic == b"BDPC" and offset == 32, name)
    refs, inline = LAYOUT[name]
    end = offset + count * stride
    require(end <= len(data) and (pool == count * stride if refs else end == len(data)), name)
    strings = {m.start(): m.group() for m in re.finditer(rb"[^\0]+", data[end:])}
    used = set()
    for pos in range(offset, end, stride):
        for col in refs:
            ptr, = struct.unpack_from("<I", data, pos + col)
            if ptr != 0xffffffff:
                require(ptr % 4 == 0 and ptr in strings, f"{name} {pos + col:#x} -> {ptr:#x}")
                used.add(ptr)
        for col in inline:
            raw = data[pos + col:pos + stride].split(b"\0")[0]
            require(len(raw) < stride - col, f"{name} {pos + col:#x}")
            # The original truncates one garment name after a lead byte.
            if (name, pos, col) == ("system_load.0", 32 + 78 * 80, 8):
                require(len(raw) == 31 and raw[-1] == 0x91, "unexpected garment name")
                raw = raw[:-1]
            chars.update(raw.decode("cp932"))
    require(used == strings.keys(), f"{name} missing pool entries {strings.keys() - used}")
    for raw in strings.values():
        chars.update(raw.decode("cp932"))
    return len(strings), count * len(inline)


def script(path, data, chars, counts):
    header, body = data.split(b"lbed\n", 1)
    require(header.startswith(b"lbst\n"), path)
    labels = header.splitlines()[1:]
    records = list(re.finditer(rb"(?m)^\d+,", body))
    starts = {m.start() for m in records}
    require(0 in starts, path)
    for line in labels:
        label, target = line.split(b",")
        require(label and int(target) in starts, f"{path}: {line!r}")
    text = body.decode("cp932")
    require(text.encode("cp932") == body, path)
    chars.update(text)
    for row in re.split(r"\n(?=\d+,)", text.rstrip("\n")):
        fields = row.split(",")
        op = int(fields[0])
        require(len(fields) == 8, f"{path}: {row!r}")
        counts[op] += 1
        for i, value in enumerate(fields):
            if not value.isascii():
                require(i in {5: (1,), 6: (1, 2, 3), 7: (1,), 80: (2,), 999: (1,)}.get(op, ()), path)
    return len(labels), len(records)


def plain_elf(data):
    import pyeboot
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "EBOOT.BIN"
        dst = Path(tmp) / "B4.elf"
        src.write_bytes(data)
        pyeboot.decrypt(str(src), str(dst))
        elf = dst.read_bytes()
    require(elf.startswith(b"\x7fELF") and len(elf) == 2191497, "unexpected ELF")
    return elf


def executable(data, files):
    elf = plain_elf(data)
    for ptr, addr, label in [(0x1a30d4, 0x173328, "学園モード"), (0x1a73b0, 0x1905f4, "ハイゼル")]:
        require(struct.unpack_from("<I", elf, ptr)[0] + 192 == addr, label)
        require(elf.startswith(label.encode("cp932") + b"\0", addr), label)
    require(elf.startswith("どきどきすいこでん".encode(), 0x19e0e4), "install title")
    mapping = re.findall(rb"data/([^\0]+)\0+(\d+)\.BIN\0", elf)
    require(len(mapping) == 976, "install list")
    for num, (path, dest) in enumerate(mapping, 1):
        require(int(dest) == num and DATA + path.decode() in files, path)
        require(f"/PSP_GAME/INSDIR/{num}.BIN" in files, num)
    return mapping


def inventory(disc):
    files = {p: (a, b) for p, a, b, _ in iso9660.listing(disc)}

    def read(path):
        lba, size = files[path]
        disc.seek(lba * 2048)
        return disc.read(size)

    require(len(files) == 8226 and disc.seek(0, 2) == 781254656, "disc layout")
    require(read("/PSP_GAME/PARAM.SFO").startswith("どきどきすいこでん".encode(), 428), "SFO")
    mapping = executable(read("/PSP_GAME/SYSDIR/EBOOT.BIN"), files)
    require(not any(read(DATA + "common/000.BIN")), "changed install padding")
    chars = set()
    counts = Counter()
    pools = slots = 0
    scripts = ["file\tlba\tbytes\tlabels\tcommands"]
    kinds = Counter()
    opaque = ["file\tbytes\tinstall"]
    installed = {p.decode(): i.decode() for p, i in mapping}
    for path, (lba, size) in sorted(files.items()):
        name = path.removeprefix(DATA)
        if name.startswith("script/") and name.endswith(".dat"):
            labels, records = script(name, read(path), chars, counts)
            scripts.append(f"{name}\t{lba}\t{size}\t{labels}\t{records}")
        if name.startswith("common/") and name.endswith(".dat"):
            n, m = database(Path(name).stem, read(path), chars)
            pools += n
            slots += m
        if name.endswith((".xap", ".bin")):
            raw = read(path)
            if raw.startswith(b"XapA"):
                entries = list(xap.directory(raw))
                kinds.update(e[0] for e in entries)
                if name == "system/system_load.xap":
                    for i, e in enumerate(entries):
                        n, m = database(f"system_load.{i}", xap.payload(raw, e), chars)
                        pools += n
                        slots += m
                if name == "menu/main/menu_title1.xap":
                    img = xap.payload(raw, entries[1])
                    require(img.startswith(b"MIG.00.1PSP") and xap.unpack(xap.pack(img), len(img)) == img, name)
                if all(e[0][-1:] in (b"0", b"2") for e in entries):
                    continue
            opaque.append(f"{name}\t{size}\t{installed.get(name, '-')}")
    require(len(scripts) == 153 and sum(counts.values()) == 27639 and counts[5] == 8071, counts)
    require(sum(int(r.split("\t")[3]) for r in scripts[1:]) == 224, "jump count")
    require((pools, slots) == (3551, 1956), "BDPC coverage")
    require(sum(kinds.values()) == 4309 and kinds[b"MIG2"] == 1077 and kinds[b"MIG0"] == 44, kinds)
    require(len(opaque) == 165, "additional asset count")
    print(f"152 scripts, 224 labels, 27639 commands, {pools} pool strings, {slots} inline slots")
    print(f"{len(opaque)-1} additional resources to track, {sum(kinds.values())} XapA members")
    table = ["# CP932 characters in scenario commands and BDPC fields, plus printable ASCII.",
             "# Field controls are handled outside the codec.", "00={end}", "0A={lf}"]
    for ch in sorted(chars | set(map(chr, range(32, 127))), key=lambda c: c.encode("cp932")):
        if ch != "\n":
            table.append(ch.encode("cp932").hex().upper() + "=" + (r"\s" if ch == " " else ch))
    return {DOC / "scripts.tsv": scripts, DOC / "additional.tsv": opaque, Path("tbl/jp.tbl"): table}


def check_docs():
    for doc, terms in {
        "README.md": ["graphics.md", "text.md", "disc.md"],
        "disc.md": ["XapA", "XapQ", "Free space", "976", "1b6103"],
        "text.md": ["CP932", "lbed", "BDPC", "0x1a30d4", "system_load", "@pl", "0x91"],
        "graphics.md": ["graphics.tsv", "opening.pmf", "recon.ppst", "additional.tsv", "credits"],
    }.items():
        contents = (DOC / doc).read_text(encoding="utf8")
        for term in terms:
            require(term in contents, f"{doc} missing {term}")
    # Validate each survey location and all the known variants, including masks.
    index = (DOC / "graphics.tsv").read_text(encoding="utf8").splitlines()
    keys = set()
    refs = set()
    groups = Counter()
    with ISO.open("rb") as disc:
        files = {p: (a, b) for p, a, b, _ in iso9660.listing(disc)}
        last = None
        for row in index[1:]:
            key, group, name, part, pos, digest = row.split("\t")
            source = name if name.startswith("/") else DATA + name
            ref = (source, int(part), int(pos))
            require(ref not in refs, row)
            refs.add(ref)
            keys.add(int(key))
            groups[group] += 1
            if last != (source, part):
                lba, size = files[source]
                disc.seek(lba * 2048)
                raw = disc.read(size)
                if source.endswith(".xap"):
                    raw = xap.payload(raw, list(xap.directory(raw))[int(part)])
                last = (source, part)
            blob = raw[int(pos):]
            if blob.startswith(b"MIG.00.1PSP"):
                blob = blob[:16 + struct.unpack_from("<I", blob, 20)[0]]
            else:
                require(blob.startswith(b"\x89PNG"), name)
            require(sha256(blob).hexdigest() == digest, row)
    for first, end in [(464, 582), (737, 795), (1171, 1182), (1327, 1342)]:
        require(set(range(first, end)) <= keys, f"missing texture in {first}..{end-1}")
    require({0, 1, 2, 56, 176, 181, 185, 186, 188, 190, 230, 235, 584, 585, 620,
             1027, 1028, 1029, 1041, 1064, 1068, 1072, 1076, 1081, 1085, 1091, 1096,
             1098, 1165, 1166, 1167, 1314, 3579, 3580, 3581} <= keys, "missing UI")
    minimum = Counter(logo=10, install=1, battle=10, banners=18, skill=118, names=58,
                      menu=12, chapter=13, uniform=16, signs=32, inspect=181, tutorial=15)
    require(len(keys) >= 326 and groups >= minimum, f"missing survey entries {minimum - groups}")
    print(f"{len(keys)} surveyed textures at {len(refs)} verified disc locations")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "preview"))
    mode = ap.parse_args().mode
    check_rom.check()
    with ISO.open("rb") as disc:
        manifest = inventory(disc)
    for path, lines in manifest.items():
        if mode == "preview":
            target = Path("work/recon") / path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(lines) + "\n", encoding="utf8")
        else:
            require(path.read_text(encoding="utf8").splitlines() == lines, str(path))
    if mode == "check":
        check_docs()
        print("phase 1 recon ok")


if __name__ == "__main__":
    main()
