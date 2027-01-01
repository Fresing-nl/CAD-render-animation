"""Let it float in the app (task 0840b): the example on test_float.step and props on the open sea. Blender as a module; the
right-click menu and Ctrl+Z in a window: tools/ui_test_float.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, float_example as X, float_wet, floaters as F, joints, live_made, place,  # noqa: E402
                                    sea_settings, surroundings, vessel_motion, workspaces)

STEP = os.path.join(os.path.dirname(__file__), "data", "test_float.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _where(scene, frames, obs):
    out = []
    for f in frames:
        scene.frame_set(int(f))
        out.append([np.array(o.matrix_world) for o in obs])
    return np.array(out)


def _wait(scene, seconds, name="Film"):
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = name, seconds, "25"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    from fresing_render.blender import cameras
    cam = cameras.add_camera(scene, "ISO", 50.0, "Still")
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.camera = "CAMERA", 0.0, 0.1, cam
    return a


@pytest.fixture(scope="module")
def example():
    scene = _new()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    workspaces.switch(scene, "All functions")
    return scene, X.set_up(scene)


def _model_parts(scene):
    from fresing_render.blender import build
    return [o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS]


# ---- the example --------------------------------------------------------------------------------------------------

def test_the_panel_says_how_deep_each_lies(example):
    scene, _o = example
    say = {it.name: F.words(scene, it) for it in F.items(scene)}
    assert say["BUOY.ASM"][0].startswith("Lies") and not say["BUOY.ASM"][1]
    assert say["PALLET"][0].startswith("Lies")
    assert say["STEEL BLOCK"] == ("Sinks: it weighs more than the water it pushes away", True)
    block = next(it for it in F.items(scene) if it.name == "STEEL BLOCK")
    assert F.body(scene, block).mass == pytest.approx(0.6 ** 3 * 7850, rel=0.01)


def test_the_film(example):
    """The buoy and the pallet stay on the waves, the crate hangs until it is let go and then floats, the block goes down
    to the seabed; playing needs no Python; the same Build gives the same film; Stop gives everything back."""
    scene, o = example
    a = o["animation"]
    obs = [o["buoy"], o["pallet"], o["crate"], o["block"]]
    rest = {p.name: np.array(p.matrix_basis) for p in _model_parts(scene)}
    before = _where(scene, [1], obs)
    info = animation.bake(scene, a)
    assert not info["warnings"], info["warnings"]
    last, let = info["frames"], round(X.LET_GO * 25) + 1
    frames = np.unique(np.linspace(1, last, 26).astype(int))
    film = _where(scene, frames, obs)
    z = film[:, :, 2, 3]
    assert np.abs(z[:, 0]).max() < 1.6 and np.ptp(z[:, 0]) > 0.15                    # the buoy goes up and down
    assert np.abs(z[:, 1]).max() < 1.6
    assert np.allclose(film[frames < let, 2, :2, 3], before[0, 2, :2, 3], atol=1e-4)  # the crate hangs straight
    assert z[0, 2] == pytest.approx(2.6, abs=1e-3)
    assert np.abs(z[frames > let + 40, 2]).max() < 1.8                               # then it is in the water
    assert z[-1, 3] == pytest.approx(-35.0, abs=0.7) and scene.fresing.sea_depth == pytest.approx(35.0)
    lean = np.degrees(np.arccos(np.clip(film[:, 0, 2, 2] / np.linalg.norm(film[:, 0, :3, 2], axis=1), -1, 1)))
    assert 1.0 < lean.max() < 35.0
    # let go without a jump: a frame before and after it hangs where it hung
    step = _where(scene, [let - 1, let, let + 1], [o["crate"]])[:, 0, :3, 3]
    assert np.linalg.norm(np.diff(step, axis=0), axis=1).max() < 0.08
    # nothing in Python while it plays
    n = len(F._STATE)
    handlers = [h for h in bpy.app.handlers.frame_change_pre if getattr(h, "__module__", "").endswith("floaters")]
    for h in handlers:
        bpy.app.handlers.frame_change_pre.remove(h)
    again = _where(scene, frames[::5], obs)
    bpy.app.handlers.frame_change_pre.extend(handlers)
    assert np.allclose(again, film[::5], atol=1e-6) and len(F._STATE) == n
    # what it costs
    cost = F.cost(scene)
    assert cost["things"] == 4 and 0 < cost["keys"] < 0.5 * 4 * last
    assert "4 things" in F.cost_words(scene) and "kB" in F.cost_words(scene)
    # the same film
    animation.bake(scene, a)
    assert np.array_equal(_where(scene, frames[::3], obs), film[::3])
    # Stop
    animation.clear_keys(scene)
    scene.frame_set(1)
    now = _where(scene, [1], obs)
    assert np.allclose(now, before, atol=2e-3)
    for p in _model_parts(scene):
        assert np.allclose(np.array(p.matrix_basis), rest[p.name], atol=1e-6), p.name
    assert not F.cost_words(scene)


def test_a_changed_sea_asks_for_a_new_build(example):
    scene, o = example
    animation.bake(scene, o["animation"])
    assert not F.stale(scene)
    sea_settings.set_values(scene, {"hs": 1.4})
    sea_settings._refresh(scene, bpy.context)
    assert F.stale(scene) and scene.get(animation.STALE)
    animation.bake(scene, o["animation"])
    assert not F.stale(scene)
    it = F.items(scene)[0]
    it.line = 3.0
    assert F.stale(scene)
    it.line = 6.0
    assert not F.stale(scene)
    animation.clear_keys(scene)
    X.sea(scene, 4.0, X.PILE)


def test_the_foam_and_the_wet_band(example):
    scene, _o = example
    F.sync(scene)
    have = {it.name: set(float_wet.of(F.body_empty(it))) for it in F.items(scene)}
    assert have["BUOY.ASM"] == {"ring", "band"} and have["STEEL BLOCK"] == set()
    scene.fresing.floating.wet = False
    assert not any(float_wet.of(F.body_empty(it)) for it in F.items(scene))
    scene.fresing.floating.wet = True
    assert float_wet.of(F.body_empty(F.items(scene)[0]))


def test_taken_out_of_the_water_it_stands_where_it_stood(example):
    scene, o = example
    ob = o["pallet"]
    basis = np.array(ob.matrix_basis)
    n = len(bpy.data.objects)
    F.remove(scene, [ob])
    bpy.context.view_layer.update()
    assert np.allclose(np.array(ob.matrix_basis), basis) and not [c for c in ob.constraints if c.name == F.CON]
    assert ob.matrix_world.translation.z == pytest.approx(0.0, abs=1e-5)
    assert len(bpy.data.objects) < n
    F.add(scene, [ob])
    bpy.context.view_layer.update()
    assert abs(ob.matrix_world.translation.z) > 0.01


def test_a_model_update_keeps_it_floating(example):
    from fresing_render.blender import build, reimport
    scene, _o = example
    F.add(scene, [X.named(scene, "BUOY.ASM")], weight_mode="TYPED", weight=2500.0)
    names = sorted(it.name for it in F.items(scene))
    root = build.model_roots(scene)[0]
    reimport.update_model(bpy.context, root, root["fr_cache"])
    assert sorted(it.name for it in F.items(scene)) == names
    buoy = next(it for it in F.items(scene) if it.name == "BUOY.ASM")
    assert buoy.obj == X.named(scene, "BUOY.ASM") and buoy.weight == 2500.0
    bpy.context.view_layer.update()
    assert [c for c in buoy.obj.constraints if c.name == F.CON]


# ---- props, ships, many -------------------------------------------------------------------------------------------

def _props(kinds, bft=4.0):
    scene = _new()
    X.sea(scene, bft)
    obs = [surroundings.add_prop(scene, k) for k in kinds]
    for i, ob in enumerate(obs):
        ob.location = (6.0 * i, 0.0, 0.0)
    bpy.context.view_layer.update()
    return scene, obs


def test_it_lies_in_the_water_before_any_build_and_follows_the_time_line():
    scene, (c, p) = _props(["CONTAINER", "PALLET"])
    F.add(scene, [c, p])
    a = _where(scene, [1, 20, 40, 60], [c, p])[:, :, 2, 3]
    assert np.ptp(a[:, 0]) > 0.03 and np.ptp(a[:, 1]) > 0.05
    assert -1.6 < a[:, 0].mean() < -0.4                                             # the container lies ~0.8 m deep
    # moved by hand it lies there
    c.location.x += 10.0
    bpy.context.view_layer.update()
    F.sync(scene)
    bpy.context.view_layer.update()
    assert c.matrix_world.translation.x == pytest.approx(10.0, abs=1.0)


def test_replacing_a_floating_object_in_one_update_hides_its_foam(monkeypatch):
    scene, (box,) = _props(["CONTAINER"])
    F.add(scene, [box])
    wet = float_wet.of(F.body_empty(F.item_of(scene, box)))
    assert set(wet) == {"ring", "band"}
    pending = []
    monkeypatch.setattr(F, "_later", lambda: pending.append(F._resync))
    count = len(scene.objects)
    collection, = box.users_collection
    collection.objects.unlink(box)
    collection.objects.link(bpy.data.objects.new("Marker", None))
    bpy.context.view_layer.update()
    assert len(scene.objects) == count
    assert pending
    pending.pop()()
    bpy.context.view_layer.update()
    assert all(c.hide_render and c.hide_viewport for c in wet.values())


@pytest.mark.parametrize("global_delete", [False, True])
def test_delete_a_floating_container_undo_and_redo(global_delete, monkeypatch):
    scene = _new()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    X.looks(scene)
    X.sea(scene, 3.0, X.PILE)
    box = surroundings.add_prop(scene, "CONTAINER")
    box.location = (-3.0, 12.0, 0.0)
    other = X.named(scene, "BUOY.ASM")
    F.add(scene, [other])
    F.add(scene, [box], weight_mode="TYPED", weight=20000.0)
    X.sea(scene, 5.0, X.PILE)
    animation.bake(scene, _wait(scene, 2.0))
    animation.clear_keys(scene)
    names = []
    for ob in (box, other):
        wet = float_wet.of(F.body_empty(F.item_of(scene, ob)))
        assert set(wet) == {"ring", "band"}
        names.append([c.name for c in wet.values()])
    bpy.ops.object.select_all(action="DESELECT")
    box.select_set(True)
    bpy.context.view_layer.objects.active = box
    bpy.ops.ed.undo_push(message="Both floating")
    # In background mode collect the callbacks a window would schedule.
    pending = []
    monkeypatch.setattr(F, "_later", lambda: pending.append(F._resync))
    assert bpy.ops.object.delete(use_global=global_delete) == {"FINISHED"}
    bpy.context.view_layer.update()
    bpy.ops.ed.undo_push(message="Container gone")
    assert pending
    pending.pop()()

    def check(gone):
        # Blender evaluates the visibility drivers again before showing the next picture.
        sc = bpy.context.scene
        sc.frame_set(sc.frame_current + 1)
        bpy.context.view_layer.update()
        assert len(F.items(sc)) == (1 if gone else 2)
        for i, pair in enumerate(names):
            for name in pair:
                c = bpy.data.objects[name]
                assert c.hide_viewport == c.hide_render == (gone and i == 0)
                assert bool(c.get("fr_float_gone")) == c.hide_render

    check(True)
    for _ in range(2):
        assert bpy.ops.ed.undo() == {"FINISHED"}
        live_made._draw_again()
        check(False)
        assert bpy.ops.ed.redo() == {"FINISHED"}
        live_made._draw_again()
        check(True)


def test_let_go_off_a_ships_deck():
    """The thing stands on the moving ship and is let go: until then it goes with the ship, then it floats by itself."""
    scene = _new()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    X.sea(scene, 5.0, X.PILE)
    v = scene.fresing.vessel
    v.auto_size = False
    v.length, v.beam = 40.0, 10.0
    v.enabled = True
    crate, davit = X.named(scene, "CRATE.ASM"), X.named(scene, "DAVIT")
    F.add(scene, [crate], watertight=True, start="RELEASE", release=2.0)
    info = animation.bake(scene, _wait(scene, 6.0))
    assert not info["warnings"], info["warnings"]
    rel = [np.linalg.inv(np.array(m[1])) @ m[0] for m in _where(scene, range(2, 50, 6), [crate, davit])]
    assert np.allclose(rel, rel[0], atol=1e-4)
    late = _where(scene, range(100, info["frames"], 8), [crate, davit])
    rel = np.array([np.linalg.inv(m[1]) @ m[0] for m in late])
    assert np.ptp(rel[:, 2, 3]) > 0.1 and np.abs(late[:, 0, 2, 3]).max() < 2.5
    # at rest (the surroundings measure so) the ship is out of it
    with vessel_motion.at_rest(scene):
        bpy.context.view_layer.update()
        assert crate.matrix_world.translation.z == pytest.approx(2.6, abs=1e-3)


def test_let_go_off_a_ship_that_sails_far_from_the_camera():
    """Task 0839b's vessels: Build works a far ship's motion out once more after the camera – the thing leaves her deck
    where she really is then (no jump), stays behind, and what floats beside her never goes along."""
    import sail_scenes as S
    from fresing_render.blender import cameras, vessel_sail
    sc = S.fleet("NORTH_SEA", seconds=8.0)[0]
    on, off = surroundings.add_prop(sc, "PALLET"), surroundings.add_prop(sc, "PALLET")
    on.matrix_basis, off.matrix_basis = Matrix.Translation((12.0, 3.0, 3.0)), Matrix.Translation((60.0, -30.0, 0.0))
    sc.camera = cameras.add_camera(sc, "ISO", name="Far")
    sc.camera.matrix_world = Matrix.Translation((-900.0, -900.0, 60.0)) @ sc.camera.matrix_world.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    F.add(sc, [on], start="RELEASE", release=3.0)
    F.add(sc, [off])
    sc.fresing.float_bump = False                            # (else it lies on her deck and goes along: task 0840c)
    seen, real = [], vessel_sail.refine
    vessel_sail.refine = lambda *a, **k: seen.append(real(*a, **k)) or seen[-1]
    try:
        info = animation.bake(sc, sc.fresing.animations[0])
    finally:
        vessel_sail.refine = real
    assert not [w for w in info["warnings"] if "float" in w], info["warnings"]
    assert seen == [True]                                    # (she is far enough for a second look)
    first = F.release_frame(sc, F.item_of(sc, on))
    rig = vessel_motion.rig_of(on)
    M = _where(sc, range(1, info["frames"] + 1), [on, off, rig])
    aboard = np.array([np.linalg.inv(m[2]) @ m[0] for m in M[:first - 1]])
    assert np.allclose(aboard, aboard[0], atol=2e-3)         # goes with her until it is let go
    p = M[:, 0, :3, 3]
    step = np.linalg.norm(np.diff(p, axis=0), axis=1)
    assert step[first - 2] < 1.3 * step[first - 3] + 0.01    # no jump the moment it is let go
    ship = np.linalg.norm(M[-1, 2, :2, 3] - M[first, 2, :2, 3])
    assert on.constraints[F.CON].influence == 1.0
    assert ship > 15.0 and np.linalg.norm(p[-1, :2] - p[first, :2]) < 0.8 * ship
    assert np.linalg.norm(M[-1, 1, :2, 3] - M[0, 1, :2, 3]) < 12.0


def test_a_library_part_fixed_to_a_machine():
    """Task 0859a's link (a Child Of, no parent): fixed to what floats it floats along; fixed to a ship's part and floated
    itself, its own place is the one on a still ship."""
    from fresing_render.blender import parts
    scene = _new()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    X.sea(scene, 5.0, X.PILE)
    crate, davit = X.named(scene, "CRATE.ASM"), X.named(scene, "DAVIT")
    lid = parts.make(scene, "beam", {"length": 1000}, at=tuple(1000.0 * v for v in crate.matrix_world.translation), on=crate)
    bar = parts.make(scene, "beam", {"length": 1000}, at=tuple(1000.0 * v for v in davit.matrix_world.translation), on=davit)
    bpy.context.view_layer.update()
    still = bar.matrix_world.copy()
    v = scene.fresing.vessel
    v.auto_size = False
    v.length, v.beam = 40.0, 10.0
    v.enabled = True
    F.add(scene, [crate], watertight=True)
    F.add(scene, [bar], watertight=True)
    assert F.item_of(scene, lid).obj == crate and F.item_of(scene, bar).obj == bar and F.floating(bar)
    seen = []
    for f in (1, 20, 45):
        scene.frame_set(f)
        seen.append(np.linalg.inv(np.array(crate.matrix_world)) @ np.array(lid.matrix_world))
        assert np.allclose(np.array(vessel_motion.moved(lid)), np.array(vessel_motion.moved(crate)), atol=1e-4)
        assert vessel_motion.ride(lid)[1] == vessel_motion.ride(crate)[1]
        assert np.allclose(np.array(F.own_world(bar, ship=False)), np.array(still), atol=1e-4)
        rest = vessel_motion.moved(bar).inverted() @ bar.matrix_world
        assert np.allclose(np.array(rest), np.array(still), atol=1e-4)
        assert np.abs(np.array(davit.matrix_world) - np.array(vessel_motion.moved(davit).inverted() @ davit.matrix_world)).max() > 1e-3
    assert np.allclose(seen, seen[0], atol=1e-4)


def test_place_moves_the_thing_not_the_wave():
    scene = _new()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    X.sea(scene, 4.0, X.PILE)
    ob = X.named(scene, "BUOY.ASM")
    F.add(scene, [ob])
    bpy.context.view_layer.update()
    was = F.own_world(ob).copy()
    place.move(scene, [ob], Matrix.Translation(Vector((2.0, 0.0, 0.0))))
    now = F.own_world(ob)
    assert (now.translation - was.translation - Vector((2.0, 0.0, 0.0))).length < 1e-4
    assert math.degrees(now.to_quaternion().rotation_difference(was.to_quaternion()).angle) < 1e-3


def test_more_than_twenty_things_have_no_foam():
    scene, obs = _props(["PALLET"] * 21, 3.0)
    F.add(scene, obs[:20])
    assert float_wet.wanted(scene) and all(float_wet.of(F.body_empty(it)) for it in F.items(scene))
    F.add(scene, obs[20:])
    assert not float_wet.wanted(scene) and not any(float_wet.of(F.body_empty(it)) for it in F.items(scene))


def test_same_things_are_worked_out_once(monkeypatch):
    """100 pallets were 100 x "how does it lie" and 100 x "which sea is it" per frame; counted, not timed."""
    scene, objs = _props(["PALLET"] * 6)
    F.add(scene, objs)
    F._LIE.clear()
    n = {"lying": 0, "water": 0}
    lying, water = F.core.lying, F._water
    monkeypatch.setattr(F.core, "lying", lambda *a, **k: (n.__setitem__("lying", n["lying"] + 1), lying(*a, **k))[1])
    monkeypatch.setattr(F, "_water", lambda *a, **k: (n.__setitem__("water", n["water"] + 1), water(*a, **k))[1])
    F._live(scene, force=True)
    assert n["lying"] == 1 and n["water"] == 1, n


def test_the_menu_on_a_prop():
    """A right-click on a prop used to count as empty space: now it is named, selected and can float."""
    from fresing_render.blender import context_menu
    scene, (c, _r) = _props(["CONTAINER", "GAS_RACK"])
    mesh = c if c.type == "MESH" else next(o for o in c.children_recursive if o.type == "MESH")
    context_menu.pick(bpy.context, (mesh, 0, (0.0, 0.0, 0.0), (0, 0, 1)))
    assert context_menu.HIT["prop"] == c.name and not context_menu.HIT["target"] and c.select_get()
    context_menu.pick(bpy.context, None)
    assert not context_menu.HIT["prop"]


def test_the_buttons():
    scene, (c, _r) = _props(["CONTAINER", "GAS_RACK"])
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    assert bpy.ops.fresing.float_add() == {"CANCELLED"}
    c.select_set(True)
    assert bpy.ops.fresing.float_add() == {"FINISHED"}
    assert "Lies" in scene.fresing.last_message and len(F.items(scene)) == 1
    a = _wait(scene, 1.0)
    a.blocks[0].duration = 1.6
    assert bpy.ops.fresing.float_release_step() == {"FINISHED"}
    assert F.items(scene)[0].start == "RELEASE" and F.items(scene)[0].release == pytest.approx(1.6)
    animation.bake(scene, a)
    assert bpy.ops.fresing.float_remove() == {"FINISHED"}
    assert not len(F.items(scene)) and not scene.fresing.anim_baked and joints is not None
