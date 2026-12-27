"""Check the committed Japanese fields against the pinned disc, independently
walking VM records, BDPC slots and string pools and scanning both ELF loads.
"""
from collections import Counter
import json
from pathlib import Path
import re
import struct

import pytest

from tools import extract
from tools.literals import references
from tools.recon import LAYOUT


@pytest.fixture(scope="module")
def banks():
    return {path: (raw, kind, json.loads(path.read_text(encoding="utf-8")))
            for path, raw, kind in extract.sources()}


def test_roundtrip(banks):
    assert set(banks) == set(Path("script").rglob("*.json"))
    assert Counter(kind for _, kind, _ in banks.values()) == {
        "scenario": 152, "db": 17, "elf": 1, "sfo": 1}
    tables = extract.codecs(banks[Path("script/system/elf.json")][0])
    seen = set()
    escapes = []
    totals = Counter()
    for path, (raw, kind, rows) in banks.items():
        expected = extract.records(path, raw, kind, tables)
        ranges = bytearray(len(raw))
        for row, original in zip(rows, expected, strict=True):
            key = row["id"]
            assert key not in seen
            seen.add(key)
            assert isinstance(row["en"], str)
            for name, value in original.items():
                if name not in ("en", "notes", "status", "box"):
                    assert row[name] == value, (key, name)
            if original["status"] == "data":
                assert row["status"] == "data" and not row["en"], key
            enc = row["encoding"]
            codec = tables["system/" + enc if kind in ("sfo", "elf") else enc]
            start, length = row["offset"], row["max"]
            end = start + length
            assert 0 <= start <= end <= len(raw)
            assert not any(ranges[start:end]), key
            ranges[start:end] = b"\1" * length
            assert codec.encode(row["jp"]) == raw[start:end], key
            totals[kind] += length
            escapes.extend((key, code) for code in re.findall(r"\[[0-9A-F]{2}\]", row["jp"]))
        # Search the original, including bytes adjacent to pointers and gaps.
        for match in re.finditer(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){2,}", raw):
            if kind == "elf" and match.start() >= 0x1b6104:
                continue  # non-loaded section and relocation data
            if kind == "elf" and match.start() in (0x1a2a45, 0x1a2a5b):
                continue  # numeric lookup table, u16 steps of 15 or 16
            assert all(ranges[match.start():match.end()]), (path, hex(match.start()))
    assert len(seen) == 14433
    assert totals == {"scenario": 401362, "db": 210475, "elf": 13598, "sfo": 27}
    assert escapes == [("db:system_load.0:78:8", "[91]")]


def test_script_coverage(banks):
    # Walk by LF boundaries and split commas independently of catalog.index.
    fields = Counter()
    commands = labels = total = 0
    for path, (data, kind, rows) in banks.items():
        if kind != "scenario":
            continue
        header, body = data.split(b"lbed\n")
        assert header.startswith(b"lbst\n") and body.endswith(b"\n")
        total += len(data)
        cursor = 0
        starts = set()
        actual = iter(rows)
        for number, line in enumerate(re.split(rb"\n(?=\d+,)", body[:-1]), 1):
            commands += 1
            starts.add(cursor)
            args = line.split(b",")
            assert len(args) == 8
            op = int(args[0])
            offset = len(data) - len(body) + cursor + len(args[0]) + 1
            for i, value in enumerate(args[1:], 1):
                if value and i in {5: (1,), 6: (1, 2, 3), 7: (1,), 80: (2,), 999: (1,)}.get(op, ()):
                    row = next(actual)
                    key = f"{path.stem}:{number}" + (f":{i}" if op == 6 else "")
                    assert (row["id"], row["offset"], row["max"]) == (key, offset, len(value))
                    fields[op] += 1
                else:
                    assert value.isascii(), (path, number, i)
                offset += len(value) + 1
            cursor += len(line) + 1
        assert cursor == len(body) and next(actual, None) is None
        for line in header.splitlines()[1:]:
            name, target = line.split(b",")
            assert name.isascii() and int(target) in starts
            labels += 1
    assert (total, commands, labels) == (748317, 27639, 224)
    assert fields == {5: 8071, 6: 167, 7: 152, 80: 37, 999: 2}


def test_database_coverage(banks):
    slots = empty = strings = 0
    assert {p.stem for p, (_, k, _) in banks.items() if k == "db"} == LAYOUT.keys()
    for path, (data, kind, rows) in banks.items():
        if kind != "db":
            continue
        refs, inline = LAYOUT[path.stem]
        assert data[:4] == b"BDPC" and int.from_bytes(data[4:6], "little") == 32
        count, stride = struct.unpack_from("<HH", data, 8)
        pool = 32 + count * stride
        by_id = {r["id"]: r for r in rows}
        entries = {m.start(): len(m.group()) for m in re.compile(rb"[^\0]+").finditer(data, pool)}
        for i in range(count):
            base = 32 + i * stride
            for col in refs + inline:
                key = f"db:{path.stem}:{i}:{col:x}"
                cell = base + col
                if col in refs:
                    rel, = struct.unpack_from("<I", data, cell)
                    if rel == 0xffffffff:
                        assert key not in by_id
                        continue
                    assert rel % 4 == 0 and by_id[key]["ptr"] == cell
                    start = pool + rel
                    length = entries.pop(start)
                    assert data[start + length] == 0
                    strings += 1
                else:
                    start = cell
                    limit = base + min((x for x in inline if x > col), default=stride)
                    length = data.index(0, start, limit) - start
                    slots += 1
                    empty += length == 0
                row = by_id.pop(key)
                assert (row["offset"], row["max"]) == (start, length)
        assert not entries and not by_id, path
    assert (strings, slots, empty) == (3551, 1956, 174)


def test_system_coverage(banks):
    sfo, _, (title,) = banks[Path("script/system/title.json")]
    assert (title["offset"], title["capacity"]) == (428, 127)
    assert sfo[428:556].rstrip(b"\0").decode() == title["jp"] == "どきどきすいこでん"
    elf, _, rows = banks[Path("script/system/elf.json")]
    assert Counter(r["encoding"] for r in rows) == {"cp932": 433, "utf-8": 56, "utf-16le": 7}
    mapped = {r["offset"]: r for r in rows}
    assert mapped[0x173328]["ptr"]["0"].count([0x1a30d4]) == 1
    assert [0x1a73b0] in mapped[0x1905f4]["ptr"]["0"]
    assert mapped[0x1908ff]["jp"].startswith("所持アイテム")
    assert mapped[0x177f68]["jp"].startswith("戦国絵札遊戯")
    assert set(mapped[0x172b2c]["ptr"]) == {"0", "21", "22"}
    assert [mapped[p]["jp"] for p in (0x1a30c0, 0x1a30ca, 0x1a31ac)] == [
        "名字入力", "名前入力", "パック名入力"]
    targets = references(elf)
    covered = bytearray(len(elf))
    for pos, row in mapped.items():
        enc = row["encoding"]
        end = pos + row["max"]
        assert elf.startswith("\0".encode(enc), end)
        assert pos in targets or pos == 0x1a30ca
        assert elf[pos:end].decode(enc).replace("\n", "{lf}") == row["jp"]
        covered[pos:end] = b"\1" * (end - pos)
    for match in re.finditer(rb"(?:\xe3[\x81-\x83][\x80-\xbf]){2,}|(?:[\x41-\x96\xa1-\xf6]\x30){3,}",
                             elf[:0x1b6104]):
        assert all(covered[match.start():match.end()]), hex(match.start())


def test_dump_refuses_existing_file(tmp_path, monkeypatch):
    path = tmp_path / "script.json"
    path.write_text("English in progress", encoding="utf-8")
    monkeypatch.setattr(extract, "sources", lambda: [(path, b"", "elf")])
    monkeypatch.setattr(extract, "codecs", lambda elf: {})
    with pytest.raises(FileExistsError):
        extract.dump("en", False)
    assert path.read_text(encoding="utf-8") == "English in progress"
