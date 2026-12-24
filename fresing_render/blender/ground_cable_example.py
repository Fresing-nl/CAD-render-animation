"""The example of the cables from the ground into the ground (task 0870b): the invented machine of test_ground_cables.step
(tools/make_test_ground_cables.py) set up as a user would – its guide on a slide, a drive over a beach with a bend, five cables of
three thicknesses. Shared by the test tour, the PC check, the tests and the guide's pictures."""

from __future__ import annotations

import numpy as np

from . import build, joints, paths, paths_ground

MODEL = "test_ground_cables.step"
ANIMATION = "Five cables into the ground"
GUIDE = "Guide depth"
WAY = [(0.0, 0.0), (6.0, 0.0), (12.0, 0.0), (20.0, 0.8), (27.5, 3.2), (34.5, 7.0)]      # m: straight on, then a wide bend to the left
SPEED = 2.0                                                                 # m/s
DEPTHS = ((0.3, 9.5, 0.9), (11.5, 6.0, 0.6))                               # (from s, for s, metres the guide goes down)
LANES = ((1.04, 0.10, "LAND"), (0.52, 0.12, "LAND"), (0.0, 0.06, "DATA"), (-0.52, 0.12, "LAND"), (-1.04, 0.10, "LAND"))
WHEEL = (3.6, 2.7, 2.0)                                                     # x, z, radius of the grooves (as in the model's maker)
TOP, FOOT = (-1.3, 0.41, 2.45), (-4.2, 0.41, 0.2)                           # where the guide is clicked: its left side plate


def heights(x, y):
    """The test ground: level, then a beach that falls 1 : 14 under the water line (z -0.8), with low humps."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    fall = -np.clip((x - 14.0) / 14.0, 0.0, 2.0)
    return fall + 0.03 * np.sin(0.7 * x + 0.4) * np.cos(0.5 * y) * np.clip((x - 6.0) / 4.0, 0.0, 1.0)


def named(scene, name: str, y: float | None = None):
    """A part by its name in the file; ``y``: the one nearest to it across the machine (as imported)."""
    got = [o for o in scene.objects if o.get(build.PROP_NAME) == name]
    if not got:
        raise RuntimeError(f"The model has no part '{name}'.")
    return got[0] if y is None else min(got, key=lambda o: abs(o.matrix_world.translation.y - y))


def wheel(scene, y: float):
    """The wheel or quadrant of the lane at y (a point in the model's own numbers)."""
    m = build.model_roots(scene)[0].matrix_world.inverted()
    names = ("CABLE WHEEL", "CABLE QUADRANT 120", "CABLE QUADRANT 60")
    return min((o for o in scene.objects if o.get(build.PROP_NAME) in names),
               key=lambda o: abs((m @ o.matrix_world.translation).y - y))


def add_cables(scene) -> list:
    """The five cables, by the clicks a user makes: the first with its guide, the others with one click each."""
    from mathutils import Vector
    root = build.model_roots(scene)[0]

    def at(x, y, z):
        return tuple(root.matrix_world @ Vector((x, y, z)))
    out = []
    for k, (y, thick, kind) in enumerate(LANES):
        pick = [(wheel(scene, y), at(WHEEL[0], y, WHEEL[1] + WHEEL[2]))]
        if not k:
            item, _n = paths_ground.add(scene, pick, named(scene, "CABLE GUIDE"), at(*TOP), at(*FOOT), thick, kind, "Cable 1")
        else:
            item, _n = paths_ground.add_next(scene, paths_ground.lays(scene)[-1], pick, thick, kind, f"Cable {k + 1}")
        out.append(paths.index_of(scene, item))
    lay = paths_ground.lays(scene)[-1]
    lay.behind = 12.0
    scene.fresing.cables_index = out[0]
    return [paths._cable(scene, i) for i in out]


def set_up_test(scene, root, ground: bool = True) -> dict:
    """The machine on its terrain with its drive, the guide's slide, the cables and the animation. Nothing is built."""
    import bpy
    from mathutils import Vector

    from . import drive, maker_terrain
    if ground:
        t = maker_terrain.make(scene, 80.0, 40.0, 0.5, centre=(14.0, 4.0))
        maker_terrain.take_the_floor(scene)
        win = t.whole()
        X, Y = t.grid(win)
        t.base[win] = heights(X, Y)
        t._changed(win)
        for x in range(16, 54, 4):
            for y in range(-14, 23, 6):
                t.paint_dab(2, float(x), float(y), 5.0, amount=1.0)          # sand
        maker_terrain.update(scene)
        bpy.context.view_layer.update()
    m = root.matrix_world
    joints.create(scene, "SLIDE", [named(scene, "GUIDE.ASM")], m @ Vector((-2.6, 0.0, 1.0)), m.to_3x3() @ Vector((0.0, 0.0, -1.0)),
                  name=GUIDE)
    bpy.context.view_layer.update()
    its = add_cables(scene)
    names = [it.name for it in its]
    item = drive.add(scene, root, WAY)
    item.speed = SPEED
    a, _b = drive.add_step(scene, item)
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    for start, long_, to in DEPTHS:
        b = a.blocks.add()
        b.kind, b.joint, b.start_rule, b.start, b.duration = "JOINT", GUIDE, "AT", start, long_
        b.use_from, b.to_dist, b.easing = True, to, "SMOOTH"
    return {"cables": names, "drive": item.name, "animation": a}


def _laid(q, s, pts, foot) -> bool:
    """The mark q (metres) lies behind the guide's foot: beyond the point of the cable nearest to it, on its laid side."""
    k = int(np.argmin(np.linalg.norm(pts - foot[:3], axis=1)))
    tall = int(np.argmax(pts[:, 2]))                        # (over the wheels)
    return q > s[k] if k > tall else q < s[k]


def test_check(scene, frames=None) -> dict:
    """The built animation: how the cables lie. deep: the deepest a cable lies under the ground as it was (m); still: the most
    a mark in the slot, 3 m and more behind the guide's foot, moves between two pictures (m; marks: how many were looked at); drawn: how far the drawn tubes are
    from the numbers (m); turn: how much a turning wheel is off the cable's way over it (degrees)."""
    import bpy
    if frames is None:
        frames = np.unique(np.linspace(scene.frame_start, scene.frame_end, 7).astype(int))
    out = {"deep": 0.0, "still": 0.0, "drawn": 0.0, "went": 0.0, "cables": 0, "marks": 0}
    keep, last = scene.frame_current, {}
    try:
        for f in frames:
            scene.frame_set(int(f))
            dg = bpy.context.evaluated_depsgraph_get()
            for lay, it in [(lay, it) for lay in paths_ground.lays(scene) for it in paths_ground.cables_of(scene, lay)]:
                pts, s = paths_ground.shape_now(scene, it)
                ob = it.part.evaluated_get(dg)
                me = ob.to_mesh()
                co = np.empty(3 * len(me.vertices), np.float32)
                me.vertices.foreach_get("co", co)
                ob.to_mesh_clear()
                m = np.array(it.part.matrix_world)
                ring = (co.reshape(-1, 3)[:len(pts) * paths.SIDES] @ m[:3, :3].T + m[:3, 3]).reshape(len(pts), paths.SIDES, 3)
                out["drawn"] = max(out["drawn"], float(np.abs(ring.mean(axis=1) - pts).max()))
                out["deep"] = max(out["deep"], float((heights(pts[:, 0], pts[:, 1]) - pts[:, 2]).max()) + 0.5 * it.diameter)
                out["went"] = max(out["went"], abs(joints.get_value(joints.find(scene, it.joint))))
                foot = np.array(lay.guide.matrix_world) @ np.array([*lay.mouth, 1.0])
                if it.name in last:                          # marks in the slot, 3 m and more behind the guide's foot
                    s0, p0, foot0 = last[it.name]
                    for q in np.arange(max(s[0], s0[0], s[-1] - 60.0) + 0.5, min(s[-1], s0[-1]), 1.0):
                        a, b = (np.array([np.interp(q, s_, p_[:, k]) for k in range(3)]) for s_, p_ in ((s0, p0), (s, pts)))
                        if min(np.linalg.norm(a - foot0[:3]), np.linalg.norm(b - foot[:3])) > 3.0 and _laid(q, s0, p0, foot0):
                            out["still"] = max(out["still"], float(np.linalg.norm(a - b)))
                            out["marks"] += 1
                last[it.name] = s, pts, foot
        out["cables"] = len(last)
    finally:
        scene.frame_set(keep)
    return out
