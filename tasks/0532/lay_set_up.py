"""Study 0532: set up the invented lay line (make_lay_line.py) in the app the way a user would, as ONE cable item.

Used by run_line.py (and run_big.py for the ship / stress projects). Blender as a Python module (the venv's bpy).

    set_up(scene, root=None, route="one")   ->  dict of names + timings (s)

route "one":   Draw cable route: start on the reel (its underside), then the tensioner's inlet and outlet cable
               rollers, the two deck rollers, the stern chute, a free end; "wind" = the reel gets its layers (a Drum);
               then Into the sea (20 m water, layback 30 m, 40 m on the seabed); the two tensioner tracks with the
               cable's joint as their speed; the animation "Lay": the cable joint as a motor, 12 m/min for 10 s.
route "two":   the same line as TWO cable items sharing one pay-out joint, handed over at the tensioner: "Reel
               cable" reel -> inlet roller -> ends on the tensioner's base frame at its middle; "Sea cable" starts there
               -> outlet roller -> deck rollers -> chute -> sea (Route B of the report).
"""

from __future__ import annotations

import time

import bpy
import numpy as np
from mathutils import Vector

from fresing_render.blender import animation, build, drawn, hover, joints, paths, paths_sea, spool, tracks

MM = 0.001
CLICKED = ((2000, "STERN CHUTE"),)
ALL_STOPS = ((12400, "CABLE ROLLER"), (9600, "CABLE ROLLER"), (7500, "DECK ROLLER"), (5000, "DECK ROLLER"),
             (2000, "STERN CHUTE"))
FLIP_CHUTE = False                     # (True: the free end aft, but the chute passed on its other side – refused)


def update(n=2):
    for _ in range(n):
        bpy.context.view_layer.update()


def parts(scene, root=None):
    """name -> [objects] of the lay line (only under ``root`` when given)."""
    out = {}
    for ob in scene.objects:
        nm = ob.get(build.PROP_NAME)
        if nm is None:
            continue
        if root is not None and build.model_root_of(ob) is not root:
            continue
        out.setdefault(nm, []).append(ob)
    return out


def _cast(scene, origin, direction, want):
    ob, index, loc, normal = hover.cast(scene, bpy.context.evaluated_depsgraph_get(), Vector(origin), Vector(direction))
    got = ob.get(build.PROP_NAME) if ob is not None else None
    if index < 0 or got != want:
        raise RuntimeError(f"ray from {origin} hit {got}, not {want}")
    return ob, index, loc, normal


def _world(root, p_mm):
    m = np.array(root.matrix_world) if root is not None else np.eye(4)
    p = np.asarray(p_mm, float) * MM
    return tuple(m[:3, :3] @ p + m[:3, 3])


def _dirw(root, d):
    m = np.array(root.matrix_world) if root is not None else np.eye(4)
    v = m[:3, :3] @ np.asarray(d, float)
    return tuple(v / np.linalg.norm(v))


def clicks(scene, root=None):
    """The clicks of the route, found by rays as a user's clicks would land: (start spot, [(part, hit, flip)])."""
    down, up = _dirw(root, (0, 0, -1)), _dirw(root, (0, 0, 1))
    # the reel's aft face at its axis height (finding F3: a click on its very underside – where an underwound cable
    # leaves – makes the "under" wrap a hair below 0 and the route is refused as "more than 350° round")
    ob, i, loc, n = _cast(scene, _world(root, (14000, 0, 6060)), _dirw(root, (1, 0, 0)), "CABLE REEL")
    start = drawn.spot(ob, i, loc, n)
    wheels = []
    # finding F2: a roller whose top is in line with its neighbours (a roller highway, the tensioner's cable rollers,
    # a chute whose top is at the rollers' height) is refused the same way; only the chute is clicked – reading the
    # drawn cable finds the rollers it rests on by itself (ROLLER contacts)
    for x, name in CLICKED:
        ob, i, loc, n = _cast(scene, _world(root, (x, 0, 4600 if name != "CABLE ROLLER" else 4470)), down, name)
        wheels.append((ob, np.array(loc), name == "STERN CHUTE" and FLIP_CHUTE))
    return start, wheels


def end_aft(scene, root=None):
    """An end spot aft of and below the chute (finding F1: a free end after the chute hangs on its BOW side when the
    chute's axis reads +Y, and flipping the chute flips the side the cable passes too – the route is refused)."""
    ch = parts(scene, root)["STERN CHUTE"][0]
    return {"part": ch, "point": np.array(_world(root, (-1000, 0, 200))), "dir": np.array(_dirw(root, (0, 0, -1))),
            "hit": np.array(_world(root, (-1000, 0, 200))), "round": False}


def set_up(scene, root=None, route="one", lay_speed=12.0, seconds=10.0, depth=20.0, layback=30.0, laid=40.0,
           tracks_on=True) -> dict:
    t = {}
    out = {"timings": t, "notes": []}
    P = parts(scene, root)
    update()
    t0 = time.perf_counter()
    start, wheels = clicks(scene, root)
    t["clicks"] = time.perf_counter() - t0
    if route == "one":
        t0 = time.perf_counter()
        item, notes = paths.draw_cable(scene, start, wheels, end_aft(scene, root), name="Lay cable", look="POWER", diameter=0.12,
                                       wind=True)
        t["draw_cable"] = time.perf_counter() - t0
        out["notes"] += notes
        cables = [item.name]
    else:
        base = next(o for o in P["BASE FRAME"])
        m = np.array(base.matrix_world)
        mid = {"part": base, "point": np.array(_world(root, (11000, 0, 4500))), "dir": np.array(_dirw(root, (0, 0, 1))),
               "hit": np.array(_world(root, (11000, 0, 4500))), "round": False}
        mid["point"] = mid["point"] - mid["dir"] * 0.06                    # (draw_cable adds the cable's radius)
        t0 = time.perf_counter()
        a, notes_a = paths.draw_cable(scene, start, [], mid, name="Reel cable", look="POWER", diameter=0.12,
                                      wind=True)
        joint = a.joint
        b, notes_b = paths.draw_cable(scene, mid, wheels, end_aft(scene, root), name="Sea cable", look="POWER",
                                      diameter=0.12)
        # one joint cannot be the speed of two cables (PathError): the sea cable's joint follows the reel cable's, 1:1
        joints.set_follows(scene, joints.find(scene, paths.find(scene, "Sea cable").joint), joint, ratio=1.0)
        t["draw_cable"] = time.perf_counter() - t0
        out["notes"] += notes_a + notes_b
        cables = [paths.find(scene, "Reel cable").name, paths.find(scene, "Sea cable").name]
        del m
    sea_item = paths.find(scene, cables[-1])
    with paths._quiet(sea_item):
        sea_item.sea_depth, sea_item.sea_layback, sea_item.sea_laid = depth, layback, laid
    t0 = time.perf_counter()
    out["notes"] += paths_sea.add_sea_end(scene, paths.find(scene, cables[-1]))
    t["sea_end"] = time.perf_counter() - t0
    joint = paths.find(scene, cables[0]).joint
    out["cables"], out["joint"] = cables, joint
    sp = [s.name for s in scene.fresing.spools]
    out["spools"] = sp
    if tracks_on:
        t0 = time.perf_counter()
        names = []
        for name, asm in (("Bottom track", "BOTTOM TRACK.ASM"), ("Top track", "TOP TRACK.ASM")):
            inside = [o for o in scene.objects if _under(o, asm) and (root is None or build.model_root_of(o) is root)]
            by = {}
            for o in inside:
                by.setdefault(o.get(build.PROP_NAME), []).append(o)
            ws = [by["DRIVE SPROCKET"][0], by["SUPPORT ROLLER"][0], by["SUPPORT ROLLER"][1], by["IDLER SPROCKET"][0]]
            ws.sort(key=lambda o: o.matrix_world.translation.x)
            ws = [ws[0], ws[1], ws[2], ws[3]]
            link = sorted(by["TRACK CHAIN LINK"], key=lambda o: o.name)[1]
            pad = sorted(by["TRACK PAD"], key=lambda o: o.name)[1]
            try:
                it = tracks.add(scene, ws, link, [pad], joint=joint, name=name)
                names.append(it.name)
                out["notes"] += [n for n in it.notes.split("\n") if n]
            except Exception as exc:                # noqa: BLE001 - say it, go on
                out["notes"].append(f"track {name}: {exc}")
        out["tracks"] = names
        t["tracks"] = time.perf_counter() - t0
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = "Lay", 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", joint, 0.0, float(seconds), "LINEAR"
    b.speed_mmin = float(lay_speed)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    out["animation"] = a.name
    return out


def _under(ob, asm_name):
    p = ob.parent
    while p is not None:
        if p.get(build.PROP_NAME) == asm_name or p.name.startswith(asm_name):
            return True
        p = p.parent
    return False


def build_lay(scene, name="Lay") -> dict:
    t0 = time.perf_counter()
    r = animation.bake(scene, scene.fresing.animations[name])
    return {"build_s": time.perf_counter() - t0, "warnings": list(r.get("warnings", []))}


def playback_ms(scene, frames=None) -> float:
    fs = list(range(scene.frame_start, scene.frame_end + 1))
    if frames:
        fs = fs[:frames]
    scene.frame_set(fs[0])
    t0 = time.perf_counter()
    for f in fs:
        scene.frame_set(f)
    return 1000.0 * (time.perf_counter() - t0) / len(fs)
