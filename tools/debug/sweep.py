"""Capture translated scenario fields from the live PSP VM, in resumable blocks."""
from pathlib import Path
import hashlib
import re
import struct
import subprocess
import sys

from scene_states import (ISO, VM, cache_key, evidence, index, load, play, psp, records,
                          require, scenarios, start, viewer, write)
import pool
from recon import DATA, iso9660

ROOT = Path("work/qa")
EN = Path("build/english.iso")
SIZE = 144


def block_keys(rom, jobs):
    """Isolated previews only read main_start and the commands sent to the VM.

    Include all non-scenario UMD files, the engine, renderer and tracked build
    inputs. Ignore unrelated scenario text and the resulting sector shifts.
    """
    common = hashlib.sha256()
    with rom.open("rb") as f:
        for path,sector,size,_ in iso9660.listing(f):
            if path.startswith(DATA+"script/") and not path.endswith("/main_start.dat"):
                continue
            f.seek(sector*2048)
            common.update(path.encode()+b"\0"+hashlib.sha256(f.read(size)).digest())
    paths = subprocess.check_output(["git","ls-files","-z"]).decode("utf8").split("\0")
    for name in sorted(paths):
        # Packaging reads the finished disc. It has no part in rendering a VM
        # preview. The disc contents and all producer scripts are still hashed.
        if name == "tools/release.py":
            continue
        if name and not name.startswith(("docs/","tests/","script/","work/",".")) and not name.endswith(".md"):
            common.update(name.encode()+b"\0"+hashlib.sha256(Path(name).read_bytes()).digest())
    # Reuse the scene driver's emulator, input and configuration fingerprint.
    common.update(cache_key(Path(__file__)).encode())
    keys = {}
    for name,items in jobs.items():
        h = common.copy()
        for key,(op,args,field,_) in items:
            h.update(repr((key,op,args,field)).encode()+b"\0")
        keys[name] = h.hexdigest()
    return keys


def entries(rom):
    scripts = dict(scenarios(rom))
    groups = {"choice": [], "line": [], "credit": []}
    for key, item in index(scripts, records):
        op, args, field, _ = item
        if op == 6:
            if field == 1:
                groups["choice"].append((key, item))
        elif op == 80:
            groups["credit"].append((key, item))
        else:
            groups["line"].append((key, item))
    return {f"{name}{i//SIZE:03}": rows[i:i+SIZE] for name, rows in groups.items()
            for i in range(0, len(rows), SIZE)}


def show(run, ptr, pc, item):
    """Start from a completed message, advance and finish the next one with Circle."""
    op, args, field, _ = item
    text = args[field]
    speaker = args[3] if op in (5, 7) else b"0"
    cmd = b"5,"+text+b",,"+speaker+b",,,,\n"
    require(len(text) < 256 and b"," not in text, text)
    write(run, ptr+pc, cmd+b"70,999,,,,,,\n")
    write(run, VM+0xa8, struct.pack("<I", pc))
    run.base = run.ws.call("cpu.status")["us"]
    steps = "5 circle;7 -;5 circle;9 -" if len(text.decode("cp932")) > 4 else "5 circle;36 -"
    play(run, psp.parse_route(steps))
    data = run.ws.mem(VM+0xa8, 0x10c+256)
    cursor, = struct.unpack_from("<I", data)
    actual = data[0x10c:].split(b"\0")[0]
    pattern = b".{1,16}".join(re.escape(p) for p in re.split(rb"@pl?", text))
    require(cursor == pc+len(cmd) and (actual == text or re.fullmatch(pattern, actual, re.S)),
            (cursor, pc+len(cmd), actual, text))


def capture(rom, base, out, rows):
    def shot(run, folder, stem):
        run.shot(stem+".png")
    with (out/"log.txt").open("w", encoding="utf8") as log:
        for run in start(rom, out, base):
            ptr, pc = struct.unpack("<II", run.ws.mem(VM+0xa4, 8))
            require(run.ws.mem(ptr, 5) == b"lbst\n" and 0 < pc < 8192, "viewer entry")
            for key, item in rows:
                print(key, flush=True)
                dest = out/key.replace(":", "_")
                op, args, field, offset = item
                if op == 6:
                    viewer.preview(run, item, base, load, shot, dest)
                    for n, label in enumerate(args[1:4], 1):
                        if label:
                            print(key[:-1]+str(n), file=log)
                else:
                    try:
                        show(run, ptr, pc, item)
                        shot(run, out, dest.name)
                    except ValueError as exc:
                        print("slow preview", exc, flush=True)
                        viewer.preview(run, item, base, load, shot, dest)
                    print(key, file=log)


def main():
    lang, *args = sys.argv[1:]
    require(lang in ("en", "jp"), lang)
    rom, folder = (EN, ROOT/"cold") if lang == "en" else (ISO, ROOT/"cold_jp")
    base = folder/"main_start.ppst"
    jobs = entries(rom)
    root = ROOT/"sweep"/lang
    if args and args[0] == "block":
        name = args[1]
        capture(rom, base, root/name, jobs[name])
        return
    key = cache_key(rom)
    require((folder/"main_start.sha256").read_text() == evidence(folder,"main_start",key),
            "regenerate main_start on this disc")
    names = args or [name for name in jobs if not name.startswith("credit")]
    def worker(name):
        out = root/name
        out.mkdir(exist_ok=True, parents=True)
        cmd = [sys.executable, "-X", "utf8", "-u", __file__, lang, "block", name]
        code = pool.run_cmd(cmd, out/"capture.log", 2400)
        print(name, code, flush=True)
        return code
    keys = block_keys(rom,jobs)
    result = pool.run_pool(names, worker, workers=6, key=keys.get,
                           marker=lambda n:root/n/"inputs")
    require(not any(v.startswith("FAIL") for v in result.values()), result)


if __name__ == "__main__":
    main()
