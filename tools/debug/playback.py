"""Check the eight decoded cast plates against cold movie playback with the IR CPU."""
import subprocess
import sys

from PIL import Image
import numpy as np

from sweep import ROOT, EN, ISO, require
from probe import EMU
from sheets import pages


def sample(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"),dtype=np.int16)[::5,::5]


def capture():
    for rom,name in [(EN,"movie_ir"),(ISO,"movie_ir_jp")]:
        subprocess.run([sys.executable,"-X","utf8","tools/skill.py","emu.py",rom,"--out",ROOT/name,
                        "--frames","4060","--shots",",".join(map(str,range(1800,4061,20))),
                        "--emu",EMU,"--emu-arg=--cpu=ir","--timeout","600"],check=True)


def matches(lang):
    folder = ROOT/("movie_ir" if lang=="en" else "movie_ir_jp")
    files = [folder/f"f{i:06}.png" for i in range(1800,4061,20)]
    frames = np.stack([sample(p) for p in files])
    selected = []
    for i in range(8):
        decoded = sample(ROOT/"gallery"/lang/f"cast{i}.png")
        error = np.abs(frames-decoded).mean(axis=(1,2,3))
        best = error.argmin()
        require(error[best]<24,(lang,i,error[best]))
        selected.append(files[best])
    require(selected==sorted(set(selected)),"cast order")
    print(lang,[p.stem for p in selected])
    return selected


def sheets():
    return list(pages("movie",list(zip(matches("en"),matches("jp"),strict=True)),3))


if __name__=="__main__":
    if sys.argv[1:]!=["sheets"]:
        capture()
    print(len(sheets()),"movie sheets")
