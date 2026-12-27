"""Additional marker windows branched from the same cold boot as scene_states."""
from pathlib import Path

from scene_states import VM, index, load, menu, records, scenarios, snapshot, start, viewer, write

OUT = Path("work/qa/marker")
BRANCHES = {
    "look": ("turn", "cross 65", 4),
    "look_other": ("look", "down square 55", 4),
    "garment": ("gear", "down down down triangle 90", 0x17),
    "filter_tab": ("gear", "select 80", 0x17),
    "quantity": ("shop", "circle 90", 0x1f),
}


def names(run, path):
    load(run, path)
    write(run, 0x89c8460, "Last\0Alex\0".encode("utf-16le"))


if __name__ == "__main__":
    rom = Path("build/marker.iso")
    strings = dict(index(dict(scenarios(rom)), records))
    for run in start(rom, OUT/"branch"):
        for name, row in BRANCHES.items():
            menu(run, OUT, name, (*row, "-"), {})
            print("OK", name, flush=True)
        viewer.preview(run, strings["date_har_01:23"], OUT/"main_start.ppst",
                       names, snapshot, OUT/"name_test")
        if not run.ws.mem(VM+0x1b4, 256).split(b"\0")[0].endswith(b"Alex / Last"):
            raise ValueError("player-name expansion changed")
