"""The masts of the big forklifts and of the rough-ground one (task 0891c, group B): ``lift_mast.stand`` with heavy rails, two thick lifting cylinders
behind them and tilting cylinders from the chassis. What they lift to: the makers' sheets in ``tasks/0891/REF-trucks-big.md``."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move
from ..machine_frame import Arm, Field, Number, Option
from . import _lift as L                                              # noqa: F401
from ._kit import back_of, tool_scale
from .lift_mast import FREE, STAGES, Way, height, stand
from .masts import lifts as lifts_of                                   # noqa: F401

SIDE_SHIFT = Field("side", "Shifts the forks sideways", (Option("yes", "Yes", 3), Option("no", "No", 1)))


def sizes(v) -> dict:
    """The rails and the cylinders of one: ``s`` as the forks' own scale, so their hooks meet the carriage's bars."""
    s, t = tool_scale(v), v.lifts
    return {"s": s, "deep": float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.130, .155, .195, .25, .33, .40])), "wall": float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.055, .068, .080, .098, .135, .165])),
            "lift_r": .026 * s + .004, "tilt_r": float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.036, .044, .052, .066, .092, .108])), "wide": min(v.arm_wide - .04, float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.86, .96, 1.20, 1.36, 1.75, 2.0])))}


def back(v) -> float:
    """x of the outer rails' back."""
    q = sizes(v)
    return v.face - back_of(v) - .040 * q["s"] - .018 - q["deep"]


def clear(v) -> float:
    """x behind which nothing of the mast comes, at the height of the front axle."""
    q = sizes(v)
    return back(v) - .024 - 2 * q["lift_r"]


def cylinder_y(v) -> float:
    q = sizes(v)
    return q["wide"] / 2 - q["wall"] * .55 - q["lift_r"] - q["tilt_r"] - .022


def way(v, kind) -> Way:
    q = sizes(v)
    n = int(v.stages)
    free = "full" if n > 2 else v.free
    lift = v.height or usual_lift(v, kind)
    fx, fz, mz = (dict(v.n)[k] for k in ("tx", "tz", "mz"))              # the tilting cylinders: their foot on the chassis, their pin's height on the mast
    return Way(n, free, lift, q["s"], q["deep"], q["wall"], q["wide"], plate_of(v), foot=max(.07, .30 * v.tyre_r if kind == "rough" else .20 * v.tyre_r), tilt=(0.0, v.tyre_r), cylinders=(fx, cylinder_y(v), fz, mz, q["tilt_r"]), side=v.side == "yes")


def plate_of(v) -> float:
    t = v.lifts
    return round(v.width * .985 if t >= 10 else min(v.width * .80, 1.90) if t > 5.1 else min(v.width * .82, 1.40), 3)


def usual_lift(v, kind) -> float:
    return {"mid": 3.6, "heavy": 4.0, "steel": 4.0, "low": 2.0, "rough": 3.7}[kind]


def work_of(kind, most2, most3):
    def work(v):
        bad, n = [], int(v.stages)
        lift = v.height or usual_lift(v, kind)
        if n > 2 and v.free == "small":
            bad.append(("Three sections always come with full free lift", ("free", "stages")))
        if n > 2 and v.lifts > 32.1:
            bad.append(("Above 32 t the mast has two sections", ("stages",)))
        most = most2 if n == 2 else most3
        if lift > most + 1e-6:
            bad.append((f"{('Two', 'Three')[n - 2]} sections lift to at most {most:g} m here, not {lift:g}", ("height", "stages")))
        return {"height": round(float(lift), 3)}, bad
    return work


def rig_of(kind, back_, forth):
    def rig(v, base):
        o = way(v, kind)
        r = stand(v, base, o)
        r.moves = [Move("lift", "Forks at", 0.0, o.lift, "m", .01, .10), Move("tilt", "Mast tilted back", -forth, back_, "°", .5)]
        if o.side:
            r.moves.append(Move("side", "Forks to the left", -.10, .10, "m", .01))
        return r
    return rig


ASKS = ("lifts", "face", "arm_wide", "width", "tyre_r", "nose", "n")
FIELDS = (STAGES, Number("height", "Lifts to", 2.0, 7.0, .05), FREE, SIDE_SHIFT)
STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0, "tilt": 0.0}}


def arm(i, label, kind, back_, forth, most2, most3, wide):
    return Arm(i, label, None, asks=ASKS, work=work_of(kind, most2, most3), rig=rig_of(kind, back_, forth), high=lambda v: height(way(v, kind)), wide=wide, gives=("lifts_forks",), stands=STANDS, fields=FIELDS,
               moves=(Move("lift", "Forks at", 0.0, 7.0, "m", .01, .10), Move("tilt", "Mast tilted back", -15.0, 15.0, "°", .5), Move("side", "Forks to the left", -.10, .10, "m", .01)))


MODULES = (arm("big_mast", "Heavy mast", "mid", 10.0, 6.0, 6.0, 6.6, .80), arm("heavy_mast", "Heavy mast with thick cylinders", "heavy", 10.0, 5.0, 6.0, 6.6, 1.0), arm("steel_mast", "Short thick mast", "steel", 10.0, 5.0, 6.5, 6.0, 1.2),
           arm("ship_mast", "Low mast for ships", "low", 8.0, 5.0, 3.0, 3.0, 1.2), arm("rough_mast", "Mast that tilts far", "rough", 12.0, 10.0, 5.6, 7.0, .74))
