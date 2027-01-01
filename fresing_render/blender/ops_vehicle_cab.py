"""The Tilt the cab buttons of 4 Motion > Vehicles on their wheels (task 0886). The work: vehicle_cab.py."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty

from . import vehicle_cab as VC, vehicle_rig as VR
from .ops_vehicle_rig import _OnRig


class FRESING_OT_vehicle_cab_tilt(_OnRig, bpy.types.Operator):
    """Adds the move to the animation, after its last step: the front hatch opens, the locks let go and the cab tilts forward"""

    bl_idname = "fresing.vehicle_cab_tilt"
    bl_label = "Tilt the cab"

    up: BoolProperty(name="Forward", default=True, options={"SKIP_SAVE"}, description="Tilt it forward; off: put it back")

    @classmethod
    def description(cls, context, properties):
        return ("Adds two steps to the animation, after its last one: the front hatch opens, then the locks let go and the cylinder pushes the "
                "cab forward. Says so when a door is open or something stands in the way. Press Build & play to see it" if properties.up else
                "Adds two steps to the animation, after its last one: the cab comes back down on its springs, then the front hatch shuts. "
                "Press Build & play to see it")

    def work(self, context, scene, rig):
        why = VC.why_not(scene, rig) or (VR.why_not(scene, rig) if VR.is_stale(rig) else "")
        if why:
            raise RuntimeError(why)
        bad = VC.in_the_way(scene, rig) if self.up else []
        if bad:
            raise RuntimeError(f"The cab cannot tilt: {', '.join(bad[:3])}{' and more' if len(bad) > 3 else ''}"
                               + ("" if "open" in bad[0] else " in its way"))
        VC.add_steps(scene, rig, self.up)
        return f"'{rig.name}': two steps added. Press Build & play"


CLASSES = (FRESING_OT_vehicle_cab_tilt,)
