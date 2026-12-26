"""How long a bus stands at a stop and whether its ramp comes out: settings of the project (task 0888f), used by ops_vehicle_moves.py. A module of its
own: it loads without the vehicles' shapes."""

from __future__ import annotations

from bpy.props import BoolProperty, FloatProperty

SCENE_PROPS = {
    "vehicle_stand": FloatProperty(name="Stands (s)", default=6.0, min=0.0, soft_max=60.0, step=50, precision=1, subtype="TIME", unit="TIME",
                                   description="How long the bus stands with its doors open at a stop, in seconds. Used by Stop here and by Stop at this point"),
    "vehicle_ramp": BoolProperty(name="Ramp out", default=True,
                                 description="Lays the ramp out at a stop, for a wheelchair or a pram. Off: it only kneels and opens its doors"),
}
