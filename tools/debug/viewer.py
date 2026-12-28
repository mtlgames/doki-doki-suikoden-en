"""Preview scenario text in the real message box. IDs are stem:record[:field], one-based."""
import json
from pathlib import Path
import re
import struct

from catalog import resident
from probe import VM, play, psp, write
from recon import DATA, LAYOUT, iso9660, require, xap


def lookup(key, rom, r):
    """Resolve a table cell or resident segment-zero CP932 literal."""
    if key.startswith("elf:"):
        rows = json.loads(Path("script/system/elf.json").read_text(encoding="utf8"))
        row = next((e for e in rows if e["id"] == key), None)
        require(row and row["encoding"] == "cp932", "expected CP932 segment-zero data")
        offset = resident(r, row)
        raw = r.ws.mem(0x8804000+offset-0xc0, 256)
    else:
        prefix, name, row, col = key.split(":")
        require(prefix == "db" and name in LAYOUT, f"unknown id {key}")
        row, col = int(row), int(col, 16)
        refs, inline = LAYOUT[name]
        embedded = name.startswith("system_load.")
        path = "system/system_load.xap" if embedded else f"common/{name}.dat"
        with rom.open("rb") as f:
            files = {p: (a, b) for p, a, b, _ in iso9660.listing(f)}
            lba, length = files[DATA+path]
            f.seek(lba*2048)
            data = f.read(length)
        if embedded:
            entry = list(xap.directory(data))[int(name.split(".")[1])]
            data = xap.payload(data, entry)
        count, stride = struct.unpack_from("<HH", data, 8)
        require(0 <= row < count and col in refs+inline, "invalid BDPC cell")
        offset = 32+stride*row+col
        if col in refs:
            rel, = struct.unpack_from("<I", data, offset)
            require(rel != 0xffffffff, "absent BDPC cell")
            offset = 32+stride*count+rel
        raw = data[offset:offset+256]
    require(b"\0" in raw, "unterminated literal")
    text = raw.split(b"\0")[0]
    require(text, "empty field")
    text = text.replace(b",", "，".encode("cp932"))
    text.decode("cp932")
    return 5, [b"5", text, b"", b"0"], 1, offset


def credit(r, item, data, records, shot, path):
    """Use the original credit roll's first slot, preserving the title sequence."""
    _, args, field, offset = item
    r.run_to(300)
    ptr, pc = struct.unpack("<II", r.ws.mem(VM+0xa4, 8))
    blocks = [m for m in records(data) if m[1] == b"80"]
    first = blocks[0]
    require(pc <= first.start() and r.ws.mem(ptr, len(data)) == data, "credit entry")
    parts = first[0].split(b",")
    parts[field] = args[field]
    new = b",".join(parts)
    replacement = new+data[first.end():blocks[3].end()]
    write(r, ptr+first.start(), replacement)
    r.run_to(680)
    cursor, = struct.unpack("<I", r.ws.mem(VM+0xa8, 4))
    cursor += len(first[0])-len(new)
    require(cursor in {b.end() for b in blocks[:3]}, "credit stopped outside preview")
    write(r, ptr+first.start(), data[first.start():first.start()+len(replacement)])
    write(r, VM+0xa8, struct.pack("<I", cursor))
    shot(r, path.parent, path.name)
    return offset


def preview(r, item, source, load, shot, path):
    op, args, field, offset = item
    text = args[field]
    load(r, source)
    ptr, pc = struct.unpack("<II", r.ws.mem(VM+0xa4, 8))
    require(r.ws.mem(ptr, 5) == b"lbst\n" and 0 < pc < 8192, "viewer entry")
    if op == 6:
        command = b",".join(args)
    else:
        speaker = args[3] if op in (5, 7) else b"0"
        command = b"5,"+text+b",,"+speaker+b",,,,"
    command += b"\n"
    require(len(command) < 512 and len(text) < 256, "oversized VM line")
    old = r.ws.mem(ptr+pc, len(command))
    write(r, ptr+pc, command)
    play(r, psp.parse_route(f"5 circle;{max(180, len(text)*7+60)} -"))
    require(struct.unpack("<I", r.ws.mem(VM+0xa8, 4))[0] == pc+len(command), "viewer PC")
    if op != 6:
        actual = r.ws.mem(VM+0x1b4, 256).split(b"\0")[0]
        pattern = b".{1,16}".join(re.escape(p) for p in re.split(rb"@pl?", text))
        require(re.fullmatch(pattern, actual, re.S) or actual == text,
                f"viewer buffer {actual!r} != {text!r}")
    else:
        # A choice lives in the selection widget, not the narration buffer.
        for i, label in enumerate(args[1:4]):
            if label:
                require(r.ws.mem(VM+0x3ec+i*256, len(label)+1) == label+b"\0",
                        f"choice {i+1} mismatch")
    write(r, ptr+pc, old)
    write(r, VM+0xa8, struct.pack("<I", pc))
    shot(r, path.parent, path.name)
    return offset
