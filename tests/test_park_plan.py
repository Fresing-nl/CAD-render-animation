"""Task 0895a: the planner (``core/park_plan.py``): who goes where, in what order, by which way – and what the user set is held.

The four big examples with their time limits; the random yards of the independent tester are in ``test_park_yards.py``."""

import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import park_sites as S
import pytest
import steady

from fresing_render.core import park_plan as K, park_slots as P, park_ways as W

ROOT = Path(__file__).resolve().parents[1]
rad = math.radians


@pytest.fixture(scope="module")
def truck():
    t = steady.start()
    p = K.load(S.truck_yard(), S.eight_cars())
    return p, steady.since(t)


def box(v, pose, grow=0.0):
    return W.rect((pose[0], pose[1], pose[3]), -v.model.ends[1] - grow, v.model.ends[0] + grow, v.width / 2 + grow)


def drives_true(plan):
    """Every drive starts where the vehicle stands, ends in its place, within its steering and without a complaint of the drive planner."""
    now = plan.site.states()
    for s in plan.steps:
        if s.kind == "deck":
            now[s.who] = s.to
        if s.kind != "drive" or s.out:
            continue
        v, t = plan.vehicles[s.who], s.track(10)
        assert not [q for q in t.notes if "bends slow it down" not in q], (s.text, t.notes)
        z, _pitch = s.lie(t)
        end, x = plan.site.stand(s.slot, v, s.enter == "backwards", now), len(t) - 1
        assert math.hypot(t.x[x] - end[0], t.y[x] - end[1]) < 0.02, s.text
        assert abs(math.remainder(t.heading[x] - end[3], 2 * math.pi)) < rad(0.5), s.text
        assert abs(z[-1] - end[2]) < 0.01, s.text
        start = K._ground_pose(v)
        assert math.hypot(t.x[0] - start[0], t.y[0] - start[1]) < 1e-3 or len([q for q in plan.steps if q.who == s.who]) > 1
        assert np.abs(s.way.rows[:, 3]).max() <= 1.001 / v.model.limits(0).r_min


def replay(plan):
    """The decks stand as each lane needs them, and no two steps are at one time."""
    now, last = plan.site.states(), 0.0
    for s in plan.steps:
        assert s.start >= last - 1e-6
        last = s.end
        if s.kind == "deck":
            assert now[s.who] == s.was
            now[s.who] = s.to
        elif s.slot:
            for d, st in plan.site.slot(s.slot).needs.items():
                assert now[d] == st
            for d, st in plan.site.lane(plan.site.slot(s.slot).lane).needs.items() if plan.site.slot(s.slot).lane else ():
                assert now[d] == st, s.text
    return now


# ---- the four examples ------------------------------------------------------------------------------------------------

def test_eight_cars_onto_a_truck_and_trailer(truck):
    p, took = truck
    assert not p.refused and not p.notes and len(p.standing) == 8
    drives_true(p)
    assert replay(p) == p.site.states(True)
    seq = [s.slot for s in p.steps if s.kind == "drive"]
    assert seq.index("1 above the cab") < seq.index("2 above") < seq.index("3 above") < seq.index("4 above")
    assert seq.index("5 below") < seq.index("6 below") < seq.index("7 below") < seq.index("8 below")
    assert sum(s.kind == "deck" for s in p.steps) == 4            # down, ramps out, up, ramps in: no more than needed
    high = {n for n, v in p.vehicles.items() if v.height > 1.6}
    assert {p.standing[n][0] for n in high} == {"7 below", "8 below"}
    assert took < 5.0


def test_forty_bays_at_90_and_60_and_along_a_kerb():
    t = steady.start()
    p = K.load(S.car_park(), S.forty_cars())
    took = steady.since(t)
    assert not p.refused and len(p.standing) == 40
    drives_true(p)
    replay(p)
    assert sum(s.way.changes for s in p.steps) <= 8
    assert took < 20.0


def test_a_van_into_a_garage_both_ways_and_through_a_point():
    van = P.vehicle("Van", "car", "Van", at=(-9, -5.5, 0))
    t = steady.start()
    for enter in ("forwards", "backwards"):
        p = K.load(S.garage(), [van], {"Van": K.Wish(enter=enter)})
        assert p.standing == {"Van": ("garage", enter)}
        drives_true(p)
        rows = p.steps[0].way.rows
        assert (rows[-40:, 5] == (1 if enter == "forwards" else -1)).all() and p.steps[0].way.changes <= 2
    assert steady.since(t) < 2.0
    p = K.load(S.garage(), [van], {"Van": K.Wish(enter="backwards", via=((6.0, -4.0),))})
    t = p.steps[0].track(10)
    assert np.hypot(t.x - 6.0, t.y + 4.0).min() < 0.3
    drives_true(p)


def test_two_hundred_cars_onto_a_ship():
    t = steady.start()
    p = K.load(S.ship(), S.two_hundred())
    took = steady.since(t)
    assert not p.refused and len(p.standing) == 200
    drives_true(p.__class__(p.site, p.vehicles, p.steps[::9], p.standing))
    for k in range(8):                                            # each lane from the far end
        seq = [s.slot for s in p.steps if s.slot.startswith(f"lane {k + 1} ")]
        assert seq == [f"lane {k + 1} {i + 1}" for i in range(25)]
    assert took < 60.0


# ---- in their places --------------------------------------------------------------------------------------------------

def test_nobody_touches_anybody_where_they_stand(truck):
    p = truck[0]
    solid = [(v, p.pose(n)) for n, v in p.vehicles.items()]
    for i, (v, a) in enumerate(solid):
        for w, b in solid[:i]:
            if abs(a[2] - b[2]) < 0.5:
                far = abs((a[0] + v.middle) - (b[0] + w.middle))
                assert far > 0.5 * (v.length + w.length)


# ---- held -------------------------------------------------------------------------------------------------------------

def test_what_the_user_sets_is_held_and_the_rest_goes_round_it(truck):
    p = truck[0]
    q = K.load(S.truck_yard(), S.eight_cars(), {"Red car": K.Wish(slot="5 below"), "Green car": K.Wish(turn=2)}, before=p)
    assert not q.refused and not q.notes
    assert q.standing["Red car"][0] == "5 below" and q.order[1] == "Green car"
    q = K.load(S.truck_yard(), S.eight_cars(), {"Red car": {"turn": 1}, "Blue car": {"speed": 0.5, "enter": "backwards"}})
    assert not q.refused and q.order[0] == "Red car" and q.standing["Blue car"][1] == "backwards"
    s = next(s for s in q.steps if s.who == "Blue car")
    t = s.track(10)
    assert np.hypot(np.diff(t.x), np.diff(t.y)).max() * 10 < 0.55


def test_two_swapped(truck):
    p = truck[0]
    a, b = "Red car", "Orange car"
    q = K.load(S.truck_yard(), S.eight_cars(), {a: K.Wish(slot=p.standing[b][0]), b: K.Wish(slot=p.standing[a][0])}, before=p)
    assert not q.refused and q.standing[a][0] == p.standing[b][0] and q.standing[b][0] == p.standing[a][0]


def test_what_cannot_be_held_is_said(truck):
    q = K.load(S.truck_yard(), S.eight_cars(), {"Red car": K.Wish(turn=8)}, before=truck[0])
    assert not q.refused and len(q.notes) == 1 and "Red car cannot be number 8" in q.notes[0]
    q = K.load(S.truck_yard(), S.eight_cars(), {"Silver car": K.Wish(slot="1 above the cab")}, before=truck[0])
    assert q.refused == {"Silver car": "does not fit into 1 above the cab: 0.16 m too high"} and len(q.standing) == 7
    q = K.load(S.garage(), [P.vehicle("Van", "car", "Van", at=(-9, -5.5, 0))], {"Van": K.Wish(via=((0, 1.0), (14.9, -8.9)))})
    assert "point" in q.refused["Van"]


def test_speed_and_time_between():
    yard = P.join(P.yard(60, 30), P.Site("row", P.bays("A", (0, 4), 0, 4)))
    cars = [P.vehicle(f"Car {k}", "car", "Small car", at=(-8 - 6 * k, 0, 0)) for k in range(4)]
    p = K.load(yard, cars, gap=5)
    for a, b in zip(p.steps, p.steps[1:]):
        assert b.start == pytest.approx(a.end + 5)
    q = K.load(yard, cars, {"Car 2": K.Wish(gap=20)}, gap=5)
    k = q.order.index("Car 2")
    assert q.steps[k].start == pytest.approx(q.steps[k - 1].end + 20)
    q = K.load(yard, cars, gap=K.SOON)
    assert q.seconds < 0.7 * p.seconds and not q.notes


# ---- out again --------------------------------------------------------------------------------------------------------

def test_out_again_the_other_way_round(truck):
    p = truck[0]
    out = K.unload(p)
    assert not out.refused and not out.standing and out.order == p.order[::-1]
    for s in out.steps:
        if s.kind == "drive":
            t = s.track(10)
            v = p.vehicles[s.who]
            assert math.hypot(t.x[-1] + v.middle * math.cos(t.heading[-1]) - v.at[0],
                                                t.y[-1] + v.middle * math.sin(t.heading[-1]) - v.at[1]) < 0.02


def test_only_one_out_with_the_least_moving_about(truck):
    p = truck[0]
    last = next(n for n, (i, _e) in p.standing.items() if i == "8 below")
    out = K.unload(p, [last])
    assert out.order == [last] and not out.notes and len(out.standing) == 7
    red = next(n for n, (i, _e) in p.standing.items() if i == "4 above")
    below = {n for n, (i, _e) in p.standing.items() if i in ("7 below", "8 below")}
    out = K.unload(p, [red])
    assert set(out.order) == {red} | below and len(out.order) == 5          # the two under the deck: out and in again
    assert out.standing == {n: q for n, q in p.standing.items() if n != red}
    assert "drive aside" in out.notes[0]


def test_vehicles_that_just_stand_there_drive_out():
    van = P.vehicle("Van", "car", "Van")
    out = K.unload(K.parked(S.garage(), {"Van": (van, "garage", "backwards")}), to={"Van": (10, -5, 0)})
    assert not out.refused and (out.steps[0].way.rows[:, 5] > 0).all()      # backed in: it drives straight out


# ---- floors, ramps, lifts ---------------------------------------------------------------------------------------------

def test_a_car_park_with_two_floors():
    up = [P.Floor("ground", ((-30, -10), (0, -10), (0, 10), (-30, 10))), P.Floor("first floor", ((18, -10), (45, -10), (45, 10), (18, 10)), 2.4)]
    ramp = P.Lane("ramp", [(-0.5, 0, 0), (3, 0, 0.15), (15, 0, 2.25), (18.5, 0, 2.4)], 3.2)
    site = P.Site("two floors", (P.Slot("up 1", (32, 5, 2.4), rad(90)), P.Slot("up 2", (36, 5, 2.4), rad(90)), P.Slot("down 1", (-10, 5, 0), rad(90))),
                  (ramp,), (), (), up)
    p = K.load(site, [P.vehicle(f"Car {k}", "car", "Small car", at=(-25, -6 + 4 * k, 0)) for k in range(3)])
    assert not p.refused, p.refused
    drives_true(p)
    high = [s for s in p.steps if s.slot.startswith("up")]
    assert len(high) == 2 and all(abs(s.lie(s.track(5))[0][-1] - 2.4) < 1e-6 for s in high)
    out = K.unload(p)
    assert not out.refused and not out.standing


def test_a_workshop_lift_goes_up_with_the_car():
    lift = P.Deck("lift", {"road": P.At(lift=1.8), "low": P.At()}, now="low", seconds=30)
    site = P.Site("lift", (P.Slot("on the lift", (0, 0, 0.11), 0, 5, 2.2, lane="arms", on="lift", enter="forwards"),),
                  (P.Lane("arms", [(-4, 0, 0), (-3, 0, 0.11), (3, 0, 0.11)], 2.3, on="lift", needs={"lift": "low"}),), (lift,),
                  (P.post("post left", 0, 1.5, 0.3, 2.8), P.post("post right", 0, -1.5, 0.3, 2.8)))
    p = K.load(site, [P.vehicle("Car", "car", "Car", at=(-14, 3, 0))])
    assert [s.kind for s in p.steps] == ["drive", "deck"] and p.pose("Car")[2] == pytest.approx(1.91)


def test_a_ramp_too_steep_says_which_length_would_do():
    def site(run):
        return P.Site("ramp", (P.Slot("top", (run + 5, 0, 1.0), 0, 5, 2.2, lane="up"),), (P.Lane("up", [(0, 0, 0), (run, 0, 1.0), (run + 9, 0, 1.0)], 2.5),))
    car = [P.vehicle("Car", "car", "Car", at=(-12, 2, 0))]
    said = K.load(site(2.2), car).refused["Car"]
    m = re.search(r"touch\w* .*: a flatter ramp of ([\d.]+) m would do$", said)
    assert m, said
    need = float(m[1])
    assert K.load(site(math.sqrt(need ** 2 - 1) + 0.02), car).standing and not K.load(site(0.8 * need), car).standing


def test_no_room_is_said_and_what_would_help():
    wall = [*P.wall("wall left", [(-15, 0), (-1.05, 0)]), *P.wall("wall right", [(1.05, 0), (15, 0)])]
    site = P.Site("narrow", (P.Slot("inside", (0, 4, 0), rad(90), 6, 2.5),), (), (), wall)
    said = K.load(site, [P.vehicle("Van", "car", "Van", at=(-9, -5, 0))]).refused["Van"]
    assert "more room" in said


# ---- the same again ---------------------------------------------------------------------------------------------------

def test_the_same_question_gets_the_same_answer_in_another_program(truck):
    code = ("import sys; sys.path[:0]=[r'%s', r'%s']\nimport park_sites as S\nfrom fresing_render.core import park_plan as K\n"
            "p=K.load(S.truck_yard(), S.eight_cars())\nprint([(s.text, round(s.start,4), s.enter) for s in p.steps])" % (ROOT, ROOT / "tests"))
    said = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={"PYTHONHASHSEED": "7", "PATH": ""}, timeout=120)
    assert said.stdout.strip() == str([(s.text, round(s.start, 4), s.enter) for s in truck[0].steps]), said.stderr


def test_in_steps_with_a_share_for_a_progress_bar():
    j, seen = K.Planner(S.garage(), [P.vehicle("Van", "car", "Van", at=(-9, -5.5, 0))]), []
    while not j.step():
        seen.append(j.share)
    assert j.plan.standing and seen == sorted(seen) and j.share == 1.0 and len(seen) >= 1


def test_the_example_of_the_note_runs():
    text = (ROOT / "tasks" / "0895" / "SLOTS-API.md").read_text(encoding="utf-8")
    g = {}
    exec("\n".join(re.findall(r"```python\n(.*?)```", text, re.S)), g)
    assert g["site"].check() == [] and not g["plan"].refused and g["again"].standing["Red car"][0] == "L1" and not g["out"].standing


def test_a_floor_that_is_hoisted_with_its_deck():
    hoist = P.Deck("hoist", {"road": P.At(lift=2.0), "low": P.At()}, now="low")
    site = P.Site("hoist", (P.Slot("a", (6, 3, 0), rad(90), on="hoist", needs={"hoist": "low"}),), (), (hoist,), (),
                  (P.Floor("quay", ((-20, -8), (0, -8), (0, 8), (-20, 8))), P.Floor("deck", ((0, -8), (12, -8), (12, 8), (0, 8)), 0.0, "hoist")))
    p = K.load(site, [P.vehicle("Car", "car", "Small car", at=(-12, 0, 0))])
    assert not p.refused and [s.kind for s in p.steps] == ["drive", "deck"] and p.pose("Car")[2] == pytest.approx(2.0)


def test_a_deck_that_lies_a_little_higher_than_its_ramp():
    """The wheels climb the step: they do not go through the plate, and it ends at the height of its place."""
    truck = P.Site("truck", (P.Slot("a", (7, 0, 0.55), 0, 5, 2.2, lane="deck"),),
                   (P.Lane("ramp", ((0, 0, 0), (4, 0, 0.5)), 2.4), P.Lane("deck", ((4, 0, 0.55), (10, 0, 0.55)), 2.4)),
                   blocks=(P.Block("plate", ((4, -1.2), (10, -1.2), (10, 1.2), (4, 1.2)), 0.45, 0.55),))
    p = K.load(truck, [P.vehicle("Car", "car", "Car", at=(-9, 0, 0))])
    s = p.steps[0]
    z = s.lie(s.track(25))[0]
    assert not p.refused and z[-1] == pytest.approx(0.55, abs=0.003)


def test_a_way_in_that_is_held_decides_which_place():
    site = P.Site("s", (P.Slot("nose in", (10, 0, 0), enter="forwards"), P.Slot("tail in", (10, 5, 0), enter="backwards")))
    cars = [P.vehicle(n, "car", "Small car", at=(-6, y, 0)) for n, y in (("A", 0), ("B", 5))]
    p = K.load(site, cars, {"A": K.Wish(enter="backwards")})
    assert p.standing["A"] == ("tail in", "backwards") and p.standing["B"][0] == "nose in"
    p = K.load(site, cars, {n: K.Wish(enter="backwards") for n in "AB"})
    assert list(p.refused.values()) == ["every place it fits into is taken"]


def test_the_same_again_with_the_plan_before():
    """Nothing changed: the very same plan, at once – also where somebody found no way at first."""
    import park_yards as Y
    site, cars, w, gap, _f = Y.yard(1296)
    p = K.load(site, cars, w, gap)
    t = steady.start()
    q = K.load(site, cars, w, gap, before=p)
    took = steady.since(t)
    assert Y.digest(q) == Y.digest(p) and q.refused == p.refused and took < 1.0
