"""The small pictures of the Outdoor tab's Region list (task 0818d), cut from the region pictures of 0818 (our own renders
with the public test crane): ``fresing_render/data/region_pictures/<region>.jpg``, and the two sheets of the guide.

    ~/venv/bin/python tools/make_region_pictures.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tasks" / "0818"
OUT = ROOT / "fresing_render" / "data" / "region_pictures"
SHEETS = {"regions_b_eye.jpg": ("taiga", "temperate", "dunes", "mediterranean", "east_asia", "tundra"),
          "regions_c_eye.jpg": ("tropic_coast", "rainforest", "monsoon", "savanna", "desert", "desert_america",
                                "australia", "steppe")}
SIDE = 96


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, regions in SHEETS.items():
        sheet = Image.open(SRC / name).convert("RGB")
        for n, region in enumerate(regions):
            x, y = 6 + 972 * (n % 2), 6 + 588 * (n // 2)
            # the trees of each cell, left of the crane
            sheet.crop((x + 60, y + 60, x + 420, y + 420)).resize((SIDE, SIDE), Image.LANCZOS).save(
                OUT / f"{region}.jpg", quality=88)
    ice = Image.new("RGB", (SIDE, SIDE), (175, 195, 215))
    ImageDraw.Draw(ice).rectangle((0, SIDE * 3 // 5, SIDE, SIDE), fill=(235, 240, 246))
    ice.save(OUT / "ice.jpg", quality=88)
    for name, out in (("regions_b_eye.jpg", "outdoor_regions_cold.jpg"), ("regions_c_eye.jpg", "outdoor_regions_warm.jpg")):
        im = Image.open(SRC / name).convert("RGB")
        w = 1200
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(ROOT / "docs" / "img" / out, quality=72)


if __name__ == "__main__":
    main()
