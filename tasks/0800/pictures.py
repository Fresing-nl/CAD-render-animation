"""Task 0800: the pictures for the owner's OK – before (a worktree of main) beside after, the same terrain and views.

    cd <checkout> && ~/venv/bin/python <this file> <out folder> <tag> <textures folder> [set …]

``textures`` holds Poly Haven 1k maps (CC0; downloaded by hand, never committed): brown_mud_dry, aerial_beach_01.
Dirt is no ground of the app yet: here it is put in for the pictures only (``DIRT``). Cycles on the processor.
"""

import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import texture_material, workspaces  # noqa: E402
from fresing_render.core import ground_looks as G  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import texture_maps as TM  # noqa: E402

DIRT = dict(swatch=(0.105, 0.066, 0.039), roughness=0.92, tile=3.2, relief=0.045)
#        base ground, painted ground, the painted ground's photo and the base's (None: the app's looks)
SETS = {"1_sand_mud": ("mud", "sand"), "2_sand_dirt": ("dirt", "sand"), "3_gravel_grass": ("grass", "gravel"),
        "4_sand_asphalt": ("asphalt", "sand"), "5_mud_rock": ("rock", "mud"),
        "6_photos": ("dirt", "sand", "brown_mud_dry", "aerial_beach_01")}
VIEWS = {"eye": ((1.5, -10.5, 1.7), (-0.5, 0, 0.6), 30), "near": ((-4.6, -9.0, 1.5), (-4.4, -5.4, 0.0), 30),
         "crane": ((17, -19, 17), (0.5, 0.5, 0), 34),
         "close": ((-3.2, -7.75, 1.0), (-3.6, -6.55, 0.0), 35)}


def add_dirt():
    if isinstance(next(iter(G._LOOKS.values())), tuple):       # (main before 0800: two colours and a noise)
        global DIRT
        DIRT = ((0.150, 0.095, 0.058), (0.270, 0.190, 0.125), 0.92, 0.30, 0.55, "noise")
    T.KINDS["dirt"] = T.Kind("dirt", "Dirt", 0.45, 0.03, 0.6, True, False, (140, 108, 78))
    G._LOOKS["dirt"] = DIRT
    G.IDS = tuple(dict.fromkeys((*G.IDS, "ground:dirt")))
    if hasattr(G, "GROUP"):
        G.GROUP["dirt"], G._RISE["dirt"] = "firm", 1.8 if not hasattr(G, "FAR_AT") else 1.0
    if hasattr(G, "FAR_AT"):                                   # (round 3: its pictures are made for these pictures only)
        DIRT.update(worn=(1.45, 1.42, 1.36), damp=(0.55, 0.52, 0.50))
        folder, was = os.environ.get("FR_DIRT", "/tmp/fr_dirt"), G.picture
        if not os.path.isfile(os.path.join(folder, "dirt.webp")):
            subprocess.run([sys.executable, "tools/make_ground_tiles.py", "--out", folder, "dirt"], check=True)
        if was.__name__ == "picture":
            G.picture = lambda look, what="": (os.path.join(folder, "dirt" + ("_" + what if what else "") + ".webp")
                                               if look == "ground:dirt" else was(look, what))


def photo(sc, slot, folder, size):
    files = [os.path.join(folder, f) for f in sorted(os.listdir(folder))]
    mat = texture_material.build("FRM " + os.path.basename(folder), TM.recognise(files), size)
    mat.use_fake_user = True
    key = "own:lib" + os.path.basename(folder)
    pm = sc.fresing.project_materials.add()
    pm.name, pm.title, pm.blend_mat = key, os.path.basename(folder), mat.name
    MT.set_look(sc, slot, key)


def scene(base, top, base_photo=None, top_photo=None, tex=""):
    """A machine (the test crane) on a 64 m site: the painted ground comes in from the left, with a path across the
    front and two loose patches."""
    bpy.ops.wm.read_homefile(use_empty=True)
    MT.forget()
    sc = bpy.context.scene
    workspaces.use_all(sc)
    bpy.ops.fresing.import_step(filepath=os.path.join("tests", "data", "test_crane_a.step"), quality="draft")
    T.KINDS.pop("dirt", None)                  # (a new terrain starts with today's eight swatches)
    t = MT.make(sc, 64, 64, 0.5, centre=(0, 0))
    add_dirt()
    slot = {k: i for i, k in enumerate(T.KINDS)}
    slot["dirt"] = slot["mud"]
    if "dirt" in (base, top):
        MT.set_kind(sc, slot["dirt"], "dirt")
    t = MT.current(sc)
    a, b = slot[base], slot[top]
    pad = t.stamp(MT.PAD)
    if pad is not None:
        MT.set_pad(sc, slot=a) if "slot" in MT.pad_settings(sc) else None
    t.paint_dab(a, 0, 0, 90, edge_noise=0, hardness=0.99)
    for x, y, r in ((-9, 3, 5.5), (-13, -4, 5), (-6, 9, 4), (8, -1.5, 2.2), (6.5, 7, 3)):
        t.paint_dab(b, x, y, r)
    for i in range(34):
        t.paint_dab(b, -12 + i * 0.8, -5.2 + 0.9 * math.sin(i * 0.33), 1.0)
    if base_photo:
        photo(sc, a, os.path.join(tex, base_photo), 2.0)
        photo(sc, b, os.path.join(tex, top_photo), 3.0)
    MT.update(sc)
    if os.environ.get("FR_PIECES", "1") == "1" and hasattr(G, "FAR_AT"):
        from fresing_render.blender import ground_pieces
        coll = MT.collection(sc)
        ground_pieces.give(sc, t, coll, list(next(iter(MT._tile_map(coll).values())).data.materials))
    MT.take_the_floor(sc)
    for ob in bpy.data.objects:                 # (the studio's own floor and lamps: the sun below lights both alike)
        if ob.type == "LIGHT" or (ob.get("fr_env") and ob.type == "MESH" and not ob.get("fr_ground_pieces")):
            ob.hide_render = True
    return sc


def light(sc):
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.45, 0.6, 0.85, 1), 0.6
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.angle, s.rotation_euler = 4.5, 0.01, [math.radians(float(v)) for v in os.environ.get("FR_SUN", "58,0,-70").split(",")]
    sc.collection.objects.link(s)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def aim(cam, view):
    pos, at, lens = VIEWS[view]
    cam.location = pos
    cam.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def main():
    out, tag, tex, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:] or list(SETS)
    w, spp = (int(v) for v in os.environ.get("FR_SIZE", "960,24").split(","))
    os.makedirs(out, exist_ok=True)
    for n in names:
        base, top, *ph = SETS[n]
        sc = scene(base, top, *(ph or (None, None)), tex=tex)
        cam = light(sc)
        r = sc.render
        r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", spp, False
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, w * 9 // 16, 100
        sc.view_settings.view_transform = "AgX"
        for v in os.environ.get("FR_VIEWS", ",".join(VIEWS)).split(","):
            aim(cam, v)
            r.filepath = os.path.join(out, f"{n}_{v}_{tag}.png")
            took = []
            for _ in range(int(os.environ.get("FR_TIMES", "1"))):
                t0 = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                took.append(round(time.perf_counter() - t0, 1))
            print("TIME", n, v, tag, min(took), took, flush=True)


if __name__ == "__main__":
    main()
