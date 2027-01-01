"""The engines as modules (task 0896a): which there are, how high and how heavy, what fits behind them. The shapes: ``inline.py``, ``vee.py``,
``electric.py``. Which one a truck has by itself: ``truck_drive.py``.
"""
from __future__ import annotations

from ..truck_drive import Engine
from . import electric, inline, vee

ASKS = ("tilt", "rail", "under", "open", "condition", "colour", "transfer", "lever")
AUTO, HEAVY = ("auto_12", "auto_12_retarder", "automatic", "manual"), ("auto_12", "auto_12_retarder", "manual")


def _in_line(i, needs_tyre=0.0, boxes=AUTO, weight=0):
    k = inline.KINDS[i]
    return Engine(i, k.label, inline.engine(i), weight=weight, asks=ASKS + ("low_elbow",), mass=k.mass, sort="gas" if k.fuel == "gas" else "diesel", top=k.top, fan_r=k.fan, half=k.wide, deep=k.pan, long=k.L, boxes=boxes, tyre=needs_tyre)


MODULES = (
    _in_line("four_5", boxes=("automatic", "auto_12", "manual")), _in_line("six_9"), _in_line("six_11", .43), _in_line("six_13", .43, HEAVY + ("automatic",)), _in_line("six_16", .46, HEAVY),
    Engine("v8_16", vee.V8.label, vee.vee, weight=0, asks=ASKS, mass=vee.V8.mass, top=.62, fan_r=vee.V8.fan, half=.44, deep=vee.V8.pan, long=vee.V8.L, boxes=HEAVY, tyre=.46, up=.045),
    _in_line("gas_13", .43, HEAVY + ("automatic",)), _in_line("old_12", .43, ("manual", "automatic")),
    Engine("electric", "Electric motor in the frame", electric.power, weight=0, asks=ASKS, mass=.62, sort="electric", top=.30, fan_r=.235, half=.36, deep=.23, long=1.17, unit="motor"),
    Engine("electric_axle", "Electric motors at the axle", electric.power, weight=0, asks=ASKS, mass=.70, sort="electric", top=.30, half=.36, deep=.23, long=1.17, fan_r=.235, unit="axle_motors"),
    Engine("fuel_cell", "Fuel cell with an electric motor", electric.fuel_cell, weight=0, asks=ASKS, mass=.80, sort="fuel_cell", top=.38, fan_r=.235, half=.36, deep=.23, long=1.21, unit="motor"),
)
