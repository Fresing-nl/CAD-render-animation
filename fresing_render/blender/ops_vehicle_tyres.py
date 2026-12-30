"""The Tyres buttons of 4 Motion > Vehicles on their wheels (task 0847e). The work: vehicle_tyres.py."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty

from ..core import vehicle_tyres as T
from . import vehicle_tyres as VT
from .ops_vehicle_rig import _OnRig

SAYS = {
    T.ROUND: "The tyres stay round, as they are drawn.",
    T.HARD: "Full of air: the tyres give little, so the vehicle feels the road more.",
    T.NORMAL: "The tyres stand on a flat and their walls bulge, by the weight on each wheel at that moment.",
    T.SOFT: "Little air: long flats, walls that bulge a lot, and a softer ride.",
}


class FRESING_OT_vehicle_tyres(_OnRig, bpy.types.Operator):
    """How much air is in this vehicle's tyres: they get flat below and bulge while it drives in an animation"""

    bl_idname = "fresing.vehicle_tyres"
    bl_label = "Tyres"

    air: EnumProperty(name="Tyres", items=[(k, v, "") for k, v in T.TITLES.items()], options={"SKIP_SAVE"},
                      description="Round, or how much air is in the tyres")

    @classmethod
    def description(cls, context, properties):
        return SAYS[properties.air] + " It shows after Build & play"

    def work(self, context, scene, rig):
        VT.put(rig, self.air)
        return ""


CLASSES = (FRESING_OT_vehicle_tyres,)
