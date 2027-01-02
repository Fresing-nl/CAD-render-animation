"""The example of the water's edge (task 0864a) on ``test_float.step``, shared by the test tour, the PC check, the tests and
the guide's pictures: a davit on its pile in the sea lowers a crate into the water and lifts it out again, dripping."""

from __future__ import annotations

import bpy
from mathutils import Vector

ANIM = "In and out of the sea"
DOWN, UP, END = 2.0, 3.5, 7.0           # s: the crate is in the water, starts to rise, hangs still again
DEPTH = -3.4                            # m on the hoist
LEFT_OUT = ("BUOY.ASM", "PALLET", "STEEL BLOCK")


def set_up(scene, film: bool = True, bft: float = 5.0) -> dict:
    from . import float_example as X, joints
    X.looks(scene)
    bpy.context.view_layer.update()
    crate = X.named(scene, "CRATE.ASM")
    joints.create(scene, "SLIDE", [crate], crate.matrix_world.translation.copy(), Vector((0.0, 0.0, 1.0)), name=X.HOIST)
    for name in LEFT_OUT:                                       # (they float: task 0840b's own example)
        ob = X.named(scene, name)
        for o in (ob, *ob.children_recursive):
            o.hide_render = True
            o.hide_set(True)
    X.sea(scene, bft, level=X.PILE)
    out = {"crate": crate, "box": X.named(scene, "CRATE BOX"), "davit": X.named(scene, "DAVIT")}
    if film:
        s = scene.fresing
        a = s.animations.add()
        a.name, a.fps, a.tail = ANIM, "25", 3.0
        s.animations_index = len(s.animations) - 1
        for name, start, end, to in (("Into the water", 0.3, DOWN, DEPTH), ("Out again", UP, UP + 1.5, 0.0)):
            b = a.blocks.add()
            b.kind, b.joint, b.name = "JOINT", X.HOIST, name
            b.start, b.duration, b.to_dist = start, end - start, to
        out["animation"] = a
    return out


def test_errors(scene, built: bool = True) -> list:
    """What is wrong with the edges of the example; [] = right."""
    from . import float_example as X, surroundings, water_edge as E
    out = []
    sea = next((o for o in surroundings._objects(scene) if o.get(surroundings.TAG) == "sea"), None)
    if sea is None:
        return ["there is no sea"]
    if built and sea.modifiers.get(E.MOD) is None:
        out.append("the sea does not know what stands in it")
    box, davit = X.named(scene, "CRATE BOX"), X.named(scene, "DAVIT")
    for ob in (box, davit) if built else (davit,):
        if ob.get(E.ON) is None:
            out.append(f"'{ob.name}' stands in the sea and stays dry")
        elif not all(E.is_wrapped(m) for m in ob.data.materials if m is not None) and not any(
                E.is_wrapped(sl.material) for sl in ob.material_slots):
            out.append(f"the look of '{ob.name}' does not get wet")
    if built:
        rate = scene.render.fps
        from . import water_contact
        lift = {}
        for name, sec in (("before", 0.2), ("up", UP + 1.6), ("later", UP + 6.0)):
            if name == "up":
                scene.frame_set(1 + int(UP * rate))       # include contact at the bottom of the dip
            scene.frame_set(1 + int(sec * rate))
            if name == "up" and not water_contact.has_film(scene, box):
                out.append("no wet film on the lifted crate")
            lift[name] = [float(box[k][3]) if k in box else 0.0 for k in (E.HIGH, E.LIFT)]
        if lift["before"][0] > 0.02 or not 0.5 < lift["up"][1] <= lift["up"][0] + 1e-3 or lift["later"][1] > lift["up"][1]:
            out.append(f"the crate does not come out wet and dry again: {lift}")
    return out
