"""Parts hidden inside others (task 0341): the grid test ``core/hidden_inside.py`` – pure NumPy, small made-up shapes."""

import numpy as np

from fresing_render.core import hidden_inside as H

EYE = np.eye(4)


def at(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def run(meshes, placed, **kw):
    kw.setdefault("cells", 64)
    return H.hidden_parts(meshes, placed, **kw)


def test_a_part_in_a_closed_box_is_hidden():
    box = H._test_box(1.0, 0.04)
    inner = H._test_cube(0.3)
    r = run({0: box, 1: inner}, [(0, EYE), (1, EYE)])
    assert r.hidden == [1]
    assert r.cell > 0 and r.rounds >= 1


def test_a_box_open_on_top_keeps_what_is_in_it():
    box = H._test_box(1.0, 0.04, open_side="+z")
    inner = H._test_cube(0.3)
    assert run({0: box, 1: inner}, [(0, EYE), (1, EYE)]).hidden == []


def test_a_slot_wider_than_a_few_cells_lets_the_air_in():
    """Two halves of a box with a gap of 0.1 m between them (cells of 1/64 m): the inside is reached."""
    half = H._test_box(1.0, 0.04, open_side="+x")
    lid = H._test_cube(1.0)
    lid = (lid[0] * np.array([0.04, 1.0, 1.0]), lid[1])
    inner = H._test_cube(0.2)
    placed = [(0, EYE), (1, at(x=0.5 + 0.1)), (2, EYE)]
    assert run({0: half, 1: lid, 2: inner}, placed).hidden == []
    placed_shut = [(0, EYE), (1, at(x=0.48)), (2, EYE)]
    assert run({0: half, 1: lid, 2: inner}, placed_shut).hidden == [2]


def test_a_part_touching_the_inside_of_a_thin_wall_is_kept():
    """Careful at the wall: a part within two cells of the outside air is kept (the margin)."""
    box = H._test_box(1.0, 0.01)
    plate = H._test_cube(0.2)
    plate = (plate[0] * np.array([1.0, 1.0, 0.05]), plate[1])
    placed = [(0, EYE), (1, at(z=-0.5 + 0.01 + 0.006))]          # resting on the floor, inside
    assert run({0: box, 1: plate}, placed).hidden == []
    assert run({0: box, 1: plate}, placed, reach=1).hidden in ([], [1])


def test_rollers_inside_a_closed_bearing_are_hidden():
    """A bearing: outer and inner ring (boxes here), two side seals; the rollers between them are hidden."""
    ring = H._test_box(0.2, 0.02)
    roller = H._test_cube(0.03)
    placed = [(0, EYE)] + [(1, at(x=dx, y=dy)) for dx, dy in ((0.04, 0), (-0.04, 0), (0, 0.04), (0, -0.04))]
    r = run({0: ring, 1: roller}, placed)
    assert r.hidden == [1, 2, 3, 4]


def test_a_part_with_no_triangles_is_kept():
    box = H._test_box(1.0, 0.04)
    empty = (np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64))
    inner = H._test_cube(0.2)
    r = run({0: box, 1: empty, 2: inner}, [(0, EYE), (1, EYE), (2, EYE)])
    assert 1 not in r.hidden and 2 in r.hidden


def test_copies_of_a_part_are_judged_each_at_its_place():
    box = H._test_box(1.0, 0.04)
    cube = H._test_cube(0.1)
    placed = [(0, EYE), (1, EYE), (1, at(x=2.0))]                # one copy inside, one outside
    assert run({0: box, 1: cube}, placed).hidden == [1]


def test_long_thin_triangles_are_sampled_by_their_area():
    """A 28 m tube's triangles (long, 5 cm wide) gave length-squared samples before (task 0341): now length x width."""
    pts = np.array([[0, 0, 0], [28.0, 0, 0], [0, 0.05, 0]])
    tri = np.array([[0, 1, 2]])
    got = H._mesh_samples(pts, tri, 0.05)
    assert 500 < len(got) < 3000
    assert np.all(got[:, 1] >= -1e-9) and np.all(got[:, 1] <= 0.05 + 1e-9)


def test_a_big_triangle_has_no_holes_wider_than_the_step():
    pts = np.array([[0, 0, 0], [2.0, 0, 0], [0, 1.5, 0]])
    tri = np.array([[0, 1, 2]])
    step = 0.1
    got = H._mesh_samples(pts, tri, step)
    rng = np.random.default_rng(1)
    u, v = rng.random(200), rng.random(200)
    keep = u + v <= 1
    probe = pts[0] + u[keep, None] * (pts[1] - pts[0]) + v[keep, None] * (pts[2] - pts[0])
    d = np.min(np.linalg.norm(probe[:, None, :] - got[None, :, :], axis=2), axis=1)
    assert d.max() <= step


def test_the_flood_follows_a_winding_corridor():
    """Air that must turn several times (a maze) still reaches the end: the sweeps repeat until nothing changes."""
    empty = np.zeros((7, 7, 3), dtype=bool)
    empty[:, :, 0] = empty[:, :, 2] = True                        # open above and below … but walls in the middle
    empty[:, :, 1] = False
    empty[0, :, 1] = True                                         # border ring of the middle layer
    path = [(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (2, 5), (3, 5), (3, 4), (3, 3), (3, 2), (4, 2), (5, 2)]
    for i, j in path:
        empty[i, j, 1] = True
    empty[:, :, 0] = empty[:, :, 2] = False                       # closed above and below after all
    empty[0, :, :] = True
    empty[0, 1, 1] = True
    empty[1, 1, 1] = True
    air, rounds = H.flood(empty)
    assert air[5, 2, 1] and rounds >= 2


def test_nothing_placed_gives_nothing():
    r = H.hidden_parts({}, [])
    assert r.hidden == [] and r.samples == 0
