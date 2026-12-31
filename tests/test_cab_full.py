"""Task 1017a: the level "Full" of a cab – panels with two sides, no light through a joint, and nothing changed at the other levels."""
import functools
import os
import sys

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit as K, kit, modular, truck_frame as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import cab_light  # noqa: E402
import cab_prints  # noqa: E402

KINDS = list(K.cabs())
SOME = [("long_round", "high"), ("old_bonnet", "day"), ("town", "crew")]


@functools.lru_cache(None)
def cab(kind, size="", level="close"):
    return K.cab(kind, size, level)


def prints():
    was = cab_prints.stored()
    if not was:
        pytest.skip("bake.CODE was raised, the shapes are meant to be others: tests/cab_prints.py --record takes the prints again")
    return was


@functools.lru_cache(None)
def below(kind, size):
    return cab_prints.now(kind, (size,), ("near", "light"))


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("level", ("near", "light"))
def test_nothing_changed_below(kind, level):
    """Against what stood there before this task (all sizes and levels: ``cab_prints.py``)."""
    was = prints()
    size = K.cabs()[kind].sizes[-1].id
    assert cab_prints.differs(was[f"{kind}/{size}/{level}"], below(kind, size)[f"{kind}/{size}/{level}"]) == []


def test_nothing_changed_close_by():
    was = prints()
    for kind, size in SOME:
        assert cab_prints.differs(was[f"{kind}/{size}/close"], cab_prints.now(kind, (size,), ("close",))[f"{kind}/{size}/close"]) == []


@pytest.mark.parametrize("kind,size", SOME)
def test_every_sheet_has_two_sides(kind, size):
    m = cab(kind, size, "full")
    for p in m.parts:
        if p.mat not in K.GLASS and not p.lamp:
            assert not kit.loops(kit.weld(p.V, p.T)[1]), f"{p.name} has an open edge"
    panels = [p for p in m.parts if p.name.startswith("HATCH") and p.mat == "body"] or [p for p in m.parts if p.name.startswith("CAB DOOR") and p.mat == "body"]
    assert panels
    assert kit.triangles(m.parts) <= modular.FULL_MOST["cab"]
    assert kit.triangles(m.parts) > 1.2 * kit.triangles(cab(kind, size).parts)


@pytest.mark.parametrize("kind,size", SOME)
def test_the_outside_stands_where_it_stood(kind, size):
    """Changing the level moves nothing: the same outline."""
    a, b = (np.concatenate([p.V for p in cab(kind, size, level).parts]) for level in ("close", "full"))
    assert np.allclose(a.min(0), b.min(0), atol=2e-3) and np.allclose(a.max(0), b.max(0), atol=2e-3)


def test_the_check_for_light_finds_what_a_game_shows():
    """At Close-up a sheet has one side: a game, which draws no backs, shows daylight behind the bonnet's side."""
    assert cab_light.light("old_bonnet", "sleeper", "close", 1500).backs["BONNET SIDE"] > 1


@pytest.mark.parametrize("kind", KINDS)
def test_every_face_looks_out_and_is_lit_from_there(kind):
    """What a game asks for (his second picture): nothing inside out, no normal against its face, no sheet drawn twice in one place – such a pair is lost on the way over, and light
    came through under the hatch."""
    for p in cab(kind, K.cabs()[kind].sizes[-1].id, "full").parts:
        if p.mat in K.GLASS or p.lamp:
            continue
        P, T = p.V.astype(float), p.T
        F = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        real = np.linalg.norm(F, axis=1) > 1e-9
        assert (np.einsum("ijk,ik->ij", p.N[T], F)[real] > -1e-9).all(), f"{p.name}: lit from behind"
        W, Q = kit.weld(P, T)
        of = kit.together(len(W), Q)
        v = np.einsum("ij,ij->i", W[Q[:, 0]] - W.mean(0), np.cross(W[Q[:, 1]] - W[Q[:, 0]], W[Q[:, 2]] - W[Q[:, 0]]))
        assert min(v[of == k].sum() for k in np.unique(of)) > -1e-7, f"{p.name}: inside out"
        assert len(np.unique(np.sort(Q, 1), axis=0)) > .995 * len(Q), f"{p.name}: drawn twice in one place"


def test_true_sides():
    """A box inside out, and one with a normal the wrong way."""
    box = kit.rbox("BOX", "body", (1, 1, 1), (0, 0, 3), .1, 1)
    turned = kit.replace(box, T=box.T[:, ::-1], N=-box.N)
    got = kit.true_sides(turned)
    assert np.allclose(got.N[got.T].mean(), box.N[box.T].mean(), atol=1e-6) and (np.sort(got.T, 1) == np.sort(box.T, 1)).all()
    assert (np.einsum("ij,ij->i", got.V[got.T].mean(1) - [0, 0, 3], got.N[got.T].mean(1)) > 0).all()
    N = box.N.copy()
    N[box.T[0, 0]] *= -1
    one = kit.true_sides(kit.replace(box, N=N))
    assert len(one.V) > len(box.V) and (np.einsum("ij,ij->i", one.V[one.T].mean(1) - [0, 0, 3], one.N[one.T].mean(1)) > 0).all()
