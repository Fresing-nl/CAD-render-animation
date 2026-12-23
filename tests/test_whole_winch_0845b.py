"""Task 0845b: the whole winch turns – drum, flanges, shaft and the wire wound on it, with ONE joint.

Before, a route drawn from a wire that is a part of its own turned that wire only; Add drum afterwards made a second joint
(85° and 70° for the same load), and when it failed the winch had lost its joint.

Angles are measured on the parts themselves (never read from a joint), on an invented hoist (tools/make_test_winch.py): a winch as two
parts (drum, wire on it), as many (barrel, flanges, shaft, bolts, brake disc, motor …), and as a flat STEP without
sub-assemblies."""

import json
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import fresing_render  # noqa: E402
import make_test_winch as W  # noqa: E402
from fresing_render.blender import animation, build, drawn, flex, hover, joints, ops_winch, paths, spool, winch  # noqa: E402

WX, WZ, HZ, R, D = W.WX, W.WZ, W.HZ, W.R, W.D
MID = (W.OUT + 0.5 * D) * 0.001                           # m: a wire on it runs at this radius
AXIS = (Vector((WX, 0.0, WZ)) * 0.001, Vector((0.0, 1.0, 0.0)))
WHOLE = ["WINCH DRUM", "WIRE ON DRUM"]
SPLIT = ["BARREL", "DRUM FLANGE", "DRUM SHAFT", "FLANGE BOLT", "HOIST ROPE"]
SAME = math.radians(0.02)


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def steps(tmp_path_factory):
    out, folder = {}, tmp_path_factory.mktemp("winch")
    for kind in ("whole", "split", "flat", "double"):
        out[kind] = str(folder / f"{kind}.step")
        W.write(kind, out[kind])
    return out


def load(folder, step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    ops_winch.ASKED[0] = ""
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def cast(sc, o, d):
    bpy.context.view_layer.update()
    return hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector(o) * 0.001, Vector(d))


def route(sc, under=False, wind=False):
    """The wire clicked as a user does: the wire on the drum (its far side: it leaves over the top; its underside: it
    leaves from below), the head sheave, the load."""
    a = cast(sc, (WX, 100.0, WZ - 330.0), (0, 0, 1)) if under else cast(sc, (WX + 1000.0, 100.0, WZ), (-1, 0, 0))
    s, e = cast(sc, (0.0, 0.0, HZ + 1000.0), (0, 0, -1)), cast(sc, (-R, 0.0, 2000.0), (0, 0, -1))
    assert a[0].get(build.PROP_NAME) in ("WIRE ON DRUM", "HOIST ROPE") and e[0].get(build.PROP_NAME) == "LOAD"
    _it, notes = paths.draw_cable(sc, drawn.spot(*a), [(s[0], np.array(s[2]), False)], drawn.spot(*e), name="Hoist",
                                  look="ROPE", diameter=D * 0.001, wind=wind)
    return notes


def tight(sc):
    joints.create(sc, "SLIDE", [named(sc, "LOAD")], Vector((-R, 0.0, 700.0)) * 0.001, Vector((0, 0, 1)), name="Load")
    paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)


def lift(sc, metres):
    joints.set_value(joints.find(sc, "Load"), metres)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def angles(sc, metres=0.2) -> dict:
    """{part: [how far each copy turned about +Y (rad)]} when the load goes up ``metres`` – measured on the parts."""
    parts = [o for o in sc.objects if o.get(build.PROP_KIND) == "part"]
    lift(sc, 0.0)
    was = {o.name: np.array(o.matrix_world) for o in parts}
    lift(sc, metres)
    out = {}
    for o in parts:
        m = (np.array(o.matrix_world) @ np.linalg.inv(was[o.name]))[:3, :3]
        out.setdefault(o.get(build.PROP_NAME), []).append(math.atan2(0.5 * (m[0, 2] - m[2, 0]), 0.5 * (np.trace(m) - 1.0)))
    lift(sc, 0.0)
    return out


def one_angle(got: dict, turning, want=None) -> float:
    """Every part of ``turning`` turned the same angle, every other part of the winch none."""
    a = got[turning[0]][0]
    assert abs(a) > math.radians(20.0), got
    for n in turning:
        assert all(abs(x - a) < SAME for x in got[n]), (n, {k: np.degrees(v) for k, v in got.items()})
    for n in got:
        if n not in turning and n != "SHEAVE":
            assert all(abs(x) < SAME for x in got[n]), (n, np.degrees(got[n]))
    if want is not None:
        assert a == pytest.approx(want, abs=0.02 * abs(want))
    return a


def turners(sc) -> list:
    """The joints that turn about the drum's axis."""
    out = []
    for j in sc.fresing.joints:
        m = j.frame.matrix_world if j.kind == "ROTATE" else None
        if m is not None and abs(m.translation.x - WX * 0.001) < 0.01 and abs(m.translation.z - WZ * 0.001) < 0.01:
            out.append(j.name)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 1, 2: a route drawn from the wire turns the whole drum, nothing else
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("under", [False, True])
@pytest.mark.parametrize("kind", ["whole", "split", "flat"])
def test_a_route_drawn_from_the_wire_turns_the_whole_drum(tmp_path, steps, kind, under):
    sc = load(tmp_path, steps[kind])
    notes = route(sc, under)
    turning = WHOLE if kind == "whole" else SPLIT + ["BRAKE DISC"]
    assert len(turners(sc)) == 1, [j.name for j in sc.fresing.joints]
    assert any("turn as one with joint" in n for n in notes), notes
    tight(sc)
    # up = wound in: the drum's top goes away from the sheave (+Y turn), or its underside does (−Y turn)
    one_angle(angles(sc), turning, (-1.0 if under else 1.0) * 0.2 / MID)
    asked = {n: on for n, _obs, on in winch.question(sc, turners(sc)[0])}
    assert asked == ({} if kind == "whole" else {"BRAKE DISC": True, "DRIVE": False})


def test_with_layers_from_the_start_it_turns_as_one(tmp_path, steps):
    for under in (False, True):
        sc = load(tmp_path, steps["split"])
        notes = route(sc, under, wind=True)
        assert len(sc.fresing.spools) == 1 and not any("could not be set up" in n for n in notes), notes
        assert sc.fresing.spools[0].part.get(build.PROP_NAME) == "BARREL" and len(turners(sc)) == 1
        lo, hi = spool.fleet(sc, sc.fresing.spools[0])
        assert math.degrees(max(lo, hi)) < 10.0                 # (90° before: the start read as a bend beside the drum)
        tight(sc)
        a = one_angle(angles(sc), SPLIT + ["BRAKE DISC"])
        assert (a < 0.0) == under and 0.2 / 0.4 < abs(a) < 0.2 / 0.2
        dg = bpy.context.evaluated_depsgraph_get()
        assert len(named(sc, "HOIST ROPE").evaluated_get(dg).data.vertices) == 0        # its CAD shape gave way


def test_a_drum_with_its_own_joint_keeps_it_and_takes_the_wire(tmp_path, steps):
    sc = load(tmp_path, steps["whole"])
    joints.create(sc, "ROTATE", [named(sc, "WINCH DRUM")], *AXIS, name="My winch")
    notes = route(sc)
    assert turners(sc) == ["My winch"] and any("'My winch' now" in n for n in notes), notes
    tight(sc)
    one_angle(angles(sc), WHOLE, 0.2 / MID)
    assert winch.TOLD not in sc and ops_winch.ASKED[0] == ""
    paths.remove(sc, 0)
    assert turners(sc) == ["My winch"]                          # the user's joint is never the app's to take away


def test_two_joints_the_user_made_are_left_alone(tmp_path, steps):
    sc = load(tmp_path, steps["whole"])
    joints.create(sc, "ROTATE", [named(sc, "WINCH DRUM")], *AXIS, name="A")
    joints.create(sc, "ROTATE", [named(sc, "WIRE ON DRUM")], *AXIS, name="B")
    notes = route(sc)
    assert sorted(turners(sc)) == ["A", "B"] and any("left as they are" in n for n in notes), notes


def test_taking_the_cable_off_leaves_the_winch_as_it_was(tmp_path, steps):
    sc = load(tmp_path, steps["split"])
    before = {o.name: (o.parent.name if o.parent else "", np.round(np.array(o.matrix_world), 6).tolist())
              for o in sc.objects if o.get(build.PROP_KIND) == "part"}
    route(sc)
    paths.remove(sc, 0)
    bpy.context.view_layer.update()
    assert not len(sc.fresing.joints)
    assert before == {o.name: (o.parent.name if o.parent else "", np.round(np.array(o.matrix_world), 6).tolist())
                      for o in sc.objects if o.get(build.PROP_KIND) == "part"}


# ---------------------------------------------------------------------------------------------------------------------
# 3: Add drum afterwards
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("click", ["BARREL", "DRUM FLANGE", "HOIST ROPE"])
@pytest.mark.parametrize("under", [False, True])
def test_add_drum_afterwards_gives_one_angle(tmp_path, steps, under, click):
    sc = load(tmp_path, steps["split"])
    route(sc, under)
    tight(sc)
    sp = spool.add(sc, "DRUM", named(sc, click), "Hoist", axis=AXIS)
    assert sp.part.get(build.PROP_NAME) == "BARREL" and turners(sc) == [sp.joint] == ["BARREL turn"]
    assert sp.coil.get(build.PROP_NAME) == "HOIST ROPE"
    a = one_angle(angles(sc), SPLIT + ["BRAKE DISC"])
    assert (a < 0.0) == under and 0.2 / 0.4 < abs(a) < 0.2 / 0.2
    spool.remove(sc, 0)                                         # off again: the wheel's joint, one angle still
    assert len(turners(sc)) == 1
    one_angle(angles(sc), SPLIT + ["BRAKE DISC"], (-1.0 if under else 1.0) * 0.2 / MID)


def test_a_click_on_the_flanges_flat_side_finds_the_drums_axis(tmp_path, steps):
    sc = load(tmp_path, steps["whole"])
    route(sc)
    hit = cast(sc, (WX - 250.0, -2000.0, WZ + 200.0), (0, 1, 0))
    assert hit[0].get(build.PROP_NAME) == "WINCH DRUM"
    o, d = joints.axis_from_hit(*hit)[:2]
    assert abs(o[0] - WX * 0.001) > 0.1                         # (a flat face says which way it faces, not the middle)
    at, way = spool._true_axis(hit[0], np.array(hit[0].matrix_world), o, d)
    assert abs(at[0] - WX * 0.001) < 1e-4 and abs(at[2] - WZ * 0.001) < 1e-4 and abs(way[1]) > 0.9999
    spool.add(sc, "DRUM", hit[0], "Hoist", axis=(o, d))
    assert len(turners(sc)) == 1


def _as_before(sc):
    """The winch as a version before this task left it: only the wire turns."""
    j = joints.find(sc, turners(sc)[0])
    joints.remove_members(sc, j, [m for m in joints.members(j) if m.get(build.PROP_NAME) not in ("WIRE ON DRUM",
                                                                                                "HOIST ROPE")])


def film(sc, metres=1.0):
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Lift", 0.0, "25"
    for start, to in ((0.0, metres), (1.0, 0.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", "Load", start, 1.0, to
    animation.bake(sc, a)
    return a


def test_a_project_from_before_says_once_what_to_do_and_add_drum_does_it(tmp_path, steps):
    sc = load(tmp_path, steps["whole"])
    route(sc)
    tight(sc)
    _as_before(sc)
    film(sc)
    got = angles_in_film(sc)
    assert abs(got["WIRE ON DRUM"]) > 1.0 and abs(got["WINCH DRUM"]) < 1e-3     # (the fault, as such a project plays)
    sc.fresing.last_message = ""
    paths._check_opened()                                       # what opening a project runs
    assert "press Add drum" in sc.fresing.last_message and animation.is_stale(sc)
    sc.fresing.last_message = ""
    paths._check_opened()
    assert sc.fresing.last_message == ""                        # once
    spool.add(sc, "DRUM", named(sc, "WINCH DRUM"), "Hoist", axis=AXIS)
    animation.bake(sc, sc.fresing.animations[0])
    got = angles_in_film(sc)
    assert abs(got["WIRE ON DRUM"]) > 1.0 and got["WIRE ON DRUM"] == pytest.approx(got["WINCH DRUM"], abs=SAME)


def test_on_a_moving_ship_the_whole_winch_turns_as_on_a_still_one(tmp_path, steps):
    """With its layers, at every frame, against the ship (task 0845a's rule for the whole winch)."""
    from fresing_render.blender import vessel_motion
    sc = load(tmp_path, steps["split"])
    route(sc)
    tight(sc)
    spool.add(sc, "DRUM", named(sc, "BARREL"), "Hoist", axis=AXIS)
    sc.fresing.env_detail, sc.fresing.background = "SIMPLE", "SEA"
    a = film(sc)
    a.blocks[0].duration, a.blocks[1].start, a.blocks[1].duration = 5.0, 5.0, 5.0
    frame, got = named(sc, "WINCH FRAME"), []
    for strength in (0.0, 100.0):
        animation.clear_keys(sc)
        sc.fresing.vessel.enabled, sc.fresing.vessel.strength = strength > 0.0, strength or 100.0
        vessel_motion.sync(sc)
        animation.bake(sc, a)
        turns, ship = [], []
        for k in range(sc.frame_start, sc.frame_end + 1, 5):
            sc.frame_set(k)
            back = np.linalg.inv(np.array(frame.matrix_world))
            ship.append(frame.matrix_world.translation.z)
            row = []
            for n in ("BARREL", "HOIST ROPE", "DRUM SHAFT", "DRUM FLANGE"):
                m = (back @ np.array(named(sc, n).matrix_world))[:3, :3]
                row.append(m)
            turns.append(row)
        got.append(np.array(turns))
        assert (np.ptp(ship) > 0.03) == (strength > 0.0), np.ptp(ship)
    assert np.abs(got[1] - got[0]).max() < math.radians(0.1)
    assert np.abs(got[0] - got[0][0]).max() > 0.9                       # (it does turn, more than a quarter)
    assert np.abs(got[1][-1] - got[1][0]).max() < math.radians(0.1)     # and is back at the end


def test_a_whole_winch_says_nothing_on_opening(tmp_path, steps):
    sc = load(tmp_path, steps["split"])
    route(sc)
    tight(sc)
    film(sc)
    sc.fresing.last_message = ""
    paths._check_opened()
    assert sc.fresing.last_message == "" and not animation.is_stale(sc)


def angles_in_film(sc) -> dict:
    """{part: its turn about +Y in the middle of the film (rad, within half a turn)}."""
    names = [o for o in sc.objects if o.get(build.PROP_KIND) == "part"]
    sc.frame_set(sc.frame_start)
    was = {o.name: np.array(o.matrix_world) for o in names}
    sc.frame_set(sc.frame_start + 12)
    out = {}
    for o in names:
        m = (np.array(o.matrix_world) @ np.linalg.inv(was[o.name]))[:3, :3]
        out[o.get(build.PROP_NAME)] = math.atan2(0.5 * (m[0, 2] - m[2, 0]), 0.5 * (np.trace(m) - 1.0))
    sc.frame_set(sc.frame_start)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 4: when it fails, everything is as before
# ---------------------------------------------------------------------------------------------------------------------

def state(sc) -> dict:
    """Everything Add drum may touch, as plain data, and where every part is along the film."""
    out = {"joints": {j.name: (j.kind, sorted(m.name for m in joints.members(j)), j.follows, j.couple_table,
                               round(j.couple_ratio, 5), str(j.motion.get(paths.TAG)), round(joints.get_value(j), 5))
                      for j in sc.fresing.joints},
           "spools": [(s.name, s.joint, s.cable) for s in sc.fresing.spools],
           "cables": [(c.name, c.a_kind, c.b_kind, c.a_part.name if c.a_part else "", bool(c.keep_tight), bool(c.reverse),
                       round(c.length, 4), [(k.name, k.kind, k.joint, bool(k.made_joint), bool(k.coupled), k.side,
                                             k.carrier.name if k.carrier else "", round(k.radius, 5)) for k in c.contacts])
                      for c in sc.fresing.cables],
           "objects": sorted(o.name for o in sc.objects), "built": sc.fresing.anim_baked,
           "modifiers": {o.name: [m.name for m in o.modifiers] for o in sc.objects if len(o.modifiers)}}
    places = []
    if sc.fresing.anim_baked:
        for k in range(sc.frame_start, sc.frame_end + 1, 7):
            sc.frame_set(k)
            places.append({o.name: np.round(np.array(o.matrix_world), 4).tolist() for o in sc.objects
                           if o.get(build.PROP_KIND) == "part"})
        sc.frame_set(sc.frame_start)
    out["places"] = places
    return json.loads(json.dumps(out))


def same_state(a: dict, b: dict) -> None:
    for k in a:
        if k != "places":
            assert a[k] == b[k], k
    assert len(a["places"]) == len(b["places"])
    for f, g in zip(a["places"], b["places"]):
        for n in f:
            assert np.allclose(f[n], g[n], atol=3e-4), n


@pytest.mark.parametrize("built", [False, True])
@pytest.mark.parametrize("where", ["_read", "_attach", "_write_tables", "_draw"])
@pytest.mark.parametrize("old", [False, True])
def test_a_failure_leaves_everything_as_it_was(tmp_path, steps, monkeypatch, where, built, old):
    if old and where in ("_attach", "_draw"):
        pytest.skip("the first and the third place say it for a winch from before")
    sc = load(tmp_path, steps["split"])
    route(sc)
    tight(sc)
    if old:
        _as_before(sc)
    if built:
        film(sc)
    before = state(sc)

    def fault(*_a, **_k):
        raise AttributeError("'NoneType' object has no attribute 'get'")
    monkeypatch.setattr(spool, where, fault)
    with pytest.raises(spool.SpoolError, match="Nothing was changed"):
        spool.add(sc, "DRUM", named(sc, "BARREL"), "Hoist", axis=AXIS)
    monkeypatch.undo()
    same_state(before, state(sc))
    spool.add(sc, "DRUM", named(sc, "BARREL"), "Hoist", axis=AXIS)              # and it still works
    one_angle(angles(sc), SPLIT + ["BRAKE DISC"])


def test_a_finished_project_whose_wire_was_read_from_the_load(tmp_path, steps, monkeypatch):
    """0830c's last case: a film built, the wire read from the load's end (as versions before 0845a did), only the wire
    turning. Add drum turns the reading round, which makes and takes away joints: the drum's was then looked up in the
    old list ("'NoneType' object has no attribute 'get'") and the winch was left without a joint."""
    sc = load(tmp_path, steps["whole"])
    real = paths.read_cad
    monkeypatch.setattr(paths, "read_cad", lambda *a, starts=None, **k: real(
        *a, starts=np.array((-R, 0.0, 700.0)) * 0.001 if starts is not None else None, **k))
    route(sc)
    monkeypatch.undo()
    tight(sc)
    assert paths.find(sc, "Hoist").a_part.get(build.PROP_NAME) == "LOAD"
    film(sc)
    spool.add(sc, "DRUM", named(sc, "WINCH DRUM"), "Hoist", axis=AXIS)
    assert len(turners(sc)) == 1
    a = one_angle(angles(sc), WHOLE)
    assert a > 0.0                                              # up = wound in, off the top


def test_a_refusal_in_words_changes_nothing_either(tmp_path, steps):
    """The wire is far too thick for the drum: said in words, the winch keeps its joint and its film."""
    sc = load(tmp_path, steps["whole"])
    route(sc)
    tight(sc)
    film(sc)
    before = state(sc)
    with pytest.raises(spool.SpoolError):
        spool.add(sc, "DRUM", named(sc, "SHEAVE"), "Hoist", axis=(Vector((0, 0, HZ * 0.001)), Vector((0, 1, 0))))
    same_state(before, state(sc))


# ---------------------------------------------------------------------------------------------------------------------
# 5: the note names something that can be done
# ---------------------------------------------------------------------------------------------------------------------

def test_the_note_says_what_can_be_done(tmp_path, steps):
    sc = load(tmp_path, steps["whole"])
    named(sc, "WINCH DRUM")[build.PROP_NAME] = "GEARBOX"        # no drum the app may turn under the wire
    notes = route(sc, wind=True)
    note = next(n for n in notes if "could not be set up" in n)
    assert "is the wire, not the drum" in note and "Hide the wire (right-click it > Hide)" in note and \
        "press Add drum" in note
    named(sc, "GEARBOX")[build.PROP_NAME] = "WINCH DRUM"
    sp = spool.add(sc, "DRUM", named(sc, "WINCH DRUM"), "Hoist", axis=AXIS)     # … and doing it works
    assert sp.part.get(build.PROP_NAME) == "WINCH DRUM" and len(turners(sc)) == 1


# ---------------------------------------------------------------------------------------------------------------------
# asked when unsure; names and shapes
# ---------------------------------------------------------------------------------------------------------------------

def test_the_question_puts_the_ticked_parts_on_the_joint(tmp_path, steps):
    sc = load(tmp_path, steps["split"])
    route(sc)
    tight(sc)
    assert paths.ask_what_turns(bpy.context, paths.find(sc, "Hoist")) and ops_winch.ASKED[0] == turners(sc)[0]
    rows = ops_winch.rows_of(sc, turners(sc)[0], False)
    assert [(n, on) for n, _o, on in rows] == [("BRAKE DISC", True), ("DRIVE", False)]
    ticks = [False, True] + [False] * (ops_winch.MOST - 2)      # the disc stands, the drive turns
    assert bpy.ops.fresing.drum_turns("EXEC_DEFAULT", joint=turners(sc)[0], turns=ticks) == {"FINISHED"}
    one_angle(angles(sc), SPLIT + ["DRIVE"], 0.2 / MID)
    everything = {n: on for n, _o, on in ops_winch.rows_of(sc, turners(sc)[0], True)}
    assert everything["DRUM FLANGE"] and not everything["BEARING BLOCK"] and "BARREL" not in everything
    ticks[0] = True
    assert bpy.ops.fresing.drum_turns("EXEC_DEFAULT", joint=turners(sc)[0], turns=ticks) == {"FINISHED"}
    one_angle(angles(sc), SPLIT + ["DRIVE", "BRAKE DISC"], 0.2 / MID)


def test_a_second_drum_on_the_shaft_is_asked_about_and_stands(tmp_path, steps):
    sc = load(tmp_path, steps["double"])
    route(sc)
    tight(sc)
    asked = {n: on for n, _obs, on in winch.question(sc, turners(sc)[0])}
    assert asked == {"BARREL 2": False, "DRUM FLANGE 2": False, "HOIST ROPE 2": False}
    one_angle(angles(sc), SPLIT, 0.2 / MID)


@pytest.mark.parametrize("name, wire", [("WIRE ON DRUM", True), ("DRUM WIRE", True), ("Hoist rope 20 mm", True),
                                        ("STAALDRAAD", True), ("WIRE_ON_DRUM", True), ("ROPE DRUM", False),
                                        ("CABLE DRUM FLANGE", False), ("KABELTROMMEL", False), ("BARREL", False),
                                        ("SEIL AUF TROMMEL", True)])
def test_a_name_means_the_wire_or_the_drum(name, wire):
    assert winch.wire_word(name) is wire


def test_names_in_words():
    class Ob(dict):
        name = "x"
    obs = [Ob({build.PROP_NAME: n}) for n in ("DRUM", "FLANGE", "FLANGE")]
    assert winch.names_text(obs[:1]) == "'DRUM'" and winch.names_text(obs) == "'DRUM' and 'FLANGE' (2)"
