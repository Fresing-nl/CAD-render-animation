"""Task 0579: tests of the prototype core. ~/venv/bin/python -m pytest -q tasks/0579"""
import random

import pytest

import screen_core as S


def check_plan(plan):
    off, st = S.plan_keys(plan)
    for f in range(plan.first_frame, plan.first_frame + plan.film_frames):
        state, v = S.video_frame_at(plan, f)
        o = S.eval_keys(off, f)
        shown = max(0, min(plan.video_frames - 1, f - plan.first_frame + o))
        if plan.loop:
            shown = (f - plan.first_frame + o) % plan.video_frames
        if state in (S.VIDEO,):
            tol = 0 if plan.video_fps == plan.film_fps else 1
            assert abs(shown - v) <= tol or (plan.loop and abs(shown - v) == plan.video_frames - 1), (f, shown, v, off)
        assert S.eval_keys(st, f) == state, (f, st)
    return off, st


def test_play_pause_go_on_same_fps():
    p = S.Plan(25, 25, 300, 250, events=[S.Event(0, "play", 0.0), S.Event(2, "pause"), S.Event(4, "go_on")])
    off, st = check_plan(p)
    assert S.video_frame_at(p, 1 + 75) == (S.VIDEO, 50)       # 3 s: paused at 2 s of video
    assert S.video_frame_at(p, 1 + 150) == (S.VIDEO, 100)     # 6 s: 4 s of video
    assert len(off) <= 4


@pytest.mark.parametrize("vf", [24, 25, 29.97, 30, 50, 60])
def test_other_frame_rates_map_by_time(vf):
    p = S.Plan(25, vf, int(12 * vf), 250, events=[S.Event(0.4, "play", 1.5), S.Event(5, "pause"),
                                                  S.Event(6.2, "go_on")])
    check_plan(p)
    # 1 s of playing = vf video frames
    a = S.video_frame_at(p, 1 + 25)[1]
    b = S.video_frame_at(p, 1 + 50)[1]
    assert abs((b - a) - vf) <= 1


def test_states_and_jump():
    p = S.Plan(25, 25, 300, 300, events=[S.Event(0, "standby"), S.Event(1, "play", 8.0), S.Event(3, "picture"),
                                         S.Event(5, "play", 0.0), S.Event(9, "off")])
    off, st = check_plan(p)
    assert [s for _f, s, _i in st] == [S.STANDBY, S.VIDEO, S.PICTURE, S.VIDEO, S.OFF]


def test_end_holds_or_loops():
    p = S.Plan(25, 25, 50, 200, events=[S.Event(0, "play", 0.0)])
    check_plan(p)
    assert S.video_frame_at(p, 150)[1] == 49
    p.loop = True
    check_plan(p)
    assert S.video_frame_at(p, 1 + 60)[1] == 10


def test_random_plans():
    rnd = random.Random(3)
    for _ in range(150):
        vf = rnd.choice([24, 25, 30, 50, 60])
        ev = []
        t = 0.0
        for _k in range(rnd.randint(1, 6)):
            t += rnd.uniform(0.04, 3)
            what = rnd.choice(["play", "pause", "go_on", "standby", "play"])
            ev.append(S.Event(round(t, 2), what, rnd.uniform(0, 8) if what == "play" and rnd.random() < .6 else None))
        check_plan(S.Plan(25, vf, int(10 * vf), 400, loop=rnd.random() < 0.3, events=ev))


def test_monitor_sizes_keep_their_millimetres():
    small = S.Monitor(7, (16, 9), "hmi")
    big = S.Monitor(21, (16, 9), "hmi")
    assert 15 < small.bezel * 1000 < 20 and 20 < big.bezel * 1000 < 26
    # scaled 3x the 7" bezel would be 51 mm
    assert S.scaled_bezel(small, 21) * 1000 > 50
    w, h = S.Monitor(24, (16, 9)).active
    assert abs(w - 0.531) < 0.002 and abs(h - 0.299) < 0.002


def test_video_uv():
    assert S.video_uv(16 / 9, 16 / 9, "fit") == (0, 0, 1, 1)
    u0, v0, u1, v1 = S.video_uv(4 / 3, 16 / 9, "fit")
    assert u0 == 0 and v0 < 0 and v1 > 1      # bars top and bottom
    u0, v0, u1, v1 = S.video_uv(4 / 3, 16 / 9, "fill")
    assert v0 == 0 and 0 < u0 < 0.2           # cropped at the sides


SQ = [(0, 0), (0.4, 0), (0.4, 0.3), (0, 0.3)]
L = [(0, 0), (0.4, 0), (0.4, 0.12), (0.15, 0.12), (0.15, 0.3), (0, 0.3)]   # an L-shaped face


def test_fit_rectangle_and_l_shape():
    r = S.fit_in(SQ, 16 / 9)
    assert abs(r.w - 0.4) < 1e-3 and abs(r.w / r.h - 16 / 9) < 1e-6
    r = S.fit_in(L, 16 / 9)
    assert S.rect_in(r, L) and r.w > 0.2      # the wide lower arm


def test_drag_corner_keeps_aspect_and_stays_on_face():
    r = S.Rect(0.05, 0.05, 0.21, 0.14)
    r2, how = S.drag_corner(r, 2, (0.30, 0.18), SQ, aspect=16 / 9)
    assert abs(r2.w / r2.h - 16 / 9) < 1e-9 and (r2.x0, r2.y0) == (0.05, 0.05)
    r3, how = S.drag_corner(r, 2, (0.9, 0.9), SQ, aspect=16 / 9)
    assert how == "clamped" and S.rect_in(r3, SQ)
    r4, how = S.drag_corner(r, 2, (0.396, 0.27), SQ, aspect=None, tol=0.006)
    assert how == "edge" and abs(r4.x1 - 0.4) < 1e-12
    r5, how = S.drag_corner(r, 2, (0.397, 0.297), SQ, aspect=None, tol=0.006)
    assert how == "corner" and (r5.x1, r5.y1) == (0.4, 0.3)
    r6, how = S.drag_corner(r, 2, (0.35, 0.28), L, aspect=None)
    assert how == "clamped" and S.rect_in(r6, L)
