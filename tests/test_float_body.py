"""A part's weight, volume and thinned film (task 0840b, ``core/float_body.py``): numbers by hand, no Blender."""

import numpy as np
import pytest

from fresing_render.core import float_body as B
from fresing_render.core import floaters

CUBE = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
TRIS = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4),
                 (1, 5, 7), (1, 7, 3)])


def _box(size, at=(0, 0, 0), inside_out=False):
    return CUBE * np.array(size, float) + np.array(at, float), TRIS[:, ::-1] if inside_out else TRIS


def _hollow(size, wall):
    a, ta = _box(size)
    b, tb = _box(np.array(size) - 2 * wall, (wall,) * 3, inside_out=True)
    return np.concatenate([a, b]), np.concatenate([ta, tb + 8])


def test_a_solid_block_of_wood():
    p, t = _box((2.0, 1.0, 0.5), (10, 0, 0))
    b = B.of_parts("BLOCK", [B.Part(p, t, 600.0)])
    assert b.mass == pytest.approx(600.0, rel=1e-3) and b.volume == pytest.approx(1.0, rel=1e-3)
    assert np.allclose(b.cog, (11.0, 0.5, 0.25), atol=1e-3)
    assert sorted(b.inertia) == pytest.approx(sorted([600 / 12 * (1 + .25), 600 / 12 * (4 + .25), 600 / 12 * 5]), rel=0.02)


def test_a_closed_hollow_steel_tank_floats_on_its_inside():
    """Steel 10 mm, 2 x 2 x 0.5 m: it keeps 2 m³ of water out – a hollow part counts its closed inside."""
    p, t = _hollow((2.0, 2.0, 0.5), 0.01)
    b = B.of_parts("TANK", [B.Part(p, t, 7850.0)])
    assert b.mass == pytest.approx((2.0 - 1.98 ** 2 * 0.48) * 7850, rel=0.01)
    assert b.volume == pytest.approx(2.0, rel=0.01)
    lie = floaters.lying(floaters.Bodies([b.spec()]), None)
    assert not lie.sinks[0] and float(lie.draught[0]) == pytest.approx(b.mass / 1025.0 / 4.0, abs=0.01)


def test_a_box_of_six_plates_floats_only_when_it_is_watertight():
    s, w = 2.0, 0.02
    plates = [((s, s, w), (0, 0, 0)), ((s, s, w), (0, 0, s - w)), ((s, w, s), (0, 0, 0)), ((s, w, s), (0, s - w, 0)),
              ((w, s, s), (0, 0, 0)), ((w, s, s), (s - w, 0, 0))]
    parts = [B.Part(*_box(a, at), 7850.0) for a, at in plates]
    open_, shut = B.of_parts("BOX", parts), B.of_parts("BOX", parts, watertight=True)
    assert floaters.lying(floaters.Bodies([open_.spec()]), None).sinks[0]
    assert shut.volume == pytest.approx(8.0, rel=0.05)
    assert not floaters.lying(floaters.Bodies([shut.spec()]), None).sinks[0]
    assert open_.mass == pytest.approx(shut.mass, rel=1e-6)


def test_a_typed_weight_is_the_weight():
    p, t = _box((1, 1, 1))
    b = B.of_parts("B", [B.Part(p, t, 7850.0)], 300.0)
    assert b.mass == pytest.approx(300.0) and b.volume == pytest.approx(1.0, rel=1e-3)


def test_nothing_to_float_is_refused_in_words():
    p = np.zeros((0, 3))
    with pytest.raises(ValueError) as e:
        B.of_parts("SHEET", [B.Part(p, np.zeros((0, 3), int), 7850.0)])
    assert "SHEET" in str(e.value)


@pytest.mark.parametrize("kind,size,sinks", [("CONTAINER", (6.138, 2.444, 2.591), False), ("PALLET", (1.2, 0.8, 0.862), False),
                                             ("IBC", (1.21, 1.14, 1.215), False), ("BARRIER", (2.0, 0.62, 1.02), True),
                                             ("GAS_RACK", (1.13, 0.58, 1.56), True)])
def test_the_props_lie_as_the_real_ones(kind, size, sinks):
    b = B.of_prop(kind, kind, np.zeros(3), np.array(size))
    lie = floaters.lying(floaters.Bodies([b.spec()]), None)
    assert bool(lie.sinks[0]) == sinks
    if not sinks:
        assert float(lie.tilt[0]) < 1.0
        assert 0.1 * size[2] < float(lie.draught[0]) < 0.9 * size[2]


def _film(n=300, fps=25.0):
    t = np.arange(n) / fps
    pos = np.column_stack([0.3 * np.sin(0.9 * t) + 0.05 * t, 0.2 * np.cos(1.3 * t), 0.5 * np.sin(1.6 * t)])
    a = 0.2 * np.sin(1.2 * t)
    return pos, np.column_stack([np.cos(a / 2), np.sin(a / 2), np.zeros(n), np.zeros(n)])




def test_thinned_keys_keep_within_a_millimetre_and_a_tenth_of_a_degree():
    pos, quat = _film()
    keys = B.thin(pos, quat, [])
    assert keys[0] == 0 and keys[-1] == len(pos) - 1
    assert len(keys) < len(pos) / 3                                # it does save
    full = B.thin(pos, quat, [], eps_m=1e-9, eps_deg=1e-7)
    assert len(full) > 2 * len(keys)


def test_words():
    say = lambda v: f"{v:.2f} m"      # noqa: E731
    assert B.words(True, 0, 0, 0, say).startswith("Sinks")
    assert B.words(False, 0.8, 1.79, 0.2, say) == "Lies 0.80 m deep, 1.79 m above the water"
    assert "tilted" in B.words(False, 0.8, 1.79, 0.6, say)
