"""Read qa-4 PSP RAM and scenario records for warp research."""
from pathlib import Path
import re
import struct
import sys

import zstandard

sys.path.append(str(Path(__file__).resolve().parents[1]))
from recon import ISO


def memory(state):
    data = Path(state).read_bytes()
    ver, method, size, length = struct.unpack_from("<4I", data)
    if (ver, method) != (5, 2) or length > 80 << 20:
        raise ValueError("expected qa-4 PSP state")
    raw = zstandard.ZstdDecompressor().decompress(data[-size:], max_output_size=length)
    return raw[0x64:0x2000064]


def scripts():
    with ISO.open("rb") as f:
        for line in Path("docs/re/scripts.tsv").read_text().splitlines()[1:]:
            path, lba, count, *_ = line.split("\t")
            f.seek(int(lba)*2048)
            yield Path(path).stem, f.read(int(count))


def dump(ram, addr, n):
    for a in range(addr, addr+n, 16):
        b = ram[a-0x8000000:a-0x8000000+16]
        print(f"{a:08x}", " ".join(f"{v:08x}" for v in struct.unpack("<4I", b)),
              re.sub(r"[\x00-\x1f]", ".", b.decode("cp932", "replace")))


if __name__ == "__main__":
    args = sys.argv[1:]
    ram = memory(args.pop(0) if args[0].endswith(".ppst") else "work/states/survey.ppst")
    if args[0] == "find":
        for s in args[1:]:
            key = struct.pack("<I", int(s, 16)) if s.startswith("0x") else s.encode("cp932")
            print(s, *(hex(m.start()+0x8000000) for m in re.finditer(re.escape(key), ram)))
    elif args[0] == "script":
        for name, data in scripts():
            if name in args[1:]:
                print(name, len(data), data[:600].decode("cp932", "replace"), "...", data[-220:].decode("cp932", "replace"))
    elif args[0] == "dis":
        import capstone as cs
        md = cs.Cs(cs.CS_ARCH_MIPS, cs.CS_MODE_MIPS32)
        md.skipdata = True
        a, n = (int(x, 16) for x in args[1:])
        for ins in md.disasm(ram[a-0x8000000:a-0x8000000+n], a):
            print(f"{ins.address:08x} {ins.mnemonic} {ins.op_str}")
    else:
        dump(ram, *(int(x, 16) for x in args))
