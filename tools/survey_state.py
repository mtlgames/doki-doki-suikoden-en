"""Check the original first-dialogue state from tools/routes/recon.txt (PPSSPP qa-4)."""
import argparse
from pathlib import Path
import re
import struct

import zstandard

import check_rom
from recon import DATA, ISO, LAYOUT, iso9660, require


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("state", nargs="?", type=Path, default=Path("work/states/survey.ppst"))
    args = ap.parse_args()
    check_rom.check()
    packed = args.state.read_bytes()
    version, method, size, length = struct.unpack_from("<4I", packed)
    require((version, method) == (5, 2) and length < 80 * 1024**2, "expected a qa-4 Zstd state")
    decoded = zstandard.ZstdDecompressor().decompress(packed[-size:], max_output_size=length)
    require(len(decoded) == length and decoded.startswith(b"Memory\0", 0x44), "state layout")
    base = 0x08000000
    ram = decoded[0x64:0x64 + 32 * 1024**2]

    def word(addr):
        return struct.unpack_from("<I", ram, addr - base)[0]

    def locate(blob):
        pos = ram.index(blob)
        require(ram.find(blob, pos + 1) < 0, f"ambiguous occurrence of {blob[:16]!r}")
        return pos + base

    mode = locate("学園モード\0".encode("cp932"))
    module = mode - 0x173268
    require(word(module + 0x1a30d4 - 0xc0) == mode, "mode pointer")
    print(f"B4 {module:#010x}, mode {mode:#010x}, opcode 5 table value {word(module + 0x177c38 - 0xc0):#010x}")
    with ISO.open("rb") as disc:
        files = {p: (a, b) for p, a, b, _ in iso9660.listing(disc)}

        def read(name):
            sector, count = files[DATA + name]
            disc.seek(sector * 2048)
            return disc.read(count)

        script = read("script/main/main_start.dat")
        start = locate(script)
        line = script.split(b"\n5,", 1)[1].split(b",", 1)[0]
        shown = locate(line + b"\0")
        print(f"script {start:#010x}, text buffer {shown:#010x}")
        for m in re.finditer(re.escape(struct.pack("<I", start)), ram):
            p = base + m.start()
            cursor = word(p + 4)
            if cursor and script[cursor:].startswith(b"61,0,"):
                print(f"script pointer {p:#010x}, next command offset {cursor:#x}")
        for name in ("card_param_chara", "cmn_param", "card_param_equip", "card_param_event", "skilll_parameter"):
            raw = bytearray(read("common/" + name + ".dat"))
            addr = locate(raw[:32])
            count, stride, _, pool = struct.unpack_from("<HHII", raw, 8)
            for i in range(count):
                for col in LAYOUT[name][0]:
                    at = 32 + stride * i + col
                    rel, = struct.unpack_from("<I", raw, at)
                    target = 0 if rel == 0xffffffff else addr + 32 + pool + rel
                    struct.pack_into("<I", raw, at, target)
            require(ram.startswith(raw, addr - base), name)
            print(f"{name} {addr:#010x} matches after relocation")
    for m in re.finditer(b"PGF0", ram):
        pos = m.start()
        print(f"PGF {base + pos - 4:#010x}", ram[pos + 49:pos + 113].split(b"\0")[0])


if __name__ == "__main__":
    main()
