"""Test tour set "lay": Lay vessel – its build and its stops (task 0535).

The learning set of the lesson "Lay vessel" (``lessons/lay.py``): its build runs the lesson's steps first (View, Show
me and Build it yourself make the same project), then saves the touch-down camera's scene for the tour.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, _check, _shot, _update, stop, tour_set

LAY_ANIM = "Lay"                         # = lessons/lay.ANIM
TOUCHDOWN_SHOT = "Lay vessel: touch-down"
WHOLE_SHOT = "Lay vessel: whole lay"     # task 0716: the lesson's second camera "Whole lay"


@tour_set("lay", "Lay vessel", "test_lay_lesson.step", added="0.2.523", changed="0.2.624", order=225)
def build_lay(b: Build):
    """The lay lesson's 9 steps (import, the arm's joint, the cable drawn from the carousel, into the sea, the four
    tensioner tracks, the Run motor step, the touch-down camera – task 0716: before Build, so Build keeps it –, Build,
    a Draft picture in the queue), then the touch-down camera's and the "Whole lay" camera's scenes for the stops."""
    import bpy
    from .. import lesson
    from ..lessons import lay as L
    sc = b.scene
    lesson.run(sc, "lay")
    _update()
    _check(L.cable(sc) is not None and len(L.grips(sc)) == 2, f"the lesson made the grips {L.grips(sc)}")
    touch = sc.camera
    sc.camera = bpy.data.objects[L.WHOLE]
    _shot(b, WHOLE_SHOT)
    sc.camera = touch
    shot = _shot(b, TOUCHDOWN_SHOT)
    a = sc.fresing.animations[LAY_ANIM]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _values(scene, names):
    from .. import joints
    return [joints.get_value(joints.find(scene, n)) for n in names]


def _check_lay(scene):
    """Along the built lay: ONE cable from the carousel over the guide sheave, the inlet chute, both tensioners (each
    gripping), the deck rollers and the chute into the sea, no bend tighter than its MBR (task 0716); it pays out 2 m (12 m/min for 10 s), the carousel turns and the loading arm
    swings while it does, the cable keeps every tensioner roller and the chute's top within 2 mm."""
    import numpy as np

    from .. import paths, paths_sea, spool
    from ..lessons import lay as L
    its = list(paths.items(scene))
    _check(len(its) == 1, f"{len(its)} cables (the lesson draws ONE)")
    it = L.cable(scene)
    _check(it is not None and it.b_kind == "SEA", "the cable does not run from the carousel into the sea")
    names = [c.name for c in it.contacts if c.kind != "GRIP"]
    _check(names == ["GUIDE SHEAVE", "INLET CHUTE"] + ["CABLE ROLLER"] * 4 + ["DECK ROLLER"] * 2 + ["STERN CHUTE"],
           f"the cable runs over {names}")
    _check(L.grips(scene) == ["Tensioner 1", "Tensioner 2"], f"the grips are {L.grips(scene)} (two tensioners)")
    sp = next((x for x in scene.fresing.spools if x.cable == it.name), None)
    _check(sp is not None and sp.kind == "CAROUSEL", "the cable is not wound on the carousel")
    turn = spool.find(scene, sp.name).joint
    watch = [it.joint] + ([turn] if turn else []) + [L.arm_joint(scene).name]
    vals, worst = [], 0.0
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        vals.append(_values(scene, watch))
        pts = np.array(paths.shape_now(scene, paths.find(scene, it.name)), dtype=float)
        a, b = pts[:-1], pts[1:]
        ab = b - a
        root = L._root(scene)
        m = np.array(root.matrix_world) if root is not None else np.eye(4)
        for x in (14.2, 11.4, 10.4, 7.6, 2.0):          # over each tensioner roller and the chute's top (model m)
            p = m[:3, :3] @ np.array([x, 0.0, 4.5]) + m[:3, 3]
            t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-18), 0, 1)
            worst = max(worst, float(np.linalg.norm(a + ab * t[:, None] - p, axis=1).min()))
    paid = vals[1][0] - vals[0][0]
    _check(abs(paid - 2.0) < 1e-3, f"{paid:.3f} m paid out (12 m/min for 10 s = 2 m)")
    if turn:
        _check(abs(vals[1][1] - vals[0][1]) > 1e-4, "the carousel did not turn while the cable paid out")
    _check(abs(vals[1][-1] - vals[0][-1]) > 1e-5, "the loading arm did not swing while the cable paid out")
    _check(worst < 0.002, f"the cable is {worst * 1000:.1f} mm off a station (2 mm allowed)")
    item = paths.find(scene, it.name)
    b = paths_sea.bends(scene, item)                       # task 0716: the lesson's cable passes its own bend check
    _check(not b["wheel_low"] and not b["tdp_low"] and not item.problem,
           f"a red bend line: {b} {item.problem}")
    n = paths_sea.numbers(scene, item)
    return (f"2 grips, {paid:.2f} m paid out, layback {n.get('layback', 0.0):.2f} m, top tension "
            f"{n.get('top') or 0.0:.2f} kN, {worst * 1000:.2f} mm off a station at most, tightest bend "
            f"R {b['wheel_r']:.2f} m (MBR {b['mbr']:.2f} m)")


def _check_touchdown(scene):
    """The touch-down camera: the cut-away is on, the camera stands in the cut-away box under the water and the
    touch-down and the stern (the chute's top, task 0716) lie inside its picture (a projection test), at the first and
    the last frame of the lay."""
    import numpy as np

    from .. import surroundings
    from ..lessons import lay as L
    cam = scene.camera
    _check(cam is not None and scene.fresing.sea_cutaway, "no camera, or the cut-away is off")
    box = surroundings.sea_cut_box(scene)
    _check(box is not None, "the open sea has no cut-away box")
    loc = np.array(cam.matrix_world.translation)
    o, d = np.array(box["origin"], dtype=float), np.array(box["dir"], dtype=float)
    along = float((loc[:2] - o) @ d)
    across = float(abs((loc[:2] - o) @ np.array([-d[1], d[0]])))
    _check(0.0 < along < box["length"] and across < 0.5 * box["width"],
           f"the camera stands {along:.1f} m aft, {across:.1f} m to the side – outside the cut-away box")
    seen = []
    frames = (scene.frame_start, scene.frame_end) if scene.fresing.anim_baked else (scene.frame_current,)
    for f in frames:
        scene.frame_set(f)
        _update()
        tdp = L.touchdown(scene)
        _check(tdp is not None, "the cable has no touch-down")
        _check(L.sees(scene, cam, tdp), f"frame {f}: the touch-down is outside the camera's picture")
        _check(_inside(scene, cam, L.stern(scene)), f"frame {f}: the stern is outside the camera's picture")
        water = float(tdp[2]) + float(scene.fresing.sea_depth)
        _check(loc[2] < water, f"the camera is {loc[2] - water:.1f} m above the water (in the cut-away: under it)")
        seen.append(float(np.linalg.norm(tdp - loc)))
    return f"the touch-down {min(seen):.1f}–{max(seen):.1f} m in front of the camera, inside the picture"


def _inside(scene, cam, point) -> bool:
    """``point`` in front of ``cam`` and inside its picture (``L.MARGIN`` in from each edge)."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from ..lessons import lay as L
    if cam is None or point is None:
        return False
    u, v, depth = world_to_camera_view(scene, cam, Vector(tuple(float(x) for x in point)))
    return depth > 0.0 and L.MARGIN <= u <= 1.0 - L.MARGIN and L.MARGIN <= v <= 1.0 - L.MARGIN


def _check_whole(scene):
    """Task 0716: the "Whole lay" camera stands over the cut-away and sees the carousel, the stern and the touch-down
    in one picture, at the first and the last frame of the lay."""
    from ..lessons import lay as L
    cam = scene.camera
    _check(cam is not None and cam.name.startswith(L.WHOLE), f"the active camera is {cam.name if cam else None}")
    car = L.carousel_top(scene)
    frames = (scene.frame_start, scene.frame_end) if scene.fresing.anim_baked else (scene.frame_current,)
    for f in frames:
        scene.frame_set(f)
        _update()
        for what, p in (("the carousel", car), ("the stern", L.stern(scene)), ("the touch-down", L.touchdown(scene))):
            _check(_inside(scene, cam, p), f"frame {f}: {what} is outside the picture")
    water = float(L.touchdown(scene)[2]) + float(scene.fresing.sea_depth)
    height = float(cam.matrix_world.translation.z) - water
    _check(height > 5.0, f"the camera is {height:.1f} m over the water")
    return f"carousel, stern and touch-down in the picture, the camera {height:.0f} m over the water"


stop("lay_line", MOTION, "lay", "Lay vessel: cable into the sea",
     "The workboat's lay line from the carousel to the sea: ONE power cable comes off the small carousel's top layer, "
     "bends up round the loading arm's large guide sheave and down over the inlet chute, runs straight through both "
     "tensioners – their pads closed on the cable –, over the "
     "two deck rollers and the stern chute and hangs in a curve down to the seabed. Playing, the carousel turns, the "
     "arm swings over the turn being paid out, the tensioners' tracks run with the cable and its stripes run down "
     "the curve.",
     where="4 Motion > Cables and paths (Draw cable route) · Tracks and belts", animation=LAY_ANIM, play=True,
     since="0.2.523", changed="0.2.550", check=_check_lay, auto="clip", order=682)
def _check_window(scene):
    """Task 0532e: the Lay line window shows the lesson's cable station by station and finds nothing wrong; Find
    stations by itself comes to the same list; the line without its tensioners marks the two rows round the gap."""
    from .. import lay_window as W
    from .. import paths, ui_lay_window
    from ..lessons import lay as L
    it = L.cable(scene)
    _check(it is not None, "the lesson's cable is missing")
    want = ["CABLE COIL", "GUIDE SHEAVE", "INLET CHUTE", "TENSIONER", "TENSIONER", "DECK ROLLER", "DECK ROLLER", "STERN CHUTE",
            "Into the sea"]
    kept = W.shown(scene)
    try:
        W.show(scene, it.name)
        v = ui_lay_window.view(scene)
        names = [r.name for r in W.plan(scene).rows]
        _check(names == want, f"the window lists {names}")
        _check(v["state"] == "ok", f"the window says: {v['sentence']}")
        found = [r.name for r in W.find(scene, float(it.diameter)).rows]
        _check(found == want, f"Find stations finds {found}")
        total = float(W.check(scene).total)
        _check(abs(total - float(paths.find(scene, it.name).length)) < 0.01, f"the window says {total:.2f} m, the cable is "
                                                                             f"{float(it.length):.2f} m")
        return f"{len(names)} stations, the same by Find stations; {v['lengths']}"
    finally:
        W.show(scene, kept)


stop("lay_window", MOTION, "lay", "Lay line window",
     "Press Lay line… and pick 'Lay cable' at the top of the window: one row per station, from the carousel to the "
     "seabed, each with the bend and the pull there, a green tick with 'The line fits: 9 stations, nothing in the way' "
     "and the route's length beside the length on the reel. Pick a tensioner's row and press Remove, then Remove the "
     "other one: when the cable would run into the machine, two rows turn red and a button adds what is missing. The "
     "cable itself only changes with Update the cable.",
     where="4 Motion > Cables and paths > Lay line…", shot=WHOLE_SHOT, since="0.2.624", check=_check_window, order=683)
stop("lay_touchdown", MOTION, "lay", "Lay vessel: touch-down camera",
     "Seen from inside the cut-away behind the stern, under the water: the stern with its chute at the top, the "
     "cable hanging down from the chute in a curve to the sandy seabed, the touch-down below the middle and the "
     "cable lying on the seabed coming towards you.",
     where="5 Scene & Render > Background (Cut-away behind the stern) · Camera views", shot=TOUCHDOWN_SHOT,
     since="0.2.523", changed="0.2.550", check=_check_touchdown, order=684)
stop("lay_whole", MOTION, "lay", "Lay vessel: the whole lay",
     "The lesson's camera 'Whole lay', from above the water on the starboard quarter: the workboat with the carousel "
     "on its plinth, the loading arm, both tensioners and the chute, and behind the stern the cut-away box with the "
     "cable hanging down to the seabed and lying on it.",
     where="5 Scene & Render > Camera views (Whole lay)", shot=WHOLE_SHOT,
     since="0.2.550", check=_check_whole, order=686)
