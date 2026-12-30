"""Two gardens put together by hand (task 1015c): ``garden.py <out.jpg> tidy|children [--view main|near|over] [--grey] [--level near] [--size 1600x900]
[--samples 48] [--wear .15]``. The house wall, the fences, the lawn and the bushes are only here for the picture."""
import argparse
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as S  # noqa: E402
from fresing_render.blender import garden_things as GT, maker_scatter as MS  # noqa: E402
from fresing_render.core import garden_things as G, plant_sets, plant_shapes  # noqa: E402
from fresing_render.core.garden_things import buildings as B  # noqa: E402
from fresing_render.core.garden_things.base import Thing  # noqa: E402

W, DEEP = 11.0, 14.0                                                 # the garden: x -W/2 … W/2, y -DEEP … 0 (the house wall)


def _house(d, a):
    holes = [(-1.9, 0, .1, 2.15), (2.2, .95, 3.6, 2.1), (-4.6, 1.2, -3.8, 2.05), (-1.5, 3.7, .0, 4.9), (2.2, 3.7, 3.6, 4.9), (-4.5, 3.7, -3.4, 4.9)]
    d.wall("brick", a.w, 5.6, .22, (0, .11, 0), holes=holes)
    for x0, z0, x1, z1 in holes[1:]:
        B.window(d, x1 - x0, z1 - z0, ((x0 + x1) / 2, .07, z0), bars=False)
        d.box("cloth#e4e0d6", (.22, .02, z1 - z0), (x0 + .14, .30, (z0 + z1) / 2)), d.box("cloth#e4e0d6", (.22, .02, z1 - z0), (x1 - .14, .30, (z0 + z1) / 2))
    for x in (-1.4, -.4):                                            # the garden doors
        B.leaf(d, "painted#e6e5df", .98, 2.12, (x - .49, .07, .01), 0, style="glazed", glass=.8)
    d.box("felt#2b2a28", (a.w, .05, 5.4), (0, 1.6, 2.7))
    d.stand("wood#8a6a48", (a.w, 1.6, .05), (0, .9, -.03))
    d.box("painted#e6e5df", (a.w + .3, .5, .22), (0, -.10, 5.65))
    d.tube("zinc", [(-a.w / 2, -.42, 5.70), (a.w / 2, -.42, 5.70)], .06)


def _fence(d, a):
    n = round(a.w / 1.8)
    for i in range(n + 1):
        d.stand("wood", (.07, .07, a.h + .06), (-a.w / 2 + i * a.w / n, .03, 0))
    d.boards("wood", a.w, a.h, (0, -.012, .04), board=.14, thick=.018, up=True, gap=.012)


def _paving(d, a):
    s = .40
    nx, ny = round(a.w / s), round(a.d / s)
    for i in range(nx):
        for j in range(ny):
            d.box("slab", (s - .006, s - .006, .05), ((i - (nx - 1) / 2) * s, (j - (ny - 1) / 2) * s, .004), r=.003, tone=d.rnd.random())


def scenery():
    G.things().update({t.id: t for t in (Thing("x_house", "House", _house, (W + 3, 1, 6), colours=("brick",)), Thing("x_fence", "Fence", _fence, (W, .1, 1.8), least=(1, .1, 1), most=(30, .1, 2), colours=("silver_wood",)),
                                          Thing("x_paving", "Paving", _paving, (4, 3, .1), least=(.4, .4, .05), most=(20, 20, .1), step=.1, colours=("light_grey",)))})


def lawn(scene, short, where, seed=3):
    """Blades on the lawn: tufts of the app's own grass on many small faces."""
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = where
    n = int((x1 - x0) * (y1 - y0) * 190)
    P = np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n)], 1)
    for k in range(3):
        q = P[k::3]
        t, s = r.uniform(0, 6.283, len(q)), r.uniform(.8, 1.25, len(q)) * .5
        V = np.concatenate([np.stack([q[:, 0] + s * np.cos(t + j * 2.0944), q[:, 1] + s * np.sin(t + j * 2.0944), np.full(len(q), .0)], 1) for j in range(3)])
        i = np.arange(len(q))
        me = bpy.data.meshes.new("tufts")
        me.from_pydata(V.tolist(), [], np.stack([i, i + len(q), i + 2 * len(q)], 1).tolist())
        ob = bpy.data.objects.new("tufts", me)
        scene.collection.objects.link(ob)
        ob.instance_type, ob.use_instance_faces_scale, ob.show_instancer_for_render = "FACES", True, False
        ob.instance_faces_scale = short / .20 / .57
        c = bpy.data.objects.new("tuft", MS.mesh_from("tuft", plant_shapes.grass_clump(k + 1, height=.20, spread=.22)))
        scene.collection.objects.link(c)
        c.parent = ob


def plant(scene, name, at, tall=None, seed=0, turn=0.0):
    b = plant_sets.shape(name, seed, "DETAILED") if name != "bush" else plant_shapes.bush(seed + 1, 1.3)
    ob = bpy.data.objects.new(name, MS.mesh_from(name, b))
    scene.collection.objects.link(ob)
    high = float(np.ptp(b.verts()[:, 2]))
    k = (tall or high) / high
    ob.location, ob.scale, ob.rotation_euler.z = (*at, 0), (k, k, k), turn
    return ob


def base(scene, terrace):
    """House, fences, terrace, lawn."""
    x0, y0, x1, y1 = terrace
    add = lambda t, at, turn=0.0, **k: GT.add(scene, G.ask(t, **k), at, turn)  # noqa: E731
    add("x_house", (0, 0, 0))
    add("x_fence", (-W / 2, -DEEP / 2, 0), 90, size=(DEEP, .1, 1.8), wear=.55), add("x_fence", (W / 2, -DEEP / 2, 0), -90, size=(DEEP, .1, 1.8), wear=.55)
    add("x_paving", ((x0 + x1) / 2, (y0 + y1) / 2, 0), size=(x1 - x0, y1 - y0, .05), wear=.3)
    S.ground("grass", box=(-60, -60, 60, 0), z=-.004)
    lawn(scene, .055, (-W / 2 + .05, -DEEP + 1.5, W / 2 - .05, y0 - .02))
    lawn(scene, .13, (-W / 2 + .04, -DEEP, -W / 2 + .10, 0), 5), lawn(scene, .13, (W / 2 - .10, -DEEP, W / 2 - .04, 0), 6)       # longer at the fences
    if x0 > -W / 2 + .1:
        lawn(scene, .055, (-W / 2 + .05, y0, x0, -.05), 7)
    if x1 < W / 2 - .1:
        lawn(scene, .055, (x1, y0, W / 2 - .05, -.05), 8)
    return add


def tidy(scene, wear):
    add = base(scene, (-3.9, -3.6, 3.7, 0))
    w = wear
    add("table", (.55, -1.95, .029), 4, size=(1.8, .9, .74), style="wood", laid="yes", wear=w, colour="teak")
    for i, (x, y, t) in enumerate(((-.05, -2.72, 178), (.95, -2.80, 190), (.05, -1.12, 8), (1.05, -1.20, -4))):
        add("chair", (x, y, .029), t, style="arm", number=1, colour="teak", wear=w + .04 * i)
    add("awning", (-.9, -1.25, 0), size=(4.0, 2.4), colour="dark_green", wear=w)
    add("parasol", (-3.0, -4.6, 0), 0, state="shut", colour="beige", number=1)
    add("deck_chair", (-3.7, -5.1, 0), 22, style="wood", colour="sage"), add("deck_chair", (-2.4, -5.3, 0), 14, style="wood", colour="sage")
    add("barbecue", (2.75, -.65, .029), 0, kind="gas", colour="anthracite")
    add("water_butt", (4.35, -.36, 0), 0, pipe="yes", style="round", wear=.3)
    add("hose_reel", (3.62, -.12, 0), style="wall")
    add("wheelie_bin", (-3.45, -.62, .029), 0, waste="rest"), add("wheelie_bin", (-2.83, -.60, .029), 3, waste="green"), add("wheelie_bin", (-4.2, -.63, 0), -4, waste="paper")
    for x, y, s, n, z in ((-2.05, -.35, "round", 0, .5), (.42, -.33, "round", 1, .4), (3.3, -3.25, "bowl", 2, .55), (2.75, -3.3, "round", 5, .3), (-3.55, -3.25, "square", 3, .5), (-2.95, -3.35, "square", 4, .35)):
        add("pot", (x, y, .029), 20 * n, size=(z, z, z * .95), style=s, number=n, wear=w)
    add("shed", (-4.15, -7.2, 0), 78, size=(2.4, 1.8), roof="gable", door="open", number=2, wear=.25)
    add("raised_bed", (4.55, -5.4, 0), 90, size=(2.4, 1.2, .4), number=1, wear=.35), add("raised_bed", (4.55, -8.2, 0), 90, size=(2.4, 1.2, .4), number=2, wear=.35)
    add("bench", (-4.9, -10.4, 0), 90, style="slats", colour="teak"), add("bird_house", (-1.7, -8.0, 0), 10)
    add("ornament", (-1.0, -6.6, 0), kind="birdbath", wear=.4), add("ornament", (3.2, -5.9, 0), kind="hare"), add("gnome", (3.75, -4.2, 0), 28, number=0), add("gnome", (3.95, -3.95, 0), -10, number=1, size=(.2, .2, .3))
    for i in range(4):
        add("garden_lamp", (-3.95 + .1, -4.1 - 1.2 * i, 0), style="solar", size=(.2, .2, .4)) if i < 1 else add("garden_lamp", (3.55, -4.6 - 1.3 * i, 0), style="solar", size=(.2, .2, .4))
    add("wheelbarrow", (2.7, -7.6, 0), 200, load="leaves", wear=.4), add("tool", (4.85, -3.9, 0), -90, kind="rake"), add("tool", (4.80, -3.45, 0), -90, kind="spade")
    add("mower", (.35, -6.3, 0), 160, kind="petrol")
    add("moss", (-2.2, -.12, .029), where="joints", number=2, size=(1.4, .4, .02)), add("leaves", (4.75, -2.4, 0), -90, how="corner", number=1, size=(1.6, .8, .2))
    for x, y, k, t in ((-5.0, -2.2, 1, 1.3), (-4.9, -3.6, 2, 1.0), (5.0, -1.6, 3, 1.1)):
        plant(scene, "bush", (x, y), t, k, k)


def children(scene, wear):
    add = base(scene, (-3.9, -2.8, 3.7, 0))
    w = max(wear, .3)
    add("trampoline", (-3.5, -7.6, 0), size=(3.0, 3.0), wear=w)
    add("swing", (2.5, -7.4, 0), -12, wear=w), add("slide", (4.5, -4.3, 0), 6, wear=w)
    add("sandpit", (.55, -5.0, 0), 8, lid="beside", toys="yes", wear=.4), add("paddling_pool", (-1.75, -4.7, 0))
    add("football_goal", (4.6, -10.4, 0), -80, wear=w)
    add("ball", (1.9, -9.9, 0), 30, kind="football"), add("ball", (2.35, -3.6, 0), 0, kind="beach"), add("ball", (-2.0, -4.5, .22), kind="rubber")
    add("scooter", (.6, -1.9, .029), 28, colour="teal"), add("tricycle", (2.0, -2.2, .029), 208, colour="red"), add("pedal_car", (-2.4, -1.75, .029), 24, number=1, colour="blue")
    add("balance_bike", (2.3, -4.55, 0), 200, colour="orange"), add("bucket_spade", (-.6, -4.25, 0), 40, lies="yes", colour="yellow")
    add("chalk_drawing", (-.75, -1.85, .029), 6), add("bike", (4.65, -.36, 0), 0, kind="child", colour="pink"), add("bike", (3.4, -.33, .029), 0, kind="cargo", pose="lean", colour="black")
    add("washing_line", (-4.0, -3.7, 0), 12, number=2, size=(2.4, 2.4))
    add("table", (.95, -.75, .029), 0, size=(.7, .7), style="round", colour="sage", laid="yes"), add("chair", (.25, -.72, .029), 78, style="folding", colour="teak"), add("chair", (1.65, -.78, .029), -82, style="folding", colour="teak")
    add("deck_chair", (-3.2, -.95, .029), 20, colour="green")
    add("pot", (-2.1, -.32, .029), number=3, size=(.4, .4, .36), wear=w), add("rabbit_hutch", (-4.85, -2.5, 0), 90, wear=.4)
    for x, y, k, t in ((-5.0, -.8, 1, 1.1), (5.0, -1.5, 3, 1.2), (5.1, -2.9, 2, .9)):
        plant(scene, "bush", (x, y), t, k, k)


VIEWS = {("tidy", "main"): ((1.7, -11.9, 1.65), (-.35, -2.6, .85), 24), ("children", "main"): ((-.55, -13.7, 1.65), (.1, -3.0, .85), 25),
         ("tidy", "near"): ((2.9, -4.75, 1.45), (.3, -1.55, .72), 32), ("children", "near"): ((-1.9, -5.0, 1.35), (.75, -2.2, .30), 32),
         ("tidy", "side"): ((-1.2, -5.2, 1.5), (-4.2, -7.2, .95), 26), ("tidy", "over"): ((-7.5, -15.0, 6.5), (0, -4.6, .3), 30), ("children", "over"): ((7.0, -15.5, 6.5), (0, -4.6, .3), 30)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out"), p.add_argument("which"), p.add_argument("--view", default="main"), p.add_argument("--grey", action="store_true"), p.add_argument("--level", default="near")
    p.add_argument("--size", default="1600x900"), p.add_argument("--samples", type=int, default=48), p.add_argument("--wear", type=float, default=.15)
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    random.seed(1)
    S.sky(scene, 42, -48)
    scenery()
    {"tidy": tidy, "children": children}[a.which](scene, a.wear)
    for o in GT.things(scene):
        GT.set_level(o, a.level.upper())
    if a.grey:
        S.grey()
    at, to, lens = VIEWS[a.which, a.view]
    S.camera(scene, at, Vector(to), lens)
    S.render(scene, os.path.abspath(a.out), tuple(int(q) for q in a.size.split("x")), a.samples)


if __name__ == "__main__":
    main()
