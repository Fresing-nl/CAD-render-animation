"""Task 0777 (review RV1): a try and its gate on real projects – the test tour's crane, mechanisms and gantry.

A tried value drives the model and nothing counts until Apply: every save writes the value from before the try (the
app's Save refuses, a save that cannot refuse writes the old value and puts the try back after), a file that still
carries a try (Blender's timer autosave, a crash file) opens with the old value and one line; Build, a render, the
queue and the exports wait; every button that changes the project waits; Reset puts back exactly; Apply writes its
record with the value read back. The study's tester's table (0749 B and r2 cases) is here case by case. Blender as a
module; the real-app Ctrl+Z / timer autosave test: tools/ui_test_review_try.py. The rules without Blender:
test_review_try_core.py."""

import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, logic, tour  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402
from fresing_render.core import review_try as C  # noqa: E402

PUT_BACK = 1e-5          # m / rad: the print's own step (0.01 mm) – the study's limit, decided before its first run
rad = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def _clean():
    yield
    for sc in bpy.data.scenes:
        if RT.STAMP in sc:
            del sc[RT.STAMP]
    RT._FRAMES.clear()


def _make(set_id, folder):
    ts = tour.SETS[set_id]
    scene = tour._fresh(ts.models, str(folder), ts.quality)
    ts.build(tour.Build(scene, str(folder), "0777"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    R.give_all(bpy.context.scene, RT.ID_KINDS)                          # as a try gives them: the snaps compare by id
    return bpy.context.scene


def _thing(scene, kind, name, inside=""):
    if kind == "step":
        an = scene.fresing.animations[inside]
        if name.startswith("#"):                                        # a step without a name: by its place
            return an.blocks[int(name[1:])], an
        return next(b for b in an.blocks if b.name == name), an
    if kind == "lead_row":
        lm = scene.fresing.lead_motions[inside]
        return lm.rows[int(name)], lm
    if kind == "joint":
        return next(j for j in scene.fresing.joints if j.name == name), None
    if kind == "mechanism":
        return next(m for m in scene.fresing.mechanisms if m.name == name), None
    if kind == "cylinder":
        return next(c for c in scene.fresing.cylinders if c.name == name), None
    if kind == "lead":
        return scene.fresing.lead_motions[name], None
    raise KeyError(kind)


def _try(scene, kind, name, field, value, inside=""):
    ref, ins = _thing(scene, kind, name, inside)
    return RT.open_try(scene, kind, ref, field, value, ins)


def snap(scene) -> dict:
    """Everything a try may touch: the values, every object's world place, own place and rest place."""
    RT.settle(scene)
    with logic.awake(scene):
        bpy.context.view_layer.update()
        world = {o.name: [float(x) for row in o.matrix_world for x in row] for o in scene.objects}
    basis = {o.name: [float(x) for row in o.matrix_basis for x in row] for o in scene.objects}
    rest = {o.name: [float(x) for x in (o.get("fr_rest_basis") or [])] for o in scene.objects}
    return {"state": RT.state(scene), "world": world, "basis": basis, "rest": rest}


def _num(v) -> list:
    if isinstance(v, (list, tuple)):
        return [float(x) for x in v]
    return [float(v)]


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
    for _k, (_at, x, y) in RT.diff(a["state"], b["state"], tol=0.0).items():
        if isinstance(x, (str, bool)) or isinstance(y, (str, bool)) or x is None or y is None:
            return math.inf
        worst = max([worst] + [abs(p - q) for p, q in zip(_num(x), _num(y))])
    return worst


def _store(tmp_path, name="p_review"):
    st = S.Store(str(tmp_path / name), {"id": "w-0777abcd", "name": "Reviewer"})
    st.make()
    return st


def _records(st) -> list:
    return [ln for ln in st.lines() if ln.get("e") in ("record", "record.set")]


# =====================================================================================================================
# 1 – a try never reaches a saved file
# =====================================================================================================================

SAVE_CASES = [("joint", "Boom", "", "rot_max", rad(80), "A try is open: Boom highest angle 80° – Apply or Reset"),
              ("joint", "Trolley", "", "flip", True, "A try is open: Trolley the other way round – Apply or Reset"),
              ("step", "Boom goes up", "Boom up", "to", rad(30),
               "A try is open: 'Boom goes up' target 30° – Apply or Reset")]


def test_a_try_never_reaches_a_saved_file(tmp_path):
    _make("crane", tmp_path)
    for i, (kind, name, inside, field, value, line) in enumerate(SAVE_CASES):
        scene = bpy.context.scene
        assert RT.blocked(scene) == ""
        before = snap(scene)
        _try(scene, kind, name, field, value, inside)
        assert RT.blocked(scene) == line
        during = snap(scene)
        assert apart(before, during) > 1e-6                              # the tried value drives the model
        path = str(tmp_path / f"saved_{i}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)                      # Blender's own save: cannot be refused
        assert RT.blocked(scene) == line                                # … the try stands again after the save
        assert apart(during, snap(scene)) < 1e-6
        said = RT.reset_try(scene)
        assert said.startswith("put back: ") and RT.blocked(scene) == ""
        bpy.ops.wm.open_mainfile(filepath=path)                         # the saved file: the old value, no stamp
        scene = bpy.context.scene
        assert RT.STAMP not in scene
        d = apart(before, snap(scene))
        assert d < PUT_BACK, (name, field, d)


def test_a_save_copy_and_a_failed_save_leave_the_try_as_it_is(tmp_path):
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    during = snap(scene)
    raw = scene[RT.STAMP]
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "copy.blend"), copy=True)
    assert scene[RT.STAMP] == raw and apart(during, snap(scene)) < 1e-6
    bad = str(tmp_path / "no such folder" / "x.blend")                  # the file cannot be written
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_as_mainfile(filepath=bad)
    assert scene[RT.STAMP] == raw and apart(during, snap(scene)) < 1e-6
    assert not RT._FRAMES


def test_a_file_that_carries_a_try_is_put_right_when_opened(tmp_path):
    """The timer autosave and a crash file are written without any save handler: they hold the stamp and the
    tried value. Opening one writes the old values back and says so once."""
    scene = _make("crane", tmp_path)
    before = snap(scene)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    path = str(tmp_path / "stamped.blend")
    RT.unregister_handlers()                                            # as the autosave: no handler asked
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        RT.reset_try(scene)
        bpy.ops.wm.open_mainfile(filepath=path)                         # control: the file really holds the try
        scene = bpy.context.scene
        assert RT.STAMP in scene and scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    finally:
        RT.register_handlers()
    n = len(RT.SAID)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    lines = [x for x in RT.SAID[n:] if x.startswith("This file was saved while a try was open")]
    assert len(lines) == 1 and "Boom highest angle 80°" in lines[0] and "put back" in lines[0]
    assert scene.fresing.last_message == lines[0]
    assert RT.STAMP not in scene and RT.blocked(scene) == ""
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)
    assert apart(before, snap(scene)) < PUT_BACK


def test_a_stamp_that_cannot_be_read_is_taken_off_with_a_line(tmp_path):
    scene = _make("crane", tmp_path)
    for raw in ("{half", json.dumps({"v": 99}), 5):
        scene[RT.STAMP] = raw
        assert RT.blocked(scene).startswith("A try is open whose mark cannot be read")
        line = RT.repair(scene)
        assert "cannot be read" in line and RT.STAMP not in scene


# =====================================================================================================================
# 2 – the gate
# =====================================================================================================================

def test_build_render_queue_and_exports_wait(tmp_path):
    from fresing_render.blender import ops_export_mesh, render, web3d
    scene = _make("crane", tmp_path)
    a = scene.fresing.animations["Boom up"]
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    line = "A try is open: Boom highest angle 80° – Apply or Reset"
    with pytest.raises(RT.TryOpen) as exc:
        animation.bake(scene, a)
    assert str(exc.value) == f"Build waits. {line}"
    assert not animation.has_keys(scene)
    with pytest.raises(RT.TryOpen):
        render.prepare_still(scene, scene.fresing, "draft")
    with pytest.raises(RT.TryOpen):
        web3d.Job(scene, str(tmp_path / "m.glb"))
    assert ops_export_mesh.why_not(bpy.context, "ALL") == f"The export waits. {line}"
    from fresing_render.blender import backups
    assert backups.wait_reason(scene) == "a try is open"
    RT.reset_try(scene)
    assert ops_export_mesh.why_not(bpy.context, "ALL") == ""
    animation.bake(scene, a)                                            # no try: Build works
    with pytest.raises(RT.TryRefused) as exc:                           # a built film holds the joints
        _try(scene, "joint", "Boom", "rot_max", rad(80))
    assert "is built" in str(exc.value)
    animation.clear_keys(scene)


def test_buttons_that_change_the_project_wait_and_looking_ones_do_not(tmp_path):
    from fresing_render.blender import registry
    gated = {c.bl_idname for c in registry.classes() if isinstance(c, type) and issubclass(c, bpy.types.Operator)
             and RT.gated(c)}
    for idname in ("fresing.save", "fresing.save_as", "fresing.save_copy", "fresing.render", "fresing.render_view",
                   "fresing.web3d_export", "fresing.export_mesh", "fresing.queue_start", "fresing.copy",
                   "fresing.backup_now", "fresing.anim_build", "fresing.block_duplicate", "fresing.block_target",
                   "fresing.model_rename"):
        assert idname in gated, idname
    for idname in ("fresing.review_try", "fresing.review_try_apply", "fresing.review_try_reset", "fresing.show_all",
                   "fresing.joint_value", "fresing.pose_apply", "fresing.panel_toggle"):
        assert idname not in gated, idname
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    n = len(RT.SAID)
    res = bpy.ops.fresing.anim_build()
    assert res == {"CANCELLED"}
    assert RT.SAID[n:] and RT.SAID[-1].endswith("waits. A try is open: Boom highest angle 80° – Apply or Reset")
    assert not animation.has_keys(scene)
    a = scene.fresing.animations["Boom up"]
    blocks = len(a.blocks)
    scene.fresing.anim_index = list(scene.fresing.animations).index(a)
    assert bpy.ops.fresing.block_duplicate() == {"CANCELLED"}      # Duplicate step would keep a tried value
    assert len(a.blocks) == blocks
    assert bpy.ops.fresing.show_all() == {"FINISHED"}                   # looking is fine under a try
    assert bpy.ops.fresing.review_try_reset() == {"FINISHED"}
    assert RT.blocked(scene) == ""


def test_the_apps_save_refuses_and_names_the_try(tmp_path):
    scene = _make("crane", tmp_path)
    path = str(tmp_path / "proj.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    mtime = os.path.getmtime(path)
    assert bpy.ops.fresing.save() == {"CANCELLED"}
    assert os.path.getmtime(path) == mtime
    assert "Save waits. A try is open: Boom highest angle 80°" in RT.SAID[-1]


def test_one_try_at_a_time_and_try_on(tmp_path):
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    bid = R.id_of("joint", boom)
    assert RT.try_on(scene, "joint", bid, "Boom", "rot_max") == "Boom highest angle is being tried (80°)"
    assert RT.try_on(scene, "joint", bid, "Boom")                         # the thing is locked, not only its value
    assert RT.try_on(scene, "joint", bid, "Boom", "rot_min") == ""
    assert RT.try_on(scene, "joint", R.id_of("joint", scene.fresing.joints["Trolley"]), "Trolley") == ""
    t2 = _try(scene, "joint", "Trolley", "flip", True)
    assert t2["said"].startswith("put back: Boom highest angle") and "Trolley" in RT.blocked(scene)
    assert boom.rot_max != pytest.approx(rad(80))
    RT.reset_try(scene)


# =====================================================================================================================
# 3 – put-back is exact for every field a card can try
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
                ("lead_row", "0", "Boom up and out", "v1", rad(20)),
                ("lead_row", "1", "Boom up and out", "end", 80.0),
                ("lead_row", "0", "Boom up and out", "easing", "LINEAR"), ("lead", "Boom up and out", "", "seconds", 6.0),
                ("step", "Boom goes up", "Boom up", "to", rad(30)), ("step", "Boom goes up", "Boom up", "duration", 3.0),
                ("step", "Boom goes up", "Boom up", "start", 1.0),
                ("step", "Boom goes up", "Boom up", "easing", "LINEAR"),
                ("step", "Boom goes up", "Boom up", "enabled", False),
                ("step", "#1", "Boom and trolley", "to", 1.0)]
    if name == "gantry":
        return [("joint", "Y", "", "value", 0.05), ("joint", "Y", "", "use_limits", True),
                ("joint", "Y", "", "slide_max", 0.04), ("joint", "X", "", "flip", True),
                ("joint", "Z", "", "axis", {"origin": [0.1, 0.1, 0.3], "direction": [0.0, 0.1, 1.0]})]
    return [("joint", "Scissor lift drive", "", "value", rad(30)),
            ("joint", "Scissor lift drive", "", "rot_max", rad(40)),
            ("mechanism", "Scissor lift", "", "rot_max", rad(40)),
            ("mechanism", "Scissor lift", "", "use_limits", False),
            ("joint", "Four-bar drive", "", "value", rad(40)), ("joint", "Slider-crank drive", "", "use_limits", True),
            ("cylinder", "Lift cylinder", "", "full_stroke", 0.3),
            ("step", "Platform to 1.5 m", "Lift and crank", "to", 1.0),
            ("step", "#2", "Lift and crank", "to", rad(90))]


@pytest.mark.parametrize("name", ["crane", "gantry", "linkage"])
def test_put_back_is_exact_for_every_field(name, tmp_path):
    scene = _make(name, tmp_path)
    tried = refused = 0
    for kind, sname, inside, field, value in _cases(name):
        before = snap(scene)
        ref, ins = _thing(scene, kind, sname, inside)
        if field not in [f["field"] for f in RT.fields(scene, kind, ref)]:     # not offered: said, nothing moves
            with pytest.raises(RT.TryRefused):
                RT.open_try(scene, kind, ref, field, value, ins)
            assert apart(before, snap(scene)) < PUT_BACK and RT.blocked(scene) == ""
            refused += 1
            continue
        t = RT.open_try(scene, kind, ref, field, value, ins)
        assert apart(before, snap(scene)) > 1e-6, f"the try of {sname} {field} changed nothing"
        said = RT.reset_try(scene)
        assert said.startswith("put back: "), said
        d = apart(before, snap(scene))
        assert d < PUT_BACK, (sname, field, d, t["also"])
        assert RT.blocked(scene) == ""
        tried += 1
    assert tried >= 5
    if name == "crane":                               # the coupling's ratio and offset, on a crane given one
        trolley = scene.fresing.joints["Trolley"]
        joints.set_follows(scene, trolley, "Boom", ratio=500.0)
        RT.settle(scene)
        for field, value in (("couple_ratio", 250.0), ("couple_offset_dist", 0.2)):
            before = snap(scene)
            RT.open_try(scene, "joint", scene.fresing.joints["Trolley"], field, value)
            assert apart(before, snap(scene)) > 1e-6
            RT.reset_try(scene)
            assert apart(before, snap(scene)) < PUT_BACK, field


def test_what_cannot_be_tried_is_refused_in_words(tmp_path):
    scene = _make("linkage", tmp_path)
    j = scene.fresing.joints["Four-bar drive"]
    offered = [f["field"] for f in RT.fields(scene, "joint", j)]
    assert "flip" not in offered and "axis" not in offered
    with pytest.raises(RT.TryRefused) as exc:
        RT.open_try(scene, "joint", j, "flip", True)
    assert "drives a mechanism" in str(exc.value)
    with pytest.raises(RT.TryRefused) as exc:
        RT.open_try(scene, "joint", j, "kind", "SLIDE")
    assert "another joint" in str(exc.value)
    for bad in (float("nan"), float("inf")):
        with pytest.raises(RT.TryRefused) as exc:
            RT.open_try(scene, "joint", j, "value", bad)
        assert "not a number" in str(exc.value)
    assert RT.blocked(scene) == ""


# =====================================================================================================================
# 4 – Apply: the record with the value read back
# =====================================================================================================================

def test_apply_keeps_the_value_and_writes_its_record(tmp_path):
    scene = _make("crane", tmp_path)
    st = _store(tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    rec = RT.apply_try(scene, st)
    assert RT.blocked(scene) == "" and RT.STAMP not in scene
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    lines = _records(st)
    assert [ln["e"] for ln in lines] == ["record", "record.set"]
    body = lines[0]["b"] if "b" in lines[0] else lines[0]
    text = json.dumps(lines, ensure_ascii=False)
    assert "Boom highest angle 80°" in text and R.id_of("joint", scene.fresing.joints["Boom"]) in text
    assert rec["before"] == pytest.approx(old) and rec["written"] == pytest.approx(rad(80), abs=1e-6)
    assert body


def test_apply_puts_back_what_was_only_shown(tmp_path):
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    v0 = joints.get_value(boom)
    _try(scene, "step", "Boom goes up", "to", rad(30), "Boom up")       # the model is shown at the new target
    assert joints.get_value(boom) == pytest.approx(rad(30), abs=1e-5)
    RT.apply_try(scene, _store(tmp_path))
    assert joints.get_value(boom) == pytest.approx(v0, abs=1e-6)        # a pose only shown goes back
    b = next(x for x in scene.fresing.animations["Boom up"].blocks if x.name == "Boom goes up")
    assert b.to_angle == pytest.approx(rad(30), abs=1e-6)               # the target stays


def test_apply_on_an_unsaved_project_still_applies_and_says_why_no_record(tmp_path):
    scene = _make("crane", tmp_path)
    if bpy.data.filepath:
        pytest.skip("the tour set is saved")
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    rec = RT.apply_try(scene)
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    assert "not written into the review notes" in rec["not_written"]


def test_a_value_changed_by_hand_under_the_try(tmp_path):
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    boom.rot_max = rad(60)
    said = RT.reset_try(scene)
    assert said.endswith("the value was changed by hand to 60° while the try was open"), said
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    boom.rot_max = rad(60)
    rec = RT.apply_try(scene, _store(tmp_path))
    assert rec["written"] == pytest.approx(rad(60), abs=1e-6) and rec["tried"] == pytest.approx(rad(80))
    assert "60°" in rec["title"]


# =====================================================================================================================
# 5 – the tester's table (study 0749 B / r2): renames, moves, odd names, removals, updates
# =====================================================================================================================

def test_a_rename_under_the_try(tmp_path):
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    old = boom.rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    boom.name = "Jib"
    assert "Jib highest angle 80°" in RT.blocked(scene)
    said = RT.reset_try(scene)
    assert said.startswith("put back: Jib highest angle")
    assert scene.fresing.joints["Jib"].rot_max == pytest.approx(old, abs=1e-7)


def test_another_thing_renamed_into_the_tried_name_is_never_written(tmp_path):
    """0749 L2b: the tried joint renamed away and another one renamed into its name – the put-back goes by id."""
    scene = _make("crane", tmp_path)
    boom, trolley = scene.fresing.joints["Boom"], scene.fresing.joints["Trolley"]
    old_b = boom.rot_max
    t_before = (trolley.slide_min, trolley.slide_max, bool(trolley.use_limits))
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    boom.name = "Jib"
    scene.fresing.joints["Trolley"].name = "Boom"
    RT.reset_try(scene)
    assert scene.fresing.joints["Jib"].rot_max == pytest.approx(old_b, abs=1e-7)
    tr = scene.fresing.joints["Boom"]
    assert (tr.slide_min, tr.slide_max, bool(tr.use_limits)) == t_before


def test_a_moved_step_and_an_odd_name(tmp_path):
    scene = _make("crane", tmp_path)
    a = scene.fresing.animations["Boom up"]
    b = next(x for x in a.blocks if x.name == "Boom goes up")
    b.name = "Boom|left / 'up'"
    old = b.duration
    _try(scene, "step", "Boom|left / 'up'", "duration", 3.0, "Boom up")
    a.blocks.add().name = "New first"
    a.blocks.move(len(a.blocks) - 1, 0)                                # the tried step is now one lower
    RT.reset_try(scene)
    b = next(x for x in a.blocks if x.name == "Boom|left / 'up'")
    assert b.duration == pytest.approx(old)


def test_the_tried_joint_removed_under_the_try(tmp_path):
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Trolley", "slide_max", 0.8)
    joints.remove(scene, scene.fresing.joints["Trolley"])
    said = RT.reset_try(scene)
    assert said.startswith("The joint is gone – there is nothing to put back")
    assert RT.blocked(scene) == ""
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    joints.remove(scene, scene.fresing.joints["Boom"])
    with pytest.raises(RT.TryRefused) as exc:
        RT.apply_try(scene, _store(tmp_path))
    assert "nothing to apply" in str(exc.value) and RT.blocked(scene) == ""


def test_undo_takes_the_try_and_its_value_together(tmp_path):
    """The stamp lives in the scene: whatever undo brings back, the stamp and the values agree (memfile undo is not
    in a bpy module run – the real-app test does Ctrl+Z; here the same promise on a copy of the scene's data)."""
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    t = RT.read_try(scene)
    assert t["before"] == pytest.approx(old) and t["value"] == pytest.approx(rad(80))
    assert RT.read(scene, t["at"]) == pytest.approx(rad(80), abs=1e-6)
    RT.reset_try(scene)


def test_save_after_the_tried_joint_was_renamed(tmp_path):
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    scene.fresing.joints["Boom"].name = "Main boom"
    path = str(tmp_path / "renamed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert "Main boom highest angle 80°" in RT.blocked(scene)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert bpy.context.scene.fresing.joints["Main boom"].rot_max == pytest.approx(old, abs=1e-7)


def test_nan_while_a_try_is_open_leaves_it_alone_and_a_far_value_is_remarked(tmp_path):
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    _try(scene, "joint", "Trolley", "slide_max", 0.5)
    line, s0 = RT.blocked(scene), RT.state(scene)
    for bad in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(RT.TryRefused, match="is not a number: nothing was tried on Boom"):
            RT.open_try(scene, "joint", boom, "rot_max", bad)
        assert RT.blocked(scene) == line and RT.diff(s0, RT.state(scene)) == {}
    with pytest.raises(RT.TryRefused, match="is not a number"):
        RT.open_try(scene, "joint", boom, "axis", {"origin": [0, 0, float("nan")], "direction": [0, 0, 1]})
    RT.reset_try(scene)
    t = RT.open_try(scene, "joint", boom, "rot_max", rad(720))
    assert "720° is more than a full turn – check the number" in t["remarks"]
    RT.reset_try(scene)
    assert RT.open_try(scene, "joint", boom, "rot_max", rad(80))["remarks"] == []
    RT.reset_try(scene)


def test_tries_on_a_follower_and_with_the_cylinder_driving_leave_nothing_over(tmp_path):
    from fresing_render.blender import cylinders
    scene = _make("crane", tmp_path)
    cylinders.set_mode(scene, scene.fresing.cylinders["Luffing cylinder"], "DRIVE")
    RT.settle(scene)
    cases = [("Boom", "rot_max", rad(20)), ("Boom", "flip", True), ("Boom", "use_limits", False)]
    for jname, fld, v in cases:
        s0 = RT.state(scene)
        try:
            RT.open_try(scene, "joint", scene.fresing.joints[jname], fld, v)
            RT.reset_try(scene)
        except RT.TryRefused:                                           # a refusal in words is fine
            assert not RT.blocked(scene)
        assert RT.diff(s0, RT.state(scene), tol=1e-6) == {}, fld
    joints.set_follows(scene, scene.fresing.joints["Trolley"], "Boom", ratio=1.0)
    RT.settle(scene)
    for fld, v in (("value", 0.3), ("slide_max", 0.2), ("flip", True), ("couple_ratio", 2.0)):
        s0 = RT.state(scene)
        try:
            RT.open_try(scene, "joint", scene.fresing.joints["Trolley"], fld, v)
            RT.reset_try(scene)
        except RT.TryRefused:
            assert not RT.blocked(scene)
        assert RT.diff(s0, RT.state(scene), tol=1e-6) == {}, fld


def test_a_model_update_while_a_try_is_open_then_reset(tmp_path):
    from fresing_render.blender import build
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    root = build.model_roots(scene)[0]
    data = os.path.join(os.path.dirname(__file__), "data")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(data, "test_crane_a.step"), quality="draft",
                                       update_root=root.name) == {"CANCELLED"}   # an update waits too
    raw = scene.pop(RT.STAMP)                                           # … one forced by a script runs under the try:
    assert bpy.ops.fresing.import_step(filepath=os.path.join(data, "test_crane_a.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    scene = bpy.context.scene
    scene[RT.STAMP] = raw
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    assert RT.reset_try(scene).startswith("put back: Boom highest angle")   # the joint is found again by its id
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7) and not RT.blocked(scene)


def test_the_apply_and_reset_buttons_are_one_undo_step_each(tmp_path):
    """The buttons push their own step (memfile undo needs the project in memory to be the last step, task 0565);
    the bpy module has no undo stack, so this checks the button's way, the real-app test does Ctrl+Z."""
    scene = _make("crane", tmp_path)
    lk = R.link_to(scene, "joint", scene.fresing.joints["Boom"])
    res = bpy.ops.fresing.review_try(thing=json.dumps(lk), field="rot_max", value=json.dumps(rad(80)))
    assert res == {"FINISHED"} and "Boom highest angle 80°" in RT.blocked(scene)
    assert bpy.ops.fresing.review_try_apply() == {"FINISHED"} and not RT.blocked(scene)
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    res = bpy.ops.fresing.review_try(thing=json.dumps(lk), field="rot_max", value=json.dumps(rad(70)))
    assert bpy.ops.fresing.review_try_reset() == {"FINISHED"} and not RT.blocked(scene)
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    assert bpy.ops.fresing.review_try(thing=json.dumps(lk), field="rot_max", value="NaN") == {"CANCELLED"}


def test_every_value_a_try_reads_is_one_its_stamp_may_name(tmp_path):
    """The stamp's reader refuses any field outside core/review_try.STORED (a file must never rename or couple a thing
    when it opens): every value the Blender side reads must be in that list, or a real try would read as broken."""
    for name in ("crane", "linkage"):
        scene = _make(name, tmp_path / name)
        for at, _v in RT.state(scene).values():
            assert at["field"] in C.STORED[at["kind"]], at
