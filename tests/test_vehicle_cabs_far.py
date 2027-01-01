"""Task 0883b, part 2: the cabs for traffic – as few triangles as agreed, the same outline."""
import pytest

from test_vehicle_cabs import ALL, KINDS, cab, cab_kit, triangles  # its cabs, each made once

import cab_outline  # noqa: E402  (tools/)

SPLIT_FROM = "test_vehicle_cabs"  # a lane run that picks that file picks this one too


@pytest.mark.parametrize("kind,size", ALL)
def test_every_size_keeps_the_far_limits(kind, size):
    assert triangles(cab(kind, size, "light").parts) <= cab_kit.LIGHT == 6500
    assert triangles(cab(kind, size, "distant").parts) <= cab_kit.DISTANT == 900


@pytest.mark.parametrize("level,most", [("light", 35), ("distant", 110)])
@pytest.mark.parametrize("kind", KINDS)
def test_traffic_keeps_the_outline(kind, level, most):
    """Seen from all round, at the size a film shows it: how far its outline is off Normal's, millimetres."""
    got = cab_outline.worst(cab(kind, "", "near").parts, cab(kind, "", level).parts, pixel=cab_outline.PIXEL[level])
    assert max(q[1] for q in got) <= most, got


def test_reflections_are_even_on_a_nearly_flat_panel():
    """A door of a few crooked triangles shines like the full one: its normals change evenly, so the horizon in the paint does not jump from one triangle to the next."""
    import numpy as np
    from fresing_render.core.vehicles.coarse import coarser, shaded
    x, z = np.meshgrid(np.linspace(0, 1, 30), np.linspace(0, 1.4, 40))
    x, z = x.ravel(), z.ravel()
    V = np.stack([x, 1.2 - .04 * (z - .7) ** 2, z], 1)
    N = np.stack([0 * x, np.ones(len(x)), .08 * (z - .7)], 1)
    N[(z > .66) & (z < .72)] += [0, 0, .12]                                                   # a soft pressed line in it
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    i = np.arange(39 * 30).reshape(39, 30)[:, :-1].ravel()
    W = np.concatenate([np.stack([i, i + 30, i + 1], 1), np.stack([i + 1, i + 30, i + 31], 1)])
    used, F, _l = coarser(V, W, .004)
    assert len(F) < len(W) / 10
    got = shaded(V, N, W, V[used], F, N[used])
    want = np.stack([0 * used, np.ones(len(used)), .08 * (V[used, 2] - .7)], 1)
    assert np.degrees(np.abs(got[:, 2] - want[:, 2])).max() < 1.5
