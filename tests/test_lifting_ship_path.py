"""Task 0858e: ``core/lifting_ship_path.py`` – every number of all poses at once against ``lifting_ship.work_out`` for each pose
alone, and the picked worst pose of each row against a plain search over every pose."""

from __future__ import annotations

import math
import re
from dataclasses import fields, replace

import numpy as np
import pytest

from fresing_render.core import lifting as L, lifting_path as P, lifting_ship as K, lifting_ship_path as SP

from test_lifting_ship import CHARTS, FOOT, UNIT, WINCH, cv95

STILL_CHART = [L.Chart([10, 14, 20], [15e3, 12e3, 8e3], {})]


@pytest.fixture(scope="module")
def deck():
    return K.still(cv95(), dt=SP.STEP)


@pytest.fixture(scope="module")
def other():
    return K.still(cv95("CALM"), dt=SP.STEP, bow_az=90.0, origin=(18.0, 40.0, 0.0))


def way(n, **kw):
    """The boom slews from over the deck to outside the side, luffs out and lowers: ``n`` poses."""
    out = []
    for i in range(n):
        f = i / max(n - 1, 1)
        a, r = math.radians(200.0 - 130.0 * min(1.0, 2 * f)), 12.0 + 7.0 * max(0.0, 2 * f - 1.0)
        tip = (FOOT[0] + r * math.cos(a), FOOT[1] + r * math.sin(a), 19.0 - 3.0 * f)
        base = dict(tip=tip, foot=FOOT, load=6000.0, rigging=100.0, hook_block=300.0, rope=12.0 + 30.0 * abs(f - 0.4),
                    mode=K.ACTIVE, winch=WINCH, unit=UNIT, hoisting=0.1 * (i % 3 == 0), charts=CHARTS, hs=1.0, off_limit=6.0,
                    side_limit=6.0, allowed=0.5, daf=1.3)
        out.append(SP.Pose(float(i), K.Lift(**{**base, **kw})))
    return out


def same(a: K.Numbers, b: K.Numbers):
    """``a`` (all at once) says what ``b`` (one alone) says, number by number."""
    for f in fields(K.Numbers):
        x, y = getattr(a, f.name), getattr(b, f.name)
        if f.name in ("held", "made_of"):
            continue
        if f.name == "series":
            x, y = K.swing_through(x["asked"]), K.swing_through(y["asked"])
        if isinstance(y, float):
            assert x == pytest.approx(y, rel=1e-7, abs=1e-8), f.name
        else:
            assert x == y, f.name


CASES = {
    "off": dict(mode=K.OFF),
    "off, rope unknown": dict(mode=K.OFF, rope=None),
    "passive": dict(mode=K.PASSIVE),
    "passive on its stops": dict(mode=K.PASSIVE, unit=K.Unit(1.2, 12.0, 2000.0, 10000.0)),
    "active": dict(),
    "active, a weak winch": dict(winch=K.Winch(0.9, 0.5, 0.3, 2)),
    "active, hoisting takes all": dict(winch=K.Winch(0.18, 0.5, 0.3, 2)),
    "active, winch not entered": dict(winch=K.Winch(speed=1.0)),
}


@pytest.mark.parametrize("name", list(CASES))
def test_all_poses_at_once_give_each_poses_own_numbers(deck, name):
    lifts = [p.lift for p in way(5, **CASES[name])]
    for got, lf in zip(SP.run(SP.numbers(deck, lifts)), lifts):
        same(got, K.work_out(deck, lf))


@pytest.mark.parametrize("mode", [K.OFF, K.PASSIVE, K.TENSION])
def test_the_same_behind_another_deck(deck, other, mode):
    """A load that stands on a barge: what is asked of the winch, the rope's lean to its place there, the jerk of lifting off."""
    lifts = [replace(p.lift, at=(1.0 + i, 2.0, 3.0)) for i, p in enumerate(way(4, mode=mode, against=other, stiffness=2e6))]
    for got, lf in zip(SP.run(SP.numbers(deck, lifts)), lifts):
        want = K.work_out(deck, lf)
        assert want.pick_up is not None
        same(got, want)
    blind = [replace(x, stiffness=None) for x in lifts] + [replace(x, stiffness=None) for x in lifts[:1]]
    assert all(any("stiffness" in m for m in n.missing) for n in SP.run(SP.numbers(deck, blind)))


def test_the_swing_of_every_tip(deck):
    tips = [p.lift.tip for p in way(4)]
    for got, tip in zip(SP.run(SP.swings(deck, tips, 8.0, 40.0)), tips):
        want = K.worst_swing(deck.place(tip)[:, :2], deck.dt, deck.start, 8.0, 40.0)
        assert got == pytest.approx(want, rel=1e-7)


def plain(deck, poses, _kept={}):                       # noqa: B006 - the three searches of one lift share it
    """The plain search: every pose worked out alone, the worst of each row (the first of equal ones)."""
    one = repr(poses[0].lift)
    if one in _kept:
        return _kept[one]
    span = SP.ropes_of([p.lift for p in poses])
    table = [K.rows(deck, replace(p.lift, ropes=span)) for p in poses]
    out = {}
    for c, cid in enumerate(SP.IDS):
        i = max(range(len(poses)), key=lambda k: SP.key_of(table[k][c]))
        out[cid] = (i, table[i][c])
    _kept[one] = out
    return out


@pytest.mark.parametrize("kw", [dict(), dict(mode=K.PASSIVE), dict(mode=K.OFF, charts=STILL_CHART),
                                dict(allowed=None, daf=None, off_limit=None)], ids=["active", "passive", "off", "missing"])
@pytest.mark.parametrize("most, at_once", [(None, SP.AT_ONCE), (None, 10), (15, SP.AT_ONCE)], ids=["at once", "in parts", "old cap"])
def test_the_worst_pose_is_the_plain_searchs(deck, kw, most, at_once):
    poses = way(31, **kw)
    got = SP.run(SP.worst(deck, poses, keep=(15,), most=most, at_once=at_once))
    assert got.looked == len(poses)
    for cid, (i, r) in plain(deck, poses).items():
        j, mine, n = got.worst[cid]
        assert SP.how(mine, n, replace(poses[j].lift, ropes=SP.ropes_of([p.lift for p in poses])))
        assert SP.key_of(mine) == pytest.approx(SP.key_of(r)), cid
        assert (j, mine.message) == (i, r.message), cid


def test_the_step_is_fine_enough(deck):
    """The ship every 0.04 s against every 0.02 s: the six rows' numbers within half a percent."""
    fine = K.still(cv95())
    for mode in (K.OFF, K.PASSIVE, K.ACTIVE):
        lf = way(3, mode=mode)[2].lift
        a, b = K.work_out(deck, lf), K.work_out(fine, lf)
        for k in ("rise", "speed", "accel", "off_lead", "side_lead", "arm", "left", "factor"):
            assert getattr(a, k) == pytest.approx(getattr(b, k), rel=5e-3), (mode, k)


def test_the_rows_words(deck):
    row = {r.id: r for r in (SP.row_of(x, t=3.0) for x in K.rows(deck, way(3)[2].lift))}
    assert set(row) == set(SP.IDS) and all(r.t == 3.0 and r.title == P.TITLES[r.id] for r in row.values())
    assert row["C14"].value.startswith("±0.1") and row["C14"].limit == "±0.50 m"
    assert row["C15"].limit == "× 1.30" and row["C16"].value.endswith(" s")
    assert "°" in row["C12"].value and " / " in row["C12"].value
    ok = K.rows(deck, replace(way(3)[2].lift, load=3000.0))[0]
    assert ok.status == L.OK and "within" in SP.row_of(ok).words
    up = SP.row_of(ok, floor=L.NOT_CHECKED, more=["The chart is for another sea."])
    assert up.status == L.NOT_CHECKED and up.words.endswith("The chart is for another sea.")
    assert "within" not in up.words.lower()
    for r in row.values():
        assert not any(w in r.words.lower() for w in L.FORBIDDEN_WORDS)


def test_the_poses_of_one_lift_share_what_they_hold(deck):
    a, b = way(2)
    b.lift.load = 7000.0
    with pytest.raises(ValueError, match="share the load"):
        SP.run(SP.numbers(deck, [a.lift, b.lift]))


def test_every_number_of_a_long_film_in_one_pass(deck):
    """600 poses: the numbers of three of them are their own (blocks of time, the last short block)."""
    lifts = [p.lift for p in way(600)]
    got = SP.run(SP.numbers(deck, lifts))
    for i in (0, 311, 599):
        same(got[i], K.work_out(deck, lifts[i]))
    assert np.ptp([n.rise for n in got]) > 0.3


def test_a_pick_up_from_another_deck_beside_the_free_lift(deck, other):
    """The same lift hanging free and, at its first pose, taken off a barge: both are looked at, the worse one counts."""
    free = way(5, mode=K.OFF, stiffness=2e6)
    off = SP.Pose(0.0, replace(free[0].lift, against=other, at=(0.0, 0.0, 2.0)))
    got = SP.run(SP.worst(deck, [*free, off]))
    want = plain(deck, [*free, off])
    assert {c: x[0] for c, x in got.worst.items()} == {c: x[0] for c, x in want.items()}
    assert got.worst["C15"][0] == 5 and got.worst["C15"][2].pick_up > 1.0


def test_a_load_that_hangs_free_of_the_deck_the_winch_follows(deck, other):
    """``stands`` False: the hook follows that deck, nothing is lifted off it; both sums say so, side by side in one lift."""
    lifts = [way(1, against=other, at=(0.0, 0.0, 3.0), stiffness=2e5, hoisting=0.3, rope=60.0, stands=on)[0].lift for on in (True, False)]
    got = SP.run(SP.rows_of_all(deck, [SP.Pose(i, x) for i, x in enumerate(lifts)]))
    on, free = (K.work_out(deck, x) for x in lifts)
    assert on.pick_up > 1.05 and on.pick_speed > 0.3 and free.pick_up is None and free.pick_speed is None
    assert free.factor < on.factor and free.left == pytest.approx(on.left) and free.off_lead <= on.off_lead
    for x, n, rs in zip(lifts, (on, free), got):
        for a, b in zip(K.rows(deck, x, n), rs):
            assert a.status == b.status and (a.value is None) == (b.value is None)
            assert a.value is None or a.value == pytest.approx(b.value, rel=1e-6)
    assert re.search(r"t/m at \d", SP.how(K.rows(deck, lifts[0], on)[4], on, lifts[0]))


def level_deck():
    return K.Deck(np.arange(20) * 0.04, np.zeros((20, 3)), np.tile(np.eye(3), (20, 1, 1)), moves=False)


def test_one_frame_over_the_chart_step_in_a_long_lift():
    """1013a: the high, broad shoulder at frame 901 stays inside 14 m. Only frame 1501 passes it."""
    from test_lifting_ship import lift
    poses = []
    for i in range(3001):
        radius = 13.99 + 0.00999 * math.exp(-((i - 900) / 80) ** 2) + 0.0101 * math.exp(-((i - 1500) / 8) ** 2)
        tip = (FOOT[0] + radius * math.cos(0.0004 * i), FOOT[1] + radius * math.sin(0.0004 * i), 19.0)
        poses.append(SP.Pose(i + 1, lift(mode=K.OFF, tip=tip, load=8200.0)))
    got = SP.run(SP.worst(level_deck(), poses, keep=(0, 3000)))
    i, r, _ = got.worst["C11"]
    assert (poses[i].frame, r.status, r.use) == (1501, L.RED, 8600 / 8000)
    assert got.looked == len(poses)


def test_300_sea_lifts_against_an_independent_sum_at_every_pose():
    """1013a: the sea chart already allows for motion. No solver lookup, pose selection or colour helper in the reference."""
    from random import Random
    from test_lifting_ship import lift
    rng = Random(1013)
    colours = set()
    for trial in range(300):
        # A short piece of heave is enough for the chart check. It cannot certify the motion checks.
        hs = rng.choice([1.0, 1.00001, 1.03, 1.5, 1.5001, rng.uniform(0.5, 2.5)])
        t = np.arange(60) * SP.STEP
        z = hs / 4 * np.sin(2 * math.pi * t / rng.uniform(5, 12))
        deck = K.Deck(t, np.c_[0 * t, 0 * t, z], np.tile(np.eye(3), (len(t), 1, 1)))
        load, rig, block = rng.uniform(1500, 10500), rng.uniform(20, 350), rng.uniform(50, 550)
        count = 3001 + trial if trial < 3 else rng.randint(8, 41)
        # One pose can take a different boom chart, even when its radius hardly changes.
        change = rng.randrange(1, count - 1)
        sets = []
        for boom in (0, 1):
            sets.append([L.Chart([8, 14, 18], [18000 - cut, 13000 - cut, 9500 - cut], {"hs": h},
                                 includes_hook_block=rng.choice([True, False]))
                         for h, cut in [(2.5, 4000 + 800 * boom), (1.0, 800 * boom), (1.5, 2000 + 800 * boom)]])
        poses, uses = [], []
        for i in range(count):
            radius = rng.choice([14, 13.9999, rng.uniform(8.1, 14)]) if i != change else 14.0001
            a = rng.uniform(-math.pi, math.pi)
            tip = (FOOT[0] + radius * math.cos(a), FOOT[1] + radius * math.sin(a), 19)
            charts = sets[int(i == change)]
            x = lift(mode=K.OFF, tip=tip, charts=charts, hs=hs, load=load, rigging=rig, hook_block=block, rope=None)
            poses.append(SP.Pose(i + 1, x))
            chart = min((c for c in charts if c.config["hs"] >= hs), key=lambda c: c.config["hs"])
            capacity = next(m for r, m in zip(chart.radius, chart.capacity) if radius <= r)
            uses.append((load + rig + (0 if chart.includes_hook_block else block)) / capacity)
        peak = max(uses)
        colour = L.RED if peak > 1 else L.AMBER if peak >= 0.75 else L.OK
        colours.add(colour)
        got = SP.run(SP.worst(deck, poses, at_once=SP.AT_ONCE if count > 3000 else 13))
        i, row, _ = got.worst["C11"]
        assert got.looked == count and i == change, trial
        assert row.use == pytest.approx(peak) and row.status == colour, trial
    assert colours == {L.OK, L.AMBER, L.RED}


def test_one_fast_hoist_between_samples_overloads_the_winch():
    from test_lifting_ship import lift
    poses = [SP.Pose(i, lift(hoisting=2.2 if i == 1500 else 0.1)) for i in range(3001)]
    found = SP.run(SP.worst(level_deck(), poses))
    i, row, _ = found.worst["C13"]
    assert i == 1500 and row.status == L.RED and row.use == pytest.approx(1.1)


def test_how_uses_the_block_rule_of_the_selected_chart():
    """The physical block stays on the lift, also with the still-water fallback."""
    from test_lifting_ship import lift
    deck = level_deck()
    charts = [CHARTS[0], replace(CHARTS[1], includes_hook_block=True)]
    for tables, hs, included in [(charts, 1.5, False), (charts, 1.51, True),
                                 ([replace(STILL_CHART[0], includes_hook_block=True)], 1.5, True)]:
        x = lift(mode=K.OFF, charts=tables, hs=hs)
        n = K.work_out(deck, x)
        row = K.rows(deck, x, n)[0]
        words = SP.how(row, n, x)
        assert ("+ 0.30 t hook block" in words) == (not included)
        assert ("chart includes the hook block" in words) == included
        assert row.value == pytest.approx((6100 if included else 6400) * (1 if tables is charts else 1.3))
        assert x.hook_block == 300


def test_an_incomplete_batch_cannot_give_a_green_result(monkeypatch):
    def incomplete(*args):
        rows = yield from original(*args)
        return rows[:-1]

    original = SP.rows_of_all
    monkeypatch.setattr(SP, "rows_of_all", incomplete)
    with pytest.raises(ValueError, match="Not every pose"):
        SP.run(SP.worst(level_deck(), way(3, mode=K.OFF)))
