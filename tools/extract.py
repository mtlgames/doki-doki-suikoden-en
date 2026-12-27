"""Extract script JSON from the pinned Japanese disc. Run as python -m tools.extract."""
import argparse
import json
from pathlib import Path
import re
import struct

from . import check_rom, iso9660, xap
from .debug.catalog import index
from .literals import literals
from .recon import DATA, ISO, LAYOUT, plain_elf, require
from .tbl import Table

RECORDS = re.compile(rb"(?ms)^(\d+),.*?(?=^\d+,|\Z)").finditer
BOXES = {5: "dialogue", 6: "choice", 7: "reply", 80: "credits", 999: "unused?"}
SFO = "/PSP_GAME/PARAM.SFO"
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"
SYSTEM = DATA + "system/system_load.xap"


def sources():
    """JSON path, bytes in source coordinates, and kind, including empty banks."""
    check_rom.check()
    with ISO.open("rb") as disc:
        for path, lba, size, _ in sorted(iso9660.listing(disc)):
            scenario = path.startswith(DATA + "script/") and path.endswith(".dat")
            common = path.startswith(DATA + "common/") and path.endswith(".dat")
            if not (scenario or common or path in (SYSTEM, SFO, EBOOT)):
                continue
            disc.seek(lba * 2048)
            data = disc.read(size)
            if scenario:
                yield Path(path.removeprefix(DATA)).with_suffix(".json"), data, "scenario"
            elif common:
                yield Path("script/db", Path(path).stem + ".json"), data, "db"
            elif path == SYSTEM:
                for i, entry in enumerate(xap.directory(data)):
                    yield Path(f"script/db/system_load.{i}.json"), xap.payload(data, entry), "db"
            elif path == SFO:
                yield Path("script/system/title.json"), data, "sfo"
            else:
                yield Path("script/system/elf.json"), plain_elf(data), "elf"


def scenario_fields(stem, data):
    for key, (op, args, field, pos) in index({stem: (None, data)}, RECORDS):
        context = {"box": BOXES[op], "op": op, "arg": field}
        if op in (5, 7):
            context["speaker"] = args[3].decode("ascii")
        yield key, pos, pos + len(args[field]), "cp932", context


def database_fields(name, data):
    count, stride = struct.unpack_from("<HH", data, 8)
    pool = 32 + count * stride
    refs, inline = LAYOUT[name]
    for row in range(count):
        base = 32 + row * stride
        for col in refs + inline:
            pos = base + col
            key = f"db:{name}:{row}:{col:x}"
            info = {"box": f"{name}.{col:x}"}
            if col in refs:
                rel, = struct.unpack_from("<I", data, pos)
                if rel == 0xffffffff:
                    continue
                info["ptr"] = pos
                pos, limit = pool + rel, len(data)
            else:
                limit = base + next((i for i in inline if i > col), stride)
            end = data.index(b"\0", pos, limit)
            if end == pos:
                info.update(status="data", notes="Empty inline slot")
            if key == "db:system_load.0:78:8":
                info["notes"] = "Original truncated after lead byte [91]"
            yield key, pos, end, "cp932", info


def system_fields(kind, data):
    if kind == "sfo":
        keys, values, count = struct.unpack_from("<III", data, 8)
        for off in range(20, 20 + 16 * count, 16):
            key, fmt, size, capacity, offset = struct.unpack_from("<HHIII", data, off)
            if data.startswith(b"TITLE\0", keys + key):
                pos = values + offset
                require(fmt == 0x204 and 0 < size <= capacity, "invalid SFO title")
                yield "sfo:TITLE", pos, pos + size - 1, "utf-8", {
                    "box": "xmb", "ptr": off + 12, "capacity": capacity - 1}
        return
    for pos, end, enc, sites in literals(data):
        box = "literal"
        if 0x1905ec <= pos < 0x190790:
            box = "name"
        elif enc != "cp932":
            box = "firmware"
        info = {"box": box, "ptr": sites}
        if pos in (0x175f80, 0x191e93):
            info.update(status="data", notes="Fullwidth spacing constant")
        if pos == 0x1a30ca:
            info["notes"] = "Second heading at first OSK heading + 10"
        if any(int(delta) for delta in sites):
            info["notes"] = "Check indexed accesses before moving or modifying"
        yield f"elf:{pos:x}", pos, end, enc, info


def codecs(elf):
    """Keep the scenario table fixed. Add ELF characters and Unicode variants."""
    result = {"cp932": Table.load("tbl/jp.tbl")}
    alphabet = {enc: set(map(chr, range(32, 127))) for enc in ("cp932", "utf-8", "utf-16le")}
    for pos, end, enc, _ in literals(elf):
        alphabet[enc].update(elf[pos:end].decode(enc))
    for enc, chars in alphabet.items():
        lines = []
        for c in sorted(chars):
            key = c.encode(enc).hex()
            value = {" ": r"\s", "\n": "{lf}", "\r": "{cr}"}.get(c, c)
            lines.append(f"{key}={value}")
        result["system/" + enc] = Table(lines)
    return result


def records(path, data, kind, tables, lang="en"):
    if kind == "scenario":
        fields = scenario_fields(path.stem, data)
    elif kind == "db":
        fields = database_fields(path.stem, data)
    else:
        fields = system_fields(kind, data)
    for key, start, end, enc, info in fields:
        table = tables["system/" + enc if kind in ("elf", "sfo") else enc]
        jp, used = table.decode(data, start, end - start)
        require(used == end - start and table.encode(jp) == data[start:end], key)
        yield {"id": key, "offset": start, "max": used, "encoding": enc,
               "jp": jp, lang: "", "status": "new", "notes": "", **info}


def dump(lang, force):
    banks = list(sources())
    tables = codecs(next(data for _, data, kind in banks if kind == "elf"))
    files = {}
    total = 0
    for path, data, kind in banks:
        if not force and path.exists():
            raise FileExistsError(f"{path} exists. --force discards translations.")
        rows = list(records(path, data, kind, tables, lang))
        files[path] = json.dumps(rows, ensure_ascii=False, indent=1) + "\n"
        total += len(rows)
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w" if force else "x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(f"{total} rows in {len(files)} files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="overwrite even translated files")
    parser.add_argument("--lang", default="en", help="target language field")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang in ("id", "jp", "op"):
        parser.error("expected a two-letter target field distinct from id, jp and op")
    dump(args.lang, args.force)
