"""Lay the original PNG renders side by side. python sheets.py BEFORE AFTER PLACE ..."""

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = Path(__file__).resolve().parent
LEFT, RIGHT = map(Path, sys.argv[1:3])
names = dict(
    village="Dutch village",
    terrace="Terrace suburb",
    centre="Old centre",
    port="Port with quay",
    industrial="Industrial area",
    farmland="Farmland with ditches",
    river="River bend",
    coast="Coast with dunes",
    junction="Motorway junction",
    station="Station",
    hills="Hills with wood",
    site="Building site",
)
labels = ["Eye " + str(i + 1) for i in range(6)] + ["30 m / 1", "30 m / 2", "150 m / 1", "150 m / 2"]


def sheet(what, title, rows):
    w, h = rows[0][1].size
    bar = 30
    page = Image.new("RGB", (2 * w + 12, (bar + h) * len(rows) + bar + 4), "#172730")
    draw = ImageDraw.Draw(page)
    draw.text((6, 4), title, font_size=18, fill="#ffffff")
    for j, (label, left, right) in enumerate(rows):
        assert left.size == right.size == (w, h)
        y = bar + j * (bar + h)
        draw.text((6, y + 5), label + "   /   Before", font_size=15, fill="#c6d1d6")
        draw.text((8 + w, y + 5), label + "   /   With 1020e", font_size=15, fill="#8de3c0")
        page.paste(left, (4, y + bar))
        page.paste(right, (8 + w, y + bar))
        diff = ImageStat.Stat(ImageChops.difference(left, right))
        print(what, label, "mean RGB difference", round(sum(diff.mean) / 3, 3))
    path = HERE / (what + ".jpg")
    for quality in range(93, 65, -2):
        page.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 300000:
            return
    raise ValueError(f"{path} too large")


def pair(stem, label):
    return label, *(Image.open(folder / f"{stem}.png").convert("RGB") for folder in (LEFT, RIGHT))


for name in sys.argv[3:]:
    if name == "bank":
        for j, title in enumerate(("Along the bank", "At the wall")):
            sheet(f"bank{j}", title, [pair(f"bank{j}", "Dry day")])
    elif name == "close":
        for tag, word in (("dry", "Dry"), ("wet", "After rain")):
            for j, title in enumerate(("Gravel bend", "Paving and turf", "A hollow in the clay", "Sand and mud")):
                sheet(f"{tag}{j}", title, [pair(tag + str(j), word)])
    else:
        for i in (0, 5):
            sheet(f"{name}-{i // 5 + 1}", names[name], [pair(f"{name}{k + 1:02}", labels[k]) for k in range(i, i + 5)])
