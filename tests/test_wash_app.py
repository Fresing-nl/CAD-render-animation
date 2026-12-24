"""Task 0838c in the app (Blender as a module, the thrusters test model): the propellers' streams follow the sliders, a film
keys them so any frame is right, clearing gives the panel's back, a tunnel that pushes to both sides has two streams."""
import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, sea_settings, surroundings  # noqa: E402
from fresing_render.blender import vessel_work as VW  # noqa: E402
from fresing_render.core import vessel_work as V  # noqa: E402
from fresing_render.core import wash as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "data", "test_thrusters.step")


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = tmp_path_factory.mktemp("wash")
    keep = list(ops_import._ROOT_OVERRIDE)
    ops_import._ROOT_OVERRIDE[:] = [str(folder / "cache")]
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    VW.set_up_test_model(bpy.context.scene)
    path = str(folder / "at sea.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    ops_import._ROOT_OVERRIDE[:] = keep
    fresing_render.unregister()


@pytest.fixture
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made)
    return bpy.context.scene


def stream(sc, n):
    return np.array([list(sc[V.prop(VW.stream_name(n, k))]) for k in range(W.POINTS)])


def mat():
    return next(m for m in bpy.data.materials if m.get("fr_env") == "water" and m.users)


def film(sc, *steps, tail=20.0):
    a = sc.fresing.animations.add()
    a.name, a.tail = "Work", tail
    for start, dur, mode, kw in steps:
        b = a.blocks.add()
        b.kind, b.start, b.duration, b.easing, b.vw_mode = "VESSEL", start, dur, "LINEAR", mode
        for k, v in kw.items():
            setattr(b, "vw_" + k, v)
    r = animation.bake(sc, a)
    assert not [w for w in r["warnings"] if "Vessel" in w], r["warnings"]
    return a


def test_the_sliders_move_the_streams_at_once(scene):
    """No Build: ahead one stream behind each azimuth, sideways out to the side the water goes, with the thrust."""
    v, nodes = scene.fresing.vessel_work, len(mat().node_tree.nodes)
    a, b, bow = (stream(scene, n) for n in range(3))
    assert a[3, 0] < a[0, 0] - 30 and np.allclose(a[:, 1], a[0, 1]) and abs(a[0, 1] - b[0, 1]) == pytest.approx(6.0, abs=0.1)
    assert a[:, 3].max() > 0.4 and bow[:, 3].max() == 0.0
    scene.fresing.weather.vessel_speed = 3.0
    slow = stream(scene, 0)
    assert slow[:, 3].max() < a[:, 3].max() and slow[3, 0] > a[3, 0]
    v.side, v.thrust, v.mode = "STBD", 0.9, "DP"                  # pushed to starboard: the water to port (+y)
    hard, bow = stream(scene, 0), stream(scene, 2)
    assert hard[3, 1] > hard[0, 1] + 10 and bow[3, 1] > bow[0, 1] + 5 and bow[:, 3].max() > 0.5
    v.thrust = 0.3
    assert stream(scene, 0)[3, 1] < hard[3, 1] - 3 and stream(scene, 0)[:, 3].max() < hard[:, 3].max()
    v.mode = "STILL"
    if VW.stored_layout(scene):
        assert all(stream(scene, n)[:, 3].max() == 0.0 for n in range(3))
    v.mode = "AHEAD"
    scene.fresing.weather.vessel_speed = 8.0
    assert np.allclose(stream(scene, 0), a, atol=1e-4) and len(mat().node_tree.nodes) == nodes


def test_an_ocean_types_current_carries_them(scene):
    v = scene.fresing.vessel_work
    v.side, v.thrust, v.mode = "STBD", 0.6, "DP"
    sea_settings.apply_type(scene, "NORTH_SEA")
    s = scene.fresing.sea
    s.current = 0.0
    still = stream(scene, 2)
    s.current, s.current_from = 0.5, 0.0                           # from ahead: it runs aft (-x)
    drift = stream(scene, 2)
    assert np.allclose(drift[:, 0] - still[:, 0], -0.5 * np.array(W.AGES), atol=0.05)
    assert scene[V.prop("rx")] == pytest.approx(0.5, abs=1e-3)


def test_a_film_is_right_at_any_frame_and_clear_gives_the_panel_back(scene):
    before = stream(scene, 0)
    a = film(scene, (4.0, 4.0, "STILL", {}), (14.0, 2.0, "DP", {"side": "STBD", "thrust": 0.8}))
    fps = animation.fps_of(a)
    assert json.loads(scene[VW.FILM])["end"] >= 30 * fps
    f = lambda t: animation.frame_of(a, t)                                        # noqa: E731
    seen = {}
    for fr in (f(1.0), f(6.0), f(9.0), f(15.0), f(30.0), f(9.0), f(1.0)):          # there and back
        scene.frame_set(fr)
        now = np.array([stream(scene, n) for n in range(3)])
        assert np.allclose(seen.setdefault(fr, now), now)
    assert np.allclose(seen[f(1.0)][0], before, atol=0.03)                         # the first frame: under way for long
    stopped, blows = seen[f(9.0)], seen[f(30.0)]
    assert stopped[0, 1, 3] == pytest.approx(0.0, abs=0.01) and stopped[0, 3, 3] > 0.1           # old water, no new
    assert blows[2, 3, 1] > blows[2, 0, 1] + 5 and blows[2, :, 3].max() > 0.5
    # its own numbers, worked out again: the thinned keys are within the tolerance
    at = VW._frame_of(VW.stored_layout(scene))
    end = json.loads(scene[VW.FILM])["end"]
    frames = np.arange(1, end + 1)
    m = W.moves(frames / fps, VW._commands(scene, frames), **at)
    st = VW.streams(VW.stored_layout(scene))[0]
    want = W.points(m, st, frames / fps)
    for fr in (f(5.5), f(12.0), f(14.7), f(20.0)):
        scene.frame_set(fr)
        assert np.allclose(stream(scene, 0), want[fr - 1], atol=0.05)
    animation.clear_keys(scene)
    assert VW.FILM not in scene and not VW.keyed(scene)
    assert np.allclose(stream(scene, 0), before, atol=1e-4)


def test_the_same_build_gives_the_same_keys(scene):
    steps = ((2.0, 3.0, "DP", {"side": "PORT", "thrust": 0.5}), (8.0, 2.0, "AHEAD", {"speed": 5.0}))

    def keys():
        return {(c.data_path, c.array_index): [tuple(k.co) for k in c.keyframe_points] for c in VW._scene_curves(scene)}
    a = film(scene, *steps)
    one = keys()
    assert any("fr_vw_s0_2" in p for p, _i in one)
    animation.bake(scene, a)
    assert keys() == one


def test_a_tunnel_that_pushes_both_ways_has_a_stream_per_opening(scene):
    assert "both" not in VW.stored_layout(scene)
    a = film(scene, (2.0, 2.0, "DP", {"side": "STBD", "thrust": 0.8}), (12.0, 4.0, "DP", {"side": "PORT", "thrust": 0.8}))
    surroundings.ensure(scene, scene.fresing)                     # (as every render does; the streams are keyed again)
    lay = VW.stored_layout(scene)
    assert lay["both"] == [2] and len(VW.streams(lay)) == 4
    names = {n.attribute_name for n in mat().node_tree.nodes if n.bl_idname == "ShaderNodeAttribute"}
    assert V.prop("s3_5") in names
    scene.frame_set(animation.frame_of(a, 11.0))
    port, stbd = stream(scene, 2), stream(scene, 3)
    assert port[:, 3].max() > 0.5 and stbd[:, 3].max() < 0.01
    scene.frame_set(animation.frame_of(a, 30.0))
    port, stbd = stream(scene, 2), stream(scene, 3)
    assert stbd[1:3, 3].max() > 0.4 and stbd[3, 1] < stbd[0, 1] - 5 and port[1, 3] < 0.01


def test_a_film_from_a_vessel_that_lies_still(scene):
    """The sea has no streams yet at Build: they are keyed when a render builds it."""
    scene.fresing.vessel_work.mode = "STILL"
    assert VW.stored_layout(scene) is None
    a = film(scene, (2.0, 2.0, "DP", {"side": "STBD", "thrust": 0.8}))
    surroundings.ensure(scene, scene.fresing)
    scene.frame_set(animation.frame_of(a, 1.0))
    assert stream(scene, 2)[:, 3].max() < 0.002                   # (the keys' tolerance)
    scene.frame_set(animation.frame_of(a, 20.0))
    assert stream(scene, 2)[:, 3].max() > 0.4


def test_a_film_in_which_nothing_changes_keys_nothing(scene):
    a = scene.fresing.animations.add()
    a.name, a.tail = "Plain", 3.0
    animation.bake(scene, a)
    assert VW.FILM not in scene and not VW.keyed(scene)


def test_an_older_projects_layout_still_reads(scene):
    lay = {"ahead": True, "hb": 6.0, "hl": 20.0, "mid": [0.0, 0.0], "sign": 1.0, "thrusters": [["AZIMUTH", -18.0, 3.0]]}
    st = VW.streams(lay)
    assert len(st) == 1 and st[0].dia > 1.0 and st[0].depth > 0.0
    assert surroundings.root_object() is not None
