"""Rows of Add to the animation dragged onto the time line (task 0856d), without a window and without a mouse.

The plain part: a row's mark is found again in pixels, its buttons beside it, whose window is under the mouse, the words of
a row that is not one step. The drag itself (``ops_add_drag.AddDrag``) on the test crane with a made-up time line: ten films
made only by drags hold the same steps as the same films made by ``ops_key_states.add``, the ghost says what the drop then
does, nothing is written before the release, and what can go wrong meanwhile (the pose is deleted, the steps change, there
is no animation, no room). The real mouse: ``tools/ui_test_add_drag.py``.
"""

from __future__ import annotations

import os
import random
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

bpy = pytest.importorskip("bpy")
import test_key_states as T  # noqa: E402
from fresing_render.blender import anim_bars, animation, ops_add_drag as M, ops_key_states as K, states  # noqa: E402
from fresing_render.core import add_drag as D, anim_bars as core  # noqa: E402

addon = T.addon
POSES = {"Lifted": (0.5, 0.0), "Reached": (0.5, 0.25), "Low": (0.1, 0.25), "Home": (0.0, 0.0)}


# -- the plain part ----------------------------------------------------------

GROUND, BUTTON = (48, 48, 48), (84, 84, 84)


def panel(rows, scale=1.0, width=250, ground=GROUND, button=BUTTON, joined=False):
    """A panel's pixels: a button and its mark for every row, from above; (pixels, the buttons' boxes)."""
    u = int(20 * scale)
    px = np.zeros((u * (len(rows) + 2) * 2, int(width * scale), 4), np.uint8)
    px[...] = (*ground, 255)
    boxes = {}
    top = px.shape[0] - u
    for n, i in enumerate(rows):
        y0 = top - (n + 1) * (u if joined else u + 6)
        x0, x1 = int(31 * scale), int(222 * scale)
        px[y0:y0 + u - 1, x0:x1, :3] = button
        px[y0 + 4:y0 + u - 6, x0 + 60:x0 + 90, :3] = 230             # its text
        img = D.cell_image(i)[::2, ::2] if scale == 1.0 else D.cell_image(i).repeat(1, 0)
        h, w = img.shape[:2]
        bar = (img[..., 3] > 0.5)
        at = px[y0 + (u - h) // 2:y0 + (u - h) // 2 + h, x1 + 2:x1 + 2 + w]
        at[bar[:at.shape[0], :at.shape[1]]] = (*D.mark(i), 255)
        boxes[i] = (x0, y0, x1 - 1, y0 + u - 1)
    return px, boxes


@pytest.mark.parametrize("scale", [1.0, 2.0])
@pytest.mark.parametrize("ground,button", [(GROUND, BUTTON), ((179, 179, 179), (220, 220, 220))])
def test_rows_are_found_in_the_panels_pixels(scale, ground, button):
    rows = [0, 1, 31, 32, 33, 500, 1023]
    px, boxes = panel(rows, scale, ground=ground, button=button, joined=True)
    found = D.find(px, scale)
    assert sorted(found) == rows
    for i, spot in found.items():
        got = D.row_box(px, spot, scale)
        assert max(abs(a - b) for a, b in zip(got, boxes[i])) <= 2 * scale, i


@pytest.mark.parametrize("scale", [1.0, 2.0])
def test_a_row_cut_off_at_the_panels_edge_is_found_where_it_is(scale):
    """However little of its mark is left: it is painted over, and its box does not lie over the next row's."""
    px, boxes = panel([0, 1, 2, 3], scale, joined=True)
    for left in range(1, int(14 * scale)):
        spot = D.find(px, scale)[0]
        top = spot[1] + left                               # so much of the first row's mark is still in the panel
        cut = px[:top]
        found = D.find(cut, scale, 4)
        assert sorted(found) == [0, 1, 2, 3], left
        got = D.row_box(cut, found[0], scale, D.usual_height(found, scale))
        assert abs(got[1] - boxes[0][1]) <= 1 and got[1] > D.row_box(cut, found[1], scale, D.usual_height(found, scale))[3], (left, got)
        low = D.find(px, scale)[3][3] + 1 - left           # ... and of the last one's, at the bottom
        found = D.find(px[low:], scale, 4)
        assert sorted(found) == [0, 1, 2, 3], left
        got = D.row_box(px[low:], found[3], scale, D.usual_height(found, scale))
        assert abs(got[3] + low - boxes[3][3]) <= 1 and got[3] < D.row_box(px[low:], found[2], scale, D.usual_height(found, scale))[1], (left, got)


def test_other_red_things_are_no_marks():
    px, _ = panel([3])
    px[2:4, 10:200, :3] = D.mark(9)                       # a line
    px[8:20, 100:180, :3] = D.mark(11)                    # a wide box
    px[30, 5, :3] = D.mark(12)                            # a dot
    assert sorted(D.find(px)) == [3]
    assert D.find(np.zeros((40, 40, 4), np.uint8)) == {}


def test_marks_are_apart_from_each_other_and_from_the_apps_own():
    from fresing_render.blender import highlight
    from fresing_render.core import side_look
    marks = {D.mark(i) for i in range(D.MOST)}
    assert len({tuple(c >> 3 for c in m) for m in marks}) == D.MOST and all(max(m) < 256 for m in marks)
    others = [*side_look.MARKS.values(), *(highlight.MARKS.values() if isinstance(highlight.MARKS, dict) else highlight.MARKS)]
    assert not any((c[0] & 0xF8) == D.MAGIC for c in others)


def test_the_side_button():
    box = (31, 100, 230, 119)
    assert D.side_at(box) == pytest.approx(31 + 0.76 * 196)
    assert D.inside(box, 31, 100) and not D.inside(box, 231, 100)


def test_whose_window_is_under_the_mouse():
    main, child = D.Win(1, 0, 0, 1000, 800), D.Win(2, 100, 100, 300, 300, above=1)
    far, over_child = D.Win(3, 1000, 0, 500, 500), D.Win(4, 150, 150, 50, 50, above=2)
    wins = [main, child, far, over_child]
    assert D.window_under(wins, 1, 50, 50) == 1
    assert D.window_under(wins, 1, 120, 120) == 2          # a window of the main one lies over it
    assert D.window_under(wins, 1, 160, 160) == 4
    assert D.window_under(wins, 2, 900, 0) == 3            # (its own place + where the mouse is in it)
    assert D.window_under(wins, 1, 1000, 700) is None and D.window_under(wins, 9, 0, 0) is None
    same = [main, D.Win(5, 0, 0, 1000, 800)]
    assert D.window_under(same, 5, 10, 10) == 5 and D.window_under(same, 1, 10, 10) == 1


def test_words_of_rows_that_are_not_one_step():
    say = D.whole_words
    assert say("SCENE", "Hero", "", "3 s") == "All of 'Hero' arrives at 3 s"
    assert "starts from" in say("SCENE", "Hero", "", "0 s", True)
    assert say("SHOWN", "", "fade", "2 s") == "Everything shown from 2 s, faded"
    assert say("SHOWN", "Open", "", "2 s") == "What 'Open' shows from 2 s"
    assert "all the time" in say("LABEL", "Boom", "x:always", "2 s") and "2 s" in say("LABEL", "Boom", "x", "2 s")
    assert say("MUSIC", "", "off", "2 s") == "The music off" and say("ENDCARD", "", "off", "") == "The end card off"
    assert {say(k, "a", "", "1 s") for k in K.WHOLE} and all(say(k, "a", "", "1 s") for k in K.WHOLE)


# -- the drag on the crane ---------------------------------------------------

class V2D:
    def __init__(self, px=7.0, x0=70.0):
        self.px, self.x0 = px, x0

    def view_to_region(self, x, y, clip=True):
        return self.x0 + (x - 1.0) * self.px, y


class Region:
    def __init__(self, width=1900, height=200, px=7.0):
        self.width, self.height, self.view2d = width, height, V2D(px)

    def as_pointer(self):
        return 77


class Area:
    def __init__(self, key=55):
        self.key, self.drawn = key, 0

    def as_pointer(self):
        return self.key

    def tag_redraw(self):
        self.drawn += 1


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
    yield sc
    anim_bars.STATE["ghost"] = None


def x_of(region, seconds):
    return region.view2d.view_to_region(1 + seconds * 25, 0)[0]


def drag(sc, row, seconds, free=True, area=None, region=None, passes=3):
    """One drag: the mouse comes in elsewhere and moves to ``seconds``; not let go yet."""
    area, region = area or Area(), region or Region()
    d = M.AddDrag(sc, row)
    for k in range(passes, -1, -1):
        d.over(area, region, x_of(region, seconds) + 40 * k, 100, free)
    return d


def steps_of(sc):
    a = animation.active(sc)
    if a is None:
        return None
    return a.name, sc.fresing.anim_baked, [
        (b.kind, b.pose, b.name, round(b.start, 4), round(b.duration, 4), b.start_rule, b.length_rule, b.camera_mode,
         b.camera.name if b.camera else "", b.wx_preset, b.enabled) for b in a.blocks]


def fresh(sc):
    sc.fresing.animations.clear()
    sc.frame_set(1)
    K.forget()


def test_ten_films_made_by_drags_are_the_films_made_by_add(crane):
    sc = crane
    cams = [o.name for o in sc.objects if o.type == "CAMERA"]
    things = [*(("POSE", p, "") for p in POSES), ("HOME", "", ""), *(("CAMERA", c, "") for c in cams[:2]),
              ("WEATHER", "SUNSET", ""), ("WEATHER", "STORM", ""), ("SHOWN", "", ""), ("TITLE", "", ""), ("ENDCARD", "", "")]
    for film in range(10):
        rnd = random.Random(film)
        plan = [(rnd.choice(things), rnd.randrange(0, 250) / 25) for _ in range(6)]            # (whole frames)
        if film == 0:                                      # the same moment twice: "instead of"
            plan = [(things[0], 2.0), (things[1], 2.0), (things[5], 2.0), (things[2], 0.0), (things[3], 4.0), (things[1], 3.0)]
        fresh(sc)
        for row, t in plan:
            K.add(sc, *row, at=t)
        want = steps_of(sc)
        fresh(sc)
        for row, t in plan:
            before = steps_of(sc)
            d = drag(sc, row, t)
            assert steps_of(sc) == before                  # nothing is written before the release
            assert abs(d.at - t) < 1e-6 and anim_bars.STATE["ghost"] is d.ghost
            said, ok = d.ghost.words, d.ghost.ok
            done, text = d.drop()
            assert anim_bars.STATE["ghost"] is None
            if row[0] not in K.WHOLE:
                assert done == ok and (not ok or text.startswith(said.split(" · ")[0])), (film, row, t, said, text)
        assert steps_of(sc) == want, film


def test_one_undo_step_as_a_click(crane, monkeypatch):
    calls = []

    class Ops:
        @staticmethod
        def key_add(*args, **kw):
            calls.append((args, kw))
            return {"FINISHED"}
    monkeypatch.setattr(M, "bpy", type("B", (), {"ops": type("O", (), {"fresing": Ops}), "context": bpy.context,
                                                 "types": bpy.types}))
    d = drag(crane, ("POSE", "Lifted", ""), 3.0)
    d.drop()
    assert calls == [(("EXEC_DEFAULT", True), {"kind": "POSE", "name": "Lifted", "more": "", "at": 3.0})]


def test_landing_places_and_shift(crane):
    sc = crane
    K.add(sc, "POSE", "Lifted", at=2.2)
    area, region = Area(), Region()
    d = M.AddDrag(sc, ("POSE", "Low", ""))
    d.over(area, region, x_of(region, 4.03), 100)
    assert d.at == pytest.approx(4.0)                      # half seconds
    d.over(area, region, x_of(region, 2.18), 100)
    assert d.at == pytest.approx(2.2) and "instead of" in d.ghost.words            # a bar's end
    d.over(area, region, x_of(region, 4.12), 100, True)
    assert d.at == pytest.approx(4.12)                     # Shift
    d.over(area, region, x_of(region, -3.0), 100)
    assert d.at == pytest.approx(0.0)                      # never before the film's start


def test_leaving_the_time_line_drops_nothing(crane):
    d = drag(crane, ("POSE", "Lifted", ""), 3.0)
    d.leave()
    assert anim_bars.STATE["ghost"] is None and d.drop() == (False, "") and steps_of(crane) is None
    d.over(Area(56), Region(), 400, 50)                    # … and back over another one
    assert anim_bars.STATE["area"] == 56 and d.drop()[0]


def test_what_is_dragged_is_deleted_meanwhile(crane):
    sc = crane
    K.add(sc, "POSE", "Low", at=2.0)
    before = steps_of(sc)
    d = drag(sc, ("POSE", "Lifted", ""), 4.0)
    sc.fresing.poses.remove(sc.fresing.poses.find("Lifted"))
    region = Region()
    d.over(Area(), region, x_of(region, 5.0), 100)
    assert not d.ghost.ok and "Lifted" in d.ghost.words
    ok, text = d.drop()
    assert not ok and "not in the project any more" in text and steps_of(sc) == before
    cam = next(o for o in sc.objects if o.type == "CAMERA")
    d = drag(sc, ("CAMERA", cam.name, ""), 4.0)
    bpy.data.objects.remove(cam)
    d.over(Area(), region, x_of(region, 5.0), 100)
    assert not d.ghost.ok and not d.drop()[0] and steps_of(sc) == before


def test_steps_that_change_meanwhile_are_read_again(crane):
    sc = crane
    K.add(sc, "POSE", "Low", at=2.0)
    area, region = Area(), Region()
    d = M.AddDrag(sc, ("POSE", "Lifted", ""))
    d.over(area, region, x_of(region, 6.0), 100)
    assert "takes 4 s" in d.ghost.words
    K.add(sc, "POSE", "Reached", at=5.0)
    d.over(area, region, x_of(region, 6.0), 100)
    assert "takes 1 s" in d.ghost.words
    sc.fresing.animations.clear()                          # … and the whole animation goes
    d.over(area, region, x_of(region, 6.0), 100)
    assert "takes 6 s" in d.ghost.words and d.drop()[0]


def test_no_room_is_said_and_the_drop_still_works(crane):
    region = Region(height=40)
    d = drag(crane, ("POSE", "Lifted", ""), 3.0, region=region)
    assert d.ghost.words.endswith(D.NO_ROOM) and d.ghost.ok
    assert d.drop()[0]
    d = drag(crane, ("POSE", "Low", ""), 5.0)
    assert D.NO_ROOM not in d.ghost.words


@pytest.mark.parametrize("on_states", [True, False])
def test_the_view_in_use_stays(crane, on_states):
    sc = crane
    K.add(sc, "POSE", "Low", at=2.0)
    sc.fresing.bars_view = core.STATES if on_states else core.MOVES
    d = drag(sc, ("POSE", "Lifted", ""), 4.0)
    assert anim_bars.is_states(sc) == on_states and len(d.ghost.bars) == 2
    d.drop()
    assert anim_bars.is_states(sc) == on_states


def test_weathers_name_is_the_one_the_step_gets(crane):
    """(Before: the ghost of a weather stopped with an error – also in a Ctrl + drag of a weather's key.)"""
    d = drag(crane, ("WEATHER", "SUNSET", ""), 4.0)
    said = d.ghost.words.split(" · ")[0]
    ok, text = d.drop()
    assert ok and text.startswith(said) and "Sunset" in said


@pytest.mark.parametrize("states_view", [True, False])
def test_the_ghost_is_named_as_the_bar_after_the_drop(crane, states_view):
    s = crane
    s.fresing.bars_view = "STATES" if states_view else "MOVES"
    for row, t in ((("POSE", "Lifted", ""), 2.0), (("HOME", "", ""), 4.0), (("CAMERA", s.camera.name, ""), 4.0)):
        d = M.held(s, row, t)
        want = next(b.label for b in d.ghost.bars if b.index == -1)
        assert d.drop()[0]
        a = animation.active(s)
        got = {b.label for b in anim_bars.cached_bars(s, a) if abs(b.end - t) < 0.01}
        assert want in got, (want, got)


def test_the_animation_is_switched_or_deleted_meanwhile(crane):
    s, F = crane, crane.fresing
    assert K.add(s, "POSE", "Lifted", at=2.0)[0]
    d = M.held(s, ("POSE", "Low", ""), 4.0)
    F.animations.add().name = "Other"
    F.animations_index = len(F.animations) - 1
    line = M.Line()
    d.over(line, line, line.x_of(3.0), 100)
    assert d.ghost.ok and d.drop()[0] and [b.pose for b in F.animations["Other"].blocks] == ["Low"]
    d = M.held(s, ("POSE", "Low", ""), 4.0)
    F.animations.clear()
    d.over(line, line, line.x_of(3.0), 100)
    assert d.drop()[0] and len(F.animations) == 1 and len(F.animations[0].blocks) == 1


def test_a_drag_costs_no_look_at_the_scene(crane, monkeypatch):
    """Nothing over the parts, the poses or the steps at a mouse move that stays on the same frame; the steps are read
    once a drag."""
    sc = crane
    K.add(sc, "POSE", "Low", at=2.0)
    n = []
    real = anim_bars.drag_bars
    monkeypatch.setattr(anim_bars, "drag_bars", lambda *a: n.append(1) or real(*a))
    drag(sc, ("POSE", "Lifted", ""), 4.0, passes=30)
    assert len(n) == 1


def test_only_marks_in_a_window(crane):
    """Without a window (a queue's Blender, the tests) no row gets a mark; the operator is not offered anywhere."""
    assert M.OFF == [""] and not M.MARKED and not bpy.ops.fresing.add_drag.poll()
    assert core.ROW_MIN == D.MIN_ROOM
