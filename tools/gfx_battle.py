"""Battle overlay, taunts, initiative cards and HUD."""
from PIL import Image, ImageDraw
from tools.gfx import label, names


def overlay(src, text):
    im = src.copy()
    boxes = [(4, 3, 73), (429, 3, 50), (80, 19, 48), (303, 19, 74),
             (13, 170, 52), (300, 170, 42)]
    for offset in (0, 286):
        boxes.extend([(97+offset, 170, 42), (13+offset, 187, 42),
                      (97+offset, 187, 42)])
    for i, ((x, y, w), word) in enumerate(zip(boxes, text+text[-3:], strict=True)):
        im.paste((0, 0, 0, 0), (x, y, x+w, y+12))
        ink = Image.new("RGBA", (w, 12))
        label(ink, word, (0, 0, w, 12), 12 if i < 4 else 10,
              fill="black" if i in (2, 3) else "white", stroke=0)
        im.paste(ink, (x, y), ink.getchannel("A").point(lambda a: 255 if a >= 105 else 0))
    return im


def card(src, text):
    import cv2
    import numpy as np
    im = src.copy()
    # Restore paper behind the overhanging strokes and their drop shadows.
    rgb = np.array(src.convert("RGB"))
    y, x = np.indices(rgb.shape[:2])
    radius = abs(x-55) + abs(y-54.5)
    ink = ((rgb.max(axis=2) < 140) & (radius < 60) & (y < 90))
    mask = (cv2.dilate(ink.astype("uint8"), np.ones((9, 9), np.uint8)) > 0)
    mask |= radius <= 41
    mask |= (x >= 33) & (x <= 80) & (y >= 100) & (y <= 140)
    clean = cv2.inpaint(rgb, mask.astype("uint8"), 5, cv2.INPAINT_TELEA)
    clean[radius <= 40] = (37, 18, 4)
    im.paste(Image.fromarray(clean), mask=Image.fromarray(mask))
    dark, cream = "#251204", "#ffefdc"
    label(im, text[0], (9, 40, 93, 30), 25, fill=cream, stroke=2,
          edge=dark, shadow="#140902")
    label(im, text[1], (11, 103, 89, 32), 23, fill=dark, stroke=2,
          edge=cream, shadow="#8b6458")
    return im


def draw(num, src, text):
    if num == "0056":
        return overlay(src, text)
    if num in ("0584", "0585"):
        return card(src, text)
    if num in ("0615", "0624"):
        return names(num, src, text)
    if num == "0620":
        im = src.copy()
        pen = ImageDraw.Draw(im)
        pen.rectangle((7, 2, 8, 3), fill=src.getpixel((3, 8)))
        pen.rectangle((2, 4, 13, 12), fill=src.getpixel((3, 8)))
        glyph = {"A": [28, 54, 99, 99, 127, 99, 99]}[text[0]]
        for y, bits in enumerate(glyph):
            for x in range(7):
                if bits & 1 << x:
                    pen.point((4+x, 5+y), "white")
        return im
    im = Image.new("RGBA", src.size)
    for i, line in enumerate(text):
        label(im, line, (1, 2+18*i, 118, 18), 14, stroke=2)
    return im
