"""Set 8 (the longest) of test_lifting_make_app_cc_b.py, cut off by task 0877a."""

from __future__ import annotations

import pytest

pytest.importorskip("bpy")
pytest.importorskip("OCP")

import lifting_make_app as MA  # noqa: E402
SPLIT_FROM = "test_lifting_make_app_cc_b"  # task 0877a: a lane run that picks that file picks this one too


@pytest.fixture(scope="module", autouse=True)
def addon():
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.mark.parametrize("i", [3])
def test_made_cc_crane_in_the_app(i, tmp_path):
    values = MA.sets("CC", 1)[i]
    MA.assert_ok(MA.check_one("CC", 1 * MA.SETS_PER_FILE + i, values, tmp_path))
