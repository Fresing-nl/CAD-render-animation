"""The app's sea on the web 3D page (task 0407), no Blender: the page's numbers and formula against ``core.sea`` – the
Python twin (``core/web3d_sea.py``) and the page's own script (``web/fr_sea.js``, run by node) in one test –, the white
caps, the short waves' loop, what a page without an ocean type holds, and the page in headless Chromium."""

import io
import json
import math
import os
import subprocess

import numpy as np
import pytest

from fresing_render.core import sea as S
from fresing_render.core import sea_types as T
from fresing_render.core import web3d_env as env
from fresing_render.core import web3d_sea as W

from test_web_player import NODE, browser_test, model, probe

WEB = os.path.join(os.path.dirname(env.web3d.__file__), "..", "web")


def points(n=1000, size=300.0, seed=1):
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(-size, size, (2, n))
    return x, y, rng.uniform(0.0, 3600.0, n)


def no_fades(block):
    return dict(block, near=1e9, rows=[r[:7] + [0.0, 0.0] for r in block["rows"]])


def in_node(jobs, tmp_path):
    """[(what, sea, x, y, t)] worked out by the page's script."""
    f = tmp_path / "jobs.json"
    f.write_text(json.dumps([[w, s, list(x), list(y), list(t)] for w, s, x, y, t in jobs]))
    code = ("const M = require(%s), J = JSON.parse(require('fs').readFileSync(%s));"
            "console.log(JSON.stringify(J.map(j => j[2].map((x, i) => M[j[0]](j[1], x, j[3][i], j[4][i])))));"
            % (json.dumps(os.path.join(WEB, "fr_sea.js")), json.dumps(str(f))))
    r = subprocess.run([NODE, "-e", code], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return [np.array(v) for v in json.loads(r.stdout)]


def test_the_water_is_as_high_as_the_apps_at_1000_points_and_moments(tmp_path):
    """Every ocean type: height (all 64 waves, their own periods, the crest push) within 1 cm of ``core.sea.Drawn`` in
    Python and in the page's script; with the mesh's fades the two still agree."""
    x, y, t = points()
    jobs, want = [], []
    for name in T.TYPES:
        spec = T.type_spec(name)
        d = S.drawn(spec)
        block = W.block(spec, 40.0)
        assert len(block["rows"]) == len(d.rows) == 64 and block["lam"] > 0.0
        app = d.height(x, y, t)
        flat = no_fades(block)
        assert np.abs(W.height(flat, x, y, t) - app).max() < 0.01, name
        jobs += [("height", flat, x, y, t), ("height", block, x / 5, y / 5, t), ("white", block, x, y, t)]
        want += [app, W.height(block, x / 5, y / 5, t), W.white(block, x, y, t)]
        assert env.sea_height(block, x[:5], y[:5], t[:5]) == pytest.approx(W.height(block, x[:5], y[:5], t[:5]))
    if not NODE:
        pytest.skip("no node on this machine")
    for (what, *_rest), a, b in zip(jobs, in_node(jobs, tmp_path), want):
        assert np.abs(a - b).max() < (0.01 if what == "height" else 1e-6)


def test_rows_come_largest_first_and_short_ones_are_only_shaded():
    for name in T.TYPES:
        spec = T.type_spec(name)
        rows = W.block(spec, 40.0)["rows"]
        assert [r[0] for r in rows] == sorted((r[0] for r in rows), reverse=True)
        for r in rows:
            lam = 2 * math.pi / r[3]
            assert (r[8] < 0) == (lam < S.DRAWN_FROM)
            if r[8] > 0:
                assert r[7:9] == pytest.approx([5 * lam, 8 * lam]) and 5 * lam < 64.0
    # half the waves hold nearly all of the sea: fewer waves on a slow machine stay the same sea
    rows = W.block(T.type_spec("NORTH_SEA"), 40.0)["rows"]
    assert sum(r[0] ** 2 for r in rows[:32]) > 0.75 * sum(r[0] ** 2 for r in rows)


def test_white_caps_and_colours_are_the_types():
    x, y, t = points()
    for name in ("NORTH_SEA", "STORM", "TROPICAL", "GLASSY"):
        spec = T.type_spec(name)
        d = S.drawn(spec)
        b = W.block(spec, 40.0)
        assert b["deep"] == pytest.approx((spec.colours or (S.DEEP, S.SCATTER))[0])
        if name == "GLASSY":
            assert b["caps"] is None
            continue
        field = S.foam_field(d.rows, S.spec_bft(spec), spec.toward)
        assert np.abs(W.white(b, x, y, t) - S.foam_value(x, y, t, field)).max() < 1e-4
        assert b["caps"]["at"] == pytest.approx(T.foam_threshold(spec), rel=1e-6)
        assert W.block(spec, 40.0, foam=False)["caps"] is None


def test_the_short_waves_loop():
    """The loop holds the spectrum's waves from the rows' last one on: their slopes' size is the spectrum's, the last
    moment runs into the first, and the picture stays small."""
    spec = T.type_spec("NORTH_SEA")
    info, sheet = W.detail(spec)
    n, N = info["n"], info["frames"]
    assert sheet.shape == (2 * N // info["cols"] * n, info["cols"] * n) and sheet.dtype == np.uint8
    cells = sheet.reshape(-1, n, info["cols"], n).swapaxes(1, 2).reshape(-1, n, n)
    slope = (cells.astype(float) - 127.5) / 127.5 * info["scale"]
    k0 = float(S.k_of(S.detail_from(spec), spec.depth))
    k = np.linspace(-k0 * W.DETAIL_TO, k0 * W.DETAIL_TO, 401)
    kx, ky = np.meshgrid(k, k)
    kk = np.hypot(kx, ky)
    m2 = np.where((kk >= k0) & (kk < k0 * W.DETAIL_TO), S.density(spec, kx, ky) * kk * kk, 0.0).sum() * (k[1] - k[0]) ** 2
    assert (slope[:N] ** 2 + slope[N:] ** 2).mean() == pytest.approx(m2, rel=0.12)
    steps = [np.abs(slope[i] - slope[(i + 1) % N]).mean() for i in range(N)]
    assert steps[-1] < 1.3 * np.median(steps)                              # no jump where it starts again
    edge = np.abs(slope[:N, :, 0] - slope[:N, :, -1]).mean()
    assert edge < 1.3 * np.abs(np.diff(slope[:N], axis=2)).mean()          # … nor at the square's border
    Image = pytest.importorskip("PIL.Image")
    f = io.BytesIO()
    Image.fromarray(sheet).save(f, "JPEG", quality=W.DETAIL_QUALITY)
    assert len(f.getvalue()) * 4 / 3 < 2_000_000
    assert W.detail(T.type_spec("GLASSY")) is None and W.detail(T.type_spec("HARBOUR")) is None


OLD_SEA = {"state": "CALM", "level": 0.0, "origin": [0.0, 0.0], "near": 50.0, "waves": [[0.2, 1.0, 0.0, 0.3, 0.0]],
           "own": 1, "bump": 0.3, "foam": None, "moving": True, "amp": 0.2}


def settings(sea=None, **kw):
    return env.settings(dict(env.default_choice(), sea=sea is not None, shadows=False, **kw), [-1.0, -1.0, 0.0],
                        [4.0, 1.0, 0.6], sky={"kind": "SKY", "sun": env.sun_vector(40, 30)}, sea=sea)


def type_sea(name="NORTH_SEA", detail=True):
    spec = T.type_spec(name)
    sea = dict(W.block(spec, 40.0), level=0.0, origin=[1.5, 0.0], moving=True, title="North Sea")
    sheet = None
    if detail:
        sea["detail"], sheet = W.detail(spec)
    return sea, sheet


def test_a_page_without_an_ocean_type_holds_none_of_it():
    plain, old, new = settings(), settings(dict(OLD_SEA)), settings(type_sea(detail=False)[0])
    whole = open(os.path.join(WEB, "fr_page.js"), encoding="utf-8").read()
    for st in (plain, old):
        text = env.page_script(st)
        assert "FRSea" not in text and "ocean" not in text and env.SEA_LINE not in text
        assert text == env._read(env.PAGE_FILE) and st["v"] == 1
    text = env.page_script(new)
    assert "var FRSea" in text and "ocean.setLevel" in text and new["v"] == 2
    # what a page with it has more are whole lines with the mark: taken out, the old page is left
    marked = [line for line in whole.splitlines() if env.SEA_LINE in line]
    assert len(marked) > 10 and all("ocean" not in li and "FRSea" not in li for li in whole.splitlines()
                                    if env.SEA_LINE not in li)
    assert "sea (calm)" in env.items_text(old) and "sea (North Sea)" in env.items_text(new)


def test_rain_brings_spray_on_a_rough_type_only():
    for name, spray in (("NORTH_SEA", False), ("STORM", True)):
        st = settings(type_sea(name, detail=False)[0], rain=True)
        assert st["rain"]["spray"] is spray
        assert "title" in st["sea"]


# ---------------------------------------------------------------------------
# the page (headless Chromium)
# ---------------------------------------------------------------------------

def write(path, detail=True):
    from PIL import Image
    sea, sheet = type_sea(detail=detail)
    pictures = {}
    if sheet is not None:
        f = io.BytesIO()
        Image.fromarray(sheet).save(f, "JPEG", quality=W.DETAIL_QUALITY)
        pictures["sea"] = ("image/jpeg", f.getvalue())
    path.write_text(env.page_html("Sea test", model(False), settings(sea), pictures), encoding="utf-8")
    return str(path)


STATE = {"eval": "Object.assign({errors: frPage.errors, level: frPage.level}, frPage.seaState())"}
UNTIL_ON = {"eval": "new Promise(r => { const t0 = Date.now(); (function w() { const s = frPage.seaState();"
                    " if (s.detail === 'on' || s.detail === 'failed' || Date.now() - t0 > 20000) r(s);"
                    " else setTimeout(w, 100); })(); })"}


@browser_test
def test_the_short_waves_come_after_the_page_and_only_on_a_big_screen(tmp_path):
    path = write(tmp_path / "s.html")
    big = probe(path, [STATE, UNTIL_ON, {"wait": 500}, STATE, {"eval": "frPage.setQuality('PHONE')"}, STATE],
                query="soft=0&auto=0", size="1000x650")
    assert big["ok"], big
    first, on, last, phone = big["out"][0], big["out"][1], big["out"][3], big["out"][5]
    assert first["detail"] in ("none", "loading") and on["detail"] == last["detail"] == "on" and not last["errors"]
    assert last["waves"] == 64 and last["perPixel"] == 24
    assert phone["detail"] == "off" and phone["perPixel"] == 8 and phone["waves"] == 64
    small = probe(path, [{"wait": 2500}, STATE], query="soft=0&auto=0&quality=PHONE", size="390x600", mobile=True)
    assert small["ok"] and small["out"][1]["detail"] == "none"
    bare = probe(write(tmp_path / "b.html", detail=False), [{"wait": 2000}, STATE], query="soft=0&auto=0",
                 size="1000x650")
    assert bare["ok"] and bare["out"][1]["detail"] == "none" and not bare["out"][1]["errors"]


@browser_test
def test_auto_draws_fewer_waves_when_the_page_stays_slow(tmp_path):
    """Without a graphics card the page is slow at Phone: Auto goes 64 -> 32 -> 16 waves; picking a quality brings all
    of them back. The ship's motion is worked out from its own numbers and never asks how many are drawn."""
    path = write(tmp_path / "a.html", detail=False)
    out = probe(path, [{"eval": "new Promise(r => { const t0 = Date.now(); (function w() {"
                                " if (frPage.seaState().waves <= 16 || Date.now() - t0 > 60000) r(frPage.fps);"
                                " else setTimeout(w, 200); })(); })"}, STATE,
                       {"eval": "frPage.setQuality('PHONE')"}, STATE],
                query="soft=0&auto=1&quality=PHONE", size="1400x1000")
    assert out["ok"], out
    if out["out"][0] and out["out"][0] >= 27:
        pytest.skip("this machine draws the page fast enough")
    assert out["out"][1]["waves"] == 16 and out["out"][3]["waves"] == 64
