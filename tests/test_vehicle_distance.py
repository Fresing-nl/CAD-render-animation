"""1048a – distance shapes are made from the exact near shape that goes into the file."""

SECS = 35      # until a run has recorded it (task 1022)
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
    scene.render.resolution_x = 1920
    scene.render.resolution_percentage = 100
    cam.data.lens = 35
    for frame, x in ((1, 180), (2, 15), (3, 400)):
        cam.location.x = x
        cam.keyframe_insert("location", frame=frame)

    def mesh(name):
        return bpy.data.objects.new(name, bpy.data.meshes.new(name))

    near, light, far, distant = map(mesh, ("near", "light", "far", "distant"))
    for shape in (near, light, far, distant):
        shape.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        shape[B.SHAPE] = "sample"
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
        dg = bpy.context.evaluated_depsgraph_get()
        visible = {(i.parent.original, i.object.original) for i in dg.object_instances
                   if i.is_instance and B.SHAPE in i.object.original}
        assert visible == {(a, near), (b, distant)}
    B.set_level(b, "LIGHT")
    distance.clear(scene)
    assert shown(a) == shown(b) == 0 and shown(b, "Level") == 2
    B.set_level(b)
    # A pre-existing library may have only the three original shapes.
    B._show(b, near, light, far)
    distance.bake(scene, 3)
    assert shown(b) == 0 and shown(b, "Light to") == 120
    B.set_level(b, "DISTANT")
    assert shown(b, "Level") == 1
    B.set_level(b)
    B._show(b, near, light, far, distant)
    scene.render.resolution_x = 3840
    scene.render.resolution_percentage = 100
    distance.bake(scene, 3)
    assert shown(b) == 1
    scene.render.resolution_x = 1920
    cam.data.lens = 200
    distance.bake(scene, 3)
    assert shown(b) == 1
    cam.data.lens = 35
    # Moving vehicles and their parents require evaluated transforms.
    for f, y in ((1, 100), (2, 0), (3, 150)):
        b.location.y = y
        b.keyframe_insert("location", frame=f)
    distance.bake(scene, 3)
    assert shown(b) == 1 and scene.frame_current == 1
    bpy.ops.wm.read_factory_settings(use_empty=True)


def test_long_panel_and_narrow_tab_cannot_disappear():
    from fresing_render.core.vehicles import thin
    for length in (.2, 1.):
        V = np.array([[0, 0, 0], [.002, 0, 0], [0, length, 0], [-.1, 0, 0], [0, -.1, 0]])
        T = np.array([[0, 1, 2], [0, 3, 4]])
        a = dict(V=V, T=T, N=np.tile([0, 0, 1.], (5, 1)), lamp=np.zeros(2, int), mat=np.array([0, 1]))
        b = thin.fewer(a)
        np.testing.assert_array_equal(b["V"][b["T"]], V[T])


def test_distant_boat_keeps_parts_and_attachment(tmp_path):
    import fresing_render
    from fresing_render.blender import boats, vehicle_distance
    from fresing_render.core.boats import spec as ships

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    old, boats.FOLDER[0] = boats.FOLDER[0], str(tmp_path)
    try:
        scene = bpy.context.scene
        camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        scene.collection.objects.link(camera)
        scene.camera = camera
        camera.location.x = 400
        d = ships.design("rib_console")
        root = boats.add(scene, ships.new(d.kind, design=d.id), lights=False)
        parts = {o[boats.PART]: o for o in boats._own(root)[0]}
        attached = bpy.data.objects.new("Attachment", None)
        scene.collection.objects.link(attached)
        attached.parent = parts["body"]
        scene.frame_set(1)
        vehicle_distance.bake(scene, 2)
        assert root[boats.LEVEL] == "distant"
        assert parts == {o[boats.PART]: o for o in boats._own(root)[0]}
        vehicle_distance.clear(scene)
        assert root[boats.LEVEL] == "near" and attached.parent == parts["body"]
    finally:
        boats.FOLDER[0] = old
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if mine:
            fresing_render.unregister()


def test_modular_transporter_reaches_the_road(tmp_path):
    from fresing_render.core.vehicles import assembly

    sp = spec.new("spmt", design="spmt")
    frame = spec.design_of(sp).frame
    layout = frame.layout(sp)
    w = assembly.put_together(frame.drawn(sp, False).pieces(), layout.axle_list(), layout.size(), *frame.limits, str(tmp_path))
    for level in ("near", "distant"):
        low = min(w.shapes[r.shape].data[level]["V"][:, 2].min() + r.at[2]
                  for r in w.rows["body"] if level in w.shapes[r.shape].data)
        assert abs(low) < .001
