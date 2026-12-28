"""Finish typing on slow first messages without advancing or changing the clean state."""
from sweep import ROOT, EN, ISO, start, scenarios, VM, load, require
from display_log import finished


def main():
    for rom,folder in [(EN,ROOT/"cold"),(ISO,ROOT/"cold_jp")]:
        names = sorted(set(dict(scenarios(rom)))-{"deta_har_06","ending"})
        targets = [name for name in names if finished(folder/(name+".png"))[1]<100]
        if not targets:
            continue
        dest = folder/"settled"
        for run in start(rom,dest):
            for name in targets:
                load(run,folder/(name+".ppst"))
                pc = run.ws.mem(VM+0xa8,4)
                run.press(set())
                run.run_to(240)
                require(run.ws.mem(VM+0xa8,4)==pc,(name,"advanced to another message"))
                run.shot(name+".png")
                n = finished(dest/(name+".png"))[1]
                require(n>=100,(name,n))
                print(folder,name,n,flush=True)


if __name__=="__main__":
    main()
