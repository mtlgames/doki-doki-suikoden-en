"""Offline labels. Keep all original pixels and decoded outputs in work/."""
from collections import defaultdict
import hashlib
from pathlib import Path
import struct
import sys

from PIL import Image, ImageDraw, ImageFont
from . import iso9660, xap
from .recon import ISO, DATA
from .skill import SCRIPTS

sys.path.append(SCRIPTS)
import gim

OUT = Path("work/gfx")
FONT = "fonts/LiberationSans-Bold.ttf"


def rows(path):
    for line in Path(path).read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            yield line.split("\t")


def survey():
    data = defaultdict(list)
    for num, group, path, member, pos, sha in list(rows("docs/re/graphics.tsv"))[1:]:
        data[num].append((group, path, int(member), int(pos), sha))
    return data


def original(num):
    file, = Path("work/gim").glob(num+"_*.gim")
    blob = file.read_bytes()
    if hashlib.sha256(blob).hexdigest() != survey()[num][0][-1]:
        raise ValueError(file)
    return blob


def decode(blob):
    info, = gim.parse(blob)
    w, h, scan = gim.to_rgba(blob, info)
    return Image.frombytes("RGBA", (w, h), b"".join(scan))


def encode(blob, canvas):
    info, = gim.parse(blob)
    if canvas.size != (info.w, info.h):
        raise ValueError(canvas.size)
    raw = canvas.convert("RGBA").tobytes()
    scan = [raw[i:i+info.w*4] for i in range(0, len(raw), info.w*4)]
    if info.fmt == 5:
        # Same metric as gim._nearest, vectorized over the changed pixels.
        import numpy as np
        pal = np.array(gim.palette(blob, info), dtype=np.int32)
        bitmap = np.array(canvas.convert("RGBA"), dtype=np.uint8)
        pitch = (info.w + 15) & ~15
        height = (info.h+7) & ~7 if info.swz else info.h
        source = blob[info.pix:info.pix+height*pitch]
        if info.swz:
            source = gim.unswizzle(source, pitch, height)
        pixels = np.frombuffer(source, dtype=np.uint8).copy().reshape(height, pitch)
        view = pixels[:info.h,:info.w]
        changed = (pal[view] != bitmap).any(axis=2)
        colors, idx = np.unique(bitmap[changed], axis=0, return_inverse=True)
        mapped = np.zeros(len(colors), dtype=np.uint8)
        for start in range(0, len(colors), 512):
            color = colors[start:start+512,None,:]
            delta = (color-pal)**2
            dist = delta[:,:,:3].sum(axis=2)*(color[:,:,3]+pal[:,3]) + 1530*delta[:,:,3]
            mapped[start:start+512] = dist.argmin(axis=1)
        view[changed] = mapped[idx.ravel()]
        raw = pixels.tobytes()
        if info.swz:
            raw = gim.swizzle(raw, pitch, height)
        new = blob[:info.pix]+raw+blob[info.pix+len(raw):]
    elif info.fmt == 0:
        import numpy as np
        pitch = (2*info.w+15) & ~15
        height = (info.h+7) & ~7 if info.swz else info.h
        source = blob[info.pix:info.pix+height*pitch]
        if info.swz:
            source = gim.unswizzle(source, pitch, height)
        pixels = np.frombuffer(source, dtype="<u2").copy().reshape(height, pitch//2)
        r,g,b = np.array(canvas.convert("RGB"), dtype=np.uint16).transpose(2,0,1)
        pixels[:info.h,:info.w] = ((r*31+127)//255 | ((g*63+127)//255)<<5 | ((b*31+127)//255)<<11)
        raw = pixels.tobytes()
        if info.swz:
            raw = gim.swizzle(raw, pitch, height)
        new = blob[:info.pix]+raw+blob[info.pix+len(raw):]
    else:
        new = gim.encode(blob, info, scan, repalette=False)
    if len(new) != len(blob) or new == blob:
        raise ValueError("unexpected GIM size or no changes")
    return new


def label(canvas, text, box, size, fill="white", stroke=2, edge="black", shadow=None):
    x, y, w, h = box
    face = ImageFont.truetype(FONT, size)
    left, top, right, bottom = face.getbbox(text, stroke_width=stroke)
    pad = 2 if shadow else 0
    layer = Image.new("RGBA", (right-left+pad, bottom-top+pad))
    draw = ImageDraw.Draw(layer)
    if shadow:
        draw.text((pad-left,pad-top), text, shadow, font=face, stroke_width=stroke, stroke_fill=shadow)
    draw.text((-left,-top), text, fill, font=face, stroke_width=stroke, stroke_fill=edge)
    if layer.width > w or layer.height > h:
        layer = layer.resize((min(w,layer.width), min(h,layer.height)), Image.Resampling.LANCZOS)
    canvas.alpha_composite(layer, (x+(w-layer.width)//2, y+(h-layer.height)//2))


def chapter(num, src, text):
    canvas = src.copy()
    if len(text) == 1:
        canvas.paste(src.getpixel((0,0)), (136,108,344,164))
        label(canvas, text[0], (94,105,292,62), 39, stroke=3, edge="#610036")
    else:
        import cv2
        import numpy as np
        # Wine outlines and their shadows enclose all the white Japanese ink.
        roi = np.array(src.crop((8,89,472,188)).convert("RGB"))
        mask = ((roi[:,:,1] < 70) & (roi[:,:,0] < 160)).astype("uint8")
        mask = cv2.dilate(mask, np.ones((5,5),np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(mask, contours, -1, 255, -1)
        clean = cv2.inpaint(roi, mask, 4, cv2.INPAINT_TELEA)
        canvas.paste(Image.fromarray(clean), (8,89))
        for i, line in enumerate(text):
            label(canvas, line, (18,92+44*i,444,43), 34 if not i else 31,
                  stroke=3, edge="#630039", shadow="#310008")
    return canvas


def names(num, src, text):
    canvas = Image.new("RGBA", src.size)
    from PIL import ImageFilter
    ink = canvas.copy()
    label(ink, text[0], (3,1,169,21), 17, stroke=1, edge="#ff7373")
    glow = Image.new("RGBA", src.size, "#ffc3c3")
    glow.putalpha(ink.getchannel("A").filter(ImageFilter.GaussianBlur(2)))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(ink)
    return canvas


def movie():
    """Render the localized cast plates. Timing and compositing belong to insertion."""
    from .batches import index
    records = index()
    folder = OUT/"en/movie"
    folder.mkdir(parents=True, exist_ok=True)
    for start, end, x, w, color, key in rows("gfx/movie.tsv"):
        title = records["elf:"+key]["en"]
        if not title or float(start) >= float(end) or int(x)+int(w) > 480:
            raise ValueError(key)
        plate = Image.new("RGBA", (int(w),52))
        draw = ImageDraw.Draw(plate)
        draw.rounded_rectangle((0,0,int(w)-1,51), 15, "#"+color, "white", 2)
        label(plate, title, (8,3,int(w)-16,46), 29, stroke=1, edge="#"+color)
        plate.save(folder/(key+".png"))


def install():
    import io
    (num,text), = rows("gfx/install.tsv")
    _, path, _, _, sha = survey()[num][0]
    with ISO.open("rb") as f:
        _, sector, size, _ = next(r for r in iso9660.listing(f) if r[0] == path)
        f.seek(sector*2048)
        raw = f.read(size)
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(path)
    icon = Image.open(io.BytesIO(raw)).convert("RGBA")
    dest = OUT/"en/install/0001.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    ImageDraw.Draw(icon).rounded_rectangle((18,56,124,77),6,"#992658","#ffd9f0")
    label(icon,text,(20,56,100,21),19,stroke=0)
    icon.save(dest)


def skill(num, src, text):
    canvas = Image.new("RGBA", src.size)
    label(canvas, text[0], (4,1,248,30), 24, stroke=2, edge="white" if int(num)%2 else "black")
    return canvas


def term_rows(group):
    from .batches import index
    records = index()
    if group == "names":
        ids = [*range(2,13),16,64,17,18,14,24,31,21,22,25,26,27,35,39,41,42,43,
               44,45,46,47,48,49,50,13,51,52,40,53,54,59,55,63,69,67,70,71,72,
               65,74,75,76,77,73,79,80,81]
        for num, rid in enumerate(ids, 737):
            yield f"{num:04}", records[f"db:cmn_param:{rid}:8"]["en"]
    elif group == "skill":
        for num in range(464,582):
            yield f"{num:04}", records[f"db:skilll_parameter:{(num-464)//2}:1c"]["en"]
    else:
        yield from rows("gfx/"+group+".tsv")


def render(group, gen):
    result = {}
    for num, *text in term_rows(group):
        if text[0] == "SKIP" and len(text) > 1 and text[1].strip():
            continue
        if not text[0]:
            raise ValueError(num)
        blob = original(num)
        src = decode(blob)
        new = encode(blob, gen(num, src, text))
        for folder, img in [("jp",src), ("en",decode(new))]:
            path = OUT/folder/group/(num+".png")
            path.parent.mkdir(parents=True, exist_ok=True)
            img.save(path)
        result[num] = new
    return result


def dispatch():
    """Build graphics briefs from the original hash-checked GIM inventory."""
    groups = defaultdict(list)
    for num, places in survey().items():
        group = places[0][0]
        if group in ("logo", "names", "chapter", "skill", "install"):
            continue
        info, = gim.parse(original(num))
        path, = Path("work/gim").glob(num+"_*.gim")
        groups[group].append(f"{num}\t{path}\t{info.w}x{info.h}\t{gim.FMT[info.fmt]}\t{places[0][1]}")
    OUT.mkdir(parents=True, exist_ok=True)
    for group, lines in groups.items():
        (OUT/(group+".txt")).write_text("\n".join(lines)+"\n", encoding="utf8")


def rebuild(data, edits):
    entries = list(xap.directory(data))
    out = bytearray(data[:16*(len(entries)+1)])
    for i, entry in enumerate(entries):
        tag, stored, length, pos = entry
        stream = data[pos:pos+stored]
        if i in edits:
            payload = bytearray(xap.payload(data, entry))
            for off, num, new in edits[i]:
                if payload[off:off+len(new)] != original(num):
                    raise ValueError(num)
                payload[off:off+len(new)] = new
            stream = xap.pack(bytes(payload)) if tag.endswith(b"2") else bytes(payload)
        struct.pack_into("<4sIII", out, 16*(i+1), tag, len(stream), length, len(out))
        out.extend(stream)
        out.extend(bytes(-len(out)%4))
    return bytes(out)


def archives(images):
    edits = defaultdict(lambda: defaultdict(list))
    inventory = survey()
    for num, blob in images.items():
        for _, path, member, off, _ in inventory[num]:
            edits[DATA+path][member].append((off,num,blob))
    files = {}
    with ISO.open("rb") as f:
        for name, sector, size, _ in iso9660.listing(f):
            if name in edits:
                f.seek(sector*2048)
                files[name] = rebuild(f.read(size), edits.pop(name))
    if edits:
        raise ValueError(list(edits))
    return files


if __name__ == "__main__":
    cards = render("chapter", chapter)
    if "--pilot" in sys.argv:
        from .pilot import build
        build(archives(cards))
    else:
        render("names", names)
        render("skill", skill)
        install()
        movie()
