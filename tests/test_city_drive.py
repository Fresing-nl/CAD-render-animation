"""The drive of metro cars and trams (task 0905h): motor, coupling, gear case and wheel in one line, brakes that reach their discs, nothing that stands in something else – also with the bogie turned –,
pantographs whose arms keep their length, the joint under a tram's passage."""
from __future__ import annotations

SECS = 157      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from city_pieces import drawn, model, new                                       # noqa: E402
from fresing_render.core.vehicles import train_frame as F                       # noqa: E402
from machine_hits import solid                                                  # noqa: E402

CARS = {"metro": "rail_metro_mid", "metro_low": "rail_metro_tube", "tram": "rail_tram_short", "old_tram": "rail_tram_old"}
BOTH = [(g, m) for g in CARS for m in ("yes", "no")]


def under(gear, motor="yes", level="close"):
    """One bogie with its wheelsets, the pivot at x = 0 -> {what: [(name, part)]}, the bogie's piece, the car's layout."""
    lay = F.FRAME.layout(new(CARS[gear], gear_motor=motor))
    ps = lay.pieces()
    b = next(p for p in ps if p.module.id == gear)
    out = {"bogie": [], "wheel": []}
    for p in ps:
        if p is b or p.module.id == "wheelset" and abs(p.at[0] - b.at[0]) < 1.3:
            R, t = np.diag([*p.turn, 1.0]), np.array(p.at) - [b.at[0], 0, 0]
            out["bogie" if p is b else "wheel"] += [q.moved(R, t) for q in model(p, level).parts]
    return out, b, lay


def box(q):
    return q.V.min(0), q.V.max(0)


def named(parts, *names):
    return [q for q in parts if q.name in names]


def shared(a, b, deep, joined=()):
    """The names of what stands more than ``deep`` in one another."""
    out, S = set(), {}
    B = [(q, *box(q)) for q in b]
    for p in a:
        lo, hi = box(p)
        for i, (q, l_, h_) in enumerate(B):
            if ((np.minimum(hi, h_) - np.maximum(lo, l_)) < deep).any() or (p.name, q.name) in joined:
                continue
            for k, w in ((("a", id(p)), p), (i, q)):
                if k not in S:
                    S[k] = solid(w)
            x = S["a", id(p)] ^ S[i]
            if x.volume() > 1e-7:
                c = np.array(x.bounding_box())
                if (c[3:] - c[:3]).min() > deep:
                    out.add((p.name, q.name))
    return out


AT_THE_AXLE = {"AXLE BOX", "AXLE COVER", "GEAR CASE", "GEAR CASE FLANGE", "GEAR CASE SEAM", "BRIDGE CHEEK", "BOGIE SIDE", "BOGIE FLANGE", "BEARING COVER"}     # where a shaft goes into its bearing


@pytest.mark.parametrize("level", ("full", "close"))
@pytest.mark.parametrize("gear,motor", BOTH)
def test_nothing_that_stands_still_reaches_into_what_turns(gear, motor, level):
    q, _b, _lay = under(gear, motor, level)
    hits = shared([p for p in q["bogie"] if not p.name.startswith(("WELD", "BOLT"))], q["wheel"], .004)
    assert {h for h in hits if not (h[0] in AT_THE_AXLE and h[1] in ("AXLE", "TORQUE HUB"))} <= {("AXLE BOX", "OIL THROWER")}


@pytest.mark.parametrize("gear", CARS)
def test_motor_coupling_case_and_wheel_stand_in_one_line(gear):
    """A shaft crosses the coupling from the motor into the case, and the case holds the axle."""
    for level in ("full", "close"):
        q, b, _lay = under(gear, level=level)
        k = 1 if gear != "tram" else 0                                              # a tram's motor lies along the car, the others' across
        cases, X = named(q["bogie"], "GEAR CASE"), b.v.axles_x[0]
        assert len(cases) == (2 if gear != "tram" else 4), level
        for x in (X, -X):
            near = [c for c in cases if box(c)[0][0] - .01 < x < box(c)[1][0] + .01 and box(c)[0][2] < b.v.wheel_r < box(c)[1][2]]
            assert len(near) == (1 if gear != "tram" else 2), (level, x)
        line = [(c.name, *box(c)) for c in q["bogie"] if c.name in ("MOTOR", "MOTOR END", "MOTOR SHAFT", "COUPLING", "GEAR NECK", "GEAR CASE")]
        for s in named(q["bogie"], "MOTOR SHAFT"):
            at = sum(box(s)) / 2
            on = [(lo[k], hi[k], n) for n, lo, hi in line if all(lo[i] < at[i] < hi[i] for i in range(3) if i != k)]     # what the shaft's line runs through
            on = sorted(o for o in on if gear != "tram" or (o[0] + o[1]) * at[0] > 0 or o[2] == "MOTOR")
            end = max(o[1] for o in on if o[2] == "MOTOR")
            low = min(o[0] for o in on if o[2] == "MOTOR")
            case = min((o for o in on if o[2] == "GEAR CASE"), key=lambda o: abs(o[0] + o[1] - 2 * at[k]))
            a, b_ = (end, case[0]) if case[0] > end else (case[1], low)                                 # from the motor to its case nothing is missing
            for lo, hi, _n in on:
                if lo < a + .012:
                    a = max(a, hi)
            assert a > b_ - .012, (level, a, b_, on)


@pytest.mark.parametrize("gear,motor", BOTH)
def test_every_disc_is_on_its_axle_and_a_caliper_reaches_round_it(gear, motor):
    for level in ("full", "close"):
        q, _b, _lay = under(gear, motor, level)
        assert not named(q["bogie"], "AXLE DISC", "DISC HUB")                          # they turn with the wheels
        discs = [box(d) for d in named(q["wheel"], "AXLE DISC")]
        assert bool(discs) == (motor == "no" or gear.startswith("metro"))
        n = named(q["bogie"], "BRAKE CALIPER", "BRAKE PAD")
        for lo, hi in discs:
            assert any((np.minimum(hi, box(c)[1]) - np.maximum(lo, box(c)[0]) > [.01, -.03, .01]).all() for c in n), (level, lo, hi)


@pytest.mark.parametrize("gear", ("metro_low", "tram", "old_tram"))
def test_the_cross_beams_leave_the_magnet_brakes_room(gear):
    for level in ("full", "close", "near"):
        q, _b, _lay = under(gear, level=level)
        magnets = [p for p in q["bogie"] if p.name.startswith("MAGNET") and p.name in ("MAGNET BRAKE", "MAGNET SHOE", "MAGNET COIL", "MAGNET CASE")]
        assert magnets
        assert not shared(magnets, named(q["bogie"], "BOGIE MIDDLE", "AXLE BRIDGE", "BRIDGE CHEEK"), .003), level


def test_springs_dampers_guards_and_rods_end_where_something_holds_them():
    for gear in CARS:
        q, b, _lay = under(gear)
        assert max(box(p)[1][2] for p in q["bogie"] if p.name in ("LAYER SPRING", "AIR SPRING")) == pytest.approx(b.v.gear_high, abs=.035), gear
        assert len(named(q["bogie"], "SAND PIPE")) == 4, gear
    q, b, _lay = under("metro")
    lift = [p for p in q["bogie"] if p.name == "LIFT DAMPER"]
    assert len({round(float(box(p)[0][0] + box(p)[1][0]), 2) for p in lift}) == 1                       # one a side, not two that share a place
    q, b, _lay = under("tram")
    assert max(box(p)[1][2] for p in named(q["bogie"], "WHEEL GUARD")) < b.v.gear_high + .05
    rod, (beam, *_), foot = named(q["bogie"], "PULL ROD")[0], sorted(named(q["bogie"], "BOGIE MIDDLE"), key=lambda p: -box(p)[1][0]), named(q["bogie"], "CAR BRACKET")[0]
    assert box(rod)[1][0] > box(beam)[0][0] and box(rod)[0][0] < box(foot)[1][0]


@pytest.mark.parametrize("gear", ("metro", "old_tram"))
def test_a_bogie_turned_as_far_as_it_goes_stays_clear_of_the_car(gear):
    q, b, lay = under(gear, level="full")
    body = []
    for p in lay.pieces():
        if p.kind == "body":
            body += [m for m in (w.moved(np.diag([*p.turn, 1.0]), np.array(p.at) - [b.at[0], 0, 0]) for w in model(p, "close").parts)
                     if box(m)[0][2] < b.v.gear_high + .1 and box(m)[1][0] > -1.7 and box(m)[0][0] < 1.7 and box(m)[1][2] - box(m)[0][2] < 1.0]
    assert body
    a = math.asin(abs(b.at[0]) / lay.gear.bend)
    moving = [p for p in q["bogie"] + q["wheel"] if not p.name.startswith(("WELD", "BOLT"))]
    for t in (0, a, -a):
        R = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]])
        hits = shared([p.moved(R, np.zeros(3)) for p in moving], body, .004)
        assert hits <= {("SPRING PLATE", "BOLSTER")}, math.degrees(t)                                    # (bolted on: it turns in the rubber)


def test_every_bogie_wheelset_and_pantograph_keeps_inside_its_limits():
    for gear, motor in BOTH:
        lay = F.FRAME.layout(new(CARS[gear], gear_motor=motor))
        for p in lay.pieces():
            if p.module.id in (gear, "wheelset"):
                assert p.module.full
                for level, i in (("full", None), ("close", 0), ("near", 1), ("light", 2)):
                    m = F.BUDGET.full if level == "full" else F.BUDGET
                    role = {"bogie": "bogie", "set": "set"}[p.kind]
                    assert sum(len(q.T) for q in model(p, level).parts) <= (m[role] if i is None else m[role][i]), (gear, motor, p.kind, level)


# --------------------------------------------------------------------------------------------- the roof
def pan(design, **said):
    sp = new(design, roof=[["pantograph", said]])
    return next(p for p in F.FRAME.layout(sp).pieces() if p.module.id == "pantograph")


@pytest.mark.parametrize("design,size", (("rail_tram_short", "small"), ("rail_metro_mid", "large")))
def test_the_arms_of_a_pantograph_and_its_rod_are_as_long_at_every_height(design, size):
    from fresing_render.core.vehicles.trains import roof_loco as R
    long, x = [], []
    for said in ({"up": "no"}, *({"up": "yes", "reach_up": h} for h in (1.0, 1.4, 1.95, 2.4, 2.9))):
        p = pan(design, size=size, **said)
        foot, knee, head, a, b = R.joints(p.v)
        long.append([np.linalg.norm(q) for q in (knee - foot, head - knee, b - a, b - knee)])
        x.append(head[0])
        top = max(q.V[:, 2].max() for q in model(p, "full").parts if q.name.startswith("CONTACT"))
        assert top == pytest.approx(p.module.high(p.v), abs=.06)
    assert np.ptp(long, axis=0).max() < 1e-6
    assert np.ptp(x) < .25                                                             # the head goes nearly straight up


def test_the_four_arms_and_their_cross_rods_do_not_change_their_length_either():
    out = []
    for h in (1.2, 1.6, 1.95):
        m = model(pan("rail_tram_old", arms="four", up="yes", reach_up=h), "near")
        rods = [q for q in m.parts if q.name == "CROSS ROD"]
        assert len(rods) == 4 and not shared(rods[:1], rods[1:2], .002) and not shared(rods[2:3], rods[3:4], .002)
        out.append([np.linalg.norm(np.ptp(q.V, axis=0)) for q in rods])
    assert np.ptp(out, axis=0).max() < .02


@pytest.mark.parametrize("arms", ("one", "four"))
def test_a_pantograph_at_full_has_what_a_near_picture_shows(arms):
    p = pan("rail_tram_short" if arms == "one" else "rail_tram_old", up="yes", **({"arms": "four"} if arms == "four" else {}))
    m = model(p, "full")
    names = [q.name for q in m.parts]
    assert names.count("CONTACT CARBON") == 2 and names.count("PANTO HORN") == 4 and "CABLE GLAND" in names
    assert sum(n.startswith("BRAID") or "STRAP" in n or "SHUNT" in n for n in names) >= 6, sorted(set(names))
    cable = [q for q in m.parts if q.name == "CABLE"]
    assert min(q.V[:, 2].min() for q in cable) < .10 and max(q.V[:, 2].max() for q in cable) > .24          # from the roof to the frame
    assert sum(len(q.T) for q in m.parts) <= F.BUDGET.full["thing"]


# --------------------------------------------------------------------------------------------- under the passage
def test_a_body_without_wheels_hangs_on_the_pin_of_its_neighbour():
    half = {}
    for design in ("rail_tram_mid", "rail_tram_short", "rail_tram_end"):
        lay = F.FRAME.layout(new(design))
        js = [p for p in lay.pieces() if p.module.id == "tram_joint"]
        assert len(js) == (2 if design != "rail_tram_end" else 1)
        assert all(abs(p.at[0]) == pytest.approx(lay.length / 2) for p in js)                           # where the two cars meet
        half[design] = model(js[0], "full").parts
    hangs, carries = half["rail_tram_mid"], half["rail_tram_short"]
    assert any(q.name == "JOINT PIN" for q in carries) and not any(q.name == "JOINT PIN" for q in hangs)
    face = [q.moved(np.diag([-1.0, -1, 1]), np.zeros(3)) for q in hangs]
    a, b = max(box(q)[1][2] for q in named(carries, "JOINT SEAT")), min(box(q)[0][2] for q in named(face, "JOINT RING"))
    assert 0 <= b - a < .003                                                                                    # it lies on the seat
    assert not shared([q for q in face if not q.name.startswith(("WELD", "BOLT"))], [q for q in carries if not q.name.startswith(("WELD", "BOLT"))], .003)
    assert not any(p.module.id == "tram_joint" for p in F.FRAME.layout(new("rail_metro_mid")).pieces())
