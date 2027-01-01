"""0860d – the actual workshop scene, with and without its fine forms."""

SECS = 99      # until a run has recorded it (task 1022)
import json

import numpy as np
import pytest

from test_workshop_things_close import C, T

SPLIT_FROM = "test_workshop_things_close"


@pytest.fixture(scope="module")
def scene():
    import bpy

    import fresing_render
    bpy.ops.wm.read_homefile(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    return bpy.context.scene


def _workshop(sc, kind, size, number):
    from fresing_render.blender import maker_workshop_things as MT
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.core import workshop_gen as G
    MW.new_from(sc, G.make(kind, size, number).ws)
    return {json.loads(o[MT.TAG])["row"]["kind"]: o for o in MT.objects(sc)}


def _camera(sc, at, to):
    import bpy
    from mathutils import Vector
    cam = sc.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.location, cam.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    bpy.context.view_layer.update()


def _shown(name):
    import bpy
    from fresing_render.blender import close_mesh, maker_workshop_things as MT
    out = []
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.object.type != "MESH":
            continue
        me = i.object.data
        # 0918 realises small sets of forms in the viewport for Convert to Mesh.
        if (i.is_instance and me.name.startswith(name)
                or name == "FR close-up workshop_thing" and not i.is_instance
                and MT.TAG in i.object and close_mesh.PIECE in me.attributes):
            out.append(tuple(i.matrix_world.translation))
    return out


def test_a_picture_near_a_bench_shows_it_and_takes_it_out_again(scene):
    import bpy

    from fresing_render.blender import close_up
    ob = _workshop(scene, "small", "M", 3)["workbench"]
    was = {len(getattr(bpy.data, k)) for k in ("meshes",)}, len(bpy.data.materials)
    x, y, _z = ob.location
    _camera(scene, (x, y - 1.6, 1.6), (x, y, 0.95))
    assert close_up.still(scene, (1920, 1080), in_view=True) >= 1
    got = _shown("FR close-up workshop_thing")
    assert len(got) == 1 and np.abs(np.array(got[0]) - ob.matrix_world.translation).max() < 1e-4
    close_up.drop()
    assert ({len(bpy.data.meshes)}, len(bpy.data.materials)) == was
    _camera(scene, (x, y - 40, 1.6), (x, y, 0.95))
    assert close_up.still(scene, (1920, 1080), in_view=True) == 0
    close_up.drop()


def test_a_racks_steel_and_single_pallets(scene):
    """Near one end of a rack: its steel once, the pallets there close up, the others as they were – none twice, none gone."""
    from fresing_render.blender import close_up
    ob = _workshop(scene, "warehouse", "S", 5)["racking"]
    # Read the new workshop after Blender has evaluated it and before any swap.
    import bpy
    bpy.context.view_layer.update()
    all_ = len(_shown("FR goods"))
    x, y, _z = ob.location
    x0 = x - ob.dimensions.x / 2
    _camera(scene, (x0 - 0.3, y - 3.0, 1.6), (x0 + 1.2, y - 0.8, 1.2))
    assert close_up.still(scene, (1920, 1080), in_view=True) >= 3
    near, rest = len(_shown("FR close-up workshop_goods")), len(_shown("FR goods"))
    assert near >= 2 and near + rest == all_
    assert len(_shown("FR close-up workshop_thing")) >= 1
    close_up.drop()
    assert len(_shown("FR goods")) == all_


def test_a_colour_of_the_users_own_keeps_it_as_it_is(scene):
    import bpy

    from fresing_render.blender import close_up
    ob = _workshop(scene, "small", "M", 3)["workbench"]
    ob.material_slots[0].link = "OBJECT"
    ob.material_slots[0].material = bpy.data.materials.new("mine")
    x, y, _z = ob.location
    _camera(scene, (x, y - 1.6, 1.6), (x, y, 0.95))
    close_up.still(scene, (1920, 1080), in_view=True)
    assert ob.modifiers.get(close_up.MODIFIER) is None
    close_up.drop()


def test_how_worn_is_never_in_a_look():
    """Every look, near and close, reads the six numbers from one group on the host."""

    from fresing_render.blender import close_mesh as CM
    from fresing_render.blender import maker_workshop_things as MT
    none = {"glow", "film", "weld"}                                  # a screen, stretch film, a weld: they have no wear
    from fresing_render.blender import condition
    ng = CM.wear_group()
    keys = [*T.MATS, *C.MATS]
    mats = [MT.close_material(k) for k in keys if C.spec(k)[0] not in none]
    mats += [MT.material(k) for k in T.MATS if T.MATS[k][0] in ("paint", "metal", "wood", "plain")]
    for m in mats:
        g = [n for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree == ng]
        assert g and any(o.links for n in g for o in n.outputs), m.name
    reader, = [n for n in ng.nodes if n.type == "GROUP" and n.node_tree.name == condition.NUMBERS]
    assert {o.name for o in reader.outputs if o.is_linked} == {"edge", "rust", "fade", "dirt", "dust", "grease"}
    assert all(ng.nodes.get(k) is None for k in T.WEAR_KEYS)
    MT.close_material("bench_top")
    assert CM.wear_group() == ng


def _socket_at_new(sock, zero, seen):
    """Upper bound of a number at NEW: 0 when every way to it goes through one of the six numbers."""
    if not sock.is_linked:
        v = sock.default_value
        return abs(v) if isinstance(v, float) else 1.0
    n, out = sock.links[0].from_node, sock.links[0].from_socket
    if n.type == "GROUP":
        return 0.0
    if n.type == "MATH" and n.operation in ("MULTIPLY", "ADD", "MAXIMUM", "SUBTRACT"):
        a, b = (_socket_at_new(n.inputs[i], zero, seen) for i in (0, 1))
        return a * b if n.operation == "MULTIPLY" else a + b
    if n.type == "MAP_RANGE" and out.name == "Result":
        x = _socket_at_new(n.inputs["Value"], zero, seen)
        if x == 0.0 and not n.inputs["From Min"].is_linked and n.inputs["From Min"].default_value == 0.0:
            return _socket_at_new(n.inputs["To Min"], zero, seen)
        return 1.0
    return 1.0


def test_new_paint_has_no_dirt_dust_or_chips():
    """On brand new paint every colour laid over the paint itself has a share of exactly 0."""
    from fresing_render.blender import maker_workshop_things as MT
    for key in ("steel_red", "skip", "box_blue", "bench_top", "zinc", "bare_steel"):
        nt = MT.close_material(key).node_tree
        own = {"bench_top": 2}.get(key, 0)                           # (its year rings; the two colours a drip can have)
        laid = [n for n in nt.nodes if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MIX" and _socket_at_new(n.inputs[0], None, None) > 0]
        assert len(laid) <= own, (key, [n.name for n in laid])


def test_reusing_a_workshop_row_cannot_put_a_load_on_every_vertex(scene):
    import bpy
    from fresing_render.blender import close_up, maker_workshop_things as MT, props_scale as PS

    def mesh(kind):
        length, depth, height = T.KINDS[kind].size
        return MT.mesh_for(dict(kind=kind, length=length, depth=depth, height=height, levels=2), 0)

    ob = bpy.data.objects.new("one row", mesh("desk"))
    scene.collection.objects.link(ob)
    MT.ensure_modifiers(ob, scene)
    assert PS.MODIFIER in ob.modifiers
    assert close_up.show([(ob, MT.close_things(ob))], in_view=True)
    ob.data = mesh("racking")
    MT.ensure_modifiers(ob, scene)
    assert MT.GOODS_MOD in ob.modifiers
    assert PS.MODIFIER not in ob.modifiers and close_up.MODIFIER not in ob.modifiers
    ob.data = mesh("desk")
    MT.ensure_modifiers(ob, scene)
    assert PS.MODIFIER in ob.modifiers and MT.GOODS_MOD not in ob.modifiers
