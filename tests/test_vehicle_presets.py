"""Vehicle presets and crab steering without Blender (task 0847b): the file, the match on another model, the sums."""

import json
import math
import os

import numpy as np
import pytest

from fresing_render.core import drive_car, drive_models, vehicle_presets as P, vehicle_rig as V
from fresing_render.lifting_model import classes as C

BROUGHT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fresing_render", "data", "vehicles")


def preset(name="Test car"):
    with open(os.path.join(BROUGHT, name + P.EXT), encoding="utf-8") as f:
        return P.read(f.read())


def model(p, turn=0, shift=(0.0, 0.0, 0.0), name=lambda k, n: n, box=lambda k, b: b):
    """The preset's own parts as a model's, seen in a frame turned and moved."""
    out = []
    for k, q in p.parts.items():
        B = P._turned(np.array([box(k, list(q["box"]))], float), turn)[0]
        out.append((f"id-{k}", name(k, q["name"]), B[:3] + shift, B[3:] + shift))
    return out


@pytest.mark.parametrize("name", ["Test car", "Test truck"])
@pytest.mark.parametrize("turn", [0, 1, 2, 3])
def test_the_same_vehicle_is_known_wherever_it_stands(name, turn):
    p = preset(name)
    parts = model(p, turn, (12.0, -3.0, 0.4), lambda k, n: n + " v3")
    m = P.match(p, parts)
    assert m.ids == {k: f"id-{k}" for k in p.parts} and m.sure and not m.gone
    k = next(iter(p.parts))                               # the frame found puts a part of the preset where the model has it
    c = np.array(p.parts[k]["box"]).reshape(2, 3).mean(0)
    at = next((q[2] + q[3]) / 2 for q in parts if q[0] == f"id-{k}")
    assert np.allclose((m.turn @ np.append(c, 1.0))[:3], at, atol=1e-3)


def test_a_longer_wheelbase_is_still_sure():
    p = preset("Test truck")
    rear = {k for k, w in P.places(p.spec).items() if w.startswith("Rear")}
    m = P.match(p, model(p, box=lambda k, b: [b[0] - 0.8, b[1], b[2], b[3] - 0.8, b[4], b[5]] if k in rear else b))
    assert m.ids == {k: f"id-{k}" for k in p.parts} and m.sure


def test_other_names_are_asked_and_a_part_that_is_gone_is_said():
    p = preset()
    say = P.places(p.spec)
    knuckle = next(k for k in p.parts if say[k] == "Front left upright")
    damper = next(k for k in p.parts if say[k] == "Rear right damper's upper part")
    parts = [q for q in model(p, name=lambda k, n: "Forging 77" if k == knuckle else n) if q[0] != f"id-{damper}"]
    m = P.match(p, parts)
    assert [a.part for a in m.asks][:1] == [knuckle] or knuckle in [a.part for a in m.asks]
    ask = next(a for a in m.asks if a.part == knuckle)
    assert ask.ids[0] == f"id-{knuckle}" and "Front left upright" in ask.words
    assert damper not in m.ids
    sp, notes = P.apply(p, dict(m.ids, **{knuckle: ask.ids[0]}))
    assert V.problems(sp) == [] and sp["axles"][0]["sides"]["L"]["knuckle"] == [f"id-{knuckle}"]
    assert notes == ["no rear right damper's upper part"]


def test_no_part_is_ever_used_twice():
    p = preset()
    ids = {k: "one" for k in p.parts}
    with pytest.raises(P.PresetError):                     # one part for all: all wheels but one go, that one stays
        sp, _n = P.apply(p, {k: v for k, v in ids.items() if not P.places(p.spec)[k].endswith("wheel")})
    sp, notes = P.apply(p, ids)
    assert sum(len(lst) for lst in V.part_lists(sp)) == 1 and any("wheel is not in this model" in n for n in notes)


def test_another_machine_is_no_vehicle():
    p = preset()
    m = P.match(p, [(f"b{i}", "Beam", np.array([i * 2.0, 0, 0]), np.array([i * 2.0 + 9.0, 5.0, 4.0])) for i in range(12)])
    assert not m.ids and not m.asks and len(m.gone) == len(p.parts)
    assert P.match(p, []).gone


def test_file_goes_round_and_bad_ones_say_why():
    p = preset()
    q = P.read(P.text(p))
    assert (q.name, q.spec, q.parts, q.notes) == (p.name, p.spec, p.parts, [])
    d = json.loads(P.text(p))
    cases = [("{", "damaged"), ("[]", "no vehicle preset"), (json.dumps({**d, "format": 99}), "newer"), (json.dumps({**d, "format": "x"}), "format"),
             (json.dumps({**d, "vehicle": {"format": 1, "axles": []}}), "axles"), (json.dumps({**d, "parts": {}}), "without a place"),
             (json.dumps({**d, "vehicle": 3}), "damaged"), ("[" * 100000, "damaged")]
    for text, word in cases:
        with pytest.raises(P.PresetError, match=word):
            P.read(text)
    d["vehicle"]["speeds"] = {"top": 9999.0, "acc": "fast"}
    q = P.read(json.dumps(d))
    assert q.spec["speeds"] == {"top": 100.0} and q.notes


def test_nothing_of_the_project_is_in_a_file():
    d = json.loads(P.text(preset()))
    assert not set(P.LOCAL) & set(d["vehicle"]) and all(k.startswith("p") for k in V.all_parts(d["vehicle"]))


@pytest.mark.parametrize("name,said", [("Tyre v8", "tyre"), ("Tyre:2", "tyre"), ("TYRE.001", "tyre"), ("Front L  Tyre (3)", "front l tyre"),
                                       ("Axle 2", "axle 2"), ("v8", "v8"), ("", "")])
def test_plain_names(name, said):
    assert P.plain(name) == said


# ------------------------------------------------------------------------------------------------ speeds, the drive's model

def test_own_speeds_reach_the_drive():
    sp = dict(preset().spec, speeds={"top": 80.0, "acc": 1.0})
    like = drive_models.make("car")
    m = drive_car.from_rig(sp, like)
    assert (m.spec.top, m.spec.acc, m.spec.dec) == (80.0, 1.0, like.spec.dec) and m.spec.power > like.spec.power
    assert drive_car.from_rig({k: v for k, v in sp.items() if k != "speeds"}, like).spec.top == like.spec.top
    assert P.speeds_of(sp)["top"] == 80.0 and P.speeds_of(sp)["dec"] == like.spec.dec


# ------------------------------------------------------------------------------------------------ crab steering

def crane(n=5, crab=20.0):
    xs = (0.0, -1.65, -3.3, -10.15, -11.8)[:n]
    axles = [{"steered": True, "suspension": "NONE", "sides": {s: {"wheel": {"parts": [f"{i}{s}"], "at": [x, y, 0.69], "r": 0.69}, "points": {}}
                                                               for s, y in (("L", 1.13), ("R", -1.13))}} for i, x in enumerate(xs)]
    return {"format": 1, "axles": axles, "max_steer": math.radians(38), "crab": math.radians(crab)}


def test_crab_needs_every_axle():
    sp = crane()
    assert V.problems(sp) == [] and not [n for n in V.check(sp) if n.bad] and V.crab_most(sp) == pytest.approx(math.radians(20))
    assert {"crab", "1L.crab", "5R.crab"} <= {j.key for j in V.tidy(V.plan(sp))}
    sp["axles"][3]["steered"] = False
    assert V.crab_most(sp) == 0.0 and not [j for j in V.plan(sp) if "crab" in j.key]
    assert any("cannot crab" in n.text for n in V.check(sp))
    assert V.problems(dict(crane(), crab="x"))


@pytest.mark.parametrize("steer,crab", [(0.0, 0.3), (0.0, -0.3), (0.35, 0.0), (0.2, 0.15)])
def test_a_crabbing_wheel_rolls_where_it_goes(steer, crab):
    """Step by small step: what the tyre's middle moves is what the wheel rolls, along the way it points."""
    sp = crane()
    plan = V.tidy(V.plan(sp))
    ds = 1e-4
    M, rolls = V.roll_step(sp, steer, ds, crab)
    at = V.place(plan, {"steer": steer, "crab": crab})
    worst = 0.0
    for i, s, d in V.stations(sp):
        W = at[V.key(i, s, "roll")]
        c = (W @ np.append(V.centre(d), 1.0))[:3]
        go = ((M @ np.append(c, 1.0))[:3] - c) / ds
        ahead = np.cross(W[:3, :3] @ V.Y, V.Z)
        assert go @ ahead == pytest.approx(rolls[V.key(i, s, "roll")] * V.radius(d) / ds, abs=2e-3)
        worst = max(worst, abs(math.degrees(math.atan2(np.cross(ahead, go)[2], go @ ahead))))
    both = steer and crab
    assert worst < (6.0 if both else 0.02)
    assert worst == pytest.approx(math.degrees(V.crab_slip(sp, steer, crab)), abs=0.05)


def test_crabbing_does_not_turn_the_vehicle():
    M, _r = V.roll_step(crane(), 0.0, 10.0, 0.3)
    assert np.allclose(M[:3, :3], np.eye(3)) and np.allclose(M[:3, 3], [10 * math.cos(0.3), 10 * math.sin(0.3), 0])


# ------------------------------------------------------------------------------------------------ the cranes' steering data

@pytest.mark.parametrize("name,road,axles,circle", [("AT-40", 2, 3, None), ("AT-100", 3, 5, None), ("AT-250", 3, 6, 13.1), ("AT-500", 4, 8, 15.02)])
def test_the_cranes_steer_as_published(name, road, axles, circle):
    L = C.layout(name)
    s = C.steering(L)
    assert (s["road"], s["site"]) == (road, axles) and s["axles"] == sorted(s["axles"], reverse=True)
    if circle:                                              # the outer front wheel, every axle steering: the makers' radius
        c = L.c
        b, half = (s["axles"][0] - np.mean(s["axles"])) / 1000, (c.width - 0.72 * c.wheel_r) / 2000
        assert math.hypot(b, b / math.tan(math.radians(s["most"])) + 2 * half) == pytest.approx(circle, rel=0.05)
