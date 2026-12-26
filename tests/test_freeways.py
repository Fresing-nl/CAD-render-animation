"""Task 0480i: the realistic take-apart's free ways, order and windows (``core/freeways.py``) on invented shapes, the
helper processes (``core/freeways_pool.py``), and the Realistic kind of an exploded view in Blender."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

from fresing_render.core import freeways as F

MM = 1e-3


# ---------------------------------------------------------------------------
# invented shapes (closed meshes, metres)
# ---------------------------------------------------------------------------

def box(lo, hi):
    lo, hi = np.asarray(lo, float) * MM, np.asarray(hi, float) * MM
    p = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    t = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6),
         (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return p, np.array(t)


def join(*meshes):
    pts, tris, off = [], [], 0
    for p, t in meshes:
        pts.append(p)
        tris.append(np.asarray(t) + off)
        off += len(p)
    return np.concatenate(pts), np.concatenate(tris)


def revolve(profile, n=24, centre=(0, 0, 0), phase=0.0):
    """A solid of revolution about z: ``profile`` = closed loop of (r, z) in mm."""
    c = np.asarray(centre, float) * MM
    prof = [(r * MM, z * MM) for r, z in profile]
    pts, tris = [], []
    m = len(prof)
    for k in range(n):
        a = 2 * math.pi * k / n + phase
        for r, z in prof:
            pts.append(c + (r * math.cos(a), r * math.sin(a), z))
    for k in range(n):
        k2 = (k + 1) % n
        for i in range(m):
            i2 = (i + 1) % m
            a, b, cc, d = k * m + i, k * m + i2, k2 * m + i2, k2 * m + i
            tris += [(a, b, cc), (a, cc, d)]
    return np.array(pts), np.array(tris)


def cylinder(r, z0, z1, n=24, centre=(0, 0, 0), phase=0.0):
    return revolve([(0, z0), (r, z0), (r, z1), (0, z1)], n, centre, phase)


def bolt(x, y, z0, length, r=4.0, head_r=6.5, head_h=8.0):
    """A socket cap screw standing on z0, head up."""
    return revolve([(0, z0), (r, z0), (r, z0 + length), (head_r, z0 + length), (head_r, z0 + length + head_h),
                    (0, z0 + length + head_h)], 16, centre=(x, y, 0))


def piece(uid, mesh, axis=None, fastener=False, keep=False):
    ax = None if axis is None else (np.asarray(axis[0], float) * MM, np.asarray(axis[1], float))
    return F.Piece(uid, mesh[0], mesh[1], axis=ax, fastener=fastener, keep=keep, name=uid)


def plate_with_holes(lo, hi, holes, half):
    """A plate (mm) with square holes of ``half`` (mm) round each (x, y) of ``holes``, made of boxes."""
    xs = sorted({lo[0], hi[0]} | {h[0] - half for h in holes} | {h[0] + half for h in holes})
    ys = sorted({lo[1], hi[1]} | {h[1] - half for h in holes} | {h[1] + half for h in holes})
    out = []
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if any(abs(cx - h[0]) < half and abs(cy - h[1]) < half for h in holes):
                continue
            out.append(box((x0, y0, lo[2]), (x1, y1, hi[2])))
    return join(*out)


def by_uid(res):
    return res.by_uid()


# ---------------------------------------------------------------------------
# the rays
# ---------------------------------------------------------------------------

def test_a_cover_lying_on_a_block_is_not_stopped_by_it_but_cannot_go_down():
    m = F.Model([piece("block", box((0, 0, 0), (100, 100, 50))), piece("cover", box((10, 10, 50), (90, 90, 60)))])
    up = F.Way(np.array([0.0, 0.0, 1.0]), "+Z")
    down = F.Way(np.array([0.0, 0.0, -1.0]), "-Z")
    side = F.Way(np.array([1.0, 0.0, 0.0]), "+X")
    assert not m.blocks(1, up, 0)
    assert m.blocks(1, down, 0)
    assert not m.blocks(1, side, 0)          # sliding along the face it lies on


def test_a_small_peg_in_the_way_of_a_big_plate_is_found_by_the_rays_back():
    plate = box((0, 0, 0), (200, 200, 5))
    peg = box((99, 99, 30), (101, 101, 40))
    m = F.Model([piece("plate", plate), piece("peg", peg)])
    assert m.blocks(0, F.Way(np.array([0.0, 0.0, 1.0]), "+Z"), 1)
    assert not m.blocks(0, F.Way(np.array([0.0, 0.0, -1.0]), "-Z"), 1)


def test_crossing_bars_block_each_other():
    """Two bars across each other: no corner of one lies over the other (the samples along the faces find it)."""
    a = box((0, 45, 0), (100, 55, 10))
    b = box((45, 0, 30), (55, 100, 40))
    m = F.Model([piece("a", a), piece("b", b)])
    assert m.blocks(0, F.Way(np.array([0.0, 0.0, 1.0]), "+Z"), 1)


def test_a_shaft_in_a_bore_drawn_with_other_facets_slides_out():
    """The bore drawn with 24 facets, the shaft with 16 at the same radius: the shaft's points stand outside the bore's
    polygon between its corners. Drawn a little inside along their faces they slide out."""
    housing = revolve([(0, 0), (60, 0), (60, 80), (25, 80), (25, 10), (0, 10)], 24)
    shaft = cylinder(25, 10, 150, n=16, phase=0.1)
    m = F.Model([piece("housing", housing), piece("shaft", shaft, axis=((0, 0, 0), (0, 0, 1)))])
    assert not m.blocks(1, F.Way(np.array([0.0, 0.0, 1.0]), "+Z"), 0)
    assert m.blocks(1, F.Way(np.array([0.0, 0.0, -1.0]), "-Z"), 0)
    assert m.blocks(1, F.Way(np.array([1.0, 0.0, 0.0]), "+X"), 0)


# ---------------------------------------------------------------------------
# the order
# ---------------------------------------------------------------------------

def test_a_shaft_in_a_housing_leaves_along_its_axis_the_housing_stays():
    housing = revolve([(0, 0), (60, 0), (60, 80), (25, 80), (25, 10), (0, 10)], 24)
    shaft = cylinder(25, 10, 150, n=24)
    res = F.solve([piece("housing", housing), piece("shaft", shaft, axis=((0, 0, 0), (0, 0, 1)))])
    a = by_uid(res)
    assert a["housing"].status == "base"
    s = a["shaft"]
    assert s.status == "out" and s.text == "along its round axis"
    assert np.allclose(s.u, (0, 0, 1))
    # far enough: its back end (z 10 mm) past the housing's top (80 mm)
    assert s.distance * 1000 > 70.0
    assert s.window == (0.0, 1.0)


def _bolted_cover():
    housing = box((0, 0, 0), (200, 200, 100))
    holes = [(30, 30), (170, 30), (30, 170), (170, 170)]
    cover = plate_with_holes((0, 0, 100), (200, 200, 112), holes, half=5.0)
    pieces = [piece("housing", housing), piece("cover", cover)]
    for k, (x, y) in enumerate(holes):
        # the thread drawn into the housing (no hole in it): only the head is tested ahead
        pieces.append(piece(f"ISO 4762 M8x30 #{k}", bolt(x, y, 82, 30), axis=((x, y, 0), (0, 0, 1)), fastener=True))
    return pieces


def test_a_cover_held_by_bolts_the_bolts_go_first_then_the_cover():
    res = F.solve(_bolted_cover())
    a = by_uid(res)
    assert res.rounds == 2
    for k in range(4):
        b = a[f"ISO 4762 M8x30 #{k}"]
        assert b.status == "out" and b.round == 0 and b.text == "head first along its axis"
        assert np.allclose(b.u, (0, 0, 1))
        assert b.window == (0.0, 0.5)
    c = a["cover"]
    assert c.status == "out" and c.round == 1 and np.allclose(c.u, (0, 0, 1)) and c.window == (0.5, 1.0)
    # the bolts end above where the cover ends (they left first along the same way: stacked beyond it)
    for k in range(4):
        b = a[f"ISO 4762 M8x30 #{k}"]
        assert 0.082 + b.distance > 0.112 + c.distance


def test_the_cover_cannot_leave_while_a_bolt_holds_it():
    pieces = _bolted_cover()
    pieces[2].keep = True                    # one bolt kept in place
    res = F.solve(pieces)
    a = by_uid(res)
    assert a["ISO 4762 M8x30 #0"].status == "keep"
    c = a["cover"]
    assert c.status == "stays"
    assert "ISO 4762 M8x30 #0" in c.blocked_by
    assert res.counts()["stays"] == 1


def test_a_part_shut_in_a_closed_box_stays_in_words():
    shell = join(box((0, 0, 0), (100, 100, 5)), box((0, 0, 95), (100, 100, 100)), box((0, 0, 5), (5, 100, 95)),
                 box((95, 0, 5), (100, 100, 95)), box((5, 0, 5), (95, 5, 95)), box((5, 95, 5), (95, 100, 95)))
    ball = box((40, 40, 40), (60, 60, 60))
    lid_free = box((300, 0, 0), (320, 20, 20))
    res = F.solve([piece("shell", shell), piece("inside", ball), piece("free", lid_free)])
    a = by_uid(res)
    assert a["shell"].status == "base"
    assert a["inside"].status == "stays" and a["inside"].blocked_by == ["shell"]
    assert a["free"].status == "out"


def test_a_part_far_inside_a_long_closed_box_leaves_a_short_way_only():
    """Nothing has a way out to the end (a nut on a long straight pipe line meets the next flange metres on): the
    pieces left try a short way – free here along the box, not across it – and go that far at most."""
    shell = join(box((0, 0, 0), (2000, 40, 5)), box((0, 0, 35), (2000, 40, 40)), box((0, 0, 5), (5, 40, 35)),
                 box((1995, 0, 5), (2000, 40, 35)), box((5, 0, 5), (1995, 5, 35)), box((5, 35, 5), (1995, 40, 35)))
    nut = box((990, 10, 10), (1010, 30, 30))
    res = F.solve([piece("shell", shell), piece("nut", nut)])
    a = by_uid(res)["nut"]
    assert a.status == "out" and a.short and a.text.endswith(", a short way")
    assert abs(abs(float(a.u[0])) - 1.0) < 1e-9                  # along the box: across it the walls are 5 mm off
    m = F.Model([piece("shell", shell), piece("nut", nut)])
    assert 0 < a.distance <= m.reach(1, a.u) + 1e-9 < 0.2         # never into the far end wall (~1 m on)
    # with nothing round it, the same piece is not a short way
    assert not by_uid(F.solve([piece("nut", nut), piece("far", box((5000, 0, 0), (5100, 100, 100)))]))["nut"].short


def test_a_cover_on_a_slanted_face_leaves_square_to_it():
    """A plate lying on a 30° slope with a wall at its foot: it leaves square to its big face."""
    ang = math.radians(30)
    rot = np.array([[math.cos(ang), 0, math.sin(ang)], [0, 1, 0], [-math.sin(ang), 0, math.cos(ang)]])
    p, t = box((-50, -50, 0), (50, 50, 8))
    plate = (p @ rot.T, t)
    p2, t2 = box((-300, -300, -300), (300, 300, 0))
    base = (p2 @ rot.T, t2)
    # walls all round on the slope so no world axis is free (they rise with the slope's normal)
    walls = [box((-70, -70, 0), (-52, 70, 60)), box((52, -70, 0), (70, 70, 60)), box((-52, -70, 0), (52, -52, 60)),
             box((-52, 52, 0), (52, 70, 60))]
    walls = [(w[0] @ rot.T, w[1]) for w in walls]
    res = F.solve([F.Piece("base", *base), F.Piece("plate", *plate), F.Piece("walls", *join(*walls), keep=True)])
    a = by_uid(res)
    n = rot @ np.array([0, 0, 1.0])
    assert a["plate"].status == "out"
    assert float(a["plate"].u @ n) > 0.999
    assert a["plate"].text == "away from its face"


def test_windows_and_the_slider():
    assert F.round_windows(4) == [(0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0)]
    assert F.window_at((0.25, 0.5), 0.0) == 0.0
    assert F.window_at((0.25, 0.5), 0.375) == pytest.approx(0.5)
    assert F.window_at((0.25, 0.5), 0.9) == 1.0
    assert F.window_at(None, 0.3) == 0.3


def test_the_same_answer_in_shards():
    """The rounds worked in several shards (as helpers get them) give the same answer as one."""
    pieces = _bolted_cover()

    class Shards:
        n = 3
        stats = {"helpers": 0}

        def share(self, name, obj):
            self.shared = {name: obj}

        def run(self, fn, jobs, local, progress=lambda f: f):
            out = []
            for job in jobs:
                gen = F.run_job(self.shared, job)    # as a helper: the pieces sent, a model of its own
                while True:
                    try:
                        next(gen)
                    except StopIteration as stop:
                        out.append(stop.value)
                        break
            yield progress(1.0)
            return out

    gen = F.solve_steps(pieces, pool=Shards(), shards=3)
    while True:
        try:
            next(gen)
        except StopIteration as stop:
            res = stop.value
            break
    one = F.solve(_bolted_cover())
    for a, b in zip(res.answers, one.answers):
        assert (a.uid, a.status, a.round) == (b.uid, b.status, b.round)
        assert a.distance == pytest.approx(b.distance)


def test_another_spread_changes_only_the_distances():
    one = F.solve(_bolted_cover(), spread=1.0)
    two = F.respread(one, 2.0)
    for a, b in zip(one.answers, two.answers):
        assert (a.status, a.round, a.window) == (b.status, b.round, b.window)
        if a.status == "out":
            assert b.distance > a.distance
    zero = F.respread(one, 0.0)
    c = zero.by_uid()["cover"]
    assert c.distance == pytest.approx(0.0, abs=1e-9)       # nothing still in place across its way: no gap needed
