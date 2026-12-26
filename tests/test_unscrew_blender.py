"""Screws and nuts unscrew along the slider (task 0480j) in Blender as a Python module, on the spindle unit
(``test_sequence.step``: four ISO 4762 M8x30 cap screws, an SKF KM 5 locknut M25x1.5) taken apart realistically: the
window's slider (and so a saved scene / the turntable, which show a view through ``show_view``), the Off switch, the
step's keys, and the web page's clip. The pure parts: ``tests/test_unscrew.py``."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, xviews  # noqa: E402
from fresing_render.core import unscrew as U  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")
SCREW = "ISO 4762 M8x30"
NUT = "SKF KM 5 Locknut M25x1.5"


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


@pytest.fixture(scope="module")
def sc():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    s = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    unit = next(o for o in s.objects if o.get("fr_name") == "SPINDLE.UNIT")
    v = s.fresing.exploded_views.add()
    v.name, v.target, v.kind, v.spread = "Take apart", unit["fr_uid"], "REALISTIC", 1.0
    xviews._S["quiet"] = True
    s.fresing.exploded_views_index = 0
    xviews._S["quiet"] = False
    xviews.show(s, 0.0)
    return s


def obs(s, name):
    return [o for o in s.objects if o.get("fr_name") == name]


def world(o):
    bpy.context.view_layer.update()
    return np.array(o.matrix_world)


def turn_about_axis(o, m0, m1):
    """The angle (radians, right-hand about the way the piece travels) between two world places of ``o``."""
    sp = xviews._S["spins"][xviews.uid_of(o)]
    d_world = m0[:3, :3] @ np.asarray(sp[1], float)
    r = m1[:3, :3] @ m0[:3, :3].T
    ang = math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2)))
    axis = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]])
    return ang if float(axis @ d_world) >= 0 else -ang


def test_the_screws_and_the_locknut_turn_the_rest_does_not(sc):
    v = xviews.active_view(sc)
    assert v.unscrew and v.unscrew_mode == "AUTO"                 # on by itself for the realistic kind
    xviews.show(sc, 1.0)
    turning = {xviews.name_of(xviews.model(sc).by_uid[u]): sp for u, sp in xviews._S["spins"].items()}
    assert set(turning) == {SCREW, NUT}
    assert sum(1 for u in xviews._S["spins"] if xviews.name_of(xviews.model(sc).by_uid[u]) == SCREW) == 4
    assert turning[SCREW][2].turns == U.CAP and turning[SCREW][2].pitch == pytest.approx(0.00125)
    assert turning[NUT][2].pitch == pytest.approx(0.0015) and 1.0 < turning[NUT][2].turns < U.CAP
    assert xviews.unscrew_words(sc, v) == "4 screws and 1 nut turn out (at most 8 turns shown)"   # task 0696
    xviews.show(sc, 0.0)


def test_the_slider_turns_a_screw_about_its_axis_as_it_moves(sc):
    xviews.show(sc, 0.0)
    s = obs(sc, SCREW)[0]
    cad = world(s)
    uid = xviews.uid_of(s)
    xviews.show(sc, 1.0)
    sp = xviews._S["spins"][uid]
    w = xviews._S["windows"].get(uid)
    th = sp[2]
    for shown in (0.0, 0.01, 0.05, 0.12, 0.5):
        xviews.show(sc, shown)
        share = xviews.X.share_at(w, shown)
        m = world(s)
        want = U.angle(th, share) % (2 * math.pi)
        got = turn_about_axis(s, cad, m) % (2 * math.pi)
        assert min(abs(got - want), 2 * math.pi - abs(got - want)) < 1e-3, (shown, got, want)
        # a point on its axis moved only along the axis (it turns about itself, it does not wander)
        p = np.append(np.asarray(sp[0], float), 1.0)
        move = (m @ p - cad @ p)[:3]
        d = cad[:3, :3] @ np.asarray(sp[1], float)
        assert np.linalg.norm(move - (move @ d) * d) < 1e-6
        assert move @ d >= -1e-9                                    # out, head first
    xviews.show(sc, 0.0)
    assert np.abs(world(s) - cad).max() < 1e-6                      # 0 %: exactly the CAD place


def test_off_slides_them_out_without_turning(sc):
    v = xviews.active_view(sc)
    s = obs(sc, NUT)[0]
    xviews.show(sc, 0.0)
    cad = world(s)
    xviews.show(sc, 1.0)
    on = world(s)
    v.unscrew = False
    assert v.unscrew_mode == "OFF" and not xviews._S["spins"]
    off = world(s)                                                  # the setter showed the view again
    assert np.abs(off[:3, :3] - cad[:3, :3]).max() < 1e-6          # no turn
    assert np.abs(off[:3, 3] - on[:3, 3]).max() < 1e-6              # the same place
    assert xviews.unscrew_words(sc, v).startswith("off")
    v.unscrew = True
    assert v.unscrew_mode == "ON" and xviews._S["spins"]
    v.unscrew_mode = "AUTO"
    xviews.show(sc, 0.0)


def test_a_saved_scene_or_the_turntable_shows_the_turn(sc):
    v = xviews.active_view(sc)
    s = obs(sc, SCREW)[1]
    xviews.show(sc, 0.03)
    want = world(s)
    xviews.reset(sc)
    xviews.show_view(sc, v, 0.03)                                    # what a saved scene and the turntable call
    assert np.abs(world(s) - want).max() < 1e-7
    xviews.show(sc, 0.0)


def test_the_steps_keys_turn_the_screws(sc):
    v = xviews.active_view(sc)
    xviews.reset(sc)
    a = sc.fresing.animations.add()
    a.name, a.tail = "Unscrew", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.xview, b.easing = "XVIEW", 0.0, 6.0, v.name, "LINEAR"
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    f0, f1 = animation.frame_of(a, 0.0), animation.frame_of(a, 6.0)
    screws = obs(sc, SCREW) + obs(sc, NUT)
    for f in (f0, f0 + 2, f0 + 5, f0 + 9, (f0 + f1) // 2, f1):
        sc.frame_set(f)
        got = [world(o) for o in screws]
        animation_share = (f - f0) / (f1 - f0)
        xviews.show(sc, animation_share)
        want = [np.array(o.matrix_world) for o in screws]
        xviews.reset(sc)
        for g, w_, o in zip(got, want, screws):
            assert np.abs(g[:3, 3] - w_[:3, 3]).max() < 1e-5, (f, o.name)
            assert np.abs(g[:3, :3] - w_[:3, :3]).max() < 2e-3, (f, o.name)      # keys >= 8 a turn
    # the keys really turn: more than one rotation key per screw
    o = obs(sc, SCREW)[0]
    fcs = [fc for fc in animation._channelbag(o, "OBJECT").fcurves if fc.data_path == "rotation_quaternion"]
    assert fcs and len(fcs[0].keyframe_points) >= U.CAP * U.STEPS_PER_TURN
    animation.clear_keys(sc)
    sc.fresing.animations.remove(len(sc.fresing.animations) - 1)


def test_the_web_pages_clip_turns_them(sc, tmp_path):
    from fresing_render.blender import web3d
    from fresing_render.core import web3d as core
    from fresing_render.core import web3d_env as env
    from fresing_render.core import web3d_lead as lead
    sc.fresing.out_folder = str(tmp_path)
    xviews.show(sc, 0.0)
    job = web3d.Job(sc, str(tmp_path / "unscrew.glb"), size=256, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    st = env.page_settings(open(out["html"], encoding="utf-8").read())
    names = [x["name"] for x in st["lead"]["motions"]]
    k = names.index("Take apart")
    nodes = list(job._nodes)
    anim = doc["animations"][st["lead"]["joints"][st["lead"]["motions"][k]["rows"][0]["j"]]["clip"]]
    rot_nodes = {c["target"]["node"] for c in anim["channels"] if c["target"]["path"] == "rotation"}
    turning = [n for o, n in nodes if o.get("fr_name") in (SCREW, NUT)]
    assert set(turning) <= rot_nodes
    for pct in (0.0, 0.5, 1.0, 3.0, 50.0, 100.0):
        page = lead.page_places(doc, binary, st["lead"], [n for _o, n in nodes], [(k, pct)])
        xviews.show(sc, pct / 100.0)
        bpy.context.view_layer.update()
        app = np.array([np.array(o.matrix_world) for o, _n in nodes])
        idx = [i for i, (o, _n) in enumerate(nodes) if o.get("fr_name") in (SCREW, NUT)]
        assert np.abs(page[idx, :3, 3] - app[idx, :3, 3]).max() < 2e-4, pct
        assert np.abs(page[idx, :3, :3] - app[idx, :3, :3]).max() < 2e-2, pct
    xviews.show(sc, 0.0)
