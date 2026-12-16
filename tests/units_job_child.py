"""Task 0705: what the render queue's background Blender does with a job's copy (queue_runner.py's steps: the app
registered, the copy opened) – with NO units file, as on the queue's side. Prints the measurement label's text at a
frame and, with an out path, renders that frame small.

    python units_job_child.py <copy.blend> <frame> [<out.png>]
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main() -> int:
    blend, frame = sys.argv[1:3]
    out = sys.argv[3] if len(sys.argv) > 3 else ""
    os.environ.pop("FRESING_UNITS_FILE", None)
    import bpy
    import addon_utils
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    import fresing_render
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
    sc = bpy.context.scene
    sc.frame_set(int(frame))
    from fresing_render.blender import measure
    col = bpy.data.collections.get(measure.COLLECTION)
    for ob in (col.objects if col else ()):
        if ob.type == "FONT":
            print("LABEL", ob.data.body.replace("\n", " | "))
    print("JOBKEY", "fr_units_job" in sc)
    if out:
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("rendered", out, os.path.exists(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
