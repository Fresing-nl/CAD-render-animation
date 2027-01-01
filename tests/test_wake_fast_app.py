"""Task 0838d: a fast boat in the app – the thrusters test model at a quarter of its size (a 10 m boat), its Speed up to
45 knots: she lifts and trims, the hollow and the spray come and go, a film with a change of speed, a line she sails."""

from __future__ import annotations

SECS = 143      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import sail_scenes as S  # noqa: E402
from sail_scenes import update  # noqa: E402


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    import fresing_render
    S.empty()
    fresing_render.register()
    root = S.model()
    root.matrix_basis = Matrix.Scale(0.25, 4) @ root.matrix_basis
    update()
    sc = bpy.context.scene
    S.sea(sc, level=1.0)
    sc.fresing.weather.bow = "POS_X"
    sc.fresing.vessel_work.mode = "AHEAD"
    sc.fresing.weather.vessel_speed = 6.0
    path = str(tmp_path_factory.mktemp("fast") / "boat.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made)
    return bpy.context.scene


def WF():
    from fresing_render.blender import wake_fast
    return wake_fast


def speed(sc, kn):
    sc.fresing.weather.vessel_speed = kn
    update()


def hull(sc):
    from fresing_render.blender import build
    return max(build.iter_parts(sc), key=lambda o: o.dimensions.x if o.type == "MESH" else 0.0)


def layout(sc):
    from fresing_render.blender import vessel_work
    return vessel_work.stored_layout(sc)


def lean(ob, M0):
    """(how it moved since ``M0``, degrees the bow is up)."""
    d = ob.matrix_world @ M0.inverted()
    v = d.to_3x3() @ Vector((layout(bpy.context.scene)["sign"], 0.0, 0.0))
    return d, math.degrees(math.asin(max(-1.0, min(1.0, v.z / v.length))))


def close(a, b, tol=1e-4):
    return max(abs(x - y) for r, q in zip(a, b) for x, y in zip(r, q)) < tol


def test_speed_goes_to_45_and_a_slow_boat_has_nothing_new(scene):
    speed(scene, 60.0)
    assert scene.fresing.weather.vessel_speed == 45.0
    b = scene.fresing.animations.add().blocks.add()
    b.vw_speed = 80.0
    assert b.vw_speed == 45.0
    speed(scene, 6.0)
    sea = WF()._sea()
    assert sea.modifiers.get(WF().MOD) is None and WF().KEY not in sea and not WF()._sprays()
    from fresing_render.blender import vessel_motion as VM
    assert VM.rig("vessel") is None and WF().words(scene) == []


def test_the_slider_lifts_her_and_opens_the_hollow_at_once(scene):
    from fresing_render.blender import vessel_motion as VM, wake
    ob = hull(scene)
    M0 = ob.matrix_world.copy()
    speed(scene, 25.0)
    boat, p = WF().boat(scene), WF().now(scene)
    assert boat.length == pytest.approx(9.9, abs=0.5) and p.planes > 0.9
    d, up = lean(ob, M0)
    assert up == pytest.approx(math.degrees(p.trim), abs=0.02) and up > 1.0
    lay = layout(scene)
    o = WF()._origin(WF()._sea())
    at = Vector((o.x + lay["mid"][0] + lay["sign"] * (boat.stern + boat.lcg), o.y + lay["mid"][1], scene.fresing.water_level))
    assert (d @ at).z - at.z == pytest.approx(p.rise, abs=0.02)            # at her weight
    mod = WF()._sea().modifiers[WF().MOD]
    assert WF()._sea().modifiers[-1] == mod and len(WF()._sprays()) == 1
    tree = next(iter(wake._sea_nodes())).node_tree
    assert tree["fr_wake_tree"] == "straight" and tree["fr_wake_fast"]
    # another speed: only the number changes, nothing is made
    names = (len(bpy.data.objects), len(bpy.data.node_groups), len(bpy.data.materials))
    speed(scene, 32.0)
    assert (len(bpy.data.objects), len(bpy.data.node_groups), len(bpy.data.materials)) == names
    assert lean(ob, M0)[1] == pytest.approx(math.degrees(WF().now(scene).trim), abs=0.03)
    # no Python in what plays
    for x in (*WF()._sprays(), WF()._sea(), VM.rig("vessel")):
        for fc in x.animation_data.drivers if x.animation_data else ():
            assert fc.driver.type != "SCRIPTED" or fc.driver.is_simple_expression
    # slow again, and off: as it was
    speed(scene, 6.0)
    assert close(ob.matrix_world, M0) and WF()._sea().modifiers.get(WF().MOD) is None and not WF()._sprays()
    assert not next(iter(wake._sea_nodes())).node_tree["fr_wake_fast"] and VM.rig("vessel") is None


def test_with_vessel_motion_both_and_still_parts_stay(scene):
    from fresing_render.blender import vessel_motion as VM
    ob = hull(scene)
    M0 = ob.matrix_world.copy()
    speed(scene, 25.0)
    trim = math.degrees(WF().now(scene).trim)
    scene.fresing.vessel.enabled = True
    update()
    ups = []
    for f in range(1, 200, 9):
        scene.frame_set(f)
        ups.append(lean(ob, M0)[1])
    assert np.ptp(ups) > 0.05 and abs(np.mean(ups) - trim) < 1.5
    # a part held Still, one held Level, on the waves with the trim
    from fresing_render.blender import build
    other = [o for o in build.iter_parts(scene) if o.type == "MESH" and o != ob][:2]
    rest = {}
    with VM.at_rest(scene):
        update()
        for o in other:
            rest[o.name] = o.matrix_world.copy()
    for o, mode in zip(other, ("STILL", "LEVEL")):
        VM.add_marks(scene, [o], mode)
    VM.sync(scene)
    for f in (10, 77, 150):
        scene.frame_set(f)
        assert close(other[0].matrix_world, rest[other[0].name], 2e-3)
        assert abs(lean(other[1], rest[other[1].name])[1]) < 0.02


def test_a_film_that_speeds_up_is_right_at_any_frame_and_after_opening(scene, tmp_path):
    from fresing_render.blender import animation, wake
    ob = hull(scene)
    M0 = ob.matrix_world.copy()

    def go():
        r = animation.bake(scene, scene.fresing.animations[0])
        assert not [w for w in r["warnings"] if "wake" in w]
        update()
    a = S.film(scene, 4.0)
    b = a.blocks[0]
    a.tail, b.start, b.duration, b.vw_mode, b.vw_speed = 4.0, 2.0, 4.0, "AHEAD", 30.0
    go()
    assert wake.film(scene) is not None
    end = scene.frame_end

    def look(frames):
        out = []
        for f in frames:
            scene.frame_set(f)
            out.append((lean(ob, M0)[1], scene["fr_vw_ahead"]))
        return np.array(out)
    frames = [1, 40, 90, 110, 130, end]
    first = look(frames)
    want = [math.degrees(WF().core.running(WF().boat(scene), k).trim) for k in first[:, 1]]
    assert first[0, 1] == pytest.approx(6.0) and first[-1, 1] == pytest.approx(30.0)
    assert np.allclose(first[:, 0], want, atol=0.06) and first[0, 0] == pytest.approx(0.0, abs=0.01) and first[-1, 0] > 1.0
    assert np.allclose(look(frames[::-1])[::-1], first, atol=1e-4)               # any order
    go()
    assert np.allclose(look(frames), first, atol=1e-4)                           # the same Build again
    path, name = str(tmp_path / "film.blend"), ob.name
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc, o = bpy.context.scene, bpy.data.objects[name]
    for f, (up, kn) in zip(frames, first):
        sc.frame_set(f)
        assert lean(o, M0)[1] == pytest.approx(up, abs=1e-3) and sc["fr_vw_ahead"] == pytest.approx(kn)


def test_the_words_say_the_angle_and_a_speed_beyond_her_kind(scene):
    from fresing_render.blender import vessel_work as VW
    speed(scene, 6.0)
    assert WF().work_words(scene, VW.words(scene)) == VW.words(scene) and "19.5" in VW.words(scene)
    speed(scene, 30.0)
    said = WF().work_words(scene, VW.words(scene))
    assert "19.5" not in said and "each side" in said
    assert any("She planes" in w for w in WF().words(scene))
    speed(scene, 45.0)
    assert any("Faster than a hull like this usually goes" in w for w in WF().words(scene))


def test_a_boat_on_a_line_lies_the_same_way(scene):
    from fresing_render.blender import animation, vessel_motion as VM, vessel_sail as VS
    from fresing_render.blender import build
    speed(scene, 25.0)
    trim = math.degrees(WF().now(scene).trim)
    S.no_camera(scene)
    scene.fresing.vessel.enabled = True
    sh = VS.add(scene, [build.model_roots(scene)[0]], "Runner")
    assert sh.own
    VS.set_line(sh, [VS.start_of(scene, sh), (400.0, 0.0)])
    sh.begins, sh.speed = "SAILING", 25.0
    ob = hull(scene)
    with VM.at_rest(scene):
        update()
        M0 = ob.matrix_world.copy()
    update()
    live = [(scene.frame_set(f), lean(ob, M0)[1])[1] for f in range(1, 200, 9)]
    assert abs(np.mean(live) - trim) < 1.5
    a = S.film(scene, 8.0)
    a.blocks[0].vw_mode, a.blocks[0].vw_speed = "AHEAD", 25.0
    animation.bake(scene, a)
    ups = []
    for f in range(1, scene.frame_end, 9):
        scene.frame_set(f)
        ups.append(lean(ob, M0)[1])
    assert abs(np.mean(ups) - trim) < 1.5 and (ob.matrix_world @ M0.inverted()).translation.length > 20.0


def test_stopping_boat_rides_the_passing_crest_even_at_zero_knots(scene, tmp_path):
    from fresing_render.blender import animation, wake
    ob = hull(scene)
    rest = ob.matrix_world.copy()
    speed(scene, 26.)
    a = S.film(scene, 4.)
    b = a.blocks[0]
    a.tail, b.start, b.duration, b.vw_mode = 10., 2., 1.5, "STILL"
    report = animation.bake(scene, a)
    update()
    assert not [w for w in report["warnings"] if "wake" in w]
    film = wake.film(scene)
    assert film["ride"]
    assert any(i.get("fr_wake_map") and "following" in i.filepath and i.users for i in bpy.data.images)

    def visit(t):
        scene.frame_set(round(t*film["fps"]))
        assert scene["fr_vw_ahead"] == pytest.approx(0., abs=1.e-4)
        return lean(ob, rest)[1]
    times = (4.5, 5., 5.5, 6., 7., 8., 10.)
    first = [visit(t) for t in times]
    assert np.ptp(first) > .1
    assert [visit(t) for t in reversed(times)] == pytest.approx(first[::-1], abs=.001)

    # Read the actual three-row EXR in Cycles. Sample in front of the stopped bow too.
    import test_wake_app as app
    visit(5.)
    p = wake._passages(scene, film["end"], film["fps"])
    img = next(i for i in bpy.data.images if i.get("fr_wake_map") == "following")
    h = wake._hull(scene, layout(scene), 1.)
    groups = p.groups[0], p.groups[1].shape[1], img
    t = scene.frame_current / film["fps"]
    x, y = np.meshgrid(np.linspace(-10., 15., app.NX), np.linspace(-6., 6., app.NY))
    x, y = x.ravel() + layout(scene)["mid"][0], y.ravel() + layout(scene)["mid"][1]

    def build(b, xs, ys):
        a = b.math("ADD", xs, wake.channel(b, "sx"))
        d = b.math("ADD", ys, wake.channel(b, "sy"))
        z, slope = wake.following(b, {"groups": groups}, a, d, {"hb": h.hb, "outside": 1.}, True)
        return [z, *slope]

    # The render helper hides the original scene. Restore it before testing
    # Clear keys, which measures the visible hull again.
    visible = [o for o in scene.objects if not o.hide_render]
    got = app._render(build, x, y, tmp_path, 3)
    for o in visible:
        o.hide_render = False
    update()
    def height(a, d):
        return wake.W.fields(p, a, d, t, h)["kelvin"]
    want = height(x, y)
    assert np.abs(want).max() > .02
    np.testing.assert_allclose(got[:, 0], want, atol=.0002)
    for i, (dx, dy) in enumerate(((.001, 0.), (0., .001)), 1):
        gradient = (height(x+dx, y+dy)-height(x-dx, y-dy))/.002
        np.testing.assert_allclose(got[:, i], gradient, atol=.001)

    animation.clear_keys(scene)
    speed(scene, 6.)
    assert wake.film(scene) is None
    assert lean(ob, rest)[1] == pytest.approx(0., abs=.01)
    speed(scene, 26.)
    assert lean(ob, rest)[1] > 1.
