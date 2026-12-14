"""Task 0579b0: what the render queue's background Blender does with a project that has a screen (queue_runner.py's
steps: the app registered, the saved copy opened with ``load_ui=False``) – on "another PC": an empty cache. Then one
frame rendered with the project's own camera and settings.

    python screens_queue_child.py <project.blend> <cache folder> <frame> <out.png>
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main() -> int:
    blend, cache, frame, out = sys.argv[1:5]
    import bpy

    import addon_utils
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    import fresing_render
    from fresing_render.blender import ops_import
    ops_import._ROOT_OVERRIDE[:] = [cache]
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
    sc = bpy.context.scene
    sc.frame_set(int(frame))
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("rendered", out, os.path.exists(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
