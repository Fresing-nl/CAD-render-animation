"""1018g4 – run with bpy, e.g. ~/venv/bin/python tasks/1018_page/g4/make_page.py.

Use --looks DIR to include the queued 1018b modules under DIR/fresing_render.
"""
import argparse
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[2] / "tools")]

import bpy
import building_picture as P
from fresing_render import blender, core
from fresing_render.blender import buildings as BL
from fresing_render.core import building_gen as G
from fresing_render.core.building_pieces import g4_parts

EXAMPLES = {"silo": ("round_store", 4, 8), "cart_shed": ("field_shed", 4, 18.6), "lighthouse": ("coast_light", 4, 8)}
VIEWS = {
    "silo": {
        "12m": ((5, -12, 1.65), (11, 0, 8.6), 13),
        "3m": ((2.8, -3, 1.65), (4.8, 0, 2), 24),
        "above": ((-15, -29, 34), (12, 4, 11), 36),
        "yard": ((-68, -84, 55), (48, -12, 5), 29)},
    "cart_shed": {
        "12m": ((3, -12, 1.65), (8.2, 0, 2.15), 21),
        "3m": ((4.7, -3, 1.65), (6.6, 0, 1.8), 22),
        "above": ((-6, -17, 15), (9, 3, 2), 34),
        "yard": ((-49, -55, 24), (35, -11, 2), 32)},
    "lighthouse": {
        "12m": ((1, -12, 1.65), (4, 3, 9.6), 19),
        "approach": ((-9, -38, 1.65), (4, 4, 15.8), 38),
        "3m": ((2.8, -3, 1.65), (4.3, 0, 1.6), 27),
        "above": ((-17, -23, 40), (4, 3, 23), 32),
        "yard": ((43, -48, 18), (-14, 4, 9), 34)}
}


def add(b, x=0, y=0, level="full", reverse=False):
    d = g4_parts.draw(b, level)
    ob = bpy.data.objects.new(b.kind, BL.mesh(b.kind, d.whole(), d.number, BL.AGE.get(b.care, "lived")))
    ob.location = (x, y, 0)
    ob.rotation_euler.z = math.pi if reverse else 0
    bpy.context.scene.collection.objects.link(ob)


def ground(kind):
    coast = kind == "lighthouse"
    apron = P.plain("gravel", (.52, .48, .41), .92, .33, 2)
    turf = P.plain("turf", (.33, .39, .21), .96, .55, .55)
    P.slab("land", -900, 900, -900, 19 if coast else 900, -.04, turf)
    if coast:
        P.slab("sea", -1800, 1800, 19, 1800, -.26, P.plain("water", (.12, .29, .39), .22, .45, .26))
        P.slab("quay", -900, 900, 17, 19, -.02, apron)
        P.slab("foot", -2, 10, -2, 10, -.01, apron)
    else:
        P.slab("yard", -16, 42, -20, 14, -.02, apron)
        for x in (2, 4, 11, 13):
            P.slab("track", x, x+.38, -20, 0, -.01, P.plain("rut", (.43, .39, .33), .95, .4, 2))
    road = P.plain("road", (.28, .27, .25), .9, .25, 4)
    P.slab("access", -800, 800, -24, -18 if kind == "silo" else -12, -.005, road)


def neighbours(kind):
    """Two ten-plot groups. The subject occupies plot zero on the north side."""
    light = kind == "lighthouse"
    width = {"silo": 42, "cart_shed": 35, "lighthouse": 30}[kind]
    centre = {"silo": 12.6, "cart_shed": 9.3, "lighthouse": 4}[kind]
    ground_types = {
        "yard": (.46, .45, .418), "open": (.29, .365, .215), "pasture": (.39, .46, .235),
        "stubble": (.57, .495, .285), "dune": (.52, .48, .33), "sand": (.61, .567, .418),
    }
    mats = {k: P.plain(k, colour, .94, .36, .8) for k, colour in ground_types.items()}
    for side in range(2):
        if light:
            sites = ["light", "store", "open", "sand", "dune", "open", "sand", "open", "dune", "keeper"]
        elif kind == "silo":
            sites = ["bins", "depot", "yard", "office", "open", "depot", "yard", "open", "yard", "open"]
        else:
            sites = ["shed", "barn", "pasture", "open", "stubble", "house", "pasture", "open", "stubble", "open"]
        for j, site in enumerate(sites):
            col = (j+1) % 10 - 1
            if light:
                col -= side * 10
            elif side:
                col = 7-col
            x = centre + width*col
            reverse = side and not light
            y0, y1 = ((-80, -24) if reverse else (-18, 38)) if kind == "silo" else (
                (-64, -24) if reverse else (-12, 16 if light else 30))
            surface = site if site in mats else ("yard" if kind == "silo" else "open")
            P.slab(site, x-width/2+.24, x+width/2-.24, y0, y1, -.029, mats[surface])
            if site in mats or (side == 0 and j == 0):
                continue
            n = 101 + side*10+j
            if site == "bins":
                b = G.make("silo", n, "round_store", fixed={"w": 7})
            elif site == "depot":
                b = G.make("industry", n, "plain", fixed={"w": 26, "d": 32, "plan": "rect"})
            elif site == "office":
                b = G.make("office", n, "plain", fixed={"w": 15, "d": 10, "storeys": 1})
            elif site in ("shed", "store"):
                b = G.make("cart_shed", n, "field_shed")
            elif site == "barn":
                b = G.make("barn", n, "plain", fixed={"d": 25})
            elif site == "light":
                b = G.make("lighthouse", 3, "coast_light", fixed={"storeys": 5})
            else:
                b = G.make("detached", n, "nl_thirties", fixed={"storeys": 1})
            w = max(u for p in b.parts for u, v in p.outline)
            add(b, x+w/2 if reverse else x-w/2, -40 if reverse else 0, "light", reverse)


def render(kind, view, args):
    source = {"day": "yard", "dusk": "yard", "grey": "12m"}.get(view, view)
    portrait = kind == "lighthouse" and source in ("12m", "above", "approach")
    w, h = (680, 960) if portrait else (1000, 710)
    sc = P.scene(int(w*args.scale), int(h*args.scale), args.samples)
    style, number, width = EXAMPLES[kind]
    add(G.make(kind, number, style, fixed={"w": width}))
    ground(kind)
    if source in ("yard", "approach"):
        neighbours(kind)
    P.camera(sc, *VIEWS[kind][source])
    before = set(sc.objects)
    P.sky(sc, "dusk" if view == "dusk" else "day")
    for ob in set(sc.objects) - before:
        if ob.type == "MESH":
            ob.hide_render = True
    if view == "dusk":
        sc.fresing.exposure = 1.65 if kind == "lighthouse" else 3.2
    if view == "grey":
        P.grey(sc)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 87
    P.render(sc, str(args.out / f"{kind}-{view}.jpg"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--looks", type=Path)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--views", nargs="+", default=["12m", "3m", "above", "day", "dusk", "grey"])
    parser.add_argument("--kinds", nargs="+", default=list(EXAMPLES))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.looks:
        for module in (blender, core):
            module.__path__.append(str(args.looks / "fresing_render" / module.__name__.split(".")[-1]))
    for view in args.views:
        for kind in args.kinds:
            render(kind, view, args)
    if "lighthouse" in args.kinds and "12m" in args.views and "approach" not in args.views:
        render("lighthouse", "approach", args)
