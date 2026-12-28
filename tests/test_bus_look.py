"""The look of the new buses (task 0888b): panes that mirror calmly, ends and sides that meet, a sign one can read, nothing that floats."""
import bpy  # noqa: F401  (first: it brings mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F, bus_kit as K, modular


@pytest.fixture(scope="module")
def lay():
    return F.FRAME.layout(V.new("bus", design="bus_city"))


@pytest.fixture(scope="module")
def ends(lay):
    return {k: modular.model_of(next(p for p in lay.pieces() if p.kind == k), "near", False, F.BUDGET) for k in ("front", "rear")}


def of(m, *names):
    return [p for p in m.parts if p.name in names]


@pytest.mark.parametrize("end,name,low,high", (("front", "WINDSCREEN", 1.30, 2.50), ("front", "SIGN GLASS", 2.68, 2.92), ("rear", "REAR GLASS", 1.88, 2.44)))
def test_a_pane_mirrors_as_one_even_bend(ends, end, name, low, high):
    """The shine of neighbours differs only as an even bend does: no triangle of the pane tears the picture in it."""
    for p in of(ends[end], name):
        on = (np.abs(p.V[:, 1]) < .95) & (p.V[:, 2] > low) & (p.V[:, 2] < high)
        N, P = p.N[on], p.V[on]
        lift = np.degrees(np.arcsin(N[:, 2]))
        A = np.stack([np.ones(len(P)), P[:, 1] ** 2, P[:, 2]], 1)
        rest = lift - A @ np.linalg.lstsq(A, lift, rcond=None)[0]
        assert len(P) > 15 and np.abs(rest).max() < .5, (name, len(P), np.abs(rest).max())
        E = np.linalg.norm(p.V[p.T] - p.V[np.roll(p.T, 1, 1)], axis=2)
        assert E.max() < .27


def test_finer_keeps_the_surface():
    V0 = np.array([(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)], float)
    T0, N0 = np.array([(0, 1, 2), (0, 2, 3)]), np.tile([1.0, 0, 0], (4, 1))
    v, t, n = K.finer(V0, T0, N0, .2)
    a = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    assert abs(a[:, 0].sum() - 2) < 1e-9 and (a[:, 0] > 0).all() and np.linalg.norm(v[t] - v[np.roll(t, 1, 1)], axis=2).max() <= .2
    E = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    _, c = np.unique(E, axis=0, return_counts=True)
    rim = c == 1
    assert c.max() == 2 and rim.sum() >= 20 and np.allclose(n, [1, 0, 0])                      # one closed sheet, no point in the middle of an edge


def test_the_ends_meet_the_roof(lay, ends):
    """The roof's painted edge of front and rear lies on the line of the roof tiles where they meet."""
    top = 2.95 + .25
    line = K.resample(np.pad(K.shoulder(1.275, top, n=80, inner=0.0), ((0, 0), (0, 1))), 400, False)[:, :2]
    for m, name in ((ends["front"], "ROOF FRONT PANEL"), (ends["rear"], "ROOF REAR PANEL")):
        P = np.concatenate([p.V for p in of(m, name)])
        P = P[(np.abs(P[:, 0]) < .004) & (P[:, 2] > 2.92)]
        d = np.linalg.norm(np.abs(P[:, None, 1:]) * [1, 1] - line[None], axis=2).min(1)
        assert len(P) > 10 and np.percentile(d, 95) < .010, (name, np.percentile(d, 95))


def test_a_sign_reads_from_outside_on_both_sides(lay):
    """The line's number stands beside the front door only, and never mirrored."""
    got = []
    for p in lay.pieces():
        if p.kind == "sign" and p.v.lamp.startswith("sign_side"):
            for q in modular.placed(modular.model_of(p, "near", False, F.BUDGET), p).parts:
                if q.name == "SIGN LAMPS":
                    got.append((np.sign(q.V[:, 1].mean()), q))
    assert len(got) == 1 and got[0][0] < 0                                                       # on the right, where the doors are
    q = got[0][1]
    u = q.V[:, 0]                                                                                # who stands on the right sees +x on the right
    first = q.V[u < u.min() + .035]                                                              # "1": the first letter is narrow and has a foot
    assert np.ptp(first[:, 2]) > .8 * np.ptp(q.V[:, 2])


@pytest.mark.parametrize("level", ("near", "light"))
def test_the_cameras_hang_on_the_bus(lay, level):
    p = next(q for q in lay.pieces() if q.module.role == "mirror")
    m = modular.placed(modular.model_of(p, level, False, F.BUDGET), p)
    P = np.concatenate([q.V for q in m.parts])
    P = P[P[:, 1] > 0]
    front = max(q.at[0] for q in lay.pieces() if q.kind == "side")
    assert P[:, 1].min() < 1.285 and P[:, 0].max() < front + .01


def test_the_inside_is_lit(lay):
    lamps = [q for p in lay.pieces() for q in modular.model_of(p, "light", False, F.BUDGET).lamps if q.name.startswith("inside")]
    assert len(lamps) >= 4 and all(q.power > 100 for q in lamps)
