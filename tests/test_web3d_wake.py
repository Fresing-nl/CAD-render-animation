"""The wake on the web 3D page (task 0844a), no Blender: the page's numbers (``core/web3d_wake.py``) and its shader
(``web/fr_wake.js``, its fields read back in headless Chromium) against ``core.wake.fields``, the packed picture, what a page
without a wake holds, the button."""

import gzip
import json
import math
import os
import re
import subprocess

import numpy as np
import pytest

from fresing_render.core import wake as W
from fresing_render.core import web3d_env as env
from fresing_render.core import web3d_wake as P

from test_web3d_sea import WEB, settings, type_sea
from test_web_player import NODE, browser_test, model, probe

HULL = W.Hull(length=40.0, hb=6.0)
LOOK = {"cell": 0.4, "damp": [6.0, 70.0], "milky": [0.1, 0.3, 0.3], "lane": [0.02, 0.08, 0.09],
        "k": {"ARM_LEVEL": [0.68, 0.45], "ARM_EDGE": [0.03, 0.09], "ARM_WHITE": 0.75, "LACE_FROM": [0.36, 0.64], "STREAK": 0.45, "PATCH": 0.55, "CAPS_GONE": [0.08, 0.4],
              "FAR": [700.0, 3500.0, 0.45], "CALM_RIPPLES": 0.92, "CALM_GLOSS": 0.55, "CALM_TILES": 0.9,
              "FOAM": [0.8, 0.82, 0.83]}}


def stop_film(seconds=40.0):
    """"Ahead" 10 knots, stops, goes on at 6: a map (she stands, the water runs)."""
    t = np.arange(1, int(seconds * 25) + 1) / 25.0
    kn = np.interp(t, [0, 10, 18, 26, 34, seconds], [10, 10, 0, 0, 6, 6])
    return t, W.ahead(t, kn, x=3.0, y=-1.0)


def round_film():
    """A vessel that sails a loop and crosses her own trail: two passages."""
    t = np.arange(0.0, 160.0, 0.2)
    a = t / 160.0 * 2.4 * math.pi
    return t, W.track(t, 110.0 * np.cos(a), 110.0 * np.sin(a), a + math.pi / 2)


def page_block(kind):
    """(the page's wake, its picture, moment, core's passages on the same points)."""
    if kind == "straight":
        t = np.arange(0.0, 20.0, 0.1)
        got = P.straight(HULL, 9.0, (2.0, 1.0), 1.0, (0.0, 0.8))
        return got, None, 7.0, W.passages(W.ahead(t, np.full(len(t), 9.0), x=2.0, y=1.0, current=(0.0, 0.8)), HULL)
    t, tr = stop_film() if kind == "stop" else round_film()
    if kind == "quick":
        t = np.arange(0., 6., .04)
        tr = W.ahead(t, np.interp(t, [2., 4.], [36., 0.]))
    got, data = P.of_passages(tr, HULL, t)
    p = W.passages(tr, HULL, texel=got["texel"], always_map=True)
    assert p.map.shape == (got["h"], got["w"])
    return got, data, float(t[-1]) - 0.4, p


def picture(b, data):
    raw = gzip.decompress(data)
    n = 4 * b["w"] * b["h"]
    return [P.unpack(raw[i * n:(i + 1) * n], (b["h"], b["w"]), b["step"][i % 2]) for i in range(2 * b["layers"])]


def test_the_picture_comes_back_and_stays_small(tmp_path):
    for kind, layers in (("stop", 1), ("round", 2)):
        b, data, _t, p = page_block(kind)
        assert b["layers"] == layers and max(b["w"], b["h"]) <= P.SIDE + 8 and len(data) < P.LIMIT
        got = picture(b, data)
        for i, a in enumerate(v for v in (p.map.last, p.map.first) if v is not None):
            assert np.abs(got[2 * i] - a[..., 0]).max() <= 0.0051 and np.abs(got[2 * i + 1] - a[..., 2]).max() <= 0.0101
        # the page's own unpacking gives the same numbers
        f = tmp_path / "raw.bin"
        f.write_bytes(gzip.decompress(data))
        code = ("const M = require(%s), b = new Uint8Array(require('fs').readFileSync(%s)), n = %d, o = new Float32Array(n);"
                "M.unpack(b, 0, n, %d, %s, o, 0, 1); let s = 0; for (const v of o) s += Math.abs(v);"
                "console.log(JSON.stringify([s, o[7], o[n - 5]]))"
                % (json.dumps(os.path.join(WEB, "fr_wake.js")), json.dumps(str(f)), b["w"] * b["h"], b["w"], b["step"][0]))
        r = subprocess.run([NODE, "-e", code], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        flat = got[0].ravel()
        assert json.loads(r.stdout) == pytest.approx([np.abs(flat).sum(), flat[7], flat[-5]], rel=1e-5, abs=1e-4)


def test_what_a_place_needs_depends_on_the_way_only():
    """Time passed, speed and width read from the short table at a place's way = the app's own map."""
    for kind in ("stop", "round"):
        b, _data, _t, p = page_block(kind)
        rows = np.array(b["way"])
        a = p.map.last
        on = (np.abs(a[..., 0]) < b["reach"]) & (a[..., 2] > rows[0, 0]) & (a[..., 2] < rows[-1, 0])
        T = np.interp(a[..., 2][on], rows[:, 0], rows[:, 1])
        U = np.interp(a[..., 2][on], rows[:, 0], rows[:, 2])
        still = U < W.SPEED_ON[1] * W.KNOT                     # (where she stands a way has two times)
        assert np.percentile(np.abs(T - a[..., 1][on])[~still], 99.5) < 0.1, kind
        assert np.abs(U - a[..., 3][on])[~still].max() < 0.05, kind
        assert len(b["now"]) < 1100 and len(b["way"]) < 1500


def test_a_still_vessel_has_no_wake():
    assert P.straight(HULL, 0.0) is None and P.straight(HULL, 0.3) is None
    assert P.straight(HULL, 0.0, current=(-1.0, 0.0)) is None and P.straight(HULL, 0.0, current=(-1.0, 0.0), trail=True)
    t = np.arange(0.0, 5.0, 0.1)
    assert P.of_passages(W.ahead(t, np.zeros(len(t))), HULL, t) is None


def test_only_a_page_with_a_wake_holds_it():
    st = settings(type_sea(detail=False)[0])
    text = env.page_html("T", b"glb", st)
    assert "FRWake" not in text and "[wake]" not in text and "NAMES.wake" not in text
    with_it = env.page_html("T", b"glb", dict(st, wake=dict(P.straight(HULL, 9.0), look=LOOK)))
    assert "window.FRWake.setup" in with_it and "NAMES.wake" in with_it
    assert "the wake" in env.items_text(dict(st, wake={"kind": "STRAIGHT"})) and "wake" not in env.items_text(st)
    for name in (env.PAGE_FILE, env.PLAYER_FILE):        # without its marked lines nothing speaks of it
        assert not re.search(r"\btrail\b|FRWake|wakeState|wake:|'wake'", env._read(name)), name


OLD_SEA = {"state": "CALM", "level": 0.0, "origin": [5.0, -3.0], "near": 40.0, "waves": [[0.2, 1.0, 0.0, 0.3, 0.0]],
           "fade": [[0.0, 0.0]], "own": 1, "bump": 0.05, "foam": 0.6, "moving": True, "amp": 0.2}


def write(path, kind, sea=None, **more):
    b, data, t, p = page_block(kind)
    if sea is None:
        sea = dict(type_sea(detail=False)[0], origin=[5.0, -3.0])
    st = env.settings(dict(env.default_choice(), sea=True, auto=False), [-20, -6, -2], [20, 6, 8], sea=sea,
                      sky={}, time_start=t)
    st.update(floor=-2.0, views=[], wake=dict(b, look=LOOK), **more)
    pics = {P.PICTURE: ("application/octet-stream", data)} if data else {}
    path.write_text(env.page_html("T", model(False), st, pics), encoding="utf-8")
    return str(path), b, t, p


READY = {"eval": "new Promise(r => { const t0 = Date.now(); (function w() { if (frPage.ready && frPage.wakeState().on"
                 " || Date.now() - t0 > 40000) r({ wake: frPage.wakeState(), errors: frPage.errors }); else"
                 " setTimeout(w, 50); })(); })"}


def places(p, t, n=1500):
    """Places of the sea where something is drawn, clear of the lines where two passages meet."""
    rng = np.random.default_rng(3)
    x, y = rng.uniform(-260.0, 260.0, (2, 40 * n))
    f = W.fields(p, x, y, t, HULL)
    on = np.nonzero(f["foam"] + f["slick"] + np.abs(f["kelvin"]) > 0.002)[0]
    assert len(on) > 200
    on = on[:n]
    return x[on], y[on]


def app_slope(p, x, y, t, h=0.01):
    k = lambda a, b: W.fields(p, a, b, t, HULL)["kelvin"]                      # noqa: E731
    return (k(x + h, y) - k(x - h, y)) / (2 * h), (k(x, y + h) - k(x, y - h)) / (2 * h)


def shader_test(tmp_path, kind):
    path, b, t, p = write(tmp_path / "w.html", kind)
    x, y = places(p, t)
    got = probe(path, [READY, {"eval": "frPage.wakeProbe(%s)" % json.dumps(np.stack([x, y], 1).tolist())}],
                query="soft=0&auto=0&paused=1")["out"]
    assert got[0]["errors"] == [] and got[0]["wake"]["on"] and got[0]["wake"]["kind"] == b["kind"]
    page = np.array(got[1])
    want = W.fields(p, x, y, t, HULL)
    off = {}
    for i, k in enumerate(("foam", "bubbles", "slick", "arms")):
        e = np.abs(page[:, i] - want[k])
        off[k] = (float(np.percentile(e, 97)), float(e.max()))
        assert np.percentile(e, 97) < 0.01, (kind, off)
    sx, sy = app_slope(p, x, y, t)
    big = max(np.abs(sx).max(), np.abs(sy).max())
    e = np.hypot(page[:, 4] - sx, page[:, 5] - sy)
    print(kind, off, "slope", big, np.percentile(e, [50, 90, 97]))
    assert big > 0.005 and np.percentile(e, 90) < 0.06 * big, kind


@browser_test
def test_the_pages_shader_gives_the_apps_fields_on_a_straight_course(tmp_path):
    shader_test(tmp_path, "straight")


@browser_test
def test_the_pages_shader_gives_the_apps_fields_of_a_film_with_a_stop(tmp_path):
    shader_test(tmp_path, "stop")
    shader_test(tmp_path, "quick")


@browser_test
def test_the_pages_shader_gives_the_apps_fields_where_she_crosses_her_trail(tmp_path):
    shader_test(tmp_path, "round")


@browser_test
def test_the_button_takes_all_of_it_out_and_the_choice_stays(tmp_path):
    for sea in (None, OLD_SEA):
        path, _b, _t, _p = write(tmp_path / "w.html", "stop", sea)
        state = {"eval": "({on: frPage.wakeState().on, items: frPage.items, errors: frPage.errors,"
                         " off: frPage.visitorOff()})"}
        got = probe(path, [READY, {"wait": 700}, state, {"eval": "frPage.setItem('wake', false)"}, {"wait": 700}, state,
                           {"eval": "frPage.setQuality('PHONE')"}, {"wait": 500}, state,
                           {"eval": "frPage.setItem('wake', true)"}, {"wait": 700}, state],
                    query="soft=0&auto=0")["out"]
        assert got[2]["on"] and got[2]["items"][:2] == ["sea", "wake"], got[2]
        assert not got[5]["on"] and got[5]["off"] == ["wake"]
        assert not got[8]["on"] and got[8]["off"] == ["wake"]              # another quality: still off
        assert got[11]["on"] and got[11]["errors"] == []


def test_every_place_in_the_waters_shader_is_there():
    """The wake finds its places in the water's shader exactly once (else the page says so and shows none)."""
    js = open(os.path.join(WEB, "fr_wake.js"), encoding="utf-8").read()
    sea = open(os.path.join(WEB, "fr_sea.js"), encoding="utf-8").read()
    page = open(os.path.join(WEB, "fr_page.js"), encoding="utf-8").read()
    ocean, old = js.split("function intoOcean")[1].split("function intoOld")
    for part, text in ((ocean, sea), (old.split("function setup")[0], page)):
        places_ = re.findall(r"swap\(t, '((?:[^'\\]|\\.)*)'", part)
        assert places_
        for a in places_:
            assert text.count(a) == 1, a
