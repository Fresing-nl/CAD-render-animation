"""Task 0858c, cut from test_ship_cranes_app.py (pieces of at most 5 minutes): the knuckle-boom crane for work under water."""

from __future__ import annotations

import pytest

pytest.importorskip("bpy")
pytest.importorskip("OCP")

from test_ship_cranes_app import addon, check_rig, check_sweep  # noqa: E402,F401

SPLIT_FROM = "test_ship_cranes_app"


def test_sk_100_rig(tmp_path):
    check_rig("SK-100", tmp_path)


def test_sk_100_every_joint_over_its_whole_range(tmp_path):
    check_sweep("SK-100", tmp_path)
