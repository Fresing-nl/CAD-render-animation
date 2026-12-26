"""Task 0502: the joint arrow's shapes (core/joint_arrows.py, no Blender) – every style, with and without limits,
both signs of the value."""

from __future__ import annotations

import math

import pytest

from fresing_render.core import joint_arrows as A

X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
AXES = (X, Y, Z)


def _close(a, b, tol=1e-9):
    return all(abs(p - q) < tol for p, q in zip(a, b))


@pytest.mark.parametrize("slide", A.SLIDE_STYLES)
@pytest.mark.parametrize("limits", [None, (-0.2, 0.5)])
@pytest.mark.parametrize("value", [-0.15, 0.0, 0.3])
def test_every_slide_style_draws(slide, limits, value):
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", value, limits, A.Style(slide=slide))
    assert sh.lines or sh.light
    assert len(sh.lines) % 2 == 0 and len(sh.thick) % 2 == 0 and len(sh.light) % 3 == 0 and len(sh.dark) % 3 == 0
    assert sh.points() < 600                                    # a few hundred points per redraw at most


@pytest.mark.parametrize("rotate", A.ROTATE_STYLES)
@pytest.mark.parametrize("limits", [None, (-0.5, 1.2)])
@pytest.mark.parametrize("value", [-0.4, 0.0, 0.7])
def test_every_rotate_style_draws(rotate, limits, value):
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", value, limits, A.Style(rotate=rotate))
    assert sh.lines or sh.light
    assert len(sh.fill) % 3 == 0
    assert sh.points() < 1500


def test_slide_limits_bars_at_the_limits_and_a_dot_at_now():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.3, (-0.2, 0.5))
    assert sh.dots == [(0.0, 0.0, 0.3)]
    zs = sorted({round(p[2], 9) for p in sh.lines})
    assert -0.2 in zs and 0.5 in zs
    tips = [p[2] for p in sh.light + sh.dark]
    assert min(tips) < -0.2 and max(tips) > 0.5                 # the solid heads stick out past the bars


def test_slide_without_limits_is_centred_on_now():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", -0.4, None)
    zs = [p[2] for p in sh.lines + sh.light + sh.dark]
    assert math.isclose((min(zs) + max(zs)) / 2, -0.4, abs_tol=1e-9)
    assert sh.dots == [(0.0, 0.0, -0.4)]


def test_the_dot_follows_the_value_both_signs():
    for v in (-0.1, 0.25):
        sh = A.shapes((1, 2, 3), AXES, 1.0, "SLIDE", v, (-0.2, 0.5))
        assert _close(sh.dots[0], (1, 2, 3 + v))


def test_line_style_is_the_arrow_of_0290():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.7, (-0.2, 0.5), A.Style(slide="LINE"))
    assert len(sh.lines) == 10 and not sh.dots                  # shaft + four head strokes, the value ignored
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.7, None, A.Style(rotate="RING"))
    assert len(sh.lines) == 10 + 64


def test_travel_bar_fills_up_to_now_clamped():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.3, (-0.2, 0.5), A.Style(slide="BAR"))
    assert sh.thick == [(0.0, 0.0, -0.2), (0.0, 0.0, 0.3)]
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.9, (-0.2, 0.5), A.Style(slide="BAR"))
    assert sh.thick[1] == (0.0, 0.0, 0.5)
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", -0.2, (-0.2, 0.5), A.Style(slide="BAR"))
    assert sh.thick == []
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.1, None, A.Style(slide="BAR"))
    assert not sh.thick and sh.dots                               # without limits: the two-way arrow


def test_solid_arrows_are_closed_and_face_outwards():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, None, A.Style(slide="SOLID"))
    tris = sh.light + sh.dark
    assert sh.light and sh.dark                                 # two tones
    # the shaft is two pieces (tube, cone) each closed: their outward normals point away from the axis or along it
    for k in range(0, len(tris), 3):
        a, b, c = tris[k:k + 3]
        n = A._cross(A._sub(b, a), A._sub(c, a))
        mid = tuple((a[i] + b[i] + c[i]) / 3 for i in range(3))
        radial = (mid[0], mid[1], 0.0)
        assert A._dot(n, radial) > -1e-12 or abs(n[2]) > 0     # never facing in towards the axis
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.3, None, A.Style(rotate="SOLID"))
    assert sh.light and sh.dark


def test_curved_arrow_turns_the_positive_way():
    """The head is at the end of the arc the right-hand way about the axis (+z: from x towards y)."""
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.0, None, A.Style(rotate="CURVED"))
    arc = [p for p in sh.lines if abs(p[2]) < 1e-12 and abs(math.hypot(p[0], p[1]) - 0.3) < 1e-9]
    angles = [math.atan2(p[1], p[0]) for p in arc]
    first, tip = sh.lines[0], sh.lines[2 * A.ARC_STEPS - 1]
    assert sh.light + sh.dark                                   # the head: a small solid cone
    a0, a1 = math.atan2(first[1], first[0]), math.atan2(tip[1], tip[0])
    assert math.isclose(a0, -A.ARC / 2, abs_tol=1e-9)
    assert math.isclose(a1 % (2 * math.pi), (A.ARC / 2) % (2 * math.pi), abs_tol=1e-9)
    assert angles


def test_rotate_limits_wedge_and_line_at_now():
    ref = 0.4
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.3, (-0.5, 1.2), ref=ref)
    tips = [sh.fill[k + 1] for k in range(0, len(sh.fill), 3)] + [sh.fill[-1]]
    angles = [math.atan2(p[1], p[0]) for p in tips]
    assert math.isclose(min(angles), ref - 0.5, abs_tol=1e-9) and math.isclose(max(angles), ref + 1.2, abs_tol=1e-9)
    assert sh.dots and math.isclose(math.atan2(sh.dots[0][1], sh.dots[0][0]), ref + 0.3, abs_tol=1e-9)
    assert (0.0, 0.0, 0.0) in sh.lines                          # the line at now starts at the pivot
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.3, None)
    assert not sh.fill and not sh.dots                          # without limits: the curved arrow alone


def test_a_range_over_a_turn_is_drawn_as_one_turn():
    lo, hi = A.clamp_range(-10.0, 10.0)
    assert math.isclose(hi - lo, 2 * math.pi)
    assert A.clamp_range(1.0, -1.0) == (-1.0, 1.0)


def test_plane_axes_are_square_and_follow_the_frame():
    u, v, w = A.plane_axes((1.0, 0.0, 0.001), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    for a, b in ((u, v), (v, w), (u, w)):
        assert abs(A._dot(a, b)) < 1e-12
    assert u[0] > 0.999
    # a tiny change of a vertical axis never turns u round (unlike a direction made from w alone)
    u2, _, _ = A.plane_axes((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (1e-7, 0.0, 1.0))
    assert u2[0] > 0.999


def test_ref_angle():
    assert math.isclose(A.ref_angle((0.0, 2.0, 5.0)), math.pi / 2)
    assert A.ref_angle((0.0, 0.0, 5.0)) == 0.0


def test_sizes():
    auto = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, None)
    big = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, None, A.Style(size="LARGE"))
    small = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, None, A.Style(size="SMALL"))
    span = lambda s: max(p[2] for p in s.lines) - min(p[2] for p in s.lines)   # noqa: E731
    assert math.isclose(span(big), 1.6 * span(auto)) and math.isclose(span(small), 0.6 * span(auto))


def test_label_and_its_box():
    assert A.label_text("Boom", "35.0°") == "Boom · 35.0°"
    # the box goes to the side away from the arrow's middle and stays in the view
    x, y = A.label_box((500, 300), (400, 300), 80, 20, 4, 10, 1000, 600)
    assert x >= 510
    x, y = A.label_box((100, 300), (400, 300), 80, 20, 4, 10, 1000, 600)
    assert x + 80 <= 90
    x, y = A.label_box((995, 595), (400, 300), 80, 20, 4, 10, 1000, 600)
    assert x + 80 <= 996 and y + 20 <= 596


def test_outline_has_three_edges_per_triangle():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, None, A.Style(slide="SOLID"))
    tris = sh.light + sh.dark
    assert len(A.outline(tris)) == 2 * len(tris)


def test_unknown_style_falls_back_to_the_owners_pick():
    a = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, (-1, 1), A.Style(slide="NOPE"))
    b = A.shapes((0, 0, 0), AXES, 1.0, "SLIDE", 0.0, (-1, 1))
    assert a.lines == b.lines


# ---------------------------------------------------------------------------
# task 0551h (user tests 0550 F6): a head at both ends of a turn arrow, the limits' numbers at their ends
# ---------------------------------------------------------------------------

def test_heads_follow_the_way_the_joint_can_still_go():
    assert A.heads_for(0.3, None) == (True, True)                       # no limits: both ways
    assert A.heads_for(0.3, (-0.5, 1.2)) == (True, True)                # room on both sides
    assert A.heads_for(-0.5, (-0.5, 1.2)) == (False, True)              # at the lower limit: only the positive way
    assert A.heads_for(1.2, (-0.5, 1.2)) == (True, False)               # at the upper limit: only the negative way
    assert A.heads_for(0.0, (0.0, 0.0)) == (False, True)                # a range of one point keeps the positive head


@pytest.mark.parametrize("rotate", ["LIMITS", "CURVED"])
def test_a_turn_arrow_has_a_head_at_each_end_when_it_turns_both_ways(rotate):
    both = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.2, (-0.5, 1.2), A.Style(rotate=rotate))
    one = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 1.2, (-0.5, 1.2), A.Style(rotate=rotate))
    pos_only = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", -0.5, (-0.5, 1.2), A.Style(rotate=rotate))
    assert both.heads == (True, True) and one.heads == (True, False) and pos_only.heads == (False, True)
    assert len(both.light) + len(both.dark) > len(one.light) + len(one.dark) > 0
    assert len(one.light) + len(one.dark) == len(pos_only.light) + len(pos_only.dark)


def test_the_head_at_the_start_points_the_negative_way():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.0, None, A.Style(rotate="CURVED"))
    r = 1.0 * 0.3
    start = -A.ARC / 2                                                   # (centred on now = 0, ref 0)
    p0 = (r * math.cos(start), r * math.sin(start), 0.0)
    tri = [p for p in sh.light + sh.dark]
    # the cone's tip is the point of its triangles furthest along the negative tangent at the start
    t0 = (-math.sin(start), math.cos(start), 0.0)
    tip = min(tri, key=lambda p: sum((p[k] - p0[k]) * t0[k] for k in range(3)))
    assert sum((tip[k] - p0[k]) * t0[k] for k in range(3)) < 0


@pytest.mark.parametrize("kind,style", [("ROTATE", "LIMITS"), ("SLIDE", "LIMITS"), ("SLIDE", "BAR")])
def test_the_limits_numbers_sit_at_the_ends_and_only_with_limits(kind, style):
    st = A.Style(slide=style, rotate=style)
    lim = (-0.2, 0.5)
    sh = A.shapes((0, 0, 0), AXES, 1.0, kind, 0.1, lim, st, end_texts=("-10°", "60°"))
    assert [t for _p, t in sh.numbers] == ["-10°", "60°"]
    (plo, _), (phi, _) = sh.numbers
    assert sum((a - b) ** 2 for a, b in zip(plo, phi)) > 0.01          # at the two ends, not on one spot
    assert not A.shapes((0, 0, 0), AXES, 1.0, kind, 0.1, lim, st).numbers      # no texts given: none placed
    assert not A.shapes((0, 0, 0), AXES, 1.0, kind, 0.1, None, st, end_texts=("a", "b")).numbers


def test_the_rotate_numbers_lie_on_the_wedge_edges():
    sh = A.shapes((0, 0, 0), AXES, 1.0, "ROTATE", 0.0, (-0.5, 1.0), A.Style(rotate="LIMITS"), ref=0.3,
                  end_texts=("lo", "hi"))
    (plo, _), (phi, _) = sh.numbers
    assert abs(math.atan2(plo[1], plo[0]) - (0.3 - 0.5)) < 1e-9
    assert abs(math.atan2(phi[1], phi[0]) - (0.3 + 1.0)) < 1e-9
