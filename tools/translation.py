"""Verify translation, review receipts and offline artwork for phase six."""
from collections import Counter
import hashlib
import importlib
from pathlib import Path
import subprocess
import sys

from . import batches, english, gfx

STORY = Path("work/qa/story")
PAIRS = Path("work/review")
SPANS = """1-2 3-4 5-7 8-9 10-15 16-27 28-30 31-35 36-45 46-48 49-54
55-60 61-64 65-70 71-77 78-81 82-84 85-88 89-96 97-101 102-104 105-110 111-122
123-124 125-130 131-136 137-143 144-149 150-161 162-179 180-185 186-197""".split()


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], check=True)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def refresh():
    run("tools/batches.py", "chapters")
    run("tools/skill.py", "qa_gate.py", "init", STORY/"manifest.tsv", STORY/"chapters", "--glob", "*.txt")


def reviewed(root, file):
    stem = file.stem
    require((root/(stem+".md")).stat().st_size > 0, stem)
    stamp = (root/(stem+".sha256")).read_text()
    require(hashlib.sha256(file.read_bytes()).hexdigest() == stamp, stem)
    verdict = root/"verdicts"/(stem+".tsv")
    row, = batches.read_tsv(verdict)
    require(row[:2] == [stem, "ok"], f"{stem} has unresolved findings")


def pairs():
    active = {i:e for i,e in batches.index().items() if batches.active(e)}
    require(len(active) == 9653 and all(english.payload(e) for e in active.values()), "incomplete text")
    checked = Counter()
    for span in SPANS:
        stem = "b"+span.partition("-")[0].zfill(3)
        path = PAIRS/(stem+".txt")
        reviewed(PAIRS, path)
        lines = path.read_text(encoding="utf8").splitlines()
        for n, line in enumerate(lines):
            if line.startswith(">> "):
                key, jp = line[3:].split(" | ", 1)
                require(jp == active[key]["jp"] and lines[n+1] == "   "+active[key]["en"],
                        f"{span} stale at {key}")
                checked[key] += 1
    require(checked == Counter(active.keys()), "pair reviews must cover every display row once")
    print(len(checked), "current pairs reviewed")


def graphics():
    inventory = gfx.survey()
    groups = {places[0][0] for places in inventory.values()}
    require(len(inventory) == 326 and sum(map(len, inventory.values())) == 484, "survey changed")
    total = Counter()
    for group in sorted(groups):
        ids = {n for n, places in inventory.items() if places[0][0] == group}
        if group == "logo":
            require(ids == set("0000 0002 0586 1098 1167 1314 3579 3580 3581".split()), group)
            total["logo or English"] += len(ids)
            continue
        specs = list(gfx.term_rows(group))
        require(Counter(r[0] for r in specs) == Counter(ids), group+" missing or duplicate entries")
        if group == "install":
            gfx.install()
            total["redrawn"] += 1
            continue
        draw = getattr(gfx, group, None) or importlib.import_module("tools.gfx_"+group).draw
        result = gfx.render(group, draw)
        skipped = {r[0] for r in specs if len(r) >= 3 and r[1] == "SKIP" and r[2].strip()}
        require(skipped | result.keys() == ids and not skipped & result.keys(), group)
        total["redrawn"] += len(result)
        total["nontext or English"] += len(skipped)
    gfx.movie()
    require(len(list(gfx.rows("gfx/movie.tsv"))) == 8, "movie cast")
    print("Graphics", dict(total), "plus eight opening name plates")


def check():
    run("tools/batches.py", "check")
    run("tools/batches.py", "lint")
    pairs()
    refresh()
    for path in (STORY/"chapters").glob("*.txt"):
        reviewed(STORY, path)
    run("tools/skill.py", "qa_gate.py", "check", STORY/"manifest.tsv", STORY/"verdicts")
    graphics()


if __name__ == "__main__":
    actions = {"check":check, "refresh":refresh, "graphics":graphics, "pairs":pairs}
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        sys.exit("expected check, refresh, pairs or graphics")
    actions[sys.argv[1]]()
