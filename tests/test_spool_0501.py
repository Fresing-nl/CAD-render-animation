"""Cable small points (task 0501): the level wind keeps its zone-edge keys through ``thin``, a groove switch reads the
wound amount again, a Lebus pitch under 1.01 d is warned about."""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from fresing_render.core import spool as S  # noqa: E402

MODEL = os.path.join(HERE, "data", "test_spool.step")


def _lebus(d=0.02, turns=6, layers=6):
    width = turns * 1.06 * d
    return S.Spool(S.DRUM, d=d, r1=max(8 * d, 0.16), a_lo=-width / 2, a_hi=width / 2, pitch=1.06 * d,
                   groove=S.LEBUS, layers=layers, r_max=math.inf)


def test_thin_keeps_the_fixed_keys():
    x = np.linspace(0.0, 1.0, 101)
    y = 0.0002 * np.sin(3.0 * x)                 # a wobble well inside the tolerance: only the ends have to stay
    assert len(S_thin(x, y)) == 2
    fixed = np.zeros(101, dtype=bool)
    fixed[[30, 60]] = True
    kept = S_thin(x, y, fixed)
    assert {0, 30, 60, 100} <= set(kept.tolist())


def S_thin(x, y, fixed=None):
    from fresing_render.blender import spool
    return spool.thin(x, y, 0.0005, fixed=fixed)


def test_breaks_keep_every_zone_edge():
    """The core's thinned breaks keep the payout of every edge between kinds of pieces, whatever the rounding of
    W0 - (W0 - edge) (the edge was dropped when it came out a hair past the piece's end)."""
    path = S.wind(_lebus())
    for W0 in (path.total, 0.5 * path.total + 0.123456789, 0.987654321 * path.total):
        p = S.breaks(path, W0, W0 - path.total, W0)
        kinds = np.asarray(path.kind)
        edge = np.flatnonzero(kinds[:-1] != kinds[1:])
        want = W0 - np.asarray(path.L1)[edge]
        for w in want:
            assert np.min(np.abs(p - w)) < 1e-9, (W0, w)


bpy = pytest.importorskip("bpy")

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joints, paths, spool  # noqa: E402


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("spool0501"))
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="normal") == {"FINISHED"}
    spool.set_up_test_model(sc)
    bpy.context.view_layer.update()
    yield sc
    fresing_render.unregister()


def _readback(sc):
    sp = spool.find(sc, "Drum")
    path = spool.path_of(sc, sp)
    _phi, a, _r, _k = S.at(path, np.array([float(sp.wound)]))
    return float(a[0]) - float(sp.leave[2])


def test_a_groove_switch_reads_the_wound_amount_again(made):
    """0489's open point 2: after switching the test drum to Lebus the leave point read back 32.6 mm off."""
    sc = made
    sp = spool.find(sc, "Drum")
    sp.groove = "SPIRAL"
    sp = spool.find(sc, "Drum")
    w_spiral = float(sp.wound)
    assert abs(_readback(sc)) < 1e-5
    sp.groove = "LEBUS"
    sp = spool.find(sc, "Drum")
    assert not sp.problem, sp.problem
    assert abs(_readback(sc)) < 1e-5, _readback(sc)
    assert abs(float(sp.wound) - w_spiral) > 0.1            # (the Lebus layers hold a different length: re-read)
    sp.groove = "SPIRAL"                                    # and back
    assert abs(_readback(sc)) < 1e-5
    assert float(spool.find(sc, "Drum").wound) == pytest.approx(w_spiral, abs=1e-3)


def test_a_typed_wound_amount_stays_over_a_groove_switch(made):
    sc = made
    sp = spool.find(sc, "Drum")
    sp.groove = "SPIRAL"
    sp = spool.find(sc, "Drum")
    sp.wound = 30.0
    sp = spool.find(sc, "Drum")
    assert sp.wound_user
    sp.groove = "LEBUS"
    assert float(spool.find(sc, "Drum").wound) == pytest.approx(30.0)
    sp = spool.find(sc, "Drum")
    sp.wound_user = False
    sp.groove = "SPIRAL"                                    # (put back for the next test: read from the CAD again)


def test_the_level_wind_stands_still_in_the_parallel_runs(made):
    """0489's open point 1: ``thin`` may drop the key where an eased crossover starts, so the level wind crept up to
    0.26 mm along a parallel run. The written table now follows the exact one to 1e-9 m in every parallel run."""
    sc = made
    sp = spool.find(sc, "Drum")
    sp.groove = "LEBUS"
    sp = spool.find(sc, "Drum")
    path = spool.path_of(sc, sp)
    W0 = float(sp.wound)
    _top, _k, _c, sign = spool._pay_map(sc, sp)
    p, y = spool.tables(sc, sp)["Level wind"]
    x = sign * p
    order = np.argsort(x)
    x, y = x[order], np.asarray(y)[order]
    keep = np.r_[True, np.diff(x) > 1e-9]
    x, y = x[keep], y[keep]
    fixed = spool._edge_keys(path, W0, sign, x)
    assert fixed.sum() > 100
    kept = spool.thin(x, y, spool.THIN, fixed=fixed)
    assert fixed[kept].sum() == fixed.sum()
    xx = np.linspace(x[0], x[-1], 200001)
    err = np.abs(np.interp(xx, x[kept], y[kept]) - np.interp(xx, x, y))
    kinds = np.asarray(path.kind)
    par = np.zeros(len(xx), dtype=bool)
    for i in np.flatnonzero(kinds == "PARALLEL"):
        lo, hi = sorted((sign * (W0 - path.L1[i]), sign * (W0 - (path.L1[i - 1] if i else 0.0))))
        par |= (xx > lo + 1e-6) & (xx < hi - 1e-6)
    assert par.any()
    assert err[par].max() < 1e-9, err[par].max()
    assert err.max() < spool.THIN + 1e-9                    # (still within the table's tolerance everywhere)
    # the keys in the driver curve are the table's: the edge keys are in the written curve
    j = joints.find(sc, "Level wind")
    pts = []
    for fc in j.motion.animation_data.drivers:
        pts = [k.co[0] for k in fc.keyframe_points]
        if len(pts) > 10:
            break
    pts = np.sort(np.asarray(pts))
    pts = pts - pts[0]                                      # (the curve is in mm of the cable joint, from its own zero)
    for w in x[fixed][::25]:
        assert np.min(np.abs(pts - 1000.0 * (w - x[0]))) < 0.1, w


def test_a_tight_lebus_pitch_is_warned_about(made):
    sc = made
    sp = spool.find(sc, "Drum")
    d = spool.diameter(sc, sp)
    sp.groove = "LEBUS"
    try:
        for pitch, warned in ((0.0, False), (1.06 * d, False), (1.01 * d, False), (1.005 * d, True), (1.0 * d, True)):
            sp = spool.find(sc, "Drum")
            sp.pitch = pitch
            sp = spool.find(sc, "Drum")
            assert not sp.problem, (pitch, sp.problem)
            text = spool.pitch_warning(sc, sp)
            assert bool(text) == warned, (pitch / d, text)
            if warned:
                assert "mm" in text and "lean" in text
        sp = spool.find(sc, "Drum")
        sp.pitch = 1.0 * d
        sp = spool.find(sc, "Drum")
        sp.groove = "SPIRAL"                                # a spiral groove's wraps do not lean: no warning
        assert spool.pitch_warning(sc, spool.find(sc, "Drum")) == ""
    finally:
        sp = spool.find(sc, "Drum")
        sp.pitch = 0.0
        sp.groove = "SPIRAL"
