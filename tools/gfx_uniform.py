"""Ryozan gi embroidery. The white and black variants share seam coordinates."""
import cv2
import numpy as np
from PIL import Image, ImageDraw


# Bounds of the two original characters, then the new baseline's horizontal
# shift across the chest. Keep the dark piping and sleeve edges intact.
POSES = {
    "1505 1506": ((127, 152, 141, 166), (127, 167, 138, 180), -1),
    "1782 1783": ((126, 142, 141, 155), (125, 156, 137, 169), -3),
    "2024 2025": ((138, 140, 153, 153), (137, 155, 149, 167), -2),
    "2264 2265": ((128, 150, 142, 164), (129, 165, 139, 177), -1),
    "2502 2503": ((127, 133, 142, 147), (127, 148, 139, 161), -2),
    "2744 2745": ((125, 116, 140, 129), (124, 130, 136, 143), -4),
    "2993 2995": ((130, 186, 141, 198), (129, 199, 135, 206), -7),
    "3245 3246": ((121, 155, 136, 169), (120, 170, 131, 182), -3),
}

# Five pixels tall. Each number is a column read top to bottom.
LETTERS = {"R": (31, 5, 26), "Y": (3, 28, 3), "O": (31, 17, 31),
           "Z": (25, 21, 19), "A": (30, 5, 30), "N": (31, 2, 4, 31)}


def draw(num, src, text):
    pair, (top, bottom, shift) = next((k, v) for k, v in POSES.items() if num in k.split())
    dark = num == pair.split()[1]
    mask = Image.new("L", src.size)
    pen = ImageDraw.Draw(mask)
    if num in ("2993", "2995"):
        # The arm covers the right half of the school name.
        pen.polygon([(130, 186), (140, 186), (135, 194), (135, 201),
                     (133, 205), (129, 205), (129, 199), (132, 198),
                     (132, 196), (130, 196)], fill=255)
    else:
        for x, y, r, b in (top, bottom):
            pen.rectangle((x, y, r-1, b-1), fill=255)
    bits = np.array(mask)
    rgb = np.array(src.convert("RGB"))
    clean = cv2.inpaint(rgb, bits, 3, cv2.INPAINT_NS)
    im = src.copy()
    im.paste(Image.fromarray(clean), mask=mask)
    x = (top[0]+top[2])//2 - 3
    y = top[1] + (bottom[3]-top[1]-24)//2
    for i, char in enumerate(text[0]):
        for j, col in enumerate(LETTERS[char]):
            row = 4*i+j
            for k in range(5):
                if col & (1 << k):
                    pos = x + round(shift*i/5) + 4-k, y+row
                    light = im.getpixel(pos)[1]
                    ink = min(228, light+120) if dark else max(42, light-187)
                    im.putpixel(pos, (ink, ink, ink+17, 255))
    return im
