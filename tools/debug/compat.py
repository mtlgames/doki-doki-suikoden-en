"""Exercise a real Japanese save in an isolated memory stick on the English disc."""
from pathlib import Path
import struct
import sys
import tempfile

from sweep import EN, ROOT, require
from probe import EMU, ISO, play, psp, write
from sheets import pages
from stress import CASES, MONEY, NAMES, seed

OUT = ROOT/"compat"
MARKER = 76543


def branch(rom,stick,save,group,case=None):
    folder = "cold" if rom==EN else "cold_jp"
    state = ROOT/folder/"pause.ppst"
    r = psp.Run(str(EMU),str(rom),str(OUT.resolve()),state=state,memstick=stick)
    try:
        require(struct.unpack("<I",r.ws.mem(MONEY,4))[0]==500,"clean branch")
        if save:
            if case:
                seed(r,case,rom==EN)
            else:
                write(r,MONEY,struct.pack("<I",MARKER))
            route = "5 circle;120 -,5 circle;80 -,5 left;20 -;5 circle;300 -,5 cross;100 -"
            action = "save"
        else:
            route = "5 down;25 -;5 circle;130 -,5 circle;80 -,330 -"
            action = "load"
        frame = 0
        for i,stop in enumerate(route.split(",")):
            frame = play(r,psp.parse_route(stop),frame)
            r.shot(f"{group}_{action}_{i}.png")
            amount, = struct.unpack("<I",r.ws.mem(MONEY,4))
            print(group,action,i,frame,amount,flush=True)
        if case:
            first,last,balance = CASES[case]
            parts = (first,last) if rom==EN else (last,first)
            require(amount==balance,(case,amount))
            for i,name in enumerate(parts):
                raw = name.encode("utf-16le")+bytes(2)
                require(r.ws.mem(NAMES+10*i,len(raw))==raw,(case,name))
        return amount
    finally:
        r.close()


def test():
    OUT.mkdir(parents=True,exist_ok=True)
    for group,rom in (("en",EN),("jp",ISO)):
        with tempfile.TemporaryDirectory(dir=OUT.resolve()) as stick:
            branch(rom,stick,True,group)
            saves = [p for p in Path(stick).rglob("PARAM.SFO") if "SAVEDATA" in p.parts]
            require(saves,"no PSP savedata written")
            print([p.parent.name for p in saves],flush=True)
            amount = branch(EN,stick,False,group)
            require(amount==MARKER,group+" save did not load")
        for case in CASES:
            with tempfile.TemporaryDirectory(dir=OUT.resolve()) as stick:
                for save in (True,False):
                    branch(rom,stick,save,group+"_"+case,case)


def sheets():
    pairs = [(OUT/("en_"+name),OUT/("jp_"+name)) for action,n in [("save",4),("load",3)]
             for name in (f"{action}_{i}.png" for i in range(n))]
    slots = [tuple(OUT/f"{lang}_{case}_load_0.png" for lang in ("en","jp"))
             for case in CASES]
    return [*pages("stick",pairs,3),*pages("slot",slots,3,(120,93,340,150))]


if __name__=="__main__":
    if sys.argv[1:]!=["sheets"]:
        test()
    print(len(sheets()),"save sheets")
