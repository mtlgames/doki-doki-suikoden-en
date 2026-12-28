"""Check warp inventory and string IDs without PPSSPP or the original disc."""
from pathlib import Path
import re
from types import SimpleNamespace

import pytest

from tools.debug.catalog import index, manifest, resident


def test_inventory():
    scenes = manifest(Path("tools/debug/scenes.tsv"))
    for i in range(1, 12):
        assert scenes[f"episode{i}"][:3] == ("prologue", f"card{65+i}", 0x1e)
    assert scenes["finale"][1] == "card58"
    assert {"save", "load", "install", "win", "rewards", "defeat", "retry",
            "shop", "equipment", "skills", "rename", "target"} <= scenes.keys()


@pytest.mark.parametrize("extra", [
    "a\tboot\t2\t1\t-", "b\tboot\t1\t1\t-", "b\tmissing\tcircle\t2\t-",
    "b\ta\tleft\t1\t123", "b\ta\tleft\t1",
])
def test_invalid_dependency_or_proof(tmp_path, extra):
    src = tmp_path / "bad.tsv"
    src.write_text("a\tboot\t1\t1\t-\n"+extra)
    with pytest.raises(ValueError):
        manifest(src)


def test_viewer_offsets():
    data = ("lbst\nlbed\n15,57,,,,,,\n5,二\n行,,0,,,,\n6,Yes,No,,,1,,\n"
            "80,1,Cast\nA,,18,152,120,\n").encode("cp932")
    records = re.compile(rb"(?ms)^(\d+),.*?(?=^\d+,|\Z)").finditer
    rows = dict(index({"demo": ("demo.dat", data)}, records))
    assert list(rows) == ["demo:2", "demo:3:1", "demo:3:2", "demo:4"]
    for _, args, field, start in rows.values():
        assert data.startswith(args[field]+b",", start)


@pytest.mark.parametrize("sites", [[4],[8,12]])
def test_resident_follows_live_target(sites):
    base = 0x8804000-0xc0
    offset = 0x16b6f0
    addr = base+offset
    words = {4:addr,8:(addr+0x8000)>>16,12:addr&65535}
    def mem(pos,size):
        return words[pos-base].to_bytes(size,"little")
    run = SimpleNamespace(ws=SimpleNamespace(mem=mem))
    row = {"id":"elf:1768d8","offset":0x1768d8,"ptr":{"0":[sites]}}
    assert resident(run,row)==offset
    words[sites[0]] = 0
    with pytest.raises(ValueError,match="nonliteral"):
        resident(run,row)
