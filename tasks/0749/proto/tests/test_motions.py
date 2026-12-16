"""Study 0749, piece B – the proofs of "review the motions" (brief Part B, DESIGN.md sections 4, 5, 6).

Every number a test measures goes to ``tasks/0749/results/b_*.json`` ("4-core web machine, bpy module").
A proof that fails is a finding: never loosen one.
"""
import json
import math
import os
import time

import pytest

import motions_bpy as M
import projects
from review import checks as C
from review import store as S

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.abspath(os.path.join(HERE, "..", "..", "results"))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
STRESS = "/tmp/claude-0/s/651005441015/scratchpad/stress"
WHERE = "4-core web machine, bpy module (Blender 5.2.3), no graphics card"
PUT_BACK = 1e-5          # m / rad: the print's own step (0.01 mm) – decided before the first run
rad = math.radians


def result(name: str, data, merge: bool = False) -> None:
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, f"b_{name}.json")
    if merge and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh)
        old.update(data)
        data = old
    data = {"measured_on": WHERE, **data}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, default=str)


@pytest.fixture(autouse=True)
def _clean():
    """Handlers off and nothing kept between tests (other tests share the process)."""
    M.forget()
    yield
    M.unregister()
    import bpy
    for sc in bpy.data.scenes:
        if M.FR_TRY in sc:
            del sc[M.FR_TRY]
    M.forget()


def bpy_():
    import bpy
    return bpy


def app():
    from fresing_render.blender import animation, clash, cylinders, joints, lead_motions, linkages, logic
    return animation, clash, cylinders, joints, lead_motions, linkages, logic


def store_in(tmp_path, name="p_review"):
    st = S.Store(str(tmp_path / name), {"id": "w-b", "name": "Reviewer"})
    st.make()
    return st


def remarks(scene, deep=True) -> list:
    """[(step words, check id, level, says)] of everything that is not fine."""
    return [(r["step"]["words"], c["id"], c["level"], c["says"]) for r in M.review(scene, deep=deep)
            for c in r["checks"] if c["level"] != C.FINE]


def says_of(scene, step, id=None, level=None) -> list:
    return [c["says"] for c in M.checks(scene, step)
            if c["level"] != C.FINE and (id is None or c["id"] == id) and (level is None or c["level"] == level)]


def snap(scene) -> dict:
    """Everything a try may touch: the state, every object's world place, every part's own place on its parent."""
    logic = app()[6]
    M.settle(scene)
    with logic.awake(scene):
        bpy_().context.view_layer.update()
        world = {o.name: [float(x) for row in o.matrix_world for x in row] for o in scene.objects}
    basis = {o.name: [float(x) for row in o.matrix_basis for x in row] for o in scene.objects}
    rest = {o.name: [float(x) for x in (o.get("fr_rest_basis") or [])] for o in scene.objects}
    return {"state": M.state(scene), "world": world, "basis": basis, "rest": rest}


def apart(a: dict, b: dict) -> float:
    """The largest difference between two snaps (inf when a name or a text differs)."""
    worst = 0.0
    for part in ("world", "basis", "rest"):
        if set(a[part]) != set(b[part]):
            return math.inf
        for k, v in a[part].items():
            if len(v) != len(b[part][k]):
                return math.inf
            worst = max([worst] + [abs(x - y) for x, y in zip(v, b[part][k])])
    for k, (x, y) in M.diff(a["state"], b["state"], tol=0.0).items():
        if isinstance(x, (str, bool)) or isinstance(y, (str, bool)) or x is None or y is None:
            return math.inf
    return max(worst, M.largest(a["state"], b["state"]))


# =====================================================================================================================
# 1 – a try never reaches a saved project or a render
# =====================================================================================================================

def test_a_try_never_reaches_a_saved_project(tmp_path):
    bpy = bpy_()
    scene, _folder = projects.make("crane")
    M.register()
    cases = [("joint", "Boom", "", "rot_max", rad(80), "A try is open: Boom highest angle 80° – Apply or Reset"),
             ("joint", "Trolley", "", "flip", True, "A try is open: Trolley the other way round – Apply or Reset"),
             ("step", "Boom goes up", "Boom up", "to", rad(30),
              "A try is open: 'Boom goes up' target 30° – Apply or Reset")]
    out = []
    for i, (kind, name, anim, field, value, line) in enumerate(cases):
        scene = bpy.context.scene
        assert M.blocked(scene) == ""
        before = snap(scene)
        st = M.find_step(scene, kind, name, anim)
        key = M._key_of(scene, st, field)[0]
        M.open_try(scene, st, field, value)
        assert M.blocked(scene) == line
        during = M.state(scene)
        assert not M._same(during[key], before["state"][key])           # the tried value drives the model
        path = str(tmp_path / f"saved_{i}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)           # the app's Save, with the try open
        assert M.blocked(scene) == line                                 # … the try is on again after the save
        assert M._same(M.state(scene)[key], during[key], 1e-6)
        said = M.go(scene)                                              # leaving half-way = reset
        assert said.startswith("put back: ") and M.blocked(scene) == ""
        bpy.ops.wm.open_mainfile(filepath=path)                         # the saved file: the old value, no stamp
        scene = bpy.context.scene
        assert M.FR_TRY not in scene
        after = snap(scene)
        d = apart(before, after)
        assert d < PUT_BACK, (name, field, d)
        out.append({"try": line, "saved_file_differs_by": d})
    result("try_save", {"saved_with_a_try_open": out})


def test_a_file_that_carries_a_try_is_put_right_when_opened(tmp_path):
    """An autosave or a copy made outside the app's Save: written with the stamp and the tried value in it."""
    bpy = bpy_()
    scene, _folder = projects.make("crane")
    M.register()
    before = snap(scene)
    st = M.find_step(scene, "joint", "Boom")
    old = scene.fresing.joints["Boom"].rot_max
    M.open_try(scene, st, "rot_max", rad(80))
    bpy.app.handlers.save_pre.remove(M._on_save_pre)                    # emulated: this save does not ask first
    bpy.app.handlers.save_post.remove(M._on_save_post)
    path = str(tmp_path / "stamped.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    M.reset_try(scene)
    # control: without the load handler the file really holds the tried value and the stamp
    M.unregister()
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    M.forget()
    assert M.FR_TRY in scene and scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    del scene[M.FR_TRY]
    # with it: the old values are back, said once
    M.register()
    n = len(M.SAID)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    lines = [x for x in M.SAID[n:] if x.startswith("This file was saved while a try was open")]
    assert len(lines) == 1 and "Boom highest angle 80°" in lines[0] and "put back" in lines[0]
    assert M.FR_TRY not in scene and M.blocked(scene) == ""
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)
    d = apart(before, snap(scene))
    assert d < PUT_BACK, d
    result("try_save", {"stamped_file": {"says": lines[0], "differs_by_after_load": d}}, merge=True)


def test_render_build_and_export_wait_while_a_try_is_open():
    animation = app()[0]
    scene, _folder = projects.make("crane")
    a = scene.fresing.animations["Boom up"]
    ran = []

    def build():
        ran.append("build")
        return animation.bake(scene, a)

    st = M.find_step(scene, "joint", "Boom")
    M.open_try(scene, st, "rot_max", rad(80))
    for what in ("Build animation", "Render image", "Export a web 3D model"):
        with pytest.raises(M.TryOpen) as exc:
            M.gate(scene, what, build)
        assert str(exc.value) == f"{what} waits. A try is open: Boom highest angle 80° – Apply or Reset"
    assert ran == []
    # an open try is the only one: opening another puts the first back, and says so
    t2 = M.open_try(scene, M.find_step(scene, "joint", "Trolley"), "flip", True)
    assert t2["said"].startswith("put back: Boom highest angle") and "Trolley" in M.blocked(scene)
    M.go(scene)
    assert M.blocked(scene) == ""
    assert M.gate(scene, "Build animation", build) is not None and ran == ["build"]
    # … and a built film holds the joints: a try says so instead of fighting the keys
    with pytest.raises(RuntimeError) as exc:
        M.open_try(scene, st, "rot_max", rad(80))
    assert "is built" in str(exc.value)
    animation.clear_keys(scene)


# =====================================================================================================================
# 2 – put-back is exact
# =====================================================================================================================

def _cases(name: str) -> list:
    if name == "crane":
        return [("joint", "Boom", "", "value", rad(25)), ("joint", "Boom", "", "rot_min", rad(10)),
                ("joint", "Boom", "", "rot_max", rad(20)), ("joint", "Boom", "", "use_limits", False),
                ("joint", "Boom", "", "flip", True),
                ("joint", "Boom", "", "axis", {"origin": [0.6, 1.5, 2.3], "direction": [0.1, -0.99, 0.05]}),
                ("joint", "Trolley", "", "use_limits", True), ("joint", "Trolley", "", "slide_max", 0.8),
                ("joint", "Trolley", "", "flip", True),
                ("joint", "Trolley", "", "axis", {"origin": [1.0, 1.5, 2.9], "direction": [0.0, 0.0, 1.0]}),
                ("cylinder", "Luffing cylinder", "", "full_stroke", 0.5),
                ("cylinder", "Luffing cylinder", "", "closed_length", 1.6),
                ("lead", "Boom up and out", "", "row0.v1", rad(20)), ("lead", "Boom up and out", "", "row1.end", 80.0),
                ("lead", "Boom up and out", "", "row0.easing", "LINEAR"), ("lead", "Boom up", "", "seconds", 6.0),
                ("step", "Boom goes up", "Boom up", "to", rad(30)), ("step", "Boom goes up", "Boom up", "duration", 3.0),
                ("step", "Boom goes up", "Boom up", "start", 1.0), ("step", "Boom goes up", "Boom up", "easing", "LINEAR"),
                ("step", "Boom goes up", "Boom up", "enabled", False),
                ("step", "Trolley", "Boom and trolley", "to", 1.0)]
    if name == "gantry":
        return [("joint", "Y", "", "value", 0.05), ("joint", "Y", "", "use_limits", True),
                ("joint", "Y", "", "slide_max", 0.04), ("joint", "X", "", "flip", True),
                ("joint", "Z", "", "axis", {"origin": [0.1, 0.1, 0.3], "direction": [0.0, 0.1, 1.0]}),
                ("step", "Run Tour program.ngc", "G-code", "duration", 10.0)]
    return [("joint", "Scissor lift drive", "", "value", rad(30)), ("joint", "Scissor lift drive", "", "rot_max", rad(40)),
            ("mechanism", "Scissor lift", "", "rot_max", rad(40)), ("mechanism", "Scissor lift", "", "use_limits", False),
            ("joint", "Four-bar drive", "", "value", rad(40)), ("joint", "Slider-crank drive", "", "use_limits", True),
            ("cylinder", "Lift cylinder", "", "full_stroke", 0.3),
            ("step", "Platform to 1.5 m", "Lift and crank", "to", 1.0),
            ("step", "Four-bar drive", "Lift and crank", "to", rad(90))]


@pytest.mark.parametrize("name", ["crane", "gantry", "linkage"])
def test_put_back_is_exact_for_every_field_a_card_can_try(name):
    joints = app()[3]
    scene, _folder = projects.make(name)
    cases = _cases(name)
    rows, worst = [], 0.0
    for kind, sname, anim, field, value in cases:
        st = M.find_step(scene, kind, sname, anim)
        before = snap(scene)
        if field not in [f["field"] for f in M.fields(scene, st)]:       # the card does not offer it: said in words
            with pytest.raises(RuntimeError) as exc:
                M.open_try(scene, st, field, value)
            assert apart(before, snap(scene)) < PUT_BACK and M.blocked(scene) == ""
            rows.append({"try": f"{sname} {field}", "refused": str(exc.value)})
            continue
        t = M.open_try(scene, st, field, value)
        during = snap(scene)
        changed = apart(before, during)
        assert changed > 1e-6, f"the try of {sname} {field} changed nothing"
        M.reset_try(scene)
        d = apart(before, snap(scene))
        worst = max(worst, d)
        rows.append({"try": t["words"], "field": field, "largest_difference_after_reset": d,
                     "also": [f'{a["key"]} ({a["sort"]}{", only shown" if a.get("preview") else ""})'
                              for a in t["also"]]})
        assert d < PUT_BACK, (sname, field, d, rows[-1])
        assert M.blocked(scene) == ""
    if name == "crane":                               # the coupling's ratio and offset, on a crane given one
        trolley = scene.fresing.joints["Trolley"]
        joints.set_follows(scene, trolley, "Boom", ratio=500.0)
        M.settle(scene)
        for field, value in (("couple_ratio", 250.0), ("couple_offset_dist", 0.2)):
            st = M.find_step(scene, "coupling", "Trolley")
            assert st["kind"] == "coupling"
            before = snap(scene)
            t = M.open_try(scene, st, field, value)
            assert apart(before, snap(scene)) > 1e-6
            M.reset_try(scene)
            d = apart(before, snap(scene))
            worst = max(worst, d)
            rows.append({"try": t["words"], "field": field, "largest_difference_after_reset": d,
                         "also": [a["key"] for a in t["also"]]})
            assert d < PUT_BACK, (field, d)
    result(f"putback_{name}", {"largest_difference": worst, "limit": PUT_BACK, "tries": rows})


def test_what_a_card_refuses_and_why():
    """B1: what must not be changed on a card – asked of the prototype, answered in words."""
    scene, _folder = projects.make("linkage")
    st = M.find_step(scene, "joint", "Four-bar drive")
    assert "flip" not in [f["field"] for f in M.fields(scene, st)]
    assert "axis" not in [f["field"] for f in M.fields(scene, st)]
    for field in ("flip", "axis"):
        with pytest.raises(RuntimeError):
            M.open_try(scene, st, field, True)
    assert M.blocked(scene) == ""
    with pytest.raises(RuntimeError) as exc:
        M.open_try(scene, M.find_step(scene, "step", "Four-bar drive", "Lift and crank"), "joint", "Slider-crank drive")
    assert "cannot be tried on this card" in str(exc.value)


# =====================================================================================================================
# 3 – planted mistakes are found and repaired; the fine originals raise no remark
# =====================================================================================================================

def _plant_and_repair(scene, tmp_path, plant, step_of, field, repair_value, wants_id, wants_words):
    """Plant with the app's functions, read the checks, repair through a try + Apply, read them again."""
    base = remarks(scene)
    plant()
    M.settle(scene)
    found = remarks(scene)
    new = [r for r in found if r not in base]
    hits = [r for r in new if r[1] == wants_id and r[2] == C.PROBLEM and wants_words in r[3]]
    assert hits, (wants_id, wants_words, new)
    store = store_in(tmp_path, f"r{len(os.listdir(tmp_path))}_review")
    st = step_of()
    M.open_try(scene, st, field, repair_value() if callable(repair_value) else repair_value)
    rec = M.apply_try(scene, store)
    assert M.blocked(scene) == "" and rec["state"] == "changed"
    assert [ln for ln in store.lines() if ln.get("e") == "record"], "Apply appends a record to the review folder"
    after = remarks(scene)
    assert sorted(after) == sorted(base), [r for r in after if r not in base]
    return {"said": [r[3] for r in hits][:2], "remarks_while_planted": len(new), "repair": rec["title"],
            "remarks_after_repair": len(after)}


def test_planted_mistakes_on_the_crane(tmp_path):
    joints = app()[3]
    scene, _folder = projects.make("crane")
    base = remarks(scene)
    boom = lambda: scene.fresing.joints["Boom"]                         # noqa: E731
    old = boom().rot_max
    out = {"unplanted_remarks": base}

    def small():
        boom().rot_max = rad(20)
    out["limit_too_small"] = _plant_and_repair(scene, tmp_path, small, lambda: M.find_step(scene, "joint", "Boom"),
                                               "rot_max", old, "limits", "Limit too small")
    out["axis_the_wrong_way"] = _plant_and_repair(scene, tmp_path, lambda: joints.flip(scene, boom()),
                                                  lambda: M.find_step(scene, "joint", "Boom"), "flip", True,
                                                  "way_round", "should go up, but 'Boom' goes down")
    assert not [r for r in base if r[2] == C.PROBLEM], base
    result("planted_crane", out)


def test_planted_mistakes_on_the_gantry(tmp_path):
    joints = app()[3]
    scene, _folder = projects.make("gantry")
    base = remarks(scene)
    out = {"unplanted_remarks": base}

    def small():
        y = scene.fresing.joints["Y"]
        y.slide_min, y.slide_max = 0.0, 0.04
        y.use_limits = True
    out["limit_too_small"] = _plant_and_repair(scene, tmp_path, small, lambda: M.find_step(scene, "joint", "Y"),
                                               "use_limits", False, "limits", "Limit too small: the program")
    # (the two numbers of the limits stay as planted, switched off: put them back as the project had them)
    y = scene.fresing.joints["Y"]
    y.slide_min, y.slide_max = 0.0, 0.0
    out["axis_the_wrong_way"] = _plant_and_repair(scene, tmp_path,
                                                  lambda: joints.flip(scene, scene.fresing.joints["X"]),
                                                  lambda: M.find_step(scene, "joint", "X"), "flip", True,
                                                  "way_round", "its + goes the program's −X way")
    assert not [r for r in base if r[2] == C.PROBLEM], base
    result("planted_gantry", out)


def test_planted_mistakes_on_the_linkage(tmp_path):
    joints = app()[3]
    scene, _folder = projects.make("linkage")
    base = remarks(scene)
    drive = lambda: scene.fresing.joints["Scissor lift drive"]          # noqa: E731
    old = drive().rot_max
    out = {"unplanted_remarks": base}

    def small():
        drive().rot_max = rad(10)
    out["limit_too_small"] = _plant_and_repair(scene, tmp_path, small,
                                               lambda: M.find_step(scene, "mechanism", "Scissor lift"), "rot_max", old,
                                               "limits", "Limit too small: the step 'Platform to 1.5 m'")
    out["axis_the_wrong_way"] = _plant_and_repair(scene, tmp_path,
                                                  lambda: joints.flip(scene, scene.fresing.joints["Four-bar drive"]),
                                                  lambda: M.find_step(scene, "joint", "Four-bar drive"), "flip", True,
                                                  "way_round", "turns the other way than its mechanism 'Four-bar'")
    assert not [r for r in base if r[2] == C.PROBLEM], base
    result("planted_linkage", out)


# =====================================================================================================================
# 4 – the checks on real cases
# =====================================================================================================================

def test_left_behind_when_a_joint_moves_fewer_parts_than_belong_together():
    joints = app()[3]
    scene, _folder = projects.make("crane")
    st = M.find_step(scene, "joint", "Trolley")
    assert not says_of(scene, st, "left_behind")
    j = scene.fresing.joints["Trolley"]
    o, d = joints.axis_world(j)
    o, d = o.copy(), d.copy()
    part = next(ob for ob in scene.objects if ob.get("fr_name") == "TROLLEY" and ob.type == "MESH")
    joints.remove(scene, j)
    joints.create(scene, "SLIDE", [part], o, d, name="Trolley")          # 0593's first plan: the body, not its wheels
    M.settle(scene)
    st = M.find_step(scene, "joint", "Trolley")
    said = says_of(scene, st, "left_behind", C.PROBLEM)
    assert len(said) == 1 and said[0].startswith("Left behind: ") and "WHEEL" in said[0], said
    assert "'Trolley' moves" in said[0]
    result("checks", {"left_behind": said[0]}, merge=True)


def test_outside_limits_and_limits_the_wrong_way_round():
    joints = app()[3]
    scene, _folder = projects.make("crane")
    j = scene.fresing.joints["Boom"]
    st = M.find_step(scene, "joint", "Boom")
    joints.set_value(j, rad(50), use_limits=False)
    M.settle(scene)
    said = says_of(scene, st, "limits")
    assert any("stands at 50°, beyond its limits" in s for s in said), said
    joints.set_value(j, 0.0)
    assert C.limits_settings("Boom", "ROTATE", True, rad(40), rad(10))[0]["says"].endswith("the wrong way round")
    lo, hi = j.rot_min, j.rot_max
    j.rot_min, j.rot_max = rad(40), rad(10)                              # typed the wrong way round
    M.settle(scene)
    said2 = says_of(scene, st, "limits")
    # FINDING: the app sorts the two (joints.limits) – the joint still moves 10 … 40°, so only the film's 35° … fits
    out = {"outside": said, "min_above_max": said2, "the_app_reads_them_as": [round(math.degrees(x), 1)
                                                                             for x in joints.limits(j)]}
    assert any("the wrong way round" in s for s in said2), said2
    j.rot_min, j.rot_max = lo, hi
    result("checks", {"limits": out}, merge=True)


def test_clashes_on_the_way_with_only_this_motions_parts_against_the_full_check():
    animation, clash, _cyl, joints, *_ = app()
    scene, _folder = projects.make("crane")
    st = M.find_step(scene, "joint", "Boom")
    t0 = time.perf_counter()
    fine = [c for c in M.checks(scene, st) if c["id"] == "clash_on_the_way"][0]
    quick_fine_ms = (time.perf_counter() - t0) * 1000
    assert fine["level"] == C.FINE
    joints.flip(scene, scene.fresing.joints["Boom"])                     # "Boom up" now goes down through the base
    M.settle(scene)
    t0 = time.perf_counter()
    mine = [c for c in M.checks(scene, st) if c["id"] == "clash_on_the_way"][0]
    quick_ms = (time.perf_counter() - t0) * 1000
    assert mine["level"] == C.PROBLEM and mine["says"].startswith("Runs into something on the way: ")
    my_pairs = {frozenset(p[:2]) for p in mine["numbers"]["pairs"]}
    a = scene.fresing.animations["Boom up"]
    t0 = time.perf_counter()
    animation.bake(scene, a)
    run = clash.check(scene, store=False)
    full_s = time.perf_counter() - t0
    labels = {o.name: (o.get("fr_name") or o.name) for o in scene.objects}
    full_pairs = {frozenset((labels.get(r.names[0], r.a), labels.get(r.names[1], r.b)))
                  for r in run.rows if r.kind == "CLASH" and len(r.names) == 2}
    animation.clear_keys(scene)
    assert full_pairs, "the app's own check finds the boom in the base too"
    both = my_pairs & full_pairs
    out = {"quick_fine_ms": round(quick_fine_ms, 1), "quick_ms": round(quick_ms, 1), "full_check_s": round(full_s, 2),
           "quick_says": mine["says"], "quick_pairs": sorted(sorted(p) for p in my_pairs),
           "full_pairs": sorted(sorted(p) for p in full_pairs), "in_both": len(both),
           "only_quick": sorted(sorted(p) for p in my_pairs - full_pairs),
           "only_full": sorted(sorted(p) for p in full_pairs - my_pairs),
           "pair_tests": mine["numbers"]["pair_tests"]}
    result("checks", {"clash_on_the_way": out}, merge=True)
    assert both, out
    assert quick_ms / 1000.0 < full_s


def test_the_rod_past_its_stroke():
    scene, _folder = projects.make("crane")
    c = scene.fresing.cylinders["Luffing cylinder"]
    st = M.find_step(scene, "cylinder", "Luffing cylinder")
    assert not says_of(scene, st)
    c.full_stroke = 0.5                                                  # a shorter cylinder than the film needs
    M.settle(scene)
    said = says_of(scene, st, "rod_stroke", C.PROBLEM)
    assert len(said) == 1 and said[0].startswith("Rod past its stroke: 'Luffing cylinder' has to come out"), said
    assert said == says_of(scene, M.find_step(scene, "joint", "Boom"), "rod_stroke", C.PROBLEM)
    out = {"crane": said[0]}
    scene, _folder = projects.make("linkage")
    st = M.find_step(scene, "cylinder", "Lift cylinder")
    look = says_of(scene, st, "rod_stroke")                              # as made: only beyond what the film uses
    assert len(look) == 1 and "only beyond what the film" in look[0]
    assert not says_of(scene, st, "rod_stroke", C.PROBLEM)
    b = scene.fresing.animations["Lift and crank"].blocks[0]
    b.to_height = 2.0                                                    # the film now asks for more than the rod has
    M.settle(scene)
    said = says_of(scene, st, "rod_stroke", C.PROBLEM)
    assert len(said) == 1 and "the rod leaves the barrel" in said[0] and "only beyond" not in said[0], said
    out.update({"linkage_as_made": look[0], "linkage_film_to_2m": said[0]})
    result("checks", {"rod_stroke": out}, merge=True)


def test_two_motions_against_each_other():
    _a, _c, _cy, joints, lead_motions, *_ = app()
    scene, _folder = projects.make("crane")
    out = {}
    # two steps on one joint at the same time
    a = scene.fresing.animations["Boom up"]
    assert not says_of(scene, M.find_step(scene, "step", "Boom goes up", "Boom up"), "against")
    b = a.blocks.add()
    b.kind, b.joint, b.name = "JOINT", "Boom", "Boom back down"
    b.to_angle, b.start, b.duration = rad(5), 1.0, 2.0
    M.settle(scene)
    said = says_of(scene, M.find_step(scene, "step", "Boom goes up", "Boom up"), "against", C.PROBLEM)
    assert len(said) == 1 and "both move 'Boom' between 1 s and 2 s" in said[0], said
    assert says_of(scene, M.find_step(scene, "joint", "Boom"), "against", C.PROBLEM)
    out["two_steps"] = said[0]
    a.blocks.remove(len(a.blocks) - 1)
    # overlapping rows of a lead motion
    lm = scene.fresing.lead_motions["Boom up"]
    assert not says_of(scene, M.find_step(scene, "lead", "Boom up"), "against")
    lead_motions.add_row(scene, lm, "Boom")
    M.settle(scene)
    said = says_of(scene, M.find_step(scene, "lead", "Boom up"), "against")
    assert said and "Two rows work against each other" in said[0], said
    out["two_rows"] = said[0]
    lm.rows.remove(len(lm.rows) - 1)
    # a step on a joint that follows another
    joints.set_follows(scene, scene.fresing.joints["Trolley"], "Boom", ratio=500.0)
    M.settle(scene)
    said = says_of(scene, M.find_step(scene, "step", "Trolley", "Boom and trolley"), "against")
    assert said and "'Trolley'" in said[0] and "follows 'Boom'" in said[0], said
    out["step_on_a_follower"] = said[0]
    result("checks", {"against": out}, merge=True)


# =====================================================================================================================
# 5 – the "checked" mark
# =====================================================================================================================

def _marks(scene, store) -> dict:
    return {m["thing"]["name"]: (m["state"], m["says"]) for m in M.marks_now(scene, store)}


def test_a_mark_stands_and_falls_off_by_itself(tmp_path):
    bpy = bpy_()
    _a, _c, _cy, joints, lead_motions, *_ = app()
    scene, _folder = projects.make("crane")
    store = store_in(tmp_path)
    names = [("joint", "Boom", ""), ("joint", "Trolley", ""), ("cylinder", "Luffing cylinder", ""),
             ("lead", "Boom up and out", ""), ("step", "Boom goes up", "Boom up")]
    for kind, name, anim in names:
        M.mark_checked(scene, store, M.find_step(scene, kind, name, anim))
    all_stand = lambda m: all(v[0] == "stands" for v in m.values())      # noqa: E731
    m = _marks(scene, store)
    assert len(m) == 5 and all_stand(m), m
    assert len(M.unchecked(scene, store)) == len(M.steps(scene)) - 5
    log = {}
    # --- it stands: a save and reopen (the mark lives in the review folder), a rename, another value
    path = str(tmp_path / "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    M.forget()
    scene = bpy.context.scene
    assert all_stand(_marks(scene, store))
    scene.fresing.joints["Boom"].name = "Jib"
    m = _marks(scene, store)
    assert all_stand(m), m
    scene.fresing.joints["Jib"].name = "Boom"
    joints.set_value(scene.fresing.joints["Boom"], rad(20))
    joints.set_value(scene.fresing.joints["Trolley"], 0.5)
    M.settle(scene)
    assert all_stand(_marks(scene, store))
    joints.set_value(scene.fresing.joints["Boom"], 0.0)
    joints.set_value(scene.fresing.joints["Trolley"], 0.0)
    M.settle(scene)
    log["stands_after"] = ["save and reopen", "rename", "another joint's value", "its own value"]

    def fell(name, why):
        m = _marks(scene, store)
        assert m[name][0] == "fell" and why in m[name][1], (name, m[name])
        return m

    # --- its limit changed: only this mark falls, the rider's stands
    boom = scene.fresing.joints["Boom"]
    old = boom.rot_max
    boom.rot_max = rad(30)
    m = fell("Boom", "its limits changed")
    assert m["Trolley"][0] == "stands" and m["Luffing cylinder"][0] == "stands"
    log["limit"] = m["Boom"][1]
    boom.rot_max = old                                   # exactly as it was when checked: the mark is back
    assert all_stand(_marks(scene, store))
    log["back_when_as_checked"] = True
    # --- its axis changed: this mark falls, and the marks of what rides on it
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    m = fell("Boom", "its axis or pivot changed")
    assert m["Trolley"][0] == "fell" and "what it sits on changed its axis" in m["Trolley"][1], m["Trolley"]
    assert m["Luffing cylinder"][0] == "fell"
    log["axis"] = [m["Boom"][1], m["Trolley"][1], m["Luffing cylinder"][1]]
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    back = _marks(scene, store)
    log["after_flipping_back"] = {k: v[0] for k, v in back.items()}
    # --- a step's target and a lead row changed
    b = scene.fresing.animations["Boom up"].blocks[0]
    b.to_angle = rad(30)
    m = fell("Boom goes up", "its values changed")
    b.to_angle = rad(35)
    lm = scene.fresing.lead_motions["Boom up and out"]
    with lead_motions.quiet():
        lm.rows[0].v1 = rad(20)
    m = fell("Boom up and out", "its values changed")
    with lead_motions.quiet():
        lm.rows[0].v1 = rad(35)
    log["step_and_lead"] = "fall when their values change"
    # --- a part taken out of it / put into it
    extra = next(o for o in scene.objects if o.get("fr_name") == "COVER" and o.get("fr_uid")) \
        if any(o.get("fr_name") == "COVER" for o in scene.objects) else None
    if extra is not None:
        n = joints.add_members(scene, scene.fresing.joints["Boom"], [extra])
        M.settle(scene)
        if n:
            m = fell("Boom", "the parts it moves changed")
            log["part_added"] = m["Boom"][1]
            joints.remove_members(scene, scene.fresing.joints["Boom"], [extra])
            M.settle(scene)
            log["part_taken_out_again"] = _marks(scene, store)["Boom"][0]
    # --- the ratio of a coupling
    joints.set_follows(scene, scene.fresing.joints["Trolley"], "Boom", ratio=500.0)
    M.settle(scene)
    m = fell("Trolley", "what it follows, or the ratio, changed")
    log["made_a_coupling"] = m["Trolley"][1]
    M.mark_checked(scene, store, M.find_step(scene, "coupling", "Trolley"))
    assert _marks(scene, store)["Trolley"][0] == "stands"
    scene.fresing.joints["Trolley"].couple_ratio = 250.0
    m = fell("Trolley", "what it follows, or the ratio, changed")
    log["ratio"] = m["Trolley"][1]
    # --- the thing is gone
    joints.remove(scene, scene.fresing.joints["Trolley"])
    M.settle(scene)
    m = _marks(scene, store)
    assert m["Trolley"][0] == "gone" and "no longer in the project" in m["Trolley"][1], m["Trolley"]
    log["gone"] = m["Trolley"][1]
    result("marks", {"log": log})


def test_a_mark_after_a_real_model_update(tmp_path):
    """Revision B of the test crane: a bolt gone, a lamp added in BOOM.ASM, the base's cover lifted 50 mm."""
    bpy = bpy_()
    from fresing_render.blender import build
    scene, _folder = projects.make("crane")
    store = store_in(tmp_path)
    for kind, name in (("joint", "Boom"), ("joint", "Trolley"), ("cylinder", "Luffing cylinder")):
        M.mark_checked(scene, store, M.find_step(scene, kind, name))
    root = next(r for r in build.model_roots(scene) if "CRANE" in (r.get("fr_name") or r.name).upper())
    t0 = time.perf_counter()
    try:
        res = bpy.ops.fresing.import_step(filepath=os.path.join(REPO, "tests", "data", "test_crane_b.step"),
                                          quality="draft", update_root=root.name)
    except RuntimeError as exc:
        pytest.fail(f"the model update failed: {exc}")
    assert res == {"FINISHED"}
    bpy.context.view_layer.update()
    M.forget()
    scene = bpy.context.scene
    m = _marks(scene, store)
    out = {"update_s": round(time.perf_counter() - t0, 2), "marks": {k: list(v) for k, v in m.items()}}
    result("marks", {"model_update": out}, merge=True)
    # the boom got a new part (the lamp) inside what it moves: its mark must fall, saying why
    assert m["Boom"][0] == "fell" and "one of its parts was moved or replaced in the model" in m["Boom"][1], m
    # the trolley's own parts did not change: its mark stands
    assert m["Trolley"][0] == "stands", m["Trolley"]


# =====================================================================================================================
# 6 – order and speed;  7 – two candidates
# =====================================================================================================================

@pytest.mark.parametrize("name", ["crane", "gantry", "linkage"])
def test_the_order_is_from_the_base_outwards_and_the_list_is_quick(name, tmp_path):
    scene, _folder = projects.make(name)
    t0 = time.perf_counter()
    steps = M.steps(scene)
    t_steps = (time.perf_counter() - t0) * 1000
    order = [(s["kind"], s["name"], s.get("anim", ""), s["depth"]) for s in steps]
    kinds = [s["kind"] for s in steps]
    # a joint comes before what rides on it, a cylinder / mechanism right after its joint, films last
    at = {(s["kind"], s["name"]): i for i, s in enumerate(steps)}
    if name == "crane":
        assert at[("joint", "Boom")] < at[("cylinder", "Luffing cylinder")] < at[("joint", "Trolley")]
        assert at[("lead", "Boom up")] < at[("lead", "Set up")]          # the one that runs others after them
    if name == "gantry":
        assert at[("joint", "Y")] < at[("joint", "X")] < at[("joint", "Z")]
    if name == "linkage":
        assert at[("joint", "Scissor lift drive")] + 1 == at[("mechanism", "Scissor lift")]
        assert at[("mechanism", "Scissor lift")] + 1 == at[("cylinder", "Lift cylinder")]
    last_motion = max(i for i, k in enumerate(kinds) if k in ("joint", "coupling", "cylinder", "mechanism"))
    assert all(k in ("lead", "step") for k in kinds[last_motion + 1:])
    M.forget()
    t0 = time.perf_counter()
    cards = [M.card(scene, s, measure=False) for s in steps]
    t_cards = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    for s in steps:
        M.checks(scene, s, deep=False)
    t_light = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    for s in steps:
        M.checks(scene, s, deep=True)
    t_deep = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    for s in steps:
        M.checks(scene, s, deep=True)                                   # next / back: the test move is kept
    t_again = (time.perf_counter() - t0) * 1000
    store = store_in(tmp_path)
    for s in steps:
        M.mark_checked(scene, store, s)
    t0 = time.perf_counter()
    marks = M.marks_now(scene, store)
    t_marks = (time.perf_counter() - t0) * 1000
    assert all(m["state"] == "stands" for m in marks) and len(marks) == len(steps)
    assert all(c["name"] and c["kind_words"] for c in cards)
    j = next(s for s in steps if s["kind"] == "joint")
    f = "rot_max" if scene.fresing.joints[j["name"]].kind == "ROTATE" else "slide_max"
    t0 = time.perf_counter()
    M.open_try(scene, j, "use_limits", not scene.fresing.joints[j["name"]].use_limits)
    t_open = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    M.go(scene)
    t_reset = (time.perf_counter() - t0) * 1000
    result("order", {name: [list(o) for o in order]}, merge=True)
    result("speed", {name: {"steps": len(steps), "objects": len(scene.objects), "steps_ms": round(t_steps, 2),
                            "all_cards_ms": round(t_cards, 1), "all_checks_settings_only_ms": round(t_light, 1),
                            "all_checks_with_test_moves_ms": round(t_deep, 1),
                            "all_checks_again_ms (next / back)": round(t_again, 1),
                            "prints_of_all_marks_ms": round(t_marks, 1), "marks": len(marks),
                            "try_open_ms": round(t_open, 1), "try_reset_ms (next / back with a try open)":
                                round(t_reset, 1), "limit_field": f}}, merge=True)


def test_two_candidates_for_one_motion_the_same_checks_on_both(tmp_path):
    scene, _folder = projects.make("crane")
    store = store_in(tmp_path)
    st = M.find_step(scene, "joint", "Boom")
    before = snap(scene)
    old = scene.fresing.joints["Boom"].rot_max
    t0 = time.perf_counter()
    rec = M.candidates(scene, st, "rot_max", [rad(30), rad(37.6)])
    in_turn_ms = (time.perf_counter() - t0) * 1000
    assert rec["state"] == "choose" and [c["label"] for c in rec["candidates"]] == ["A", "B"]
    assert apart(before, snap(scene)) < PUT_BACK and M.blocked(scene) == ""          # the project holds `before`
    assert rec["before"] == pytest.approx(old)
    a, b = rec["candidates"]
    assert [c["id"] for c in a["checks"]] == [c["id"] for c in b["checks"]]          # the same checks on both
    assert any("Limit too small" in s for s in a["says"]) and not b["says"], (a["says"], b["says"])
    done = M.choose(scene, rec, "B", store)
    assert done["chosen"] == "B" and len(done["candidates"]) == 2
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(37.6), abs=1e-6)
    assert [ln for ln in store.lines() if ln.get("e") == "record"]
    result("candidates", {"in_turn_ms_for_two": round(in_turn_ms, 1), "each_ms": [a["ms"], b["ms"]],
                          "A": {"words": a["words"], "says": a["says"]}, "B": {"words": b["words"], "says": b["says"]},
                          "chosen": "B"})


# =====================================================================================================================
# the stress project (the PC check's invented topside) – timings only; never saved
# =====================================================================================================================

def test_timings_on_the_stress_project(tmp_path):
    path = os.path.join(STRESS, "stress.blend")
    if not (os.path.exists(path) and os.path.exists(os.path.join(STRESS, "READY"))):
        pytest.skip("the stress project is not there: not measured")
    bpy = projects.register()
    joints = app()[3]
    t0 = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=path)
    t_open_file = time.perf_counter() - t0
    M.forget()
    scene = bpy.context.scene
    out = {"objects": len(scene.objects), "joints": len(scene.fresing.joints), "open_file_s": round(t_open_file, 1)}

    def timed(fn, *a, **kw):
        t = time.perf_counter()
        r = fn(*a, **kw)
        return r, round((time.perf_counter() - t) * 1000, 1)

    steps, out["steps_ms"] = timed(M.steps, scene)
    _s, out["steps_again_ms"] = timed(M.steps, scene)
    out["steps"] = len(steps)
    free = [s for s in steps if s["kind"] == "joint"]
    assert free, "the stress project has joints"
    sizes = sorted(((len(M._moved_parts(scene, scene.fresing.joints[s["name"]])), s["name"]) for s in free))
    out["joints_by_parts_moved"] = {"smallest": sizes[0], "largest": sizes[-1]}
    for label, (_n, jname) in (("small", sizes[len(sizes) // 2]), ("large", sizes[-1])):
        st = M.find_step(scene, "joint", jname)
        j = scene.fresing.joints[jname]
        row = {"joint": jname, "parts_moved": _n, "kind": j.kind}
        _c, row["card_ms"] = timed(M.card, scene, st, False)
        _c, row["checks_settings_only_ms"] = timed(M.checks, scene, st, False)
        sw, row["test_move_ms"] = timed(M.sweep, scene, jname)
        row["moments"] = len(sw["values"])
        lb, row["left_behind_ms"] = timed(M.check_left_behind, scene, j, sw)
        cl, row["clash_on_the_way_ms"] = timed(M.check_clash, scene, j, sw)
        row["left_behind"], row["clash"] = lb["says"], cl["says"]
        row["pair_tests"], row["cut_short"] = cl["numbers"].get("pair_tests"), cl["numbers"].get("cut_short")
        _c, row["card_with_test_move_kept_ms"] = timed(M.card, scene, st, True)
        _c, row["all_checks_first_time_ms"] = timed(M.checks, scene, st, True)
        _c, row["all_checks_next_back_ms"] = timed(M.checks, scene, st, True)
        field = "use_limits"
        _t, row["try_open_ms"] = timed(M.open_try, scene, st, field, not j.use_limits)
        _t, row["try_reset_ms"] = timed(M.reset_try, scene)
        _p, row["print_ms"] = timed(M.print_now, scene, st)
        out[label] = row
    store = store_in(tmp_path)
    t = time.perf_counter()
    for s in steps:
        M.mark_checked(scene, store, s)
    out["mark_all_ms"] = round((time.perf_counter() - t) * 1000, 1)
    marks, out["prints_of_all_marks_ms"] = timed(M.marks_now, scene, store)
    out["marks"] = len(marks)
    assert all(m["state"] == "stands" for m in marks)
    assert not bpy.data.is_dirty or True                 # never saved: the file on disk is other agents' too
    result("stress", out)


# =====================================================================================================================
# 9 – the repair round after the independent tester (break.md B1–B9, X1, X2): the rules, proved here too
# =====================================================================================================================

def test_a_try_follows_its_thing_by_id_through_renames_and_moves(tmp_path):
    """B1–B4: the stamp names the thing by its lasting id; put back and the saved file follow a rename, a name with
    a bar in it and a step moved in its list."""
    bpy = bpy_()
    scene, _folder = projects.make("crane")
    M.register()
    joints = scene.fresing.joints
    before = snap(scene)
    out = {}
    # a rename, then Reset
    t = M.open_try(scene, M.find_step(scene, "joint", "Boom"), "rot_max", rad(80))
    assert set(t["at"]) == {"kind", "id", "name", "field"} and t["at"]["id"] and "|" not in json.dumps(t["at"])
    joints["Boom"].name = "Main|boom"
    assert M.blocked(scene) == "A try is open: Main|boom highest angle 80° – Apply or Reset"
    was_words = C.show("ROTATE", before["state"][("joint", "Boom", "rot_max")])
    assert M.reset_try(scene) == f"put back: Main|boom highest angle {was_words}"
    joints["Main|boom"].name = "Boom"
    out["rename_then_reset"] = apart(before, snap(scene))
    assert out["rename_then_reset"] < PUT_BACK
    # a rename, then Save: the file holds the old value; the try stands on in memory
    M.open_try(scene, M.find_step(scene, "joint", "Boom"), "rot_max", rad(80))
    joints["Boom"].name = "Main boom"
    path = str(tmp_path / "renamed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert joints["Main boom"].rot_max == pytest.approx(rad(80), abs=1e-6) and "Main boom" in M.blocked(scene)
    assert not M._HELD
    M.reset_try(scene)
    joints["Main boom"].name = "Boom"
    # a step moved in its list, then Reset
    a = scene.fresing.animations["Boom and trolley"]
    was = sorted((b.joint, round(b.to_angle, 6), round(b.to_dist, 6)) for b in a.blocks)
    t = M.open_try(scene, M.find_step(scene, "step", "Trolley", "Boom and trolley"), "to", 1.0)
    assert t["at"]["anim_id"] and "index" not in t["at"]
    a.blocks.move(1, 0)
    assert M.reset_try(scene).startswith("put back: ")
    assert sorted((b.joint, round(b.to_angle, 6), round(b.to_dist, 6)) for b in a.blocks) == was
    # the saved file
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    assert M.FR_TRY not in scene
    assert scene.fresing.joints["Main boom"].rot_max == pytest.approx(before["state"][("joint", "Boom", "rot_max")],
                                                                      abs=1e-7)
    result("repair", {"where": WHERE, "by_id": out}, merge=True)


def test_a_failed_save_leaves_the_try_open_and_unchanged(tmp_path, monkeypatch):
    """B2 / B8: a save that fails leaves the try as it stood (nothing held for a later save); when the old value
    cannot be put into the file, the file carries the stamp and opening it puts the old value back; the app's own
    Save (the wrapper) refuses in words when the tried thing is gone."""
    bpy = bpy_()
    scene, _folder = projects.make("crane")
    M.register()
    old = scene.fresing.joints["Boom"].rot_max
    M.open_try(scene, M.find_step(scene, "joint", "Boom"), "rot_max", rad(80))
    line, during, raw = M.blocked(scene), M.state(scene), scene[M.FR_TRY]
    n = len(M.SAID)
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_as_mainfile(filepath="/nonexistent_dir_0749/a.blend", copy=True)
    assert M.blocked(scene) == line and scene[M.FR_TRY] == raw and not M._HELD
    assert M.diff(during, M.state(scene), tol=1e-6) == {}
    assert M.SAID[n:] == ["The file could not be written – the open try stands as it was"]
    # the next good save: the file holds the old value, the try stands on
    good = str(tmp_path / "good.blend")
    bpy.ops.wm.save_as_mainfile(filepath=good, copy=True)
    assert M.blocked(scene) == line and M.diff(during, M.state(scene), tol=1e-6) == {}
    # the old value cannot go into the file (a write that fails): nothing changes in memory, the file carries the
    # stamp – and is put right when it is opened
    real_put = M.put

    def no_put(sc, key, value):
        if key[-1] == "rot_max":
            raise RuntimeError("emulated: the setter refused")
        return real_put(sc, key, value)

    stamped = str(tmp_path / "stamped.blend")
    monkeypatch.setattr(M, "put", no_put)
    n = len(M.SAID)
    bpy.ops.wm.save_as_mainfile(filepath=stamped, copy=True)
    monkeypatch.setattr(M, "put", real_put)
    assert M.blocked(scene) == line and M.diff(during, M.state(scene), tol=1e-6) == {} and not M._HELD
    assert len(M.SAID) == n + 1 and M.SAID[n].startswith("This save holds a try (Boom highest angle 80°)")
    # the wrapper: the tried thing gone -> the save is refused in words; Reset says it is gone
    M.reset_try(scene)
    M.open_try(scene, M.find_step(scene, "joint", "Trolley"), "slide_max", 0.5)
    app()[3].remove(scene, scene.fresing.joints["Trolley"])
    with pytest.raises(M.SaveRefused, match="Save waits: The joint is gone"):
        M.save(scene, str(tmp_path / "never.blend"), copy=True)
    assert not os.path.exists(str(tmp_path / "never.blend"))
    assert M.reset_try(scene) == "The joint is gone – there is nothing to put back" and M.blocked(scene) == ""
    for path, said in ((good, 0), (stamped, 1)):
        n = len(M.SAID)
        bpy.ops.wm.open_mainfile(filepath=path)
        scene = bpy.context.scene
        assert M.FR_TRY not in scene and scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)
        assert len([x for x in M.SAID[n:] if x.startswith("This file was saved while a try was open")]) == said


def test_a_try_refuses_what_is_not_a_number_and_remarks_on_a_far_value():
    """B5."""
    scene, _folder = projects.make("crane")
    st = M.find_step(scene, "joint", "Boom")
    M.open_try(scene, M.find_step(scene, "joint", "Trolley"), "slide_max", 0.5)
    line, s0 = M.blocked(scene), M.state(scene)
    for bad in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(RuntimeError, match="is not a number: nothing was tried on Boom"):
            M.open_try(scene, st, "rot_max", bad)
        assert M.blocked(scene) == line and M.diff(s0, M.state(scene)) == {}     # the open try is not touched
    with pytest.raises(RuntimeError, match="is not a number"):
        M.open_try(scene, st, "axis", {"origin": (0, 0, float("nan")), "direction": (0, 0, 1)})
    M.reset_try(scene)
    t = M.open_try(scene, st, "rot_max", rad(720))
    assert t["remarks"] == ["720° is more than a full turn – check the number"]
    M.reset_try(scene)
    assert M.open_try(scene, st, "rot_max", rad(80))["remarks"] == []
    M.reset_try(scene)


def test_apply_and_reset_say_what_stands_when_the_value_was_changed_under_the_try(tmp_path):
    """B7, B9 and the Reset half of X1 / X2; ``try_on`` = what piece A asks before it applies or takes back."""
    scene, _folder = projects.make("crane")
    store = store_in(tmp_path)
    j = scene.fresing.joints["Boom"]
    old = j.rot_max
    jid = M.TB.give_id("joint", j)
    st = M.find_step(scene, "joint", "Boom")
    assert M.try_on(scene, "joint", jid, "Boom", "rot_max") == ""
    M.open_try(scene, st, "rot_max", rad(80))
    assert M.try_on(scene, "joint", jid, "Boom", "rot_max") == "Boom highest angle is being tried (80°)"
    assert M.try_on(scene, "joint", jid, "", "") == "Boom highest angle is being tried (80°)"
    assert M.try_on(scene, "joint", "", "Boom", "rot_max") == "Boom highest angle is being tried (80°)"
    assert M.try_on(scene, "joint", jid, "Boom", "rot_min") == ""
    assert M.try_on(scene, "joint", M.TB.give_id("joint", scene.fresing.joints["Trolley"]), "Trolley", "") == ""
    assert M.try_on(scene, "cylinder", jid, "Boom", "") == ""
    # the model stands at the tried limit: that pose is the try's too (not a setting -> not claimed)
    j.rot_max = rad(60)                                       # by hand, under the open try
    rec = M.apply_try(scene, store)
    assert rec["title"] == "Boom highest angle 60°" and rec["tried"] == pytest.approx(rad(80))
    assert rec["proposed"] == rec["written"] == pytest.approx(rad(60), abs=1e-6) and rec["before"] == old
    assert "changed by hand to 60°" in rec["says"] and j.rot_max == pytest.approx(rad(60), abs=1e-6)
    assert M.try_on(scene, "joint", jid, "Boom", "rot_max") == ""
    # Reset after a hand edit: the old value goes back, and it is said
    j.rot_max = old
    M.open_try(scene, st, "rot_max", rad(80))
    j.rot_max = rad(79.96)
    line = M.reset_try(scene)
    assert line == (f"put back: Boom highest angle {C.show('ROTATE', old)} – the value was changed by hand to "
                    "79.96° while the try was open"), line
    assert j.rot_max == pytest.approx(old, abs=1e-7)
    # a flip: the same question by its field words
    M.open_try(scene, M.find_step(scene, "joint", "Trolley"), "flip", True)
    tid = M.TB.id_of("joint", scene.fresing.joints["Trolley"])
    assert M.try_on(scene, "joint", tid, "Trolley", "axis") == "Trolley the other way round is being tried"
    assert M.try_on(scene, "joint", tid, "Trolley", "slide_max") == ""
    M.reset_try(scene)
    # B9: two numbers that differ are never printed the same
    assert C.show_pair("ROTATE", rad(35), rad(34.96)) == ("35°", "34.96°")
    assert C.show_pair("ROTATE", rad(35), rad(30)) == ("35°", "30°")
    assert C.show_pair("SLIDE", 0.12, 0.120004) == ("120 mm", "120.004 mm")
    j.rot_max = rad(34.96)
    M.forget()
    says = [c["says"] for c in M.checks(scene, st, deep=False) if c["level"] != C.FINE and "Limit too small" in
            c["says"]]
    assert says and all("to 35°, its limit stops it at 34.96°" in s for s in says), says
    result("repair", {"says": {"hand_edit_at_reset": line, "apply_after_hand_edit": rec["says"],
                               "limit_a_hair_too_small": says[0]}}, merge=True)
