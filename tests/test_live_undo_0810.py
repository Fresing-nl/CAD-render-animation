"""Task 0810 (crash hunt 0724 F7): the live milling, chips and coolant updates leave nothing behind an undo falls over.

Milling set up → Update model → any change → Ctrl+Z twice → Ctrl+Shift+Z stopped the app: the live update took the chip
shapes ("FR chip 000" …) out of their collection and made them again, after the last undo step; the redo kept the
collection as it was in memory, pointing at objects it had just freed. Now the shapes are rewritten in place, and what a
live update must make (``blender/live_made.py``) is taken out just before an undo and drawn again right after it. The real
app's Ctrl+Z is tested in ``tools/ui_test_mill_undo.py``.

Blender as a Python module (no undo stack here: the handlers are called as Blender calls them)."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, chips, coolant, joints, live_made, machining  # noqa: E402

MILL = os.path.join(os.path.dirname(__file__), "data", "test_mill.step")
STOCK = "STOCK 200x200x40"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def ob(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


@pytest.fixture()
def scene(tmp_path):
    """The test mill cutting a slot, chips on, the motion read; nothing drawn by a live update yet."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    machining._RUNTIME.clear()
    chips.forget()
    live_made._on_load()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MILL, quality="draft") == {"FINISHED"}
    for name, asm, d in (("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = ob(sc, asm)
        joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    machining.add_bit(sc, ob(sc, "END MILL D10"))
    machining.set_workpiece(sc, ob(sc, STOCK))
    a = sc.fresing.animations.add()
    a.name = "Slot"
    for j, start, dur, to in (("Z", 0.0, 0.4, -25.0), ("X", 0.4, 0.8, 50.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", j, start, dur, "LINEAR"
        b.use_from, b.to_dist = True, to * 0.001
    animation.bake(sc, a)
    machining.sample(sc)
    sc.fresing.milling.chips = next(i.identifier for i in sc.fresing.milling.bl_rna.properties["chips"].enum_items
                                    if i.identifier != "NONE")
    chips.remove(sc)
    live_made._on_load()
    yield sc
    live_made._on_load()


def shapes():
    col = bpy.data.collections.get(chips.SHAPES_COLLECTION)
    return sorted(col.objects, key=lambda o: o.name) if col else []


def uids(obs):
    return [(o.session_uid, o.data.session_uid) for o in obs]


def dangling():
    """What names a datablock that is not in the file (as in the real-app test)."""
    valid = {i.as_pointer() for k in ("objects", "meshes", "materials", "node_groups", "collections")
             for i in getattr(bpy.data, k)}
    bad = [c.name for c in bpy.data.collections for o in c.objects if o.as_pointer() not in valid]
    for o in bpy.data.objects:
        if o.data is not None and o.type == "MESH" and o.data.as_pointer() not in valid:
            bad.append(o.name)
        bad += [o.name for s in o.material_slots if s.material and s.material.as_pointer() not in valid]
    return bad


def undo():
    live_made._on_undo_pre()
    n = len(bpy.data.objects)
    live_made._on_undo_post()
    machining._on_undo()
    live_made._draw_again()
    return n


def test_chip_shapes_are_rewritten_in_place(scene):
    chips.show(scene, scene.frame_end)
    bk = chips.runtime(scene)["bake"]
    first = uids(shapes())
    assert len(first) == len(bk.shapes) > 0
    pts = [len(o.data.vertices) for o in shapes()]
    keep = list(bk.shapes)
    bk.shapes = []                                       # what a model update leaves: nothing cuts any more
    chips._ensure_shapes(scene, bk)
    assert uids(shapes()) == first                       # (they were removed: the crash)
    bk.shapes = keep[::-1]                               # other shapes, the same objects
    chips._ensure_shapes(scene, bk)
    assert uids(shapes()) == first
    assert [len(o.data.vertices) for o in shapes()] == pts[::-1]
    bk.shapes = keep + keep[:2]                          # more of them: only the new ones are made, last in the order
    chips._ensure_shapes(scene, bk)
    assert uids(shapes())[:len(first)] == first and len(shapes()) == len(first) + 2
    assert all(len(o.data.materials) == 1 for o in shapes())


def test_what_a_live_update_made_goes_before_an_undo_and_comes_back(scene):
    before = len(bpy.data.objects)
    f = scene.frame_end
    scene.frame_set(f)                                   # the frame handler draws the cut and the chips
    count = chips.runtime(scene)["count"]
    tris = len(scene.fresing.milling.cut_mesh.polygons)
    assert count > 0 and tris > 12 and shapes()
    assert undo() == before                              # nothing of the live update was there while the undo loaded
    assert not dangling()
    assert shapes() and chips.runtime(scene)["count"] == count      # drawn again at once
    assert len(scene.fresing.milling.cut_mesh.polygons) == tris
    assert undo() == before


def test_what_a_button_made_stays(scene):
    chips.settings_changed(scene)                        # "Chips" switched on: in the button's own undo step
    made = uids(shapes())
    assert made and not live_made._MADE
    undo()
    assert uids(shapes()) == made


def test_the_cut_material_made_live_goes_and_comes_back(scene):
    scene.frame_set(scene.frame_end)
    wp = machining.workpiece(scene)
    names = {m.name for m in bpy.data.materials if m.name.startswith(machining.CUT_MAT_PREFIX)}
    for n in names:
        bpy.data.materials.remove(bpy.data.materials[n])
    scene.frame_set(scene.frame_end - 1)                 # made by the frame handler
    slot = wp.material_slots[-1]
    assert slot.material.name in names
    live_made._on_undo_pre()
    assert wp.material_slots[-1].material is None
    live_made._on_undo_post()
    machining._on_undo()
    live_made._draw_again()
    assert wp.material_slots[-1].material.name in names


def test_a_milled_mesh_made_live_never_takes_the_part_with_it(scene):
    """The part shows another mesh (a new CAD mesh): the live update gives it a milled one – and takes it back."""
    s = scene.fresing.milling
    wp = machining.workpiece(scene)
    stock = s.stock_mesh
    machining._give_back(scene, wp)
    assert wp.data is stock
    scene.frame_set(scene.frame_end)
    assert wp.data is s.cut_mesh and wp.data.get(machining.CUT_TAG)
    live_made._on_undo_pre()
    assert wp.name in scene.objects and wp.data is stock and s.cut_mesh is None
    live_made._on_undo_post()
    machining._on_undo()
    live_made._draw_again()
    assert wp.data is s.cut_mesh and len(wp.data.polygons) > 12
    assert not dangling()


def test_nothing_is_drawn_while_an_undo_loads(scene):
    scene.frame_set(1)
    n = len(scene.fresing.milling.cut_mesh.polygons)
    live_made._on_undo_pre()
    scene.frame_set(scene.frame_end)
    assert len(scene.fresing.milling.cut_mesh.polygons) == n and not shapes()
    live_made._on_undo_post()
    scene.frame_set(scene.frame_end - 1)
    assert len(scene.fresing.milling.cut_mesh.polygons) > n and shapes()


def test_the_coolants_live_objects_are_told_too(scene):
    with live_made.updating():
        coolant._object(scene, coolant.JETS, "jets")
        coolant.liquid_material("OIL")
        coolant._drops_group()
    kinds = {k for k, _n in live_made._MADE.values()}
    assert kinds == {"objects", "meshes", "materials", "node_groups", "collections"}
    assert live_made.take_out() == len({coolant.JETS}) + 4
    assert coolant.JETS not in bpy.data.objects and not dangling()
