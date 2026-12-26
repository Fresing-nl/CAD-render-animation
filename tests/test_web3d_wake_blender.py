"""The wake on the web 3D page (task 0844a), with Blender: what the export takes from the project's water, the tick "Wake",
a film with a stop played on the page, and nothing of it in a page without."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import sea_settings, ui_web3d, wake, web3d, web3d_env, web3d_wake  # noqa: E402
from fresing_render.blender import vessel_work as VW  # noqa: E402
from fresing_render.core import wake as W  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402

from test_wake_app import film, made, scene  # noqa: E402,F401 - the thrusters model at sea, 8 knots
from test_web_player import NODE, _browser_works, probe  # noqa: E402


def ready(sc, **kw):
    w = sc.fresing.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    for k, v in kw.items():
        setattr(w, k, v)
    return w


def export(sc, path, **kw):
    out = web3d.export(sc, str(path), size=128, light="LIVE",
                       surroundings=dict(web3d_env.choice(sc), sea_detail=False, **kw))
    with open(out["html"], encoding="utf-8") as fh:
        return fh.read(), out


def test_the_tick_and_what_is_in_the_file(scene, tmp_path):  # noqa: F811
    w = ready(scene)
    assert w.env_wake and web3d_wake.has(scene)
    w.env_wake = False
    web3d_env.fill_from_project(scene)                              # "Take from the project" leaves the tick alone
    assert w.env_wake is False
    off, out0 = export(scene, tmp_path / "off")
    w.env_wake = True
    on, out1 = export(scene, tmp_path / "on")
    assert "FRWake" not in off and "[wake]" not in off and '"wake"' not in off and "the wake" not in out0["env_items"]
    st = env.page_settings(on)
    assert st["wake"]["kind"] == "STRAIGHT" and 'id="fr-pic-wake"' not in on and "the wake" in out1["env_items"]
    assert st["wake"]["hull"]["length"] == pytest.approx(40.0, abs=0.1)
    assert 0 < len(on) - len(off) < 60_000                          # a straight course: the script and a few numbers
    lay = VW.stored_layout(scene)
    assert st["wake"]["at"][0] == pytest.approx(lay["mid"][0] - lay["sign"] * 20.0, abs=0.1)
    # nothing behind her: no tick, nothing of it in the page
    scene.fresing.weather.vessel_speed = 0.0
    assert not web3d_wake.has(scene)
    assert "FRWake" not in export(scene, tmp_path / "still")[0]
    # a page without a sea
    scene.fresing.weather.vessel_speed = 8.0
    assert "FRWake" not in export(scene, tmp_path / "dry", sea=False)[0]


def test_an_ocean_types_colours_current_and_trail(scene):  # noqa: F811
    sea_settings.apply_type(scene, "NORTH_SEA")
    ready(scene)
    ch = web3d_env.choice(scene)
    sea = web3d_env.sea_block(scene, ch, np.array([-20, -6, -2.0]), np.array([20, 6, 8.0]))
    b, picture = web3d_wake.block(scene, sea)
    assert picture is None and b["look"]["milky"] == pytest.approx(wake.lane_colours(sea["deep"], sea["scatter"])[0])
    cur = VW.stored_layout(scene)["cur"]
    assert b["speed"] == pytest.approx(np.hypot(8.0 * W.KNOT - cur[0], cur[1]), rel=1e-4)
    assert b["hull"]["fade"] == pytest.approx(scene.fresing.sea.foam_fade)
    scene.fresing.vessel_work.trail = 50.0
    assert web3d_wake.block(scene, sea)[0]["hull"]["trail"] == pytest.approx(0.5)
    scene.fresing.vessel_work.trail = 0.0
    assert web3d_wake.block(scene, sea) is None


def test_a_vessel_that_sails_leaves_hers_behind(scene, monkeypatch):  # noqa: F811
    """On the page every vessel lies still (0844b): a wake along her way would lie beside her."""
    film(scene)
    ready(scene)
    sea = {"state": "CALM"}
    assert web3d_wake.block(scene, sea)[1] is not None
    t = np.arange(1, 501) / 25.0
    monkeypatch.setattr(wake, "TRACKS", [lambda *_a: W.track(t, 4.0 * t, 0.0 * t, 0.0 * t)])
    assert web3d_wake.block(scene, sea) is None
    out, picture = web3d_wake.block(scene, sea, sails=True)         # task 0844b: she sails on the page, her wake with her
    assert out["sails"] is True and picture is not None


def test_a_film_with_a_stop_plays_on_the_page(scene, tmp_path):  # noqa: F811
    film(scene)
    w = ready(scene)
    w.animation_shown = True
    text, out = export(scene, tmp_path / "film")
    st = env.page_settings(text)
    assert st["wake"]["kind"] == "MAP" and max(st["wake"]["w"], st["wake"]["h"]) <= 520
    assert out["animated"] or st["wake"]["plays"] == pytest.approx((scene.frame_end - scene.frame_start) / 25.0, abs=0.5)
    off, _ = export(scene, tmp_path / "film off", wake=False)
    assert len(text) - len(off) < 500_000                           # the brief: at most 0.5 MB more
    f = wake.film(scene)
    tr, _moves = wake.track_of(scene, int(f["end"]), f["fps"])
    hull = W.Hull(length=st["wake"]["hull"]["length"], hb=st["wake"]["hull"]["hb"])
    p = W.passages(tr, hull, texel=st["wake"]["texel"], always_map=True)
    at = np.array([(x, y) for x in np.arange(-160.0, -22.0, 6.0) for y in (-9.0, -2.0, 0.5, 5.0, 12.0)])
    if not (NODE and _browser_works(tmp_path)):
        return                                     # (no browser here: the sizes above are checked, the shader is not)
    steps = [{"wait": 1500}]
    moments = (3.0, 12.0, 19.0)
    for t in moments:
        steps += [{"eval": "(frPage.setTime(%f), 1)" % t}, {"wait": 400},
                  {"eval": "[frPage.time, frPage.wakeState().on, frPage.errors, frPage.wakeProbe(%s)]" % at.tolist()}]
    got = probe(out["html"], steps, query="soft=0&auto=0&paused=1")["out"][3::3]
    for t, (now, on, errors, page) in zip(moments, got):
        assert on and errors == [] and now == pytest.approx(t, abs=0.01)
        want = W.fields(p, at[:, 0], at[:, 1], st["time"]["start"] + t, hull)
        for i, k in enumerate(("foam", "bubbles", "slick")):
            assert np.percentile(np.abs(np.array(page)[:, i] - want[k]), 95) < 0.02, (t, k)
    assert np.array(got[0][3])[:, 0].max() > 0.3


def test_the_panel_draws(scene):  # noqa: F811
    assert ui_web3d.web3d_wake is web3d_wake and os.path.isfile(os.path.join(env.web3d.WEB_DIR, env.WAKE_FILE))
