"""Task 0381a: parts the app hides (Hide, "left out", excluded) are "disabled in viewports" (``hide_viewport``) as well
as shut with the eye – Blender leaves them out of every scene update (study 0381: half of 11,500 objects hidden, 19.4 ms
per update with the eye, 8.4 ms disabled). A disabled part's ``matrix_world`` is not updated when its carrier moves:
code that reads hidden parts' places reads ``logic.world`` or works inside ``logic.awake``.
"""

import os

import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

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


def test_hidden_parts_are_on_their_cad_place_in_the_cad_pose(scene):
    """Joint edits, copies and the model update read their parts' places in the CAD pose (``joints.cad_pose``): a
    disabled part showed the place it had when it was hidden (0.5 m out), and a new joint stored its rest there."""
    j, upper, part = sliding(scene)
    cad = part.matrix_world.copy()
    joints.set_value(j, 0.5)
    update()
    logic.set_hidden(upper, True)                # hidden with the trolley 0.5 m out
    update()
    joints.set_value(j, 0.2)
    update()
    with joints.cad_pose(scene):
        assert (part.matrix_world.translation - cad.translation).length < 1e-5
        assert not part.hide_viewport and part.hide_get()
    assert part.hide_viewport
    assert (logic.world(part).translation - cad.translation - Vector((0.2, 0, 0))).length < 1e-5


def test_a_measurement_on_a_hidden_part_follows_it(scene):
    from fresing_render.blender import measure
    from fresing_render.core import measure as core
    j, upper, part = sliding(scene)
    item = measure.add(scene, "SMART", [(part, core.point((0.0, 0.0, 0.0)))])
    logic.set_hidden(upper, True)
    update()
    joints.set_value(j, 0.5)
    update()
    p = measure.world_picks(item, scene)[0].p
    assert (Vector(p) - logic.world(part).translation).length < 1e-6
    assert (Vector(p) - part.matrix_world.translation).length > 0.1               # Blender's stale place differs


def test_the_readers_of_hidden_parts_are_woken():
    from fresing_render.blender import machining, states, surroundings, weld_cad, welds
    for fn in (machining.sample, welds.find, welds.rebuild, welds.carry_over, weld_cad.detect, weld_cad.carry_over,
               states.explode, surroundings._model_box):
        assert hasattr(fn, "__wrapped__"), fn.__name__


# --- task 0415 V2: Hide asks for decal children from one map, not ``ob.children`` per part -------------------------

def _decal_like(part, name):
    """An empty on ``part`` that hides with it by the decals' own MAX drivers."""
    from fresing_render.blender import decals
    d = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(d)
    d.parent = part
    for prop in ("hide_render", "hide_viewport"):
        decals._add_hide_driver(d, part, prop)
    return d


def _shown(d):
    update()
    e = d.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return not e.hide_render and not e.hide_viewport


def test_a_decal_made_after_a_hide_still_hides_with_its_part(scene):
    parts = [o for o in scene.objects if o.get(build.PROP_KIND) == "part" and o.type == "MESH"]
    a, b = parts[0], parts[1]
    da = _decal_like(a, "decal A")
    update()
    logic.set_hidden(a, True)                          # the map is made here
    db = _decal_like(b, "decal B")                     # a new decal in the same run, no scene update between
    logic.set_hidden(b, True)
    assert not _shown(da) and not _shown(db)
    logic.set_hidden(a, False)
    logic.set_hidden(b, False)
    assert _shown(da) and _shown(db)


def test_hide_does_not_search_the_file_for_every_part(scene):
    """``ob.children`` searches every object of the file: asked per hidden part, hiding 4,876 bolts on the stress model
    took ~16 s (0381a before the fix; ~5 s on 0.2.294). Hide may cost per part only a small share of one such search
    more than setting the three flags itself."""
    import time
    fill = [bpy.data.objects.new(f"filler {i}", None) for i in range(8000)]
    for o in fill:
        bpy.context.scene.collection.objects.link(o)
    update()
    a, b = fill[:1500], fill[1500:3000]
    # task 0745b: this thread's processor time, each the best of 5 rounds of 300 parts (a busy neighbour only adds)
    clock = time.thread_time
    search = min(steady.timed(lambda k=k: [o.children for o in fill[3000 + 100 * k:3100 + 100 * k]], clock)
                 for k in range(3)) / 100

    def flags_of(objs):                                # the flags alone, as Hide sets them
        for o in objs:
            o.hide_set(True)
            o.hide_render = True
            o.hide_viewport = True
    flags = min(steady.timed(lambda k=k: flags_of(a[300 * k:300 * (k + 1)]), clock) for k in range(5)) / 300
    logic.drop_driven()

    def hide_of(objs):
        for o in objs:
            logic.set_visible_flags(o, True)
    hide = min(steady.timed(lambda k=k: hide_of(b[300 * k:300 * (k + 1)]), clock) for k in range(5)) / 300
    assert all(o.hide_viewport for o in b)
    assert hide - flags < 0.25 * search, (hide * 1e3, flags * 1e3, search * 1e3)
