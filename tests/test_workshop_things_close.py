"""The Close-up forms of the things in a workshop (task 0860d round 2; the rule: tasks/0918-close-up-for-what-stands-beside.md)."""

from __future__ import annotations

SECS = 74      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core import workshop_things as T
from fresing_render.core import workshop_things_close as C

LARGE = {"racking", "steel_rack", "bin", "workbench"}      # a bench with its vice, tools and drawers, a skip full of swarf: many things in one
KINDS = [k for k in T.KINDS if k != "trolley"]             # (the trolley's is the library prop's: core/close_trolley.py)


def _of(kind, look=0, **k):
    return C.form(kind, look, levels=2 if kind == "racking" else 0, **k)


def _near_box(kind, look):
    from fresing_render.blender import surroundings as sur
    m = sur._Mesh()
    shapes = T.shapes(kind, look, *T.KINDS[kind].size, True, 2 if kind == "racking" else 0)
    index = {k: i for i, k in enumerate(sorted({s.mat for s in shapes}))}
    for s in shapes:
        m.shape(s, index[s.mat])
    v = np.concatenate(m.verts)
    return v.min(0), v.max(0)


@pytest.mark.parametrize("kind", KINDS)
def test_same_size_and_place_as_the_near_form(kind):
    """The switch of the level must not make a thing jump, grow or shrink."""
    for look in range(min(3, T.KINDS[kind].looks)):
        lo, hi = _near_box(kind, look)
        p = _of(kind, look).arrays()["points"]
        assert np.abs(p.min(0) - lo).max() < 0.045, (look, p.min(0), lo)
        room = (0.045, 0.045, 0.08 if kind == "bin" else 0.045)          # (loose swarf and card on a heap)
        assert (np.abs(p.max(0) - hi) < room).all(), (look, p.max(0), hi)


@pytest.mark.parametrize("kind", KINDS)
def test_drawn_whole(kind):
    """Its budget of triangles, no broken number, every normal to its face's side, every material known."""
    f = _of(kind, 1 % T.KINDS[kind].looks)
    assert 8_000 < f.triangles() <= (250_000 if kind in LARGE else 125_000)
    _sound(f)


def _sound(f):
    a = f.arrays()
    p, n = a["points"], a["normals"]
    assert np.isfinite(p).all() and np.isfinite(n).all()
    assert [k for k in a["names"] if C.spec(k) is None] == []
    for q in a["faces"]:
        c = p[q]
        side = sum(np.cross(c[:, i] - c[:, 0], c[:, i + 1] - c[:, 0]) for i in range(1, q.shape[1] - 1))
        assert (np.einsum("ij,ij->i", side, n[q].mean(1)) >= -1e-12).all()


def test_goods_on_a_pallet():
    for which in range(T.LOADS):
        f = C.load_form(which)
        _sound(f)
        p = f.arrays()["points"]
        assert f.triangles() < 160_000
        assert np.abs(p[:, 0]).max() < 0.64 and np.abs(p[:, 1]).max() < 0.44 and p[:, 2].min() > -0.012, which


def test_the_same_again_and_no_two_alike():
    a, b, c = (C.form("bin", k).arrays()["points"] for k in (0, 0, 1))
    assert np.array_equal(a, b)
    assert a.shape != c.shape or not np.allclose(a, c)


def test_asking_for_close_up_leaves_the_near_form_alone():
    before = T.shapes("workbench", 1001, 2.0, 0.76, 0.9, True)
    T.close_shapes("workbench", 1001)
    assert T.shapes("workbench", 1001, 2.0, 0.76, 0.9, True) == before
    assert not any(isinstance(s, T.Detail) for s in before)
    with pytest.raises(KeyError):
        T.close_shapes("no such thing")
    assert not T._CLOSE[0]


def test_other_sizes():
    """A longer bench, a rack of three levels: drawn at the size asked for."""
    p = C.form("workbench", 0, 2.5, 0.8, 0.95).arrays()["points"]
    assert abs(p[:, 0].max() - 1.25) < 0.04
    f = C.form("racking", 0, 5.5, T.KINDS["racking"].size[1], None, 3)
    assert abs(f.arrays()["points"][:, 0].max() - 2.75) < 0.05


# ------------------------------------------------------------------------------------------------- in Blender
