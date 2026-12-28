"""Let the mode footer finish sliding in and exercise the other popup selection."""
from sweep import ROOT, EN, ISO, start, load, play, psp, require, scenarios
from scene_states import launch
from sheets import pages, read
import inkbox

SCENES = ("mode","confirm","quit","ready","use")
TERMS = ("kimika_01","kimika_bat_after")


def capture(rom,folder):
    out = ROOT/"popup"/folder
    for run in start(rom,out):
        for name in SCENES:
            load(run,ROOT/folder/(name+".ppst"))
            play(run,psp.parse_route("120 -" if name=="mode" else "5 left;55 -"))
            run.shot(name+".png")
        scripts = dict(scenarios(rom))
        for name in TERMS:
            launch(run,ROOT/folder,scripts[name][0])
            for frame in (240,320,400,480,560):
                run.run_to(frame)
                run.shot(f"{name}_{frame}.png")


def sheets():
    pairs = [tuple(ROOT/"popup"/folder/(name+".png") for folder in ("cold","cold_jp"))
             for name in SCENES]
    for name,(path,_) in zip(SCENES[1:],pairs[1:]):
        rows = read(path)[3]
        rect = 196,156 if name=="quit" else 148,88,16
        left,right = [inkbox.margins(rows,3,rect,ink=c,diff=65)
                      for c in ((255,105,97),(40,40,40))]
        require(left and right and abs(left[0]-right[1])<=2 and left[1]+right[0]>88,name)
    terms = [tuple(ROOT/"popup"/folder/f"{name}_{frame}.png" for folder in ("cold","cold_jp"))
             for name in TERMS for frame in (240,320,400,480,560)]
    return [*pages("popup",pairs,3), *pages("term",terms,10,(0,0,175,65))]


if __name__=="__main__":
    capture(EN,"cold")
    capture(ISO,"cold_jp")
    print(len(sheets()),"popup sheets")
