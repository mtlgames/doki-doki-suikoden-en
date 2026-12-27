"""Legacy strategy examples and index badges."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

from tools.gfx import label


# Three pixels across, five rows per glyph. Each row is a bit mask.
GLYPHS = {
    "A": "25755", "B": "65656", "C": "34443", "D": "65556",
    "E": "74647", "F": "74644", "H": "55755", "I": "72227",
    "L": "44447", "M": "9ff99", "N": "9db99", "O": "25552",
    "P": "65644", "R": "65655", "S": "34216", "T": "72222",
    "V": "55552", "W": "99ff9", "Y": "55222", " ": "00000",
    "1": "26227", "2": "61247", "3": "61216", "4": "55711",
    "5": "74616", "6": "34652",
}


def tiny(out, word, center, top, color, edge=None):
    dots = []
    widths = [4 if c in "MNW" else 2 if c == " " else 3 for c in word.upper()]
    x = center - (sum(widths) + len(word) - 1)//2
    for char, width in zip(word.upper(), widths, strict=True):
        for j, row in enumerate(GLYPHS[char]):
            dots.extend((x+i, top+j) for i in range(width) if int(row, 16) & (1 << (width-i-1)))
        x += width+1
    pen = ImageDraw.Draw(out)
    if edge:
        for i, j in dots:
            pen.rectangle((i-1, j-1, i+1, j+1), edge)
    pen.point(dots, color)


def restore(src, boxes):
    mask = np.zeros((src.height, src.width), np.uint8)
    for x, y, w, h in boxes:
        mask[y:y+h, x:x+w] = 255
    clean = cv2.inpaint(np.array(src.convert("RGB")), mask, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(clean).convert("RGBA")


def draw(num, src, text):
    out = src.copy()
    if num == "1327":
        for k, word in enumerate(text):
            x, y = 7 + 74*(k//3), 22 + 20*(k%3)
            for j in range(y, y+10):
                out.paste(src.getpixel((x, j)), (x, j, x+48, j+1))
            tiny(out, word, x+23, y+2, "#160d0a")
    elif num == "1328":
        # The foreground lettering is the only white and blue ink on the flags.
        rgb = np.array(src.convert("RGB"))
        mask = np.zeros((src.height, src.width), np.uint8)
        mask[36:60, 11:126] = rgb[36:60, 11:126, 2] > 150
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
        out = Image.fromarray(cv2.inpaint(rgb, mask, 3, cv2.INPAINT_TELEA)).convert("RGBA")
        label(out, text[0], (9, 33, 119, 29), 21, stroke=2, edge="#291798")
    elif num == "1329":
        out = restore(src, [(24, 81, 32, 8)])
        tiny(out, text[0], 39, 82, "#fff7d8")
    elif num == "1330":
        out = restore(src, [(79, 37, 25, 9), (60, 75, 23, 8), (95, 75, 24, 8)])
        for word, (x, y) in zip(text, [(91, 39), (71, 76), (107, 76)], strict=True):
            tiny(out, word, x, y, "#b7e03b", "#342609")
    elif num == "1331":
        # The red player name is a sample kana sequence. The other names
        # cannot be resolved on this reduced, flare-obscured screenshot.
        out = restore(src, [(1, 8, 33, 6)])
        tiny(out, text[0], 13, 9, "#ffe7c1")
    elif num == "1332":
        pixels = np.array(src)
        pixels[(pixels[:, :, 1] > 30) | (pixels[:, :, 0] == 37)] = (210, 9, 9, 255)
        out = Image.fromarray(pixels)
        ImageDraw.Draw(out).ellipse((2, 2, 20, 20), (210, 9, 9, 255))
        label(out, text[0], (1, 6, 21, 11), 9, stroke=1, edge="#250b0a")
    else:
        out.paste(src.getpixel((2, 2)), (1, 2, 16, 18))
        label(out, text[0], (1, 2, 15, 16), 17, stroke=0, fill="#f6eeee")
    return out
