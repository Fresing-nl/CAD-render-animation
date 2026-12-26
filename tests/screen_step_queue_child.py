"""Task 0579d: the render queue's background copy with a Screen step – the app registered, the saved project opened
with ``load_ui=False`` on "another PC" (an empty cache), its animation built again (a queued video's Build), then one
frame rendered with the project's camera.

    python screen_step_queue_child.py <project.blend> <cache folder> <animation> <frame> <out.png>
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main() -> int:
    blend, cache, anim, frame, out = sys.argv[1:6]
    import bpy

    import addon_utils
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    import fresing_render
    from fresing_render.blender import animation, ops_import
    ops_import._ROOT_OVERRIDE[:] = [cache]
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
    sc = bpy.context.scene
    animation.bake(sc, sc.fresing.animations[anim])
    sc.frame_set(int(frame))
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("rendered", out, os.path.exists(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
