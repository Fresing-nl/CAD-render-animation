"""1006c – the travelling cut, including the point swept round a turn on the spot."""
import math

import numpy as np

from fresing_render.core import ground_cut as G


def route(rng, legs, parallel):
    """The tool trails the machine. It swings out while the machine turns without moving."""
    here, turn = np.zeros(2), rng.uniform(-math.pi, math.pi)
    reach = rng.uniform(0.5, 5.2)
    points = []
    for leg in range(legs):
        if leg:
            angle = math.pi / 2 if parallel else rng.uniform(-2.95, 2.95)
            for a in np.linspace(turn, turn + angle, rng.integers(2, 15)):
                points.append(here - reach * np.array([math.cos(a), math.sin(a)]))
            turn += angle
        distance = rng.uniform(0.2, 1.0) if parallel and leg % 2 else rng.uniform(6, 70)
        way = np.array([math.cos(turn), math.sin(turn)])
        for d in np.linspace(0, distance, rng.integers(5, 40)):
            points.append(here + (d - reach) * way)
        here += distance * way
    return np.array(points)


def test_opening_over_every_leg():
    rng = np.random.default_rng(1006)
    for i in range(200):
        path = route(rng, 1 + i % 6, i % 4 < 2)
        line = G.way(path).stretched(16.7, 16.7)
        # Clip each edge to the actual 12 m window and measure to the remaining
        # segments. An infinite tangent to a missing leg must not count.
        at = line.to_su(path)[:, 0]
        lo = np.maximum(line.s[:-1], at[:, None] - 11.3)
        hi = np.minimum(line.s[1:], at[:, None] + 0.7)
        delta = path[:, None] - line.points[:-1]
        along = line.s[:-1] + (delta * line.dir).sum(2)
        q = delta - (np.clip(along, lo, hi) - line.s[:-1])[..., None] * line.dir
        gap = np.where(hi >= lo, np.linalg.norm(q, axis=2), np.inf).min(1)
        assert gap.max() < G.MARGIN, (i, gap.argmax(), gap.max())


def test_return_beside_an_earlier_leg():
    # A short cross piece, much shorter than the ordinary sampling step.
    line = G.way([(0, 0), (12, 0), (12, 0.25), (0, 0.25)])
    assert np.allclose(line.points[-1], (0, 0.25))
    assert line.length >= 24


def test_nearest_piece_unchanged_including_ties():
    """Compare with the original vector sum, including pieces meeting at an endpoint."""
    rng = np.random.default_rng(925)
    path = route(rng, 6, True)
    line = G.way(path)
    xy = np.concatenate([path, line.points, rng.uniform(-60, 60, (2200, 2))])
    q = xy[:, None] - line.points[:-1]
    t = np.clip((q * line.dir).sum(-1), 0.0, line.long)
    nearest = np.argmin(((q - t[..., None] * line.dir) ** 2).sum(-1), 1)
    np.testing.assert_array_equal(line.piece(xy), nearest)

    # Stations of all vertices of a tool, as calculated before reusing the
    # distance arrays. Compare the numbers themselves, including at ties.
    mid = 0.5 * (xy.min(0) + xy.max(0))
    k = line.near(mid, float(np.hypot(*(xy - mid).T).max()))
    a = (xy - mid) @ line.dir[k].T - ((line.points[k] - mid) * line.dir[k]).sum(1)
    b = (xy - mid) @ line.left[k].T - ((line.points[k] - mid) * line.left[k]).sum(1)
    past = a - np.clip(a, 0.0, line.long[k])
    n = np.argmin(past * past + b * b, 1)
    np.testing.assert_array_equal(line.along(xy), line.s[k[n]] + a[np.arange(len(xy)), n])


def test_a_swing_is_not_a_new_leg_even_beside_a_turn():
    path = [(0, 0), (-1, 0), (12, 0), (12, 8), (12, 7)]
    np.testing.assert_allclose(G.way(path).points, [(-1, 0), (12, 0), (12, 8)])


def test_evaluated_opening_at_every_picture():
    """Blender's nearest edge and end stations, including the float rounding of the drawn line."""
    import pytest
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import ground_cut as C, ground_cut_draw as D

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    window = C.part(scene, C.WINDOW)
    window.location.x = 1.0
    tool = bpy.data.objects.new("Tool", None)
    scene.collection.objects.link(tool)
    ob = C.part(scene, C.LINE)
    C._mod(ob, D.now_group(), {"Follow": tool, "Tool": tool, "Has Tool": True, "Window": window,
                               "Travels": True, "Ahead": -5.3, "Length": 12.0, "Back": -G.MARGIN, "Front": 4.0})
    rng = np.random.default_rng(1006)
    for i in range(200):
        path = route(rng, 1 + i % 6, i % 4 < 2)
        line = G.way(path).stretched(16.7, 16.7)
        at = G.stations(line)
        side, most = G.fan(line, at, 4.0)
        rows = dict(gc_top=0 * at, gc_low=0 * at - 1, gc_bot=0 * at - 2, gc_bench=0 * at - 1,
                    gc_side_x=side[:, 0], gc_side_y=side[:, 1], gc_most=most)
        D.line_mesh(ob.data, line, at, rows, [-1.0, 1.0], np.zeros((len(at), 2)),
                    dict(back=-G.MARGIN, front=4.0, bench=0.3, away=0.0))
        for j, point in enumerate(path):
            tool.location = (*point, -1.0)
            me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            n = dict(zip(D.NUMS, (a.value for a in me.attributes["gc_num"].data)))
            assert n["s0"] < n["tool"] < n["s1"], (i, j)
            assert np.linalg.norm(point - line.at(n["tool"])[0]) < G.MARGIN, (i, j)


def test_warning_starts_at_the_first_missed_picture():
    import pytest
    pytest.importorskip("bpy")
    from fresing_render.blender import ground_cut as C

    p = C.Plan()
    p.first = 41
    p.travel = np.array([0, 0, 0.8, -12]), np.array([0, 0, 0, 0])
    warning, = C._outside(p, -5.3, 12, -0.5, 1)
    assert "frame 43" in warning and "Ahead" in warning
    p.travel = np.zeros(3), np.array([0, -0.6, 1.1])
    warning, = C._outside(p, -5.3, 12, -0.5, 1)
    assert "frame 42" in warning and "In front" in warning
