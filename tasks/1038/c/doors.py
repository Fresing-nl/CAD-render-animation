"""Run from the root with the project's Blender Python, optionally naming truck designs."""
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import fresing_render
from fresing_render.blender import vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import spec, truck_frame as F


def check(scene, start, size, drive):
    sp = V.change(start, cab=size, drive=drive)
    lay = F.FRAME.layout(sp)
    case = sp["design"], size, drive
    assert (lay.one("cab"), lay.one("drive")) == (size, drive), case
    root = B.add(scene, sp, parts=True)
    parts = {o[B.PART]: o for o in B._own_objects(root)}
    doors = {k: o for k, o in parts.items() if k in ("door_fl", "door_fr", "door_rl", "door_rr")}
    assert {"door_fl", "door_fr"} <= doors.keys(), case
    parts["cab"].rotation_euler.y = -.1
    for name, door in doors.items():
        door.rotation_euler.z = .4 if name.endswith("l") else -.4
        door.keyframe_insert("rotation_euler", frame=1)
    bpy.context.view_layer.update()
    before = {k: (np.array(o.matrix_basis), np.array(o.matrix_world)) for k, o in doors.items()}
    for quality in ("full", None):
        result = B.change(scene, root, quality=quality)
        assert spec.is_full(result) == bool(quality), case
        bpy.context.view_layer.update()
        now = {o[B.PART]: o for o in B._own_objects(root)}
        for k, door in doors.items():
            assert now[k] == door and door.parent == parts["cab"], (case, k, quality)
            assert door.animation_data.action is not None
            np.testing.assert_allclose([np.array(door.matrix_basis), np.array(door.matrix_world)], before[k], atol=1e-5, rtol=0, err_msg=str((case, k, quality)))
    print(*case, *sorted(doors), flush=True)
    B.remove(scene, root)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    with tempfile.TemporaryDirectory() as folder:
        B.FOLDER[0] = folder
        for design in sys.argv[1:] or [d.id for d in V.designs_of("truck", offered=False) if d.frame is not None]:
            start = V.new("truck", design=design, seed=2)
            for option in F.FRAME.layout(start).f["cab"].options:
                for drive in F.FRAME.layout(start).f["drive"].options:
                    check(bpy.context.scene, start, option.id, drive.id)
    fresing_render.unregister()
