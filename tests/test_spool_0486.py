"""Task 0489: the drum maths after 0486's independent test (findings F1, F2, F3, F7, F9).

* F1 – no layer sinks into the one below: the true 3D distance between rope middles a turn or more apart (0486's check:
  every d/8 along the rope, against every point at least 0.75 turn away) stays >= 0.995 d on spiral and Lebus drums,
  1 - 8 layers, Ø 20 - 300 mm, crossover zones 20 - 40° (before: Lebus down to 0.872 d).
* F2 – no corner where a crossover starts or ends: pieces of a layer's own rows meet at <= 1° away from the flanges
  (before: 6° on layer 1 up to 35° on layer 8).
* F9 – a carousel's climb to the next layer keeps >= 0.995 d from the turn below (before: 0.894 d).
* F3 / F7 – a groove pitch smaller than the rope or wider than the drum, and a first layer closer to the axis than half
  the rope, are refused in plain words.
* 0486's "what worked": spiral drums >= 0.997 d; the path read back at the wound length stands where the CAD rope leaves.

Pure NumPy, except the read-back at the end (Blender as a Python module, the test model)."""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from fresing_render.core import spool as S  # noqa: E402

DEG = math.pi / 180.0


def drum(groove, d=0.020, turns=6, layers=8, cross=35.0, pitch_d=1.06, **kw):
    """A drum as 0486's sweep made them: ``turns`` turns a layer, first layer at 8 d (at least 160 mm)."""
    pitch = pitch_d * d
    width = turns * pitch + d
    numbers = dict(r1=max(8 * d, 0.16), a_lo=-width / 2, a_hi=width / 2, pitch=pitch, groove=groove, layers=layers,
                   crossover=cross * DEG)
    numbers.update(kw)
    return S.Spool(S.DRUM, d, **numbers)


def sample(path, step):
    L = np.arange(0.0, path.total, step)
    phi, a, r, k = S.at(path, L)
    phi, a, r = (np.asarray(x, dtype=np.float64) for x in (phi, a, r))
    return L, phi, a, r, np.asarray(k)


def closest(P, phi, reach, apart=0.75):
    """For every point: the smallest distance to a point at least ``apart`` turn further along or back (the turn
    counted along the rope). Points are put into bins of drum angle ``reach`` wide; a point within ``reach`` of turn
    can only be compared with its own bin and the next one (written from 0486's check, by angle instead of a grid)."""
    turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phi))]) / (2.0 * math.pi)
    nb = max(int(2.0 * math.pi / reach), 3)
    b = np.floor(np.mod(phi, 2.0 * math.pi) / (2.0 * math.pi) * nb).astype(np.int64) % nb
    order = np.argsort(b, kind="stable")
    starts = np.searchsorted(b[order], np.arange(nb + 1))
    best = np.full(len(P), np.inf)
    for i in range(nb):
        A = order[starts[i]:starts[i + 1]]
        j = (i + 1) % nb
        B = np.concatenate([A, order[starts[j]:starts[j + 1]]])
        if not len(A) or not len(B):
            continue
        D = np.linalg.norm(P[A][:, None, :] - P[B][None, :, :], axis=2)
        D[np.abs(turns[A][:, None] - turns[B][None, :]) < apart] = np.inf
        best[A] = np.minimum(best[A], D.min(axis=1))
        best[B] = np.minimum(best[B], D.min(axis=0))
    return best


def gaps_per_layer(path, step_share=8.0):
    """{layer (1 …): the smallest distance / d of its points to the rope a turn or more away}."""
    d = path.spool.d
    _L, phi, a, r, k = sample(path, d / step_share)
    P = np.stack([r * np.cos(phi), r * np.sin(phi), a], axis=1)
    reach = 1.05 * d / float(np.min(r))
    g = closest(P, phi, reach) / d
    return {int(kk) + 1: float(g[k == kk].min()) for kk in np.unique(k)}


# ---------------------------------------------------------------------------------------------------------------------
# F1: the closest point per layer
# ---------------------------------------------------------------------------------------------------------------------

DRUMS = [
    dict(groove=S.SPIRAL),
    dict(groove=S.SPIRAL, d=0.300, turns=4),
    dict(groove=S.LEBUS, cross=20.0),
    dict(groove=S.LEBUS, cross=30.0),
    dict(groove=S.LEBUS, cross=35.0),
    dict(groove=S.LEBUS, cross=40.0),
    dict(groove=S.LEBUS, cross=20.0, d=0.300, turns=4),
    dict(groove=S.LEBUS, cross=35.0, d=0.064, pitch_d=1.03),
    dict(groove=S.LEBUS, cross=35.0, layers=3, hand=-1, start=-1),
]


@pytest.mark.parametrize("kw", DRUMS, ids=[f"{k['groove']}-{k.get('cross', 35)}-{k.get('d', 0.02)}-{i}"
                                           for i, k in enumerate(DRUMS)])
def test_no_layer_sinks_into_the_one_below(kw):
    """0486 F1: every layer >= 0.995 d from the rope a turn or more away (before: Lebus 0.872 - 0.962 d on layer 8)."""
    path = S.wind(drum(**kw))
    gaps = gaps_per_layer(path)
    assert len(gaps) == path.layer_count
    worst = min(gaps.values())
    assert worst >= 0.995, gaps
    if kw["groove"] == S.SPIRAL:                # 0486's "what worked": spiral drums >= 0.997 d
        assert worst >= 0.997, gaps
    # … and they still touch: no layer lies loose on the one below (at most a hair over d somewhere)
    assert worst <= 1.001, gaps


def test_lebus_groove_as_wide_as_the_rope():
    """A Lebus groove whose pitch is exactly the rope: in a crossover zone every turn leans the same way, so two turns
    side by side are a pitch apart along the axis but only pitch x cos(lean) apart square to the rope – the turns of
    a groove one rope wide press into each other there (why real Lebus grooves are wider than the rope; the app's
    default is 1.06 d). Task 0489: the move starts and stops evenly, so it leans up to 1 / (1 - BLEND) more in the
    zone's middle: 0.993 d here (0.995 d before). The layers above stay >= 0.995 d."""
    sp = drum(S.LEBUS, cross=35.0, d=0.064, pitch_d=1.0, layers=4)
    path = S.wind(sp)
    gaps = gaps_per_layer(path)
    lean = math.atan(sp.pitch / 2.0 / (sp.crossover * (1.0 - S.BLEND)) / sp.r1)
    assert gaps[1] >= math.cos(lean) - 0.001, (gaps, math.cos(lean))
    assert min(gaps[k] for k in gaps if k >= 3) >= 0.995, gaps


def test_the_check_sees_a_layer_that_sinks_in():
    """The check itself: a drum whose layers ride by the old rule (each layer's height from the layer below at the
    same drum angle only, ``_Ride.meridian``) is found below 0.995 d on its upper layers, as 0486 found it."""
    sp = drum(S.LEBUS, cross=20.0)
    ride = S._Ride(sp)
    old = S._Ride.radius
    try:
        S._Ride.radius = S._Ride.meridian
        path = ride.pieces().path(sp)
        path.c, path.going, path.ride = ride.out_c, ride.out_going, ride
    finally:
        S._Ride.radius = old
    gaps = gaps_per_layer(path)
    assert min(gaps.values()) < 0.95, gaps


def test_ride_radius_never_below_the_old_rule():
    """The new heights only add: a layer's radius is at least the height at the same angle that 0409 gave it."""
    path = S.wind(drum(S.LEBUS, cross=30.0, layers=5))
    ride = path.ride
    phi = np.linspace(0.0, 2.0 * math.pi, 3001)
    for k in range(1, path.layer_count):
        new = np.asarray(ride.radius(k, phi))
        # (the table is read straight between its points, 32 to a rope diameter: over a crest a hair below the exact
        # height – measured 1.6e-5 d, 0.0003 mm)
        assert np.all(new >= np.asarray(ride.meridian(k, phi)) - 5e-5 * path.spool.d)
        # never more than half a rope over what it rides on (the bridged hollows)
        assert np.all(new - np.asarray(ride.radius(k - 1, phi)) <= path.spool.d * (1.0 + 1e-9))


# ---------------------------------------------------------------------------------------------------------------------
# F2: no corner at a crossover's start or end
# ---------------------------------------------------------------------------------------------------------------------

def _tangents(path, i, u):
    dphi = path.phi1[i] - path.phi0[i]
    r = path.r0[i] + (path.r1[i] - path.r0[i]) * u
    ph = path.phi0[i] + dphi * u
    dr = path.r1[i] - path.r0[i]
    t = np.stack([dr * np.cos(ph) - r * np.sin(ph) * dphi, dr * np.sin(ph) + r * np.cos(ph) * dphi,
                  path.a1[i] - path.a0[i]], axis=-1)
    return t / np.linalg.norm(t, axis=-1, keepdims=True)


def corners(path, flange=1.5):
    """Per layer (1 …): the largest angle (°) at which two neighbouring pieces of the layers' own rows meet, away from
    the flanges (more than ``flange`` d from both) – the climbs left out."""
    sp = path.spool
    i = np.arange(len(path.L0) - 1)
    own = (path.kind[i] != S.CLIMB) & (path.kind[i + 1] != S.CLIMB)
    a = path.a1[i]
    away = np.minimum(a - sp.a_lo, sp.a_hi - a) > flange * sp.d
    sel = i[own & away]
    cos = np.einsum("ij,ij->i", _tangents(path, sel, 1.0), _tangents(path, sel + 1, 0.0))
    ang = np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))
    return {int(k) + 1: float(ang[path.layer[sel] == k].max()) for k in np.unique(path.layer[sel])}


@pytest.mark.parametrize("cross", [20.0, 30.0, 35.0, 40.0])
def test_no_corner_where_a_crossover_starts_or_ends(cross):
    """0486 F2: before, 6° on layer 1 up to 23° on layer 8 (35°; 35° at 20°). Now the pieces meet at <= 1° (KINK)."""
    path = S.wind(drum(S.LEBUS, cross=cross))
    c = corners(path)
    assert len(c) == path.layer_count
    assert max(c.values()) <= math.degrees(S.KINK) * 1.25, c


@pytest.mark.parametrize("cross", [20.0, 35.0])
def test_sampled_bend_stays_small(cross):
    """0486's corner check by samples (the angle between chords d/32 apart beyond the curve's own turn): <= 1.5°
    everywhere away from the flanges (before: 23 - 36°). The 20° zone bends over its crest a little (about 2° per d/8
    on layers 4 - 6 – a bend of ~3.5 d radius, not a corner)."""
    path = S.wind(drum(S.LEBUS, cross=cross, d=0.064, turns=12))
    sp = path.spool
    for share, most in ((32.0, 1.5), (8.0, 2.5)):
        L, phi, a, r, k = sample(path, sp.d / share)
        i = np.clip(np.searchsorted(path.L1, L, side="right"), 0, len(path.L1) - 1)
        P = np.stack([r * np.cos(phi), r * np.sin(phi), a], axis=1)
        v = np.diff(P, axis=0)
        ln = np.linalg.norm(v, axis=1)
        u = v / ln[:, None]
        ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))) - np.degrees(ln[1:] / r[1:-1])
        own = path.kind[i] != S.CLIMB
        away = np.minimum(a - sp.a_lo, sp.a_hi - a) > 1.5 * sp.d
        sel = away[1:-1] & own[1:-1] & own[:-2] & own[2:]
        assert ang[sel].max() <= most, (share, ang[sel].max())


# ---------------------------------------------------------------------------------------------------------------------
# F9: a carousel's climb
# ---------------------------------------------------------------------------------------------------------------------

def _carousel(layers=3):
    return S.Spool(S.CAROUSEL, 0.040, r_in=0.30, r_out=0.62, a_bot=0.0, layers=layers)


def _climb_gaps(path):
    d = path.spool.d
    _L, phi, a, r, k = sample(path, d / 8.0)
    P = np.stack([r * np.cos(phi), r * np.sin(phi), a], axis=1)
    g = closest(P, phi, 1.05 * d / float(np.min(r))) / d
    sp = path.spool
    near = (r - sp.r_in < 2.0 * d) | (sp.r_out - r < 2.0 * d)
    return float(g.min()), float(g[near].min())


def test_carousel_climb_keeps_clear_of_the_turn_below():
    """0486 F9: before, the climb came to 0.894 d of the turn below it at every layer change."""
    worst, at_climbs = _climb_gaps(S.wind(_carousel()))
    assert worst >= 0.995 and at_climbs >= 0.995, (worst, at_climbs)
    assert worst <= 1.001


def test_the_check_sees_a_climb_rising_evenly(monkeypatch):
    """The same check on a climb that spirals off the wall and rises evenly (as before): about 0.894 d, as 0486 found
    it."""
    def evenly(climb):
        turn = np.linspace(0.0, climb, S.CLIMB_KNOTS)
        return turn, np.linspace(0.0, 1.0, S.CLIMB_KNOTS), turn / (2.0 * math.pi)
    monkeypatch.setattr(S, "_carousel_climb", evenly)
    _worst, at_climbs = _climb_gaps(S.wind(_carousel()))
    assert at_climbs == pytest.approx(0.894, abs=0.01)


@pytest.mark.parametrize("climb", [0.2, math.pi / 4, math.pi / 2, math.pi, 1.5 * math.pi, 2.0 * math.pi])
def test_carousel_rise_shape(climb):
    """Rises from the layer below to the next one, never back, levels out at the top (no kink into the layer where the
    climb is long enough to need a curve), ends where the spiral would be, and keeps CLIMB_CLEAR d from the turns below
    (the side gap at the same angle: the turn below comes d per turn nearer the wall, the climb leaves it by its share
    of a spiral's d per turn). The app always climbs over 90° (``Spool.climb``); a climb of more than a whole turn
    passes over the turns below twice, and the one curve no longer keeps all of CLIMB_CLEAR there (0.995 d at 1.5
    turns), so it is not asked here."""
    t, rise, off = S._carousel_climb(climb)
    assert rise[0] == 0.0 and rise[-1] == pytest.approx(1.0, abs=1e-12)
    assert np.all(np.diff(rise) >= 0.0) and np.all(np.diff(off) >= 0.0)
    assert off[0] == 0.0 and off[-1] == pytest.approx(climb / (2.0 * math.pi), abs=1e-12)
    last = (rise[-1] - rise[-2]) / (t[-1] - t[-2])
    first = (rise[1] - rise[0]) / (t[1] - t[0])
    assert last <= first
    if climb >= math.pi / 4:
        assert last < 0.05 * first
    th = np.linspace(0.0, climb, 4000)
    up = np.interp(th, t, rise)
    x = th / (2.0 * math.pi) + np.interp(th, t, off)
    side = np.where(x <= 1.0, 1.0 - x, np.abs(x - 1.0 - np.round(x - 1.0)))
    assert np.min(np.hypot(side, up)) >= S.CLIMB_CLEAR - 1e-9


# ---------------------------------------------------------------------------------------------------------------------
# F3 / F7: refusals in plain words
# ---------------------------------------------------------------------------------------------------------------------

BASE = dict(d=0.020, r1=0.160, a_lo=0.0, a_hi=0.100, pitch=0.0212, layers=3)


@pytest.mark.parametrize("kw,words", [
    (dict(pitch=0.010), ["pitch (10.0 mm)", "smaller than the rope (20.0 mm)", "at least the rope's diameter"]),
    (dict(pitch=0.0199), ["pitch (19.9 mm)", "smaller than the rope"]),
    (dict(pitch=0.150), ["pitch (150.0 mm)", "wider than the drum between its flanges (100.0 mm)"]),
    (dict(r1=0.001), ["1.0 mm from the axis", "less than half the rope (10.0 mm)", "barrel radius plus half"]),
    (dict(r1=0.0099), ["9.9 mm from the axis", "less than half the rope"]),
    (dict(r1=0.0), ["outside the axis"]),
    (dict(a_hi=0.015), ["narrower between its flanges than one rope"]),
])
@pytest.mark.parametrize("groove", [S.SPIRAL, S.LEBUS])
def test_refused_in_plain_words(kw, words, groove):
    numbers = dict(BASE, **kw)
    with pytest.raises(ValueError) as e:
        S.wind(S.Spool(S.DRUM, groove=groove, **numbers))
    text = str(e.value)
    for w in words:
        assert w in text, text
    assert "Traceback" not in text and "\n" not in text


@pytest.mark.parametrize("kw", [dict(pitch=0.020), dict(pitch=0.100), dict(r1=0.010), dict(pitch=0.020, r1=0.010)])
def test_the_edges_still_wind(kw):
    """A pitch of exactly the rope, a pitch of the whole width and a first layer at exactly half the rope wind."""
    path = S.wind(S.Spool(S.DRUM, **dict(BASE, **kw)))
    assert path.total > 0.0


# ---------------------------------------------------------------------------------------------------------------------
# 0486's "what worked": the read-back (Blender as a Python module, the test model)
# ---------------------------------------------------------------------------------------------------------------------

def test_read_back_stands_where_the_cad_rope_leaves(tmp_path):
    """At the wound length the path stands at a = 0.00 mm from where the CAD rope leaves the drum (0486: 0.00 mm), for
    the test drum as it comes (a spiral groove, as the CAD rope is wound)."""
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    from fresing_render.blender import spool

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        sc = bpy.context.scene
        sc.fresing.out_folder = str(tmp_path)
        model = os.path.join(HERE, "data", "test_spool.step")
        assert bpy.ops.fresing.import_step(filepath=model, quality="normal") == {"FINISHED"}
        spool.set_up_test_model(sc)
        bpy.context.view_layer.update()
        for groove in ("SPIRAL",):
            sp = spool.find(sc, "Drum")
            sp.groove = groove
            sp = spool.find(sc, "Drum")
            assert not sp.problem, sp.problem
            path = spool.path_of(sc, sp)
            _phi, a, _r, _k = S.at(path, np.array([float(sp.wound)]))
            assert abs(float(a[0]) - float(sp.leave[2])) < 1e-5, (groove, float(a[0]), float(sp.leave[2]))
    finally:
        fresing_render.unregister()
