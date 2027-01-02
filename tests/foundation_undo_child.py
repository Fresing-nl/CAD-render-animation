"""0858h independent check in a fresh Blender process, with the undo stack enabled."""

import math
import os
import sys

sys.path.insert(0, sys.argv[1])
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import lead_motions, lifting_foundation, workspaces  # noqa: E402


def seen():
    """Keep only plain values across an undo. Re-read the sheet and every driver on both sides."""
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    s = scene.fresing
    objects = {}
    drivers = []
    for ob in scene.objects:
        objects[ob.name] = (ob.type, ob.parent and ob.parent.name)
        if ob.animation_data:
            for fc in ob.animation_data.drivers:
                assert fc.is_valid, (ob.name, fc.data_path)
                for var in fc.driver.variables:
                    for target in var.targets:
                        assert target.id and target.id.name in scene.objects, ob.name
                        drivers.append((ob.name, fc.data_path, fc.array_index, target.id.name, len(fc.keyframe_points)))
    loads = []
    for load in s.lifting.loads:
        assert load.carrier.name in objects
        sheet = lifting_foundation.report(scene, load)
        assert "SAMPLE" in sheet, sheet
        loads.append((load.name, load.carrier.name, sheet))
    return dict(objects=objects, drivers=sorted(drivers), loads=loads,
                leads=[(m.name, m.position, len(m.stops)) for m in s.lead_motions],
                joints=[(j.name, j.motion.name) for j in s.joints],
                animations=[(a.name, [(b.lead, b.duration) for b in a.blocks]) for a in s.animations])


def same(expected):
    actual = seen()
    for key in actual:
        assert actual[key] == expected[key], (key, actual[key], expected[key])


def reject(expected, reason, **kw):
    try:
        result = bpy.ops.fresing.foundation(**kw)
    except RuntimeError as e:
        assert reason in str(e).lower(), str(e)
    else:
        assert result == {"CANCELLED"}, kw
    same(expected)


def main():
    workspaces.use_all(bpy.context.scene)
    bpy.ops.ed.undo_push(message="Start")
    bpy.ops.ed.undo_push(message="Ready")
    states = [seen()]
    for kind in ("flange", "internal", "yoke"):
        before = states[-1]
        reject(before, "fits", kind=kind, size="S", diameter=6.)
        reject(before, "crane", kind=kind, hooks="ONE")
        reject(before, "crane", kind=kind, hooks="TWO", second="Absent")
        assert bpy.ops.fresing.foundation(kind=kind) == {"FINISHED"}
        bpy.ops.ed.undo_push(message=kind)
        after = seen()
        for key in ("loads", "leads", "animations", "joints"):
            assert len(after[key]) == len(before[key]) + 1, (key, kind)
        assert len(after["drivers"]) > len(before["drivers"])
        assert after["animations"][-1][1] == [(after["leads"][-1][0], 15.)]
        states.append(after)
        assert bpy.ops.ed.undo() == {"FINISHED"}
        same(before)
        assert bpy.ops.ed.redo() == {"FINISHED"}
        same(after)

    for state in reversed(states[:-1]):
        assert bpy.ops.ed.undo() == {"FINISHED"}
        same(state)
    for state in states[1:]:
        assert bpy.ops.ed.redo() == {"FINISHED"}
        same(state)

    # A restored table must still move its own load, even with two similarly named pile lifts.
    sc = bpy.context.scene
    loads = sc.fresing.lifting.loads
    for i, lm in enumerate(sc.fresing.lead_motions):
        start = [load.carrier.matrix_world.translation.copy() for load in loads]
        assert lead_motions.apply(sc, lm, 100.) == 1
        bpy.context.view_layer.update()
        moved = [(load.carrier.matrix_world.translation - old).length > .01 for load, old in zip(loads, start)]
        assert [j for j, changed in enumerate(moved) if changed] == [i], (lm.name, moved)
        lead_motions.apply(sc, lm, 0.)
        bpy.context.view_layer.update()
    # Turn the tool alone over, then the entire assembly. The original dry calculation
    # is no basis for a load number in either pose. Use the upright point on both piles.
    wrong = []
    for i in (0, 1):
        load = loads[i]
        lead_motions.apply(sc, sc.fresing.lead_motions[i], 44.)
        bpy.context.view_layer.update()
        assert "Hook " in lifting_foundation.report(sc, load)
        head = next(child for child in load.carrier.children if child.name.startswith("Foundation · Head"))
        for obj in (head, load.carrier.parent):
            was = obj.rotation_euler.x
            obj.rotation_euler.x = math.pi
            bpy.context.view_layer.update()
            sheet = lifting_foundation.report(sc, load)
            if "Hook " in sheet or "not checked" not in sheet.lower():
                wrong.append((obj.name, sheet.split("Hook ")[-1][:60]))
            obj.rotation_euler.x = was
            bpy.context.view_layer.update()
    assert not wrong, wrong
    print("Three foundation moves restored", flush=True)


main()
