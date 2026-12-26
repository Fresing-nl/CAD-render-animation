"""Task 0833e: the ropes of the 12 built-in cranes carry what the plates on their hooks say (finding 14 of review 0829a: the
winch of CC-1600 lifted 26 % of its plate, KB-200's 9 %). The numbers are read from the shipped files and worked out HERE, by
the formula written out and by the makers' own tables (tasks/0833/REEVING.md names each source), never by the app's."""

import json
import math
import os

import pytest

from fresing_render.core import lifting, lifting_path as LP, lifting_reach as LR, lifting_reeve as RV

DATA = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data", "lifting")
NAMES = ("AT-40", "AT-100", "AT-250", "AT-500", "CC-100", "CC-300", "CC-750", "CC-1600", "KB-20", "KB-50", "KB-100", "KB-200")
G = 9.80665
ETA = 0.98                       # a sheave on roller bearings, DIN 15020-1
SAFETY = 4.5                     # ISO 4308-1, M5: breaking force / line pull


def load(name):
    with open(os.path.join(DATA, name, f"{name}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def lifts(pull_t, falls, ropes=1):
    """What a winch pulling ``pull_t`` lifts on ``falls`` falls, t: each fall pulls 2 % less than the one before it, the
    lead sheave takes its 2 % first – summed fall by fall, not the closed formula the app uses."""
    n = falls // ropes
    return ropes * sum(pull_t * ETA ** k for k in range(1, n + 1))


@pytest.mark.parametrize("name", NAMES)
def test_the_rope_carries_what_the_plate_says(name):
    """Red before (13 falls short at the worst: 9 – 54 % of the plate), green after."""
    d = load(name)
    hb, rv = d["hook_blocks"][0], d["reeving"]
    pull = d["limits"]["max_line_pull"]
    can = lifts(pull, hb["falls"], rv.get("ropes", 1))
    assert can >= hb["wll"], (name, can)
    # not far more either: the falls belong to this block
    assert can <= 1.12 * hb["wll"], (name, can)
    # the rope: a compacted rotation-resistant one breaks at 0.86 kN per mm2 of d2 (the makers' tables: REEVING.md)
    breaks = 0.86 * rv["rope_d"] ** 2 / G
    assert breaks / pull >= SAFETY, (name, breaks / pull)
    # and the app's own check says the same as the sum above, to 1 %
    r = lifting.hoist_line_pull(lifting.kg(hb["wll"]), hb["falls"], lifting.kg(pull), k=rv["k"], ropes=rv.get("ropes", 1))
    assert r.status in (lifting.OK, lifting.AMBER) and r.use == pytest.approx(hb["wll"] / can, rel=0.01)


@pytest.mark.parametrize("name, falls, ropes, pull_kn, rope", [
    # (a real crane of that size: its largest block's falls, its line pull in kN, its rope – tasks/0833/REEVING.md)
    ("AT-40", 10, 1, 34, 13), ("AT-500", 27, 1, 126, 25), ("CC-300", 22, 1, 150, 28), ("CC-750", 44, 2, 170, 28),
    ("CC-1600", 52, 2, 316, 40)])
def test_like_a_real_crane_of_that_size(name, falls, ropes, pull_kn, rope):
    """Falls per rope, line pull and rope within reach of the real crane's (the plates are not the same to the ton)."""
    d = load(name)
    hb, rv = d["hook_blocks"][0], d["reeving"]
    assert abs(hb["falls"] / rv.get("ropes", 1) - falls / ropes) <= 4
    assert 0.75 <= d["limits"]["max_line_pull"] * G / pull_kn <= 1.35
    assert 0.9 <= rv["rope_d"] / rope <= 1.3


def test_the_app_never_gives_more_falls_than_exist():
    """One rope runs in 26 falls at the most, a loader crane's in 4; two ropes have half each."""
    for n in NAMES:
        d = load(n)
        f, k = d["hook_blocks"][0]["falls"], d["reeving"].get("ropes", 1)
        assert f % k == 0 and f // k <= (4 if n.startswith("KB") else 26), n
        assert f % (2 * k) == 0                                       # every dead end on the head


def test_two_ropes_are_each_others_mirror():
    d = load("CC-1600")
    rv = RV.from_data(d["reeving"], d["hook_blocks"][0]["falls"])
    a, b = (RV.path(rv, (-1.0, 0, -2.0), (1.0, 0, 2.0), rope=k) for k in (0, 1))
    assert len(a) == len(b) and rv.ropes == 2 and rv.falls == 26
    assert RV.falls_of(a) == RV.falls_of(b) == 26
    for (fa, p), (fb, q) in zip(a, b):
        assert fa == fb and p[0] == pytest.approx(q[0]) and p[2] == pytest.approx(q[2]) and p[1] == pytest.approx(-q[1])
    # no two ropes in one groove
    ys = [round(float(y), 6) for f, y, _r in RV.sheave_list(rv) if f == "head"]
    assert len(set(ys)) == len(ys) == 26


# ---------------------------------------------------------------------------------------------------------------------
# loader cranes: the hook without rope

def fixed_rig(d):
    h = d["hook_blocks"][1]["hoist"]
    d = json.loads(json.dumps(d))
    for j in d["rig"]["joints"]:
        if j["name"] == "Hoist":
            j["limits"] = [h, h]
    return LR.Rig(d), h


@pytest.mark.parametrize("name", [n for n in NAMES if n.startswith("KB")])
def test_loader_crane_hooks(name):
    d = load(name)
    rope, fixed = d["hook_blocks"]
    most = max(t for c in d["charts"] for t in c["capacity"] if t)
    assert fixed["name"] == "fixed" and fixed["falls"] == 0 and fixed["wll"] >= most - 1e-9        # it carries the chart's largest
    assert rope["wll"] < most and rope["falls"] in (1, 2, 4)


def test_the_path_with_the_fixed_hook_moves_the_boom_not_the_rope():
    d = load("KB-200")
    rig, h = fixed_rig(d)
    a = LR.hook_to(rig, (0.0, 10000.0, 2500.0), {})
    assert a.ok, a.reason
    now = dict(a.values)
    pr = LP.propose(rig, d, now, (9000.0, 8000.0, 2600.0), 1000.0)
    assert pr.ok and pr.steps, pr.reason
    top = 0.0
    for st in pr.steps:
        assert "Hoist" not in st.values or st.values["Hoist"] == pytest.approx(h)
        now.update(st.values)
        top = max(top, float(rig.hook(now)[2]))
    assert abs(rig.hook(now)[0] - 9000) < 2 and abs(rig.hook(now)[1] - 8000) < 2 and abs(rig.hook(now)[2] - 2600) < 2
    assert top > 2600 + 95                                            # it went over, clear
    assert any("no rope" in n for n in pr.notes)


def test_too_close_for_the_fixed_hook_says_how_far_out():
    d = load("KB-200")
    a = LR.hook_to(fixed_rig(d)[0], (0.0, 3000.0, 2500.0), {})
    assert not a.ok and "fixed to the boom's end" in a.reason and "from the slew axis" in a.reason and "rope" not in a.reason
    far = float(a.reason.split("It gets there ")[1].split(" m")[0])
    assert LR.hook_to(fixed_rig(d)[0], (0.0, (far + 0.6) * 1000.0, 2500.0), {}).ok


def test_drum_holds_the_rope():
    """The drum's table on every class: all the rope of the whole hoist way winds on, and off again at a sensible radius."""
    for n in NAMES:
        d = load(n)
        rv = RV.from_data(d["reeving"], d["hook_blocks"][0]["falls"])
        hoist = next(j for j in d["rig"]["joints"] if j["name"] == "Hoist")["limits"][1] / 1000.0
        t = RV.drum_table(rv, hoist)
        assert t.layers <= 24, (n, t.layers)
        assert t.outside.max() < 3.2 * rv.drum_r, (n, float(t.outside.max()), rv.drum_r)
        turn = float(t.angle[-1] - t.angle[0]) / (2 * math.pi)
        mean = rv.falls * hoist / (2 * math.pi * turn)                # the mean radius the rope came off at
        assert rv.drum_r < mean < t.outside.max() + rv.rope_d, n
