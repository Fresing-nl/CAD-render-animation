"""Task 0845a: is everything on the ship where it is without vessel motion? Every joint's value, every part's place, the
drawn cables, tracks and hoses, seen from the ship, at every frame – vessel motion off against 30, 50 and 100 %.

    cd <a checkout>; ~/venv/bin/python <this> <scene> <out folder> [<workboat.step>] [<strength> ...]

Scenes: lay (test_lay, drawn cable, sea end), laytracks (with its 4 tracks), hoist (0830c's workboat: a drawn wire kept tight, load up 1.5 m and
down), wire (a drawn wire between two parts that stand, over a sheave: no joint moves it), spool, paths, tracks, moving, sea, swivel, hoses, chains,
avoid (the test models). Under a minute each."""
import math
import os
import sys

import bpy
import addon_utils  # (comes with bpy)
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.getcwd())
import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import (animation, build, drawn, flex, hover, joints, paths, paths_sea, paths_swivel,  # noqa: E402
                                    spool, tracks)

kind, out = sys.argv[1], sys.argv[2]
rest = sys.argv[3:]
boat = next((a for a in rest if a.endswith(".step")), "")
strengths = [float(a) for a in rest if not a.endswith(".step")] or [30.0, 50.0, 100.0]
sc = bpy.context.scene
f = sc.fresing
f.out_folder = out
FILES = {"lay": "test_lay", "laytracks": "test_lay", "spool": "test_spool", "paths": "test_paths_a", "tracks": "test_tracks", "sea": "test_sea",
         "moving": "test_moving", "swivel": "test_swivel", "hoses": "test_flex_hoses_a", "chains": "test_flex_chains_a",
         "avoid": "test_flex_avoid_a"}
bpy.ops.fresing.import_step(filepath=boat if kind in ("hoist", "wire") else f"fresing_render/data/{FILES[kind]}.step",
                            quality="draft")
f.env_detail, f.background = "SIMPLE", "SEA"


def cast(o, d):
    bpy.context.view_layer.update()
    return hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector(o) * 0.001, Vector(d))


Y = 3700.0
HEAD = ((3500.0, Y, 7150.0), (0.0, 0.0, -1.0))
if kind in ("lay", "laytracks"):
    paths.set_up_lay_line(sc, seconds=10.0, speed=12.0, tracks=kind == "laytracks")
elif kind in ("hoist", "wire"):
    first = ((12500.0, Y, 4000.0), (0.0, 0.0, -1.0)) if kind == "hoist" else ((9500.0, Y, 4000.0), (0.0, 0.0, -1.0))
    g = [cast(*first), cast((6500.0, Y, 2700.0), (0.0, 0.0, 1.0)), cast(*HEAD)]
    end = drawn.spot(*cast((3250.0, Y, 5000.0), (0.0, 0.0, -1.0)))
    it, notes = paths.draw_cable(sc, drawn.spot(*g[0]), [(x[0], np.array(x[2]), False) for x in g[1:]], end, name="Hoist",
                                 look="ROPE", diameter=0.024, wind=kind == "hoist")
    a = f.animations.add()
    a.name, a.tail, a.fps = "Hoist", 0.0, "25"
    if kind == "hoist":
        pump = next(o for o in sc.objects if o.name.startswith("PUMP UNIT"))
        joints.create(sc, "SLIDE", [pump], Vector((3.25, 3.7, 3.4)), Vector((0, 0, 1)), name="Load")
        paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)
        for start, value in ((0.0, 1.5), (5.0, 0.0)):
            b = a.blocks.add()
            b.kind, b.joint, b.start, b.duration = "JOINT", "Load", start, 5.0
            b.to_dist = value
    else:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "MOTOR", paths.find(sc, "Hoist").joint, 0.0, 10.0
        b.speed_mmin = 6.0
else:
    {"spool": spool.set_up_test_model, "paths": lambda s: paths.set_up_test_model(s, winch=True),
     "tracks": tracks.set_up_test_model, "sea": paths_sea.set_up_test_model, "moving": paths.set_up_moving_model,
     "swivel": paths_swivel.set_up_test_model, "hoses": flex.set_up_test_hoses, "chains": flex.set_up_test_chains,
     "avoid": flex.set_up_test_avoid}[kind](sc)
if not len(f.animations):                       # (the hoses' models: every joint with limits to its end and back)
    a = f.animations.add()
    a.name, a.tail, a.fps = "There and back", 0.0, "25"
    for j in [j for j in f.joints if not j.follows]:
        turn = j.kind == "ROTATE"
        hi = (j.rot_max if turn else j.slide_max) if j.use_limits else (0.5 if turn else 0.3)
        for start, value in ((0.0, hi), (5.0, 0.0)):
            b = a.blocks.add()
            b.kind, b.joint, b.start, b.duration = "JOINT", j.name, start, 5.0
            setattr(b, "to_angle" if turn else "to_dist", value)
root = build.model_roots(sc)[0]
moving = [o for o in sc.objects if o.type == "MESH" and o.get(build.PROP_KIND) == "part"]


def drawn_points(ob, dg, keep=60):
    ev = ob.evaluated_get(dg)
    me = ev.data
    n = len(me.vertices) if me is not None else 0
    if not n:
        return np.zeros((0, 3))
    co = np.empty(3 * n, np.float32)
    me.vertices.foreach_get("co", co)
    w = np.array(ev.matrix_world)
    pts = co.reshape(-1, 3)[::max(1, n // keep)].astype(float)
    return pts @ w[:3, :3].T + w[:3, 3]


went = [0.0]


def read():
    vals, places, made = {}, {}, {}
    ship = []
    n0, n1 = sc.frame_start, sc.frame_end
    nodes = [o for o in moving if any(m.type == "NODES" for m in o.modifiers)]
    own = {c.part.name for c in f.cables if c.part is not None}
    links = [o for o in nodes if o.name not in own][::7] + [o for o in nodes if o.name in own]
    for k in range(n0, n1 + 1):
        sc.frame_set(k)
        dg = bpy.context.evaluated_depsgraph_get()
        inv = np.linalg.inv(np.array(root.matrix_world))
        ship.append(np.array(root.matrix_world)[:3, 3])
        for j in f.joints:
            vals.setdefault((j.name, j.kind), []).append(joints.get_value(j))
        for o in moving:
            places.setdefault(o.name, []).append(inv @ np.array(o.matrix_world))
        for o in links if k % 5 == 0 else ():
            it = next((c for c in f.cables if c.part == o), None)       # a cable: its middle line, up to where it hangs
            if it is not None:                                          # into the sea (the tube's own points turn round it)
                p = paths.shape_now(sc, it)
                if it.b_kind == "SEA":
                    p = p[:len(p) // 4]
            else:
                p = drawn_points(o, dg)
            made.setdefault(o.name, []).append(p @ inv[:3, :3].T + inv[:3, 3])
    went[0] = float(np.ptp(np.array(ship), axis=0).max())
    return {k: np.array(v) for k, v in vals.items()}, {k: np.array(v) for k, v in places.items()}, made


def built(strength):
    animation.clear_keys(sc)
    f.vessel.enabled = strength > 0.0
    f.vessel.strength = strength or 100.0
    info = animation.bake(sc, f.animations[0])
    return read(), info["warnings"]


(v0, p0, m0), w0 = built(0.0)
print("RESULT", kind, "frames", sc.frame_end - sc.frame_start + 1, "joints", len(v0), "warnings", w0)
print("RESULT", kind, "off: ranges", {n[0]: round(math.degrees(np.ptp(a)) if n[1] == "ROTATE" else 1000 * np.ptp(a), 1)
                                      for n, a in v0.items()}, "keyed by the wheels' check:",
      [j.name for j in f.joints if j.motion is not None and "fr_roller_still" in j.motion])
heads = {o.name: build.model_root_of(o) for o in moving}
for st in strengths:
    (v, p, m), _w = built(st)
    turn = {n: math.degrees(np.abs(v[n] - v0[n]).max()) for n in v0 if n[1] == "ROTATE"}
    slide = {n: 1000.0 * np.abs(v[n] - v0[n]).max() for n in v0 if n[1] != "ROTATE"}
    print(f"RESULT {kind} {st:3.0f} %: worst turn {max(turn.values(), default=0):.3f} deg, worst slide "
          f"{max(slide.values(), default=0):.3f} mm, of", len(turn), "+", len(slide), f"joints; the ship moved {went[0]:.2f} m")
    for n, d in sorted(turn.items(), key=lambda x: -x[1])[:12]:
        if d > 0.02:
            steps = np.flatnonzero(np.abs(np.diff(v[n] - v0[n])) > math.radians(0.02))
            print(f"RESULT    {n[0]}: steps differ at {len(steps)} of {len(v[n]) - 1} frames {(steps[:12] + 2).tolist()}")
            print(f"RESULT    {n[0]}: off {d:.2f} deg; end {math.degrees(v[n][-1]):.1f} for {math.degrees(v0[n][-1]):.1f}, "
                  f"range {math.degrees(np.ptp(v[n])):.1f} for {math.degrees(np.ptp(v0[n])):.1f}")
    for n, d in sorted(slide.items(), key=lambda x: -x[1])[:5]:
        if d > 0.1:
            print(f"RESULT    {n[0]}: off {d:.2f} mm")
    far = {n: 1000.0 * np.abs(p[n][:, :3, 3] - p0[n][:, :3, 3]).max() for n in p0 if not drawn.is_drawn(bpy.data.objects[n])}
    n = max(far, key=far.get)
    print(f"RESULT    parts, seen from the ship: worst place {far[n]:.3f} mm ({n})")
    off = {}
    for n in m0:
        d = [np.abs(a - b).max() if a.shape == b.shape and len(a) else (0.0 if a.shape == b.shape else np.nan)
             for a, b in zip(m[n], m0[n])]
        off[n] = 1000.0 * max(d, default=0.0) if not any(np.isnan(d)) else float("nan")
    for n, d in sorted(off.items(), key=lambda x: -(x[1] if x[1] == x[1] else 1e9))[:4]:
        print(f"RESULT    drawn {n}: worst {d:.2f} mm" + (" (other point count)" if d != d else ""))
