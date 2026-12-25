"""Task 0836a: lamps that work in Blender (``blender/lamps.py``) on the bench of plain boxes."""

from __future__ import annotations

import math

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import lamps as core  # noqa: E402


@pytest.fixture()
def scene():
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        sc = bpy.context.scene
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.location = (12.0, 4.0, 2.0)
        sc.collection.objects.link(cam)
        sc.camera = cam
        yield sc
    finally:
        fresing_render.unregister()


def _sun(sc, el, **more):
    from fresing_render.core import weather
    for k, v in {"sun_el": el, "night": 1.0 if el < 0 else 0.0, "exposure": 0.0, "fog": 0.0, "mist": 0.0, "rain": 0.0,
                 **more}.items():
        sc[weather.prop(k)] = float(v)
    sc.update_tag()
    bpy.context.view_layer.update()


def _on(sc, word):
    from fresing_render.blender import lamps
    bpy.context.view_layer.update()
    return [w for name, w in lamps.power_now(sc) if word in name]


def test_headlamps_come_on_at_dusk(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "AUTO")
    _sun(scene, 40.0)
    assert max(_on(scene, "Dipped")) == 0.0
    _sun(scene, 2.0)
    half = max(_on(scene, "Dipped"))
    _sun(scene, -8.0)
    full = max(_on(scene, "Dipped"))
    assert 0.0 < half < full and half == pytest.approx(full * core.dusk(2.0), rel=1e-3)
    lamps.set_state(t, "OFF")
    assert max(_on(scene, "FR lamp light")) == 0.0


def test_no_weather_is_day(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "DRIVING")
    assert max(_on(scene, "Dipped")) == 0.0


def test_drivers_work_with_scripts_off(scene):
    """Every driver is a simple expression Blender reads without Python, also with one lamp set by hand."""
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.place(lamps_bench.truck(scene), 0, 0)
    sh = lamps_bench.place(lamps_bench.ship(scene), 0, 40)
    lamps.add(scene, t, "DRIVING")
    lamps.add(scene, sh, "UNDER_WAY", sea=True)
    lamps.set_lamp(t, "dipped.L", True)
    lamps.set_lamp(t, "turn.L", False)
    _sun(scene, -8.0)
    n = 0
    for o in scene.objects:
        for owner in (o, o.data):
            ad = getattr(owner, "animation_data", None)
            for fc in ad.drivers if ad else ():
                n += 1
                d = fc.driver
                assert d.is_valid and (d.type == "AVERAGE" or d.is_simple_expression), d.expression
                assert len(d.expression) < 256
    assert n > 20


def test_real_light_flashes_as_the_formula(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "HAZARD", seed=0.37)
    _sun(scene, 40.0)
    fps = scene.render.fps / scene.render.fps_base
    peak = max(max(_at(scene, f, "indicator")) for f in range(1, 40))
    for f in (1, 7, 12, 13, 20, 33, 250):
        for w in _at(scene, f, "indicator"):
            if w or core.blink("INDICATOR", f / fps, 0.37) > 0.02:
                assert w / peak == pytest.approx(core.blink("INDICATOR", f / fps, 0.37), abs=0.02)


def _at(sc, frame, word):
    from fresing_render.blender import lamps
    sc.frame_set(frame)
    return [w for name, w in lamps.power_now(sc) if word in name]


def test_beacon_turns_right_at_any_frame(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "WORKING", seed=0.0)
    lob = next(o for o in scene.objects if lamps.LIGHT in o and "Beacon" in o.name)
    fps = scene.render.fps / scene.render.fps_base

    def turned(frame):
        scene.frame_set(frame)
        return lob.evaluated_get(bpy.context.evaluated_depsgraph_get()).rotation_euler[2]
    a, b = turned(3), turned(11)
    want = -2 * math.pi * (core.phase("BEACON", 11 / fps, 0.0) - core.phase("BEACON", 3 / fps, 0.0))
    assert math.cos(b - a - want) == pytest.approx(1.0, abs=1e-4)
    turned(200)
    assert turned(3) == pytest.approx(a, abs=1e-6)


def test_far_lamps_light_nothing(scene):
    """The distance goes to whichever camera is in use."""
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "DRIVING")
    _sun(scene, -8.0)
    assert max(_on(scene, "Dipped")) > 0.0
    far = bpy.data.objects.new("far", bpy.data.cameras.new("far"))
    far.location = (900.0, 0.0, 2.0)
    scene.collection.objects.link(far)
    scene.camera = far
    scene.frame_set(2)
    scene.frame_set(3)
    assert max(_on(scene, "Dipped")) == 0.0
    scene.fresing.lamp_lights = "ALL"
    assert max(_on(scene, "Dipped")) > 0.0


def test_few_normal_all(scene):
    from fresing_render.blender import lamps, lamps_bench
    lamps.add(scene, lamps_bench.truck(scene), "DRIVING")
    n = {}
    for v in core.REAL_ORDER:
        scene.fresing.lamp_lights = v
        n[v] = len(lamps.power_now(scene))
    assert n["FEW"] < n["NORMAL"] < n["ALL"]
    scene.fresing.lamp_lights = "NORMAL"
    assert len(lamps.power_now(scene)) == n["NORMAL"]                 # nothing left over from the others
    assert sum(1 for o in bpy.data.lights) == n["NORMAL"]


def test_beams_in_the_air_only_in_mist_with_the_lamp_on(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "DRIVING")

    def shown():
        dg = bpy.context.evaluated_depsgraph_get()
        return {o[lamps.BEAM] for o in scene.objects if lamps.BEAM in o and not o.evaluated_get(dg).hide_render}
    _sun(scene, -8.0)
    assert shown() == set()                                           # clear air
    _sun(scene, -8.0, mist=20.0)
    assert shown() == {"low"}
    _sun(scene, -8.0, rain=0.5)
    assert shown() == {"low"}
    lamps.set_state(t, "OFF")
    _sun(scene, -8.0, mist=20.0)
    assert shown() == set()


def test_the_bench_follows_the_rules_places(scene):
    from fresing_render.blender import lamps_bench as b
    road = {"truck": (b.truck_lamps(), 1.25), "trailer": (b.trailer_lamps(), 1.275), "van": (b.van_lamps(), 1.0)}
    for name, (rows, half) in road.items():
        assert core.check(rows) == [], name
        # a trailer's side reflectors sit in the strip under the body: the rule allows 1200 mm there
        assert [t for t in core.places(rows, half) if not t.startswith("reflex_")] == [], name
    ship = {p.name: p for p in b.ship_lamps()}
    assert core.check(list(ship.values())) == []
    assert ship["masthead"].at[2] - 2.5 >= 6.0                                 # COLREG annex I 2(a): 6 m over the hull
    assert ship["side.L"].at[2] - 2.5 <= 0.75 * (ship["masthead"].at[2] - 2.5)              # 2(g)
    assert ship["towing"].at[2] > ship["stern"].at[2] and ship["masthead"].at[2] > ship["side.L"].at[2]


def test_one_lamp_by_hand(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    scene.fresing.lamp_lights = "ALL"
    lamps.add(scene, t, "DRIVING")
    _sun(scene, 40.0)
    assert lamps.set_lamp(t, "dipped.L", True) == 1
    assert sum(w > 0 for w in _on(scene, "Dipped")) == 2              # its two parts (far and near), not the right lamp's
    lamps.set_lamp(t, "dipped.L", None)
    assert max(_on(scene, "Dipped")) == 0.0
    _sun(scene, -8.0)
    n = sum(w > 0 for w in _on(scene, "Dipped"))
    lamps.set_lamp(t, "dipped.L", False)
    assert sum(w > 0 for w in _on(scene, "Dipped")) == n - 2
    assert lamps.set_lamp(t, "no such lamp", True) == 0


def test_a_keyed_state_switches_at_its_frame(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.trailer(scene)
    lamps.add(scene, t, "DRIVING")
    lamps.key_state(t, "DRIVING", 1)
    lamps.key_state(t, "BRAKING", 10)
    assert max(_at(scene, 9, "Stop")) == 0.0 and max(_at(scene, 10, "Stop")) > 0.0


def test_equal_vehicles_share_their_meshes(scene):
    from fresing_render.blender import lamps, lamps_bench
    a = lamps_bench.truck(scene)
    lamps.add(scene, a, "DRIVING")
    meshes = len(bpy.data.meshes), len(bpy.data.materials)
    b = lamps_bench.place(lamps_bench.truck(scene), 0, 5)
    lamps.add(scene, b, "OFF")
    assert (len(bpy.data.meshes), len(bpy.data.materials)) == meshes
    assert {lamps.state_of(a), lamps.state_of(b)} == {"DRIVING", "OFF"}
    assert lamps.carriers(a)[0][core.prop("low")] == core.DUSK and lamps.carriers(b)[0][core.prop("low")] == 0.0


def test_taking_the_vehicle_out_takes_its_lights_out(scene):
    from fresing_render.blender import lamps, lamps_bench
    t = lamps_bench.truck(scene)
    lamps.add(scene, t, "DRIVING")
    for o in [o for o in scene.objects if lamps_bench.TAG in o]:
        bpy.data.objects.remove(o)
    assert lamps.refresh(scene) == 0
    assert not [o for o in scene.objects if lamps.LIGHT in o or lamps.BEAM in o] and lamps.SCENE not in scene


def test_a_scene_without_lamps_is_left_alone(scene):
    """An older project: nothing is made, and today's work lights stay as they are."""
    from fresing_render.blender import lamps, weather_sky
    bpy.ops.mesh.primitive_cube_add()
    part = bpy.context.object
    ob = weather_sky.add_work_light(scene, part, kind="SPOT")
    before = sorted(o.name for o in bpy.data.objects), ob.data.energy, scene.cycles.transparent_max_bounces
    keys = set(scene.keys())
    assert lamps.refresh(scene) == 0
    lamps.after_weather(scene)
    assert (sorted(o.name for o in bpy.data.objects), ob.data.energy, scene.cycles.transparent_max_bounces) == before
    assert set(scene.keys()) == keys and not bpy.data.materials.get("FR lamp housing")
    assert scene.fresing.lamp_lights == "NORMAL"


def _render(sc, cam_at, look, tmp_path, name, size=(48, 32), samples=8):
    import numpy as np
    from mathutils import Matrix, Vector
    cam = sc.camera
    cam.data.lens, at = 85.0, Vector(cam_at)
    cam.matrix_world = Matrix.Translation(at) @ (Vector(look) - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 100
    sc.view_settings.view_transform = "Raw"
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.filepath = str(tmp_path / f"{name}.exr")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    a = np.array(im.pixels[:]).reshape(size[1], size[0], -1)[..., :3]
    bpy.data.images.remove(im)
    return a


def _one(sc, lamp, state, sea=False, seed=0.0):
    from fresing_render.blender import lamps
    me = lamps.mesh_of("one", [lamp])
    ob = bpy.data.objects.new("one", me)
    sc.collection.objects.link(ob)
    lamps.add(sc, ob, state, sea=sea, seed=seed, lights=False)
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.node_tree.nodes.clear()
    return ob


def test_picture_side_light_vanishes_from_the_other_side(scene, tmp_path):
    _one(scene, core.Lamp("side.L", "side_red", (0, 0, 0), (1, 0, 0), 0.2, 0.2), "UNDER_WAY", sea=True)
    _sun(scene, -8.0)
    port = _render(scene, (3, 3, 0), (0, 0, 0), tmp_path, "port")
    star = _render(scene, (3, -3, 0), (0, 0, 0), tmp_path, "star")
    assert port[..., 0].max() > 0.5 and port[..., 0].max() > 10 * port[..., 1].max()          # red
    assert star.max() < 0.02


def test_picture_the_glass_flashes_as_the_light(scene, tmp_path):
    _one(scene, core.Lamp("t", "indicator", (0, 0, 0), (1, 0, 0), 0.2, 0.2), "HAZARD", seed=0.37)
    _sun(scene, -8.0)
    fps = scene.render.fps / scene.render.fps_base
    got = {}
    for f in (1, 6, 9, 14, 20):
        scene.frame_set(f)
        got[f] = float(_render(scene, (4, 0, 0), (0, 0, 0), tmp_path, f"f{f}", samples=4)[..., 0].max())
    want = {f: core.blink("INDICATOR", f / fps, 0.37) for f in got}
    assert max(want.values()) > 0.9 and min(want.values()) < 0.1
    top = max(got.values())
    for f in got:
        assert got[f] / top == pytest.approx(want[f], abs=0.12), (got, want)


def test_picture_a_beacon_turns_clockwise_with_its_light(scene, tmp_path):
    """R65 5.4: clockwise seen from above; its glass flashes towards you when the light points at you."""
    from mathutils import Vector

    from fresing_render.blender import lamps
    ob = _one(scene, core.Lamp("b", "beacon", (0, 0, 0), (1, 0, 0), 0.2, 0.2), "WORKING")
    lamps.refresh(scene)
    lob = next(o for o in scene.objects if lamps.LIGHT in o)
    fps = scene.render.fps / scene.render.fps_base
    f = next(f for f in range(1, 40) if abs(core.phase("BEACON", f / fps, 0.0) - 0.25) < 0.05)       # a quarter round
    scene.frame_set(f)
    _sun(scene, -8.0)
    aim = lob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.to_3x3() @ Vector((0, 0, -1))
    aim.normalize()                                                    # (a light is made very small: no cone of lines in the view)
    assert aim.y < -0.8                                                # from +x to the right: -y
    lob.hide_render = True
    right = _render(scene, (0, -4, 0), (0, 0, 0), tmp_path, "right", samples=4)[..., 0].max()
    left = _render(scene, (0, 4, 0), (0, 0, 0), tmp_path, "left", samples=4)[..., 0].max()
    assert ob and right > 2.0 * left


def test_picture_night_exposure_is_taken_off(scene, tmp_path):
    _one(scene, core.Lamp("t", "tail", (0, 0, 0), (1, 0, 0), 0.2, 0.2), "PARKED")
    _sun(scene, -8.0)
    a = _render(scene, (4, 0, 0), (0, 0, 0), tmp_path, "a", samples=4)[..., 0].max()
    _sun(scene, -8.0, exposure=4.0)
    b = _render(scene, (4, 0, 0), (0, 0, 0), tmp_path, "b", samples=4)[..., 0].max()
    assert b == pytest.approx(a / 16.0, rel=0.05)


def test_picture_a_reflector_shines_only_back_to_the_light(scene, tmp_path):
    from mathutils import Matrix, Vector
    _one(scene, core.Lamp("r", "reflector_red", (0, 0, 0), (1, 0, 0), 0.4, 0.4), "OFF")
    _sun(scene, -8.0)
    light = bpy.data.lights.new("l", "SPOT")
    light.energy, light.spot_size = 200.0, 0.4
    lob = bpy.data.objects.new("l", light)
    scene.collection.objects.link(lob)

    def seen_from(cam, lamp):
        at = Vector(lamp)
        lob.matrix_world = Matrix.Translation(at) @ (-at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        return _render(scene, cam, (0, 0, 0), tmp_path, "r", samples=16)[8:24, 16:32, 0].mean()
    beside = seen_from((8, 1, 0), (8, 1.2, 0.2))
    across = seen_from((8, 1, 0), (6, -5.5, 0))
    assert beside > 8 * across
    light.energy = 0.0
    assert seen_from((8, 1, 0), (8, 1.2, 0.2)) < 1e-4


def test_the_fog_leaves_beams_alone(scene):
    """The weather's fog group gets the lamps' own pass, once; without lamps it is as before."""
    from fresing_render.blender import lamps, lamps_bench, weather, weather_sky
    s = scene.fresing
    s.background = "SKY"
    s.weather.enabled = True
    weather.use_preset(scene, "SEA_MIST")
    ng = scene.compositing_node_group
    assert ng.name == weather_sky.FOG_GROUP and ng.nodes.get(lamps.AIR) is None
    n = len(ng.nodes)
    lamps.add(scene, lamps_bench.truck(scene), "DRIVING")
    assert ng.nodes.get(lamps.AIR) is not None and lamps.AIR in {a.name for a in scene.view_layers[0].aovs}
    m = len(ng.nodes)
    lamps.refresh(scene)
    weather.use_preset(scene, "SEA_MIST")
    assert len(scene.compositing_node_group.nodes) == m == n + 2
    weather.use_preset(scene, "CLEAR_DAY")                            # the fog goes and comes back: the lamps' pass too
    weather.use_preset(scene, "SEA_MIST")
    assert scene.compositing_node_group.nodes.get(lamps.AIR) is not None


def test_on_the_3d_page_each_vehicle_glows_by_its_own_state(scene, tmp_path):
    import json
    import struct

    from fresing_render.blender import lamps, lamps_bench, web3d
    a = lamps_bench.truck(scene)
    b = lamps_bench.place(lamps_bench.truck(scene), 0, 5)
    lamps.add(scene, a, "BRAKING")
    lamps.add(scene, b, "OFF")
    _sun(scene, -8.0)
    out = tmp_path / "l.glb"
    web3d.export(scene, str(out), size=256, hide_names=False, page=False, light="LIVE")
    d = out.read_bytes()
    doc = json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])
    assert "KHR_lights_punctual" not in json.dumps(doc)               # it lights nothing
    names = [n.get("name", "") for n in doc["nodes"]]
    assert not [n for n in names if "glow" in n or "beam" in n or "lamp light" in n]
    lit = {m["name"]: max(m.get("emissiveFactor", [0])) > 0 for m in doc["materials"]}
    tail = [k for k in lit if k.startswith("lamp stop stop source")]
    assert sorted(lit[k] for k in tail) == [False, True]
    assert not any(v for k, v in lit.items() if "housing" in k or "main high" in k)
