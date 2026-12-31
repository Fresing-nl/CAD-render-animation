"""1017l · Cabinet of finishes, piece contract and the actual render graphs."""

SECS = 37      # until a run has recorded it (task 1022)
import json

import bpy
import pytest

from fresing_render.core.vehicles import looks
from fresing_render.core.vehicles.looks import cab_materials as cab, cab_surface
from fresing_render.blender.lamps import _N


def test_catalogue():
    assert len(cab.BOOK) >= 40
    assert set(cab.BOOK) <= set(looks.KEYS)
    assert len({m.grain for m in cab.BOOK.values() if m.family == "plastic"}) >= 4
    assert len({m.kind for m in cab.BOOK.values() if m.family == "cloth"}) >= 6
    assert len({m.kind for m in cab.BOOK.values() if m.family == "wood" and m.coat > .5}) >= 6
    assert len({m.kind for m in cab.BOOK.values() if m.family == "wood" and m.coat < .5}) >= 6


def test_choices_round_trip_by_key():
    seat = cab.Piece(("leather", "cloth"), "cab_twill")
    assert seat.read({}) == (cab.Choice("cab_twill"), "")
    selected = cab.Choice("cab_grained", "diamonds", ("#654321", "#ABCDEF", "#FFEEEE"), 4.5)
    saved = json.dumps(seat.write(selected))
    assert len(saved) < 120 and seat.read(json.loads(saved)) == (selected, "")
    assert seat.write(cab.Choice("cab_twill")) == {}
    for bad in ([], 9, {"m": []}, {"m": "cab_oak"}, {"p": {}}, {"p": "dots"}, {"c": "#223344"},
                {"c": ["oops"]}, {"c": ["#112233"]*4}, {"s": float("nan")}, {"s": True}, {"s": 0}):
        choice, warning = seat.read(bad)
        assert choice == cab.Choice("cab_twill") and warning
    with pytest.raises(ValueError):
        cab.Piece(("wood",), "cab_twill")


def test_every_shader_builds_without_pictures():
    images = set(bpy.data.images)
    material = bpy.data.materials.new("1017l test")
    try:
        tree = material.node_tree
        for key in cab.BOOK:
            tree.nodes.clear()
            shader = cab_surface.shader(_N(tree), cab.Choice(key))
            assert shader.node.inputs["Normal"].is_linked
            assert shader.node.inputs["Roughness"].is_linked
            assert {n.attribute_name for n in tree.nodes if n.type == "ATTRIBUTE"} == {
                "rest", "cab_touch", "fr_v_r", "fr_v_e1", "fr_v_e2"}
            assert all(n.type != "TEX_IMAGE" for n in tree.nodes)
        assert set(bpy.data.images) == images
    finally:
        bpy.data.materials.remove(material)


def test_vehicle_sliders_act_at_contact_and_leave_the_other_half_alone(tmp_path):
    """Read roughness directly through emission. No lamp, denoiser or display transform."""
    import addon_utils
    import numpy as np
    from fresing_render.core.vehicles import paint, spec

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    camera.location.z = 2.
    camera.data.type, camera.data.ortho_scale = "ORTHO", 2.
    scene.collection.objects.link(camera)
    scene.camera = camera
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 1, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 16, 8, 100
    r.image_settings.file_format, r.image_settings.color_depth = "OPEN_EXR", "32"
    r.filepath = str(tmp_path / "rough.exr")

    mesh = bpy.data.meshes.new("Two patches")
    mesh.from_pydata([(x, y, 0) for start in (-1, 0)
                      for x, y in ((start, -1), (start+1, -1), (start+1, 1), (start, 1))],
                     [], [(0, 1, 2, 3), (4, 5, 6, 7)])
    mesh.attributes.new("cab_touch", "FLOAT", "POINT").data.foreach_set("value", [0.]*4 + [1.]*4)
    patch = bpy.data.objects.new("Grip", mesh)
    scene.collection.objects.link(patch)
    mat = bpy.data.materials.new("Grain")
    mesh.materials.append(mat)
    mat.node_tree.nodes.clear()
    b = _N(mat.node_tree)
    shader = cab_surface.shader(b, cab.Choice("cab_grained"))
    emission = b.new("ShaderNodeEmission")
    b.put(emission.inputs[0], shader.node.inputs["Roughness"].links[0].from_socket)
    b.put(b.new("ShaderNodeOutputMaterial").inputs[0], emission.outputs[0])
    truck = spec.new("truck", design="truck_long_round", seed=3)

    def picture(dirt=0., **settings):
        numbers = paint.numbers({**truck, "paint": settings, "dirt": dirt})
        for key in ("r", "e1", "e2"):
            patch["fr_v_" + key] = numbers[key]
        patch.update_tag()
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(r.filepath)
        result = np.array(image.pixels[:]).reshape(8, 16, 4)[2:6, :, 0]
        bpy.data.images.remove(image)
        return result[:, 2:6].mean(), result[:, 10:14].mean()

    clean = picture()
    assert clean == pytest.approx((.45, .45), abs=.001)
    rubbed = picture(wear="faded", wear_cab=1.)
    # Faded also adds mud. Only the touched side should become shinier.
    assert rubbed[0] >= clean[0] - .001 and rubbed[1] < clean[1] - .04
    dusty = picture(dirt=1.)
    assert dusty[0] > dusty[1] > clean[1] + .02
    assert picture(1., wear="muddy", wear_cab=0.) == pytest.approx(clean, abs=.001)


def test_cut_returns_and_two_grips():
    import numpy as np
    from fresing_render.core.vehicles import kit

    part = kit.rbox("FASCIA", "cab_ash", (.045, .34, .18), r=.012, seg=4)
    for axes in ((1, 2, 0), (1, 0, 2)):
        a, b, c = cab_surface.cuts(part, axes).transpose(1, 0, 2)
        assert np.all(np.abs(np.cross(b-a, c-a)[:, 2]) > 1e-10)
    grip = ((0, .2, 0), (.09, .04, .09))
    points = np.array([[0, .2, 0], [0, -.2, 0], [0, 0, .2]])
    weight = cab_surface.touch(points, grip, ((0, -.2, 0), grip[1]))
    assert np.allclose(weight, (1., 1., 0.))
    with pytest.raises(ValueError):
        cab_surface.touch(points, ((0, .2, 0), (0, 1, 1)))


def test_all_finishes_and_patterns_keep_the_same_selection():
    piece = cab.Piece(cab.FAMILIES, "cab_twill")
    for key, finish in cab.BOOK.items():
        for pattern in ("plain", *cab.SEWN):
            choice = cab.Choice(key, pattern, ("#001122", "#112233"), 2.)
            if pattern != "plain" and finish.family not in cab.SOFT:
                with pytest.raises(ValueError):
                    piece.write(choice)
            else:
                assert piece.read(json.loads(json.dumps(piece.write(choice)))) == (choice, "")
                assert choice.palette() == tuple(map(cab.linear, (*choice.colours, finish.colours[2])))


def test_different_veneer_cuts_keep_one_figure_through_the_coat():
    import numpy as np
    from fresing_render.core.vehicles import kit

    def cut(name, material):
        return cab_surface.cuts(kit.rbox(name, material, (.025, .48, .16), r=.01, seg=4))

    first = cut("LEFT", "cab_oak")
    second = cut("RIGHT", "cab_oak")
    assert not np.array_equal(first, second)
    assert np.allclose(first, cut("LEFT", "cab_oak_lacquered"))
    # Moving the cut along the log must not stretch any triangle or change its width.
    assert np.allclose(np.diff(first, axis=1), np.diff(second, axis=1), atol=1e-6)
    assert np.array_equal(cut("LEFT", "cab_plain"), cut("RIGHT", "cab_plain"))


def test_lacquer_has_a_continuous_surface_above_the_grain():
    mat = bpy.data.materials.new("Cabinet")
    try:
        for key, finish in cab.BOOK.items():
            if finish.family == "wood":
                mat.node_tree.nodes.clear()
                coat = cab_surface.shader(_N(mat.node_tree), cab.Choice(key), footprint=.04).node
                assert coat.inputs["Coat Normal"].is_linked == bool(finish.coat)
                assert coat.inputs["Normal"].links[0].from_node.type == "BUMP"
    finally:
        bpy.data.materials.remove(mat)


def test_fine_cut_preserves_the_original_distance_colours(tmp_path):
    """Read the actual dye at 10 cm and 3 m, independently of lights or display."""
    import addon_utils
    import numpy as np

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 2, False
    s.render.image_settings.file_format, s.render.image_settings.color_depth = "OPEN_EXR", "32"
    s.render.filepath = str(tmp_path / "cuts.exr")
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    s.collection.objects.link(camera)
    s.camera = camera
    camera.data.type, camera.data.ortho_scale = "ORTHO", .024
    camera.data.clip_start = .001
    keys = [k for k, m in cab.BOOK.items() if m.family == "wood" or m.kind in cab.FIBRES or k == "cab_grip"]
    assert len(keys) == 19
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 480, 12 * len(keys), 100
    expected = []
    for i, key in enumerate(keys):
        y = (i - len(keys)/2)*.0006
        mesh = bpy.data.meshes.new(key)
        coords = [(x, v, 0) for x, v in ((-.012, y), (.012, y), (.012, y+.0006), (-.012, y+.0006))]
        mesh.from_pydata(coords, [], [(0, 1, 2, 3)])
        mesh.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(coords, "f").ravel())
        s.collection.objects.link(bpy.data.objects.new(key, mesh))
        mat = bpy.data.materials.new(key)
        mesh.materials.append(mat)
        mat.node_tree.nodes.clear()
        b = _N(mat.node_tree)
        shader = cab_surface.shader(b, cab.Choice(key, colours=("#000000", "#FFFFFF")), footprint=.05)
        emission = b.new("ShaderNodeEmission")
        b.put(emission.inputs[0], shader.node.inputs["Base Color"].links[0].from_socket)
        b.put(b.new("ShaderNodeOutputMaterial").inputs[0], emission.outputs[0])
        expected.append(.464375 if cab.BOOK[key].family == "wood" else .275 if key == "cab_grip" else .5)

    def dye(distance):
        camera.location.z = distance
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(s.render.filepath)
        result = np.array(im.pixels[:]).reshape(len(keys), 12, 480, 4)[:, 2:-2, 2:-2, 0]
        bpy.data.images.remove(im)
        return result

    near = dye(.1)
    assert np.all(near.std(axis=(1, 2)) > .025)
    # The diamond field repeats every 28 pixels (1.4 mm), unlike random grain.
    grip = near[keys.index("cab_grip")]
    assert np.mean(abs(grip[:, :-28]-grip[:, 28:])) < np.mean(abs(grip[:, :-28]-grip[:, 21:-7])) * .35
    assert np.allclose(dye(3.1), np.array(expected)[:, None, None], atol=.002)
