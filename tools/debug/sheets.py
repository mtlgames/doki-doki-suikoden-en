"""Zoom and pair matching native PSP shots using the skill's sheet primitives."""
from pathlib import Path
import sys

from PIL import Image

from sweep import EN, ROOT, entries
import sheet

TOUR = ROOT/"tour"


def read(path):
    with Image.open(path) as image:
        w, h = image.size
        raw = image.convert("RGB").tobytes()
    return w, h, 3, [raw[i:i+w*3] for i in range(0, len(raw), w*3)]


def page(dest, pairs, crop=None, zoom=2):
    if dest.exists() and all(p.stat().st_mtime_ns <= dest.stat().st_mtime_ns
                             for pair in pairs for p in pair):
        return
    rows = []
    for a, b in pairs:
        left, right = read(a), read(b)
        if crop:
            left, right = sheet.crop(left,*crop), sheet.crop(right,*crop)
        w, h, _, lines = sheet.zoom(sheet.side(left,right),zoom)
        rows.extend(lines)
        rows.extend([b"\x40\x00\x40"*w]*3)
    if w > 2000 or len(rows) > 2000:
        raise ValueError(dest)
    sheet.write_png(dest,w,len(rows),rows)


def pages(name, pairs, count, crop=None):
    for i in range(0, len(pairs), count):
        dest = TOUR/f"{name}_{i//count:02}.png"
        page(dest, pairs[i:i+count], crop)
        yield dest


def sweep(blocks):
    jobs = entries(EN)
    for block in blocks:
        dirs = [ROOT/"sweep"/lang/block for lang in ("en","jp")]
        if not all((d/"inputs").is_file() or (d/"done").is_file() for d in dirs):
            raise ValueError(f"{block} incomplete")
        pairs = [tuple(d/(key.replace(":","_")+".png") for d in dirs)
                 for key, item in jobs[block]]
        count, crop = (8, (0,42,480,120)) if block.startswith("choice") else (9, (26,182,430,90))
        print(block, len(list(pages(block,pairs,count,crop))), flush=True)


def native():
    from scene_states import scenarios, manifest, MANIFEST
    parents = (ROOT/"cold", ROOT/"cold_jp")
    scenes = list(manifest(MANIFEST))
    stories = sorted(set(dict(scenarios(EN)))-{"deta_har_06"})
    extra = sorted(p.stem for p in parents[0].glob("view_*.png"))
    if (len(stories),len(scenes),len(extra))!=(151,58,8):
        raise ValueError("incomplete cold tour")
    from display_log import finished
    def frame(folder,name):
        path = folder/(name+".png")
        if name in stories and name!="ending" and finished(path)[1]<100:
            settled = folder/"settled"/path.name
            if settled.stat().st_mtime_ns<path.stat().st_mtime_ns or finished(settled)[1]<100:
                raise ValueError(f"finish native message {path}")
            return settled
        return path
    def pairs(keys):
        return [tuple(frame(folder,name) for folder in parents) for name in keys]
    return [
        *pages("menu",pairs(scenes),3),
        *pages("scene",pairs(stories),3),
        *pages("first",pairs([s for s in stories if s!="ending"]),9,(26,182,430,90)),
        *pages("viewer",pairs(extra),3),
    ]


if __name__ == "__main__":
    if sys.argv[1:]==["native"]:
        print(len(native()),"cold tour sheets")
    else:
        sweep(sys.argv[1:])
