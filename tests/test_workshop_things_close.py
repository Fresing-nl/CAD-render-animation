"""The Close-up forms of the things in a workshop (task 0860d round 2; the rule: tasks/0918-close-up-for-what-stands-beside.md)."""

from __future__ import annotations

import json

import numpy as np
import pytest

from fresing_render.core import workshop_things as T
from fresing_render.core import workshop_things_close as C

LARGE = {"racking", "steel_rack", "bin", "workbench"}      # a bench with its vice, tools and drawers, a skip full of swarf: many things in one
KINDS = [k for k in T.KINDS if k != "trolley"]             # (the trolley's is the library prop's: core/close_trolley.py)


def _of(kind, look=0, **k):
    return C.form(kind, look, levels=2 if kind == "racking" else 0, **k)


def _near_box(kind, look):
    from fresing_render.blender import surroundings as sur
    m = sur._Mesh()
    shapes = T.shapes(kind, look, *T.KINDS[kind].size, True, 2 if kind == "racking" else 0)
    index = {k: i for i, k in enumerate(sorted({s.mat for s in shapes}))}
    for s in shapes:
        m.shape(s, index[s.mat])
    v = np.concatenate(m.verts)
    return v.min(0), v.max(0)


@pytest.mark.parametrize("kind", KINDS)
def test_same_size_and_place_as_the_near_form(kind):
    """The switch of the level must not make a thing jump, grow or shrink."""
    for look in range(min(3, T.KINDS[kind].looks)):
        lo, hi = _near_box(kind, look)
        p = _of(kind, look).arrays()["points"]
        assert np.abs(p.min(0) - lo).max() < 0.045, (look, p.min(0), lo)
        room = (0.045, 0.045, 0.08 if kind == "bin" else 0.045)          # (loose swarf and card on a heap)
        assert (np.abs(p.max(0) - hi) < room).all(), (look, p.max(0), hi)


@pytest.mark.parametrize("kind", KINDS)
def test_drawn_whole(kind):
    """Its budget of triangles, no broken number, every normal to its face's side, every material known."""
    f = _of(kind, 1 % T.KINDS[kind].looks)
    assert 8_000 < f.triangles() <= (250_000 if kind in LARGE else 125_000)
    _sound(f)


def _sound(f):
    a = f.arrays()
    p, n = a["points"], a["normals"]
    assert np.isfinite(p).all() and np.isfinite(n).all()
    assert [k for k in a["names"] if C.spec(k) is None] == []
    for q in a["faces"]:
        c = p[q]
        side = sum(np.cross(c[:, i] - c[:, 0], c[:, i + 1] - c[:, 0]) for i in range(1, q.shape[1] - 1))
        assert (np.einsum("ij,ij->i", side, n[q].mean(1)) >= -1e-12).all()


def test_goods_on_a_pallet():
    for which in range(T.LOADS):
        f = C.load_form(which)
        _sound(f)
        p = f.arrays()["points"]
        assert f.triangles() < 160_000
        assert np.abs(p[:, 0]).max() < 0.64 and np.abs(p[:, 1]).max() < 0.44 and p[:, 2].min() > -0.012, which


def test_the_same_again_and_no_two_alike():
    a, b, c = (C.form("bin", k).arrays()["points"] for k in (0, 0, 1))
    assert np.array_equal(a, b)
    assert a.shape != c.shape or not np.allclose(a, c)


def test_asking_for_close_up_leaves_the_near_form_alone():
    before = T.shapes("workbench", 1001, 2.0, 0.76, 0.9, True)
    T.close_shapes("workbench", 1001)
    assert T.shapes("workbench", 1001, 2.0, 0.76, 0.9, True) == before
    assert not any(isinstance(s, T.Detail) for s in before)
    with pytest.raises(KeyError):
        T.close_shapes("no such thing")
    assert not T._CLOSE[0]


def test_other_sizes():
    """A longer bench, a rack of three levels: drawn at the size asked for."""
    p = C.form("workbench", 0, 2.5, 0.8, 0.95).arrays()["points"]
    assert abs(p[:, 0].max() - 1.25) < 0.04
    f = C.form("racking", 0, 5.5, T.KINDS["racking"].size[1], None, 3)
    assert abs(f.arrays()["points"][:, 0].max() - 2.75) < 0.05


# ------------------------------------------------------------------------------------------------- in Blender

@pytest.fixture(scope="module")
def scene():
    import bpy

    import fresing_render
    bpy.ops.wm.read_homefile(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    return bpy.context.scene


def _workshop(sc, kind, size, number):
    from fresing_render.blender import maker_things as MT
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
    return [tuple(i.matrix_world.translation) for i in bpy.context.evaluated_depsgraph_get().object_instances
            if i.is_instance and i.object.type == "MESH" and i.object.data.name.startswith(name)]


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
    """The rule of task 0921: every look, near and close, reads the six numbers from one group, "Nearly new" to begin with."""
    import bpy

    from fresing_render.blender import close_mesh as CM
    from fresing_render.blender import maker_things as MT
    none = {"glow", "film", "weld"}                                  # a screen, stretch film, a weld: they have no wear
    CM.set_wear("NEARLY")
    ng = bpy.data.node_groups[CM.GROUP]
    keys = [*T.MATS, *C.MATS]
    mats = [MT.close_material(k) for k in keys if C.spec(k)[0] not in none]
    mats += [MT.material(k) for k in T.MATS if T.MATS[k][0] in ("paint", "metal", "wood", "plain")]
    for m in mats:
        g = [n for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree == ng]
        assert g and any(o.links for n in g for o in n.outputs), m.name
    assert [ng.nodes[k].outputs[0].default_value for k in T.WEAR_KEYS] == pytest.approx(T.WEAR["NEARLY"])
    CM.set_wear("NEW")
    assert [ng.nodes[k].outputs[0].default_value for k in T.WEAR_KEYS] == [0.0] * 6
    assert CM.wear_group() == ng                                     # a choice stays when another look is made
    MT.close_material("bench_top")
    assert ng.nodes["paint"].outputs[0].default_value == 0.0
    CM.set_wear("NEARLY")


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
    from fresing_render.blender import maker_things as MT
    for key in ("steel_red", "skip", "box_blue", "bench_top", "zinc", "bare_steel"):
        nt = MT.close_material(key).node_tree
        own = {"bench_top": 2}.get(key, 0)                           # (its year rings; the two colours a drip can have)
        laid = [n for n in nt.nodes if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MIX" and _socket_at_new(n.inputs[0], None, None) > 0]
        assert len(laid) <= own, (key, [n.name for n in laid])

