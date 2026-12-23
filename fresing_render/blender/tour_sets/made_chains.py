"""Test tour set "made_chains": tracks and digging chains the app makes itself (task 0868b) – its build and its stops.

One file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and its stops at their place in
the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("made_chains", "Made tracks and digging chains", "test_chains.step", added="next", order=117)
def build_made_chains(b: Build):
    from .. import chain_make, joints, ops_tracks, tracks
    sc = b.scene
    _look("PRODUCT")
    chain_make.set_up_test_model(sc)
    _update()
    _surround(b, "FACTORY")
    _camera(b, "FRONT", "Tour view")
    shot = _shot(b, "Tour: made chains")
    a = _animation(b, chain_make.TEST_ANIMATION, shot.name)
    for name in chain_make.TEST_MADE:
        _a, s = ops_tracks.add_motor_step(sc, tracks.find(sc, name))
        s.start, s.duration = 0.0, 4.0
    for joint, start, to in ((chain_make.TEST_TILT, 0.5, math.radians(8.0)), (chain_make.TEST_LENGTH, 1.5, 1.0)):
        blk = a.blocks.add()
        blk.kind, blk.joint, blk.start, blk.duration, blk.use_from = "JOINT", joint, start, 1.5, True
        if joints.find(sc, joint).kind == "ROTATE":
            blk.to_angle = to
        else:
            blk.to_dist = to


def _check_made(scene, names, longer=False):
    """The chains as drawn against the formula at three frames: the largest distance, in words."""
    from .. import chain_make, tracks
    worst, counts = 0.0, set()
    last = max(3, scene.frame_end)
    for f in (1, (1 + last) // 2, last):
        scene.frame_set(f)
        _update()
        for name in names:
            it = tracks.find(scene, name)
            _check(it is not None, f"there is no '{name}'")
            text, level = tracks.status(scene, it)
            _check(level == "OK", f"{name}: {text}")
            worst = max(worst, chain_make.off_formula(scene, it))
            counts.add(chain_make.links_now(scene, it))
    _check(worst < 5e-5, f"a chain is drawn {worst * 1000:.3f} mm beside its loop")
    if longer:
        _check(max(counts) - min(counts) >= 10, f"the longer boom's chain has {max(counts)} links, at first {min(counts)}")
        return f"{min(counts)} links, {max(counts)} with the boom 1 m longer; drawn to {worst * 1000:.4f} mm"
    return f"{len(names)} tracks run; drawn to {worst * 1000:.4f} mm"


stop("track_make", MOTION, "made_chains", "Make a track: from two wheels or a plain block",
     "A simple concept machine. Its two tracks stand where the model has only plain blocks: shoes with three bars, links, "
     "rollers, a sprocket whose teeth fit between the links. Beside it a frame with two discs got a rubber track. All "
     "three run round; none of it is in the STEP file.",
     where="4 Motion > Tracks and belts", animation="Drive and dig", play=True,
     check=lambda scene: _check_made(scene, ("Track left", "Track right", "Spare track")), auto="clip", since="next",
     order=497)

stop("digging_chain_make", MOTION, "made_chains", "Make a digging chain: it grows with the boom",
     "At the front a digging chain with teeth left, middle and right and a scraper bar on every sixth link runs round the "
     "boom. The boom tilts down and slides 1 m out: the chain stays on both wheels and gets more links, each as long as "
     "before. At the back a second chain with one tooth a link.",
     where="4 Motion > Tracks and belts", animation="Drive and dig", play=True,
     check=lambda scene: _check_made(scene, ("Boom chain",), longer=True), auto="clip", since="next", order=498)
