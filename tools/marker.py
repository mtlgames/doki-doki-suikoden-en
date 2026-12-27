"""Build and measure the diagnostic PSP disc. Run from the root with -m tools.marker."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import extract, iso9660, layout
from .recon import DATA, ISO, plain_elf, require

ROM = Path("build/marker.iso")
OUT = Path("work/qa/marker")
FORMAT = re.compile(r"%[-+ 0-9.]*[dsu]")


def number(i, width):
    code = ""
    for _ in range(width):
        i, digit = divmod(i, 36)
        code = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[digit] + code
    require(i == 0, "marker overflow")
    return code


def field(code, size):
    tag = "[" + code + "]"
    if size < len(tag):
        return code[:size]
    return (tag + " The quick brown fox jumps over the lazy dog. 0123456789" * 5)[:size]


def scenario(data, mapping):
    """Substitute entire fields, then rebuild body-relative label positions."""
    head, body = data.split(b"lbed\n", 1)
    base = len(head) + 5
    new = bytearray()
    starts = {}
    for m in extract.RECORDS(body):
        starts[m.start()] = len(new)
        args = m[0].removesuffix(b"\n").split(b",")
        pos = base + m.start()
        for i, arg in enumerate(args):
            if pos in mapping:
                value = mapping.pop(pos)
                require(b"," not in value and b"\0" not in value, "scenario delimiter")
                args[i] = value
            pos += len(arg)+1
        new.extend(b",".join(args)+b"\n")
    require(not mapping, f"unmatched fields {list(mapping)[:3]}")
    return re.sub(rb",(\d+)\n", lambda m: b"," + str(starts[int(m[1])]).encode()+b"\n",
                  head) + b"lbed\n" + new


def sign(data):
    import pyeboot
    with TemporaryDirectory() as tmp:
        elf = Path(tmp)/"B4.elf"
        out = Path(tmp)/"EBOOT.BIN"
        elf.write_bytes(data)
        pyeboot.sign(str(elf), str(out), "1")
        signed = out.read_bytes()
    require(signed.startswith(b"~PSP") and plain_elf(signed) == data, "re-sign mismatch")
    return signed


def popup_width(data):
    """B4 popup width in half cells. Addresses are relative to the module."""
    def edit(addr, original, new):
        pos = addr + 0xc0
        require(len(original) == len(new), "patch length")
        fmt = "<" + "I"*len(original)
        require(struct.unpack_from(fmt, data, pos) == original, hex(addr))
        struct.pack_into(fmt, data, pos, *new)

    # In the LF branch delay slot: sltiu t8,t7,128. Count ordinary
    # glyphs as 2 - t8. Existing @ control handling stays in place.
    edit(0x92f18, (0,), (0x2df80080,))
    edit(0x92f34, (0x55e8001c, 0x26520001),
         (0x55e80030, 0x26520002))  # bnel t7,t0,92ff8 / addiu s2,s2,2
    # Round the widest line up to whole cells before the yes/no minimum.
    # Share the first return sequence at 92fe0, freeing its duplicate.
    edit(0x92fc8, (0x8e0400dc, 0x34050001, 0x14850009),
         (0x1000000d, 0x24420001, 0x14850003))
    edit(0x92ff8, (0x8fb00200, 0x8fb10204, 0x8fb20208, 0x8fbf020c, 0x03e00008, 0x27bd0210),
         (0x1000ffeb, 0x02589023,  # b 92fa8 / subu s2,s2,t8
          0x00021042, 0x8e0400dc,  # srl v0,v0,1 / lw a0,dc(s0)
          0x1000fff1, 0x34050001)) # b 92fd0 / ori a1,zero,1


def patch(files, output=ROM):
    """Use existing allocations where possible. Append growing files sector-aligned."""
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        temp = Path(tmp)/"marker.iso"
        shutil.copyfile(ISO, temp)
        with temp.open("r+b") as disc:
            end = ISO.stat().st_size
            for path, lba, size, off in iso9660.listing(disc):
                if path not in files:
                    continue
                data = files.pop(path)
                if len(data) > size:
                    lba = end // 2048
                    end += (len(data)+2047)//2048*2048
                disc.seek(lba*2048)
                disc.write(data)
                disc.seek(off+2)
                disc.write(iso9660._both(lba)+iso9660._both(len(data)))
            require(not files, "missing ISO entries")
            disc.truncate(end)
            disc.seek(iso9660.PVD+80)
            disc.write(iso9660._both(end//2048))
        temp.replace(output)


def marker(r, code, kind, limit):
    jp, n = r["jp"], r["max"]
    if r["id"] == "elf:173404":
        return "@c1%s %s\n\n" + field(code, 30)
    if r["id"] == "elf:173940":
        return "@c1" + field(code, 38)
    if r["id"] in ("elf:174c6c", "elf:173430"):
        return "@c1" + "\n".join(field(code, n) for n in (22, 36, 34))
    if r["id"] in ("elf:1733c4", "elf:1733e4"):
        return "@c1" + field(code, 28)
    if r["id"] == "elf:173340":
        return field(code, 24) + "\n,＠\x60{|}~^[]＼"
    if r["id"] == "elf:1769a8":
        return "［" + "".join(chr(ord(c)+0xfee0) for c in code) + "］"
    if r["id"] == "elf:176610":
        return "%s" + code + "Y %s" + code + "N"
    if kind == "scenario":
        if r["op"] == 80:
            return "\n".join(field(code, 40) if s else "" for s in jp.split("{lf}"))
        if r["op"] == 6:
            return field(code, 42)
        if r["id"] == "main_start:21":
            return "\n".join([field(code, 48), "ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqr",
                              "stuvwxyz 0123456789 !?\"#$%&'()*+-./:;<=>[\\]^_"])
        if r["id"] == "date_har_01:40":
            return field(code, 48) + "\n" + field(code, 48) + "\n" + field(code, 45)
        if r["id"] == "date_har_01:23":
            return field(code, 16) + " @pl / @p"
        return field(code, 48)
    if kind == "sfo":
        return field(code, 24)
    if kind == "db":
        if r["box"] in ("cmn_param.8", "skilll_parameter.1c"):
            return field(code, limit)
        if r["box"] == "skilll_parameter.3c":
            return "\n".join(field(code, 22) for _ in range(5))
        return field(code, min(max(n, 3), limit))
    n //= 2 if r["encoding"] == "utf-16le" else 1
    prefix = jp[:3] if jp.startswith("@c") else ""
    fmt = " ".join(FORMAT.findall(jp))
    if n-len(prefix+fmt) < len(code):
        return jp.replace("{lf}", "\n")
    room = min(n-len(prefix+fmt), limit-len(fmt))
    return prefix + field(code, room) + fmt


def inventory():
    files = {}
    log = []
    limits = layout.boxes()
    idx = 0
    for path, source, kind in extract.sources():
        rows = json.loads(path.read_text(encoding="utf8"))
        if not rows or path.stem.startswith("system_load."):
            continue
        data = bytearray(source)
        mapping = {}
        for i, r in enumerate(rows):
            if r["status"] == "data":
                continue
            if kind == "elf":
                code = number(i, 2)
            else:
                code = number(idx, 3)
                idx += 1
            groups = layout.groups(r)
            if groups.startswith("-") and groups != "-metadata":
                continue
            limit = min((limits[k][0] for k in groups.split() if k in limits), default=12)
            text = marker(r, code, kind, limit)
            log.append((code, r, text))
            pos, n = r["offset"], r["max"]
            value = text.encode(r["encoding"])
            if kind == "scenario":
                mapping[pos] = value
            else:
                if kind == "sfo":
                    n = r["capacity"]
                    struct.pack_into("<I", data, r["ptr"]-8, len(value)+1)
                if kind == "db" and len(value) > n:
                    capacity = 3 if "ptr" in r else {
                        "cmn_param.8": 31, "skilll_parameter.1c": 31, "skilll_parameter.3c": 115
                    }[r["box"]]
                    require(len(value) <= capacity and not any(data[pos+n:pos+len(value)+1]), r["id"])
                    n = len(value)
                require(len(value) <= n, r["id"])
                data[pos:pos+n] = value.ljust(n, b"\0")
        if kind == "scenario":
            files[DATA+path.with_suffix(".dat").as_posix()] = scenario(source, mapping)
        elif kind == "elf":
            popup_width(data)
            files[extract.EBOOT] = sign(data)
        elif kind == "db" and data != source:
            files[DATA+"common/"+path.stem+".dat"] = data
        elif kind == "sfo":
            files[extract.SFO] = data
    return files, log


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    files, log = inventory()
    print(len(files), "files", len(log), "fields", max(map(len, (v for k,v in files.items() if "/script/" in k))))
    patch(files)
    with (OUT/"index.tsv").open("w", encoding="utf8") as f:
        for code, r, text in log:
            print(code, r["id"], r["box"], text.replace("\n", r"\n"), sep="\t", file=f)
    return log


def export(log):
    import unicodedata
    limits = layout.boxes()
    marked = {r["id"]: (code, text) for code, r, text in log}
    ids, seen, glyphs = set(), set(), set()
    with ((OUT/"text.tsv").open("w", encoding="utf8") as text,
          (OUT/"sources.tsv").open("w", encoding="utf8") as sources,
          (OUT/"jp-tight.tsv").open("w", encoding="utf8") as tight):
        for path in sorted(Path("script").rglob("*.json")):
            for r in json.loads(path.read_text(encoding="utf8")):
                key = r["id"]
                require(key not in ids, key)
                ids.add(key)
                groups = layout.groups(r)
                print(key, groups, sep="\t", file=sources)
                if groups.startswith("-"):
                    continue
                code, raw = marked[key]
                require(code in unicodedata.normalize("NFKC", raw), key+" missing marker")
                require(FORMAT.findall(raw) == FORMAT.findall(r["jp"]), key+" format")
                if key in ("main_start:21", "elf:173340"):
                    glyphs.update(unicodedata.normalize("NFKC", raw))
                jp, en = layout.drawn(r["jp"]), layout.drawn(raw)
                if key == "elf:176610":
                    jp, en = jp.replace("%s", ""), en.replace("%s", "")
                for i, name in enumerate(groups.split()):
                    seen.add(name)
                    if not layout.fits(name, jp, limits[name]):
                        print(key, name, r["jp"], sep="\t", file=tight)
                    require(layout.fits(name, en, limits[name]), f"{key} {name} exceeds marker budget")
                    print(key + (f"#{i+1}" if i else ""), name, jp.replace("\n", r"\n"),
                          en.replace("\n", r"\n"), sep="\t", file=text)
    require(len(ids) == 14433 and seen == limits.keys(), f"inventory {len(ids)}, {seen ^ limits.keys()}")
    require(set(map(chr, range(32, 127))) <= glyphs, "incomplete glyph test")
    print(f"{len(ids)} source rows, {len(seen)} windows, printable ASCII covered", flush=True)


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], check=True)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(log):
    from .skill import SCRIPTS
    export(log)
    run("tools/smoke.py", ROM)
    files = [ROM, Path("tools/ppsspp-headless/PPSSPPHeadless.exe"),
             Path(SCRIPTS)/"psp.py", Path("tools/routes/recon.txt"),
             Path("tools/debug/scenes.tsv"), Path(__file__), Path("docs/boxes.tsv"),
             *sorted(Path("tools/debug").glob("*.py"))]
    shots = sorted({Path(row[2]) for row in layout.boxes().values()} | {OUT/"name_test.png"})
    receipt = OUT/"tour.sha256"

    def hashes():
        return "".join(f"{sha(p)}  {p.as_posix()}\n" for p in files+shots)

    if not (receipt.exists() and all(p.is_file() for p in shots) and receipt.read_text() == hashes()):
        run("tools/debug/scene_states.py", "regen", "--rom", ROM, "--out", OUT, "--only",
            "options", "install", "ending", "shop", "details", "skills", "gear", "equipment",
            "pause", "save", "quit", "rename", "use", "item_info", "unit", "results",
            "--ids", "date_har_01:93:1", "date_har_01:97", "date_har_01:13", "main_start:23",
            "date_har_01:40", "date_har_01:23")
        run("tools/debug/measure.py")
        receipt.write_text(hashes())
    run("tools/skill.py", "boxes.py", OUT/"text.tsv", "docs/boxes.tsv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "check"])
    args = parser.parse_args()
    log = build()
    if args.action == "check":
        check(log)
