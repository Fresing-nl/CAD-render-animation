"""PYTHONPATH=.:tests ~/venv/bin/python tasks/1050/b/map.py OUT (after bench.py)"""
from collections import Counter
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import bpy

import bench
from fresing_render.blender import building_town as town, buildings
from fresing_render.core import building_town as T


def chart(root):
    bpy.ops.wm.open_mainfile(filepath=str(root / "machine.blend"))
    views = town.path(bpy.context.scene)
    homes = list(bench.houses(10000))
    levels = {i: buildings.level_at(d, close=3.) for i, _, d in T.visible(*T.split(homes), views)}
    counts = Counter(levels.values())
    print(len(views), counts, len(homes)-len(levels))
    im = Image.new("RGB", (1100, 715), "#faf9f4")
    pen = ImageDraw.Draw(im)
    dark = "#152e40"

    def label(x, y, line, size=20, colour=dark):
        font = ImageFont.truetype("DejaVuSans.ttf", size)
        pen.text((x, y), line, font=font, fill=colour)

    label(32, 23, "10,000 houses along the crane’s camera path", 33)
    label(33, 75, "The nearest 20 rows, viewed from above", 19)
    colours = {"light": "#c75d2e", "block": "#126b72", "full": "#922955", "close": "#430e35"}
    for i, h in enumerate(homes[:2000]):
        x, y = h.at
        pen.rectangle((485+x*.89, 600-y*.89, 489+x*.89, 609-y*.89), fill=colours.get(levels.get(i), "#cfd5d7"))
    pen.line([(485+x*.89, 609-y*.89) for (x,y,z), _ in views], fill=dark, width=7)
    label(437, 640, "Camera", 18)
    for k, (name, count) in enumerate([*sorted(counts.items()), ("unseen", len(homes)-len(levels))]):
        y = 177+k*98
        pen.rectangle((905, y+5, 920, y+20), fill=colours.get(name, "#cfd5d7"))
        label(932, y, name.capitalize())
        label(932, y+27, f"{count:,}", 30)
    label(905, 616, "Counts for all", 18)
    label(905, 641, "100 rows", 18)
    im.save(root / "path.jpg", quality=90)


if __name__ == "__main__":
    chart(Path(sys.argv[1]).resolve())
