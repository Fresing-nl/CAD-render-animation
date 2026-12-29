"""The train that builds track (task 0907c): it fits together, every sleeper gets through it, the rails bend no tighter than a rail can, the gantry clears what it drives over."""
from __future__ import annotations

import itertools
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import rail_lay as R, vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import consist as C, modular, train_frame as F       # noqa: E402
from fresing_render.core.vehicles.trains import _works as W, track_gantry as G, track_layer as L, track_layer_cab as H, track_wagons as T       # noqa: E402

STARTS = ("track_layer", "track_feeder", "track_gantry", "track_sleepers")
MINE = {"track_layer", "layer_cab", "layer_crawler", "lay_unit", "lifted_bogie", "layer_tail", "layer_seat", "track_feeder", "track_flat", "clip_place", "track_gantry", "sleepers"}


def vehicle(start, **own):
    return V.new("rail_wagon", design="rail_" + start, **own)


def drawn(start, *ids, level="close", **own):
    """The parts of these modules of a vehicle in the vehicle's own places."""
    lay = F.FRAME.layout(vehicle(start, **own))
    assert not lay.clashes
    return lay, [q for p in lay.pieces() if p.module.id in ids for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts]


def points(parts, *names):
    got = [q.V for q in parts if not names or q.name in names]
    assert got, names
    return np.concatenate(got)


@pytest.mark.parametrize("start", STARTS)
def test_each_vehicle_is_whole_and_light_enough(start):
    lay = F.FRAME.layout(vehicle(start))
    assert not lay.clashes and V.problems(vehicle(start)) == []
    for level in range(3):
        name = ("close", "near", "light")[level]
        total = 0
        for p in lay.pieces():
            n = sum(len(q.T) for q in modular.model_of(p, name, False, F.BUDGET).parts)
            assert 0 < n <= F.BUDGET[p.kind][level], (p.module.id, name)
            total += n
        assert total <= (300000, 60000, 6000)[level]


@pytest.mark.parametrize("start", STARTS)
def test_every_solid_faces_out(start):
    """No closed shape is inside out: it would be black."""
    for p in F.FRAME.layout(vehicle(start)).pieces():
        if p.module.id not in MINE:
            continue
        for q in modular.model_of(p, "near", False, F.BUDGET).parts:
            assert np.isfinite(q.V).all() and np.isfinite(q.N if hasattr(q, 'N') and q.N is not None else 0).all(), (p.module.id, q.name)
            a = q.V[q.T] - q.V.mean(0)
            _u, k = np.unique(np.round(q.V, 5), axis=0, return_inverse=True)
            f = k.reshape(-1)[q.T]
            e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
            if (np.unique(e, axis=0, return_counts=True)[1] % 2).any():
                continue                                                                # (open: a strip of letters, a lamp's cup)
            assert np.einsum("ij,ij->i", np.cross(a[:, 0], a[:, 1]), a[:, 2]).sum() > -1e-7, (p.module.id, q.name)


def test_the_train_is_a_train():
    for wagons, kind, gantry in itertools.product("1234", ("concrete", "timber"), ("layer", "none", "no")):
        row = C.Row(C.new(("unit", "track_train", {"wagons": wagons, "kind": kind, "gantry": gantry})))
        assert row.faults() == [] and len(row.cars) == 3 + int(wagons)


@pytest.mark.parametrize("kind", [k for k, _t in W.KIND_WORDS])
def test_every_sleeper_is_drawn_and_carried(kind):
    lay, ps = drawn("track_sleepers", "sleepers", level="near", loads=[["sleepers", {"kind": kind, "layers": 4}]] * 2)
    P = points(ps, "SLEEPER")
    assert P[:, 2].min() == pytest.approx(T.STACK, abs=.002) and P[:, 1].max() < 1.36
    assert lay.load == pytest.approx(2 * 4 * T.ROW * W.TONNES[kind], abs=.2)
    drawn("track_layer", "track_layer", "lay_unit", level="near", body_kind=kind)


# ------------------------------------------------------------------------------------------------- the rails' way
def test_a_rail_never_bends_tighter_than_it_can():
    u = np.arange(R.AHEAD + 2, R.LAID - 2, -.01)
    p = R.rail(u)
    for i in (0, 1):
        assert np.abs(np.diff(p[:, i], 2) / 1e-4).max() < 1 / R.BEND * 1.02
        assert np.abs(np.diff(p[:, i])).max() < .0016
    assert p[0].tolist() == [R.WIDE, pytest.approx(R.GROUND + R.FOOT)] and p[-1].tolist() == [pytest.approx(R.SEAT), pytest.approx(0)]
    assert R.LAID > -22.7 - 0 and R.LAID > -(27.3 - 6.6) - .9 - 1.5                      # down before the next wagon's first wheel


def test_sleepers_lie_where_they_lie():
    """Their places belong to the line, not to the machine."""
    a, b = R.places(10.0, 0, 40), R.places(11.7, 0, 40)
    assert a == b[:len(a)] and len(b) > len(a) and b[-1] <= 11.7 + R.SET + 1e-9


def test_the_rails_pass_everything_that_sets_sleepers():
    """Inside the rail's foot there is room for the gripper, the blade and the crawler; the crawler stands on the ballast."""
    lay, ps = drawn("track_layer", "lay_unit", "layer_crawler")
    P = points(ps)
    for x, y, _z in P[np.abs(P[:, 1]) > 1.2]:
        assert abs(y) < R.rail(x - lay.pivot["front"])[0] - .075 - .02
    assert points(ps, "TRACK SHOE")[:, 2].min() == pytest.approx(R.GROUND, abs=.012)
    a = points(ps, "SLEEPER")
    assert a[:, 0].mean() - lay.pivot["front"] == pytest.approx(R.SET, abs=.02) and -.41 < a[:, 2].min() < -.25


@pytest.mark.parametrize("start,ids", [("track_layer", ("track_layer",)), ("track_layer", ("layer_cab",))])
def test_every_clamp_holds_the_rail(start, ids):
    """Two rollers touch the head from above, the flat ones hang under it, nothing goes through it."""
    lay, ps = drawn(start, *ids, body_guides=6)
    P = [q.V for q in ps if q.name == "CLAMP ROLLER"]
    assert len(P) == 2 * 4 * (6 if ids == ("track_layer",) else 1)
    top = [p for p in P if np.ptp(p[:, 2]) > .13]
    for p in top:
        x, y = p[:, 0].mean() - lay.pivot["front"], np.abs(p[:, 1]).mean()
        ry, rz = R.rail(x)
        assert abs(y - ry) < .02 and abs(p[:, 2].min() - rz) < .006
    for p in P:
        if np.ptp(p[:, 2]) > .13:
            continue
        x, (ry, rz) = p[:, 0].mean(), R.rail(p[:, 0].mean() - lay.pivot["front"])
        near = np.abs(np.abs(p[:, 1]) - ry).min()
        assert .008 < near < .045 and rz - .115 < p[:, 2].min() and p[:, 2].max() < rz - .035, x


def test_a_sleeper_gets_from_the_belt_to_the_ground():
    """2.60 m between the girders, above the crawler's yoke and the hangers of the bogie, down the chute to where the gripper takes it."""
    lay, ps = drawn("track_layer", "track_layer")
    x = points(ps, "GIRDER SIDE", "GIRDER WEB")
    assert np.abs(x[:, 1]).min() > 1.30 + .02
    (u0, z0), (u1, z1) = L.CHUTE
    X = lay.pivot["front"]
    _l, more = drawn("track_layer", "lay_unit", "layer_crawler")
    slope = lambda u: float(np.interp(u, (u0, u1 - .06, L.TABLE[0]), (z0, L.TABLE[1] + .13, L.TABLE[1])))           # noqa: E731
    for q in ps + more:                                                                 # nothing stands in its way down: looked at all over every face, not only in its corners
        if q.name.startswith(("SLEEPER", "CHUTE DOG", "CHUTE LIP", "HAND-OVER", "BELT", "LETTERS")):
            continue
        P = over_faces(q)
        u = P[:, 0] - X
        P, u = (w[(u > u0 + .35) & (u < L.TABLE[0]) & (np.abs(P[:, 1]) < 1.30)] for w in (P, u))
        if len(P):
            low = np.array([slope(w) for w in u])
            hit = (P[:, 2] > low + .035) & (P[:, 2] < low + .24)
            assert not hit.any(), (q.name, P[hit][0].round(2), round(float(u[hit][0]), 2))


def over_faces(q, step=.05):
    """Points spread over a part's triangles, none further than ``step`` from the next."""
    A = q.V[q.T]
    big = np.linalg.norm(A - np.roll(A, 1, 1), axis=2).max(1)
    out = [A.reshape(-1, 3)]
    for n in np.unique(np.ceil(big / step).astype(int)):
        n = min(int(n), 60)
        if n > 1:
            g = np.array([(i / n, j / n) for i in range(n + 1) for j in range(n + 1 - i)])
            T = A[np.ceil(big / step).astype(int).clip(max=60) == n]
            out.append((T[:, None, 0] + g[None, :, :1] * (T[:, None, 1] - T[:, None, 0]) + g[None, :, 1:] * (T[:, None, 2] - T[:, None, 0])).reshape(-1, 3))
    return np.concatenate(out)


def test_the_gripper_reaches_the_sleeper_that_waits():
    """The carriage under the machine goes back far enough, the columns are long enough, and on its way it stays above the sleepers that lie there."""
    lay, ps = drawn("track_layer", "lay_unit")
    X = lay.pivot["front"]
    side, stop = points(ps, "CARRIAGE SIDE")[:, 0] - X, points(ps, "CARRIAGE STOP")[:, 0] - X
    assert side.min() - (R.SET - L.WAITS) > stop.max() + .02
    frame, bush = points(ps, "GRIPPER FRAME")[:, 2], points(ps, "COLUMN BUSH")[:, 2]
    assert L.TABLE[1] - R.GROUND - .06 < bush.min() - frame.max() - .02


def test_what_hangs_under_the_clip_wagon_hangs_on_it():
    lay, own = drawn("track_feeder", "clip_place")
    _l, wagon = drawn("track_feeder", "track_feeder")
    rail = [q.V for q in own if q.name == "HANGER RAIL"]
    beams = [q.V for q in wagon if q.name == "CROSS BEAM" and q.V[:, 2].min() > 1.5]
    assert len(rail) == 4
    for r in rail:
        under = [b for b in beams if r[:, 0].min() < b[:, 0].mean() < r[:, 0].max() and abs(b[:, 2].min() - r[:, 2].max()) < .03]
        assert len(under) >= 2


# ------------------------------------------------------------------------------------------------- along the train
def test_the_arms_lie_on_the_seat():
    _a, tail = drawn("track_layer", "layer_tail")
    _b, pan = drawn("track_feeder", "layer_seat")
    a, b = points(tail, "TAIL BALL"), points(pan, "TAIL SEAT")
    assert a[:, 0].mean() + 27.3 / 2 == pytest.approx(b[:, 0].mean() - 15.4 / 2, abs=.01)
    assert 0 <= a[:, 2].min() - (b[:, 2].max() - .06) < .02


def test_the_gantry_s_rails_run_through_the_train():
    ends = []
    x = 0.0
    for start, n in (("track_feeder", 15.4), ("track_gantry", 17.4), ("track_sleepers", 17.4), ("track_sleepers", 17.4)):
        _lay, ps = drawn(start, "track_feeder", "track_flat")
        P = points(ps, "GANTRY RAIL")
        assert P[:, 2].max() == pytest.approx(W.TRACK_Z, abs=.001) and np.abs(P[:, 1]).mean() == pytest.approx(W.TRACK_Y, abs=.001)
        ends.append((x - n / 2 + P[:, 0].max(), x - n / 2 + P[:, 0].min()))
        x -= n
    for (_f, back), (front, _b) in zip(ends, ends[1:]):
        assert 0 <= back - front < .03


@pytest.mark.parametrize("kind", [k for k, _t in W.KIND_WORDS])
def test_the_gantry_clears_what_it_drives_over(kind):
    """With a layer in its claws it goes over a stack of four, the generator, the stops and the clamps; its wheels are on its rails."""
    _lay, g = drawn("track_gantry", "track_gantry", roof=[["track_gantry", {"kind": kind}]])
    P = points(g)
    low = P[(np.abs(P[:, 1]) < 1.33)][:, 2].min()
    most = T.STACK + W.LAYER * 3 + W.tie_high(kind)
    assert low > most + .05, (low, most)
    _lay, w = drawn("track_gantry", "track_flat")
    Q = points(w)
    assert Q[np.abs(Q[:, 1]) < 1.33][:, 2].max() < low - .05
    _lay, w = drawn("track_sleepers", "track_flat")
    assert points(w)[:, 2].max() < low - .05
    wheels = points(g, "GANTRY WHEEL")
    assert wheels[:, 2].min() < W.TRACK_Z < wheels[:, 2].min() + .04 and np.abs(np.abs(wheels[:, 1]).mean() - W.TRACK_Y) < .002


def test_it_fits_the_line():
    """No wider than 3.15 m, the working arms of the laying machine apart, no higher than a wagon may be."""
    for start in STARTS:
        _lay, ps = drawn(start, *MINE)
        P = points([q for q in ps if not q.name.startswith(("CLAMP", "PICK-UP", "GUIDE", "BOLT", "PIN", "HOSE", "GREASE", "WARNING"))])
        assert np.abs(P[:, 1]).max() <= 1.60 and P[:, 2].max() < 4.55, start


def test_the_gripper_sleeper_and_the_chute_do_not_meet():
    _lay, ps = drawn("track_layer", "track_layer", "lay_unit")
    down = points(ps, "CHUTE SIDE", "CHUTE SPROCKET", "CHUTE DOG", "CHUTE SHAFT")
    jaw = points(ps, "JAW", "JAW PAD", "GRIPPER BEAM", "GRIPPER FRAME")
    assert down[:, 0].max() < jaw[:, 0].min() + 0


def test_the_front_platform_has_room_to_stand():
    assert H.DECK == L.FLOOR and 3.52 - H.DECK > 2.1 and H.ROOF - 1.68 > 2.0 and math.isclose(H.LONG + H.AT, 5.98)


def test_the_gantry_s_layer_is_the_stack_s():
    assert G.ROW == T.ROW and (T.ROW * W.PITCH) < G.LEGS[1] - G.LEGS[0] - .6


def test_each_vehicle_of_the_train_has_its_own_number():
    got = [c["v"]["number"] for c in C.unit("track_train", wagons="4")]
    assert len(set(got)) == 7 and all(n.startswith("905 ") for n in got)
