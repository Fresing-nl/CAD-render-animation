"""Task 0818a: every way a plant can grow – what each version costs, no leaf loose in the air, the far and the light
version the same plant (outline), odd numbers refused in words. Pure Python (the loose
leaves need Blender's kd-tree).

    ~/venv/bin/python -m pytest -q tests/test_plants_far_0818.py
"""
from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import plant_sets as PS
from fresing_render.core import plant_shapes as P
from fresing_render.core import plant_ways as W

ALL = sorted(PS.plants())
GROWN = [p for p in ALL if PS.plants()[p].way != "dutch"]
LEAFY = [p for p in ALL if PS.plants()[p].kind != "grass" and PS.plants()[p].way not in ("cactus", "rosette", "dead")]
FOLIAGE = ("leaf", "needles")
WOOD = ("bark", "culm")


@pytest.mark.parametrize("name", ALL)
def test_what_a_shape_costs(name):
    p = PS.plants()[name]
    for v in range(p.shapes):
        for lod in ("DETAILED", "LIGHT", "FAR", "VIEW") if v < 2 else ("LIGHT", "FAR"):
            most = 150_000 if p.way == "dutch" and lod == "DETAILED" else 70_000 if p.way == "dutch" and lod == "LIGHT" \
                else W.MOST[lod]                                                # (0814's own near trees cost more)
            assert 0 < PS.shape(name, v, lod).tris <= most, (v, lod)


@pytest.mark.parametrize("name", [p for p in ALL if PS.plants()[p].kind != "grass"])       # (grass ends 45 m away)
def test_the_far_version_is_the_same_plant(name):
    """The same height and width (how full and how bright it looks: ``test_plants_regions_blender_0818.py``)."""
    p = PS.plants()[name]
    for v in range(0, p.shapes, 3):
        near, far = (PS.shape(name, v, lod) for lod in ("DETAILED", "FAR"))
        A, B = near.verts(), far.verts()
        tall = np.ptp(A[:, 2])
        high = [np.percentile(V[:, 2], 98) for V in (A, B)]              # (one sprig may stand out of either)
        assert abs(high[0] - high[1]) < 0.09 * tall, high
        wide = [np.percentile(np.hypot(V[:, 0], V[:, 1]), 98) for V in (A, B)]
        assert 0.75 < wide[1] / wide[0] < 1.35, wide


@pytest.mark.parametrize("lod", ["DETAILED", "LIGHT", "FAR"])
@pytest.mark.parametrize("name", [p for p in LEAFY if PS.plants()[p].way != "dutch"])
def test_no_leaf_is_loose_in_the_air(name, lod):
    """0814's test for every new way: a leaf's foot lies nearer to drawn wood (a palm's: to its frond) than the leaf is
    long. The far version draws no twigs: there a leaf lies within the plant's light version."""
    pytest.importorskip("bpy")
    from mathutils import kdtree
    b = PS.shape(name, 1, lod)
    V = b.verts()
    F = np.concatenate([f for f, m, _u in b._f if m.startswith(FOLIAGE) and f.shape[1] == 4] or [np.zeros((0, 4), int)])
    T3 = [f for f, m, _u in b._f if m.startswith(FOLIAGE) and f.shape[1] == 3]
    if T3:
        T3 = np.concatenate(T3)
        F = np.concatenate([F, np.column_stack([T3, T3[:, -1]])])
    assert len(F) > (100 if lod == "FAR" else 400)
    ends = V[F[:, 0]], V[F[:, -1]]
    length = np.linalg.norm(V[F].max(1) - V[F].min(1), axis=1)
    if lod == "FAR":
        L = PS.shape(name, 1, "LIGHT").verts()
        W_, size = L, 0.05
    else:
        out = []
        for f, m, _u in b._f:
            if m.startswith(WOOD) or PS.plants()[name].way == "palm":
                for i in range(f.shape[1]):
                    a, c = V[f[:, i]], V[f[:, (i + 1) % f.shape[1]]]
                    n = np.ceil(np.linalg.norm(c - a, axis=1) / 0.04).astype(int) + 1
                    k = np.repeat(np.arange(len(a)), n)
                    t = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(np.maximum(n - 1, 1), n)
                    out.append(a[k] + (c - a)[k] * t[:, None])
        W_, size = np.concatenate(out), 0.02
    if PS.plants()[name].way == "palm" and lod != "FAR":
        return _one_piece(b)
    W_ = W_[np.unique(np.floor(W_ / size).astype(np.int64), axis=0, return_index=True)[1]]
    tree = kdtree.KDTree(len(W_))
    for i, w in enumerate(W_.tolist()):
        tree.insert(w, i)
    tree.balance()
    pick = np.random.default_rng(1).choice(len(F), min(3000, len(F)), replace=False)
    d = np.min([[tree.find(q)[2] for q in e[pick].tolist()] for e in ends], axis=0)
    over = d > np.maximum(length[pick], 0.03)
    assert not over.any(), f"{over.sum()} of {len(pick)} loose, the worst {d[over].max():.3f} m from a twig"


def _one_piece(b):
    """A palm: every leaflet's foot lies on a frond's rib – no foot further from another leaflet or a stalk than 12 cm. (A
    stalk's own pieces hang together by their corners.)"""
    from mathutils import kdtree
    V = b.verts()
    part = np.arange(len(V))                                # the lowest corner of the piece each corner belongs to
    faces = [f for f, m, _u in b._f if m.startswith("leaf")]
    for _ in range(14):
        for f in faces:
            low = part[f].min(1)
            for c in range(f.shape[1]):
                np.minimum.at(part, f[:, c], low)
    leafy = np.unique(np.concatenate([f.ravel() for f in faces]))
    piece, size = np.unique(part[leafy], return_counts=True)
    feet = piece[size == 4]                                 # a leaflet: four corners, its foot the first
    assert len(feet) > 100
    tree = kdtree.KDTree(len(V))
    for i, q in enumerate(V.tolist()):
        tree.insert(q, i)
    tree.balance()
    for k in feet[::7]:
        near = [i for _p, i, _d in tree.find_n(V[k].tolist(), 24) if not k <= i < k + 4]
        assert near and min(np.linalg.norm(V[k:k + 4] - V[i], axis=1).min() for i in near) < 0.12, V[k]


@pytest.mark.parametrize("way", sorted(W.WAYS))
def test_every_way_grows_from_its_own_numbers(way):
    a, b, c = W.grow(way, None, 3), W.grow(way, None, 3), W.grow(way, None, 4)
    assert np.array_equal(a.verts(), b.verts()) and (a.tris != c.tris or not np.array_equal(a.verts(), c.verts()))
    for lod in P.LODS:
        V = W.grow(way, None, 5, lod).verts()
        assert np.isfinite(V).all() and V[:, 2].min() > -0.8        # (leaves at the foot dip in)


@pytest.mark.parametrize("way", sorted(k for k, v in W.WAYS.items() if isinstance(v, W.Crown)))
def test_large_and_small_numbers_stay_inside_the_limits(way):
    """What a set may well ask for: half and one and a half times the size, many more twigs, few roots."""
    n = W.WAYS[way]
    for own in ({"twigs": n.twigs * 4}, {"height": n.height * 0.6, "radius": n.radius * 0.6, "base": n.base * 0.5},
                {"height": n.height * 1.5, "radius": n.radius * 1.4, "base": n.base * 1.4}, {"roots": 2}, {"near": 1.5}):
        for lod in ("LIGHT", "FAR", "VIEW") if "twigs" not in own else ("DETAILED", "LIGHT", "FAR"):
            b = W.grow(way, own, 2, lod)
            assert 0 < b.tris <= W.MOST[lod] and np.isfinite(b.verts()).all(), (own, lod)


def test_odd_numbers_are_refused_in_words():
    for way, own in (("moss", {}), ("palm", {"petals": 3}), ("palm", {"height": -4.0}), ("palm", {"height": 0}),
                     ("tree", {"height": float("nan")}), ("tree", {"twigs": 10 ** 9}), ("tree", {"twigs": 2.5}),
                     ("tree", {"form": "square"}), ("tree", {"twig": (0.5, 0.1)}), ("tree", {"mat": 3}),
                     ("tree", {"top": 0.0}), ("tree", {"base": 0}), ("tree", {"base": 40.0}), ("thick", {"fold_up": 0.0}),
                     ("stilts", {"root_high": 0.0}), ("rosette", {"leaves": 0}), ("cactus", {"ribs": 0}),
                     ("rosette", {"leaves": 20_000}), ("palm", {"fronds": 5000}), ("culms", {"stems": 0}), ("palm", {"fan": 2}), ("cactus", {"trunk": "thick"})):
        with pytest.raises(W.WayError):
            W.grow(way, own)
    with pytest.raises(W.WayError):
        W.grow("palm", None, 1, "HUGE")
    for way, own, lod in (("palm", {"fronds": 380}, "FAR"), ("cactus", {"ribs": 90}, "DETAILED")):
        with pytest.raises(W.WayError, match="triangles"):                    # too much of it: said, with the number
            W.grow(way, own, 1, lod)
    for bad in (("nothing", 0), ("oak", 99), ("oak", -1), ("oak", True)):
        with pytest.raises(PS.PlantError):
            PS.shape(*bad)
