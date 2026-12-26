"""Task 0777 – the independent tester's attempts to break the try and its gate (saving, undo, autosave).

Each test is one attempt. A test that FAILS is a finding (marked "FINDING:" in its docstring / comment); a test that
passes is an attempt that held. Written by an agent that did not write the code, from the brief and the promises in
``blender/review_try.py``'s docstring. Blender as a module (no undo stack: memfile undo is emulated by a file written
with no handler – what a memfile step holds –, opened with no handler).
"""

import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, lead_motions, logic, tour  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402
from fresing_render.core import review_try as C  # noqa: E402

PUT_BACK = 1e-5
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
    RT.register_handlers()
    for sc in bpy.data.scenes:
        if RT.STAMP in sc and sc.library is None:
            del sc[RT.STAMP]
    RT._FRAMES.clear()


def _make(set_id, folder):
    ts = tour.SETS[set_id]
    scene = tour._fresh(ts.models, str(folder), ts.quality)
    ts.build(tour.Build(scene, str(folder), "0777"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    R.give_all(bpy.context.scene, RT.ID_KINDS)
    return bpy.context.scene


def _thing(scene, kind, name, inside=""):
    if kind == "step":
        an = scene.fresing.animations[inside]
        if name.startswith("#"):
            return an.blocks[int(name[1:])], an
        return next(b for b in an.blocks if b.name == name), an
    if kind == "lead_row":
        lm = scene.fresing.lead_motions[inside]
        return lm.rows[int(name)], lm
    if kind == "joint":
        return scene.fresing.joints[name], None
    if kind == "cylinder":
        return scene.fresing.cylinders[name], None
    if kind == "lead":
        return scene.fresing.lead_motions[name], None
    if kind == "mechanism":
        return next(m for m in scene.fresing.mechanisms if m.name == name), None
    raise KeyError(kind)


def _try(scene, kind, name, field, value, inside=""):
    ref, ins = _thing(scene, kind, name, inside)
    return RT.open_try(scene, kind, ref, field, value, ins)


SKIP = {"FR Floor"}      # the linkage set's floor is laid again when a file opens (15 m, with or without a try)


def snap(scene) -> dict:
    RT.settle(scene)
    obs = [o for o in scene.objects if o.name not in SKIP]
    with logic.awake(scene):
        bpy.context.view_layer.update()
        world = {o.name: [float(x) for row in o.matrix_world for x in row] for o in obs}
    basis = {o.name: [float(x) for row in o.matrix_basis for x in row] for o in obs}
    rest = {o.name: [float(x) for x in (o.get("fr_rest_basis") or [])] for o in obs}
    return {"state": RT.state(scene), "world": world, "basis": basis, "rest": rest}


def _num(v) -> list:
    if isinstance(v, (list, tuple)):
        return [float(x) for x in v]
    return [float(v)]


def apart(a: dict, b: dict) -> float:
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
            if x != y:
                return math.inf
            continue
        worst = max([worst] + [abs(p - q) for p, q in zip(_num(x), _num(y))])
    return worst


def _store(tmp_path, name="p_review"):
    st = S.Store(str(tmp_path / name), {"id": "w-0777b4e1", "name": "Breaker"})
    st.make()
    return st


def _write_like_autosave(path):
    """What Blender's timer autosave (or a memfile undo step, or a crash file) holds: the project as it stands in
    memory, written with NO save handler asked."""
    RT.unregister_handlers()
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    finally:
        RT.register_handlers()


def _open_without_handlers(path):
    """Memfile undo: the step comes back as it was, no load handler runs."""
    RT.unregister_handlers()
    try:
        bpy.ops.wm.open_mainfile(filepath=path)
    finally:
        RT.register_handlers()
    return bpy.context.scene


# =====================================================================================================================
# A – autosave / crash file: every kind of tried value comes back exactly when the file is opened
# =====================================================================================================================

AUTOSAVE_CASES = [
    ("gantry", "joint", "Z", "", "axis", {"origin": [0.1, 0.1, 0.3], "direction": [0.0, 0.1, 1.0]}),
    ("gantry", "joint", "X", "", "flip", True),
    ("linkage", "mechanism", "Scissor lift", "", "rot_max", rad(40)),
    ("linkage", "joint", "Four-bar drive", "", "value", rad(40)),
    ("linkage", "step", "Platform to 1.5 m", "Lift and crank", "to", 1.0),
    ("linkage", "cylinder", "Lift cylinder", "", "full_stroke", 0.3),
    ("joint", "Boom", "", "axis", {"origin": [0.6, 1.5, 2.3], "direction": [0.1, -0.99, 0.05]}),
    ("joint", "Boom", "", "flip", True),
    ("joint", "Trolley", "", "flip", True),
    ("joint", "Boom", "", "value", rad(25)),
    ("joint", "Boom", "", "rot_max", rad(20)),
    ("step", "Boom goes up", "Boom up", "to", rad(30)),
    ("step", "Boom goes up", "Boom up", "duration", 3.0),
    ("lead_row", "0", "Boom up and out", "v1", rad(20)),
    ("lead_row", "1", "Boom up and out", "end", 80.0),
    ("lead", "Boom up and out", "", "seconds", 6.0),
    ("cylinder", "Luffing cylinder", "", "full_stroke", 0.5),
]


AUTOSAVE_CASES = [c if len(c) == 6 else ("crane",) + c for c in AUTOSAVE_CASES]


@pytest.mark.parametrize("case", AUTOSAVE_CASES, ids=[f"{c[0]}-{c[2]}-{c[4]}" for c in AUTOSAVE_CASES])
def test_autosave_file_opens_with_the_value_from_before(case, tmp_path):
    set_id, kind, name, inside, field, value = case
    scene = _make(set_id, tmp_path)
    before = snap(scene)
    _try(scene, kind, name, field, value, inside)
    path = str(tmp_path / "autosave.blend")
    _write_like_autosave(path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    assert RT.STAMP not in scene
    d = apart(before, snap(scene))
    assert d < PUT_BACK, (name, field, d)


def test_autosave_after_the_tried_joint_was_removed_puts_back_what_else_it_moved(tmp_path):
    """A limit try clamps the pose of its own joint; the step-target try shows the Boom at the target. The step's
    joint is removed under the try (a script / Blender's own delete), the file written with no handler and opened."""
    scene = _make("crane", tmp_path)
    boom_v = joints.get_value(scene.fresing.joints["Boom"])
    _try(scene, "step", "Boom goes up", "to", rad(30), "Boom up")
    an = scene.fresing.animations["Boom up"]
    i = next(k for k, b in enumerate(an.blocks) if b.name == "Boom goes up")
    an.blocks.remove(i)                                                 # the tried step itself is gone
    path = str(tmp_path / "autosave_gone.blend")
    _write_like_autosave(path)
    n = len(RT.SAID)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    said = [x for x in RT.SAID[n:] if x.startswith("This file was saved while a try was open")]
    assert len(said) == 1 and "gone" in said[0], RT.SAID[n:]
    assert RT.STAMP not in scene
    assert joints.get_value(scene.fresing.joints["Boom"]) == pytest.approx(boom_v, abs=1e-6)   # the shown pose back


# =====================================================================================================================
# B – saving: many saves in a row, non-active scenes, copies of scenes
# =====================================================================================================================

def test_fifty_saves_with_an_axis_try_open_do_not_wander(tmp_path):
    """FINDING: each save puts the axis back and the try in again (set_axis_basis both ways, float32 sums), and the
    error adds up: ~0.5 µm per save in the parts' places and rest places (measured 0.78 µm after 1 save, 10 µm after
    20, 29 µm after 60), never taken back – Reset and the saved file keep it. Fifty Blender saves (Ctrl+S with the try
    open), then Reset: the model must be where it was before the try (the study's 0.01 mm)."""
    scene = _make("crane", tmp_path)
    before = snap(scene)
    _try(scene, "joint", "Boom", "axis", {"origin": [0.6, 1.5, 2.3], "direction": [0.1, -0.99, 0.05]})
    during = snap(scene)
    path = str(tmp_path / "many.blend")
    for _ in range(50):
        bpy.ops.wm.save_as_mainfile(filepath=path)
    d_during = apart(during, snap(scene))
    RT.reset_try(scene)
    d_after = apart(before, snap(scene))
    bpy.ops.wm.open_mainfile(filepath=path)
    d_file = apart(before, snap(bpy.context.scene))
    assert max(d_during, d_after, d_file) < PUT_BACK, \
        f"after 50 saves: {d_during:.3g} m off the try, {d_after:.3g} m off the start after Reset, {d_file:.3g} in the file"


def test_a_save_while_another_scene_is_active(tmp_path):
    """The try is open on the crane's scene, the window shows another (empty) scene when Blender saves."""
    scene = _make("crane", tmp_path)
    before = snap(scene)
    _try(scene, "joint", "Boom", "axis", {"origin": [0.6, 1.5, 2.3], "direction": [0.1, -0.99, 0.05]})
    during = snap(scene)
    other = bpy.data.scenes.new("Other")
    bpy.context.window.scene = other if bpy.context.window else None
    if bpy.context.window is None:
        pytest.skip("no window in a bpy module run to switch the scene")
    path = str(tmp_path / "other_active.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.context.window.scene = scene
    assert RT.STAMP in scene and apart(during, snap(scene)) < 1e-6
    name = scene.name
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.data.scenes[name]
    bpy.context.window.scene = sc
    assert RT.STAMP not in sc
    assert apart(before, snap(sc)) < PUT_BACK


def test_a_full_copy_of_the_scene_carries_the_try_and_neither_reaches_the_file(tmp_path):
    """Blender's own New Scene > Full Copy (not a fresing button) under an open try: two scenes with the stamp."""
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    bpy.ops.scene.new(type="FULL_COPY")
    copy = bpy.context.scene
    assert copy != scene
    path = str(tmp_path / "two.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    RT._FRAMES.clear()
    bpy.ops.wm.open_mainfile(filepath=path)
    for sc in bpy.data.scenes:
        if len(sc.fresing.joints):
            assert RT.STAMP not in sc, sc.name
            assert sc.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7), sc.name


def test_a_linked_copy_of_the_scene_with_a_pose_try(tmp_path):
    """FINDING: New Scene > Linked Copy (Blender's own) shares the objects: two scenes carry the stamp over the same
    joints. A pose try (Boom test value 25°), then Blender's Save: save_pre reads the second scene's 'tried' state
    AFTER the first scene's put-back (shared objects), so after the save the second restore writes the OLD value over
    the first: both stamps still say 'A try is open: Boom test value 25°' while the model stands at 0° (the file
    itself is clean)."""
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    v0 = joints.get_value(boom)
    _try(scene, "joint", "Boom", "value", rad(25))
    bpy.ops.scene.new(type="LINK_COPY")
    path = str(tmp_path / "linked.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    for sc in bpy.data.scenes:                                         # after the save both tries stand again
        if len(sc.fresing.joints):
            assert RT.STAMP in sc
    assert joints.get_value(scene.fresing.joints["Boom"]) == pytest.approx(rad(25), abs=1e-6)
    bpy.ops.wm.open_mainfile(filepath=path)
    for sc in bpy.data.scenes:
        if len(sc.fresing.joints):
            assert RT.STAMP not in sc
            assert joints.get_value(sc.fresing.joints["Boom"]) == pytest.approx(v0, abs=1e-6), sc.name


def test_save_twice_with_copy_then_plain_then_relative_remap(tmp_path):
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    raw = scene[RT.STAMP]
    paths = [str(tmp_path / f"s{i}.blend") for i in range(4)]
    bpy.ops.wm.save_as_mainfile(filepath=paths[0], copy=True)
    bpy.ops.wm.save_as_mainfile(filepath=paths[1])
    bpy.ops.wm.save_as_mainfile(filepath=paths[2], relative_remap=False, compress=True)
    bpy.ops.wm.save_mainfile(filepath=paths[3])
    assert scene[RT.STAMP] == raw and not RT._FRAMES
    for p in paths:
        bpy.ops.wm.open_mainfile(filepath=p)
        sc = bpy.context.scene
        assert RT.STAMP not in sc and sc.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7), p


def test_a_save_from_inside_another_save_pre_handler(tmp_path):
    """Another add-on's save_pre handler that runs AFTER the try's and writes a copy of the project (a backup on save
    is a common add-on). The outer file must still not carry the try."""
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    inner = str(tmp_path / "inner_copy.blend")
    busy = []

    def other_addon(*_a):
        if busy:
            return
        busy.append(1)
        try:
            bpy.ops.wm.save_as_mainfile(filepath=inner, copy=True)
        finally:
            busy.clear()

    bpy.app.handlers.save_pre.append(other_addon)                       # after the try's own handler
    try:
        outer = str(tmp_path / "outer.blend")
        bpy.ops.wm.save_as_mainfile(filepath=outer)
    finally:
        bpy.app.handlers.save_pre.remove(other_addon)
    assert RT.STAMP in scene and scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    # FINDING: the nested save's save_pre first calls _after_save(), which puts the outer save's try back into memory
    # (stamp and tried value) – the outer file is then written WITH the stamp and the tried value (80°). Opening it in
    # the app repairs it (the stamp is there), but the file on disk holds the try.
    RT.unregister_handlers()                                            # read the file as written, no repair
    try:
        bpy.ops.wm.open_mainfile(filepath=outer)
        sc = bpy.context.scene
        carried = (RT.STAMP in sc, sc.fresing.joints["Boom"].rot_max)
    finally:
        RT.register_handlers()
    assert carried == (False, pytest.approx(old, abs=1e-7)), f"the outer file holds the try: {carried}"


# =====================================================================================================================
# C – a save after the tried thing changed under the try
# =====================================================================================================================

def test_save_after_another_joint_was_renamed_into_the_tried_name(tmp_path):
    scene = _make("crane", tmp_path)
    boom, trolley = scene.fresing.joints["Boom"], scene.fresing.joints["Trolley"]
    old_b = boom.rot_max
    t_before = (trolley.slide_min, trolley.slide_max, bool(trolley.use_limits))
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    boom.name = "Jib"
    scene.fresing.joints["Trolley"].name = "Boom"
    path = str(tmp_path / "l2b.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sc.fresing.joints["Jib"].rot_max == pytest.approx(old_b, abs=1e-7)
    tr = sc.fresing.joints["Boom"]
    assert (tr.slide_min, tr.slide_max, bool(tr.use_limits)) == t_before


def test_save_after_the_tried_joint_changed_its_kind(tmp_path):
    """rot_max tried, then the joint is made a slide (Blender's own field, no button): the file must hold the old
    rot_max and no stamp."""
    scene = _make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    old = boom.rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    boom.kind = "SLIDE"
    path = str(tmp_path / "kind.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert RT.STAMP not in sc and sc.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)


def test_save_after_the_tried_joint_was_removed(tmp_path):
    scene = _make("crane", tmp_path)
    v_boom = joints.get_value(scene.fresing.joints["Boom"])
    _try(scene, "joint", "Trolley", "slide_max", 0.8)
    joints.remove(scene, scene.fresing.joints["Trolley"])
    path = str(tmp_path / "removed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert RT.STAMP in scene                                             # the (now empty) try still stands after
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert RT.STAMP not in sc
    assert joints.get_value(sc.fresing.joints["Boom"]) == pytest.approx(v_boom, abs=1e-6)


# =====================================================================================================================
# D – a stamp edited by hand or half broken
# =====================================================================================================================

def _stamp_of(scene) -> dict:
    return json.loads(scene[RT.STAMP])


def test_a_hand_edited_stamp_cannot_rename_a_joint_at_open(tmp_path):
    """FINDING: the stamp's field is only checked to be a text. A stamp whose field is 'name' (or 'follows', 'kind')
    makes the repair at open write that attribute: the file renames a joint when opened."""
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    t = _stamp_of(scene)
    RT.reset_try(scene)
    t["at"]["field"] = "name"
    t["field"] = "name"
    t["before"] = "Renamed by a stamp"
    t["value"] = t["written"] = "Boom"
    scene[RT.STAMP] = C.dumps(t)
    path = str(tmp_path / "edited.blend")
    _write_like_autosave(path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert "Boom" in sc.fresing.joints and "Renamed by a stamp" not in sc.fresing.joints, \
        [j.name for j in sc.fresing.joints]


def test_a_hand_edited_stamp_cannot_make_a_joint_follow_another(tmp_path):
    """FINDING (same hole, an ``also`` row): a setting row whose field is 'follows' couples two joints at open."""
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    t = _stamp_of(scene)
    RT.reset_try(scene)
    tr = scene.fresing.joints["Trolley"]
    t["also"].append({"at": C.address("joint", R.id_of("joint", tr), "Trolley", "follows"), "before": "Boom",
                      "sort": "setting", "preview": False})
    scene[RT.STAMP] = C.dumps(t)
    path = str(tmp_path / "edited2.blend")
    _write_like_autosave(path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sc.fresing.joints["Trolley"].follows == "", sc.fresing.joints["Trolley"].follows


def test_a_half_broken_stamp_with_a_wrong_type(tmp_path):  # held
    """The before value is a text where a number belongs: the repair cannot put it back – it must say so, never
    leave the stamp, and never crash the open."""
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    scene[RT.STAMP] = scene[RT.STAMP].replace('"before":', '"before":"x","old_before":')
    path = str(tmp_path / "wrongtype.blend")
    _write_like_autosave(path)
    n = len(RT.SAID)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    said = RT.SAID[n:]
    assert RT.STAMP not in sc
    assert said and ("could not put back" in said[-1] or "cannot be read" in said[-1]), said


def test_a_stamp_on_a_scene_that_is_not_the_one_shown(tmp_path):
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    other = bpy.data.scenes.new("Front")
    if bpy.context.window is not None:
        bpy.context.window.scene = other
    path = str(tmp_path / "hidden_scene.blend")
    name = scene.name
    _write_like_autosave(path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.data.scenes[name]
    assert RT.STAMP not in sc and sc.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)


# =====================================================================================================================
# E – undo emulated: what memfile undo restores
# =====================================================================================================================

def test_undo_of_apply_leaves_a_record_the_project_no_longer_holds(tmp_path):
    """FINDING (design, listed for RV7): Apply writes its record into the review folder (a file beside the project). Ctrl+Z after
    Apply brings back the step "Try: …" (the stamp and the tried value), and Reset then puts the old value back – but
    the review folder still says the value was applied. Emulated: the memfile of the step after Try is a file written
    with no handler, opened with no handler."""
    scene = _make("crane", tmp_path)
    st = _store(tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    step = str(tmp_path / "undo_step_try.blend")
    _write_like_autosave(step)                                          # the undo step "Try: Boom highest angle 80°"
    RT.apply_try(scene, st)
    applied = [ln for ln in st.lines() if ln.get("e") == "record.set"]
    assert applied
    scene = _open_without_handlers(step)                                # Ctrl+Z
    assert RT.STAMP in scene
    RT.reset_try(scene)
    assert scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)
    # LISTED, not fixed here (design – task 0777's report): the review folder is beside the project and undo cannot
    # reach it. What 0777 guarantees: the record holds the value read back at Apply, so the change list (RV7), which
    # reads every record's value back against the project, can tell that the project no longer holds it.
    sets = [ln for ln in st.lines() if ln.get("e") == "record.set"]
    assert sets[-1]["written"] == pytest.approx(rad(80), abs=1e-6)
    assert scene.fresing.joints["Boom"].rot_max != pytest.approx(sets[-1]["written"], abs=1e-6)


def test_redo_of_open_then_save(tmp_path):
    """Ctrl+Z past the try, Ctrl+Shift+Z back (the 'Try' step returns as it was in memory – stamp and value), then
    Blender's Save: the file holds the old value."""
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    pre = str(tmp_path / "pre.blend")
    _write_like_autosave(pre)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    post = str(tmp_path / "post.blend")
    _write_like_autosave(post)
    scene = _open_without_handlers(pre)                                 # Ctrl+Z
    assert RT.STAMP not in scene and RT.blocked(scene) == ""
    scene = _open_without_handlers(post)                                # Ctrl+Shift+Z
    assert RT.blocked(scene).startswith("A try is open: Boom highest angle 80°")
    out = str(tmp_path / "saved.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    bpy.ops.wm.open_mainfile(filepath=out)
    assert bpy.context.scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)


# =====================================================================================================================
# F – buttons that may carry the tried value into something that stays
# =====================================================================================================================

def test_show_every_function_under_a_seconds_try(tmp_path):
    """FINDING: 'Show every function' (fresing.lead_show_all) is marked safe under a try ("a pose") but ADDS steps to
    the animation, each with the lead motion's seconds as its duration. With 'seconds' tried, the steps keep the tried
    seconds after Reset – the tried value reached the project's work."""
    scene = _make("crane", tmp_path)
    lm = scene.fresing.lead_motions["Boom up and out"]
    old = lm.seconds
    _try(scene, "lead", "Boom up and out", "seconds", old * 3.0)
    s = scene.fresing
    s.animations_index = 0
    an = s.animations[0]
    n0 = len(an.blocks)
    res = bpy.ops.fresing.lead_show_all()
    RT.reset_try(scene)
    added = list(an.blocks)[n0:]
    durs = [b.duration for b in added]
    assert res == {"CANCELLED"} or not any(abs(d - old * 3.0) < 1e-4 for d in durs), \
        f"lead_show_all ran under the try ({res}) and its steps hold the tried seconds {durs} (old {old})"


def test_gated_button_refused_leaves_nothing_half_done(tmp_path):
    """A refused gated button with an invoke (the gate is round invoke AND execute): nothing changes."""
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    s0 = snap(scene)
    nobj = len(bpy.data.objects)
    nanim = len(scene.fresing.animations)
    for op in (bpy.ops.fresing.anim_add, bpy.ops.fresing.copy, bpy.ops.fresing.block_duplicate,
               bpy.ops.fresing.backup_now):
        try:
            res = op("EXEC_DEFAULT")
        except RuntimeError as exc:                                     # a poll that says no is fine too
            res = str(exc)
        assert res != {"FINISHED"}, op
    assert len(bpy.data.objects) == nobj and len(scene.fresing.animations) == nanim
    assert apart(s0, snap(scene)) < 1e-6


# =====================================================================================================================
# G – a value that cannot be written into the stamp
# =====================================================================================================================

def test_a_nan_elsewhere_in_the_project_never_leaves_an_unstamped_try(tmp_path):
    """A NaN in some other value of the project (another animation's step, set by a script or an old file): every
    state() read sees NaN != NaN, so the diff after the try lists it as dragged along, and its 'before' NaN cannot be
    written into the stamp (dumps(allow_nan=False)). The try must then be refused in words with everything put back –
    never leave the tried value standing without a stamp (no try open, nothing to Reset, Save writes it)."""
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    an = scene.fresing.animations["Boom and trolley"]
    an.blocks[0].from_angle = float("nan")
    err = None
    try:
        _try(scene, "joint", "Boom", "rot_max", rad(80))
    except RT.TryRefused:
        pass
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    stamped = RT.STAMP in scene
    now = scene.fresing.joints["Boom"].rot_max
    if stamped:
        RT.reset_try(scene)
    assert err is None and (stamped or now == pytest.approx(old, abs=1e-7)), \
        f"open_try raised {err!r}; stamp: {stamped}; Boom highest angle now {math.degrees(now):.3f}° (was " \
        f"{math.degrees(old):.3f}°)"


# =====================================================================================================================
# H – another save handler that moves parts for the moment of a save (the exploded views: xviews._save_pre / _post)
# =====================================================================================================================

XV_CASES = [("Boom", "axis", {"origin": [0.6, 1.5, 2.3], "direction": [0.1, -0.99, 0.05]}),
            ("Trolley", "flip", True),
            ("Boom", "value", rad(25))]                                 # control: a pose try


def _show_view(scene):
    from fresing_render.blender import xviews
    scene.fresing.exploded_views_index = 0
    xviews.forget()
    xviews.show(scene, 1.0, scene.fresing.exploded_views[0])
    bpy.context.view_layer.update()


@pytest.mark.parametrize("jname, field, value", XV_CASES, ids=[f"{c[0]}-{c[1]}" for c in XV_CASES])
def test_reset_of_a_try_opened_while_an_exploded_view_is_shown(jname, field, value, tmp_path):
    """FINDING (axis, flip): the crane's exploded view (the trolley lifted, 6 Animation > Exploded views) is shown and
    a try on an axis / the way round is opened: the joint's own setter measures the members where the VIEW put them,
    so the view's offset goes into the parts' own places and rest places. Reset and the view taken off: the trolley
    stays 3.69 m (axis on Boom) / 2.28 m (flip on Trolley) from where it stood before the try – for good. (No save in
    this test; the same frame setter is used by Blender's own 'Set axis', so the cause may be older than the try, but
    the try promises an exact put-back and could refuse a frame try while a view is shown, as it does for a built
    film.)"""
    from fresing_render.blender import xviews
    scene = _make("crane", tmp_path)
    before = snap(scene)
    _show_view(scene)
    if field in ("axis", "flip"):                                       # fixed: refused while a view is shown
        with pytest.raises(RT.TryRefused, match="exploded view is shown"):
            _try(scene, "joint", jname, field, value)
        assert RT.blocked(scene) == ""
    else:
        _try(scene, "joint", jname, field, value)
    RT.reset_try(scene)
    xviews.reset(scene)
    d = apart(before, snap(scene))
    assert d < PUT_BACK, f"{jname} {field}: {d:.3g} m from the place before the try after Reset + view off"


@pytest.mark.parametrize("jname, field, value", XV_CASES, ids=[f"{c[0]}-{c[1]}" for c in XV_CASES])
def test_a_save_with_an_exploded_view_shown_and_a_try_open(jname, field, value, tmp_path):
    """FINDING (axis, flip): the same, with Blender's Save while the try is open (no Reset): the saved file, opened
    and its view taken off, has the trolley 3.69 m (axis on Boom) / 2.28 m (flip on Trolley) from its place before the try – the try's put-back at save_pre
    writes the moved parts into the file. (A file saved with the view shown and no try opens exact: control.) The
    model in memory is unchanged by the save itself (< 2 µm)."""
    from fresing_render.blender import xviews
    scene = _make("crane", tmp_path)
    before = snap(scene)
    _show_view(scene)
    if field in ("axis", "flip"):                                       # fixed: refused while a view is shown – and a
        with pytest.raises(RT.TryRefused, match="exploded view is shown"):   # view waits while a try is open
            _try(scene, "joint", jname, field, value)
        xviews.reset(scene)
        _try(scene, "joint", jname, field, value)
        n = len(RT.SAID)
        with bpy.context.temp_override(scene=scene):
            res = bpy.ops.fresing.xv_slide("EXEC_DEFAULT")
        assert res == {"CANCELLED"} and "waits. A try is open" in RT.SAID[-1], (res, RT.SAID[n:])
    else:
        _try(scene, "joint", jname, field, value)
    during = snap(scene)
    path = str(tmp_path / "xv.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    d_save = apart(during, snap(scene))
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    xviews.forget()
    xviews.reset(sc)                                                    # the file shows its view again: take it off
    d_file = apart(before, snap(sc))
    assert RT.STAMP not in sc
    assert max(d_save, d_file) < PUT_BACK, f"{jname} {field}: {d_save:.3g} m changed by the save, {d_file:.3g} m in file"


# =====================================================================================================================
# I – the gate during a save, and the one-try rule over scenes
# =====================================================================================================================

def test_a_gated_button_during_the_moment_of_a_save_is_refused(tmp_path):
    """Between save_pre and save_post the stamp is out of the project (_HELD). A button pressed by another save_pre
    handler then (or after a save whose end Blender never told) must still be refused."""
    scene = _make("crane", tmp_path)
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    RT._on_save_pre()
    try:
        assert RT.STAMP not in scene
        assert RT.blocked(scene).startswith("A try is open: Boom highest angle 80°")
        an = scene.fresing.animations["Boom up"]
        scene.fresing.anim_index = list(scene.fresing.animations).index(an)
        n = len(an.blocks)
        assert bpy.ops.fresing.block_duplicate() == {"CANCELLED"} and len(an.blocks) == n
    finally:
        RT._on_save_post()
    assert RT.STAMP in scene and scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)


def test_a_save_that_never_ends_then_undo_past_the_try(tmp_path):
    """A save whose end Blender never tells (save_pre ran, no save_post / save_post_fail), then Ctrl+Z past the try
    (memfile undo: the project before the try, no handler), then the next save: the try that was undone must not
    come back."""
    scene = _make("crane", tmp_path)
    old = scene.fresing.joints["Boom"].rot_max
    pre = str(tmp_path / "pre.blend")
    _write_like_autosave(pre)                                           # the undo step before the try
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    RT._on_save_pre()                                                   # … and no end
    scene = _open_without_handlers(pre)                                 # Ctrl+Z past the try (load_pre not run)
    assert RT.STAMP not in scene
    path = str(tmp_path / "after.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert RT.STAMP not in bpy.context.scene, "the undone try came back with the next save"
    assert bpy.context.scene.fresing.joints["Boom"].rot_max == pytest.approx(old, abs=1e-7)


def test_one_try_at_a_time_over_two_scenes(tmp_path):
    """FINDING (minor): the brief says one open try at a time, but the stamp is per scene – a second scene (a Full
    Copy made before the try) opens its own try while the first stays open: two tries at once (the gate in each scene
    names only its own)."""
    scene = _make("crane", tmp_path)
    bpy.ops.scene.new(type="FULL_COPY")
    copy = bpy.context.scene
    bpy.context.window.scene = scene
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    bpy.context.window.scene = copy
    RT.open_try(copy, "joint", copy.fresing.joints["Trolley"], "slide_max", 0.8)
    both = [sc.name for sc in bpy.data.scenes if RT.STAMP in sc]
    for sc in bpy.data.scenes:
        if RT.STAMP in sc:
            RT.reset_try(sc)
    assert len(both) == 1, f"two tries open at once: {both}"


# =====================================================================================================================
# J – Apply on every kind of value: the record holds what the project holds, and nothing is left half done
# =====================================================================================================================

@pytest.mark.parametrize("case", [c for c in AUTOSAVE_CASES if c[0] == "crane"],
                         ids=[f"{c[2]}-{c[4]}" for c in AUTOSAVE_CASES if c[0] == "crane"])
def test_apply_every_kind_writes_a_record_that_matches_the_project(case, tmp_path):
    _set, kind, name, inside, field, value = case
    scene = _make("crane", tmp_path)
    st = _store(tmp_path)
    t = _try(scene, kind, name, field, value, inside)
    rec = RT.apply_try(scene, st)                                       # never raises anything but TryRefused
    assert RT.STAMP not in scene and rec.get("id"), rec
    now = RT.read(scene, t["at"])
    sets = [ln for ln in st.lines() if ln.get("e") == "record.set"]
    assert len(sets) == 1
    assert C.same(now, rec["written"], 1e-6), (now, rec["written"])
    text = json.dumps(sets[0])
    assert "written" in text or "value" in text


def test_a_linked_scene_of_the_same_name_does_not_catch_the_try(tmp_path):
    """The project links a scene called 'Scene' from another project (Blender's File > Link). The try's scene is
    also 'Scene': the save keeps the held try by scene NAME – it must come back on the project's own scene."""
    other = str(tmp_path / "other.blend")
    scene = _make("crane", tmp_path)
    name = scene.name
    bpy.ops.wm.save_as_mainfile(filepath=other, copy=True)
    with bpy.data.libraries.load(other, link=True) as (src, dst):
        dst.scenes = [name]
    linked = [sc for sc in bpy.data.scenes if sc.library is not None]
    assert linked and linked[0].name == name
    _try(scene, "joint", "Boom", "rot_max", rad(80))
    path = str(tmp_path / "with_link.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert RT.STAMP in scene and scene.fresing.joints["Boom"].rot_max == pytest.approx(rad(80), abs=1e-6)
    assert RT.blocked(scene).startswith("A try is open: Boom highest angle 80°")
