"""Exercise the English name tokens after the matching scene_states cold boot."""
from pathlib import Path

from scene_states import (VM, cache_key, evidence, index, load, records, require, scenarios,
                          snapshot, start, viewer, write)

ROM = Path("build/english.iso")
OUT = Path("work/qa/insert/tour")


def names(run, path):
    load(run, path)
    write(run, 0x89c8460, "Alex\0West\0".encode("utf-16le"))


if __name__ == "__main__":
    base = OUT/"main_start.ppst"
    require((OUT/"main_start.sha256").read_text()==evidence(OUT,"main_start",cache_key(ROM)),
            "regenerate main_start against this build first")
    strings = dict(index(dict(scenarios(ROM)),records))
    for run in start(ROM, OUT/"names"):
        for key, expected in [("date_har_03:174", b"Alex-kun"), ("haruka_01:176", b"West-kun")]:
            viewer.preview(run,strings[key],base,names,snapshot,OUT/expected.decode())
            actual = run.ws.mem(VM+0x1b4,256).split(b"\0")[0]
            require(expected in actual,(key,actual))
            print(key,actual.decode("cp932"))
