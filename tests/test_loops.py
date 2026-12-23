"""Task 0857d: ``core/loops.py`` against the exact formulas of ``loops_models.py``; it never jumps; it says what is in the way."""

import math
import subprocess
import sys

import numpy as np
import pytest

import steady
from fresing_render.core import loops as L
from fresing_render.core.loops import Ball, Joint, Loops, MustWalk, OnLine, Rod, SetupError, Unreachable
from loops_models import (SIX, X, Y, Z, delta, delta_exact, fourbar, fourbar_exact, hexapod, hexapod_exact, hexapod_points,
                          piston, slidercrank, swash_exact, swash_shape, swashplate, turn, wrap)

UM = 1e-6            # 0.001 mm, what the brief asks for


def worst(lp):
    return max(lp.errors().values())


# -- against the exact formulas --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("part", [True, False])
def test_four_bar_over_three_turns(part):
    lp = fourbar(part=part)
    b0, c0 = fourbar_exact(.30, .08, .25, .20, 0.6)
    for k in range(1, 541):
        a = math.radians(2 * k)
        v = lp.solve({"Crank": a})
        b, c = fourbar_exact(.30, .08, .25, .20, 0.6 + a)
        assert abs(wrap(v["Rocker"] - (b - b0))) < 1e-9
        if part:                                               # (the coupler rides on the crank)
            assert abs(wrap(v["Coupler"] + a - (c - c0))) < 1e-9
        assert worst(lp) < 1e-9


def test_slider_crank_both_ways():
    lp = slidercrank()
    p0 = piston(.05, .16, .01, .4)
    for a in np.radians(np.arange(0, 1080, 7)):
        assert abs(lp.solve({"Crank": a})["Piston"] - (piston(.05, .16, .01, .4 + a) - p0)) < 1e-11
    back = slidercrank(drive="Piston", part=False)
    for a in np.linspace(.4, 2.9, 40):
        v = back.solve({"Piston": piston(.05, .16, .01, a) - p0})
        assert abs(v["Crank"] - (a - .4)) < 1e-9


def test_swashplate_against_the_formula():
    g, lp, rng = swash_shape(), swashplate(), np.random.default_rng(857)
    for _ in range(60):
        want = {"Height": rng.uniform(-.04, .04), "Tilt X": rng.uniform(-.17, .17), "Tilt Y": rng.uniform(-.17, .17),
                "Rotor": rng.uniform(-9, 9)}
        got = lp.solve(want)
        for n, x in swash_exact(g, *want.values()).items():
            assert abs(wrap(got[n] - float(x[0]))) < 1e-9, n
        assert worst(lp) < 1e-9


def test_swashplate_with_six_blades():
    g = swash_shape(6)
    got = swashplate(g).solve({"Height": .02, "Tilt Y": .1, "Rotor": 2.0})
    for n, x in swash_exact(g, .02, 0, .1, 2.0).items():
        assert abs(wrap(got[n] - float(x[0]))) < 1e-9, n


def test_platform_on_six_cylinders_both_ways():
    shape, rng = hexapod_points(), np.random.default_rng(6)
    there, back = hexapod("free"), hexapod("given")
    x = np.zeros(6)
    for _ in range(80):
        x = np.clip(x + rng.normal(0, 1, 6) * [.05, .05, .05, .08, .08, .08], -.3, .3)
        v = there.solve(dict(zip(SIX, x)))
        want = hexapod_exact(shape, x)
        assert np.abs([v[f"Cylinder {k + 1}"] - want[k] for k in range(6)]).max() < 1e-10
        v = back.solve({f"Cylinder {k + 1}": want[k] for k in range(6)})
        assert np.abs([v[n] - y for n, y in zip(SIX, x)]).max() < 1e-8
        assert worst(there) < 1e-9 and worst(back) < 1e-9


@pytest.mark.parametrize("level", [False, True])
def test_delta_robot(level):
    lp, rng = delta(level=level), np.random.default_rng(3)
    p0 = delta_exact([.3] * 3)
    for _ in range(60):
        a = rng.uniform(-.5, .6, 3)
        v = lp.solve({f"Arm {k + 1}": a[k] for k in range(3)})
        assert np.abs(np.array([v[n] for n in SIX[:3]]) - (delta_exact(.3 + a) - p0)).max() < 1e-9
        if not level:                                          # the rod pairs keep the plate level by themselves
            assert max(abs(v[n]) for n in SIX[3:]) < 1e-9


def test_universal_joint():
    beta = math.radians(30)
    ax = (math.cos(beta), 0, math.sin(beta))
    fork = np.cross(ax, Y)
    lp = Loops([Joint("In", "turn", "", (0, 0, 0), X), Joint("Cross", "turn", "In", (0, 0, 0), Y, free=True),
                Joint("Out", "turn", "", (0, 0, 0), ax, free=True)], [OnLine("Fork", "Out", fork, "Cross", fork)])
    for d in range(5, 725, 5):
        a = math.radians(d)
        got = lp.solve({"In": a})["Out"]
        assert abs(wrap(got - math.atan2(math.sin(a), math.cos(a) / math.cos(beta)))) < 1e-9 or \
            abs(wrap(got - math.atan2(math.sin(a), math.cos(a) * math.cos(beta)))) < 1e-9, d


def test_places_are_in_the_drawing_s_coordinates():
    lp = fourbar(shift=(3, -2, 5))
    lp.solve({"Crank": 1.0})
    R, t = lp.places()["Crank"]
    assert np.allclose(R @ [3, -2, 5] + t, [3, -2, 5], atol=1e-12) and np.allclose(R, turn(Z, 1.0), atol=1e-12)
    R, t = lp.places()["Rocker"]
    b = fourbar_exact(.30, .08, .25, .20, 1.6)[0]
    b0 = fourbar_exact(.30, .08, .25, .20, 0.6)[0]
    pin = np.array([3.3 + .2 * math.cos(b0), -2 + .2 * math.sin(b0), 5])
    assert np.allclose(R @ pin + t, [3.3 + .2 * math.cos(b), -2 + .2 * math.sin(b), 5], atol=1e-10)


@pytest.mark.parametrize("scale,shift", [(1e-3, 0), (1, 1e4), (1e3, 0), (1e-2, 1e3)])
def test_tiny_huge_and_far_from_the_origin(scale, shift):
    """A 0.3 mm to 300 m mechanism, up to 10 km from the origin: the same angles."""
    lp = fourbar(.30 * scale, .08 * scale, .25 * scale, .20 * scale, shift=(shift, -shift, shift))
    ref = fourbar()
    for a in (1.0, 3.0, 9.0):
        v, w = lp.solve({"Crank": a}), ref.solve({"Crank": a})
        assert max(abs(v[n] - w[n]) for n in v) < (1e-9 if shift < 1e3 * scale else 1e-6)     # (the drawing's own rounding)
        assert worst(lp) < 1e-9


# -- never another way of assembling -----------------------------------------------------------------------------------------

def random_ring(rng):
    """A crank and a rocker about any two axes, a rod between them."""
    d = rng.normal(size=(2, 3))
    o = rng.uniform(-.3, .3, (2, 3))
    p = o + rng.uniform(-.3, .3, (2, 3))
    return Loops([Joint("Crank", "turn", "", o[0], d[0]), Joint("Rocker", "turn", "", o[1], d[1], free=True)],
                 [Rod("Rod", "Crank", p[0], "Rocker", p[1])])


def test_random_rings_never_jump():
    """Every place is walked back to the drawing, and big steps end where 1-degree steps end."""
    rng, stopped, ran = np.random.default_rng(1), 0, 0
    for _ in range(150):
        try:
            lp = random_ring(rng)
        except SetupError as e:
            assert e.why == "dead"
            continue
        ran += 1
        fine, stop = random_ring_copy(lp), None
        for k in range(1, 121):
            try:
                fine.solve({"Crank": math.radians(k)})
            except Unreachable:
                stop = k
                break
        if stop is None:
            assert abs(lp.solve({"Crank": math.radians(120)})["Rocker"] - fine.values()["Rocker"]) < 1e-8
        else:
            stopped += 1
            with pytest.raises(Unreachable):
                lp.solve({"Crank": math.radians(120)})
            assert abs(lp.values()["Crank"] - fine.values()["Crank"]) < math.radians(.1)
        assert worst(lp) < 1e-9
        lp.solve({"Crank": 0.0})
        assert abs(lp.values()["Rocker"]) < 1e-8
    assert ran > 120 and 20 < stopped < ran - 20


def random_ring_copy(lp):
    return Loops(lp.joints.values(), lp._rods.values())


def test_a_cycle_ends_where_it_began():
    lp = swashplate()
    lp.solve({"Height": .02, "Tilt X": .1})
    start = lp.values()
    for k in range(1, 241):
        a = 2 * math.pi * k / 240
        lp.solve({"Rotor": a, "Height": .02 + .02 * math.sin(a), "Tilt X": .1 * math.cos(a), "Tilt Y": .1 * math.sin(2 * a)})
        assert worst(lp) < 1e-9
    assert max(abs(wrap(x - start[n])) for n, x in lp.values().items()) < 1e-9


def test_big_steps_give_the_same_as_small_ones():
    want = {"Height": .035, "Tilt X": .14, "Tilt Y": -.12, "Rotor": 14.0}
    a, b = swashplate(), swashplate()
    a.solve(want)
    for k in range(1, 801):
        b.solve({n: x * k / 800 for n, x in want.items()})
    assert max(abs(x - b.values()[n]) for n, x in a.values().items()) < 1e-9


def test_through_a_dead_point_is_refused_though_the_far_side_closes():
    """A four-bar with all four pins in one line on the way: behind it there are two ways to go on."""
    lp = fourbar(.30, .10, .30, .10, at=1.0)                   # a parallelogram: at 180 degrees it lies in one line
    with pytest.raises(Unreachable) as e:
        lp.solve({"Crank": 3.0})
    assert e.value.why == "dead" and e.value.missing == 0.0 and e.value.name == "Pin"
    assert "dead point" in str(e.value) and "either way" in str(e.value)
    assert math.radians(179.5) > lp.values()["Crank"] + 1.0 > math.radians(170)
    assert L.DEAD <= lp.margin() < 1.5 * L.DEAD


# -- films --------------------------------------------------------------------------------------------------------------------

def film_of(lp, n=501):
    k = np.arange(n)
    return lp.film({"Rotor": k * .134, "Tilt X": .12 * np.sin(k / 20), "Height": .03 * np.sin(k / 33)})


def test_frame_500_is_the_same_however_it_was_asked():
    lp = swashplate()
    a, b = film_of(lp), film_of(lp)
    for k in range(501):
        last = a.at(k)
    lp.solve({"Rotor": 2.0, "Tilt Y": .1})                     # where the sliders stand does not matter
    assert b.at(500) == last                                   # bit for bit
    assert b.at(17) == a.at(17) and not a.stops and lp.values()["Rotor"] == 2.0
    want = swash_exact(swash_shape(), .03 * math.sin(500 / 33), .12 * math.sin(25), 0, 67.0)
    assert max(abs(wrap(last[n] - float(x[0]))) for n, x in want.items()) < 1e-9


def test_jump_is_the_same_or_says_it_must_be_walked():
    lp = swashplate()
    with pytest.raises(MustWalk, match="500 frames before frame 500") as e:
        film_of(lp).jump(500)
    assert e.value.frames == 500
    k = np.arange(501)
    f = lp.film({"Rotor": 3 * np.sin(k / 9) + k * .1, "Tilt X": .1})                # one motor, back and forth
    got, ref = f.jump(500), f.at(500)
    assert max(abs(got[n] - ref[n]) for n in ref) < 1e-9
    f = lp.film({"Height": .0001 * k, "Tilt X": .0002 * k})                         # two in step: one line
    got, ref = f.jump(300), f.at(300)
    assert max(abs(got[n] - ref[n]) for n in ref) < 1e-9


def test_a_film_out_of_reach_waits_and_goes_on():
    lp = fourbar(.30, .20, .25, .15)
    f = lp.film({"Crank": np.concatenate([np.linspace(0, 2.5, 50), np.linspace(2.5, .5, 50)])})
    end = f.at(99)
    assert 20 < f.stops[0].frame < 50 < f.stops[-1].frame < 99
    assert f.stops[0].error.why == "open" and f.at(49)["Crank"] < 2.0
    assert abs(end["Rocker"] - fourbar(.30, .20, .25, .15).solve({"Crank": .5})["Rocker"]) < 1e-9
    with pytest.raises(MustWalk):
        lp.film({"Crank": np.linspace(0, 2.5, 50)}).jump(49)


# -- in words -----------------------------------------------------------------------------------------------------------------

def test_a_rod_too_long_by_how_much():
    """Up 250 mm: the farthest the horn's end gets from the ring is 0.40 m, the link is 0.45 m long."""
    lp = swashplate()
    lp.solve({"Rotor": .7})
    with pytest.raises(Unreachable) as e:
        lp.solve({"Height": .25})
    x = e.value
    assert x.why == "long" and x.name.startswith("Pitch link") and abs(x.missing - .05) < UM
    assert "is 50.0 mm too long to get there: it stops at 7" in str(x)
    assert x.values == lp.values() and worst(lp) < 1e-9        # it stands at the last good place
    lp.solve({"Height": 0.0})
    for n, v in lp.values().items():                           # and comes back to the drawing's way of assembling
        assert abs(v - (.7 if n in ("Rotor", "Ring turn") else 0.0)) < 1e-8, n


def test_a_rod_too_short_by_how_much():
    lp = Loops([Joint("Slide", "slide", "", (0, 0, 0), X), Joint("Arm", "turn", "", (.5, 0, 0), Z, free=True)],
               [Rod("Link", "Slide", (0, 0, 0), "Arm", (.5, .2, 0))])
    with pytest.raises(Unreachable) as e:                      # 0.9 m between, 0.2 m arm: 0.7 m needed
        lp.solve({"Slide": -.4})
    assert e.value.why == "short" and e.value.name == "Link"
    assert abs(e.value.missing - (.7 - math.hypot(.5, .2))) < UM and "too short" in str(e.value)


def test_a_cylinder_out_of_stroke():
    lp = hexapod("free", lo=-.2, hi=.2)
    need = hexapod_exact(hexapod_points(), [0, 0, .4, 0, 0, 0])
    with pytest.raises(Unreachable) as e:
        lp.solve({"Height": .4})
    assert e.value.why == "limit" and abs(e.value.missing - (need.max() - .2)) < 1e-9
    assert f"would have to be {1000 * (need.max() - .2):.1f} mm longer than it can" in str(e.value)
    assert max(v for n, v in lp.values().items() if n in lp.free) <= .2 + 1e-9


def test_a_joint_past_its_limit():
    lp = fourbar()
    lim = Loops([j if j.name != "Rocker" else Joint("Rocker", "turn", "", j.o, Z, free=True, lo=-.2, hi=.2)
                 for j in lp.joints.values()], [OnLine(t.name, t.a, np.add(t.pa, lp._mid), t.b, Z) for t in lp._ties])
    need = lp.solve({"Crank": 2.0})["Rocker"]
    with pytest.raises(Unreachable, match="'Rocker' would have to turn .*° past its limit") as e:
        lim.solve({"Crank": 2.0})
    assert abs(e.value.missing - (abs(need) - .2)) < 1e-9


def test_set_up_mistakes_in_words():
    A, B = Joint("A", "turn", "", (0, 0, 0), Z), Joint("B", "turn", "", (1, 0, 0), Z, free=True)
    R = Rod("R", "A", (0, 1, 0), "B", (1.2, 1, 0))
    for joints, ties, why, words in (
            ([A, B, Joint("C", "turn", "B", (1, 1, 0), Z, free=True)], [R], "loose", "Nothing says where '[BC]' must be"),
            ([A, B], [R, Rod("R2", "A", (0, .5, 0), "B", (1, .5, 0))], "too much", "Too much holds it: 'R' and 'R2'"),
            ([A, B], [Ball("Pin", "A", (0, 1, 0), "B")], "too much", "in a flat ring a ball is a pin"),
            ([A, B], [Rod("R", "A", (0, 1, 0), "B", (1, 0, .5))], "loose", "Nothing says where 'B' must be: moving it"),
            ([A, B], [Rod("R", "A", (.5, 0, 0), "B", (1.4, 0, 0))], "dead", "at a dead point as drawn"),
            ([A, B], [Rod("R", "A", (0, 1, 0), "B", (1.2, 1, 0), length=9.0)], "open", "does not close: 'R' is .* mm off"),
            ([A, B], [Rod("R", "A", (0, 1, 0), "B", (0, 1, 0))], "names", "no length: make it a ball"),
            ([A, B], [Rod("R", "A", (0, 1, 0), "Z", (0, 1, 0))], "names", "'Z', which is not there"),
            ([A, B], [Rod("R", "B", (0, 1, 0), "B", (0, 2, 0))], "names", "both ends on the same part"),
            ([A, A], [], "names", "Two joints are called 'A'"),
            ([Joint("A", "turn", "B", (0, 0, 0), Z), Joint("B", "turn", "A", (0, 0, 0), Z)], [], "names", "a circle"),
            ([Joint("A", "turn", "Q", (0, 0, 0), Z)], [], "names", "'Q', which is not there"),
            ([Joint("A", "turn", "", (0, 0, 0), (0, 0, 0))], [], "names", "has no direction"),
            ([Joint("A", "turn", "", (0, math.nan, 0), Z)], [], "names", "is not a point")):
        with pytest.raises(SetupError, match=words) as e:
            Loops(joints, ties)
        assert e.value.why == why, words


def test_asking_for_nonsense():
    lp = fourbar()
    for want, words in (({"Rocker": 1.0}, "worked out"), ({"Nobody": 1.0}, "no joint called"), ({"Crank": math.nan}, "not a number"),
                        ({"Crank": None}, "not a number"), ({"Crank": math.inf}, "endless"), ({"Crank": 1e6}, "too far in one go")):
        with pytest.raises(SetupError, match=words):
            lp.solve(want)
        with pytest.raises(SetupError, match=words):
            lp.film({n: [0.0, x] for n, x in want.items()})
    with pytest.raises(SetupError, match="no length left"):
        hexapod("given").solve({"Cylinder 1": -5.0})
    with pytest.raises(SetupError, match="different numbers of frames"):
        swashplate().film({"Rotor": [0, 1], "Height": [0, 0, 0]})


# -- a drawing that does not quite close, saved places ---------------------------------------------------------------------

def test_a_drawing_a_little_open_is_closed_and_says_so():
    g = swash_shape()
    g["link_b"] = [np.array(p) for p in g["link_b"]]
    lp0 = swashplate(g)
    ties = [Ball("Scissor ball", "Scissor lower", g["sc_ring"], "Ring turn", g["sc_ring"] + [2e-5, 0, -3e-5])
            if t.name == "Scissor ball" else t for t in ties_of(lp0)]
    ties = [Rod(t.name, t.a, t.pa, t.b, t.pb, length=.4501) if t.name == "Pitch link 2" else t for t in ties]
    lp = Loops(lp0.joints.values(), ties)
    assert abs(lp.open_as_drawn["Scissor ball"] - math.hypot(2e-5, 3e-5)) < 1e-12
    assert abs(lp.open_as_drawn["Pitch link 2"] - 1e-4) < 1e-12 and lp.open_as_drawn["Pitch link 1"] == 0
    assert worst(lp) < 1e-10 and 1e-5 < abs(lp.values()["Blade 2"]) < 1e-2
    lp.solve({"Rotor": 3.0, "Tilt X": .1})
    P = lp.places()
    a, b = (P[n][0] @ p + P[n][1] for n, p in (("Ring turn", g["link_a"][1]), ("Blade 2", g["link_b"][1])))
    assert abs(np.linalg.norm(a - b) - .4501) < 1e-10


def ties_of(lp):
    """The ties as they were given (the solver keeps them round its own middle)."""
    out = []
    for t in lp._ties:
        pa, pb = np.add(t.pa, lp._mid), np.add(t.pb, lp._mid)
        out.append(lp._rods[t.name] if t.E is None else Ball(t.name, t.a, pa, t.b, pb) if t.n == 3 else
                   L.OnPlane(t.name, t.a, pa, t.b, t.E[0], pb))
    return out


def test_put_a_saved_place_back():
    lp = swashplate()
    saved = lp.solve({"Rotor": 20.0, "Tilt X": .1, "Height": .02})
    go = {"Rotor": 20.5}
    after = lp.solve(go)
    lp.reset()
    assert max(map(abs, lp.values().values())) == 0
    lp.put(saved)
    got = lp.solve(go)
    assert max(abs(got[n] - after[n]) for n in got) < 1e-10
    with pytest.raises(Unreachable, match="does not fit"):
        lp.put({**saved, "Blade 1": saved["Blade 1"] + 1.2})
    with pytest.raises(SetupError):
        lp.put({"Rotor": 1.0})


# -- the machine it runs on ----------------------------------------------------------------------------------------------------

def test_at_most_a_millisecond_a_frame():
    lp = swashplate()
    t, y = steady.best(lambda: film_of(lp).at(500), 3)
    ms = 1000 * steady.scaled(t, y) / 501
    print(f"swashplate: {ms:.2f} ms a frame")                  # 0.31 on the 4-core web machine
    assert ms < 1.0


def test_saying_no_is_quick_enough_for_a_slider():
    lp = swashplate()

    def no():
        lp.reset()
        with pytest.raises(Unreachable):
            lp.solve({"Height": .25})
    t, y = steady.best(no, 3)
    print(f"refused in {1000 * steady.scaled(t, y):.0f} ms")
    assert steady.scaled(t, y) < .1


def test_no_blender_needed():
    code = "import sys, fresing_render.core.loops; sys.exit('bpy' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], timeout=60).returncode == 0


def test_nothing_in_the_ring_moves_it_alone():
    """A joint beside the ring (the drum of a winch) follows its own value and never holds up a jump."""
    lp = fourbar()
    lp = Loops([*lp.joints.values(), Joint("Drum", "turn", "Rocker", (0, 0, 0), X)], [OnLine(
        t.name, t.a, np.add(t.pa, lp._mid), t.b, Z) for t in lp._ties])
    k = np.arange(200)
    f = lp.film({"Crank": .05 * k, "Drum": np.sin(k)})
    got, ref = f.jump(150), f.at(150)
    assert got["Drum"] == ref["Drum"] == math.sin(150) and abs(got["Rocker"] - ref["Rocker"]) < 1e-9
