"""The two test cranes of a ship's deck set up through Set up a crane's own buttons, by part names (task 0858b): an A-frame and
a small knuckle-boom crane on a pedestal, each drawn alone or both in a small vessel's own model
(``tools/make_test_deck_cranes.py`` writes the STEP files in ``data/deck_cranes/``). The tour, the PC check and the tests share
it. Every crane, load and number is invented."""

from __future__ import annotations

import math
import os

import numpy as np

from .crane_example import _by_parts, _choose_axis, _limits, _need, _pick, press

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "deck_cranes")
SOURCE = "SAMPLE: invented for the app's test model"
# the numbers a user reads off the drawing (mm, the crane's own frame; ``tools/make_test_deck_cranes.py`` AF / PD)
AFRAME = {"hinge": (0.0, 0.0, 600.0), "tilt": (-25.0, 45.0), "hoist": 45000.0, "hook": (900.0, 0.0, 6223.0)}
PEDESTAL = {"slew": (0.0, 0.0, 2480.0), "luff": (-300.0, 0.0, 4000.0), "knuckle": (5800.0, 0.0, 4000.0),
            "extension": (5800.0, 0.0, 4000.0), "luff_lim": (0.0, 60.0), "knuckle_lim": (-75.0, 0.0), "stroke": 2500.0,
            "hoist": 40000.0, "hook": (10700.0, 0.0, 2575.0)}
TILT_TABLE = """tilt; standing still; while tilting
-25; 20; 12
0; 20; 12
20; 18; 10
45; 12; 6
Hs 1.5 m
-25; 14; 8
0; 14; 8
20; 12; 6.5
45; 8; 4
"""
CHART = """radius; still water; Hs 1.0 m; Hs 1.5 m
3; 8; 6; 4.5
5; 5; 3.8; 2.8
8; 3; 2.2; 1.6
11; 2; 1.4; 1
13; 1.6; 1.1; 0.7
"""


def placed_at(point=(0.0, 0.0, 0.0), turn: float = 0.0) -> np.ndarray:
    """Where a crane stands in the ship's model (mm, degrees)."""
    a = math.radians(turn)
    M = np.eye(4)
    M[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    M[:3, 3] = point
    return M


IN_SHIP = {"A": placed_at((19000.0, 0.0, 0.0)), "P": placed_at((6500.0, 3600.0, 0.0), 90.0)}


def _at(M, p):
    return (M @ np.r_[np.asarray(p, float), 1.0])[:3]


def _dir(M, d):
    return M[:3, :3] @ np.asarray(d, float)


def _ops():
    import bpy
    return bpy.ops.fresing


def _set(scene, name: str, value: float) -> None:
    from . import joints
    j = joints.find(scene, name)
    joints.set_value(j, math.radians(value) if j.kind == "ROTATE" else value / 1000.0, use_limits=False)


def _joint(scene, root, role, parts, point, direction, lim=None, stroke=0.0) -> str:
    from . import setup_crane as SC
    _pick(parts)
    press(_ops().crane_axes, role=role)
    _choose_axis(scene, root, point, direction, stroke == 0.0)
    SC.settings(scene).stroke = stroke
    press(_ops().crane_make, role=role)
    name = _by_parts(scene, parts)
    if lim is not None:
        _limits(scene, name, lim)
    return name


def _finish(scene, groups: dict, poses: dict, start: str, check: bool, clash: bool) -> None:
    import bpy

    from . import setup_crane as SC
    cs = SC.settings(scene)
    press(_ops().crane_groups)
    for key, (parts, mass) in groups.items():
        g = next(x for x in cs.groups if x.key == key)
        g.parts, g.mass_mode, g.mass_t = " | ".join(parts), "ENTERED", mass
    press(_ops().crane_group_work)
    cs.chart_source = SOURCE
    for name, vals in poses.items():
        for j in SC.crane_joints(scene):
            if not j.follows:
                _set(scene, j.name, vals.get(j.role, 0.0))
        bpy.context.view_layer.update()
        press(_ops().pose_save, name=name)
    cs.start_pose = start
    for j in SC.crane_joints(scene):
        if not j.follows:
            _set(scene, j.name, 0.0)
    bpy.context.view_layer.update()
    if check:
        press(_ops().crane_check, clash=clash)


def set_up_aframe(scene, M=None, name: str = "Test A-frame", check: bool = True, clash: bool = False, hold: bool = True) -> None:
    """The A-frame's steps: stands on a vessel, tilt and its two cylinders, sheave, hook block, winch, masses, load per tilt,
    poses, Check. ``M``: where it stands in the model (mm)."""
    from . import setup_crane as SC
    M = np.eye(4) if M is None else M
    press(_ops().crane_setup, kind="CRANE_AFRAME")
    cs = SC.settings(scene)
    root = SC.model_root(scene)
    _need(root is not None, "no crane model")
    cs.name = cs.cls = name
    cs.stands_on = "VESSEL"
    _joint(scene, root, "tilt", ["FRAME.ASM"], _at(M, AFRAME["hinge"]), _dir(M, (0.0, 1.0, 0.0)), AFRAME["tilt"])
    for side in ("PORT", "STBD"):
        _pick([f"TILT CYLINDER {side} BARREL", f"TILT CYLINDER {side} ROD"])
        press(_ops().crane_cylinder, role="tilt")
    _pick(["FRAME SHEAVE"])
    press(_ops().crane_sheave)
    cs.tilt_angle = 0.0                                      # (its legs are drawn upright: read off the drawing)
    cs.falls = 2
    _pick(["HOOK BLOCK A"])
    press(_ops().crane_hook)
    cs.hook_point = (_at(M, AFRAME["hook"]) / 1000.0).tolist()
    cs.hook_block_t = 0.4
    _limits(scene, SC.first(scene, "hoist").name, (0.0, AFRAME["hoist"]))
    _pick(["WINCH DRUM"])
    press(_ops().crane_winch)
    cs.hold = hold
    cs.winch.speed, cs.winch.accel = 1.0, 0.5
    cs.winch.modes = {"active"}
    press(_ops().crane_tilt_csv, paste=True, text=TILT_TABLE)
    _finish(scene, {"base": (["BASE.ASM"], 9.0), "frame": (["FRAME.ASM"], 11.0), "hook_block": (["HOOK BLOCK A"], 0.4)},
            {"Over the deck": {"tilt": -20.0, "hoist": 1500.0}, "Over the stern": {"tilt": 40.0, "hoist": 3000.0}},
            "Over the deck", check, clash)


def set_up_pedestal(scene, M=None, name: str = "Test pedestal crane", check: bool = True, clash: bool = False) -> None:
    """The knuckle-boom crane's steps without stabilisers: it stands on a vessel."""
    from . import setup_crane as SC
    M = np.eye(4) if M is None else M
    q = PEDESTAL
    press(_ops().crane_setup, kind="CRANE_KNUCKLE")
    cs = SC.settings(scene)
    root = SC.model_root(scene)
    _need(root is not None, "no crane model")
    cs.name = cs.cls = name
    cs.stands_on = "VESSEL"
    level = _dir(M, (0.0, -1.0, 0.0))
    _joint(scene, root, "slew", ["CRANE.ASM"], _at(M, q["slew"]), (0.0, 0.0, 1.0), (-180.0, 180.0))
    _joint(scene, root, "luff", ["MAIN BOOM.ASM"], _at(M, q["luff"]), level, q["luff_lim"])
    _pick(["LUFF CYLINDER BARREL", "LUFF CYLINDER ROD"])
    press(_ops().crane_cylinder, role="luff")
    _joint(scene, root, "knuckle", ["OUTER BOOM.ASM"], _at(M, q["knuckle"]), level, q["knuckle_lim"])
    _pick(["KNUCKLE CYLINDER BARREL", "KNUCKLE CYLINDER ROD"])
    press(_ops().crane_cylinder, role="knuckle")
    cs.boom_angle = cs.second_angle = 0.0                    # (drawn level: read off the drawing)
    _joint(scene, root, "extension", ["EXTENSION.ASM"], _at(M, q["extension"]), _dir(M, (1.0, 0.0, 0.0)),
           (0.0, q["stroke"]), q["stroke"] / 1000.0)
    _pick(["TIP SHEAVE"])
    press(_ops().crane_sheave)
    cs.falls = 2
    _pick(["HOOK BLOCK B"])
    press(_ops().crane_hook)
    cs.hook_point = (_at(M, q["hook"]) / 1000.0).tolist()
    cs.hook_block_t = 0.1
    _limits(scene, SC.first(scene, "hoist").name, (0.0, q["hoist"]))
    _pick(["HOIST DRUM"])
    press(_ops().crane_winch)
    cs.winch.speed, cs.winch.accel, cs.winch.delay_known, cs.winch.delay = 1.0, 0.8, True, 0.15
    cs.winch.off_lead, cs.winch.side_lead = math.radians(3.0), math.radians(3.0)
    cs.winch.modes = {"passive", "active"}
    cs.winch.unit_stroke, cs.winch.unit_period, cs.winch.unit_min, cs.winch.unit_max = 5.0, 30.0, 0.5, 8.0
    press(_ops().crane_chart_csv, paste=True, text=CHART)
    _finish(scene, {"truck": (["PEDESTAL"], 1.2), "column": (["COLUMN"], 1.0), "main_boom": (["MAIN BOOM"], 1.1),
                    "outer_boom": (["OUTER BOOM"], 0.8), "hook_block": (["HOOK BLOCK B"], 0.1)},
            {"Stowed": {"luff": 10.0, "knuckle": -60.0, "hoist": 500.0},
             "Working": {"luff": 40.0, "knuckle": -45.0, "extension": 1000.0, "hoist": 2000.0}}, "Working", check, clash)


WORKBOAT = os.path.join(DATA, "test_workboat.step")


def adopt(scene, folder: str):
    """"This is a crane of this vessel", its file written into ``folder``: the crane item."""
    from . import lifting
    press(_ops().crane_adopt, library=folder)
    return lifting.plan(scene).cranes[-1]


def item(kind: str) -> str:
    """The equipment file of a test crane that ships with the app ('aframe' or 'pedestal')."""
    n = {"aframe": "TEST A-FRAME", "pedestal": "TEST PEDESTAL CRANE"}[kind]
    return os.path.join(DATA, n, n + ".json")


ON_DECK = {"aframe": ((9.6, 0.0, 0.0), 0.0), "pedestal": ((1.9, 6.6, 0.0), 90.0)}      # on the app's own vessel (m, heading °)
FLOOR = "FR Vessel deck: floor"
NO_GO = ("Life raft", 150.0, 170.0)


def on_own_vessel(scene):
    """Both cranes on the app's own work vessel (the background "Vessel deck"), the A-frame over her stern, the other at her
    starboard side: (A-frame, knuckle-boom crane)."""
    import bpy

    from . import lifting
    scene.fresing.background = "DECK"
    bpy.context.view_layer.update()
    names = []
    for kind, (at, heading) in ON_DECK.items():
        names.append(lifting.place(bpy.context, item(kind), at, math.radians(heading), on=bpy.data.objects.get(FLOOR)).name)
    bpy.context.view_layer.update()
    return tuple(next(c for c in lifting.plan(scene).cranes if c.name == n) for n in names)


def set_to(scene, crane, **values) -> None:
    """The crane's sliders (degrees, mm) by the joints' names in its file."""
    import bpy

    from . import lifting
    pre = lifting.prefix(crane)
    for k, v in values.items():
        _set(scene, pre + k.replace("_", " "), v)
    bpy.context.view_layer.update()


def hook_place(scene, crane) -> np.ndarray:
    """Where the hook block's middle is in the crane's own frame (m; a vessel at sea leans), read from the part itself."""
    from . import lifting
    inv = np.linalg.inv(np.array(crane.root.matrix_world))
    pts = [inv @ np.array(ob.matrix_world) @ np.r_[np.asarray(c, float), 1.0] for ob in lifting.crane_objects(scene, crane)
           if ob.type == "MESH" and ob.name.startswith("HOOK BLOCK") for c in ob.bound_box]
    pts = np.array(pts)[:, :3]
    return (pts.min(0) + pts.max(0)) / 2.0


def summary(scene) -> str:
    """What the tour and the PC check want of the two cranes on the vessel; ValueError in words."""
    from . import lifting, lifting_deck as LDK
    cranes = {c.item_name: c for c in lifting.plan(scene).cranes}
    a, p = (next((c for n, c in cranes.items() if w in n.upper()), None) for w in ("A-FRAME", "PEDESTAL"))
    if a is None or p is None:
        raise ValueError("a crane is gone")
    for c in (a, p):
        if LDK.on(scene, c).key != LDK.OWN:
            raise ValueError(f"{c.name} stands on {LDK.on(scene, c).name}, not on the vessel")
    was = {c.name: lifting.values(scene, c) for c in (a, p)}
    try:
        set_to(scene, p, Slew=0.0)
        if abs(LDK.angle(scene, p) - 90.0) > 0.5:
            raise ValueError(f"slew 0 points to {LDK.angle(scene, p):.1f}°, not 90° (starboard)")
        set_to(scene, a, Hoist=3000.0, Tilt=-20.0)
        z0 = hook_place(scene, a)
        set_to(scene, a, Tilt=40.0)
        d = hook_place(scene, a) - z0
        if abs(d[2]) > 2e-3 or np.hypot(d[0], d[1]) < 5.0:
            raise ValueError(f"the A-frame's hook rose {d[2] * 1000:.0f} mm with Hold the hook's height on")
        area = next((x for x in p.areas if x.name == a.name), None)
        if area is None:
            raise ValueError("Propose from the ship did not find the A-frame")
        mid = math.degrees((area.first + area.last) / 2.0) % 360.0
        s = (mid - 90.0 + 180.0) % 360.0 - 180.0
        set_to(scene, p, Slew=s)
        if a.name not in LDK.state(scene, p):
            raise ValueError("the slew stands in a no-go area and nothing says so")
    finally:
        for c in (a, p):
            set_to(scene, c, **{k: v for k, v in was[c.name].items()})
    return f"A-frame: hook level within {abs(d[2]) * 1000:.1f} mm over 60° of tilt; {len(p.areas)} no-go area(s)"
