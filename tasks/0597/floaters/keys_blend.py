"""Writes keys.py's thinned keys into 100 objects in Blender 5.2.3 (bpy module) and measures the saved project's size
against the same project without keys, and the same keys unthinned (a key every frame). Prints one JSON line."""
import json
import os
import sys
import tempfile

import bpy
import numpy as np


def build(keys, n, every_frame=False, frames=1801):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i in range(n):
        ob = bpy.data.objects.new(f"floater {i}", None)
        bpy.context.scene.collection.objects.link(ob)
        if keys is None:
            continue
        ob.animation_data_create()
        act = bpy.data.actions.new(f"floater {i}")
        ob.animation_data.action = act
        for c, (path, idx) in enumerate((("location", 0), ("location", 1), ("location", 2),
                                         ("rotation_euler", 0), ("rotation_euler", 1), ("rotation_euler", 2))):
            k = keys[f"{i}_{'l' if c < 3 else 'r'}{c % 3}"]
            if every_frame:
                k = np.column_stack([np.arange(1, frames + 1), np.interp(np.arange(1, frames + 1), k[:, 0], k[:, 1])])
            fc = ob.animation_data.action.fcurve_ensure_for_datablock(ob, path, index=idx) \
                if hasattr(act, "fcurve_ensure_for_datablock") else act.fcurves.new(path, index=idx)
            fc.keyframe_points.add(len(k))
            fc.keyframe_points.foreach_set("co", k.astype(np.float32).ravel())
            fc.update()


def size(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    return os.path.getsize(path)


def main():
    keys = dict(np.load(sys.argv[1]))
    n = int(sys.argv[2])
    d = tempfile.mkdtemp()
    build(None, n)
    empty = size(os.path.join(d, "empty.blend"))
    build(keys, n)
    thinned = size(os.path.join(d, "thinned.blend"))
    nkeys = sum(len(v) for v in keys.values())
    build(keys, n, every_frame=True)
    full = size(os.path.join(d, "full.blend"))
    print(json.dumps({"objects": n, "keys_thinned": nkeys, "file_empty_bytes": empty,
                      "keys_thinned_bytes": thinned - empty, "bytes_per_key": (thinned - empty) / nkeys,
                      "keys_every_frame_bytes": full - empty, "uncompressed": True}))


if __name__ == "__main__":
    main()
