"""Task 0381a: parts the app hides (Hide, "left out", excluded) are "disabled in viewports" (``hide_viewport``) as well
as shut with the eye – Blender leaves them out of every scene update (study 0381: half of 11,500 objects hidden, 19.4 ms
per update with the eye, 8.4 ms disabled). A disabled part's ``matrix_world`` is not updated when its carrier moves:
code that reads hidden parts' places reads ``logic.world`` or works inside ``logic.awake``.
"""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
X = Vector((1, 0, 0))

import fresing_render  # noqa: E402
from fresing_render.blender import build, handlers, joints, logic, states  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    return sc


def ob(sc, name, n=0):
    hits = sorted((o for o in sc.objects if o.get(build.PROP_NAME) == name), key=lambda o: o.get(build.PROP_UID))
    return hits[n]


def update():
    bpy.context.view_layer.update()


def sliding(sc):
    """The crane's trolley on a slide joint along x, and one of its parts."""
    upper = ob(sc, "TROLLEY.ASM")
    j = joints.create(sc, "SLIDE", [upper], upper.matrix_world.translation.copy(), X, name="Trolley")
    update()
    part = next(o for o in logic.descendants(upper) if o.get(build.PROP_KIND) == "part" and o.type == "MESH")
    return j, upper, part


# --- row A: Hide, left out, excluded --------------------------------------------------------------------------------

def test_hide_disables_the_part_and_its_children_and_show_enables_them(scene):
    upper = ob(scene, "TROLLEY.ASM")
    kids = [upper] + logic.descendants(upper)
    logic.set_hidden(upper, True)
    assert all(o.hide_viewport and o.hide_get() and o.hide_render for o in kids)
    assert all(logic.app_disabled(o) for o in kids if o.get(build.PROP_KIND) in build.MODEL_KINDS)
    logic.set_hidden(upper, False)
    assert not any(o.hide_viewport or o.hide_get() or o.hide_render for o in kids)


def test_left_out_parts_are_disabled_and_restore_enables_them(scene):
    part = next(build.iter_parts(scene))
    assert logic.exclude([part]) == 1
    assert part.hide_viewport and part.hide_get()
    assert logic.restore_excluded(scene) == 1
    assert not part.hide_viewport and not part.hide_get()


def test_show_all_enables_what_hide_disabled(scene):
    upper = ob(scene, "TROLLEY.ASM")
    logic.set_hidden(upper, True)
    states.show_all(scene)
    assert not any(o.hide_viewport for o in [upper] + logic.descendants(upper))


def test_a_part_hidden_by_hand_in_blender_keeps_only_the_eye(scene):
    part = next(build.iter_parts(scene))
    part.hide_set(True)                          # Blender's own H (Full access)
    assert not part.hide_viewport and not logic.app_disabled(part)
    assert logic.sync_disabled(scene) == 0       # a load does not take it for an app hide either
    assert not part.hide_viewport


# --- row B: places of hidden parts ----------------------------------------------------------------------------------

def test_world_of_a_disabled_part_follows_its_joint(scene):
    j, upper, part = sliding(scene)
    logic.set_hidden(upper, True)
    update()
    before = part.matrix_world.copy()
    joints.set_value(j, 0.5)
    update()
    assert (part.matrix_world.translation - before.translation).length < 1e-6     # Blender's own: stale
    right = logic.world(part)
    assert (right.translation - before.translation).length > 0.05                 # ours: turned with the joint
    with logic.awake(scene):
        assert not part.hide_viewport and part.hide_get()                          # awake, the eye still shut
        assert (part.matrix_world.translation - right.translation).length < 1e-5
        with logic.awake(scene):                                                   # nested: woken once
            pass
        assert not part.hide_viewport
    assert part.hide_viewport                                                      # disabled again
    logic.set_hidden(upper, False)
    update()
    assert (part.matrix_world.translation - right.translation).length < 1e-5


def test_awake_leaves_a_part_shown_inside_it_shown(scene):
    part = next(build.iter_parts(scene))
    logic.set_hidden(part, True)
    with logic.awake(scene):
        logic.set_hidden(part, False)
    assert not part.hide_viewport and not part.hide_get()


# --- row C: saved projects ------------------------------------------------------------------------------------------

def test_a_saved_project_keeps_its_hidden_parts_disabled(scene, tmp_path):
    upper = ob(scene, "TROLLEY.ASM")
    logic.set_hidden(upper, True)
    path = str(tmp_path / "hidden.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    upper = ob(sc, "TROLLEY.ASM")
    assert all(o.hide_viewport and o.hide_get() for o in [upper] + logic.descendants(upper))


def test_an_older_project_hidden_with_the_eye_is_disabled_on_opening(scene, tmp_path):
    upper = ob(scene, "TROLLEY.ASM")
    logic.set_hidden(upper, True)
    kids = [upper] + logic.descendants(upper)
    for o in kids:                               # as the app hid parts before task 0381a
        o.hide_viewport = False
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    upper = ob(sc, "TROLLEY.ASM")
    assert all(o.hide_viewport and o.hide_get() for o in [upper] + logic.descendants(upper))
    assert handlers is not None
