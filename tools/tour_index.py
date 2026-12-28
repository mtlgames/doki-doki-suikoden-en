"""Logical field IDs for PPSSPP, where the same VM buffer serves many messages."""
from pathlib import Path

from . import batches
from .recon import require


def export(folder=Path("build")):
    records = batches.index()
    keys = sorted(k for k,v in records.items() if v["en"] or "op" in v)
    require(len(keys)==9656,"text coverage inventory")
    ids = {key:f"{n:x}" for n,key in enumerate(keys,1)}
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"strings.tsv").write_text("".join(f"{k}\t{v}\n" for k,v in ids.items()),encoding="utf8")
    with (folder/"text.tsv").open("w",encoding="utf8") as out:
        print("id\tgroup\tjp\ten",file=out)
        for key in keys:
            row = records[key]
            print(key,row["box"],row["jp"],row["en"],sep="\t",file=out)
    return ids
