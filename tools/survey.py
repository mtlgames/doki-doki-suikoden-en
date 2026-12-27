"""Render a source-indexed inventory of the readable disc textures into work/ only."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import io
import struct
import sys

from PIL import Image, ImageDraw

import check_rom
import xap
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import gim
import iso9660

OUT = Path("work/recon")
ISO = Path("rom/Doki Doki Suikoden.iso")
MAGIC = b"MIG.00.1PSP"


def images(raw):
    pos = 0
    while (pos := raw.find(MAGIC, pos)) >= 0:
        size = 16 + struct.unpack_from("<I", raw, pos + 20)[0]
        blob = raw[pos:pos + size]
        assert len(blob) == size
        for i, img in enumerate(gim.parse(blob)):
            yield pos, i, blob, img
        pos += size


def sources():
    methods = Counter()
    with ISO.open("rb") as disc:
        for path, sector, size, _ in iso9660.listing(disc):
            name = path.removeprefix("/PSP_GAME/USRDIR/data/")
            if not name.endswith((".gim", ".xap", ".PNG", ".bin")):
                continue
            disc.seek(sector * 2048)
            data = disc.read(size)
            if name.endswith((".PNG", ".gim")):
                yield name, 0, data
            elif data.startswith(b"XapA"):
                for i, entry in enumerate(xap.directory(data)):
                    tag = entry[0]
                    if tag == b"###\xb2":
                        print("special", name, entry)
                        continue
                    plain = xap.payload(data, entry)
                    methods[tag, MAGIC in plain] += 1
                    yield name, i, plain
    print(methods)


def sheet(group, cells, page):
    cols = 5
    w, h = 300, 196
    result = Image.new("RGB", (w * cols, h * ((len(cells) + cols - 1) // cols)), "#383949")
    draw = ImageDraw.Draw(result)
    for i, (key, img) in enumerate(cells):
        img.thumbnail((w - 2, h - 18))
        x, y = i % cols * w, i // cols * h
        result.paste(img, (x, y + 16), img)
        draw.text((x + 4, y), key, fill="#ffff88")
    result.save(OUT / f"{group}-{page:02}.png")


def render(blob, info):
    if info.fmt in (6, 7):
        # Wide CLUT indices embedded in GMO models. Preview low palette bits.
        width = info.bpp // 8
        pitch = (info.w * width + 15) & ~15
        raw = blob[info.pix:info.pix_end]
        if info.swz:
            raw = gim.unswizzle(raw, pitch, (info.h + 7) & ~7)
        pal = [bytes(c) for c in gim.palette(blob, info)]
        return Image.frombytes("RGBA", (info.w, info.h), b"".join(
            pal[raw[y * pitch + x * width] % len(pal)]
            for y in range(info.h) for x in range(info.w)))
    w, h, rows = gim.to_rgba(blob, info)
    return Image.frombytes("RGBA", (w, h), b"".join(rows))


def main():
    check_rom.check()
    folder = Path("work/gim")
    folder.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    seen = {}
    groups = {}
    with (OUT / "textures.tsv").open("w", encoding="utf8") as log:
        print("source\tentry\toffset\timage\tkey\twidth\theight\tsha256", file=log)
        for name, index, raw in sources():
            group = "ui"
            if "/scenario/bg/" in name:
                group = "bg"
            elif "/scenario/event/" in name:
                group = "event"
            elif name.startswith(("mp/", "game/slg/")):
                group = "models"
            items = images(raw)
            if raw.startswith(b"\x89PNG"):
                items = [(0, 0, raw, None)]
            for pos, i, blob, info in items:
                digest = sha256(blob).hexdigest()
                identity = digest, i
                if identity not in seen:
                    key = f"{len(seen):04}_{Path(name).stem}_{index}_{pos:X}_{i}"
                    if info:
                        (folder / f"{key}.gim").write_bytes(blob)
                        img = render(blob, info)
                        w, h = img.size
                    else:
                        img = Image.open(io.BytesIO(blob)).convert("RGBA")
                        w, h = img.size
                    seen[identity] = key, w, h
                    page, cells = groups.setdefault(group, [0, []])
                    cells.append((key, img))
                    if len(cells) == 35:
                        sheet(group, cells, page)
                        groups[group] = [page + 1, []]
                print(name, index, pos, i, *seen[identity], digest, sep="\t", file=log)
    for group, (page, cells) in groups.items():
        if cells:
            sheet(group, cells, page)
    print(len(seen), "unique images")


if __name__ == "__main__":
    main()
