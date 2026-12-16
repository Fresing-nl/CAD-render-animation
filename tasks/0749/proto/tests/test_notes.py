"""Study 0749 piece C – the proofs for film notes (brief: Part C; DESIGN.md sections 7 and 8).

Run: ~/venv/bin/python -m pytest tasks/0749/proto/tests/test_notes.py -q -p no:cacheprovider
Every number it writes (tasks/0749/results/c_*.json) was measured on the machine it ran on (the brief's runs: a
4-core web machine, Blender 5.2.3 as a Python module, no graphics card) – except c_clicks.json, which is an estimate.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(PROTO, "..", "..", ".."))
RESULTS = os.path.join(REPO, "tasks", "0749", "results")

import notes_bpy as NB  # noqa: E402
import planted  # noqa: E402
import projects  # noqa: E402
import things_bpy as TB  # noqa: E402
from review import notes as N  # noqa: E402
from review import store as S  # noqa: E402

ME = {"id": "w-5b21c0de", "name": "Sebastian"}             # the project's owner
JAN = {"id": "w-77aa01bc", "name": "Jan"}                  # a colleague with the app
FILM = "Review film"
B1, B3, B2, B4, B5 = ("The boom goes up", "The cover turns X-ray", "The trolley runs out",
                      "The boom comes down a little", "The trolley comes back")
# the film as typed (seconds):  B1 1.0–4.0 · B3 4.0–5.5 · B2 4.0–7.0 (with B3) · pause · B4 8.5–10.5 · B5 10.5–13.0 · end 14.5
BOLT = "ISO 4017 M30 x 120 - 8.8 HDG"

# The 20 notes – THE TRUTH IS WRITTEN HERE FIRST, by hand, before any code runs:
#   (text, t0, t1, the part clicked (name, where its middle is in x, y) or None,
#    truth of the moment [of its end for a stretch], truth things, links added by hand)
#   a moment's truth: ("in", step, share of the step) · ("pause", step before, step after, share of the pause) ·
#                     ("before", first step, share of the lead-in) · ("after", last step, seconds after it) · ("end",)
NOTES = [
    ("The boom starts with a jerk", 2.5, None, ("BOOM", None), ("in", B1, 0.5), None,
     [("part", "BOOM"), ("joint", "Boom"), ("step", B1)], []),
    ("The cylinder's rod looks too thin here", 1.3, None, ("HYDRAULIC CYLINDER.ROD", None), ("in", B1, 0.1), None,
     [("part", "HYDRAULIC CYLINDER.ROD"), ("cylinder", "Luffing cylinder"), ("joint", "Boom"), ("step", B1)], []),
    ("Slow this down at the end", 3.7, None, None, ("in", B1, 0.9), None, [("step", B1)], []),
    ("The trolley should not start before the boom stands still", 5.0, None, ("TROLLEY", None),
     ("in", B2, 1 / 3), None, [("part", "TROLLEY"), ("joint", "Trolley"), ("step", B2)], []),
    ("The cover fades too early", 4.6, None, ("COVER", None), ("in", B3, 0.4), None,
     [("part", "COVER"), ("step", B3)], []),
    ("This wheel does not turn", 6.5, None, ("WHEEL", (3.65, 1.06)), ("in", B2, 5 / 6), None,
     [("part", "WHEEL"), ("joint", "Trolley"), ("step", B2)], []),
    ("From here to here it is too busy", 3.0, 5.0, ("BOOM", None), ("in", B1, 2 / 3), ("in", B2, 1 / 3),
     [("part", "BOOM"), ("joint", "Boom"), ("step", B1), ("step", B2)], []),
    ("One long move would be nicer", 6.0, 9.0, None, ("in", B2, 2 / 3), ("in", B4, 0.25),
     [("step", B2), ("step", B4)], []),
    ("This pause is too long", 7.75, None, None, ("pause", B2, B4, 0.5), None, [], []),
    ("The trolley stands crooked while it waits", 7.2, None, ("TROLLEY", None), ("pause", B2, B4, 0.2 / 1.5), None,
     [("part", "TROLLEY"), ("joint", "Trolley")], []),
    ("Start with the title a little longer", 0.4, None, None, ("before", B1, 0.4), None, [], []),
    ("The pedestal is too dark in the first picture", 0.5, None, ("PEDESTAL", None), ("before", B1, 0.5), None,
     [("part", "PEDESTAL")], []),
    ("Hold the last picture longer", 14.5, None, None, ("end",), None, [], []),
    ("The boom should end level", 14.0, None, ("BOOM", None), ("after", B5, 1.0), None,
     [("part", "BOOM"), ("joint", "Boom")], []),
    ("Coming down, use the lead motion's speed", 9.5, None, ("BOOM", None), ("in", B4, 0.5), None,
     [("part", "BOOM"), ("joint", "Boom"), ("step", B4), ("lead", "Boom up")], [("lead", "Boom up")]),
    ("The camera is too far away here", 10.0, None, None, ("in", B4, 0.75), None,
     [("step", B4), ("camera", "Three-quarter view")], []),
    ("The label hides the trolley", 11.75, None, ("TROLLEY", None), ("in", B5, 0.5), None,
     [("part", "TROLLEY"), ("joint", "Trolley"), ("step", B5), ("label", "Trolley")], []),
    ("This bolt is the wrong length", 12.5, None, (BOLT, (0.25, 0.25)), ("in", B5, 0.8), None,
     [("part", BOLT)], []),
    ("This bolt sticks out", 12.0, None, (BOLT, (4.75, 2.75)), ("in", B5, 0.6), None, [("part", BOLT)], []),
    ("Fade the cover here instead", 2.0, None, ("COVER", None), ("in", B1, 1 / 3), None,
     [("part", "COVER"), ("function", "animation.fade")], [("function", "animation.fade")]),
]
JOINT_MOVES = {"Boom": "BOOM.ASM", "Trolley": "TROLLEY.ASM"}     # a joint is the joint that moves this sub-assembly


def _app():
    import bpy
    from fresing_render.blender import animation, build, joints, tour
    return bpy, animation, build, joints, tour


def _save(name: str, data) -> None:
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, name), "w", encoding="utf-8") as fh:
        if isinstance(data, str):
            fh.write(data)
        else:
            json.dump(data, fh, indent=1, ensure_ascii=False)
            fh.write("\n")


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ------------------------------------------------------------------------------------------------ the scene's truth

def _middle(ob):
    from mathutils import Vector
    return ob.matrix_world @ (sum((Vector(c) for c in ob.bound_box), Vector()) / 8.0)


def _find_part(scene, name: str, near=None):
    obs = [o for o in scene.objects if o.get("fr_name") == name and o.get("fr_uid") and o.type == "MESH"]
    if near is None:
        assert len(obs) == 1, (name, len(obs))
        return obs[0]
    best = min(obs, key=lambda o: (_middle(o).x - near[0]) ** 2 + (_middle(o).y - near[1]) ** 2)
    m = _middle(best)
    assert abs(m.x - near[0]) < 0.02 and abs(m.y - near[1]) < 0.02, (name, near, tuple(m))
    return best


def _truth_part(scene, name: str, pos):
    """The part that stood at ``pos`` at the start, found without any of the prototype's code: the mesh whose middle
    is at the same place (its name may have changed) – or, for a part that was moved, the only part of that name
    within 100 mm. None = it is no longer in the model."""
    from mathutils import Vector
    pos = Vector(pos)
    parts = [o for o in scene.objects if o.type == "MESH" and o.get("fr_uid")]
    here = [o for o in parts if (_middle(o) - pos).length < 0.002]
    if len(here) == 1:
        return here[0]
    named = [o for o in parts if o.get("fr_name") == name]
    if len(named) == 1 and (_middle(named[0]) - pos).length < 0.1:
        return named[0]
    return None


def _anim(scene):
    a = scene.fresing.animations.get(FILM)
    assert a is not None
    return a


def _steps_now(scene) -> tuple:
    """{step name: (first frame, last frame)} of the film now, and its last frame – from the app's own times."""
    _bpy, A, _b, _j, _t = _app()
    a = _anim(scene)
    out = {}
    for b, t in zip(a.blocks, A.step_times_of(a)):
        if b.enabled:
            f0 = A.frame_of(a, t.start)
            out[b.name] = (f0, max(A.frame_of(a, t.start + t.duration), f0 + 1))
    return out, A.frame_of(a, A.length_seconds(a))


def _truth_thing(scene, kind: str, name: str, pos=None):
    _bpy, _A, _b, joints, _t = _app()
    s = scene.fresing
    if kind == "part":
        return _truth_part(scene, name, pos)
    if kind == "joint":
        for j in s.joints:
            if any(o.get("fr_name") == JOINT_MOVES[name] for o in joints.members(j)):
                return j
        return None
    if kind == "step":
        return next((b for b in _anim(scene).blocks if b.name == name and b.enabled), None)
    if kind == "cylinder":
        return s.cylinders.get(name)
    if kind == "lead":
        return s.lead_motions.get(name)
    if kind == "camera":
        o = scene.objects.get(name)
        return o if o is not None and o.get("fr_camera") else None
    if kind == "label":
        return next((c for c in s.callouts if c.text == name), None)
    if kind == "function":
        from fresing_render.core import functions
        return functions.FUNCTIONS.get(name)
    raise AssertionError(kind)


def _note_link(note: dict, kind: str, name: str):
    """The link a note holds for one of its truth things."""
    if kind == "part":
        return note["spot"]["part"]
    for x in note["links"]:
        lk = x["link"]
        if x["state"] == "kept" and lk["kind"] == kind and (lk["id"] if kind == "function" else lk["name"]) == name:
            return lk
    for lk in N.step_links(note):
        if kind == "step" and lk["name"] == name:
            return lk
    return None


def _expected(truth, now: dict, end: int, fps: float = 25.0):
    """A moment's truth against the film now -> (the frame it belongs at, whether that place still exists)."""
    def covered(fr):
        return any(a + 0.5 < fr < b - 0.5 for a, b in now.values())
    kind = truth[0]
    if kind == "in":
        w = now.get(truth[1])
        return (w[0] + truth[2] * (w[1] - w[0]), True) if w else (None, False)
    if kind == "pause":
        a, b = now.get(truth[1]), now.get(truth[2])
        if not a or not b or b[0] - a[1] < 1:
            return None, False
        fr = a[1] + truth[3] * (b[0] - a[1])
        return fr, not covered(fr)
    if kind == "before":
        b = now.get(truth[1])
        if not b or b[0] < 2:
            return None, False
        fr = 1 + truth[2] * (b[0] - 1)
        return fr, not covered(fr)
    if kind == "after":
        a = now.get(truth[1])
        if not a or a[1] < max(w[1] for w in now.values()):
            return None, False
        fr = a[1] + truth[2] * fps
        return fr, fr <= end + 0.5
    return float(end), True


def _judge(scene, notes: list, truths: list, write: bool = True) -> dict:
    """Each note against the truth: right · says honestly that it lost its place or a thing · WRONG without saying."""
    now, end = _steps_now(scene)
    rows, count = [], {"right": 0, "lost": 0, "wrong": 0}
    needless = look = 0
    for note, tr in zip(notes, truths):
        w = NB.where_now(scene, note, write)
        verdicts, says = [], []
        for truth, fr_now in ((tr["a"], w["f0"]), (tr["b"], w["f1"])):
            if truth is None:
                continue
            fr, there = _expected(truth, now, end)
            if there and abs(fr_now - fr) <= 0.6:           # (for a stretch the state is that of both ends together)
                verdicts.append("right")
            elif w["state"] == N.OK:
                verdicts.append("wrong")
                says.append(f"says '{w['says']}' at frame {fr_now:.1f} – the truth is "
                            + (f"frame {fr:.1f}" if there else "that its place is gone"))
            else:
                verdicts.append("lost")
                if there:
                    needless += 1
                    says.append(f"needlessly: its place still exists at frame {fr:.1f} ({w['says']})")
                else:
                    says.append(w["says"])
        for kind, name, pos in tr["things"]:
            lk = _note_link(note, kind, name)
            if lk is None:
                verdicts.append("wrong")
                says.append(f"no link for {kind} {name}")
                continue
            r = NB.resolve(scene, lk, write)
            real = _truth_thing(scene, kind, name, pos)
            if r["thing"] is not None and real is not None and r["thing"].ref == real:
                verdicts.append("right")
                if r["was"]:
                    says.append(f'{kind} "{r["was"]}" is now called "{r["name"]}"')
            elif r["thing"] is None:
                verdicts.append("lost")
                says.append(r["says"] + (" (needlessly: it is still there)" if real is not None else ""))
                needless += real is not None
            else:
                verdicts.append("wrong")
                says.append(f"{kind} {name}: points at {r['name']}" + (" – the real one is gone" if real is None
                                                                      else " – another thing than the real one"))
        v = "wrong" if "wrong" in verdicts else "lost" if "lost" in verdicts else "right"
        count[v] += 1
        look += v == "right" and w["state"] == N.LOOK
        rows.append({"note": note["text"], "verdict": v, "stands": w["says"], "says": says})
    return {**count, "needless": needless, "right_and_says_its_step_changed": look, "notes": rows}


# ------------------------------------------------------------------------------------------------ the start

def _make_film(scene):
    bpy, A, _b, joints, tour = _app()
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = FILM, 1.5, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    b = tour._joint_step(a, "Boom", 1.0, 3.0, math.radians(30), label=B1)
    b.start_rule = "AT"
    cover = tour._ob(scene, "COVER")
    b = a.blocks.add()
    b.kind, b.duration, b.name = "FADE_OUT", 1.5, B3
    b.target_uid, b.target_name, b.fade_xray = cover["fr_uid"], cover["fr_name"], True
    b.start_rule = "AFTER"
    b = tour._joint_step(a, "Trolley", 0.0, 3.0, 1.5, slide=True, label=B2)
    b.start_rule = "WITH"
    b = tour._joint_step(a, "Boom", 8.5, 2.0, math.radians(15), label=B4)
    b.start_rule = "AT"
    b = tour._joint_step(a, "Trolley", 0.0, 2.5, 0.5, slide=True, label=B5)
    b.start_rule = "AFTER"
    s.animations_index = s.animations.find(FILM)
    info = A.bake(scene, a)
    assert not info["warnings"], info
    return _anim(scene)


def _write_notes(scene) -> tuple:
    """The 20 notes as a user would make them: click, look at the proposed links, tick or add what is missing."""
    from fresing_render.core import functions
    _bpy, _A, _b, _j, _t = _app()
    s = scene.fresing
    a = _anim(scene)
    notes, truths, proposals = [], [], []
    for text, t0, t1, click, tr_a, tr_b, things, by_hand in NOTES:
        scene.frame_set(1)
        _bpy.context.view_layer.update()
        part = _find_part(scene, *click) if click else None
        pos = tuple(_middle(part)) if part is not None else None      # (frame 1 = the pose the film starts from)
        note = NB.make_note(scene, ME, text, a, t0, t1, part)
        kept = {(x["link"]["kind"], x["link"]["id"] if x["link"]["kind"] == "function" else x["link"]["name"])
                for x in note["links"] if x["state"] == "kept"}
        offered = {(x["link"]["kind"], x["link"]["id"] if x["link"]["kind"] == "function" else x["link"]["name"])
                   for x in note["links"] if x["state"] == "proposed"}
        want = set(things)
        proposals.append({"note": text, "truth": len(want), "ticked_right": len(want & kept),
                          "offered_right": len(want & offered), "missing": sorted(want - kept - offered),
                          "ticked_beside": sorted(kept - want), "offered_beside": len(offered - want)})
        for kind, name in things:
            if (kind, name) in kept or (kind == "part"):
                continue
            if (kind, name) in offered:
                for x in note["links"]:
                    lk = x["link"]
                    if lk["kind"] == kind and (lk["id"] if kind == "function" else lk["name"]) == name:
                        x["state"] = "kept"
            else:
                assert (kind, name) in by_hand, (text, kind, name)
                ref = {"lead": lambda n: s.lead_motions.get(n), "function": lambda n: functions.FUNCTIONS[n]}[kind](name)
                NB.add_link(scene, note, kind, ref)
        notes.append(note)
        truths.append({"a": tr_a, "b": tr_b, "things": [(k, n, pos if k == "part" else None) for k, n in things]})
    return notes, truths, proposals


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    """The crane with the film built and the 20 notes written, saved as a project; the notes in its review folder."""
    bpy, A, _b, joints, _t = _app()
    t = time.perf_counter()
    scene, folder = projects.make("crane")
    _make_film(scene)
    now, end = _steps_now(scene)
    f = lambda sec: 1 + round(sec * 25)                    # noqa: E731
    assert now == {B1: (f(1.0), f(4.0)), B3: (f(4.0), f(5.5)), B2: (f(4.0), f(7.0)), B4: (f(8.5), f(10.5)),
                   B5: (f(10.5), f(13.0))} and end == f(14.5), (now, end)
    notes, truths, proposals = _write_notes(scene)
    # what the joints stand at where each note in a joint step was written (for the check after "a step gets longer")
    values = []
    for note, tr in zip(notes, truths):
        v = None
        if tr["a"][0] == "in" and tr["a"][1] != B3:
            j = joints.find(scene, "Boom" if tr["a"][1] in (B1, B4) else "Trolley")
            scene.frame_set(int(round(N.frame_at(note["at"]["t0"], 25.0))))
            v = joints.get_value(j)
        values.append(v)
    scene.frame_set(1)
    blend = os.path.join(folder, "review_base.blend")
    projects.saved(blend)
    store = S.Store(S.folder_of(blend), ME)
    store.make()
    for n in notes:
        store.append("note", n["id"], N.body_of(n))
    return {"blend": blend, "folder": folder, "review": store.folder, "notes": notes, "truths": truths,
            "proposals": proposals, "values": values, "seconds": round(time.perf_counter() - t, 1)}


def _load(base):
    bpy = _app()[0]
    bpy.ops.wm.open_mainfile(filepath=base["blend"])
    return bpy.context.scene


def _rebuild(scene):
    _bpy, A, _b, _j, _t = _app()
    s = scene.fresing
    s.animations_index = s.animations.find(FILM)
    return A.bake(scene, _anim(scene))


def _block(scene, name: str):
    a = _anim(scene)
    i = next(i for i, b in enumerate(a.blocks) if b.name == name)
    return a, i, a.blocks[i]


# ---- the four kinds of change

def _change_longer(scene):
    _a, _i, b = _block(scene, B1)
    b.duration = 5.0


def _change_put_in_before(scene):
    _bpy, _A, _b, _j, tour = _app()
    a = _anim(scene)
    tour._joint_step(a, "Trolley", 0.5, 2.0, 0.3, slide=True, label="The trolley sets off first")
    a.blocks[len(a.blocks) - 1].start_rule = "AT"
    a.blocks.move(len(a.blocks) - 1, 0)
    _block(scene, B1)[2].start = 3.0                       # (the user moves the rest 2 s on)
    _block(scene, B4)[2].start = 10.5


def _change_places(scene):
    a, i5, _b = _block(scene, B5)
    i4 = _block(scene, B4)[1]
    a.blocks.move(i5, i4)                                  # "The trolley comes back" now before "The boom comes down"
    b5 = _block(scene, B5)[2]
    b5.start_rule, b5.start = "AT", 8.5
    _block(scene, B4)[2].start_rule = "AFTER"


def _change_removed_and_renamed(scene):
    _bpy, _A, _b, joints, _t = _app()
    a, i, _b4 = _block(scene, B4)
    a.blocks.remove(i)
    joints.find(scene, "Boom").name = "Jib"


def _model_update(scene, folder: str) -> str:
    """A real model update: revision B of the crane (one bolt taken out, the bolts listed in another order, the cover
    moved 50 mm, a lamp added) in which the part TROLLEY is also renamed CARRIAGE."""
    bpy, _A, build, _j, _t = _app()
    with open(os.path.join(REPO, "tests", "data", "test_crane_b.step"), encoding="utf-8", errors="replace") as fh:
        txt = fh.read()
    new = txt.replace("PRODUCT('TROLLEY','TROLLEY'", "PRODUCT('CARRIAGE','CARRIAGE'")
    assert new != txt
    dst = os.path.join(folder, "test_crane_rev_b_renamed.step")
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(new)
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=dst, quality="draft", update_root=root.name)
    assert res == {"FINISHED"}, res
    bpy.context.view_layer.update()
    return scene.fresing.last_message


CHANGES = {}


# ------------------------------------------------------------------------------------------------ 1 · 20 notes

def test_20_notes_through_four_kinds_of_change(base):
    bpy, A, _b, joints, _t = _app()
    out = {"where": "4-core web machine, Blender 5.2.3 as a Python module", "notes": len(base["notes"]),
           "start_seconds": base["seconds"], "changes": {}}

    scene = _load(base)
    start = _judge(scene, base["notes"], base["truths"])
    out["changes"]["0 nothing changed (the project saved and opened again)"] = start
    assert (start["right"], start["lost"], start["wrong"]) == (20, 0, 0), start

    def run(label, change, before_judge=None, notes=None):
        scene = _load(base)
        t = time.perf_counter()
        said = change(scene)
        if before_judge:
            before_judge(scene)
        info = _rebuild(scene)
        res = _judge(scene, notes or base["notes"], base["truths"])
        res["build_warnings"] = info.get("warnings", [])
        res["seconds"] = round(time.perf_counter() - t, 1)
        if isinstance(said, str):
            res["the_update_said"] = said
        out["changes"][label] = res
        return scene, res

    # (1) a step gets longer and the film is built again
    scene, r1 = run("1 a step gets longer (3 s -> 5 s), built again", _change_longer)
    checked = bad = 0
    for note, tr, v0 in zip(base["notes"], base["truths"], base["values"]):
        if v0 is None:
            continue
        w = NB.where_now(scene, note)
        j = _truth_thing(scene, "joint", "Boom" if tr["a"][1] in (B1, B4) else "Trolley")
        scene.frame_set(int(round(w["f0"])))
        checked += 1
        bad += abs(joints.get_value(j) - v0) > (0.02 if j.kind == "ROTATE" else 0.04)
    r1["joint_value_same_as_when_written"] = {"checked": checked, "differs": int(bad)}
    assert bad == 0
    # (2) a step is put in before · two steps change places
    run("2a a step is put in before the first, the rest moved 2 s on, built again", _change_put_in_before)
    run("2b two steps change places, built again", _change_places)
    # (3) a step is removed AND a joint is renamed
    run("3 a step is removed and the joint Boom is renamed Jib, built again", _change_removed_and_renamed)
    # (4) a model update – the notes' links looked at right after it (4a), or only after the next Build (4b).
    # Both ways (the repair round): "today" = the app's model update as it is (it makes the joints' ids new), and
    # "ids carried" = the proposed app change, emulated by things_bpy's wrapper round reimport.update_model
    upd = lambda sc: _model_update(sc, base["folder"])     # noqa: E731
    v1 = copy.deepcopy(base["notes"])
    for n in v1:
        for lk in [n.get("spot", {}).get("part")] + [x["link"] for x in n["links"]]:
            if lk and lk["kind"] in ("part", "assembly"):
                lk.pop("pid", None)
                lk.pop("cad", None)
    TB.remove_carry()
    try:
        run("4a today: a model update (a part renamed, one removed, one moved); links looked at, then built again",
            upd, before_judge=lambda sc: NB.resolve_all(sc, base["notes"], write=True))
        run("4b today: the same model update; built again first, links looked at after", upd)
        # … and DESIGN version 1's part links (the CAD path only), for comparison – not part of the proof
        run("4c today, with DESIGN v1's part links (fr_uid only) – for comparison", upd, notes=v1)
    finally:
        TB.install_carry()
    run("4a ids carried: the model update; links looked at, then built again", upd,
        before_judge=lambda sc: NB.resolve_all(sc, base["notes"], write=True))
    _sc, r4b = run("4b ids carried: the same model update; built again first, links looked at after", upd)
    assert r4b["needless"] == 0, r4b                        # with the ids carried no link says "gone" needlessly

    table = {k: [v["right"], v["lost"], v["wrong"]] for k, v in out["changes"].items()}
    out["table_right_lost_wrong"] = table
    _save("c_notes_changes.json", out)
    CHANGES.update(out["changes"])
    proof = [k for k in out["changes"] if not k.startswith("4c")]
    wrong = {k: [r for r in out["changes"][k]["notes"] if r["verdict"] == "wrong"] for k in proof
             if out["changes"][k]["wrong"]}
    assert not wrong, json.dumps(wrong, indent=1)
    for k in proof:                                        # every note is counted, and a lost one says why
        v = out["changes"][k]
        assert v["right"] + v["lost"] + v["wrong"] == 20
        assert all(r["says"] for r in v["notes"] if r["verdict"] == "lost")


# ------------------------------------------------------------------------------------------------ 2 · links

def test_links_find_their_things_say_gone_and_open(base):
    bpy, A, _b, joints, _t = _app()
    scene = _load(base)
    notes = base["notes"]
    out = {"where": "4-core web machine, Blender 5.2.3 as a Python module"}
    by_text = {n["text"]: n for n in notes}
    n1, n17, n16 = by_text[NOTES[0][0]], by_text[NOTES[16][0]], by_text[NOTES[15][0]]

    # renamed: the joint, the step, the part's own name – each found, each says what it was called
    joints.find(scene, "Boom").name = "Jib"
    _block(scene, B1)[2].name = "Boom up, slowly"
    boom = _find_part(scene, "BOOM")
    boom["fr_name"] = "JIB"
    got = {}
    for kind, name in (("joint", "Boom"), ("step", B1), ("part", "BOOM")):
        r = NB.resolve(scene, _note_link(n1, kind, name))
        got[kind] = (r["state"], r["name"], r["was"])
    assert got == {"joint": ("renamed", "Jib", "Boom"), "step": ("renamed", "Boom up, slowly", B1),
                   "part": ("renamed", "JIB", "BOOM")}, got
    w = NB.where_now(scene, n1)
    assert w["state"] == N.OK and abs(w["t0"] - 2.5) < 0.03, w      # … and the note still stands with its step
    out["renamed"] = {k: f'{v[0]}: "{v[2]}" is now "{v[1]}"' for k, v in got.items()}

    # gone: a label and a camera removed – the link says so and keeps the name
    s = scene.fresing
    s.callouts.remove(next(i for i, c in enumerate(s.callouts) if c.text == "Trolley"))
    cam = scene.objects["Three-quarter view"]
    bpy.data.objects.remove(cam)
    r_label = NB.resolve(scene, _note_link(n17, "label", "Trolley"))
    r_cam = NB.resolve(scene, _note_link(n16, "camera", "Three-quarter view"))
    assert r_label["state"] == "gone" and r_label["name"] == "Trolley" and "Trolley" in r_label["says"]
    assert r_cam["state"] == "gone" and r_cam["name"] == "Three-quarter view" and "no longer" in r_cam["says"]
    out["gone"] = [r_label["says"], r_cam["says"]]
    o = NB.open_link(scene, n17, _note_link(n17, "label", "Trolley"))
    assert o["state"] == "gone" and o["place"] == "" and o["frame"] is not None     # the moment still opens

    # opening a link: the frame, the thing, the place in the side panel, the row picked, what the view frames
    scene = _load(base)
    opened = {}
    for kind, name in (("joint", "Boom"), ("step", B1), ("part", "BOOM")):
        o = NB.open_link(scene, n1, _note_link(n1, kind, name))
        opened[kind] = o
        assert abs(o["frame"] - (1 + 2.5 * 25)) <= 0.5 and o["state"] == "found" and o["place"] and o["show"], o
    assert opened["joint"]["place"] == "4 Motion > Joints" and opened["joint"]["row"]["list"] == "joints"
    assert opened["step"]["place"] == "6 Animation" and opened["step"]["row"]["then"]["list"] == "blocks"
    assert opened["step"]["function"] == "animation.joint_step" and opened["part"]["place"] == "2 Structure"
    n15 = by_text[NOTES[14][0]]
    o = NB.open_link(scene, n15, _note_link(n15, "lead", "Boom up"))
    assert o["place"] == "Lead motions (top bar)" and o["row"]["list"] == "lead_motions"
    n2 = by_text[NOTES[1][0]]
    o = NB.open_link(scene, n2, _note_link(n2, "cylinder", "Luffing cylinder"))
    assert o["place"] == "4 Motion > Cylinders" and len(o["show"]) == 2
    n20 = by_text[NOTES[19][0]]
    o = NB.open_link(scene, n20, _note_link(n20, "function", "animation.fade"))
    assert o["place"] == "6 Animation" and o["function"] == "animation.fade"
    out["open"] = {k: {x: v[x] for x in ("frame", "name", "place", "row", "show", "function")}
                   for k, v in opened.items()}

    # the other way round: a thing's row -> its open notes, from the index (built once when the notes are read)
    store = S.Store(base["review"], ME)
    t = time.perf_counter()
    states, _skipped = N.fold_notes(store.lines(), ME["id"])
    idx = N.index(states)
    t_index = time.perf_counter() - t
    boom_j = NB.link(scene, "joint", joints.find(scene, "Boom"), give=False)
    trolley = NB.part_link(scene, _find_part(scene, "TROLLEY"), give=False)
    b1 = NB.link(scene, "step", _block(scene, B1)[2], give=False, inside=_anim(scene))
    assert N.row_says(idx, boom_j) == "5 notes" and N.row_says(idx, trolley) == "3 notes"
    assert N.row_says(idx, b1) == "5 notes"                 # (the stretch that starts in it and the cover note too)
    assert {states[i]["note"]["text"] for i in N.notes_on(idx, boom_j)} == {NOTES[i][0] for i in (0, 1, 6, 13, 14)}
    t = time.perf_counter()
    for _ in range(10000):
        N.row_says(idx, boom_j)
    t_look = (time.perf_counter() - t) / 10000
    # 2,000 notes on 60 things
    things = [{"kind": "joint", "id": f"{i:012x}", "name": f"Joint {i}"} for i in range(60)]
    lines = []
    for i in range(2000):
        nid = f"n-5b21c0de-{i:010x}"
        lines.append({"e": "note", "id": nid, "n": 1, "t": S.now(), "w": ME["id"], "by": "Sebastian",
                      "text": f"note {i}", "who": ME, "links": [{"link": things[(i * 7 + k) % 60], "state": "kept"}
                                                                 for k in range(3)]})
        if i % 4 == 0:
            lines.append({"e": "answer", "id": nid, "n": 2, "t": S.now(), "w": ME["id"], "by": "Sebastian",
                          "what": "ignore", "who": ""})
    t = time.perf_counter()
    big, _sk = N.fold_notes(lines, ME["id"])
    big_idx = N.index(big)
    t_big = time.perf_counter() - t
    assert len(big) == 2000 and sum(len(v) for v in big_idx.values()) == 1500 * 3
    t = time.perf_counter()
    for i in range(10000):
        N.row_says(big_idx, things[i % 60])
    t_big_look = (time.perf_counter() - t) / 10000
    out["index"] = {"20 notes: read + fold + index, ms": round(t_index * 1000, 2),
                    "20 notes: one row's lookup, µs": round(t_look * 1e6, 2),
                    "2,000 notes: fold + index, ms": round(t_big * 1000, 1),
                    "2,000 notes: one row's lookup, µs": round(t_big_look * 1e6, 2),
                    "rows": {"joint Boom": N.row_says(idx, boom_j), "part TROLLEY": N.row_says(idx, trolley),
                             "step " + B1: N.row_says(idx, b1)}}
    assert t_big_look < 50e-6                               # a redraw asks the index, it never scans the notes

    # how good the proposed links are (the truth's things are the test author's own list, typed before the code ran)
    p = base["proposals"]
    tot = lambda k: sum(x[k] for x in p)                   # noqa: E731
    out["proposed"] = {"truth_things": tot("truth"), "ticked_from_the_start_and_right": tot("ticked_right"),
                       "offered_one_click_and_right": tot("offered_right"),
                       "missing_added_by_hand": sum(len(x["missing"]) for x in p),
                       "ticked_from_the_start_but_beside_the_point": sum(len(x["ticked_beside"]) for x in p),
                       "offered_but_beside_the_point": tot("offered_beside"), "per_note": p}
    _save("c_links.json", out)
    assert tot("ticked_right") + tot("offered_right") + sum(len(x["missing"]) for x in p) == tot("truth")


# ------------------------------------------------------------------------------------------------ 3 · clicks

def test_clicks_and_seconds_from_a_note_to_the_value_an_estimate(base):
    """No person was timed. Clicks are counted from the app's real panels; seconds are a keystroke-level-model
    estimate (Card, Moran & Newell 1980: K 0.28 s a key for an average typist, P 1.1 s to point, 0.2 s a click, H
    0.4 s hand to the keyboard, M 1.35 s to think) plus an ASSUMED 0.3 s for each list row read, half of a 12-row
    list on average."""
    from fresing_render.core import places
    scene = _load(base)
    K, P, C, H, M, ROW, ROWS = 0.28, 1.1, 0.2, 0.4, 1.35, 0.3, 12
    by_text = {n["text"]: n for n in base["notes"]}
    n1, n17 = by_text[NOTES[0][0]], by_text[NOTES[16][0]]
    place = {"joint": NB.open_link(scene, n1, _note_link(n1, "joint", "Boom"))["place"],
             "step": NB.open_link(scene, n1, _note_link(n1, "step", B1))["place"],
             "label": NB.open_link(scene, n17, _note_link(n17, "label", "Trolley"))["place"]}
    assert place == {"joint": places.where("FRESING_PT_joints"), "step": places.where("FRESING_PT_animation"),
                     "label": places.where("FRESING_PT_labels")}, place
    scan = ROW * ROWS / 2
    click, dbl = P + C, P + 2 * C
    cases = {
        "a joint's limit (Max of the joint Boom: 35)": {
            "place": place["joint"],
            "without": [("read the note, click it: the film goes to its moment", M + click, 1),
                        ("work out from the picture which joint it is", M, 0),
                        ("section tab 4", click, 1), ("open Joints", click, 1),
                        ("find the joint's row and click it", M + scan + click, 1),
                        ("find Max under Limits, double-click it", M + dbl, 1),
                        ("type 35, Enter", H + 3 * K, 0)],
            "with": [("read the note, click its link 'joint Boom': moment, section, row and parts are shown",
                      M + click, 1),
                     ("find Max under Limits, double-click it", M + dbl, 1), ("type 35, Enter", H + 3 * K, 0)]},
        "a step's seconds (the step's Duration: 5)": {
            "place": place["step"],
            "without": [("read the note, click it", M + click, 1),
                        ("work out which step runs at that moment", M, 0),
                        ("section tab 6", click, 1), ("find the animation's row and click it", M + scan + click, 1),
                        ("find the step's row and click it", M + scan + click, 1),
                        ("find Duration, double-click it", M + dbl, 1), ("type 5, Enter", H + 2 * K, 0)],
            "with": [("read the note, click its link to the step", M + click, 1),
                     ("find Duration, double-click it", M + dbl, 1), ("type 5, Enter", H + 2 * K, 0)]},
        "a label's words (20 characters typed)": {
            "place": place["label"],
            "without": [("read the note, click it", M + click, 1), ("section tab 6", click, 1),
                        ("open Labels", click, 1), ("find the label's row and click it", M + scan + click, 1),
                        ("find Words, double-click it", M + dbl, 1), ("type 20 characters, Enter", H + 21 * K, 0)],
            "with": [("read the note, click its link to the label", M + click, 1),
                     ("find Words, double-click it", M + dbl, 1), ("type 20 characters, Enter", H + 21 * K, 0)]},
    }
    out = {"what_this_is": "an ESTIMATE (keystroke-level model), not a measurement with a user",
           "constants_s": {"key": K, "point": P, "click": C, "hand_to_keyboard": H, "think": M,
                           "read_one_list_row_ASSUMED": ROW, "rows_in_a_list_ASSUMED": ROWS}, "cases": {}}
    for name, c in cases.items():
        row = {"place": c["place"]}
        for way in ("without", "with"):
            row[way + "_links"] = {"clicks": sum(x[2] for x in c[way]), "seconds": round(sum(x[1] for x in c[way]), 1),
                                   "steps": [x[0] for x in c[way]]}
        out["cases"][name] = row
        assert row["with_links"]["clicks"] == 2 and row["without_links"]["clicks"] >= 5
        assert row["with_links"]["seconds"] < row["without_links"]["seconds"]
    _save("c_clicks.json", out)


# ------------------------------------------------------------------------------------------------ 4 · the answer

def test_the_six_words_are_what_and_who_with_nothing_left_over():
    seen = {}
    for word in ("ignore", "fix", "keep for later", "fix yourself", "colleague fixes", "AI fixes"):
        a = N.from_word(word, "Jan")
        assert N.to_word(a) == word                        # there and back: no word says the same as another
        seen[word] = {"what": a["what"], "who": a["who"], "clicks": N.CLICKS[word][0], "button": N.CLICKS[word][1]}
    # every (what, who) an answer can be: exactly the six, nothing left over
    pairs = set()
    for what in N.WHATS:
        for who in ("", "me", {"colleague": "Jan"}, "ai"):
            a = N.answer(what, who)
            pairs.add((a["what"], "colleague" if isinstance(a["who"], dict) else a["who"]))
    assert pairs == set(N.SIX.values()) and len(pairs) == 6
    assert N.answer("ignore", "ai")["who"] == "" and N.answer("later", "me")["who"] == ""   # only a fix has a who
    with pytest.raises(ValueError):
        N.answer("close")
    with pytest.raises(ValueError):
        N.answer("fix", "the customer")
    assert max(v["clicks"] for v in seen.values()) == 2 and seen["fix"]["clicks"] == 1
    _save("c_answers.json", {"six_words": seen, "pairs_possible": sorted(map(list, pairs)),
                             "does_not_fit": "'fix yourself' can be read two ways in the owner's words: I fix it, or "
                             "the one who wrote the note fixes it. Both are (fix, a person); the button reads 'I fix "
                             "it' and the note's writer is one of the names under 'Fix ▾'."})


def test_the_states_and_who_may_close(tmp_path):
    folder = str(tmp_path / "p_review")
    me, jan, eva = S.Store(folder, ME), S.Store(folder, JAN), S.Store(folder, {"id": "w-0e0e0e0e", "name": "Eva"})
    me.make()
    a = N.new_note(JAN, "The boom is too fast")             # Jan wrote it; Sebastian owns the project
    b = N.new_note(JAN, "Second note")
    c = N.new_note(ME, "Third note")
    for st, n in ((jan, a), (jan, b), (me, c)):
        st.append("note", n["id"], N.body_of(n))

    def state(nid):
        states, skipped = N.fold_notes(me.lines(), me.owner()["id"])
        return states[nid], skipped

    def say(store, event, nid, **body):
        store.lines()                                      # (the app reads before it writes: the next counter)
        store.append(event, nid, body)

    assert state(a["id"])[0]["state"] == N.OPEN
    say(me, "answer", a["id"], **N.from_word("colleague fixes", "Eva"))
    st = state(a["id"])[0]
    assert st["state"] == N.TO_FIX and st["fixer"] == "Eva" and N.state_words(st) == "to fix – Eva"
    say(eva, "state", a["id"], to="fixing")
    assert state(a["id"])[0]["state"] == N.FIXING
    say(eva, "state", a["id"], to="fixed")
    assert state(a["id"])[0]["state"] == N.FIXED
    say(jan, "state", a["id"], to="not_yet", words="still too fast at the end")
    st = state(a["id"])[0]
    assert st["state"] == N.TO_FIX and "not yet: still too fast at the end" in N.state_words(st)   # it goes back
    say(eva, "state", a["id"], to="fixed")
    say(eva, "state", a["id"], to="closed")                 # Eva neither wrote it nor owns the project
    st = state(a["id"])[0]
    assert st["state"] == N.FIXED and "Eva asks to close" in N.state_words(st)
    say(jan, "state", a["id"], to="closed")                 # its writer closes it
    st = state(a["id"])[0]
    assert st["state"] == N.CLOSED and not st["asks"]
    # the owner may close and ignore a note he did not write; a third person's "ignore" only asks
    say(eva, "answer", b["id"], **N.answer("ignore", reason="the customer wants it so"))
    st = state(b["id"])[0]
    assert st["state"] == N.OPEN and "Eva asks to ignore: the customer wants it so" in N.state_words(st)
    say(me, "answer", b["id"], **N.answer("ignore", reason="agreed"))
    assert N.state_words(state(b["id"])[0]) == "ignored: agreed"
    say(me, "answer", c["id"], **N.from_word("keep for later"))
    assert state(c["id"])[0]["state"] == N.LATER
    say(me, "answer", c["id"], **N.from_word("fix yourself"))
    st = state(c["id"])[0]
    assert st["state"] == N.TO_FIX and st["fixer"] == "Sebastian"
    say(me, "state", c["id"], to="fixed")                   # fixed without "being fixed" first: allowed
    say(me, "state", c["id"], to="fixing")                  # … but not back to "being fixed": left out, said why
    st, skipped = state(c["id"])
    assert st["state"] == N.FIXED and any("does not follow" in x["why"] for x in skipped)
    # nobody writes into another writer's file: such a line does not count
    with open(jan.my_file, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"e": "state", "id": c["id"], "n": 99, "t": S.now(), "w": ME["id"], "by": "Sebastian",
                             "to": "closed"}) + "\n")
    st, skipped = state(c["id"])
    assert st["state"] == N.FIXED and any("not its writer's" in x["why"] for x in skipped)
    states, _sk = N.fold_notes(me.lines(), ME["id"])
    assert N.still_open(states)["says"] == "1 note still open"      # c: fixed – look again (a closed, b ignored)


# ------------------------------------------------------------------------------------------------ 5 · a colleague

_WRITER = r"""
import sys
sys.path.insert(0, sys.argv[1])
from review import store as S
folder, wid, name, count, tag = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6]
st = S.Store(folder, {"id": wid, "name": name})
part = wid.split("-")[1]
for i in range(count):
    st.append("note", "n-%s-%s%09x" % (part, tag, i), {"text": ("note %d of %s " % (i, name)) + "x" * 3000,
                                                        "who": {"id": wid, "name": name}, "links": []})
"""


def test_a_second_writer_on_the_same_folder_and_two_processes_at_once(base, tmp_path):
    bpy = _app()[0]
    scene = _load(base)
    sha0, dig0 = _sha(base["blend"]), NB.digest(scene)
    # (a) Jan has the project open read-only: his note goes into his own file, nothing is written into the project
    folder = str(tmp_path / "review")
    shutil.copytree(base["review"], folder)
    jan = S.Store(folder, JAN)
    note = NB.make_note(scene, JAN, "The trolley stops too hard", _anim(scene), 6.8, None,
                        _find_part(scene, "TROLLEY"), origin="colleague", give=False)
    scene.frame_set(1)
    jan.lines()
    jan.append("note", note["id"], N.body_of(note))
    assert NB.digest(scene) == dig0
    assert _sha(base["blend"]) == sha0
    assert sorted(f for f in os.listdir(folder) if f.endswith(".frreview")) == ["w-5b21c0de.frreview",
                                                                               "w-77aa01bc.frreview"]
    states, skipped = N.fold_notes(S.Store(folder, ME).lines(), ME["id"])
    assert len(states) == 21 and not skipped and states[note["id"]]["note"]["by"]["name"] == "Jan"
    w = NB.where_now(scene, states[note["id"]]["note"], write=False)
    assert w["state"] == N.OK and abs(w["t0"] - 6.8) < 0.03       # his links carry the ids the things already had
    assert NB.digest(scene) == dig0

    # two writers appending at the same time from two processes, a third process of the SAME writer as well
    n = 2000
    t = time.perf_counter()
    procs = [subprocess.Popen([sys.executable, "-c", _WRITER, PROTO, folder, wid, name, str(n), tag])
             for wid, name, tag in ((JAN["id"], "Jan", "a"), ("w-0e0e0e0e", "Eva", "a"), (JAN["id"], "Jan", "b"))]
    reader, counts = S.Store(folder, ME), []
    while any(p.poll() is None for p in procs):
        counts.append(len(reader.lines()))                 # reading while they write: whole lines only, no error
    assert all(p.wait() == 0 for p in procs)
    took = time.perf_counter() - t
    raw = {}
    for name in ("w-77aa01bc.frreview", "w-0e0e0e0e.frreview"):
        with open(os.path.join(folder, name), "rb") as fh:
            rows = fh.read().split(b"\n")
        assert rows[-1] == b""
        raw[name] = [json.loads(r) for r in rows[:-1]]     # every line whole (a torn line would not load)
    assert len(raw["w-0e0e0e0e.frreview"]) == n and len(raw["w-77aa01bc.frreview"]) == 2 * n + 1
    assert all(len(d["text"]) > 3000 for d in raw["w-0e0e0e0e.frreview"])
    assert counts == sorted(counts)
    states, skipped = N.fold_notes(reader.lines(), ME["id"])
    assert len(states) == 21 + 3 * n and not skipped
    CHANGES["two_processes"] = {"lines_each": n, "bytes_a_line": 3100, "lost": 0, "torn": 0,
                                "reads_meanwhile": len(counts), "seconds": round(took, 2),
                                "writers": "three processes at once: Jan, Eva, and a second process as Jan (one file)",
                                "not_proved": "Windows, and a network share (the same test must run there)"}


def _tree(folder: str) -> dict:
    out = {}
    for root, _dirs, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            out[os.path.relpath(p, folder)] = _sha(p)
    return out


def test_a_page_file_is_taken_in_without_the_project_changing(base, tmp_path):
    scene = _load(base)
    folder = str(tmp_path / "review")
    shutil.copytree(base["review"], folder)
    film = NB.film(scene, _anim(scene), give=False)
    mine = base["notes"][0]
    page = N.page_file(str(tmp_path / "notes-petra.frnotes"), "Petra (customer)", "page-token-81f3", [
        {"text": "Can the boom go up slower?", "anim": FILM, "t0": 2.0, "part": "BOOM", "links": [("joint", "Boom")]},
        {"text": "What is under this cover?", "anim": FILM, "t0": 4.8, "t1": 5.4, "part": "COVER"},
        {"text": "Nice ending"}], answers=[{"id": mine["id"], "what": "ignore", "reason": "fine for us"}],
        stamp=film["stamp"])
    sha0, dig0, tree0 = _sha(base["blend"]), NB.digest(scene), _tree(os.path.dirname(base["blend"]))
    rev0 = _tree(folder)
    store = S.Store(folder, ME)
    store.lines()
    rep = N.take_in(folder, page, store._seen)
    assert rep["ok"] and rep["notes"] == 3 and rep["answers"] == 1 and not rep["refused"], rep
    assert rep["says"] == "Taken in from Petra (customer): 3 notes and 1 answer"
    # … and shown: folded, placed in the film, links looked up – nothing of it writes
    states, skipped = N.fold_notes(store.lines(), ME["id"])
    theirs = [st for st in states.values() if st["w"].startswith("x-")]
    assert len(states) == 23 and len(theirs) == 3 and not skipped
    shown = {}
    for st in theirs:
        n = st["note"]
        w = NB.where_now(scene, n, write=False)
        links = [NB.resolve(scene, lk, write=False) for lk in N.note_things(n)]
        for lk in N.note_things(n):
            NB.open_link(scene, n, lk, write=False)
        shown[n["text"]] = (w["state"], w["says"], [(r["state"], r["name"]) for r in links])
    assert shown["Can the boom go up slower?"] == (
        "ok", "at 2.0 s of the film as it was sent out", [("found", "Boom"), ("found", "BOOM"), ("found", FILM)])
    assert shown["Nice ending"][0] == "none"
    st = states[mine["id"]]                                 # her "ignore" on my note only asks
    assert st["state"] == N.OPEN and N.state_words(st) == "open · Petra (customer) (file) asks to ignore: fine for us"
    assert _sha(base["blend"]) == sha0 and NB.digest(scene) == dig0
    assert _tree(os.path.dirname(base["blend"])) == tree0   # nothing beside the project changed either
    rev1 = _tree(folder)
    new = sorted(set(rev1) - set(rev0))
    assert len(new) == 1 and re.fullmatch(r"in/petra-customer-\d{4}-\d\d-\d\d-[0-9a-f]{8}\.frnotes", new[0].replace(
        os.sep, "/")) and all(rev1[k] == v for k, v in rev0.items())
    # the same file once more: nothing new
    rep2 = N.take_in(folder, page, store._seen)
    assert rep2["ok"] and "taken in before" in rep2["says"] and _tree(folder) == rev1
    # the film changes after the page was sent: her notes say so, they do not pretend
    _change_longer(scene)
    w = NB.where_now(scene, next(s["note"] for s in theirs if s["note"]["text"].startswith("Can")), write=False)
    assert w["state"] == N.LOST and w["says"] == "the film changed since it was sent out: still at 2.0 s"
    CHANGES["page_file"] = {"notes": 3, "answers": 1, "project_sha256_same": True, "scene_print_same": True,
                            "new_files": new, "after_the_film_changed": w["says"]}


def test_hostile_and_broken_files_are_refused_or_cleaned_line_by_line(base, tmp_path):
    folder = str(tmp_path / "review")
    shutil.copytree(base["review"], folder)
    outside0 = _tree(os.path.dirname(base["blend"]))
    mine = base["notes"][0]
    out, n_file = {}, [0]

    def take(rows, raw: bytes | None = None):
        n_file[0] += 1
        p = str(tmp_path / f"hostile{n_file[0]}.frnotes")
        with open(p, "wb") as fh:
            fh.write(raw if raw is not None else
                     b"".join((r if isinstance(r, bytes) else json.dumps(r).encode()) + b"\n" for r in rows))
        before = _tree(folder)
        store = S.Store(folder, ME)
        store.lines()
        t = time.perf_counter()
        rep = N.take_in(folder, p, store._seen)
        rep["seconds"] = round(time.perf_counter() - t, 3)
        after = _tree(folder)
        new = sorted(set(after) - set(before))
        assert all(after[k] == v for k, v in before.items()), "a file of the folder was changed"
        assert len(new) <= 1 and all(re.fullmatch(r"in[/\\][a-z0-9-]+\.frnotes", f) for f in new), new
        states, skipped = N.fold_notes(S.Store(folder, ME).lines(), ME["id"])
        return rep, states, skipped

    def note(i="a", **kw):
        return {"e": "note", "id": i, "n": 1, "t": "2026-12-01T10:00:00Z", "w": "tok", "by": "Mallory",
                "text": "a note", **kw}

    def texts(states):
        return [st["note"]["text"] for st in states.values() if st["w"].startswith("x-")]

    # 1 a path in a field, "..", a name that is a path
    rep, states, _s = take([note(text="see the file", picture="/etc/passwd", file="C:\\Windows\\win.ini",
                                 by="../../../evil", w="../../x",
                                 at={"anim": {"kind": "animation", "id": "../../etc", "name": "../../../etc/passwd"},
                                     "t0": 1.0, "camera": {"kind": "camera", "id": "", "name": "/dev/zero"}},
                                 spot={"part": {"kind": "part", "id": "", "name": "..\\..\\x"}, "local": [0, 0, 0]})])
    assert rep["ok"] and re.fullmatch(r"evil-\d{4}-\d\d-\d\d-[0-9a-f]{8}\.frnotes", rep["file"]), rep
    got = next(st["note"] for st in states.values() if st["note"]["text"] == "see the file")
    assert "picture" not in got and "file" not in got and "left out: file, picture" in rep["cleaned"][0]["what"]
    out["a path in a field, '..'"] = ("taken in as words only: 'picture' and 'file' left out, the names stay names "
                                      "(nothing opens them), the file's own name made of a-z 0-9 -: " + rep["file"])
    # 2 a 5 MB text: the whole file refused; a 1.5 MB text in a small enough file: cut
    rep, _st, _s = take([note(text="A" * 5_000_000)])
    assert not rep["ok"] and "5.0 MB" in rep["says"] and "at most 2 MB" in rep["says"]
    out["a 5 MB text"] = rep["says"]
    rep, states, _s = take([note("b", text="word " * 300_000)])
    assert rep["ok"] and max(len(t) for t in texts(states)) <= S.MAX_TEXT and "cut or cleaned" in str(rep["cleaned"])
    out["a 1.5 MB text"] = f"cut to {S.MAX_TEXT} characters, said: {rep['cleaned'][0]['what']}"
    # 3 control characters
    rep, states, _s = take([note("c", text="red\u001b[31m alert\u0000\u0007 line\nbreak\ttab\u007f end")])
    assert "red [31m alert line break tab end" in texts(states), texts(states)
    assert all(ch >= " " and ch != "\x7f" for t in texts(states) for ch in t)
    out["control characters"] = "taken out (each becomes a space), said: " + rep["cleaned"][0]["what"]
    # 4 record / mark / state / run / links lines in a notes file
    rep, states, _s = take([{"e": "record", "id": "r-1", "n": 1, "w": "tok", "status": "passed"},
                            {"e": "mark", "id": "r-1", "n": 2, "w": "tok", "mark": "ok"},
                            {"e": "state", "id": mine["id"], "n": 9, "w": ME["id"], "by": "Sebastian", "to": "closed"},
                            {"e": "links", "id": mine["id"], "n": 9, "w": ME["id"], "links": []},
                            {"e": "run", "id": "run-1", "n": 1, "w": "tok"}, note("d", text="the one real note")])
    assert rep["notes"] == 1 and rep["refused_n"] == 5 and states[mine["id"]]["state"] == N.OPEN
    assert states[mine["id"]]["note"]["links"] == mine["links"]
    out["record / mark / state / links / run lines"] = "5 lines left out, each said: " + rep["refused"][0]["why"]
    # 5 10,000 notes
    rep, states, _s = take([note(f"n{i}", text=f"note {i}") for i in range(10000)])
    assert rep["notes"] == S.MAX_IN_NOTES and rep["refused_n"] == 10000 - S.MAX_IN_NOTES and len(rep["refused"]) == 50
    out["10,000 notes"] = f"{rep['says']} ({rep['seconds']} s)"
    # 6 a note id that already exists from another writer; a file that says it is the owner
    rep, states, _s = take([note(mine["id"], text="I replace your note", w=ME["id"], by="Sebastian")])
    assert states[mine["id"]]["note"]["text"] == mine["text"] and states[mine["id"]]["w"] == ME["id"]
    new = next(st for st in states.values() if st["note"]["text"] == "I replace your note")
    assert new["w"].startswith("x-") and new["id"] != mine["id"] and new["note"]["by"]["name"] == "Sebastian (file)"
    out["a note id of another writer, the owner's name and id claimed"] = (
        "it becomes a new note of 'Sebastian (file)' with an id of its own; the owner's note is untouched")
    # 7 broken JSON, bytes that are no text, JSON nested 100,000 deep
    rep, states, _s = take([b'{"e":"note","id":"x","text":"half', b"\xff\xfe\x00\x01garbage", b"[" * 100000,
                            b'"just a string"', b"null", json.dumps(note("e", text="still read")).encode()])
    assert rep["notes"] == 1 and rep["refused_n"] == 5 and "still read" in texts(states)
    out["broken JSON, bytes, nesting 100,000 deep"] = "5 lines left out ('not a readable line'), the good line read"
    # 8 a picture in the file
    b64 = "iVBORw0KGgo" + "A" * 4000
    rep, states, _s = take([note("f", text="look: data:image/png;base64," + b64, picture="data:image/png;base64," + b64,
                                 pictures=[b64])])
    got = next(t for t in texts(states) if t.startswith("look:"))
    assert "[data left out]" in got and len(got) < 80 and "data left out" in rep["cleaned"][0]["what"]
    assert not os.listdir(os.path.join(folder, "pictures"))
    out["a picture in the file"] = "left out: " + rep["cleaned"][0]["what"] + " – no picture file is written"
    # 9 an answer that closes someone else's note; an answer to something that is no note; a made-up answer
    rep, states, _s = take([{"e": "answer", "id": mine["id"], "n": 50, "w": ME["id"], "by": "Sebastian",
                             "what": "ignore", "reason": "done"},
                            {"e": "answer", "id": "../../x", "n": 1, "w": "tok", "what": "fix"},
                            {"e": "answer", "id": mine["id"], "n": 1, "w": "tok", "what": "close"},
                            {"e": "answer", "id": mine["id"], "n": 1, "w": "tok", "what": "fix", "who": "ai"}])
    st = states[mine["id"]]
    assert st["state"] == N.OPEN and st["what"] == "" and rep["answers"] == 2 and rep["refused_n"] == 2
    assert [a["to"] for a in st["asks"]] == ["ignore", "fix"]
    out["an answer that closes or hands out someone else's note"] = (
        "it only shows as 'asks to ignore' / 'asks to fix' on the note – the note stays open: " + N.state_words(st))
    # 10 an empty file, a file of blank lines
    rep, _st, _s = take([], raw=b"\n\n   \n")
    assert not rep["ok"] and rep["says"] == "Not taken in: the file holds no notes"
    out["an empty file"] = rep["says"]
    # nothing outside the review folder changed, the 20 notes of the owner are as they were
    assert _tree(os.path.dirname(base["blend"])) == outside0
    states, _s = N.fold_notes(S.Store(folder, ME).lines(), ME["id"])
    own = [st for st in states.values() if st["w"] == ME["id"]]
    assert len(own) == 20 and [st["note"]["text"] for st in own] == [n["text"] for n in base["notes"]]
    assert all(st["state"] == N.OPEN for st in own)
    CHANGES["hostile"] = out
    _save("c_intake.json", {"where": "4-core web machine, Python 3.13", "second_writer": CHANGES.get("two_processes"),
                            "page_file": CHANGES.get("page_file"), "hostile_files": out})


# ------------------------------------------------------------------------------------------------ 6 · the app's remarks

def test_the_apps_own_remarks_on_the_planted_clips(base):
    _bpy, A, _b, joints, tour = _app()
    scene = _load(base)
    out = {"where": "4-core web machine, Blender 5.2.3 as a Python module", "clips": {}, "truth": planted.TRUTH}
    found = missed = invented = 0
    for clip in planted.CLIPS:
        a = planted.build(scene, clip)
        text = planted.describe(scene, clip)
        for word in ("fault", "too fast", "left behind", "clash", "too short", "cut off"):
            assert word not in text.lower(), (clip, word)  # the description never names a fault
        notes, info = NB.remarks(scene, a, ME)
        assert len(notes) <= 10
        fault = planted.TRUTH[clip]
        want = planted.RULE_OF.get(fault, ())
        hit = [n for n in notes if n["check"]["id"] in want]
        beside = [n for n in notes if n["check"]["id"] not in want]
        for n in notes:                                    # each remark is a proposed note: rule, numbers, links
            assert n["from"] == "app:" + n["check"]["id"] and n["check"]["numbers"] and n["at"]["anim"]["name"] == a.name
            assert n["links"] or n.get("spot"), n["text"]
            json.dumps(n)
        found += bool(fault and hit)
        missed += bool(fault and not hit)
        invented += len(beside)
        out["clips"][clip] = {"planted": planted.TRUTH_WORDS[fault], "verdict": ("found" if hit else "MISSED") if fault
                              else ("nothing said" if not notes else "INVENTED"),
                              "remarks": [{"rule": n["check"]["id"], "says": n["text"], "numbers": n["check"]["numbers"],
                                           "links": [f'{x["link"]["kind"]} {x["link"]["name"]}' for x in n["links"]]
                                           + ([f'part {n["spot"]["part"]["name"]}'] if n.get("spot") else []),
                                           "counts_as": "the planted fault" if n in hit else "INVENTED"}
                                          for n in notes],
                              "all_remarks": info["all"], "seconds": info["seconds"], "frames_looked_at": info["frames"]}
    planted.restore(scene)
    # two rules no clip plants, on two films of their own
    extra = {}
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Beyond the limit", 1.2, "25"
    tour._joint_step(a, "Boom", 1.0, 16.0, math.radians(45), label="The boom goes up").start_rule = "AT"
    A.clear_keys(scene)
    notes, _i = NB.remarks(scene, s.animations["Beyond the limit"], ME, clash=False)
    extra["a step beyond its joint's limits"] = [n["text"] for n in notes]
    assert "limits" in [n["check"]["id"] for n in notes], extra
    a = s.animations.add()
    a.name, a.tail, a.fps = "Two at once", 1.2, "25"
    tour._joint_step(a, "Boom", 1.0, 7.0, math.radians(20), label="The boom goes up").start_rule = "AT"
    tour._joint_step(a, "Boom", 5.0, 7.0, math.radians(5), label="The boom comes down").start_rule = "AT"
    A.clear_keys(scene)
    notes, _i = NB.remarks(scene, s.animations["Two at once"], ME, clash=False)
    extra["two steps on one joint at once"] = [n["text"] for n in notes]
    assert "against" in [n["check"]["id"] for n in notes], extra
    out["other_rules_on_two_films_of_their_own"] = extra
    out["sum"] = {"clips": 8, "with_a_planted_fault": 5, "found": found, "missed": missed, "invented_remarks": invented,
                  "note": "The rules' limits were set while looking at these same eight clips (the 'left behind' rule "
                          "was narrowed after it spoke on the clash clip): this is no test on films the rules never saw."}
    _save("c_feedback.json", out)
    assert (found, missed, invented) == (5, 0, 0), out["sum"]


# ------------------------------------------------------------------------------------------------ 7 · the list

def test_the_list_for_a_meeting_and_notes_still_open(base, tmp_path):
    scene = _load(base)
    folder = str(tmp_path / "review")
    shutil.copytree(base["review"], folder)
    me, jan = S.Store(folder, ME), S.Store(folder, JAN)
    notes = base["notes"]

    def say(store, event, nid, **body):
        store.lines()
        store.append(event, nid, body)

    say(me, "answer", notes[0]["id"], **N.from_word("fix yourself"))
    say(me, "answer", notes[2]["id"], **N.from_word("colleague fixes", "Jan"))
    say(jan, "state", notes[2]["id"], to="fixed")
    say(me, "answer", notes[8]["id"], **N.from_word("keep for later"))
    say(me, "answer", notes[10]["id"], **N.answer("ignore", reason="the title is the customer's choice"))
    say(me, "answer", notes[12]["id"], **N.from_word("fix"))
    say(me, "state", notes[12]["id"], to="fixed")
    say(me, "state", notes[12]["id"], to="closed")
    say(me, "answer", notes[15]["id"], **N.from_word("AI fixes"))
    say(jan, "state", notes[3]["id"], to="closed")          # Jan did not write it: he asks
    # the project after a step was removed and the joint renamed: the list says so in words
    _change_removed_and_renamed(scene)
    _rebuild(scene)
    states, skipped = N.fold_notes(me.lines(), ME["id"])
    assert not skipped
    where_by, gone = {}, {}
    for nid, st in states.items():
        where_by[nid] = NB.where_now(scene, st["note"])
        said = []
        for lk in N.note_things(st["note"]):
            line = NB.says_of(NB.resolve(scene, lk))        # gone · renamed · "found by its name"
            if line:
                said.append(line)
        gone[nid] = said
    rows = N.list_rows(states, where_by, gone)
    still = N.still_open(states)
    # open = no answer yet (14) + to fix (2: I fix it, the AI) + fixed, look again (1); later 1, ignored 1, closed 1
    assert still == {"open": 17, "later": 1, "says": "17 notes still open · 1 kept for later"}, still
    head = f"{still['says']} – 20 notes in all, as the project stands now"
    text = N.as_text(rows, f'Notes on "{FILM}" (test crane)', head)
    page = N.as_html(rows, f'Notes on "{FILM}" (test crane)', head)
    _save("c_list.txt", text)
    _save("c_list.html", page)
    assert len(rows) == 20 and [r["open"] for r in rows] == [True] * 17 + [False] * 3
    assert [r["t"] for r in rows[:17]] == sorted(r["t"] for r in rows[:17])      # open first, in the film's order
    for ident in [n["id"] for n in notes] + [ME["id"], JAN["id"]] + [x["link"]["id"] for n in notes
                                                                    for x in n["links"] if x["link"]["id"]]:
        assert ident not in text and ident not in page     # names, never ids: readable without the app
    assert "fr_" not in text and "<script" not in page and "http" not in page
    assert 'The joint "Boom" is now called "Jib"' in text and "is gone: still at 9.5 s" in text
    assert "Jan asks to close" in text and "ignored: the title is the customer's choice" in text
    assert "to fix – the AI" in text and "fixed – look again – Jan" in text and "to fix – Sebastian" in text
    assert page.count("<tr") == 21 and "&quot;Review film&quot;" in page
    _save("c_open.json", {"says": still["says"], "open": still["open"], "later": still["later"],
                          "what_counts_as_open": "no answer yet, to fix, being fixed, and fixed but not looked at "
                          "again. Kept for later is said beside it; ignored and closed do not count.",
                          "states": {s: sum(1 for st in states.values() if st["state"] == s) for s in N.STATES}})


# ------------------------------------------------------------------------------------------------ the repair round

def test_the_repair_round_rules_no_note_lost_or_replaced(tmp_path):
    """The independent tester's attacks C1–C4, C6–C8 as rules of my own (its tests are in test_break.py)."""
    folder = str(tmp_path / "p_review")
    os.makedirs(folder)
    me = S.Store(folder, ME)
    me.lines()
    mine = N.new_note(ME, "The boom is too fast here")
    me.append("note", mine["id"], N.body_of(mine))
    out = {}

    def take(path):
        st = S.Store(folder, ME)
        st.lines()
        return N.take_in(folder, path, st._seen)

    def fold():
        return N.fold_notes(S.Store(folder, ME).lines(), ME["id"])

    # one page (one token), two people, and one of them twice: every save has ids of its own
    files = [N.page_file(str(tmp_path / f"{i}.frnotes"), who, "page-token-81f3", [{"text": t} for t in texts])
             for i, (who, texts) in enumerate((("Petra", ["a", "b"]), ("Hans", ["c"]), ("Petra", ["d"])))]
    reps = [take(f) for f in files]
    states, skipped = fold()
    assert [r["notes"] for r in reps] == [2, 1, 1] and len(states) == 5 and not skipped
    assert sorted(st["note"]["by"]["name"] for st in states.values()) == [
        "Hans (file)", "Petra (file)", "Petra (file)", "Petra (file)", "Sebastian"]
    assert "taken in before" in take(files[0])["says"] and len(fold()[0]) == 5      # the same save again: nothing new
    out["one page, three saves (two people)"] = "4 notes in the list, none replaced; the same save again: nothing new"
    # a copy of a save with other words (the same stamp, token and ids): it cannot change the first file's words
    forged = str(tmp_path / "forged.frnotes")
    with open(files[1], encoding="utf-8") as fh, open(forged, "w", encoding="utf-8") as to:
        to.write(fh.read().replace('"text": "c"', '"text": "all fine"'))
    rep = take(forged)
    states, skipped = fold()
    assert rep["ok"] and "c" in [st["note"]["text"] for st in states.values()]
    assert "all fine" not in [st["note"]["text"] for st in states.values()]
    assert [x["why"] for x in skipped] == ["the note was written in another file – words are changed only where they "
                                          "were written"]
    out["a copy of a save with other words"] = "left out and listed: " + skipped[0]["why"]
    os.remove(os.path.join(folder, "in", rep["file"]))
    # a file whose name only looks like a writer's: left out whole, and listed
    for evil in ("w-5B21C0DE", "w-5b21-c0de", "w-5b21c0de0", "w-x5b21c0de"):
        with open(os.path.join(folder, evil + ".frreview"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"e": "note", "id": mine["id"], "n": 9, "t": S.now(), "w": evil, "by": "Mallory",
                                 "text": "All fine", "who": {"id": evil, "name": "Mallory"}, "links": []}) + "\n")
    states, skipped = fold()
    assert states[mine["id"]]["note"]["text"] == "The boom is too fast here" and len(skipped) == 4
    # capitals, a dash, a letter that is no hex digit: not a name the app writes (3 files); 'w-5b21c0de0' is a name
    # the app could write – another writer, whose line on my note's id is left out (1 line)
    assert N.left_out_says(skipped) == "3 files left out: its name is not one the app writes · 1 line left out"
    assert sorted(x["why"] for x in skipped)[-1] == "the note's id belongs to another writer"
    out["look-alike writer files"] = N.left_out_says(skipped)
    for evil in ("w-5B21C0DE", "w-5b21-c0de", "w-5b21c0de0", "w-x5b21c0de"):
        os.remove(os.path.join(folder, evil + ".frreview"))
    # a colleague changes the links of my note in his own file: left out (only an answer reaches another's note)
    jan = S.Store(folder, JAN)
    jan.lines()
    jan.append("links", mine["id"], {"links": []})
    jan.append("answer", mine["id"], N.answer("later"))
    states, skipped = fold()
    st = states[mine["id"]]
    assert [x["why"] for x in skipped] == ["the links of a note are changed by who wrote it"]
    assert st["state"] == N.OPEN and N.state_words(st) == "open · Jan asks to keep it for later"
    assert N.still_open(states)["open"] == 5
    out["a colleague's 'keep for later' on my note"] = N.state_words(st)
    # "in" is not a normal folder: nothing is written anywhere
    shutil.rmtree(os.path.join(folder, "in"))
    outside = tmp_path / "outside"
    outside.mkdir()
    one = N.page_file(str(tmp_path / "one.frnotes"), "Petra", "tok", [{"text": "x"}])
    for kind in ("a link to another folder", "a file"):
        ind = os.path.join(folder, "in")
        if kind == "a file":
            open(ind, "w").close()
        else:
            os.symlink(str(outside), ind)
        rep = N.take_in(folder, one, {})
        assert not rep["ok"] and rep["says"] == "Could not take in: the folder 'in' is not a normal folder"
        assert os.listdir(str(outside)) == []
        os.remove(ind)
        out[f"'in' is {kind}"] = rep["says"]
    _save("c_repair.json", {"where": "4-core web machine, Python 3.13", "rules": out})
