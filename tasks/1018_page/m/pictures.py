"""1018m comparison cameras and 200-house timing. Run from the checkout with bpy.

    PYTHONPATH=. python tasks/1018_page/m/pictures.py /tmp/shades 12,13 before,after
    PYTHONPATH=. python tasks/1018_page/m/pictures.py /tmp/shades all grey

Use an empty output folder for a new run. Existing PNGs are kept. For this branch
alone, put 1018b (365d2ca72) core/building_looks.py and blender/building_looks.py
under the output folder in core/ and blender/. The two garden comparisons also
use core/garden_things/ from 1015c (6a6d0c7df). They are only picture inputs.
"""

import math
from pathlib import Path
import sys
import time

import bpy
import mathutils

from fresing_render import blender, core
from fresing_render.blender import buildings as BL
from fresing_render.core import building as B, building_gen as G, building_pieces as P
from fresing_render.core.building_pieces import looks as LK, terrace as T
from tools import building_picture as BP


# Style, house number, target from shop centre, direction to eye, focal length.
SHOTS = [
    ("nl", 2, (0, -2.8, 1.34), (.17, -1, .14), 19),
    ("nl", 1, (0, -.7, 2.95), (-.61, -.54, -1.14), 23),
    ("nl", 13, (0, -.44, 2.86), (.55, -1, -.17), 22),
    ("gb", 5, (0, -.7, 2.8), (.37, -1, -.31), 17),
    ("gb", 12, (0, 0, 1.55), (.24, -1, .035), 28),
    ("gb", 2, (0, -2.8, 1.25), (-.16, -1, .105), 18),
    ("pole", 1, (0, 0, 2.2), (.4, -1, -.75), 22),
    ("pole", 2, (0, 0, 2.44), (-.42, -.75, .65), 24),
    ("nl", 1, (-1.99, -.14, 3.04), (-.67, -1, -.42), 24),
    ("it", 6, (-.69, .36, .91), (-.22, -1, .33), 33),
    ("wall", 0, (.41, -.36, 1.50), (.45, -1, .2), 31),
    ("wash", 0, (.55, -1.34, 1.75), (.34, -1, .26), 31),
    ("nl", 0, (), (), 33),
    ("it", 0, (), (), 31),
]
STYLES = {"nl": "nl_thirties", "gb": "gb_thirties", "it": "it_old_town"}


def add(mesh, at=(0, 0, 0)):
    p = mesh.pack()
    p.looks = [LK.choice(f, word.replace("{rail}", "steel black")) for f, word in p.looks]
    ob = bpy.data.objects.new("Example", BL.mesh("Shape", p))
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at


def pole(n, after):
    mesh = P.Mesh()
    if after:
        T.parasol(mesh, 2.4, 2.6, n)
    else:
        from fresing_render.core.garden_things import base, living
        thing = next(t for t in living.THINGS if t.id == "parasol")
        a = base.draw(thing, base.ask(thing, size=(2.4, 2.4, 2.6), cloth="striped", number=n, exact=True), "close")
        for f, k in zip(a["T"], a["mat"]):
            name = a["names"][k]
            look = ("cloth", "red" if n == 1 else "green") if name.startswith("cloth") else T.METAL
            mesh.face(a["V"][f].tolist(), T.CREAM if name.startswith("cloth#") else look)
    add(mesh)
    b = G.make("shop", 2, STYLES["gb"])
    b.at = [-4, 4]
    BL.add(b, "full", joined=True)


def wall(style, level):
    from fresing_render.core.building_pieces.balconies import railing
    mesh = P.Mesh()
    mesh.box(-4, 4, 0, .32, 0, 5, ("wall", "brick red"))
    add(mesh)
    if style == "wall":
        op = P.Op("aircon", 1, 1, level, {})
        P.find("life", "aircon")(op, 1)
        add(op.shared, (0, 0, 1.22))
    else:
        op = P.Op("washing", 1, 1, level, {})
        op.shared.box(0, 2, -1.2, 0, 0, .16, ("sill", "stone grey"))
        railing(op.shared, "bars", [(.05, -.05), (.05, -1.15), (1.95, -1.15), (1.95, -.05)], .16, 1.18, level)
        add(op.shared, (0, 0, .75))
        op = P.Op("washing", 1, 1, level, {})
        P.find("life", "washing")(op, 2, 1.2, 1)
        add(op.shared, (0, 0, .91))


def single(i, after):
    style, n, look, vector, lens = SHOTS[i]
    level = P.CLOSE if after else P.FULL
    point = mathutils.Vector(look)
    if style in STYLES:
        b = G.make("shop", n, STYLES[style])
        if i in (0, 5):
            b.plot["front"] = 4.6
        if i == 2:
            b.openings["S"].words["shade"] = "hood"
        o = next(q for q in B.openings(b, b.parts[0], 0) if q.letter == "S")
        point.x += .5*(o.u0+o.u1)
        BL.add(b, level, joined=True)
    elif style == "pole":
        pole(n, after)
    else:
        wall(style, level)
    eye = point + mathutils.Vector(vector).normalized() * (3 if i < 6 else 1)
    return eye, point, lens


def street(i, after):
    style = SHOTS[i][0]
    houses, counts = [], {}
    near = [2, 6, 1, 8, 2, 12, 5, 13, 9, 10, 15]
    for side in (1, -1):
        x = -20
        for j in range(100):
            index = (near[j] if j < len(near) else j+23) + (0 if side == 1 else 19)
            b = G.make("shop" if j % 4 != 3 else "row", index, STYLES[style])
            w = max(p[0] for p in b.parts[0].outline)
            b.at = [x+(w if side < 0 else 0), side*8.15]
            b.turn = 180 if side < 0 else 0
            b.level = .04
            b.plot = {"front": 4.45, "fence": "none"}
            x += w
            houses.append(b)
    eye = (-12.2, 3.28, 1.62)

    def lod(b):
        dist = min(math.dist(eye[:2], p) for ring in B.outline(b) for p in ring)
        level = BL.level_at(dist, 8 if after else 0, 17, 72)
        counts[level] = counts.get(level, 0) + 1
        return level

    start = time.perf_counter()
    BL.street(houses, lod)
    print("BUILD", i, after, counts, round(time.perf_counter()-start, 3), flush=True)
    return eye, (-2.2, 7.83, 2.30), SHOTS[i][4]


def render(root, i, mode):
    path = root / f"{i:02}-{mode}.png"
    if path.exists():
        return
    after = mode != "before"
    grey = mode == "grey"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 2 if grey else 6 if i >= 12 or not after else 5 if i == 10 else 4
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2 if grey else 4
    sc.cycles.diffuse_bounces = 1 if grey else 2
    sc.cycles.transparent_max_bounces = 12
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2 if grey else 4
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 976 if i >= 12 else 1200
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    overcast = i in (2, 4, 5, 7, 9, 10, 13)
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.93, .95, 1, 1) if overcast else (.75, .84, 1, 1)
    bg.inputs[1].default_value = 1.15 if overcast else .72
    light = bpy.data.lights.new("Sun", "SUN")
    light.energy = 1 if overcast else 3.55
    light.angle = .95 if overcast else .07
    light.color = (1, .86, .72)
    ob = bpy.data.objects.new("Sun", light)
    sc.collection.objects.link(ob)
    ob.rotation_euler = mathutils.Vector((.68, 1, -.83)).to_track_quat("-Z", "Y").to_euler()
    original = BL.material
    try:
        if grey:
            neutral = BP.plain("Unpainted", (.6, .6, .6), .9)
            BL.material = lambda *a, **kw: neutral
        if i < 12:
            BP.slab("Paving", -120, 120, -80, 80, -.001, BP.plain("Sandstone", (.57, .53, .47), .91, .24, 7))
            eye, look, lens = single(i, after)
        else:
            BP.ground(sc, 7.4, 4.5, False)
            eye, look, lens = street(i, after)
    finally:
        BL.material = original
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = eye
    cam.data.lens = lens
    cam.data.clip_end = 1600
    cam.rotation_euler = (mathutils.Vector(look)-mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    if grey:
        BP.grey(sc)
    sec = BP.render(sc, str(path))
    print("PICTURE", i, mode, round(sec, 3), flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    for package in core, blender:
        package.__path__.append(str(folder / package.__name__.split(".")[-1]))
    for shot in (range(14) if sys.argv[2] == "all" else map(int, sys.argv[2].split(","))):
        for view in sys.argv[3].split(","):
            render(folder, shot, view)
