"""Trace the complete staff roll from a cold-boot branch, without skipping to the logo."""
import struct
import sys

from scene_states import VM, launch, records, require, scenarios, start
from sheets import pages
from sweep import ROOT, EN, ISO


def roll(lang):
    rom, folder = (EN,"cold") if lang=="en" else (ISO,"cold_jp")
    out = ROOT/"roll"/lang
    path, data = dict(scenarios(rom))["ending"]
    targets = {m.end():f"ending:{i}" for i,m in enumerate(records(data),1) if m[1]==b"80"}
    seen = set()
    for run in start(rom,out):
        launch(run,ROOT/folder,path)
        run.run_to(300)
        ptr,pc = struct.unpack("<II",run.ws.mem(VM+0xa4,8))
        require(run.ws.mem(ptr,len(data))==data and pc<min(targets),"credits entry")
        with (out/"log.txt").open("w") as log:
            for frame in range(340,24000,60):
                run.run_to(frame)
                pc, = struct.unpack("<I",run.ws.mem(VM+0xa8,4))
                if pc in targets and pc not in seen:
                    print(frame,targets[pc],flush=True)
                    print(targets[pc],file=log,flush=True)
                    seen.add(pc)
                if frame>=520 and (frame-520)%120==0:
                    run.shot(f"f{frame:05}.png")
                if pc>max(targets) and frame>1000:
                    for extra in (120,240,360,480):
                        run.run_to(frame+extra)
                        run.shot(f"tail{extra}.png")
                    break
        require(seen==targets.keys(),[targets[x] for x in targets.keys()-seen])


def sheets():
    a,b = ROOT/"roll/en",ROOT/"roll/jp"
    names = sorted(p.name for p in a.glob("*.png"))
    require(names==sorted(p.name for p in b.glob("*.png")) and len(names)>35,"roll mismatch")
    return list(pages("roll",[(a/n,b/n) for n in names],3))


if __name__=="__main__":
    if sys.argv[1]=="sheets":
        print(len(sheets()),"sheets")
    else:
        roll(sys.argv[1])
