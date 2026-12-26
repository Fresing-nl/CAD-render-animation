"""Study 0571 prototype of ``core/workshop_crane.py`` – ONE overhead-crane shape and rig, shared by the Workshop maker
(0571: a runway the user draws in his own hall), the ready workshop background (0570) and later Lifting L8 (the crane as
a library item with WLL and checks). No Blender.

``Crane`` = the choices (span, runway length, rail height, capacity, single / double girder, hook travel). ``parts``
gives the shapes in the crane's own frame, grouped by what moves them; ``rig`` gives the three joints – bridge travel,
trolley travel, hoist – with their axes, limits and what each rides on. A Blender side (``blender/workshop_crane.py``)
makes one object per group, joints through ``joints.create`` (tagged ``fr_ws``, like the cables' ``fr_cable``), and
the ropes as a stretch driven by the hook's height (a simple-expression driver: works with scripts off).

Frame: origin on the floor under the start of the runway, halfway between the rails; x along the runway, y across
(rails at ±span/2), z up. Metres.

Proportions follow the usual catalogue values of EN 15011 / FEM 1.001 class cranes (girder depth ≈ span / 18 for a box
girder, end carriage wheelbase ≈ span / 6, min. 2.5 m; hook approach ≈ 0.9–1.6 m from the rail); they are shapes for
pictures and motion, not a design. Capacity only sets sizes and the plate text – checks are Lifting L8's.
"""

from __future__ import annotations

from dataclasses import dataclass

from workshop import Part, beam, box, cylinder     # in the app: from .workshop import …


@dataclass
class Crane:
    span: float = 20.9            # rail centre to rail centre
    length: float = 25.8          # runway length
    rail_z: float = 7.0           # top of rail
    capacity_t: float = 10.0
    girders: int = 2              # 1 = single girder (underslung hoist), 2 = double girder (top-running trolley)
    hook_low: float = 0.6         # lowest hook height above the floor
    name: str = "Crane 1"

    # derived sizes -------------------------------------------------------------------------------------------------
    @property
    def depth(self) -> float:          # box girder depth
        return max(0.55, self.span / 18.0)

    @property
    def wheelbase(self) -> float:
        return max(2.5, self.span / 6.0)

    @property
    def gauge(self) -> float:          # girder centres (double girder)
        return 1.8 if self.capacity_t >= 10 else 1.4

    @property
    def hook_high(self) -> float:      # highest hook: below the trolley
        return self.rail_z + (0.25 if self.girders == 2 else -self.depth) - 1.1

    def limits(self) -> dict:
        m = self.wheelbase / 2 + 0.4
        a = 1.2 if self.girders == 2 else 0.9
        return {"bridge": (m, self.length - m), "trolley": (-self.span / 2 + a, self.span / 2 - a),
                "hoist": (0.0, self.hook_high - self.hook_low)}


def parts(c: Crane) -> dict:
    """{group: Part} in the crane frame at the rig's zero (bridge at x = 0, trolley at y = 0, hook at its highest).
    Groups: runway (stands still), bridge, trolley, hook, rope (stretched in Blender), pendant (rides on the bridge)."""
    out = {k: Part(k) for k in ("runway", "bridge", "trolley", "hook", "rope", "pendant")}
    zr = c.rail_z
    # runway: a beam + rail along each side (on the hall's columns: brackets are the hall's)
    for y in (-c.span / 2, c.span / 2):
        beam(out["runway"], (0, y, zr - 0.45), (c.length, y, zr - 0.45), 0.3, 0.8, "steel_column")
        beam(out["runway"], (0, y, zr - 0.03), (c.length, y, zr - 0.03), 0.06, 0.06, "rail_steel")
        for x in (0.05, c.length - 0.05):            # end stops with buffers
            box(out["runway"], (x, y, zr + 0.2), (0.1, 0.3, 0.4), "rail_yellow")
    # bridge: end carriages + girders, at x = 0
    wb = c.wheelbase
    for y in (-c.span / 2, c.span / 2):
        box(out["bridge"], (0, y, zr + 0.35), (wb, 0.45, 0.55), "crane_yellow")
        for x in (-wb / 2 + 0.35, wb / 2 - 0.35):
            cylinder(out["bridge"], (x, y - 0.12, zr + 0.2), (x, y + 0.12, zr + 0.2), 0.2, "rail_steel", n=16)
            box(out["bridge"], (x + (0.45 if x > 0 else -0.45), y + (0.3 if y < 0 else -0.3), zr + 0.4),
                (0.45, 0.25, 0.3), "machine_dark")                              # travel drive
        box(out["bridge"], (wb / 2 + 0.05, y, zr + 0.3), (0.1, 0.25, 0.25), "rubber")      # buffers
        box(out["bridge"], (-wb / 2 - 0.05, y, zr + 0.3), (0.1, 0.25, 0.25), "rubber")
    ys = (-c.gauge / 2, c.gauge / 2) if c.girders == 2 else (0.0,)
    dz = c.depth
    for x in ys:
        top = zr + 0.62
        beam(out["bridge"], (x, -c.span / 2 + 0.25, top - dz / 2), (x, c.span / 2 - 0.25, top - dz / 2), 0.45, dz,
             "crane_yellow")
        if c.girders == 2:     # trolley rail on the girder
            beam(out["bridge"], (x, -c.span / 2 + 0.4, top + 0.04), (x, c.span / 2 - 0.4, top + 0.04), 0.05, 0.08,
                 "rail_steel")
    if c.girders == 2:          # walkway with a rail along one girder
        y0 = -c.gauge / 2 - 0.6
        beam(out["bridge"], (y0, -c.span / 2 + 0.3, zr + 0.62 - 0.02), (y0, c.span / 2 - 0.3, zr + 0.62 - 0.02), 0.75,
             0.03, "galvanized")
        beam(out["bridge"], (y0 - 0.36, -c.span / 2 + 0.3, zr + 1.65), (y0 - 0.36, c.span / 2 - 0.3, zr + 1.65), 0.04,
             0.04, "rail_yellow")
    # capacity plate on the girder's side ("10 t" – the material of the plate is a picture in Blender)
    box(out["bridge"], (-c.gauge / 2 - 0.24 if c.girders == 2 else -0.24, 0.0, zr + 0.62 - dz / 2), (0.02, 1.6, 0.5),
        "plate")
    # trolley at y = 0
    if c.girders == 2:
        zt = zr + 0.62 + 0.1
        box(out["trolley"], (0, 0, zt + 0.15), (c.gauge + 0.5, 1.9, 0.3), "crane_yellow")              # frame
        cylinder(out["trolley"], (-0.55, -0.6, zt + 0.65), (-0.55, 0.6, zt + 0.65), 0.38, "machine_dark", n=20)  # drum
        box(out["trolley"], (0.55, 0.0, zt + 0.6), (0.6, 0.9, 0.6), "machine_dark")                   # hoist motor
        box(out["trolley"], (0.55, -0.75, zt + 0.55), (0.5, 0.35, 0.5), "machine_body")              # gearbox
        for x in (-c.gauge / 2, c.gauge / 2):
            for y in (-0.7, 0.7):
                cylinder(out["trolley"], (x - 0.08, y, zt + 0.02), (x + 0.08, y, zt + 0.02), 0.12, "rail_steel")
        rope_top = zt + 0.3
    else:
        zt = zr + 0.62 - c.depth
        box(out["trolley"], (0, 0, zt - 0.35), (0.7, 1.4, 0.6), "machine_dark")
        cylinder(out["trolley"], (0, -0.55, zt - 0.45), (0, 0.55, zt - 0.45), 0.22, "machine_body")
        rope_top = zt - 0.65
    # hook block at its highest: top at hook_high + 1.0
    zh = c.hook_high
    box(out["hook"], (0, 0, zh + 0.75), (0.32, 0.7, 0.5), "crane_yellow")              # sheave block
    box(out["hook"], (0.17, 0, zh + 0.75), (0.01, 0.6, 0.4), "hook_stripes")
    box(out["hook"], (-0.17, 0, zh + 0.75), (0.01, 0.6, 0.4), "hook_stripes")
    cylinder(out["hook"], (0, 0, zh + 0.5), (0, 0, zh + 0.25), 0.06, "rail_steel")     # shank
    _hook(out["hook"], (0, 0, zh + 0.25), 0.16, 0.055)
    # ropes: unit length 1 m hanging from z = 0 down; Blender scales them to rope_top - (hook top)
    for x in (-0.09, 0.09):
        for y in (-0.22, 0.22):
            cylinder(out["rope"], (x, y, 0.0), (x, y, -1.0), 0.012, "rope", n=6, caps=False)
    # pendant: a cable from the bridge down to ~1.3 m and a control box
    yp = -c.span / 2 + 2.0
    xg = -c.gauge / 2 - 0.4 if c.girders == 2 else -0.4
    cylinder(out["pendant"], (xg, yp, zr + 0.1), (xg, yp, 1.45), 0.008, "rubber", n=6)
    box(out["pendant"], (xg, yp, 1.3), (0.09, 0.12, 0.32), "rail_yellow")
    return out, {"rope_top": rope_top, "block_top": zh + 1.0}


def _hook(part: Part, top, r, rr, n=14):
    """A J-shaped hook: a bent round bar below ``top``."""
    import math
    import numpy as np
    x0, y0, z0 = top
    pts = [np.array([x0, y0, z0]), np.array([x0, y0, z0 - 0.12])]
    cz = z0 - 0.12 - r
    for k in range(1, n + 1):
        a = math.pi * 1.25 * k / n
        pts.append(np.array([x0 - r * math.sin(a), y0, cz + r * math.cos(a)]))
    for a, b in zip(pts[:-1], pts[1:]):
        cylinder(part, a, b, rr, "rail_steel", n=10, caps=False)


def rig(c: Crane) -> list[dict]:
    """The three joints (crane frame): name, kind, the group it moves, the group it rides on, axis origin + direction,
    limits. Hoist positive = hook down (the value is the hook's drop from its highest point)."""
    lim = c.limits()
    return [
        {"name": f"{c.name} bridge", "kind": "SLIDE", "moves": "bridge", "on": "runway", "origin": (0, 0, c.rail_z),
         "direction": (1, 0, 0), "limits": lim["bridge"], "start": lim["bridge"][0]},
        {"name": f"{c.name} trolley", "kind": "SLIDE", "moves": "trolley", "on": "bridge", "origin": (0, 0, c.rail_z),
         "direction": (0, 1, 0), "limits": lim["trolley"], "start": 0.0},
        {"name": f"{c.name} hoist", "kind": "SLIDE", "moves": "hook", "on": "trolley",
         "origin": (0, 0, c.hook_high), "direction": (0, 0, -1), "limits": lim["hoist"], "start": 1.5},
    ]


def from_runway(rails_y, x0, x1, rail_z, **kw) -> Crane:
    """A crane on a runway the user drew: the span follows the rails, the length the runway."""
    return Crane(span=abs(rails_y[1] - rails_y[0]), length=x1 - x0, rail_z=rail_z, **kw)
