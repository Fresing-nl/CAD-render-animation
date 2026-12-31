"""Task 0925: the marks in the cut ground beside a deep slot never lie on one another, also while it slides open."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from test_ground_cut_slot import film, drawn, go, opened  # noqa: E402,F401

from fresing_render.blender import ground_cut as C  # noqa: E402

SPLIT_FROM = "test_ground_cut_slot"


def _in_the_face(sc, k):
    """The points of the marks as they are drawn; ``k``: with the depth line."""
    s = sc.fresing.ground_cut
    s.mark = k
    C.refresh(sc)
    bpy.context.view_layer.update()
    me, p = drawn(C.part(sc, C.MARKS))
    if not len(me.polygons):
        return np.zeros((0, 2))
    return p


def _apart(sc, much=""):
    """Is the depth line there – and then clear of the scale, its names and the water's sign? (None: it is not there.)"""
    still, both = _in_the_face(sc, False), _in_the_face(sc, True)
    if not len(still) or len(both) == len(still):                      # (shut, or no room for the line yet)
        return None, both
    a = {tuple(q) for q in np.round(still, 3)}
    line = np.array([q for q in both if tuple(np.round(q, 3)) not in a])
    flat = still[:, :2] - still[:, :2].mean(0)
    way = np.linalg.svd(flat[::7], full_matrices=False)[2][0]           # along the face
    x, y = still[:, :2] @ way, line[:, :2] @ way
    return bool(x.max() < y.min() or y.max() < x.min()), both


@pytest.mark.parametrize("side", ["LEFT", "RIGHT"])
def test_the_scale_and_the_line_at_the_same_place(film, side):  # noqa: F811
    """Both at 50 %: the number's plate lay over "Sand" (review 0942a) – the way off was a factor on the distance between the two, and that is 0."""
    sc = opened(film)
    s = sc.fresing.ground_cut
    s.on, s.plate, s.mark_side, s.front, s.length = True, "PLATE", side, "AWAY", 22.0
    go(sc, sc.frame_end)
    for staff, mark in ((50.0, 50.0), (50.0, 50.1), (50.1, 50.0), (30.0, 30.0), (70.0, 70.0)):
        s.staff_at, s.mark_at = staff, mark
        assert _apart(sc)[0] is True, (side, staff, mark)


@pytest.mark.parametrize("side,water", [("LEFT", False), ("RIGHT", True)])
def test_no_label_lies_on_another_while_the_ground_opens(film, side, water):  # noqa: F811
    """While the opening slid open its places came together: "Clay" lay over the depth line's number (the second AI, 28 Dec)."""
    sc = opened(film)
    s = sc.fresing.ground_cut
    s.on, s.plate, s.mark_side, s.front, s.length = True, "PLATE", side, "AWAY", 22.0
    s.mark_at, s.mark_size = 50.0, 110.0
    s.water_on, s.water = water, 2.0
    go(sc, sc.frame_end)
    seen = 0
    for much in (62, 82, 92, 100):
        s.open = float(much)
        clear, both = _apart(sc)
        assert clear is not False, much
        if clear is None:
            continue
        seen += 1
    assert seen >= (1 if water else 2)                                 # (beside the water's sign there is room only when it is open)
    assert clear                                                       # open, the line is there
    # every mark lies on the bent face, none in it: "Gravel" and "6 m" were gone where the ground stood before them
    u = C._PLANS[sc.session_uid].line.to_su(both[:, :2])[:, 1]
    assert np.ptp(u) < 0.03, (u.min(), u.max())
