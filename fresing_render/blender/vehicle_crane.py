"""**Make it a working crane** (task 0883j): the truck with a loader crane that only stands there gives way to the app's own knuckle-boom crane – with
joints, load chart and checks – at the same place.

One crane, two uses. ``core/vehicles/cranes/`` is a shape: folded, over the bed or at work, for a street and a building site in the background. It has
no joints, no chart and proves nothing. A lifting plan needs the crane of the lifting library (``data/lifting/KB-…``), which comes on a truck of its
own: its weight and its support legs count in the checks. So the whole truck is swapped, never half of it. ``WORDS`` says so in the page's words.
"""
from __future__ import annotations

import math
import os

import bpy
from mathutils import Vector

from ..core import lifting_library as LL
from ..core.vehicles import truck_frame as F
from ..core.vehicles.cranes import loader
from . import build, lamps, lifting, vehicles

WORDS = ("This crane is for the picture: it can stand folded, over the bed or at work, but it has no joints and no load chart.",
         "Make it a working crane swaps the whole truck for the app's own crane truck, with joints, a load chart and the checks of 8 Lifting plan.")


def spec(root) -> dict | None:
    """The choices of a truck with a loader crane; None = this is none."""
    if root is None or not vehicles.is_vehicle(root):
        return None
    sp = vehicles.spec(root)
    c = F.crane_of(sp) if sp.get("kind") == "truck" else None
    return sp if c is not None and c.id == loader.MODULE.id else None


def item(sp: dict):
    """The crane of the lifting library that lifts about as much."""
    name = loader.WORKING[sp["crane_size"]]
    return lifting.item_at(os.path.join(LL.BUILTIN_DIR, name))


def why_not(root) -> str:
    """Why the swap cannot be made, in a sentence; "" = it can."""
    if spec(root) is None:
        return "Pick a truck with a loader crane first"
    if any(o.get(build.PROP_KIND) in build.JOINT_KINDS for o in lamps._family(root)):
        return "This truck has joints: remove them first, its parts go"
    return ""


def place_of(root) -> tuple:
    """(where the crane turns, on the ground; the way the working crane's model is turned): its own cab looks along -x."""
    sp = spec(root)
    lay = F.FRAME.layout(sp)
    x = lay.crane_x - loader.axis(lay.crane_v)
    M = root.matrix_world
    d = M.to_3x3().col[0]
    return tuple(M @ Vector((x, 0.0, 0.0))), math.atan2(d.y, d.x) + math.pi


def swap(context, root):
    """The working crane in the truck's place; the truck goes. The new crane, or a ``RuntimeError`` / ``ValueError`` in plain words with nothing changed."""
    bad = why_not(root)
    if bad:
        raise ValueError(bad)
    scene, sp = context.scene, spec(root)
    at, heading = place_of(root)
    crane = lifting.place(context, item(sp).path, at, heading, set_up=False)            # (the street keeps its camera and sky)
    if sp["crane_pose"] != "work" and "Travel" in lifting.pose_names(crane):
        lifting.apply_pose(scene, crane, "Travel")
    vehicles.remove(scene, root)
    lamps.refresh(scene)
    return crane


def picked(context):
    """The truck with a loader crane that is selected."""
    ob = context.active_object
    ob = vehicles.of(ob) if ob is not None else None
    return ob if spec(ob) is not None else None


class FRESING_OT_vehicle_working_crane(bpy.types.Operator):
    """Swaps this truck for the app's own crane truck at the same place, with joints, a load chart and checks. Use it for a lifting plan; the crane you
    see now is only for the picture"""
    bl_idname = "fresing.vehicle_working_crane"
    bl_label = "Make it a working crane"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if context.scene is None:
            return False
        if picked(context) is None:
            cls.poll_message_set("Pick a truck with a loader crane first")
            return False
        return True

    def execute(self, context):
        if not lifting.understood():                                   # the planning-aid line first, once per user
            bpy.ops.fresing.lifting_understand("INVOKE_DEFAULT")
            return {"CANCELLED"}
        try:
            crane = swap(context, picked(context))
        except (RuntimeError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        said = f"{crane.name} stands in its place, with joints, a load chart and checks."
        lifting.say(context.scene, said, "equip")
        self.report({"INFO"}, said)
        return {"FINISHED"}


CLASSES = (FRESING_OT_vehicle_working_crane,)
