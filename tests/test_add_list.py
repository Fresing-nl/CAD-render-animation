"""Add to the animation (task 0856b): the one list behind the left panel, Add in the time line's header and Add here in
its right-click menu, and the button of its rows.

Without a window, on the test crane: what is listed and what an empty group says, the search, every kind added at the
playhead and at a moment, four poses and two cameras built and compared with the poses, a refusal in words that leaves
nothing behind, the values of the selected part's joints, the film above the size that is built by itself, what a time line
shows after a Build, and the Client view.
"""

from __future__ import annotations

import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

bpy = pytest.importorskip("bpy")
import test_key_states as T  # noqa: E402
from fresing_render.blender import animation, joints, ops_anim_bars, ops_key_states as K, states, tour  # noqa: E402

POSES = {"Lifted": (0.5, 0.0), "Reached": (0.5, 0.25), "Low": (0.1, 0.25), "Home": (0.0, 0.0)}
addon = T.addon


@pytest.fixture
def crane(tmp_path):
    """The test crane with four poses and two cameras, and no animation."""
    sc, _a = T.make_crane(str(tmp_path))
    sc.fresing.animations.clear()
    sc.fresing.poses.clear()
    for name, (boom, run) in POSES.items():
        T.put(sc, boom, run)
        states.save_pose(sc, name)
    T.put(sc, 0.0, 0.0)
    K.forget()
    return sc


def at(sc, seconds):
    sc.frame_set(1 + round(seconds * 25))


def times(sc):
    a = animation.active(sc)
    return sorted((round(b.start + b.duration, 2), b.kind) for b in a.blocks)


def group(sc, key, ob=None):
    return next(g for g in K.groups(sc, ob) if g.key == key)


def click(row, **kw):
    return bpy.ops.fresing.key_add(kind=row.kind, name=row.name, more=row.more, **kw)


def test_what_is_listed(crane):
    sc = crane
    assert [r.text for r in group(sc, "pose").rows] == ["As in the CAD file", *POSES]
    assert {"Front", "Side"} <= {r.text for r in group(sc, "camera").rows}
    view = group(sc, "view")
    assert not view.rows and "Exploded views…" in view.empty
    assert "Make one…" in group(sc, "lead").empty
    assert group(sc, "weather").closed and len(group(sc, "weather").rows) == 11
    assert not group(sc, "joint").rows and "Click a part" in group(sc, "joint").empty


def test_the_selected_part_gives_its_joints_nearest_first(crane):
    sc = crane
    joints.set_value(joints.find(sc, "Boom"), 0.5)
    part = next(o for o in tour._ob(sc, "TROLLEY.ASM").children_recursive if o.type == "MESH")
    rows = group(sc, "joint", part).rows
    assert [r.name for r in rows] == ["Trolley", "Boom"] and rows[1].text == "Boom at 28.6°"
    at(sc, 2.0)
    joints.set_value(joints.find(sc, "Boom"), 0.5)
    assert click(rows[1]) == {"FINISHED"}
    b = animation.active(sc).blocks[0]
    assert b.kind == "JOINT" and abs(b.to_angle - 0.5) < 1e-6 and times(sc) == [(2.0, "JOINT")]
    f = joints.find(sc, "Trolley")
    f.follows = "Boom"
    assert [r.name for r in group(sc, "joint", part).rows] == ["Boom"]      # a follower is no place to go to


def test_search():
    rows = [K.Row("POSE", f"Pose {i}", f"Pose {i}", "NONE") for i in range(23)]
    got, left = K.found(rows, "")
    assert len(got) == 10 and left == 13
    assert [r.name for r in K.found(rows, " pose 21")[0]] == ["Pose 21"]
    stop = K.Row("LEAD", "Boom up", "Out", "NONE", "stop:Out")
    assert K.found([stop], "boom out") == ([stop], 0) and K.found([stop], "x") == ([], 0)


def test_four_poses_and_two_cameras(crane):
    """No animation yet, no number typed: the playhead put somewhere, a row clicked; built at once each time."""
    sc = crane
    assert not len(sc.fresing.animations)
    for t, name in zip((3.0, 5.0, 7.0, 10.0), POSES):
        at(sc, t)
        assert K.add(sc, "POSE", name)[0]
        assert sc.fresing.anim_baked and not animation.is_stale(sc)
        assert sc.frame_current == 1 + round(t * 25)              # the playhead stays
    for t, name in ((0.0, "Front"), (7.0, "Side")):
        at(sc, t)
        ok, text = K.add(sc, "CAMERA", name)
        assert ok and name in text
    a = animation.active(sc)
    assert times(sc) == [(0.0, "CAMERA"), (3.0, "POSE"), (5.0, "POSE"), (7.0, "CAMERA"), (7.0, "POSE"), (10.0, "POSE")]
    for t, (boom, run) in zip((3.0, 5.0, 7.0, 10.0), POSES.values()):
        at(sc, t)
        assert abs(joints.get_value(joints.find(sc, "Boom")) - boom) < 1e-5
        assert abs(joints.get_value(joints.find(sc, "Trolley")) - run) < 1e-5
    assert len(sc.fresing.animations) == 1 and a.name == sc.fresing.anim_baked


def test_what_is_said(crane):
    sc = crane
    at(sc, 3.0)
    assert click(group(sc, "pose").rows[1]) == {"FINISHED"}
    s = K.said(sc)
    assert s["ok"] and s["row"] == ("POSE", "Lifted", "") and s["text"].startswith("Lifted at 3 s · the move takes 3 s")
    click(group(sc, "pose").rows[2])
    assert "in place of what was there" in K.said(sc)["text"] and len(animation.active(sc).blocks) == 1
    ok, text = K.add(sc, "POSE", "Gone")
    assert not ok and "'Gone'" in text and not K.said(sc)["ok"]
    K.forget()
    assert K.said(sc) == {}


def test_a_refusal_leaves_nothing_behind(crane):
    sc = crane
    from fresing_render.blender import key_states
    a = K._new_animation(sc)
    key_states.drop(sc, a, key_states.orbit(1.0, 4.0), 2.0)
    was = [(b.kind, b.start, b.duration) for b in a.blocks]
    ok, text = K.add(sc, "CAMERA", "Front", at=4.0)               # inside the orbit
    assert not ok and text and [(b.kind, b.start, b.duration) for b in a.blocks] == was
    sc.fresing.animations.remove(0)
    assert not K.add(sc, "POSE", "Gone")[0] and not len(sc.fresing.animations)


def test_views_leads_and_weather(crane):
    sc = crane
    from fresing_render.blender import lead_motions
    from fresing_render.core import lead_motions as core
    v = sc.fresing.exploded_views.add()
    v.name = "Apart"
    lm = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, 0.4)])
    st = lm.stops.add()
    st.name, st.at = "Half", 50.0
    part = lead_motions.add(sc, "Only a part", [core.Row("Boom", 0.0, 0.4)])
    part.in_menu = False
    lead = group(sc, "lead").rows
    assert [(r.text, r.more, r.inset) for r in lead] == [("Boom up", "whole", False), ("Half", "stop:Half", True)]
    view = group(sc, "view").rows[0]
    assert click(view, at=2.0) == {"FINISHED"}
    assert bpy.ops.fresing.key_add(kind="VIEW", name="Apart", more=view.side[1], at=4.0) == {"FINISHED"}
    a = animation.active(sc)
    assert [(b.xview, b.xview_from, b.xview_to) for b in a.blocks] == [("Apart", 0.0, 100.0), ("Apart", 100.0, 0.0)]
    assert click(lead[1], at=5.0) == {"FINISHED"} and a.blocks[-1].lead_stop == "Half"
    assert click(lead[0], at=6.0) == {"FINISHED"}
    assert bpy.ops.fresing.key_add(kind="LEAD", name="Boom up", more="back", at=11.0) == {"FINISHED"}
    assert [(b.lead_from, b.lead_to) for b in a.blocks][-2:] == [(0.0, 100.0), (100.0, 0.0)]
    storm = next(r for r in group(sc, "weather").rows if r.name == "STORM")
    assert click(storm, at=3.0) == {"FINISHED"}
    b = a.blocks[-1]
    assert b.kind == "WEATHER" and b.wx_preset == "STORM" and b.wx_wind > 7.0


def test_a_big_project_is_not_built_by_itself(crane, monkeypatch):
    sc = crane
    monkeypatch.setattr(ops_anim_bars, "BIG", 10)
    ok, text = K.add(sc, "POSE", "Lifted", at=2.0)
    assert ok and text.endswith("Build & play to see it") and not sc.fresing.anim_baked
    a = animation.active(sc)
    animation.bake(sc, a)
    assert not animation.is_stale(sc)
    assert K.add(sc, "POSE", "Home", at=4.0)[0]
    assert animation.is_stale(sc)                                 # "Out of date" in 6 Animation


def test_room_after_the_end():
    W = animation.view_wanted
    assert W((0, 250), 1, 101, False, 25) == (1, 126)             # a Build: the film and a quarter more
    assert W((0, 250), 1, 101, True, 25) is None                  # a click never zooms in
    assert W((0, 250), 1, 249, True, 25) == (1, 311)              # … but makes room at the end
    assert W((0, 250), 1, 2, False, 25) == (1, 27)                # a second at least
    assert W((60, 90), 1, 101, True, 25) == (1, 126)
    assert not animation._GROWING[0]
    with animation.growing():
        assert animation._GROWING[0]
    assert not animation._GROWING[0]


def test_not_in_the_client_view(crane, monkeypatch):
    from fresing_render.blender import lock, ui_add_list, workspaces
    assert ui_add_list.shown(bpy.context)
    monkeypatch.setattr(workspaces, "locked", lambda sc: True)
    assert not ui_add_list.shown(bpy.context)
    assert not lock.allowed("fresing.key_add")


def test_every_row_has_words_of_its_own(crane):
    sc = crane
    tips = set()
    for more, kind in (("", "HOME"), ("", "POSE"), ("", "CAMERA"), ("100", "VIEW"), ("0", "VIEW"), ("whole", "LEAD"),
                       ("back", "LEAD"), ("stop:Out", "LEAD"), ("", "JOINT"), ("", "WEATHER")):
        p = type("P", (), {"kind": kind, "name": "X", "more": more, "at": -1.0})()
        tips.add(K.FRESING_OT_key_add.description(bpy.context, p))
    assert len(tips) == 10 and all("at the playhead" in t and "\n" not in t for t in tips)
