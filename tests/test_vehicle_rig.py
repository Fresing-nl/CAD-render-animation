"""Set up a vehicle, the numbers (task 0847a): core/vehicle_rig.py and core/vehicle_find.py – no Blender.

The finder on the two test vehicles against the sizes their maker draws from (tools/make_test_vehicles.py), the
suspension tables against study 0306's prototype (tasks/0598/proto/kin.py), and the plan's joints moved in plain numbers:
every ball joint must stay together, every wheel must roll without sliding.
"""

from __future__ import annotations

import copy
import json
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "tasks", "0598", "proto")):
    if p not in sys.path:
        sys.path.insert(0, p)

import kin  # noqa: E402
import spec as study  # noqa: E402
from fresing_render.core import auto_contacts as AC  # noqa: E402
from fresing_render.core import vehicle_find as F  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402

DATA = os.path.join(ROOT, "tests", "data")


@pytest.fixture(scope="module")
def read(tmp_path_factory):
    kept = {}

    def get(name):
        if name not in kept:
            folder = str(tmp_path_factory.mktemp(name))
            step_reader.read_step(os.path.join(DATA, f"test_{name}.step"), folder, "draft", workers=0)
            kept[name] = AC.from_cache(folder)
        return kept[name]
    return get


def found(parts, name="Test"):
    f = F.look(parts)
    return f, json.loads(json.dumps(F.spec_of(f, name)))


def moved(parts, M, rename=None):
    return [AC.Part(p.key, rename or p.name, p.shape, M @ p.matrix) for p in parts]


def at(joints, values, key, p):
    return (V.place(joints, values)[key] @ np.append(np.asarray(p, float), 1.0))[:3]


def test_the_step_files_ship_with_the_app():
    for name in ("test_car.step", "test_truck.step"):
        with open(os.path.join(DATA, name), "rb") as a, open(os.path.join(ROOT, "fresing_render", "data", name), "rb") as b:
            assert a.read() == b.read(), f"copy tests/data/{name} to fresing_render/data/"


# ------------------------------------------------------------------------------------------------ the study's tables

@pytest.mark.parametrize("kind, theirs", [(V.WISHBONE, "DOUBLE_WISHBONE"), (V.STRUT, "MACPHERSON"),
                                          (V.TRAILING, "TRAILING_ARM")])
@pytest.mark.parametrize("side", ["L", "R"])
def test_suspension_tables_equal_the_studys(kind, theirs, side):
    ax = study.CAR.axles[1 if kind == V.TRAILING else 0]
    pt = dict(ax.points, strut_top=(0.0, 0.62, 0.90)) if kind == V.STRUT else dict(ax.points)
    want = kin.table(theirs, pt, ax.travel)
    mine = {k: [v[0], v[1] * V.SIDES[side], v[2]] for k, v in pt.items()}
    axle = {"suspension": kind, "travel": list(ax.travel),
            "sides": {side: {"wheel": {"parts": ["w"], "at": mine["wheel"], "r": 0.36}, "points": mine}}}
    m = V.moves(axle, side)
    rows = [int(np.argmin(np.abs(m.travel - t))) for t in want[:, 0]]
    assert np.abs(m.travel[rows] - want[:, 0]).max() < 1e-12
    assert np.abs(m.angle(1)[rows] - want[:, 1]).max() < 1e-8        # rad
    assert not m.short


# ------------------------------------------------------------------------------------------------ finding

def check_car(s, scale=1.0):
    front, rear = s["axles"]
    assert (front["suspension"], rear["suspension"]) == (V.WISHBONE, V.TRAILING)
    assert front["steered"] and not rear["steered"]
    for ax, a in zip(study.CAR.axles, s["axles"]):
        for side in "LR":
            d, sg = a["sides"][side], V.SIDES[side]
            assert len(d["wheel"]["parts"]) == 2 and d["wheel"]["r"] == pytest.approx(ax.wheel_r, abs=1e-4)
            for k in ("wheel", "lca_out", "uca_out", "tie_in", "tie_out", "spring_low", "spring_top"):
                if k in ax.points:
                    p = ax.points[k]
                    got = d["wheel"]["at"] if k == "wheel" else d["points"][k]
                    assert np.abs(np.array(got) - (p[0], p[1] * sg, p[2])).max() < 5e-4, (a["name"], side, k)
    assert s["rack"]["parts"] and s["steering_wheel"]["parts"]


def check_truck(s):
    front, rear = s["axles"]
    assert front["suspension"] == rear["suspension"] == V.RIGID
    for a in (front, rear):                                                 # the axle; its two leaf springs apart
        assert len(a["beam"]["parts"]) == 1 and len(a["beam"]["springs"]) == 2
    assert front["beam"]["track_rod"] and rear["sides"]["L"]["wheel"]["twin"]
    assert len(rear["sides"]["R"]["wheel"]["parts"]) == 4
    assert np.allclose(front["sides"]["L"]["points"]["kingpin"], (0, 0.88, 0.52), atol=5e-4)


def test_car_found(read):
    f, s = found(read("car"))
    check_car(s)
    assert [w.on for w in f.wheels] == [True] * 4
    assert not V.check(s) and not V.problems(s)


def test_truck_found(read):
    _f, s = found(read("truck"))
    check_truck(s)
    assert not V.check(s) and not V.problems(s)


@pytest.mark.parametrize("name", ["car", "truck"])
def test_found_without_names(read, name):
    """A supplier's file names nothing: the shapes alone give the same set-up (the steering wheel needs its name)."""
    _f, a = found(read(name))
    _f, b = found([AC.Part(p.key, f"Part{i}", p.shape, p.matrix) for i, p in enumerate(read(name))])
    a.pop("steering_wheel", None)
    assert b == a


@pytest.mark.parametrize("turn", [0.0, 37.0, 90.0, 180.0, 250.0])
def test_found_whichever_way_it_stands(read, turn):
    M = V.shift((12.0, -7.0, 3.0)) @ V.turn_about((0, 0, 0), V.Z, math.radians(turn))
    f, s = found(moved(read("car"), M))
    check_car(s)                                                        # (names say where the front is)
    assert np.allclose(f.frame, M, atol=1e-3)


def test_turned_round(read):
    """"Turn round": the front is the other end; what was the rear left wheel is now the front right one."""
    f = F.look(read("car"), forward=(-1.0, 0.0, 0.0))
    s = F.spec_of(f)
    assert s["axles"][0]["suspension"] == V.TRAILING
    assert "Rear L Tyre" in s["axles"][0]["sides"]["R"]["wheel"]["parts"][0]


def test_mirrored_model(read):
    """A mirrored copy (a matrix that turns the shape inside out) gives the same vehicle, left and right swapped."""
    f, s = found(moved(read("car"), np.diag([1.0, -1.0, 1.0, 1.0])))
    check_car(dict(s, steering_wheel=s["steering_wheel"]))
    assert "Front R" in s["axles"][0]["sides"]["L"]["wheel"]["parts"][0]


# ------------------------------------------------------------------------------------------------ the joints

GRID = [(st, tl, tr) for st in (-1, -0.4, 0, 0.7, 1) for tl, tr in ((0, 0), (-0.08, 0.07), (0.07, 0.07), (-0.08, -0.08))]


def test_car_joints_stay_together(read):
    _f, s = found(read("car"))
    js = V.plan(s)
    m = V.largest_steer(s)
    worst = {}
    for st, tl, tr in GRID:
        v = {"steer": st * m, "1L.travel": tl, "1R.travel": tr, "2L.travel": tl, "2R.travel": tr}
        pose = V.place(js, v)
        at = lambda k, p: (pose[k] @ np.append(np.asarray(p, float), 1.0))[:3]        # noqa: E731
        for side, t in (("L", tl), ("R", tr)):
            d = s["axles"][0]["sides"][side]
            pt = d["points"]
            k = f"1{side}."
            gaps = {"wheel height": abs(at(k + "upright", V.centre(d))[2] - V.centre(d)[2] - t),
                    "lower ball": np.linalg.norm(at(k + "lower_arm", pt["lca_out"]) - at(k + "steer", pt["lca_out"])),
                    "upper ball": np.linalg.norm(at(k + "upper_arm", pt["uca_out"]) - at(k + "steer", pt["uca_out"])),
                    "tie rod outer": np.linalg.norm(at(k + "tie_rod.height", pt["tie_out"]) - at(k + "steer", pt["tie_out"])),
                    "tie rod inner": np.linalg.norm(at(k + "tie_rod.height", pt["tie_in"]) - at("rack", pt["tie_in"]))}
            low, top = at(k + "damper_low", pt["spring_low"]), at(k + "damper_high", pt["spring_top"])
            gaps["damper eye"] = np.linalg.norm(low - at(k + "lower_arm", pt["spring_low"]))
            u = V.unit(top - low)
            tip = at(k + "damper_high", pt["spring_low"])                 # the rod points at the tube's eye
            gaps["damper line"] = np.linalg.norm(np.cross(tip - low, u))
            d2 = s["axles"][1]["sides"][side]
            gaps["rear height"] = abs(at(f"2{side}.arm", V.centre(d2))[2] - V.centre(d2)[2] - t)
            for n, g in gaps.items():
                worst[n] = max(worst.get(n, 0.0), float(g))
    print({k: round(1000 * v, 3) for k, v in worst.items()})
    assert worst.pop("tie rod inner") < 0.012                            # (a rigid rod held by its outer end; 12 mm)
    assert max(worst.values()) < 1e-4, worst


def test_strut_joints_stay_together():
    """The car's front as a strut: the upright slides along the rod, its lower ball stays on the arm."""
    pt = dict(study.CAR.axles[0].points, strut_top=(0.0, 0.62, 0.90))
    sides = {}
    for side, sg in (("L", 1), ("R", -1)):
        q = {k: [v[0], v[1] * sg, v[2]] for k, v in pt.items() if k not in ("wheel", "spring_low", "spring_top")}
        sides[side] = {"wheel": {"parts": [side], "at": [0, 0.81 * sg, 0.36], "r": 0.36}, "points": q,
                       "lower_arm": ["a" + side], "knuckle": ["k" + side], "damper_high": ["r" + side]}
    rear = {s: {"wheel": {"parts": ["b" + s], "at": [-2.85, 0.81 * V.SIDES[s], 0.36], "r": 0.36}} for s in "LR"}
    s = {"format": 1, "axles": [{"steered": True, "suspension": V.STRUT, "travel": [-0.09, 0.08], "sides": sides},
                                {"suspension": V.NONE, "sides": rear}]}
    assert not V.check(s)
    js = V.plan(s)
    for t in (-0.09, -0.03, 0.05, 0.08):
        v = {"1L.travel": t, "1R.travel": t, "steer": 0.3}
        for side in "LR":
            q = sides[side]["points"]
            a = at(js, v, f"1{side}.upright", q["lca_out"])
            assert np.linalg.norm(a - at(js, v, f"1{side}.lower_arm", q["lca_out"])) < 1e-5
            top = np.asarray(q["strut_top"])
            foot = at(js, v, f"1{side}.strut_rod", q["lca_out"])         # rod, tube and ball on one line
            assert np.linalg.norm(np.cross(V.unit(top - a), foot - top)) < 1e-4
            assert at(js, v, f"1{side}.upright", (0, 0.81, 0.36))[2] != 0.36


def test_truck_joints_stay_together(read):
    _f, s = found(read("truck"))
    js = V.plan(s)
    m = V.largest_steer(s)
    for st, tl, tr in GRID:
        v = {"steer": st * m, "1L.travel": tl, "1R.travel": tr}
        for side, t in (("L", tl), ("R", tr)):
            d = s["axles"][0]["sides"][side]
            assert abs(at(js, v, "1.axle", V.centre(d))[2] - V.centre(d)[2] - t) < 4e-4          # both sides at once
            rod, arm = (at(js, v, k, d["points"]["tie_out"]) for k in ("1.track_rod", f"1{side}.steer"))
            assert np.linalg.norm(rod - arm) < 0.012, (st, side)


# ------------------------------------------------------------------------------------------------ steering and rolling

def test_wheels_point_square_to_one_centre(read):
    for name in ("car", "truck"):
        _f, s = found(read(name))
        js = V.plan(s)
        m = V.largest_steer(s)
        inner = []
        for st in (0.3 * m, m, -m):
            c = V.curve_of(s, st)
            O = np.array([V.turn_line(s), 1.0 / c])
            for i, side, d in V.stations(s):
                P = V.place(js, {"steer": st})[f"{i + 1}{side}.roll"]
                a = P[:3, :3] @ V.Y                                             # the wheel's axle line …
                to = O - (P @ np.append(V.centre(d), 1.0))[:2]                  # … from where its centre stands now
                assert abs(np.cross(V.unit(np.append(a[:2], 0)), V.unit(np.append(to, 0)))[2]) < 1e-3
                inner.append(abs(math.atan2(-a[0], a[1])))
        assert max(inner) == pytest.approx(V.MAX_STEER, abs=1e-3)
        assert V.steer_of(s, V.curve_of(s, 0.2)) == pytest.approx(0.2)


def test_steering_wheel_and_left(read):
    _f, s = found(read("car"))
    js = {j.key: j for j in V.plan(s)}
    sw = js["steering_wheel"]
    assert sw.leader == "steer" and sw.ratio == V.RATIO and sw.axis[0] < 0 < sw.axis[2]   # its axis towards the driver
    left = V.place(list(js.values()), {"steer": 0.2})["1L.steer"][:3, :3] @ V.X
    assert left[1] > 0.15


def test_rolling_does_not_slide(read):
    """Drive a full circle in steps: the vehicle is back where it was, and every wheel's rim has rolled its own arc."""
    _f, s = found(read("car"))
    st = 0.3
    c = V.curve_of(s, st)
    n, M, rolls = 400, np.eye(4), {}
    ds = 2 * math.pi / c / n
    length = {}
    for _ in range(n):
        step, r = V.roll_step(s, st, ds)
        N = M @ step
        for i, side, d in V.stations(s):
            k = V.key(i, side, "roll")
            w = V.wheel_turn(s, s["axles"][0], side, c)[2] if i == 0 else V.centre(d)     # (it swung round its king pin)
            p = np.append(w, 1.0)
            length[k] = length.get(k, 0.0) + float(np.linalg.norm((N @ p - M @ p)[:3])) * V.radius(d) ** -1
            rolls[k] = rolls.get(k, 0.0) + r[k]
        M = N
    assert np.allclose(M, np.eye(4), atol=1e-9)
    for k in rolls:
        assert rolls[k] == pytest.approx(length[k], rel=1e-4)
    assert rolls["1R.roll"] > rolls["1L.roll"] > 0                      # a left turn: the right wheels go further
    back, r = V.roll_step(s, 0.0, -1.0)
    assert back[0, 3] == -1.0 and r["2L.roll"] == pytest.approx(-1.0 / 0.36, rel=1e-3)


def test_rear_steering_and_all_wheel_steering():
    def veh(steer, xs=(0.0, -2.0)):
        return {"format": 1, "axles": [
            {"steered": k in steer, "suspension": V.NONE,
             "sides": {s: {"wheel": {"parts": [f"{k}{s}"], "at": [x, 0.6 * V.SIDES[s], 0.3], "r": 0.3}} for s in "LR"}}
            for k, x in enumerate(xs)]}
    fork = veh({1})                                                     # a forklift steers its rear wheels
    a = V.place(V.plan(fork), {"steer": 0.4})["2L.roll"][:3, :3] @ V.X
    assert a[1] < -0.2 and V.roll_step(fork, 0.4, 1.0)[0][1, 0] > 0     # they turn right, it goes left
    both = V.plan(veh({0, 1}))
    P = V.place(both, {"steer": 0.4})
    assert (P["1L.roll"][:3, :3] @ V.X)[1] > 0.2 > -0.2 > (P["2L.roll"][:3, :3] @ V.X)[1]


# ------------------------------------------------------------------------------------------------ words

def test_a_kind_that_does_not_fit_says_why(read):
    _f, s = found(read("car"))
    t = copy.deepcopy(s)
    t["axles"][1]["suspension"] = V.WISHBONE                            # the rear has trailing arms
    notes = V.check(t)
    assert notes and all(n.bad for n in notes) and "Rear left: no lower arm" in notes[0].text
    t = copy.deepcopy(s)
    for p in ("uca_in_f", "uca_in_r"):
        t["axles"][0]["sides"]["L"]["points"][p][1] += 0.12 * (1 if p.endswith("f") else -1)
    assert any("away from each other" in n.text for n in V.check(t))
    t = copy.deepcopy(s)
    t["axles"][0]["travel"] = [-0.5, 0.5]
    assert any("reaches only" in n.text and not n.bad for n in V.check(t))
    V.plan(t)
    t = copy.deepcopy(s)
    t["axles"][1]["suspension"] = V.RIGID
    assert any("the axle itself was not found" in n.text for n in V.check(t))
    with pytest.raises(V.NoFit, match="Rear axle, Rigid axle"):
        V.plan(t)


def test_problems_of_a_text():
    assert V.problems(None) and V.problems({"format": 9}) and V.problems({"format": 1, "axles": []})
    good = {"format": 1, "axles": [{"sides": {"M": {"wheel": {"parts": ["a"], "at": [0, 0, 0.3], "r": 0.3}}}}]}
    assert V.problems(good) == []
    for change in ({"at": [0, 0]}, {"r": 0}, {"parts": []}, {"at": [0, 0, float("nan")]}):
        bad = copy.deepcopy(good)
        bad["axles"][0]["sides"]["M"]["wheel"].update(change)
        assert V.problems(bad)
