"""Task 0579a: the screens' core rules (core/screens.py) – sizes, glass, brightness, the play plan and its keys, what a
screen shows at a frame, the video's fit, the rectangle on a face and its corner drag. Pure Python, no Blender."""
import math
import random

import pytest

from fresing_render.core import screens as S

# --------------------------------------------------------------------------------------------------------- play plan


def _tol(plan):
    """The keys give the exact frame while paused or when the video plays at the film's rate and speed 1; else they
    may round to the next video frame."""
    exact = plan.video_fps == plan.film_fps and all(e.speed == 1.0 for e in plan.events)
    return 0 if exact else 1


def check_plan(plan):
    """Every frame of the film: the keys give the state and (while a video shows) the video frame of the rule."""
    keys = S.plan_keys(plan)
    off, st = keys
    tol = _tol(plan)
    for f in range(plan.first_frame, plan.first_frame + plan.film_frames):
        state, v = S.video_frame_at(plan, f)
        shown = S.shown_by_keys(plan, keys, f)
        assert shown.state == state, (f, st)
        if state == S.VIDEO:
            d = abs(shown.video_frame - v)
            if plan.loop:
                d = min(d, plan.video_frames - d)        # a wrap one frame early / late
            assert d <= tol, (f, shown, v, off)
        assert S.shows_at(plan, f) == shown
    return off, st


def test_play_pause_go_on_same_fps():
    p = S.Plan(25, 25, 300, 250, events=[S.Event(0, S.PLAY, 0.0), S.Event(2, S.PAUSE), S.Event(4, S.GO_ON)])
    off, _st = check_plan(p)
    assert S.video_frame_at(p, 1 + 75) == (S.VIDEO, 50)       # 3 s: paused at 2 s of video
    assert S.video_frame_at(p, 1 + 150) == (S.VIDEO, 100)     # 6 s: 4 s of video
    assert len(off) <= 4


@pytest.mark.parametrize("vf", [24, 25, 29.97, 30, 50, 60])
def test_other_frame_rates_map_by_time(vf):
    p = S.Plan(25, vf, int(12 * vf), 250, events=[S.Event(0.4, S.PLAY, 1.5), S.Event(5, S.PAUSE),
                                                  S.Event(6.2, S.GO_ON)])
    check_plan(p)
    a = S.video_frame_at(p, 1 + 25)[1]
    b = S.video_frame_at(p, 1 + 50)[1]
    assert abs((b - a) - vf) <= 1                              # 1 s of film = vf video frames


def test_states_and_jump():
    p = S.Plan(25, 25, 300, 300, events=[S.Event(0, S.GO_STANDBY), S.Event(1, S.PLAY, 8.0),
                                         S.Event(3, S.SHOW_PICTURE), S.Event(5, S.PLAY, 0.0), S.Event(9, S.TURN_OFF)])
    _off, st = check_plan(p)
    assert [s for _f, s, _i in st] == [S.STANDBY, S.VIDEO, S.PICTURE, S.VIDEO, S.OFF]


def test_off_before_the_first_step():
    p = S.Plan(25, 25, 100, 100, events=[S.Event(2, S.PLAY, 0.0)])
    check_plan(p)
    assert S.shows_at(p, 1).state == S.OFF and S.shows_at(p, 51).state == S.VIDEO


def test_end_holds_or_loops():
    p = S.Plan(25, 25, 50, 200, events=[S.Event(0, S.PLAY, 0.0)])
    check_plan(p)
    assert S.video_frame_at(p, 150)[1] == 49
    p.loop = True
    check_plan(p)
    assert S.video_frame_at(p, 1 + 60)[1] == 10


def test_speed_and_go_on_keeps_it():
    p = S.Plan(25, 25, 1000, 300, events=[S.Event(0, S.PLAY, 0.0, speed=2.0), S.Event(2, S.PAUSE),
                                          S.Event(3, S.GO_ON)])
    check_plan(p)
    assert S.video_frame_at(p, 1 + 50)[1] == 100               # 2 s at 2x
    assert S.video_frame_at(p, 1 + 100)[1] == 150              # paused 1 s, then 1 s more at 2x


def test_first_frame_not_one():
    p = S.Plan(25, 30, 600, 120, first_frame=101, events=[S.Event(0.5, S.PLAY, 2.0)])
    check_plan(p)
    assert S.shows_at(p, 101).state == S.OFF


def test_unknown_action_is_refused():
    with pytest.raises(ValueError):
        S.video_frame_at(S.Plan(25, 25, 10, 10, events=[S.Event(0, "JUMP")]), 5)


def _random_plan(rnd):
    vf = rnd.choice([24, 25, 30, 60])
    ev, t = [], 0.0
    for _k in range(rnd.randint(1, 7)):
        t += rnd.uniform(0.04, 3)
        what = rnd.choice([S.PLAY, S.PLAY, S.PAUSE, S.GO_ON, S.GO_STANDBY, S.SHOW_PICTURE, S.TURN_OFF])
        jump = rnd.uniform(0, 9) if what == S.PLAY and rnd.random() < 0.6 else None
        speed = rnd.choice([1.0, 1.0, 0.25, 0.5, 1.5, 2.0, 4.0]) if what == S.PLAY else 1.0
        ev.append(S.Event(round(t, 2), what, jump, speed))
    return S.Plan(rnd.choice([24, 25, 30]), vf, int(rnd.uniform(1, 12) * vf), rnd.randint(50, 400),
                  first_frame=rnd.choice([1, 1, 0, 37]), loop=rnd.random() < 0.3, events=ev)


def test_random_plans_keys_follow_the_rule():
    rnd = random.Random(579)
    for _ in range(200):
        check_plan(_random_plan(rnd))


def test_shows_at_is_what_the_keys_give():
    """'In pictures': one rule everywhere – shows_at equals Blender's evaluation of the keys Build writes."""
    rnd = random.Random(5791)
    for _ in range(150):
        p = _random_plan(rnd)
        off, st = S.plan_keys(p)
        for f in rnd.sample(range(p.first_frame - 3, p.first_frame + p.film_frames + 3), 25):
            shown = S.shows_at(p, f)
            assert shown.state == S.eval_keys(st, f)
            raw = f - p.first_frame + S.eval_keys(off, f)
            want = raw % p.video_frames if p.loop else max(0, min(p.video_frames - 1, raw))
            assert shown.video_frame == want


def test_eval_keys_rounds_halves_up_as_blender():
    keys = [(1, 0, "LINEAR"), (3, 1, "CONSTANT")]               # 0.5 at frame 2
    assert S.eval_keys(keys, 2) == 1
    keys = [(1, 0, "LINEAR"), (3, -1, "CONSTANT")]              # -0.5 at frame 2
    assert S.eval_keys(keys, 2) == 0


def test_frame_of_rounds_halves_up():
    assert S.frame_of(0.02, 25) == 1 and S.frame_of(0.06, 25) == 2 and S.frame_of(-0.02, 25) == 0


def test_mmss():
    assert S.mmss(0) == "0:00" and S.mmss(65) == "1:05" and S.mmss(12.5) == "0:12.5" and S.mmss(59.9999999) == "1:00"
    assert S.seconds_of("1:05") == 65 and S.seconds_of("0:12,5") == 12.5 and S.seconds_of("75") == 75
    assert S.seconds_of("1:02:03") == 3723
    for bad in ("", "a:b", "-1", "1:2:3:4", "nan"):
        with pytest.raises(ValueError):
            S.seconds_of(bad)


def test_actions_cover_every_step():
    assert [a for a, _t in S.ACTIONS] == [S.PLAY, S.PAUSE, S.GO_ON, S.SHOW_PICTURE, S.GO_STANDBY, S.TURN_OFF]


# ---------------------------------------------------------------------------------------------- sizes, glass, light

def test_monitor_sizes_keep_their_millimetres():
    small = S.Monitor(7, (16, 9), S.HMI)
    big = S.Monitor(21, (16, 9), S.HMI)
    assert round(small.bezel * 1000) == 17 and 20 < big.bezel * 1000 < 26
    assert round(S.Monitor(55, (16, 9), S.TV).bezel * 1000) == 13
    assert small.bezel * 21 / 7 * 1000 > 50                     # a 7" model scaled to 21" would have 51 mm
    w, h = S.Monitor(24, (16, 9)).active
    assert abs(w - 0.531) < 0.002 and abs(h - 0.299) < 0.002
    d = S.Monitor(24, (16, 9), S.DESKTOP)
    assert d.chin == pytest.approx(1.6 * d.bezel) and d.sizes_mm()["bezel_mm"] == 13.0


def test_every_kind_is_complete():
    for k in S.KINDS:
        assert k in S.KIND_TITLES and S.SIZES[k] and S.DEFAULT_ASPECT[k] in S.ASPECTS
        assert S.GLASS_BY_KIND[k] in S.GLASS
        for size in S.SIZES[k]:
            m = S.Monitor(size, S.ASPECTS[S.DEFAULT_ASPECT[k]], k)
            assert m.bezel > 0 and m.depth > 0 and m.outer[0] > m.active[0]
    assert S.default_size(S.HMI) in (7, 10, 15, 21) and set(S.SIZES[S.HMI]) == {7, 10, 15, 21}
    assert all(22 <= s <= 27 for s in S.SIZES[S.DESKTOP]) and S.SIZES[S.PENDANT] == (10.0,)
    assert all(4 <= s <= 5 for s in S.SIZES[S.STATUS])


def test_glass_by_kind_follows_pick_4():
    assert S.GLASS_BY_KIND[S.TV] == "GLOSSY"
    assert {S.GLASS_BY_KIND[k] for k in (S.HMI, S.DESKTOP, S.PENDANT, S.STATUS)} == {"MATT"}
    assert len(S.GLASS) == 6 and S.GLASS["RUGGED"].cover and S.GLASS["DARK"].tint < 1


def test_brightness():
    assert set(S.BRIGHTNESS) == set(S.LIGHT_CLASSES)
    assert S.strength(S.DAY) == 2.5 and S.strength(S.NIGHT) == 1.0 and S.strength(S.OUTDOOR) == 6.0
    assert S.strength(S.DAY, 2) == 5.0
    assert S.strength(S.NIGHT, 100) == 4.0 and S.strength(S.NIGHT, 0) == 0.25
    assert S.strength("UNKNOWN") == 2.5


def test_size_text():
    assert S.size_text(24) == "24″ · 610 mm"
    assert S.size_text(4.3) == "4.3″ · 109 mm"


def test_needs_lighter_copy():
    assert not S.needs_lighter_copy(1920, 1080) and not S.needs_lighter_copy(1080, 1920)
    assert S.needs_lighter_copy(3840, 2160) and S.needs_lighter_copy(2560)


# ----------------------------------------------------------------------------------------------------- video fit

def test_video_uv():
    assert S.video_uv(16 / 9, 16 / 9) == (0, 0, 1, 1)
    u0, v0, u1, v1 = S.video_uv(4 / 3, 16 / 9, S.FIT)
    assert u0 == 0 and v0 < 0 and v1 > 1                       # bars top and bottom
    assert (v1 - v0) == pytest.approx((16 / 9) / (4 / 3))
    u0, v0, u1, v1 = S.video_uv(4 / 3, 16 / 9, S.FILL)
    assert v0 == 0 and 0 < u0 < 0.2                             # cropped at the sides
    u0, v0, u1, v1 = S.video_uv(16 / 9, 9 / 16, S.FIT)
    assert v0 == 0 and u0 < 0                                   # a portrait video: bars left and right
    assert S.video_uv(1, 2, S.STRETCH) == (0, 0, 1, 1)
    assert S.DEFAULT_FIT == S.FIT
    with pytest.raises(ValueError):
        S.video_uv(1, 2, "CROP")


# -------------------------------------------------------------------------------------------- the rectangle on a face
SQ = [(0, 0), (0.4, 0), (0.4, 0.3), (0, 0.3)]
L = [(0, 0), (0.4, 0), (0.4, 0.12), (0.15, 0.12), (0.15, 0.3), (0, 0.3)]
STRIP = [(0, 0), (1.0, 0), (1.0, 0.02), (0, 0.02)]


def test_fit_rectangle_l_shape_and_strip():
    r = S.fit_in(SQ, 16 / 9)
    assert abs(r.w - 0.4) < 1e-3 and abs(r.w / r.h - 16 / 9) < 1e-6 and S.rect_in(r, SQ)
    r = S.fit_in(L, 16 / 9)
    assert S.rect_in(r, L) and r.w > 0.2                        # the wide lower arm
    r = S.fit_in(STRIP, 16 / 9)
    assert S.rect_in(r, STRIP) and r.h == pytest.approx(0.02, rel=1e-3)
    r = S.fit_in(SQ, None)
    assert (r.w, r.h) == (0.4, 0.3)


def test_fit_keeps_the_margin_on_every_side():
    m = S.face_margin(SQ)
    assert m == pytest.approx(0.012)
    r = S.fit_in(SQ, 16 / 9, margin=m)
    assert r.x0 >= m - 1e-6 and r.y0 >= m - 1e-6 and r.x1 <= 0.4 - m + 1e-6 and r.y1 <= 0.3 - m + 1e-6
    assert abs(r.w / r.h - 16 / 9) < 1e-6


def test_fit_never_leaves_random_faces():
    rnd = random.Random(7)
    for _ in range(25):
        # a rectangle with a random notch cut from one corner (an L) – the screen always lies on it
        w, h = rnd.uniform(0.1, 2), rnd.uniform(0.1, 2)
        nx, ny = rnd.uniform(0.1, 0.8) * w, rnd.uniform(0.1, 0.8) * h
        poly = [(0, 0), (w, 0), (w, h - ny), (w - nx, h - ny), (w - nx, h), (0, h)]
        asp = rnd.choice(list(S.ASPECTS.values()))
        r = S.fit_in(poly, asp[0] / asp[1], margin=S.face_margin(poly))
        assert S.rect_in(r, poly) and r.w > 0


def test_drag_corner_keeps_aspect_and_stays_on_face():
    r = S.Rect(0.05, 0.05, 0.21, 0.14)
    r2, how = S.drag_corner(r, 2, (0.30, 0.18), SQ, aspect=16 / 9)
    assert abs(r2.w / r2.h - 16 / 9) < 1e-9 and (r2.x0, r2.y0) == (0.05, 0.05) and how is None
    r3, how = S.drag_corner(r, 2, (0.9, 0.9), SQ, aspect=16 / 9)
    assert how == "clamped" and S.rect_in(r3, SQ) and abs(r3.w / r3.h - 16 / 9) < 1e-9
    r4, how = S.drag_corner(r, 2, (0.396, 0.27), SQ, aspect=None, tol=0.006)
    assert how == "edge" and abs(r4.x1 - 0.4) < 1e-12
    r5, how = S.drag_corner(r, 2, (0.397, 0.297), SQ, aspect=None, tol=0.006)
    assert how == "corner" and (r5.x1, r5.y1) == (0.4, 0.3)
    r6, how = S.drag_corner(r, 2, (0.35, 0.28), L, aspect=None)
    assert how == "clamped" and S.rect_in(r6, L)


def test_drag_corner_random_never_leaves_the_face():
    rnd = random.Random(11)
    starts = [(poly, S.fit_in(poly, 16 / 9, margin=0.01)) for poly in (SQ, L)]
    for _ in range(300):
        poly, r = rnd.choice(starts)
        k = rnd.randrange(4)
        to = (rnd.uniform(-0.3, 0.7), rnd.uniform(-0.3, 0.6))
        keep = rnd.random() < 0.6
        fixed = r.corners()[(k + 2) % 4]
        r2, _how = S.drag_corner(r, k, to, poly, aspect=16 / 9 if keep else None, tol=rnd.choice([0, 0.006]))
        assert S.rect_in(r2, poly)
        assert fixed in r2.corners()                            # the opposite corner stays
        if keep and r2.h > 0:
            assert math.isclose(r2.w / r2.h, 16 / 9, rel_tol=1e-9)


# ---------------------------------------------------------------------- 0579b0 (from prep 0579b): what Blender needs
def test_light_classes_and_holes_in_a_face():
    assert S.light_class("DARK", "COLOR") == S.NIGHT
    assert S.light_class("SKY", "SKY", "SUN") == S.OUTDOOR
    assert S.light_class("PRODUCT", "SEA", "SUN") == S.OUTDOOR
    assert S.light_class("SKY", "SKY", "OVERCAST") == S.DAY                       # owner's answer 3: overcast = day
    assert S.light_class("STUDIO", "FACTORY") == S.DAY
    outer = [(0, 0), (1, 0), (1, 0.6), (0, 0.6)]
    hole = [(0.45, 0.25), (0.55, 0.25), (0.55, 0.35), (0.45, 0.35)]
    r = S.fit_in(outer, 16 / 9, holes=[hole])
    assert S.rect_in(r, outer, [hole]) and r.w > 0.3
    assert not (r.x0 < 0.5 < r.x1 and r.y0 < 0.3 < r.y1)             # never over the hole
    segs = [((0, 0), (0.5, 0)), ((0.5, 0), (1, 0)), ((1, 0), (1, 0.6)), ((1, 0.6), (0, 0.6)), ((0, 0.6), (0, 0))]
    segs += [(hole[i], hole[(i + 1) % 4]) for i in range(4)]
    got_outer, got_holes = S.face_outline(segs[::-1])
    assert abs(S.loop_area(got_outer)) == pytest.approx(0.6) and len(got_outer) == 4    # the split edge joined
    assert len(got_holes) == 1 and abs(S.loop_area(got_holes[0])) == pytest.approx(0.01)


def test_a_rectangle_over_a_hole_is_refused_and_no_outline_is_none():
    outer = [(0, 0), (1, 0), (1, 1), (0, 1)]
    hole = [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6)]
    assert not S.rect_in(S.Rect(0.1, 0.1, 0.9, 0.9), outer, [hole])            # covers it whole
    assert not S.rect_in(S.Rect(0.5, 0.1, 0.9, 0.9), outer, [hole])            # covers half of it
    assert S.rect_in(S.Rect(0.6, 0.1, 0.9, 0.9), outer, [hole])                # touches its edge only
    assert S.face_outline([((0, 0), (1, 0)), ((1, 0), (1, 1))]) is None         # no closed loop


def test_the_standby_picture_is_calm_and_drawn_by_the_app():
    a = S.standby_art(None)
    w, h = S.STANDBY_SIZE
    assert a.shape == (h, w, 3) and a.dtype.name == "float32"
    assert a.max() <= max(S.STANDBY_INK) + 1e-6 and a.min() >= min(S.STANDBY_FIELD) - 1e-6     # dim: no glare
    mid = a[int(h * 0.42) - int(h * 0.16):int(h * 0.42) + int(h * 0.16), w // 2 - int(h * 0.16):w // 2 + int(h * 0.16)]
    assert (mid[..., 2] > 0.1).mean() > 0.05                                     # the power mark is there
    assert (a[:20, :20] == a[0, 0]).all()                                        # a plain field round it


def test_view_straight_in_front_of_a_screen():
    from fresing_render.core import view_nav as V
    loc, q, d = V.in_front((1, 2, 3), (0, -1, 0), (0, 0, 1), 0.6, 0.34, 0.5, 0.28, fill=0.8)
    assert V.forward(q) == pytest.approx((0, 1, 0), abs=1e-9)                  # looks into the screen
    assert V.q_rotate(q, (0, 1, 0)) == pytest.approx((0, 0, 1), abs=1e-9)      # its up stays up
    assert d == pytest.approx(max(0.3 / (0.5 * 0.8), 0.17 / (0.28 * 0.8)))
    loc, q, d = V.in_front((0, 0, 0), (0, 0, 1), (0, 1, 0), 0.6, 0.34, 0.5, 0.28)   # a screen facing up
    assert V.forward(q) == pytest.approx((0, 0, -1), abs=1e-9) and V.eye(loc, q, d)[2] == pytest.approx(d)
    for cols in (((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
                 ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((1, 0, 0), (0, 0, -1), (0, 1, 0))):
        q = V.q_from_matrix(cols)
        for axis, col in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), cols):
            assert V.q_rotate(q, axis) == pytest.approx(col, abs=1e-9)


# ---------------------------------------------------------------------- 0579c: Shape – the handles of a screen
HOLE = [(0.18, 0.10), (0.22, 0.10), (0.22, 0.14), (0.18, 0.14)]


def test_handles_and_picking():
    r = S.Rect(0.1, 0.05, 0.3, 0.15)
    pts = S.handle_points(r)
    assert len(pts) == 9 and pts[S.MIDDLE] == (0.2, 0.1) and pts[5] == (0.3, 0.1) and pts[6] == (0.2, 0.15)
    px = [(x * 1000, y * 1000) for x, y in pts]
    assert S.pick_handle((303, 152), px) == 2
    assert S.pick_handle((200, 100), px) == S.MIDDLE
    assert S.pick_handle((600, 600), px) == -1
    assert S.pick_handle((0, 0), [None] * 9) == -1
    small = [(0, 0)] * 4 + [(5, 0)] * 4 + [(3, 0)]          # a tiny screen: a corner wins over the nearer middle
    assert S.pick_handle((3, 0), small) != S.MIDDLE


def test_corner_keeps_the_shape_shift_frees_it_and_holes_stop_it():
    r = S.Rect(0.02, 0.02, 0.18, 0.11)                     # 16:9
    r2, how = S.drag_handle(r, r, 2, (0.12, 0.20), SQ)
    assert abs(r2.w / r2.h - 16 / 9) < 1e-9 and (r2.x0, r2.y0) == (0.02, 0.02)
    r3, _ = S.drag_handle(r, r, 2, (0.12, 0.20), SQ, keep_shape=False)
    assert abs(r3.x1 - 0.12) < 1e-12 and abs(r3.y1 - 0.20) < 1e-12
    # over a hole: it stops at the hole, it does not jump past it
    r4, how = S.drag_handle(r, r, 2, (0.35, 0.25), SQ, [HOLE], keep_shape=False)
    assert how == "clamped" and S.rect_in(r4, SQ, [HOLE]) and r4.x1 <= 0.18 + 1e-9 or r4.y1 <= 0.10 + 1e-9
    # never smaller than 20 mm, never turned inside out
    r5, _ = S.drag_handle(r, r, 2, (-0.5, -0.5), SQ, keep_shape=False)
    assert r5.w >= S.MIN_SIZE - 1e-12 and r5.h >= S.MIN_SIZE - 1e-12 and r5.x1 > r5.x0


def test_snaps_to_corners_edges_and_middle_lines_and_ctrl_turns_them_off():
    r = S.Rect(0.02, 0.02, 0.18, 0.11)
    r2, how = S.drag_handle(r, r, 2, (0.395, 0.25), SQ, keep_shape=False, tol=0.006)
    assert how == "edge" and r2.x1 == 0.4
    r3, how = S.drag_handle(r, r, 2, (0.203, 0.25), SQ, keep_shape=False, tol=0.006)
    assert how == "middle" and r3.x1 == 0.2
    r4, how = S.drag_handle(r, r, 2, (0.203, 0.25), SQ, keep_shape=False, tol=0.0)
    assert how is None and abs(r4.x1 - 0.203) < 1e-12
    assert S.snap((0.198, 0.5), SQ, 0.006) == ((0.198, 0.5), None)
    assert S.snap((0.198, 0.5), SQ, 0.006, middle=True) == ((0.2, 0.5), "middle")


def test_an_edge_moves_one_side_and_stops_at_a_hole():
    r = S.Rect(0.02, 0.02, 0.15, 0.09)
    r2, how = S.drag_handle(r, r, 5, (0.25, 0.5), SQ)                   # right edge: only x1
    assert (r2.x0, r2.y0, r2.y1) == (0.02, 0.02, 0.09) and abs(r2.x1 - 0.25) < 1e-12
    r3, how = S.drag_handle(r, r, 6, (0.0, 0.29), SQ, [HOLE])          # top edge: up to y1, free of the hole (x 0.02–0.15)
    assert how is None and abs(r3.y1 - 0.29) < 1e-12
    wide = S.Rect(0.02, 0.02, 0.30, 0.08)
    r4, how = S.drag_handle(wide, wide, 6, (0.0, 0.29), SQ, [HOLE])    # under the hole: stops at its bottom (0.10)
    assert how == "clamped" and abs(r4.y1 - 0.10) < 1e-6 and S.rect_in(r4, SQ, [HOLE])
    r5, how = S.drag_handle(r, r, 7, (0.5, 0.0), SQ)                    # past the opposite edge: 20 mm left
    assert abs(r5.w - S.MIN_SIZE) < 1e-12 and r5.x1 == 0.15
    r6, how = S.drag_handle(r, r, 5, (0.9, 0.0), SQ)                    # off the face: at its border
    assert how == "clamped" and abs(r6.x1 - 0.4) < 1e-6


def test_the_middle_moves_slides_along_a_border_and_never_jumps_a_hole():
    r = S.Rect(0.02, 0.02, 0.10, 0.06)
    g = (0.06, 0.04)
    r2, how = S.drag_handle(r, r, S.MIDDLE, (0.16, 0.14), SQ, grab=g)
    assert abs(r2.x0 - 0.12) < 1e-12 and abs(r2.y0 - 0.12) < 1e-12 and r2.w == r.w
    r3, how = S.drag_handle(r, r, S.MIDDLE, (0.9, 0.14), SQ, grab=g)     # far right: slides up, stops at the edge
    assert how == "clamped" and abs(r3.x1 - 0.4) < 1e-6 and abs(r3.y0 - 0.12) < 1e-12
    # a hole in the way: a step at a time from where it is, it stops at the hole
    cur = r
    for k in range(1, 21):
        cur, _ = S.drag_handle(cur, r, S.MIDDLE, (0.06 + 0.02 * k, 0.12), [(0, 0), (0.4, 0), (0.4, 0.3), (0, 0.3)],
                               [HOLE], grab=g)
        assert S.rect_in(cur, SQ, [HOLE])
    assert cur.x1 <= 0.18 + 1e-6
    # a hole exactly as high as the screen, edge on edge, is still a hole (rect_in, task 0579c)
    assert not S.rect_in(S.Rect(0.14, 0.10, 0.26, 0.14), SQ, [HOLE])
    r4, how = S.drag_handle(r, r, S.MIDDLE, (0.198 + 0.0, 0.153), SQ, grab=g, tol=0.006)   # middle snaps to the middle
    assert how == "middle" and abs((r4.x0 + r4.x1) / 2 - 0.2) < 1e-12 and abs((r4.y0 + r4.y1) / 2 - 0.15) < 1e-12


def test_random_drags_never_leave_the_face_or_cover_a_hole():
    rnd = random.Random(579)
    holes = [HOLE]
    for poly in (SQ, L):
        hs = holes if poly is SQ else []
        r = S.fit_in(poly, 16 / 9, margin=0.01, holes=hs)
        for _ in range(250):
            k = rnd.randrange(9)
            to = (rnd.uniform(-0.2, 0.6), rnd.uniform(-0.2, 0.5))
            grab = S.handle_points(r)[k]
            r2, _how = S.drag_handle(r, r, k, to, poly, hs, keep_shape=rnd.random() < 0.5,
                                     tol=rnd.choice([0, 0.006]), grab=grab)
            assert S.rect_in(r2, poly, hs), (k, to, r, r2)
            assert r2.w >= min(S.MIN_SIZE, r.w) - 1e-9 and r2.h >= min(S.MIN_SIZE, r.h) - 1e-9
            if rnd.random() < 0.5:
                r = r2


def test_shape_text_names_size_and_inches():
    from fresing_render.core import units

    t = S.shape_text(S.Rect(0, 0, 0.485, 0.303))
    assert "485" in t and "303" in t and t.endswith("22.5″")


def test_a_corner_dragged_out_stops_at_the_border_and_never_shrinks_the_screen():
    r = S.Rect(0.02, 0.02, 0.15, 0.08)                       # free of the hole (0.18 – 0.22, 0.10 – 0.14)
    for keep in (True, False):
        r2, how = S.drag_handle(r, r, 2, (0.9, 0.9), SQ, [HOLE], keep_shape=keep)
        assert how == "clamped" and S.rect_in(r2, SQ, [HOLE]) and r2.w >= r.w - 1e-9 and r2.h >= r.h - 1e-9
        assert (r2.x0, r2.y0) == (0.02, 0.02)
