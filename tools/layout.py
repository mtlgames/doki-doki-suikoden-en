"""Route extracted IDs to their native windows, metadata or non-display data."""
from pathlib import Path
import re


def groups(r):
    key = r["id"]
    if r["status"] == "data" or r["jp"] == "{lf}":
        return "-spacing"
    if key.startswith("db:"):
        _, bank, row, col = key.split(":")
        if bank == "cmn_param":
            if col == "28":
                return "-sort-key"
            if int(row) < 84:
                return "member battle-name versus"
            return "item detail-name reward"
        if bank == "skilll_parameter":
            return {"14": "skill-info", "18": "effect", "1c": "skill skill-list",
                    "3c": "skill-narrow"}[col]
        if bank in ("card_param_equip", "card_param_event"):
            return {"24": "description", "14": "description", "20": "-placeholder",
                    "18": "-placeholder", "1c": "effect"}[col]
        return "-legacy-db"
    if "op" in r:
        if r["op"] == 999:
            return "-unused-op"
        if r["op"] == 80:
            return "credits"
        if r["op"] == 6:
            return "choice"
        if r["op"] == 7:
            return "reply"
        return "speech" if r["speaker"] not in ("0", "") else "narration"
    if key == "sfo:TITLE":
        return "-metadata"
    return executable(r)


def executable(r):
    a = r["offset"]
    if a < 0x16b690 or a < 0x172634 and r["jp"].endswith("{lf}"):
        return "-trace"
    if 0x172a20 <= a < 0x173328 or 0x1772b8 <= a <= 0x178120:
        return "-legacy-ui"
    if 0x190e28 <= a <= 0x190f44 or 0x19f2f0 <= a < 0x1a3000:
        return "-legacy-ui"
    if a in (0x190558, 0x190b94, 0x19e504) or 0x19dd30 <= a < 0x19e0e4:
        return "-trace"
    if 0x1767e0 <= a <= 0x176914 or 0x19e0e4 <= a <= 0x19e11c:
        return "-metadata"
    if a == 0x190790:
        return "-format"
    if a >= 0x1a30c0:
        return "keyboard"
    if 0x1769b4 <= a <= 0x1769bc:
        return "-pack-number"
    if a == 0x1769a8:
        return "pack-name"
    if r["encoding"] == "utf-8":
        return "system"
    if 0x1905ec <= a < 0x19070c:
        return "speaker"
    if 0x19070c <= a < 0x190790:
        return "speaker result-name"
    if a in (0x16bde4, 0x16bdf4, 0x16d630) or 0x16c020 <= a <= 0x16c038:
        return "command"
    if a == 0x16d780:
        return "damage"
    if a in (0x16b6e0, 0x16b980, 0x16babc, 0x16bae4, 0x16be00, 0x16be10, 0x16c114):
        return "question"
    if 0x16d960 <= a <= 0x16e410 or 0x172818 <= a <= 0x1728c0 or a in (
            0x176550, 0x176558, 0x1767ac, 0x1767b4):
        return "hint"
    if a < 0x172634 or a == 0x1909e8:
        return "battle-note"
    if a < 0x172708:
        return "category"
    if a < 0x172728:
        return "tab"
    if a < 0x1727a8:
        return "sort"
    if a < 0x172818:
        return {0x1727b8: "counts", 0x1727c8: "subtotal"}.get(a, "column")
    if a < 0x173328:
        return "term"
    if a < 0x173340:
        return "mode"
    if a < 0x1733c4:
        return "blurb"
    if 0x173758 <= a <= 0x173784:
        return "setting"
    if 0x173798 <= a <= 0x1737d0:
        return "value"
    if a == 0x1737dc:
        return "narration"
    if a in (0x1738b0, 0x173b78, 0x174f80):
        return "cost"
    if a == 0x1738bc:
        return "pack-row"
    if 0x1738cc <= a < 0x173940:
        return "pack-help"
    if a in (0x173a68, 0x173c30, 0x174f88, 0x174f90, 0x174f98):
        return "-operator"
    if a in (0x173a6c, 0x173b70):
        return "result-name"
    if 0x1744d8 <= a <= 0x1744f4:
        return "pause"
    if 0x176020 <= a <= 0x1760bc:
        return "location"
    if 0x176594 <= a <= 0x176610:
        return "yes-no"
    if 0x176168 <= a <= 0x176464:
        return "system-notice"
    if r["jp"].startswith("@c") or 0x176650 <= a <= 0x176770 or a in (0x1908d8, 0x1908ff):
        return "question"
    raise ValueError(r["id"])


def boxes():
    rows = {}
    for line in Path("docs/boxes.tsv").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            key, wrap, cells, shot, lines, note = line.split("\t")
            if key in rows or not note:
                raise ValueError(key)
            rows[key] = int(cells), int(lines), shot
    return rows


def drawn(text):
    text = re.sub(r"@c[0-9]", "", text.replace("{lf}", "\n"))
    return re.sub("@pl?", "W"*8, text)


def fits(key, text, budget):
    """Double-pixel units keep fractional advances exact for 11/13 px faces."""
    import unicodedata
    cells, height, _ = budget
    size = {
        "narration": 13, "speech": 13, "reply": 13, "credits": 18,
        "question": 16, "system-notice": 16, "yes-no": 16, "item": 12,
        "detail-name": 12, "reward": 14, "effect": 10, "hint": 12, "sort": 12,
    }.get(key, 12)
    lines = text.split("\n")
    if len(lines) > height:
        return False
    for i, line in enumerate(lines):
        limit = 45 if key in ("narration", "speech", "reply") and i == 2 else cells
        pixels2 = sum(size * (2 if unicodedata.east_asian_width(c) in "WF" else 1)
                      for c in line)
        if pixels2 > limit * size:
            return False
    return True
