"""What moves on a bus beside its doors (task 0888f; sizes: REF-buses.md, part 3): the ramp in the floor, the luggage flaps, the lift of a
coach, the charging arm, the hatches in the roof. Each moving piece is a node of its own with a hinge (``kit.Door``); drawn shut.
``core/vehicles/bus_moves.py`` says in which order and how far they go.
"""
from __future__ import annotations

import math

from ..bus_frame import Shape, Side, Thing
from ..kit import Door as Hinge
from ..parts import opened
from ._kit import Bench, Wall, flat, rbox
from ._ways import swing_out

RAMP = (.82, 1.00)                      # the ramp: wide, long
LIFT = (.80, 1.15)                      # the lift's plate: wide, long
LIFT_STANDS = .068                      # the plate's face over the road when it is down (its edge just touches)
LIFT_DOOR = 1.10                        # metres along the side
LIFT_LIP = .030                        # the hinge of the lift's outer flap lies this far under the plate's face
LIFT_FLAP = .20                         # that flap: this long; the stop while the lift moves, the way over the edge on the road
ARM_BACK = .25                          # the plate begins this far behind the lift's arms


# --------------------------------------------------------------------------------------------- the ramp
def ramp(v):
    """A plate that lies in the floor behind a door and folds out over the step. x = 0 its front end; the left side."""
    b, (w, d), z, y = Bench(v), RAMP, v.floor_z, v.half - .060
    m = -w / 2
    r, s = (.004, 1) if b.near else (0, 0)
    b.add(rbox("RAMP PLATE", "alu", (w, d, .030), (m, y - d / 2, z - .012), r, s, node="ramp"))
    if b.near:
        for x in (w / 2 - .02, -w / 2 + .02):                          # yellow edges, above and below
            for q in (.0045, -.0285):
                b.add(rbox("RAMP EDGE", "reflex_amber", (.035, d - .03, .002), (m + x, y - d / 2, z + q), 0, 0, node="ramp"))
        b.add(rbox("RAMP EDGE", "reflex_amber", (w - .09, .035, .002), (m, y - d + .03, z - .0285), 0, 0, node="ramp"))
        b.add(rbox("RAMP HANDLE", "black", (.13, .03, .003), (m, y - d + .10, z + .0045), 0, 0, node="ramp"))
        for k in range(9 if v.close else 0):                           # ribs against slipping, on what is the top when it lies outside
            b.add(rbox("RAMP RIB", "steel", (w - .10, .006, .003), (m, y - .12 - .095 * k, z - .0285), 0, 0, node="ramp"))
    b.doors["ramp"] = Hinge((m, y, z - .012), "x", -186.0, "")          # flat outside at -180; how far down: ``bus_moves.ramp_end``
    return b.done()


# --------------------------------------------------------------------------------------------- the luggage flap
def flap(v):
    """A bay of the side below the floor whose panel swings out on two arms and stays upright; behind it the luggage hold."""
    b, L, near = Wall(v), v.length, v.near
    top = min(v.z1, v.floor_z - .07)
    if top - v.z0 < .45:                                               # no room for luggage under this floor: a panel
        b.wall("SIDE PANEL", "body", -.004, -L + .004, v.z0, v.z1)
        return b.done()
    g = .004 if near else 0
    if v.z1 - top > .01:
        b.wall("SIDE PANEL", "body", -g, -L + g, top, v.z1)
    b.wall("LUGGAGE FLAP", "body", -g, -L + g, v.z0, top - .010, node="flap")
    if L > .9:
        b.lamp("SIDE MARKER", "side.L", "side_marker", (.11, .016, .035), (-L / 2, v.half, v.z0 + .07), (0, 1, 0), .005, "reflex_amber")
        b.out[-1].node = "flap"
    if v.close:
        for x in (-.12, -L + .12):
            b.wall("FLAP HANDLE", "black", x + .06, x - .06, v.z0 + .10, v.z0 + .13, .002, .01, node="flap")
    if near:                                                           # the hold: floor, back, ceiling, both ends
        y0, y1, a, c, m = .16, v.half - .045, v.z0 + .02, top - .02, "dark"
        for x in (0, -L):                                              # the frame round the opening
            b.add(rbox("HOLD POST", "black", (.05, .04, top - v.z0), (x + (-.025 if x == 0 else .025), v.half - .058, (top + v.z0) / 2), 0, 0))
        b.add(flat("LUGGAGE HOLD", "trim", [(0, y0, a), (0, y1, a), (-L, y1, a), (-L, y0, a)]), flat("LUGGAGE HOLD", m, [(0, y0, c), (-L, y0, c), (-L, y1, c), (0, y1, c)]),
              flat("LUGGAGE HOLD", m, [(0, y0, a), (-L, y0, a), (-L, y0, c), (0, y0, c)]), flat("LUGGAGE HOLD", m, [(0, y0, a), (0, y0, c), (0, y1, c), (0, y1, a)]),
              flat("LUGGAGE HOLD", m, [(-L, y0, a), (-L, y1, a), (-L, y1, c), (-L, y0, c)]))
    r = min(.545, top - .18 - v.z0)
    py, pz, dy = v.half - .125, top - .10, .070
    dz = math.sqrt(r * r - dy * dy)
    for x in (-.075, -L + .075) if near else ():
        b.rail("FLAP ARM", "black", [(x, py, pz), (x, py + dy, pz - dz)], .014, 8)
        b.out[-1].node = "flap_arm"
        b.add(rbox("FLAP ARM FOOT", "black", (.05, .03, .08), (x, v.half - .046, pz - dz), .004, 1, node="flap"))
    if not near:                                                       # far away the arm is one small face: the flap still has something to hang on
        b.add(flat("FLAP ARM", "black", [(-.07, py, pz), (-.09, py, pz), (-.09, py + dy, pz - dz), (-.07, py + dy, pz - dz)], "flap_arm"))
    turn = math.degrees(math.atan2(dz, dy)) + 24.0
    b.doors["flap_arm"] = Hinge((-L / 2, py, pz), "x", turn, "")
    b.doors["flap"] = Hinge((-L / 2, py + dy, pz - dz), "x", -turn, "flap_arm")
    if v.z0 <= v.skirt + .001 and near:
        b.add(flat("FLOOR", "trim", [(0, .60, v.floor_z), (-L, .60, v.floor_z), (-L, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
        b.inner("LINING", "interior", 0, -L, v.floor_z, v.z1)
    return b.done()


# --------------------------------------------------------------------------------------------- the lift of a coach
def lift_sizes(floor: float) -> tuple:
    """(the arms' length, their pivot above the road, degrees up and down from level) for a floor this high."""
    z = round((floor + .045) / 2, 4)
    r = max(.70, (floor - z) / math.sin(math.radians(70.0)))
    return r, z, math.degrees(math.asin((floor - z) / r))


def flap_turn() -> float:
    """Degrees the lift's outer flap folds out until its end lies on the road the lift stands on."""
    return 90.0 + math.degrees(math.asin((LIFT_STANDS - LIFT_LIP) / LIFT_FLAP))


def lift(v):
    """A door for wheelchairs over the hold, and the lift that slides out from under the floor: its plate hangs on two arms that lift it to
    the floor and let it down to the road; it stays level. Drawn stowed. A bay of the left side as wide as ``LIFT_DOOR``."""
    b, L, near = Wall(v), v.length, v.near
    r, zp, _deg = lift_sizes(v.floor_z)
    (w, d), F, top = LIFT, .05, v.clear
    lo, hi = zp - .075, zp - LIFT_LIP + LIFT_FLAP + .006                                      # the slot it comes out of
    m, z0 = -L / 2, v.floor_z + .01
    b.wall("SIDE PANEL", "body", -.004, -L + .004, v.z0, lo), b.wall("SIDE PANEL", "body", -.004, -L + .004, hi, z0)
    for x in (0, -L + F):
        b.wall("DOOR FRAME", "black", x, x - F, z0, top), b.wall("SIDE PANEL", "body", x, x - F, lo, hi)
    if v.z1 - top > .01:
        b.wall("DOOR HEADER", "gloss", 0, -L, top, v.z1)
    a, c, node = -F, -L + F, "leaf_a"
    glass = v.floor_z + .70
    b.wall("DOOR PANEL", "body", a - .004, c + .004, z0 + .005, glass, -.014, .03, .004, node)
    b.wall("DOOR GLASS", "glass", a - .035, c + .035, glass + .03, top - .06, -.014, .01, 0, node)
    for p, q, z, t in ((a - .004, c + .004, glass, glass + .03), (a - .004, c + .004, top - .06, top - .005), (a - .004, a - .035, glass + .03, top - .06), (c + .035, c + .004, glass + .03, top - .06)):
        b.wall("DOOR EDGE", "black", p, q, z, t, -.013, .03, .002, node)
    swing_out(b, node, c, -1, a - c - .02, z0, top)
    b.add(flat("FLOOR", "trim", [(0, .60, v.floor_z), (0, v.half - .03, v.floor_z), (-L, v.half - .03, v.floor_z), (-L, .60, v.floor_z)]))
    # stowed: slid in by D
    out = v.half + .03                                                 # the arms' pivot when it is out
    D = r + d - ARM_BACK + .035 + (out - v.half)
    y = out - D
    plate = (m, y + r - ARM_BACK + d / 2, zp - .0175)
    if near:
        e = .004
        for q in (1, -1):
            x = m + q * (w / 2 + .055)
            b.add(rbox("LIFT RAIL", "steel", (.05, D + .10, .06), (x, y - D / 2 + .02, zp), e, 1, node="lift_slide"),
                  rbox("LIFT PIVOT", "black", (.045, .10, .13), (x, y, zp), 0, 0, node="lift_slide"),
                  rbox("LIFT EDGE", "reflex_amber", (.018, d, .05), (m + q * (w / 2 - .015), plate[1], zp + .01), 0, 0, node="lift"))
            b.rail("LIFT ARM", "alu", [(x - q * .030, y, zp), (x - q * .030, y + r, zp)], .020, 8)
            b.out[-1].node = "lift_arm"
        b.add(rbox("LIFT RAIL", "steel", (w + .16, .06, .06), (m, y - D + .04, zp), 0, 0, node="lift_slide"),
              rbox("LIFT PLATE", "alu", (w - .03, d, .035), plate, 0, 0, node="lift"),
              rbox("LIFT SHAFT", "steel", (w - .02, .04, .04), (m, y + r, zp - .045), 0, 0, node="lift"),
              rbox("LIFT CASE", "dark", (L - 2 * F, .02, hi - lo), (m, max(y - D - .02, -v.half + .10), (lo + hi) / 2), 0, 0))
    else:
        b.add(flat("LIFT RAIL", "steel", [(m, y - D, zp + .03), (m, y - D, zp - .03), (m, y, zp - .03), (m, y, zp + .03)], "lift_slide"), flat("LIFT ARM", "alu", [(m, y, zp + .02), (m, y, zp - .02), (m, y + r, zp - .02), (m, y + r, zp + .02)], "lift_arm"),
              rbox("LIFT PLATE", "alu", (w - .03, d, .035), plate, 0, 0, node="lift"))
    hinge = zp - LIFT_LIP                                              # the front's lower edge stays with the plate, the rest is the flap at its end
    b.wall("LIFT FRONT", "body", m + L / 2 - F - .006, m - L / 2 + F + .006, lo + .006, hinge - .002, node="lift")
    b.wall("LIFT FLAP", "body", m + L / 2 - F - .006, m - L / 2 + F + .006, hinge, hinge + LIFT_FLAP, node="lift_flap")
    b.doors["lift_slide"] = Hinge((m, y, zp), "slide", (0.0, D, 0.0), "")
    b.doors["lift_arm"] = Hinge((m, y, zp), "x", _deg, "lift_slide")
    b.doors["lift"] = Hinge((m, y + r, zp), "x", -_deg, "lift_arm")
    b.doors["lift_flap"] = Hinge((m, v.half, hinge), "x", -flap_turn(), "lift")
    if v.open:
        b.out = opened(b.out, b.doors, {"leaf_a": 1.0, "arm_a": 1.0})
    return b.done()


# --------------------------------------------------------------------------------------------- on the roof
LINK = 1.05                             # metres of each of the arm's two halves


def arm(v):
    """The charging arm, folded: the lower half climbs to the front, the upper one back over it, the rails on top. All of it goes straight up."""
    b, L = Bench(v), v.length
    x0, x1, z, rise = -1.35, -1.35 + LINK, .10, .045
    e, s = (.008, 1) if b.near else (0, 0)
    b.block("ARM FOOT", "black", (1.25, .86, .05), (-.86, 0, .025), e, s)
    if b.near:
        for y in (.36, -.36):
            b.block("ARM BEARING", "black", (.10, .05, .12), (x0, y, .09), .01, 1)
        b.rail("ARM DRIVE", "steel", [(-.55, 0, .085), (-1.12, 0, .085)], .030, 12)
    if b.near:
        for q in (1, -1):
            b.rail("CHARGING ARM", "alu", [(x0, q * .30, z), (x1, q * .30, z + rise)], .024, 10)
            b.out[-1].node = "arm_low"
            b.rail("CHARGING ARM", "alu", [(x1, q * .24, z + rise), (x0, q * .24, z + 2 * rise)], .020, 10)
            b.out[-1].node = "arm_up"
    else:
        for node, z0, z1 in (("arm_low", z, z + rise), ("arm_up", z + 2 * rise, z + rise)):
            b.add(flat("CHARGING ARM", "alu", [(x0, .3, z0), (x0, -.3, z0), (x1, -.3, z1), (x1, .3, z1)], node))
    if b.near:
        for x, zz, wide, node in ((x0, z, .80, "arm_low"), (x1, z + rise, .66, "arm_up"), (x0, z + 2 * rise, .56, "arm_head")):
            b.rail("ARM SHAFT", "steel", [(x, wide / 2, zz), (x, -wide / 2, zz)], .017, 10)
            b.out[-1].node = node
    top = z + 2 * rise
    b.add(rbox("CHARGING HEAD", "black", (.30, .95, .035), (x0, 0, top + .03), e, s, node="arm_head"))
    for y in (.42, .20, -.20, -.42) if b.near else (.3, -.3):
        b.add(rbox("CHARGING RAIL", "alu", (.66, .045, .035), (x0, y, top + .062), e, s, node="arm_head"))
    b.doors["arm_low"] = Hinge((x0, 0, z), "y", 45.0, "")
    b.doors["arm_up"] = Hinge((x1, 0, z + rise), "y", -90.0, "arm_low")
    b.doors["arm_head"] = Hinge((x0, 0, top), "y", 45.0, "arm_up")
    b.boxes = [((L, .95, .22), (-L / 2, 0, .11))]
    return b.done()


ARM_TOP = .10 + 2 * .045 + .062 + .0175      # the rails' upper face above the roof, folded
ARM_REST = math.degrees(math.asin(.045 / LINK))


def hatch(v):
    """A roof hatch: its lid lifts at the front, for air."""
    b, L = Bench(v), v.length
    e, s = (.008, 1) if b.near else (0, 0)
    b.add(rbox("ROOF HATCH FRAME", "black", (L - .03, .77, .022), (-L / 2, 0, .011), 0, 0), rbox("ROOF HATCH OPENING", "dark", (L - .12, .68, .004), (-L / 2, 0, .0235), 0, 0),
          rbox("ROOF HATCH", "body", (L, .80, .034), (-L / 2, 0, .043), e, v.pick(2, 1, 0), node="hatch"))
    b.doors["hatch"] = Hinge((-L + .02, 0, .028), "y", 8.0, "")
    b.boxes = [((L, .80, .06), (-L / 2, 0, .03))] if L * .8 > .15 else []
    return b.done()


BAY = ("length", "z0", "z1", "half", "skirt", "floor_z")
MODULES = (
    Side("flap", "Luggage flap", flap, asks=BAY),
    Shape("ramp", "Ramp", ramp, asks=("half", "floor_z")),
    Shape("lift", "Wheelchair lift", lift, asks=("length", "z0", "z1", "half", "clear", "floor_z", "open")),
    Thing("arm", "Charging arm", arm, asks=("length",), room=lambda v: 1.7, high=lambda v: .28, wide=lambda v: 1.1, mass=.12, mount="front", gives=("arm",), weight=.4, needs=(("battery", "A charging arm belongs to a battery bus"), ("-rails", "The bus has charging rails, the arm is on the pole"))),
    Thing("hatch", "Roof hatch", hatch, asks=("length",), room=lambda v: .90, high=lambda v: .06, wide=lambda v: .80, most=3, mass=.01, weight=2),
    Thing("lift", "Wheelchair lift", lambda v: Bench(v).done(), where="side", room=lambda v: LIFT_DOOR, tall=lambda v: .9, mass=.35, weight=.5, fits=("coach",), not_for=("old", "double")),
)
