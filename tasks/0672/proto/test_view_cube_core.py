"""Study 0672: tests of the prototype's maths (``view_cube_core.py``). Run: python3 -m pytest -q tasks/0672/proto"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import view_cube_core as C  # noqa: E402

S = math.sqrt(0.5)


def same_turn(a, b, tol=1e-6):
    return abs(abs(sum(x * y for x, y in zip(a, b))) - 1.0) < tol


def test_26_zones():
    z = C.zones()
    assert len(z) == 26
    assert [C.kind_of(s) for s in z].count("face") == 6
    assert [C.kind_of(s) for s in z].count("edge") == 12
    assert [C.kind_of(s) for s in z].count("corner") == 8
    assert C.name_of((1, -1, 1)) == "Top Front Right"


def test_face_views_are_blenders_numpad_views():
    # Blender 5.2.3's view3d.view_axis quaternions (w, x, y, z)
    assert same_turn(C.rotation_for((0, -1, 0)), (S, S, 0, 0))            # Front
    assert same_turn(C.rotation_for((0, 0, 1)), (1, 0, 0, 0))             # Top
    assert same_turn(C.rotation_for((0, 0, -1)), (0, 1, 0, 0))            # Bottom
    assert same_turn(C.rotation_for((1, 0, 0)), (0.5, 0.5, 0.5, 0.5))     # Right


def test_world_up_stays_up_on_edges_and_corners():
    for s in C.zones():
        if s[0] == 0 and s[1] == 0:
            continue
        _x, y, _z = C.axes(C.rotation_for(C.direction(s)))
        assert y[2] > 0.3, s


def test_a_click_in_the_middle_picks_the_zone_looked_at():
    for s in C.zones():
        rot = C.rotation_for(C.direction(s))
        assert C.zone_at(rot, 0.0, 0.0) == s, s


def test_front_face_grid():
    rot = C.rotation_for((0, -1, 0))
    assert C.zone_at(rot, 0.0, 0.0) == (0, -1, 0)
    assert C.zone_at(rot, 0.8, 0.0) == (1, -1, 0)
    assert C.zone_at(rot, 0.8, 0.8) == (1, -1, 1)
    assert C.zone_at(rot, -0.8, -0.8) == (-1, -1, -1)
    assert C.zone_at(rot, 1.2, 0.0) is None


def test_smooth_turn_ends_on_target_and_takes_the_short_way():
    r0 = C.rotation_for((0, -1, 0))
    r1 = C.rotation_for(C.direction((1, -1, 1)))
    fr = C.turn_frames(r0, (0, 0, 0), 10.0, r1, (1, 2, 3), 20.0, 12)
    assert len(fr) == 12 and same_turn(fr[-1][0], r1)
    assert fr[-1][1] == (1, 2, 3) and abs(fr[-1][2] - 20.0) < 1e-9
    steps = [C.angle_between(a[0], b[0]) for a, b in zip(fr, fr[1:])]
    assert sum(steps) <= C.angle_between(r0, r1) + 1e-6


def test_schemes_one_action_per_middle_button():
    for key in C.SCHEMES:
        items = C.scheme_items(key)
        last = {}
        for op, k, val, mods, _p in items:
            if k == "MIDDLEMOUSE" and val == "PRESS":
                last.setdefault(tuple(sorted(mods)), []).append(op)
        assert set(last) == {(), ("shift",), ("ctrl",)}, key
        for mk, ops in last.items():
            # the pivot item passes the event on; exactly one item after it does the moving
            assert ops[-1] in ("fresing.view_turn", "view3d.move", "view3d.zoom", "fresing.view_pivot"), (key, mk)
    b = C.scheme_items("B")
    assert ("view3d.move", "MIDDLEMOUSE", "PRESS", {}, {}) in b
    assert ("fresing.view_turn", "MIDDLEMOUSE", "PRESS", {"shift": True}, {}) in b
