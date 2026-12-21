"""Task 0751: the joint finder scored against the test models' KNOWN joints.

Written by an agent that did not write the finder (``core/auto_contacts.py``, ``core/auto_joints.py``), from the test
models' makers in ``tools/`` – their constants, docstrings and the joints the app's own test tour / PC check make on
them by hand. The truth lives in ``tests/data/auto_joints/<model>.json``:

- ``links``: name -> a pattern on the part's uid path (``fr_uid``, + "#"); a part belongs to the LAST link that matches
  it, so outer links come first; a part no link takes belongs to "base".
- ``either``: a pattern on the part's NAME – parts that may sit on either side of a joint (pins, rollers, bearings
  between a shaft and its housing, way-cover sections that follow a slide). They count for nothing.
- ``joints``: link a, link b, kind (slide / turn), a point on the axis in mm and the direction. A slide's point is
  only a place on its line of travel (not scored).
- ``cylinders`` / ``mechanisms``: how many the model has (reported, not held).

How a proposal is scored (``score``): every finder body is mapped to the link most of its non-either parts belong to.
A slide or turn proposal (members of cylinders and mechanisms too) joins two bodies -> two links:

- "extra"      – one side is "either" (harmless);
- "wrong"      – both sides are the same link, or no known joint joins the two links;
- "found"      – a known joint with the same two links, the same kind, the axis within ``ANGLE_MATCH`` degrees and
                 (a turn) the proposal's origin within ``OFFSET_MATCH`` mm of the known axis line;
- "duplicate"  – a second hit on a joint already found (counts as wrong);
- "wrong kind" – right links and axis, other kind (counts as wrong; that joint is not found by it);
- "axis off"   – right links, the axis too far off (counts as wrong).

The floor (the brief's "Done when"): over the six scored models together at least ``FOUND_MIN`` found and at most
``WRONG_MAX`` wrong; every found axis within ``ANGLE_EXACT``° and (turns) ``OFFSET_EXACT`` mm; the same found and wrong
at Draft and Normal. Raise the floor numbers when the finder gets better – never lower them to make a run pass.

Held-out models (crane, 4-axis, ATC): their truth was written before the finder was tuned; they are scored ONCE and
the numbers go into the task's report. Their tests only print (run pytest with ``-s`` to see) and check that the
finder runs on them – thresholds come after the first scoring.

The stress model (``pccheck/stress_scene.py --small``, made at test time) is scored against its own joint sheet
(``<stem>.joints.json``): no wrong proposal is allowed.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter

import numpy as np
import pytest

pytest.importorskip("OCP")

from fresing_render.core import auto_contacts, auto_joints  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
TRUTH_DIR = os.path.join(DATA, "auto_joints")
STRESS_MAKER = os.path.join(os.path.dirname(HERE), "fresing_render", "pccheck", "stress_scene.py")
# the stress model's joints the finder cannot see (task 0753), each with why: drawing gaps no name can bridge
STRESS_EXPLAINED = {
    "Boom luff": "the boom foot pin lies wholly inside the solid crane house (no bore drawn round it): nothing says "
                 "which side turns",
    "Hoist": "the hook block hangs 2.5 m under the boom tip with no rope drawn: it touches nothing",
    "Davit slew": "the davit post stands on its base tube's hole, 10 mm clear of the rim: it touches nothing, and no "
                  "bearing or slewing word is in its names",
}


def stress_missed_explained(s) -> list:
    """The stress model's missed joints that are not in ``STRESS_EXPLAINED``."""
    return [m for m in s["missed_list"] if not any(f": {k})" in m for k in STRESS_EXPLAINED)]

SCORED = ("gantry", "mill", "cylinder_a", "linkage_a", "sequence", "sequence_frame")
HELD_OUT = ("crane", "4axis", "atc")          # HELD OUT: scored once, before any tuning (task 0751)

FOUND_MIN = 41          # of the six models' 43 known joints (the brief asks 36; 41 at the end of task 0751, 42 of 0753)
WRONG_MAX = 2           # wrong + wrong kind + axis off + duplicate, the six together (the brief: 5; 2 at the end of 0751,
                        # 1 of 0753: the mill's ball cutter is clamped in its holder by its name)
HELD_OUT_MIN = {"crane": 5, "4axis": 4, "atc": 29}     # found at the end of 0751 (scored once before tuning: the same);
                                                        # the crane's trolley by its name since 0753
ANGLE_MATCH = 3.0       # degrees: a proposal this close to a known axis is about that joint
OFFSET_MATCH = 15.0     # mm: a turn's origin this close to the known axis line
ANGLE_EXACT = 0.1       # degrees: every found joint's axis must be this exact ...
OFFSET_EXACT = 0.1      # mm: ... and a found turn's origin this close to the line

WRONG = ("wrong", "wrong kind", "axis off", "duplicate")


# ------------------------------------------------------------------------------------------------ the truth

def load_truth(model: str) -> dict:
    with open(os.path.join(TRUTH_DIR, model + ".json"), encoding="utf-8") as fh:
        t = json.load(fh)
    for j in t["joints"]:
        d = np.array(j["direction"], float)
        j["d"] = d / np.linalg.norm(d)
        j["o"] = np.array(j["point_mm"], float)
    return t


def link_of(uid: str, links: dict) -> str:
    """The last link (in file order) whose pattern matches the uid + "#"; "base" when none does."""
    got = "base"
    for name, rx in links.items():
        if re.search(rx, uid + "#"):
            got = name
    return got


def part_links(parts, truth: dict) -> list:
    either = re.compile(truth["either"])
    return ["either" if either.search(p.name) else link_of(p.key, truth["links"]) for p in parts]


def stress_truth(sheet_path: str) -> dict:
    """The stress model's own joint sheet as a truth: one link per joint (its parts' uid prefix), its parent = the
    joint whose prefix holds it (else the base)."""
    with open(sheet_path, encoding="utf-8") as fh:
        sheet = json.load(fh)
    specs = []
    for k, j in enumerate(sheet["joints"]):
        specs.append((f"J{k}", j["parts"][0], j))
    links = {name: "^" + re.escape(pref) + "/" for name, pref, _j in sorted(specs, key=lambda s: s[1].count("/"))}
    joints = []
    for name, pref, j in specs:
        parent, depth = "base", -1
        for n2, p2, _j in specs:
            if n2 != name and pref.startswith(p2 + "/") and p2.count("/") > depth:
                parent, depth = n2, p2.count("/")
        d = np.array(j["axis"]["direction"], float)
        joints.append({"a": parent, "b": name, "kind": "turn" if j["type"] == "rotate" else "slide",
                       "point_mm": j["axis"]["point"], "direction": list(d), "note": j["name"],
                       "o": np.array(j["axis"]["point"], float), "d": d / np.linalg.norm(d)})
    return {"model": "stress", "links": links, "either": "^$", "joints": joints, "cylinders": None,
            "mechanisms": None}


# ------------------------------------------------------------------------------------------------ the score

def _majority(links: list) -> str:
    c = Counter(x for x in links if x != "either")
    if not c:
        return "either"
    return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def _line_offset(origin_mm, t) -> float:
    w = np.asarray(origin_mm, float) - t["o"]
    return float(np.linalg.norm(w - (w @ t["d"]) * t["d"]))


def score(parts, finding, truth: dict) -> dict:
    """Found / wrong / missed / extra of ``finding`` against ``truth`` (see the module's docstring)."""
    plink = part_links(parts, truth)
    body_link, wrong_parts, scored_parts = {}, 0, 0
    for b in finding.bodies:
        ls = [plink[i] for i in b.parts]
        best = _majority(ls)
        body_link[b.index] = best
        own = [x for x in ls if x != "either"]
        scored_parts += len(own)
        wrong_parts += sum(1 for x in own if x != best)

    def side(body, members):
        if body is not None and body >= 0 and body in body_link:
            return body_link[body]
        return _majority([plink[i] for i in members])

    T = [dict(j, hit=None) for j in truth["joints"]]
    rows = []
    for p in finding.joints():
        mb, ob = (tuple(p.bodies) + (-1, -1))[:2]
        la, lb = side(mb, p.moving), side(ob, p.against)
        d = np.asarray(p.direction, float)
        d = d / np.linalg.norm(d)
        origin = np.asarray(p.origin, float) * 1000.0          # the finder speaks metres
        row = dict(id=p.id, kind=p.kind, a=la, b=lb, why=p.why, doubts=p.doubts, part_of=p.part_of,
                   status="wrong", angle=None, offset=None)
        rows.append(row)
        if "either" in (la, lb):
            row["status"] = "extra"
            continue
        if la == lb:
            continue
        cands = [t for t in T if {t["a"], t["b"]} == {la, lb}]
        if not cands:
            continue

        def fit(t):
            ang = math.degrees(math.acos(min(1.0, abs(float(d @ t["d"])))))
            off = _line_offset(origin, t) if t["kind"] == "turn" else None
            ok = ang <= ANGLE_MATCH and (off is None or off <= OFFSET_MATCH)
            return ok, ang, off

        same = [(t, *fit(t)) for t in cands if t["kind"] == p.kind]
        same = [s for s in same if s[1]]
        if same:
            free = [s for s in same if s[0]["hit"] != "found"]
            t, _ok, ang, off = min(free or same, key=lambda s: (s[2], s[3] or 0.0))
            row.update(angle=ang, offset=off)
            if free:
                row["status"] = "found"
                t["hit"] = "found"
            else:
                row["status"] = "duplicate"
            continue
        other = [(t, *fit(t)) for t in cands if t["kind"] != p.kind]
        other = [s for s in other if s[1]]
        if other:
            t, _ok, ang, off = other[0]
            row.update(status="wrong kind", angle=ang, offset=off)
            if t["hit"] is None:
                t["hit"] = "wrong kind"
            continue
        t, _ok, ang, off = min(((t, *fit(t)) for t in cands), key=lambda s: s[2])
        row.update(status="axis off", angle=ang, offset=off)

    found_rows = [r for r in rows if r["status"] == "found"]
    kinds = Counter(p.kind for p in finding.proposals)
    return dict(
        model=truth["model"], parts=len(parts), bodies=len(finding.bodies), truth=len(T),
        found=sum(1 for t in T if t["hit"] == "found"),
        wrong=sum(1 for r in rows if r["status"] in WRONG),
        extra=sum(1 for r in rows if r["status"] == "extra"),
        missed=sum(1 for t in T if t["hit"] != "found"),
        angle_max=max([r["angle"] for r in found_rows] or [0.0]),
        offset_max=max([r["offset"] for r in found_rows if r["offset"] is not None] or [0.0]),
        wrong_parts=wrong_parts, scored_parts=scored_parts,
        cylinders=kinds.get("cylinder", 0), cylinders_truth=truth.get("cylinders"),
        mechanisms=kinds.get("mechanism", 0), mechanisms_truth=truth.get("mechanisms"),
        missed_list=[f"{t['a']}–{t['b']} {t['kind']} ({t['note']})" + (" – read as another kind"
                                                                       if t["hit"] == "wrong kind" else "")
                     for t in T if t["hit"] != "found"],
        wrong_list=[f"{r['id']} {r['a']}–{r['b']} {r['kind']}: {r['status']}"
                    + (f" ({r['angle']:.2f}°" + (f", {r['offset']:.1f} mm" if r["offset"] is not None else "") + ")"
                       if r["angle"] is not None else "")
                    + f" – why: {r['why']}" + (f" – doubts: {r['doubts']}" if r["doubts"] else "")
                    for r in rows if r["status"] in WRONG],
        rows=rows, times=dict(getattr(finding, "times", {}) or {}))


def _n(v) -> str:
    return "-" if v is None else str(v)


def table(scores: list) -> str:
    """One row per model, then what was missed and what was wrong (with the finder's own why)."""
    out = [f"{'model':15s} {'parts':>5s} {'bodies':>6s} {'truth':>5s} {'found':>5s} {'wrong':>5s} {'missed':>6s}"
           f" {'extra':>5s} {'angle°':>7s} {'off mm':>7s} {'parts in a wrong body':>22s}  cyl  mech"]
    tot = Counter()
    for s in scores:
        out.append(f"{s['model']:15s} {s['parts']:5d} {s['bodies']:6d} {s['truth']:5d} {s['found']:5d} {s['wrong']:5d}"
                   f" {s['missed']:6d} {s['extra']:5d} {s['angle_max']:7.3f} {s['offset_max']:7.3f}"
                   f" {s['wrong_parts']:>12d} of {s['scored_parts']:<5d}"
                   f"  {s['cylinders']}/{_n(s['cylinders_truth'])}  {s['mechanisms']}/{_n(s['mechanisms_truth'])}")
        for k in ("truth", "found", "wrong", "missed", "extra"):
            tot[k] += s[k]
    if len(scores) > 1:
        out.append(f"{'together':15s} {'':5s} {'':6s} {tot['truth']:5d} {tot['found']:5d} {tot['wrong']:5d}"
                   f" {tot['missed']:6d} {tot['extra']:5d}")
    for s in scores:
        for x in s["missed_list"]:
            out.append(f"  {s['model']}: missed {x}")
        for x in s["wrong_list"]:
            out.append(f"  {s['model']}: WRONG  {x}")
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ the models

def _quiet_import(step: str, folder: str, quality: str):
    with contextlib.redirect_stdout(io.StringIO()):
        step_reader.read_step(step, folder, quality, workers=0)


@pytest.fixture(scope="module")
def imported(tmp_path_factory):
    """parts(model, quality) – the model imported once per quality, read as ``auto_contacts.Part``s."""
    root = tmp_path_factory.mktemp("auto_joints_score")
    cache = {}

    def parts(model: str, quality: str = "draft"):
        key = (model, quality)
        if key not in cache:
            folder = str(root / f"{model}_{quality}")
            _quiet_import(os.path.join(DATA, load_truth(model)["step"]), folder, quality)
            cache[key] = auto_contacts.from_cache(folder)
        return cache[key]
    return parts


@pytest.fixture(scope="module")
def scored(imported):
    """result(model, quality) -> (parts, finding, score)."""
    cache = {}

    def result(model: str, quality: str = "draft"):
        key = (model, quality)
        if key not in cache:
            parts = imported(model, quality)
            finding = auto_joints.find(parts)
            cache[key] = (parts, finding, score(parts, finding, load_truth(model)))
        return cache[key]
    return result


# ------------------------------------------------------------------------------------------------ the truth itself

@pytest.mark.parametrize("model", SCORED + HELD_OUT)
def test_truth_reads_and_matches_the_model(model, imported):
    """No finder needed: every link takes parts, every joint names links that exist, and every known TURN lies on a
    round face's own axis of a part on one of its two sides (the import's ``fr_axes``) within 0.1° and 0.1 mm – the
    truth agrees with the model as imported."""
    t = load_truth(model)
    assert t["model"] == model and os.path.exists(os.path.join(DATA, t["step"]))
    parts = imported(model)
    plink = part_links(parts, t)
    raw = [link_of(p.key, t["links"]) for p in parts]
    counts = Counter(plink)
    print(f"\n{model}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    for name in t["links"]:
        assert any(r == name for r in raw), f"{model}: link {name} takes no part ({t['links'][name]})"
        assert counts.get(name, 0) > 0, f"{model}: link {name} has only 'either' parts"
    if any("base" in (j["a"], j["b"]) for j in t["joints"]):
        assert counts.get("base", 0) > 0, f"{model}: no part is left for the base"
    names = set(t["links"]) | {"base"}
    for j in t["joints"]:
        assert j["a"] in names and j["b"] in names and j["a"] != j["b"], f"{model}: {j}"
        assert j["kind"] in ("slide", "turn"), f"{model}: {j}"
        assert abs(np.linalg.norm(np.array(j["direction"])) - 1.0) < 1e-6, f"{model}: {j}"
    pairs = [(frozenset((j["a"], j["b"])), j["kind"]) for j in t["joints"]]
    assert len(pairs) == len(set(pairs)), f"{model}: a joint is listed twice"
    assert isinstance(t["cylinders"], int) and isinstance(t["mechanisms"], int)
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
                d = m[:3, :3] @ row[3:6]
                d = d / np.linalg.norm(d)
                if math.degrees(math.acos(min(1.0, abs(float(d @ j["d"]))))) <= ANGLE_EXACT:
                    best = min(best, _line_offset(o, j))
        assert best <= OFFSET_EXACT, f"{model}: no round face on the axis of {j['a']}–{j['b']} ({j['note']})"


def test_the_score_itself():
    """The scorer on a hand-made finding (no finder): each status once, metres in, the moving side either way."""
    class P:
        def __init__(self, key, name):
            self.key, self.name = key, name

    parts = [P("M#1/FRAME#1", "FRAME"), P("M#1/A.ASM#1/ARM#1", "ARM"), P("M#1/A.ASM#1/PIN#1", "PIN"),
             P("M#1/S.ASM#1/SLED#1", "SLED"), P("M#1/S.ASM#1/A.ASM#1/X#1", "X")]
    truth = {"model": "toy", "links": {"S": r"/S\.ASM#1/", "A": r"/A\.ASM#1/"}, "either": "^PIN$",
             "joints": [{"a": "base", "b": "A", "kind": "turn", "point_mm": [100, 0, 50], "direction": [0, 1, 0],
                         "note": "arm"},
                        {"a": "base", "b": "S", "kind": "slide", "point_mm": [0, 0, 0], "direction": [1, 0, 0],
                         "note": "sled"}],
             "cylinders": 0, "mechanisms": 0}
    for j in truth["joints"]:
        j["o"], j["d"] = np.array(j["point_mm"], float), np.array(j["direction"], float)
    B = auto_joints.Body
    bodies = [B(0, (0,), 1.0, True), B(1, (1, 2), 1.0), B(2, (3,), 1.0), B(3, (4,), 1.0), B(4, (2,), 1.0)]

    def prop(pid, kind, o, d, mb, ob):
        return auto_joints.Proposal(pid, kind, np.array(o, float), np.array(d, float), bodies[mb].parts,
                                    bodies[ob].parts, bodies=(mb, ob), why="toy")
    finding = auto_joints.Finding(parts, tuple(range(5)), [], bodies, [
        prop("J1", "turn", (0.1, 0.4, 0.05), (0, -1, 0), 1, 0),          # found (along the line, the other sign)
        prop("J2", "turn", (0.1, 0.0, 0.0501), (0, 1, 0), 1, 0),         # duplicate
        prop("J3", "turn", (0.0, 0.0, 0.0), (1, 0, 0), 2, 0),            # sled read as a turn: wrong kind
        prop("J4", "slide", (0.0, 0.0, 0.0), (0, 0, 1), 0, 2),           # axis off
        prop("J5", "turn", (0.0, 0.0, 0.0), (0, 0, 1), 3, 1),            # same link both sides: wrong
        prop("J6", "turn", (0.1, 0.0, 0.05), (0, 1, 0), 4, 1),           # the pin: extra
        prop("J7", "slide", (0.0, 0.0, 0.0), (1, 0, 0), 2, 1),           # no known joint between S and A: wrong
    ])
    s = score(parts, finding, truth)
    assert [r["status"] for r in s["rows"]] == ["found", "duplicate", "wrong kind", "axis off", "wrong", "extra",
                                                "wrong"], table([s])
    assert (s["found"], s["wrong"], s["missed"], s["extra"]) == (1, 5, 1, 1)
    assert s["angle_max"] == 0.0 and s["offset_max"] < 1e-9
    assert s["wrong_parts"] == 0 and s["scored_parts"] == 4      # X (S.ASM/A.ASM) is A, its own body
    assert "sled" in s["missed_list"][0] and "another kind" in s["missed_list"][0]


# ------------------------------------------------------------------------------------------------ the floor

def test_six_models_floor(scored):
    """The brief's floor: ≥ FOUND_MIN found and ≤ WRONG_MAX wrong over the six models, axes exact."""
    scores = [scored(m)[2] for m in SCORED]
    text = table(scores)
    print("\n" + text)
    found = sum(s["found"] for s in scores)
    wrong = sum(s["wrong"] for s in scores)
    assert sum(s["truth"] for s in scores) == 43, "the six models' truth changed: say so in the report"
    assert found >= FOUND_MIN and wrong <= WRONG_MAX, \
        f"found {found} (≥ {FOUND_MIN}), wrong {wrong} (≤ {WRONG_MAX})\n{text}"
    for s in scores:
        assert s["angle_max"] <= ANGLE_EXACT, f"{s['model']}: a found axis is {s['angle_max']:.3f}° off\n{text}"
        assert s["offset_max"] <= OFFSET_EXACT, f"{s['model']}: a found turn is {s['offset_max']:.3f} mm off\n{text}"


@pytest.mark.parametrize("model", SCORED)
def test_draft_and_normal_give_the_same_score(model, scored):
    d, n = scored(model, "draft")[2], scored(model, "normal")[2]
    assert (d["found"], d["wrong"]) == (n["found"], n["wrong"]), \
        f"Draft:\n{table([d])}\nNormal:\n{table([n])}"


# ------------------------------------------------------------------------------------------------ HELD OUT

@pytest.mark.parametrize("model", HELD_OUT)
def test_held_out_model(model, scored):
    """HELD OUT – crane, 4-axis, ATC: their truth was written before any tuning. Scored once for the report
    (``pytest -s -k held_out``); the floor is what the finder found then, with no wrong joint."""
    parts, finding, s = scored(model)
    print("\nHELD OUT\n" + table([s]))
    assert s["truth"] == len(load_truth(model)["joints"])
    assert s["found"] + s["missed"] == s["truth"]
    assert s["found"] >= HELD_OUT_MIN[model] and s["wrong"] == 0, table([s])         # a floor, not a target
    assert all(r["status"] in WRONG + ("found", "extra") for r in s["rows"])


# ------------------------------------------------------------------------------------------------ the stress model

def test_stress_small_no_wrong_joint(tmp_path):
    """The invented topside (``--small``, made here) against its own joint sheet: not one wrong proposal."""
    step = str(tmp_path / "stress.step")
    r = subprocess.run([sys.executable, STRESS_MAKER, step, "--small"], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    truth = stress_truth(os.path.splitext(step)[0] + ".joints.json")
    folder = str(tmp_path / "cache")
    _quiet_import(step, folder, "draft")
    parts = auto_contacts.from_cache(folder)
    for name, rx in truth["links"].items():
        assert any(re.search(rx, p.key + "#") for p in parts), f"stress: link {name} takes no part ({rx})"
    finding = auto_joints.find(parts)
    s = score(parts, finding, truth)
    text = table([s])
    print("\n" + text)
    assert s["wrong"] == 0, text
