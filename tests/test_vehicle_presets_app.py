"""Vehicle presets in Blender (task 0847b): the app's own on their models, saved and used again, a turned and renamed copy, the
all-terrain cranes "Ready for the road". Blender as a module."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, hook_tie, joints, lifting, vehicle_presets as VP, vehicle_rig as VR, workspaces  # noqa: E402
from fresing_render.core import vehicle_presets as P, vehicle_rig as V  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
LIB = os.path.join(os.path.dirname(fresing_render.__file__), "data", "lifting")
MODELS = {"Test car": "test_car.step", "Test truck": "test_truck.step"}


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(model=""):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if model:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, model), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def brought(name):
    return VP.load(next(p for n, p, w in VP.presets() if n == name and w == "Fresing Render"))


def set_all(scene, rig, values):
    js = VR.joints_of(scene, rig)
    for k, v in values.items():
        joints.set_value(js[k], v, use_limits=False)
    bpy.context.view_layer.update()


def off_the_sums(scene, rig, values) -> float:
    """m: the furthest a wheel stands from where the text says."""
    set_all(scene, rig, values)
    sp = VR.spec(rig)
    want, js = V.place(V.tidy(V.plan(sp)), values), VR.joints_of(scene, rig)
    T = np.array(rig.top.matrix_world) @ np.array(VR.frame(rig))
    return max(np.linalg.norm(np.array(js[V.key(i, s, "roll")].motion.matrix_world.translation)
                              - (T @ want[V.key(i, s, "roll")] @ np.append(V.centre(d), 1))[:3]) for i, s, d in V.stations(sp))


@pytest.mark.parametrize("name", list(MODELS))
def test_the_apps_own_presets_fit_their_models_and_are_as_the_finder_reads_them(name):
    scene = fresh(MODELS[name])
    root = build.model_roots(scene)[0]
    lk = VP.look(VP.target(scene, []), brought(name))
    assert lk.match.sure and not lk.match.gone
    rig, notes = VP.use(scene, lk)
    assert not notes and VR.look_like(rig) == "4 wheels on 2 axles" and rig.top == root
    by_preset = VR.spec(rig)
    assert off_the_sums(scene, rig, {"steer": 0.3, "1L.travel": 0.04, "2R.travel": -0.03}) < 1e-4
    VR.take_off(scene, rig)
    from fresing_render.blender import ops_vehicle_rig
    found = VR.spec(ops_vehicle_rig.example(scene, root))          # a changed test model or finder: make the presets again
    for a, b in zip(by_preset["axles"], found["axles"]):
        assert (a["suspension"], a["steered"]) == (b["suspension"], b["steered"])
        for s in "LR":
            assert a["sides"][s]["wheel"]["parts"] == b["sides"][s]["wheel"]["parts"]
            assert np.allclose(a["sides"][s]["wheel"]["at"], b["sides"][s]["wheel"]["at"], atol=2e-3)
            for k, v in b["sides"][s]["points"].items():
                assert np.allclose(a["sides"][s]["points"][k], v, atol=2e-3), (k, s)


def test_save_use_on_a_turned_renamed_copy(tmp_path):
    scene = fresh("test_car.step")
    root = build.model_roots(scene)[0]
    rig, _n = VP.use(scene, VP.look(root, brought("Test car")))
    rig.speed_top, rig.speed_acc, rig.ride_firm = 60.0, 1.2, 0.8
    assert not VR.is_stale(rig)
    path = VP.save(rig, "Mine", str(tmp_path))
    with pytest.raises(RuntimeError, match="name"):
        VP.save(rig, "  ", str(tmp_path))
    before = VR.spec(rig)
    VR.set_axle(rig, 0, travel=[-0.02, 0.02])
    with pytest.raises(RuntimeError, match="again"):
        VP.preset_of(rig, "x")
    VR.take_off(scene, rig)
    p = VP.load(path)
    assert p.spec["speeds"]["top"] == pytest.approx(60 / 3.6, abs=1e-3) and p.spec["ride"]["firm"] == 0.8
    root.matrix_world = root.matrix_world @ __import__("mathutils").Matrix.Rotation(2.0, 4, "Z")
    for o in VR.parts_below(root):
        o[build.PROP_NAME] = f"{o[build.PROP_NAME]} v2"
    knuckle = next(o for o in VR.parts_below(root) if o[build.PROP_NAME] == "Front L Upright v2")
    knuckle[build.PROP_NAME] = "Forging 77"
    lk = VP.look(root, p)
    assert len(lk.match.asks) == 1 and lk.match.asks[0].ids[0] == VR._uid(knuckle)
    rig, notes = VP.use(scene, lk, {lk.match.asks[0].part: lk.match.asks[0].ids[0]})
    assert not notes and rig.speed_top == pytest.approx(60, abs=0.1) and rig.ride_firm == pytest.approx(0.8)
    now = VR.spec(rig)
    assert [a["sides"]["L"] for a in now["axles"]] == [a["sides"]["L"] for a in before["axles"]]
    assert off_the_sums(scene, rig, {"steer": -0.3, "2L.travel": 0.05}) < 1e-4


def test_a_preset_that_does_not_fit_changes_nothing():
    scene = fresh("test_crane_a.step")
    root = build.model_roots(scene)[0]
    with pytest.raises(RuntimeError, match="does not fit"):
        VP.look(root, brought("Test truck"))
    assert not len(VR.rigs(scene)) and not len(scene.fresing.joints)
    assert not [ob.name for ob in bpy.data.objects if ob.get(hook_tie.TAG)]


def test_the_other_vehicle_is_refused_or_asked():
    scene = fresh("test_truck.step")
    root = build.model_roots(scene)[0]
    try:
        lk = VP.look(root, brought("Test car"))
    except RuntimeError:
        return
    assert not lk.match.sure or lk.match.gone


@pytest.mark.parametrize("name,road,axles", [("AT-40", 2, 3), ("AT-100", 3, 5), ("AT-250", 3, 6), ("AT-500", 4, 8)])
def test_the_cranes_go_on_the_road(name, road, axles):
    scene = fresh()
    c = lifting.place(bpy.context, os.path.join(LIB, name), location=(3.0, 2.0, 0.0), heading=0.7)
    assert lifting.apply_pose(scene, c, "Working")
    assert VP.why_not_ready(scene, c) == ""
    rig = VP.ready(scene, c)
    sp = VR.spec(rig)
    c = lifting.crane_named(scene, c.name)
    assert len(V.stations(sp)) == 2 * axles and V.steered(sp) == list(range(road)) and VP.mode_of(sp) == "ROAD"
    vals = lifting.values(scene, c)
    assert all(abs(v) < 1e-6 for k, v in vals.items() if k not in ("Hoist", "Hook tie")) and c.pose == "Travel"
    assert hook_tie.is_tied(scene, c) and vals == pytest.approx({k: 0.0 for k in vals} | hook_tie.values(scene, c), abs=1e-3)
    assert off_the_sums(scene, rig, {"steer": 0.3, "1L.travel": 0.05}) < 2e-4
    assert "crab" not in VR.joints_of(scene, rig) and rig.speed_top == pytest.approx(85, abs=0.1)
    VP.set_mode(scene, rig, "SITE")
    rig = VR.rigs(scene)[0]
    assert V.steered(VR.spec(rig)) == list(range(axles)) and rig.speed_top == pytest.approx(20, abs=0.1)
    assert off_the_sums(scene, rig, {"steer": 0.2, "crab": 0.3, "1L.travel": 0.0}) < 2e-4
    tyre = VR.joints_of(scene, rig)["1L.roll"].motion                   # crab alone: all wheels point the same way
    set_all(scene, rig, {"steer": 0.0, "crab": 0.3})
    d = {k: np.array(j.motion.matrix_world.to_3x3().col[2]) for k, j in VR.joints_of(scene, rig).items() if k.endswith(".roll")}
    one = next(iter(d.values()))
    assert tyre is not None and all(abs(abs(v @ one) - 1) < 1e-6 for v in d.values())
    at = np.array(rig.top.matrix_world.translation)
    rig.forward = 2.0
    bpy.context.view_layer.update()
    went = np.array(rig.top.matrix_world.translation) - at
    assert np.linalg.norm(went) == pytest.approx(2.0, abs=1e-3)
    assert math.remainder(math.atan2(went[1], went[0]) - 0.7, 2 * math.pi) == pytest.approx(0.3, abs=1e-3)
    n = len(scene.fresing.joints)
    rig = VP.ready(scene, c)                                             # again: the road, everything at rest
    assert VP.mode_of(VR.spec(rig)) == "ROAD" and len(scene.fresing.joints) < n
    lifting.remove(scene, lifting.crane_named(scene, c.name))
    assert not len(VR.rigs(scene)) and not len(scene.fresing.joints)
    assert not [ob.name for ob in bpy.data.objects if ob.get(hook_tie.TAG)]


def test_ready_says_why_not():
    scene = fresh()
    c = lifting.place(bpy.context, os.path.join(LIB, "KB-20"))
    with pytest.raises(RuntimeError, match="no all-terrain"):
        VP.ready(scene, c)
    c = lifting.place(bpy.context, os.path.join(LIB, "AT-40"), location=(20.0, 0.0, 0.0))
    a = scene.fresing.animations.add()
    a.name = "x"
    scene.fresing.lifting.loads.add().rig_state = "HUNG"
    scene.fresing.lifting.loads[0].hung_on = c.name
    with pytest.raises(RuntimeError, match="load hangs"):
        VP.ready(scene, c)
    assert not len(VR.rigs(scene)) and not animation.has_keys(scene)


def test_every_file_of_the_list_reads():
    assert {n for n, _p, w in VP.presets() if w == "Fresing Render"} >= set(MODELS)
    for _n, path, _w in VP.presets():
        assert isinstance(VP.load(path), P.Preset)
