"""Task 0572 (study): the composite core's cases. Run from the repository root:
``~/venv/bin/python -m pytest -q tasks/0572``  (no Blender; numpy for the 3D page's mixing)."""

import json
import math
import os
import random
import sys
import time

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))          # the repository: fresing_render.core.web3d_lead

import lead_compose as C  # noqa: E402
import lead_motions as L  # noqa: E402
from fresing_render.core import web3d_lead  # noqa: E402

R, LIN = L.Row, "LINEAR"


def crane():
    """An invented truck crane's lead motions (the test crane's kind of joints; metres and radians)."""
    lib = {
        "Outriggers": L.LeadMotion("Outriggers", [R("Outrigger", 0.0, 1.2, 0, 60, LIN),
                                                  R("Jack", 0.0, 0.4, 50, 100, LIN)], 6.0),
        "Boom up": L.LeadMotion("Boom up", [R("Boom luff", 0.0, 0.9, 0, 100, LIN)], 5.0),
        "Boom out": L.LeadMotion("Boom out", [R("Boom extend", 0.0, 6.0, 0, 100, LIN)], 8.0),
        "Slew to work": L.LeadMotion("Slew to work", [R("Slew", 0.0, math.pi / 2, 0, 100, LIN)], 4.0),
    }
    # the owner's example (7 Dec 19:46): M1 0–75 %, M2 25–50 %, M3 75–100 %
    lib["Set up for work"] = L.LeadMotion("Set up for work", [
        C.ChildRow("Outriggers", 0, 75), C.ChildRow("Boom up", 25, 50), C.ChildRow("Slew to work", 75, 100)], 10.0)
    return lib


def close(a, b, tol=1e-9):
    assert set(a) == set(b), (a, b)
    for k in a:
        assert abs(a[k] - b[k]) <= tol, (k, a[k], b[k])


# ---------------------------------------------------------------------------

def test_joint_rows_only_is_todays_values():
    rnd = random.Random(1)
    for _ in range(200):
        rows = [R(rnd.choice("ABC"), rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 100), rnd.uniform(0, 100),
                  rnd.choice(L.EASINGS)) for _ in range(rnd.randint(1, 6))]
        lm = L.LeadMotion("x", rows)
        for p in (0, 3.3, 25, 50, 77.7, 100):
            close(C.values(lm, p, {}), L.values(lm, p), 0)


def test_the_owners_example():
    lib = crane()
    s = lib["Set up for work"]
    v0 = C.values(s, 0, lib)
    close(v0, {"Outrigger": 0, "Jack": 0, "Boom luff": 0, "Slew": 0})
    v = C.values(s, 30, lib)                     # Outriggers at 40 % of its own range, Boom up at 20 %
    close(v, {"Outrigger": 1.2 * 40 / 60, "Jack": 0, "Boom luff": 0.9 * 0.2, "Slew": 0})
    v = C.values(s, 60, lib)                     # Outriggers at 80 %, Boom up done
    close(v, {"Outrigger": 1.2, "Jack": 0.4 * 30 / 50, "Boom luff": 0.9, "Slew": 0})
    v = C.values(s, 87.5, lib)                   # Outriggers done, slew half way
    close(v, {"Outrigger": 1.2, "Jack": 0.4, "Boom luff": 0.9, "Slew": math.pi / 4})
    close(C.values(s, 100, lib), {"Outrigger": 1.2, "Jack": 0.4, "Boom luff": 0.9, "Slew": math.pi / 2})
    assert C.problems(s, lib) == []
    assert C.joints_of(s, lib) == ["Outrigger", "Jack", "Boom luff", "Slew"]


def test_all_at_once_is_every_child_at_the_same_position():
    lib = crane()
    rows = C.all_at_once([C.ChildRow("Outriggers"), C.ChildRow("Boom up"), C.ChildRow("Slew to work")])
    s = L.LeadMotion("All", rows)
    for p in (0, 10, 45, 99, 100):
        want = {}
        for n in ("Outriggers", "Boom up", "Slew to work"):
            want.update(L.values(lib[n], p))
        close(C.values(s, p, lib), want)


def test_one_after_another_equal_and_by_time_and_pause():
    lib = crane()
    rows = [C.ChildRow("Outriggers"), C.ChildRow("Boom up"), C.ChildRow("Slew to work")]
    C.one_after_another(rows, lib, by_time=False)
    assert [(r.start, r.end) for r in rows] == [(0, 33.333), (33.333, 66.667), (66.667, 100)]
    C.one_after_another(rows, lib, by_time=True)              # 6 s, 5 s, 4 s → 40 %, 33.3 %, 26.7 %
    assert [(r.start, r.end) for r in rows] == [(0, 40), (40, 73.333), (73.333, 100)]
    s = L.LeadMotion("S", rows)
    assert C.natural_seconds(s, lib) == pytest.approx(15.0)     # each child at its own pace: 6 + 5 + 4 s
    C.one_after_another(rows, lib, by_time=False, pause=5)
    assert [(r.start, r.end) for r in rows] == [(0, 30), (35, 65), (70, 100)]
    assert C.pauses(L.LeadMotion("P", rows)) == [(30, 35), (65, 70)]
    C.one_after_another(rows, lib, by_time=False, overlap=10)    # as stage_windows' overlap
    assert rows[0].end > rows[1].start


def test_a_child_partly_and_backwards():
    lib = crane()
    part = L.LeadMotion("Boom part", [C.ChildRow("Boom up", 0, 100, 0, 60)])
    close(C.values(part, 100, lib), {"Boom luff": 0.9 * 0.6})
    close(C.values(part, 50, lib), {"Boom luff": 0.9 * 0.3})
    back = L.LeadMotion("Boom down", [C.ChildRow("Boom up", 0, 100, 100, 0)])
    for p in (0, 25, 100):
        close(C.values(back, p, lib), L.values(lib["Boom up"], 100 - p))


def test_overlap_warns_and_the_later_row_has_the_joint():
    lib = crane()
    lib["Boom part"] = L.LeadMotion("Boom part", [R("Boom luff", 0.0, 0.3, 0, 100, LIN)])
    s = L.LeadMotion("Clash", [C.ChildRow("Boom up", 0, 60), C.ChildRow("Boom part", 40, 100)])
    ov = C.overlaps(s, lib)
    assert ov == [("Boom luff", "Boom up", "Boom part", 40, 60)]
    # before 40 %: Boom up; from 40 %: Boom part (rule 2) – so the boom jumps from 0.6 to 0.0
    assert C.values(s, 39.9, lib)["Boom luff"] == pytest.approx(0.9 * 39.9 / 60)
    assert C.values(s, 40, lib)["Boom luff"] == pytest.approx(0.0)
    j = C.jumps(s, lib)
    assert len(j) == 1 and j[0][0] == "Boom luff" and j[0][1] == 40 and j[0][2] == pytest.approx(-0.6, abs=1e-5)
    words = C.problems(s, lib)
    assert any("both move Boom luff between 40 % and 60 %" in w for w in words)
    assert any("Boom luff jumps at 40 %" in w for w in words)


def test_no_overlap_the_joint_holds_its_last_value():
    lib = crane()
    s = L.LeadMotion("Up, wait, down", [C.ChildRow("Boom up", 0, 40), C.ChildRow("Boom up", 60, 100, 100, 0)])
    assert C.overlaps(s, lib) == [] and C.jumps(s, lib) == []
    for p in (40, 50, 59.99):
        assert C.values(s, p, lib)["Boom luff"] == pytest.approx(0.9)     # holds the end of the row that moved it
    assert C.values(s, 80, lib)["Boom luff"] == pytest.approx(0.45)
    assert C.values(s, 100, lib)["Boom luff"] == pytest.approx(0.0)
    assert C.pauses(s) == [(40, 60)]
    # a second row that starts elsewhere than the joint stands: one jump, said where
    s2 = L.LeadMotion("Up then part", [C.ChildRow("Boom up", 0, 40), C.ChildRow("Boom up", 60, 100, 20, 50)])
    j = C.jumps(s2, lib)
    assert [(x[0], x[1]) for x in j] == [("Boom luff", 60)] and j[0][2] == pytest.approx(0.18 - 0.9)


def test_a_joint_row_beside_children():
    lib = crane()
    s = L.LeadMotion("Mixed", [C.ChildRow("Outriggers", 0, 50), R("Hook", 0.0, -3.0, 50, 100, LIN)])
    close(C.values(s, 75, lib), {"Outrigger": 1.2, "Jack": 0.4, "Hook": -1.5})


def test_nesting_two_levels():
    lib = crane()
    lib["Rig up"] = L.LeadMotion("Rig up", [C.ChildRow("Set up for work", 0, 80), C.ChildRow("Boom out", 80, 100)])
    r = lib["Rig up"]
    close(C.values(r, 40, lib), C.values(lib["Set up for work"], 50, lib) | {"Boom extend": 0.0})
    close(C.values(r, 90, lib), C.values(lib["Set up for work"], 100, lib) | {"Boom extend": 3.0})
    assert C.children_of(r, lib) == ["Set up for work", "Outriggers", "Boom up", "Slew to work", "Boom out"]
    assert C.used_in("Boom up", lib) == ["Set up for work", "Rig up"]
    assert C.problems(r, lib) == []


def test_a_loop_is_refused_with_words_and_never_hangs():
    lib = crane()
    why = C.can_hold("Outriggers", "Set up for work", lib)
    assert why == ("“Set up for work” already runs “Outriggers” (Set up for work › Outriggers): "
                   "a lead motion cannot end up running itself.")
    assert C.can_hold("Boom up", "Boom up", lib) == "“Boom up” cannot run itself."
    assert C.can_hold("Boom out", "Set up for work", lib) == ""
    # a file that holds a loop anyway (made by hand): values skip it, nothing hangs
    lib["Outriggers"].rows.append(C.ChildRow("Set up for work", 0, 100))
    v = C.values(lib["Set up for work"], 50, lib)
    assert set(v) == {"Outrigger", "Jack", "Boom luff", "Slew"}


def test_too_deep_is_refused():
    lib = {"L0": L.LeadMotion("L0", [R("J", 0, 1)])}
    for k in range(1, 4):
        lib[f"L{k}"] = L.LeadMotion(f"L{k}", [C.ChildRow(f"L{k-1}")])
    assert C.values(lib["L3"], 50, lib) == {"J": pytest.approx(0.5)}  # four inside each other: still played
    lib["L4"] = L.LeadMotion("L4", [])
    assert C.can_hold("L4", "L3", lib).startswith("Too deep")
    lib["L4"].rows.append(C.ChildRow("L3"))                            # made anyway (by hand): the 5th is skipped
    assert C.values(lib["L4"], 50, lib) == {}


def test_a_missing_child_says_so_and_is_skipped():
    lib = crane()
    s = lib.pop("Set up for work")
    del lib["Boom up"]
    assert C.problems(s, lib)[0] == "“Boom up” is no longer there – pick another lead motion or remove the bar."
    assert "Boom luff" not in C.values(s, 50, lib)


def test_way_back_is_the_same_way_reversed():
    lib = crane()
    s = lib["Set up for work"]
    s.rows[1].easing = "EASE_IN"
    lib["Outriggers"].rows[0].easing = "SMOOTH"
    back = C.way_back(s)
    for p in (0, 12.5, 30, 50, 66, 75, 90, 100):
        close(C.values(back, p, lib), C.values(s, 100 - p, lib), 1e-9)
    j = L.LeadMotion("j", [R("A", 0, 1, 10, 70, "EASE_OUT")])
    for p in (0, 20, 55, 100):
        close(C.values(C.way_back(j), p, {}), L.values(j, 100 - p), 1e-12)


def test_from_recording():
    ev = [(0.0, "Outriggers", 0), (1.0, "Outriggers", 50), (3.0, "Outriggers", 100),
          (3.0, "Boom up", 0), (5.0, "Boom up", 100), (7.0, "Slew to work", 0), (8.0, "Slew to work", 100)]
    rows = C.from_recording(ev)
    assert [(r.child, r.start, r.end, r.child_from, r.child_to) for r in rows] == [
        ("Outriggers", 0, 37.5, 0, 100), ("Boom up", 37.5, 62.5, 0, 100), ("Slew to work", 87.5, 100, 0, 100)]
    assert C.pauses(L.LeadMotion("rec", rows)) == [(62.5, 87.5)]


def test_stops():
    lib = crane()
    s = lib["Set up for work"]
    st = C.stops_at_bar_ends(s, lib)
    assert [(x.name, x.at) for x in st] == [("Start", 0), ("Boom up done", 50), ("Outriggers done", 75), ("End", 100)]
    assert C.stop_at(st, "Outriggers done") == 75
    assert C.seconds_to(s, 0, 75) == pytest.approx(7.5)


# ---------------------------------------------------------------------------
# the 3D page: the same joint values, the same parts' places
# ---------------------------------------------------------------------------

def page_of(lib):
    names = list(lib)
    jids = {}
    for m in lib.values():
        for r in m.rows:
            if not C.is_child(r):
                jids.setdefault(r.joint, len(jids))
    idx = {n: k for k, n in enumerate(names)}
    return names, jids, [C.page_motion(lib[n], jids, idx) for n in names]


def test_the_page_gives_the_apps_values():
    lib = crane()
    lib["Rig up"] = L.LeadMotion("Rig up", [C.ChildRow("Set up for work", 0, 80, 0, 100, "SMOOTH"),
                                            C.ChildRow("Boom out", 70, 100, 100, 20, "EASE_IN")])
    names, jids, motions = page_of(lib)
    inv = {v: k for k, v in jids.items()}
    for k, n in enumerate(names):
        for p in np.linspace(0, 100, 81):
            page = C.page_joint_values(motions, [p if i == k else 0.0 for i in range(len(names))],
                                       [1 if i == k else 0 for i in range(len(names))])
            close({inv[j]: v for j, v in page.items()}, C.values(lib[n], p, lib), 1e-12)


def test_the_page_matches_0310_for_plain_lead_motions():
    lib = crane()
    del lib["Set up for work"]
    _names, _jids, motions = page_of(lib)
    rnd = random.Random(3)
    for _ in range(50):
        pos = [rnd.uniform(0, 100) for _ in motions]
        used = rnd.sample(range(1, len(motions) + 1), len(motions))
        close(C.page_joint_values(motions, pos, used), web3d_lead.joint_values(motions, pos, used), 0)


def test_composite_values_stay_inside_the_childrens_clips():
    """0310's clips per joint run from the lowest to the highest value ANY lead motion gives: a composite's values lie
    inside its children's, so the page needs no new clip and ``clip_time`` never clips."""
    lib = crane()
    plain = [m for m in lib.values() if not any(C.is_child(r) for r in m.rows)]
    rng = web3d_lead.joint_ranges(plain)
    for p in np.linspace(0, 100, 101):
        for j, v in C.values(lib["Set up for work"], p, lib).items():
            assert rng[j][0] - 1e-12 <= v <= rng[j][1] + 1e-12


def _rot_z(a, about=(0.0, 0.0, 0.0)):
    m = np.eye(4)
    c, s = math.cos(a), math.sin(a)
    m[:2, :2] = [[c, -s], [s, c]]
    p = np.array(about)
    m[:3, 3] = p - m[:3, :3] @ p
    return m


def _rot_y(a, about=(0.0, 0.0, 0.0)):
    m = np.eye(4)
    c, s = math.cos(a), math.sin(a)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    p = np.array(about)
    m[:3, 3] = p - m[:3, :3] @ p
    return m


def _move(x, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = [x, y, z]
    return m


def test_the_pages_mixing_shows_the_apps_places():
    """Parts: outrigger beam, turret, boom. Joints: Outrigger (slide x), Slew (turret + boom about z), Boom luff (boom
    about y at the turret's pin – rides on Slew). The page puts each joint's clip together (web3d_lead.mixed); the
    app's places are the kinematic chain at the composite's values. Same to 1e-12 along the whole slider."""
    M0 = np.stack([_move(2.0, 1.0, 0.5), _move(0.0, 0.0, 1.5), _move(3.0, 0.0, 2.5)])
    pin = (0.5, 0.0, 2.0)

    def fk(v):
        o, s, b = v.get("Outrigger", 0.0), v.get("Slew", 0.0), v.get("Boom luff", 0.0)
        return np.stack([_move(o) @ M0[0], _rot_z(s) @ M0[1], _rot_z(s) @ _rot_y(-b, pin) @ M0[2]])

    def clip(j, v):                                   # a joint's clip at value v (the others at rest), NaN = not moved
        out = np.full((3, 4, 4), np.nan)
        if j == "Outrigger":
            out[0] = _move(v) @ M0[0]
        elif j == "Slew":
            out[1], out[2] = _rot_z(v) @ M0[1], _rot_z(v) @ M0[2]
        else:
            out[2] = _rot_y(-v, pin) @ M0[2]
        return out

    lib = crane()
    lib["Outriggers"] = L.LeadMotion("Outriggers", [R("Outrigger", 0.0, 1.2, 0, 100, "SMOOTH")], 6.0)
    names, jids, motions = page_of(lib)
    inv = {v: k for k, v in jids.items()}
    apply = {"Outrigger": 0, "Boom luff": 1, "Slew": 2}       # the carrier (Slew) is applied last
    k = names.index("Set up for work")
    for p in np.linspace(0, 100, 41):
        app = C.values(lib["Set up for work"], p, lib)
        page_v = {inv[j]: v for j, v in C.page_joint_values(motions, [p if i == k else 0 for i in range(len(names))],
                                                            [1 if i == k else 0 for i in range(len(names))]).items()}
        page_v = {j: v for j, v in page_v.items() if j in apply}
        mixed = web3d_lead.mixed(M0, {j: clip(j, v) for j, v in page_v.items()}, apply)
        assert np.abs(mixed - fk(app)).max() < 1e-12


# ---------------------------------------------------------------------------
# for 0573: a master slider over two cranes, events
# ---------------------------------------------------------------------------

def test_sequence_over_two_cranes_and_events():
    a, b = crane(), crane()
    look = C.machines_lib({"Crane 1": a, "Crane 2": b})
    seq = C.Sequence("Tandem lift", [C.ChildRow(("Crane 1", "Boom up"), 0, 60),
                                     C.ChildRow(("Crane 2", "Boom up"), 20, 100, 0, 50),
                                     C.ChildRow(("Crane 2", "Set up for work"), 0, 20)],
                     [C.Event(62.0, "Crane 2 carries"), C.Event(20.0, "Load off the ground")])
    v = C.values(seq, 60, look)
    assert v[("Crane 1", "Boom luff")] == pytest.approx(0.9)
    assert v[("Crane 2", "Boom luff")] == pytest.approx(0.9 * 0.25)   # same joint name, another crane: apart
    assert v[("Crane 2", "Outrigger")] == pytest.approx(1.2)
    # Crane 2's Boom luff is set by two rows: its set-up (0–20 %, ends at 0.9) then Boom up from 0 → a jump, said so
    assert [(j[0], j[1]) for j in C.jumps(seq, look)] == [(("Crane 2", "Boom luff"), 20)]
    assert C.state_at(seq.events, 61) == {"Load off the ground": True}
    assert [e.name for e in C.crossed(seq.events, 10, 70)] == ["Load off the ground", "Crane 2 carries"]
    assert [e.name for e in C.crossed(seq.events, 70, 10)] == ["Crane 2 carries", "Load off the ground"]


# ---------------------------------------------------------------------------
# the drag cost
# ---------------------------------------------------------------------------

def test_drag_cost_10_children_x_10_joints():
    lib = {}
    rows = []
    for c in range(10):
        n = f"Function {c}"
        lib[n] = L.LeadMotion(n, [R(f"J{c}.{j}", 0.0, 1.0 + j, 10 * (j % 3), 100 - 10 * (j % 4), "SMOOTH")
                                  for j in range(10)], 4.0)
        rows.append(C.ChildRow(n))
    C.one_after_another(rows, lib, by_time=False, overlap=10)
    top = L.LeadMotion("Ten", rows)
    lib["Ten"] = top
    nested = L.LeadMotion("Nested", [C.ChildRow("Ten", 0, 50), C.ChildRow("Ten", 50, 100, 100, 0)])
    out = {}
    for label, m in (("10 children x 10 joints", top), ("same, one level deeper", nested)):
        n = 400
        t = time.perf_counter()
        for i in range(n):
            C.values(m, (i * 0.25) % 100, lib)
        ms = (time.perf_counter() - t) / n * 1000
        out[label] = round(ms, 3)
        assert ms < 20, (label, ms)                     # a drag step must stay far below a frame (~16 ms)
    t = time.perf_counter()
    for _ in range(20):
        C.problems(top, lib)
    out["the edit window's checks (problems)"] = round((time.perf_counter() - t) / 20 * 1000, 2)
    with open(os.path.join(HERE, "drag_cost.json"), "w") as f:
        json.dump({"machine": "web session, 4 cores, Python " + sys.version.split()[0], "ms per values()": out}, f,
                  indent=1)
