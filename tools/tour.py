"""Reproduce and verify the phase 8 PPSSPP tour. See docs/re/qa.md."""
import argparse
from pathlib import Path
import subprocess
import sys

from .review_tour import QA, MANIFEST, VERDICTS, register, review, run
from .recon import ISO

EN = Path("build/english.iso")


def debug(name,*args):
    subprocess.run([sys.executable,"-X","utf8","-u",f"tools/debug/{name}.py",*args],check=True)


def capture():
    for lang,rom,folder in (("en",EN,"cold"),("jp",ISO,"cold_jp")):
        debug("scene_states","regen","--rom",rom,"--out",QA/folder,"--resume")
        debug("sweep",lang)
        for group in ("credits","stress","gallery"):
            debug(group,lang)
    debug("interface")
    debug("compat")
    debug("playback")
    debug("settle")
    debug("unused")
    debug("popups")
    for lang in ("en","jp"):
        debug("display_log",lang)
    debug("sheets","native")
    debug("sheets","choice000",*(f"line{i:03}" for i in range(58)))
    for group in ("credits","stress","gallery"):
        debug(group,"sheets")
    debug("display_log")
    register()


def check():
    subprocess.run([sys.executable,"-X","utf8","tools/smoke.py",EN],check=True)
    debug("proof")
    debug("align")
    run("textcover.py",QA/"cover","build/strings.tsv")
    run("qa_gate.py","check",MANIFEST,VERDICTS,"--polish","docs/polish.md")
    run("qa_gate.py","scope",MANIFEST)


if __name__=="__main__":
    actions = {"capture":capture,"review":review,"check":check}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=actions)
    actions[parser.parse_args().action]()
