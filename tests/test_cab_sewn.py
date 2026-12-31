"""1017l · Test the closed pieces on an actual bend, independently of Blender."""

SECS = 31      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import kit
from fresing_render.core.vehicles.cab_inside import _sewn
from fresing_render.core.vehicles.looks.cab_materials import Choice, SEWN


def bend(u, v):
    return np.stack((.32 * np.sin(u / .32), v, .32 * np.cos(u / .32)), -1)


@pytest.mark.parametrize("pattern", ("plain", *SEWN))
def test_cut_follows_a_roll(pattern):
    parts = _sewn.panel("BOLSTER", Choice("cab_grained", pattern), (.264, .36), bend, node="back")
    assert len({p.name for p in parts}) == len(parts)
    for p in parts:
        assert p.node == "back" and p.mat == "cab_grained"
        assert np.isfinite(p.N).all()
        a, b, c = p.V[p.T].transpose(1, 0, 2)
        assert np.linalg.norm(np.cross(b - a, c - a), axis=1).min() > 1e-10
        assert np.sum(a * np.cross(b, c)) > 0
        assert not kit.loops(kit.weld(p.V, p.T, 1e-7)[1])
    radius = np.hypot(parts[0].V[:, 0], parts[0].V[:, 2])
    if pattern in ("diamonds", "buttons", "pipes"):
        assert radius.max() > .324
    for p in parts[1:]:
        assert np.allclose(np.hypot(p.V[:, 0], p.V[:, 2]), .32, atol=.014)
    assert any(_sewn.role(p) == 1 for p in parts) == (pattern in ("piping", "buttons"))
    assert sum(_sewn.role(p) == 2 for p in parts) == (pattern in ("seam", "double", "pipes", "diamonds"))


def test_pitch_is_measured_after_bending():
    def cut(u, v):
        return bend(v, -.5 * u)
    for pitch in (2., 4.5, 12.):
        cloth, thread = _sewn.panel("BAND", Choice("cab_twill", "double", stitch=pitch), (.1, .32), cut)
        # Each closed stitch has eight faces. Its two furthest points are its tips.
        points = thread.V[thread.T].reshape(2, -1, 24, 3)
        distances = np.linalg.norm(points[:, :, :, None] - points[:, :, None, :], axis=-1)
        centres = points.mean(axis=2)
        assert np.allclose(np.diff(centres[:, :, 1], axis=0), -.003)
        assert np.allclose(np.linalg.norm(np.diff(centres, axis=1), axis=-1), pitch / 1000, atol=.00010)
        assert np.allclose(distances.max(axis=(2, 3)), .86*pitch/1000, atol=.00012)


def test_refuse_flattened_cuts_and_hard_surfaces():
    with pytest.raises(ValueError):
        _sewn.panel("PAD", Choice("cab_twill"), (.3, .4), lambda u, v: bend(u, 0*v))
    with pytest.raises(ValueError):
        _sewn.panel("PAD", Choice("cab_oak", "pipes"), (.3, .4), bend)


@pytest.mark.parametrize("pattern", ("seam", "double", "diamonds", "pipes"))
def test_thread_lit_from_the_outside_along_a_tight_bend(pattern):
    def roll(u, v):
        return np.stack((u, .055*np.sin(v/.055), .055*np.cos(v/.055)), -1)
    pad, thread = _sewn.panel("BAND", Choice("cab_smooth", pattern), (.08, .11), roll)
    for part in (pad, thread):
        a, b, c = part.V[part.T].transpose(1, 0, 2)
        assert np.all(np.einsum("ijk,ik->ij", part.N[part.T], np.cross(b-a, c-a)) >= 0)


@pytest.mark.parametrize("pattern", ("diamonds", "buttons", "piping", "pipes"))
def test_allow_exactly_the_remaining_space(pattern):
    def make(remaining):
        return _sewn.panel("BAND", Choice("cab_grained", pattern), (.12, .18), bend, remaining=remaining)
    count = kit.triangles(make(None))
    assert kit.triangles(make(count)) == count
    with pytest.raises(ValueError, match="triangle limit"):
        make(count - 1)


def test_refuse_too_many_diamonds_before_drawing_them():
    with pytest.raises(ValueError, match="triangle limit"):
        _sewn.panel("BAND", Choice("cab_smooth", "diamonds"), (3., 3.), None)
