"""The examples of ``tasks/0889/STRADDLE-API.md`` run as they stand there (task 0889e)."""

SECS = 19      # until a run has recorded it (task 1022)
import os
import re

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render                                                                          # noqa: E402

NOTE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks", "0889", "STRADDLE-API.md")


def test_the_notes_examples_run(tmp_path):
    from fresing_render.blender import vehicles as B
    blocks = re.findall(r"```python\n(.*?)```", open(NOTE, encoding="utf-8").read(), re.S)
    assert len(blocks) == 2
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path)
    try:
        g = {"scene": bpy.context.scene}
        for b in blocks:
            exec(compile(b, NOTE, "exec"), g)                                                 # noqa: S102
        assert len(g["a"].blocks) == 3 and len(g["M"].joints_of(g["root"])) == 11
    finally:
        B.FOLDER[0] = None
        fresing_render.unregister()
