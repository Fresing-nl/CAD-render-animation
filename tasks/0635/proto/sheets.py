"""Study 0635 prototype: the rendered tiles -> the sheets of the pick page (Pillow).

    ~/venv/bin/python sheets.py      (after shots.py sheet / sizes / edit / dock / area)
"""

from __future__ import annotations

import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TILES = os.path.join(HERE, "..", "img", "tiles")
DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "..", "..", "0635_page", "img")
BAR = (28, 35, 48)


def font(size):
    for name in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def tile(name, w, h):
    return Image.open(os.path.join(TILES, name)).convert("RGB").resize((w, h), Image.LANCZOS)


def label(draw, xy, text, size=14, fill=(255, 255, 255), back=(28, 35, 48)):
    f = font(size)
    x, y = xy
    box = draw.textbbox((x, y), text, font=f)
    draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill=back)
    draw.text((x, y), text, font=f, fill=fill)


def grid(rows, w, h, heads=None, gap=4, head_h=30):
    """rows = [[(file, caption), …], …] -> one picture."""
    cols = max(len(r) for r in rows)
    top = head_h if heads else 0
    im = Image.new("RGB", (cols * w + (cols - 1) * gap, top + len(rows) * h + (len(rows) - 1) * gap), "white")
    dr = ImageDraw.Draw(im)
    if heads:
        dr.rectangle((0, 0, im.width, head_h - 4), fill=BAR)
        for c, t in enumerate(heads):
            dr.text((c * (w + gap) + 8, 5), t, font=font(15), fill=(255, 255, 255))
    for r, row in enumerate(rows):
        for c, (name, cap) in enumerate(row):
            x, y = c * (w + gap), top + r * (h + gap)
            im.paste(tile(name, w, h), (x, y))
            if cap:
                label(dr, (x + 8, y + h - 24), cap, 13)
    return im


def save(im, name, q=82):
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name), quality=q, optimize=True)
    print(name, im.size, round(os.path.getsize(os.path.join(OUT, name)) / 1024), "kB")


def main():
    with open(os.path.join(DATA, "sheet.json")) as f:
        rows = json.load(f)
    by = {(r["kind"], r["seed"], r["detail"], r["view"]): r for r in rows}
    kinds = list(dict.fromkeys(r["kind"] for r in rows))
    for kind in kinds:
        g = []
        for seed in (1, 2, 3):
            r = by[(kind, seed, "full", "out")]
            s = by[(kind, seed, "simple", "out")]
            what = f"seed {seed} · {r['length']:g} × {r['width']:g} m · eaves {r['eaves']:g} m"
            extra = []
            if r["cranes"]:
                extra.append("crane " + " + ".join(f"{t:g} t" for t in r["crane_t"]))
            if r["mezzanines"]:
                extra.append("mezzanine")
            if r["rooms"] > 1:
                extra.append("annex")
            g.append([(s["file"], what), (r["file"], f"{r['triangles']:,} triangles".replace(",", " ")),
                      (by[(kind, seed, "full", "open")]["file"], " · ".join(extra) or f"{r['things']} things inside")])
        save(grid(g, 420, 262, heads=["Simplified", "Detailed", "Detailed, roof lifted off"]), f"kind_{kind}.jpg")
    # one overview: every kind once (seed 2, detailed)
    g = [[(by[(k, 2, "full", "out")]["file"], k) for k in kinds[:4]],
         [(by[(k, 2, "full", "out")]["file"], k) for k in kinds[4:]] + [(by[(kinds[3], 1, "full", "open")]["file"],
                                                                         "inside (roof lifted off)")]]
    save(grid(g, 320, 200), "overview.jpg")
    if os.path.exists(os.path.join(DATA, "sizes.json")):
        with open(os.path.join(DATA, "sizes.json")) as f:
            sz = json.load(f)
        g = []
        for kind in dict.fromkeys(r["kind"] for r in sz):
            g.append([(r["file"], f"{kind} {r['size']} · {r['length']:g} × {r['width']:g} m · eaves {r['eaves']:g} m")
                      for r in sz if r["kind"] == kind and r["view"] == "out"])
        save(grid(g, 420, 262, heads=["Size S", "Size M", "Size L"]), "sizes.jpg")
    if os.path.exists(os.path.join(TILES, "edit_after_out.jpg")):
        g = [[("edit_before_out.jpg", "as generated: 54 m, 10 frames"), ("edit_after_out.jpg", "front wall pushed out 6 m + a door added")],
             [("edit_before_open.jpg", "20 columns, 42 lamps, runway 53.6 m"), ("edit_after_open.jpg", "22 columns, 45 lamps, runway 59.6 m")]]
        save(grid(g, 640, 400, heads=["Generated", "Changed by hand afterwards"]), "edit.jpg")
    if os.path.exists(os.path.join(DATA, "dock.json")):
        with open(os.path.join(DATA, "dock.json")) as f:
            dk = json.load(f)
        first = [r for r in dk if (r["size"], r["seed"]) == (dk[0]["size"], dk[0]["seed"])]
        f0 = {(r["detail"], r["view"]): r for r in first}
        r = f0[("full", "over")]
        save(tile(r["file"], 1280, 720), "dock_main.jpg", 85)
        g = [[(f0[("full", "floor")]["file"], "from the dock floor, 1.7 m eye height"),
              (f0[("simple", "over")]["file"], f"simplified · {f0[('simple', 'over')]['triangles']:,} triangles".replace(",", " "))]]
        save(grid(g, 640, 360), "dock_views.jpg")
        others = [r for r in dk if r not in first]
        g = [[(r["file"], f"size {r['size']} · seed {r['seed']} · {r['length']:g} × {r['width']:g} × {r['depth']:g} m · "
                          f"{r['walls']} walls · {r['gate']} gate") for r in others]]
        save(grid(g, 426, 240), "dock_seeds.jpg")
    if os.path.exists(os.path.join(DATA, "area.json")):
        with open(os.path.join(DATA, "area.json")) as f:
            ar = json.load(f)
        g = []
        for kind in dict.fromkeys(r["kind"] for r in ar):
            rr = [r for r in ar if r["kind"] == kind]
            rr.sort(key=lambda r: (r["view"] != "over", r["seed"]))
            g.append([(r["file"], f"{kind} · seed {r['seed']}" + (" · eye height" if r["view"] == "eye" else ""))
                      for r in rr])
        for row in g:
            row.sort(key=lambda t: "eye" in t[1])
        save(grid(g, 480, 270), "areas.jpg")


if __name__ == "__main__":
    main()
