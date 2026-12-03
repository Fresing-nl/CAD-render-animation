"""Task 0481: the pick page's pictures and the lead's contact sheet, from the real-app shots.

    ~/venv/bin/python tasks/0481/page481.py <shots 2560 folder> <shots 1920 folder> <page folder>

Writes <page>/img/: every 2560 shot as a whole window (JPEG, 2560 px wide), the side panel (UI) and the left panel
(TOOLS) at 100 % (PNG), the 1920 window of the main shots, and <page>/contact_sheet.jpg (every panel crop, small,
with its name). The page itself (index.html) is written by hand.
"""
import json
import os
import sys

from PIL import Image, ImageDraw


def crops(src, tag):
    info = json.load(open(os.path.join(src, f"info_{tag}.json")))
    for name, s in info["shots"].items():
        p = os.path.join(src, f"{name}_{tag}_window.png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        H = im.height
        out = {"window": im}
        for key in ("ui", "tools"):
            g = s.get(key)
            if g:
                x, y, w, h = g
                out[key] = im.crop((x, H - y - h, x + w, H - y))
        yield name, out


def main(src, src1920, page):
    img = os.path.join(page, "img")
    os.makedirs(img, exist_ok=True)
    sheet = []
    for name, out in crops(src, "2560"):
        out["window"].save(os.path.join(img, f"{name}_2560.jpg"), quality=88)
        for key in ("ui", "tools"):
            if key in out:
                out[key].save(os.path.join(img, f"{name}_{key}.png"), optimize=True)
                sheet.append((f"{name} {key}", out[key]))
    if src1920 and os.path.isdir(src1920):
        for name, out in crops(src1920, "1920"):
            if name in ("new_step4", "today_closed", "new_closed", "left_quiet"):
                out["window"].save(os.path.join(img, f"{name}_1920.jpg"), quality=88)
    # contact sheet: every crop at half size, 8 a row, with its name
    tw, th = 150, 640
    cols = 8
    rows = (len(sheet) + cols - 1) // cols
    cs = Image.new("RGB", (cols * (tw + 8), rows * (th + 22)), (20, 20, 20))
    d = ImageDraw.Draw(cs)
    for i, (label, im) in enumerate(sheet):
        t = im.copy()
        t.thumbnail((tw, th * 2))
        t = t.crop((0, 0, t.width, min(t.height, th)))
        x, y = (i % cols) * (tw + 8), (i // cols) * (th + 22)
        cs.paste(t, (x, y + 18))
        d.text((x + 2, y + 2), label[:26], fill=(220, 220, 220))
    cs.save(os.path.join(page, "contact_sheet.jpg"), quality=85)
    print(len(sheet), "crops")


if __name__ == "__main__":
    main(*sys.argv[1:])
