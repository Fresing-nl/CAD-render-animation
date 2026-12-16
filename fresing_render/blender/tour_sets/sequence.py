"""Test tour set "sequence": Assembly sequence – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import (  # noqa: F401
    Build, MOTION, SEQUENCE_UNIT, _animation, _camera, _check, _ob, _points_of, _realistic_answers, _shot, _studio,
    _xv_make, _xv_show, _xv_show_at, _xv_view, stop, tour_set)

XV_SPINDLE = "Spindle along its shaft"    # task 0480c: the sequence set's (along the shared axis)

XV_SPINDLE_REAL = "Spindle taken apart"   # task 0480i: the sequence set's realistic take-apart


def _check_realistic_spindle(scene):
    from .. import freeways, xviews
    _v, by, _meta = _realistic_answers(scene, XV_SPINDLE_REAL)
    c = freeways.STATS
    screws = [a for k, al in by.items() if k.startswith("ISO 4762") for a in al]
    _check(len(screws) == 4 and all(a.round == 0 and "head first" in a.text for a in screws),
           "the four cap screws do not leave first, head first")
    _check(by["HOUSING"][0].status == "base", "the housing does not stay")
    _check(by["PULLEY"][0].round < by["SHAFT"][0].round, "the pulley does not leave before the shaft")
    out = sum(1 for al in by.values() for a in al if a.status == "out")
    stays = sum(1 for al in by.values() for a in al if a.status == "stays")
    _check(out == 11 and stays == 0, f"{out} pieces leave, {stays} stay (expected 11 and 0)")
    _check(xviews.STATS.get("show_pieces", 0) >= 11, "the pieces are not shown taken apart")
    return f"{out} pieces out in {c.get('rounds', 0)} rounds, 0 stay"


def _xv_unscrew_setup(scene):
    """Task 0480j: the spindle's realistic take-apart shown halfway through the screws' part of the slider."""
    from .. import xviews
    _i, v = _xv_view(scene, XV_SPINDLE_REAL)
    xviews.explode(scene, v)
    _v, by, _meta = _realistic_answers(scene, XV_SPINDLE_REAL)
    w0, w1 = next(a for k, al in by.items() if k.startswith("ISO 4762") for a in al).window
    xviews.state().shown = (w0 + 0.53 * (w1 - w0)) * 100.0


def _check_unscrew(scene):
    """Task 0480j: the four cap screws and the lock nut turn out along their thread; a screw halfway has made half its
    8 turns, about its own axis."""
    import bpy
    import numpy as np

    from ...core import unscrew
    from .. import xviews
    v = xviews.active_view(scene)
    _check(v is not None and v.unscrew, "Unscrew fasteners is off")
    mdl = xviews.model(scene)
    spins = {uid: sp for uid, sp in xviews._S["spins"].items() if uid in mdl.by_uid}
    names = sorted(xviews.name_of(mdl.by_uid[u]) for u in spins)
    _check(names.count("ISO 4762 M8x30") == 4 and any(n.startswith("SKF KM 5") for n in names) and len(names) == 5,
           f"turning: {names} (expected the 4 cap screws and the lock nut)")
    uid, sp = next((u, s) for u, s in spins.items() if xviews.name_of(mdl.by_uid[u]).startswith("ISO 4762"))
    ob = mdl.by_uid[uid]
    share = xviews.X.share_at(xviews._S["windows"].get(uid), xviews.state().shown / 100.0)
    bpy.context.view_layer.update()
    r = np.array(ob.matrix_basis)[:3, :3] @ np.array(xviews.basis_at(ob, xviews.plan(scene)[uid][0], share))[:3, :3].T
    got = math.degrees(math.acos(max(-1.0, min(1.0, (float(np.trace(r)) - 1.0) / 2.0))))
    want = math.degrees(unscrew.angle(sp[2], share)) % 360.0
    want = min(want, 360.0 - want)
    _check(abs(got - want) < 0.5, f"a cap screw has turned {got:.1f}° beyond its slide, expected {want:.1f}°")
    nut = next(s for u, s in spins.items() if xviews.name_of(mdl.by_uid[u]).startswith("SKF"))
    return (f"5 turn out; a screw {share * 100:.0f} % out turned {share * sp[2].turns:.1f} of {sp[2].turns:.0f} turns; "
            f"the nut {nut[2].turns:.1f} turns of {nut[2].pitch * 1000:.1f} mm")


def _check_xviews_spindle(scene):
    from mathutils import Vector

    from .. import xviews
    _i, v = _xv_view(scene, XV_SPINDLE)
    _check(v.kind == "STACK", f"the spindle's view is '{v.kind}', not along its shaft")
    p = xviews.plan(scene) or {}
    _check(len(p) >= 3, f"only {len(p)} pieces of the spindle moved")
    dirs = [Vector(off).normalized() for off, _why in p.values() if Vector(off).length > 1e-6]
    bad = [d for d in dirs if abs(d.dot(dirs[0])) < 0.999]
    _check(not bad, f"{len(bad)} pieces moved off the shaft's line")
    return f"{len(p)} pieces along the shaft"


SEQUENCE_ANIM = "Take apart and put together"

TALL = 1.0                                # m: the top of the column the parts make when taken apart


def sequence_steps(scene, a) -> tuple:
    """The spindle unit is taken apart along its own +Z axis (fasteners first, trail lines), then put together
    again straight down. Returns the two steps."""
    from .. import build, sequence
    u = _ob(scene, SEQUENCE_UNIT)
    out = []
    for mode in ("APART", "TOGETHER"):
        blk = a.blocks.add()
        blk.kind, blk.seq_mode, blk.seq_id = "SEQUENCE", mode, f"tour{mode.lower()}"
        blk.target_uid, blk.target_name = u[build.PROP_UID], u[build.PROP_NAME]
        blk.seq_direction, blk.seq_axis, blk.seq_order = "AXIS", "Z", "OUTSIDE_IN"
        blk.seq_part_time, blk.seq_overlap, blk.seq_trails = 0.6, 50.0, mode == "APART"
        sequence.count(scene, blk)
        blk.start = out[0].start + out[0].duration + 0.5 if out else 0.0
        out.append(blk)
    return tuple(out)


def check_sequence(scene, a=None) -> str:
    """Take apart: every part out, fasteners first, the order staggered; put together: every part back within
    0.01 mm of where it started. Leaves the frame where it was."""
    from .. import animation, build, sequence
    a = a or next((x for x in scene.fresing.animations if x.name == SEQUENCE_ANIM), None)
    _check(a is not None, f"no animation '{SEQUENCE_ANIM}'")
    if scene.fresing.anim_baked != a.name:
        animation.bake(scene, a)
    apart, together = [b for b in a.blocks if b.kind == "SEQUENCE"][:2]
    parts = sequence.movers(scene, _ob(scene, SEQUENCE_UNIT)).parts
    _check(len(parts) == 12, f"{len(parts)} parts move, not 12")
    keep = scene.frame_current
    try:
        def at(f):
            scene.frame_set(f)
            return {o.name: o.matrix_world.copy() for o in parts}
        home = at(1)
        out = at(animation.frame_of(a, apart.start + apart.duration))
        end = at(scene.frame_end)
    finally:
        scene.frame_set(keep)
    least = min((out[n].translation - home[n].translation).length for n in home)
    _check(least > 0.05, f"a part moved only {least * 1000:.0f} mm when taken apart")
    worst = max(max(abs(x) for r in (end[n] - home[n]) for x in r) for n in home)
    _check(worst < 1e-5, f"put together, a part is {worst * 1000:.3f} mm from its place")
    starts = sorted(parts, key=lambda o: animation._channelbag(o, "OBJECT").fcurves.find("location", index=2)
                    .keyframe_points[1].co[0])
    names = [o.get(build.PROP_NAME, o.name) for o in starts[:5]]
    _check(all(sequence.fasteners.parse(n) for n in names), f"not the fasteners first: {', '.join(names)}")
    trails = [t for t in scene.fresing.trails if t.seq_owner == apart.seq_id]
    _check(len(trails) == 12, f"{len(trails)} trail lines, not 12")
    return f"12 parts out (least {least * 1000:.0f} mm), 5 fasteners first, back within {worst * 1000:.4f} mm"


def _check_instructions(scene):
    """Task 0534: the spindle's Realistic take-apart backwards gives 7 steps – the housing, the bearings and the spacer,
    the shaft, the cover with its four screws, the pulley with its lock nut – and the form says so."""
    from .. import instructions, ops_instructions
    v = scene.fresing.exploded_views.get(XV_SPINDLE_REAL)
    steps, rd = instructions.steps_of(scene, v)
    titles = [s.title for s in steps]
    want = ["Start with", "Fit BEARING 6205", "Fit SPACER", "Fit BEARING 6205", "Fit SHAFT", "Fit COVER and fasten",
            "Fit PULLEY and fasten"]
    _check(titles == want, f"the steps are {titles}")
    six = {ln.name: ln.count for ln in steps[5].lines}
    _check(six.get("ISO 4762 M8x30") == 4 and six.get("COVER") == 1, f"step 6 lists {six}")
    n, pieces, words = ops_instructions.summary(scene, v.name)
    _check(n == 7 and "8 pictures" in words, f"the form says '{words}'")
    return f"{len(steps)} steps of {len(rd.by)} pieces; step 6: 1 x COVER, 4 x ISO 4762 M8x30"


@tour_set("sequence", "Assembly sequence", "test_sequence.step", added="0.2.79", changed="0.2.587", order=300)
def build_sequence(b: Build):
    sc = b.scene
    _studio(b)
    # task 0434: the picture starts on the assembled unit (framed, not small at the bottom edge) and the camera
    # flies out to the tall view while the parts go up
    wide = _camera(b, "ISO", "Tour view", points=_tall_view_points(sc))
    _camera(b, "ISO", "Tour start", points=_points_of(_ob(sc, SEQUENCE_UNIT)))
    shot = _shot(b, "Tour: assembly sequence")
    a = _animation(b, SEQUENCE_ANIM, shot.name)
    apart, _together = sequence_steps(sc, a)
    follow = a.blocks.add()
    follow.kind, follow.camera_mode, follow.camera = "CAMERA", "MOVE", wide
    follow.start, follow.duration = 0.0, max(apart.duration, 1.0)
    follow.name = "The camera follows the parts out"
    _xv_make(sc, XV_SPINDLE, _ob(sc, SEQUENCE_UNIT))     # task 0480c: along the shaft (guessed)
    _camera(b, "ISO", "Tour exploded", points=_tall_view_points(sc))
    _shot(b, "@exploded_stack")
    real = _xv_make(sc, XV_SPINDLE_REAL, _ob(sc, SEQUENCE_UNIT))    # task 0480i: the realistic take-apart
    real.kind = "REALISTIC"
    _shot(b, "@exploded_realistic")
    _shot(b, "@xview_trails")                                        # task 0727: trail lines on the exploded view
    _shot(b, "@bolts_unscrew")                                       # task 0480j: the screws turn out
    _shot(b, "@assembly_instructions")                               # task 0534: the steps of the take-apart


def _tall_view_points(scene):
    """The unit and the column of parts above it when it is taken apart (about 0.9 m high)."""
    import numpy as np
    return np.array([(x, y, z) for x in (-0.15, 0.15) for y in (-0.15, 0.15) for z in (0.0, 0.95 * TALL)])


stop("sequence", MOTION, "sequence", "Assembly sequence",
     "The spindle unit comes apart part by part straight up: first the nut and the four bolts, then the pulley, the "
     "cover, the bearings, the spacer, the shaft and last the housing, each starting while the one before is still "
     "on its way (the pulley's key slides up out of the shaft's keyway); a thin blue line draws each part's path. Then it all comes back down in the reverse order and "
     "ends exactly where it was.", where="6 Animation (Add step > Assembly sequence)", since="0.2.79",
     animation=SEQUENCE_ANIM, at=0.5, play=True, check=lambda scene: check_sequence(scene), auto="clip", changed="0.2.101",
     order=880)

stop("exploded_stack", MOTION, "sequence", "Exploded view along a shaft",
     "The spindle unit taken apart along its shaft: the pulley, the cover, the bearings and the spacer slide off one "
     "after the other on the shaft's line, with a gap between each two and in their order, the housing stays. The app "
     "chose 'Along the stack' by itself because the parts share one round axis.",
     where="Fresing > Exploded views…", setup=_xv_show(XV_SPINDLE), check=_check_xviews_spindle, since="0.2.380",
     order=890)

stop("exploded_realistic", MOTION, "sequence", "Spindle taken apart, realistic",
     "The spindle unit taken apart as a fitter would: first the four cap screws, each head first along its own axis, "
     "and the lock nut, then the pulley, the shaft and the cover, then the bearings and the spacer one by one – each "
     "along its own way out and in its own part of the Shown slider; the housing stays. Click a piece in the window: "
     "its row says its way and its part of the slider.",
     where="Fresing > Exploded views… (Kind: Realistic take-apart)", setup=_xv_show_at(XV_SPINDLE_REAL, 1.0),
     check=_check_realistic_spindle, since="0.2.402", order=900)

stop("bolts_unscrew", MOTION, "sequence", "Bolts unscrew",
     "The spindle unit's realistic take-apart halfway through the screws' part of the Shown slider: the four cap screws "
     "come out head first and TURN as they come – anticlockwise seen from the head, about half of their 8 turns "
     "made – and the lock nut turns off the same way. Drag Shown slowly: the turning follows the slider both ways. In "
     "the window, Unscrew fasteners is on by itself and says how many turn out.",
     where="Fresing > Exploded views… (Kind: Realistic take-apart, Unscrew fasteners)", setup=_xv_unscrew_setup,
     check=_check_unscrew, since="0.2.449", order=910)

def _xv_trails_setup(scene):
    """Task 0727: the spindle's realistic take-apart shown all the way out, Trail lines on and Dashed."""
    _xv_show_at(XV_SPINDLE_REAL, 1.0)(scene)
    _i, v = _xv_view(scene, XV_SPINDLE_REAL)
    v.trail, v.trail_dashed = True, True


def _check_xview_trails(scene):
    """Task 0480h / 0727: every piece that moved gets a line from where it stands in its sub-assembly to where the view
    draws it – made only while a picture is rendered, and gone after it."""
    from .. import xview_trails, xviews
    v = xviews.active_view(scene)
    _check(v is not None and v.trail and v.trail_dashed, "Trail lines / Dashed are not on")
    n = xview_trails.begin(scene)
    try:
        _check(n >= 8 and xview_trails.active(), f"Trail lines made {n} dashes for the pieces that moved")
    finally:
        xview_trails.end()
    _check(not xview_trails.active() and not xview_trails.leftovers(), "the lines stay after the picture")
    return f"{n} dashes while a picture renders, none left after it"


stop("xview_trails", MOTION, "sequence", "Trail lines on an exploded view",
     "The spindle unit taken apart, the Shown slider at 100 %: every piece that moved has a thin dashed line from the "
     "place it has in its sub-assembly to the place the view draws it – the look of an assembly drawing. In Fresing > "
     "Exploded views… under Shown, Trail lines is ticked and Dashed too; Width and the colour change the look. The "
     "lines are made only while a picture is rendered and are never saved in the project.",
     where="Fresing > Exploded views… (Shown: Trail lines, Dashed, Width, colour)", setup=_xv_trails_setup,
     check=_check_xview_trails, since="0.2.587", order=915)

stop("assembly_instructions", MOTION, "sequence", "Assembly instructions (PDF)",
     "The spindle unit taken apart. Open Make > Assembly instructions (PDF)…: Exploded view says 'Spindle taken apart' "
     "and the line under the settings says '7 steps · 8 pictures'. Press Make: the queue renders a picture of the "
     "whole unit and one per step, then the PDF opens from Show in folder – page 1 the unit with its parts list "
     "(8 items), then Step 1 'Start with HOUSING' … Step 6 'Fit COVER and fasten' (the cover and its four screws just "
     "above their places, green lines down to where they go, balloons 5 and 6) and Step 7 'Fit PULLEY and fasten'.",
     where="Make > Assembly instructions (PDF)…", setup=_xv_show_at(XV_SPINDLE_REAL, 1.0),
     check=_check_instructions, since="0.2.482", order=920)
