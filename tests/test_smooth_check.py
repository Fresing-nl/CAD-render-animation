"""The check for smooth surfaces (task 0891b, ``tools/smooth_check.py``): true shapes give nothing, a drawn fault is found where it is."""
import math
import os
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import smooth_check as C  # noqa: E402

from fresing_render.core.vehicles import machine_kit as K  # noqa: E402
from fresing_render.core.vehicles.kit import TOP, part, revolve  # noqa: E402


def body(f, b):
    return K.cast("b", "body", K.Sd(f, [-q for q in b], b), .009)


def sheet(height, n=80, long=.8):
    """A panel seen from above whose height is ``height(x)``, its normals as true as the formula."""
    x, y = np.meshgrid(np.linspace(-long / 2, long / 2, n), np.linspace(-.2, .2, 21), indexing="ij")
    V = np.stack([x, y, height(x)], 2).reshape(-1, 3)
    d = (height(x + 1e-5) - height(x - 1e-5)) / 2e-5
    N = np.stack([-d, 0 * d, 1 + 0 * d], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(20), indexing="ij")
    F = np.stack([i * 21 + j, (i + 1) * 21 + j, (i + 1) * 21 + j + 1, i * 21 + j + 1], 2).reshape(-1, 4)
    p = part("SHEET", "body", V, K.tris(F), 60)
    p.V, p.T, p.N = V, K.tris(F), N / np.linalg.norm(N, axis=1)[:, None]
    return p


def torus(R=.3, r=.08, n=64, k=32):
    a, b = (q * 2 * math.pi / m for q, m in zip(np.meshgrid(np.arange(n), np.arange(k), indexing="ij"), (n, k)))
    V = np.stack([(R + r * np.cos(b)) * np.cos(a), (R + r * np.cos(b)) * np.sin(a), r * np.sin(b)], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    at = lambda i, j: (i % n) * k + j % k                                            # noqa: E731
    return part("TORUS", "body", V, K.tris(np.stack([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], 2).reshape(-1, 4)), 60)


TRUE = {
    "cylinder": lambda: revolve("CYLINDER", "body", [(0, .3), (.2, .3), (.2, -.3), (0, -.3)], 48, "z"),
    "ball": lambda: revolve("BALL", "body", [(.2 * math.sin(q), .2 * math.cos(q)) for q in np.linspace(0, math.pi, 25)], 48, "z"),
    "torus": torus,
    "cast ball": lambda: body(lambda P: np.linalg.norm(P, axis=1) - .2, [.2] * 3),
    "cast torus": lambda: body(lambda P: np.hypot(np.hypot(P[:, 0], P[:, 1]) - .3, P[:, 2]) - .08, [.38, .38, .08]),
    "cast rod": lambda: K.cast("b", "body", K.rod((0, 0, -.3), (0, 0, .3), .2, .02), .009),
    "arch": lambda: sheet(lambda x: -.5 * x * x),
}


@pytest.mark.parametrize("name", TRUE)
def test_a_true_shape_gives_nothing(name):
    assert [q.text() for q in C.look(TRUE[name]())] == []


def test_a_step_in_a_painted_side_is_found_where_it_is():
    f = C.look(sheet(lambda x: -.5 * x * x + .002 * np.tanh((x - .1) / .016), 160))
    assert f and all(abs(q.at[0] - .1) < q.size / 2 + .02 for q in f)                 # the swing out and back lies round it


def test_a_dent_is_found_where_it_is():
    f = C.look(sheet(lambda x: -.5 * x * x - .0012 * np.exp(-((x + .1) / .02) ** 2), 160))
    assert f and min(abs(q.at[0] + .1) for q in f) < .05


def test_light_that_jumps_on_a_smooth_side_is_found():
    """The fault of the first forklift's back: the shape was right, single points shone another way."""
    p = sheet(lambda x: -.5 * x * x)
    k = np.flatnonzero(np.abs(p.V[:, 0] - .1) < .03)[::3]
    p.N[k] += np.array([.35, 0, 0])
    p.N /= np.linalg.norm(p.N, axis=1)[:, None]
    f = C.look(p)
    assert any(q.kind == "light" and abs(q.at[0] - .1) < .06 for q in f)


def test_points_without_any_direction_are_found():
    p = sheet(lambda x: -.5 * x * x)
    p.N[700:703] = 0
    f = C.look(p)
    assert len(f) == 1 and f[0].kind == "light" and f[0].count == 3 and f[0].much == 90


def test_a_small_slope_beside_big_flats_keeps_a_direction():
    """"Flats keep theirs" left the narrow slopes between them with none (black specks)."""
    from fresing_render.core.vehicles.kit import rounded
    with K.flats_keep():
        for p in (K.rbox("BOX", "body", (.8, .5, .3), (0, 0, 0), .004, 1), K.slab("PLATE", "body", rounded([(-.4, -.3), (.4, -.3), (.4, .3), (-.4, .3)], .02, 2), TOP, 0, .05, .005)):
            assert np.allclose(np.linalg.norm(p.N, axis=1), 1, atol=1e-3), p.name


def test_what_is_meant_is_left_out_and_said_why():
    p = sheet(lambda x: .003 * np.sin(x * 90), 240)
    assert C.look(p)
    p.name = "REAR LAMP LENS"
    f, out = C.check([p])
    assert f == [] and "lamp" in str(out)
