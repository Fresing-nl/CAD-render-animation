"""The live ground's example (task 0861b): the invented trencher and excavator of test_soil.step (tools/make_test_soil.py)
set up as a user would – joints, the ticked parts, an animation. Shared by the test tour, the PC check, the tests and the
guide's pictures."""

from __future__ import annotations

import math

import bpy

from . import build, joints

MODEL = "test_soil.step"
ANIMATION = "Dig and trench"
EY = 6.5                                                         # m: the excavator's middle beside the trencher's
PINS = {"BOOM": (0.5, 1.15), "ARM": (2.7, 2.5), "BUCKET": (3.3, 1.05)}     # x, z (as in the model's maker)
DUG = ("SHARE", "BUCKET")
PRESS = ("SKID L", "SKID R", "TRACK L", "TRACK R")
DOWN = -0.9                                                      # m the share goes down: 0.8 m into the ground
WAY = 5.0                                                        # m the trencher is pulled
# the excavator's scoop: (joint, seconds from, seconds long, to in degrees)
SCOOP = (("Boom", 0.0, 1.3, 16.0), ("Arm", 0.0, 1.3, -55.0), ("Bucket", 0.0, 1.3, -35.0), ("Boom", 1.3, 0.6, 26.0),
         ("Arm", 1.9, 2.4, 5.0), ("Bucket", 1.9, 2.4, 35.0), ("Boom", 1.9, 2.4, 22.0),
         ("Boom", 4.3, 1.2, -6.0), ("Bucket", 4.3, 1.1, 75.0), ("Arm", 4.3, 1.2, 15.0), ("Slew", 5.4, 1.4, 55.0),
         ("Bucket", 6.9, 0.9, -10.0))


def named(scene, name: str):
    for ob in scene.objects:
        if ob.get(build.PROP_NAME) == name:
            return ob
    raise RuntimeError(f"The model has no part '{name}'.")


def add_joints(scene) -> list:
    """Trencher (slides along X), Share (up and down), Slew, Boom, Arm, Bucket (turn), stacked."""
    from mathutils import Vector
    m = named(scene, "TRENCHER.ASM").matrix_world

    def at(x, y, z):
        return m @ Vector((x, y, z))

    def way(*d):
        return (m.to_3x3() @ Vector(d)).normalized()

    def parts(*names):
        return [named(scene, n) for n in names]
    joints.create(scene, "SLIDE", parts("TRENCHER.ASM"), at(0, 0, 0), way(1, 0, 0), name="Trencher")
    joints.create(scene, "SLIDE", parts("SHARE", "CABLE GUIDE"), at(0, 0, 0), way(0, 0, 1), name="Share")
    joints.create(scene, "ROTATE", parts("HOUSE", "CAB", "COUNTERWEIGHT", "BOOM", "ARM", "BUCKET", "BOOM PIN", "ARM PIN",
                                         "BUCKET PIN"), at(0, EY, 0.6), way(0, 0, 1), name="Slew")
    for name, key, what in (("Boom", "BOOM", ("BOOM", "ARM", "BUCKET", "ARM PIN", "BUCKET PIN")),
                            ("Arm", "ARM", ("ARM", "BUCKET", "BUCKET PIN")), ("Bucket", "BUCKET", ("BUCKET",))):
        x, z = PINS[key]
        joints.create(scene, "ROTATE", parts(*what), at(x, EY, z), way(0, 1, 0), name=name)
    bpy.context.view_layer.update()
    return ["Trencher", "Share", "Slew", "Boom", "Arm", "Bucket"]


def add_parts(scene) -> None:
    from . import ops_soil
    ops_soil.tick(scene, [named(scene, n) for n in DUG])
    ops_soil.tick(scene, [named(scene, n) for n in PRESS], press=True)


def add_animation(scene, seconds: float = 8.0):
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    k = seconds / 8.0
    rows = [("Share", 0.0, 1.0, DOWN), ("Trencher", 0.4, 7.6, WAY), *SCOOP]
    for name, start, long_, to in rows:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", name, start * k, long_ * k
        b.easing = "LINEAR" if name == "Trencher" else "SMOOTH"
        b.use_from = True
        if name in ("Trencher", "Share"):
            b.to_dist = to
        else:
            b.to_angle = math.radians(to)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def set_up_test(scene, seconds: float = 8.0, drives: float = 0.0) -> dict:
    """Joints, ticked parts and the animation (not built). ``drives``: metres the excavator drives forward all the while (task
    0861c: its tracks leave their print)."""
    names = add_joints(scene)
    if drives:
        from mathutils import Vector
        m = named(scene, "EXCAVATOR.ASM").matrix_world
        joints.create(scene, "SLIDE", [named(scene, "EXCAVATOR.ASM")], m.translation, (m.to_3x3() @ Vector((1, 0, 0))).normalized(),
                      name="Drive")
        bpy.context.view_layer.update()
        names.append("Drive")
    add_parts(scene)
    a = add_animation(scene, seconds)
    if drives:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", "Drive", 0.0, seconds, "LINEAR", True
        b.to_dist = drives
    return {"joints": names, "animation": a.name}


def result(scene) -> dict:
    """What the ground looks like at the frame shown: how deep the trench is (m), how high the heaps, how much soil was dug
    out (m3), how much was lost (0), how many tiles are drawn."""
    from . import soil
    run = soil.run_of(scene, new=False)
    if run is None or run.sim is None:
        raise RuntimeError("the ground was not made" + (": " + "; ".join(run.said) if run is not None and run.said else ""))
    f = run.sim.f
    low = high = out = 0.0
    for q, t in f.tiles.items():
        d = t[0] - f.undug(*q)[0]
        low, high = min(low, float(d.min())), max(high, float(d.max()))
        out += float(-d[d < 0].sum()) * f.cell ** 2
    return {"deep": -low, "high": high, "out": out, "lost": abs(float(run.sim.amount())), "tiles": len(run.pool.of),
            "pictures": run.pictures(), "done": run.done, "worked": run.worked}


def look(scene) -> dict:
    """What the look shows at the frame shown (task 0861c): spots with a print, spots that lie wet above the water, crumbs drawn, puffs of
    dust or cloud in the air and how thick they are at most (1/m)."""
    import numpy as np

    from . import soil, soil_draw as D
    run = soil.run_of(scene, new=False)
    if run is None or run.sim is None:
        raise RuntimeError("the ground was not made")
    prints = wet = 0
    for i in run.pool.of.values():
        p = np.empty(len(run.pool.pics[i].pixels), np.float32)
        run.pool.pics[i].pixels.foreach_get(p)
        p = p.reshape(D.ROWS, D.N, 4)[D.N:2 * D.N]
        prints += int((p[..., 2] % 2.0 > 0.25).sum())
        wet += int((p[..., 3] > 0.3).sum())
    c = np.empty(len(run.bits.im.pixels), np.float32)
    run.bits.im.pixels.foreach_get(c)
    d = np.empty(len(run.dust.im.pixels), np.float32)
    run.dust.im.pixels.foreach_get(d)
    air, k = run.dust.air, run.film.k if run.film is not None else None
    return {"prints": prints, "wet": wet, "crumbs": int((c.reshape(-1, 4)[:, 3] > 1e-4).sum()),
            "puffs": len(air.at(k)) if air is not None and k is not None else 0, "thick": float(d.reshape(-1, 4)[:, 0].max())}
