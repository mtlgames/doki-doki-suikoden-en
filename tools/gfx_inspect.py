"""Tiny headings on the timetable, fruit crate and magazines."""
from PIL import Image
from tools.gfx import label
from tools.gfx_signs import clean, small


def draw(num, src, text):
    im = src.copy()
    if num == "0274":
        initials = {"M": [17, 27, 21, 17, 17], "T": [7, 2, 2, 2, 2],
                    "W": [17, 17, 21, 27, 17], "F": [7, 4, 6, 4, 4],
                    "S": [3, 4, 2, 1, 6]}
        for col, letter in enumerate(text):
            x = 17+7*col
            im.paste(src.getpixel((x, 8)), (x, 8, x+6, 13))
            width = 5 if letter in "MW" else 3
            for j, row in enumerate(initials[letter]):
                for k in range(width):
                    if row & (1 << k):
                        im.putpixel((x+2+width//2-k, 8+j), (74, 65, 71, 255))
    elif num == "0326":
        im.paste(src.getpixel((25, 8)), (10, 14, 28, 20))
        small(im, text[0], 19, 14, "#422e20")
    elif num in ("1204", "1205"):
        if num == "1204":
            clean(im, [(97, 136), (151, 153), (147, 162), (91, 145)])
            center, angle, size = (121, 149), -17, (55, 11)
            edge, fill = "#eeeef2", "#152997"
            # The orange monthly tag sits beside the unreadable pink logo.
            clean(im, [(202, 180), (213, 182), (215, 199), (205, 197)])
            tag = Image.new("RGBA", (30, 7), "#b02316")
            small(tag, text[1].upper(), 15, 1, "#ffdd55")
            im.alpha_composite(tag.rotate(-86, expand=True), (205, 180))
        else:
            clean(im, [(280, 105), (304, 99), (315, 108), (277, 119)])
            center, angle, size = (296, 108), 12, (38, 10)
            edge, fill = "#a08172", "#16143a"
        ink = Image.new("RGBA", size)
        label(ink, text[0], (0, 0, *size), 12, fill, 1, edge)
        ink = ink.rotate(angle, resample=2, expand=True)
        im.alpha_composite(ink, (center[0]-ink.width//2, center[1]-ink.height//2))
    else:
        raise ValueError(num)
    return im
