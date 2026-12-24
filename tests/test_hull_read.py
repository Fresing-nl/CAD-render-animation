"""core/hull_read (task 0839c): a hull read from its mesh – against hulls whose numbers are known exactly, and the public
demo ship against OpenCascade's own volumes."""
import math

import numpy as np
import pytest

from fresing_render.core import hull_read as H
from vessel_hulls import block_box, joined, moved, twin, shape

RHO = H.RHO


def test_a_box_has_the_numbers_of_a_box():
    v, f = block_box(40, 10, 5, z0=-2)
    w = H.Hull(v, f).at_weight(40 * 10 * 1.5 * RHO)
    assert w.z == pytest.approx(-0.5, abs=1e-3) and w.draught == pytest.approx(1.5, abs=1e-3)
    assert (w.length, w.beam) == (pytest.approx(40, abs=0.01), pytest.approx(10, abs=0.01))
    assert w.block == pytest.approx(1.0, abs=1e-3) and w.kb == pytest.approx(0.75, abs=1e-3)
    assert w.bm == pytest.approx(10 ** 2 / 12 / 1.5, rel=1e-3) and w.below == 0.0 and w.hulls == 1


def test_a_round_hull_against_its_formula():
    L, B, T, cb = 60.0, 12.0, 4.0, 0.7
    v, f, exact = shape(L, B, T, 7.0, cb)
    w = H.Hull(v, f).at_weight(L * B * T * cb * RHO)
    assert w.draught == pytest.approx(T, rel=0.01) and w.block == pytest.approx(cb, rel=0.01)
    assert w.kb == pytest.approx(exact["kb"], rel=0.01) and w.bm == pytest.approx(exact["bm"], rel=0.02)
    assert w.area == pytest.approx(exact["area"], rel=0.01)
    assert H.Hull(v, f).at_draught(T).weight == pytest.approx(L * B * T * cb * RHO, rel=0.01)


def test_solids_that_touch_or_overlap_count_once():
    """Paint bands on top of each other, a house on the deck, a pedestal sunk into it: pairing the crossings one by one
    slipped here (study 0597)."""
    lone = H.Hull(*block_box(40, 10, 5)).at_weight(900)
    bands = joined(block_box(40, 10, 2), moved(block_box(40, 10, 1), z=2), moved(block_box(40, 10, 2), z=3),
                   moved(block_box(4, 4, 6), x=8, z=5), moved(block_box(2, 2, 9), x=-8, z=1))
    got = H.Hull(*bands)
    assert got.at_weight(900).z == pytest.approx(lone.z, abs=1e-3) and not got.at_weight(900).hollow


def test_a_boom_beside_the_hull_or_a_gap_above_the_deck_changes_nothing():
    lone = H.Hull(*block_box(40, 10, 5)).at_weight(900)
    v = joined(block_box(40, 10, 5), moved(block_box(1, 30, 1), x=5, z=12))
    assert H.Hull(*v).at_weight(900).z == pytest.approx(lone.z, abs=0.02)


def test_a_hollow_hull_is_filled_up():
    v, f = block_box(40, 10, 5)
    skin = f[[not (v[t][:, 2] > 4.9).all() for t in f]]                       # no deck
    assert H.Hull(v, skin).at_weight(900).z == pytest.approx(900 / RHO / 400, abs=1e-3)
    plates = joined((v, f), (moved(block_box(39.9, 9.9, 5), z=0.05)[0], f[:, ::-1]))     # 50 mm of steel all round
    got = H.Hull(*plates).at_weight(900)
    assert got.hollow and got.z == pytest.approx(900 / RHO / 400, abs=0.03)


def test_two_hulls_are_seen_as_two():
    w = H.Hull(*twin(24.0, 10.0, 2.6, 1.4, 3.6, 0.58)[:2]).at_draught(1.4)
    assert w.hulls == 2 and w.demi == pytest.approx(2.6, rel=0.05) and w.beam == pytest.approx(10.0, rel=0.02)
    assert w.block == pytest.approx(0.58, rel=0.04)


def test_a_keel_is_below_the_body_not_her_draught():
    v, f, _e = shape(10.9, 3.3, 0.62, 1.9, 0.41)
    keeled = joined((v, f), moved(block_box(1.6, 0.18, 1.7), z=-1.38))          # reaches 1.38 under the body
    w = H.Hull(*keeled).at_draught(0.62)
    assert w.draught == pytest.approx(0.62, abs=0.02) and w.below == pytest.approx(1.38, abs=0.12)
    assert w.deepest == pytest.approx(2.0, abs=0.03)


@pytest.mark.parametrize("bad, words", [
    (lambda: H.Hull([], []), "no faces"),
    (lambda: H.Hull([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)]), "flat"),
    (lambda: H.Hull([(0, 0, math.nan), (1, 0, 0), (0, 1, 1)], [(0, 1, 2)]), "not a number"),
    (lambda: H.Hull(*block_box(4, 2, 1)).at_weight(9), "sink"),
    (lambda: H.Hull(*block_box(4, 2, 1)).at_weight(0), "more than nothing"),
    (lambda: H.Hull(*block_box(4, 2, 1)).at(5), "does not reach"),
    (lambda: H.Hull(*block_box(4, 2, 1)).at_draught(3), "does not fit"),
])
def test_what_cannot_be_read_says_why(bad, words):
    with pytest.raises(H.HullError, match=words):
        bad()


# ---- the public ship ----------------------------------------------------------------------------------------------

HULL = ("HULL BOTTOM", "BOOT TOP", "HULL", "MAIN DECK", "SKEG", "BILGE KEEL")


@pytest.fixture(scope="module")
def ship():
    pytest.importorskip("OCP")
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    from fresing_render.demo_model import geom as g, vessel as vs
    from fresing_render.demo_model.params import ShipParams

    def mesh(s):
        BRepMesh_IncrementalMesh(s, 30.0, False, 0.5, True)
        V, F, n = [], [], 0
        ex = TopExp_Explorer(s, TopAbs_FACE)
        while ex.More():
            face = (getattr(TopoDS, "Face", None) or TopoDS.Face_s)(ex.Current())
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(face, loc)
            if tri is not None:
                tr = loc.Transformation()
                P = [tri.Node(i).Transformed(tr) for i in range(1, tri.NbNodes() + 1)]
                V += [(p.X() / 1000, p.Y() / 1000, p.Z() / 1000) for p in P]
                T = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)]) - 1 + n
                F.append(T[:, ::-1] if face.Orientation() == TopAbs_REVERSED else T)
                n += tri.NbNodes()
            ex.Next()
        return np.array(V), np.concatenate(F)

    p = ShipParams()
    parts = [(n.name, g.xform(n.shape, W)) for n, _u, W, _l, _p in g.walk(vs.vessel(p)) if isinstance(n, g.Part)]
    hull = [s for name, s in parts if name.startswith(HULL)]
    return {"loft": mesh(vs.hull_solid(p, p.length)), "hull": joined(*[mesh(s) for s in hull]),
            "all": joined(*[mesh(s) for _n, s in parts]), "solids": hull}


def _weight_under(solids, z):
    """t of water the CAD solids push away up to z – OpenCascade's own volumes, no mesh and no ray."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    from fresing_render.demo_model import geom as g
    sea, total = g.box(-1e6, -1e6, -1e5, 2e6, 2e6, 1e5 + z * 1000), 0.0
    for s in solids:
        got = GProp_GProps()
        BRepGProp.VolumeProperties_s(BRepAlgoAPI_Common(s, sea).Shape(), got)
        total += got.Mass() / 1e9
    return total * RHO


def test_the_public_ships_waterline_within_2_cm(ship):
    """16 700 t is what her lofted hull weighs at the waterline she was drawn for, z = 0 (study 0597)."""
    assert abs(H.Hull(*ship["loft"]).at_weight(16700.0).z) < 0.02
    hull = H.Hull(*ship["hull"]).at_weight(16700.0)
    exact = _weight_under(ship["solids"], hull.z)
    assert abs(exact - 16700.0) / (RHO * hull.area) < 0.02          # metres of water between the two
    whole = H.Hull(*ship["all"]).at_weight(16700.0)                  # with house, crane and thrusters
    assert abs(whole.z - hull.z) < 0.02
    assert whole.draught == pytest.approx(hull.draught, abs=0.03) and whole.below == pytest.approx(2.5, abs=0.1)


def test_the_public_ship_is_taken_for_a_cable_layer(ship):
    from fresing_render.core import vessel_kinds as K
    g = K.from_model(*ship["all"], weight=16700.0)
    assert g.order[0] == "CLV" and g.kind.length == pytest.approx(120, abs=0.5) and g.kind.beam == pytest.approx(27, abs=0.5)
    assert K.problems(g.kind) == [] and 9 < g.kind.roll_period < 15


# ---- what hangs below her (task 0866e) ------------------------------------------------------------------------------

def bar(x, y, l, b, low, high):
    """A box with its middle at (x, y), from one height to another."""
    return moved(block_box(l, b, high - low), x=x, y=y, z=low)


def legged(reach, top, side=4.0):
    return joined(bar(0, 0, 134, 40, 0, 9), *[bar(x, y, side, side, -reach, top) for x in (-53, 53) for y in (-16, 16)])


@pytest.mark.parametrize("top", [12.0, 20.0, 30.0, 40.0, 60.0])
@pytest.mark.parametrize("side", [4.0, 9.0])
def test_a_jack_up_with_her_legs_down(top, side):
    """Review 0865a, finding 9: the water stood 24.8 m under her bottom, 340 t, as the height of her legs would have it."""
    w = H.Hull(*legged(30.0, top, side)).at_draught(5.16)
    assert w.z == pytest.approx(5.16, abs=0.01) and w.below == pytest.approx(30.0, abs=0.01) and w.others == ()
    assert w.weight == pytest.approx(RHO * (134 * 40 * 5.16 + 4 * side ** 2 * 30), rel=0.01)


def test_legs_with_their_feet_and_legs_of_a_lattice():
    feet = joined(legged(30.0, 40.0), *[bar(x, y, 15, 15, -32, -30) for x in (-53, 53) for y in (-12, 12)])
    w = H.Hull(*feet).at_draught(5.0)
    assert w.z == pytest.approx(5.0, abs=0.01) and w.below == pytest.approx(32.0, abs=0.01)
    # a hull of plates on legs of four posts with braces: the hull is filled up, the legs are not
    plates = [bar(0, 0, 134, 40, 0, 0.05), bar(0, 0, 134, 40, 8.95, 9)]
    legs = [bar(x + i, y + j, 1, 1, -40, 40) for x in (-53, 53) for y in (-12, 12) for i in (-5, 5) for j in (-5, 5)]
    legs += [bar(x, y, 9, 9, -39.0, -38.5) for x in (-53, 53) for y in (-12, 12)]
    w = H.Hull(*joined(*plates, *legs)).at_draught(5.0)
    exact = RHO * (134 * 40 * 5 + 16 * 40 + 4 * 81 * 0.5)
    assert w.hollow and w.z == pytest.approx(5.0, abs=0.01) and w.weight == pytest.approx(exact, rel=0.01)


def test_a_semi_submersible_floats_on_her_pontoons():
    """Two pontoons, six columns, a deck: solid, though the space between pontoon and deck is empty."""
    semi = joined(*[bar(0, y, 100, 16, 0, 9) for y in (-28, 28)], bar(0, 0, 80, 72, 32, 38),
                  *[bar(x, y, 12, 12, 9, 32) for x in (-33, 0, 33) for y in (-28, 28)])
    hull = H.Hull(*semi)
    for t in (5.0, 20.0):
        w = hull.at_draught(t)
        exact = RHO * 2 * 100 * 16 * min(t, 9) + RHO * 6 * 144 * max(0.0, t - 9)
        assert w.z == pytest.approx(t, abs=0.01) and w.below == 0.0 and not w.hollow and w.others == ()
        assert w.weight == pytest.approx(exact, rel=0.015)               # 27 rays over a pontoon's 16 m
        assert hull.at_weight(w.weight).z == pytest.approx(t, abs=0.02)


def test_a_moonpool_a_catamaran_and_thrusters():
    a, b = bar(-30, 0, 40, 20, 0, 8), bar(30, 0, 40, 20, 0, 8)
    pool = joined(a, b, bar(0, -7.5, 20, 5, 0, 8), bar(0, 7.5, 20, 5, 0, 8), bar(0, 0, 9, 9, 20, 40))
    w = H.Hull(*pool).at_draught(5.0)
    assert w.weight == pytest.approx(RHO * 5 * (2 * 800 + 200), rel=0.01) and w.hulls == 1 and w.below == 0.0
    cat = joined(*[bar(0, y, 24, 2.6, 0, 3.6) for y in (-3.7, 3.7)], bar(0, 0, 24, 10, 2.4, 3.6),
                 *[bar(-9, y, 3, 0.3, -0.8, 0) for y in (-3.7, 3.7)])
    w = H.Hull(*cat).at_draught(1.4)
    assert w.hulls == 2 and w.z == pytest.approx(1.4, abs=0.01) and w.below == pytest.approx(0.8, abs=0.01)
    under = joined(bar(0, 0, 80, 20, 0, 8), *[bar(-36, y, 1, 1, -1.5, 0) for y in (-5, 5)],
                   *[bar(-36, y, 3, 3, -4, -1.5) for y in (-5, 5)])
    w = H.Hull(*under).at_draught(2.0)
    assert w.z == pytest.approx(2.0, abs=0.01) and w.below == pytest.approx(4.0, abs=0.01) and w.others == ()


def test_two_waterlines_that_could_both_be_meant_are_named():
    """Slender pontoons – or thick legs? – far under a wide hull: 3 m deep on the one, or on the other."""
    odd = joined(*[bar(0, y, 80, 7, 0, 8) for y in (-30, 30)], bar(0, 0, 80, 70, 14, 24),
                 *[bar(x, y, 5, 5, 8, 14) for x in (-30, 30) for y in (-30, 30)])
    w = H.Hull(*odd).at_draught(3.0)
    assert w.z == pytest.approx(17.0, abs=0.01) and w.below == pytest.approx(14.0, abs=0.01) and len(w.others) == 1
    assert w.weight == pytest.approx(RHO * (2 * 80 * 7 * 8 + 4 * 25 * 6 + 80 * 70 * 3), rel=0.01)
    assert w.others[0] == (pytest.approx(3.0, abs=0.01), pytest.approx(RHO * 2 * 80 * 7 * 3, rel=0.01))


def test_an_open_barge_and_faces_turned_inwards():
    walls = [bar(0, y, 40, 0.3, 0, 5) for y in (-4.85, 4.85)] + [bar(x, 0, 0.3, 10, 0, 5) for x in (-19.85, 19.85)]
    w = H.Hull(*joined(bar(0, 0, 40, 10, 0, 0.2), *walls)).at_draught(2.0)
    assert w.hollow and w.weight == pytest.approx(RHO * 800, rel=0.01)
    v, f = block_box(40, 10, 5)
    assert H.Hull(v, f[:, ::-1]).at_draught(2.0).weight == pytest.approx(RHO * 800, rel=0.01)


@pytest.mark.parametrize("part", range(5))
def test_five_hundred_hulls_against_hand_sums(part):
    """Boxes with legs, skegs and a house at random, one hull or two: water, weight, reach and fullness by hand."""
    rng = np.random.default_rng(866 + part)
    for _ in range(100):
        L, B, D = rng.uniform(15, 150), rng.uniform(6, 45), rng.uniform(2, 14)
        two = rng.random() < 0.25
        demi = B * rng.uniform(0.2, 0.35) if two else B
        rows = (-(B - demi) / 2, (B - demi) / 2) if two else (0.0,)
        T = D * rng.uniform(0.1, 0.75)
        parts = [bar(0, y, L, demi, 0, D) for y in rows]
        if two:
            parts.append(bar(0, 0, L, B, 0.85 * D, D))
        if rng.random() < 0.5:                                        # a house, a crane
            parts += [bar(-0.35 * L, 0, 0.2 * L, 0.6 * B, D, D + 12), bar(0.3 * L, 0, 1.5, 1.5, D, D + 40)]
        hang, reach = 0.0, 0.0
        for x in rng.permutation(np.linspace(-0.4, 0.4, 5))[:rng.integers(0, 4)] * L:        # pairs, never on each other
            y = rows[-1] + 0.25 * demi if not two else rows[-1]
            leg = rng.random() < 0.6
            l, b = (rng.uniform(0.03, 0.05) * L, rng.uniform(0.2, 0.4) * demi) if leg else \
                (rng.uniform(0.05, 0.12) * L, 0.08 * demi)
            down = rng.uniform(5, 60) if leg else rng.uniform(0.3, 3)
            parts += [bar(x, s * y, l, b, -down, D + rng.uniform(5, 60) if leg else 0.5 * T) for s in (-1, 1)]
            hang, reach = hang + 2 * l * b * down, max(reach, down)
        hull = H.Hull(*joined(*parts))
        body = L * demi * len(rows) * T
        cells = 2 * RHO * hang * (hull.dx / (0.03 * L) + hull.dy / (0.08 * demi)) / 2    # a leg's edge falls between rays
        w = hull.at_draught(T)
        case = (L, B, D, T, two, hang, reach)
        assert w.z == pytest.approx(T, abs=0.02 * T), case
        assert w.others == () or hang > 0.05 * body, case                  # only very thick legs are named
        assert w.draught == pytest.approx(T, rel=0.02) and w.below == pytest.approx(reach, abs=0.02 * T), case
        assert abs(w.weight - RHO * (body + hang)) < 0.02 * RHO * body + cells, case
        assert w.hulls == len(rows) and w.block == pytest.approx(w.weight / RHO / (L * demi * len(rows) * T), rel=0.03), case
