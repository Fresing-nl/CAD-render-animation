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


def sea(scene, bft: float | None = None, level: float | None = None, still: bool = False) -> None:
    """The open sea, moving; ``bft``: the wind sea of that wind, 60 km long, alone; ``still``: without a current. Built once."""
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
                                            "swell_hs": 0.0, "swell2_hs": 0.0, **({"current": 0.0} if still else {})})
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


# ---- task 0840c: bumped and rocked by a boat that sails past (``test_thrusters.step``, the invented workboat) -----------

BUMP_ANIM = "Out of the way"
BUMP_KN, BUMP_S = 9.0, 14.0
BUMPED = (("Container in her way", (52.0, 2.6), 24.0), ("Container beside it", (60.0, 6.6), 62.0),
          ("Container off her side", (50.0, -15.0), 90.0))        # name, where it lies, turned (degrees)


def set_up_bumps(scene, root, film: bool = True) -> dict:
    """The workboat ``root`` sails at ``BUMP_KN`` knots through floating containers: her bow pushes the first aside into the
    second; the third, 6 m off her side, is only rocked by her waves. The sea is nearly flat."""
    from . import floaters, surroundings, vessel_sail
    s = scene.fresing
    sea(scene, 1.0, level=5.15, still=True)          # (her thrusters reach 5.15 m under her waterline)
    sh = vessel_sail.add(scene, [root], "Workboat")
    mid = vessel_sail.hull(scene, sh).mid
    sh.speed = BUMP_KN
    vessel_sail.set_line(sh, [(mid.x, mid.y), (mid.x + 400.0, mid.y)])
    sh.begins = sh.ends = "SAILING"                               # (under way from the first picture on)
    things = []
    for name, at, deg in BUMPED:
        ob = surroundings.add_prop(scene, "CONTAINER")
        ob.name = name
        ob.matrix_basis = Matrix.Translation((at[0], at[1], 0.0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
        things.append(ob)
    bpy.context.view_layer.update()
    floaters.add(scene, things)
    out = {"ship": sh, "root": root, "things": things}
    if film:
        a = s.animations.add()
        a.name, a.fps, a.tail = BUMP_ANIM, "25", 0.0
        s.animations_index = len(s.animations) - 1
        b = a.blocks.add()
        b.kind, b.start, b.duration, b.vw_mode = "VESSEL", 0.0, BUMP_S, "STILL"
        b.name = "She sails past"
        out["animation"] = a
    return out


def bumps(scene, things, every: int = 1) -> dict:
    """The built film read every few frames: how far each thing went, how much it leans at most, how deep any of them lies
    in the boat or in another one at the worst moment (m; the corners of each, as the film shows them)."""
    import numpy as np

    from ..core import floater_hits as core
    from . import float_hits, floaters
    items = {it.obj.name: it for it in floaters.items(scene)}
    mine = [items[ob.name] for ob in things]
    bodies = [floaters.body(scene, it) for it in mine]
    shapes = [core.shape(float_hits.shape_of(scene, it, b)) for it, b in zip(mine, bodies)]
    around = float_hits.Around(scene, list(items.values()))
    lead, rest = around.followed()[0], around.rest[next(iter(around.leads.values()))]
    at = np.array(floaters.sea_object().matrix_world.translation, float)
    hull = around.obstacles({lead.name: np.array([rest])}, 1000, 25.0, 0.0, at, [np.array(b[1]) - at[:2] for b in BUMPED],
                            -4.0, 4.0, (0.0, 0.0))[0]
    deep, lean, way = 0.0, np.zeros(len(things)), []
    for f in range(scene.frame_start, scene.frame_end + 1, every):
        scene.frame_set(f)
        D = np.array(lead.matrix_world, float) @ np.linalg.inv(rest)
        W = [np.array(ob.matrix_world, float) for ob in things]
        P = [(s.V @ b.turn.T + b.mid) @ w[:3, :3].T + w[:3, 3] for s, b, w in zip(shapes, bodies, W)]
        lean = np.maximum(lean, [leaning(ob) for ob in things])
        way.append([w[:2, 3] for w in W])
        for i, p in enumerate(P):
            own = (p - D[:3, 3]) @ D[:3, :3] - at
            if (own[:, :2].min(0) < hull.box[1]).all() and (own[:, :2].max(0) > hull.box[0]).all():
                deep = max(deep, -float(hull.distance(own)[0].min()))
            for j, (s, b, w) in enumerate(zip(shapes, bodies, W)):
                if j != i:
                    q = ((p - w[:3, 3]) @ w[:3, :3] - b.mid) @ b.turn
                    deep = max(deep, -float((q @ s.N.T - s.c).max(1).min()))
    went = np.sqrt(((np.array(way[-1]) - way[0]) ** 2).sum(-1))
    return {"went": went.tolist(), "lean": lean.tolist(), "deep": deep}
