"""Map and story versions of Ryozan Academy signage."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from tools.gfx import label


def clean(im, points, cutoff=None):
    mask = np.zeros((im.height, im.width), np.uint8)
    cv2.fillPoly(mask, [np.array(points)], 255)
    rgb = np.array(im.convert("RGB"))
    if cutoff:
        mask[rgb[:, :, 1] > cutoff] = 0
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    healed = cv2.inpaint(rgb, mask, 3, cv2.INPAINT_NS)
    im.paste(Image.fromarray(healed), mask=Image.fromarray(mask))


# Rows packed left to right as three bits per character.
PIXELS = {
    "A": "25575", "C": "34443", "D": "65556", "E": "74647",
    "F": "74644", "I": "11111", "L": "44447", "M": "57755",
    "H": "55755", "K": "55655", "Y": "55222",
    "N": "9db99", "O": "25552", "P": "65644", "R": "65655",
    "S": "34216", "T": "72222", "V": "55552",
}


def small(im, word, x, y, color, height=5):
    widths = {"I": 1, "N": 4}
    ink = Image.new("L", (sum(widths.get(c, 3)+1 for c in word)-1, 5))
    pos = 0
    for c in word:
        width = widths.get(c, 3)
        for j, row in enumerate(PIXELS[c]):
            for k in range(width):
                if int(row, 16) & (1 << k):
                    ink.putpixel((pos+width-1-k, j), 255)
        pos += width+1
    mask = ink.resize((ink.width, height), Image.Resampling.NEAREST)
    im.paste(color, (x-ink.width//2, y), mask)


def draw(num, src, text):
    im = src.copy()
    if num == "0343":
        im.paste(src.getpixel((3, 3)), (3, 3, 29, 10))
        small(im, text[0], 16, 4, "#ededf4")
    elif num == "0390":
        # Only the second half of the plaque is legible in the event art.
        clean(im, [(0, 19), (28, 19), (28, 27), (0, 27)])
        label(im, text[0], (0, 19, 29, 9), 11, "black", stroke=0)
    elif num in ("0392", "1157"):
        if num == "0392":
            x, y = 15, 12
            clean(im, [(7, 9), (23, 9), (23, 58), (9, 58), (9, 47), (7, 47)])
        else:
            x, y = 293, 36
            clean(im, [(287, 30), (300, 30), (300, 83), (287, 83)])
        for i, word in enumerate(text):
            small(im, word, x, y+1+16*i, "#211e21", 9)
    elif num == "0402":
        clean(im, [(2, 2), (28, 2), (28, 14), (2, 14)])
        small(im, text[0].upper(), 16, 3, "#151515", 10)
    elif num in ("0435", "1152"):
        if num == "0435":
            clean(im, [(3, 44), (60, 44), (60, 60), (3, 60)])
            x, y, width, h, angle = 3, 43, 58, 9, 0
            dark, light = "#211f21", "#dedede"
        else:
            clean(im, [(231, 145), (306, 139), (306, 168), (231, 170)])
            x, y, width, h, angle = 232, 141, 73, 13, 3
            dark, light = "#352e21", "#c4c478"
        ink = Image.new("RGBA", (width, h*2+1))
        for i, line in enumerate(text):
            for d, color in [(1, dark), (0, light)]:
                label(ink, line, (d, h*i+d, width-1, h), h+1, color, stroke=0)
        im.alpha_composite(ink.rotate(angle, resample=2), (x, y))
    elif num == "1147":
        clean(im, [(0, 0), (22, 0), (22, 13), (31, 19), (45, 17),
                   (64, 61), (60, 74), (11, 76), (0, 57)])
        ink = Image.new("RGBA", (70, 55))
        label(ink, text[0], (0, 0, 70, 55), 49, "#852f29", 1, "#fff4c7")
        im.alpha_composite(ink, (0, 15))
    elif num == "1201":
        # Rotate the masthead along the fold in the newspaper.
        ImageDraw.Draw(im).polygon([(195, 125), (207, 116), (257, 174),
                                   (245, 186)], "#989298")
        ink = Image.new("RGBA", (66, 13))
        label(ink, text[0], (0, 0, 66, 13), 11, "#f5f1f3", stroke=0)
        ink = ink.rotate(-51, resample=2, expand=True)
        im.alpha_composite(ink, (226-ink.width//2, 151-ink.height//2))
    elif num == "1202":
        # Reconstruct the out-of-focus paper behind the principal's hair.
        mask = Image.new("L", src.size)
        ImageDraw.Draw(mask).polygon([(388, 43), (427, 53), (474, 70),
                                     (449, 107), (366, 75)], 255)
        rgb = np.array(src.convert("RGB"), dtype=int)
        hair = (rgb[:, :, 2] > rgb[:, :, 0]+19) & (np.indices(mask.size[::-1])[1] < 392)
        paper = Image.new("RGBA", src.size, "#c5c9cc")
        ink = Image.new("RGBA", (127, 34))
        label(ink, text[0], (0, 0, 127, 34), 32, "#483c32", stroke=0)
        paper.alpha_composite(ink.rotate(-23, resample=2, expand=True), (331, 29))
        mask = np.array(mask.filter(ImageFilter.GaussianBlur(1)))
        mask[hair] = 0
        im.paste(paper.filter(ImageFilter.GaussianBlur(1.8)), mask=Image.fromarray(mask))
    else:
        raise ValueError(num)
    return im
