"""1048a – distance shapes are made from the exact near shape that goes into the file."""
import bpy
import numpy as np

from fresing_render.core.vehicles import bake, spec


def test_distance_shape_round_trip(tmp_path):
    sp = spec.new("van", design="van_draft")
    data = bake.cached(sp, str(tmp_path))
    near, distant = data["near"], data["distant"]
    assert 0 < len(distant["T"]) < len(near["T"])
    assert data["meta"]["names"]["near"] == data["meta"]["names"]["distant"]
    for a in (near, distant):
        assert a["T"].min() >= 0 and a["T"].max() < len(a["V"])
    for key in ("lamp", "zone", "mat"):
        assert set(distant[key]) == set(near[key])
    assert near["V"][:, 2].min() == distant["V"][:, 2].min()
    again = bake.load(str(tmp_path / bake.file_name(sp)))
    for k, v in distant.items():
        np.testing.assert_array_equal(again["distant"][k], v)


def test_movie_holds_the_closest_level_and_clear_restores_auto():
    from fresing_render.blender import vehicle_distance as distance, vehicles as B
    import json
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 35
    for frame, x in ((1, 180), (2, 15), (3, 400)):
        cam.location.x = x
        cam.keyframe_insert("location", frame=frame)

    def mesh(name):
        return bpy.data.objects.new(name, bpy.data.meshes.new(name))

    near, light, far, distant = map(mesh, ("near", "light", "far", "distant"))
    near["fr_vehicle_meta"] = json.dumps({"size": {"rear": -4., "front": 1., "height": 2., "width": 2.}})
    a, b = mesh("parked"), mesh("further")
    b.location.y = 100
    for ob in (a, b):
        scene.collection.objects.link(ob)
        ob[B.TEXT] = "{}"
        B._show(ob, near, light, far, distant)

    def shown(ob, socket="Film"):
        return B._slot(ob.modifiers[B.GROUP], socket).value

    scene.frame_set(3)
    distance.bake(scene, 3)
    assert scene.frame_current == 3
    for f in (3, 2, 1):
        scene.frame_set(f)
        assert shown(a) == 1 and shown(b) == 4
        assert shown(a, "Near") == near and shown(b, "Distant") == distant
    B.set_level(b, "LIGHT")
    distance.clear(scene)
    assert shown(a) == shown(b) == 0 and shown(b, "Level") == 2
    B.set_level(b)
    cam.data.lens = 200
    distance.bake(scene, 3)
    assert shown(b) == 1
    cam.data.lens = 35
    for f, y in ((1, 100), (2, 0), (3, 150)):
        b.location.y = y
        b.keyframe_insert("location", frame=f)
    distance.bake(scene, 3)
    assert shown(b) == 1 and scene.frame_current == 1
    bpy.ops.wm.read_factory_settings(use_empty=True)
