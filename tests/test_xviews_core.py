"""Exploded views (task 0480c): the plan in plain Python (``core/xviews.py``) – kinds, the user's rows on top, the
slider, the guess of the kind, an old pose's moves as rows. No Blender."""

import numpy as np
import pytest

from fresing_render.core import xviews as X


def box(cx, cy, cz, sx=0.1, sy=0.1, sz=0.1):
    c = np.array([cx, cy, cz], float)
    h = np.array([sx, sy, sz], float) / 2
    return (c - h, c + h)


def at(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def part(uid, x=0.0, y=0.0, z=0.0, size=(0.1, 0.1, 0.1), axis=None):
    return X.Node(uid, rest=at(x, y, z), box=box(0, 0, 0, *size), axis=axis)


def stack():
    """A shaft with three rings on it (all on the z axis): the shaft the biggest."""
    z_axis = (np.zeros(3), np.array([0.0, 0.0, 1.0]))
    kids = [part("SHAFT", size=(0.04, 0.04, 0.6), axis=z_axis),
            part("RING1", z=0.1, size=(0.12, 0.12, 0.03), axis=z_axis),
            part("RING2", z=0.0, size=(0.12, 0.12, 0.03), axis=z_axis),
            part("RING3", z=-0.15, size=(0.12, 0.12, 0.03), axis=z_axis)]
    return X.Node("UNIT", assembly=True, children=kids)


def test_kind_numbers_are_frozen():
    assert [(k[0], k[3]) for k in X.KINDS] == [("STACK", 0), ("RADIAL", 1), ("LEVELS", 2), ("X", 3), ("Y", 4),
                                               ("Z", 5), ("REALISTIC", 6)]


def test_radial_biggest_stays_and_others_move_out():
    boxes = [box(0, 0, 0, 1, 1, 1), box(1, 0, 0), box(0, -1, 0)]
    offs = X.explode_pieces(boxes, "RADIAL", 1.0)
    assert np.allclose(offs[0], 0)
    assert offs[1][0] > 0.5 and abs(offs[1][1]) < 0.01 * offs[1][0]
    assert offs[2][1] < 0
    assert all(np.allclose(o, 0) for o in X.explode_pieces(boxes, "RADIAL", 0.0))


def test_stack_leaves_no_overlap_along_the_axis_and_keeps_the_order():
    unit = stack()
    p = X.plan(unit, "STACK", 1.0)
    assert "SHAFT" not in p                          # the biggest stays
    spans = {}
    for c in unit.children:
        o = p.get(c.uid, (np.zeros(3), ""))[0]
        z = c.rest[2, 3] + o[2]
        h = (c.box[1][2] - c.box[0][2]) / 2
        spans[c.uid] = (z - h, z + h)
        assert abs(o[0]) < 1e-12 and abs(o[1]) < 1e-12   # along the shared axis only
    rings = sorted(spans[u] for u in ("RING1", "RING2", "RING3"))
    for (a0, b0), (a1, b1) in zip(rings, rings[1:]):
        assert a1 > b0                                 # no two rings overlap along the axis
    order = sorted(("RING1", "RING2", "RING3"), key=lambda u: spans[u][0])
    assert order == ["RING3", "RING2", "RING1"]        # the order along the shaft is kept


def test_pieces_at_the_same_place_along_the_line_move_together():
    boxes = [box(0, 0, 0, 0.2, 0.2, 0.2), box(0.08, 0, 0.15, 0.02, 0.02, 0.05), box(-0.08, 0, 0.15, 0.02, 0.02, 0.05)]
    offs = X.explode_pieces(boxes, "Z", 1.0)
    assert np.allclose(offs[1], offs[2]) and offs[1][2] > 0


def test_explode_twice_gives_the_same_plan():
    unit = stack()
    a = X.plan(unit, "STACK", 1.3)
    b = X.plan(unit, "STACK", 1.3)
    assert a.keys() == b.keys() and all(np.allclose(a[k][0], b[k][0]) for k in a)


def test_rows_win_over_explode_also_after_a_spread_change():
    unit = stack()
    rows = [X.Row("RING1", (0.0, 0.0, 0.5)), X.Row("RING3", keep=True)]
    for spread in (1.0, 2.0, 0.3):
        p = X.plan(unit, "STACK", spread, rows)
        assert np.allclose(p["RING1"][0], (0, 0, 0.5)) and p["RING1"][1] == "moved"
        assert np.allclose(p["RING3"][0], 0) and p["RING3"][1] == "keep"
        assert p["RING2"][1] == "explode"
    # a row is forgotten (Reset this part): Explode places it again
    p = X.plan(unit, "STACK", 1.0, rows[1:])
    assert p["RING1"][1] == "explode"


def test_a_row_of_a_part_that_is_gone_waits():
    unit = stack()
    rows = [X.Row("GONE#1", (1, 0, 0))]
    p = X.plan(unit, "STACK", 1.0, rows, known={"SHAFT", "RING1", "RING2", "RING3"})
    assert "GONE#1" not in p
    assert X.gone_rows(rows, {"SHAFT"}) == ["GONE#1"]


def test_slider_zero_is_cad_and_fifty_is_halfway():
    rest = at(1, 2, 3)
    rest[:3, :3] = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    off = np.array([0.2, -0.4, 0.6])
    assert np.allclose(X.local_at(rest, off, 0.0), rest)
    half = X.local_at(rest, off, 0.5)[:3, 3]
    full = X.local_at(rest, off, 1.0)[:3, 3]
    assert np.allclose(half - rest[:3, 3], (full - rest[:3, 3]) / 2)
    assert np.allclose(X.local_at(rest, off, 1.0)[:3, :3], rest[:3, :3])


def test_levels_explodes_sub_assemblies_and_their_parts_inside_them():
    trolley = X.Node("TROLLEY", assembly=True, rest=at(1.0, 0, 2.0),
                     children=[part("FRAME", size=(0.4, 0.3, 0.1)), part("WHEEL1", x=-0.15, z=-0.05),
                               part("WHEEL2", x=0.15, z=-0.05)])
    base = part("BASE", size=(2, 2, 0.4))
    boom = X.Node("BOOM", assembly=True, rest=at(0, 0, 1.5), children=[part("ARM", size=(3, 0.2, 0.2))])
    top = X.Node("CRANE", assembly=True, children=[base, boom, trolley])
    p = X.plan(top, "LEVELS", 1.0)
    assert "TROLLEY" in p and "BASE" not in p          # the biggest stays
    assert "WHEEL1" in p and "WHEEL2" in p             # parts move apart inside their sub-assembly
    assert np.linalg.norm(p["WHEEL1"][0]) < np.linalg.norm(p["TROLLEY"][0])   # at 0.6 x the spread, from closer
    # a merged sub-assembly moves as a whole: nothing inside it
    trolley.merged = 3
    p = X.plan(top, "LEVELS", 1.0)
    assert "TROLLEY" in p and "WHEEL1" not in p


def test_guess_kind():
    assert X.guess_kind(stack(), whole_model=True) == "LEVELS"
    assert X.guess_kind(stack(), whole_model=False) == "STACK"
    loose = X.Node("BOX", assembly=True, children=[part("A", x=0.5), part("B", y=0.5), part("C", z=0.5)])
    assert X.guess_kind(loose, whole_model=False) == "RADIAL"
    # axes parallel but far apart (two shafts side by side) are not one stack
    z = (np.zeros(3), np.array([0.0, 0.0, 1.0]))
    two = X.Node("TWO", assembly=True, children=[part("S1", x=-0.5, axis=z), part("S2", x=0.5, axis=z)])
    assert X.guess_kind(two, whole_model=False) == "RADIAL"


def test_rows_from_moves_turns_the_move_into_the_parent_frame():
    rot = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])   # parent turned 90 deg about z
    rows = X.rows_from_moves({"A": [0.0, 0.3, 0.0], "B": [0.0, 0.0, 1e-9]}, {"A": rot})
    assert [r.uid for r in rows] == ["A"]
    assert np.allclose(rows[0].offset, (0.3, 0.0, 0.0))


def test_counts():
    assert X.counts([X.Row("a"), X.Row("b", keep=True), X.Row("c")]) == (2, 1)


def test_box_through_turns_and_moves_a_box():
    m = at(1, 0, 0)
    m[:3, :3] = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    lo, hi = X.box_through((np.array([0, 0, 0]), np.array([2, 1, 1])), m)
    assert np.allclose(lo, (0, 0, 0)) and np.allclose(hi, (1, 2, 1))
    assert X.box_through(None, m) is None


@pytest.mark.parametrize("kind", ["X", "Y", "Z"])
def test_along_an_axis_moves_only_along_it(kind):
    boxes = [box(0, 0, 0, 0.5, 0.5, 0.5), box(0.3, 0.3, 0.3), box(-0.3, -0.3, -0.3)]
    i = "XYZ".index(kind)
    for o in X.explode_pieces(boxes, kind, 1.0):
        assert all(abs(o[j]) < 1e-12 for j in range(3) if j != i)


def test_whole_boxes_all_children_at_once_equals_one_by_one():
    rng = np.random.default_rng(4)

    def tree(depth):
        kids = []
        for _ in range(rng.integers(0, 4) if depth else 0):
            kids.append(tree(depth - 1))
        m = np.eye(4)
        a = rng.uniform(-3, 3, 3)
        q, _r = np.linalg.qr(rng.normal(size=(3, 3)))
        m[:3, :3], m[:3, 3] = q, a
        b = None if rng.random() < 0.3 else box(*rng.uniform(-1, 1, 3), *rng.uniform(0.01, 1, 3))
        return X.Node(f"N{rng.integers(1e9)}", rest=m, box=b, children=kids, assembly=bool(kids))
    for _ in range(20):
        root = tree(4)
        a, b = X.whole_boxes(root), X._whole_boxes_one_by_one(root)
        assert a.keys() == b.keys()
        for k in a:
            assert (a[k] is None) == (b[k] is None)
            if a[k] is not None:
                assert np.allclose(a[k][0], b[k][0]) and np.allclose(a[k][1], b[k][1])


def test_branch_boxes_as_arrays_equal_whole_boxes():
    """Task 0551b (0552 F6): the whole branch's boxes from arrays (one pass per depth, no Node per object) are the
    numbers ``whole_boxes`` gives on the same tree."""
    rng = np.random.default_rng(11)

    def tree(depth):
        kids = [tree(depth - 1) for _ in range(rng.integers(0, 4) if depth else 0)]
        m = np.eye(4)
        q, _r = np.linalg.qr(rng.normal(size=(3, 3)))
        m[:3, :3], m[:3, 3] = q, rng.uniform(-3, 3, 3)
        b = None if rng.random() < 0.3 else box(*rng.uniform(-1, 1, 3), *rng.uniform(0.01, 1, 3))
        return X.Node(f"N{rng.integers(1e9)}", rest=m, box=b, children=kids, assembly=bool(kids))
    for _ in range(20):
        root = tree(4)
        root.rest = np.eye(4)
        rows, parent, depth = [], [], []
        stack = [(root, -1, 0)]
        while stack:
            n, p, d = stack.pop()
            rows.append(n)
            parent.append(p)
            depth.append(d)
            i = len(rows) - 1
            stack.extend((c, i, d + 1) for c in n.children)
        has = [n.box is not None for n in rows]
        lo = [n.box[0] if n.box is not None else np.zeros(3) for n in rows]
        hi = [n.box[1] if n.box is not None else np.zeros(3) for n in rows]
        a_lo, a_hi, a_has = X.branch_boxes(parent, depth, [n.rest for n in rows], lo, hi, has)
        want = X.whole_boxes(root)
        for i, n in enumerate(rows):
            w = want[id(n)]
            assert bool(a_has[i]) == (w is not None)
            if w is not None:
                assert np.allclose(a_lo[i], w[0], atol=1e-12) and np.allclose(a_hi[i], w[1], atol=1e-12)
