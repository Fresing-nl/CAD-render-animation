"""Task 0753 – HELD OUT: joints only a part's NAME can tell, scored against truth written before the names step was tuned.

Written by the task's independent breaker, who did not read the finder (``core/auto_joints.py``, ``auto_contacts.py``,
``auto_names.py``). The models are made here, at test time, by ``tests/names_models.py`` (invented, every part one solid,
drawn as a supplier's file comes: touching, no play): ``names_en`` (English words, catalogue codes), ``names_nlde``
(Dutch and German words) and ``names_control`` (``names_en``'s geometry, every part that is not a fastener named
"Part<n>" / "Teil<n>" / "Onderdeel<n>"). Truth: ``tests/data/auto_joints/names_<model>.json`` – the format of
``test_auto_joints_score.py`` (links by uid, ``either``, joints) plus, per joint, ``needs_name`` (the shapes alone
cannot tell it) and in each note which side moves and why. Run with ``pytest -s`` to see the tables.

What is held (the brief's contract; the TARGETS are the brief's, the worker reports honestly if it falls short):

- the truth itself: every link takes a part, every known turn lies on a round face's own axis (as in the score test);
- ``names_en`` / ``names_nlde``: every known joint found, none wrong (``score`` of the score test). One leniency: a
  proposal that is "wrong kind" or "axis off" for a pair whose right joint WAS found, and that names that joint in its
  ``alternatives`` (or is named in its), counts as an **alternative**, not wrong – the brief asks for both candidates
  side by side where shape and name disagree (0749). A duplicate (same kind, same axis twice) stays wrong: two equal
  candidates are one too many;
- a found joint that ``needs_name`` comes from the name step: ``source == "name"`` and "name" in its ``why``; every
  proposal with ``source == "name"`` says "name" in its ``why``;
- the side that moves is the truth's ``b`` (the frame side of a hinge, the bolted-down ring side of a slewing ring, the
  bracket side of an actuator stay; ``score`` alone does not look at the side);
- the control adds nothing: not one proposal with ``source == "name"``, and its proposals are exactly ``names_en``'s
  proposals whose source is "shape" – same kind, axis within 0.1°, a turn's line within 0.1 mm, the same moving parts
  (parts matched by place, "either" parts left out: a hinge or bearing may go with either side). Why this check: the
  control has the same geometry, so whatever the finder proposes there is what the shapes (and 0751's fastener names,
  kept in both) give; the names step may only ADD proposals beside them (``source="name"``, naming a shape candidate it
  disagrees with in ``alternatives``), never take a shape proposal away or change it unsaid (a shape proposal the names
  decided otherwise only beside a name proposal on the same parts and axis that says what the shapes alone allow);
- the same proposals when the part list is shuffled;
- the stress model (``pccheck/stress_scene.py``), small form (6 joints), scored with
  ``test_auto_joints_score.stress_truth``: none wrong, every joint found but the drawing gaps the worker explained
  (``STRESS_EXPLAINED``: luff, hoist, davit); the full form is ``test_auto_joints.test_stress_model_steady``'s.
"""

from __future__ import annotations

import math
import os
import random
import re
import subprocess
import sys

import numpy as np
import pytest

pytest.importorskip("OCP")

from fresing_render.core import auto_contacts, auto_joints  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import names_models  # noqa: E402
from test_auto_joints_score import (STRESS_EXPLAINED, STRESS_MAKER, WRONG, _quiet_import, link_of, load_truth,  # noqa: E402
                                    part_links, score, stress_missed_explained, stress_truth, table)

NAMED = ("names_en", "names_nlde")
CONTROL = "names_control"
ANGLE_SAME = 0.1        # degrees: two proposals on the same axis
OFFSET_SAME = 0.1       # mm: two turns on the same line
STRESS_SMALL_TRUTH = 6  # joints in the --small sheet: 2 doors, crane slew / luff / hoist, davit slew


# ------------------------------------------------------------------------------------------------ the models

@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """model -> its parts (``auto_contacts.Part``), the three models made and imported (Draft) once."""
    root = tmp_path_factory.mktemp("auto_names_held_out")
    steps = names_models.make(str(root))
    out = {}
    for m, step in steps.items():
        folder = str(root / (m + "_cache"))
        _quiet_import(step, folder, "draft")
        out[m] = auto_contacts.from_cache(folder)
    return out


@pytest.fixture(scope="module")
def found(made):
    """model -> (parts, finding, score with alternatives)."""
    cache = {}

    def result(model):
        if model not in cache:
            parts = made[model]
            finding = auto_joints.find(parts)
            cache[model] = (parts, finding, score_named(parts, finding, load_truth(model)))
        return cache[model]
    return result


# ------------------------------------------------------------------------------------------------ scoring helpers

def score_named(parts, finding, truth: dict) -> dict:
    """``score`` of the score test, then: a "wrong kind" / "axis off" row whose proposal and a FOUND proposal of the
    same two links name each other in ``alternatives`` (either way) becomes "alternative" (not wrong)."""
    s = score(parts, finding, truth)
    props = {p.id: p for p in finding.proposals}
    rows = {r["id"]: r for r in s["rows"]}
    for r in s["rows"]:
        if r["status"] not in ("wrong kind", "axis off"):
            continue
        p = props[r["id"]]
        mine = set(getattr(p, "alternatives", ()) or ())
        back = {q.id for q in finding.proposals if r["id"] in (getattr(q, "alternatives", ()) or ())}
        for other in (mine | back):
            o = rows.get(other)
            if o and o["status"] == "found" and {o["a"], o["b"]} == {r["a"], r["b"]}:
                r["status"] = "alternative"
                break
    bad = [r for r in s["rows"] if r["status"] in WRONG]
    s["wrong"] = len(bad)
    s["alternatives"] = sum(1 for r in s["rows"] if r["status"] == "alternative")
    s["wrong_list"] = [x for x in s["wrong_list"] if x.split(" ", 1)[0] in {r["id"] for r in bad}]
    return s


def proposals_text(finding) -> str:
    out = []
    for p in finding.proposals:
        d = np.asarray(p.direction, float)
        o = np.asarray(p.origin, float) * 1000.0
        out.append(f"  {p.id:4s} {p.kind:9s} source={getattr(p, 'source', '?'):5s} o=({o[0]:.1f}, {o[1]:.1f}, {o[2]:.1f})"
                   f" d=({d[0]:.3f}, {d[1]:.3f}, {d[2]:.3f}) moving={len(p.moving)} alt={list(p.alternatives or ())}"
                   f" – {p.why}" + (f" – doubts: {p.doubts}" if p.doubts else ""))
    return "\n".join(out)


def _truth_of(row, truth):
    for t in truth["joints"]:
        if {t["a"], t["b"]} == {row["a"], row["b"]} and t["kind"] == row["kind"]:
            return t
    return None


def _unit(d):
    d = np.asarray(d, float)
    return d / np.linalg.norm(d)


def _angle(d1, d2) -> float:
    return math.degrees(math.acos(min(1.0, abs(float(_unit(d1) @ _unit(d2))))))


def _line_off(o1_m, d, o2_m) -> float:
    w = (np.asarray(o2_m, float) - np.asarray(o1_m, float)) * 1000.0
    d = _unit(d)
    return float(np.linalg.norm(w - (w @ d) * d))


def _same(p, q, map_q=lambda i: i, drop=frozenset()) -> bool:
    """Same kind, axis within ANGLE_SAME, a turn on the same line, the same moving parts (``drop`` left out)."""
    if p.kind != q.kind or _angle(p.direction, q.direction) > ANGLE_SAME:
        return False
    if p.kind == "turn" and _line_off(p.origin, p.direction, q.origin) > OFFSET_SAME:
        return False
    return set(p.moving) - drop == {map_q(i) for i in q.moving} - drop


def _centre(part) -> np.ndarray:
    pts = np.asarray(part.shape.points, float)
    m = np.asarray(part.matrix, float)
    w = pts @ m[:3, :3].T + m[:3, 3]
    return (w.min(axis=0) + w.max(axis=0)) / 2.0


# ------------------------------------------------------------------------------------------------ the truth itself

def test_models_are_small_and_one_solid(tmp_path):
    """The maker writes all three (``write_step`` refuses a part of more than one solid); each under 60 parts; the
    control is the English model part for part."""
    from fresing_render.demo_model import geom as g
    counts = {m: g.count_parts(names_models.build(m)) for m in names_models.MODELS}
    print("\n" + ", ".join(f"{m} {n} parts" for m, n in counts.items()))
    assert all(n < 60 for n in counts.values()), counts
    assert counts["names_control"] == counts["names_en"]
    names_models.make(str(tmp_path))
    assert all(os.path.getsize(tmp_path / (m + ".step")) > 0 for m in names_models.MODELS)


@pytest.mark.parametrize("model", NAMED + (CONTROL,))
def test_truth_reads_and_matches_the_model(model, made):
    """No finder needed: every link takes parts, the either pattern takes parts, every joint names links that exist,
    and every known TURN lies on a round face's own axis of a part on one of its sides (or an either part) within 0.1°
    and 0.1 mm."""
    t = load_truth(model)
    assert t["model"] == model and t.get("held_out") is True
    parts = made[model]
    plink = part_links(parts, t)
    raw = [link_of(p.key, t["links"]) for p in parts]
    for name in t["links"]:
        assert plink.count(name) > 0, f"{model}: link {name} takes no part ({t['links'][name]})"
    assert plink.count("base") > 0 and plink.count("either") > 0
    names = set(t["links"]) | {"base"}
    for j in t["joints"]:
        assert j["a"] in names and j["b"] in names and j["a"] != j["b"], j
        assert j["kind"] in ("slide", "turn") and isinstance(j["needs_name"], bool), j
        assert abs(np.linalg.norm(np.array(j["direction"])) - 1.0) < 1e-6, j
    assert len({(j["a"], j["b"]) for j in t["joints"]}) == len(t["joints"])
    for j in t["joints"]:
        if j["kind"] != "turn":
            continue
        best = math.inf
        for i, p in enumerate(parts):
            if raw[i] not in (j["a"], j["b"]) and plink[i] != "either":
                continue
            if p.shape.axes is None or len(p.shape.axes) == 0:
                continue
            m = np.asarray(p.matrix, float)
            for row in np.asarray(p.shape.axes, float).reshape(-1, 7):
                o = (m[:3, :3] @ row[:3] + m[:3, 3]) * 1000.0
                if _angle(m[:3, :3] @ row[3:6], j["d"]) <= ANGLE_SAME:
                    w = o - j["o"]
                    best = min(best, float(np.linalg.norm(w - (w @ j["d"]) * j["d"])))
        assert best <= OFFSET_SAME, f"{model}: no round face on the axis of {j['a']}–{j['b']} ({j['note'][:60]})"


def test_control_is_the_english_model_part_for_part(made):
    """Every control part has an English twin at the same place with the same points (the control check pairs them)."""
    en, co = made["names_en"], made[CONTROL]
    assert len(en) == len(co)
    twin = _twins(en, co)
    assert sorted(twin.values()) == list(range(len(en)))


def _twins(en, co) -> dict:
    """control part index -> names_en part index (same place, same number of points)."""
    cen = np.array([_centre(p) for p in en])
    out = {}
    for i, p in enumerate(co):
        d = np.linalg.norm(cen - _centre(p), axis=1)
        for j in np.argsort(d):
            if d[j] > 0.01:          # metres: 10 mm – no twin
                break
            if len(en[j].shape.points) == len(p.shape.points) and j not in out.values():
                out[i] = int(j)
                break
    return out


# ------------------------------------------------------------------------------------------------ HELD OUT: the score

@pytest.mark.parametrize("model", NAMED)
def test_names_held_out_score(model, found):
    """TARGET: every known joint found, none wrong (alternatives named as such are not wrong)."""
    parts, finding, s = found(model)
    text = table([s]) + f"\n  alternatives: {s['alternatives']}\n" + proposals_text(finding)
    print(f"\nHELD OUT {model}\n" + text)
    assert s["truth"] == len(load_truth(model)["joints"])
    assert s["found"] == s["truth"] and s["wrong"] == 0, text


@pytest.mark.parametrize("model", NAMED)
def test_name_joints_say_they_come_from_a_name(model, found):
    """A found joint the shapes cannot tell (``needs_name``) is a name proposal and says so; every name proposal says
    "name" in its why."""
    parts, finding, s = found(model)
    truth = load_truth(model)
    props = {p.id: p for p in finding.proposals}
    bad = []
    for p in finding.proposals:
        if getattr(p, "source", "shape") == "name" and "name" not in (p.why or "").lower():
            bad.append(f"{p.id}: source name, why without 'name': {p.why}")
    for r in s["rows"]:
        if r["status"] != "found":
            continue
        t = _truth_of(r, truth)
        if t and t["needs_name"]:
            p = props[r["id"]]
            if getattr(p, "source", "shape") != "name" or "name" not in (p.why or "").lower():
                bad.append(f"{r['id']} ({t['b']}): source {getattr(p, 'source', '?')!r}, why: {p.why}")
    assert not bad, "\n".join(bad)


@pytest.mark.parametrize("model", NAMED)
def test_the_right_side_moves(model, found):
    """For every found joint the moving body is the truth's ``b`` side (the leaf, not the frame; the top, not the
    pedestal ...) – the score itself is blind to the side."""
    parts, finding, s = found(model)
    truth = load_truth(model)
    bad = [f"{r['id']}: moves {r['a']}, should move {_truth_of(r, truth)['b']} – {r['why']}"
           for r in s["rows"] if r["status"] == "found" and r["a"] != _truth_of(r, truth)["b"]]
    assert not bad, "\n".join(bad)


# ------------------------------------------------------------------------------------------------ the control

def test_meaningless_names_add_nothing(found, made):
    """The control (Part / Teil / Onderdeel names): no name proposal, and exactly names_en's shape proposals."""
    en_parts, en, _s = found("names_en")
    co_parts, co, cs = found(CONTROL)
    print("\nCONTROL\n" + table([cs]) + "\n" + proposals_text(co) + "\nnames_en:\n" + proposals_text(en))
    assert not [p.id for p in co.proposals if getattr(p, "source", "shape") == "name"]
    twin = _twins(en_parts, co_parts)
    either = frozenset(i for i, x in enumerate(part_links(en_parts, load_truth("names_en"))) if x == "either")
    en_shape = [p for p in en.joints() if getattr(p, "source", "shape") == "shape"]
    co_j = co.joints()
    # a shape reading the names decided otherwise (a shaft with bearings pressed on, read as a rod and its piston,
    # turns in them by their names) is no loss only when a name proposal moves the same parts and says what the shapes
    # alone let them do (task 0753 worker: "never overrule a sure shape result without saying so")
    en_said = [p for p in en.joints() if getattr(p, "source", "shape") == "name" and "the shapes" in p.doubts]
    said = lambda q: any(({twin.get(i) for i in q.moving} - either) <= set(p.moving)  # noqa: E731
                         and _angle(p.direction, q.direction) <= ANGLE_SAME
                         and _line_off(p.origin, p.direction, q.origin) <= OFFSET_SAME for p in en_said)
    missing = [q.id for q in co_j if not any(_same(p, q, twin.get, either) for p in en_shape) and not said(q)]
    extra = [p.id for p in en_shape if not any(_same(p, q, twin.get, either) for q in co_j)]
    assert not missing and not extra, \
        f"control proposals not among names_en's shape proposals: {missing}; names_en shape proposals the control " \
        f"lacks: {extra}"
    kinds = lambda f, src: sorted(p.kind for p in f.proposals if p.kind in ("cylinder", "mechanism")   # noqa: E731
                                  and getattr(p, "source", "shape") in src)
    assert kinds(co, ("shape", "name")) == kinds(en, ("shape",))


# ------------------------------------------------------------------------------------------------ order

@pytest.mark.parametrize("model", NAMED + (CONTROL,))
def test_shuffled_parts_give_the_same_proposals(model, made, found):
    parts, finding, _s = found(model)
    order = list(range(len(parts)))
    random.Random(753).shuffle(order)
    shuffled = [parts[i] for i in order]
    again = auto_joints.find(shuffled)
    back = lambda i: order[i]          # noqa: E731 – shuffled index -> original index
    a, b = finding.proposals, again.proposals
    assert len(a) == len(b), proposals_text(finding) + "\n--\n" + proposals_text(again)
    for p in a:
        hit = [q for q in b if q.kind == p.kind and getattr(q, "source", "") == getattr(p, "source", "")
               and set(p.moving) == {back(i) for i in q.moving} and set(p.against) == {back(i) for i in q.against}
               and _angle(p.direction, q.direction) < 1e-6
               and np.linalg.norm(np.asarray(p.origin, float) - np.asarray(q.origin, float)) < 1e-6]
        assert len(hit) == 1, f"{model}: {p.id} {p.kind} not once in the shuffled finding\n" + proposals_text(again)


# ------------------------------------------------------------------------------------------------ the stress model

def _stress(tmp_path, small: bool):
    step = str(tmp_path / "stress.step")
    r = subprocess.run([sys.executable, STRESS_MAKER, step] + (["--small"] if small else []),
                       capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-2000:]
    truth = stress_truth(os.path.splitext(step)[0] + ".joints.json")
    folder = str(tmp_path / "cache")
    _quiet_import(step, folder, "draft")
    parts = auto_contacts.from_cache(folder)
    for name, rx in truth["links"].items():
        assert any(re.search(rx, p.key + "#") for p in parts), f"stress: link {name} takes no part ({rx})"
    finding = auto_joints.find(parts)
    s = score(parts, finding, truth)
    return truth, finding, s


def test_stress_small_names(tmp_path):
    """The invented topside, ``--small``: its 6 joints (2 doors on one-solid hinges, the crane's slew on a one-solid
    slewing bearing, luff and hoist, the davit). TARGET: all found but the drawing gaps of ``STRESS_EXPLAINED`` (task
    0753 worker: luff, hoist and davit touch nothing a name could read), none wrong. The full form (4 doors) is checked
    in ``test_auto_joints.test_stress_model_steady``, which makes it anyway."""
    truth, finding, s = _stress(tmp_path, small=True)
    text = table([s]) + "\n  times: " + ", ".join(f"{k} {v:.2f} s" for k, v in s["times"].items())
    print("\nSTRESS small\n" + text)
    assert len(truth["joints"]) == STRESS_SMALL_TRUTH
    assert s["wrong"] == 0 and not stress_missed_explained(s), text
    assert s["found"] == STRESS_SMALL_TRUTH - len(STRESS_EXPLAINED), text
