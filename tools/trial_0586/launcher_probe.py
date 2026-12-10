"""Task 0586 (trial only): run inside the app started by the trial's Fresing Render.app; writes what it sees."""
import os
import sys
import time

import bpy

T0 = time.time()


def tick():
    if time.time() - T0 < 12:
        return 1.0
    if not os.path.exists("/tmp/fr_launch.txt"):
        with open("/tmp/fr_launch.txt", "w") as fh:
            fh.write(f"started through the launcher: template={bpy.context.preferences.app_template!r} "
                     f"user_resources={os.environ.get('BLENDER_USER_RESOURCES')} argv={sys.argv[1:4]}\n")
            fh.write(f"window title / screens: {[w.screen.name for w in bpy.context.window_manager.windows]}\n")
            mods = [m for m in bpy.context.preferences.addons.keys() if "fresing" in m]
            fh.write(f"add-ons on: {mods}\n")
    if os.path.exists("/tmp/fr_launch_quit"):
        bpy.ops.wm.quit_blender()
        return None
    return 1.0


bpy.app.timers.register(tick, first_interval=1.0)
