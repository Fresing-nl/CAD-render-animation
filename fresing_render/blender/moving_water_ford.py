"""0862d – the same two fords for the tour, the PC check and the short film."""
import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import terrain, water
from ..core.vehicles import spec
from . import drive, maker_terrain, maker_water, moving_water as MW

NAME = "Two fords"
MODEL = "test_sea_box.step"


def set_up(scene):
    from . import animation, build, ground_drag, ops_track_ride, track_ride, vehicle_rig, vehicles, wading_example
    t = maker_terrain.make(scene, made=terrain.Terrain.new(50., 48., .5, centre=(0., 0.)))
    for i, y, depth, width in [(1, -8, .30, 5), (2, 8, .60, 7)]:
        outline = ((-width, y-6), (width, y-6), (width, y+6), (-width, y+6))
        water.add_body(t, water.Pond(id=f"pond {i}", outline=outline, level=-.12, depth=depth, bank=4))
    maker_water._changed(scene, t)
    maker_terrain.take_the_floor(scene)
    van = vehicles.add(scene, spec.new("van", design="van_medium"), at=(-9, -8, 0), parts=True)
    bpy.context.view_layer.update()
    vehicle_rig.set_up(scene, van, vehicles.rig(van))
    root = build.model_roots(scene)[0]
    ops_track_ride.add_test_tracks(scene, root)
    ground_drag.drag_to(scene, [root], -11., 8., ground_drag.G.UPRIGHT)
    bpy.context.view_layer.update()
    rig = track_ride.pick_frame(scene, [wading_example.named(scene, "BOX LID")])
    box = track_ride.set_up(scene, rig).top
    for top, y, start, end, speed in [(van, -8, -9, 14, 3.2), (box, 8, -11, 14, 3.2)]:
        it = drive.add(scene, top, [(start, y), (0., y), (end, y)])
        from ..core import drive_edit
        d = drive.read(it)
        if top == box:
            d.preset = "Excavator"
        d, _ = drive_edit.set_key(d, 0, drive_edit.SPEED, 0., speed)
        drive.write(scene, it, d)
        it.speed = speed
        a, b = drive.add_step(scene, it)
        a.name, a.tail, a.fps = NAME, .5, "25"
        MW.add(scene, [top])
    animation.resolve_times(a)
    return a, van, box


def camera(scene):
    from . import cameras
    cam = cameras.add_camera(scene, "FRONT", 34., "Two fords", points=np.array([(-15., -12., 0.), (15., 12., 5.)]))
    eye = Vector((17., -24., 24.))
    cam.matrix_world = Matrix.Translation(eye) @ (-eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.dof.use_dof = False
    scene.camera = cam


def check(scene):
    rt = MW.runtime(scene)
    f = rt.runoff
    if f is None or len(rt.tracks) != 2 or len(f.depth) < 6:
        raise ValueError("The water missed wheels or one of the two tracks")
    if not len(f.air) or not len(f.road) or not f.coats:
        raise ValueError("No spray, prints or wet parts at the ford")
    return "The van and both tracks cross the water and leave wet prints"
