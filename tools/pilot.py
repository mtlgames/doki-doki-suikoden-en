"""Cold boot the translated opening, leaving the marker and production builds intact."""
from pathlib import Path

from . import batches, english, extract, marker
from .recon import DATA


def build(extra=None):
    files = dict(extra or {})
    image = Path("build/pilot.iso")
    entries = batches.index()
    for path, source, kind in extract.sources():
        if path.stem != "main_start":
            continue
        opening = [e for k, e in entries.items() if k.startswith("main_start:") and e["en"]]
        if not opening:
            raise ValueError("empty pilot")
        files[DATA+path.with_suffix(".dat").as_posix()] = english.scenario(source, opening)
        marker.patch(files, image)
        marker.run("tools/skill.py", "emu.py", image, "--emu", "tools/ppsspp-headless/PPSSPPHeadless.exe",
                   "--out", "work/qa/pilot", "--route", "tools/routes/recon.txt",
                   "--shots", "2490,3000,3250", "--timeout", "1800", "--smoke")
        return
    raise FileNotFoundError("main_start")


if __name__ == "__main__":
    build()
