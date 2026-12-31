"""1018j. Measure actual vertices and the faces that a look or a place gets."""
import numpy as np
import pytest

from fresing_render.core import building_pieces as P


def piece(level=P.CLOSE, number=0, frame="timber", care="lived in", **words):
    return P.opening("window", 1.36, 1.55, level, {"opens": "casement", **words}, number=number, frame=frame, care=care)[1]


def points(pack, tag):
    return pack.V[np.repeat(pack.tag == P.WHAT[tag], pack.N)]


def test_inside_is_behind_both_panes_only_close():
    p = piece()
    assert ("panel", "glass") in p.body.looks
    ys = points(p.body, 'glass')[:, 1]
    assert np.unique(ys).size == 2 and np.isclose(np.ptp(ys), .020)
    assert points(p.body, 'blind')[:, 1].min() > ys.max()
    assert points(p.body, 'plants')[:, 1].min() > ys.max()
    for level in (P.FULL, P.LIGHT):
        assert ("panel", "glass") not in piece(level).body.looks
        assert not len(points(piece(level).shared, 'blind'))


def test_ten_dressings_are_different_and_repeatable():
    def curtain(i):
        return points(piece(number=i).body, "blind").tobytes()
    variants = [curtain(i) for i in range(10)]
    assert all(variants) and len(set(variants)) == 10
    assert variants == [curtain(i) for i in range(10)]


def test_profiles_and_old_glass():
    spans = []
    for material in ("timber", "plastic", "aluminium", "steel"):
        p = piece(frame=material)
        spans.append(np.ptp(points(p.body, "glass")[:, 0]))
        assert len(points(p.shared, "hinge"))
    assert len(set(spans)) == 4
    old = piece(care="old")
    assert len(np.unique(points(old.body, "glass")[:, 1])) > 3
    assert ("panel", "glass") not in piece(glass="frosted").body.looks


@pytest.mark.parametrize("form", ["square", "slant", "round"])
def test_one_room_per_bay(form):
    p = piece(box={"form": form, "d": .58}, leaves=5)
    assert not p.said and p.shared.triangles() < P.SHARED_MOST
    plants = points(p.body, "plants")
    assert len(plants) and np.ptp(plants[:, 0]) < .5


def test_door_meets_threshold_and_closer_reaches_header():
    words = {"opens": "leaf", "panel": "flush"}
    p = P.opening("door", 1., 2.2, P.CLOSE, words, use="public")[1]
    hinges = points(p.shared, "hinge")
    assert len(hinges) and hinges[:, 2].max() > 2.14
    assert np.isclose(points(p.shared, "step")[:, 2].max(), .009)
    assert points(p.shared, "handle")[:, 2].min() < .05  # kick plate
    front = P.opening("door", 1., 2.2, P.CLOSE, words)[1]
    assert np.ptp(points(front.shared, "handle")[:, 0]) > .45


@pytest.mark.parametrize('name', ['board', 'panel', 'louvred'])
def test_shutter_has_pin_rod_and_keeper(name):
    for side in (-1, 1):
        p = P.single('shutters/'+name, .52, 1.65, side, level=P.CLOSE)[1]
        hinge = points(p.shared, "hinge")[:, 0]
        assert hinge.min() < -.01 if side > 0 else hinge.max() > .53
        assert np.min(np.abs(hinge - (.43 if side > 0 else .09))) < .01
        assert np.ptp(points(p.shared, "handle")[:, 2]) > 1.5
        assert p.shared.triangles() < P.SHARED_MOST


def test_house_chooses_room_and_frame_before_sharing():
    from fresing_render.core import building_draw as D, building_gen as G

    b = G.make("row", 11, style="plain")
    d = D.draw(b, "close")
    windows = [p for p in d.puts if p.key[0] == "window"]
    variants = [p.key[-1] for p in windows]
    assert 1 < len({v[0] for v in variants}) <= 12
    assert all(v[1] == b.care for v in variants)
    assert variants[0][2] == b.looks["frame"].split()[0]
    assert [p.key for p in D.draw(b, "close").puts] == [p.key for p in d.puts]
    assert not any("room_number" in str(p.key) for p in D.draw(b, "full").puts)


def test_no_masonry_between_bay_and_its_room():
    pytest.importorskip("bpy")  # provides mathutils
    from mathutils.bvhtree import BVHTree
    from fresing_render.core import building_draw as D, building_gen as G

    b = G.make("semi", 8, style="gb_thirties")
    d = D.draw(b, "close")
    bay = next(p for p in d.puts if p.key[0] == "window" and '"box"' in p.key[4] and p.at[1] == 0)
    wall = d.mesh
    tri = wall.fan()
    tags = np.repeat(wall.tag, wall.N)[tri[:, 0]] % P.STEP
    tree = BVHTree.FromPolygons(wall.V.tolist(), tri[tags == P.WHAT["wall"]].tolist(), all_triangles=True)
    mid = (bay.at[0]+bay.key[1]/2, -.06, bay.at[2]+bay.key[2]/2)
    assert tree.ray_cast(mid, (0, 1, 0), .12)[0] is None
    assert tree.ray_cast((bay.at[0]-.12, -.06, mid[2]), (0, 1, 0), .12)[0] is not None


def test_unfurnished_opening_still_has_a_back():
    for width, use in [(.28, "home"), (1.3, "store")]:
        p = P.opening("window", width, 1.4, P.CLOSE, {}, use=use)[1]
        assert points(p.body, 'box')[:, 1].max() > points(p.body, 'glass')[:, 1].max()
        assert not len(points(p.body, 'plants'))


def test_context_preserves_original_keys():
    for level in (P.BLOCK, P.LIGHT, P.FULL):
        kw = dict(level=level, number=7, care="old", frame="steel")
        k, _ = P.single("shutters/board", .5, 1.7, 1, **kw)
        assert k == ("shutters/board", level, .5, 1.7, 1)
        k, _ = P.opening("window", 1., 1.5, words={}, **kw)
        assert k == ("window", 1., 1.5, level, "{}", (.3, .3), 0., "home", 1.)
    assert piece(number=11) is piece(number=23)

def test_bay_side_curtains_hang_from_lid():
    p = piece(number=7, box={"form": "slant", "d": .64}, leaves=4)
    fabric = points(p.body, 'blind')
    sides = fabric[fabric[:, 1] < 0]
    assert len(sides) and np.isclose(sides[:, 2].max(), 1.55-.003)
    assert sides[:, 2].min() > .003
    assert np.ptp(sides[:, 0]) > .5
