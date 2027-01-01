"""Test tour set "soil": Live ground (task 0861b) – its build and its stops.

An invented trencher on skids and an excavator (test_soil.step, tools/make_test_soil.py) dig in a bed of wet sand that
made itself under them (``soil_example.set_up_test``, shared with the PC check's motion.soil)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("soil", "Live ground", "test_soil.step", added="0.2.676", order=618)
def build_soil(b: Build):
    """The trencher's and the excavator's joints, their digging parts ticked, wet sand, the film "Dig and trench"."""
    from mathutils import Matrix, Vector

    from .. import joints, soil_example
    sc = b.scene
    soil_example.set_up_test(sc)
    sc.fresing.soil.kind = "WET"
    _update()
    cam = _camera(b, "ISO", "Tour view")
    look, eye = Vector((3.2, 3.0, 0.0)), Vector((13.5, -8.5, 8.0))
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    shot = _shot(b, "Tour: live ground")
    a = sc.fresing.animations[soil_example.ANIMATION]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    joints.set_value(sc.fresing.joints["Share"], soil_example.DOWN)
    joints.set_value(sc.fresing.joints["Trencher"], 1.0)
    _update()
    _shot(b, "@soil_hand")
    joints.set_value(sc.fresing.joints["Share"], 0.0)
    joints.set_value(sc.fresing.joints["Trencher"], 0.0)
    _update()


@tour_set("soil_look", "Live ground - how it looks", "test_soil.step", added="0.2.698", order=618.5)
def build_soil_look(b: Build):
    """Task 0861c: clay with ground water 0.35 m down; the trencher digs, the excavator drives and leaves its prints; dust."""
    from mathutils import Matrix, Vector

    from .. import soil_example
    sc = b.scene
    soil_example.set_up_test(sc, 6.0, drives=4.0)
    s = sc.fresing.soil
    s.kind, s.water_on, s.water, s.dust = "CLAY", True, -0.35, 60.0
    _update()
    cam = _camera(b, "ISO", "Tour view")
    look, eye = Vector((1.8, 2.4, 0.0)), Vector((-4.6, -4.4, 3.4))
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    cam.data.lens = 32.0
    shot = _shot(b, "Tour: look of the ground")
    a = sc.fresing.animations[soil_example.ANIMATION]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_look(scene):
    from .. import soil, soil_example
    keep = scene.frame_current
    try:
        soil.prepare(scene)
        scene.frame_set(scene.frame_end)
        got = soil_example.look(scene)
    finally:
        scene.frame_set(keep)
    _check(got["prints"] > 500, f"only {got['prints']} spots carry a print")
    _check(got["wet"] > 50, "no soil that came up from the water lies on the heaps")
    _check(got["crumbs"] > 300, f"only {got['crumbs']} crumbs lie on the ground")
    _check(got["puffs"] > 50 and got["thick"] > 0.05, "there is no dust")
    return f"{got['prints']} spots with a print, {got['crumbs']} crumbs, dust up to {got['thick']:.2f} 1/m"


def _check_film(scene):
    from .. import soil, soil_example
    keep = scene.frame_current
    try:
        soil.prepare(scene)
        scene.frame_set(scene.frame_end)
        got = soil_example.result(scene)
    finally:
        scene.frame_set(keep)
    _check(got["done"] == got["pictures"] > 100, f"only {got['done']} of {got['pictures']} pictures are worked out")
    _check(0.5 < got["deep"] < 1.0, f"the trench is {got['deep']:.2f} m deep, not about 0.8 m")
    _check(got["high"] > 0.1, "there is no heap beside the trench")
    _check(got["lost"] < 1e-4, f"{got['lost']:.4f} m3 of soil was lost")
    return f"trench {got['deep']:.2f} m deep, {got['out']:.1f} m3 dug, nothing lost, {got['pictures']} pictures"


def _check_hand(scene):
    from .. import soil, soil_example
    soil.refresh(scene)
    got = soil_example.result(scene)
    _check(got["deep"] > 0.4, f"the share stands only {got['deep']:.2f} m in the ground")
    _check(got["lost"] < 1e-4, f"{got['lost']:.4f} m3 of soil was lost")
    return f"the share is {got['deep']:.2f} m in the ground, {got['tiles']} pieces of ground drawn"


stop("soil", MOTION, "soil", "Live ground: two machines dig",
     "Press Build & play. The share goes down and is pulled along: it leaves an open trench with the soil heaped up beside it, "
     "the skids leave their marks. Behind it the excavator's bucket digs a hole and heaps the soil up in front of it (to lift "
     "it along, a bucket is ticked in Carries material too). A bar in the panel counts "
     "the pictures that are worked out; then the film jumps to any moment at once.",
     where=places.where("FRESING_PT_soil"), animation="Dig and trench", play=True, since="0.2.676", check=_check_film, order=989)

stop("soil_hand", MOTION, "soil", "Live ground: dig by hand",
     "Nothing is built here. Open 4 Motion > Joints, pick Trencher and drag its slider: the share digs on while you drag. "
     "Ctrl+Z puts the machine and the ground back. Smooth again takes away all you dug by hand.",
     where=places.where("FRESING_PT_soil"), since="0.2.676", check=_check_hand, order=989.5)

stop("soil_look", MOTION, "soil_look", "Live ground: how it looks",
     "Press Build & play and set the view to Rendered (Z). Clay breaks into lumps that lie on the heaps and at their foot. Under the "
     "excavator each shoe of its tracks leaves its print. Ground water stands 35 cm down: there the trench is dark and shining, and "
     "what comes up from it lies wet on the heap. Dust goes with the wind while the machines work. In the box How it looks, put "
     "Dust on 0 % and pick another Soil: dry sand, gravel and mud each look different.",
     where=places.where("FRESING_PT_soil"), animation="Dig and trench", play=True, since="0.2.698", check=_check_look, order=989.7)
