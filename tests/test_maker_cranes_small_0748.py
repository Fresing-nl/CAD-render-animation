"""Task 0748: the Cranes step's small points – Girders on its own row, the lamps' sentence whole with *Set it*, one
*Lift and move* a crane, Play beside it, two cranes on a runway. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_cranes_small_0748.py
"""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from test_maker_cranes_page import _draw, _hall, _mods, registered  # noqa: E402,F401


def _crane(w=30.0, d=18.0):
    sc = _hall(w, d)
    assert bpy.ops.fresing.ws_crane_add() == {"FINISHED"}
    return sc


def _ops(seen):
    return [o[0] for o in seen["ops"]]


def test_girders_have_their_own_row():
    MW, MC, K, P = _mods()
    sc = _crane()
    from test_ui_maker_workshop import Recorder
    rows: dict = {}

    class Rows(Recorder):
        def prop(self, data, name, *a, **k):
            rows[name] = id(self)
            super().prop(data, name, *a, **k)

        def _child(self, *a, **k):
            return Rows(self.errors, self.seen)

        row = column = box = split = grid_flow = _child

    P.one_open(sc)
    P.draw(Rows([]), bpy.context)
    assert rows["crane_girders"] != rows["crane_capacity"]     # not on the capacity's row


def test_lamps_said_whole_once_and_set_it_writes_the_drop():
    MW, MC, K, P = _mods()
    sc = _crane()
    rid = MW.get(sc).rooms[0].id
    MW.set_room(sc, rid, lamp_drop=6.0)
    notes = P.lamp_notes(sc)
    assert [r for r, _ in notes] == [rid]
    sentence = notes[0][1]
    seen = _draw(sc)
    assert sentence not in seen["labels"]                      # wrapped, never one long label
    assert "".join(sentence.split()) in "".join("".join(seen["labels"]).split())
    assert _ops(seen).count("fresing.ws_lamps_set") == 1
    assert "Lamps too low: see 6 Cranes" in seen["labels"]
    assert "lamps hang in the crane" not in K.problem_line(sc, "k1")
    drop = next(p.values["drop"][0] for p in MW.checked(sc) if p.code == "crane_lamps")
    assert bpy.ops.fresing.ws_lamps_set(room=rid) == {"FINISHED"}
    assert MW.get(sc).room(rid).lamp_drop == pytest.approx(drop)
    assert not P.lamp_notes(sc)
    assert "UNDO" in bpy.types.FRESING_OT_ws_lamps_set.bl_options
    assert bpy.ops.fresing.ws_lamps_set(room=rid) == {"CANCELLED"}


def test_pressed_again_the_motion_is_made_again():
    MW, MC, K, P = _mods()
    sc = _crane()
    lms = sc.fresing.lead_motions
    for _ in range(4):
        assert bpy.ops.fresing.ws_crane_lead() == {"FINISHED"}
    assert len(lms) == 1
    assert lms[0].name == "Lift and move – " + MC.WC.crane_of(MC.roots(sc)["k1"]).name
    del lms[0][MC.LIFT]                                        # one from an older version: just as made = still ours
    assert bpy.ops.fresing.ws_crane_lead() == {"FINISHED"}
    assert len(lms) == 1


def test_a_changed_motion_is_kept_and_a_new_one_made():
    MW, MC, K, P = _mods()
    sc = _crane()
    lms = sc.fresing.lead_motions
    bpy.ops.fresing.ws_crane_lead()
    lms[0].rows[1].v1 = lms[0].rows[1].v1 * 0.5
    mine = lms[0].rows[1].v1
    lm, words = MC.lift_and_move(sc, "k1")
    assert len(lms) == 2 and "is kept" in words
    assert lms[0].rows[1].v1 == pytest.approx(mine)
    MC.lift_and_move(sc, "k1")
    assert len(lms) == 2                                       # the new one is made again


def test_the_machine_moved_the_motion_follows():
    MW, MC, K, P = _mods()
    sc = _crane()
    lms = sc.fresing.lead_motions
    bpy.ops.fresing.ws_crane_lead()
    before = [(r.v0, r.v1) for r in lms[0].rows]
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(20.0, 12.0, 1.0))
    root = bpy.data.objects.new("Machine", None)
    sc.collection.objects.link(root)
    bpy.context.object.parent = root
    original = MW.machine_roots
    MW.machine_roots = lambda s: [root]
    try:
        bpy.context.view_layer.update()
        MC.lift_and_move(sc, "k1")
    finally:
        MW.machine_roots = original
    assert len(lms) == 1
    assert [(r.v0, r.v1) for r in lms[0].rows] != before


def test_play_and_the_slider_beside_the_button():
    MW, MC, K, P = _mods()
    sc = _crane()
    assert any("makes a motion to play here" in x for x in _draw(sc)["labels"])
    bpy.ops.fresing.ws_crane_lead()
    seen = _draw(sc)
    assert "fresing.lead_play" in _ops(seen) and "position" in seen["props"]
    bpy.ops.fresing.lead_play(index=0)
    assert sc.fresing.lead_motions[0].position == pytest.approx(100.0)


def test_two_cranes_say_when_one_drives_into_the_other():
    MW, MC, K, P = _mods()
    sc = _crane()
    assert bpy.ops.fresing.ws_crane_second() == {"FINISHED"}
    sc.fresing.maker.pick = "crane k1"
    bpy.ops.fresing.ws_crane_lead()
    assert MC.crash_line(sc, "k1") == ""                       # the other stands parked at the far end
    other = MC.WC.joint(sc, MC.roots(sc)["k1.2"], "bridge")
    from fresing_render.blender import joints
    ends = [v for r in sc.fresing.lead_motions[0].rows if r.joint.endswith("bridge") for v in (r.v0, r.v1)]
    travel = MC.WC.crane_of(MC.roots(sc)["k1.2"])
    top = MC.C.sizes(travel).limits["bridge"][1]
    joints.set_value(other, top)                               # driven towards the first
    bpy.context.view_layer.update()
    line = MC.crash_line(sc, "k1")
    assert ends and "Bridge joint back to 0" in line
    sc.fresing.maker.pick = "crane k1"
    assert "back to 0" in " ".join(_draw(sc)["labels"]).replace("  ", " ")
