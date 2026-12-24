"""The test model of task 0857b set up the way a user would (tests, the PC check, the test tour): one shaft lifts a tappet
by a cam and turns a Geneva wheel, a carrier turns with two joints at once, a bolt stops while its pusher goes on.
Model: tools/make_test_cams.py (test_cams.step)."""

from __future__ import annotations

import math

import numpy as np

from ..core import follow_curve as FC
from . import build, joints

FRONT = (0.0, -1.0, 0.0)                    # every shaft points at the viewer: + is against the clock
Z = 0.3
WHEEL = (0.1 / math.sin(math.pi / 4.0), 0.0, Z)
SUN = (0.52, 0.0, Z)
R_SUN, R_PLANET, R_RING = 40.0, 30.0, 100.0
IN_AT = 135.0                               # the shaft's angle where the pin enters a slot
CAM = dict(size=40.0, start=0.0, moving=90.0, rest=60.0)
NAMES = ("Shaft", "Tappet", "Geneva wheel", "Sun", "Ring", "Carrier", "Planet 1", "Planet 2", "Planet 3", "Pusher", "Bolt")
BY_SUN = R_SUN / (R_SUN + R_RING)           # a carrier goes with both: R_sun x sun + R_ring x ring = (both) x carrier
ROLLS = R_SUN / R_PLANET * (1.0 - BY_SUN)   # a planet on it


def _named(scene, name: str):
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
    if ob is None:
        raise RuntimeError(f"the test model has no part '{name}'")
    return ob


def set_up_test_model(scene) -> None:
    """Every joint of the test model, following as its real machine would."""
    def joint(name, kind, asm, at, axis, base=None):
        joints.create(scene, kind, [_named(scene, asm)], at, axis, name=name, base=base)

    with joints._batch(scene):
        joint("Shaft", "ROTATE", "SHAFT.ASM", (0.0, 0.0, Z), FRONT)
        joint("Tappet", "SLIDE", "TAPPET.ASM", (0.0, -0.037, 0.375), (0.0, 0.0, 1.0))
        joint("Geneva wheel", "ROTATE", "WHEEL.ASM", WHEEL, FRONT)
        joint("Sun", "ROTATE", "SUN.ASM", SUN, FRONT)
        joint("Ring", "ROTATE", "RING.ASM", SUN, FRONT)
        joint("Carrier", "ROTATE", "CARRIER.ASM", SUN, FRONT)
        joint("Pusher", "SLIDE", "PUSHER.ASM", (0.75, -0.02, Z), (1.0, 0.0, 0.0))
        joint("Bolt", "SLIDE", "BOLT.ASM", (0.85, -0.02, Z), (1.0, 0.0, 0.0))
    for k, a in enumerate((90.0, 210.0, 330.0)):
        r = math.radians(a)
        joint(f"Planet {k + 1}", "ROTATE", f"PLANET.{k + 1}", (SUN[0] + 0.07 * math.cos(r), 0.0, Z + 0.07 * math.sin(r)),
              FRONT, joints.find(scene, "Carrier").motion)
    find = lambda n: joints.find(scene, n)                                                          # noqa: E731
    for n in ("Shaft", "Sun"):
        joints.set_motor(scene, find(n), True)
    joints.set_follows(scene, find("Tappet"), "Shaft")
    joints.set_curve(scene, find("Tappet"), FC.shape("CAM", **CAM), True)
    joints.set_follows(scene, find("Geneva wheel"), "Shaft")
    joints.set_curve(scene, find("Geneva wheel"), FC.shape("GENEVA", -1.0, IN_AT, slots=4), True)
    joints.set_follows(scene, find("Carrier"), "Sun", ratio=BY_SUN)
    joints.set_second(scene, find("Carrier"), "Ring", 1.0 - BY_SUN)
    for k in (1, 2, 3):
        joints.set_follows(scene, find(f"Planet {k}"), "Sun", ratio=-ROLLS)
        joints.set_second(scene, find(f"Planet {k}"), "Ring", ROLLS)
    joints.set_follows(scene, find("Bolt"), "Pusher", ratio=1.0)
    j = find("Pusher")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.1, True
    j = find("Bolt")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.06, True
    joints.set_hold(scene, find("Bolt"), True)


def wanted(shaft: float, sun: float, ring: float, pusher: float) -> dict:
    """Where every follower must stand (degrees / mm), worked out from the machine itself – no curve of the app: the
    tappet on smooth steps, the Geneva wheel's slot at the pin, rollers that roll, the bolt at its stop."""
    a = shaft % 360.0

    def step(t):
        return t * t * (3.0 - 2.0 * t)
    lift = step(a / 90.0) if a < 90.0 else 1.0 if a < 150.0 else step((240.0 - a) / 90.0) if a < 240.0 else 0.0
    quarter = math.floor(shaft / 360.0)
    if a >= IN_AT + 90.0:
        turned = 90.0
    elif a <= IN_AT:
        turned = 0.0
    else:
        r = math.radians(a - IN_AT - 45.0)
        turned = 45.0 + math.degrees(math.atan2(math.sin(r), WHEEL[0] / 0.1 - math.cos(r)))
    carrier = (R_SUN * sun + R_RING * ring) / (R_SUN + R_RING)
    out = {"Tappet": 40.0 * lift, "Geneva wheel": -(90.0 * quarter + turned), "Carrier": carrier,
           "Bolt": min(pusher, 60.0)}
    out.update({f"Planet {k}": -(sun - carrier) * R_SUN / R_PLANET for k in (1, 2, 3)})
    return out


def test_errors(scene) -> dict:
    """{follower: how far its arrow really stands from where its machine would hold it, in degrees / mm} now."""
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()

    def now(n):
        return joints.to_display(joints.find(scene, n).kind,
                                 float(joints.find(scene, n).motion.evaluated_get(dg)[joints.VALUE]))
    want = wanted(now("Shaft"), now("Sun"), now("Ring"), now("Pusher"))
    out = {}
    for n, v in want.items():
        j = joints.find(scene, n)
        f, m = (np.array(x.evaluated_get(dg).matrix_world, dtype=float) for x in (j.frame, j.motion))
        loc = np.linalg.inv(f) @ m
        if j.kind == "ROTATE":
            out[n] = abs(math.remainder(math.degrees(math.atan2(loc[1, 0], loc[0, 0])) - v, 360.0))
        else:
            out[n] = abs(loc[2, 3] * 1000.0 - v)
    return out
