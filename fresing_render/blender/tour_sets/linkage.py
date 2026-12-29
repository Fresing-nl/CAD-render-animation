"""Test tour set "linkage": Mechanisms – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import (Build, MOTION, _animation, _camera, _check, _look, _ob, _realistic_answers, _shot, _studio, _surround,
                    _update, _xv_make, stop, tour_set)

LIFT_ROD_PIN = (0.75 * math.cos(math.radians(15.0)), -0.08, 0.1 + 0.75 * math.sin(math.radians(15.0)))

XV_LIFT = "Lift taken apart"              # task 1000a: the lift with its mechanism and cylinder, a realistic take-apart
LIFT_APART = "Lift apart and together"


@tour_set("linkage", "Mechanisms", "test_linkage_a.step", added="0.2.47", changed="next", order=120)
def build_linkage(b: Build):
    from mathutils import Vector

    from .. import cylinders, linkages
    sc = b.scene
    _look("PRODUCT")
    arms = [_ob(sc, f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    m = linkages.create(sc, "SCISSOR", [[x] for x in arms] + [[_ob(sc, "LIFT.PLATFORM.ASM")]],
                        base=_ob(sc, "LIFT.BASE.ASM"), name="Scissor lift")
    s2 = linkages.create(sc, "SLIDER", [[_ob(sc, n)] for n in ("CRANK.CRANK.ASM", "CRANK.ROD.ASM", "CRANK.PISTON.ASM")],
                         base=_ob(sc, "CRANK.BASE.ASM"), name="Slider-crank")
    j = linkages.input_joint(sc, s2)
    crank = _ob(sc, "FOURBAR.CRANK.ASM")
    s3 = linkages.create(sc, "FOURBAR", [[_ob(sc, "FOURBAR.COUPLER.ASM")], [_ob(sc, "FOURBAR.ROCKER.ASM")], [crank]],
                         base=_ob(sc, "FOURBAR.BASE.ASM"), drive=crank, name="Four-bar")
    j3 = linkages.input_joint(sc, s3)
    _update()
    _update()
    # the lifting cylinder follows the bottom inner arm (task 0067: left standing, the arm's pin tore through its eye)
    along_y = Vector((0, 1, 0))
    cylinders.create(sc, [_ob(sc, "LIFT.CYL.BARREL")], [_ob(sc, "LIFT.CYL.ROD")],
                     (Vector((0.45, -0.08, 0.1)), along_y, _ob(sc, "LIFT.BASE.CYL.PIN")),
                     (Vector(LIFT_ROD_PIN), along_y, _ob(sc, "LIFT.CYL.PIN")), name="Lift cylinder")
    _update()
    _surround(b, "ASSEMBLY")
    from .. import build
    import numpy as np
    mn, mx = build.world_bounds([o for o in sc.objects if o.get(build.PROP_NAME)])
    top = max(float(mx[2]), 1.65)             # task 0233: the scissor platform rises to 1.5 m: keep it in the frame
    pts = np.array([(x, y, z) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], top)])
    _camera(b, "FRONT", "Tour view", points=pts)
    shot = _shot(b, "Tour: mechanisms")
    a = _animation(b, "Lift and crank", shot.name)
    blk = a.blocks.add()
    blk.kind, blk.mechanism, blk.start, blk.duration = "MECHANISM", m.name, 0.0, 3.0
    blk.use_from, blk.to_height = True, 1.5
    blk.name = "Platform to 1.5 m"
    blk = a.blocks.add()
    blk.kind, blk.joint, blk.start, blk.duration, blk.easing = "JOINT", j.name, 0.0, 3.0, "LINEAR"
    blk.use_from, blk.to_angle = True, math.radians(360)
    blk = a.blocks.add()
    blk.kind, blk.joint, blk.start, blk.duration, blk.easing = "JOINT", j3.name, 0.0, 3.0, "LINEAR"
    blk.use_from, blk.to_angle = True, math.radians(360)
    # task 1000a: the lift comes apart, goes together again and rises – its mechanism and cylinder stand still meanwhile
    view = _xv_make(sc, XV_LIFT, _ob(sc, "LIFT.ASM"))
    view.kind = "REALISTIC"
    _studio(b)                                 # (clean: the arms are parked where the hall has its boxes)
    apart = np.array([(x, y, z) for x in (-3.2, 1.4) for y in (-0.9, 0.9) for z in (0.0, 1.9)])
    _camera(b, "ISO", "Tour lift apart", points=apart)
    shot = _shot(b, "Tour: lift apart")
    _surround(b, "ASSEMBLY")                   # (the set itself stands in the hall again)
    a = _animation(b, LIFT_APART, shot.name)
    for start, frm, to in ((0.0, 0.0, 100.0), (5.0, 100.0, 0.0)):
        blk = a.blocks.add()
        blk.kind, blk.xview, blk.start, blk.duration, blk.easing = "XVIEW", view.name, start, 4.5, "LINEAR"
        blk.xview_from, blk.xview_to = frm, to
    blk = a.blocks.add()
    blk.kind, blk.mechanism, blk.start, blk.duration = "MECHANISM", m.name, 10.0, 2.0
    blk.use_from, blk.to_height = True, 1.5


def _check_lift_apart(scene):
    """Task 1000a: while the view plays no joint moves and nothing goes through anything; then the lift rises as ever."""
    from .. import freeways, joints, xview_touch, xviews
    v, by, _meta = _realistic_answers(scene, XV_LIFT)
    _check(by["LIFT.BASE"][0].status == "base", "the take-apart does not start with the lift's base")
    out = sum(1 for al in by.values() for x in al if x.status == "out")
    _check(out >= 15, f"only {out} pieces of the lift leave")
    met = xview_touch.of_view(scene, v)
    _check(not met, "on the way: " + xview_touch.words(met))
    _check(freeways.start_text(scene, v) == "Starts with: LIFT.BASE", freeways.start_text(scene, v))
    names = [j.name for j in scene.fresing.joints]
    fps = scene.render.fps / scene.render.fps_base

    def at(t):
        scene.frame_set(scene.frame_start + round(t * fps))
        _update()
        return ([round(joints.get_value(scene.fresing.joints[n]), 5) for n in names],
                {o.get("fr_uid"): o.matrix_world.translation.copy() for o in xviews.model(scene).by_uid.values()
                 if o.get("fr_kind") == "part"})
    rest, home = at(0.0)
    far = 0.0
    for t in (1.0, 2.2, 3.4, 4.5, 6.0, 8.0):
        values, now = at(t)
        _check(values == rest, f"a joint moved while the view plays (at {t} s)")
        far = max(far, max((now[u] - home[u]).length for u in home))
    _check(far > 0.5, f"the pieces moved only {far * 1000:.0f} mm")
    back = at(9.6)[1]
    worst = max((back[u] - home[u]).length for u in home)
    _check(worst < 1e-4, f"together again a part is {worst * 1000:.2f} mm from its place")
    up = at(12.0)[1]
    _check(max((up[u] - home[u]).length for u in home) > 0.3, "the lift does not rise after the take-apart")
    return f"{out} pieces out and back, no joint moved, nothing went through anything"


def _check_linkage(scene):
    from mathutils import Vector
    part = _ob(scene, "LIFT.PLATFORM.PIN")
    scene.frame_set(scene.frame_end)
    _update()
    _update()
    p = part.matrix_world @ Vector(part.data["fr_axes"][0:3])
    _check(abs(p.z - 1.6) < 1e-3, f"the platform's pin is at {p.z * 1000:.1f} mm, not 1600 mm")

    def pin(name):
        o = _ob(scene, name)
        q = o.matrix_world @ Vector(o.data["fr_axes"][0:3])
        return q.x, q.z

    # the four-bar: a full crank turn ends where it began, and the rocker swings in between
    c_end = pin("FOURBAR.ROCKER.PIN")
    scene.frame_set(scene.frame_start)
    _update()
    _update()
    c0 = pin("FOURBAR.ROCKER.PIN")
    _check(math.hypot(c_end[0] - c0[0], c_end[1] - c0[1]) < 1e-3,
           "the four-bar's rocker is not back where it began after one crank turn")
    scene.frame_set(round((scene.frame_start + scene.frame_end) / 2))
    _update()
    _update()
    cm, bm, dm = pin("FOURBAR.ROCKER.PIN"), pin("FOURBAR.CRANK.PIN"), pin("FOURBAR.COUPLER.PIN")
    swing = math.hypot(cm[0] - c0[0], cm[1] - c0[1])
    _check(swing > 0.01, f"the four-bar's rocker moved only {swing * 1000:.1f} mm")
    _check(math.hypot(dm[0] - cm[0], dm[1] - cm[1]) < 1e-3, "the coupler's pin left the rocker's")
    _check(abs(math.hypot(bm[0] - 2.0, bm[1] - 0.3) - 0.12) < 1e-3, "the crank's pin is not 120 mm from its centre")
    return f"platform at 1.5 m, four-bar rocker swings {swing * 1000:.0f} mm"


stop("mechanism", MOTION, "linkage", "Mechanisms: lift, 4-bar, crank",
     "The scissor lift rises to 1.5 m with every arm following; in the middle the four-bar's crank turns once and "
     "its coupler, with the tool block, swings the rocker; on the right the crank turns once and the piston "
     "slides back and forth.", where="4 Motion > Mechanisms", animation="Lift and crank", play=True,
     check=_check_linkage, auto="clip", since="0.2.47", changed="0.2.199", order=500)

stop("lift_apart", MOTION, "linkage", "Lift taken apart, never through steel",
     "The scissor lift comes apart piece by piece while its mechanism and its cylinder stand still: the pins leave along "
     "their axes, the piston does not go through its tube, and no piece goes through one that is already parked. The "
     "base stays (Starts with: LIFT.BASE). Then it goes together again and the lift rises as before.",
     where="6 Animation (Add step > Explode to view)", animation=LIFT_APART, at=0.35, play=True,
     check=_check_lift_apart, auto="clip", since="next", order=505)
