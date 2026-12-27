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


# Each digit encodes one row of up to five pixels in base 32.
PIXELS = {
    "A": "25575", "C": "34443", "D": "65556", "E": "74647",
    "F": "74644", "I": "11111", "L": "44447", "M": "57755",
    "H": "55755", "K": "55655", "Y": "55222",
    "N": "9db99", "O": "25552", "P": "65644", "R": "65655",
    "S": "34216", "T": "72222", "V": "55552",
    "W": "hhlla", " ": "00000", "'": "11000", "U": "55557",
}
WIDTHS = {"I": 1, "N": 4, "W": 5, " ": 2, "'": 1}


def glyph(ink, pos, width, rows):
    for j, row in enumerate(rows):
        bits = int(row, 32)
        for k in range(width):
            if bits & (1 << k):
                ink.putpixel((pos+width-1-k, j), 255)


def small(im, word, x, y, color, height=5):
    ink = Image.new("L", (sum(WIDTHS.get(c, 3)+1 for c in word)-1, 5))
    pos = 0
    for c in word:
        width = WIDTHS.get(c, 3)
        glyph(ink, pos, width, PIXELS[c])
        pos += width+1
    mask = ink.resize((ink.width, height), Image.Resampling.NEAREST)
    im.paste(color, (x-ink.width//2, y), mask)


def plaque(im, num, caption, name):
    if num == "0390":
        # The map packs the left and right halves above one another.
        clean(im, [(3, 7), (31, 7), (31, 16), (3, 16)])
        clean(im, [(0, 19), (29, 19), (29, 25), (26, 27), (0, 27)])
        for y, word in zip((7, 13), caption.upper().split(), strict=True):
            small(im, word, 16, y, "#211e21")
        # A 32-pixel baseline. The t crossbar sits above its neighbours.
        letters = {"A": "2557555", "m": "00qllll", "a": "0031757",
                   "t": "2722222", "e": "0025743", "r": "0032222",
                   "s": "0034216", "u": "0055557"}
        ink = Image.new("L", (32, 7))
        for x, c in zip((0, 4, 10, 13, 15, 19, 21, 25, 29), name, strict=True):
            glyph(ink, x, {"m": 5, "r": 2}.get(c, 3), letters[c])
        im.paste("#211e21", (0, 19), ink)
    elif num == "1157":
        # Only the bottom of the lettering enters the shot.
        clean(im, [(363, 0), (479, 0), (479, 10), (363, 10)])
        label(im, caption, (364, -11, 109, 22), 24, "#635f5e", stroke=0)
        label(im, name, (477, -11, 92, 22), 24, "#635f5e", stroke=0)
    else:
        # Trace the two visible pieces around the hair and keep the seal.
        rgb = np.array(im.convert("RGB"), dtype=int)
        hair = rgb[:77, 350:392, 2] > rgb[:77, 350:392, 0]+19
        # Include dark strands inside the blue silhouette.
        hair = np.logical_or.accumulate(hair[:, ::-1], axis=1)[:, ::-1]
        for word, paper, origin, outline in [
            (caption, "#e2e2d6", (208, -27),
             [(211, 0), (316, 0), (309, 8), (304, 18), (299, 31),
              (298, 45), (211, 9)]),
            (name, "#c5c9cc", (331, 28),
             [(388, 43), (427, 53), (474, 70), (449, 107), (366, 75)]),
        ]:
            mask = Image.new("L", im.size)
            ImageDraw.Draw(mask).polygon(outline, 255)
            patch = Image.new("RGBA", im.size, paper)
            ink = Image.new("RGBA", (127, 34))
            label(ink, word, (0, 0, 127, 34), 32, "#483c32", stroke=0)
            patch.alpha_composite(ink.rotate(-23, resample=2, expand=True), origin)
            alpha = np.array(mask.filter(ImageFilter.GaussianBlur(1.4)))
            alpha[:77, 350:392][hair] = 0
            im.paste(patch.filter(ImageFilter.GaussianBlur(1.8)), mask=Image.fromarray(alpha))


def draw(num, src, text):
    im = src.copy()
    if num == "0343":
        im.paste(src.getpixel((3, 3)), (3, 3, 29, 10))
        small(im, text[0], 16, 4, "#ededf4")
    elif num in ("0390", "1202"):
        plaque(im, num, *text)
    elif num in ("0392", "1157"):
        if num == "0392":
            x, y = 15, 12
            clean(im, [(7, 9), (23, 9), (23, 58), (9, 58), (9, 47), (7, 47)])
        else:
            x, y = 293, 36
            clean(im, [(287, 30), (300, 30), (300, 83), (287, 83)])
            plaque(im, num, *text[3:])
        for i, word in enumerate(text[:3]):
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
    else:
        raise ValueError(num)
    return im
