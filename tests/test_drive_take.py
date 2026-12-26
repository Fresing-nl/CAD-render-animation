"""The sums behind driving yourself (task 0846d, ``core/drive_take.py``): the view that follows, what is kept of a take, lead motions
along it, the words. No Blender."""

import math

import numpy as np
import pytest

from fresing_render.core import drive as D
from fresing_render.core import drive_fit, drive_models
from fresing_render.core import drive_take as T
from fresing_render.core.drive_controls import ControlsMap


def drove(kind="car", keys=((3.0, "UP"), (2.0, "SPACE"), (4.0, ""))):
    m = drive_models.make(kind)
    rec, ctl = D.Recorder(m, m.start(0.0, 0.0, 0.0)), ControlsMap(m.axes)
    for seconds, key in keys:
        for i in range(int(seconds * 60)):
            held = {key} if key else set()
            rec.tick(ctl.tick(held, [key] if key and i == 0 else [], None, 1 / 60), 1 / 60)
    return m, rec.array()


def test_the_view_comes_behind_and_turns_after_the_thing():
    f = T.Follow((4.0, 2.0, 2.0), (0.0, 0.0, 0.0), 0.0, T.BEHIND)
    at, far, steep, look = f.tick((0.0, 0.0, 0.0), 0.0, 0.0)
    x, y, z = T.eye(at, far, steep, look)
    assert x < -3.0 and abs(y) < 0.2 and z > 1.0 and far > 4.0
    _at, _far, _steep, soon = f.tick((0.0, 0.0, 0.0), math.pi / 2, 0.05)
    assert 0.0 < soon < math.pi / 2                                    # it swings, it does not jump
    for _i in range(200):
        at, far, steep, look = f.tick((10.0, 5.0, 1.0), math.pi / 2, 0.05)
    assert look == pytest.approx(math.pi / 2, abs=0.02) and at[0] == pytest.approx(10.0, abs=0.05) and 5.0 <= at[1] < 7.0      # (it aims a little ahead)
    f.set(T.ABOVE)
    for _i in range(200):
        _at, _far, steep, _look = f.tick((10.0, 5.0, 1.0), math.pi / 2, 0.05)
    assert steep > math.radians(60)
    was = f.distance
    f.nearer(3)
    assert f.distance < was
    for _i in range(400):
        f.nearer(3), f.look(0, 500)
    at, far, steep, look = f.tick((10.0, 5.0, 1.0), 0.0, 0.05)
    assert far > 0.0 and -math.pi / 2 < steep <= math.pi / 2


def test_the_eye_stays_above_the_ground():
    at = (0.0, 0.0, 1.0)
    steep = T.lifted(at, 10.0, math.radians(10), 6.0)
    assert T.eye(at, 10.0, steep, 0.0)[2] > 6.0
    assert T.lifted(at, 10.0, math.radians(30), 0.0) == pytest.approx(math.radians(30))


def test_what_stands_still_at_the_end_is_left_out_but_not_while_the_boom_moves():
    m, a = drove()
    assert T.moved(a, m)
    s = T.trimmed(a, m, 0.0)
    assert s[-1, 0] < a[-1, 0] - 2.0 and s[-1, 1] == pytest.approx(a[-1, 1], abs=1e-3)
    late = T.trimmed(a, m, a[-1, 0] - 0.2)
    assert late[-1, 0] >= a[-1, 0] - 0.25
    m, b = drove(keys=((2.0, "SPACE"),))
    assert not T.moved(b, m)


def test_lead_rows_go_back_and_are_read_between():
    r = T.LeadRows()
    v = 0.0
    for i in range(60):
        r.note("Boom", 2.0 + i / 30, v, v + 1.0, 1 / 30)
        v += 1.0
    rows = T.rows_of({"leads": r.data()})["Boom"]
    assert T.at(rows, 0.0) == pytest.approx(0.0) and T.at(rows, 1.9) == pytest.approx(0.0, abs=0.1)
    assert T.at(rows, 3.0) == pytest.approx(30.0, abs=1.5) and T.at(rows, 99.0) == pytest.approx(60.0, abs=1e-3)
    back = r.back(3.0)
    assert back["Boom"] == pytest.approx(30.0, abs=1.5) and r.last <= 3.0 + 1e-6
    assert T.renamed({"leads": r.data()}, "Boom", "Main boom")["leads"].keys() == {"Main boom"}
    assert T.rows_of({}) == {} and T.rows_of({"leads": {"x": "damaged"}}) == {}


def test_a_stretch_driven_again_keeps_the_boom_before_and_after_it():
    old = {"Boom": [[0.0, 0.0], [10.0, 0.0], [12.0, 50.0]]}
    out = T.spliced(old, {}, 4.0, 3.0, 2.0)                            # the rest comes 2 s later
    rows = T.rows_of({"leads": out})["Boom"]
    assert T.at(rows, 11.9) == pytest.approx(0.0, abs=0.1) and T.at(rows, 14.0) == pytest.approx(50.0, abs=0.1)
    out = T.spliced(old, {}, 4.0, 3.0, None)                           # it ends where the take ends
    rows = T.rows_of({"leads": out}).get("Boom")
    assert rows is None or T.at(rows, 99.0) == pytest.approx(0.0, abs=0.1)


def test_the_words_say_when_an_edit_makes_it_smooth():
    m, a = drove(keys=((3.0, "UP"), (2.0, "LEFT")))
    d, _rep = drive_fit.fit(T.trimmed(a, m, 0.0), m)
    assert "exactly as you drove" in T.driven_words(d, m)
    p = next(p for p in d.pieces if p.samples is not None)
    assert "smooth" in T.stretch_words(p)
    drawn = D.Drive(d.kind, d.preset, [D.Piece(points=np.array([[0, 0], [5, 0.0]]))])
    assert T.driven_words(drawn, m) == ""


def test_names_and_keys():
    assert T.next_name([]) == "Take 1" and T.next_name(["Drawn path", "Take 1"]) == "Take 2"
    assert T.next_name(["Take 2"]) not in ("Take 2",)
    for kind in drive_models.kinds():
        rows = T.caps(drive_models.make(kind).axes)
        names = [r[0] for r in rows]
        assert len(set(names)) == len(names) and {"UP", "DOWN", "SPACE", "SHIFT"} <= set(names), kind
        assert set(names) <= set(T.EVENTS.values()) | {"SHIFT"}, kind
