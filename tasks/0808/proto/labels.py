import glob
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert("RGB")
d = ImageDraw.Draw(im)
f = ImageFont.truetype(sys.argv[3], 27)
L = [("Blade", (905, 175), (1010, 262)), ("Pitch link", (719, 455), (930, 335)), ("Upper ring: turns", (716, 524), (930, 408)),
     ("Lower ring: tilts", (757, 512), (930, 512)), ("Cylinder", (762, 650), (930, 650)),
     ("Scissor: turns the upper ring", (442, 388), (24, 300)), ("Slot: for the lower ring", (405, 500), (24, 560))]
for t, p, q in L:
    w = d.textlength(t, font=f)
    words = [t] if w < 330 else [t.split(": ")[0] + ":", t.split(": ")[1]]
    W, H = max(d.textlength(x, font=f) for x in words) + 24, 34 * len(words) + 12
    end = (q[0], q[1]) if q[0] > p[0] else (q[0] + W, q[1])
    d.line([p, end], fill=(37, 46, 54), width=3)
    d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill=(71, 155, 41), outline=(255, 255, 255), width=2)
    d.rounded_rectangle([q[0], q[1] - H / 2, q[0] + W, q[1] + H / 2], 6, fill=(255, 255, 255), outline=(37, 46, 54), width=2)
    for i, x in enumerate(words):
        d.text((q[0] + 12, q[1] - H / 2 + 5 + 34 * i), x, font=f, fill=(37, 46, 54))
im.save(sys.argv[2], quality=88)
