"""Task 0482 (0468 rows 9-11): what the side panel asks at every redraw is kept per file state – the same answer as
the uncached one after add / remove / rename / undo-like drops / load, and no whole-scene pass at a redraw."""

import time
import pickrow  # noqa: E402

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, panel_cache, workspaces  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _model(n_parts=60, per_asm=10, name="Model"):
    """A root, sub-assemblies and parts as an import makes them; returns (root, assemblies, parts)."""
    sc = bpy.context.scene
    me = bpy.data.meshes.get("pc_m") or bpy.data.meshes.new("pc_m")
    root = bpy.data.objects.new(name, None)
    root[build.PROP_ROOT] = 1
    root[build.PROP_KIND] = "assembly"
    sc.collection.objects.link(root)
    asms, parts = [], []
    for i in range(max(1, n_parts // per_asm)):
        a = bpy.data.objects.new(f"{name} ASM {i}", None)
        a[build.PROP_KIND] = "assembly"
        a.parent = root
        sc.collection.objects.link(a)
        asms.append(a)
    for i in range(n_parts):
        o = bpy.data.objects.new(f"{name} P {i}", me)
        o[build.PROP_KIND] = "part"
        o.parent = asms[i % len(asms)]
        sc.collection.objects.link(o)
        parts.append(o)
    bpy.context.view_layer.update()
    return root, asms, parts


def _fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    panel_cache.drop()
    logic.drop_tree_cache()
    return bpy.context.scene


def _same(scene):
    assert [o.name for o in panel_cache.model_roots(scene)] == [o.name for o in build.model_roots(scene)]
    assert panel_cache.part_count(scene) == sum(1 for _ in build.iter_parts(scene))


def test_roots_and_part_count_equal_the_uncached_ones_after_every_change():
    sc = _fresh()
    _same(sc)
    assert panel_cache.model_roots(sc) == [] and panel_cache.part_count(sc) == 0
    root, asms, parts = _model(40)
    _same(sc)
    assert panel_cache.part_count(sc) == 40
    root2, _a2, parts2 = _model(20, name="Second")                   # a second model
    _same(sc)
    assert len(panel_cache.model_roots(sc)) == 2 and panel_cache.part_count(sc) == 60
    bpy.data.objects.remove(parts[0], do_unlink=True)                # a part removed
    _same(sc)
    assert panel_cache.part_count(sc) == 59
    root.name = "Renamed"                                            # a rename: the root's name is read live
    assert "Renamed" in [o.name for o in panel_cache.model_roots(sc)]
    _same(sc)
    bpy.data.objects.remove(root2, do_unlink=True)                   # a root removed
    _same(sc)
    assert len(panel_cache.model_roots(sc)) == 1
    del root[build.PROP_ROOT]                                        # a state change that only a drop sees (undo)
    logic.drop_tree_cache()
    _same(sc)
    assert panel_cache.model_roots(sc) == []


def test_a_removed_root_never_gives_a_freed_object():
    sc = _fresh()
    root, _a, parts = _model(10)
    assert panel_cache.model_roots(sc) == [root]
    other = bpy.data.objects.new("Other", None)                      # same count after: one out, one in
    sc.collection.objects.link(other)
    bpy.data.objects.remove(root, do_unlink=True)
    other[build.PROP_ROOT] = 1
    other[build.PROP_KIND] = "assembly"
    logic.drop_tree_cache()                                          # as undo / load / import / place do
    assert [o.name for o in panel_cache.model_roots(sc)] == ["Other"]


def test_a_redraw_makes_no_pass_over_the_scene():
    sc = _fresh()
    _model(300)
    panel_cache.model_roots(sc)
    panel_cache.part_count(sc)
    made = panel_cache.STATS["made"]
    for _ in range(50):                                              # 50 redraws, nothing changed
        panel_cache.model_roots(sc)
        panel_cache.part_count(sc)
    assert panel_cache.STATS["made"] == made
    _model(5, name="New")                                            # something was added: made again, once
    panel_cache.part_count(sc)
    panel_cache.part_count(sc)
    assert panel_cache.STATS["made"] > made and panel_cache.part_count(sc) == 305


def test_the_explodes_line_equals_the_uncached_target_and_uses_the_kept_tree(monkeypatch):
    from fresing_render.blender import ops_motion
    sc = _fresh()
    root, asms, parts = _model(60)
    s = sc.fresing
    ctx = bpy.context

    def both():
        a, b = panel_cache.explodes_target(ctx), ops_motion._target_subassembly(ctx)
        assert (a.name if a else None) == (b.name if b else None)
        return b

    assert both() is not None                                        # nothing selected: the model
    for o in parts[:3] + asms[:2]:
        for x in bpy.context.view_layer.objects:
            x.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        for mode in ("PART", "L1"):
            pickrow.set_level(mode)
            both()
    built = []
    real = logic.Tree.__init__
    monkeypatch.setattr(logic.Tree, "__init__", lambda self, *a, **k: (built.append(1), real(self, *a, **k))[1])
    logic.cached_tree(sc)
    n = len(built)
    for _ in range(20):                                              # 20 redraws: no new part tree
        panel_cache.explodes_target(ctx)
    assert len(built) == n


def test_a_house_found_by_a_walk_is_kept_per_file_state():
    from fresing_render.blender import house_import
    sc = _fresh()
    r = bpy.data.objects.new("House", None)
    r[house_import.TAG] = "root"
    sc.collection.objects.link(r)
    assert house_import.has_house(sc)                                # no mark: one walk
    made = panel_cache.STATS["made"]
    for _ in range(20):
        assert house_import.has_house(sc)
    assert panel_cache.STATS["made"] == made
    bpy.data.objects.remove(r, do_unlink=True)                       # the house goes (count changes)
    assert not house_import.has_house(sc)


def test_hidden_in_use_makes_no_whole_scene_pass():
    sc = _fresh()
    _model(200)
    workspaces.hidden_in_use(sc)
    made = panel_cache.STATS["made"]
    t0 = time.perf_counter()
    for _ in range(20):
        workspaces.hidden_in_use(sc)
    assert panel_cache.STATS["made"] == made
    assert (time.perf_counter() - t0) / 20 < 0.05


# ---------------------------------------------------------------------------
# task 0875a: more answers kept, one count of the objects per redraw
# ---------------------------------------------------------------------------

class _Region:                                                       # what a panel sees while Blender draws a region
    region = object()


def test_one_redraw_counts_the_objects_once_and_the_next_change_counts_again():
    sc = _fresh()
    _model(20)
    with panel_cache.drawing(_Region):
        panel_cache.model_roots(sc)
        n = panel_cache.STATS["counted"]
        for _ in range(16):                                          # the panels of one redraw
            with panel_cache.drawing(_Region):
                panel_cache.model_roots(sc)
        assert panel_cache.STATS["counted"] == n
    root2, _a, _p = _model(5, name="Second")                         # (its scene update says that objects came)
    with panel_cache.drawing(_Region):
        assert len(panel_cache.model_roots(sc)) == 2
    bpy.data.objects.remove(root2, do_unlink=True)
    bpy.context.view_layer.update()
    with panel_cache.drawing(_Region):
        assert len(panel_cache.model_roots(sc)) == 1
    n = panel_cache.STATS["counted"]
    panel_cache.model_roots(sc)                                      # not while drawing: always counted
    panel_cache.model_roots(sc)
    assert panel_cache.STATS["counted"] == n + 2 and panel_cache._DRAWING[0] == 0


def test_a_change_of_the_tree_is_seen_without_a_kept_tree_and_with_the_same_count():
    """One out, one in: the count is the same and no part tree is kept, so only the update tells."""
    sc = _fresh()
    root, asms, _p = _model(10)
    assert panel_cache.model_roots(sc) == [root]
    assert not logic.tree_kept()
    other = bpy.data.objects.new("Other", None)
    other[build.PROP_ROOT] = 1
    sc.collection.objects.link(other)
    bpy.data.objects.remove(asms[0], do_unlink=True)
    bpy.context.view_layer.update()
    assert {o.name for o in panel_cache.model_roots(sc)} == {root.name, "Other"}


def test_the_film_s_camera_is_found_once_and_never_a_stale_one():
    sc = _fresh()
    _model(20)
    assert panel_cache.film_camera(sc) is None
    cam = bpy.data.objects.new("Animation camera", bpy.data.cameras.new("c"))
    cam["fr_anim_camera"] = True
    sc.collection.objects.link(cam)
    assert panel_cache.film_camera(sc) == cam
    made = panel_cache.STATS["made"]
    for _ in range(20):
        assert panel_cache.film_camera(sc) == cam
    assert panel_cache.STATS["made"] == made
    del cam["fr_anim_camera"]                                        # no longer the film's
    assert panel_cache.film_camera(sc) is None
    cam["fr_anim_camera"] = True
    panel_cache.changed()
    assert panel_cache.film_camera(sc) == cam
    new = bpy.data.objects.new("In its place", None)                 # freed, the count the same
    bpy.data.objects.remove(cam, do_unlink=True)
    sc.collection.objects.link(new)
    assert panel_cache.film_camera(sc) is None


def test_a_joint_s_hidden_parts_are_counted_live_from_kept_parts():
    from fresing_render.blender import joint_show, joints
    sc = _fresh()
    _root, asms, parts = _model(40)
    j = joints.create(sc, "ROTATE", [asms[0]], (0, 0, 0), (0, 0, 1), name="Boom")
    name = j.name
    assert joint_show.hidden_count(sc, sc.fresing.joints[name]) == 0
    made = panel_cache.STATS["made"]
    for _ in range(10):
        joint_show.hidden_count(sc, sc.fresing.joints[name])
    assert panel_cache.STATS["made"] == made
    mine = [p for p in parts if p.parent == asms[0]]
    mine[0].hide_set(True)                                           # by hand in the Outliner: no structure changed
    assert joint_show.hidden_count(sc, sc.fresing.joints[name]) == 1
    mine[1].parent = asms[1]                                         # a part taken out of the sub-assembly
    bpy.context.view_layer.update()
    main, riders = joint_show.joint_parts(sc, sc.fresing.joints[name])
    assert mine[1] not in main + riders
    assert panel_cache.joint_parts(sc, sc.fresing.joints[name]) == main + riders
    joints.remove(sc, sc.fresing.joints[name])


def test_the_work_lights_are_listed_from_the_kept_answer_and_never_a_stale_one():
    from fresing_render.blender import weather_sky
    sc = _fresh()
    _root, _asms, parts = _model(20)
    assert panel_cache.work_lights(sc) == []
    bpy.context.view_layer.update()
    a = weather_sky.add_work_light(sc, parts[0], "SPOT")
    b = weather_sky.add_work_light(sc, parts[1], "FLOOD")
    assert set(panel_cache.work_lights(sc)) == {a, b} == set(weather_sky.work_lights(sc))
    made = panel_cache.STATS["made"]
    for _ in range(20):
        panel_cache.work_lights(sc)
    assert panel_cache.STATS["made"] == made
    weather_sky.remove_work_light(sc, a)
    assert panel_cache.work_lights(sc) == [b]


def test_looks_without_an_active_part_keeps_the_only_model_between_draws(monkeypatch):
    from fresing_render.blender import ops_condition
    sc = _fresh()
    root, _, parts = _model()
    bpy.context.view_layer.objects.active = None

    def draw():
        with panel_cache.drawing(_Region):
            return ops_condition.machine_of(bpy.context)

    assert draw() == root
    counted = panel_cache.STATS["counted"]
    # Separate redraws, beyond the interval used to share one count within a redraw.
    with monkeypatch.context() as m:
        now = time.perf_counter()
        m.setattr(time, "perf_counter", lambda: now)
        for _ in range(5):
            now += 0.06
            assert draw() == root
    assert panel_cache.STATS["counted"] == counted
    other, _, _ = _model(5, name="Second")
    assert draw() is None
    bpy.context.view_layer.objects.active = parts[0]
    assert draw() == root
    bpy.context.view_layer.objects.active = None
    bpy.data.objects.remove(other, do_unlink=True)
    bpy.context.view_layer.update()
    assert draw() == root
