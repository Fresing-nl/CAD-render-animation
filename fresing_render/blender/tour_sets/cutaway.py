"""Test tour set "cutaway": Slice – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, LOOK, _animation, _check, _close_camera, _joint_step, _ob, _shot, _studio, stop, tour_set

CUT_ANIM = "The pedestal opens up"

CUT_FROM = 1.0                  # the cut starts 1 m in front of the pedestal (nothing cut) and slides to the middle


def cutaway(scene, a=None):
    """Cutaway (task 0086): a plane cut through the crane's pedestal and boom, hatched, taking away the half that
    faces the camera; ``a``: a Move joint step slides it in from 1 m in front. Also used by the PC check line
    looks.cutaway. Returns the cut."""
    from mathutils import Euler, Matrix, Vector

    from .. import section
    ped = _ob(scene, "PEDESTAL")
    cut = section.add(scene, [("PART", ped, ""), ("PART", _ob(scene, "BOOM"), "")], "PLANE")
    centre = sum((ped.matrix_world @ Vector(c) for c in ped.bound_box), Vector()) / 8.0
    # through the pedestal's middle, along the boom; the arrow to the front (-Y): the front half goes
    section.set_world(scene, cut, Matrix.Translation(centre) @ Euler((math.pi / 2, 0.0, 0.0)).to_matrix().to_4x4())
    cut.hatch = True
    if a is not None:
        blk = _joint_step(a, section.joint_of(scene, cut).name, 0.0, 2.0, 0.0, slide=True,
                          label="The cut slides in", easing="SMOOTH")
        blk.use_from = False
        blk.from_dist = CUT_FROM
    return cut


@tour_set("cutaway", "Slice", "test_crane_a.step", added="0.2.64", changed="0.2.203", order=80)
def build_cutaway(b: Build):
    from mathutils import Vector
    sc = b.scene
    _studio(b)
    ped = _ob(sc, "PEDESTAL")
    centre = sum((ped.matrix_world @ Vector(c) for c in ped.bound_box), Vector()) / 8.0
    _close_camera(b, centre + Vector((0.5, 0.0, 0.25)), 2.75, "Tour cutaway")
    shot = _shot(b, "Tour: cutaway")
    cutaway(sc, _animation(b, CUT_ANIM, shot.name))


def _check_cutaway(scene):
    from mathutils import Vector

    from .. import joints, section
    cut = scene.fresing.cuts[0] if len(scene.fresing.cuts) else None
    _check(cut is not None and cut.enabled, "there is no cut, or it is off")
    names = sorted(p.get("fr_name", p.name) for p in section.cut_parts(scene, cut))
    _check(names == ["BOOM", "PEDESTAL"], f"the cut cuts {names}, not the boom and the pedestal")
    _check(all(section.is_wrapped(m) for p in section.cut_parts(scene, cut) for m in section._materials(p)),
           "a material of a cut part shows no cut")
    j = section.joint_of(scene, cut)
    _check(j is not None, "the cut has no slide joint")
    _o, d = joints.axis_world(j)
    scene.frame_set(1)
    start = cut.shape.matrix_world.translation.copy()
    scene.frame_set(scene.frame_end)
    end = cut.shape.matrix_world.translation.copy()
    moved = (start - end).dot(d)
    _check(abs(moved - CUT_FROM) < 1e-5, f"the cut slid {moved * 1000:.1f} mm, not {CUT_FROM * 1000:.0f} mm")
    ped = _ob(scene, "PEDESTAL")
    centre = sum((ped.matrix_world @ Vector(c) for c in ped.bound_box), Vector()) / 8.0
    off = abs((end - centre).dot(d))
    _check(off < 1e-4, f"at the end the cut is {off * 1000:.1f} mm from the pedestal's middle")
    return f"{len(names)} parts cut, slid {moved * 1000:.0f} mm into the middle"


stop("cutaway", LOOK, "cutaway", "Slice: the pedestal opens up",
     "A slice slides in from the front and takes away the front half of the crane's pedestal and boom: the cut faces "
     "are red with hatch lines, the steel pin shows inside the fork. The other parts are not cut. Look in rendered "
     "view: the grey solid view shows the parts whole.", where="3 Looks > Slice; 6 Animation (Move joint step "
     "with the joint 'Slice 1')", since="0.2.64", changed="0.2.170", animation=CUT_ANIM, at=1.0, play=True, check=_check_cutaway,
     auto="clip", order=100)
