"""The parts library in the user guide (task 0859j): the table of **every** kind and a picture of each group, both made from the code,
so a new kind is never missing. Run after a kind is added or renamed:

    ~/venv/bin/python tools/parts_guide.py            # the table in docs/guide/070-structure.md
    ~/venv/bin/python tools/parts_guide.py --pictures # also docs/img/parts_<group>.png (Pillow and NumPy, no Blender)

``tests/test_parts_guide.py`` fails when the table is out of date."""
from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
PAGE = os.path.join(ROOT, "docs", "guide", "070-structure.md")
START, END = "<!-- parts-table:start (tools/parts_guide.py) -->", "<!-- parts-table:end -->"

#: (name in the guide, file of the picture, the library's sets in it) – the same groups as the tour's stops
GROUPS = (("Fasteners", "fasteners", ("Fasteners",)),
          ("Steel, stairs, fences", "steel", ("Steel", "Access", "Routes")),
          ("Pipes and valves", "pipes", ("Pipes",)),
          ("Drives and wheels", "drives", ("Drives", "Wheels")),
          ("Controls and handling", "controls", ("Controls", "Handling")),
          ("Ship and quay", "ship", ("Ship and quay",)))


def kinds_of(sets) -> list:
    from fresing_render.core import parts
    return sorted((k for k in parts.kinds().values() if k.set in sets), key=lambda k: k.label.lower())


def goes_on(kind) -> str:
    words = {"face": "a face", "round": "a shaft or hole", "line": "a line"}
    places = [words[p] for p in ("face", "round", "line") if p in kind.places]
    if kind.id == "bolt_set":
        places.append("a hole pattern")
    elif kind.id == "gearbox_line":
        places.append("a motor shaft")
    return ", ".join(places)


def table() -> str:
    out = [START, ""]
    for name, pic, sets in GROUPS:
        out += [f"**{name}**", "", f'<img src="img/parts_{pic}.png" alt="{name}: every part of this group at its usual size">', "",
                "| Part | Type for example | Goes on |", "| --- | --- | --- |"]
        out += [f"| {k.label} | {' · '.join(f'`{t}`' for t in k.tries[:2])} | {goes_on(k)} |" for k in kinds_of(sets)]
        out.append("")
    out.append(END)
    return "\n".join(out)


def with_table(text: str) -> str:
    a, rest = text.split(START, 1)
    return a + table() + rest.split(END, 1)[1]


def draw(kind, side: int):
    """The kind at its usual settings, seen from above one corner, on white: an RGB picture ``side`` wide (drawn at twice the size)."""
    import numpy as np
    from PIL import Image, ImageDraw

    from fresing_render.core import asset_pictures as AP
    from fresing_render.core.parts import shapes

    s = AP.part_settings(kind)
    V, C = [], []
    for ps in kind.parts(s).values():
        for look, pieces in ps.values():
            m = shapes.mesh_of(pieces)
            V.append(m.v[m.t])
            C.append(np.tile(AP.part_look(kind.look(look)), (len(m.t), 1)))
    tri, col = np.concatenate(V), np.concatenate(C)
    fwd = np.array((0.55, 0.75, -0.37))
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, (0, 0, 1.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    lamp = np.array((-0.4, -0.6, 0.7))
    lamp /= np.linalg.norm(lamp)
    light = 0.45 + 0.55 * np.abs(n @ lamp)
    P = np.stack((tri @ right, tri @ up), axis=-1)
    lo, hi = P.reshape(-1, 2).min(0), P.reshape(-1, 2).max(0)
    big = 2 * side
    k = 0.9 * big / max((hi - lo).max(), 1e-9)
    Q = (P - (lo + hi) / 2) * k * (1, -1) + big / 2
    img = Image.new("RGB", (big, big), "white")
    d = ImageDraw.Draw(img)
    for i in np.argsort(-(tri.mean(1) @ fwd)):                     # far ones first
        c = tuple(int(min(255, 255 * v * light[i])) for v in col[i][:3])
        d.polygon([tuple(p) for p in Q[i]], fill=c, outline=c)
    return img.resize((side, side), Image.LANCZOS)


def picture(name: str, sets, path: str, side: int = 180, across: int = 5) -> None:
    from PIL import Image, ImageDraw, ImageFont
    kinds = kinds_of(sets)
    rows = (len(kinds) + across - 1) // across
    foot = 24
    out = Image.new("RGB", (across * side, rows * (side + foot)), "white")
    d = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=14)
    for i, k in enumerate(kinds):
        x, y = (i % across) * side, (i // across) * (side + foot)
        out.paste(draw(k, side), (x, y))
        w = d.textlength(k.label, font=font)
        d.text((x + (side - w) / 2 if w < side else x + 2, y + side + 2), k.label, fill="black", font=font)
    out.convert("P", palette=Image.ADAPTIVE, colors=96).save(path, optimize=True)


def main() -> None:
    with open(PAGE, encoding="utf-8") as f:
        text = f.read()
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(with_table(text))
    if "--pictures" in sys.argv:
        for name, pic, sets in GROUPS:
            picture(name, sets, os.path.join(ROOT, "docs", "img", f"parts_{pic}.png"))


if __name__ == "__main__":
    main()
