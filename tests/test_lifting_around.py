"""Task 0852l: what stands round a lift, taken apart and named (``core/lifting_around``), what carries and what not, and
the words for what was not entered or not looked at – plain Python."""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import lifting
from fresing_render.core import lifting_around as A
from fresing_render.core import lifting_drawing as LD
from fresing_render.core import lifting_path as P
from fresing_render.core import lifting_zones as Z


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    v = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v[np.array([t for a, b, c, d in f for t in ((a, b, c), (a, c, d))])]


def area(t):
    return 0.5 * float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum())


def test_cut_and_crop_keep_the_surface_and_the_labels():
    t = box((-2, -1, 0), (4, 1, 3))
    low, high = A.cut(t, 2, 1.0)
    assert area(low) + area(high) == pytest.approx(area(t)) and low[:, :, 2].max() <= 1.0 <= high[:, :, 2].min()
    got, lab = A.crop_with(t, np.arange(len(t)), (0, -5), (1, 5))
    assert area(got) == pytest.approx(area(t) - 5 * 2 * (2 + 3) - 2 * 2 * 3)               # its two end faces are gone too
    assert len(got) == len(lab) and set(lab.tolist()) <= set(range(len(t)))
    assert got[:, :, 0].min() == 0 and got[:, :, 0].max() == 1


def test_section_of_a_box_is_its_outline():
    s = A.section(box((0, 0, 0), (2, 3, 1)), (0, 0, 0.5), (0, 0, 1))
    assert float(np.linalg.norm(s[:, 1] - s[:, 0], axis=1).sum()) == pytest.approx(10.0)


def test_a_mesh_comes_apart_into_named_things():
    a, b = box((0, 0, 0), (6, 2.4, 2.6)), box((8, 0, 0), (14, 2.4, 2.6))
    bar = box((6.0, 1, 0.2), (6.04, 1.05, 2.4))                                            # the first one's door bar
    t = np.concatenate([a, b, bar])
    words = ["Container"] * 24 + [A.POST] * 12
    got = A.split(t, words, "FR Vessel deck: contents")
    assert [p.name for p in got] == ["Container"] * 2 and sorted(len(p.tris) for p in got) == [12, 24]
    A.numbered(got)
    assert sorted((p.name, round(p.lo[0])) for p in got) == [("Container 1", 0), ("Container 2", 8)]


@pytest.mark.parametrize("kind, role, material, word", [
    ("QUAY", "contents", "FR_env container_blue.001", "Container"), ("QUAY", "structure", "FR_env hull_red", A.HULL),
    ("DECK", "floor", "FR_env deck_sea", A.DECK), ("DECK", "floor", "FR_env line_white", A.DECK),
    ("QUAY", "floor", "FR_env line_white", A.QUAY), ("QUAY", "contents", "FR_env rail_yellow", "Ship's rail"),
    ("FACTORY", "floor", "FR_env floor_epoxy", A.GROUND), ("FACTORY", "structure", "FR_env steel", "Hall column"),
    ("QUAY", "contents", "FR_env never heard of", "Hall equipment")])
def test_every_material_has_a_word(kind, role, material, word):
    assert A.word_of(kind, role, material) == word


def _piece(name, lo, hi, own=False, family="", source=""):
    return A.Piece(name, box(lo, hi), family, source, own)


def test_the_load_stands_on_a_pallet_on_a_slab():
    ps = [_piece("SLAB", (-20, -20, -0.5), (20, 20, 0)), _piece("PALLET", (-1, -1, 0), (1, 1, 0.15)),
          _piece("PALLET", (3, -1, 0), (5, 1, 0.15)), _piece("WALL", (1.2, -9, 0), (1.4, 9, 4))]
    small, floors = A.stands(ps, ((-0.9, -0.9, 0.15), (0.9, 0.9, 2)), set())
    assert small == {1: 0.15} and floors == {0: 0.0}
    small, floors = A.stands(ps, ((-0.9, -0.9, 3.15), (0.9, 0.9, 5)), set())
    assert not small and not floors                                                         # it hangs


def test_a_cradle_that_reaches_up_beside_the_load():
    ps = [_piece("CRADLE", (-1, -1, 0), (1, 1, 0.6)), _piece("GROUND SLAB", (-9, -9, -1), (9, 9, 0))]
    at = ((-0.8, -0.8, 0.3), (0.8, 0.8, 2))
    assert A.stands(ps, at, {0}) == ({0: 0.3}, {1: 0.0})
    assert A.stands(ps, at, set())[0] == {}                                              # it does not rest on it


def test_what_carries_counts_only_for_what_is_lower():
    """The ship: her deck at 0.7, her hull below and a bulwark above it; the quay at 0. A load above the deck sees the
    bulwark, one lowered beside the quay's edge sees the quay's wall and the hull."""
    ps = [_piece(A.QUAY, (-20, -20, -9), (20, 0, 0), True, "ground"), _piece(A.HULL, (-20, 3, -6), (20, 15, 0.7), True, "ship"),
          _piece(A.DECK, (-20, 3.1, 0.65), (20, 15, 0.7), True, "ship")]
    ps[1] = ps[1].part(np.concatenate([ps[1].tris, box((-20, 3, 0.7), (20, 3.1, 1.5))]))     # her bulwark
    cut, who = A.carriers(ps, {}, 0.0)
    assert [(p.name, p.level) for p in cut] == [(A.QUAY, 0.0), (A.HULL, pytest.approx(0.7)), (A.HULL, None),
                                                (A.DECK, pytest.approx(0.7))] and who == [0, 1, 1, 2]
    load = Z.body("LOAD", "load", "H", *_vt(box((0, 0, 0), (1, 1, 1))))

    def mot(_j, v):
        M = np.eye(4)
        M[:3, 3] = v["at"]
        return M
    c = Z.Clearance([load], Z.Triangles([(p.name, *_vt(p.tris)) for p in cut]), mot, required=2.0,
                    carried={k: (p.level, p.slack) for k, p in enumerate(cut) if p.level is not None})
    n = c.nearest({"at": (0, 5, 0.71)})                                                     # just above the deck
    assert n.obstacle == A.HULL and n.distance == pytest.approx(1.9, abs=1e-6)              # … the bulwark
    n = c.nearest({"at": (0, 1, -2.0)})                                                     # between the quay and the ship
    assert n.obstacle in (A.QUAY, A.HULL) and n.distance == pytest.approx(1.0, abs=1e-6)
    assert c.nearest({"at": (0, -5, 0.3)}).distance >= Z.FAR / 2                            # over the quay


def _vt(tris):
    return tris.reshape(-1, 3), np.arange(len(tris) * 3).reshape(-1, 3)


def test_a_sheet_has_no_inside_and_a_box_has():
    t = box((0, 0, 0), (1, 1, 1))
    assert A.closed(t) and not A.closed(t[2:]) and not A.closed(t[:2])


def test_what_was_not_looked_at_stands_in_every_row():
    b = Z.body("BOOM", "crane", "J", *_vt(box((0, 0, 0), (1, 1, 1))))
    c = Z.Clearances([b], Z.Triangles([("WALL", *_vt(box((30, 0, 0), (31, 1, 1))))]), lambda _j, _v: np.eye(4),
                     {k: 3.05 for k in Z.KINDS}, ["structure"], unseen=["the water", "grass and small stones"])
    r = c.row({})
    assert r.status == lifting.OK and r.words.endswith("Not looked at: the water, grass and small stones.")


def test_a_grey_check_says_what_is_missing():
    """Before: "worst: grey"."""
    ok = P.Row("C1", "Crane use", lifting.OK)
    g = P.Row("C5", "Outrigger load", lifting.NOT_CHECKED, limit="no allowable entered")
    assert P.headline([ok, g]) == "not entered: ground pressure" and P.headline([ok, g], short=True) == "missing"
    assert P.headline([ok, P.grey("CLR", "no meshes")]) == "not checked: clearance"
    assert P.headline([ok, g, P.Row("C2", "Sling", lifting.RED)]) == "worst: red"
    assert P.headline([ok]) == "worst: green" and P.headline([]) == "not checked"


def test_the_drawings_show_the_quays_edge_the_ship_and_her_deck():
    quay = LD.Cut(A.QUAY, box((-60, -60, -9), (60, 8, 0)), "ground")
    deck = LD.Cut(A.DECK, box((-60, 10, 1.9), (60, 30, 2.0)), "carrier")
    load = LD.Group("SKID", "load", box((-1, 14, 2), (1, 16, 3)).reshape(-1, 3))
    crane = LD.Group("base", "carrier", box((-2, -2, 0), (2, 2, 2)).reshape(-1, 3))
    st = LD.Step(hook=(0, 15, 6), groups=[crane, load], surround=[quay, deck], required=3.05,
                 obstacles=[LD.Group(A.DECK, "obstacle", deck.tris.reshape(-1, 3))])
    plan = LD.plan_view(st)
    edge = [e for e in plan.ents if e.name == "quay edge" and e.kind == "line"]
    assert edge and all(p[1] == pytest.approx(8.0) for e in edge for p in e.pts if abs(p[0]) < 5)
    assert max(abs(p[0]) for e in plan.ents if e.layer == "OBSTACLES" for p in e.pts) < 10    # drawn near the lift only
    side = LD.side_view(st)
    sec = [p for e in side.ents if e.name == f"section {A.DECK}" for p in e.pts]
    assert max(z for _x, z in sec) == pytest.approx(2.0)                                     # under the load
    ground = [p for e in side.ents if e.name == "ground" for p in e.pts]
    assert max(x for x, z in ground if abs(z) < 1e-6) == pytest.approx(8.0)                  # it ends at the quay's edge
