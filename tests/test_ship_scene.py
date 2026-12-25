"""A boat or ship put together from modules, in Blender (task 0890a): what stands there is what the core says, shapes are shared, and what the user did to
her – a turned crane, a thing hung on it – is still there after another choice, another level and an opened project."""
import math

import bpy
import numpy as np
import pytest
from mathutils import Matrix, Vector

from fresing_render.blender import boats as BB
from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    BB.FOLDER[0] = str(tmp_path_factory.mktemp("boats"))
    yield
    BB.FOLDER[0] = None
    if mine:                                                           # the next test file of this Blender starts clean
        fresing_render.unregister()


@pytest.fixture(autouse=True)
def scene(app):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def new(design, **own):
    sp = B.new(F._TYPES[design].kind, design=design)
    return B.change_said(sp, **own)[0] if own else sp


def parts(root):
    return {o[BB.PART]: o for o in root.children_recursive if BB.PART in o}


def points(root, inside=None):
    """Every point of her as it is drawn, in her own coordinates."""
    bpy.context.view_layer.update()
    dg, out = bpy.context.evaluated_depsgraph_get(), []
    mine = {o.name for o in parts(root).values()}
    M = np.array(root.matrix_world.inverted())
    for i in dg.object_instances:
        o, top = i.object, (i.parent or i.object)
        if o.type == "MESH" and top.name in mine:
            co = np.empty(len(o.data.vertices) * 3, "f4")
            o.data.vertices.foreach_get("co", co)
            W = M @ np.array(i.matrix_world)
            out.append(co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])
    return np.concatenate(out)


@pytest.mark.parametrize("design,level", [("container_ship", "light"), ("crane_platform", "light"), ("ctv_axe_bows", "near"), ("fast_ferry", "light")])
def test_she_stands_as_the_core_says(scene, design, level):
    sp = new(design)
    root = BB.add(scene, sp, at=(30, -20, 0), heading=.7, level=level)
    P, m = points(root), F.joined(F.FRAME.layout(sp), level, units=True)
    Q = np.concatenate([p.V for p in m.parts])
    assert len(P) and np.allclose(P.min(0), Q.min(0), atol=.01) and np.allclose(P.max(0), Q.max(0), atol=.01)
    a, b = (np.unique(np.round(q / .05).astype(int), axis=0) for q in (P, Q))
    near = {tuple(q + d) for q in b for d in np.stack(np.meshgrid(*[(-1, 0, 1)] * 3), -1).reshape(-1, 3)}
    assert sum(tuple(q) in near for q in a) > .999 * len(a)


def test_two_ships_share_their_shapes(scene):
    sp = new("container_ship")
    a = BB.add(scene, sp, level="light", lights=False)
    n = len(bpy.data.meshes)
    b = BB.add(scene, B.change(sp, paint={"scheme": "RED"}, dirt=.8), at=(0, 100, 0), level="light", lights=False)
    pa, pb = parts(a), parts(b)
    assert set(pa) == set(pb)
    solid = [k for k in pa if pa[k].type == "MESH" and not k.startswith("many ")]
    assert solid and all(pa[k].data == pb[k].data for k in solid)
    assert len(bpy.data.meshes) <= n + sum(k.startswith("many ") for k in pa) + len(solid)
    BB.remove(scene, a)
    assert points(b).size
    BB.remove(scene, b)
    assert not [m for m in bpy.data.meshes if BB.pieces.SHAPE in m] and not [o for o in bpy.data.objects if BB.pieces.SHAPE in o]


def test_what_the_user_did_stays(scene):
    root = BB.add(scene, new("heavy_lift"), at=(5, 6, 0), heading=.3, level="light", lights=False)
    from fresing_render.core.boats import bake
    move = {}
    for p in F.FRAME.layout(BB.spec(root)).pieces():
        move.update(bake.piece(p, "light")["meta"]["moves"])
    name = next(k for k in parts(root) if k in move and move[k]["how"] == "turn" and tuple(move[k]["axis"]) == (0, 0, 1) and move[k]["on"] == "body")
    ob = parts(root)[name]
    ob.matrix_basis = ob.matrix_basis @ Matrix.Rotation(math.radians(35), 4, "Z")
    hung = bpy.data.objects.new("a load", None)
    scene.collection.objects.link(hung)
    hung.parent = ob
    hung.location = (3, 0, 4)
    bpy.context.view_layer.update()
    was, load = ob.matrix_world.copy(), hung.matrix_world.copy()
    for level in ("near", "far", "light"):
        BB.set_level(scene, root, level, lights=False)
        bpy.context.view_layer.update()
        assert parts(root)[name] == ob and np.allclose(ob.matrix_world, was, atol=1e-4) and np.allclose(hung.matrix_world, load, atol=1e-4), level
    BB.change(scene, root, lights=False, length=BB.spec(root).get("length", 0) or None, draught=round(F.FRAME.layout(BB.spec(root)).draught - .4, 1))
    bpy.context.view_layer.update()
    assert parts(root)[name] == ob and hung.parent == ob
    assert math.degrees(ob.matrix_basis.to_euler().z) == pytest.approx(35, abs=.01)
    BB.change(scene, root, lights=False, cranes=[])
    bpy.context.view_layer.update()
    assert name not in parts(root) and hung.parent == root and hung.name in scene.objects


def test_a_refused_choice_leaves_her_as_she_was(scene):
    root = BB.add(scene, new("ctv_axe_bows"), level="light", lights=False)
    text, before = root[BB.TEXT], points(root)
    with pytest.raises(ValueError, match="Length"):
        BB.change(scene, root, length=900)
    assert root[BB.TEXT] == text and np.allclose(points(root), before)


def test_paint_builds_nothing(scene):
    root = BB.add(scene, new("ctv_axe_bows"), level="light", lights=False)
    have = {o.name: o.data for o in parts(root).values()}
    BB.change(scene, root, dirt=.9)
    assert {o.name: o.data for o in parts(root).values()} == have
    assert all(o[BB.WEAR] == pytest.approx(.9) for o in parts(root).values())


def test_a_saved_project_opens_the_same(scene, tmp_path):
    root = BB.add(scene, new("work_boat"), at=(1, 2, 0), level="light")
    n, P = root.name, points(root)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "a.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "a.blend"))
    root = bpy.data.objects[n]
    assert np.allclose(np.sort(points(root), 0), np.sort(P, 0), atol=1e-4)
    said = BB.change(bpy.context.scene, root, length=17.0)
    assert isinstance(said, list) and BB.spec(root)["length"] == 17.0


def test_lamps_burn_as_set(scene):
    from fresing_render.blender import lamps
    root = BB.add(scene, new("ctv_axe_bows"), level="light", lights=False)
    lamps.set_state(root, "ANCHOR", sea=True)
    BB.set_level(scene, root, "near", lights=False)
    assert lamps.state_of(root) == "ANCHOR" and lamps.carriers(root)


def test_a_design_drawn_whole_still_works(scene):
    from fresing_render.core.boats import spec as SP
    from fresing_render.core.boats.model import Model, Move
    from fresing_render.core.vehicles import kit
    from fresing_render.core.vessel_kinds import BY_KEY

    def make(sp, level):
        return Model([kit.rbox("HULL", "hull", (20, 8, 3), (0, 0, 0), 0, 0), kit.rbox("ARM", "hull", (2, .3, .3), (3, 0, 4), 0, 0, node="arm")], moves={"arm": Move((2, 0, 4))})
    SP.register_design(SP.Design("whole_boat", "Whole boat", "ctv", lambda sp: SP.Size(-10, 10, 8, 9, 1.4), make, lambda sp: BY_KEY["CTV"]))
    try:
        root = BB.add(scene, B.new("ctv", design="whole_boat"), level="light", lights=False)
        assert set(parts(root)) == {"body", "arm"} and tuple(parts(root)["arm"].location) == (2, 0, 4)
        BB.set_level(scene, root, "near", lights=False)
        BB.change(scene, root, design="ctv_large", lights=False)
        assert "arm" not in parts(root) and len(parts(root)) > 5
    finally:
        SP.unregister_design("whole_boat")


def test_what_others_hang_on_her_is_theirs(scene):
    """A landing craft on her deck, a machine on her: they keep their parts, their lamps and their place, whatever becomes of her."""
    from fresing_render.blender import lamps
    a, b = BB.add(scene, new("ctv_large"), level="light"), BB.add(scene, new("landing_craft"), at=(3, 0, 4), level="light")
    mine = bpy.data.objects.new("MY MACHINE", bpy.data.meshes.new("my mesh"))
    scene.collection.objects.link(mine)
    mine.parent, mine.location = parts(a)["body"], (1, 2, 5)
    b.parent = parts(a)["body"]
    bpy.context.view_layer.update()
    n, at = len(parts(b)), b.matrix_world.copy()
    BB.set_state(b, "ANCHOR")
    BB.change(scene, a, length=26)
    BB.set_level(scene, a, "near")
    BB.set_state(a, "UNDER_WAY")
    bpy.context.view_layer.update()
    assert len(parts(b)) == n and lamps.state_of(b) == "ANCHOR" and np.allclose(b.matrix_world, at, atol=1e-4)
    assert len([o for o in a.children if o.get(BB.PART) == "body"]) == 1
    BB.remove(scene, a)
    bpy.context.view_layer.update()
    assert mine.name in scene.objects and tuple(round(q, 3) for q in mine.matrix_world.translation) == (1, 2, 5)
    assert len(parts(b)) == n and np.allclose(b.matrix_world, at, atol=1e-4)


def test_nothing_piles_up(scene):
    root = BB.add(scene, new("service_ship"), level="light")

    def count():
        return len(bpy.data.objects), len(bpy.data.lights), len(bpy.data.meshes)
    L = BB.spec(root).get("length") or F.FRAME.layout(BB.spec(root)).length
    BB.change(scene, root, length=L + 5)
    BB.change(scene, root, length=L)
    had = count()
    for _ in range(2):
        BB.change(scene, root, length=L + 5)
        BB.change(scene, root, length=L)
    assert count() == had
    BB.remove(scene, root)
    assert not bpy.data.lights and not [m for m in bpy.data.meshes if m.name.startswith("FR") and not m.users]


def test_a_text_that_cannot_be_is_refused_whole(scene):
    n = len(bpy.data.objects)
    good = new("ctv_axe_bows")
    for own in ({"state": "3"}, {"dirt": "a"}, {"seed": "a"}, {"paint": "x"}, {"paint": {"scheme": "RED", "hull": "red"}}, {"name": 3}, {"port": 5}, {"kind": ["a"]}, {"paint": None}, {"dirt": None}):
        said = B.problems({**good, **own})
        assert said and all(len(t) > 12 and " " in t for t in said), own
        with pytest.raises(ValueError):
            BB.add(scene, {**good, **own})
        if "kind" not in own:
            with pytest.raises(ValueError, match="not|three numbers"):
                B.change_said(good, **own)
    assert len(bpy.data.objects) == n
    root = BB.add(scene, good, level="light", lights=False)
    root[BB.TEXT] = root[BB.TEXT].replace("ctv_axe_bows", "a_newer_one")
    with pytest.raises(ValueError, match="does not know the design 'a_newer_one'"):
        BB.change(scene, root, length=20)
