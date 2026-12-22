"""Task 0811: Hide, Show all, Exclude and Bring back set all their parts in one go (``logic.set_visible_flags_many``).
Part by part each switch made Blender go over the whole scene: two minutes for a block of 11,058 parts of a ship of
25,000 objects. ``logic.set_visible_flags`` – one object, the old way – is the reference here: the same project is opened
twice, one takes the old way and one the new, and every object must be the same afterwards."""

import os
import random
import time

import pytest

import steady

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")

import fresing_render  # noqa: E402
from fresing_render.blender import build, context_menu, decals, logic, states, tree  # noqa: E402

FEW = logic.EYES_FEW, logic.FLAGS_FEW              # the app's own "a few, one by one"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def always_in_one_go(monkeypatch):
    monkeypatch.setattr(logic, "EYES_FEW", 0)            # the test crane is small: no "a few, one by one" here
    monkeypatch.setattr(logic, "FLAGS_FEW", 0)


def named(name, n=0):
    hits = sorted((o for o in bpy.context.scene.objects if o.get(build.PROP_NAME) == name),
                  key=lambda o: o.get(build.PROP_UID))
    return hits[n]


def parts():
    return sorted((o for o in bpy.context.scene.objects if o.get(build.PROP_KIND) == "part"), key=lambda o: o.name)


@pytest.fixture(scope="module")
def project(tmp_path_factory, addon):
    """The test crane with: a sub-assembly hidden, a part hidden by hand (the eye), one taken out by Clean-up, one whose
    visibility a Build keys, a decal, a joint-like empty with its eye shut, one unclickable part, a collection that is
    hidden, one that cannot be clicked, and a selection with an active part."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    folder = tmp_path_factory.mktemp("hide")
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    ps = parts()
    trolley = named("TROLLEY.ASM")
    inside = {o.name for o in logic.descendants(trolley)}
    out = [p for p in ps if p.name not in inside]
    for t in [trolley] + logic.descendants(trolley):
        logic.set_visible_flags(t, True)
    trolley["fr_hidden"] = True
    out[0].hide_set(True)
    out[1][build.PROP_EXCLUDED] = True
    logic.set_visible_flags(out[1], True)
    out[1].hide_select = True
    keyed = out[2]
    keyed["fr_anim_hide"] = True
    for prop in ("hide_render", "hide_viewport"):
        keyed.keyframe_insert(prop, frame=1)
    for i, part in enumerate((out[3], out[1])):
        d = bpy.data.objects.new(f"decal {i}", None)
        sc.collection.objects.link(d)
        d.parent = part
        for prop in ("hide_render", "hide_viewport"):
            decals._add_hide_driver(d, part, prop)
    e = bpy.data.objects.new("helper", None)
    sc.collection.objects.link(e)
    e.hide_set(True)
    out[4].hide_select = True
    for name, prop in (("hidden collection", "hide_viewport"), ("fixed collection", "hide_select")):
        col = bpy.data.collections.new(name)
        sc.collection.children.link(col)
        for i in range(2):
            o = out[5].copy()
            o.name = f"{name} {i}"
            col.objects.link(o)
            o.hide_set(i == 0)
        setattr(col, prop, True)
    for p in (out[3], out[6]):
        p.select_set(True)
    bpy.context.view_layer.objects.active = out[6]
    bpy.context.view_layer.update()
    path = str(folder / "all kinds.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def state() -> dict:
    """Everything a hide can change, per object: its own switches and what Blender works out from them."""
    vl = bpy.context.view_layer
    vl.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {"active": vl.objects.active.name if vl.objects.active else None,
           "drawn": sorted(i.object.name for i in dg.object_instances)}
    for o in bpy.context.scene.objects:
        e = o.evaluated_get(dg)
        out[o.name] = (o.hide_get(), o.hide_viewport, o.hide_render, o.hide_select, o.select_get(), o.visible_get(),
                       e.hide_viewport, e.hide_render, bool(o.get(build.PROP_EXCLUDED)), bool(o.get("fr_hidden")),
                       bool(o.get(tree.ISO_HIDDEN)), bool(o.get(context_menu.CV_HIDE)))
    return out


def differences(a: dict, b: dict) -> dict:
    return {k: (a.get(k), b.get(k)) for k in {**a, **b} if a.get(k) != b.get(k)}


def old_way(objs, hidden, select=None):
    for o in objs:
        logic.set_visible_flags(o, hidden)
        if select is not None:
            o.hide_select = select


def old_eyes(objs, hidden, view_layer=None):
    vl = bpy.context.view_layer
    n = 0
    for o in list(objs):
        n += o.hide_get(view_layer=vl) != hidden
        logic._one_eye(o, hidden, vl)
    return n


def both(project, monkeypatch, act):
    """The state after ``act()`` with the old way under it and with the new one."""
    got = []
    for old in (True, False):
        bpy.ops.wm.open_mainfile(filepath=project)
        with monkeypatch.context() as m:
            if old:
                m.setattr(logic, "set_visible_flags_many", old_way)
                m.setattr(logic, "set_eyes", old_eyes)
            act()
        got.append(state())
    return got


ACTIONS = {
    "hide the whole model": lambda: logic.set_hidden(build.model_roots(bpy.context.scene)[0], True),
    "hide a sub-assembly with a sub-assembly": lambda: logic.set_hidden(named("TROLLEY.ASM").parent, True),
    "show the hidden sub-assembly": lambda: logic.set_hidden(named("TROLLEY.ASM"), False),
    "show the whole model": lambda: logic.set_hidden(build.model_roots(bpy.context.scene)[0], False),
    "show all": lambda: bpy.ops.fresing.show_all(),
    "show all (poses)": lambda: states.show_all(bpy.context.scene),
    "exclude": lambda: logic.exclude(parts()[2:9]),
    "exclude and bring back": lambda: (logic.exclude(parts()), logic.restore_excluded(bpy.context.scene)),
    "bring back": lambda: logic.restore_excluded(bpy.context.scene),
    "show only": lambda: tree.show_only(bpy.context.scene, [named("TROLLEY.ASM")], "x"),
    "show only and back": lambda: (tree.show_only(bpy.context.scene, [parts()[3]], "x"),
                                   tree.end_show_only(bpy.context.scene)),
    "client view: hide, show all": lambda: (context_menu._hide_client(parts()[:6]), state(),
                                            context_menu.show_all_client(bpy.context.scene)),
    "client view: hide": lambda: context_menu._hide_client(parts()),
}


@pytest.mark.parametrize("what", ACTIONS)
def test_every_part_is_as_it_was_part_by_part(project, monkeypatch, what):
    old, new = both(project, monkeypatch, ACTIONS[what])
    assert not differences(old, new)


@pytest.mark.parametrize("seed", range(4))
def test_a_run_of_random_hides_and_shows_is_the_same(project, monkeypatch, seed):
    got = []

    def run():
        rnd = random.Random(seed)
        for _ in range(12):
            objs = rnd.sample(sorted(bpy.context.scene.objects, key=lambda o: o.name), rnd.randint(1, 20))
            hidden = [rnd.random() < 0.5 for _o in objs] if rnd.random() < 0.3 else rnd.random() < 0.5
            select = rnd.random() < 0.5 if rnd.random() < 0.3 else None
            if logic.set_visible_flags_many is old_way and isinstance(hidden, list):
                for o, h in zip(objs, hidden):
                    old_way([o], h, select)
            else:
                logic.set_visible_flags_many(objs, hidden, select=select)
            for o in rnd.sample(objs, len(objs) // 3):
                o.select_set(True)                     # (a hidden or unclickable one cannot be)
            got.append(state())
    both(project, monkeypatch, run)
    assert len(got) == 24
    assert [differences(a, b) for a, b in zip(got[:12], got[12:]) if a != b] == []


def test_the_live_handlers_see_the_hide_and_not_its_half_way_states(project):
    """Bring back opens every eye for a moment and shuts the others again: no live handler may act on that."""
    bpy.ops.wm.open_mainfile(filepath=project)
    helper = bpy.context.scene.objects["helper"]
    seen = []

    def watch(_scene, _dg=None):
        seen.append(helper.hide_get())
    watch.__module__ = logic.__name__                  # one of the app's own, as far as the pause can tell
    bpy.app.handlers.depsgraph_update_post.append(watch)
    try:
        logic.set_hidden(named("TROLLEY.ASM"), False)
        assert all(seen) and helper.hide_get()
        n = len(seen)
        bpy.context.view_layer.update()
        assert len(seen) == n + 1                      # the next update still tells them
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(watch)


def test_a_change_waiting_for_an_update_reaches_the_live_handlers(project):
    bpy.ops.wm.open_mainfile(filepath=project)
    part = parts()[3]
    bpy.context.view_layer.update()
    moved = []

    def watch(_scene, dg):
        moved.extend(u.id.name for u in dg.updates if u.is_updated_transform)
    watch.__module__ = logic.__name__
    bpy.app.handlers.depsgraph_update_post.append(watch)
    try:
        part.location.x += 0.1
        logic.set_hidden(named("TROLLEY.ASM"), False)
        bpy.context.view_layer.update()
        assert part.name in moved
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(watch)


def test_without_a_3d_view_the_parts_are_hidden_one_by_one(project, monkeypatch):
    bpy.ops.wm.open_mainfile(filepath=project)
    monkeypatch.setattr(logic, "_view3d_context", lambda vl: None)
    root = build.model_roots(bpy.context.scene)[0]
    logic.set_hidden(root, True)
    assert all(o.hide_get() and o.hide_render for o in [root] + logic.descendants(root))


def test_in_a_scene_no_window_shows_blenders_hide_is_not_used(project, monkeypatch):
    """While a crane is put down the app works in a scene of its own; Blender's Hide crashed there."""
    bpy.ops.wm.open_mainfile(filepath=project)
    monkeypatch.setattr(logic, "EYES_FEW", 0)
    other = bpy.data.scenes.new("Other")
    obs = [bpy.data.objects.new(f"other {i}", None) for i in range(20)]
    for o in obs:
        other.collection.objects.link(o)
    vl = other.view_layers[0]
    assert logic._view3d_context(bpy.context.view_layer) is not None
    assert logic._view3d_context(vl) is None
    with bpy.context.temp_override(scene=other, view_layer=vl):
        vl.update()
        logic.set_visible_flags_many(obs, True)
        assert all(o.hide_get(view_layer=vl) and o.hide_viewport and o.hide_render for o in obs)
        logic.set_visible_flags_many(obs, False)
        assert not any(o.hide_get(view_layer=vl) or o.hide_viewport or o.hide_render for o in obs)


# --- what it costs --------------------------------------------------------------------------------------------------

@pytest.fixture()
def many(monkeypatch):
    """8,000 parts under one sub-assembly, and 200 helpers with their eye shut. With the app's own limits for "a few"."""
    monkeypatch.setattr(logic, "EYES_FEW", FEW[0])
    monkeypatch.setattr(logic, "FLAGS_FEW", FEW[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    top = bpy.data.objects.new("block", None)
    top[build.PROP_KIND] = "assembly"
    sc.collection.objects.link(top)
    me = bpy.data.meshes.new("shape")
    for i in range(8000):
        o = bpy.data.objects.new(f"part {i}", me)
        o[build.PROP_KIND] = "part"
        o.parent = top
        sc.collection.objects.link(o)
    for i in range(200):
        o = bpy.data.objects.new(f"helper {i}", None)
        sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    logic.set_eyes([o for o in sc.objects if o.name.startswith("helper")], True)
    bpy.context.view_layer.update()
    return top


def test_hiding_a_block_goes_over_the_scene_a_few_times_not_once_per_part(many, monkeypatch):
    """Counted, so no clock is needed: a part's own switch, set the slow way, is what must not come back."""
    singly = []
    real = logic._one_eye

    def one_eye(ob, hidden, vl):
        if ob.hide_get(view_layer=vl) != hidden:
            singly.append(ob.name)
        real(ob, hidden, vl)
    monkeypatch.setattr(logic, "_one_eye", one_eye)
    monkeypatch.setattr(logic, "set_visible_flags", lambda ob, h: singly.append(ob.name))
    sc = bpy.context.scene
    logic.set_hidden(many, True)
    states.show_all(sc)
    many.select_set(True)
    logic.exclude([many])
    logic.restore_excluded(sc)
    assert singly == []
    assert all(o.hide_get() for o in sc.objects if o.name.startswith("helper"))


def test_hide_show_all_exclude_and_bring_back_on_8000_parts_are_quick(many):
    """On the web machine 0.1 - 0.2 s each (part by part: over 10 s). This thread's processor time on the yardstick,
    Blender's update after it left out (it is the same for one part and for all)."""
    sc = bpy.context.scene
    for name, act in (("hide", lambda: logic.set_hidden(many, True)), ("show all", lambda: states.show_all(sc)),
                      ("exclude", lambda: logic.exclude([many])), ("bring back", lambda: logic.restore_excluded(sc))):
        t0 = steady.start(time.thread_time)
        act()
        took = steady.since(t0)
        bpy.context.view_layer.update()
        print(name, round(took, 3))
        assert took < 1.5, (name, took)
