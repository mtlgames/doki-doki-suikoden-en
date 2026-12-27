"""English menu badges, stat cards and item panels."""
from tools.gfx import label


def draw(num, src, text):
    out = src.copy()
    if num in ("1028", "1029"):
        cells = [(140, 2, 41, 14), (192, 2, 41, 14), (244, 2, 41, 14),
                 (210, 78, 61, 16)]
        if num == "1028":
            cells = cells[1:2]  # Leave IP in the next cell.
        for word, (x, y, w, h) in zip(text, cells, strict=True):
            for j in range(y, y+h):
                sample = (x-1, j) if y == 78 else (x-1, max(j, 3))
                out.paste(src.getpixel(sample), (x, j, x+w, j+1))
            label(out, word, (x, y, w, h), 12 if word != "Durability" else 10,
                  fill="#321807", stroke=0)
    elif num == "1064":
        for word, y in zip(text, (27, 107), strict=True):
            # Continue the paper and dotted stripe under the characters.
            for x in (175, 195):
                out.paste(src.crop((155, y, 175, y+14)), (x, y))
                out.paste(src.crop((155, y, 175, y+2)), (x, y+14))
            label(out, word, (155, y, 60, 16), 13, fill="#ffefd8", stroke=1, edge="#321807")
    elif num == "1091":
        for y in range(7, 26):
            out.paste(src.crop((96, 6, 200, 7)), (96, y))
        label(out, text[0], (96, 7, 104, 19), 15, fill="#ffdd8a", stroke=1, edge="#361907")
    else:
        # The colored badges, including stitching, peak at 80% opacity.
        mask = src.getchannel("A").point(lambda a: 255 if a > 204 else 0)
        color = max((n, c) for n, c in src.getcolors() if c[3] == 204)[1]
        out.paste(color, (0, 0, *src.size), mask)
        width = src.getbbox()[2]
        label(out, text[0], (7, 6, width-14, 18), 17 if num != "1027" else 13,
              fill="#ffefd8", stroke=1, edge="#381900")
    return out
