"""Task 0875b: in a window the slow half of a hide (Blender's new order of work) waits until the mouse rests
(``hide_later``). The project must be right the moment Hide or Show returns, and stay so when the slow half comes: the same
project is opened twice, one is hidden and shown part by part (0381a's way), one this way, and every object is compared –
before the slow half and after it. Everything is counted, nothing is timed."""

import random

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

from test_hide_in_one_go import (  # noqa: E402,F401 - the fixtures: the add-on, the project with every kind of part
    ACTIONS, addon, always_in_one_go, both, build, differences, logic, named, old_way, parts, project, state, tree)

from fresing_render.blender import hide_later  # noqa: E402

LATER = hide_later.STATS


@pytest.fixture(autouse=True)
def later():
    hide_later.ALWAYS[0] = True
    for k in LATER:
        LATER[k] = 0
    yield
    hide_later.ALWAYS[0] = False
    hide_later._on_load()


def order_made() -> list:
    """Counts the updates in which Blender puts its order of work together again (they name the collections)."""
    from bpy.app.handlers import persistent
    seen = []

    @persistent
    def look(_scene, dg):
        if dg.id_type_updated("COLLECTION"):
            seen.append(1)
    look.runs_always = True
    bpy.app.handlers.depsgraph_update_post.append(look)
    return seen


@pytest.fixture
def orders():
    n = len(bpy.app.handlers.depsgraph_update_post)
    seen = order_made()
    yield seen
    del bpy.app.handlers.depsgraph_update_post[n:]


@pytest.mark.parametrize("what", ACTIONS)
def test_the_project_is_right_before_and_after_the_slow_half(project, monkeypatch, what):  # noqa: F811
    old, new = both(project, monkeypatch, ACTIONS[what])
    assert not differences(old, new)
    hide_later.finish()
    assert not differences(old, state())


@pytest.mark.parametrize("seed", range(40))
def test_random_hides_shows_and_slow_halves(project, monkeypatch, seed):  # noqa: F811
    from fresing_render.blender import handlers
    monkeypatch.setattr(handlers, "_on_active_changed", lambda: None)    # (a click's: it widens a selection at whichever
    #                                                                      update comes first after the active part changed)
    got = []

    def run():
        rnd, old = random.Random(seed), logic.set_visible_flags_many is old_way
        for step in range(16):
            objs = rnd.sample(sorted(bpy.context.scene.objects, key=lambda o: o.name), rnd.randint(1, 20))
            hidden = rnd.random() < 0.5
            select = rnd.random() < 0.5 if rnd.random() < 0.2 else None
            what = rnd.random()
            logic.set_visible_flags_many(objs, hidden, select=select)
            if what < 0.25 and not old:
                hide_later.finish()                      # the mouse rested
            elif 0.25 <= what < 0.4:                     # Blender makes a new order of work by itself
                e = bpy.data.objects.new(f"new {step}", None)
                bpy.context.scene.collection.objects.link(e)
            elif 0.4 <= what < 0.5:
                bpy.context.scene.frame_set(bpy.context.scene.frame_current + 1)
            elif 0.5 <= what < 0.6:
                p = objs[0]
                p.matrix_basis = Matrix.Translation((0.1, 0, 0)) @ p.matrix_basis
            for o in rnd.sample(objs, len(objs) // 3):
                o.select_set(True)
            if rnd.random() < 0.7:                       # (several changes in one update too)
                got.append(state())
        got.append(state())
    both(project, monkeypatch, run)
    n = len(got) // 2
    assert [differences(a, b) for a, b in zip(got[:n], got[n:]) if a != b] == []
    assert LATER["waited"] > 2


def test_a_hide_makes_no_new_order_of_work_and_the_slow_half_one(project, orders):  # noqa: F811
    bpy.ops.wm.open_mainfile(filepath=project)
    state()
    root = build.model_roots(bpy.context.scene)[0]
    logic.set_hidden(root, False)                        # (parts of it were hidden in the file)
    bpy.data.collections["hidden collection"].hide_viewport = False
    state()
    del orders[:]
    logic.set_hidden(root, True)
    state()
    assert orders == [] and hide_later.waiting()
    logic.set_hidden(root, False)                        # still in Blender's order of work: shown without a new one
    state()
    ps = parts()
    assert LATER["silent"] >= 1
    logic.set_visible_flags_many(ps[:9], True)
    logic.set_visible_flags_many(ps[4:12], True)
    state()
    n = len(orders)

    def in_updates():
        dg = bpy.context.evaluated_depsgraph_get()
        return {p.name for p in ps if p.evaluated_get(dg).is_evaluated}
    before = in_updates()
    assert hide_later.finish()
    state()
    assert len(orders) == n + 1 and not hide_later.waiting()
    assert not hide_later.finish()                       # nothing left to do
    later = in_updates()
    logic._nudge(ps[0])                                  # the ordinary way's own order of work
    state()
    assert later == in_updates() and later < before      # they left the updates (some are asked for by others): the point


def test_a_show_after_blenders_own_new_order_is_the_ordinary_one(project, orders):  # noqa: F811
    """A new object: Blender puts its order of work together and the hidden parts leave it. Shown silently they would
    stay away from the picture."""
    bpy.ops.wm.open_mainfile(filepath=project)
    p = parts()[6]
    logic.set_hidden(p, True)
    state()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("new", None))
    bpy.context.view_layer.update()
    assert not hide_later.waiting()
    logic.set_hidden(p, False)
    assert LATER["silent"] == 0
    s = state()
    assert p.name in s["drawn"]


def test_a_new_order_made_while_the_live_handlers_rest_is_noticed(project):  # noqa: F811
    from fresing_render.blender import handlers
    bpy.ops.wm.open_mainfile(filepath=project)
    p = parts()[6]
    logic.set_hidden(p, True)
    state()
    with handlers.pause_live():
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("new", None))
        bpy.context.view_layer.update()
    logic.set_hidden(p, False)
    assert p.name in state()["drawn"]


def test_a_new_order_made_by_a_frame_change_is_noticed(project):  # noqa: F811
    bpy.ops.wm.open_mainfile(filepath=project)
    p = parts()[6]
    logic.set_hidden(p, True)
    state()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("new", None))
    bpy.context.scene.frame_set(bpy.context.scene.frame_current + 1)
    logic.set_hidden(p, False)
    assert p.name in state()["drawn"]


def test_saved_in_between_and_opened_again(project, tmp_path):  # noqa: F811
    """A save between the eyes and the slow half: the file holds the whole hide."""
    bpy.ops.wm.open_mainfile(filepath=project)
    logic.set_hidden(build.model_roots(bpy.context.scene)[0], True)
    assert hide_later.waiting()
    path = str(tmp_path / "between.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    before = state()
    bpy.ops.wm.open_mainfile(filepath=path)
    assert not hide_later.waiting()
    after = state()
    keyed = [p.name for p in parts() if p.get("fr_anim_hide")]           # (its key says it again at every open)
    assert set(differences(before, after)) <= set(keyed)
    assert all(p.hide_viewport and p.hide_render and p.hide_get() for p in parts() if not p.get("fr_anim_hide"))


def test_places_of_hidden_parts_are_right_in_between(project):  # noqa: F811
    bpy.ops.wm.open_mainfile(filepath=project)
    trolley = named("TROLLEY.ASM")
    logic.set_hidden(trolley, False)
    state()
    logic.set_hidden(trolley, True)
    state()
    top = trolley.parent
    top.matrix_basis = Matrix.Translation((0.5, 0.2, 0)) @ Matrix.Rotation(0.3, 4, "Z") @ top.matrix_basis
    bpy.context.view_layer.update()
    inside = logic.descendants(trolley)
    a = [logic.world(o).copy() for o in inside]
    hide_later.finish()
    bpy.context.view_layer.update()
    b = [logic.world(o).copy() for o in inside]
    logic.set_hidden(trolley, False)
    bpy.context.view_layer.update()
    for x, y, o in zip(a, b, inside):
        for m in (x, y):
            assert max(abs(m[i][j] - o.matrix_world[i][j]) for i in range(4) for j in range(4)) < 1e-5


def test_the_kept_answers_are_made_again(project):  # noqa: F811
    from fresing_render.blender import panel_cache
    bpy.ops.wm.open_mainfile(filepath=project)
    state()
    key = panel_cache.state_key(bpy.context.scene)
    logic.set_hidden(parts()[6], True)
    assert panel_cache.state_key(bpy.context.scene) != key


def test_without_a_window_everything_is_done_at_once(project):  # noqa: F811
    hide_later.ALWAYS[0] = False
    bpy.ops.wm.open_mainfile(filepath=project)
    logic.set_visible_flags_many(parts()[:9], True)
    assert not hide_later.waiting() and LATER["waited"] == 0


def test_the_slow_half_waits_for_a_resting_mouse(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(hide_later.time, "monotonic", lambda: now[0])
    hide_later.input_seen("MOUSEMOVE", 5, 5)
    assert not hide_later.rested()
    now[0] += hide_later.REST - 0.1
    hide_later.input_seen("MOUSEMOVE", 5, 5)             # Blender's own move at the same spot is not the user's
    now[0] += 0.2
    assert hide_later.rested()
    hide_later.input_seen("MOUSEMOVE", 6, 5)
    assert not hide_later.rested()
    now[0] += hide_later.REST + 1
    monkeypatch.setattr(hide_later, "busy", lambda: True)
    assert not hide_later.rested()                       # a picker, a drag, a job, a film: afterwards it starts again
    monkeypatch.setattr(hide_later, "busy", lambda: False)
    assert not hide_later.rested()
    now[0] += hide_later.REST
    assert hide_later.rested()


def test_the_timer_does_it_once_the_mouse_rests(project, monkeypatch):  # noqa: F811
    bpy.ops.wm.open_mainfile(filepath=project)
    logic.set_hidden(parts()[6], True)
    monkeypatch.setattr(hide_later, "rested", lambda *_a: False)
    assert hide_later._tick() == hide_later.STEP and hide_later.waiting()
    monkeypatch.setattr(hide_later, "rested", lambda *_a: True)
    assert hide_later._tick() is None and not hide_later.waiting() and LATER["made"] == 1
    assert hide_later._tick() is None                    # and no timer is left


def test_a_film_that_starts_has_the_parts_out_of_the_updates(project):  # noqa: F811
    bpy.ops.wm.open_mainfile(filepath=project)
    logic.set_hidden(parts()[6], True)
    for fn in list(bpy.app.handlers.animation_playback_pre):
        if fn is hide_later._on_play:
            fn(bpy.context.scene, None)
    assert not hide_later.waiting() and LATER["made"] == 1


def test_a_colour_or_a_look_given_while_hidden_is_there_after_the_show(project, orders):  # noqa: F811
    """The quick Show reads the part's own numbers again; another look goes the ordinary way."""
    bpy.ops.wm.open_mainfile(filepath=project)
    state()
    p = next(o for o in parts() if o.type == "MESH" and len(o.material_slots) and o.visible_get())
    logic.set_hidden(p, True)
    state()
    p.color = (0.1, 0.2, 0.3, 1.0)
    state()
    logic.set_hidden(p, False)
    state()
    dg = bpy.context.evaluated_depsgraph_get()
    assert tuple(round(c, 3) for c in p.evaluated_get(dg).color) == (0.1, 0.2, 0.3, 1.0)
    logic.set_hidden(p, True)
    state()
    p.material_slots[0].material = m = bpy.data.materials.new("given while hidden")
    state()
    logic.set_hidden(p, False)
    state()
    got = p.evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert got.material_slots[0].material.original == m


def test_show_after_idle_on_a_large_unchanged_model_needs_no_rebuild(project, orders, monkeypatch):
    bpy.ops.wm.open_mainfile(filepath=project)
    monkeypatch.setattr(hide_later, "LARGE", 1, raising=False)
    monkeypatch.setattr(hide_later, "rested", lambda: True)
    p = parts()[6]
    logic.set_hidden(p, False)
    before = state()
    orders.clear()
    logic.set_hidden(p, True)
    assert p.name not in state()["drawn"]
    assert hide_later._tick() is None
    state()
    logic.set_hidden(p, False)
    assert state()["drawn"] == before["drawn"]
    assert orders == [] and not hide_later.waiting()
