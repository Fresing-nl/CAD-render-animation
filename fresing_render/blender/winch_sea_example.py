"""The example of a crane's winch at sea (task 0858d), shared by the test tour, the PC check, the tests and the guide's picture:
three of the app's small knuckle-boom cranes along the starboard side of its own work vessel in a rough sea, each with the same
box of 2 t over the side and the same lift – the winch Off, Passive and Active. Every number is invented."""

from __future__ import annotations

import math
import time

import numpy as np

AT = {"OFF": 1.9, "PASSIVE": -6.6, "ACTIVE": -15.1}            # along the deck (m); she lies with her bow at -x
SIDE = 6.6
POSE = {"Slew": 0.0, "Main_boom": 40.0, "Knuckle": -45.0, "Extension": 1000.0, "Hoist": 2000.0}
SPEED, ACCEL, DELAY = 4.0, 3.0, 0.1                            # at the drum: two falls, 2 m/s and 1.5 m/s2 at the hook
BOX, TONNES, LEG = (1.6, 1.2, 1.0), 2.0, 1.2
LOWER = 1.8                                                    # m: what the film lowers each box
CRANE = "TEST PEDESTAL CRANE"


def of(scene) -> dict:
    """{mode: crane} of the example; ValueError when one is gone."""
    from . import lifting
    out = {c.sea_mode: c for c in lifting.plan(scene).cranes if c.item_name == CRANE}
    if set(out) != set(AT):
        raise ValueError("the example's three cranes (Off, Passive, Active) are not all there")
    return out


def set_up(scene, loads: bool = True) -> dict:
    """The vessel, the sea, the three cranes with their boxes and modes: {mode: the crane's name}."""
    import bpy

    from . import deck_example as DE, lifting, lifting_rig, winch_sea as LS, vessel_motion as VM
    scene.fresing.background = "DECK"
    bpy.context.view_layer.update()
    names = {}
    for mode, x in AT.items():
        c = lifting.place(bpy.context, DE.item("pedestal"), (x, SIDE, 0.0), math.radians(90.0), on=bpy.data.objects.get(DE.FLOOR))
        names[mode] = c.name
        DE.set_to(scene, c, **POSE)
        w = c.winch
        w.speed, w.accel, w.delay_known, w.delay = SPEED, ACCEL, True, DELAY
        if loads:
            h = np.asarray(lifting.hook_world(scene, c), float)
            z = h[2] - LEG - BOX[2]
            ld = lifting.new_box(scene, BOX, TONNES, location=(h[0], h[1], z), name=f"Box {LS.WORD[mode]}")
            ld.leg_length, ld.clearance = LEG, 0.0
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                lifting_rig.add_point(scene, ld, ld.box, (h[0] + sx * 0.65, h[1] + sy * 0.45, z + BOX[2]))
            bpy.context.view_layer.update()
            up = float(np.asarray(lifting.above_load(scene, ld, rigging=True, crane=c), float)[2] - h[2])
            c = lifting.crane_named(scene, names[mode])                         # (the slings lean: the hook a little lower)
            DE.set_to(scene, c, **{**POSE, "Hoist": POSE["Hoist"] - 1000.0 * up})
            lifting.hang(scene, lifting.crane_named(scene, names[mode]), ld)
            bpy.context.view_layer.update()
    scene.fresing.sea.type = "CUSTOM"                          # (a new project of the app starts with the North Sea)
    scene.fresing.sea_state = "ROUGH"
    VM.settings(scene).enabled = True
    VM.changed(scene)
    for mode in ("PASSIVE", "ACTIVE"):
        LS.set_mode(scene, lifting.crane_named(scene, names[mode]), mode)
    bpy.context.view_layer.update()
    return names


def add_lift(scene, anim, names: dict, start: float = 2.0, seconds: float = 4.0, lower: float = LOWER) -> None:
    """The same lift for each crane: its box goes ``lower`` m down."""
    from . import joints, lifting
    for name in names.values():
        j = joints.find(scene, lifting.prefix(lifting.crane_named(scene, name)) + "Hoist")
        b = anim.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", j.name, start, seconds, joints.get_value(j) + lower


def measured(scene, first: int, last: int, step: int = 3) -> dict:
    """{mode: ± m each hook moves between two frames}, read from the film as Blender shows it."""
    from . import winch_sea as LS
    js = {m: LS.hoist(scene, c).motion.name for m, c in of(scene).items()}
    z = {m: [] for m in js}
    for f in range(first, last + 1, step):
        scene.frame_set(f)
        for m, n in js.items():
            z[m].append(scene.objects[n].matrix_world.translation.z)
    return {m: float(np.ptp(v)) / 2.0 for m, v in z.items()}


def summary(scene, first: int, last: int) -> str:
    """What the stop and the PC check want of the film: Off goes with the ship, Passive and Active hold. ValueError in words."""
    got = measured(scene, first, last)
    if got["OFF"] < 0.4:
        raise ValueError(f"the hook of the crane with the winch off moves only ±{got['OFF']:.2f} m")
    for m, most in (("PASSIVE", 0.45), ("ACTIVE", 0.25)):
        if got[m] > most * got["OFF"]:
            raise ValueError(f"{m.capitalize()}: the hook still moves ±{got[m]:.2f} m of ±{got['OFF']:.2f} m")
    return "the hook moves " + ", ".join(f"{m.capitalize()} ±{v:.2f} m" for m, v in got.items())


# task 0858e: what this lift's engineer entered – the hook may still move ±0.4 m, slings planned with a factor of 1.3, the
# load may be lifted 12 degrees out of plumb (every number invented)
HOOK_MAY, FACTOR, LEAN = 0.4, 1.3, 12.0
ROWS = ("C11", "C12", "C13", "C14", "C15", "C16")


def limits(scene) -> None:
    """The limits at sea of the three cranes; the one with its winch on Active is picked."""
    from . import lifting
    for c in of(scene).values():
        c.sea_allowed, c.sea_daf = HOOK_MAY, FACTOR
        c.winch.off_lead = c.winch.side_lead = math.radians(LEAN)
    lifting.plan(scene).crane_index = next(i for i, c in enumerate(lifting.plan(scene).cranes) if c.sea_mode == "ACTIVE")


def checked(scene, anim_name: str) -> tuple:
    """Check along the path for each of the three: ({mode: {check id: row}}, the seconds the longest took)."""
    from . import lifting, lifting_path as LP
    out, most = {}, 0.0
    ls = {ld.hung_on: ld for ld in lifting.plan(scene).loads}
    was = lifting.plan(scene).crane_index
    names = {m: c.name for m, c in of(scene).items()}
    for mode, name in names.items():
        c = lifting.crane_named(scene, name)
        lifting.plan(scene).crane_index = list(lifting.plan(scene).cranes).index(c)
        LP.use_animation(scene, anim_name)
        t0 = time.perf_counter()
        got = LP.check(scene, c, ls[name], build=scene.fresing.anim_baked != anim_name)
        most = max(most, time.perf_counter() - t0)
        if isinstance(got, str):
            raise ValueError(got)
        out[mode] = {r.id: r for r in LP.rows(scene)}
    lifting.plan(scene).crane_index = was
    return out, most


def check_summary(scene, anim_name: str) -> tuple:
    """What the stop and the PC check want of the ship's rows: six for each crane, Off red and Active green at Left at the hook,
    nothing green in the crane use of still water. (words, seconds of the longest check); ValueError in words."""
    got, took = checked(scene, anim_name)
    for mode, by in got.items():
        gone = [c for c in ROWS if c not in by]
        if gone:
            raise ValueError(f"{mode.capitalize()}: the ship's rows {', '.join(gone)} are not there")
        if by["C1"].status == "ok":
            raise ValueError(f"{mode.capitalize()}: Crane use is green on a chart for still water")
    left = {m: by["C14"] for m, by in got.items()}
    if left["OFF"].status != "red" or left["ACTIVE"].status not in ("ok", "amber"):
        raise ValueError(f"Left at the hook: Off {left['OFF'].status}, Active {left['ACTIVE'].status}")
    if not left["ACTIVE"].measure < left["PASSIVE"].measure < left["OFF"].measure:
        raise ValueError("Active does not hold the hook better than Passive, or Passive not better than Off")
    return ("left at the hook at the worst moment: " + ", ".join(f"{m.capitalize()} {r.value}" for m, r in left.items()), took)
