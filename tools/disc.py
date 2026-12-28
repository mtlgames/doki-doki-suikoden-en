"""Build and audit the English UMD with python -X utf8 -m tools.disc."""
from collections import defaultdict
import hashlib
import json
import mmap
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from . import batches, english, extract, gfx, insert, iso9660, opening, romdiff, translation, xap
from .recon import DATA, ISO, require

OUTPUT = Path("build/english.iso")
MOVIE = DATA+"movie/opening.pmf"
WORK = Path("work/qa/insert")


def scenarios(stem, source, rows):
    new = english.scenario(source, rows)
    expected = {}
    for r in rows:
        key = r["id"]
        a = r["offset"]
        require(source[a:a+r["max"]] == r["jp"].replace("{lf}","\n").encode("cp932"), key)
        expected[key] = english.payload(r) if batches.active(r) else source[a:a+r["max"]]
    index = dict(extract.index({stem:(None,new)}, extract.RECORDS))
    require(index.keys() == expected.keys(), stem)
    for r in rows:
        key = r["id"]
        op, args, i, _ = index[key]
        require(op == r["op"] and args[i] == expected[key], key)
        if "speaker" in r:
            require(args[3].decode("ascii") == batches.speaker_id(r), key)
    def labels(data):
        head, body = data.split(b"lbed\n")
        targets = {m.start():n for n,m in enumerate(extract.RECORDS(body))}
        return [(label,targets[int(pos)]) for label,pos in re.findall(rb"([^\n,]+),(\d+)\n", head)]
    require(labels(source)==labels(new), stem+" label index")
    return new


def artwork(images):
    inventory = gfx.survey()
    edits = defaultdict(lambda:defaultdict(list))
    for num, blob in images.items():
        for _, name, i, offset, _ in inventory[num]:
            edits[DATA+name][i].append((offset, blob))
    files = gfx.archives(images)
    require(files.keys()==edits.keys(), "archive inventory")
    # Decode every touched archive and compare each complete expanded member.
    with ISO.open("rb") as src:
        for name,lba,n,_ in iso9660.listing(src):
            if name not in files:
                continue
            src.seek(lba*2048)
            old, new = src.read(n), files[name]
            for i,(a,b) in enumerate(zip(xap.directory(old),xap.directory(new),strict=True)):
                require(a[0]==b[0] and a[2]==b[2], name)
                expected = bytearray(xap.payload(old,a))
                end = 0
                for offset, blob in sorted(edits[name].pop(i,[])):
                    require(end<=offset<=len(expected)-len(blob), name)
                    end = offset+len(blob)
                    expected[offset:end] = blob
                require(expected == xap.payload(new,b), f"{name} member {i}")
            require(not edits[name], name)
    icon = inventory["0001"][0][1]
    files[icon] = (gfx.OUT/"en/install/0001.png").read_bytes()
    print(len(files)-1, "archives verified,", sum(len(inventory[n]) for n in images), "GIM occurrences")
    return files


def inventory():
    files = {}
    active = 0
    checked = bytearray()
    for path, source, kind in extract.sources():
        rows = json.loads(path.read_text(encoding="utf8"))
        require(all(bool(r["en"])==batches.active(r) for r in rows), path)
        count = sum(map(batches.active,rows))
        if not count:
            continue
        if kind=="scenario":
            files[DATA+path.with_suffix(".dat").as_posix()] = scenarios(path.stem,source,rows)
        elif kind=="db":
            files[DATA+"common/"+path.stem+".dat"] = insert.database(path.stem,source,rows)
        elif kind=="elf":
            files[extract.EBOOT] = insert.executable(source,rows)
            installed = {DATA+k.decode():v.decode() for k,v in re.findall(rb"data/([^\0]+)\0+(\d+)\.BIN\0",source)}
        elif kind=="sfo":
            files[extract.SFO] = insert.title(source,rows[0])
        else:
            raise ValueError(kind)
        # The readers above verify payload bytes after following every edited
        # address. Collect only those live values, normalized to the DAT codec.
        for r in rows:
            if batches.active(r):
                raw = english.payload(r).decode(r["encoding"])
                checked.extend(raw.encode("cp932")+b"\0")
        active += count
    require(active==9653, active)
    live = WORK/"display.sjis"
    live.write_bytes(checked)
    translation.run("tools/skill.py","jp_left.py",live,"--sjis","--kanji-runs","--min","2")
    print(active,"display fields verified", flush=True)
    files.update(artwork(translation.graphics()))
    with ISO.open("rb") as src:
        _,lba,n,_ = next(item for item in iso9660.listing(src) if item[0]==MOVIE)
        src.seek(lba*2048)
        files[MOVIE] = opening.build(src.read(n))
    aliases = sorted(files.keys() & installed.keys())
    (WORK/"install.tsv").write_text("".join(f"{name}\t{installed[name]}.BIN\n" for name in aliases))
    print(len(aliases), "resources with optional install copies")
    return files


def patch(files, output):
    """Write through a single logged path, then compare all bytes and directory records."""
    require(output.resolve()!=ISO.resolve(), "refuse source overwrite")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder)/"english.iso"
        shutil.copyfile(ISO,temp)
        with ISO.open("rb") as src, temp.open("r+b") as out, (WORK/"writes.txt").open("w") as log:
            def put(at, data, name):
                src.seek(at)
                out.seek(at)
                for start in range(0,len(data),32768):
                    part = data[start:start+32768]
                    before = src.read(len(part)).ljust(len(part),b"\xff")
                    print(f"{at+start:X}",before.hex(),part.hex(),name,file=log)
                    out.write(part)
            end = ISO.stat().st_size
            listing = iso9660.listing(src)
            target = []
            for path,lba,size,record in listing:
                if path in files:
                    payload = files[path]
                    growing = len(payload)>size
                    if growing:
                        lba = end//2048
                        end += (len(payload)+2047)//2048*2048
                    size = len(payload)
                    put(2048*lba,payload+bytes(-size%2048) if growing else payload,path)
                    put(record+2,iso9660._both(lba)+iso9660._both(size),"directory "+path)
                target.append((path,lba,size,record))
            put(iso9660.PVD+80,iso9660._both(end//2048),"volume size")
            require(iso9660.listing(out)==target and len(target)==8226, "file inventory")
            require(files.keys()<={item[0] for item in target}, "missing replacement")
            for path,lba,size,_ in target:
                if path in files:
                    out.seek(2048*lba)
                    require(out.read(size)==files[path],path)
        writes = romdiff.load_writes(WORK/"writes.txt")
        with ISO.open("rb") as a, temp.open("rb") as b, \
             mmap.mmap(a.fileno(),0,access=mmap.ACCESS_READ) as old, \
             mmap.mmap(b.fileno(),0,access=mmap.ACCESS_READ) as new:
            require(len(new)==end, "volume end")
            errors, diffs = romdiff.check(old,new,[],writes)
            require(not errors, str(errors[:1])[:200])
            print(f"romdiff: {diffs} changed bytes in {len(writes)} writes, zero outside")
            digest = hashlib.sha1(new).hexdigest()
        temp.replace(output)
        print(output, len(files),"files patched. SHA-1",digest)


def build(output=OUTPUT):
    from . import tour_index
    WORK.mkdir(parents=True, exist_ok=True)
    patch(inventory(), output)
    if output==OUTPUT:
        tour_index.export()


if __name__=="__main__":
    build()
