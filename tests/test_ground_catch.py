"""Task 0797: what a dragged thing catches on and the numbers typed while it is held (``core/ground_catch.py``). No Blender."""

import pytest

from fresing_render.core import ground_catch as C

BOX = [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)]
AXES = ((1.0, 0.0), (0.0, 1.0))


def _edge(a, b, n):
    return C.Edge(a, b, n, "'Tank'", "wall")


def test_the_faces_look_outwards():
    f = C.faces(BOX, 0.5)
    assert [n for _a, _b, n in f] == [(0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
    assert f[1][0] == (2.5, 0.0) and len(C.faces(BOX + [BOX[-1]])) == 4        # a point twice is no side


def test_it_lines_up_and_stands_whole_metres_off():
    in_line = _edge((5.0, 1.1), (7.0, 1.1), (0.0, 1.0))                        # looks the same way as the back
    facing = _edge((5.2, 0.0), (5.2, 1.0), (-1.0, 0.0))                        # looks at the right side, 3.2 m off
    p = C.catch(C.Placed(0.0, 0.0, 0.0), C.faces(BOX), [in_line, facing], AXES, 0.3)
    assert (p.dx, p.dy) == (pytest.approx(0.2), pytest.approx(0.1)) and len(p.guides) == 2
    assert "in line with 'Tank'" in p.words and "from 'Tank'" in p.words
    p = C.catch(C.Placed(0.0, 0.0, 0.0), C.faces(BOX), [in_line, facing], AXES, 0.05)
    assert (p.dx, p.dy, p.words) == (0.0, 0.0, "")                             # too far to catch


def test_a_skew_or_far_edge_does_not_catch():
    skew = _edge((5.0, 1.1), (7.0, 1.3), (-0.0995, 0.995))
    far = _edge((50.0, 1.1), (52.0, 1.1), (0.0, 1.0))
    p = C.catch(C.Placed(0.0, 0.0, 0.0), C.faces(BOX), [skew, far], AXES, 0.5)
    assert (p.dx, p.dy) == (0.0, 0.0)


def test_typed_numbers():
    assert C.typed("6", (0.0, -3.0)) == ("shift", 0.0, -6.0)
    assert C.typed("-6; 0") == ("shift", -6.0, 0.0)
    assert C.typed("90°") == ("turn", 90.0) and C.typed("r-15") == ("turn", -15.0)
    for bad in ("six", "1;2;3", "nan"):
        with pytest.raises(ValueError):
            C.typed(bad)
