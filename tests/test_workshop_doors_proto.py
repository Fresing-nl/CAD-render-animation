"""Prep P0622 (prototype): doors that open – core/workshop_doors.py without Blender. Rename to
test_workshop_doors.py in the build task and keep every check.

    ~/venv/bin/python -m pytest -q tests/test_workshop_doors_proto.py
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_doors as D


def _ex():
    return W.example()


def test_every_door_kind_gets_a_model_with_one_user_joint():
    ws = _ex()
    seen = {}
    for o in ws.openings:
        assert D.opens(o) == (o.kind != "window")
        if not D.opens(o):
            continue
        m = D.model(W.opening_spec(ws, o.id), D.door_of(o))
        leaders = [j for j in m.joints if not j.follows]
        assert len(leaders) == 1, o.kind                     # one joint the user moves (a pair: leaf 2 follows)
        assert all(p.part.tris() > 0 for p in m.pieces)
        keys = [e.key for e in m.empties] + [p.key for p in m.pieces]
        assert len(keys) == len(set(keys)), keys              # one key per object of the door
        seen[o.kind] = m
    assert set(seen) == {"door", "double", "roller", "sectional"}
    assert seen["double"].joints[1].follows == "leaf 1"


def test_the_frame_is_right_handed_and_y_is_the_leafs_side():
    ws = _ex()
    for o in ws.openings:
        sp = W.opening_spec(ws, o.id)
        M = np.array(D.frame(sp))
        assert np.linalg.det(M[:3, :3]) == pytest.approx(1.0)
        assert M[:2, 1] == pytest.approx(sp["inner"])
        assert M[:2, 3] == pytest.approx(sp["centre"])


def test_the_track_is_continuous_and_its_panels_keep_their_length():
    rise, rad = 4.25, 0.38
    s = np.linspace(0.0, 9.0, 2001)
    pts = np.array([D.track_point(x, rise, rad) for x in s])
    step = np.hypot(*np.diff(pts, axis=0).T)
    assert step.max() == pytest.approx(s[1] - s[0], rel=1e-6)          # parametrised by its length: no jumps
    worst = [0.0]
    for s0 in (0.0, 1.2, 3.6):
        for lift in np.linspace(0.0, 4.2, 22):
            (yb, zb), (dy, dz) = D.panel_place(s0, lift, 0.7, rise, rad)
            assert math.hypot(dy, dz) == pytest.approx(1.0)
            # both rollers on the track: the upper one is found one panel (a chord) away
            yt, zt = yb + 0.7 * dy, zb + 0.7 * dz
            ss = np.linspace(s0 + lift, s0 + lift + 1.0, 4001)
            off = min(math.hypot(yt - a, zt - b) for a, b in (D.track_point(x, rise, rad) for x in ss))
            worst[0] = max(worst[0], off)
    assert worst[0] < 0.0005, worst                                    # within 0.5 mm of the track


def test_a_sectional_door_open_lies_on_its_level_track():
    ws = _ex()
    sp = W.opening_spec(ws, "o3")
    m = D.model(sp)
    rise, rad, ph = m.nodes["rise"], m.nodes["radius"], m.nodes["pitch"]
    lift = m.joints[0].limits[1]
    (yb, zb), (dy, dz) = D.panel_place(0.0, lift, ph, rise, rad)     # the lowest panel, door fully open
    assert zb >= sp["height"] - 1e-6                                   # the opening is clear
    (yb, zb), (dy, dz) = D.panel_place(lift - ph, lift, ph, rise, rad)
    top = D.panel_place(sp["height"] - ph, lift, ph, rise, rad)       # the top panel is on the level part
    assert top[1][1] == pytest.approx(0.0, abs=1e-9) and top[0][1] == pytest.approx(rise + rad)
    _, _, run = D.track(sp)
    assert top[0][0] + ph <= rad + run + 1e-6                          # and the track is long enough for it


def test_door_choices_from_more_with_defaults():
    ws = _ex()
    o = ws.opening("o2")
    assert D.door_of(o) == D.Door("door", "left", "swing", 90.0)
    o.more.update(hand="right", swing=120)
    d = D.door_of(o)
    assert (d.hand, d.swing) == ("right", 120.0)
    o.more.update(hand="up", swing=float("nan"))
    d = D.door_of(o)
    assert (d.hand, d.swing) == ("left", 90.0)
    assert any("hinge side" in p.sentence() for p in D.problems(ws))
    back = W.from_data(W.to_data(ws))                                   # the keys travel with the workshop's dict
    assert back.opening("o2").more["hand"] == "up"


def test_hand_puts_the_hinge_on_the_other_jamb():
    ws = _ex()
    sp = W.opening_spec(ws, "o2")
    a = D.model(sp, D.Door("door", "left"))
    b = D.model(sp, D.Door("door", "right"))
    assert a.empties[0].at[0] == pytest.approx(-b.empties[0].at[0])
    assert a.joints[0].direction[2] == -b.joints[0].direction[2]


def test_a_sectional_door_without_headroom_is_named():
    ws = W.rectangle(12.0, 10.0, 4.5, "pitched", 10.0)
    w = ws.walls[0].id
    o = ws.add_opening(w, 6.0, "sectional", width=4.0, height=4.2)
    probs = D.problems(ws)
    assert [p.code for p in probs] == ["headroom"]
    assert "for the bend of its tracks" in probs[0].sentence()
    o.height = 3.6                                        # leaves 0.6 m: enough for the bend
    assert D.problems(ws) == []


def test_a_sliding_gate_needs_wall_beside_it():
    ws = W.rectangle(30.0, 20.0, 8.0, "pitched", 10.0)
    w = ws.walls[0].id
    o = ws.add_opening(w, 7.0, "gate", width=6.0, height=5.0)
    o.more["style"] = "sliding"
    m = D.model(W.opening_spec(ws, o.id), D.door_of(o))
    assert [j.kind for j in m.joints] == ["SLIDE"] and m.joints[0].limits[1] == pytest.approx(6.1)
    # runs to the side with 20 m of wall: fine; to the side with 4 m: named
    ok = [p.code for p in D.problems(ws)]
    o.more["hand"] = "right"
    bad = [p.code for p in D.problems(ws)]
    assert sorted([ok, bad]) == [[], ["slide_room"]]


def test_the_still_sectional_door_stands_on_the_same_track():
    """core.workshop's still sectional door (no hook) uses the same path: its panels at "open" 0.5 lie where the
    moving door's panels are at half its travel."""
    ws = _ex()
    o = ws.opening("o3")
    o.open = 0.5
    parts = W.parts(ws, only={"opening o3 leaf", "opening o3 frame"})
    leaf = parts["opening o3 leaf"]
    (x0, y0, z0), (x1, y1, z1) = leaf.bounds()
    sp = W.opening_spec(ws, "o3")
    m = D.model(sp)
    tops = [D.panel_place(k * m.nodes["pitch"], 0.5 * sp["height"], m.nodes["pitch"], m.nodes["rise"],
                          m.nodes["radius"]) for k in range(int(round(sp["height"] / m.nodes["pitch"])))]
    assert z1 == pytest.approx(max(p[0][1] + p[1][1] * m.nodes["pitch"] for p in tops), abs=0.05)


def _roller_spec(ht=4.0, wall=6.0):
    return {"thickness": 0.25, "width": 4.0, "height": ht, "sill": 0.0, "wall_height": wall, "kind": "roller"}


def test_a_roller_curtain_keeps_its_length_and_winds_onto_the_barrel():
    spec = _roller_spec()
    c = D.coil(spec)
    ms = [0.08 + 0.005 * i for i in range(int((c["top"] - 0.08) / 0.005) + 1)]
    for lift in (0.0, 0.4, 1.7, 3.0, D.roll_travel(spec)):
        pts = [D.curtain_point(m, 0.0, lift, c) for m in ms]
        steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
        assert max(steps) == pytest.approx(0.005, abs=2e-4) and min(steps) > 0.0045     # no stretch, no jump
        top = D.curtain_point(c["top"], 0.0, lift, c)                     # the top edge is fixed on the barrel
        assert math.hypot(top[0] - c["axle_y"], top[1] - c["axle_z"]) == pytest.approx(c["core"], abs=1e-4)
        assert pts[0][1] == pytest.approx(0.08 + lift)
    full = D.wound(D.roll_travel(spec), c)
    r = c["core"] + c["layer"] * D._theta(full, c["core"], c["layer"]) / (2 * math.pi)
    assert r <= c["full"] + 1e-9                                          # the full roll touches the curtain's plane
    assert c["axle_y"] - c["full"] == pytest.approx(0.0)


def test_a_roller_door_without_room_for_its_roll_is_named():
    ws = _ex()
    o = next(o for o in ws.openings if o.kind == "roller")
    spec = W.opening_spec(ws, o.id)
    o.height = spec["wall_height"] - 0.30                                 # a 0.4-0.6 m roll does not fit
    assert any(p.code == "headroom" and p.where == ("opening", o.id) for p in D.problems(ws))
    o.height = spec["wall_height"] - 1.0
    assert not any(p.code == "headroom" and p.where == ("opening", o.id) for p in D.problems(ws))


def test_the_hood_is_a_choice():
    ws = _ex()
    o = next(o for o in ws.openings if o.kind == "roller")
    assert D.door_of(o).hood == "open"
    o.more["hood"] = "box"
    assert D.door_of(o).hood == "box"
    o.more["hood"] = "lid"
    assert D.door_of(o).hood == "open" and any("box or shows" in p.sentence() for p in D.problems(ws))
