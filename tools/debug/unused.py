"""Check both apparent Japanese leftovers with their real opcode and next message."""
import struct

from sweep import ROOT, EN, ISO, start, load, VM, write, records, scenarios, play, psp, require
from sheets import pages


def verify(rom,lang,folder):
    out = ROOT/"opcode"/lang
    with (out.parent/(lang+".tsv")).open("w",encoding="utf8") as log:
        for run in start(rom,out):
            for name,(_,data) in scenarios(rom):
                cmds = records(data)
                for i,cmd in enumerate(cmds):
                    if cmd[1]!=b"999":
                        continue
                    load(run,ROOT/folder/(name+".ppst"))
                    ptr, = struct.unpack("<I",run.ws.mem(VM+0xa4,4))
                    require(run.ws.mem(ptr,len(data))==data,name)
                    next_cmd = cmds[i+1]
                    require(next_cmd[1]==b"5",name)
                    write(run,VM+0xa8,struct.pack("<I",cmd.start()))
                    play(run,psp.parse_route("5 circle;730 -"))
                    pc, = struct.unpack("<I",run.ws.mem(VM+0xa8,4))
                    actual = run.ws.mem(VM+0x1b4,256).split(b"\0")[0]
                    run.shot(name+".png")
                    require(pc==next_cmd.end() and actual==next_cmd[0].split(b",")[1],
                            (name,pc,next_cmd.end(),actual))
                    print(f"{name}:{i+1}",cmd.start(),pc,sep="\t",file=log)


def sheets():
    root = ROOT/"opcode"
    keys = ["rei_05:43","youko_01:69"]
    for lang in ("en","jp"):
        rows = (root/(lang+".tsv")).read_text().splitlines()
        require(sorted(r.split("\t")[0] for r in rows)==keys,lang)
    pairs = [tuple(root/lang/(k.split(":")[0]+".png") for lang in ("en","jp")) for k in keys]
    return list(pages("opcode",pairs,2,(26,182,430,90)))


if __name__=="__main__":
    (ROOT/"opcode").mkdir(exist_ok=True,parents=True)
    verify(EN,"en","cold")
    verify(ISO,"jp","cold_jp")
    print(len(sheets()),"opcode sheets")
