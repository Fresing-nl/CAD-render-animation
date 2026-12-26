"""Task 0349 (Lifting makers): every built-in crane's own poses through the app's clash check – the crane moved from
its first pose through every named pose and back (``lifting_rig.pose_tour``), built and checked: no clash row, a
cylinder's own barrel and rod (a pendant's bar and rod) included since task 0378 (the Set-up window's Check still
leaves them out). Split by kind so no file sets a run's length. Blender as a
module."""

from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import lifting_rig as LR  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def check_own_poses(name, tmp_path):
    r = LR.Rigged(name, out=str(tmp_path / "cache"))
    assert LR.clash_rows(r, LR.pose_tour(r, seconds=0.6)) == []


def half_of(spec: dict, half: int) -> dict:
    """Task 0877a: the first or second half of a pose tour's moves, from the pose the half starts in (each move is in
    one of the two, so together they check every one)."""
    first, *moves = spec["steps"]
    mid = len(moves) // 2
    if half:
        first, moves = dict(first, pose=moves[mid - 1]["pose"]), moves[mid:]
    else:
        moves = moves[:mid]
    t0 = moves[0]["start"]
    return dict(spec, steps=[first] + [dict(m, start=m["start"] - t0) for m in moves])


def check_fixed_hook(name, tmp_path, half=None):
    """Task 0833e: the same with the hook fixed to the boom's end in place of the one on the rope."""
    r = LR.Rigged(name, out=str(tmp_path / "cache"))
    spec = LR.pose_tour(r, seconds=0.6)
    if half is not None:
        spec = half_of(spec, half)
    assert LR.clash_rows(r, spec, fixed=True) == []


@pytest.mark.parametrize("name", ["KB-200"])
def test_every_own_pose_is_clean(name, tmp_path):
    check_own_poses(name, tmp_path)
