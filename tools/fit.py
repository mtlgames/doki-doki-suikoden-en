"""English box inventory, expanded variables and post-polish release checks."""
from pathlib import Path
import re

from . import batches, disc, english, layout, translation
from .recon import require


def display(r, text):
    if "op" in r:
        return layout.drawn(text)
    key = r["id"]
    text = re.sub(r"@c\d|@p\d\d", "", text)
    # Item and skill names have 16 and 14 cells. The answer selector
    # uses two one-glyph highlight markers. Player buffers are four wide glyphs.
    if "%s" in text:
        cells = {"elf:16d358":16, "elf:171e14":16, "elf:173404":8, "elf:176610":2}[key]
        text = text.replace("%s", "W"*cells)
    if "%d" in text:
        text = text.replace("%d", "9"*(6 if key in ("elf:176284","elf:176670") else 10))
    return text


def export():
    limits = layout.boxes()
    seen = set()
    path = disc.WORK/"text.tsv"
    path.parent.mkdir(exist_ok=True,parents=True)
    count = 0
    with path.open("w",encoding="utf8") as out:
        for key,r in batches.index().items():
            groups = layout.groups(r)
            if groups.startswith("-"):
                continue
            raw = english.payload(r).decode(r["encoding"])
            require(not re.search("[ぁ-ヿ一-龠]",raw),key)
            formats = batches.PRINTF.findall(r["jp"])
            require(not formats or formats == batches.PRINTF.findall(raw),key)
            en = display(r,raw)
            jp = layout.drawn(r["jp"])
            if key=="elf:176610":
                jp = jp.replace("%s","")
            for i, group in enumerate(groups.split()):
                seen.add(group)
                count += 1
                require(layout.fits(group,en,limits[group]),(key,group,en))
                print(key if not i else f"{key}#{i+1}", group, jp.replace("\n",r"\n"),
                      en.replace("\n",r"\n"), sep="\t", file=out)
    require(seen==limits.keys() and count==10404, "window assignments")
    translation.run("tools/skill.py","boxes.py",path,"docs/boxes.tsv")


def check():
    export()
    translation.pairs()
    translation.refresh()
    story = translation.STORY
    for chapter in (story/"chapters").glob("*.txt"):
        translation.reviewed(story,chapter)
    require(Path("docs/polish.md").read_text(encoding="utf8").count("- [x]")>=312,"missing polish log")
    translation.run("tools/skill.py","qa_gate.py","check",story/"manifest.tsv",
                    story/"verdicts","--polish","docs/polish.md")
    disc.build()


if __name__=="__main__":
    check()
