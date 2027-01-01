"""Loose supports, in metres and tonnes."""
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import dunnage as D


@pytest.mark.parametrize("kind", D.TITLES)
def test_mesh_has_a_foot_and_a_contact(kind):
    p = D.Piece(kind)
    parts = D.draw(p)
    v = np.concatenate([a.V for a in parts])
    assert np.isfinite(v).all() and min(v[:, 2]) == pytest.approx(0, abs=.0001)
    assert max(v[:, 2]) == pytest.approx(p.h, abs=.0001)
    assert 0 < D.area(p) <= p.l * p.w


def test_pressure_and_ribs():
    p = D.Piece("pad", 1, .2, .02)
    assert D.pressure(p, 20)[0] == pytest.approx(.981)
    assert "OVER" in D.message(p, 100)
    assert "guess" in D.message(p, 1)
    assert "OVER" not in D.message(p, 1)
    assert D.area(D.Piece("ribs", 1, .2, .02)) < D.area(p)
    assert D.area(D.Piece("studs", 1, .2, .02)) < D.area(p)


@pytest.mark.parametrize("kind", ["round", "vee", "saddle"])
@pytest.mark.parametrize("radius", [.09, .5, 2.8])
def test_seat_is_tangent(kind, radius):
    p = D.Piece(kind, 1.8, .22, .26, radius)
    y, z = np.array(D.seat(p)).T
    dist = np.hypot(y, z - p.bearing - radius)
    assert min(dist) >= radius - 1e-6
    if kind == "vee":
        assert (p.h - p.bearing + radius * (math.sqrt(1 + p.slope**2) - 1)) > 0
        assert p.bearing - radius * (math.sqrt(1 + p.slope**2) - 1) > 0
    else:
        assert min(dist) == pytest.approx(radius)
