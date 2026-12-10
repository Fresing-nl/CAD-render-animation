"""Prep 0553bd (prototype): the level row's pure parts (core/pick.py) – row ids, Page Up / Page Down, the breadcrumb."""
from fresing_render.core import pick as P

NAMES = ["OSS-TOPSIDE-M01", "MEZZANINE DECK EL+12", "SWITCHGEAR ROOM S1", "SWITCHGEAR LINEUP 33 kV",
         "SWG CABINET E1000", "SWG CABINET BODY E1000"]


def test_row_ids_read_back():
    assert [P.level_of_id(i) for i, _l, _v in P.ROW] == ["part", "sub", 1, 2, 3, "top"]
    assert P.level_of_id("NEWER-APP") == 1 and P.level_of_id(P.DEFAULT_ID) == 1


def test_the_row_shows_where_a_pick_is():
    assert [P.id_of_depth(d, 6) for d in range(6)] == ["TOP", "L1", "L2", "L3", "SUB", "PART"]
    assert [P.id_of_depth(d, 3) for d in range(3)] == ["TOP", "L1", "PART"]
    assert [P.id_of_depth(d, 8) for d in range(8)] == ["TOP", "L1", "L2", "L3", "L3", "L3", "SUB", "PART"]
    for n in range(2, 9):            # the row a pick shows picks it again on the same chain (Page Up then a click)
        for d in range(n):
            lvl = P.level_of_id(P.id_of_depth(d, n))
            assert P.depth_of(lvl, n) == d or (d > 3 and d < n - 2), (n, d)


def test_page_up_down_stop_at_the_ends():
    assert P.step(3, 6, True) == 2 and P.step(3, 6, False) == 4
    assert P.step(0, 6, True) == 0 and P.step(5, 6, False) == 5
    assert P.step(0, 1, True) == 0


def test_breadcrumb_folds_but_keeps_top_picked_and_end():
    full = P.crumbs(NAMES, 2, 400)
    assert [i for i, _t in full] == list(range(6))
    small = P.crumbs(NAMES, 2, 60)
    kept = [i for i, _t in small if i >= 0]
    assert {0, 2, 4, 5} <= set(kept) and -1 in [i for i, _t in small]
    assert all(len(t) <= 22 for _i, t in full)
    assert P.crumbs(NAMES[:1], 0, 10) == [(0, NAMES[0])]
