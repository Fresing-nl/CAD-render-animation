"""Real Blender (background), task 0803a: Ctrl+Z and redo round a Build with a load that swings on the hook. Blender as a
Python module keeps no undo stack, this one does.

* the workshop's crane with a Lively load: Build, then Ctrl+Z – the hook hangs straight, no key is left – and redo – it
  swings exactly as before; then Stop, Ctrl+Z (it swings again), Build again (the same swing), Ctrl+Z twice, redo twice;
* after every step every object's pointers are objects and actions of the project (nothing freed is left behind);
* the choice (Load swings) itself goes back and comes again.

    blender --background --python-exit-code 1 --python tools/ui_test_swing_undo.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "swingundo",
    "checks": 11,
    "run": "background",
    "about": ("Real Blender, background: Ctrl+Z and redo round Build and Stop with a load that swings on the hook – "
              "straight, swinging as before, nothing freed left behind (ui_test_swing_undo.py)"),
}

import importlib
import traceback

import addon_utils
import bpy
import numpy as np

RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, detail, flush=True)


def main():
    pk = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    addon_utils.enable(pk, default_set=True)
    mod = lambda n: importlib.import_module(pk + "." + n)  # noqa: E731
    animation, joints, WC = mod("blender.animation"), mod("blender.joints"), mod("blender.workshop_crane")
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    root = WC.make(sc, WC.core.Crane(name="Crane", span=10, length=16, rail_z=6, capacity_t=10, girders=2,
                                     supports="COLUMNS"))
    bpy.context.view_layer.update()
    bridge, hoist = (WC.joint(sc, root, k).name for k in ("bridge", "hoist"))
    a = sc.fresing.animations.add()
    a.name, a.fps = "A", "24"
    for t, d, to in ((0.0, 1.5, 3.0), (3.9, 0.1, 3.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", bridge, t, d, to

    def scene():
        return bpy.context.scene

    def places():
        """The hook's place at some frames."""
        s, out = scene(), []
        for f in (20, 40, 55, 80):
            s.frame_set(f)
            out.append(np.array(joints.find(s, hoist).motion.matrix_world))
        s.frame_set(1)
        return np.array(out)

    def lean():
        """How far the hook turns from straight in those frames."""
        return float(np.abs(places()[:, :3, 2] - np.array([0.0, 0.0, -1.0])).max())

    def sound():
        """Every object's parent, action and constraint targets are in the project; the hoist's frame is one of them."""
        obs, acts = set(bpy.data.objects), set(bpy.data.actions)
        for o in scene().objects:
            ad = o.animation_data
            if (o.parent is not None and o.parent not in obs) or (ad and ad.action and ad.action not in acts) or \
                    any(getattr(c, "target", None) is not None and c.target not in obs for c in o.constraints):
                return False
        return joints.find(scene(), hoist).frame in obs

    def push(msg):
        bpy.ops.ed.undo_push(message=msg)

    push("Made")
    push("Ready")
    joints.find(scene(), hoist).swing = "LIVELY"
    push("Lively")
    animation.bake(scene(), scene().fresing.animations["A"])
    scene().frame_set(1)
    push("Build")
    first = places()
    check("Build: the load swings", lean() > 0.03, f"{lean():.3f}")
    scene().frame_set(1)

    bpy.ops.ed.undo()
    f = joints.find(scene(), hoist).frame
    check("Ctrl+Z: it hangs straight, no key left", lean() < 1e-6 and not any(f.delta_rotation_euler)
          and (f.animation_data is None or f.animation_data.action is None), f"{lean():.6f}")
    check("… nothing freed left behind", sound())
    check("… the choice is still Lively", joints.find(scene(), hoist).swing == "LIVELY")
    bpy.ops.ed.redo()
    check("Redo: it swings as before", np.abs(places() - first).max() < 1e-6 and sound())

    animation.clear_keys(scene(), forget=True)
    push("Stop")
    check("Stop: straight", lean() < 1e-6)
    bpy.ops.ed.undo()
    check("Ctrl+Z after Stop: it swings again", np.abs(places() - first).max() < 1e-6 and sound())
    animation.bake(scene(), scene().fresing.animations["A"])
    scene().frame_set(1)
    push("Build again")
    check("Build again: the same swing", np.abs(places() - first).max() < 1e-6)
    bpy.ops.ed.undo()
    bpy.ops.ed.undo()
    bpy.ops.ed.undo()
    check("Three times Ctrl+Z: before the choice (a new crane: Calm)", joints.find(scene(), hoist).swing == "CALM" and lean() < 1e-6
          and sound(), joints.find(scene(), hoist).swing)
    bpy.ops.ed.redo()
    bpy.ops.ed.redo()
    check("Redo twice: built and swinging", np.abs(places() - first).max() < 1e-6 and sound())
    animation.clear_keys(scene(), forget=True)
    check("Stop at the end: straight", lean() < 1e-6 and sound())


try:
    main()
except Exception:  # noqa: BLE001
    traceback.print_exc()
    RES.append(False)
print(f"RESULT {sum(RES)}/{len(RES)}", flush=True)
if not RES or not all(RES):
    raise SystemExit(1)
