"""Task 0858c in Blender: every crane for ships imported and rigged – its moving parts where the maker's kinematics puts them, the hook at
its named poses, no part driven into another while a joint goes over its whole range or from pose to pose."""

from __future__ import annotations

import pytest

pytest.importorskip("bpy")
pytest.importorskip("OCP")

import lifting_rig as LR  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def check_rig(name, tmp_path):
    r = LR.Rigged(name, out=str(tmp_path / "cache"))
    assert r.n_joints == len(r.sheet["joints"]) and r.n_cylinders == len(r.sheet["cylinders"])
    m = LR.measure(r)
    assert m["offset_mm"] < 0.1 and m["angle_deg"] < 0.05 and m["cyl_out_mm"] < 0.1 and m["cyl_bend_deg"] < 0.1, m
    assert max(v[0] for v in LR.hook_errors(r).values()) < 0.01          # m
    assert LR.overlap_changes(r) == []


def check_sweep(name, tmp_path):
    r = LR.Rigged(name, out=str(tmp_path / "cache"))
    assert LR.clash_rows(r, LR.sweep_animation(r)) == []


def check_poses(name, tmp_path):
    r = LR.Rigged(name, out=str(tmp_path / "cache"))
    assert LR.clash_rows(r, LR.pose_tour(r, seconds=0.6)) == []


@pytest.mark.parametrize("name", ["SC-10", "AF-25"])
def test_rig(name, tmp_path):
    check_rig(name, tmp_path)


@pytest.mark.parametrize("name", ["SC-10", "AF-25"])
def test_every_joint_over_its_whole_range(name, tmp_path):
    check_sweep(name, tmp_path)


@pytest.mark.parametrize("name", ["AF-25"])
def test_from_pose_to_pose(name, tmp_path):
    check_poses(name, tmp_path)
