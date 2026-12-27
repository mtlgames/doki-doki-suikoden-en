"""Battle phase effects and their matching soft masks."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageColor
from tools.gfx import FONT


WARM = ("#ffcc11", "#ffbb55", "#ff9999", "#bb0000")
PARTY = ("#ff88ee", "#ffaacc", "#ffcc77", "#ffdd00")
GRADIENTS = {
    "0176": WARM, "0181": WARM, "0186": PARTY, "0188": PARTY, "0190": WARM,
    "0185": ("#88ffcc", "#44ffff", "#33bbff", "#0066ee"),
    "0230": ("#44bbff", "#2277ff", "#1100dd", "#aa00cc"),
    "0235": ("#e86301", "#ffbb00", "#bbdd00", "#338800"),
}


def draw(num, src, text):
    big = src.width == 256
    width, height = (218, 43) if big else (115, 17)
    y = 10 if big else 25
    x = (src.width - width) // 2
    font = ImageFont.truetype(FONT, 200)
    l, t, r, b = font.getbbox(text[0])
    ink = Image.new("L", (r-l, b-t))
    ImageDraw.Draw(ink).text((-l, -t), text[0], 255, font=font)
    # Supersample outlines independently of the text's horizontal compression.
    size = tuple(3*i for i in src.size)
    face = Image.new("L", size)
    face.paste(ink.resize((width*3, height*3), Image.Resampling.LANCZOS), (x*3, y*3))
    inner = face.filter(ImageFilter.MaxFilter(15 if big else 9))
    outer = inner.filter(ImageFilter.MaxFilter(15 if big else 9))
    if num not in GRADIENTS:
        glow = inner.filter(ImageFilter.GaussianBlur(8 if big else 5))
        im = Image.new("RGBA", size, "#667722" if num == "0231" else "white")
        im.putalpha(glow.point(lambda a: min(255, int(a*1.3))))
    else:
        im = Image.new("RGBA", size)
        if not big:
            shadow = Image.new("L", size)
            shadow.paste(outer, (4, 6))
            im.paste("#551100", mask=shadow)
        im.paste("#0a0900" if big else "#aa0000", mask=outer)
        im.paste("white", mask=inner)
        band = Image.new("RGB", (1, 4))
        band.putdata([ImageColor.getrgb(c) for c in GRADIENTS[num]])
        fill = band.resize((width*3, height*3), Image.Resampling.BILINEAR)
        im.paste(fill, (x*3, y*3), face.crop((x*3, y*3, (x+width)*3, (y+height)*3)))
    return im.resize(src.size, Image.Resampling.LANCZOS)
