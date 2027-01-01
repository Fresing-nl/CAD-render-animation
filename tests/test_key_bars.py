"""Keys on the bars (task 0856c): the time line's second way of drawing the steps, "States".

Without Blender: the rows, the holds, where a press lands, what a key snaps to, the ghost's bars. On the test crane: a key
dragged (nothing is written before the release), it stops at its neighbours, Ctrl + drag puts the state there again,
X closes the chain, a step that cannot be dragged says why, an undo in between ends the drag, the switch and what an
older project opens with – and ten random films edited by drags, each built and compared with its states.
"""

from __future__ import annotations

import os
import random
import sys
from dataclasses import replace

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from fresing_render.core import anim_bars as C  # noqa: E402
from fresing_render.core import key_states as K  # noqa: E402

MOTION, CAMERA = ("motion",), ("camera",)


def x_of(t):
    return 40.0 + 50.0 * t                 # 50 px a second, 0 s at x = 40


def state(i, start, end, track=MOTION, **kw):
    return C.Bar(i, start, end - start, f"State {i}", kind="POSE", instant=start == end, role=K.STATE, track=track, **kw)


def play(i, start, end, track=CAMERA, **kw):
    return C.Bar(i, start, end - start, f"Play {i}", kind="CAMERA", role=K.PLAY, track=track, **kw)


def mark(i, at):
    return C.Bar(i, at, 0.0, f"Mark {i}", kind="SHOW", instant=True, role=K.MARK)


# ---------------------------------------------------------------------------
# no Blender
# ---------------------------------------------------------------------------

def test_a_row_per_track_while_the_names_fit_else_packed():
    bars = [state(0, 0, 2), state(1, 0, 2, CAMERA), state(2, 2, 5), state(3, 2, 4, ("xview", "A"))]
    assert C.state_rows(bars, 40.0, 50.0) == [0, 1, 0, 2]          # three tracks, three rows of 12 px
    assert C.state_rows(bars, 20.0, 50.0) == [0, 1, 0, 1]          # the short time line: the view beside the camera
    one = [state(0, 0, 2), play(1, 2, 4), state(2, 4, 6)]
    assert C.state_rows(one, 9.0, 50.0) == [0, 0, 0]


def test_two_keys_at_one_moment_never_hide_each_other():
    bars = [state(0, 0, 3), state(1, 3, 3, CAMERA)]                # a cut the moment the pose is there
    assert C.state_rows(bars, 9.0, 50.0) == [0, 1]
    lay = C.lay_out_states(bars, x_of, 71.0)
    assert [p.key for p in lay.placed] == [190.0, 190.0] and lay.placed[0].y0 > lay.placed[1].y1


def test_a_hold_runs_to_the_next_step_that_moves_the_same():
    bars = [state(0, 0, 2), state(1, 4, 6, ("motion", "Boom")), state(2, 0, 1, CAMERA), play(3, 7, 9)]
    assert C.holds(bars, 10.0) == {0: 4, 1: 10.0, 2: 7}
    pose = state(0, 0, 2, covers=(("xview",),))
    assert C.holds([pose, state(1, 3, 5, ("xview", "A"))], 8.0) == {0: 3, 1: 8.0}


def test_the_key_the_move_the_hold():
    lay = C.lay_out_states([state(0, 1, 3), state(1, 5, 6)], x_of, 71.0)
    a, b = lay.placed
    assert (a.x0, a.key, a.hold) == (90.0, 190.0, 290.0) and (b.x0, b.key, b.hold) == (290.0, 340.0, None)
    assert lay.states and lay.text


def test_where_a_press_lands():
    lay = C.lay_out_states([state(0, 1, 3), state(1, 3, 6), play(2, 0, 4), mark(3, 5)], x_of, 90.0)
    rows = {p.bar.index: (p.y0 + p.y1) / 2 for p in lay.placed}
    hit = lambda x, i: (lambda h: h and (h[0].bar.index, h[1]))(C.hit(lay, x, rows[i]))     # noqa: E731
    assert hit(190, 0) == (0, C.KEY) and hit(193, 0) == (0, C.KEY)         # its key, also over the next one's move
    assert hit(196, 0) == (1, C.START) and hit(184, 0) == (0, C.KEY)       # … whose start has room beside it
    assert hit(92, 0) == (0, C.START) and hit(200, 0) == (1, C.START)
    assert hit(105, 0) == (0, C.SCRUB) and hit(140, 0) == (0, C.KEY)       # its move drags its key
    assert hit(338, 1) == (1, C.KEY)
    assert hit(42, 2) == (2, C.SCRUB) and hit(140, 2) == (2, C.BODY) and hit(238, 2) == (2, C.END)
    assert hit(292, 3) == (3, C.BODY)
    assert hit(355, 1) is None                                           # the hold: nothing to take hold of
    assert C.hit(lay, 140, 4.0) is None


def test_the_nearest_of_two_keys_close_together():
    lay = C.lay_out_states([state(0, 0, 2), state(1, 2, 2.2)], x_of, 71.0)
    y = lay.placed[0].y0 + 3
    assert C.hit(lay, 142, y)[0].bar.index == 0 and C.hit(lay, 148, y)[0].bar.index == 1


def test_what_a_key_snaps_to():
    snap = lambda t, ends=(), play=None, free=False: C.snap_key(t, ends, play, 25, 50.0, free=free)     # noqa: E731
    assert snap(2.6) == 2.5 and snap(2.7) == pytest.approx(2.72) and snap(-1.0) == 0.0
    assert snap(2.56, [2.6]) == 2.6                                      # an end of a bar
    assert snap(2.72, play=2.76) == 2.76                                 # the playhead
    assert snap(2.6, [2.6], 2.6, free=True) == 2.6 and snap(2.53, free=True) == pytest.approx(2.52)
    assert snap(3.0, [3.04]) == 3.0 and snap(3.03, [3.04]) == 3.04


def span(i, role, track, f0, f1, **kw):
    return K.Span(i, role, track, f0, f1, **kw)


def test_the_left_end_of_a_move_stays_between_the_state_before_and_its_key():
    spans = [span(0, K.STATE, MOTION, 1, 51), span(1, K.STATE, MOTION, 51, 101)]
    assert (C.start_plan(spans, 1, 76).f0, C.start_plan(spans, 1, 76).f1) == (76, 101)
    assert C.start_plan(spans, 1, 20).f0 == 51 and C.start_plan(spans, 1, 400).f0 == 100


def test_the_right_end_of_what_plays():
    spans = [span(0, K.PLAY, CAMERA, 1, 51), span(1, K.STATE, CAMERA, 51, 101)]
    got = C.end_plan(spans, 0, 71)
    assert (got.f1, got.spans) == (71, {1: (71, 101)})                    # the move after it starts later
    got = C.end_plan(spans, 0, 400)
    assert (got.f1, got.spans) == (100, {1: (100, 101)})                  # never over the state itself
    assert C.end_plan(spans, 0, 1).f1 == 2
    spans[1] = span(1, K.PLAY, CAMERA, 60, 101)                           # what plays is never cut
    assert C.end_plan(spans, 0, 90).f1 == 60


def test_the_mouse_near_the_side_scrolls_only_when_it_went_there():
    assert C.scroll_px(790, 800, 400) > 0 and C.scroll_px(400, 800, 400) == 0.0
    assert C.scroll_px(790, 800, 795) == 0.0                              # pressed there, not moved to it
    assert C.scroll_px(900, 800, 400) == C.scroll_px(2000, 800, 400)      # far past it: one speed
    assert C.scroll_px(10, 800, 400) < 0


def test_the_words():
    assert C.key_words("Lifted", K.STATE, 2.0, 3.5) == "Lifted at 3.5 s · the move takes 1.5 s"
    assert C.key_words("Front", K.STATE, 3.52, 3.52, True) == "Front at 3.52 s"
    assert C.key_words("Orbit 90°", K.PLAY, 6.0, 8.0) == "Orbit 90° from 6 s · 2 s"
    assert C.key_words("Show BOOM", K.MARK, 6.0, 6.0, True) == "Show BOOM at 6 s"


# ---------------------------------------------------------------------------
# on the test crane
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import test_key_states as T  # noqa: E402
from fresing_render.blender import anim_bars, animation, ops_anim_bars, steps  # noqa: E402
from fresing_render.blender import key_states as ks  # noqa: E402

addon = T.addon
crane = T.crane


@pytest.fixture
def film(crane):
    """Lifted 3 s, Reached 6 s, Home 10 s; the camera Front 4 s, an orbit 5 – 7 s."""
    sc, a = crane
    for name, t in (("Lifted", 3.0), ("Reached", 6.0), ("Home", 10.0)):
        assert ks.drop(sc, a, ks.pose(name), t).ok
    assert ks.drop(sc, a, ks.camera(T.cam(sc, "Front")), 4.0).ok
    assert ks.drop(sc, a, ks.orbit(2.0, 0.25), 5.0).ok
    sc.fresing.bars_view = "STATES"
    sc.frame_set(1)
    return sc, a


def grab(sc, a, index, part=C.KEY):
    b = next(b for b in anim_bars.state_bars(sc, a) if b.index == index)
    at = b.start if part == C.START or not b.is_key and part != C.END else b.end
    return ops_anim_bars.KeyDrag(sc, a, index, part, at, 40.0)


def times(a):
    return [(round(b.start, 2), round(b.start + b.duration, 2)) for b in a.blocks]


def raw(a):
    return [tuple(getattr(b, n) for n in ("kind", "name", "pose", "start", "duration", "start_rule", "length_rule"))
            for b in a.blocks]


def test_what_is_drawn(film):
    sc, a = film
    bars = anim_bars.state_bars(sc, a)
    assert [(b.label, b.role) for b in bars[:4]] == [("Lifted", K.STATE), ("Reached", K.STATE), ("Home", K.STATE),
                                                    ("Front", K.STATE)] and bars[4].role == K.PLAY
    a.blocks[0].name = "Up"                                            # its own Label wins
    assert anim_bars.state_bars(sc, a)[0].label == "Up"


def test_every_state_kind_says_what_it_reaches():
    for k in steps.all():
        if k.id in ("POSE", "CAMERA", "CAD", "XVIEW", "LEAD"):
            assert k.time_line.name_of is not None, k.id


def test_a_key_dragged_the_moves_round_it_follow(film):
    sc, a = film
    was = raw(a)
    d = grab(sc, a, 1)
    for t in (6.4, 7.0, 7.96):
        d.to(t)
    assert raw(a) == was                                              # nothing is written before the release
    assert d.ghost.ok and d.ghost.at == 8.0 and d.said() == "Reached at 8 s · the move takes 5 s"
    now = {b.index: (b.start, b.end) for b in d.ghost.bars}
    assert now[1] == (3.0, 8.0) and now[2] == (8.0, 10.0)
    said, changed = d.finish()
    assert changed and times(a)[:3] == [(0, 3), (3, 8), (8, 10)] and a.blocks_index == 1, said


def test_it_stops_at_its_neighbours(film):
    sc, a = film
    d = grab(sc, a, 1)
    d.to(14.0)
    assert d.ghost.at == pytest.approx(9.96)
    d.to(0.2)
    assert d.ghost.at == pytest.approx(3.04)
    d.finish()
    assert times(a)[1:3] == [(3.0, 3.04), (3.04, 10.0)] and len(a.blocks) == 5


def test_a_key_put_back_makes_no_undo_step(film):
    """(found by the independent tester: one Ctrl+Z seemed to do nothing)"""
    sc, a = film
    a.blocks_index = 1
    was = raw(a)
    d = grab(sc, a, 1)
    d.to(8.0)
    d.to(6.0)
    assert d.finish() == ("", False) and raw(a) == was
    a.blocks_index = 0
    d = grab(sc, a, 1)
    d.to(8.0)
    d.to(6.0)
    assert d.finish()[1] and a.blocks_index == 1 and raw(a) == was       # (the step is selected: that is a change)


def test_moves_never_writes_into_another_step(film):
    """A step above the held one goes meanwhile (another window): the held one is still the one that is dragged."""
    sc, a = film
    sc.fresing.bars_view = "MOVES"
    d = ops_anim_bars.Drag(sc, a, 1, C.BODY, 40.0)
    d.to(20.0)
    assert times(a)[1] == (3.52, 6.52)
    a.blocks.remove(0)
    d.to(40.0)
    assert d.index == 0 and times(a)[:2] == [(4.0, 7.0), (6.0, 10.0)]
    d.cancel()
    assert times(a)[:2] == [(3.0, 6.0), (6.0, 10.0)]
    a.blocks.remove(0)                                                   # the held one itself is gone
    was = raw(a)
    d.to(80.0)
    assert d.finish() == (ops_anim_bars.GONE, False) and raw(a) == was
    d.cancel()
    assert raw(a) == was


def test_an_error_ends_the_drag(film, monkeypatch):
    """Whatever goes wrong in an event of the drag: nothing of it stays on the time line (its own error is still seen)."""
    sc, a = film
    op = ops_anim_bars.FRESING_OT_anim_bar_drag

    class Held:
        live, timer = ops_anim_bars.LIVE[0], None
        _clear, _no_timer = op._clear, op._no_timer

        def _modal(self, _context, _event):
            raise self.error
    held = Held()
    for error, left in ((RuntimeError("x"), None), (ReferenceError("StructRNA of type Scene has been removed"), "ends")):
        held.error = error
        ops_anim_bars.ACTIVE[0] = d = grab(sc, a, 1)
        d.to(8.0)
        anim_bars.STATE.update(busy=1, ghost=d.ghost)
        if left:
            assert op.modal(held, bpy.context, None) == {"CANCELLED", "PASS_THROUGH"}
        else:
            with pytest.raises(RuntimeError):
                op.modal(held, bpy.context, None)
        assert anim_bars.STATE["busy"] is None and anim_bars.STATE["ghost"] is None and ops_anim_bars.ACTIVE[0] is None


def test_the_last_step_off_a_built_film_takes_the_film_off(film):
    sc, a = film
    T.build(sc, a)
    for _ in range(4):
        ops_anim_bars.remove_step(sc, a, 0, build=False)
    assert sc.fresing.anim_baked == a.name
    said, gone = ops_anim_bars.remove_step(sc, a, 0)
    assert gone and "nothing is left to play" in said and not sc.fresing.anim_baked, said


def test_a_click_selects_and_moves_nothing(film):
    sc, a = film
    a.blocks_index = 0
    was = raw(a)
    d = grab(sc, a, 2)
    d.to(10.02)                                                      # under 3 px
    assert d.finish() == ("", True) and raw(a) == was and a.blocks_index == 2
    assert grab(sc, a, 2).finish() == ("", False)


def test_esc_and_a_lost_release_write_nothing(film):
    sc, a = film
    was = raw(a)
    d = grab(sc, a, 1)
    d.to(8.0)
    d.cancel()
    assert raw(a) == was and d.ghost is None


def test_ctrl_drag_puts_the_same_state_there_again(film):
    sc, a = film
    d = grab(sc, a, 0)
    d.to(8.0, copy=True)
    new = d.ghost.bars[-1]
    assert (new.index, new.label, new.start, new.end) == (-1, "Lifted", 6.0, 8.0) and d.ghost.index == -1
    assert next((b.start, b.end) for b in d.ghost.bars if b.index == 2) == (8.0, 10.0)
    d.to(3.0, copy=True)                                              # back on itself: nothing to do
    assert d.finish() == ("", True) and len(a.blocks) == 5
    d = grab(sc, a, 0)
    d.to(8.0, copy=True)
    d.finish()
    assert len(a.blocks) == 6 and a.blocks[a.blocks_index].pose == "Lifted"
    assert not T.build(sc, a)
    T.near(T.played(sc, 8.0), T.POSES["Lifted"])
    T.near(T.played(sc, 10.0), T.POSES["Home"])


def test_ctrl_drag_onto_a_key_takes_its_place(film):
    sc, a = film
    d = grab(sc, a, 0)
    d.to(6.0, copy=True)
    assert d.said().startswith("Lifted at 6 s · the move takes 3 s · instead of Reached"), d.said()
    assert [b.label for b in d.ghost.bars if b.index == 1] == ["Lifted"] and len(d.ghost.bars) == 5
    d.finish()
    assert len(a.blocks) == 5 and a.blocks[1].pose == "Lifted" and times(a)[1] == (3.0, 6.0)


def test_ctrl_let_go_moves_it_again(film):
    sc, a = film
    d = grab(sc, a, 1)
    d.to(8.0, copy=True)
    d.to(8.0)
    assert d.ghost.index == 1
    d.finish()
    assert len(a.blocks) == 5 and times(a)[1] == (3.0, 8.0)


def test_the_left_end_makes_a_move_shorter_the_right_end_what_plays_longer(film):
    sc, a = film
    d = grab(sc, a, 1, C.START)
    d.to(5.0)
    assert d.said() == "Reached at 6 s · the move takes 1 s" and d.ghost.at == 5.0
    d.finish()
    assert times(a)[1] == (5.0, 6.0)
    d = grab(sc, a, 4, C.END)
    d.to(9.0)
    d.finish()
    assert times(a)[4] == (5.0, 9.0)


def test_x_closes_the_chain(film):
    sc, a = film
    said, gone = ops_anim_bars.remove_step(sc, a, 1)
    assert gone and times(a)[:2] == [(0, 3), (3, 10)]
    assert said.startswith("'Reached' is off the time line · ") and "starts at 3 s" in said, said
    assert ops_anim_bars.remove_step(sc, a, 99)[1] is False


def test_what_cannot_be_dragged_says_why(film, monkeypatch):
    sc, a = film
    was = raw(a)
    a.blocks_index = 0
    silent, real = replace(steps.get("POSE"), time_line=None), steps.get
    monkeypatch.setattr(steps, "get", lambda kind: silent if kind == "POSE" else real(kind))
    d = grab(sc, a, 0)
    assert "does not say how it sits on the time line" in d.problem
    d.to(8.0)
    said, changed = d.finish()
    assert said == d.problem and not changed and raw(a) == was
    assert "does not say" in ops_anim_bars._hover_why(sc, a, 0, C.BODY)


def test_a_fixed_length_and_a_rule_are_said(film):
    sc, a = film
    b = a.blocks.add()
    b.kind, b.start, b.duration = "SEQUENCE", 12.0, 2.0
    assert "Time per part" in ops_anim_bars._hover_why(sc, a, 5, C.END)
    b = a.blocks.add()
    b.kind, b.start_rule = "SHOW", "AFTER"
    assert "starts after the one above" in ops_anim_bars.rule_words(b)


def test_steps_that_changed_meanwhile_end_the_drag(film):
    sc, a = film
    d = grab(sc, a, 1)
    d.to(8.0)
    a.blocks.remove(4)
    was = raw(a)
    d.to(9.0)
    assert d.finish() == (ops_anim_bars.GONE, False) and raw(a) == was


def test_a_built_film_is_built_again_once(film, monkeypatch):
    sc, a = film
    assert not T.build(sc, a)
    real, calls = animation.bake, []
    monkeypatch.setattr(animation, "bake", lambda *x, **k: calls.append(1) or real(*x, **k))
    d = grab(sc, a, 1)
    for t in (6.5, 7.0, 8.0):
        d.to(t)
    assert not calls
    said, _ = d.finish()
    assert len(calls) == 1 and "built again" in said
    T.near(T.played(sc, 8.0), T.POSES["Reached"])
    T.near(T.played(sc, 10.0), T.POSES["Home"])


def test_an_older_project_stays_with_moves_a_new_one_starts_with_states(crane, monkeypatch):
    sc, _a = crane
    s = sc.fresing
    assert s.bars_view == "MOVES" and not anim_bars.is_states(sc)      # nothing stored: as before this task
    anim_bars.new_project()
    assert s.bars_view == "MOVES"                                      # (a background run makes nobody's project)
    src = open(anim_bars.__file__, encoding="utf8").read()
    assert "bpy.app.background" in src and "fr_format" in src


def test_ten_random_films_edited_by_drags_play_their_states(crane, capsys):
    """Each film: things put down at random, then keys, ends and copies dragged with the mouse's rules (some given up with
    Esc), some taken off; built – and at every state's moment the machine stands in that pose, the camera is there."""
    sc, a = crane
    front, side = T.cam(sc, "Front"), T.cam(sc, "Side")
    done = dict.fromkeys(("move", "copy", "start", "end", "esc", "remove", "said no"), 0)
    checked = 0
    for seed in range(10):
        rng = random.Random(8560 + seed)
        animation.clear_keys(sc)
        a.blocks.clear()
        for n in range(11):
            ks.drop(sc, a, ks.pose(rng.choice(list(T.POSES))), rng.randint(1, 60) / 4)
            if n % 2:
                ks.drop(sc, a, ks.camera(rng.choice((front, side))), rng.randint(1, 30) / 2)
        assert ks.drop(sc, a, ks.orbit(1.0, 0.1), 16.0).ok
        for edit in range(25):
            bars = anim_bars.state_bars(sc, a)
            b = rng.choice(bars)
            frame = rng.randint(1, 400)
            with capsys.disabled():
                print(f"film {seed}, edit {edit}, bar {b.index}: go to frame {frame}", flush=True)
            sc.frame_set(frame)
            if rng.random() < 0.08 and len(bars) > 4:
                with capsys.disabled():
                    print("remove step", flush=True)
                assert ops_anim_bars.remove_step(sc, a, b.index, build=False)[1]
                done["remove"] += 1
                continue
            part = rng.choice((C.KEY, C.KEY, C.START)) if b.is_key else rng.choice((C.BODY, C.END))
            with capsys.disabled():
                print("drag", part, flush=True)
            d = grab(sc, a, b.index, part)
            copy = rng.random() < 0.25
            at = d.pressed
            was = raw(a)
            for _k in range(rng.randint(1, 6)):
                at = min(max(at + rng.uniform(-6, 6), -1.0), 24.0)
                d.to(at, free=rng.random() < 0.3, copy=copy)
                assert raw(a) == was
            if rng.random() < 0.15:
                d.cancel()
                assert raw(a) == was
                done["esc"] += 1
                continue
            ghost, moved = d.ghost, d.result is not None and d.result.ok
            old = {b.index: b for b in bars}
            _said, changed = d.finish(build=False)
            if not moved:
                done["said no"] += 1
                continue
            assert changed or raw(a) == was
            # what the ghost showed is what is there now
            want = sorted((x.label, round(x.start, 2), round(x.end, 2)) for x in ghost.bars)
            got = sorted((x.label, round(x.start, 2), round(x.end, 2)) for x in anim_bars.state_bars(sc, a))
            assert got == want, (seed, part, copy, old[b.index], _said)
            done["copy" if copy and part in (C.KEY, C.BODY) else {C.START: "start", C.END: "end"}.get(part, "move")] += 1
        with capsys.disabled():
            print(f"build film {seed}", flush=True)
        assert not [w for w in T.build(sc, a) if "at the same time" in w]
        for k in ks.keys(sc, a):
            if k.role != K.STATE:
                continue
            b = a.blocks[k.index]
            if k.kind == "POSE":
                T.near(T.played(sc, k.end), T.POSES[b.pose])
            else:
                assert T.camera_at(sc, k.end, b.camera.name if b.camera else ""), (seed, k)
            checked += 1
    print(done, checked)
    del done["said no"]                                              # (clicks, mostly)
    assert checked > 100 and done["move"] > 40 and min(done.values()) > 5, (done, checked)


def test_the_drawing_costs_little_and_never_walks_the_parts(film):
    """60 steps: what a redraw works out (the bars are kept; the picture itself: tools/ui_test_key_bars.py)."""
    import inspect
    import time

    import steady
    sc, a = film
    names = list(T.POSES)
    while len(a.blocks) < 60:
        n = len(a.blocks)
        assert ks.drop(sc, a, ks.pose(names[n % 4]), 10.0 + n).ok
    bars = anim_bars.state_bars(sc, a)
    hold, rows = C.holds(bars, 80.0), C.state_rows(bars, 20.0, 20.0)

    def once():
        anim_bars._key(a)
        C.lay_out_states(bars, x_of, 71.0, rows=rows, hold=hold)
    best = 1.0
    for _ in range(20):
        t0 = time.thread_time()
        once()
        best = min(best, time.thread_time() - t0)
    assert steady.scaled(best, steady.yard()) < 0.0015, best
    src = inspect.getsource(C) + "".join(inspect.getsource(f) for f in (
        anim_bars.state_bars, anim_bars._draw_states, anim_bars.ghost_step, anim_bars.ghost_new, ops_anim_bars.KeyDrag))
    for word in ("scene.objects", "children", "Tree(", "by_uid", "view_layer"):
        assert word not in src, word


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
