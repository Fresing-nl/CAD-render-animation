"""The picture of the invented names on vehicles (task 0883k): ``fresing_render/data/vehicle_letters.png`` + ``.json`` from ``core/vehicles/lettering.COMPANIES``.

    ~/venv/bin/python tools/make_vehicle_letters.py

Red = the ink, green = the second colour: the shade of old letters, or the sign beside a name. Fonts of the machine (all free to use, SIL Open Font Licence or
Apache 2.0; only the drawn letters go into the picture): Inter Display, Carlito, Caladea.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy                                                    # noqa: E402, F401 - first: it brings mathutils
from fresing_render.core.vehicles import lettering as L       # noqa: E402

I, X = "/usr/share/fonts/opentype/inter/InterDisplay-", "/usr/share/fonts/truetype/crosextra/"
FONTS = {"heavy": I + "Black.otf", "wide": I + "ExtraBold.otf", "italic": I + "SemiBoldItalic.otf", "italicheavy": I + "BlackItalic.otf", "round": X + "Carlito-Bold.ttf",
         "serif": X + "Caladea-BoldItalic.ttf", "old": X + "Caladea-Bold.ttf"}
S = 4                                                   # drawn this much larger


def draw_line(text, font, room, spread=0.0):
    """Text as a grey picture just as large as its ink; ``spread`` = room between letters, in its size."""
    size = 400
    f = ImageFont.truetype(font, size)
    x, im = 60, Image.new("L", (size * len(text) + 200, size * 2), 0)
    d = ImageDraw.Draw(im)
    for i, c in enumerate(text):
        d.text((x, 100), c, font=f, fill=255)
        x += f.getlength(text[i:i + 2]) - f.getlength(text[i + 1:i + 2]) + spread * size
    im = im.crop(im.getbbox())
    k = min(room[0] / im.width, room[1] / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def sign(kind, h):
    im = Image.new("L", (h * 2, h), 0)
    d = ImageDraw.Draw(im)
    if kind == "disc":
        d.ellipse((0, 0, h - 1, h - 1), fill=255)
        d.ellipse((h * .30, h * .30, h * .70, h * .70), fill=0)
        d.rectangle((h * .5, h * .42, h, h * .58), fill=0)
    elif kind == "chevron":
        for k in (0, .5):
            d.polygon([(h * k, 0), (h * (k + .3), 0), (h * (k + .65), h / 2), (h * (k + .3), h), (h * k, h), (h * (k + .35), h / 2)], fill=255)
    elif kind == "bars":
        for i in range(3):
            d.polygon([(h * (.25 + .38 * i), 0), (h * (.50 + .38 * i), 0), (h * (.25 + .38 * i), h), (h * .38 * i, h)], fill=255)
    elif kind == "drop":
        d.ellipse((h * .08, h * .28, h * .80, h), fill=255)
        d.polygon([(h * .44, 0), (h * .78, h * .55), (h * .10, h * .55)], fill=255)
    elif kind == "hexagon":
        for r, c in ((.5, 255), (.24, 0)):
            d.polygon([(h * (.5 + r * np.sin(a)), h * (.5 + r * np.cos(a))) for a in np.radians(np.arange(6) * 60)], fill=c)
    return im.crop(im.getbbox())


def cell(w, h):
    return Image.new("L", (w * S, h * S), 0)


def main():
    out, facts = [], {"name": [], "line": []}
    for name, line, look, mark, _uses in L.COMPANIES:
        red, green = cell(L.WIDE, L.NAME), cell(L.WIDE, L.NAME)
        w, h = red.size
        high = round(h * .74)
        g = sign(mark, high) if mark else None
        own = g.width + round(high * .32) if g else 0
        deep = round(h * .07) if look == "old" else 0
        t = draw_line(name, FONTS[look], (w * .95 - own - deep, high - deep), {"wide": .06, "old": .03}.get(look, 0))
        x, y = (w - own - t.width - deep) // 2, (h - t.height - deep) // 2
        if g:
            k = min(1.0, max(t.height, high * .7) / g.height)
            g = g.resize((round(g.width * k), round(g.height * k)), Image.LANCZOS)
            green.paste(g, (x, (h - g.height) // 2))
        if deep:                                         # the letter's thickness, down and to the right
            for i in range(1, deep + 1):
                green.paste(255, (x + i, y + i), t)
        red.paste(t, (x + own, y))
        facts["name"].append([round((own + t.width + deep) / w, 4), round((max(t.height, g.height if g else 0) + deep) / h, 4)])
        small = cell(L.WIDE, L.LINE)
        q = draw_line(line, I + "SemiBold.otf", (small.width * .96, small.height * .62), .04)
        small.paste(q, ((small.width - q.width) // 2, (small.height - q.height) // 2))
        facts["line"].append([round(q.width / small.width, 4), round(q.height / small.height, 4)])
        out += [(red, green), (small, cell(L.WIDE, L.LINE))]
    row = cell(L.WIDE, L.NAME)
    f = ImageFont.truetype(I + "ExtraBold.otf", 88 * S)
    for i in range(10):
        a = Image.new("L", (L.DIGIT * S, L.NAME * S), 0)
        ImageDraw.Draw(a).text((L.DIGIT * S / 2, L.NAME * S / 2), str(i), font=f, fill=255, anchor="mm")
        b = a.getbbox()
        a2 = Image.new("L", a.size, 0)
        a2.paste(a.crop(b), ((a.width - b[2] + b[0]) // 2, (a.height - b[3] + b[1]) // 2))
        facts["digit"] = round((b[3] - b[1]) / a.height, 4)
        row.paste(a2, (i * L.DIGIT * S, 0))
    out.append((row, cell(L.WIDE, L.NAME)))
    both = []
    for k in (0, 1):
        im = Image.new("L", (L.WIDE, L.HIGH), 0)
        y = 0
        for pair in out:
            a = pair[k].filter(ImageFilter.GaussianBlur(S * .7))
            im.paste(a.resize((a.width // S, a.height // S), Image.BOX), (0, y))
            y += a.height // S
        both.append(im)
    Image.merge("RGB", (*both, Image.new("L", both[0].size, 0))).save(L.PICTURE, optimize=True)
    with open(L.PICTURE[:-3] + "json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(facts, fh, separators=(",", ":"))
    print(L.PICTURE, both[0].size, os.path.getsize(L.PICTURE) // 1024, "KB")


if __name__ == "__main__":
    main()
