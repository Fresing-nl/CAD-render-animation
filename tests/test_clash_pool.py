"""Task 0474: the clash check's pair tests in helper processes, only moving parts and their neighbours.

- ``core.Motion`` gives the same numbers as the (T, P, 4, 4) array it replaces, for every way the check indexes it.
- ``core/clash_pool.Pool``: the answers do not depend on the number of helpers; a helper that fails, stops or hangs
  only costs time; Blender's start-up lines before a helper's first message are skipped; Stop ends the helpers at once.
- The check: the parts no moving body can reach are left out, and the rows are the same as the check of every part in
  one process – with 0, 1, 2 and 3 helpers (a scene of moving arms among many standing posts, some far away).
"""

import math
import os
import pickle
import sys
import time

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from fresing_render.core import clash as core  # noqa: E402
from fresing_render.core import clash_pool  # noqa: E402

MM = 1e-3


# ---------------------------------------------------------------------------
# Motion
# ---------------------------------------------------------------------------

def _mats(T=7, P=9, seed=3):
    """Float32 numbers as Blender gives them; parts 0, 4, 7 move, the rest stand (bit for bit)."""
    rng = np.random.default_rng(seed)
    base = rng.normal(size=(P, 4, 4)).astype(np.float32).astype(np.float64)
    out = np.broadcast_to(base, (T, P, 4, 4)).copy()
    for p in (0, 4, 7):
        out[:, p] = (out[:, p] + rng.normal(size=(T, 4, 4))).astype(np.float32)
        out[0, p] = base[p]
    out[3, 8, 0, 3] += 1e-3                         # a part that moves at one moment only
    out[1:, 2, 1, 1] = 0.123456789                  # not a float32 number: kept exactly too
    out[2:, 5, 2, 2] = 0.5                          # first a float32 number, later not (the reviewer's case)
    out[4:, 5, 2, 2] = 0.1
    out[1:, 6, 0, 0] = -out[0, 6, 0, 0] if out[0, 6, 0, 0] == 0 else out[0, 6, 0, 0]
    return out


def test_motion_gives_the_array_s_numbers():
    a = _mats()
    m = core.Motion.of(a)
    T, P = a.shape[:2]
    assert m.shape == a.shape and m.size == a.size
    assert sorted(m.changing().tolist()) == [0, 2, 4, 5, 7, 8]
    assert m.kind[2] == 2 and m.kind[0] == 1 and m.kind[1] == 0
    idx = np.array([7, 1, 4, 4])
    for key in (0, 3, (0, 5), (2, 4), (0, idx), (slice(1, 5), idx), (slice(None), idx), (slice(2, 6), 3),
                (slice(None), slice(None)), (T - 1,), (slice(None), 8)):
        assert np.array_equal(m[key], a[key]), key
    assert m.reach() == float(np.abs(a[..., :3, 3]).max())
    t = m.take(np.array([8, 0, 3]))
    assert np.array_equal(t[:, :], a[:, [8, 0, 3]])
    back = pickle.loads(pickle.dumps(t))
    assert np.array_equal(back[:, :], a[:, [8, 0, 3]])


def test_motion_set_as_the_array():
    a = _mats()
    m = core.Motion.of(a)
    x = np.eye(4) * 1.0000001
    a[2:5, 1] = x
    m[2:5, 1] = x
    a[:, 0] = a[:, 0] * 1.5
    m[:, 0] = a[:, 0]
    a[0] = a[1]
    m[0] = a[1]
    assert np.array_equal(m[:, :], a)


def test_rigid_groups_of_a_motion_are_the_array_s():
    a = _mats(T=11, P=30, seed=5)
    a[:, 10:20] = a[:, 4][:, None] @ np.linalg.inv(a[0, 4])[None] @ a[0, 10:20]   # move with part 4
    a = a.astype(np.float32).astype(np.float64)
    for reach in (0.0, 50.0):
        assert np.array_equal(core.rigid_groups_of(core.Motion.of(a), reach), core.rigid_groups_of(a, reach))


# ---------------------------------------------------------------------------
# the pool
# ---------------------------------------------------------------------------

def _run(pool, jobs, local=None):
    gen = pool.run("clash_pool._test_job", jobs, {"add": 5} if local is None else local)
    seen = []
    try:
        while True:
            seen.append(next(gen))
    except StopIteration as stop:
        return stop.value, seen


@pytest.mark.parametrize("n", [0, 1, 2])
def test_answers_do_not_depend_on_the_helpers(n):
    with clash_pool.Pool(n) as pool:
        pool.start()
        pool.share("add", 5)
        out, seen = _run(pool, [(i, "pause", 0.4) for i in range(16)])
    assert out == [i * i + 5 for i in range(16)]
    assert seen and all(0.0 <= s <= 1.0 for s in seen) and seen == sorted(seen)
    if n:
        assert pool.stats["helpers"] >= 1 and pool.stats["by_helpers"] >= 1, pool.stats


def test_a_failing_helper_only_costs_time():
    with clash_pool.Pool(2) as pool:
        pool.start()
        pool.share("add", 1)
        out, _ = _run(pool, [(i, "fail") for i in range(5)] + [(9, "pause", 8.0)], {"add": 1})
    assert out == [i * i + 1 for i in range(5)] + [82]
    assert pool.stats["errors"], pool.stats                       # the helpers said so; the master did the jobs


def test_a_helper_that_stops_only_costs_time():
    with clash_pool.Pool(2) as pool:
        pool.start()
        out, _ = _run(pool, [(i, "die") for i in range(4)] + [(9, "pause", 8.0)], {})
    assert out == [i * i for i in range(4)] + [81]
    assert not pool.helpers


def test_a_helper_that_hangs_only_costs_time(monkeypatch):
    monkeypatch.setattr(clash_pool, "ANSWER_TIMEOUT", 1.5)
    t0 = time.monotonic()
    with clash_pool.Pool(1) as pool:
        pool.start()
        out, _ = _run(pool, [(i, "sleep", 60.0) for i in range(3)], {})
    assert out == [i * i for i in range(3)]
    assert time.monotonic() - t0 < 30.0


def test_what_blender_prints_first_is_skipped():
    me = os.path.abspath(clash_pool.__file__)
    code = ("import runpy, sys; print('Blender 5.2.3 LTS (hash 0123) FRW', flush=True); "
            f"sys.argv = [{me!r}, '--helper', '{os.getpid()}', {clash_pool.OWN!r}]; "
            f"runpy.run_path({me!r}, run_name='__main__')")
    with clash_pool.Pool(1, command=[sys.executable, "-s", "-c", code]) as pool:
        pool.start()
        pool.share("add", 2)
        out, _ = _run(pool, [(i, "pause", 0.5) for i in range(12)], {"add": 2})
    assert out == [i * i + 2 for i in range(12)]
    assert pool.stats["by_helpers"] >= 1, pool.stats


def test_stop_ends_the_helpers_at_once():
    pool = clash_pool.Pool(2)
    pool.start()
    gen = pool.run("clash_pool._test_job", [(i, "sleep", 60.0) for i in range(4)] + [(9, "pause", 2.0)], {})
    t0 = time.monotonic()
    while not any(h.job for h in pool.helpers) and time.monotonic() - t0 < 60:
        next(gen)
    procs = [h.proc for h in pool.helpers]
    assert procs
    gen.close()
    t1 = time.monotonic()
    pool.close()
    assert time.monotonic() - t1 < 2.0
    assert all(p.poll() is not None for p in procs)


# ---------------------------------------------------------------------------
# the check: same rows, far parts left out
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def addon():
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _yard(scene):
    """Three arms swinging round posts (two hit a post, one only between two frames) and a slide pushing a bar into a
    wall; 60 standing posts and plates, 40 of them far away (no moving part comes near)."""
    from test_clash_turning import box, keys, part
    for i in range(20):                                   # near: a ring of posts round the arms' pivots
        a = 2 * math.pi * i / 20
        part(scene, f"POST {i}", box((0.45 * math.cos(a) - 0.02, 0.45 * math.sin(a) - 0.02, -0.3),
                                     (0.45 * math.cos(a) + 0.02, 0.45 * math.sin(a) + 0.02, 0.3)))
    for i in range(40):                                   # far: never reached
        part(scene, f"FAR {i}", box((20.0 + i, 5.0, 0.0), (20.3 + i, 5.3, 0.3)))
    wall = part(scene, "WALL", box((1.3, -0.5, -0.2), (1.4, 0.5, 0.2)))
    del wall
    for j, (z, turn) in enumerate(((0.0, 1.0), (0.1, 6.0), (-0.1, 0.4))):
        arm = part(scene, f"ARM {j}", box((0.0, -0.01, z - 0.01), (0.47 if j != 2 else 0.4, 0.01, z + 0.01)))
        keys(arm, "rotation_euler", [(0, 0, 0.05), (0, 0, 0.05 + turn * math.pi)])
    bar = part(scene, "BAR", box((0.9, 0.2, -0.02), (1.25, 0.24, 0.02)))
    keys(bar, "location", [(0, 0, 0), (0.12, 0, 0)])


def _rows(run):
    return sorted((r.kind, r.a, r.b, r.frame_from, r.frame_to, r.t_deep, r.depth) for r in run.rows)


def test_same_rows_with_or_without_helpers(addon, monkeypatch):
    from test_clash_turning import built

    from fresing_render.blender import clash
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 40
    _yard(sc)
    built(sc)

    def check(near_only, helpers):
        monkeypatch.setattr(clash.Check, "near_only", near_only)
        monkeypatch.setattr(clash.Check, "helpers", helpers)
        monkeypatch.setattr(clash.Check, "pool_min", 0)
        monkeypatch.setattr(clash.Check, "pool_near", 0)
        monkeypatch.setattr(clash.Check, "pool_work", 0)
        monkeypatch.setattr(clash.Check, "wait_helpers", True)
        return clash.check(sc, store=False)
    every = check(False, 0)                                   # every part, one process: the check as before
    assert every.stats["left_out"] == 0 and every.stats["helpers"] == 0
    found = {frozenset((r.a, r.b)) for r in every.rows if r.kind == "CLASH"}
    assert any("BAR" in "".join(p) for p in found) and any("ARM 1" in "".join(p) for p in found), found
    for helpers in (0, 1, 2, 3):
        run = check(True, helpers)
        assert run.stats["left_out"] >= 40, run.stats                   # the far posts
        assert _rows(run) == _rows(every), helpers                     # the same rows, bit for bit
        for k in ("pairs", "narrow", "between", "pruned", "apart", "far", "pair_windows"):
            assert run.stats[k] == every.stats[k], (k, helpers)
        if helpers:
            assert run.stats["helpers"] >= 1 and run.stats["jobs"] >= 2, run.stats
            assert run.stats["pool"]["by_helpers"] >= 1, run.stats


def test_stop_during_a_check_ends_its_helpers(addon, monkeypatch):
    from test_clash_turning import built

    from fresing_render.blender import clash
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 40
    _yard(sc)
    built(sc)
    monkeypatch.setattr(clash.Check, "helpers", 2)
    monkeypatch.setattr(clash.Check, "pool_min", 0)
    monkeypatch.setattr(clash.Check, "pool_near", 0)
    monkeypatch.setattr(clash.Check, "pool_work", 0)
    run = clash.Check(sc)
    gen = run.steps()
    shares = []
    while run.pool is None or not run.pool.helpers:
        shares.append(next(gen))
    procs = [h.proc for h in run.pool.helpers]
    for _ in range(3):
        shares.append(next(gen))
    t0 = time.monotonic()
    gen.close()
    assert time.monotonic() - t0 < 1.0
    assert all(p.poll() is not None for p in procs)
    assert shares == sorted(shares)


def test_too_little_memory_for_helpers(addon, monkeypatch):
    """With no free memory to spare, the helpers are ended and the check works alone: the same rows."""
    from test_clash_turning import built

    from fresing_render.blender import clash
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 40
    _yard(sc)
    built(sc)
    for k, v in (("helpers", 0), ("pool_min", 0), ("pool_near", 0), ("pool_work", 0)):
        monkeypatch.setattr(clash.Check, k, v)
    alone = clash.check(sc, store=False)
    monkeypatch.setattr(clash.Check, "helpers", 2)
    monkeypatch.setenv("FRESING_CLASH_FREE_MB", "500")
    run = clash.check(sc, store=False)
    assert run.stats["memory"]["fits"] == 0 and run.stats["pool"]["helpers"] <= 2, run.stats
    assert run.stats["pool"]["by_helpers"] == 0 and run.stats["jobs"] == 1
    assert _rows(run) == _rows(alone)
