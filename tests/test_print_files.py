"""Task 1006d. Check the actual triangles a slicer receives."""
import manifold3d as mf
import numpy as np
import pytest

from print_jobs import closed
from fresing_render.core import print_files as pf, print_model as pm


def wedge(n=0):
    """Tetrahedron. One side uses a single edge, the next uses n+1 segments.
    A fan of flat triangles joins the two, shortest first (the difficult order)."""
    V = [(0, 0, 0), (10, 0, 0), (0, 6, 0), (0, 0, 4)]
    V.extend((10 * i / (n + 1), 0, 0) for i in range(1, n + 1))
    line = [0, *range(4, n + 4), 1]
    T = [(0, 2, 1), (0, 3, 2), (1, 2, 3)]
    T.extend((a, b, 3) for a, b in zip(line, line[1:]))
    T.extend((0, b, a) for a, b in zip(line[1:], line[2:]))
    return np.array(V, float), np.array(T)


def test_read_back_flat_with_three_distinct_corners(tmp_path, monkeypatch):
    V, T = wedge(1)
    assert closed(V, T)
    assert not pf.sound(V, T)
    # Simulate a repair that missed one, through the actual plate check.
    monkeypatch.setattr(pf, "tidy", lambda v, t: (v, t))
    plate = [("Slide", V, T, (1, 0, 0))]
    path = str(tmp_path / "plate.3mf")
    pf.write_3mf(path, plate)
    assert pm._back_3mf(path, path, plate, None) == [("Slide", "3MF", "1 flat triangle")]
    path = str(tmp_path / "slide.stl")
    pf.write_stl(path, V, T)
    assert pf.check(*pf.read_stl(path), (10, 6, 4), 40) == "1 flat triangle"


def test_long_chain_in_both_formats(tmp_path):
    V, T = wedge(63)
    assert closed(V, T)
    for W, q in round_trip(tmp_path, V, T):
        assert closed(W, q)
        assert np.all(pf._areas(W, q) > pf.FLAT)
        assert pf.volume(W, q) == pytest.approx(40)
        assert len(q) == len(T)


def round_trip(folder, V, T):
    a, b = str(folder / "part.stl"), str(folder / "part.3mf")
    pf.write_stl(a, V, T)
    pf.write_3mf(b, [("Part", V, T, (1, 0, 0))])
    return pf.read_stl(a), pf.read_3mf(b)[0][1:3]


def test_shells_and_edges():
    V, T = wedge()
    assert not pf.sound(V, T[:-1])
    assert pf.check(V, T[:-1], (10, 6, 4), 40)
    assert pf.check(V, np.vstack([T, T[0]]), (10, 6, 4), 40)
    turned = T.copy()
    turned[0] = turned[0, ::-1]
    assert pf.check(V, turned, (10, 6, 4), pf.volume(V, turned))
    for other, faces in [(V * .1 + .2, T), (V * .5 + 12, T[:, ::-1]), (V * [1, -1, -1], T)]:
        W, q = np.vstack([V, other]), np.vstack([T, faces + 4])
        assert pf.check(W, q, np.ptp(W, axis=0), pf.volume(W, q))


def test_two_plate_objects_meet_after_rounding(tmp_path):
    V, T = wedge()
    path = str(tmp_path / "bed.3mf")
    pf.write_3mf(path, [("Arm", V, T, (1, 0, 0)), ("Foot", V * [1, -1, -1] - [0, .00001, 0], T, (0, 1, 0))])
    with pytest.raises(ValueError, match="Arm.*Foot"):
        pf.read_3mf(path)


def test_random_prints_with_independent_reader(tmp_path):
    """Run with trimesh, lxml and networkx installed. No mesh repair by the reader."""
    import manifold3d as mf
    from fresing_render.core.print_solid import as_mesh
    trimesh = pytest.importorskip("trimesh")
    pytest.importorskip("lxml")
    pytest.importorskip("networkx")
    rng = np.random.default_rng(1006)
    for i in range(300):
        if i % 3 == 0:
            V, T = wedge(int(rng.integers(2, 50)))
            V *= rng.uniform(50, 200, 3)
        else:
            body = mf.Manifold.hull_points(rng.uniform(-500, 500, (int(rng.integers(20, 80)), 3)))
            if i % 3 == 1:
                body -= mf.Manifold.cylinder(1200, rng.uniform(20, 150), circular_segments=16, center=True)
            V, T = as_mesh(body)
        for scale in (10, 25, 50, 100, 150):
            points = (V - V.min(0)) / scale
            expected = pf.volume(points, T)
            for W, q in round_trip(tmp_path, points, T):
                assert pf.check(W, q, np.ptp(points, axis=0), expected) == "", (i, scale)
            stl = trimesh.load_mesh(tmp_path / "part.stl", process=False)
            stl.merge_vertices()  # STL has no indices
            plate = trimesh.load_scene(tmp_path / "part.3mf", process=False)
            piece, = plate.geometry.values()
            for mesh in (stl, piece):
                assert mesh.is_watertight and mesh.is_winding_consistent, (i, scale)
                assert np.all(mesh.area_faces > 0), (i, scale)
                assert mesh.volume == pytest.approx(expected, rel=.001), (i, scale)


def test_3mf_keeps_a_narrow_gap_when_rounding_would_join_edges(tmp_path):
    V, T = wedge()
    W = np.vstack([V, V * [1, -1, -1] - [0, .000003, 0]])
    q = np.vstack([T, T + len(V)])
    path = str(tmp_path / "gap.3mf")
    pf.write_3mf(path, [("Belt", W, q, (1, 0, 0))])
    _, points, faces, _ = pf.read_3mf(path)[0]
    assert closed(points, faces)
    assert pf.check(points, faces, np.ptp(W, axis=0), 80) == ""


def test_packing_reserves_space_even_when_the_centre_is_free():
    from test_print_pieces import box, pp
    pieces = [pp.Piece("Block", box((0, 0, 0), size), 0) for size in [(100, 50, 20), (20, 20, 80)]]
    bed = pp.Bed((300, 300, 300))
    assert pp.pack(pieces, bed) == 1
    a, b = [pp.moved(p.solid, p.turn) for p in pieces]
    assert a.min_gap(b, 10) >= bed.apart


@pytest.mark.parametrize("far", (1.0, 1e-5))
def test_two_flat_triangles_back_to_back_leave_no_flat_one(far):
    """Task 1010: an edge with a lens of two flat triangles on it (GitHub's machine wrote "2 flat triangles", an eye of a track
    set), as long as the edge or in a knot of a few nanometres."""
    V = [[x, y, z] for x in (0.0, 10.0) for y in (0.0, 10.0) for z in (0.0, 10.0)]
    T = np.asarray(mf.Manifold.cube((10, 10, 10)).to_mesh().tri_verts).tolist()
    V = np.asarray(mf.Manifold.cube((10, 10, 10)).to_mesh().vert_properties)[:, :3].astype(float).tolist()
    a, b, c = T[0]
    n = next(i for i, t in enumerate(T) if i and any((t[k], t[(k + 1) % 3]) == (b, a) for k in range(3)))
    d = next(v for v in T[n] if v not in (a, b))
    A, B = np.array(V[a]), np.array(V[b])
    V += [(A + s * far * (B - A)).tolist() for s in (0.25, 0.5, 1.0)]
    p, r, e = 8, 9, 10
    rest = [t for i, t in enumerate(T) if i not in (0, n)]
    if far == 1.0:
        lens = [(a, p, c), (p, b, c), (b, r, d), (r, a, d), (a, r, b), (a, b, p)]
    else:                                                       # the lens reaches from a to e, the rest of the edge is real
        lens = [(a, p, c), (p, e, c), (e, b, c), (b, e, d), (e, r, d), (r, a, d), (a, r, e), (a, e, p)]
    T2 = np.array(rest + lens)
    V2 = np.array(V)
    V2 = np.delete(V2, e, 0) if far == 1.0 else V2
    assert closed(V2, T2)
    X, q = pf.tidy(V2.astype(np.float32), T2)
    assert closed(X, q) and np.all(pf._areas(X, q) > pf.FLAT)
    assert abs(pf.volume(X, q) - 1000.0) < 0.01
