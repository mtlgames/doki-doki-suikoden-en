"""Tiny headings on the timetable, fruit crate and magazines."""
from PIL import Image
from tools.gfx import label
from tools.gfx_signs import WIDTHS, clean, small


def cover_tag(im, word, pos, slope, paper, ink, vertical=False):
    # Step by whole letters. Rotating the 5px type loses individual strokes.
    advance = 0
    for letter in word.upper():
        width = WIDTHS.get(letter, 3)
        tile = Image.new("RGBA", (width+2, 7), paper)
        small(tile, letter, 1+width//2, 1, ink)
        dx, dy = advance, round(advance*slope)
        if vertical:
            tile = tile.transpose(Image.Transpose.ROTATE_270)
            dx, dy = dy, dx
        im.alpha_composite(tile, (pos[0]+dx, pos[1]+dy))
        advance += width+1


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
            # Follow the slanted masthead strip on the blue issue and the
            # vertical orange badge and bottom ribbon on the green issue.
            cover_tag(im, text[1], (102, 151), .3, "#132339", "#ffcb62")
            clean(im, [(202, 180), (213, 182), (216, 199), (205, 198)])
            cover_tag(im, text[2], (204, 181), .15, "#b02316", "#ffdd55", vertical=True)
            clean(im, [(181, 229), (225, 235), (226, 242), (181, 236)])
            cover_tag(im, text[3], (184, 229), .14, "#22234a", "#ffcaeb")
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
