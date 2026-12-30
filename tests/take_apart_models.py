"""The assemblies the take-apart tests of task 1000a play: ``MODELS[name](load) -> (scene, target)``; ``load(file)`` gives a
fresh project with the STEP file of ``tests/data`` in it. Half of them hang on something: joints, stacks, cylinders,
mechanisms, copies. All public test models."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def ob(sc, name, n=0, under=None):
    hits = sorted((o for o in sc.objects if o.get("fr_name") == name and
                   (under is None or under in _ups(o))), key=lambda o: str(o.get("fr_uid")))
    return hits[n]


def _ups(o):
    out = []
    while o is not None:
        out.append(o)
        p = o.get("fr_cad_parent")
        o = p if isinstance(p, bpy.types.Object) else o.parent
    return out


def _update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def scissor(sc):
    from fresing_render.blender import linkages
    arms = [ob(sc, f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    return linkages.create(sc, "SCISSOR", [[a] for a in arms] + [[ob(sc, "LIFT.PLATFORM.ASM")]],
                           base=ob(sc, "LIFT.BASE.ASM"))


def lift_cylinder(sc):
    from fresing_render.blender import cylinders
    phi = math.radians(15.0)
    c, _n = cylinders.create(sc, [ob(sc, "LIFT.CYL.BARREL")], [ob(sc, "LIFT.CYL.ROD")],
                             (Vector((0.45, -0.08, 0.1)), Y, ob(sc, "LIFT.BASE.CYL.PIN")),
                             (Vector((0.75 * math.cos(phi), -0.08, 0.1 + 0.75 * math.sin(phi))), Y,
                              ob(sc, "LIFT.CYL.PIN")))
    c.closed_length, c.full_stroke = 0.30, 0.4
    return c


def lift(load):
    sc = load("test_linkage_a.step")
    return sc, ob(sc, "LIFT.ASM")


def lift_moving(load):
    sc = load("test_linkage_a.step")
    scissor(sc)
    lift_cylinder(sc)
    _update()
    return sc, ob(sc, "LIFT.ASM")


def lift_drives(load):
    """The cylinder drives the lift: its stroke is the length between its pins."""
    from fresing_render.blender import cylinders
    sc = load("test_linkage_a.step")
    scissor(sc)
    c = lift_cylinder(sc)
    cylinders.set_mode(sc, c, "DRIVE")
    _update()
    return sc, ob(sc, "LIFT.ASM")


def fourbar(load):
    from fresing_render.blender import linkages
    sc = load("test_linkage_a.step")
    crank = ob(sc, "FOURBAR.CRANK.ASM")
    linkages.create(sc, "FOURBAR", [[ob(sc, "FOURBAR.COUPLER.ASM")], [ob(sc, "FOURBAR.ROCKER.ASM")], [crank]],
                    base=ob(sc, "FOURBAR.BASE.ASM"), drive=crank)
    _update()
    return sc, ob(sc, "FOURBAR.ASM")


def slider(load):
    from fresing_render.blender import linkages
    sc = load("test_linkage_a.step")
    linkages.create(sc, "SLIDER", [[ob(sc, n)] for n in ("CRANK.CRANK.ASM", "CRANK.ROD.ASM", "CRANK.PISTON.ASM")],
                    base=ob(sc, "CRANK.BASE.ASM"))
    _update()
    return sc, ob(sc, "CRANK.ASM")


def _luffer(sc):
    from fresing_render.blender import cylinders, joints
    arm = ob(sc, "ARM.ASM")
    joints.create(sc, "ROTATE", [arm], Vector((0.3, 0.6, 1.8)), Y, name="Luff")
    ys = lambda o: sum((o.matrix_world @ Vector(c)).y for c in o.bound_box) / 8.0      # noqa: E731
    meshes = {}
    for o in sc.objects:
        if o.get("fr_name") in ("CYL.BARREL", "CYL.ROD"):
            m = next(d for d in o.children_recursive if d.type == "MESH")
            meshes.setdefault(o["fr_name"], []).append((ys(m), o))
    for (y, barrel), (_y, rod) in zip(sorted(meshes["CYL.BARREL"], key=lambda t: t[0]),
                                      sorted(meshes["CYL.ROD"], key=lambda t: t[0])):
        cylinders.create(sc, [barrel], [rod], (Vector((1.5, y, 0.45)), Y, ob(sc, "BASE.PIN")),
                         (Vector((2.4, y, 1.35)), Y, ob(sc, "ARM.ROD.PIN")))
    _update()


def luffer(load):
    """An arm on a joint, a cylinder (or two) under it."""
    sc = load("test_cylinder_a.step")
    _luffer(sc)
    return sc, None


def _crane(sc):
    from fresing_render.blender import joints, tour
    tour._boom_joint(sc)                         # (with its luffing cylinder)
    tr = ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [tr], tr.matrix_world.translation, X, name="Travel")
    joints.create(sc, "ROTATE", [tr], tr.matrix_world.translation, Z, name="Turn")
    _update()


def crane_stack(load):
    """The boom on a joint, its cylinder, the trolley on two joints on top of each other."""
    sc = load("test_crane_a.step")
    _crane(sc)
    return sc, None


def crane_copy(load):
    """The copy of the crane with its joints and its cylinder."""
    from fresing_render.blender import build, copy
    sc = load("test_crane_a.step")
    _crane(sc)
    root = build.model_roots(sc)[0]
    got = copy.paste(sc, [root])
    _update()
    return sc, next(r for r in build.model_roots(sc) if r.name in got["names"])


def gantry(load):
    """A slide on a slide on a slide, no copies of the rails left behind."""
    from fresing_render.blender import joints
    sc = load("test_gantry.step")
    for name, ax in (("Y.ASM", Y), ("X.ASM", X), ("Z.ASM", Z)):
        o = ob(sc, name)
        joints.create(sc, "SLIDE", [o], o.matrix_world.translation, ax, name=name[0])
    _update()
    return sc, None


def _plain(file, target=None):
    def make(load):
        sc = load(file)
        return sc, ob(sc, target) if target else None
    return make


MODELS = {
    "spindle": _plain("test_sequence.step", "SPINDLE.UNIT"),
    "lift": lift, "lift_moving": lift_moving, "lift_drives": lift_drives, "fourbar": fourbar, "slider": slider,
    "luffer": luffer, "crane_stack": crane_stack, "crane_copy": crane_copy, "gantry": gantry,
    "gantry_plain": _plain("test_gantry.step"), "winch": _plain("test_winch.step"),
    "carried": _plain("test_carried.step"), "hoist": _plain("test_hoist.step"),
    "luffer_plain": _plain("test_cylinder_c.step"), "hframe": _plain("test_gear_hframe.step"),
    "tracks": _plain("test_tracks.step"),
}
