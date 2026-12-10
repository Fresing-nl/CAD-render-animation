"""PREP 0572c prototype: the strip's layout, hit test and drag maths (core/lead_strip.py, no Blender)."""

from fresing_render.core import lead_strip as S


def bars():
    return [S.Bar(0, 0.0, 60.0, "Boom up · 0 → 100 %", True), S.Bar(1, 40.0, 100.0, "Trolley out · 0 → 100 %", True),
            S.Bar(2, 50.0, 51.0, "Boom · 20° → 10°")]


def test_lanes_under_the_ruler_in_row_order():
    lay = S.layout(bars(), 600, 230)
    ys = [p.y1 for p in lay.placed]
    assert ys == sorted(ys, reverse=True) and ys[0] <= lay.ruler[0]
    assert lay.placed[0].x0 == lay.x_of(0) and lay.placed[1].x1 == lay.x_of(100)
    assert lay.names and lay.hidden == 0


def test_many_lanes_squeeze_then_hide():
    many = [S.Bar(i, 0, 100, str(i)) for i in range(30)]
    lay = S.layout(many, 600, 230)
    assert lay.lane_h == S.LANE_MIN and not lay.names and lay.hidden > 0
    assert len(lay.placed) + lay.hidden == 30


def test_hit_parts():
    lay = S.layout(bars(), 600, 230)
    p = lay.placed[0]
    y = (p.y0 + p.y1) / 2
    assert S.hit(lay, p.x0 + 2, y)[1] == S.START
    assert S.hit(lay, p.x1 - 2, y)[1] == S.END
    assert S.hit(lay, (p.x0 + p.x1) / 2, y)[1] == S.BODY
    assert S.hit(lay, 300, sum(lay.ruler) / 2) == (None, S.RULER)
    short = lay.placed[2]                                     # 1 % wide: its right end, so it can be made wider
    assert S.hit(lay, short.x1, (short.y0 + short.y1) / 2)[1] == S.END
    assert S.hit(lay, 5, 5) is None


def test_drag_body_keeps_width_inside_the_slider():
    assert S.dragged(0, 60, S.BODY, 10.4) == (10.0, 70.0)
    assert S.dragged(0, 60, S.BODY, 55) == (40.0, 100.0)
    assert S.dragged(40, 100, S.BODY, -70) == (0.0, 60.0)


def test_drag_ends_keep_a_bar():
    assert S.dragged(40, 100, S.END, -20.3) == (40.0, 80.0)
    assert S.dragged(40, 100, S.END, -90) == (40.0, 41.0)
    assert S.dragged(40, 100, S.START, 80) == (99.0, 100.0)
    assert S.dragged(40, 100, S.START, -50) == (0.0, 100.0)


def test_shift_snaps_to_other_bars_and_stops():
    pts = S.snap_points(bars(), 1, stops=[33.0])
    assert 60.0 in pts and 33.0 in pts and 40.0 not in pts
    ppp = 5.7                                                   # px per % on a 600 px strip
    assert S.dragged(40, 100, S.START, 19.0, True, pts, ppp) == (60.0, 100.0)     # 59 % → the other bar's end
    assert S.dragged(40, 100, S.START, -6.0, True, pts, ppp) == (33.0, 100.0)     # 34 % → the stop
    assert S.dragged(40, 100, S.START, -25.0, True, pts, ppp) == (15.0, 100.0)    # nothing near: as dragged
