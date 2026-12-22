"""Task 0807b: New, Slightly worn, Worn out – a whole machine's look, without touching its material groups."""

import math
import os

import pytest

from fresing_render.core import condition as CO

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


def test_rust_sits_where_it_starts():
    r = CO.rust_of
    assert r("CYLINDER ROD") == r("TYRE") == r("CAB GLASS") == r("WOODEN MAT") == 0.0
    assert r("EXHAUST") > r("CHASSIS") > r("SOME PLATE") > r("CAB") > 0.0
    assert r("HOOK") > 1.0 and r("BOLT") > 1.0 and r("WHEEL RIM") > 1.0
    assert r("JACK PAD FL") > 1.4 > 0.5 > r("JACK FL") > 0.0 and r("MAT HOLDER") > 1.4 and r("OUTRIGGER MAT") == 0.0
    assert r("PINION COVER") == r("COVER"), "words are whole words"


def test_a_wire_sling_is_rope_its_drum_is_not():
    assert all(CO.is_rope(n) for n in ("HOIST ROPE", "WIRE SLING", "WIRE SLING EYE", "FR rope AT-40", "Wire sling 2"))
    assert not CO.is_rope("WIRE SLING FERRULE")
    assert not any(CO.is_rope(n) for n in ("ROPE DRUM", "ROPE END SOCKET", "WEBBING LOOP", "WIRE MESH", "BOOM"))


def test_worn_out_is_more_than_slightly_worn_and_new_is_nothing():
    new, slight, worn = (CO.values(k, "CHASSIS") for k in CO.LEVELS)
    assert new[:2] == (0.0, 0.0) and 0 < slight[0] < worn[0] <= 1.0 and 0 < slight[1] < worn[1] <= 1.5
    assert CO.values("something else", "CHASSIS")[:2] == (0.0, 0.0)
    assert set(CO.LABELS) == set(CO.TIPS) == set(CO.AMOUNT) == set(CO.LEVELS)


bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def app():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def crane():
    from fresing_render.blender import build
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene, build.model_roots(bpy.context.scene)[0]


def look(mat):
    """A material's nodes, links and values as text."""
    nt = mat.node_tree
    vals = sorted((n.bl_idname, i.identifier, str(list(i.default_value) if hasattr(i.default_value, "__len__") and not
                                                   isinstance(i.default_value, str) else i.default_value))
                  for n in nt.nodes for i in n.inputs if hasattr(i, "default_value") and not i.is_linked)
    links = sorted((k.from_node.bl_idname, k.from_socket.identifier, k.to_node.bl_idname, k.to_socket.identifier) for k in nt.links)
    return vals, links


def used():
    from fresing_render.blender import build
    return {s.material for o in build.iter_parts(bpy.context.scene) for s in o.material_slots if s.material is not None}


def test_worn_out_and_new_again_gives_every_look_back(app):
    from fresing_render.blender import build, condition
    sc, root = crane()
    before = {m.name: look(m) for m in used()}
    n = condition.set_machine(sc, root, "WORN")
    parts = [o for o in build.iter_parts(sc)]
    assert n == len(parts) and all(condition.is_worn(o) for o in parts)
    assert condition.level_of(root) == "WORN"
    assert all(m.node_tree.nodes.get(condition.NODE) for m in used())
    assert condition.set_machine(sc, root, "WORN") == 0, "pressed twice: nothing to do"
    condition.set_machine(sc, root, "SLIGHT")
    assert condition.level_of(root) == "SLIGHT"
    condition.set_machine(sc, root, "NEW")
    assert not any(CO.PROP in o or CO.ROPE in o for o in bpy.data.objects) and CO.CHOICE not in root and CO.GROUND not in root
    assert {m.name: look(m) for m in used()} == before


def test_a_worn_machine_stays_worn_when_its_colour_changes_and_the_next_one_stays_new(app):
    from fresing_render.blender import build, condition
    sc, root = crane()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    a, b = build.model_roots(sc)
    condition.set_machine(sc, a, "WORN")
    assert not any(CO.PROP in o for o in condition.parts_of(sc, b)), "the other machine of the same colours stays new"
    g = max(sc.fresing.groups, key=lambda g: g.count)
    g.color = "RAL 5010"
    g.wear = 0.4
    part = next(o for o in condition.parts_of(sc, a) if o.get(build.PROP_GROUP) == g.name)
    assert part.material_slots[0].material.node_tree.nodes.get(condition.NODE) is not None
    g.material = "galvanized" if g.material != "galvanized" else "paint_satin"
    assert part.material_slots[0].material.node_tree.nodes.get(condition.NODE) is not None


def test_a_model_update_keeps_it_worn(app):
    from fresing_render.blender import build, condition
    sc, root = crane()
    condition.set_machine(sc, root, "WORN")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_crane_b.step"), quality="draft", update_root=root.name) == {"FINISHED"}
    new = build.model_roots(sc)[0]
    assert condition.level_of(new) == "WORN"
    assert all(condition.is_worn(o) for o in build.iter_parts(sc)), "new and changed parts too"


def test_the_button(app):
    from fresing_render.blender import condition, ops_condition
    sc, root = crane()
    bpy.context.view_layer.objects.active = None
    assert ops_condition.machine_of(bpy.context) == root, "one machine: no part to click first"
    assert bpy.ops.fresing.condition(level="WORN") == {"FINISHED"}
    assert condition.level_of(root) == "WORN"
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.objects.active = None
    assert ops_condition.machine_of(bpy.context) is None
    assert bpy.ops.fresing.condition(level="NEW") == {"CANCELLED"}
    assert condition.level_of(root) == "WORN"


def test_a_cranes_rope_wears_with_it_and_the_dust_follows_the_ground(app):
    from fresing_render.blender import condition, lifting, lifting_rope
    from fresing_render.core import lifting_library as LL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    lifting.plan(sc).understood = True
    path = next(i.path for i in LL.builtin_items() if i.name.startswith("AT-40")) if hasattr(LL, "builtin_items") else \
        os.path.join(os.path.dirname(HERE), "fresing_render", "data", "lifting", "AT-40", "AT-40.json")
    c = lifting.place(bpy.context, path, (0.0, 0.0, 0.0), math.pi)
    lifting.apply_pose(sc, c, "Working")
    condition.set_machine(sc, c.root, "WORN")
    if not c.reeved:
        lifting_rope.reeve(sc, c)
    rope = next(r.obj for r in c.rope_objects if r.obj.name.startswith("FR rope"))
    assert condition.is_worn(rope)
    node = rope.material_slots[0].material.node_tree.nodes.get(condition.NODE)
    assert node is not None and node.inputs["Rope"].default_value == 1.0
    assert rope.material_slots[0].link == "OBJECT", "the tube made by nodes hides a material on the mesh: a white rope"
    assert rope[CO.ROPE] == 1.0
    tyre = next(o for o in condition.parts_of(sc, c.root) if "TYRE" in o.name)
    z0 = tyre[CO.PROP][2]
    lifting.place_at(c, (0.0, 0.0, 2.5), math.pi)
    assert tyre[CO.PROP][2] == pytest.approx(z0 + 2.5, abs=0.01)
    lifting.remove(sc, c)
    assert not any(m.get(condition.WIRED) for m in bpy.data.materials)
