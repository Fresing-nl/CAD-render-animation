"""What big ships do, the sums (task 0890f, ``core/ship_moves.py``): how deep she goes, how a load floats, stands and rides, the water on her deck, her
parts, legs and gangway. No scene."""

SECS = 33      # until a run has recorded it (task 1022)
import copy
import math

import bpy                                                              # noqa: F401  (its math module)
import numpy as np
import pytest

from fresing_render.core import boats as B, ship_moves as M
from fresing_render.core.boats import ship_frame as F


def layout(design, **own):
    sp = B.new(F._TYPES[design].kind, design=design)
    return F.FRAME.layout(B.change_said(sp, **own)[0] if own else sp)


def still(n, down):
    z = np.zeros(n)
    return M.poses(np.asarray(down, float), z, z, z)


def test_a_track_goes_where_it_is_told_and_stays():
    v = M.track(100, 1.0, [(10, 20, 5.0), (40, 60, 0.0)])
    assert v[0] == v[8] == 1.0 and v[19] == v[38] == 5.0 and v[-1] == 0.0
    assert np.abs(np.diff(v)).max() < 1.0                               # no jump


def test_leaning_is_the_way_it_says():
    S = M.poses(np.zeros(1), np.radians([2.0]), np.zeros(1), np.zeros(1))[0]
    assert (S @ [50, 0, 0, 1])[2] > 1 > -1 > (S @ [-50, 0, 0, 1])[2]    # bow up
    S = M.poses(np.zeros(1), np.zeros(1), np.radians([2.0]), np.zeros(1))[0]
    assert (S @ [0, 20, 0, 1])[2] > .5 and abs(np.linalg.det(S[:3, :3]) - 1) < 1e-9        # port up


@pytest.mark.parametrize("design", ["heavy_transport", "heavy_transport_open"])
def test_the_deck_for_a_load_is_the_large_free_one(design):
    lay = layout(design)
    lim = M.limits(lay)
    x0, x1, y0, y1 = lim.free
    assert lim.sinks and lim.most > lim.deck + 8 and x1 - x0 > .6 * lay.length and y1 - y0 > .9 * lay.beam
    for b in M.boxes(lay):                                              # nothing stands in it
        assert b[4] > lim.deck + 3 or b[1] <= x0 + .1 or b[0] >= x1 - .1 or b[3] <= y0 + .1 or b[2] >= y1 - .1


def test_an_ordinary_ship_does_not_put_her_deck_under():
    for design in ("car_carrier", "bulk_carrier", "service_ship"):
        lim = M.limits(layout(design))
        assert not lim.sinks and lim.most <= lim.deck - M.DRY + .01


LOAD = M.Load((0.0, 0.0), (60.0, 24.0), 4.0, 5.0, 4.0)                  # stands 0.6 m over a deck at 3.4


def test_a_load_that_stands_there_rides_along_and_floats_off():
    down = np.r_[np.zeros(10), np.linspace(0, 12, 200), np.full(10, 12)]
    S = still(len(down), down)
    got = M.carry(S, LOAD, [], None, (-90, 40, -20, 20))
    z = got["M"][:, 2, 3]
    assert np.allclose(z[:10], 0)
    ride = got["rides"]
    assert ride[0] and not ride[-1]
    i = int(np.argmin(ride))
    assert abs(down[i] - 9.0) < .2                                      # it floats when its keel, 4 m up, is as deep as it lies: 5
    assert np.allclose(z[i + 2:], -9.0, atol=.02) and np.allclose(z[:i - 1], -down[:i - 1], atol=1e-6)


def test_a_load_comes_in_lands_and_rises():
    n = 400
    down = np.r_[np.full(200, 11.0), np.linspace(11, 0, 200)]
    way = M.timed(np.array([[0, -80, 0], [0, 0, 0.0]]), 180)
    got = M.carry(still(n, down), LOAD, [(1, way)], (0, -80, 0), (-90, 40, -20, 20))
    y, z = got["M"][:, 1, 3], got["M"][:, 2, 3]
    assert abs(y[0] + 80) < .5 and abs(y[190]) < 1e-6 and not got["stuck"]
    assert abs(z[0] + 9) < 1e-6 and abs(z[-1]) < 1e-6 and (np.diff(z) > -1e-6).all()       # afloat: 9 m under its place on the deck; then only up
    assert np.abs(np.diff(got["M"][:, :3, 3], axis=0)).max() < 1.0


def test_a_load_cannot_be_pulled_off_dry_deck():
    way = M.timed(np.array([[0, 0, 0], [0, -80, 0.0]]), 90)
    got = M.carry(still(100, np.zeros(100)), LOAD, [(1, way)], None, (-90, 40, -20, 20))
    assert got["stuck"]


def test_water_stands_on_a_deck_that_comes_up_and_runs_off():
    fps = 25
    down = np.linspace(8, 0, 16 * fps)
    w = M.water(3.3, still(len(down), down), (-90, 40, -20, 20), fps)
    out = int(np.argmax(down < 3.3))
    assert .2 < w.high[out] <= M.HEAD + 1e-6 and w.high[out + 6 * fps] < .5 * w.high[out]
    assert (w.high >= 0).all() and (np.diff(w.high[out + 1:]) <= 1e-9).all()
    assert abs(w.wet[-1] - 8) < .01 and w.shine[-1] > .4               # wet up to where the sea has been
    dry = M.water(3.3, still(50, np.zeros(50)), (-90, 40, -20, 20), fps)
    assert dry.high.max() == 0 and dry.shine.max() == 0


def test_legs_reach_the_bed_before_they_lift():
    legs, up, said = M.jack(600, [(1, 600, 8.0)], 28.0, -72.0)
    assert not said and abs(up[-1] - 8) < 1e-6 and abs(legs[-1] + 36) < 1e-6
    assert up[np.argmax(legs < -27.9) - 5] < .02 and np.allclose((legs + up)[up > .05], -28.0, atol=.02)      # the feet stay on the bed
    legs, up, said = M.jack(600, [(1, 600, 8.0)], 90.0, -72.0)
    assert said                                                        # too short: said


def test_a_gangway_keeps_its_tip_on_the_spot():
    mv = [dict(axis=(0, 0, 1), how="turn", lo=-180, hi=180), dict(axis=(0, -1, 0), how="turn", lo=-18, hi=22), dict(axis=(1, 0, 0), how="slide", lo=0, hi=9)]
    hinges, tip = [(10, 0, 12), (12.6, .9, 12.8), (12.6, .9, 13.6)], (34.0, .9, 13.0)
    t = np.linspace(0, 20, 200)
    goal = np.stack([10 + .4 * np.sin(t), 27.5 + .5 * np.sin(.7 * t), 13 + 1.2 * np.sin(.9 * t)], -1)
    v, off = M.reach(mv, hinges, tip, goal, first=np.zeros(3))
    assert off.max() < .002
    i = 77
    A = np.eye(4)
    for j in range(3):
        A = A @ M.moved(mv[j], hinges[j], v[i, j])[0]
    assert np.allclose((A @ [*tip, 1])[:3], goal[i], atol=.002)
    assert np.abs(np.diff(v, axis=0)).max() < 1.5
    _v, off = M.reach(mv, hinges, tip, goal + (0, 40, 0), first=np.zeros(3))
    assert off.min() > 5                                               # out of reach: said by how much, not hidden


@pytest.mark.parametrize("design,kinds", [("car_carrier", {"ramp"}), ("wind_installer", {"legs", "crane"}), ("bulk_carrier", {"crane"}), ("heavy_lift", {"crane", "hatches"})])
def test_her_works_are_found_and_stay_within_what_her_parts_can(design, kinds):
    sp = B.new(F._TYPES[design].kind, design=design)
    mv = F.make(sp, "near").moves
    got = M.works(mv)
    assert kinds <= {w.kind for w in got} and len({w.title for w in got}) == len(got)
    for w in got:
        for n in w.values:
            v = w.at(np.linspace(0, 1, 21), n)
            assert mv[n].lo - 1e-6 <= v.min() and v.max() <= mv[n].hi + 1e-6
            assert abs(v[0] - w.values[n][0]) < 1e-6 and abs(v[-1] - w.values[n][1]) < 1e-6


@pytest.mark.parametrize("start", [(170, 3, .4), (0, -90, 0.0), (-180, 5, 1.2), (60, 70, 0.0)])
def test_a_load_goes_round_her_house_and_towers_with_its_tugs(start):
    """Two towers at her stern, a house at her bow: from wherever it lies, over every side it is asked for."""
    high = [(70, 108, -20, 20, 3, 40), (-105, -94, 13, 21, 3, 25), (-105, -94, -21, -13, 3, 25)]
    for side in ("AUTO", *M.SIDES):
        got = M.plan(side, (-20, 0), (50, 20), 5.0, high, 44.0, -108.0, 108.0, 0.0, start, 4, away=80.0)
        way = got["way"]
        assert side in ("AUTO", got["side"]) and np.allclose(way[0], start) and np.allclose(way[-1], (-20, 0, 0)) and not got["tight"]
        assert np.hypot(*np.diff(way[:, :2], axis=0).T).max() < .6
        assert not M.touches(way[:, :2], way[:, 2], (50, 20), high).any()


def test_legs_that_are_too_short_go_down_all_the_same_and_say_it_once():
    legs, up, said = M.jack(400, [(1, 200, 8.0), (220, 380, 0.0)], drop=80.0, lo=-60.0)
    assert legs.min() == pytest.approx(-60) and up.max() == 0 and abs(legs[-1]) < 1e-6 and len(said) == 1


def test_a_dredge_pipe_stops_at_the_seabed():
    """A frame swings out, a slide goes down, the pipe turns down on it; two stiff joints and the head hang on it."""
    turn, slide = dict(how="turn", axis=(0, -1, 0)), dict(how="slide")
    mv = {"pipe_out": ((60, -14, 8), dict(slide, axis=(0, -1, 0), lo=0, hi=3.8), "body"), "pipe_slide": ((60, -14, 8), dict(slide, axis=(0, 0, -1), lo=0, hi=14), "pipe_out"),
          "pipe_upper": ((60, -14, 8), dict(turn, lo=0, hi=55), "pipe_slide"), "draghead": ((-20, -14, 8), dict(turn, lo=-50, hi=15), "pipe_upper")}
    values = {"pipe_out": (0, 3.8), "pipe_slide": (0, 14.0), "pipe_upper": (0, -34.0), "draghead": (0.0, 0.0)}
    mv["pipe_upper"][1].update(lo=-55, hi=0)
    P = {"pipe_upper": np.array([(60, -14, 8), (-20, -14, 8.0)]), "draghead": np.array([(-20, -14, 6), (-24, -14, 6.0)])}

    def low(got):
        A = np.eye(4)
        for n in values:
            A = A @ M.moved(mv[n][1], mv[n][0], got[n][1])[0]
        return (P["draghead"] @ A[2, :3]).min() + A[2, 3]
    if low(values) > 0:                                                 # (which way is down is the drawing's; here: turned the other way)
        values["pipe_upper"], mv["pipe_upper"][1]["lo"], mv["pipe_upper"][1]["hi"] = (0, 34.0), 0, 55
    assert low(values) < -40
    for depth in (15.0, 25.0, 50.0):
        assert abs(low(M.to_bed(values, mv, P, depth)) + depth) < .01
    deep = M.to_bed(values, mv, P, 300.0)
    assert abs(deep["pipe_upper"][1]) == 55 and low(deep) > -300        # out of reach: as far as it can
    assert M.to_bed(values, mv, P, 2.0)["pipe_upper"][1] == 0           # already on the bed: it is not turned into it


@pytest.mark.parametrize("cover", ["lift", "side"])
def test_hatch_covers_open_without_going_through_one_another(cover):
    from fresing_render.core.boats.ship_parts import decks
    lay = layout("heavy_lift")
    p = next(p for p in lay.puts if p.module.id == "hatches")
    v = copy.copy(p.v)
    v.__dict__["cover"] = cover
    m = decks._hatches(v)
    nodes = [n for n in m.moves if n.startswith("hatch_1_")]
    assert nodes
    frame = max(q.V[:, 2].max() for q in m.parts if q.name == "COAMING")
    for u in np.linspace(0, 1, 9):
        A = {}
        for n in nodes:                                                 # (a panel hangs on the one before it)
            mv = m.moves[n]
            A[n] = A.get(mv.on, np.eye(4)) @ M.moved(mv, mv.at, u * M._far(mv))[0]
        for n in nodes:
            P = np.concatenate([q.V for q in m.parts if q.node == n])
            Q = P @ A[n][:3, :3].T + A[n][:3, 3]
            assert Q[:, 2].min() > frame - .75, (n, u)                    # never into the hold (a panel's thickness while it turns)
            assert np.abs(Q[:, 1]).max() < lay.beam / 2 + .2              # never outside her


def test_the_way_in_is_free_of_house_and_towers():
    lay = layout("heavy_transport")
    lim = M.limits(lay)
    spot = ((lim.free[0] + lim.free[1]) / 2, 0.0)
    side = M.choose_side("AUTO", spot, (60, 24), 2.0, M.boxes(lay), None)
    assert side in ("PORT", "STARBOARD")
    way = M.way_in(side, spot, (60, 24), lay.beam, lay.size().stern, None)
    assert np.allclose(way[-1][:2], spot) and abs(way[0][1]) > lay.beam / 2 + 12
    for n in range(1, 7):                                               # the tugs clear the load and each other
        P = np.array([t[:2] for t in M.tug_spots(n, side, (60, 24), lay.beam, 25, spot)])
        assert len(P) == n
        if n > 1:
            d = np.hypot(*(P[:, None] - P[None]).T) + 99 * np.eye(n)
            assert d.min() > 10
    assert M.SAID and not math.isnan(way.sum())


def test_the_figures_on_both_towers_can_be_read():
    """A tower on the other side is the mirror image of its twin; its draught figures were too (seen in the clip's pictures)."""
    sp = B.new(F._TYPES["heavy_transport"].kind, design="heavy_transport")
    towers = [q for q in F.make(sp, "near").parts if q.name == "DRAUGHT MARKS" and q.V[:, 0].mean() < -90 and np.ptp(q.V[:, 2]) > 10]
    assert len(towers) == 2
    seen = []
    for q in towers:
        for s in (-1, 1):                                               # each face as one reads it, standing before it
            on = q.N[:, 1] * s > .5
            assert on.sum() > 300
            seen.append(np.c_[-s * (q.V[on, 0] - (q.V[:, 0].min() + q.V[:, 0].max()) / 2), q.V[on, 2]])
    for P in seen[1:]:
        assert np.hypot(*(P[:, None] - seen[0][None]).transpose(2, 0, 1)).min(1).max() < .02
