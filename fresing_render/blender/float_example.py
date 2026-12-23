"""The example of "Let it float" (task 0840b) on ``test_float.step``, shared by the test tour, the PC check, the tests and the
guide's pictures: a buoy and a pallet in the water, a crate that a davit lowers and lets go, a steel block that sinks."""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

LOOKS = {"BUOY HULL": ("Buoy yellow", "paint_satin", "RAL 1003"), "BUOY TOWER": ("Buoy yellow", "paint_satin", "RAL 1003"),
         "BUOY LAMP": ("Buoy lamp", "plastic_gloss", "RAL 3020"), "BUOY KEEL": ("Dark steel", "paint_satin", "RAL 7021"),
         "PALLET": ("Wood", "wood", ""), "CRATE BOX": ("Wood", "wood", ""),
         "CRATE FRAME": ("Dark steel", "paint_satin", "RAL 7021"), "CRATE EYE": ("Dark steel", "paint_satin", "RAL 7021"),
         "DAVIT": ("Grey steel", "paint_satin", "RAL 7042"), "STEEL BLOCK": ("Grey steel", "paint_satin", "RAL 7042")}
HOIST = "Hoist"
PILE = 8.0                        # m of the davit under the water
LET_GO = 4.0                      # s
ANIM = "Let it float"


def named(scene, name: str):
    from . import build
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
    if ob is None:
        raise RuntimeError(f"the test model test_float.step is not imported ({name})")
    return ob


def looks(scene) -> None:
    from . import build, logic
    s = scene.fresing
    for ob in scene.objects:
        want = LOOKS.get(ob.get(build.PROP_NAME))
        if want and ob.get(build.PROP_KIND) == "part":
            g = logic.ensure_group(s, want[0])
            g.material, g.color = want[1], want[2]
            ob[build.PROP_GROUP] = want[0]
    logic.refresh_group_materials(scene)


def sea(scene, bft: float | None = None, level: float | None = None) -> None:
    """The open sea, moving; ``bft``: the wind sea of that wind, 60 km long, alone. Built once."""
    from . import sea_settings, world
    from ..core import sea_types
    s = scene.fresing
    live, s.live_update = s.live_update, False
    try:
        s.env_detail = "DETAILED"
        s.background = "SEA"
        s.water_level = 0.0 if level is None else level
        s.sea_moving = s.sea_foam = True
        sea_settings.apply_type(scene, "NORTH_SEA")
        if bft is not None:
            sea_settings.set_values(scene, {**sea_types.from_wind(bft, 60.0), "beaufort": bft, "fetch": 60.0,
                                            "swell_hs": 0.0, "swell2_hs": 0.0})
    finally:
        s.live_update = live
    world.apply(scene, s)


def set_up(scene, film: bool = True, bft: float = 4.0) -> dict:
    """The whole example. ``film``: with its animation (not built)."""
    from . import floaters, joints
    looks(scene)
    bpy.context.view_layer.update()
    crate = named(scene, "CRATE.ASM")
    joints.create(scene, "SLIDE", [crate], crate.matrix_world.translation.copy(), Vector((0.0, 0.0, 1.0)), name=HOIST)
    floaters.add(scene, [named(scene, "BUOY.ASM")], line=6.0)
    floaters.add(scene, [named(scene, "PALLET")])
    floaters.add(scene, [named(scene, "STEEL BLOCK")])
    floaters.add(scene, [crate], watertight=True, start="RELEASE", release=LET_GO)
    sea(scene, bft, level=PILE)                    # (the davit's pile reaches down to the seabed)
    out = {"crate": crate, "buoy": named(scene, "BUOY.ASM"), "pallet": named(scene, "PALLET"),
           "block": named(scene, "STEEL BLOCK")}
    if film:
        s = scene.fresing
        a = s.animations.add()
        a.name, a.fps = ANIM, "25"
        s.animations_index = len(s.animations) - 1
        b = a.blocks.add()
        b.kind, b.joint, b.name = "JOINT", HOIST, "Lower the crate"
        b.start, b.duration, b.use_from, b.to_dist = 0.5, LET_GO - 0.5, True, -2.0
        a.tail = 6.0
        out["animation"] = a
    return out


def camera(scene, name: str, eye=(9.0, -11.0, 3.2), at=(0.4, 2.0, 0.5), lens: float = 32.0):
    from . import cameras
    cam = cameras.add_camera(scene, "ISO", lens, name)
    e, t = Vector(eye), Vector(at)
    cam.matrix_world = Matrix.LocRotScale(e, (t - e).to_track_quat("-Z", "Y"), None)
    scene.camera = cam
    return cam


def leaning(ob) -> float:
    """How far off upright it is now, degrees."""
    return math.degrees(math.acos(max(-1.0, min(1.0, ob.matrix_world.to_3x3().normalized().col[2].z))))
