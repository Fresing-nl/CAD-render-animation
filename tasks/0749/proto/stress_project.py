"""Study 0749 – the PC check's invented ~11,000-part stress topside as a saved project with its joints (timing only).

usage: ~/venv/bin/python stress_project.py <folder>   -> <folder>/stress.blend, <folder>/READY (seconds, counts)
Later: ``projects.register(); bpy.ops.wm.open_mainfile(filepath=<folder>/stress.blend)``.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import projects  # noqa: E402


def main(folder: str) -> None:
    bpy = projects.register()
    from fresing_render.pccheck import stress
    step = os.path.join(folder, "stress_topside.step")
    t = time.time()
    info = stress.make_model(step) if not os.path.isfile(step) else {}
    t_make = time.time() - t
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import workspaces
    workspaces.use_all(bpy.context.scene)
    t = time.time()
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    t_import = time.time() - t
    sc = bpy.context.scene
    with open(os.path.splitext(step)[0] + ".joints.json", encoding="utf-8") as fh:
        sheet = json.load(fh)
    t = time.time()
    n = stress.make_joints(sc, sheet)
    t_joints = time.time() - t
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "stress.blend"))
    out = {"objects": len(sc.objects), "joints": n, "joint_names": [j.name for j in sc.fresing.joints],
           "make_s": round(t_make, 1), "import_s": round(t_import, 1), "joints_s": round(t_joints, 1),
           "placed": info.get("placed")}
    with open(os.path.join(folder, "READY"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
