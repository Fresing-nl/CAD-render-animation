"""A fenced meadow behind the public test crane."""
from ..tour import LOOK, _camera, _check, _look, _shot, _update, stop, tour_set


def meadow(scene):
    from ...core import area_pieces, terrain
    from .. import maker_terrain
    scene.fresing.env_detail = "SIMPLE"
    scene.fresing.background = "SKY"
    scene.fresing.life_omit = "crow pigeon gull geese cormorant horse"
    scene.frame_end = 96
    t = terrain.Terrain.new(80, 80, 1.)
    t.add_stamp(area_pieces.Fence(points=((-16.,7.), (16.,7.), (16.,26.), (-16.,26.)),
                                  closed=True, height=1.1))
    maker_terrain.make(scene, made=t)


@tour_set("farm_animals", "Animals in the meadow", "test_crane_a.step", added="next", order=522)
def make(b):
    import bpy
    from mathutils import Vector
    _look("PRODUCT")
    meadow(b.scene)
    cam = _camera(b, "ISO", "Meadow", lens=33.)
    cam.location = (1, -14, 4)
    cam.rotation_euler = (Vector((0, 7, 1.5))-cam.location).to_track_quat("-Z","Y").to_euler()
    _update()
    bpy.ops.fresing.life()
    _shot(b, "@farm_animals")


def check(scene):
    _check("cow" in scene.fresing.life_kinds.split(), "No cow in the field")
    return "Cows in the field"


stop("farm_animals", LOOK, "farm_animals", "Animals in the meadow",
     "Move the playhead. Watch the animals in the field behind the crane and check that its outline stays clear.",
     where="5 Scene & Render > Life", since="next", check=check, order=192)
