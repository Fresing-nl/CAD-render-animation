"""Test tour set "chains": Drag chains – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MOTION, _animation, _camera, _check, _flex_over_frames, _gcode_step, _look, _ob, _program, _shot,
    _surround, _update, stop, tour_set)

CHAINS_ANIM = "Program with drag chains"

CHAINS_PROGRAM = """(T1 D=6. CR=0. - flat end mill)
G21 G90 G94 G17
G0 X0 Y0 Z40
G1 X325 Y-200 Z15 F6000
G1 X-325 Y200 Z70
G2 X-225 Y200 I50 J0
G0 X0 Y0 Z40
M30
"""


@tour_set("chains", "Drag chains", "test_flex_chains_a.step", added="0.2.78", changed="0.2.215", order=170)
def build_chains(b: Build):
    from .. import flex, gcode
    sc = b.scene
    _look("PRODUCT")
    made = flex.set_up_test_chains(sc)
    _check(len(made["items"]) == 3, f"only {len(made['items'])} of the 3 drag chains were made")
    gcode.find_axes(sc)
    gcode.use_tool(sc, _ob(sc, "TOOL T1 FLAT D6"))
    gcode.use_workpiece(sc, _ob(sc, "STOCK 300x200x30"))
    _check(gcode.problem(sc) == "", f"the CNC set-up is not ready: {gcode.problem(sc)}")
    _update()
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: drag chains")
    a = _animation(b, CHAINS_ANIM, shot.name)
    _gcode_step(a, _program(b, "Drag chains program.ngc", CHAINS_PROGRAM), sc)


def _check_chains(scene):
    end, _stretch, chord, moved = _flex_over_frames(scene, "CHAIN")
    _check(moved > 0.05, f"the chains' links moved only {moved * 1000:.0f} mm: they do not follow the axes")
    _check(end < 1e-5, f"a chain's moving end is {end * 1000:.3f} mm off its part")
    _check(chord < 1e-5, f"a link is {chord * 1000:.3f} mm longer or shorter than its link length")
    n = sum(it.count for it in scene.fresing.flex if it.kind == "CHAIN")
    return f"3 chains, {n} links, the moving ends on their parts to {end * 1000:.3f} mm"


stop("chains", MOTION, "chains", "Drag chains roll with the axes",
     "A short G-code program moves X, Y and Z: each axis' drag chain rolls over its bend, link by link, and its "
     "moving end stays on its bracket.", where="4 Motion > Hoses and drag chains", animation=CHAINS_ANIM, play=True,
     since="0.2.78", changed="0.2.215", check=_check_chains, auto="clip", order=540)
