"""Bind completed PSP viewer reads to textcover IDs and their visual QA sheets."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile

from PIL import Image
from sweep import ROOT, EN, ISO, entries, require, cache_key, block_keys
from interface import jobs
from tools import tour_index


def finished(path):
    # The blue page arrow appears only when the typewriter finishes. The
    # background is fixed in the viewer. Check both phases of the animation.
    with Image.open(path) as image:
        band = image.crop((381,247,418,264)).convert("RGB")
        count = sum(b>r+42 for r,g,b in band.getdata())
    return path,count


def arrow(lang):
    paths = sorted((ROOT/"sweep"/lang).glob("line*/*.png"))
    paths.extend(sorted((ROOT/"interface"/lang).glob("ui*/*.png")))
    with ThreadPoolExecutor(max_workers=3) as pool:
        with (ROOT/f"arrows_{lang}.tsv").open("w",encoding="utf8") as log:
            for path,n in pool.map(finished,paths):
                print(path.as_posix(),n,path.stat().st_mtime_ns,sep="\t",file=log)
                if n<100:
                    print(path,n,flush=True)
    print(lang,len(paths),"arrow tests")


def read_entries(lang, verify):
    stamps = {}
    for row in (ROOT/f"arrows_{lang}.tsv").read_text().splitlines():
        path,n,t = row.split("\t")
        require(int(n)>=100,("no page arrow",path))
        stamps[Path(path)] = int(t)
    rom = EN if lang=="en" else ISO
    blocks = entries(rom)
    keys_by_block = block_keys(rom,blocks)
    original = cache_key(rom) if rom==ISO else None
    shown = defaultdict(set)
    def complete(path):
        require(stamps.pop(path,None)==path.stat().st_mtime_ns,("stale arrow test",path))
    for name,items in blocks.items():
        if name.startswith("credit"):
            folder = ROOT/"roll"/lang
            keys = [key for key,_ in items]
            for i in range(0,len(list(folder.glob("*.png"))),3):
                shown[f"roll_{i//3:02}"].update(keys)
        else:
            folder = ROOT/"sweep"/lang/name
            # The original Japanese reference set predates per-block resume.
            # Its full-disc, emulator and state-driver keys remain verifiable.
            current = (folder/"inputs").read_text()==keys_by_block[name]
            if not current and original:
                current = (folder/"done").read_text()==original
            require(current,name)
            keys = []
            for i,(key,(op,args,_,_)) in enumerate(items):
                path = folder/(key.replace(":","_")+".png")
                if op==6:
                    require(path.is_file(),path)
                    ids = [key[:-1]+str(j) for j,a in enumerate(args[1:4],1) if a]
                    shown[f"{name}_{i//8:02}"].update(ids)
                else:
                    complete(path)
                    ids = [key]
                    shown[f"{name}_{i//9:02}"].update(ids)
                keys.extend(ids)
        require((folder/"log.txt").read_text().splitlines()==keys,folder)
    for block,rows in jobs().items():
        folder = ROOT/"interface"/lang/block
        keys = [r[0] for r in rows]
        require((folder/"log.txt").read_text().splitlines()==keys,folder)
        for i,key in enumerate(keys):
            complete(folder/(key.replace(":","_")+".png"))
            shown[f"{block}_{i//9:02}"].add(key.rsplit(".",1)[0])
    require(not stamps,"unexpected images")
    return shown


def export(verify=False):
    shown = read_entries("en",verify)
    require(shown==read_entries("jp",verify),"unpaired text")
    with tempfile.TemporaryDirectory() as temp:
        ids = tour_index.export(Path(temp))
        for name in ("strings.tsv","text.tsv"):
            require((Path("build")/name).read_bytes()==(Path(temp)/name).read_bytes(),
                    "stale build index: "+name)
    require(set.union(*shown.values())==ids.keys(),"text coverage inventory")
    strings = Path("build/strings.tsv")
    cover = ROOT/"cover"
    def record(path,data):
        if verify:
            require(path.read_bytes()==data,("stale coverage",path))
        else:
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(data)
    record(cover/"strings.tsv",strings.read_bytes())
    # The two firmware slots render a subset of the resident metadata.
    for sheet in ("stick_01","slot_00"):
        if (ROOT/"tour"/(sheet+".png")).is_file():
            shown[sheet].update(["elf:176868","elf:176874","elf:1768ac","elf:1768c8",
                                 "elf:1768d8","elf:1768dc"])
    for sheet,keys in shown.items():
        log = "".join(f"TEXT {ids[k]}\n" for k in sorted(keys))
        record(cover/sheet/"log.txt",log.encode("ascii"))
    return shown


if __name__=="__main__":
    if len(sys.argv)>1:
        arrow(sys.argv[1])
    else:
        print(len(export()),"text sheets")
