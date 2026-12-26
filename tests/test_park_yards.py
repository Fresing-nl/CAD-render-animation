"""The planner of task 0895a judged from outside: random yards with collision code of its own (``park_yards.py``), the small examples of every
fault found, and nonsense. Written from ``tasks/0895/SLOTS-API.md`` by somebody who did not write the planner.

``FRESING_PARK_YARDS=2000`` runs that many whole yards (up to eight vehicles, in and out again); without it 120 small ones (two vehicles)."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

import park_yards as Y
from fresing_render.core import park_plan as K, park_slots as P

MANY = int(os.environ.get("FRESING_PARK_YARDS", "0"))
PARTS = 12
nan, inf = math.nan, math.inf


def car(name="C", at=(0, 0, 0), kind="Car", **own):
    return P.vehicle(name, "car", kind, at=at, **own)


def bay(x=10.0, **own):
    return P.Site("bay", [P.Slot("A", (x, 0, 0), 0, 6, 2.6, **own)])


def two(**own):
    return P.Site("two", [P.Slot("A", (10, 0, 0), 0, 6, 2.6), P.Slot("B", (10, 4, 0), 0, 6, 2.6)], **own)


def faults(plan, **k):
    return Y.judge(plan, {n: None for n in plan.vehicles}, list(plan.vehicles), **k)


# ---- random yards ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("part", range(PARTS))
def test_random_yards(part):
    bad = []
    for seed in range(part, MANY or 120, PARTS):
        out, _ = Y.look(seed) if MANY else Y.look(seed, seed % 60 == 0, 2, seed % 5 == 0)
        bad += [f"yard {seed}: {k}: {t}" for k, t in out]
    assert not bad, f"{len(bad)} faults\n" + "\n".join(bad[:40])


def test_same_in_another_process():
    """Same input, same result, whatever the order of Python's sets."""
    code = ("import sys, hashlib; sys.path[:0] = ['.', 'tests']\nimport park_yards as Y\nfrom fresing_render.core import park_plan as K\n"
            "for s in (3, 5, 26, 42):\n    a, b, w, g, _ = Y.yard(s, 4)\n    p = K.load(a, b, w, g)\n"
            "    print(s, hashlib.sha1((Y.digest(p) + Y.digest(K.unload(p))).encode()).hexdigest())")
    root = Path(__file__).resolve().parents[1]
    out = [subprocess.run([sys.executable, "-c", code], cwd=root, env={**os.environ, "PYTHONHASHSEED": h}, capture_output=True, text=True, check=True)
           .stdout for h in ("1", "77")]
    assert out[0] and out[0] == out[1]


# ---- the faults found, each as small as it goes ----------------------------------------------------------------------

@pytest.mark.parametrize("at, enter", [((-7, 1, -0.3), "backwards"), ((-11, -7, -1.1), "forwards"), ((-5, -8, -0.6), "forwards")])
def test_one_car_on_open_ground_stays_on_its_line_and_ends_in_its_place(at, enter):
    assert faults(K.load(bay(0.0), [car(at=at)], {"C": K.Wish(enter=enter)})) == []


def test_a_lift_does_not_come_down_on_the_car_under_it():
    lift = P.Site("lift", [P.Slot("under", (0, 0, 0), 0, 5.2, 2.3, 1.9, needs={"lift": "up"})],
                  decks=[P.Deck("lift", {"down": P.At(), "up": P.At(lift=2.0)}, now="down", road="down")],
                  blocks=[P.Block("plate", ((-2.6, -1.25), (2.6, -1.25), (2.6, 1.25), (-2.6, 1.25)), 0.05, 0.15, "lift")])
    plan = K.load(lift, [car(at=(-12, 0, 0))])
    assert faults(plan) == []
    assert plan.states == {"lift": "up"} and plan.notes


@pytest.mark.parametrize("gap", [-100, K.SOON])
def test_nobody_parks_in_the_way_of_one_that_still_drives(gap):
    s = P.Site("s", [P.Slot("far", (60, 0, 0), 0, 6, 2.6), P.Slot("near", (20, 0, 0), 0, 6, 2.6)])
    w = {"A": K.Wish(slot="far", turn=1), "B": K.Wish(slot="near", turn=2)}
    assert faults(K.load(s, [car("A", (-30, 0, 0)), car("B", (8, 0, 0))], w, gap=gap), gap=gap) == []


@pytest.mark.parametrize("end", [20, 60])
def test_out_of_a_bay_beside_a_one_way_lane(end):
    lane = P.Lane("lane", [(-34, 0, 0), (end, 0, 0)], 6, open=True)
    plan = K.load(P.Site("s", P.bays("A", (0, 3.5), 0, 2, lane="lane"), [lane]), [car(at=(-15, 0, 0))])
    assert plan.standing and not K.unload(plan).refused


def test_places_that_must_be_empty_for_each_other():
    s = P.Site("s", [P.Slot("A", (10, 0, 0), 0, 6, 2.6, free=("B",)), P.Slot("B", (10, 4, 0), 0, 6, 2.6, free=("A",))])
    assert faults(K.load(s, [car(), car("D", (0, 5, 0))])) == []


def test_the_height_of_a_painted_lane_counts():
    lane = P.Lane("l", [(-5, 0, 0), (30, 0, 0)], 2.6, 1.4, open=True)
    plan = K.load(P.Site("low", [P.Slot("A", (20, 0, 0), 0, 6, 2.4, lane="l")], [lane]), [car(at=(-15, 0, 0))])
    assert plan.refused, "1.66 m high under a bar at 1.40 m"


# ---- nonsense --------------------------------------------------------------------------------------------------------

def _deck(states, **own):
    return lambda: P.Deck("d", states, **own)


NONSENSE = {
    "where nan": lambda: K.load(bay(), [car(at=(nan, 0, 0))]),
    "where None": lambda: K.load(bay(), [car(at=None)]),
    "height text": lambda: car(height="high"),
    "mirrors nan": lambda: K.load(bay(), [car(mirrors=(nan, 0.1, 1, 1.2))]),
    "roof empty": lambda: K.load(bay(), [car(roof=())]),
    "roof nan": lambda: K.load(bay(), [car(roof=((0, nan), (1, 1)))]),
    "place negative": lambda: bay(length=-5) if False else P.Slot("A", (0, 0, 0), 0, -5, 2),
    "place height nan": lambda: K.load(bay(height=nan), [car()]),
    "place height text": lambda: K.load(bay(height="x"), [car()]),
    "place prefer None": lambda: K.load(P.Site("s", [replace(q, prefer=p) for q, p in zip(two().slots, (None, 0.0))]), [car()]),
    "place enter None": lambda: P.Slot("A", (0, 0, 0), enter=None),
    "deck state words": _deck({"road": {"high": 3}}),
    "deck state number": _deck({"road": 3}),
    "deck states None": _deck(None),
    "deck heading nan": lambda: K.load(replace(bay(on="d"), decks=(P.Deck("d", heading=nan),)), [car()]),
    "lane needs text": lambda: K.load(P.Site("s", [P.Slot("A", (10, 0, 0), lane="l")], [P.Lane("l", [(5, 0), (13, 0)], needs="up")]), [car()]),
    "lane height nan": lambda: K.load(P.Site("s", [P.Slot("A", (10, 0, 0), lane="l")], [P.Lane("l", [(5, 0), (13, 0)], 3, nan)]), [car()]),
    "floor without area": lambda: K.load(replace(bay(), floors=(P.Floor("f", ((0, 0), (1, 0), (2, 0))),)), [car()]),
    "floor z nan": lambda: K.load(replace(bay(), floors=(P.Floor("f", ((-50, -50), (50, -50), (50, 50), (-50, 50)), nan),)), [car()]),
    "margin nan": lambda: K.load(replace(bay(), margin=nan), [car()]),
    "margin negative": lambda: K.load(replace(bay(), margin=-1), [car()]),
    "site weight nan": lambda: K.load(replace(bay(), weight=nan), [car()]),
    "in_lane negative": lambda: P.in_lane(P.Lane("l", [(0, 0), (9, 0)]), -0.3),
    "wish list": lambda: K.load(bay(), [car()], {"C": ["A"]}),
    "wish word": lambda: K.load(bay(), [car()], {"C": {"place": "A"}}),
    "wish turn nan": lambda: K.load(bay(), [car()], {"C": K.Wish(turn=nan)}),
    "wish turn inf": lambda: K.load(bay(), [car()], {"C": K.Wish(turn=inf)}),
    "wish turn text": lambda: K.load(bay(), [car()], {"C": K.Wish(turn="first")}),
    "wish speed 0": lambda: K.load(bay(), [car()], {"C": K.Wish(speed=0)}),
    "wish via point": lambda: K.load(bay(), [car()], {"C": K.Wish(via=(5, 0))}),
    "wish via half": lambda: K.load(bay(), [car()], {"C": K.Wish(via=[(5,)])}),
    "standing twice": lambda: K.load(P.Site("s", [*two().slots, P.Slot("Q", (10, 9, 0))]), [car()], standing={n: (car(n), "A", "forwards") for n in "DE"}),
    "standing sideways": lambda: K.load(two(), [car()], standing={"D": (car("D"), "A", "sideways")}),
    "parked twice": lambda: K.parked(two(), {n: (car(n), "A", "forwards") for n in "DE"}),
    "unload to half": lambda: K.unload(K.load(bay(), [car()]), to={"C": (0, 0)}),
    "unload to nan": lambda: K.unload(K.load(bay(), [car()]), to={"C": (nan, 0, 0)}),
    "data list": lambda: P.site_from({"slots": None}),
    "data number": lambda: P.site_from({"slots": 3}),
    "vehicle word": lambda: P.vehicle("x", "car", "Car", wings=2),
}


@pytest.mark.parametrize("what", NONSENSE)
def test_nonsense_is_a_sentence(what):
    with pytest.raises(ValueError) as e:
        NONSENSE[what]()
    assert type(e.value) is ValueError and Y.sentence(str(e.value)) == ""


def test_far_away_does_not_fill_the_memory():
    """50 km away: a sentence or a plan, not gigabytes (run apart with 2 GB)."""
    code = ("import resource, sys; sys.path[:0] = ['.']\nresource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))\n"
            "from fresing_render.core import park_plan as K, park_slots as P\n"
            "s = P.Site('s', [P.Slot('A', (10, 0, 0), 0, 6, 2.6)])\n"
            "for at, w in (((0, 0, 0), {'C': K.Wish(via=[(1e9, 0)])}), ((1e7, 0, 0), {})):\n"
            "    try:\n        K.load(s, [P.vehicle('C', 'car', 'Car', at=at)], w)\n    except ValueError:\n        pass\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-300:]


def test_data_round_trip():
    for seed in range(12):
        site = Y.yard(seed)[0]
        assert P.site_from(json.loads(json.dumps(site.to_data()))) == site
