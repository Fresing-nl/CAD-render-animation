"""Find joints, part 1 (task 0751): the finder (``core/auto_joints.py``) on hand-made assemblies, the hard cases of
the brief (nothing round, one part, an empty list, copies, mirrored parts, part order, a moved and turned model, a
chosen part), the two lessons of study 0590 (a list looked up again and again; bolts without their rule), the
proposals' fields that tasks 0753 / 0754 read (``tasks/0751/AUTO-JOINTS-API.md``) and the stress model's speed.

The six scored models and the held-out ones are in ``test_auto_joints_score.py``.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import random
import subprocess
import sys

import numpy as np
import pytest

from fresing_render.core import auto_contacts as AC
from fresing_render.core import auto_joints as AJ

from test_auto_contacts import box, place, tube, turn

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


# ------------------------------------------------------------------------------------------------ hand-made assemblies

def turntable(tag="", at=(0.0, 0.0)):
    """A plate, a bearing bush standing on it, a shaft turning in the bush and a disc resting on the shaft (mm)."""
    x, y = at
    return [place(box((-150, -150, -20), (150, 150, 0)), f"{tag}plate", move=(x, y, 0)),
            place(tube(40, 0, 60, r_in=15.05), f"{tag}bush", move=(x, y, 0)),
            place(tube(15, 0, 90), f"{tag}shaft", move=(x, y, 0)),
            place(tube(80, 90, 100), f"{tag}disc", move=(x, y, 0))]


def carriage():
    """A bed, two rails on it and a carriage between the rails with 0.5 mm play each side, on the bed (mm): a slide
    along x. (Without the play it is a block wedged between two others: one body – study 0590.)"""
    return [place(box((-300, -100, -20), (300, 100, 0)), "bed"),
            place(box((-300, -100, 0), (300, -60, 30)), "rail L"),
            place(box((-300, 60, 0), (300, 100, 30)), "rail R"),
            place(box((-50, -59.5, 0), (50, 59.5, 40)), "carriage")]


def bolted(bolt_name):
    """Two discs stacked: the upper one with a clearance hole (Ø11 for M10), the lower one tapped; a screw through
    both, its nut on top (mm). The screw's shank turns in the clearance hole like a shaft in a bore."""
    return [place(tube(60, -20, 0, r_in=5.0), "lower disc"),
            place(tube(60, 0, 20, r_in=5.5), "upper disc"),
            place(tube(5, -20, 28), bolt_name),
            place(tube(8.5, 20, 28, r_in=5), "ISO 4032 M10" if bolt_name.startswith("ISO") else "collar")]


def summary(f: AJ.Finding):
    """Each proposal as (kind, moving keys, against keys, rides_on, axis rounded to 0.1 mm / 1e-4)."""
    out = []
    for p in f.proposals:
        mv = tuple(sorted(f.parts[i].key for i in p.moving))
        ag = tuple(sorted(f.parts[i].key for i in p.against))
        out.append((p.kind, mv, ag, p.rides_on))
    return sorted(out)


def joint(f: AJ.Finding, moving_key: str):
    hits = [p for p in f.joints() if moving_key in {f.parts[i].key for i in p.moving}]
    assert len(hits) == 1, summary(f)
    return hits[0]


def on_line(p, o_mm, d):
    """The proposal's axis is the line through ``o_mm`` (mm) along ``d``: within 0.1 mm and 0.1°."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    ang = np.degrees(np.arccos(min(1.0, abs(float(np.dot(p.direction, d))))))
    off = np.asarray(p.origin) * 1000 - np.asarray(o_mm, float)
    dist = np.linalg.norm(off - np.dot(off, d) * d)
    return ang < 0.1 and dist < 0.1


# ------------------------------------------------------------------------------------------------ what it finds

def test_a_shaft_in_its_bush_turns():
    f = AJ.find(turntable())
    assert [p.kind for p in f.proposals] == ["turn"]
    p = f.proposals[0]
    assert {f.parts[i].key for i in p.moving} == {"shaft", "disc"}         # the disc rides on the shaft
    assert {f.parts[i].key for i in p.against} == {"plate", "bush"}        # the bush rests on the plate
    assert on_line(p, (0, 0, 0), (0, 0, 1))
    assert np.allclose(p.direction, [0, 0, 1])                             # one sense for every model: largest +
    # its parts are named "shaft" and "bush": the names agree with the shapes and say so (task 0753)
    assert p.id == "J1" and p.rides_on == "" and p.source == "name" and "the shapes say so too" in p.why


def test_a_carriage_between_rails_slides():
    f = AJ.find(carriage())
    assert [p.kind for p in f.proposals] == ["slide"]
    p = f.proposals[0]
    assert {f.parts[i].key for i in p.moving} == {"carriage"}
    assert np.allclose(np.abs(p.direction), [1, 0, 0])


def test_resting_plates_are_one_body():
    parts = [place(box((0, 0, 0), (200, 200, 10)), "plate"), place(box((20, 20, 10), (180, 180, 20)), "cover"),
             place(box((40, 40, 20), (60, 60, 50)), "block")]
    f = AJ.find(parts)
    assert f.proposals == [] and len(f.bodies) == 1


def test_lesson_bolts_in_clearance_holes_are_no_joint():
    """Study 0590: without the bolt rules every bolt in a clearance hole was a turn – 156 wrong joints."""
    named = AJ.find(bolted("ISO 4017 M10x50"))
    assert named.proposals == [] and len(named.bodies) == 1
    unnamed = AJ.find(bolted("shaft"))                                     # the same shape, a name that is no bolt
    assert [p.kind for p in unnamed.proposals] == ["turn"]


def test_rides_on_names_the_joint_below():
    parts = turntable() + [place(tube(5, 100, 140, at=(67.5, 0)), "spindle"),
                           place(tube(12, 105, 125, r_in=5.03, at=(67.5, 0)), "wheel")]
    f = AJ.find(parts)
    turns = f.joints()
    assert [p.kind for p in turns] == ["turn", "turn"], summary(f)
    a, b = turns
    assert a.rides_on == "" and b.rides_on == a.id                         # the wheel's joint rides on the disc's
    assert {f.parts[i].key for i in a.moving} >= {"shaft", "disc", "spindle", "wheel"}
    assert {f.parts[i].key for i in b.moving} == {"wheel"}
    assert on_line(b, (67.5, 0, 0), (0, 0, 1))


# ------------------------------------------------------------------------------------------------ no error

def test_an_empty_list_one_part_and_empty_parts():
    f = AJ.find([])
    assert f.proposals == [] and f.bodies == [] and f.contacts == []
    one = AJ.find([place(box((0, 0, 0), (10, 10, 10)), "alone")])
    assert one.proposals == [] and len(one.bodies) == 1
    empty = AC.Shape(np.zeros((0, 3)), np.zeros((0, 3), np.int64))
    f = AJ.find([place(empty, "nothing")] + turntable())
    assert [p.kind for p in f.proposals] == ["turn"]
    assert all(f.parts[i].key != "nothing" for b in f.bodies for i in b.parts)


def test_parts_with_no_round_faces():
    f = AJ.find([place(box((0, 0, 0), (100, 100, 10)), f"b{k}", move=(0, 0, 10 * k)) for k in range(5)])
    assert f.proposals == [] and len(f.bodies) == 1


def test_a_pressed_bearing_is_no_error():
    """A bearing ring drawn 0.04 mm into its housing: a touching contact. Which of its two fits turns, the shape
    cannot tell (names, 0753): every proposal is a turn on the shaft's axis."""
    parts = [place(box((-100, -100, -20), (100, 100, 0)), "base"), place(tube(60, 0, 40, r_in=30), "housing"),
             place(tube(30.04, 0, 40, r_in=15.02), "bearing ring"), place(tube(15, 5, 80), "shaft")]
    f = AJ.find(parts)
    assert f.proposals and all(p.kind == "turn" and on_line(p, (0, 0, 0), (0, 0, 1)) for p in f.proposals)
    assert any("shaft" in {f.parts[i].key for i in p.moving} for p in f.proposals)
    assert any(c.kind == "round" and c.touching for c in f.contacts)


def test_parts_that_overlap_deeply_are_no_error():
    parts = [place(box((0, 0, 0), (100, 100, 100)), "a"), place(box((50, 50, 50), (150, 150, 150)), "b"),
             place(tube(20, -50, 200, at=(50, 50)), "c")]
    f = AJ.find(parts)
    assert isinstance(f.proposals, list) and len(f.notes) >= 0


def test_copies_give_one_joint_each():
    f = AJ.find(turntable("A ") + turntable("B ", at=(400, 0)))
    turns = f.joints()
    assert len(turns) == 2
    assert {tuple(np.round(p.origin[:2] * 1000, 3)) for p in turns} == {(0.0, 0.0), (400.0, 0.0)}


def test_a_mirrored_copy_gives_the_mirrored_joint():
    mirror = np.diag([-1.0, 1.0, 1.0, 1.0])
    mirror[0, 3] = 0.400                                                   # x -> 400 - x
    parts = turntable("A ", at=(100, 0)) + [AC.Part("B" + p.key[1:], p.name, p.shape, mirror @ p.matrix)
                                             for p in turntable("A ", at=(100, 0))]
    f = AJ.find(parts)
    turns = f.joints()
    assert len(turns) == 2
    assert all(on_line(p, (x, 0, 0), (0, 0, 1)) for p, x in zip(sorted(turns, key=lambda p: p.origin[0]), (100, 300)))
    sl = AJ.find(carriage())
    msl = AJ.find([AC.Part(p.key, p.name, p.shape, np.diag([1.0, -1.0, 1.0, 1.0]) @ p.matrix) for p in carriage()])
    assert summary(sl) == summary(msl)


# ------------------------------------------------------------------------------------------------ the same answer

def _model():
    return turntable("A ") + turntable("B ", at=(400, 0)) + [
        place(tube(5, 100, 140, at=(67.5, 0)), "A spindle"),
        place(tube(12, 105, 125, r_in=5.03, at=(67.5, 0)), "A wheel")] + [
        AC.Part("C " + p.key, p.name, p.shape, turn((0, 0, 1), 0, (0, 0, 0)) @ p.matrix @ np.eye(4)) for p in []] + [
        place(p.shape, "S " + p.key, move=(0, 400, 0), M=p.matrix) for p in carriage()]


def test_the_part_order_changes_nothing():
    base = AJ.find(_model())
    for seed in (1, 2, 3):
        parts = _model()
        random.Random(seed).shuffle(parts)
        f = AJ.find(parts)
        assert summary(f) == summary(base)
        assert [p.id for p in f.proposals] == [p.id for p in base.proposals]


def test_a_moved_and_turned_model_gives_the_same_joints():
    base = AJ.find(_model())
    M = turn((1, 1, 2), 33, about=(100, 50, 0))
    M[:3, 3] += [2.5, -40.0, 7.0]
    f = AJ.find([AC.Part(p.key, p.name, p.shape, M @ p.matrix) for p in _model()])
    assert summary(f) == summary(base)
    for p, q in zip(base.proposals, f.proposals):
        d = M[:3, :3] @ p.direction
        assert abs(abs(float(np.dot(d, q.direction))) - 1.0) < 1e-9
        if p.kind == "turn":
            off = (M[:3, :3] @ p.origin + M[:3, 3]) - q.origin
            assert np.linalg.norm(off - np.dot(off, q.direction) * q.direction) < 1e-7


def test_only_the_chosen_parts_and_what_they_touch():
    parts = _model()
    keys = [p.key for p in parts]
    f = AJ.find(parts, chosen=[keys.index("B shaft")])
    assert f.chosen == (keys.index("B shaft"),)
    assert [p.kind for p in f.proposals] == ["turn"]
    assert {f.parts[i].key for i in f.proposals[0].moving} == {"B shaft", "B disc"}
    seen = {f.parts[i].key for b in f.bodies for i in b.parts}
    assert seen <= {"B plate", "B bush", "B shaft", "B disc"} and "A shaft" not in seen
    assert f.parts is parts                                                # indices are into the list handed in


# ------------------------------------------------------------------------------------------------ lesson: the work

def test_lesson_work_grows_with_the_parts_not_their_square(monkeypatch):
    """Study 0590: a list looked up again and again made the finder take 168 s. Count the work instead of timing it:
    each near pair is read once, and what reads pairs again (``motion``) stays a small multiple of the pairs."""
    calls = {"pairs": 0, "motion": 0}
    real_pc, real_m = AC.pair_contacts, AJ.motion

    def pc(*a, **k):
        calls["pairs"] += 1
        return real_pc(*a, **k)

    def mo(*a, **k):
        calls["motion"] += 1
        return real_m(*a, **k)
    monkeypatch.setattr(AC, "pair_contacts", pc)
    monkeypatch.setattr(AJ, "motion", mo)
    counts = {}
    for n in (5, 40):
        calls.update(pairs=0, motion=0)
        parts = []
        for k in range(n):
            parts += turntable(f"{k:03d} ", at=(400 * (k % 8), 400 * (k // 8)))
        f = AJ.find(parts)
        assert len(f.joints()) == n
        lo, hi = AC.boxes(sorted(parts, key=lambda p: p.key))
        counts[n] = (len(AC.near_pairs(lo, hi, AC.NEAR)), calls["pairs"], calls["motion"])
    for n, (pairs, read, mo_) in counts.items():
        assert read == pairs, counts
        assert mo_ <= 6 * pairs + 10, counts
    assert counts[40][2] <= 8 * counts[5][2] * 1.2 + 20, counts                 # 8 x the parts: ~8 x the work


# ------------------------------------------------------------------------------------------------ fields for 0753 / 0754

@pytest.fixture(scope="module")
def made():
    """The scored models with cylinders and mechanisms, imported at Draft and looked at once."""
    pytest.importorskip("OCP")
    from test_auto_joints_score import DATA, _quiet_import, load_truth
    import tempfile
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for model in ("cylinder_a", "linkage_a"):
            folder = os.path.join(tmp, model)
            _quiet_import(os.path.join(DATA, load_truth(model)["step"]), folder, "draft")
            parts = AC.from_cache(folder)
            out[model] = AJ.find(parts)
    return out


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """The test mill and the slider-crank as the import reads them (review 0829c, finding 24)."""
    pytest.importorskip("OCP")
    from test_auto_joints_score import _quiet_import
    data = os.path.join(os.path.dirname(__file__), "data")
    out = {}
    for model in ("mill", "linkage_a", "5axis"):
        folder = str(tmp_path_factory.mktemp(model))
        _quiet_import(os.path.join(data, f"test_{model}.step"), folder, "draft")
        out[model] = AC.from_cache(folder)
    return out


@pytest.mark.parametrize("model, metres, degrees", [
    ("mill", (0, 2, 5, 10, 30, 50), (0,)), ("5axis", (5, 30), (0,)), ("linkage_a", (0, 5), (0, 10, 33, 45, 60, 90))])
def test_the_same_joints_wherever_the_places_are_rounded(drawn, model, metres, degrees):
    """The finder itself, on places as Blender keeps them (32-bit numbers): before, the mill's fixed way covers joined the
    Y slide at 5 m, and the slider-crank lost 2 of its joints at 10°."""
    parts = drawn[model]

    def says(f):
        return [(p.id, p.kind, p.moving, p.against, p.doubts) for p in f.proposals]
    base = says(AJ.find(parts))
    for x in metres:
        for a in degrees:
            M = turn((0, 0, 1), a)
            M[:3, 3] = (x, 0.66 * x, 0.0)
            f = AJ.find([AC.Part(p.key, p.name, p.shape, (M @ p.matrix).astype(np.float32).astype(float)) for p in parts])
            assert says(f) == base, (x, a)


def test_placed_carries_an_answer_along(made):
    """An answer found in the model's own coordinates, put where the model stands = one found there."""
    M = turn((1, 1, 2), 33)
    M[:3, 3] = (2.5, -40.0, 7.0)
    f = made["cylinder_a"]
    g = AJ.placed(f, M)
    for p, q in zip(f.proposals, g.proposals):
        assert np.allclose(M[:3, :3] @ p.origin + M[:3, 3], q.origin) and np.allclose(M[:3, :3] @ p.direction, q.direction)
        assert (p.id, p.moving, p.against, p.why) == (q.id, q.moving, q.against, q.why)
        if p.cylinder is not None:
            for a, b in ((p.cylinder.barrel_pin, q.cylinder.barrel_pin), (p.cylinder.rod_pin, q.cylinder.rod_pin)):
                assert np.allclose(M[:3, :3] @ a[0] + M[:3, 3], b[0]) and np.allclose(M[:3, :3] @ a[1], b[1])
    assert np.allclose(M @ f.parts[3].matrix, g.parts[3].matrix)
    assert np.allclose(M[:3, :3] @ f.contacts[0].point + M[:3, 3], g.contacts[0].point)


def _check_order(f: AJ.Finding):
    ids = [p.id for p in f.proposals]
    assert len(set(ids)) == len(ids)
    for k, p in enumerate(f.proposals):
        if p.rides_on:
            assert p.rides_on in ids[:k], (p.id, p.rides_on)
        assert p.kind in (AJ.SLIDE, AJ.TURN, AJ.CYLINDER, AJ.MECHANISM)
        assert abs(np.linalg.norm(p.direction) - 1.0) < 1e-9
        assert set(p.moving).isdisjoint(p.against)
        if p.part_of:
            owner = f.get(p.part_of)
            assert owner is not None and p.id in owner.members
        for m in p.members:
            assert f.get(m).part_of == p.id


def test_cylinders_say_what_cylinders_create_needs(made):
    f = made["cylinder_a"]
    _check_order(f)
    cyl = [p for p in f.proposals if p.kind == AJ.CYLINDER]
    assert len(cyl) == 3
    for p in cyl:
        c = p.cylinder
        assert c.barrel and c.rod and set(c.barrel).isdisjoint(c.rod)
        for pin in (c.barrel_pin, c.rod_pin):
            o, d = pin
            assert np.shape(o) == (3,) and abs(np.linalg.norm(d) - 1.0) < 1e-9
            assert abs(float(np.dot(d, p.direction))) < 0.01                 # a pin square to the stroke
        assert set(c.barrel_carrier).isdisjoint(c.barrel) and set(c.rod_carrier).isdisjoint(c.rod)
        assert any(f.get(m).kind == AJ.SLIDE for m in p.members)
    assert max(len(p.cylinder.stages) for p in cyl) >= 1                     # the telescopic one


def test_mechanisms_say_what_linkages_create_needs(made):
    f = made["linkage_a"]
    _check_order(f)
    mech = [p for p in f.proposals if p.kind == AJ.MECHANISM]
    kinds = sorted(p.mechanism.kind for p in mech)
    assert AJ.SCISSOR in kinds and AJ.FOURBAR in kinds
    for p in mech:
        m = p.mechanism
        assert m.base and all(link and set(link).isdisjoint(m.base) for link in m.links)
        assert -1 <= m.drive < len(m.links)
        assert m.kind in (AJ.SCISSOR, AJ.FOURBAR, AJ.SLIDER, AJ.OTHER)


# ------------------------------------------------------------------------------------------------ the stress model

# What the search may do on the ~11,000 parts, counted (task 1003): about 1.5 x what it did on 29 Dec 2026. A search
# that looks at all 63 million pairs of parts goes far over.
STRESS_WORK = {"pairs": 40_000,               # pairs of parts whose contacts are worked out (27,010)
               "gaps": 1_000,                 # surface distances of loose parts (615)
               "sweep_values": 160_000_000,   # box values worked on to find the near pairs (104 million)
               "box_values": 1_100_000_000,   # … by the whole search (738 million)
               "steps": 8_500_000}            # loop turns and calls in the app's Python (5.6 million)
# Only against a search many times slower in a way the counts do not see: the 10 s limit this test had read 8.8–11.4 s
# for the same work (the yardstick does not follow a search over this much memory beside other test workers).
STRESS_SECONDS = 30.0

_MEASURE = r"""
import json, sys
sys.path[:0] = [sys.argv[2], sys.argv[3]]
import numpy as np
import steady
from fresing_render.core import auto_contacts as AC, auto_joints as AJ, loose_parts as LP


def rss(key):
    with open("/proc/self/status") as f:
        return next(int(ln.split()[1]) for ln in f if ln.startswith(key)) / 1024.0      # MB


fresh = [AC.from_cache(sys.argv[1]) for _ in range(3)]       # each run reads its faces anew, as the button would
with open("/proc/self/clear_refs", "w") as f:                # the peak so far was the loading: start it again here
    f.write("5")
before = rss("VmRSS:")
AJ.find(fresh[0])
mb = rss("VmHWM:") - before
t, y = steady.best(lambda: AJ.find(fresh[1]), tries=1)

# the work, counted (task 1003): the same on a slow, a fast and a busy machine
work = {"pairs": 0, "gaps": 0, "box_values": 0, "sweep_values": 0, "steps": 0}


class Counted(np.ndarray):
    "The parts' boxes and whatever is worked out from them: every value NumPy works on is counted."

    def __array_ufunc__(self, ufunc, method, *inputs, out=None, **kw):
        args = [x.view(np.ndarray) if isinstance(x, Counted) else x for x in inputs]
        if out is not None:
            kw["out"] = tuple(o.view(np.ndarray) if isinstance(o, Counted) else o for o in out)
        r = getattr(ufunc, method)(*args, **kw)
        work["box_values"] += np.broadcast(*args).size if method == "__call__" else np.size(args[0])
        if out is not None:
            return out[0]
        return r.view(Counted) if isinstance(r, np.ndarray) else r


def counting(key, fn):
    def run(*a, **kw):
        work[key] += 1
        return fn(*a, **kw)
    return run


def sweeping(fn):
    "What of the box values the search for near boxes took."
    def run(*a, **kw):
        was = work["box_values"]
        out = fn(*a, **kw)
        work["sweep_values"] += work["box_values"] - was
        return out
    return run


boxes = AC.boxes
AC.near_pairs = sweeping(AC.near_pairs)
AC.boxes = lambda parts: tuple(a.view(Counted) for a in boxes(parts))
AC.pair_contacts = counting("pairs", AC.pair_contacts)
LP.Near.gap = counting("gaps", LP.Near.gap)

mon = sys.monitoring                                          # every turn of a Python loop and call in the app


def step(code, *_):
    if "fresing_render" not in code.co_filename:
        return mon.DISABLE
    work["steps"] += 1


mon.use_tool_id(mon.PROFILER_ID, "work")
for ev in (mon.events.JUMP, mon.events.PY_START):
    mon.register_callback(mon.PROFILER_ID, ev, step)
mon.set_events(mon.PROFILER_ID, mon.events.JUMP | mon.events.PY_START)
AJ.find(fresh[2])
mon.set_events(mon.PROFILER_ID, 0)
print(json.dumps({"t": t, "y": y, "scaled": steady.scaled(t, y), "mb": mb, "parts": len(fresh[0]), "work": work}))
"""


@pytest.mark.skipif(sys.platform != "linux", reason="memory read with ru_maxrss (kB on Linux)")
def test_stress_model_steady(tmp_path):
    """The invented ~11,000-part topside (made and imported at Draft here, ~3 min): not one wrong joint, the search's
    work within ``STRESS_WORK`` and 300 MB more at most (the peak over what the loaded parts held)."""
    pytest.importorskip("OCP")
    from test_auto_joints_score import (STRESS_EXPLAINED, STRESS_MAKER, score, stress_missed_explained,
                                        stress_truth, table)
    from fresing_render.importer import step_reader
    step = str(tmp_path / "stress.step")
    r = subprocess.run([sys.executable, STRESS_MAKER, step], capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stderr[-2000:]
    folder = str(tmp_path / "cache")
    with contextlib.redirect_stdout(io.StringIO()):            # its progress lines
        step_reader.read_step(step, folder, "draft")
    parts = AC.from_cache(folder)
    assert len(parts) > 10_000
    finding = AJ.find(parts)
    s = score(parts, finding, stress_truth(os.path.splitext(step)[0] + ".joints.json"))
    assert s["wrong"] == 0, table([s])
    # task 0753: the 4 doors (one-solid hinges) and the slew (a one-solid slewing bearing) by their names; the rest
    # are drawing gaps (``STRESS_EXPLAINED``)
    assert s["found"] == s["truth"] - len(STRESS_EXPLAINED) == 5 and not stress_missed_explained(s), table([s])
    r = subprocess.run([sys.executable, "-c", _MEASURE, folder, HERE, ROOT], capture_output=True, text=True,
                       timeout=900)
    assert r.returncode == 0, r.stderr[-2000:]
    m = json.loads(r.stdout.strip().splitlines()[-1])
    print(f"\nstress: {m['parts']} parts, {m['work']}, +{m['mb']:.0f} MB, {m['scaled']:.2f} s on the web machine")
    over = {k: (m["work"][k], top) for k, top in STRESS_WORK.items() if m["work"][k] > top}
    assert not over, (over, m)
    assert m["scaled"] <= STRESS_SECONDS, m
    assert m["mb"] <= 300.0, m
