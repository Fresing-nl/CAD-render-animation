"""Wear belongs to a place on the machine, including after it comes back out of the sea."""

SECS = 65      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core import condition as CO
from fresing_render.core import wear_areas as WA


def test_signed_sliders_and_materials():
    a = WA.area("LEVEL")
    a["delta"] = [0, .6, 0, -.8, -.1, 0]
    c = WA.adjust(CO.ready("SLIGHT"), a)
    assert c.v == pytest.approx((.42, .92, .32, 0, .40, .55))
    assert CO.amounts("ALU", c)["rust"] == 0
    assert WA.adjust(CO.NEW, a).v[1] == .6


def test_tilted_waterline_follows_the_part():
    # A post lying on its side at the lowest frame. World z is local x + 0.1.
    m = np.eye(4)
    m[:3, :3] = ((0, 0, -1), (0, 1, 0), (1, 0, 0))
    m[2, 3] = .1
    line = WA.plane(m, .35)
    assert np.allclose(line, (1, 0, 0, .25))


bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def app():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_machine(app):
    from test_condition import crane
    from fresing_render.blender import wear_areas as areas, condition
    sc, root = crane()
    obs = condition.parts_of(sc, root)
    areas.add(sc, root, "PARTS", [obs[0]])
    assert WA.ACTIVE in obs[0] and all(WA.ACTIVE not in ob for ob in obs[1:])
    condition.set_choice(sc, root, "SLIGHT")
    assert not condition.node_group().nodes.get("Area finishes only")
    condition.set_choice(sc, root, "NEW")
    for kind in ("BOX", "BALL", "LEVEL"):
        areas.add(sc, root, kind)
    stack, i = areas.read(root)
    WA.preset(stack[i], "UNDER")
    areas.save(sc, root, stack, i)
    ng = bpy.data.node_groups[condition.NUMBERS]
    assert ng.interface.items_tree.get("growth")
    assert all(WA.ACTIVE in ob for ob in obs)
    def has_scene_curves():
        return any(n.type == "ATTRIBUTE" and n.attribute_name == CO.VARY for n in ng.nodes)

    assert not has_scene_curves()
    condition.set_scene(sc, "SLIGHT")
    assert has_scene_curves()
    condition.set_scene(sc, "WORN")
    condition.set_scene(sc, None)
    assert not has_scene_curves()
    for _ in stack:
        areas.remove(sc, root)
    assert WA.LAYOUT not in ng and WA.AREAS not in root
    assert not any(condition.is_worn(ob) or WA.MARKS in ob or WA.ACTIVE in ob for ob in obs)


def test_rotation_dips_one_end_and_scan_restores_subframe(app):
    from fresing_render.blender import wear_areas as areas, surroundings
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add(size=2)
    ob = bpy.context.object
    ob.scale = (1, .05, .05)
    sea = bpy.data.objects.new("Sea", None)
    sc.collection.objects.link(sea)
    sea[surroundings.TAG] = "sea"
    sc.frame_start, sc.frame_end = 1, 3
    for i, tilt in enumerate([0., np.pi / 2, 0.], 1):
        ob.location.z = .3 if i == 2 else .2
        ob.rotation_euler.y = tilt
        ob.keyframe_insert("location", frame=i)
        ob.keyframe_insert("rotation_euler", frame=i)
    sc.frame_set(1, subframe=.25)
    marks = areas.scan(sc, [ob])[ob]
    assert sc.frame_current == 1 and sc.frame_subframe == pytest.approx(.25)
    assert max(line[3] - line[0] for line in marks) == pytest.approx(.7)
    assert max(line[3] + line[0] for line in marks) < 0


def test_controls_and_model_update(app, tmp_path):
    from test_condition import crane
    from test_wear_0921a import CRANE_B, pick
    from fresing_render.blender import build, copy, condition, wear_areas as areas
    sc, root = crane()
    part = next(ob for ob in build.iter_parts(sc) if ob.get(build.PROP_NAME) == "BOOM")
    pick(part)
    op = bpy.ops.fresing.wear_area
    assert op(action="PARTS") == {"FINISHED"}
    assert op(action="LEVEL") == {"FINISHED"}
    s = sc.fresing
    s.wear_area_soft = 4.
    s.wear_area_rust = -37.
    a = areas.active(root)
    assert a["soft"] == pytest.approx(.04) and a["delta"][1] == pytest.approx(-.37)
    assert op(action="UP") == {"FINISHED"}
    stack, i = areas.read(root)
    assert stack[0] == a and i == 0
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    root = build.model_roots(sc)[0]
    part = next(ob for ob in build.iter_parts(sc) if ob.get(build.PROP_NAME) == "BOOM")
    assert areas.read(root)[0] == stack and stack[1]["id"] in part[WA.MARKS]
    assert all(WA.ACTIVE in ob for ob in condition.parts_of(sc, root))
    copy.paste(sc, [root])
    bpy.context.view_layer.update()
    other = next(r for r in build.model_roots(sc) if r != root)
    assert areas.read(other)[0] == stack
    areas.remove(sc, other)
    assert len(areas.read(other)[0]) == 1 and areas.read(root)[0] == stack
    path = str(tmp_path / "area.blend")
    name = root.name
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc, root = bpy.context.scene, bpy.data.objects[name]
    assert areas.read(root)[0] == stack
    assert WA.LAYOUT in bpy.data.node_groups[condition.NUMBERS]
    bpy.context.preferences.edit.use_global_undo = True
    bpy.ops.ed.undo_push(message="With areas")
    areas.remove(sc, root)
    bpy.ops.ed.undo_push(message="Remove one area")
    assert len(areas.read(root)[0]) == 1
    bpy.ops.ed.undo()
    assert areas.read(bpy.data.objects[name])[0] == stack


def test_masks_on_one_flat_face_and_in_a_render_copy(app, tmp_path):
    """Read the actual shader as light so the assertions do not depend on paint, shadows or random chips."""
    from mathutils import Vector
    from test_wear_0921a import shot
    from fresing_render.blender import build, condition, materials, wear_areas as areas
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.object.empty_add()
    root = bpy.context.object
    root[build.PROP_ROOT], root[build.PROP_KIND] = True, "assembly"
    bpy.ops.mesh.primitive_cube_add(size=2)
    ob = bpy.context.object
    ob[build.PROP_KIND], ob.parent = "part", root
    mat = materials.ensure_material("Sample", "paint_satin", "RAL 5015")
    ob.data.materials.append(mat)
    condition.set_choice(sc, root, "SLIGHT")
    nt = mat.node_tree
    b = materials._Nodes(nt)
    rgb = b.node("ShaderNodeCombineXYZ")
    amounts = condition.numbers(b)
    for i, key in enumerate(("rust", "fade", "dust")):
        b.put(rgb.inputs[i], amounts[key])
    output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    b.put(output.inputs[0], rgb.outputs[0])
    bpy.ops.object.camera_add(location=(0, -4, 0), rotation=Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler())
    sc.camera = bpy.context.object
    sc.camera.data.type, sc.camera.data.ortho_scale = "ORTHO", 2.
    sc.view_settings.view_transform = "Raw"
    sc.render.dither_intensity = 0.
    bpy.context.view_layer.update()

    def pixels(name):
        return shot(tmp_path, name).reshape(120, 160, 3)

    base = pixels("plain")
    stack = [WA.area(k) for k in ("LEVEL", "BOX", "BALL")]
    for a in stack:
        a.update(centre=[0, -1, 0], soft=0., ragged=0., delta=[0.] * 6)
    stack[0]["delta"][1] = .65
    stack[1]["delta"][2] = .65
    stack[1]["size"] = [.8, .5, .8]
    stack[2]["delta"][1] = -.6
    stack[2]["radius"] = .2
    areas.save(sc, root, stack, 2)
    pic = pixels("areas")
    assert pic[15, 80, 0] > base[15, 80, 0] + .1     # below
    assert np.allclose(pic[105, 80], base[105, 80], atol=.005)
    assert pic[55, 80, 0] < .01 and pic[55, 80, 1] > base[55, 80, 1] + .1  # ball wins inside box
    assert pic[55, 105, 0] > base[55, 105, 0] + .1
    assert np.allclose(pic[:, :, 2], base[:, :, 2], atol=.005)
    path = str(tmp_path / "queued.blend")
    from fresing_render.blender import queue
    queue.save_copy(sc, path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    root = build.model_roots(sc)[0]
    assert np.array_equal(pic, pixels("opened"))
    areas.save(sc, root, stack[::-1], 0)
    assert pixels("reordered")[55, 80, 0] > .3
    condition.show(sc, False)
    assert not pixels("hidden")[60, 80].any()
    condition.show(sc, True)
    for a in stack:
        a["delta"] = [0.] * 6
    areas.save(sc, root, stack, 0)
    assert np.array_equal(base, pixels("zero"))

    # An already rusty surface must keep its original bump outside the patch too.
    mat = next(o for o in condition.parts_of(sc, root)).data.materials[0]
    nt = mat.node_tree
    b = materials._Nodes(nt)
    output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    normal = nt.nodes[condition.NODE].outputs["Normal"]
    b.put(output.inputs[0], b.vmath("ADD", normal, (.5, .5, .5)))
    condition.set_choice(sc, root, "WORN")
    old = pixels("old")
    stack[0]["delta"][1] = -1.
    areas.save(sc, root, stack, 0)
    rubbed = pixels("rubbed")
    assert np.array_equal(old[65:], rubbed[65:])
    assert np.any(old[:55] != rubbed[:55])


def test_panel_and_placement_outlines(app):
    from types import SimpleNamespace
    from test_condition import crane
    from test_wear_0921a import pick
    from fresing_render.blender import condition, ui, ui_wear_areas as panel, wear_areas as areas
    sc, root = crane()
    pick(condition.parts_of(sc, root)[0])
    props, buttons = [], []

    class Layout:
        def prop(self, owner, key, **kw):
            props.append((key, getattr(owner, key)))

        def operator(self, button, **kw):
            buttons.append(button)
            return SimpleNamespace()

        def __getattr__(self, _name):
            return lambda *args, **kw: self

    ui.fold_set("fr_wear_areas", True)
    try:
        for kind, count in (("LEVEL", 8), ("BOX", 24), ("BALL", 288)):
            a = WA.area(kind)
            assert len(panel._outline(a, (-1, -1, 0), (1, 1, 1))) == count
            areas.save(sc, root, [a], 0)
            props.clear()
            panel.draw(Layout(), bpy.context)
            assert {k for k, _ in props} >= {"wear_area_" + k for k in CO.SLIDERS}
            assert "fresing.wear_place" in buttons
        WA.set_age(a, .60)
        areas.save(sc, root, [a], 0)
        for opened in (False, True):
            props.clear()
            ui.fold_set("fr_wear_finishes", opened)
            panel.draw(Layout(), bpy.context)
            keys = {k for k, _ in props}
            assert "wear_area_age" in keys
            assert {k for k in WA.FINISHES if "wear_area_" + k in keys} == (set(WA.FINISHES) if opened else set())
            assert ("wear_area_rust" in keys) == opened
    finally:
        ui.fold_set("fr_wear_finishes", False)
        ui.fold_set("fr_wear_areas", False)


def test_age_and_individual_finishes():
    a = WA.area("PARTS")
    ordered = []
    for percent in range(101):
        WA.set_age(a, percent / 100)
        row = WA.finish_values(a)
        assert len(row) == 12 and all(0 <= v <= 1 for v in row.values())
        if not percent:
            assert not WA.signature(0, a)
        ordered.append(row)
    starts = [next(i for i, row in enumerate(ordered) if row[k]) for k in ("chips", "oxide", "blisters", "pits")]
    assert starts == sorted(set(starts))
    assert not ordered[-1]["saltline"] and not ordered[-1]["slime"]
    sea = WA.area("SEA")
    WA.set_age(sea, 1.)
    assert WA.finish_values(sea)["slime"] > 0
    WA.set_age(a, 0)
    WA.set_finish(a, "pits", .75)
    assert sum(WA.finish_values(a).values()) == .75
    assert WA.groups(WA.signature(0, a)) == [["pits"]]
    WA.preset(a, "WALK")
    assert not any(WA.finish_values(a).values())


def test_age_vectors_and_water_channels():
    a = WA.area("SEA")
    WA.set_age(a, .85)
    sig = WA.signature(0, a)
    mark = [(0., 0., 1., .42)]
    assert WA.vectors(sig, a, np.eye(4), None, "STEEL", CO.NEW, 0.) == {}
    vectors = WA.vectors(sig, a, np.eye(4), mark, "STEEL", CO.NEW, 0.)
    assert vectors[WA.PREFIX + sig + "rim"][0] == .42
    channels = {k: v for j, keys in enumerate(WA.groups(sig))
                for k, v in zip(keys, vectors[WA.PREFIX + sig + str(j)])}
    assert channels == WA.finish_values(a)


def test_more_changes_only_the_chosen_patch(app, tmp_path):
    """Read the actual colour, bypassing lamps. The cube has no UV map or named faces."""
    from mathutils import Vector
    from test_wear_0921a import shot, pick
    from fresing_render.blender import build, condition, materials, wear_areas as areas
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.object.empty_add()
    root = bpy.context.object
    root[build.PROP_ROOT], root[build.PROP_KIND] = True, "assembly"
    bpy.ops.mesh.primitive_cube_add(size=.3)
    ob = bpy.context.object
    ob[build.PROP_KIND], ob.parent = "part", root
    ob.data.uv_layers.remove(ob.data.uv_layers[0])
    bpy.ops.object.camera_add(location=(0, -1, 0), rotation=Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler())
    sc.camera = bpy.context.object
    sc.camera.data.type, sc.camera.data.ortho_scale = "ORTHO", .28
    sc.view_settings.view_transform = "Raw"
    sc.render.dither_intensity = 0.
    pick(ob)
    bpy.context.view_layer.update()
    paint = materials.ensure_material("Sample", "paint_satin", "RAL 5015")
    ob.data.materials.append(paint)
    assert bpy.ops.fresing.wear_area(action="LEVEL") == {"FINISHED"}
    s = sc.fresing
    s.wear_area_soft = s.wear_area_ragged = s.wear_area_z = 0.
    assert s.wear_area_age == pytest.approx(52.)
    assert condition.node_group().nodes.get("Area finishes only")
    s.wear_area_age = 89.
    assert s.wear_area_pits > 0
    s.wear_area_age = 0.
    assert WA.ACTIVE not in ob
    s.wear_area_oxide = 100.
    s.wear_area_z = .05
    s.wear_area_z = 0.
    assert sum(WA.finish_values(areas.active(root)).values()) == 1.
    for mid in ("paint_satin", "steel_raw", "stainless_brushed", "aluminium_machined", "rubber_black", "chrome_rod"):
        mat = paint if mid == "paint_satin" else materials.ensure_material(mid, mid)
        ob.data.materials[0] = mat
        condition.ensure(mat)
        nt = mat.node_tree
        output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        surface = output.inputs[0].links[0].from_socket
        nt.links.new(nt.nodes[condition.NODE].outputs["Colour"], output.inputs[0])
        condition.show(sc, False)
        clean = shot(tmp_path, mid + "_clean").reshape(120, 160, 3)
        condition.show(sc, True)
        worn = shot(tmp_path, mid).reshape(120, 160, 3)
        nt.links.new(surface, output.inputs[0])
        assert np.array_equal(clean[65:], worn[65:])
        if mid in ("paint_satin", "steel_raw"):
            assert np.count_nonzero(clean[:55] != worn[:55]) > 200
        else:
            assert np.array_equal(clean, worn)
    s.wear_area_age = 100.
    assert "finish" not in areas.active(root)
    # Compare surface normals independently of the colour, lighting and the coat.
    ob.data.materials[0] = paint
    s.wear_area_age = 0.
    s.wear_area_pits = 100.
    nt = paint.node_tree
    output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    b = materials._Nodes(nt)
    b.put(output.inputs[0], b.vmath("ADD", nt.nodes[condition.NODE].outputs["Normal"], (.5, .5, .5)))
    condition.show(sc, False)
    original = shot(tmp_path, "original_normal").reshape(120, 160, 3)
    condition.show(sc, True)
    pitted = shot(tmp_path, "pitted_normal").reshape(120, 160, 3)
    assert np.array_equal(original[65:], pitted[65:])
    assert np.count_nonzero(np.abs(pitted[:55] - original[:55]) > .01) > 50
    assert bpy.ops.fresing.wear_area(action="REMOVE") == {"FINISHED"}
    assert not any(k.startswith(WA.PREFIX) for k in ob.keys())
