"""Cold-boot PSP scene library. Run at the repository root."""
import argparse
import hashlib
import inspect
from pathlib import Path
import re
import struct
import sys
from PIL import Image

from catalog import index, manifest
from probe import EMU, ISO, OPEN, PATH, VM, play, psp, start, write
from recon import DATA, iso9660, require
import check_rom
import viewer

OUT = Path("work/states/debug")
MANIFEST = Path("tools/debug/scenes.tsv")
DAY = 0x89a745c
MODE = 0x8e98a64


def signature(path):
    with Image.open(path) as im:
        levels = im.convert("L").resize((12, 8), Image.Resampling.BOX).getdata()
        return "".join(f"{v//16:x}" for v in levels)


def screen(r, out, name, mode, reference):
    actual, = struct.unpack("<I", r.ws.mem(MODE, 4))
    require(actual == mode, f"{name}: mode {actual:x}, want {mode:x}")
    snapshot(r, out, name)
    if reference != "-":
        sig = signature(out/(name+".png"))
        distance = sum(abs(int(a, 16)-int(b, 16)) for a,b in zip(sig, reference, strict=True))
        require(distance <= 38, f"{name}: layout differs ({distance}): {sig}")


def scenarios(rom):
    with rom.open("rb") as f:
        for path, sector, count, _ in iso9660.listing(f):
            if path.startswith(DATA+"script/") and path.endswith(".dat"):
                f.seek(2048 * sector)
                yield Path(path).stem, (path[len(DATA):], f.read(count))


def records(data):
    return list(re.finditer(rb"(?ms)^(\d+),.*?(?=^\d+,|\Z)", data))


def load(r, path):
    r.ws.call("game.state.load", path=str(path.resolve()), wait=True)
    r.base = r.ws.call("cpu.status")["us"]
    r.keys = None


def snapshot(r, out, name):
    shot = Path(r.shot(str((out / (name+".png")).resolve())))
    require(not psp.blank(str(shot)), f"{name}: flat screen")
    r.save_state(out / (name+".ppst"))


def boot(r, out, scenes):
    pos = 0
    stops = {int(row[1]): key for key,row in scenes.items() if row[0] == "boot"}
    for n, keys in psp.parse_route(OPEN):
        if pos >= 2174:
            break
        r.press(keys)
        for stop in sorted(stops):
            if pos < stop <= pos+n:
                r.run_to(stop)
                name = stops[stop]
                screen(r, out, name, *scenes[name][2:])
        pos += n
        r.run_to(pos)
    require(pos == 2174 and r.ws.mem(VM+0x80, 4) == struct.pack("<I", 4), "name confirmation")
    r.press(set())
    r.save_state(out / "_entry.ppst")
    for stop in sorted(stops):
        if stop > pos:
            r.run_to(stop)
            name = stops[stop]
            screen(r, out, name, *scenes[name][2:])


def launch(r, out, path):
    load(r, out / "_entry.ppst")
    require(r.ws.mem(PATH, 27) == b"script/main/main_start.dat\0", "scenario selector")
    target = path.encode("ascii")+b"\0"
    saved = r.ws.mem(PATH, len(target))
    write(r, PATH, target)
    r.run_to(100)
    write(r, PATH, saved)


def check_vm(r, path, data):
    info = r.ws.mem(VM, 0xac)
    require(info.split(b"\0")[0] == path.encode(), f"{path}: VM path {info[:44]!r}")
    ptr, pc = struct.unpack_from("<II", info, 0xa4)
    require(0x8804000 <= ptr < 0xa000000-len(data) and r.ws.mem(ptr, len(data)) == data,
            f"{path}: loaded scenario mismatch")
    return pc


def scenario(r, out, name, item):
    path, data = item
    launch(r, out, path)
    if name == "ending":
        r.run_to(680)
        pc = check_vm(r, path, data)
        require(any(m.end() == pc and m[1] == b"80" for m in records(data)), f"credit PC {pc}")
    else:
        line = next(m for m in records(data) if m[1] == b"5")
        for f in (300, 550, 900, 1300, 1800, 2400):
            r.run_to(f)
            pc = check_vm(r, path, data)
            if pc >= line.end():
                break
        require(pc == line.end(), f"{name}: PC {pc}, want {line.end()}")
        text = line[0].split(b",")[1]
        # One ASCII byte can take a full typewriter tick. Let the first
        # message finish so the next Circle advances instead of completing it.
        r.run_to(f+max(80, len(text.decode("cp932"))*5+40))
        actual = r.ws.mem(VM+0x1b4, 256).split(b"\0")[0]
        require(actual == text, f"{name}: text {actual!r} expected {text!r}")
    snapshot(r, out, name)
    return pc


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cache_key(rom):
    # Only independent VM launches are reusable. Always cold-boot the menus,
    # viewer and their shared main_start state, even with --resume.
    h = hashlib.sha256(OPEN.encode())
    for path in (rom, EMU, Path(psp.__file__), Path(psp.HW_INI), Path(__file__).with_name("probe.py")):
        h.update(digest(path).encode())
    for func in (scenario, launch, load, check_vm, boot, snapshot, records, scenarios):
        h.update(inspect.getsource(func).encode())
    return h.hexdigest()


def evidence(out, name, key):
    return " ".join([key, digest(out/(name+".ppst")), digest(out/(name+".png"))])


def run_script(r, out, name, item, key, resume):
    proof = out/(name+".sha256")
    if resume and name != "main_start" and proof.is_file():
        try:
            if proof.read_text() == evidence(out, name, key):
                return
        except FileNotFoundError:
            pass
    scenario(r, out, name, item)
    proof.write_text(evidence(out, name, key))


def menu(r, out, name, row, scripts):
    parent, route, mode, reference = row
    load(r, out/(parent+".ppst"))
    if route.startswith("finish"):
        action, route = route.split(" ", 1)
        path, data = scripts["hizel_01_op" if parent == "morning" else parent]
        check_vm(r, path, data)
        if action == "finish-battle":
            write(r, DAY, struct.pack("<III", 4, 1, 2))
        write(r, VM+0xa8, struct.pack("<I", data.rindex(b"\n91,")+1))
    elif route.startswith("logo "):
        path, data = scripts["ending"]
        check_vm(r, path, data)
        write(r, VM+0xa8, struct.pack("<I", data.rindex(b"\n51,5,")+1))
        route = route.split(" ", 1)[1]
    elif route.startswith("card"):
        card = route[4:]
        path, data = scripts["main_start"]
        pc = check_vm(r, path, data)
        ptr, = struct.unpack("<I", r.ws.mem(VM+0xa4, 4))
        pos = data.index(b"\n15,66,")+4
        require(pc < pos and len(card) == 2, "missed card")
        write(r, ptr+pos, card.encode())
        route = "190"
    elif route.startswith("ko-"):
        action, route = route.split(" ", 1)
        hp = {"ko-rival": 0x9d97eb4, "ko-player": 0x9d953d4}[action]
        require(r.ws.mem(hp, 8) in (struct.pack("<II", 7, 7), struct.pack("<II", 10, 10)), "battle HP")
        write(r, hp, bytes(8))
    steps = []
    for token in route.split():
        if token.isdigit():
            steps.append((int(token), set()))
        else:
            steps.extend(psp.parse_route(f"5 {token};25 -"))
    play(r, steps)
    if parent == "prologue":
        # Require the live VM to have passed the selected background command
        # and reached its display wait. The eleven cards share a backdrop.
        after = data.index(b"\n70,60,", pos)+1
        wait_end = data.index(b"\n", after)+1
        require(r.ws.mem(ptr+pos, 2) == card.encode() and
                r.ws.mem(VM+0xa8, 4) == struct.pack("<I", wait_end), "card did not display")
    try:
        screen(r, out, name, mode, reference)
    except ValueError:
        # First strike is randomized. Replay the other card from this boot.
        if name != "turn" or steps[0][1] != {"left"}:
            raise
        load(r, out/(parent+".ppst"))
        play(r, [(5, {"right"}), *steps[1:]])
        screen(r, out, name, mode, reference)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["regen", "view", "list"])
    p.add_argument("manifest", type=Path, nargs="?", default=MANIFEST)
    p.add_argument("--rom", type=Path, default=ISO)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--only", nargs="+")
    p.add_argument("--ids", nargs="+")
    p.add_argument("--resume", action="store_true", help="reuse verified VM states for identical inputs")
    args = p.parse_args()
    check_rom.check()
    scripts = dict(scenarios(args.rom))
    scenes = manifest(args.manifest)
    if args.rom.name == "english.iso":
        # English confirmation and quit dialogs occupy fewer lines.
        scenes["confirm"] = (*scenes["confirm"][:3],
            "eeffffffffffccbbbefeefff778bdeeeddddeddeeeeeeedaedeefeefd868ededdbaa8426eddcc7444337eddccaa9aaac")
        scenes["quit"] = (*scenes["quit"][:3],
            "9abccbbbba88aaca986778549cdccccccca59cedddcdcec8adfeeeeeefd7ccdddddcddc7888a9988cb8877798799988a")
        scenes["ready"] = (*scenes["ready"][:3],
            "999887777766558999999632457cccccc532547eeeeee654568efeefe753667a9aa99753322333333223777777776656")
        scenes["episode1"] = (*scenes["episode1"][:3],
            "ddddecbccb9baacdcb999868abcb99bb9769dbc9988879aba88898898789dda9abaabcb9b88aaa89cb8ab99ba9abbcbc")
    strings = dict(index(scripts, records))
    require({"prologue", "battle", "school", "defeat", "results", "finale"} <= scenes.keys(),
            "incomplete scene manifest")
    if args.action == "list":
        for key, (_, fields, field, _) in strings.items():
            print(key, fields[field].decode("cp932").replace("\n", " / "))
        return
    names = [n for n in scripts if n != "deta_har_06"]
    require(len(names) == 151 and len(strings) >= 8429, "incomplete script inventory")
    if args.action == "view" and not args.ids:
        p.error("view needs --ids")
    wanted = set(args.only or names+list(scenes)) if args.action == "regen" else set()
    ids = args.ids or ([] if args.only else ["date_har_01:13", "date_har_01:93:1",
                                           "date_har_01:97", "date_har_03:174", "rei_05:43", "ending:13",
                                           "db:card_param_equip:1:20", "elf:173328"])
    if ids:
        wanted.add("main_start")
    def need(key):
        if key in names:
            return
        parent = scenes[key][0]
        if parent != "boot" and parent not in wanted:
            wanted.add(parent)
            need(parent)
    for key in list(wanted):
        need(key)
    failed = []
    out = args.out
    cache = cache_key(args.rom)
    for r in start(args.rom, out):
        boot(r, out, scenes)
        completed = {n for n,v in scenes.items() if v[0] == "boot"}
        for name in ["main_start"]+[n for n in names if n != "main_start"]+list(scenes):
            if name not in wanted or name in completed:
                continue
            try:
                if name in scripts:
                    run_script(r, out, name, scripts[name], cache, args.resume)
                else:
                    require(scenes[name][0] in completed, "missing parent")
                    menu(r, out, name, scenes[name], scripts)
                completed.add(name)
                print("OK", name, flush=True)
            except (RuntimeError, ValueError) as e:
                print("FAIL", name, e, flush=True)
                failed.append(name)
        if ids:
            require("main_start" in completed, "missing viewer base")
            with args.rom.open("rb") as f:
                bases = {Path(p).stem: sector*2048 for p, sector, _, _ in iso9660.listing(f)
                         if p.startswith(DATA+"script/")}
            with ((out/"viewer.tsv").open("w", encoding="utf-8") as log,
                  (out/"log.txt").open("w", encoding="utf-8") as coverage,
                  (out/"strings.tsv").open("w", encoding="utf-8") as addresses):
                for key, item in strings.items():
                    print(f"{key}\t{bases[key.split(':')[0]]+item[3]:x}", file=addresses)
                for key in ids:
                    require(re.fullmatch(r"[\w.:]+", key), "invalid string id")
                    dest = out/("view_"+key.replace(":", "_"))
                    item = strings.get(key) or viewer.lookup(key, args.rom, r)
                    if item[0] == 80:
                        path, data = scripts["ending"]
                        launch(r, out, path)
                        offset = viewer.credit(r, item, data, records, snapshot, dest)
                    else:
                        offset = viewer.preview(r, item, out/"main_start.ppst", load, snapshot, dest)
                    print(key, hex(offset), dest.name, sep="\t", file=log)
                    if key in strings:
                        print(f"TEXT {bases[key.split(':')[0]]+offset:x}", file=coverage)
                    print("OK viewer", key, flush=True)
    if failed:
        sys.exit(f"Failed {failed}")
    require(wanted <= completed, "incomplete scene set")
    print("OK", len(completed), "scenes,", len(ids), "viewer cases")


if __name__ == "__main__":
    main()
