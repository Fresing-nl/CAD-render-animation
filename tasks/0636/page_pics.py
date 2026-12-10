"""Study 0636: the pick page's pictures from the prototype's results (run after ``scene_real.py``).

    <python with Pillow> page_pics.py <results folder> <tasks/0636_page/img>

Every picture that shows map data or a satellite photo carries its credit inside the picture.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

OSM = "Map data © OpenStreetMap contributors, Overture Maps Foundation (ODbL)"
S2 = "Contains modified Copernicus Sentinel data 2025"
HEIGHT = "Heights: Mapzen terrain tiles (Environment Agency lidar / EU-DEM)"


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def label(im, text, credit=None):
    d = ImageDraw.Draw(im, "RGBA")
    f = font(max(13, im.width // 42))
    d.rectangle((0, 0, d.textlength(text, font=f) + 16, f.size + 12), fill=(255, 255, 255, 215))
    d.text((8, 5), text, fill=(20, 28, 40), font=f)
    if credit:
        g = font(max(10, im.width // 60))
        w = d.textlength(credit, font=g)
        d.rectangle((im.width - w - 12, im.height - g.size - 10, im.width, im.height), fill=(255, 255, 255, 215))
        d.text((im.width - w - 6, im.height - g.size - 6), credit, fill=(20, 28, 40), font=g)
    return im


def row(ims, gap=6):
    h = min(i.height for i in ims)
    ims = [i.resize((round(i.width * h / i.height), h), Image.LANCZOS) for i in ims]
    out = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), h), "white")
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    op = lambda n: Image.open(os.path.join(src, n)).convert("RGB")  # noqa: E731
    for key in ("quay", "estate", "lake"):
        m = label(op(f"map_{key}_1km.png").resize((640, 640), Image.LANCZOS), "The map (1 km × 1 km)")
        t = label(op(f"{key}_top.jpg").resize((640, 640), Image.LANCZOS), "Made by the prototype, from above", OSM)
        s = op(f"s2_{key}.png")
        c = s.width // 2
        s = label(s.crop((c - 50, c - 50, c + 50, c + 50)).resize((640, 640), Image.BICUBIC),
                  "Free satellite photo, 10 m per pixel", S2)
        row([m, t, s]).save(os.path.join(dst, f"{key}_above.jpg"), quality=84)
        label(op(f"{key}_cam.jpg"), "Scene camera – all made from map data, app-made grounds", OSM + " · " + HEIGHT).save(
            os.path.join(dst, f"{key}_cam.jpg"), quality=86)
    for tag, text in (("_photoring", "Far land: the free satellite photo (10 m per pixel)"),
                      ("_photoall", "The satellite photo laid over everything (no app-made ground, no plants)")):
        p = os.path.join(src, f"lake{tag}_cam.jpg")
        if os.path.exists(p):
            label(Image.open(p).convert("RGB"), text, S2 + " · " + OSM).save(os.path.join(dst, f"lake{tag}_cam.jpg"),
                                                                             quality=86)
    p = os.path.join(src, "lake_photoall_top.jpg")
    if os.path.exists(p):
        label(Image.open(p).convert("RGB").resize((640, 640), Image.LANCZOS), "Photo laid on the ground, from above",
              S2).save(os.path.join(dst, "lake_photoall_top.jpg"), quality=84)
    wide = [label(op(f"map_{k}_4km.png").resize((560, 560), Image.LANCZOS), n) for k, n in (
        ("quay", "Port quay – Hamburg"), ("estate", "Industrial estate – Manchester"), ("lake", "Road by a lake – Derwentwater"))]
    row(wide).save(os.path.join(dst, "places_4km.jpg"), quality=84)
    far = [label(op(f"s2_{k}.png").resize((560, 560), Image.LANCZOS), "10 km × 10 km", S2) for k in ("quay", "estate", "lake")]
    row(far).save(os.path.join(dst, "photos_10km.jpg"), quality=82)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
