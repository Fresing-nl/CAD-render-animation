"""**Reach there** (task 0894h): the selected concrete pump brings the end of its hose to the 3D cursor. The numbers do the work (``core/vehicles/bodies/pump_reach.py``);
here a point of the scene only becomes the pump's own three: turned, how far from the turret, how high."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from ..core.vehicles import truck_frame as F
from ..core.vehicles.bodies import concrete_pump as CP, pump_arm as PA, pump_reach as R
from . import ops_vehicles, vehicles

PUMP = "concrete_pump"


def picked(context):
    """The one selected truck with a concrete pump, or None."""
    got = ops_vehicles.selected(context)
    sp = vehicles.spec(got[0]) if len(got) == 1 else None
    return got[0] if sp and sp.get("kind") == "truck" and sp.get("body") == PUMP else None


def numbers(root, point) -> dict:
    """The choices that put the hose's end at a point of the scene."""
    lay = F.FRAME.layout(vehicles.spec(root))
    x, y, z = root.matrix_world.inverted() @ Vector(point)
    x -= lay.body_front - PA.TURRET
    return {"body_pose": "point", "body_turn": round(math.degrees(math.atan2(-y, -x)), 1), "body_reach": round(math.hypot(x, y), 2), "body_lift": round(z, 2)}


def hose_end(root):
    """Where the hose ends now, in the scene."""
    lay = F.FRAME.layout(vehicles.spec(root))
    st = CP.of(lay.body_values())
    x, y, z = R.hose_end(st.site, st.pose)
    return root.matrix_world @ Vector((x + lay.body_front - PA.TURRET, y, z))


def reach(scene, root, point) -> dict:
    """The pump with its hose there. ``ValueError`` in plain words when it cannot; then nothing has changed."""
    want = numbers(root, point)
    fields = {f.id: f for f in F.module("body", PUMP).fields}
    lo, hi = fields["reach"].lo, PA.arm(int(vehicles.spec(root)["body_size"]), "both").reach + 1.0
    if want["body_reach"] < lo:
        raise ValueError(f"Too near: the hose hangs at least {lo:g} m from the turret")
    if want["body_reach"] > min(hi, fields["reach"].hi):
        raise ValueError(f"Too far: this arm reaches {hi - 1:.0f} m sideways, that is {want['body_reach']:.0f} m away")
    if not 0 <= want["body_lift"] <= fields["lift"].hi:
        raise ValueError("The place is under the ground" if want["body_lift"] < 0 else f"Too high: the hose can end up to {fields['lift'].hi:g} m above the ground")
    old = {k: v for k, v in vehicles.spec(root).items() if k.startswith("body_")}
    sp = vehicles.SP.change(vehicles.spec(root), **want)
    gone = [k for k in ("body_size", "body_fold", "body_legs", "body_support") if sp.get(k) != old.get(k)]
    if gone or any(sp.get(k) != v for k, v in want.items()):                      # (a click never changes the truck itself)
        raise ValueError("The arm cannot hold its hose there")
    return vehicles.become(scene, root, sp)


class FRESING_OT_veh_pump_reach(ops_vehicles._Base, bpy.types.Operator):
    """Puts the pump on its legs and brings the end of its hose to the 3D cursor. The arm keeps clear of the truck, itself and the ground. Put the cursor
    there first: Shift + right click"""
    bl_idname = "fresing.veh_pump_reach"
    bl_label = "Reach there"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        why = ops_vehicles._quiet_scene(context) or ("" if picked(context) is not None else "Click a truck with a concrete pump first")
        if why:
            cls.poll_message_set(why)
        return not why

    def execute(self, context):
        try:
            reach(context.scene, picked(context), context.scene.cursor.location)
        except (RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "The hose ends at the 3D cursor")
        return {"FINISHED"}


CLASSES = (FRESING_OT_veh_pump_reach,)
