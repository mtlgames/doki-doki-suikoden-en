"""Measure PSP option text against its assigned cells and the centered panel border."""
from sheets import read
from sweep import ROOT, EN, entries, require
import inkbox


def choices():
    count = 0
    blocks = entries(EN)["choice000"]
    for key,(_,args,_,_) in blocks:
        path = ROOT/"sweep/en/choice000"/(key.replace(":","_")+".png")
        rows = read(path)[3]
        # Each option starts at the same x. A whole 16px cell is reserved
        # for an odd final half-cell and the panel has a 48px inset.
        cells = (max(map(len,args[1:4]))+1)//2
        x,y = 240-8*cells,84 if args[3] else 92
        for edge in (x-48,479-x+48):
            require(max(rows[103][edge*3:edge*3+3])<115,(key,"panel",edge))
        for i,label in enumerate(args[1:4]):
            if not label:
                continue
            rect = x-8, y+i*16, len(label)*8+16, 16
            color = (255,105,97) if i==0 else (54,54,54)
            m = inkbox.margins(rows,3,rect,ink=color,diff=65)
            # One half-cell of guard space each side. Narrow letters and
            # punctuation have up to five pixels of side bearing.
            require(m and min(m[:2])>=7 and max(m[:2])<=13 and abs(m[0]-m[1])<=5,
                    (key,i,m))
            count += 1
    require((len(blocks),count)==(56,167),"missing choice")
    print(count,"options on",len(blocks),"centered panels")


def menus():
    # Native rectangles inside the tab, card, popup and pause-menu borders.
    # The two mode tabs have different widths, as in the original.
    boxes = [
        ("confirm",160,116,160,16,0), ("ready",150,116,180,16,0),
        ("quit",88,108,304,16,0), ("quit",88,124,304,16,0),
        ("members",35,211,122,14,0), ("mode",52,42,130,16,0),
        ("mode",52,82,118,16,255), ("shop",41,35,62,20,0),
        ("shop",127,35,64,20,0),
        ("use",166,116,148,16,0),
        ("target",126,68,90,15,0), ("target",255,68,104,15,0),
        ("target",122,84,236,15,0),
        *(("pause",169,y,126,15,255) for y in (65,81,97,113)),
    ]
    for name,x,y,w,h,ink in boxes:
        rows = read(ROOT/"cold"/(name+".png"))[3]
        m = inkbox.margins(rows,3,(x,y,w,h),ink=(ink,)*3,diff=28 if ink else 77)
        tol = 5 if (name,y)==("quit",108) else 2  # line ends in a period
        require(m and min(m[:2])>0 and abs(m[0]-m[1])<=tol,(name,y,m))
    banner = read(ROOT/"cold/initiative.png")[3]
    m = inkbox.margins(banner,3,(105,119,270,20),ink=(255,)*3,diff=50)
    require(m and min(m[:2])>=2 and abs(m[0]-m[1])<=7,("initiative",m))
    message = read(ROOT/"cold/unit.png")[3]
    m = inkbox.margins(message,3,(151,119,178,19),ink=(255,)*3,diff=48)
    require(m and abs(m[0]-m[1])<=8,("unit notice",m))
    for name in ("confirm","ready","quit","use"):
        rows = read(ROOT/"cold"/(name+".png"))[3]
        rect = 196,156 if name=="quit" else 148,88,16
        left,right = [inkbox.margins(rows,3,rect,ink=c,diff=65)
                      for c in ((40,40,40),(255,105,97))]
        require(left and right and abs(left[0]-right[1])<=2 and left[1]+right[0]>88,name)
    print(len(boxes)+2,"labels and 4 two-color answer rows")


def credit():
    # Sole name following the third double column of ending:30.
    rows = read(ROOT/"roll/en/f05320.png")[3]
    m = inkbox.margins(rows,3,(100,193,280,24),ink=(255,)*3,diff=60)
    require(m and min(m[:2])>=70 and abs(m[0]-m[1])<=2,("solo credit",m))
    print("Solo credit margins",*m[:2])


if __name__=="__main__":
    choices()
    menus()
    credit()
