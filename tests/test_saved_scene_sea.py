"""Task 0866d (review 0865a, finding 3): a saved scene and a template keep the sea and its floor; an older one changes
nothing of the sea and says so once; a pose says what it does not hold of a vehicle on its wheels."""
import functools
import json
import os
import random

import bpy
import pytest

import addon_utils  # noqa: I001 - there only once bpy is

import fresing_render

DATA = os.path.join(os.path.dirname(__file__), "data")


def fresh(name="test_sea.step"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    return bpy.context.scene


@pytest.fixture(scope="module", autouse=True)
def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene():
    """The surroundings hidden in the view: they are built all the same, only not worked out at every change (the ocean
    floor's nodes take seconds); renders show them."""
    sc = bpy.context.scene
    if not sc.get("made_0866d"):       # (one project for the tests of this file: a floor's look is made once, ~10 s each)
        sc = fresh()
        sc["made_0866d"] = 1
    s = sc.fresing
    s.live_update = False
    s.shots.clear()
    s.background, s.water_level, s.env_show_in_view = "SEA", 0.0, False
    s.live_update = True
    return sc


def sea_now(s) -> dict:
    from fresing_render.blender import states
    return {**states.sea_data(s), **{k: states._plain(getattr(s, k)) for k in states.WORLD_KEYS
                                     if k.startswith(("sea_", "water_"))}}


def drawn(scene) -> str:
    """What the surroundings that stand were built from."""
    from fresing_render.blender import surroundings
    root = surroundings.root_object()
    return root["fr_key"] if root is not None else ""


def in_one_go(fn):
    """A set of settings with one build at its end (each by itself draws the whole ocean floor again: ~3 s)."""
    @functools.wraps(fn)
    def run(s):
        from fresing_render.blender import world
        s.live_update = False
        fn(s)
        s.live_update = True
        world.apply(s.id_data, s)
    return run


@in_one_go
def tropical(s):
    s.background = "SEA"
    s.sea.type = "TROPICAL"
    s.sea_depth, s.sea_cutaway, s.sea_floor, s.sea_floor_kind = 12.0, True, True, "ROCK"
    s.sea_floor_much, s.sea_floor_shuffle, s.sea_floor_left = 0.9, 7, True


@in_one_go
def north(s):
    s.sea.type = "NORTH_SEA"
    s.sea_depth, s.sea_cutaway, s.sea_floor_kind = 30.0, False, "MUD"
    s.sea_floor_much, s.sea_floor_shuffle, s.sea_floor_left = 0.2, 1, False


def test_every_background_setting_is_kept_or_has_its_reason():
    from fresing_render.blender import states
    s = bpy.context.scene.fresing
    s.background, s.env_look = "QUAY", "REAL"
    kept = set(json.loads(states.settings_json(s, states.WORLD_KEYS)))
    s.background = "SHOWROOM"
    kept |= set(json.loads(states.settings_json(s, states.WORLD_KEYS)))
    s.background = "WORKSHOP_CRANE"                                  # task 0639d: its Size
    kept |= set(json.loads(states.settings_json(s, states.WORLD_KEYS)))
    s.background = "COLOR"
    for g in ("sea", "weather", "vessel_work"):
        kept |= {f"{g}.{k}" for k in json.loads(states.settings_json(s, states.WORLD_KEYS))[g]}
    want = {p.identifier for p in states._choices() if p.identifier.startswith(
        ("sea_", "water_", "env_", "floor", "photo_", "light", "sky_", "sun_", "background", "exposure", "hdri"))}
    want |= {f"{g}.{p.identifier}" for g in ("sea", "weather", "vessel_work") for p in states._choices(g)}
    missing = sorted(want - kept - set(states.LEFT_OUT))
    assert not missing, f"neither kept by a saved scene nor in states.LEFT_OUT with a reason: {missing}"
    assert not set(states.LEFT_OUT) & kept and set(states.LEFT_OUT) <= want
    assert all(len(why) > 15 for why in states.LEFT_OUT.values())


def test_use_brings_the_whole_sea_back(scene, tmp_path):
    from fresing_render.blender import states
    s = scene.fresing
    tropical(s)
    a, key = sea_now(s), drawn(scene)
    states.save_shot(scene, "Tropical rock")
    north(s)
    states.save_shot(scene, "North mud")
    b = sea_now(s)
    assert a != b and drawn(scene) != key
    assert not [w for w in states.apply_shot(scene, "Tropical rock") if "sea" in w]
    assert sea_now(s) == a and drawn(scene) == key
    assert "Tropical" in states.shot_weather_words(s.shots["Tropical rock"])
    path = str(tmp_path / "kept.blend")                           # Save As, and open it again
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    states.apply_shot(scene, "North mud")
    assert sea_now(scene.fresing) == b
    states.apply_shot(scene, "Tropical rock")
    assert sea_now(scene.fresing) == a and drawn(scene) == key


def test_twenty_random_seas_come_back(scene):
    """Saved, changed and used again: every value, and what the sea is built from, the same."""
    from fresing_render.blender import states, surroundings, world
    from fresing_render.core import sea_types as T
    s, rnd = scene.fresing, random.Random(866)
    s.background = "SEA"

    def shake():
        s.live_update = False
        s.sea.type = rnd.choice([t for t in T.ENUM_ORDER])
        for owner, names in ((s, states.sea_names() + ("sea_state", "sea_foam", "sea_moving", "water_level")), (s.sea, states.sea_group())):
            for k in names:
                p = owner.bl_rna.properties[k]
                if k in ("type", "quality") or rnd.random() < 0.4:
                    continue
                if p.type == "BOOLEAN":
                    v = rnd.random() < 0.5
                elif p.type == "ENUM":
                    v = rnd.choice([i.identifier for i in p.enum_items])
                elif p.type == "INT":
                    v = rnd.randint(p.soft_min, min(p.soft_max, 99))
                else:
                    v = rnd.uniform(max(p.soft_min, -30.0), min(p.soft_max, 60.0))
                setattr(owner, k, v)
        s.live_update = True
        world.apply(scene, s)
        world.apply(scene, s)          # (a water level at which the hull reads its bow the other way: noted a build later)

    def waves():
        return next(ob for ob in surroundings._objects(scene) if ob.get(surroundings.TAG) == "sea").data.materials[0]["fr_waves"]

    saved = {}
    for i in range(20):
        shake()
        name = f"Sea {i}"
        states.save_shot(scene, name)
        saved[name] = (sea_now(s), waves(), drawn(scene))
    assert len({k for *_v, k in saved.values()}) == 20
    order = list(saved)
    rnd.shuffle(order)
    for name in order:
        states.apply_shot(scene, name)
        assert (sea_now(s), waves()) == saved[name][:2], name     # drawn right at once
        world.apply(scene, s)
        assert drawn(scene) == saved[name][2], name


def test_the_picture_is_the_same(scene, tmp_path):
    """Rendered small: before saving, and after another sea and Use."""
    import numpy as np

    from fresing_render.blender import cameras, states
    s = scene.fresing
    s.env_show_in_view = True
    tropical(s)
    cameras.add_camera(scene, "ISO")
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.seed = 8, False, 1

    def shoot(name):
        r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 90, 100
        r.filepath = str(tmp_path / name)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(tmp_path / name))
        px = np.array(img.pixels[:])
        bpy.data.images.remove(img)
        return px

    r.image_settings.file_format = "PNG"
    states.save_shot(scene, "Tropical rock")
    states.apply_shot(scene, "Tropical rock")
    scene.cycles.samples, scene.cycles.use_denoising = 8, False
    one = shoot("one.png")
    north(s)
    other = shoot("other.png")
    states.apply_shot(scene, "Tropical rock")
    scene.cycles.samples, scene.cycles.use_denoising = 8, False
    two = shoot("two.png")
    assert np.abs(one - other).mean() > 0.02
    assert np.abs(one - two).mean() < 0.002


def test_an_older_scene_changes_nothing_of_the_sea_and_says_so_once(scene):
    from fresing_render.blender import states
    s = scene.fresing
    tropical(s)
    states.save_shot(scene, "Old")
    data = json.loads(s.shots["Old"].world)
    for k in states.sea_names() + ("sea",):
        del data[k]
    s.shots["Old"].world = json.dumps(data)
    north(s)
    now = states.sea_data(s)
    told = [w for w in states.apply_shot(scene, "Old") if "before the sea was kept" in w]
    assert len(told) == 1 and "'Old'" in told[0]
    assert states.sea_data(s) == now
    assert not [w for w in states.apply_shot(scene, "Old") if "sea" in w]
    assert not [c for c in states.start_scene_changes(scene, "Old") if c[0] == "sea" or c[0].startswith("sea.")]
    s.background = "COLOR"                                        # one that shows no sea has nothing to say
    states.save_shot(scene, "Studio")
    data = json.loads(s.shots["Studio"].world)
    del data["sea"]
    s.shots["Studio"].world = json.dumps(data)
    assert not [w for w in states.apply_shot(scene, "Studio") if "sea" in w]


def test_two_scenes_with_the_same_sea_do_not_build_it_again(scene, monkeypatch):
    from fresing_render.blender import states, surroundings
    s = scene.fresing
    tropical(s)
    states.save_shot(scene, "One")
    states.save_shot(scene, "Two")
    built = []
    for fn in ("_build", "_rebuild_sea", "_sea_values"):
        real = getattr(surroundings, fn)
        monkeypatch.setattr(surroundings, fn, lambda *a, _r=real, _n=fn, **k: (built.append(_n), _r(*a, **k))[1])
    states.apply_shot(scene, "One")
    states.apply_shot(scene, "Two")
    assert built == []
    s.sea_depth = 14.0
    assert built, "the counter does not count"


def test_build_says_what_it_puts_back_and_saves_it(scene):
    from fresing_render.blender import states
    s = scene.fresing
    tropical(s)
    states.save_shot(scene, "Start")
    assert states.start_scene_changes(scene, "Start") == []
    s.sea_depth = 15.0
    s.sea_cut_length = 80.0
    rows = states.start_scene_changes(scene, "Start", ["sea"])
    assert [r[0] for r in rows] == ["sea_depth", "sea_cut_length"]
    assert "Water depth 15" in states.start_scene_words(rows) and "Cut-away, length" in states.start_scene_words(rows)
    north(s)
    rows = states.start_scene_changes(scene, "Start")
    assert rows[0][:2] == ("sea.type", "Ocean type") and "North Sea → Tropical" in states.start_scene_words(rows)
    assert states.save_into_start_scene(scene, "Start", ["sea"])
    assert states.start_scene_changes(scene, "Start", ["sea"]) == []
    want = states.sea_data(s)
    s.sea.hs = 4.0
    rows = states.start_scene_changes(scene, "Start", ["sea"])
    assert "sea.hs" in [r[0] for r in rows] and "sea.type" not in [r[0] for r in rows]
    states.apply_shot(scene, "Start")
    assert states.sea_data(s) == want
    s.background = "COLOR"                                        # no sea seen on either side: nothing to say
    states.save_shot(scene, "Start")
    s.sea.type = "TROPICAL"
    assert states.start_scene_changes(scene, "Start", ["sea"]) == []


def test_a_template_keeps_the_sea(scene, tmp_path):
    from fresing_render.blender import ops_main, states
    from fresing_render.core.template import Template
    s = scene.fresing
    tropical(s)
    s.sea_uw_bits = 33.0
    want = sea_now(s)
    path = str(tmp_path / "sea.json")
    ops_main._template_from_scene(scene).save(path)
    north(s)
    s.sea_uw_bits = 80.0
    ops_main.apply_template(scene, Template.load(path))
    assert sea_now(s) == want
    old = Template.load(path)                                     # one made before: the sea stays, and it says so
    for k in states.sea_names() + ("sea",):
        old.background.pop(k)
    north(s)
    now = states.sea_data(s)
    ops_main.apply_template(scene, old)
    assert states.sea_data(s) == now and "before the sea was kept" in s.last_message


def test_the_queue_knows_another_sea(scene):
    """Frames of a stopped job are kept only when the sea is the same."""
    from fresing_render.blender import queue
    s = scene.fresing
    tropical(s)
    s.live_update = False
    one = dict(queue._scene_settings(s))
    s.sea_floor_kind = "MUD"
    assert dict(queue._scene_settings(s)) != one
    s.sea_floor_kind = "ROCK"
    assert dict(queue._scene_settings(s)) == one
    s.sea.hs = s.sea.hs + 1.0
    assert dict(queue._scene_settings(s)) != one


def test_a_pose_says_that_a_whole_vehicle_stays():
    from fresing_render.blender import build, states
    from fresing_render.blender import vehicle_rig as VR
    scene = fresh("test_car.step")
    body = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "Body")
    rig = VR.pick_body(scene, [body])
    VR.set_up(scene, rig.top, rig=rig)
    rig = scene.fresing.vehicle_rigs[0]
    assert rig.top.get(build.PROP_ROOT)
    states.save_pose(scene, "Start")
    rig.forward = 3.0
    states.save_pose(scene, "Away")
    states.save_shot(scene, "Away")
    assert states.pose_leaves(scene, scene.fresing.poses["Away"]) == []
    VR.back_to_start(scene, rig)
    at = rig.top.matrix_world.copy()
    for warnings in (states.pose_leaves(scene, scene.fresing.poses["Away"]), states.apply_shot(scene, "Away")):
        assert [w for w in warnings if "stays where it stands" in w and rig.name in w], warnings
    bpy.context.view_layer.update()
    assert (rig.top.matrix_world.translation - at.translation).length < 1e-6
    states.apply_pose(scene, "Start")
    assert states.pose_leaves(scene, scene.fresing.poses["Start"]) == []
