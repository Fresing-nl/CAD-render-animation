"""Task 0848, tests by an agent that did not write the code: Condition through the app's other functions, and the packed files."""

import gzip
import json
import os
import shutil
import struct

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import condition as CO  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
KB20 = os.path.join(os.path.dirname(HERE), "fresing_render", "data", "lifting", "KB-20")


@pytest.fixture(scope="module")
def app():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def crane(app):
    from fresing_render.blender import build
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene, build.model_roots(bpy.context.scene)[0]


def wired() -> list:
    from fresing_render.blender import condition
    return sorted(m.name for m in bpy.data.materials
                  if m.get(condition.WIRED) or (m.node_tree is not None and m.node_tree.nodes.get(condition.NODE)))


def worn_parts() -> list:
    return [o.name for o in bpy.data.objects if any(k in o for k in CO.PROPS)]


def copy_of(sc, root):
    from fresing_render.blender import copy
    return bpy.data.objects[copy.paste(sc, [root])["roots"][0]]


def biggest(sc):
    return max(sc.fresing.groups, key=lambda g: g.count)


# ---- faults found ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("material", ["knurl_diamond", "faced"])
def test_a_steel_finish_rusts_whichever_came_first(crane, material):
    """The finish picked and then Worn out pressed, or the other way round: the same look."""
    from fresing_render.blender import condition, materials
    sc, root = crane
    biggest(sc).material = material
    mat = materials.group_material(biggest(sc))
    assert materials.group_rust_kind(biggest(sc)) == "BARE", "steel by its settings"
    condition.set_machine(sc, root, "WORN")
    pressed_after = mat.node_tree.nodes[condition.NODE].inputs["Rusts"].default_value
    biggest(sc).wear = 0.3                               # the look made again while worn
    made_again = mat.node_tree.nodes[condition.NODE].inputs["Rusts"].default_value
    assert pressed_after == made_again == 1.0


def test_removing_a_worn_machine_takes_the_nodes_out_of_the_others_looks(crane):
    """The app's own Remove model: the new machine that stays pays nothing for the worn one that went."""
    from fresing_render.blender import condition, remove
    sc, root = crane
    stays = copy_of(sc, root)
    condition.set_machine(sc, root, "WORN")
    assert not any(map(condition.is_worn, condition.parts_of(sc, stays)))
    remove.remove(sc, [root])
    assert worn_parts() == []
    assert wired() == []


def test_a_worn_machine_with_many_like_parts_keeps_its_shapes_shared_on_the_page(crane, tmp_path):
    """One screw 300 times at 300 heights: the page may not get the shape again for every height."""
    from mathutils import Matrix
    from fresing_render.blender import build, condition, logic, web3d
    sc, root = crane
    src = max((o for o in condition.parts_of(sc, root) if len(o.data.polygons) < 400), key=lambda o: len(o.data.polygons))
    for i in range(300):
        c = src.copy()
        sc.collection.objects.link(c)
        c[build.PROP_UID] = f"many{i}"
        m = Matrix.Translation((0.1 * (i % 20), 0.1 * (i // 20), 0.008 * i)) @ src.matrix_basis
        c.matrix_basis = m
        build.set_mat(c, build.PROP_CAD_BASIS, m)
        build.set_mat(c, build.PROP_REST_BASIS, m)
    bpy.context.view_layer.update()
    assert len(logic.descendants(root)) > 300

    def page(name):
        path = str(tmp_path / name)
        web3d.export(sc, path, size=512, page=False, light="LIVE")
        with open(path, "rb") as fh:
            data = fh.read()
        return json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]]), len(data)
    new, new_size = page("new.glb")
    condition.set_machine(sc, root, "WORN")
    worn, worn_size = page("worn.glb")
    assert len(worn["meshes"]) <= 1.5 * len(new["meshes"]), \
        f"shapes {len(new['meshes'])} -> {len(worn['meshes'])}, bytes {new_size} -> {worn_size}"


@pytest.mark.parametrize("damage", ["cut", "other"])
def test_a_damaged_packed_file_is_refused_in_plain_words(app, tmp_path, damage):
    with open(os.path.join(KB20, "KB-20.step.gz"), "rb") as fh:
        data = fh.read()
    (tmp_path / "BAD.step.gz").write_bytes(data[:len(data) // 2] if damage == "cut" else b"hello" * 100)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with pytest.raises(RuntimeError) as err:
        bpy.ops.fresing.import_step(filepath=str(tmp_path / "BAD.step"), quality="draft")
    words = str(err.value)
    assert len(bpy.context.scene.objects) == 0
    assert not any(w in words for w in ("gzip", "end-of-stream", "CRC", "b'", "IFSelect")), words


# ---- right ----------------------------------------------------------------------------------------------------------

def test_a_copy_of_a_worn_machine_is_worn_and_has_its_own_choice(crane):
    from fresing_render.blender import condition
    sc, root = crane
    condition.set_machine(sc, root, "WORN")
    other = copy_of(sc, root)
    assert condition.level_of(other) == "WORN" and all(map(condition.is_worn, condition.parts_of(sc, other)))
    condition.set_machine(sc, root, "NEW")
    assert all(map(condition.is_worn, condition.parts_of(sc, other))) and wired()
    condition.set_machine(sc, other, "NEW")
    assert wired() == [] and worn_parts() == []


def test_schemes_sorting_and_painted_faces_on_a_worn_machine(crane):
    from fresing_render.blender import condition, logic, ops_panels
    sc, root = crane
    s = sc.fresing
    logic.save_scheme(s, "Own")
    for g in s.groups:
        g.color = "RAL 5010"
    logic.save_scheme(s, "Blue")
    condition.set_machine(sc, root, "WORN")
    logic.ensure_group(s, "Trial")
    s.face_group = "Trial"
    part = next(o for o in condition.parts_of(sc, root) if len(o.data.polygons) >= 12)
    ops_panels.paint_click(bpy.context, part, 0)
    assert len(condition.materials_on(part)) == 2

    def all_wired():
        return all(m.node_tree.nodes.get(condition.NODE) for o in condition.parts_of(sc, root) for m in condition.materials_on(o))
    assert all_wired()
    for name in ("Own", "Blue"):
        logic.apply_scheme(sc, name)
        assert all_wired(), name
    assert bpy.ops.fresing.apply_rules() == {"FINISHED"} and all_wired()
    condition.set_machine(sc, root, "NEW")
    assert wired() == [] and worn_parts() == []


def test_wet_coolant_and_worn_in_any_order_leave_the_look_as_it_was(crane):
    from fresing_render.blender import condition, coolant, weather_look
    sc, root = crane

    def looks():
        return {m.name: (sorted(n.bl_idname for n in m.node_tree.nodes),
                         sorted((k.from_node.bl_idname, k.from_socket.identifier, k.to_node.bl_idname, k.to_socket.identifier)
                                for k in m.node_tree.links)) for m in mats}
    mats = {m for o in condition.parts_of(sc, root) for m in condition.materials_on(o)}
    first = looks()
    weather_look.apply(sc, True)
    for m in mats:
        coolant.patch_material(m, root)
    condition.set_machine(sc, root, "WORN")
    weather_look.apply(sc, False)
    condition.set_machine(sc, root, "NEW")
    for m in mats:
        coolant.unpatch_material(m)
    assert looks() == first


def test_a_mirrored_an_empty_and_a_line_part_can_be_worn(crane):
    from fresing_render.blender import build, condition
    sc, root = crane
    a, b, c = condition.parts_of(sc, root)[:3]
    a.scale = (-1.0, 1.0, 1.0)
    b.data = bpy.data.meshes.new("nothing")
    c.data = bpy.data.meshes.new("line")
    c.data.from_pydata([(0, 0, 0), (1, 0, 0)], [(0, 1)], [])
    b[build.PROP_NAME] = c[build.PROP_NAME] = "EXTENSION 1"
    condition.set_machine(sc, root, "WORN")
    assert all(x == x and abs(x) < 1e3 for o in (a, b, c) for k in CO.PROPS for x in o[k])


def test_a_packed_file_beside_a_plain_one_and_in_a_folder_with_accents(app, tmp_path):
    from fresing_render.core import lifting_library as LL
    from fresing_render.importer import packed
    lib = tmp_path / "Kräne é x"
    shutil.copytree(KB20, lib / "Mine")
    path = str(lib / "Mine" / "KB-20.step")

    def mine():
        return [i for i in LL.list_items(str(lib)) if not i.builtin]
    assert [i.ok for i in mine()] == [True] and packed.isfile(path) and packed.on_disk(path).endswith(".gz")
    with gzip.open(path + ".gz", "rb") as fh:
        plain = fh.read()
    assert packed.read_bytes(path) == plain
    with open(path, "wb") as fh:
        fh.write(plain)
    assert [i.ok for i in mine()] == [True] and packed.on_disk(path) == path, "the plain one first"
