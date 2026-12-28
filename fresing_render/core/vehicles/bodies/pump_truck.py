"""What a concrete pump's arm stands on, drawn (task 0894h): turret, front deck, the four legs in two makes, pump and hopper, walkway, control stand, racks.

Places (d, y, z) as in ``pump_stand``, whose numbers it draws. Nodes: ``turret`` (with ``ram_a`` / ``rod_a``), per leg ``outrigger_front.L`` (the box or the bent
beam), ``outrigger_beam_1.L`` / ``_2.L`` (what slides out of it), ``outrigger_jack_front.L`` / ``_rear.L`` (the foot, down), ``outrigger_rear.L``;
``hopper_lid``, ``agitator``."""
from __future__ import annotations

from . import pump_arm as PA, pump_stand as PS
from ..kit import part
from .pump_drum import legs_slide
from ._works import Works, math, np, rect, rounded, turn
from .pump_look import BEND, PIPE_R, bow, clamp

T = PA.TURRET
UP = (0, 1.0, 0)
CURB = .60                                      # the walkway over the pump
RING = 1.36                                     # the slewing ring on its column
FOOT0 = -.60                                    # a foot's lower face on the road
RAIL_Y = .724


def rear(size, fold):
    """Places at the rear end: L the body's end, j the jacks, h0 .. h1 the hopper, w0 the walkway's front."""
    L = PS.length(size, fold)
    return dict(L=L, j=L - PS.REAR_JACK, h0=L - 1.12, h1=L - .02, w0=L - 3.15)


def pump_room(size, fold, make):
    """The pump's lengths: (stroke, front end of the drive cylinders)."""
    g = rear(size, fold)
    s = .80 if make == "slide" else 1.40 if size <= 36 else 1.70
    front = g["h0"] - .02 - s - .36 - s - .06
    if make == "curve":
        front = max(front, max(q.back for q in beams(size, fold)) + .12)
    return s, front


# --------------------------------------------------------------------------------------------- turret
def turret(b: Works, a: PA.Arm, q, pipe):
    """The slewing column with the two cheeks A hinges between, its ram, the concrete pipe going up. Call inside ``move("turret")``."""
    w, P = float(a.wide[0]) + .010, PA.PIVOT
    b.lathe("TURRET RING", "body", [(0, 0), (.435, 0), (.435, .055), (0, .055)], (T, 0, RING + .085), "z", 40)
    o = [(T - .50, -.34), (T - .50, .34), (T - .22, .62), (T + .10, .62), (T + .36, w + .03), (T + .36, -w - .03), (T + .10, -.62), (T - .22, -.62)]
    b.sheet("TURRET BASE", "body", rounded(o, .08, 5 if b.close else 2) if b.near else o, "top", RING + .14, RING + .165)
    for s in (1, -1):                                                           # the slewing gear hangs beside the ring, its pinion in the ring's teeth
        c = (T - .20, s * .50)
        b.lathe("SLEW GEAR", "body", [(0, -.32), (.055, -.32), (.055, -.20), (.10, -.18), (.105, .14), (0, .14)], (*c, RING), "z", 20)
        if b.near:
            b.lathe("SLEW MOTOR", "black", [(0, 0), (.062, 0), (.062, .15), (.045, .165), (0, .165)], (*c, RING + .165), "z", 16)
    if b.close:
        for k in range(20):
            t = 2 * math.pi * k / 20
            b.pipe("RING BOLT", "steel", [(T + .40 * math.cos(t), .40 * math.sin(t), RING + .160), (T + .40 * math.cos(t), .40 * math.sin(t), RING + .182)], .013, 5)
    n = 7 if b.close else 2
    z0 = RING + .165                                                            # behind the ring the cheeks go down and carry the ram's foot
    o = rounded([(T - .44, z0), (T + .50, z0), (T + .50, 1.03), (T + .80, 1.03), (T + .81, 1.40), (T + .47, 1.98), (T + .21, 2.42), (T + .20, P + .15), (T - .19, P + .15), (T - .36, 2.30), (T - .44, 1.90)], .06 if b.near else 0, n if b.near else 1)
    hole = [(T + .115 * math.cos(t), 1.76 + .115 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20 if b.close else 8, endpoint=False)]
    b.sheet("TURRET CHEEK", "body", o, "side", w, w + .028, .004, both=True, holes=[hole] if b.near else [])
    b.sheet("TURRET CHEEK EDGE", "body", rounded([(T - .30, z0 + .03), (T + .28, z0 + .03), (T + .12, 2.27), (T - .20, 2.27)], .08, n), "side", w + .027, w + .034, 0, both=True, holes=[hole])
    b.sheet("TURRET FRONT", "body", [(-w, z0), (w, z0), (w, 2.24), (-w, 2.24)], "front", T - .41, T - .385)
    b.sheet("TURRET FRONT", "body", [(-w, 1.98), (w, 1.98), (w, 2.36), (-w, 2.36)], "front", T + .16, T + .18) if not b.near else None
    for k in range(3) if b.near else ():
        b.box("TURRET RIB", "body", (T - .385, T - .265), (-w + .12 + k * (w - .12), -w + .135 + k * (w - .12)), (z0, 2.10), 0)
    r = .078
    b.pipe("BOOM PIN", "steel", [(T, -w - .05, P), (T, w + .05, P)], r, 18)
    for s in (1, -1) if b.near else ():
        b.lathe("PIN COLLAR", "body", [(0, 0), (r + .055, 0), (r + .055, .012), (r + .01, .012), (r + .01, .004), (0, .004)], (T, s * (w + .034), P), "y" if s > 0 else (0, -1.0, 0), 26)
    # the ram that lifts the arm
    eye, at, qs, tilt, rod = PA.lifter(a)
    F = np.array([T + PA.FOOT[0], PA.FOOT[1]])
    E = np.array([T + at[0], at[1]])
    v = (E - F) / np.hypot(*(E - F))
    n3 = lambda p, y=0.0: (float(p[0]), y, float(p[1]))                          # noqa: E731
    now = float(q[0])
    val = lambda xs: float(np.interp(now, qs, xs))                               # noqa: E731
    home, out = float(np.hypot(*(E - F))), float(rod[-1])
    b.pipe("LINK PIN", "steel", [n3(F, -w - .05), n3(F, w + .05)], .048, 14)
    for s in (1, -1):
        b.lathe("RAM FOOT", "body", [(.050, 0), (.085, 0), (.085, w - .115), (.050, w - .115)], (F[0], s * .115, F[1]), "y" if s > 0 else (0, -1.0, 0), 18)
    with b.move("ram_a", n3(F), UP, float(tilt[np.abs(tilt).argmax()]), val(tilt)):
        g = F + v * (home - .13)
        b.pipe("RAM BARREL", "body", [n3(F + v * .05), n3(g)], .105, 22)
        b.pipe("RAM EYE", "body", [n3(F, -.11), n3(F, .11)], .10, 18)
        if b.near:
            b.pipe("RAM GLAND", "steel", [n3(g - v * .06), n3(g + v * .02)], .115, 22)
            b.pipe("RAM PIPE", "steel", [n3(F + v * .22, .11), n3(F + v * .22, .135), n3(g - v * .12, .135), n3(g - v * .12, .11)], .013, 7)
            b.box("RAM VALVE", "steel", (F[0] + v[0] * .3 - .05, F[0] + v[0] * .3 + .05), (-.17, -.09), (F[1] + v[1] * .3 - .06, F[1] + v[1] * .3 + .06), .008)
        with b.move("rod_a", n3(F), "slide", (-v[0] * out, 0.0, v[1] * out), val(rod) / out):
            b.pipe("RAM ROD", "chrome", [n3(F + v * .25), n3(E)], .066, 20)
            b.pipe("RAM ROD EYE", "steel", [n3(E, -.075), n3(E, .075)], .095, 18)
    # the pipe: up through the middle of the ring, out to the side, up beside the cheek
    y = PA.LANES[1]
    line = [(T, 0, .80), (T, 0, 1.76), (T, y, 1.76), (T, y, P), (T, (y + PA.LANES[0]) / 2, P)]
    b.pipe("CONCRETE PIPE", pipe, bow(b, line, BEND * 1.6), PIPE_R, 18)
    for p, w3 in (((T, y, 2.02), (0, 0, 1.0)), ((T, y, P - .30), (0, 0, 1.0))):
        clamp(b, pipe, p, w3)
    for z in (2.14, 2.34) if b.near else ():
        b.beam("PIPE BRACKET", "body", (T, w + .02, z), (T, y - PIPE_R, z), .06, .014)
        if b.close:
            b.pipe("PIPE STRAP", "steel", [(T, y, z - .02), (T, y, z + .02)], PIPE_R + .010, 18)
    # hoses from the ring to the arm's root, valve block with its solenoids
    if b.near:
        b.box("VALVE BLOCK", "alu", (T - .56, T - .46), (-.24, .20), (1.66, 1.88), .008)
        for k in range(6) if b.close else ():
            b.pipe("SOLENOID", "black", [(T - .66, -.20 + .072 * k, 1.77), (T - .56, -.20 + .072 * k, 1.77)], .022, 10)
        for k in range(5 if b.close else 0):
            yy = -.19 + .055 * k
            b.hose([(T - .50, yy, 1.88), (T - .53, yy, 2.08 + .03 * k), (T - .46, yy, 2.45), (T - .27, yy * .9, P + .16), (T - .05, yy * .8, P + .175)], .013, "rubber", 6)
    return b


def ram_ear(b: Works, a: PA.Arm):
    """Under A's root: the ear its ram pushes (on A)."""
    _eye, at, *_ = PA.lifter(a)
    E = (T + at[0], at[1])
    z = PA.PIVOT - .20
    for s in (1, -1):
        b.sheet("BOOM EAR", "body", rounded([(T + .20, z + .10), (E[0] - .12, E[1] - .02), (E[0] - .03, E[1] - .115), (E[0] + .10, E[1] - .06), (E[0] + .42, z + .02), (E[0] + .30, z + .10)], .05, 5 if b.close else 2),
                "side", s * .100, s * .128)
    b.pipe("LINK PIN", "steel", [(E[0], -.15, E[1]), (E[0], .15, E[1])], .042, 14)


# --------------------------------------------------------------------------------------------- the legs
def beams(size, fold):
    """The bent beams, stowed: where they end behind (d) and from which to which angle of their circle they lie."""
    out = []
    for g in PS.legs(size, fold, "curve"):
        if g.kind == "curve":
            far = math.radians(abs(g.turn))
            back = far + .85 / PS.BOW
            first = math.radians(PS.FIRST)
            ends = [first + back * t for t in (0, 1)]
            d = PS.FRONT_JACK[0] + PS.BOW * (math.cos(first) - math.cos(ends[1]))
            out.append(type("Beam", (), {"leg": g, "a0": ends[0], "a1": ends[1], "back": d}))
    return out


def jack(b: Works, leg, share_down, frame_z, node, head=1.06, size=.080):
    """An upright leg at its place on the road: the tube, the foot that comes down, a plate on a ball, warning stripes; timber under it at work."""
    d, y = leg.jack
    s = leg.side
    b.box("JACK TUBE", "body", (d - size, d + size), (y - size, y + size), (-.40, head - .04), .018, 2)
    b.box("JACK HEAD", "body", (d - size - .015, d + size + .015), (y - size - .015, y + size + .015), (head - .05, head), .012)
    if b.near:
        b.box("JACK COLLAR", "body", (d - size - .014, d + size + .014), (y - size - .014, y + size + .014), (-.44, -.36), .010)
        b.stripes("side", (d - size + .008, d + size - .008), (-.32, .02), y + s * (size + .0015), ("lens_red", "plate_white"), .10, 1, "JACK STRIPES", .002, s)
    if b.close:
        b.pipe("JACK PIPE", "steel", [(d + size + .012, y, head - .10), (d + size + .012, y, -.28)], .008, 6)
        b.push_buttons(d - .02, y + s * (size + .045), .52, "y" if s > 0 else "-y", 2, 1)
    down = frame_z - PS.TIMBER + FOOT0
    with b.move(node, (d, y, FOOT0), "slide", (0, 0, -down), share_down):
        b.box("JACK LEG", "steel", (d - size + .014, d + size - .014), (y - size + .014, y + size - .014), (FOOT0 + .08, .30), .010)
        b.lathe("JACK BALL", "steel", [(0, .03), (.050, .035), (.058, .07), (.044, .105), (0, .11)], (d, y, FOOT0), "z", 18)
        b.lathe("JACK FOOT", "steel", [(0, 0), (.150, 0), (.155, .012), (.14, .030), (.085, .045), (.075, .075), (0, .075)], (d, y, FOOT0), "z", 28)


def timber(b: Works, d, y, frame_z, seed=0):
    """Boards laid across each other under a foot."""
    z, h = -frame_z, PS.TIMBER / 2
    r = PS.PLATE
    turn_ = turn("z", (7, -5, 4, -8)[seed % 4])
    with b.set_at((d, y, z), turn_):
        for k in range(3 if b.near else 1):
            w = 2 * r / (3 if b.near else 1)
            b.box("TIMBER", "wood", (-r, r), (-r + k * w + .004, -r + (k + 1) * w - .004), (.001, h - .001), 0)
            b.box("TIMBER", "wood", (-r + k * w + .004, -r + (k + 1) * w - .004), (-r, r), (h, 2 * h), 0)


def legs(b: Works, v, size, fold, make, share, down):
    """All four. ``share`` / ``down`` = {leg node: 0 … 1}."""
    hf, hr = PS.hinges(size, fold)
    fz = v.frame_z
    for i, g in enumerate(PS.legs(size, fold, make)):
        s, side = g.side, g.node[-2:]
        out, dn = share[g.node], down[g.node]
        name = "outrigger_" + g.node
        foot = f"outrigger_jack_{g.node}"
        if g.kind == "swing" and g.node.startswith("front"):
            with b.move(name, (*g.hinge, .7), "z", g.turn, g.turn * out):
                box_leg(b, g, hf, foot, side, out, dn, fz)
        elif g.kind == "curve":
            curved(b, g, size, fold, name, foot, out, dn, fz)
        elif g.kind == "slide":
            legs_slide(b, g, name, foot, out, dn, fz, jack)
        elif g.kind == "swing":
            with b.move(name, (*g.hinge, .7), "z", g.turn, g.turn * out):
                rear_leg(b, g, hr, foot, dn, fz)
        else:
            y = g.jack[1]
            b.beam("LEG ARM", "body", (g.jack[0], s * .44, .52), (g.jack[0], y - s * .06, .52), .30, .26)
            jack(b, g, dn, fz, foot)
        if dn > .5:
            timber(b, *g.at(out), fz, i)
    if make == "swing" or make == "curve" and abs(hr - hf) < .6:
        for s in (1, -1):                                                       # the post between the front box and the rear leg: two strong plates with the pins
            d0, d1 = hf - .02, (hr if PS.WIDTH[size][1] > 2.5 else hf) + .02
            for z in ((.385, .425), (1.0 - .055, .985)):
                b.sheet("LEG POST", "body", rounded([(d0 - .13, s * .42), (d1 + .13, s * .42), (d1 + .13, s * (PS.HINGE_Y + .10)), (d0 - .13, s * (PS.HINGE_Y + .10))], .08, 5 if b.close else 2), "top", *z)
            b.box("LEG POST", "body", (d0 - .12, d1 + .12), tuple(sorted((s * .42, s * .665))), (.10, .96), .01)
            for d in {round(hf, 3), round(d1 - .02, 3)}:
                b.lathe("LEG PIN", "steel", [(.065, .36), (.065, .985), (.085, .985), (.085, 1.005), (0, 1.005)], (d, s * PS.HINGE_Y, 0), "z", 16)
            if make == "swing" and d1 - .02 > hf and b.near:                    # one smooth side from leg to leg: a plate before the pins, the field runs on over it
                y0, c0, c1 = PS.HINGE_Y + .167, hf - .055, hr + .026
                y1 = tuple(sorted((s * y0, s * (y0 + .012))))
                b.sheet("LEG PANEL", "body", rounded([(c0, .20), (c1, .20), (c1, 1.0), (c0, 1.0)], .02, 2), "side", *y1, .003)
                b.box("PANEL FIELD", "body", (c0 + .002, c1 - .002), tuple(sorted((s * (y0 + .012), s * (y0 + .0132)))), (.40, .86), 0)
                b.box("PANEL LINE", "galv", (c0 + .002, c1 - .002), tuple(sorted((s * (y0 + .012), s * (y0 + .0132)))), (.315, .335), 0)
                for z in (.405, .965):
                    b.box("PANEL STAY", "body", ((d0 + d1) / 2 - .06, (d0 + d1) / 2 + .06), tuple(sorted((s * (PS.HINGE_Y + .08), s * (y0 + .002)))), (z - .012, z + .012), 0)


PANEL_FROM = PS.FRONT_JACK[0] + .79                                             # the field on the front leg's panel begins here


def box_leg(b, g, hf, foot, side, out, dn, fz):
    """The front box that swings out, two beams sliding out of it, the jack at the end."""
    s, y = g.side, g.hinge[1]
    d0 = PS.FRONT_JACK[0] + .17
    z0, z1 = .455, .915
    n = 4 if b.close else 2
    tube = rounded(rect(y - .150, z0, y + .150, z1, 0), .02, n)
    b.sheet("LEG BOX", "body", tube, "front", d0, hf - .162, 0, holes=[rounded(rect(y - .136, z0 + .014, y + .136, z1 - .014, 0), .012, n)])
    b.sheet("LEG BOX END", "body", knuckle(hf, y, s, -1), "top", z0, z1)
    b.box("LEG BOX COLLAR", "body", (d0 - .006, d0 + .10), (y - .163, y + .163), (z0 - .013, z0 + .001), .004)
    b.box("LEG BOX COLLAR", "body", (d0 - .006, d0 + .10), (y - .163, y + .163), (z1 - .001, z1 + .013), .004)
    for q in (-1, 1):
        b.box("LEG BOX COLLAR", "body", (d0 - .006, d0 + .10), tuple(sorted((y + q * .149, y + q * .163))), (z0 - .013, z1 + .013), .004)
    yy = y + s * .150                                                           # a deep panel along its side, pointed in front
    o = [(d0 + .04, .60), (d0 + .22, .30), (d0 + .75, .24), (hf - .16, .20), (hf - .16, 1.0), (d0 + .60, 1.0), (d0 + .04, .93)]
    side_panel(b, o, yy, s, (PANEL_FROM, hf - .16), "front")
    far = g.out / 2
    with b.move("outrigger_beam_1" + side, (d0, y, .7), "slide", (far, 0, 0), out):
        b.sheet("LEG BEAM", "body", rounded(rect(y - .126, z0 + .024, y + .126, z1 - .024, 0), .016, n), "front", d0 - .025, hf - .32)
        with b.move("outrigger_beam_2" + side, (d0, y, .7), "slide", (far, 0, 0), out):
            b.sheet("LEG BEAM", "body", rounded(rect(y - .102, z0 + .050, y + .102, z1 - .050, 0), .014, n), "front", d0 - .05, hf - .40)
            jy = g.jack[1]
            b.sheet("LEG BEAM HEAD", "body", [(d0 - .045, y - .11), (d0 - .045, y + .11), (g.jack[0] + .06, jy + .075), (g.jack[0] + .06, jy - .075)] if s > 0 else
                    [(d0 - .045, y + .11), (d0 - .045, y - .11), (g.jack[0] + .06, jy - .075), (g.jack[0] + .06, jy + .075)], "top", z0 + .06, z1 - .06)
            jack(b, g, dn, fz, foot)
            PS.rides(b, foot, "outrigger_beam_2" + side)
        PS.rides(b, "outrigger_beam_2" + side, "outrigger_beam_1" + side)


def knuckle(h, y, s, way):
    """A leg's end round its pin, seen from above: narrower on the outside, so that it turns behind the plate that covers the pins. ``way``: +1 = the leg goes to the rear."""
    P = [(.166, -.148), (.166, .050), (.135, .098), (.092, .136), (.035, .148), (-.05, .140), (-.13, .06), (-.13, -.06), (-.05, -.148)]
    P = [(h + way * d, y + s * q) for d, q in P]
    return P if way * s < 0 else P[::-1]


def side_panel(b, o, y, s, field, place):
    """The sheet along a leg's side: folded edges, a lighter field that runs from one leg into the other, a bright line under it."""
    r = rounded(o, .045, 5 if b.close else 2) if b.near else o
    b.sheet("LEG PANEL", "body", r, "side", y, y + s * .022, .004)
    if not b.near:
        return
    d0, d1 = field
    p = [(d0, .40), (d1, .40), (d1, .86), (d0, .86)]
    if place == "front":
        p = [(d0, .40), (d1, .40), (d1, .86), (d0, .86), (d0 - .24, .63)]
    else:
        p = [(d0, .40), (d1, .40), (d1 + .24, .63), (d1, .86), (d0, .86)]
    b.sheet("PANEL FIELD", "body", p, "side", y + s * .022, y + s * .0232)
    b.sheet("PANEL LINE", "galv", [(d0 - .1 * (place == "front"), .315), (d1 + .1 * (place == "rear"), .315), (d1 + .1 * (place == "rear"), .335), (d0 - .1 * (place == "front"), .335)], "side", y + s * .022, y + s * .0232)


def rear_leg(b, g, hr, foot, dn, fz):
    """The long rear leg: high at its hinge, thinner to the jack."""
    s, y, j = g.side, g.hinge[1], g.jack[0]
    n = 6 if b.close else 2
    far = j - hr
    o = [(hr + .162, .455), (hr + far * .55, .455), (j - .06, .555), (j - .06, .850), (hr + far * .42, .925), (hr + .162, .925)]
    b.box_beam("LEG BOX", "body", rounded(o, .02, 2), y - .150, y + .150, .014, .012)
    b.sheet("LEG BOX END", "body", knuckle(hr, y, s, 1), "top", .45, .93)
    yy = y + s * .150
    o = [(hr + .16, .20), (hr + far * .30, .20), (hr + far * .52, .33), (j - .14, .50), (j - .14, .74), (hr + far * .62, .95), (hr + far * .40, 1.02), (hr + .16, 1.0)]
    side_panel(b, o, yy, s, (hr + .16, hr + far * .40), "rear")
    jy = g.jack[1]
    b.sheet("LEG BEAM HEAD", "body", [(j - .30, y - .13), (j - .30, y + .13), (j - .02, jy + .078), (j - .02, jy - .078)] if s > 0 else [(j - .30, y + .13), (j - .30, y - .13), (j - .02, jy - .078), (j - .02, jy + .078)],
            "top", .57, .835)
    jack(b, g, dn, fz, foot, .98)


def curved(b, g, size, fold, name, foot, out, dn, fz):
    """A bent beam that slides out along its own arc; the left one lies under the right one."""
    s = g.side
    q = next(q for q in beams(size, fold) if q.leg.node == g.node)
    z0 = .135 if s > 0 else .455
    z1 = z0 + .285
    C, R = np.array([g.hinge[0], abs(g.hinge[1])]), PS.BOW
    n = 26 if b.close else 10 if b.near else 4

    def arc(a0, a1, half):
        t = np.linspace(a0, a1, n)
        ring = lambda r, t: [(C[0] - r * math.cos(k), s * (C[1] - r * math.sin(k))) for k in t]                  # noqa: E731
        o = ring(R - half, t) + ring(R + half, t[::-1])
        return o if s < 0 else o[::-1]
    first = math.radians(PS.FIRST)
    with b.move(name, (*g.hinge, .5), "z", g.turn, g.turn * out):
        b.sheet("LEG BEAM", "body", arc(first + .012, q.a1, .130), "top", z0 + .012, z1 - .012)
        if b.near:
            for z in ((z0, z0 + .013), (z1 - .013, z1)):
                b.sheet("LEG BEAM FLANGE", "body", arc(first + .012, q.a1, .142), "top", *z)
        d, y = g.jack
        b.beam("LEG BEAM HEAD", "body", (d + .02, y, (z0 + z1) / 2), (d + .02, y, (z0 + z1) / 2 + .01), .2, .2)
        jack(b, g, dn, fz, foot, .86)
    # the guide it slides in, held on the frame
    for half, mat in ((.175, "body"),):
        for z in ((z0 - .040, z0 - .015), (z1 + .015, z1 + .040)):
            b.sheet("LEG GUIDE", mat, arc(first + .055, first + .28, half), "top", *z)
        for h in (.150, -.166):
            t = np.linspace(first + .055, first + .28, max(3, n // 3))
            ring = lambda r: [(C[0] - r * math.cos(k), s * (C[1] - r * math.sin(k))) for k in t]                  # noqa: E731, B023
            o = ring(R + h) + ring(R + h + .016)[::-1]
            b.sheet("LEG GUIDE", mat, o if s < 0 else o[::-1], "top", z0 - .016, z1 + .016)


# --------------------------------------------------------------------------------------------- what lies between
def deck(b: Works, v, size, fold, make, pipe):
    """Subframe, the front deck the turret stands on, tanks, lockers, the walkway, the pump under it, the delivery line to the front."""
    g = rear(size, fold)
    L, w0 = g["L"], g["w0"]
    hf, hr = PS.hinges(size, fold)
    b.subframe(0.0, L - .30)
    n = 5 if b.close else 2
    # ---- the deck under the turret: a strong box on four walls
    d1 = 1.62
    wide = .715 if make == "swing" else .98
    b.box("FRONT DECK", "body", (.06, d1), (-wide, wide), (.76, .955), .012)
    b.box("FRONT DECK EDGE", "body", (.05, d1 + .01), (-.99, .99), (.935, .97), .006)
    for s in (1, -1):
        b.sheet("DECK WALL", "body", rounded([(.62, .10), (1.10, .10), (1.44, .78), (.14, .78), (.14, .60)], .03, 2), "side", s * .435, s * .465) if make == "swing" else \
            b.box("DECK WALL", "body", (.10, .20), tuple(sorted((s * .36, s * .46))), (.10, .78), .006)
        if make != "swing":
            b.box("DECK WALL", "body", (d1 - .10, d1 - .02), tuple(sorted((s * .86, s * .96))), (.10, .78), .006)
            b.beam("DECK ARM", "body", (d1 - .06, s * .42, .06), (d1 - .06, s * .92, .12), .10, .10)
    b.box("DECK WALL", "body", (.10, .14), (-.44, .44), (.10, .78), 0)
    if make == "swing":
        b.box("DECK WALL", "body", (1.42, 1.45), (-.44, .44), (.10, .78), 0)
    h = RING - .955                                                             # a round column carries the slewing ring at the height of the cab's window sill
    b.lathe("COLUMN", "body", [(0, 0), (.50, 0), (.50, .025), (.40, .035), (.385, .09), (.385, h - .06), (.43, h - .02), (.43, h), (0, h)], (T, 0, .955), "z", 48)
    b.lathe("SLEW RING", "steel", [(0, 0), (.448, 0), (.448, .055), (.415, .060), (.415, .085), (0, .085)], (T, 0, RING), "z", 48)
    if b.close:
        for k in range(22):
            t = 2 * math.pi * k / 22
            b.pipe("RING BOLT", "steel", [(T + .46 * math.cos(t), .46 * math.sin(t), .975), (T + .46 * math.cos(t), .46 * math.sin(t), 1.000)], .012, 5)
    # ---- tanks and lockers
    s0, front = pump_room(size, fold, make)
    if make == "slide":
        tops = ()
    elif make == "swing":
        a, e = d1 + .10, front - .12
        m = a + (e - a) * .55
        b.box("OIL TANK", "body", (a, m - .04), (-.42, .42), (.135, .90), .03 * b.near, 2)
        b.box("WATER TANK", "alu", (m + .04, e), (-.42, .42), (.135, .90), .05 * b.near, 3)
        tops = ((a + m) / 2, (m + e) / 2)
    else:
        for s, mat, name in ((1, "alu", "WATER TANK"), (-1, "body", "OIL TANK")):
            b.box(name, mat, (d1 + .08, hr - .30), tuple(sorted((s * .66, s * 1.10))), (.36, .93), .05, 3)
            for d in (d1 + .30, hr - .52):
                b.beam("TANK FOOT", "chassis", (d, s * .43, .20), (d, s * 1.02, .345), .07, .05)
        tops = ((d1 + hr) / 2 - .1,) * 2
    if b.near and tops:
        ty = 0.0 if make == "swing" else -.88
        b.lathe("TANK CAP", "black", [(0, .05), (.055, .05), (.06, .04), (.06, 0), (0, 0)], (tops[0], ty + .2 * (make == "swing"), .90 if make == "swing" else .93), "z", 18)
        ty = -.15 if make == "swing" else .88
        b.lathe("TANK CAP", "mark_blue", [(0, .04), (.05, .04), (.05, 0), (0, 0)], (tops[1], ty, .90 if make == "swing" else .93), "z", 18)
    # ---- the pump: two drive cylinders, the water box, two delivery cylinders, sloping down to the hopper
    h0 = g["h0"]
    z = lambda d: .235 + (h0 - d) * .060                                       # noqa: E731
    wb1 = h0 - .02 - s0
    wb0 = wb1 - .36
    for s in (1, -1):
        p = lambda d, y=.17: (d, s * y, z(d))                                  # noqa: E731, B023
        b.pipe("DELIVERY CYLINDER", "body", [p(wb1), p(h0 + .03)], .128, 24)
        b.pipe("DRIVE CYLINDER", "black", [p(front), p(wb0)], .082, 18)
        for d in (front, wb0 - .05) if b.near else ():
            b.pipe("CYLINDER HEAD", "steel", [p(d), p(d + .07)], .115, 18)
        for k in range(4) if b.close else ():
            t = math.pi / 4 + k * math.pi / 2
            c, u = .155 * math.cos(t), .155 * math.sin(t)
            b.pipe("TIE ROD", "steel", [(wb1, s * .17 + c, z(wb1) + u), (h0, s * .17 + c, z(h0) + u)], .012, 6)
    m = (wb0 + wb1) / 2
    b.box("WATER BOX", "body", (wb0, wb1), (-.40, .40), (z(m) - .19, .56), .012)
    if b.near:
        b.box("WATER BOX LID", "galv", (wb0 + .03, wb1 - .03), (-.35, .35), (.56, .574), .004)
    # ---- the walkway over it
    y = RAIL_Y - .03
    if size == 24 and wb0 < w0:
        w0 = wb0 - .05
    for d0_, d1_ in ((w0, h0 - .06),) if make != "slide" else ():
        b.box("WALKWAY", "alu", (d0_, d1_), (-y, y), (CURB - .014, CURB - .002), 0)
        b.chequer((d0_ + .02, d1_ - .02), (-y + .02, y - .02), CURB - .002, "alu", .058)
        for s in (1, -1):
            b.box("WALKWAY EDGE", "alu", (d0_, d1_), tuple(sorted((s * (y - .022), s * y))), (CURB - .05, CURB + .002), .004)
        for d in np.arange(d0_ + .15, d1_, .85):
            for s in (1, -1):
                b.beam("WALKWAY FOOT", "chassis", (d, s * .43, .09), (d, s * .60, CURB - .02), .05, .04)
    # ---- the rest the folded arm lies on, with a rubber pad
    if make != "slide":
        r = PS.rest(size, fold)
        d, top = r[0], r[1]
        for s in (1, -1):
            b.beam("ARM REST", "body", (d, s * .345, .10), (d, s * .345, top - .09), .08, .08)
            b.beam("ARM REST", "body", (d + .26, s * .345, .12), (d + .03, s * .345, top - .24), .05, .05)
        b.beam("ARM REST", "body", (d, -.385, top - .075), (d, .385, top - .075), .10, .07)
        b.box("REST PAD", "rubber", (d - .06, d + .06), (-.24, .24), (top - .04, top), .006)
    # ---- the delivery line: from under the hopper along the right to the turret
    y, zz = -.575, .30
    r = g["h1"]
    line = [(r - .36, -.20, -.035), (r - .075, -.20, -.035), (r - .075, -.87, -.035), (h0 + .55, -.87, -.035), (h0 - .05, y, zz), (2.72, y, zz), (2.05, y, .862), (T, y, .862), (T, 0, .862), (T, 0, .90)]
    b.box("OUTLET HOUSING", "castiron", (r - .50, r - .28), (-.36, -.04), (-.13, .12), .04, 2)
    P = bow(b, line, .20)
    b.pipe("DELIVERY LINE", pipe, P, PIPE_R + .006, 18)
    for d in np.linspace(2.95, h0 - .15, max(2, round((h0 - 3.0) / 2.6))):
        clamp(b, pipe, (d, y, zz), (1.0, 0, 0), PIPE_R + .006)
        if b.near:
            b.box("LINE FOOT", "chassis", (d + .10, d + .15), (y - .05, y + .15), (.10, zz - .04), 0)
    for p, w in (((r - .075, -.60, -.035), (0, 1.0, 0)), ((1.90, y, .862), (1.0, 0, 0))):
        clamp(b, pipe, p, w, PIPE_R + .006)
    return front


# --------------------------------------------------------------------------------------------- hopper and rear end
def hopper(b: Works, v, size, fold, work, lid=True, up=False):
    """The hopper: bent plate, a rim one can hold, bars over it, paddles on a shaft under them with a motor at each end, the rubber lip a mixer backs to, its lid."""
    g = rear(size, fold)
    d0, d1, w, z1 = g["h0"], g["h1"], .74, .46
    n = b.v.pick(18, 9, 4)
    # its section from front to rear: down, round, up at a slope to the rim behind
    prof = [(d0 + .02, z1), (d0 + .03, .22)] + [(d0 + .39 + .36 * math.sin(t), .345 - .35 * math.cos(t)) for t in np.linspace(-1.25, .95, n)] + [(d1 - .03, .30), (d1, z1)]
    G = np.array([[(-d, y, z) for d, z in prof] for y in (-w, w)])
    I, N = b.bent_plate("HOPPER", G, .010, "body", "worn_steel", away=(-(d0 + d1) / 2, 0, 1.2), angle=30)
    o = [(d, z) for d, z in prof]
    for s in (1, -1):
        b.sheet("HOPPER SIDE", "body", o if s > 0 else o[::-1], "side", s * (w - .002), s * (w + .012))
        b.sheet("HOPPER SIDE INSIDE", "worn_steel", [(d + (.006 if d < (d0 + d1) / 2 else -.006), z) for d, z in o], "side", s * (w - .008), s * (w - .003))
        for d in (d0 + .24, d0 + .62) if b.near else ():
            b.box("HOPPER RIB", "body", (d - .006, d + .006), tuple(sorted((s * (w + .010), s * (w + .055)))), (.05, z1 - .02), 0)
    rim = [(d0 + .02, -w - .02, z1), (d1 + .01, -w - .02, z1), (d1 + .01, w + .02, z1), (d0 + .02, w + .02, z1), (d0 + .02, -w - .02, z1)]
    b.pipe("HOPPER RIM", "body", rim, .026, 12, bend=.10)
    # the rubber lip behind, on its flat
    b.sheet("HOPPER LIP", "rubber", rounded([(d1 - .01, z1 + .035), (d1 + .012, z1 + .035), (d1 + .06, z1 - .15), (d1 + .045, z1 - .155)], .004, 1), "side", -w + .04, w - .04)
    b.box("LIP FLAT", "steel", (d1 - .012, d1 + .016), (-w + .04, w - .04), (z1 + .006, z1 + .03), .003)
    # the grid
    step = .062 if b.close else .13
    for y in np.arange(-w + .05, w - .03, step) if b.near else ():
        b.box("HOPPER GRID", "worn_steel", (d0 + .05, d1 - .03), (y - .005, y + .005), (z1 - .055, z1 - .008), 0)
    for d in (d0 + .06, d0 + .40, d0 + .73, d1 - .04) if b.near else ():
        b.pipe("HOPPER GRID", "worn_steel", [(d, -w + .02, z1 - .058), (d, w - .02, z1 - .058)], .010, 7)
    # shaft, paddles, motors
    c = (d0 + .40, 0.0, .20)
    with b.move("agitator", c, UP, 360.0, 25.0 if work else 0.0):
        b.pipe("AGITATOR", "worn_steel", [(c[0], -w - .02, c[2]), (c[0], w + .02, c[2])], .030, 12)
        for k, y in enumerate((-.56, -.33, .33, .56)):
            for q in (0, 1):
                t = math.radians(90 * (k % 2) + 180 * q + 20)
                e = np.array([math.cos(t), math.sin(t)])
                b.beam("PADDLE ARM", "worn_steel", (c[0], y, c[2]), (c[0] + e[0] * .20, y + .01, c[2] + e[1] * .20), .045, .020)
                if b.near:
                    p = np.array([c[0] + e[0] * .215, c[2] + e[1] * .215])
                    b.beam("PADDLE", "worn_steel", (p[0], y - .10, p[1] - .012), (p[0], y + .10, p[1] + .012), .012, .085)
    for s in (1, -1):
        b.lathe("AGITATOR MOTOR", "body", [(0, 0), (.085, 0), (.085, .03), (.062, .035), (.062, .15), (.05, .16), (0, .16)], (c[0], s * (w + .012), c[2]), "y" if s > 0 else (0, -1.0, 0), 20)
        if b.close:
            for z in (-.03, .03):
                b.hose([(c[0] + .02, s * (w + .13), c[2] + z + .06), (c[0] - .12, s * (w + .16), c[2] + z + .10), (c[0] - .34, s * (w + .06), c[2] + z - .02), (c[0] - .50, s * .62, .20 + z)], .012, "rubber", 6)
    # the lid: two leaves, a warning on each, on hinges at the front
    if lid:
        zz = z1 + .055
        with b.move("hopper_lid", (d0 - .01, 0, zz), UP, 86.0, 86.0 if up else 0.0):
            b.sheet("HOPPER LID", "alu", [(d0, zz), (d1 - .04, zz), (d1 + .02, zz - .022), (d1 + .02, zz - .012), (d1 - .036, zz + .012), (d0, zz + .012)], "side", -w - .01, w + .01)
            for s in (1, -1):
                b.box("LID EDGE", "alu", (d0, d1 - .02), tuple(sorted((s * (w - .012), s * (w + .012)))), (zz - .03, zz + .016), .003)
                lean = 1 if s > 0 else -1
                y0, y1 = sorted((s * .06, s * (w - .06)))
                q = zz + .012
                b.sheet("LID BOARD", "alu", [(d1 - .30, q - .004), (d1 - .292, q - .004), (d1 - .352, q + .19), (d1 - .360, q + .19)], "side", y0, y1)
                lid_board(b, d1 - .292, d1 - .352, y0 + .01, y1 - .01, q + .006, q + .186, lean)
                if b.near:
                    b.pipe("LID GRIP", "steel", [(d1 - .52, s * .22, q), (d1 - .52, s * .22, q + .05), (d1 - .52, s * .42, q + .05), (d1 - .52, s * .42, q)], .009, 7)
            if b.near:
                for y in (-.5, 0, .5):
                    b.pipe("LID HINGE", "steel", [(d0 - .01, y - .06, zz), (d0 - .01, y + .06, zz)], .013, 8)
    if v.used != "new":
        much = .64 if v.used == "caked" else .32
        S = np.stack([G[0] + (G[1] - G[0]) * t for t in np.linspace(0, 1, 5)])
        M = np.stack([N[0]] * 5)
        b.crust(S + M * .011, M, much * 2.4, .010, 3, .07, lambda p, q: .35 + .65 * np.abs(q - .5) * 2, near=v.used == "caked", run=2)
        # what the mixers spilled: on the rubber lip, down the plate under it, along the rim
        lip = np.array([[(-(d1 + .0125 + .048 * t) - .001, y, z1 + .033 - .185 * t) for y in np.linspace(-w + .05, w - .05, 9)] for t in np.linspace(0, 1, 5)])
        b.crust(lip, np.broadcast_to(np.array([-.968, 0, .251]), lip.shape), much * 1.05, .006, 8, .05, lambda p, q: (1 - .55 * p) * (.35 + .65 * np.sin(np.pi * q)), near=v.used == "caked", run=3)
        back = np.array([[(-(d1 - .03 + .03 * (z - .30) / .16) - .002, y, z) for y in np.linspace(-w + .02, w - .02, 9)] for z in np.linspace(.44, .16, 5)])
        b.crust(back, np.broadcast_to(np.array([-.98, 0, -.2]), back.shape), much * .8, .005, 5, .05, lambda p, q: 1 - .8 * p, near=v.used == "caked", run=4)
        for s in (1, -1):
            side = np.array([[(-d, s * (w + .013), z) for d in np.linspace(d0 + .30, d1 - .06, 7)] for z in np.linspace(.44, .20, 5)])
            b.crust(side, np.broadcast_to(np.array([0, s, 0.0]), side.shape), much * .7, .005, 11 + s, .05, lambda p, q: (1 - .8 * p) * (.3 + .7 * q), run=4)


def lid_board(b, d0, d1, y0, y1, z0, z1, lean):
    """Yellow and red stripes on the board that stands on the lid, seen from behind."""
    if not b.near:
        return
    h = float(np.hypot(d1 - d0, z1 - z0))
    q = np.linspace(y0 - h, y1 + h, round((y1 - y0 + 2 * h) / .155) + 1)
    at = lambda y, t: (-(d0 + (d1 - d0) * t) - .0012, y, z0 + (z1 - z0) * t)     # noqa: E731
    for i, (p, r) in enumerate(zip(q, q[1:])):
        P = [(p, 0.0), (r, 0.0), (r + lean * h, 1.0), (p + lean * h, 1.0)]
        for sign, edge in ((1, y0), (-1, y1)):                                  # cut off at both ends
            Q = []
            for (ya, ta), (yb, tb) in zip(P, P[1:] + P[:1]):
                ia, ib = sign * (ya - edge) >= 0, sign * (yb - edge) >= 0
                if ia:
                    Q.append((ya, ta))
                if ia != ib:
                    c = (edge - ya) / (yb - ya)
                    Q.append((edge, ta + (tb - ta) * c))
            P = Q
            if len(P) < 3:
                break
        if len(P) >= 3:
            V = np.array([at(*c) for c in P])
            T = np.array([(0, k, k + 1) for k in range(1, len(P) - 1)])
            if np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])[0] > 0:
                T = T[:, ::-1]
            b.add(part("LID STRIPES", "lens_red" if i % 2 else "yellow_hose", V, T, 30))


def rear_end(b: Works, v, size, fold, work, drum=False):
    """Control stand, rail, steps, timber and plates in their racks, washing gear, the rear beam with its boards."""
    g = rear(size, fold)
    L, j, h0, h1, w0 = (g[k] for k in ("L", "j", "h0", "h1", "w0"))
    galv, y = "galv", RAIL_Y
    # rails on both sides of the walkway, bent down to the rear
    for s in (1, -1) if not drum else ():
        a, e = max(w0 + .25, j - 1.35), h0 - .11
        P = [(a, s * y, .60), (a + .06, s * y, 1.36), (e - .22, s * y, 1.36), (e, s * y, 1.12), (e, s * y, .60)]
        b.pipe("HAND RAIL", galv, P, .0170, 12, bend=.16)
        if b.near:
            b.pipe("KNEE RAIL", galv, [(a + .03, s * y, .98), (e, s * y, .98)], .0125, 8)
            for d in (a + (e - a) * .5,):
                b.pipe("RAIL POST", galv, [(d, s * y, .60), (d, s * y, 1.36)], .0150, 8)
            for d in (a, a + (e - a) * .5, e):
                b.box("RAIL FOOT", galv, (d - .035, d + .035), tuple(sorted((s * (y - .05), s * (y + .012)))), (.585, .604), 0)
    # steps down at the right, beside the hopper
    yy = (-1.17, -.93)
    for k, z in enumerate((.36, .06, -.24, -.52)):
        d = (h0 + .02 + .06 * k, h0 + .36 + .06 * k)
        b.grating(d, yy, z, .040, galv, .030)
    for q in yy:
        b.beam("STEP CHEEK", galv, (h0 + .16, q, .37), (h0 + .36, q, -.54), .008, .07)
    b.beam("STEP ARM", "body", (h0 + .12, -.76, .33), (h0 + .12, -1.15, .33), .06, .05)
    # the control stand at the left: a case on a post, levers under a lid, a screen
    c = h0 + .16
    b.beam("STAND POST", "body", (c, .92, -.10), (c, .92, .66), .09, .09)
    b.beam("STAND ARM", "body", (c, .76, .02), (c, .92, .02), .09, .09)
    b.box("CONTROL STAND", "stainless", (c - .16, c + .16), (.78, 1.06), (.64, 1.12), .012, 2)
    b.panel(c, 1.062, .90, "y", .28, .40)
    if b.near:
        b.box("STAND ROOF", "stainless", (c - .18, c + .18), (.77, 1.16), (1.12, 1.135), .004)
        for k in range(3):
            b.dial((c - .09 + .09 * k, 1.075, .74), (0, 1, 0), .030, .3 + .2 * k)
    if b.close:
        b.warning(c + .161, .92, .80, "front", .045)
        for k in range(5):
            b.hose([(c - .10 + .05 * k, .90, .64), (c - .12 + .05 * k, .84, .45), (c - .20, .70 - .03 * k, .30), (h0 - .30, .56, .22 + .03 * k)], .011, "rubber", 6)
    # racks behind the last wheel: boards at the left, plastic plates at the right
    a, e = j + .24, j + .44
    for s in (1, -1):
        for d in (a - .03, e + .03):
            b.beam("RACK POST", galv, (d, s * 1.10, .02), (d, s * 1.10, -.46), .035, .035)
            if b.near:
                b.beam("RACK POST", galv, (d, s * .62, .02), (d, s * .62, -.46), .035, .035)
        b.box("RACK FLOOR", galv, (a - .05, e + .05), tuple(sorted((s * .58, s * 1.12))), (-.475, -.45), 0)
        b.beam("RACK ARM", "chassis", ((a + e) / 2, s * .44, -.02), ((a + e) / 2, s * 1.10, -.02), .06, .05)
        if s > 0:
            for k in range(6 if not work else 1):
                b.box("TIMBER", "wood", (a, e), (.60, 1.10), (-.448 + k * .062, -.392 + k * .062), .006)
        else:
            for k in range(5 if not work else 2):
                b.box("SUPPORT PLATE", "orange_plate" if k % 2 else "black", (a + .005, e - .005), (-1.09, -.61), (-.448 + k * .052, -.400 + k * .052), .010)
    # washing: a hose reel, the lance, a bucket
    if not drum:
        q = w0 + .30 if size > 24 else w0 + .2
        b.reel((q + .26, -.50, CURB + .19), .34, .14, .15, .022, .8, "steel", "black", "y", thick=.006)
        if b.near:
            b.box("REEL FOOT", "steel", (q + .18, q + .34), (-.62, -.38), (CURB, CURB + .02), 0)
            for s in (-.60, -.40):
                b.beam("REEL FOOT", "steel", (q + .26, s, CURB + .01), (q + .26, s, CURB + .20), .05, .008)
            b.pipe("LANCE", "steel", [(q + .55, .62, CURB + .03), (q + 1.45, .62, CURB + .03)], .011, 8)
            b.pipe("LANCE GRIP", "black", [(q + .55, .62, CURB + .03), (q + .78, .62, CURB + .03)], .019, 8)
            b.lathe("BUCKET", "black", [(0, 0), (.11, 0), (.135, .25), (.128, .25), (.105, .012), (0, .012)], (q + .15, .50, CURB), "z", 20)
            # the ball that cleans the pipe, on a hook
            b.lathe("SPONGE BALL", "yellow_hose", [(.075 * math.sin(t), .075 * math.cos(t)) for t in np.linspace(0, math.pi, 9)], (q + .15, .50, CURB + .24), "z", 16)
    # under the hopper, before the beam: the valves with their hoses, the cylinders that swing the pump's tube over
    for s in (1, -1):
        b.pipe("SWING CYLINDER", "body", [(h0 + .10, s * .30, -.07), (h0 + .56, s * .17, -.07)], .058, 16)
        if b.near:
            b.pipe("SWING CYLINDER", "steel", [(h0 + .06, s * .311, -.07), (h0 + .13, s * .292, -.07)], .070, 14)
    b.box("VALVE BLOCK", "castiron", (h0 + .34, h0 + .66), (.48, .72), (-.13, .03), .012)
    if b.close:
        for k in range(4):
            q = h0 + .39 + .075 * k
            b.pipe("SOLENOID", "black", [(q, .72, -.05), (q, .80, -.05)], .024, 10)
            b.hose([(q, .60, .03), (q - .05, .62, .08), (q - .22, .60 - .02 * k, .06), (h0 - .05, .56 - .03 * k, .03), (h0 - .45, .56 - .03 * k, .05)], .013, "rubber", 6)
            b.hose([(h0 + .36, .50 + .05 * k, -.09), (h0 + .22, .48 + .04 * k, -.16 - .015 * k), (h0 + .12, .36, -.15 - .01 * k), (h0 + .12, .30, -.10)], .011, "rubber", 5)
    # the beam at the very end: lamps hang on it (the truck's own), striped boards left and right
    b.box("REAR BEAM", "body", (L - .13, L - .05), (-1.20, 1.20), (-.27, -.15), .012)
    for s in (1, -1):
        b.beam("REAR BEAM ARM", "chassis", (L - 1.35, s * .42, -.10), (L - .09, s * .42, -.20), .07, .11)
        b.stripes("front", tuple(sorted((s * .60, s * 1.19))), (-.265, -.155), L - .05, ("lens_red", "plate_white"), .10, s, "WARNING BOARD", .002, -1)
    b.tape_rear(L - .047, .06, .56, -.21)
    if b.near:
        b.box("PLATE HOLDER", "black", (L - .052, L - .045), (-.27, .27), (-.42, -.29), .003)
        b.extinguisher(j - .36, .52, CURB) if not drum else None


__all__ = ["turret", "ram_ear", "legs", "deck", "hopper", "rear_end", "rear", "beams"]
