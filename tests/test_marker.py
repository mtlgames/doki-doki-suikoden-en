"""Marker invariants that can be tested without PPSSPP."""
from pathlib import Path
import json
import re

import pytest

from tools import extract, layout, marker


def commands(data):
    header, body = data.split(b"lbed\n", 1)
    records = list(extract.RECORDS(body))
    offsets = {r.start(): i for i, r in enumerate(records)}
    labels = [(name, offsets[int(target)])
              for name, target in re.findall(rb"(?m)^(\w+),(\d+)$", header)]
    return [r[0].removesuffix(b"\n").split(b",") for r in records], labels


def test_jumps_and_fields():
    labels = fields = 0
    for path, data, kind in extract.sources():
        if kind != "scenario":
            continue
        mapping = {}
        before, targets = commands(data)
        for row in json.loads(path.read_text(encoding="utf8")):
            if layout.groups(row).startswith("-"):
                continue
            value = marker.marker(row, "ABC", kind, 48).encode("cp932")
            mapping[row["offset"]] = value
            command = int(row["id"].split(":")[1])-1
            before[command][row["arg"]] = value
            fields += 1
        after, rebuilt = commands(marker.scenario(data, mapping))
        assert targets == rebuilt and before == after, path
        labels += len(targets)
    assert (labels, fields) == (224, 8426)


def test_delimiter():
    with pytest.raises(ValueError, match="delimiter"):
        marker.scenario(b"lbst\nlbed\n5,A,,1,,,,\n", {12: b"A,B"})


def test_windows():
    limits = layout.boxes()
    for key in ("narration", "speech", "reply"):
        assert layout.fits(key, "M"*48 + "\n\n" + "M"*45, limits[key])
        assert not layout.fits(key, "\n\n" + "M"*46, limits[key])
        assert not layout.fits(key, "\n\n\nX", limits[key])
    assert layout.fits("choice", "X"*40+"，", limits["choice"])
    assert not layout.fits("choice", "X"*41+"，", limits["choice"])
    assert layout.drawn("@c1@pl / @p") == "WWWWWWWW / WWWWWWWW"


def test_inventory_has_complete_routes():
    limits = layout.boxes()
    seen = set()
    for path in Path("script").rglob("*.json"):
        for row in json.loads(path.read_text(encoding="utf8")):
            seen.update(k for k in layout.groups(row).split() if not k.startswith("-"))
    assert seen == limits.keys()
