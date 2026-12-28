"""Force surveyed textures into the PSP's live 480x272 prologue background slot."""
import hashlib
import io
from pathlib import Path
import sys
import struct

from PIL import Image, ImageChops, ImageStat

from sweep import EN, ISO, ROOT, start, write, load, require
from sheets import pages

sys.path.append(str(Path(__file__).resolve().parents[2]))
from tools import gfx, iso9660, opening, xap
from tools.recon import DATA

GALLERY = ROOT/"gallery"
PALETTE = 0x944df80
PIXELS = 0x944e400


def textures(rom):
    """Extract from the actual test disc. Include skipped candidates and retained art."""
    inventory = gfx.survey()
    with rom.open("rb") as f:
        files = {p:(s,n) for p,s,n,_ in iso9660.listing(f)}
        def read(name):
            sector,n = files[name]
            f.seek(sector*2048)
            return f.read(n)
        last = None
        for num, locations in sorted(inventory.items()):
            group, name, member, pos, sha = locations[0]
            if last != (name,member):
                block = read(name if name.startswith("/") else DATA+name)
                if name.endswith(".xap"):
                    block = xap.payload(block,list(xap.directory(block))[member])
                last = name,member
            data = block[pos:]
            if data.startswith(b"MIG"):
                size = struct.unpack_from("<I",data,20)[0]+16
                data = data[:size]
                im = gfx.decode(data)
            else:
                im = Image.open(io.BytesIO(data)).convert("RGBA")
            if rom == ISO:
                require(hashlib.sha256(data).hexdigest()==sha,num)
            yield group,num,im
        movie = opening.decode(read(DATA+"movie/opening.pmf"))
        for i,(_,a,b) in enumerate(opening.CUTS):
            yield "movie",f"cast{i}",opening.frame(movie,(a+b)//2).convert("RGBA")


def frames(rom):
    """Pack small related sprites without scaling, keeping visible alpha edges."""
    ids = []
    canvas = None
    last = None
    for group,num,image in textures(rom):
        w,h = image.size
        require(w<=480 and h<=272,num)
        if ids and x+w>480:
            x,y = 0,bottom+2
        if ids and (group!=last or y+h>272):
            yield ids,canvas
            ids = []
        if not ids:
            x=y=bottom=0
            canvas = Image.new("RGBA",(480,272),(72,84,103,255))
        canvas.alpha_composite(image,(x,y))
        ids.append(num)
        last = group
        x += w+2
        bottom = max(bottom,y+h)
    yield ids,canvas


def display(run, image, path):
    # Same swizzled 8-bit format and ABGR8888 CLUT as adv_bg_057.
    indexed = image.convert("RGB").quantize(256,dither=Image.Dither.NONE)
    palette = bytes(indexed.getpalette()).ljust(768,b"\0")
    write(run,PALETTE,b"".join(palette[i:i+3]+b"\xff" for i in range(0,768,3)))
    data = gfx.gim.swizzle(indexed.tobytes(),480,272)
    for pos in range(0,len(data),32768):
        write(run,PIXELS+pos,data[pos:pos+32768])
    run.run_to(6)
    run.shot(path.name)
    with Image.open(path) as shot:
        diff = ImageChops.difference(shot.convert("RGB"), indexed.convert("RGB"))
        err = max(ImageStat.Stat(diff).mean)
        # The PSP framebuffer quantizes the CLUT to 5/6/5 bits.
        require(err < 8, (path,"unexpected PSP image",err))


def capture(lang, limit):
    rom, folder = (EN,"cold") if lang=="en" else (ISO,"cold_jp")
    out = GALLERY/lang
    out.mkdir(exist_ok=True,parents=True)
    state = ROOT/folder/"prologue.ppst"
    with (out/"frames.tsv").open("w",encoding="utf8") as log:
        for run in start(rom,out,state):
            for i,(ids,image) in enumerate(frames(rom)):
                load(run,state)
                require(run.ws.mem(PIXELS-16,4)==struct.pack("<I",PIXELS),"background address")
                path = out/(ids[0]+".png")
                display(run,image,path)
                print(path.name,*ids,sep="\t",file=log,flush=True)
                print(i,ids,flush=True)
                if limit and i+1>=limit:
                    return


def sheets():
    a,b = GALLERY/"en",GALLERY/"jp"
    rows = (a/"frames.tsv").read_text().splitlines()
    require(rows==(b/"frames.tsv").read_text().splitlines(),"gallery mismatch")
    keys = [v for row in rows for v in row.split("\t")[1:]]
    require(sorted(keys)==sorted([*gfx.survey(),*(f"cast{i}" for i in range(8))]),"gallery holes")
    names = [row.split("\t")[0] for row in rows]
    return list(pages("art",[(a/n,b/n) for n in names],3))


if __name__=="__main__":
    if sys.argv[1]=="sheets":
        print(len(sheets()),"sheets")
    else:
        capture(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0)
