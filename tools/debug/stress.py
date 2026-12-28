"""Temporary RAM-only stress saves branched from the current disc's verified menu states."""
import struct
import sys

from scene_states import DAY, MODE, load, play, psp, write, require
from sweep import ROOT, ISO, EN, start, scenarios, index, records, viewer
from sheets import pages, read

OUT = ROOT/"stress"
NAMES = 0x89c8460
MONEY = 0x89c88dc
MEMBER = 0x89c84d8
COMMON = 0x8e77ae0
ROUTES = {
    "pause": ("school","start 90",0x1c),
    "save": ("pause","circle 90",0x1c),
    "load": ("pause","down circle 90",0x1c),
    "packs": ("school","left left circle 90",0x15),
    "members": ("packs","circle 90",0x18),
    "skills": ("members","triangle 90",0x18),
    "gear": ("packs","down circle 90",0x17),
    "filter": ("gear","select 90",0x17),
    "equipment": ("gear","triangle 90",0x17),
    "garment": ("gear","down down down triangle 90",0x17),
    "shop": ("school","left circle 90",0x1f),
    "buy": ("shop","circle 90",0x1f),
    "details": ("shop","triangle 90",0x1f),
    "sale": ("shop","rtrigger 90",0x1f),
    "last": ("sale","up 90",0x1f),
    "sale_detail": ("last","triangle 90",0x1f),
    "inspect": ("turn","cross 65",4),
    "look_other": ("inspect","down square 55",4),
    "items": ("turn","circle 150",4),
    "item_info": ("items","triangle 35",4),
}
CASES = {"full":("ＷＷＷＷ","ＭＭＭＭ",999999), "one":("Ｉ","Ａ",1), "zero":("Alex","West",0)}
CHAPTERS = range(1,12)
DIALOGUE = ["date_har_03:174","haruka_01:176","youko_03:191"]


def seed(run,case,english):
    first,last,money = CASES[case]
    if not english:
        first,last = last,first
    write(run,NAMES,first.encode("utf-16le").ljust(10,b"\0")+last.encode("utf-16le").ljust(10,b"\0"))
    require(struct.unpack("<I",run.ws.mem(MONEY,4))[0]==500,"starting money")
    write(run,MONEY,struct.pack("<I",money))
    if case!="full":
        return
    # The 351-byte inventory uses FE for an undiscovered item.
    require(run.ws.mem(MONEY+4+310,1)==b"\x02","Kettle Water")
    write(run,MONEY+4+84,bytes([99])*267)
    for i in range(10):
        addr = MEMBER+100*i
        require(run.ws.mem(addr+2,2)==struct.pack("<H",i+1),"roster")
        write(run,addr,bytes([99,1]))
        write(run,addr+4,struct.pack("<5H",99,99,99,99,99))
    # Preserve record IDs, indices and sort keys. Give all 32-byte name slots
    # the widest real names from the respective banks.
    bank = bytearray(run.ws.mem(COMMON,351*80))
    for i in range(351):
        require(struct.unpack_from("<H",bank,80*i)[0]==i,("row",i))
        pos = 80*(24 if i<84 else 87)+8
        bank[80*i+8:80*i+40] = bank[pos:pos+32]
    write(run,COMMON,bank)


def exercise(lang):
    rom,folder = (EN,"cold") if lang=="en" else (ISO,"cold_jp")
    source = ROOT/folder
    strings = dict(index(dict(scenarios(rom)),records))
    # Only vary the chapter selector. Do not invent progression flags or
    # acquired party members. Reopen Buy with the selector set.
    for run in start(rom,OUT/lang/"stock"):
        for chapter in CHAPTERS:
            load(run,source/"school.ppst")
            require(struct.unpack("<I",run.ws.mem(DAY+4,4))[0]==1,"chapter base")
            # Changing chapter before the first shop frame dispatches
            # a story event instead on the Japanese UMD.
            frame = play(run,psp.parse_route("5 left;25 -;5 circle"))
            run.press(set())
            while struct.unpack("<I",run.ws.mem(MODE,4))[0]!=0x1f:
                frame += 1
                require(frame<=120,("shop entry",chapter))
                run.run_to(frame)
            write(run,DAY+4,struct.pack("<I",chapter))
            play(run,psp.parse_route("80 -;5 rtrigger;55 -;5 ltrigger;85 -"),frame)
            run.shot(f"{chapter}.png")
            mode, = struct.unpack("<I",run.ws.mem(MODE,4))
            require(mode==0x1f,(chapter,hex(mode)))
            require(struct.unpack("<I",run.ws.mem(DAY+4,4))[0]==chapter,"chapter reset")
            print("stock",chapter,flush=True)
    for case in CASES:
        out = OUT/lang/case
        for run in start(rom,out):
            def seeded(r,path):
                load(r,path)
                seed(r,case,lang=="en")
            def shot(r,folder,name):
                r.shot(name+".png")
            for key in DIALOGUE:
                viewer.preview(run,strings[key],source/"main_start.ppst",seeded,shot,
                               out/key.replace(":","_"))
            for name,(parent,route,mode) in ROUTES.items():
                print(case,name,flush=True)
                if parent in ("school","turn"):
                    seeded(run,source/(parent+".ppst"))
                    if parent=="turn" and case=="full":
                        write(run,0x9d953d4,struct.pack("<II",999,999))
                else:
                    load(run,out/(parent+".ppst"))
                steps = []
                for word in route.split():
                    if word.isdigit():
                        steps.append((int(word),set()))
                    else:
                        steps.extend(psp.parse_route(f"5 {word};25 -"))
                play(run,steps)
                actual, = struct.unpack("<I",run.ws.mem(MODE,4))
                if mode is not None:
                    require(mode==actual,(name,mode,actual))
                shot(run,out,name)
                require(not psp.blank(str(out/(name+".png"))),name)
                if any(v[0]==name for v in ROUTES.values()):
                    run.save_state(out/(name+".ppst"))


def sheets():
    stock = [tuple(OUT/lang/"stock"/f"{n}.png" for lang in ("en","jp")) for n in CHAPTERS]
    for series in zip(*stock):
        # Compare the item rows only. Prices, stock and names change on
        # entering chapter three. A stale shop screen could pass the mode test.
        rows = [b"".join(line[48*3:424*3] for line in read(p)[3][102:233])
                for p in series]
        require(rows[0]==rows[1] and rows[1]!=rows[2] and len(set(rows[2:]))==1,
                ("shop inventory",series[0]))
    result = list(pages("stock",stock,3))
    for case in CASES:
        def pairs(names):
            return [tuple(OUT/lang/case/(key.replace(":","_")+".png") for lang in ("en","jp"))
                    for key in names]
        result.extend(pages("stress_"+case,pairs(ROUTES),3))
        result.extend(pages("names_"+case,pairs(DIALOGUE),3,(26,182,430,90)))
    return result


if __name__=="__main__":
    if sys.argv[1]=="sheets":
        print(len(sheets()),"sheets")
    else:
        exercise(sys.argv[1])
