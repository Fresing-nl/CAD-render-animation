"""Test tour set "linkage": Mechanisms – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _ob, _shot, _surround, _update, stop, tour_set

LIFT_ROD_PIN = (0.75 * math.cos(math.radians(15.0)), -0.08, 0.1 + 0.75 * math.sin(math.radians(15.0)))


@tour_set("linkage", "Mechanisms", "test_linkage_a.step", added="0.2.47", changed="0.2.213", order=120)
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
