"""Task 0916b, written by the independent tester: vehicles on their wheels driven with random keys and uneven ticks, against the film after Build –
every wheel's middle, axle and whole number of turns, and every steered joint, also between two of the film's pictures. Below it one small test
per fault that was found. The set-up is ``tests/test_vehicle_live_app.py``'s, the measuring is this file's own."""

import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_vehicle_live_app as A  # noqa: E402
from fresing_render.blender import tour  # noqa: E402,F401  (before a file of tour_sets)
from fresing_render.blender import drive as DR, drive_live as L, joints, vehicle_rig as VR  # noqa: E402
from fresing_render.blender.tour_sets import vehicle_drive as TV  # noqa: E402
from fresing_render.core import vehicle_live as CL  # noqa: E402

SPLIT_FROM = "test_vehicle_live_app"
addon = A.addon                                                         # (its set-up of the extension)
FPS = 25


# ------------------------------------------------------------------------------------------------------- measuring

def look(rig, rest) -> dict:
    """What Blender shows now: every wheel's (middle, axle), the body, the values of the joints."""
    dg = bpy.context.evaluated_depsgraph_get()
    hubs = {}
    for k, (ob, hub, axle, _r) in rest.items():
        M = np.array(ob.evaluated_get(dg).matrix_world, float)
        n = M[:3, :3] @ axle
        hubs[k] = (M @ hub)[:3], n / np.linalg.norm(n)
    js = VR.joints_of(bpy.context.scene, rig)
    return {"hubs": hubs, "body": np.array(rig.top.evaluated_get(dg).matrix_world, float), "at": {k: joints.get_value(j) for k, j in js.items()}}


def apart(a, b) -> tuple:
    """(mm of the worst wheel's middle, degrees of its axle, of its rolling with all its turns, of steering and crab, mm of the body)."""
    def deg(u, v):
        return math.degrees(math.atan2(np.linalg.norm(np.cross(u, v)), u @ v))

    def most(keys):
        return max((abs(math.degrees(a["at"][k] - b["at"][k])) for k in keys if k in a["at"]), default=0.0)
    return (max(1000.0 * np.linalg.norm(a["hubs"][k][0] - b["hubs"][k][0]) for k in a["hubs"]), max(deg(a["hubs"][k][1], b["hubs"][k][1]) for k in a["hubs"]),
            most([k for k in a["at"] if k.endswith(".roll")]), most(["steer", "crab"]), 1000.0 * np.linalg.norm(a["body"][:3, 3] - b["body"][:3, 3]))


def go(live, rig, rest, script, rng=None, every=2) -> list:
    """[(s, seen)]: keys held as ``script`` says; ticks of 8 to 60 ms, now and then 0.3 s, a third of them onto a picture of the film; without
    ``rng`` 50 a second."""
    out, n, old = [], 0, ()
    for seconds, *held in script:
        first = True
        while seconds > 1e-4:
            dt = 0.02 if rng is None else 0.3 if rng.random() < 0.012 else rng.uniform(0.008, 0.06)
            if rng is not None and rng.random() < 0.35:
                f = (live.t0 + live.seconds) * FPS
                dt = max((math.floor(f + 1e-4) + 1 - f) / FPS, 0.004)
            live.tick(held, [k for k in held if k not in old] if first else (), dt)
            seconds, first, n = seconds - dt, False, n + 1
            if n % every == 0:
                bpy.context.view_layer.update()
                out.append((live.t0 + live.seconds, look(rig, rest)))
        old = held
    return out


def against(what, ground, script, rng=None, item=None, **how) -> tuple:
    """(rows [s, *apart, on a picture of the film], what was seen, [the same moments in the film], live)."""
    scene, ob, rig = A.fresh(what)
    ground(scene)
    bpy.context.view_layer.update()
    rest = TV.hubs(rig)
    was = look(rig, rest)["at"]
    live = L.Live(scene, ob, real=True, **how)
    got = go(live, rig, rest, script, rng)
    item, _said = live.keep()
    bpy.context.view_layer.update()
    assert look(rig, rest)["at"] == was
    return (*compare(scene, rig, rest, item, got), live)


def compare(scene, rig, rest, item, got) -> tuple:
    A.film(scene, item)
    end = DR.track_of(scene, item, 100.0).seconds
    got = [q for q in got if q[0] <= end]
    rows, seen = [], []
    for t, s in got:
        f = 1 + t * FPS
        i = int(f + 1e-4)
        scene.frame_set(i, subframe=min(max(f - i, 0.0), 0.9999))
        bpy.context.view_layer.update()
        seen.append(look(rig, rest))
        rows.append((t, *apart(s, seen[-1]), abs(f - round(f)) < 1e-3))
    return np.array(rows, float), [s for _t, s in got], seen


def worst(rows) -> str:
    return "mm, axle°, roll°, steer°, body mm: " + str(rows[:, 1:6].max(0).round(2)) + " at s " + str(rows[rows[:, 1:6].argmax(0), 0].round(2))


# ------------------------------------------------------------------------------------------------------ random keys

def keys(rng, seconds, crab=False) -> list:
    out, t = [(rng.uniform(0.6, 1.5), "UP")], 0.0
    while t < seconds:
        s = rng.choice([0.05, 0.12, 0.3, 0.6, 1.0, 1.8]) * rng.uniform(0.7, 1.3)
        held = rng.choice([("UP",)] * 5 + [("DOWN",)] * 2 + [("SPACE",), ("UP", "DOWN"), ()]) + rng.choice([("LEFT",), ("RIGHT",), (), ("LEFT", "RIGHT")])
        held += ("SHIFT",) if rng.random() < 0.2 else ()
        held += (rng.choice("QE"),) if crab and rng.random() < 0.4 else ()
        out.append((s, *held))
        t += s
    return out + [(2.5, "SPACE")]


def gentle(rng, seconds) -> list:
    """Along the plank deck without falling off its side."""
    out, t = [(1.5, "UP")], 0.0
    while t < seconds:
        q, d = rng.uniform(0.04, 0.1), rng.choice([("LEFT", "RIGHT"), ("RIGHT", "LEFT")])
        s = rng.uniform(0.6, 1.6)
        out += [(q, "UP", d[0]), (2 * q, "UP", d[1]), (q, "UP", d[0]), (s, rng.choice(["UP", "UP", "DOWN"]))]
        t += s + 4 * q
    return out + [(2.5, "SPACE")]


@pytest.mark.parametrize("what, ground, seed", [("car", "flat", 1), ("truck", "slope", 2), ("crane", "planks", 3), ("crab", "flat", 4)])
def test_random_keys_the_film_is_what_was_seen(what, ground, seed):
    rng = random.Random(seed)
    script = keys(rng, 20, what == "crab") if ground == "flat" else gentle(rng, 16)
    rows, seen, _b, live = against(what, A.GROUNDS[ground], script, rng)
    if ground == "slope":                                               # (it did get onto it: up from x = 12 on)
        assert min(h[0][0] for h in seen[-1]["hubs"].values()) > 15.0
    print(what, ground, len(rows), worst(rows))
    assert live.wheels.ride is not None and len(rows) >= 200
    assert rows[:, 1].max() < 5.0 and rows[:, 2:5].max() < 1.0 and rows[:, 5].max() < 10.0


# --------------------------------------------------------------------------------------------- one test per fault

def test_a_long_way_up_the_9_percent_slope_the_film_stays_on_it():
    """Fault 1. Build's ground (``drive.Underfoot``: the mean of the four points + ``climb``) loses the hill under a long vehicle's front, and from there
    on the film drives level below it; what was seen while driving was right."""
    rows, seen, film, _l = against("crane", A.slope, [(12.0, "UP"), (2.5, "SPACE")])
    under = [max(max(h[0][0] - 12.0, 0.0) * 0.09 + 0.3 - h[0][2] for h in s["hubs"].values()) for s in film]       # (a wheel's middle is over 0.3 m up)
    print(worst(rows), "film below the ground, m:", round(max(under), 2))
    assert max(under) < 0.0
    assert rows[:, 1].max() < 5.0


def test_off_the_end_of_a_ground_that_lies_lower_than_the_studio_floor_it_does_not_fly():
    """Fault 2. With nothing under it the height asked at (+ ``climb``) counts as the ground (``vehicle_ground.Fine.floor``), so it climbs on itself."""
    def ground(_scene):
        A.mesh("floor", [(x, y, -0.5) for x in (-60, 12) for y in (-60, 60)], [(0, 2, 3, 1)])

    scene, ob, rig = A.fresh("car")
    ground(scene)
    ob.location.z -= 0.5
    bpy.context.view_layer.update()
    rest = TV.hubs(rig)
    live = L.Live(scene, ob, real=True)
    got = go(live, rig, rest, [(4.0, "UP"), (0.6, "UP", "LEFT"), (1.5, "UP"), (2.5, "SPACE")])
    item, _s = live.keep()
    _rows, seen, film = compare(scene, rig, rest, item, got)
    high = [max(h[0][2] for s in a for h in s["hubs"].values()) for a in (seen, film)]
    print("highest wheel, m: seen, film", np.round(high, 2))
    assert max(high) < 1.0


def test_wheels_roll_as_far_over_planks_whatever_the_ticks():
    """Fault 3. ``LiveRoll`` draws a straight line between two ticks for the film's pictures; over an edge a wheel is not there, and the turns that
    come too much stay to the end of the drive."""
    def planks(_scene):
        v, f = [], []
        for k in range(200):
            z = 0.012 * math.sin(2.4 * k) + 0.008 * math.sin(5.1 * k) + (0.03 if k % 25 == 11 else 0.0)
            n = len(v)
            v += [(x, y, z) for x, y in ((-20 + 0.4 * k + 0.006, -30), (-20 + 0.4 * k + 0.394, -30), (-20 + 0.4 * k + 0.394, 30), (-20 + 0.4 * k + 0.006, 30))]
            f += [(n, n + 1, n + 2, n + 3)] + ([(n - 3, n, n + 3, n - 2)] if k else [])
        A.mesh("floor", v, f)

    rows, _a, _b, _l = against("car", planks, [(6.0, "UP"), (3.0, "SPACE")], random.Random(5))
    on = rows[rows[:, 6] > 0]
    print("at the film's pictures", worst(on), "| at the end", rows[-1, 3].round(2))
    assert on[:, 1].max() < 5.0
    assert on[:, 3].max() < 1.0


def test_glide_on_wheels_steers_as_the_film_does():
    """Fault 4. "Without wheels" picked for a truck: the live wheels turn over when the way bends, further, and back at a stop; Build turns
    them over before the bend and leaves them as they stood."""
    rows, _a, _b, live = against("truck", A.flat, [(2.0, "UP"), (1.0, "UP", "LEFT"), (1.0, "DOWN"), (1.5, "DOWN", "RIGHT"), (1.5, "SPACE")], kind="glide")
    print(live.kind, worst(rows))
    assert rows[:, 1].max() < 5.0 and rows[:, 2:5].max() < 1.0


def test_driven_again_from_the_first_centimetres_of_a_piece():
    """Fault 5. ``drive_fit._stretch`` drops a head shorter than 2 cm with the time it took: the take plays earlier than it was driven."""
    scene, ob, rig = A.fresh("crab")
    A.flat(scene)
    bpy.context.view_layer.update()
    rest = TV.hubs(rig)
    live = L.Live(scene, ob, real=True)
    go(live, rig, rest, [(1.5, "UP"), (2.0, "SPACE"), (3.0, "DOWN"), (2.0, "SPACE")], every=100)
    item, _s = live.keep()
    i = max(k for k, p in enumerate(DR.read(item).pieces) if p.kind == "drive")
    live = L.Live(scene, item=item, again=(i, 0.01), real=True)
    got = go(live, rig, rest, [(1.5, "SPACE"), (1.5, "UP"), (1.5, "SPACE")])
    item, _s = live.keep()
    rows, _a, _b = compare(scene, rig, rest, item, got)
    print(worst(rows))
    assert rows[:, 1].max() < 5.0


def test_before_a_step_the_wheels_climb_as_in_the_film():
    """Fault 6: at an upright edge half a millimetre of place decides over 10 mm of height, so one picture in the middle of a wheel's jump may be
    off by more than the 5 mm that hold on the flat, a slope and the plank deck; the pictures before and after it are not."""
    def step(scene):
        A.flat(scene)
        A.mesh("step", [(x, y, z) for x in (3.0, 33.0) for y in (-30, 30) for z in (0.0, 0.12)],
               [(1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6)])

    rows, _a, _b, _l = against("car", step, [(1.2, "UP"), (3.0, "SPACE"), (2.5, "UP"), (1.5, "SPACE")])
    on = rows[rows[:, 6] > 0]
    print("at the film's pictures", worst(on), "over 5 mm:", int((on[:, 1] > 5.0).sum()))
    assert on[:, 1].max() < 20.0 and (on[:, 1] > 5.0).sum() <= 2
    assert on[:, 3].max() < 1.5


def test_a_stop_of_a_changed_path_does_not_snap_the_crab_steering():
    """Fault 7. ``core/vehicle_live.stood`` checks that the bend fits before and after a stop, not the crab angle: a stop kept from a take whose way on was
    changed afterwards turns the wheels by 17° and lets them jump back when it drives off."""
    t = np.arange(0.0, 10.0, 0.04)
    speed, no = np.where((t > 5.0) & (t < 8.0), 0.0, 1.0), np.zeros(len(t))
    _bend, crab = CL.stood({"stands": [[[5.0, 0.0, 0.0], [6.0, 0.0, 0.3]]]}, t, speed, no, no, 0.2)
    assert np.degrees(np.abs(np.diff(crab)).max()) < 2.0


def test_wheels_turned_over_on_planks_stand_as_in_the_film():
    """Fault 8. While it stands the live ride lays the turned wheels on the ground anew; ``core/vehicle_ride.solve`` does not hear about
    ``extra["stands"]`` and keeps them as they stood."""
    def planks(_scene):
        v, f = [], []
        for y0, y1, side in ((-30, 0, 0), (0, 30, 1)):
            for k in range(400):
                z = 0.012 * math.sin(2.4 * k + 1.9 * side) + 0.008 * math.sin(5.1 * k + 0.7 * side) + (0.03 if k % 25 == 11 else 0.0)
                x, n = -80 + 0.4 * k, len(v)
                v += [(x + .006, y0, z), (x + .394, y0, z), (x + .394, y1, z), (x + .006, y1, z)]
                f += [(n, n + 1, n + 2, n + 3)] + ([(n - 3, n, n + 3, n - 2)] if k else [])
        A.mesh("floor", v, f)

    rows, _a, _b, _l = against("truck", planks, [(1.0, "UP"), (3.0, "SPACE"), (2.0, "LEFT"), (0.5,)])
    on = rows[(rows[:, 6] > 0) & (rows[:, 0] > 3.9)]
    print("while it stands", worst(on))
    assert on[:, 1].max() < 5.0


def test_a_long_crane_that_starts_on_a_steep_hill_finds_it_under_every_wheel():
    """25 %: the ground under the front axle is higher than it looks up from the middle, live and in the film."""
    def hill(_scene):
        A.mesh("floor", [(x, y, 0.25 * x) for x in (-150, 150) for y in (-60, 60)], [(0, 2, 3, 1)])

    rows, seen, film, _l = against("crane", hill, [(3.0, "UP"), (1.0, "UP", "LEFT"), (2.0, "SPACE")])
    print(worst(rows))
    assert rows[:, 1].max() < 5.0
    for s in (seen[-1], film[-1]):                                      # (its wheels' middles are well above it, and none hangs in the air)
        up = [h[0][2] - 0.25 * h[0][0] for h in s["hubs"].values()]
        assert 0.3 < min(up) and max(up) - min(up) < 0.1
