"""Study 0756 part B: buildings next to each other, along a sloping street, and moved onto a road / into water /
into trees and away again – pictures and numbers, today against the proposed rules (``core/site_ground.py``).

    PYTHONPATH=. ~/venv/bin/python tasks/0756/scenes.py <out dir> --scene away|neighbours|row [--variant today|proposed]

Needs the study branch (``core/site_ground.py`` is its prototype). Writes PNGs and ``scene_<scene>_<variant>.json``.
"""

import json
import math
import os
import sys
import time

import bpy
import numpy as np

import fresing_render
from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S

out = sys.argv[1]
os.makedirs(out, exist_ok=True)


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


SCENE = arg("--scene", "neighbours")
VARIANT = arg("--variant", "today")
SAMPLES = int(arg("--samples", "12"))
fresing_render.register()
from fresing_render.blender import maker_terrain as MT, maker_workshop as MW, workspaces  # noqa: E402
from fresing_render.core import site_ground as G  # noqa: E402

MT.register()


def site_after(scene, ws, names):
    t = MT.current(scene)
    if t is not None and ws is not None:
        if VARIANT == "proposed":
            G.sync(t, ws, METHODS)
        else:
            S.sync(t, ws)
        MT.update(scene)


MW.AFTER.append(site_after)
METHODS = {}      # building id -> its way, chosen once on the bare ground


def look(sc, at, eye, lens=35, size=(640, 400)):
    from mathutils import Vector
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_end = 2000
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    if bpy.data.objects.get("sun") is None:
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 3.5
        sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
        sc.collection.objects.link(sun)
        world = bpy.data.worlds.new("w")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
        world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
        sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.seed = 1
    sc.render.resolution_x, sc.render.resolution_y = size


def shot(sc, name):
    sc.render.filepath = os.path.join(out, name)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 1)


def fresh():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    return sc


def slope_terrain(sc, size, slope_x=0.0, slope_y=0.0, step=0.5):
    t = MT.make(sc, size, size, step, centre=(0.0, 0.0))
    if t.stamp("pad") is not None:
        t.remove_stamp("pad")
    ny, nx = t.shape
    X = t.origin[0] + np.arange(nx) * t.step
    Y = t.origin[1] + np.arange(ny) * t.step
    t.base[:] = slope_y / 100 * Y[:, None] + slope_x / 100 * X[None, :]
    t.refresh_all()
    return t


N = {"scene": SCENE, "variant": VARIANT, "machine": "web machine, 4 cores, Cycles CPU"}

if SCENE in ("neighbours", "row"):
    sc = fresh()
    if SCENE == "neighbours":       # two houses 3 m apart up a 10 % slope
        t = slope_terrain(sc, 90, slope_y=10)
        ws = W.rectangle(10, 9, 3.0, "pitched", 35, name="Lower")
        S.move_building(ws, S.buildings(ws)[0], -5, -10.5)
        S.add_building(ws, "store", at=(0.0, 8.5))
        eye, at = (-26.0, -24.0, 9.0), (0.0, 0.0, 0.5)
    else:                           # four houses along a street that falls 8 % to the east, 3 m apart
        t = slope_terrain(sc, 110, slope_x=-8)
        ws = W.rectangle(10, 9, 3.0, "pitched", 35, name="House 1")
        S.move_building(ws, S.buildings(ws)[0], -26.5, -4.5)
        for k in range(1, 4):
            S.add_building(ws, "store", at=(-21.5 + 13.0 * k, 4.0))
        eye, at = (12.0, -40.0, 12.0), (0.0, 0.0, 0.0)
    for b in S.buildings(ws):
        if VARIANT == "proposed":
            p = G.choose(t, b, ws=ws)
            METHODS[b.id] = p.method
            S.set_level(ws, b, p.level)
        else:
            S.set_level(ws, b, S.fit_level(t, b).level)
    sc.fresing.maker.detail = "FULL"
    MW.new_from(sc, ws)
    t = MT.current(sc)
    N["buildings"] = [{"name": b.name, "level": round(b.level, 2), "margin_error_m": round(G.margin_error(t, b), 3),
                       "method": METHODS.get(b.id, "pad (0630a)")}
                      for b in S.buildings(ws)]
    look(sc, at, eye)
    N["render_s"] = shot(sc, f"{SCENE}_{VARIANT}.png")

elif SCENE == "away":               # the test site: a store moved onto the street, into the pond, into the trees, back
    from fresing_render.blender import maker_roads, maker_scatter, maker_water
    sc = fresh()
    t = MT.set_up_test(sc)
    maker_roads.set_up_test(sc)
    maker_water.set_up_test(sc)
    maker_scatter.set_up_test(sc)
    cx, cy = MT._middle(t)
    home = (cx + 24.0, cy - 44.0)
    ws = W.rectangle(8.0, 6.0, 3.0, "mono", 8.0, name="Store")
    b = S.buildings(ws)[0]
    S.move_building(ws, b, home[0] - 4.0, home[1] - 3.0)
    b = S.buildings(ws)[0]
    S.set_level(ws, b, S.fit_level(t, b).level)
    sc.fresing.maker.detail = "FULL"
    MW.new_from(sc, ws)
    t = MT.current(sc)

    def state():
        t2 = MT.current(sc)
        return t2.h.copy(), t2.shares.copy(), {k: v.copy() for k, v in t2.channels.items()}

    def move(dx, dy):                        # what the drag tool's release does (no refit: there and back exactly)
        w = MW.copy(sc)
        was = set(W.part_names(w, MW.detail(sc)))
        bb = S.buildings(w)[0]
        S.move_building(w, bb, dx, dy)
        MW.rebuild(sc, w, W.changes(w, level=bb.rooms[0], detail=MW.detail(sc)), was)

    targets = {"street": (cx + 20.0, cy - 24.5), "pond": (cx - 30.0, cy - 30.0), "trees": (cx - 38.0, cy + 40.0)}
    before = state()
    look(sc, (cx - 4.0, cy - 8.0, 0.0), (cx + 10.0, cy - 110.0, 70.0), lens=30, size=(720, 440))
    N["render_s"] = {"before": shot(sc, "away_0_before.png")}
    N["same_after"] = {}
    for name, (x, y) in targets.items():
        dx, dy = x - home[0], y - home[1]
        move(dx, dy)
        N["render_s"][name] = shot(sc, f"away_{name}.png")
        move(-dx, -dy)
        h, sh, ch = state()
        same = bool(np.array_equal(h, before[0]) and np.array_equal(sh, before[1])
                    and all(np.array_equal(ch[k], before[2][k]) for k in before[2]))
        N["same_after"][name] = same
    N["render_s"]["after"] = shot(sc, "away_9_back.png")

with open(os.path.join(out, f"scene_{SCENE}_{VARIANT}.json"), "w") as f:
    json.dump(N, f, indent=1)
print(json.dumps(N))
