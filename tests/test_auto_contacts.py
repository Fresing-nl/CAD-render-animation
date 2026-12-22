"""Find joints, part 1 (task 0751): the contacts between parts (``core/auto_contacts.py``) on hand-made shapes.

The shapes are built here as an import stores them: triangles wound outwards, CAD faces (``face_starts``), round faces
with their axis rows (``axes``, ``axis_faces``) and each face's own radius (``axis_radii``). Metres, like Blender.
``test_auto_joints.py`` uses the same makers (``box``, ``tube``, ``place``).
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import auto_contacts as AC


# ------------------------------------------------------------------------------------------------ shape makers (mm in)

class _Mesh:
    def __init__(self):
        self.pts: list = []
        self.tris: list = []
        self.starts: list = [0]
        self.axes: list = []
        self.af: list = []
        self.radii: list = []

    def face(self, tris_pts, axis=None, radius=None):
        """One CAD face from a list of triangles (3 points each, mm, wound outwards)."""
        first = len(self.tris)
        for a, b, c in tris_pts:
            k = len(self.pts)
            self.pts += [a, b, c]
            self.tris.append((k, k + 1, k + 2))
        if axis is not None:
            self.axes.append(list(np.asarray(axis[0], float) / 1000) + list(axis[1]) + [radius / 1000])
            self.af.append((first, len(self.tris) - first, len(self.axes) - 1))
            self.radii.append(radius / 1000)
        self.starts.append(len(self.tris))

    def shape(self) -> AC.Shape:
        return AC.from_blender_like(np.array(self.pts, float) / 1000, self.tris, self.starts,
                                    [v for a in self.axes for v in a] if self.axes else None,
                                    [v for a in self.af for v in a] if self.af else None,
                                    self.radii if self.radii else None)


def box(lo, hi) -> AC.Shape:
    """A block from corner ``lo`` to ``hi`` (mm), six flat faces."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    m = _Mesh()
    P = {(i, j, k): (x1 if i else x0, y1 if j else y0, z1 if k else z0) for i in (0, 1) for j in (0, 1) for k in (0, 1)}

    def quad(a, b, c, d):
        m.face([(P[a], P[b], P[c]), (P[a], P[c], P[d])])
    quad((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))     # bottom, -z
    quad((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))     # top, +z
    quad((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))     # -y
    quad((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))     # +y
    quad((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))     # -x
    quad((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))     # +x
    return m.shape()


def tube(r_out, z0, z1, r_in=0.0, n=32, axis="z", at=(0.0, 0.0), m=None) -> AC.Shape:
    """A round bar (``r_in`` 0) or a tube along ``axis`` from ``z0`` to ``z1`` (mm), centre ``at`` across it: the
    outside one round face, the bore one, flat ends. ``m``: a mesh it is added to (one part of several tubes)."""
    m = m or _Mesh()
    ang = np.linspace(0, 2 * math.pi, n + 1)
    def P(r, a, z):                                  # (across, across, along) turned cyclically: still right-handed
        u, v = at[0] + r * math.cos(a), at[1] + r * math.sin(a)
        return {"z": (u, v, z), "x": (z, u, v), "y": (v, z, u)}[axis]
    o = P(0, 0, z0)
    dd = [0.0, 0.0, 0.0]
    dd["xyz".index(axis)] = 1.0
    side = []
    for k in range(n):
        a, b = ang[k], ang[k + 1]
        side += [(P(r_out, a, z0), P(r_out, b, z0), P(r_out, b, z1)), (P(r_out, a, z0), P(r_out, b, z1),
                                                                       P(r_out, a, z1))]
    m.face(side, (o, dd), r_out)
    if r_in > 0:
        bore = []
        for k in range(n):
            a, b = ang[k], ang[k + 1]
            bore += [(P(r_in, a, z0), P(r_in, b, z1), P(r_in, b, z0)), (P(r_in, a, z0), P(r_in, a, z1),
                                                                        P(r_in, b, z1))]
        m.face(bore, (o, dd), r_in)
    for z, up in ((z0, False), (z1, True)):
        cap = []
        for k in range(n):
            a, b = ang[k], ang[k + 1]
            if r_in > 0:
                t1, t2 = (P(r_in, a, z), P(r_out, a, z), P(r_out, b, z)), (P(r_in, a, z), P(r_out, b, z), P(r_in, b, z))
                cap += [t1, t2] if up else [t1[::-1], t2[::-1]]
            else:
                t = (P(0, 0, z), P(r_out, a, z), P(r_out, b, z))
                cap.append(t if up else t[::-1])
        m.face(cap)
    return m.shape()


def place(shape, key, name="", move=(0.0, 0.0, 0.0), M=None) -> AC.Part:
    """A part of ``shape`` moved by ``move`` (mm) after ``M`` (4 x 4, metres)."""
    W = np.eye(4) if M is None else np.array(M, float)
    W = W.copy()
    T = np.eye(4)
    T[:3, 3] = np.asarray(move, float) / 1000
    return AC.Part(key, name or key, shape, T @ W)


def turn(axis, deg, about=(0.0, 0.0, 0.0)) -> np.ndarray:
    """A turn of ``deg`` about a world axis through ``about`` (mm), 4 x 4 metres."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
    M = np.eye(4)
    M[:3, :3] = R
    c = np.asarray(about, float) / 1000
    M[:3, 3] = c - R @ c
    return M


def kinds(cs):
    return sorted(c.kind for c in cs)


# ------------------------------------------------------------------------------------------------ the faces

def test_a_block_has_six_flat_faces_and_its_volume():
    F = AC.faces_of(box((0, 0, 0), (100, 50, 20)))
    assert len(F.pn) == 6 and len(F.rr) == 0
    assert F.volume == pytest.approx(100 * 50 * 20)
    assert sorted(F.parea.round()) == sorted([5000, 5000, 2000, 2000, 1000, 1000])


def test_a_tube_has_a_shaft_face_and_a_bore_face_with_their_own_radii():
    F = AC.faces_of(tube(40, 0, 100, r_in=20))
    assert sorted(F.rs) == [-1.0, 1.0]
    assert sorted(F.rr) == [20.0, 40.0]                              # own radii, not the line's largest
    assert len(F.pn) == 2                                            # the two flat ends


def test_the_own_radius_is_measured_when_the_list_is_missing():
    s = tube(40, 0, 100, r_in=20, n=64)
    s.axis_radii = None
    s.axes[:, 6] = 0.040                                             # the line's largest radius for both faces
    F = AC.faces_of(s)
    assert sorted(np.round(F.rr, 1)) == [20.0, 40.0]


def test_a_part_without_triangles_or_round_faces_is_no_error():
    empty = AC.Shape(np.zeros((0, 3)), np.zeros((0, 3), np.int64))
    F = AC.faces_of(empty)
    assert len(F.pn) == 0 and len(F.rr) == 0
    assert AC.contacts([place(empty, "a"), place(box((0, 0, 0), (10, 10, 10)), "b")]) == []
    assert AC.contacts([]) == []
    assert AC.contacts([place(box((0, 0, 0), (10, 10, 10)), "alone")]) == []


# ------------------------------------------------------------------------------------------------ contacts

def test_a_block_on_a_plate_is_a_touching_flat_contact():
    parts = [place(box((0, 0, 0), (200, 200, 10)), "plate"), place(box((50, 50, 10), (100, 80, 40)), "block")]
    cs = AC.contacts(parts)
    assert kinds(cs) == ["flat"]
    c = cs[0]
    assert c.touching and c.area == pytest.approx(50 * 30 * 1e-6, rel=0.02)
    assert np.allclose(c.direction, [0, 0, 1])                       # the plate's normal, towards the block
    assert c.point[2] == pytest.approx(0.010)


def test_a_clearance_up_to_the_gap_counts_and_further_does_not():
    plate = box((0, 0, 0), (200, 200, 10))
    near = AC.contacts([place(plate, "p"), place(box((50, 50, 11.5), (100, 80, 40)), "b")])
    far = AC.contacts([place(plate, "p"), place(box((50, 50, 12.5), (100, 80, 40)), "b")])
    assert kinds(near) == ["flat"] and not near[0].touching and near[0].gap == pytest.approx(0.0015)
    assert far == []


def test_a_pin_in_its_eye_is_a_round_contact():
    eye = tube(40, 0, 30, r_in=15.05)
    pin = tube(15, -20, 50)
    cs = AC.contacts([place(eye, "eye"), place(pin, "pin")])
    rc = [c for c in cs if c.kind == "round"]
    assert len(rc) == 1
    c = rc[0]
    assert c.shaft == 1 and c.radius == pytest.approx(0.015) and c.hole_radius == pytest.approx(0.01505)
    assert c.length == pytest.approx(0.030) and np.allclose(np.abs(c.direction), [0, 0, 1])
    assert c.point[2] == pytest.approx(0.015)                        # the middle of the overlap


def test_a_rod_far_smaller_than_its_bore_is_no_contact():
    cs = AC.contacts([place(tube(60, 0, 100, r_in=50), "barrel"), place(tube(20, -50, 150), "rod")])
    assert [c for c in cs if c.kind == "round"] == []


def test_a_roller_on_a_flat_is_a_line_contact():
    floor = box((-200, -100, -20), (200, 100, 0))
    roller = tube(40, -50, 50, r_in=15, axis="y")
    cs = AC.contacts([place(floor, "floor"), place(roller, "roller", move=(0, 0, 40))])
    ln = [c for c in cs if c.kind == "line"]
    assert len(ln) == 1
    c = ln[0]
    assert c.touching and c.shaft == 1 and c.radius == pytest.approx(0.040)
    assert np.allclose(np.abs(c.direction), [0, 1, 0]) and np.allclose(c.normal, [0, 0, 1])
    assert c.length == pytest.approx(0.100, rel=0.1)


def test_a_round_edge_of_a_block_resting_on_a_flat_is_no_roller():
    # a bar with a flat underside and a rounded top: the flat face rests, the round face is far
    floor = box((-200, -100, -20), (200, 100, 0))
    cs = AC.contacts([place(floor, "floor"), place(box((-50, -50, 0), (50, 50, 30)), "block")])
    assert kinds(cs) == ["flat"]


def test_a_pressed_bearing_drawn_a_little_bigger_than_its_bore_touches():
    housing = tube(60, 0, 40, r_in=30)
    pressed = AC.contacts([place(housing, "h"), place(tube(30.04, 0, 40, r_in=20), "bearing")])
    deep = AC.contacts([place(housing, "h"), place(tube(31, 0, 40, r_in=20), "bearing")])
    assert [c.touching for c in pressed if c.kind == "round"] == [True]
    assert [c for c in deep if c.kind == "round"] == []             # more than TOUCH inside: no contact (documented)


def test_a_mirrored_part_keeps_its_faces_outward():
    mirror = np.diag([1.0, 1.0, -1.0, 1.0])                          # z mirrored: the block lies under the plate
    plate = place(box((0, 0, 0), (200, 200, 10)), "plate")
    block = place(box((50, 50, 0), (100, 80, 30)), "block", M=mirror)
    cs = AC.contacts([plate, block])
    assert kinds(cs) == ["flat"] and cs[0].touching
    assert np.allclose(cs[0].direction, [0, 0, -1])                  # the plate's underside, towards the block
    pin = place(tube(15, -20, 50), "pin", M=mirror)
    eye = place(tube(40, -30, 0, r_in=15.05), "eye")
    rc = [c for c in AC.contacts([eye, pin]) if c.kind == "round"]
    assert len(rc) == 1 and rc[0].shaft == 1


def test_copies_share_their_shape_and_are_read_once(monkeypatch):
    calls = []
    real = AC._read_faces
    monkeypatch.setattr(AC, "_read_faces", lambda s: calls.append(1) or real(s))
    block = box((0, 0, 0), (10, 10, 10))
    parts = [place(block, f"b{k}", move=(11 * k, 0, 0)) for k in range(50)]
    AC.contacts(parts)
    assert len(calls) == 1


def test_contacts_do_not_change_when_the_whole_model_turns():
    parts = [place(box((0, 0, 0), (200, 200, 10)), "plate"), place(box((50, 50, 10), (100, 80, 40)), "block"),
             place(tube(40, 10, 40, r_in=15.05), "eye"), place(tube(15, 0, 60), "pin")]
    base = AC.contacts(parts)
    M = turn((1, 2, 3), 37, about=(500, -200, 50))
    M[:3, 3] += [3.0, -7.0, 12.0]                                    # and far away
    turned = AC.contacts([AC.Part(p.key, p.name, p.shape, M @ p.matrix) for p in parts])
    assert [(c.a, c.b, c.kind, c.touching) for c in base] == [(c.a, c.b, c.kind, c.touching) for c in turned]
    for c, t in zip(base, turned):
        assert t.area == pytest.approx(c.area, rel=1e-6)
        assert np.allclose(M[:3, :3] @ c.direction, t.direction, atol=1e-9)


def test_a_coarse_and_a_fine_mesh_give_the_same_contacts():
    def kinds_of(n):
        parts = [place(tube(40, 0, 30, r_in=15.05, n=n), "eye"), place(tube(15, -20, 50, n=n), "pin"),
                 place(box((-100, -100, -10), (100, 100, 0)), "plate")]
        return [(c.a, c.b, c.kind, c.touching) for c in AC.contacts(parts)]
    assert kinds_of(12) == kinds_of(96)


def test_from_blender_like_reads_flat_lists():
    s = tube(40, 0, 100, r_in=20)
    flat = AC.from_blender_like(s.points.ravel().tolist(), s.tris.ravel().tolist(), s.face_starts.tolist(),
                                s.axes.ravel().tolist(), s.axis_faces.ravel().tolist(), s.axis_radii.tolist())
    assert sorted(AC.faces_of(flat).rr) == sorted(AC.faces_of(s).rr)


def test_only_pairs_with_a_chosen_part_are_read():
    parts = [place(box((0, 0, 0), (10, 10, 10)), f"b{k}", move=(10 * k, 0, 0)) for k in range(5)]
    every = AC.contacts(parts)
    some = AC.contacts(parts, chosen=[0])
    assert len(every) == 4 and [(c.a, c.b) for c in some] == [(0, 1)]


def test_near_pairs_finds_each_pair_once():
    rng = np.random.default_rng(751)
    lo = rng.random((300, 3)) * 1000
    hi = lo + rng.random((300, 3)) * 40
    got = AC.near_pairs(lo, hi, 10.0)
    want = sorted((i, j) for i in range(300) for j in range(i + 1, 300)
                  if np.all((lo[j] <= hi[i] + 10) & (hi[j] >= lo[i] - 10)))
    assert got == want


def test_inside_matches_a_plain_barycentric_test():
    rng = np.random.default_rng(7)
    tri = rng.random((40, 3, 2)) * 100
    tri[5] = [[0, 0], [10, 0], [20, 0]]                              # no area: never holds a point
    pts = rng.random((3000, 2)) * 110 - 5
    got = AC._inside(pts, AC._edges(tri))
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    v0, v1 = b - a, c - a
    den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
    w = pts[:, None] - a[None]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = (w[..., 0] * v1[:, 1] - w[..., 1] * v1[:, 0]) / den
        v = (v0[:, 0] * w[..., 1] - v0[:, 1] * w[..., 0]) / den
        want = np.any((u >= 0) & (v >= 0) & (u + v <= 1) & (np.abs(den) > 1e-9), axis=1)
    assert (got == want).mean() > 0.999 and got.sum() > 100           # a point on an edge may go either way


# ------------------------------------------------------------------------------------------------ where the model stands (task 0835i)

def _f32(M):
    return np.asarray(M, np.float32).astype(np.float64)


def test_the_gap_is_measured_at_the_faces_not_at_the_worlds_origin():
    """Two faces a hair out of parallel (0.5°: they count as parallel): the gap is the same at 0, 10 and 5,000 m."""
    def gap(at):
        lean = turn((1, 0, 0), 0.5, about=(50, 50, 11))
        parts = [place(box((0, 0, 0), (100, 100, 10)), "a", move=at),
                 place(box((0, 0, 11), (100, 100, 20)), "b", M=place(box((0, 0, 0), (1, 1, 1)), "m", move=at).matrix @ lean)]
        c, = AC.contacts(parts)
        assert c.kind == "flat" and not c.touching
        return c.gap * 1000
    here = gap((0, 0, 0))
    assert here == pytest.approx(1.0, abs=0.05)
    for at in ((10_000, 6_600, 0), (0, 10_000, 0), (5_000_000, 0, 0), (0, 5_000_000, 100_000)):
        assert gap(at) == pytest.approx(here, abs=1e-3), at


@pytest.mark.parametrize("gap, alone", [(1.99, True), (2.0, False), (2.01, False)])
def test_a_gap_drawn_exactly_at_the_limit_is_judged_alike_everywhere(gap, alone):
    """A 2.0 mm gap: alone it holds nothing, whatever the rounding of the places says."""
    for k in range(24):
        M = turn((0, 0, 1), 15 * k)
        M[:3, 3] = (0.37 * k, -0.71 * k, 0.13 * k)
        parts = [place(box((0, 0, 0), (100, 60, 10)), "a", M=_f32(M)),
                 place(box((0, 0, 10 + gap), (100, 60, 30)), "b", M=_f32(M))]
        assert (len(AC.contacts(parts)) == 1) == alone, k


def test_beside_a_shaft_in_its_bore_a_gap_at_the_limit_holds_it_along_its_axis():
    for k in range(24):
        M = turn((1, 2, 3), 15 * k)
        M[:3, 3] = (0.37 * k, -0.71 * k, 0.13 * k)
        parts = [place(tube(20, 0, 30, r_in=10), "eye", M=_f32(M)), place(tube(9.9, -20, 50), "pin", M=_f32(M)),
                 place(tube(20, 32, 40, r_in=9.9), "ring", M=_f32(M))]
        got = AC.contacts(parts)
        assert kinds([c for c in got if {c.a, c.b} == {0, 1}]) == ["round"], k
        assert not [c for c in got if {c.a, c.b} == {0, 2}], k                    # (alone)
        m = _Mesh()                                                                 # (the ring is the pin's own collar)
        tube(9.9, -20, 50, m=m)
        both = AC.contacts([parts[0], place(tube(20, 32, 40, r_in=9.9, m=m), "pin", M=_f32(M))])
        assert kinds(both) == ["flat", "round"], k
