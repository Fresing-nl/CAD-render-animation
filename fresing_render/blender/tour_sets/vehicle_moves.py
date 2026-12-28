"""Test tour set "vehicle_moves": ready moves and ready sequences of trucks and trailers (task 0884j) – its build and its stops.

The app's own vehicles on an invented yard: a tipper tips and creeps ahead, an invented digger drives up the ramps of a low loader and goes along with it,
a refrigerated trailer is backed to a hall, lets its tail lift down and is left there. ``tips``, ``loads``, ``delivers`` and the checks are shared
with the PC check, the tests and the owner's clip."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set
from .trailers import _animation, _vehicle, boxes, yard
from .vehicle_ride import side_camera

TIP, LOAD, DELIVER = "Tip and drive on", "A digger drives on", "Back in, unload, drive away"
TIP_AT, LOAD_AT, HALL = (0.0, 0.0), (0.0, 60.0), (-52.0, -60.0)        # HALL: its wall, the way out is +x


def digger(scene, at, heading: float = 0.0):
    """A small tracked digger of plain shapes (invented): one mesh, its front is +x."""
    import bpy

    from .. import build
    verts, faces, mats = [], [], []

    def prism(outline, y0, y1, m):
        """An outline (x, z) between two y."""
        n, k = len(outline), len(verts)
        verts.extend([(x, y, z) for y in (y0, y1) for x, z in outline])
        faces.append(tuple(range(k, k + n)))
        faces.append(tuple(range(k + 2 * n - 1, k + n - 1, -1)))
        faces.extend((k + i, k + n + i, k + n + (i + 1) % n, k + (i + 1) % n) for i in range(n))
        mats.extend([m] * (n + 2))

    def slab(x0, x1, y0, y1, z0, z1, m):
        prism([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, m)

    track = [(math.cos(a) * .34 + s * 1.25, .36 + math.sin(a) * .34) for s, r in ((1, (-90, 90)), (-1, (90, 270))) for a in (math.radians(r[0] + (r[1] - r[0]) * i / 8) for i in range(9))]
    hub = [(.24 * math.cos(math.tau * i / 14), .36 + .24 * math.sin(math.tau * i / 14)) for i in range(14)]
    for y in (.75, -1.20):
        prism(track, y, y + .45, 1)
        for x in (1.25, -1.25, .45, -.45):
            out = y + .45 if y > 0 else y
            prism([(x + a * (1 if abs(x) > 1 else .7), .36 + (b - .36) * (1 if abs(x) > 1 else .7)) for a, b in hub], out - .02, out + .02, 0)
        slab(-1.3, 1.3, y + .02, y + .43, .67, .71, 1)
    slab(-.8, .8, -.75, .75, .35, .70, 1)
    slab(-.45, .45, -.45, .45, .70, .86, 1)
    prism([(-1.55, .86), (1.05, .86), (1.05, 1.18), (-.35, 1.18), (-.35, 1.75), (-1.45, 1.75), (-1.62, 1.50)], -1.05, 1.05, 0)
    prism([(-1.80, .92), (-1.55, .86), (-1.55, 1.60), (-1.80, 1.50)], -1.0, 1.0, 1)
    prism([(-.32, 1.18), (.95, 1.18), (.95, 1.75), (.62, 2.45), (-.32, 2.45)], .12, 1.02, 0)
    prism([(-.20, 1.62), (.90, 1.62), (.90, 1.76), (.60, 2.36), (-.20, 2.36)], .10, 1.04, 2)
    prism([(.40, 2.38), (.965, 1.74), (.965, 1.30), (.98, 1.30), (.98, 1.75), (.65, 2.40)], .20, .94, 2)
    prism([(.55, 1.05), (.85, 1.02), (1.85, 2.20), (3.05, 1.85), (3.05, 2.05), (1.80, 2.55), (1.55, 2.45)], -.55, -.22, 0)
    prism([(2.90, 2.12), (3.18, 2.10), (2.75, .78), (2.58, .82)], -.50, -.27, 0)
    prism([(2.80, .95), (2.62, .55), (2.20, .40), (1.95, .70), (2.10, .72), (2.30, .62), (2.55, .92)], -.80, .03, 1)
    prism([(1.05, 1.35), (1.13, 1.30), (1.75, 2.10), (1.67, 2.16)], -.44, -.33, 3)
    me = bpy.data.meshes.new("Test digger")
    me.from_pydata(verts, [], faces)
    for name, colour, rough, metal in (("Test digger paint", (.80, .33, .02), .35, 0.0), ("Test digger dark", (.025, .025, .028), .7, 0.0), ("Test digger glass", (.05, .07, .09), .08, 0.0),
                                       ("Test digger rod", (.75, .75, .75), .15, 1.0)):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color = (*colour, 1.0)
        for n in m.node_tree.nodes if m.node_tree is not None else ():
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Base Color"].default_value, n.inputs["Roughness"].default_value, n.inputs["Metallic"].default_value = (*colour, 1.0), rough, metal
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mats)
    ob = bpy.data.objects.new("Test digger", me)
    ob[build.PROP_KIND], ob[build.PROP_UID], ob[build.PROP_NAME] = "assembly", "test digger", "Test digger"
    scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler.z = (*at, 0.0), heading
    return ob


def _pair(scene, at, kind, **choices):
    from .. import vehicle_combos as VC
    truck = _vehicle(scene, "truck", at, body="tractor")
    trailer = _vehicle(scene, kind, (at[0] - 14.0, at[1]), **choices)
    c = VC.couple(scene, truck, trailer)
    _update()
    return c.puller, c.trailer


def tips(scene):
    from .. import vehicle_scenes as VS
    a = _animation(scene, TIP)
    _truck, trailer = _pair(scene, TIP_AT, "semi_tipper")
    VS.build(scene, "tip", trailer)
    return a


def loads(scene):
    from .. import vehicle_scenes as VS
    a = _animation(scene, LOAD)
    x, y = LOAD_AT
    _truck, trailer = _pair(scene, LOAD_AT, "semi_low")
    VS.build(scene, "load_low", trailer, other=digger(scene, (x - 34.0, y + 2.0)))
    return a


def delivers(scene):
    from .. import vehicle_scenes as VS
    a = _animation(scene, DELIVER)
    x, y = HALL
    boxes(scene, "Test shop", [(x - 5.0, y, 0.0, 10.0, 26.0, 6.0)], (0.42, 0.45, 0.48))
    boxes(scene, "Test shop door", [(x + 0.03, y, 0.0, 0.06, 4.4, 4.2)], (0.80, 0.80, 0.78))
    _truck, trailer = _pair(scene, (x + 30.0, y + 5.0), "semi_reefer", design="semi_reefer_town")
    VS.build(scene, "deliver", trailer, dock=(x + 0.05, y, 0.0))
    return a


@tour_set("vehicle_moves", "Ready moves of trucks", added="next", order=269)
def build_vehicle_moves(b: Build):
    sc = b.scene
    _look("PRODUCT")
    yard(sc)
    made = {"tip": tips(sc), "load": loads(sc), "deliver": delivers(sc)}
    _update()
    for key, (x, y), eye, at, lens in (("tip", TIP_AT, (-21.0, -20.0, 3.6), (-3.5, 0.0, 3.4), 32.0), ("load", LOAD_AT, (-31.0, -14.0, 5.0), (-13.0, 0.8, 1.2), 27.0),
                                       ("deliver", HALL, (1.6, -14.5, 3.6), (10.0, 0.5, 1.9), 25.0)):
        side_camera(b, f"Moves {key}", (x + eye[0], y + eye[1], eye[2]), (x + at[0], y + at[1], at[2]), lens)
        made[key].start_shot = _shot(b, f"@moves_{key}").name


def _of(scene, move: str):
    """The vehicle of this project that has a move, and its lead motion."""
    from .. import vehicle_moves as VM
    got = [(r, VM.move(scene, r, move)) for r in VM.listed(scene)]
    r, lm = next(((r, m) for r, m in got if m is not None), (None, None))
    _check(lm is not None, f"no vehicle has its move '{move}'")
    return r, lm


def _values(scene, joint: str, frames) -> list:
    from .. import joints
    keep, out = scene.frame_current, []
    try:
        for f in frames:
            scene.frame_set(int(f))
            out.append(joints.get_value(joints.find(scene, joint)))
    finally:
        scene.frame_set(keep)
    return out


def joints_value(scene, joint: str) -> float:
    from .. import joints
    return joints.get_value(joints.find(scene, joint))


def check_tip(scene) -> str:
    """The body goes up, the ram stays in its pins, the truck creeps ahead with it, and it is down again before it drives on."""
    import numpy as np

    from .. import vehicle_moves as VM
    rig, lm = _of(scene, "tip")
    js, keep, apart, top = VM.joints_of(scene, rig), scene.frame_current, 0.0, 0.0
    far = _doors(rig)
    try:
        for f in range(1, scene.frame_end + 1, 12):
            scene.frame_set(f)
            body, last = _own(rig, "tip"), _own(rig, f"ram_{far['of']}")
            P = np.array(body.matrix_world, float) @ [*far["on_body"], 1.0]
            Q = np.array(last.matrix_world, float) @ [*far["head"], 1.0]
            apart = max(apart, float(np.linalg.norm(P - Q)))
            top = max(top, float(js["tip"].motion["fr_value"]))
        end = float(js["tip"].motion["fr_value"])
    finally:
        scene.frame_set(keep)
    _check(math.degrees(top) > 44.0, f"the body tips {math.degrees(top):.0f}° only")
    _check(apart < 0.02, f"the ram's head comes {apart * 1000:.0f} mm off the body")
    _check(end < 1e-3, "the body is still up at the end")
    return f"the body tips {math.degrees(top):.0f}°, the ram's head stays within {apart * 1000:.1f} mm of its pin, and it is down again at the end"


def _own(rig, node: str):
    from .. import vehicles
    return next(o for o in vehicles._own_objects(rig.top) if o[vehicles.PART] == node)


def _doors(rig) -> dict:
    """The ram's head in its own part and in the body's (both at rest), and how many stages it has."""
    from .. import vehicle_moves as VM
    v = VM.look(rig.top)
    far, foot, hinge = v.doors["ram"]["far"], v.doors["ram"]["pivot"], v.doors[v.doors["ram"]["far"]["by"]]["pivot"]
    return {"head": far["head"], "of": far["of"], "on_body": [a + b - c for a, b, c in zip(foot, far["head"], hinge)]}


def check_load(scene) -> str:
    """The digger ends on the bed and goes along with the trailer; the ramps are up when it drives."""
    import numpy as np
    rig, lm = _of(scene, "ramps")
    ob = scene.objects["Test digger"]
    keep, rel = scene.frame_current, []
    a = next(a for a in scene.fresing.animations if a.name == LOAD)
    fps = 25.0
    drive_off = max(b.start for b in a.blocks if b.kind == "DRIVE")
    try:
        for f in np.linspace(1 + drive_off * fps, scene.frame_end, 12):
            scene.frame_set(int(f))
            rel.append(np.array(rig.top.matrix_world.inverted() @ ob.matrix_world, float))
        far = float(np.linalg.norm(np.array(rig.top.matrix_world.translation)[:2] - np.array(LOAD_AT)))
    finally:
        scene.frame_set(keep)
    off = max(float(np.abs(m - rel[0]).max()) for m in rel)
    high = float(rel[-1][2, 3])
    _check(high > 0.5, f"the digger stands {high:.2f} m up: not on the bed")
    _check(off < 2e-3, f"it slides {off * 1000:.1f} mm on the bed while it is driven")
    up = _values(scene, lm.rows[0].joint, [1 + drive_off * fps, scene.frame_end])
    _check(max(up) < 1e-3, "the ramps are down while it drives")
    return f"it stands {high:.2f} m up on the bed and stays there within {off * 1000:.1f} mm; the trailer ends {far:.0f} m on with its ramps up"


def check_deliver(scene) -> str:
    """The lift comes to the ground and never below it, everything is put away before anything moves, and the trailer stays exactly where it is when the truck goes."""
    import numpy as np

    from .. import vehicle_combos as VC, vehicle_moves as VM
    rig, lm = _of(scene, "tail_lift")
    down = max(_values(scene, lm.rows[1].joint, range(1, scene.frame_end + 1, 15)))
    c = next(c for c in VC.living(scene) if c.trailer == rig.top)
    keep, low_, still = scene.frame_current, 9.0, []
    a = next(a for a in scene.fresing.animations if a.name == DELIVER)
    go = 1 + round(max(b.start for b in a.blocks if b.kind == "DRIVE") * 25.0)
    used = 1 + round(min(b.start for b in a.blocks if b.kind == "LEAD") * 25.0)
    plate = [(o, P) for o, P, _T in VM._shapes([_own(rig, "tail_lift")])]
    try:
        for f in (*range(used, go, 10), *range(go, scene.frame_end + 1, 10), scene.frame_end):
            scene.frame_set(f)
            for o, P in plate:
                W = np.array(o.matrix_world, float)
                low_ = min(low_, float((P @ W[2, :3] + W[2, 3]).min()))
            still.append(np.array(rig.top.matrix_world, float))
            if f >= go:
                for q in ("tail_lift", "rear_doors"):
                    m = VM.move(scene, rig, q)
                    away = max(abs(joints_value(scene, r.joint)) for r in m.rows)
                    _check(away < 1e-3, f"'{m.name}' is not put away when the truck goes")
        gap = float(np.linalg.norm(np.array(c.puller.matrix_world.translation) - np.array(c.trailer.matrix_world.translation)))
        legs = VM.joints_of(scene, rig)["legs"].motion["fr_value"]
    finally:
        scene.frame_set(keep)
    low = VM.move(scene, rig, "legs").rows[0].v0
    _check(abs(legs - low) < 1e-3, "the trailer's legs are not down at the end")
    _check(gap > 20.0, f"the truck stands {gap:.0f} m away only")
    _check(low_ > 0.0, f"the lift's plate goes {-low_ * 1000:.0f} mm below the ground")
    _check(low_ < 0.05, f"the lift stops {low_ * 1000:.0f} mm over the ground")
    rolls = max(float(np.abs(m - still[3]).max()) for m in still[3:])          # (its springs settle first: 2 mm in half a second)
    _check(rolls < 1e-3, f"the trailer moves {rolls * 1000:.0f} mm while it is unloaded and left")
    return f"the lift comes {down:.2f} m down and stops {low_ * 1000:.0f} mm over the ground, the trailer stands on its legs and the truck is {gap:.0f} m away"


_WHERE = places.where("FRESING_PT_vehicle_moves")

stop("moves_tip", MOTION, "vehicle_moves", "Tip and drive on",
     "Press Build & play. The tailgate swings open, the ram comes out stage by stage and lifts the body, the truck creeps ahead, the body comes down and it "
     "drives on. In Ready moves every part has a slider: pull Tipping body yourself.",
     where=_WHERE, animation=TIP, play=True, since="next", check=check_tip, auto="clip", order=690)

stop("moves_load", MOTION, "vehicle_moves", "A digger drives up the ramps",
     "Press Build & play. The ramps come down, the digger drives from the yard up on the bed, the ramps go up and the truck drives off with it. It is one ready sequence: "
     "Ramps down, a machine drives on. Its steps stand in 6 Animation and can be changed.",
     where=_WHERE, animation=LOAD, play=True, since="next", check=check_load, auto="clip", order=691)

stop("moves_deliver", MOTION, "vehicle_moves", "Back in, unload, drive away",
     "Press Build & play. The trailer is backed to the hall and stops where its tail lift has room. The lift folds out, the doors open round to the sides, the lift goes down to "
     "the ground. It comes up, the doors close and it folds up; then the trailer is let down on its legs and the truck drives away.",
     where=_WHERE, animation=DELIVER, play=True, since="next", check=check_deliver, auto="clip", order=692)
