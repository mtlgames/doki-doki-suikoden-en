"""Read every active interface value from the UMD or the resident B4, then preview it."""
from pathlib import Path
import re
import sys

from sweep import (ROOT, EN, ISO, capture, start, require, viewer, SIZE, pool)
from sheets import pages

sys.path.append(str(Path(__file__).resolve().parents[2]))
from tools import batches, english, extract, iso9660
from tools.recon import DATA


def live(rom,run):
    expected = {key:e for key,e in batches.index().items() if "op" not in e and e["en"]}
    banks = {key.split(":")[1] for key in expected if key.startswith("db:")}
    cells = {}
    with rom.open("rb") as f:
        files = {p:(sector,n) for p,sector,n,_ in iso9660.listing(f)}
        for bank in [*sorted(banks),"sfo"]:
            sector,n = files[extract.SFO if bank=="sfo" else DATA+"common/"+bank+".dat"]
            f.seek(sector*2048)
            data = f.read(n)
            fields = (extract.system_fields(bank,data) if bank=="sfo"
                      else extract.database_fields(bank,data))
            for key,a,b,enc,_ in fields:
                if key in expected:
                    cells[key] = data[a:b].decode(enc)
    for key,row in expected.items():
        enc = row["encoding"]
        raw = (english.payload(row) if rom==EN else row["jp"].replace("{lf}","\n").encode(enc))
        if key.startswith("elf:"):
            if key=="elf:1a30ca":
                at = viewer.resident(run,expected["elf:1a30c0"])+(34 if rom==EN else 10)
            else:
                at = viewer.resident(run,row)
            term = bytes(2 if enc=="utf-16le" else 1)
            data = run.ws.mem(0x8804000-0xc0+at,len(raw)+len(term))
            require(data==raw+term,(key,hex(at),data,raw))
            cells[key] = data[:-len(term)].decode(enc)
        require(cells[key]==raw.decode(enc),key)
    require(len(cells)==1227,len(cells))
    return cells


def split(value):
    """The VM requires a delimiter-safe Shift JIS field. Keep each page within 3 lines."""
    value = re.sub(r"@c\d|@p\d\d","",value).replace(",","，").replace("\n"," ").strip()
    lines = []
    while value:
        width = 0
        for i,c in enumerate(value):
            width += len(c.encode("cp932"))
            if width>44:
                space = value.rfind(" ",0,i)
                if space>i//2:
                    i = space
                lines.append(value[:i])
                value = value[i:].lstrip()
                break
        else:
            lines.append(value)
            break
    require(lines,"empty interface preview")
    return ["\n".join(lines[i:i+3]).encode("cp932") for i in range(0,len(lines),3)]


def prepare():
    banks = []
    for lang,rom,folder in [("en",EN,"cold"),("jp",ISO,"cold_jp")]:
        for run in start(rom,ROOT/"interface"/lang, ROOT/folder/"main_start.ppst"):
            banks.append({key:split(v) for key,v in live(rom,run).items()})
    rows = []
    for key in sorted(banks[0]):
        a,b = [d[key] for d in banks]
        for i in range(max(len(a),len(b))):
            rows.append((key+f".{i}",a[min(i,len(a)-1)].hex(),b[min(i,len(b)-1)].hex()))
    with (ROOT/"interface/rows.tsv").open("w",encoding="utf8") as f:
        for row in rows:
            print(*row,sep="\t",file=f)


def jobs():
    lines = (ROOT/"interface/rows.tsv").read_text().splitlines()
    return {f"ui{i//SIZE:02}":[line.split("\t") for line in lines[i:i+SIZE]]
            for i in range(0,len(lines),SIZE)}


def worker(lang,name):
    rom, folder, col = (EN,"cold",1) if lang=="en" else (ISO,"cold_jp",2)
    rows = [(r[0],(5,[b"5",bytes.fromhex(r[col]),b"",b"0"],1,0)) for r in jobs()[name]]
    capture(rom,ROOT/folder/"main_start.ppst",ROOT/"interface"/lang/name,rows)


def sheets():
    result = []
    for name,rows in jobs().items():
        pairs = []
        for key,*_ in rows:
            pairs.append(tuple(ROOT/"interface"/lang/name/(key.replace(":","_")+".png")
                               for lang in ("en","jp")))
        result.extend(pages(name,pairs,9,(26,182,430,90)))
    return result


def run_all():
    prepare()
    def run(pair):
        lang, name = pair
        out = ROOT/"interface"/lang/name
        out.mkdir(parents=True,exist_ok=True)
        cmd = [sys.executable,"-X","utf8","-u",__file__,lang,name]
        code = pool.run_cmd(cmd,out/"capture.log",2400)
        print(lang,name,code,flush=True)
        return code
    result = pool.run_pool([(lang,key) for key in jobs() for lang in ("en","jp")],run,workers=3)
    require(set(result.values())=={"ok"},result)
    print(len(sheets()),"interface sheets")


if __name__=="__main__":
    if len(sys.argv)==1:
        run_all()
    else:
        worker(*sys.argv[1:])
