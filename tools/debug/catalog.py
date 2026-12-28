"""Scene dependencies and field IDs, independent of the emulator."""
import re
import struct


def resident(run, row):
    """Follow a relocated pointer or LUI/ADDIU in the running PSP module."""
    base = 0x8804000-0xc0
    sites = row["ptr"]["0"][0]
    if len(sites) == 1:
        address, = struct.unpack("<I", run.ws.mem(base+sites[0], 4))
    else:
        high, = struct.unpack("<H", run.ws.mem(base+sites[0], 2))
        low, = struct.unpack("<h", run.ws.mem(base+sites[1], 2))
        address = (high << 16)+low
    if not 0x16a000 <= address-base < 0x1b4cd4:
        raise ValueError(f"{row['id']}: nonliteral at {address:#x}")
    return address-base


def manifest(path):
    result = {}
    stops = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, parent, steps, mode, proof = line.split("\t")
        if name in result or not re.fullmatch(r"\w+", name):
            raise ValueError(f"invalid or duplicate scene {name}")
        if parent == "boot":
            if int(steps) <= 0 or int(steps) in stops:
                raise ValueError(f"invalid or duplicate boot stop {steps}")
            stops.add(int(steps))
        elif parent not in ("main_start", "ending") and parent not in result:
            raise ValueError(f"{name}: missing earlier parent {parent}")
        if proof != "-" and not re.fullmatch("[a-f0-9]{96}", proof):
            raise ValueError(f"{name}: malformed layout sample")
        result[name] = (parent, steps, int(mode, 16), proof)
    return result


def index(scripts, records):
    for stem, (_, data) in scripts.items():
        for number, match in enumerate(records(data), 1):
            op = int(match[1])
            if op not in (5, 6, 7, 80, 999):
                continue
            args = match[0].rstrip(b"\n").split(b",")
            if len(args) != 8:
                raise ValueError(f"{stem}:{number}: expected 7 arguments")
            fields = [1, 2, 3] if op == 6 else [2] if op == 80 else [1]
            for field in fields:
                if args[field]:
                    key = f"{stem}:{number}" + (f":{field}" if op == 6 else "")
                    start = match.start()+sum(len(a)+1 for a in args[:field])
                    yield key, (op, args, field, start)
