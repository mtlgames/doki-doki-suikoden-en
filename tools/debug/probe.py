"""Step an isolated PPSSPP instance through buttons, RAM reads and VM probes."""
from pathlib import Path
import argparse
import base64
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from recon import ISO
from skill import SCRIPTS
sys.path.append(SCRIPTS)
import psp

EMU = Path("tools/ppsspp-headless/PPSSPPHeadless.exe").resolve()
OPEN = Path("tools/routes/recon.txt").read_text()
PATH = 0x8977d58
VM = 0x9d9a7c0


def write(run, addr, data):
    run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())
    if run.ws.mem(addr, len(data)) != data:
        raise ValueError(f"write failed {addr:#x}")


def play(run, steps, frame=0):
    for n, keys in steps:
        run.press(keys)
        frame += n
        run.run_to(frame)
    run.press(set())
    return frame


def start(rom, out, state=None):
    import tempfile
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.resolve()) as ms:
        r = psp.Run(str(EMU), str(rom), str(out.resolve()), state=state, memstick=ms)
        try:
            r.ws.s.settimeout(180)
            yield r
        finally:
            r.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("label")
    p.add_argument("steps", help="semicolon-separated route with @frame (cold route), ?addr:hexlen, !addr:hexbytes, =scenario/path.dat, +snapshot, *shot")
    p.add_argument("--state", type=Path)
    args = p.parse_args()
    out = Path("work/qa/probe") / args.label
    for r in start(ISO, out, args.state):
        frame = 0
        for step in args.steps.split(";"):
            if step.startswith("@"):
                pos = 0
                for n, keys in psp.parse_route(OPEN):
                    end = min(pos+n, int(step[1:]))
                    if end > frame:
                        r.press(keys)
                        r.run_to(end)
                        frame = end
                    pos += n
                r.press(set())
            elif step.startswith("~"):
                path = Path("work/qa/probe", step[1:]+".ppst").resolve()
                r.ws.call("game.state.load", path=str(path), wait=True)
                r.base = r.ws.call("cpu.status")["us"]
                r.keys = None
                frame = 0
            elif step.startswith("?"):
                a, n = (int(s, 16) for s in step[1:].split(":"))
                data = r.ws.mem(a, n)
                for x in range(0, n, 16):
                    print(hex(a+x), data[x:x+16].hex(" ", 4), flush=True)
            elif step.startswith("!"):
                a, data = step[1:].split(":")
                write(r, int(a, 16), bytes.fromhex(data))
            elif step.startswith("="):
                write(r, PATH, b"script/"+step[1:].encode()+b".dat\0")
            elif step.startswith(("+", "*")):
                name = step[1:] or str(frame)
                r.shot(name+".png")
                if step.startswith("+"):
                    r.save_state(out/(name+".ppst"))
                data = r.ws.mem(VM, 0x1f4)
                print(name, data[:50].split(b"\0")[0], *(hex(x) for x in struct.unpack_from("<II", data, 0xa4)), data[0x1b4:].split(b"\0")[0].decode("cp932","replace"), flush=True)
            else:
                frame = play(r, psp.parse_route(step), frame)


if __name__ == "__main__":
    main()
