"""Passenger side of the dash pad, clear of the screen and instruments."""

from ..kit import Model, rbox, revolve, tube
from ._trim import finishes


def make(v, style):
    y = -0.43 if v.driver_y > 0 else 0.43
    x = min(0.081, v.deep - 0.037)
    out = [rbox("DASH ORGANISER", "rubber", (0.072, 0.316, 0.008), (x, y, 0.002), 0.003, 2)]
    for sign in (-1, 1):
        out.append(rbox("TRAY LIP", v.accent, (0.004, 0.308, 0.011), (x + sign * 0.033, y, 0.010), 0.002, 1))
        out.append(rbox("TRAY END", "black", (0.062, 0.005, 0.011), (x, y + sign * 0.153, 0.010), 0.002, 1))
    if style == "work":
        out.append(rbox("TRIP SHEETS", "paper", (0.054, 0.122, 0.007), (x, y - 0.077, 0.0095), 0.002, 1))
        out.append(rbox("PAPER CLIP", "steel", (0.031, 0.008, 0.002), (x, y - 0.128, 0.014), 0.001, 1))
    else:
        out.append(rbox("PHONE CASE", "black", (0.059, 0.129, 0.011), (x, y - 0.08, 0.0115), 0.005, 2))
        out.append(rbox("PHONE GLASS", "gloss", (0.055, 0.119, 0.0015), (x, y - 0.08, 0.0176), 0.0006, 2))
        out.append(rbox("EARPIECE", "steel", (0.013, 0.0015, 0.0006), (x, y - 0.135, 0.0185), 0.0002, 1))
    out.append(tube("PEN", v.accent, [(x, y - 0.006, 0.011), (x, y + 0.133, 0.011)], 0.005, 12))
    out.append(tube("PEN CAP", "bezel", [(x, y + 0.103, 0.011), (x, y + 0.138, 0.011)], 0.006, 12))
    out.append(rbox("PEN CLIP", "steel", (0.003, 0.031, 0.0015), (x, y + 0.116, 0.017), 0.0006, 1))
    if style == "show":
        for k in (-1, 1):
            out.append(
                revolve("SUNGLASS RIM", v.accent, [(0.022, 0), (0.025, 0), (0.025, 0.004), (0.022, 0.004)], 28, "z", closed=True).moved(
                    t=(x, y + 0.068 + k * 0.03, 0.022)
                )
            )
            out.append(tube("SUNGLASS LENS", "tint_dark", [(x, y + 0.068 + k * 0.03, 0.023), (x, y + 0.068 + k * 0.03, 0.025)], 0.022, 24))
            out.append(rbox("FOLDED TEMPLE", "bezel", (0.004, 0.107, 0.016), (x + k * 0.015, y + 0.068, 0.014), 0.0015, 2))
        out.append(rbox("BRIDGE", "steel", (0.005, 0.014, 0.003), (x, y + 0.068, 0.024), 0.001, 1))
    return Model(out)


MODULES = finishes("things", make, ("trip sheets and pen", "phone and pen", "phone and sunglasses"), ("driver_y",))
