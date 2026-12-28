"""The example of a load on two cranes at sea (task 0858f), shared by the test tour, the PC check, the tests and the guide's
picture: a beam of 2.4 t between two of the app's small knuckle-boom cranes – both on its own work vessel, or one on her and one on
a quay beside her – in a rough sea, winches on Active. Every crane, load and number is invented."""

from __future__ import annotations

import math

import numpy as np

SHIP, QUAY = "Beam on one vessel", "Beam between ship and quay"
TONNES, LONG, LEG = 2.4, 9.4, 1.2
POSE = {"Slew": 0.0, "Main_boom": 60.0, "Knuckle": -20.0, "Extension": 0.0, "Hoist": 7000.0}
SPEED, ACCEL, DELAY = 4.0, 3.0, 0.1                 # at the drum: two falls, 2 m/s and 1.5 m/s2 at the hook
A, B = (1.9, 6.6, 0.0), (-6.6, 6.6, 0.0)            # on her deck (m); she lies with her bow at -x
C = (-6.6, 20.0, 0.0)                               # on the quay
EDGE = 12.4                                         # m: where the quay begins (her side is at 9.9)


def quay(scene):
    """A plain quay beside her: a block that stands in the world."""
    import bpy
    me = bpy.data.meshes.new("Quay")
    x0, x1, y0, y1, z0, z1 = -22.0, 14.0, EDGE, EDGE + 16.0, -9.0, 0.0
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    m = bpy.data.materials.new("Quay concrete")
    m.diffuse_color = (0.42, 0.42, 0.40, 1.0)
    m.use_nodes = True
    n = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value, n.inputs["Roughness"].default_value = (0.32, 0.32, 0.30, 1.0), 0.85
    me.materials.append(m)
    ob = bpy.data.objects.new("Quay", me)
    scene.collection.objects.link(ob)
    return ob


def set_up(scene, ashore: bool, mode: str = "ACTIVE", by: str = "Example"):
    """The vessel, the sea, the two cranes, the beam and the proposed lift. ``ashore``: the second crane stands on a quay.
    Returns the lift; ValueError with the plain reason."""
    import bpy

    from ..core import lifting_multi as MM
    from . import deck_example as DE, lifting, lifting_multi as ML, lifting_rig, vessel_motion as VM, winch_sea as WS
    scene.fresing.background = "DECK"
    bpy.context.view_layer.update()
    names = []
    for at, turn in ((A, 90.0), (C, -90.0) if ashore else (B, 90.0)):
        on = quay(scene) if at is C else bpy.data.objects.get(DE.FLOOR)
        c = lifting.place(bpy.context, DE.item("pedestal"), at, math.radians(turn), on=on)
        names.append(c.name)
        DE.set_to(scene, c, **POSE)
        w = c.winch
        w.speed, w.accel, w.delay_known, w.delay = SPEED, ACCEL, True, DELAY
    y = 13.0 if ashore else 0.2
    if not ashore:
        for n in names:
            DE.set_to(scene, lifting.crane_named(scene, n), Slew=180.0 if n == names[0] else -180.0)
    ld = lifting.new_box(scene, (LONG, 0.5, 0.6), TONNES, location=((A[0] + B[0]) / 2.0, y, 0.0), name="Beam")
    ld.clearance = 0.0
    bpy.context.view_layer.update()
    for x in (A[0], B[0]):
        lifting_rig.add_point(scene, ld, ld.box, (x, y, 0.6))
    for p in ld.points:
        p.length = LEG
    it = ML.add(scene, ld, [lifting.crane_named(scene, n) for n in names], QUAY if ashore else SHIP)
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, by
    it.plumb_limit, it.plumb_by, it.apart_m, it.apart_by = 3.0, by, 1.0, by
    for p, n in zip(ld.points, names):
        ML.hold(it, p.name, n)
    lift = ML.core_lift(scene, it, with_motions=False)
    pr = ML.propose(scene, it, MM.tandem_poses(lift, lift_by=1.3, travel=(0.0, 0.8 if ashore else -0.8)))
    if pr.problems:
        raise ValueError("Propose: " + "; ".join(pr.problems[:2]))
    it = ML.find(scene, it.name)
    if ashore:                                             # what stands ashore does not go along with her
        VM.add_marks(scene, [lifting.crane_named(scene, names[1]).root], "STILL")
    scene.fresing.sea_state = "ROUGH"
    VM.settings(scene).enabled = True
    VM.changed(scene)
    bpy.context.view_layer.update()
    if mode != "OFF":
        WS.set_mode(scene, lifting.crane_named(scene, names[0]), mode)
    bpy.context.view_layer.update()
    return ML.find(scene, it.name)


def film(scene, it, name: str, seconds: float = 12.0):
    """The lift's slider from 0 to 100 % in ``seconds``, a second before and two after it."""
    a = scene.fresing.animations.add()
    a.name, a.fps = name, "25"
    play(it, a, seconds)
    return a


def play(it, a, seconds: float = 12.0) -> None:
    """The film's one step, in an animation that is there."""
    a.tail = 2.0
    b = a.blocks.add()
    b.kind, b.lead, b.start, b.duration, b.easing = "LEAD", it.master, 1.0, seconds, "LINEAR"
    b.lead_use_from, b.lead_from, b.lead_to = False, 0.0, 100.0


def ropes(scene, it, first: int, last: int, step: int = 1) -> dict:
    """What Blender shows of the lift at the frames: {"off": {crane: (n,) m its leg is longer (+) or shorter than it is},
    "hook": {crane: (n, 3)}, "load": (n, 3) the beam's middle}."""
    from . import lifting, lifting_multi as ML, winch_sea as WS
    ld = ML._load(scene, it)
    held = {h.crane: next(p for p in ld.points if p.name == h.point) for h in it.holds}
    js = {k: WS.hoist(scene, lifting.crane_named(scene, k)) for k in held}
    from . import lifting_multi_sea as MS
    lift = ML.core_lift(scene, it)
    at = {}                                                 # the hook in its hoist's own coordinates: ship and winch move both alike
    with WS.slack(scene):
        for k, j in js.items():
            c = lifting.crane_named(scene, k)
            _tip, hook, _axis = WS._pose(scene, j)
            M = np.linalg.inv(np.asarray(WS._still_place(j.frame) @ WS._basis(j.motion), float)[:3, :3])
            at[k] = np.r_[M @ MS._off(scene, lift, c, j), 1.0]
    from . import lifting_rig as RG
    out = {"off": {k: [] for k in held}, "hook": {k: [] for k in held}, "load": []}
    for f in range(first, last + 1, step):
        scene.frame_set(f)
        for k, p in held.items():
            h = (np.array(js[k].motion.matrix_world, float) @ at[k])[:3]
            out["hook"][k].append(h)
            out["off"][k].append(float(np.linalg.norm(h - np.asarray(RG.pin_world(ld, p), float))) - p.length)
        out["load"].append(np.array(ld.box.matrix_world.translation, float))
    return {"off": {k: np.array(v) for k, v in out["off"].items()}, "hook": {k: np.array(v) for k, v in out["hook"].items()},
            "load": np.array(out["load"])}


def summary(scene, it) -> str:
    """The example's film as Blender shows it, while the beam hangs: the hooks over the load, the load's ride against the ship's
    and the panel's line. ValueError when it is not as it should be."""
    from . import lifting_multi_sea as MS
    first, last = 100, 240                                  # the beam hangs (the slider at 25 … 72 %)
    r = ropes(scene, it, first, last, 5)
    off = max(float(np.abs(v).max()) for v in r["off"].values())
    if off > 0.005:
        raise ValueError(f"a hook is {off * 1000:.0f} mm off its place over the load")
    who = MS.sides(scene, it)
    words = MS.line(scene, it)[0]
    if len({w.side for w in who}) == 2 and "against each other" not in words:
        raise ValueError(f"the line under the shares does not say how the two sides move: '{words}'")
    z = r["load"][:, 2]
    return f"{it.name}: both hooks within {off * 1000:.1f} mm over the load, the beam ± {float(np.ptp(z)) / 2:.2f} m" + (
        f"; {words}" if words else "")
