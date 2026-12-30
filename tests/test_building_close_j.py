"""1018j. Measure actual vertices and the faces that a look or a place gets."""
import numpy as np
import pytest

from fresing_render.core import building_pieces as P


def piece(level=P.CLOSE, **words):
    return P.opening("window", 1.36, 1.55, level, {"opens": "casement", **words})[1]


def points(pack, tag):
    return pack.V[np.repeat(pack.tag == P.WHAT[tag], pack.N)]


def test_inside_is_behind_both_panes_only_close():
    p = piece()
    assert ("panel", "glass") in p.body.looks
    ys = points(p.body, 'glass')[:, 1]
    assert np.unique(ys).size == 2 and np.isclose(np.ptp(ys), .020)
    assert points(p.shared, 'blind')[:, 1].min() > ys.max()
    assert points(p.shared, 'plants')[:, 1].min() > ys.max()
    for level in (P.FULL, P.LIGHT):
        assert ("panel", "glass") not in piece(level).body.looks
        assert not len(points(piece(level).shared, 'blind'))


def test_ten_dressings_are_different_and_repeatable():
    def curtain(i):
        return points(piece(room_number=i).shared, "blind").tobytes()
    variants = [curtain(i) for i in range(10)]
    assert all(variants) and len(set(variants)) == 10
    assert variants == [curtain(i) for i in range(10)]


def test_profiles_and_old_glass():
    spans = []
    for material in ("timber", "plastic", "aluminium", "steel"):
        p = piece(frame_material=material)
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
    plants = points(p.shared, "plants")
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
