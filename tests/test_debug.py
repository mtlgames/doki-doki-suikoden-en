"""Check warp inventory and string IDs without PPSSPP or the original disc."""
from pathlib import Path
import re

import pytest

from tools.debug.catalog import index, manifest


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
