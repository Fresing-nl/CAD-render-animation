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
