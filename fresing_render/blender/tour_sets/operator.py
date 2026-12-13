"""Test tour set "operator": A person changes the tool – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MACH, _look, _mill_with_cnc, _shot, stop, tour_set

OPERATOR_ANIM = "A person changes the tool"


@tour_set("operator", "A person changes the tool", "test_mill_cabinet.step", added="0.2.132", changed="0.2.303",
          order=500)
def build_operator(b: Build):
    """The test mill in its enclosure (tools/make_test_mill_cabinet.py; task 0249: the larger VMC): one manual change
    from T1 to T2 done by the operator, who walks up, opens the sliding doors, swaps the tools over the trolley, closes the door and walks
    away (task 0156; the set-up is shared with the PC check: ``tc_person.set_up_test_model``)."""
    from .. import cameras, tc_person
    sc = b.scene
    _look("PRODUCT")
    a = tc_person.set_up_test_model(sc, b.file("Tour operator.ngc"))
    _mill_with_cnc(sc)                             # task 0223: the program's two cuts take the block away
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    cam = cameras.add_camera(sc, "ISO", 40.0, "Tour operator", points=tc_person.test_camera_points())
    sc.camera = cam
    a.start_shot = _shot(b, "@operator").name
    _build_screen(b)


def _build_screen(b: Build):
    """Task 0579b4: a screen on the control panel's recessed face, playing the test video; its own camera + saved scene
    (the operator's camera and start scene were saved before, so that stop shows the same as ever)."""
    import numpy as np
    from .. import cameras, screens
    sc = b.scene
    before = sc.camera
    screens.set_up_test_model(sc)
    sc.frame_set(sc.frame_start)
    mid = np.array((1.52, -0.598, 1.565))
    pts = np.array([mid + (dx, dy, dz) for dx in (-0.2, 0.2) for dy in (-0.05, 0.4) for dz in (-0.17, 0.17)])
    cam = cameras.add_camera(sc, "FRONT", 50.0, "Tour screen", points=pts)
    sc.camera = cam
    _shot(b, "@screen")
    sc.camera = before


def _check_operator(scene):
    from .. import tc_person
    return tc_person.check_test_model(scene)


stop("operator", MACH, "operator", "A person changes the tool",
     "The test mill stands in its own enclosure. Before the tool change the operator walks up, opens the two sliding "
     "doors by the left door's handle (the right door slides the other way), leans in, presses the release button "
     "with the left hand and takes the end mill out by its BT40 holder, lays it on the tool trolley, takes the ball "
     "mill, puts it in, closes the doors and walks away after the program. "
     "The hands stay on the holder and the handle; the feet do not slide; nobody walks through the machine. Each "
     "tool cuts a shallow strip into the block.",
     where="6 Animation > Run G-code program > Lines, tool changes … (Changed by: Person); 4 Motion > CNC machine > "
           "Tool changes > Person at the machine", since="0.2.132", changed="0.2.205", animation=OPERATOR_ANIM,
     at=0.45, play=True,
     check=_check_operator, auto="clip", order=1050)


def _check_screen(scene):
    from .. import screens
    return screens.check_test_model(scene)


stop("screen", MACH, "operator", "A screen plays a video",
     "The operator's control panel carries a screen in its recess, playing a made-up machine display (two round "
     "gauges, a trend line, four buttons) from the animation's start. The 12 small black and white blocks along "
     "its bottom edge are the frame number: one second into the animation (frame 26) they read 25 or 26.",
     where="5 Scene & Render > Screens (Add screen…); Fresing > Screens…", since="0.2.514", shot="Tour screen",
     check=_check_screen, order=1051)
