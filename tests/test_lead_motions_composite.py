"""Task 0572b: lead motions made of lead motions, in the app – the saved fields (defaults, enum numbers), ``to_core``
with child rows / stops / "Show in the menu", the lookup (``lib_of``) a composite is worked out through, ``leaf_joints``
at the places that mean "the joints it moves", children's sliders following, a renamed / deleted / missing child (Delete
asks), the Lead motion step "to stop", a model update that removes a child's joint, a joint-only lead motion exactly as
before, and the drag bound.

Test crane (tests/data), Blender as a Python module.
"""

import math
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, lead_motions, tour  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
CRANE_B = os.path.join(HERE, "data", "test_crane_b.step")
DEG = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)                       # Boom (rotate)
    crane._trolley(sc)                         # Trolley (slide, stacked on the boom)
    return sc


def val(sc, name):
    return joints.get_value(joints.find(sc, name))


def family(sc):
    """Two children and a composite: "Boom up" 0 → 30°, "Trolley out" 0 → 1.5 m; "Set up" runs Boom up over 0–60 %
    and Trolley out over 40–100 %."""
    boom = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    trol = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")])
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    return boom, trol, comp


def _anim(sc):
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    return a


# ---------------------------------------------------------------------------
# the saved fields
# ---------------------------------------------------------------------------

def test_the_new_fields_default_to_todays_behaviour_with_explicit_enum_numbers(scene):
    sc = scene
    lm = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    r = lm.rows[0]
    assert r.kind == "JOINT" and r.child == "" and r.child_from == 0.0 and r.child_to == 100.0
    assert r.easing == "SMOOTH"                              # the enum default stays SMOOTH
    assert lm.in_menu is True and len(lm.stops) == 0
    items = {i.identifier: i.value for i in r.bl_rna.properties["kind"].enum_items}
    assert items == {"JOINT": 0, "LEAD": 1}
    a = _anim(sc)
    b = lead_motions.add_step(sc, a, lm)
    assert b.lead_stop == ""
    # a new child row is LINEAR (set in code), a joint row added the old way stays SMOOTH
    comp = lead_motions.add(sc, "Comp")
    c = lead_motions.add_child_row(sc, comp, "Boom up")
    assert c.kind == "LEAD" and c.easing == "LINEAR" and c.joint == ""


def test_to_core_round_trip_for_joint_and_lead_rows(scene):
    sc = scene
    boom, _trol, comp = family(sc)
    v1 = float(boom.rows[0].v1)                             # (stored as 32 bits)
    old = core.LeadMotion("Boom up", [core.Row("Boom", 0.0, v1, 0.0, 100.0, "SMOOTH", 1)], 4.0, "")
    got = lead_motions.to_core(boom)
    assert got == old                                       # a joint-only lead motion: exactly today's core form
    comp.rows[1].child_from, comp.rows[1].child_to = 100.0, 20.0     # backwards, part of its range
    lead_motions.set_stops(comp, [core.Stop("Boom done", 60.0), core.Stop("Working", 100.0)])
    comp.in_menu = False
    c = lead_motions.to_core(comp)
    assert c.rows == [core.ChildRow("Boom up", 0.0, 60.0, 0.0, 100.0, "LINEAR", 1),
                      core.ChildRow("Trolley out", 40.0, 100.0, 100.0, 20.0, "LINEAR", 1)]
    assert c.stops == [core.Stop("Boom done", 60.0), core.Stop("Working", 100.0)] and c.in_menu is False
    # and back: set_rows / set_stops write what to_core reads
    other = lead_motions.add(sc, "Copy")
    lead_motions.set_rows(other, c.rows)
    lead_motions.set_stops(other, c.stops)
    other.in_menu = False
    back = lead_motions.to_core(other)
    assert back.rows == c.rows and back.stops == c.stops and back.in_menu is False
    assert core.from_data(core.to_data(c)) == c


# ---------------------------------------------------------------------------
# the lookup, leaf joints, children follow
# ---------------------------------------------------------------------------

def test_a_composite_moves_its_childrens_joints_and_their_sliders_follow(scene):
    sc = scene
    boom, trol, comp = family(sc)
    assert lead_motions.leaf_joints(sc, comp) == ["Boom", "Trolley"]
    assert [j.name for j in lead_motions.usable(sc, comp)] == ["Boom", "Trolley"]
    c = lead_motions.to_core(comp)
    lib = {m.name: lead_motions.to_core(m) for m in sc.fresing.lead_motions}
    for p in (0.0, 20.0, 45.0, 60.0, 80.0, 100.0):
        comp.position = p
        want = core.values(c, p, lib)
        assert val(sc, "Boom") == pytest.approx(want["Boom"], abs=1e-6), p
        assert val(sc, "Trolley") == pytest.approx(want["Trolley"], abs=1e-6), p
        pos = core.child_positions(c, p, lib)
        assert boom.position == pytest.approx(pos["Boom up"], abs=1e-4), p
        assert trol.position == pytest.approx(pos["Trolley out"], abs=1e-4), p
        # the children stand where their sliders say: no "moved by" on them, nor on the composite
        assert lead_motions.status(sc, boom) == "" and lead_motions.status(sc, trol) == ""
        assert lead_motions.status(sc, comp) == ""
    assert boom.position == pytest.approx(100.0) and trol.position == pytest.approx(100.0)
    # a child moved by hand afterwards: the composite says so (0309's rule and text)
    boom.position = 10.0
    assert lead_motions.status(sc, comp) == "moved by Boom up"
    assert lead_motions.status(sc, boom) == ""


def test_nested_two_levels_and_a_joint_row_beside_children(scene):
    sc = scene
    boom, trol, comp = family(sc)
    top = lead_motions.add(sc, "Everything")
    lead_motions.add_child_row(sc, top, "Set up", 0.0, 50.0)
    with lead_motions.quiet():
        r = top.rows.add()
        r.joint, r["v0"], r["v1"], r.start, r.end = "Boom", DEG(30), 0.0, 60.0, 100.0   # and down again
    assert lead_motions.leaf_joints(sc, top) == ["Boom", "Trolley"]
    top.position = 50.0
    assert comp.position == pytest.approx(100.0) and boom.position == pytest.approx(100.0)
    assert val(sc, "Trolley") == pytest.approx(1.5, abs=1e-6) and val(sc, "Boom") == pytest.approx(DEG(30), abs=1e-6)
    top.position = 100.0
    assert val(sc, "Boom") == pytest.approx(0.0, abs=1e-6)               # the later row has the joint
    # a loop is refused with 0572a's sentence, as is the lead motion itself
    with pytest.raises(RuntimeError, match="cannot end up running itself"):
        lead_motions.add_child_row(sc, boom, "Everything")
    with pytest.raises(RuntimeError, match="cannot run itself"):
        lead_motions.add_child_row(sc, top, "Everything")


def test_a_missing_child_is_skipped_with_its_problem_line(scene):
    sc = scene
    _boom, _trol, comp = family(sc)
    comp.rows[0].child = "Nothing like it"
    why = lead_motions.row_problem(sc, comp.rows[0])
    assert why == "“Nothing like it” is no longer there – pick another lead motion or remove the bar."
    assert lead_motions.problems(sc, comp) == [why]
    assert lead_motions.leaf_joints(sc, comp) == ["Trolley"]
    comp.position = 100.0                                           # plays, never an error
    assert val(sc, "Trolley") == pytest.approx(1.5, abs=1e-6) and val(sc, "Boom") == pytest.approx(0.0, abs=1e-7)
    assert ("Nothing like it", why) in lead_motions.left_out(sc, comp)


def test_renaming_a_child_and_a_stop_follows_and_save_reopen_keeps_it_all(scene, tmp_path):
    sc = scene
    boom, _trol, comp = family(sc)
    lead_motions.set_stops(comp, [core.Stop("Boom done", 60.0)])
    comp.rows[1].child_from, comp.rows[1].child_to = 100.0, 0.0
    comp.in_menu = False
    a = _anim(sc)
    b = lead_motions.add_step(sc, a, comp, use_from=True)
    b.lead_stop = "Boom done"
    boom.name = "Luff up"
    assert comp.rows[0].child == "Luff up"
    comp.stops[0].name = "Luffed"
    assert b.lead_stop == "Luffed"
    assert lead_motions.stop_renamed(sc, "Set up", "Luffed", "Ready") == 1 and b.lead_stop == "Ready"
    comp.stops[0].name = "Ready"
    path = str(tmp_path / "comp.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    assert [(r.kind, r.child, r.child_from, r.child_to, r.start, r.end, r.easing) for r in comp.rows] == [
        ("LEAD", "Luff up", 0.0, 100.0, 0.0, 60.0, "LINEAR"), ("LEAD", "Trolley out", 100.0, 0.0, 40.0, 100.0, "LINEAR")]
    assert [(s.name, s.at) for s in comp.stops] == [("Ready", 60.0)] and comp.in_menu is False
    b = sc.fresing.animations[0].blocks[0]
    assert b.lead == "Set up" and b.lead_stop == "Ready"
    assert lead_motions.step_label(b) == "Set up: where it is → Ready"


def test_delete_asks_when_others_run_it_and_takes_their_bars(scene):
    sc = scene
    _boom, _trol, comp = family(sc)
    top = lead_motions.add(sc, "Everything")
    lead_motions.add_child_row(sc, top, "Set up", 0.0, 50.0)
    lead_motions.add_child_row(sc, top, "Boom up", 50.0, 100.0)
    assert lead_motions.used_in(sc, "Boom up") == ["Set up", "Everything"]
    assert lead_motions.delete_question(sc, "Boom up") == \
        "“Boom up” is used in Set up, Everything – remove its bars there too?"
    assert lead_motions.delete_question(sc, "Everything") == ""
    windows = [(r.start, r.end) for r in comp.rows]
    sc.fresing.lead_index = list(sc.fresing.lead_motions).index(sc.fresing.lead_motions["Boom up"])
    assert bpy.ops.fresing.lead_remove() == {"FINISHED"}
    assert "Boom up" not in sc.fresing.lead_motions
    comp, top = sc.fresing.lead_motions["Set up"], sc.fresing.lead_motions["Everything"]   # (items moved)
    assert [r.child for r in comp.rows] == ["Trolley out"] and (comp.rows[0].start, comp.rows[0].end) == windows[1]
    assert [r.child for r in top.rows] == ["Set up"]                 # its place 50–100 % stays as a pause
    assert "UNDO" in bpy.types.FRESING_OT_lead_remove.bl_options     # one undo step brings both back (real app test)


# ---------------------------------------------------------------------------
# the Lead motion step "to stop"
# ---------------------------------------------------------------------------

def test_a_lead_step_to_a_stop_keys_the_stops_values_and_warns_when_it_is_gone(scene):
    sc = scene
    _boom, _trol, comp = family(sc)
    lead_motions.set_stops(comp, [core.Stop("Boom done", 60.0)])
    a = _anim(sc)
    b = lead_motions.add_step(sc, a, comp, 0.0, 100.0, start=0.0, seconds=2.0, use_from=False)
    b.lead_stop = "Boom done"
    assert animation.block_label(b) == "Set up: 0 % → Boom done"
    assert lead_motions.step_to(sc, b) == (60.0, "")
    res = animation.bake(sc, a)
    assert not [w for w in res.get("warnings", []) if "stop" in w]
    f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)
    lib = {m.name: lead_motions.to_core(m) for m in sc.fresing.lead_motions}
    c = lead_motions.to_core(comp)
    for f in (f0 + (f1 - f0) // 3, f1):
        sc.frame_set(f)
        want = core.step_values(c, 0.0, 60.0, b.easing, (f - f0) / (f1 - f0), lib)
        assert val(sc, "Boom") == pytest.approx(want["Boom"], abs=1e-5), f
        assert val(sc, "Trolley") == pytest.approx(want["Trolley"], abs=1e-5), f
    sc.frame_set(f1)
    assert val(sc, "Boom") == pytest.approx(DEG(30), abs=1e-5)
    assert val(sc, "Trolley") == pytest.approx(0.5, abs=1e-5)       # Trolley out at 1/3 of its window at 60 %
    # the stop is gone: the step goes to To and says so
    animation.clear_keys(sc)
    comp.stops.clear()
    b.lead_to = 100.0
    assert lead_motions.step_to(sc, b)[0] == 100.0
    res = animation.bake(sc, a)
    assert "'Set up: 0 % → Boom done': the stop “Boom done” of “Set up” is no longer there – the step goes to " \
           "100 %" in res.get("warnings", [])
    sc.frame_set(f1)
    assert val(sc, "Trolley") == pytest.approx(1.5, abs=1e-5)


def test_from_where_it_is_and_the_step_notes_go_through_the_lookup(scene):
    sc = scene
    _boom, _trol, comp = family(sc)
    a = _anim(sc)
    lead_motions.add_step(sc, a, comp, 0.0, 50.0, start=0.0, seconds=1.0, use_from=False)
    b = lead_motions.add_step(sc, a, comp, 0.0, 100.0, start=1.0, seconds=1.0, use_from=True)
    st, pos = lead_motions.places_before(sc, a, b)
    assert pos == {"Set up": 50.0}
    p0, off = lead_motions.step_start(sc, comp, b, st, pos)
    assert p0 == pytest.approx(50.0, abs=0.05) and off == {}
    assert lead_motions.start_note(sc, a, b) == ("Starts at 50 % – where the joints are", False)
    assert lead_motions._moves(sc, b) == {"Boom", "Trolley"}


# ---------------------------------------------------------------------------
# a model update that removes a child's joint
# ---------------------------------------------------------------------------

def test_a_model_update_that_removes_a_childs_joint(scene):
    """Task 0694 (review 0667 lead #6): the joint goes WITH the model update – crane B leaves out one of crane A's
    four ISO 4017 bolts, and the slide joint on it goes with it – not removed by hand after the update."""
    from mathutils import Vector
    from fresing_render.blender import build
    sc = scene
    bolts = sorted((o for o in sc.objects if str(o.get(build.PROP_NAME, "")).startswith("ISO 4017")),
                   key=lambda o: o.name)
    assert len(bolts) == 4
    names = [joints.create(sc, "SLIDE", [o], o.matrix_world.translation.copy(), Vector((0, 0, 1)),
                           name=f"Bolt {k + 1}").name for k, o in enumerate(bolts)]
    lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    lead_motions.add(sc, "Bolts out", [core.Row(n, 0.0, 0.2, easing="LINEAR") for n in names])
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Bolts out", 40.0, 100.0)
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    gone = [n for n in names if joints.find(sc, n) is None]
    assert len(gone) == 1, [j.name for j in sc.fresing.joints]      # the update itself took the bolt's joint
    comp = sc.fresing.lead_motions["Set up"]
    assert [r.child for r in comp.rows] == ["Boom up", "Bolts out"]  # no lost rows
    assert len(sc.fresing.lead_motions["Bolts out"].rows) == 4
    assert lead_motions.leaf_joints(sc, comp) == ["Boom"] + names
    assert [j.name for j in lead_motions.usable(sc, comp)] == ["Boom"] + [n for n in names if n not in gone]
    assert (gone[0], "missing") in lead_motions.left_out(sc, comp)
    comp.position = 100.0                                          # no crash
    assert val(sc, "Boom") == pytest.approx(DEG(30), abs=1e-6)
    left = [n for n in names if n not in gone]
    assert all(val(sc, n) == pytest.approx(0.2, abs=1e-6) for n in left)
    a = _anim(sc)
    lead_motions.add_step(sc, a, comp, 0.0, 100.0, use_from=False)
    res = animation.bake(sc, a)
    assert any(f"'{gone[0]}'" in w and "missing" in w for w in res.get("warnings", [])), res.get("warnings")


# ---------------------------------------------------------------------------
# a joint-only lead motion: exactly today's path
# ---------------------------------------------------------------------------

def _keys(sc):
    out = {}
    for j in sc.fresing.joints:
        cb = animation._bag(j.motion) if j.motion is not None else None
        for fc in (cb.fcurves if cb is not None else ()):
            out[(j.name, fc.data_path, fc.array_index)] = [tuple(k.co) for k in fc.keyframe_points]
    return out


def test_a_joint_only_lead_motion_plays_bit_for_bit_as_before_also_after_save_and_reopen(scene, tmp_path):
    sc = scene
    rows = [core.Row("Boom", 0.0, DEG(30), 0, 60), core.Row("Trolley", 0.0, 1.5, 40, 100, "LINEAR")]
    lm = lead_motions.add(sc, "Boom and trolley", rows)
    before = core.LeadMotion("Boom and trolley", [core.Row(r.joint, float(r.v0), float(r.v1), r.start, r.end,
                                                           r.easing, r.stage) for r in lm.rows], 4.0, "")
    ps = [i * 0.5 for i in range(201)]
    want = [core.values(before, p) for p in ps]
    assert [lead_motions.values_at(lm, p) for p in ps] == want      # through the lookup: the same numbers, ==
    a = _anim(sc)
    lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=2.0, use_from=False)
    animation.bake(sc, a)
    keys = _keys(sc)
    assert keys
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Boom and trolley"]
    assert lead_motions.to_core(lm) == before
    assert [lead_motions.values_at(lm, p) for p in ps] == want
    animation.clear_keys(sc)
    animation.bake(sc, sc.fresing.animations[0])
    assert _keys(sc) == keys


# ---------------------------------------------------------------------------
# the drag bound
# ---------------------------------------------------------------------------

def test_the_drag_of_ten_children_of_ten_joints_stays_under_5_ms(scene):
    """Values + children's positions in Python per drag event (a fresh lookup each, as ``apply`` makes one)."""
    sc = scene
    for k in range(10):
        lead_motions.add(sc, f"Child {k}", [core.Row(f"J{k}_{i}", 0.0, 1.0 + i, 10.0 * i, 10.0 * i + 30.0)
                                            for i in range(10)])
    comp = lead_motions.add(sc, "Ten")
    with lead_motions.quiet():
        for k in range(10):
            r = comp.rows.add()
            r.kind, r.child, r.start, r.end, r.easing = "LEAD", f"Child {k}", 8.0 * k, 8.0 * k + 28.0, "LINEAR"
    assert len(lead_motions.leaf_joints(sc, comp)) == 100
    ts = []
    for i in range(60):
        p = 100.0 * i / 59
        t0 = time.perf_counter()
        lib = lead_motions.lib_of(sc)
        c = lead_motions.to_core(comp)
        v = core.values(c, p, lib)
        pos = core.child_positions(c, p, lib)
        ts.append((time.perf_counter() - t0) * 1000.0)
        assert len(v) == 100 and len(pos) == 10
    ts.sort()
    print(f"composite drag (values + positions): median {ts[len(ts) // 2]:.2f} ms, slowest {ts[-1]:.2f} ms")
    assert ts[len(ts) // 2] <= 5.0
