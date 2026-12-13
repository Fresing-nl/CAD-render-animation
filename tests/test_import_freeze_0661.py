"""Task 0661: an import into a crane project, and a big model made the load, no longer freeze the app.

The causes (measured in the task's report): the 3D view's outlines worked out the 3-D support of every obstacle again
(11.5 s for 1,649 parts on every change), and "Use selected parts" built a whole-scene part tree for every part
(21,024 trees, 167 s). Here: the shortcuts give the same answers as the long way, the obstacles are worked out once,
and a load of a few hundred parts builds the part tree a fixed number of times – not once per part."""

from __future__ import annotations

import os
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting_drawing as LD  # noqa: E402

registered = T.registered


def _lp():
    from fresing_render.blender import lifting_plan as LP
    return LP


def _support_values(p, dirs):
    return (np.asarray(p, float).reshape(-1, 3) @ dirs.T).max(axis=0)


# --- the shortcuts give the long way's answers ----------------------------------------------------------------------

def test_support_in_blocks_is_the_same_as_at_once(monkeypatch):
    LP = _lp()
    rng = np.random.default_rng(3)
    p = rng.normal(size=(20000, 3)) * [3.0, 1.0, 0.4]
    whole = p[np.unique(np.argmax(LP._DIRS @ (p - p.mean(axis=0)).T, axis=1))]
    monkeypatch.setattr(LP, "SUPPORT_BLOCK", 50000)             # many small blocks
    got = LP.support(p)
    assert sorted(map(tuple, got)) == sorted(map(tuple, whole))


def test_reaching_drops_the_inside_sets_and_keeps_the_support():
    LP = _lp()
    rng = np.random.default_rng(7)
    outer = [rng.random((400, 3)) * [4, 2, 1] + [x, 0, 0] for x in (0.0, 3.0, 6.0)]
    inner = [rng.random((300, 3)) * 0.3 + [1.5 + 0.2 * i, 0.8, 0.4] for i in range(30)]   # pistons inside the block
    zs = outer + inner
    kept = LP._reaching(zs)
    assert len(kept) < len(zs) and len(kept) >= 3
    want = _support_values(np.vstack(zs), LP._DIRS)
    assert np.allclose(_support_values(np.vstack(kept), LP._DIRS), want)
    merged = LP._merged([("Engine", "load", None, z) for z in zs])
    assert len(merged) == 1
    assert np.allclose(_support_values(merged[0][3], LP._DIRS), want)


def test_crane_parts_are_never_merged():
    LP = _lp()
    z = np.eye(3)
    items = [("Boom", "boom", "luff", z), ("Base", "carrier", None, z + 1), ("Skid", "load", "hoist", z),
             ("Skid 2", "load", "hoist", z + 2)]
    got = LP._merged(items)
    assert [i[0] for i in got] == ["Boom", "Base", "Skid"]


def test_outline_in_blocks_is_the_same_as_at_once(monkeypatch):
    rng = np.random.default_rng(5)
    p = rng.normal(size=(60000, 2)) * [5.0, 1.0]
    a = np.linspace(0.0, 2.0 * np.pi, LD.DIRECTIONS, endpoint=False)
    d = np.stack([np.cos(a), np.sin(a)], axis=1)
    want = set(map(tuple, p[np.unique(np.argmax(d @ p.T, axis=1))]))
    got = np.asarray(LD.outline(p), float).reshape(-1, 2)
    assert set(map(tuple, got)) <= want and len(got) >= 0.9 * len(want)


def test_the_flat_outline_holds_every_point():
    LP = _lp()
    rng = np.random.default_rng(9)
    v = rng.random((5000, 3)) * [3.0, 2.0, 1.0] + [10.0, -4.0, 2.0]
    f = LP._flat(v)
    assert np.allclose(f[:, 2], v[:, 2].min())
    xy = f[:, :2]
    assert set(map(tuple, xy)) <= set(map(tuple, v[:, :2]))           # its corners are points of the part
    nxt = np.roll(xy, -1, axis=0)
    e = nxt - xy
    cross = e[:, 0][:, None] * (v[None, :, 1] - xy[:, 1][:, None]) - e[:, 1][:, None] * (v[None, :, 0] - xy[:, 0][:, None])
    assert (cross >= -1e-9).all() or (cross <= 1e-9).all()             # every point on one side of every edge


# --- in the app (Blender as a module) -------------------------------------------------------------------------------

def _copies(sc, n):
    """``n`` copies of the model's parts, in its own sub-assemblies: a bigger model in a second."""
    from fresing_render.blender import build, logic
    root = next(r for r in build.model_roots(sc) if "AT-" not in str(r.get(build.PROP_NAME, r.name)))
    parts = [o for o in logic.descendants(root) if o.type == "MESH" and o.get(build.PROP_KIND) == "part"]
    made = []
    for i in range(n):
        src = parts[i % len(parts)]
        ob = src.copy()
        sc.collection.objects.link(ob)
        ob.parent = src.parent
        ob.matrix_world = src.matrix_world.copy()
        ob[build.PROP_NAME] = f"{src.get(build.PROP_NAME, src.name)} COPY {i}"
        made.append(ob)
    bpy.context.view_layer.update()
    return root, parts + made


def test_a_big_load_builds_the_part_tree_a_few_times_not_per_part(monkeypatch):
    from fresing_render.blender import lifting as BL, lifting_rig as RG, logic
    LP = _lp()
    sc = T._new()
    c = T._crane(sc)
    _root, parts = _copies(sc, 300)
    n = [0]
    real = logic.Tree.__init__

    def counted(self, *a, **k):
        n[0] += 1
        real(self, *a, **k)

    monkeypatch.setattr(logic.Tree, "__init__", counted)
    t = time.perf_counter()
    ld = BL.new_load(sc, parts, "Big load")
    assert len(BL.load_parts(ld)) == len(parts)
    assert BL.load_of_object(sc, parts[-1]) == ld
    RG.ignored(sc, ld)
    LP.forget()
    got = LP.outlines(sc, c, ld)
    took = time.perf_counter() - t
    assert n[0] <= 3, f"the part tree was built {n[0]} times for a load of {len(parts)} parts"
    assert len(got["load"]) == 1                     # the load's parts drawn as one outline
    assert took < 30.0, took                         # was minutes for 1,752 parts (generous: a busy runner)
    with pytest.raises(ValueError):
        BL.new_load(sc, parts[3:5], "Again")         # a part already in a load is still refused


def test_obstacles_are_worked_out_once(monkeypatch):
    """A crane project with a model beside it: the 3D view's outlines draw every part of the model as an obstacle.
    After a change (the clearance and the parts worked out again) the obstacles' outlines come from what was kept."""
    from fresing_render.blender import lifting_zones as LZ
    LP = _lp()
    sc = T._new()
    c = T._crane(sc)
    _copies(sc, 200)
    LP._OBST.clear()
    LZ.forget()
    LP.forget()
    first = LP.outlines(sc, c, None)
    assert first["obstacles"], "no obstacles drawn"
    n = [0]
    real = LP._flat

    def counted(v):
        n[0] += 1
        return real(v)

    monkeypatch.setattr(LP, "_flat", counted)
    LZ.forget()
    LP.forget()
    t = time.perf_counter()
    again = LP.outlines(sc, c, None)
    took = time.perf_counter() - t
    assert n[0] == 0, f"{n[0]} obstacles worked out again"
    assert len(again["obstacles"]) == len(first["obstacles"])
    assert took < 30.0, took


def test_the_kept_points_go_at_a_load_undo_or_redo():
    """Another project's mesh can have the same name and size: what was kept per mesh goes with ``lifting.forget``
    (load_post, undo_post, redo_post) – and only then."""
    from fresing_render.blender import lifting as BL
    LP = _lp()
    LP._SUPPORT["x"] = (3, np.zeros((3, 3)))
    LP._OBST["y"] = np.zeros((3, 3))
    LP.forget()
    assert "x" in LP._SUPPORT and "y" in LP._OBST
    BL.forget()
    assert not LP._SUPPORT and not LP._OBST
