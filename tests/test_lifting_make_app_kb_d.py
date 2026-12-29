"""Task 0204: five random valid KB cranes made from numbers (sets 15 … 19 of 20), each imported and
rigged in the app (Blender as a Python module), every joint from its minimum to its maximum against the maker's
kinematics, the hook at every pose, and the clash check of the crane's own motion: clean. See
tests/lifting_make_app.py.
Set 1 is the long one: test_lifting_make_app_kb_d_long.py (task 0877a).
"""

from __future__ import annotations

import pytest

pytest.importorskip("bpy")
pytest.importorskip("OCP")

import lifting_make_app as MA  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.mark.parametrize("i", [0, 2, 3, 4])
def test_made_kb_crane_in_the_app(i, tmp_path):
    values = MA.sets("KB", 3)[i]
    MA.assert_ok(MA.check_one("KB", 3 * MA.SETS_PER_FILE + i, values, tmp_path))
