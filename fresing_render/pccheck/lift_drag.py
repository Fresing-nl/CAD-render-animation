"""Task 0660: a crane dragged beside a big model – the time of one drag step with the lifting plan's drawing on the
ground on and off, and where it goes. Shared by the Heavy line ``heavy.crane_drag``, ``tests/test_lifting_ground_0660.py``
and ``tools/ui_test_lift_drawing.py``.

The owner's case (12 Dec 2026): an AT-500 with its exclusion zone and outlines, an imported engine of 1,170 parts
(159 unique) beside it; moving the crane lagged. ``make_beside`` writes an invented stand-in for such a model straight
into the project (no STEP file: tubes of 16–48 sides, a few rings each), ``drag`` turns the slew step by step as a
mouse drag does and times each step: the joint and Blender's update, then what one redraw of the 3D view asks for –
the bar at the hook (the live rows) and the drawing on the ground (its data; drawing it needs a graphics card).
"""

from __future__ import annotations

import math
import os
import time

import numpy as np

LIFT_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "lifting")


def make_beside(scene, placed: int = 1170, unique: int = 159, centre=(14.0, 0.0, 0.0), seed: int = 1):
    """An invented model of ``placed`` parts sharing ``unique`` meshes, in a 4 x 3 x 2 m block round ``centre``
    (world, m): its root (a model root, as an import makes one)."""
    import bpy

    from ..blender import build
    rng = np.random.default_rng(seed)
    root = bpy.data.objects.new("Engine (made up)", None)
    root[build.PROP_ROOT] = 1
    root[build.PROP_KIND] = "assembly"
    scene.collection.objects.link(root)
    meshes = []
    for u in range(unique):
        seg = int(rng.integers(16, 48))
        rings = int(rng.integers(2, 12))
        r = float(rng.uniform(0.02, 0.25))
        h = float(rng.uniform(0.02, 0.6))
        a = np.linspace(0.0, 2.0 * math.pi, seg, endpoint=False)
        v = [(r * math.cos(t), r * math.sin(t), z) for z in np.linspace(0.0, h, rings) for t in a]
        f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k)
             for i in range(rings - 1) for k in range(seg)]
        me = bpy.data.meshes.new(f"FR made-up part {u:03d}")
        me.from_pydata(v, [], f)
        me.update()
        meshes.append(me)
    cx, cy, cz = centre
    for i in range(placed):
        ob = bpy.data.objects.new(f"ENGINE PART {i:04d}", meshes[i % unique])
        ob[build.PROP_KIND] = "part"
        ob[build.PROP_NAME] = f"ENGINE PART {i % unique:03d}"
        ob.parent = root
        ob.location = (cx + rng.uniform(-2.0, 2.0), cy + rng.uniform(-1.5, 1.5), cz + rng.uniform(0.0, 2.0))
        scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return root


def place_crane(context, name: str = "AT-500", at=(0.0, 0.0, 0.0), heading: float = 0.0):
    """A library crane placed and set up (its "Set up" pose)."""
    from ..blender import lifting
    c = lifting.place(context, os.path.join(LIFT_DATA, name), at, heading)
    lifting.apply_pose(context.scene, c, "Set up")
    return c


def _step(scene, crane, j, value, timing: dict, redraw=None) -> float:
    import bpy

    from ..blender import joints
    from ..blender import lifting_path as LP
    from ..blender import lifting_zones as LZ
    t0 = time.perf_counter()
    joints.set_value(j, value)
    bpy.context.view_layer.update()
    t1 = time.perf_counter()
    LP.bar_numbers(scene)                            # the bar at the hook: the live rows
    t2 = time.perf_counter()
    LZ.drawing(scene)                                # the drawing on the ground: what it needs worked out
    t3 = time.perf_counter()
    timing["blender"] = timing.get("blender", 0.0) + t1 - t0
    timing["bar"] = timing.get("bar", 0.0) + t2 - t1
    timing["ground"] = timing.get("ground", 0.0) + t3 - t2
    if redraw is not None:                           # the real app: the view drawn (the GPU work of the drawing)
        redraw()
        timing["draw"] = timing.get("draw", 0.0) + time.perf_counter() - t3
    return time.perf_counter() - t0


def drag(scene, crane, ground: bool, steps: int = 40, gap: float = 0.008, joint: str = "Slew", redraw=None) -> dict:
    """Turn ``joint`` 0.5° a step for ``steps`` steps, ``gap`` s apart (a mouse move), with the drawing on the ground
    ``ground`` on or off: {"ms": a step's mean, "worst": the slowest step, "split": ms a step of "blender" (the joint
    and Blender's update), "bar" (the live rows), "ground" (the drawing's data) – with ``redraw`` (a function that
    draws the view: the real app) also "draw" –, "walks": passes over the scene,
    "views" / "outlines": times the drawing's data was worked out}."""
    from ..blender import joints, lifting
    from ..blender import lifting_path as LP
    from ..blender import lifting_plan as LPL
    from ..blender import lifting_zones as LZ
    name = f"{crane.name} · {joint}"

    def current():
        j = joints.find(scene, name)
        if j is None:
            raise RuntimeError(f"{crane.name} has no joint '{joint}'")
        return j

    L = lifting.plan(scene)
    L.show_ground = ground
    LZ.forget()
    LP.forget()
    LPL.forget()
    v0 = float(joints.get_value(current()))
    warm = {}
    _step(scene, crane, current(), v0, warm)                 # one look with the pose standing, as before a drag
    time.sleep(LZ.LIVE_STILL + 0.05)
    _step(scene, crane, current(), v0, warm)
    c0 = dict(LZ.COUNT)
    timing: dict = {}
    times = []
    t0 = time.perf_counter()
    for i in range(1, steps + 1):
        times.append(_step(scene, crane, current(), v0 + math.radians(0.5 * i), timing, redraw))
        time.sleep(gap)
    wall = (time.perf_counter() - t0) / steps - gap
    out = {"ms": round(1000.0 * wall, 2), "worst": round(1000.0 * max(times), 1),
           "split": {k: round(1000.0 * v / steps, 3) for k, v in timing.items()},
           "walks": LZ.COUNT["walk"] - c0["walk"], "views": LZ.COUNT["view"] - c0["view"],
           "outlines": LZ.COUNT["outlines"] - c0["outlines"]}
    joints.set_value(current(), v0)
    return out
