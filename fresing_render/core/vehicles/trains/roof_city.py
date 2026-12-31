"""What stands in the trough of a tram's roof and on a metro's (task 0905d2, round 2), after a photograph of one from above: electric cabinets with bolted lids and cooling ribs, the resistors
that take the brakes' heat in an open cage; the old pantograph with four arms. x = 0 a thing's front end, z = 0 the roof it stands on."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rbox, revolve, rounded, tube
from ..train_frame import Thing
from ..trains_plain.things import LONG
from . import _roof_full as whole
from . import gear_parts as G
from ._look import LIMITS, Look, drawn

CITY = ("rail_metro", "rail_tram")
HIGH = .36


def half(v):
    return min(.92, v.wide / 2 - .42)


def lid(s, v, x0, x1, y0, y1, z, mat="roofgrey", bolts=True):
    """A lid with a folded edge and its screws, two handles."""
    s.put(M.slab("CABINET LID", mat, M.rect(x0 - .012, y0 - .012, x1 + .012, y1 + .012, .012, 2), TOP, z - .030, z + .006, v.pick(.005, 0, 0), seg=1))
    if v.close and bolts:
        for x in np.arange(x0 + .05, x1, .24):
            for y in (y0 + .025, y1 - .025):
                s.put(M.bolt((x, y, z + .006), (0, 0, 1), .010, washer=False))


@drawn
def cabinet(v):
    s, L, w = Look(v, LIMITS["thing"], 1), v.long, half(v)
    if not v.near:
        s.box("ROOF CABINET", "roofgrey", (-L, 0), (-w, w), (-.02, HIGH * .85), 0, 0)
        s.boxes.append(((L, 2 * w, HIGH), (-L / 2, 0, HIGH / 2)))
        return s.ready()
    n, k = v.pick(3, 1, 0), max(1, round(L / 1.15))
    p = L / k
    for y in (w - .10, -w + .10):                                                          # two rails they stand on
        s.box("CABINET RAIL", "zinc", (-L, 0), (y - .03, y + .03), (-.02, .035), .004, 0)
    for i in range(k):
        x1, x0 = -i * p - .035, -(i + 1) * p + .035
        m = (x0 + x1) / 2
        if i % 3 == 0:                                                                     # wide, its sides leaning in, ribs along both
            o = rounded([(-w, .03), (w, .03), (w, .19), (w - .16, HIGH - .02), (-w + .16, HIGH - .02), (-w, .19)], .015, n)
            s.put(M.slab("ROOF CABINET", "roofgrey", o, FRONT, x0, x1, v.pick(.008, .004, 0), seg=1))
            lid(s, v, x0 + .06, x1 - .06, -w + .22, w - .22, HIGH - .004)
            for q in np.linspace(x0 + .07, x1 - .07, v.pick(12, 6, 2)):
                s.both(M.slab("COOLING RIB", "roofgrey", [(w - .012, .055), (w + .030, .055), (w + .030, .185), (w - .012, .20)], FRONT, q - .006, q + .006, 0))
            s.close(*[rbox("CABINET LATCH", "zinc", (.055, .018, .040), (m + d, w - .085, .285), .005, 1) for d in (-.22, .22)], both=True)
        elif i % 3 == 1:                                                                   # two smaller ones side by side, cables from the one into the other
            s.put(rbox("ROOF CABINET", "roofgrey", (x1 - x0, w * 1.02, .25), (m, -w + w * .51, .155), .016, v.pick(2, 1, 0)), rbox("ROOF CABINET", "zinc", ((x1 - x0) * .62, w * .66, .19), (x1 - (x1 - x0) * .31, w - w * .33, .125), .014, v.pick(2, 1, 0)))
            lid(s, v, x0 + .03, x1 - .03, -w + .03, .0, .285)
            lid(s, v, x1 - (x1 - x0) * .62 + .03, x1 - .03, w - w * .66 + .03, w - .03, .225, "zinc")
            z, q = .235, x1 - (x1 - x0) * .31
            if v.close:
                for a, mat in ((1.0, "tap_yellow"), (.42, "dark")):
                    s.put(M.slab("WARNING SIGN", mat, [(q - .055 * a, w * .67 - .045 * a), (q + .055 * a, w * .67 - .045 * a), (q, w * .67 + .055 * a)], TOP, z - .004, z + (.0015 if a == 1 else .003), 0))
            for j in range(v.pick(5, 3, 0)):                                               # a bundle over the edge into the duct
                y = w - .07 - .085 * j
                xq = x1 - (x1 - x0) * .62
                s.put(M.hose([(xq + .01, y, .13), (xq - .08, y + .01, .12), (xq - .16, y, .06), (max(x0, xq - .34), y - .02, .035)], .014 + .004 * (j % 2)))
        else:                                                                              # a fan's housing with a slope and a round grille
            s.put(M.slab("ROOF CABINET", "roofgrey", rounded([(x0, .03), (x1, .03), (x1, .12), (x1 - .20, HIGH - .03), (x0, HIGH - .03)], .012, n), SIDE, -w + .02, w - .02, v.pick(.008, .004, 0), seg=1))
            for y in (w * .48, -w * .48):
                c = (min(m - .05, x1 - .42), y, HIGH - .028)
                r = min(.24, (x1 - x0) * .30)
                s.put(revolve("FAN WELL", "dark", [(0, 0), (r, 0)], v.pick(28, 14, 6), "z").moved(t=c), revolve("FAN RING", "roofgrey", [(r - .01, -.01), (r - .01, .014), (r + .02, .010), (r + .028, -.01)], v.pick(28, 14, 6), "z").moved(t=c))
                for t in np.linspace(.25, .92, v.pick(5, 3, 1)):
                    s.put(tube("FAN GRILLE", "blackpaint", [(c[0] + r * t * math.cos(a), c[1] + r * t * math.sin(a), c[2] + .010) for a in np.linspace(0, 2 * math.pi, v.pick(21, 11, 7))[:-1]], .004, v.pick(4, 3, 3), closed=True))
    s.boxes.append(((L, 2 * w, HIGH), (-L / 2, 0, HIGH / 2)))
    return s.ready()


@drawn
def resistor(v):
    """Bands of steel in rows, that glow when it brakes: an open cage on insulators, a roof of slats, a box with the cables at one end."""
    s, L, w = Look(v, LIMITS["thing"], 1), v.long, half(v) - .08
    if not v.near:
        s.box("RESISTOR CAGE", "greypaint", (-L, 0), (-w, w), (.05, HIGH), 0, 0)
        s.boxes.append(((L, 2 * w, HIGH), (-L / 2, 0, HIGH / 2)))
        return s.ready()
    from .roof_loco import insulator
    z0, z1, a, b = .10, HIGH - .02, -L + .02, -.02
    for x in (a + .09, b - .09):
        for y in (w - .08, -w + .08):
            s.put(insulator((x, y, 0), z0, .050, 3, .030))
    for y in (w, -w):                                                                      # the frame: rails, posts
        for z in (z0 + .012, z1 - .012):
            s.box("RESISTOR FRAME", "zinc", (a, b), (y - .014, y + .014), (z - .014, z + .014), .002, 0)
    k = max(2, round(L / .55))
    for x in np.linspace(a + .014, b - .014, k + 1):
        for y in (w, -w):
            s.box("RESISTOR FRAME", "zinc", (x - .014, x + .014), (y - .014, y + .014), (z0, z1), .002, 0)
        s.box("RESISTOR FRAME", "zinc", (x - .014, x + .014), (-w, w), (z0, z0 + .026), .002, 0)
    s.box("RESISTOR TRAY", "dark", (a + .02, b - .02), (-w + .02, w - .02), (z0 + .004, z0 + .010), 0, 0)
    end = b - .24                                                                          # the box with the cables
    s.put(rbox("RESISTOR BOX", "greypaint", (.21, 2 * w - .05, z1 - z0 - .03), (b - .125, 0, (z0 + z1) / 2), .012, v.pick(2, 1, 0)))
    if v.close:
        for j in range(4):
            s.put(M.hose([(b - .02, -.30 + .2 * j, z0 + .10), (b + .03, -.30 + .2 * j, z0 + .02), (b - .06, -.30 + .2 * j, .03)], .015))
    m = v.pick(4, 3, 1)
    for i in range(m):                                                                     # the bands, folded to and fro, on their rods
        y = (i - (m - 1) / 2) * 2 * (w - .10) / m
        c = v.pick(int((end - a) / .045), int((end - a) / .11), 3)
        for x in np.linspace(a + .05, end - .03, max(3, c)):
            s.box("RESISTOR BAND", "worn", (x - .0035, x + .0035), (y - (w - .10) / m * .82, y + (w - .10) / m * .82), (z0 + .035, z1 - .045), 0, 0)
        for z in (z0 + .06, z1 - .07):
            s.put(tube("RESISTOR ROD", "porcelain", [(a + .02, y, z), (end, y, z)], .011, v.pick(8, 5, 3)))
    for y in np.linspace(-w + .05, w - .05, v.pick(13, 7, 3)):                             # the roof of slats
        s.box("RESISTOR SLAT", "zinc", (a, b), (y - .012, y + .012), (z1 - .004, z1 + .004), 0, 0)
    s.boxes.append(((L, 2 * w, HIGH), (-L / 2, 0, HIGH / 2)))
    return s.ready()


@drawn
def flat(v):
    """A metro's unit lies flat: a low lid with sloping sides from shoulder to shoulder, two fans sunk in it, a row of slots along each side, joints with their screws, lugs to lift it."""
    s, L, h, w = Look(v, LIMITS["thing"], 1), v.long, .19, min(1.12, v.wide / 2 - .36)
    o = [(-w, -.16), (w, -.16), (w, -.04), (w - .26, h - .02), (w - .42, h), (-w + .42, h), (-w + .26, h - .02), (-w, -.04)]
    if not v.near:
        s.put(M.slab("ROOF UNIT", "roofgrey", [o[0], o[1], o[2], o[4], o[5], o[7]], FRONT, -L, 0, 0))
        s.box("ROOF FAN", "dark", (-L * .72, -L * .28), (-.30, .30), (h, h + .016), 0, 0)
        s.boxes.append(((L, 2 * w - .5, h + .016), (-L / 2, 0, (h + .016) / 2)))
        return s.ready()
    n = v.pick(3, 1, 0)
    r = rounded(o, [0, 0, .02, .10, .06, .06, .10, .02], n)
    s.put(M.slab("ROOF UNIT", "roofgrey", r, FRONT, -L + .10, -.10, v.pick(.02, 0, 0), seg=2))
    for x0, x1, a, b in ((-.10, 0, 0, 1), (-L, -L + .10, 1, 0)):                              # its ends slope down to the roof
        low = [(y, min(z, -.03)) for y, z in r]
        rings = [[(x0 if not a else x1, y, z) for y, z in r], [(x1 if not a else x0, y, z) for y, z in low]]
        s.put(M.loft("ROOF UNIT", "roofgrey", rings if b else rings[::-1]))
    for x in (-L * .30, -L * .70):
        R = min(.36, L * .16)
        s.put(revolve("FAN WELL", "dark", [(0, 0), (R, 0)], v.pick(32, 16, 8), "z").moved(t=(x, 0, h + .002)), revolve("FAN RING", "roofgrey", [(R - .012, 0), (R - .012, .016), (R + .02, .012), (R + .03, 0)], v.pick(32, 16, 8), "z").moved(t=(x, 0, h)))
        for t in np.linspace(.2, .92, v.pick(6, 3, 1)):
            s.put(tube("FAN GRILLE", "blackpaint", [(x + R * t * math.cos(a), R * t * math.sin(a), h + .012) for a in np.linspace(0, 2 * math.pi, v.pick(25, 13, 7))[:-1]], .0045, v.pick(4, 3, 3), closed=True))
    e0, e1 = np.array([w, -.04]), np.array([w - .26, h - .02])                                 # slots in the sloping sides
    d = (e1 - e0) / np.linalg.norm(e1 - e0)
    m = np.array([d[1], -d[0]])
    for x in np.linspace(-L + .5, -.5, max(2, round(L / .9))):
        for t in np.linspace(.25, .80, v.pick(5, 3, 1)):
            c = e0 + (e1 - e0) * t
            q = [c - d * .010 + m * .001, c + d * .010 + m * .001, c + d * .010 + m * .004, c - d * .010 + m * .004]
            s.both(M.slab("UNIT SLOT", "dark", q, FRONT, x - .30, x + .30, 0))
    if v.close:
        for x in np.linspace(-L + .1, -.1, max(2, round(L / 1.2)) + 1)[1:-1]:
            s.put(M.slab("UNIT SEAM", "dark", M.grown(r, .0012), FRONT, x - .002, x + .002, 0))
            for y in np.linspace(-w + .46, w - .46, 6):
                s.put(M.bolt((x + .03, y, h), (0, 0, 1), .009, washer=False))
        for x in (-.32, -L + .32):
            for y in (.58, -.58):
                s.put(tube("LIFTING EYE", "roofgrey", [(x - .03, y, h - .02), (x - .03, y, h + .012), (x, y, h + .030), (x + .03, y, h + .012), (x + .03, y, h - .02)], .008, 7, spline=3))
    s.boxes.append(((L, 2 * w - .5, h + .016), (-L / 2, 0, (h + .016) / 2)))
    return s.ready()


# --------------------------------------------------------------------------------------------- the old pantograph
LEVER = math.radians(60)                            # the spring's lever on a shaft, on from the lower arm
LOW, UP, FOOT, APEX = .86, 1.150, .40, .10          # the lower and the upper arm; half the distance of the shafts, of the pins under the head
MID = -1.22


def scissors(v, base):
    """Four arms in two pairs that open like scissors: two shafts, tubes that lean outwards, thinner ones back in to the head, crossed rods between them, springs along the frame."""
    s, n, red = Look(v, LIMITS["thing"], drop=("PANTO BOLT",)), v.pick(12, 7, 4), "tap_yellow"
    w = float(v.head_wide) / 2 - .016
    z0 = base + .105
    want = max(.12, (base + .30 if v.up == "no" else min(v.reach_up, z0 + LOW + UP * .96)) - .078 - z0)

    def at(t):
        kx, kz = FOOT + LOW * math.cos(t), LOW * math.sin(t)
        d = UP * UP - (kx - APEX) ** 2
        return kx, kz, kz + math.sqrt(max(d, 0))
    lo, hi = 0.0, math.pi / 2
    for _ in range(40):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if at(t)[2] < want else (lo, t)
    kx, kz, top = at(lo)
    H = np.array([MID, z0 + top])
    x0, x1, wy = MID - FOOT - .10, MID + FOOT + .10, .43
    if not v.near:                                                                     # far away: the frame, a bar for each pair of arms, the head
        s.box("PANTO FRAME", red, (x0, x1), (-wy, wy), (base, base + .05), 0, 0)
        for k in (1, -1):
            for a, b in (((MID + k * FOOT, z0), (MID + k * kx, z0 + kz)), ((MID + k * kx, z0 + kz), (MID + k * APEX, z0 + top))):
                s.put(M.slab("LOWER ARM", red, [(a[0], a[1] - .02), (b[0], b[1] - .02), (b[0], b[1] + .02), (a[0], a[1] + .02)], SIDE, -.40, .40, 0))
        s.box("PANTO HEAD", "blackpaint", (H[0] - .15, H[0] + .15), (-w, w), (H[1] + .02, H[1] + .06), 0, 0)
        s.boxes.append(((x1 - x0, .9, .10), (MID, 0, base + .10)))
        return s.ready()
    # ---- the frame
    from .roof_loco import insulator
    ribbed = insulator if not v.full else whole.insulator
    for x in (x0 + .06, x1 - .06):
        for y in (wy, -wy):
            s.put(ribbed((x, y, .012), base - .012, .062, 6, .034), M.slab("INSULATOR FOOT", "roofgrey", M.arc(x, y, .085, 0, 360, v.pick(20, 10, 5) + 1)[:-1], TOP, 0, .014, .003))
        s.box("PANTO FRAME", red, (x - .03, x + .03), (-wy, wy), (base, base + .055), .006, 0)
    for y in (wy, -wy):
        s.box("PANTO FRAME", red, (x0, x1), (y - .032, y + .032), (base, base + .060), .006, 0)
    for k in (1, -1):
        f, q, e = (MID + k * FOOT, z0), (MID + k * kx, z0 + kz), (MID + k * APEX, z0 + top)
        s.put(tube("PANTO SHAFT", red, [(f[0], -.46, f[1]), (f[0], .46, f[1])], .030, n))
        for y in (.40, -.40):
            s.put(tube("LOWER ARM", red, [(f[0], y, f[1]), (q[0], y * .96, q[1])], np.array([.030, .022]), n), tube("UPPER ARM", red, [(q[0], y * .96, q[1]), (e[0], y * .80, e[1])], np.array([.017, .014]), v.pick(10, 6, 4)))
            if v.near:
                s.put(revolve("PANTO KNEE", "castiron", [(0, -.030), (.032, -.030), (.036, -.02), (.036, .02), (.032, .030), (0, .030)], v.pick(16, 8, 5), "y").moved(t=(q[0], y * .96, q[1])),
                      *([] if v.full else [rbox("SHAFT LUG", red, (.09, .05, .14), (f[0], y * 1.02, f[1] - .035), .010, 1)]))
        if v.near:                                                                         # crossed rods, a rod from knee to knee
            o = np.array([-(e[1] - q[1]), e[0] - q[0]]) / UP * .012                          # the two pass each other 24 mm apart
            s.put(*(tube("CROSS ROD", red, [(q[0] + j * o[0], j * .385, q[1] + j * o[1]), (e[0] + j * o[0], -j * .32, e[1] + j * o[1])], .0085, v.pick(7, 5, 3)) for j in (1, -1)), tube("KNEE ROD", red, [(q[0], -.385, q[1]), (q[0], .385, q[1])], .011, v.pick(7, 5, 3)))
    if v.near:
        for y in (.20, -.20):                                                              # the springs that lift it, along the frame
            c = np.array([math.cos(lo + LEVER), math.sin(lo + LEVER)]) * .075      # a lever on each shaft: pulled together they lift the arms
            a, b, z = MID - FOOT - c[0], MID + FOOT + c[0], z0 + c[1]
            for x, f in ((a, MID - FOOT), (b, MID + FOOT)):
                s.put(M.slab("SPRING LEVER", red, [(f - .022, z0), (f + .022, z0), (x + .016, z + .014), (x - .016, z + .014)], SIDE, y - .006, y + .006, 0), tube("ROD PIN", "zinc", [(x, y - .018, z), (x, y + .018, z)], .009, v.pick(10, 6, 4)))
            s.put(tube("SPRING ROD", "chassis", [(a, y + .012, z), (a + .17, y + .012, z)], .010, 6), tube("SPRING ROD", "chassis", [(b, y + .012, z), (b - .17, y + .012, z)], .010, 6))
            if v.full:
                s.put(*(p.moved(np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), (0, y + .012, z)) for p in G.coil("LIFT SPRING", (0, 0), .026, .0055, a + .13, b - .13, 22, "zinc")))
            else:
                s.put(tube("LIFT SPRING", "zinc", [(a + .13, y + .012, z), (b - .13, y + .012, z)], .026, v.pick(12, 7, 4)))
            if v.close and not v.full:
                for x in np.linspace(a + .14, b - .14, 18):
                    s.put(tube("LIFT SPRING", "zinc", [(x, y + .012 + .028 * math.cos(q_), z + .028 * math.sin(q_)) for q_ in np.linspace(0, 2 * math.pi, 10)[:-1]], .005, 4, closed=True))
        s.put(tube("DOWN ROPE", "hose", [(x1 - .05, .06, base + .06), (x1 + .10, .06, base + .02), (x1 + .22, .06, .015)], .008, 5, spline=3))
    s.put(tube("HEAD SHAFT", red, [(H[0], -.36, H[1]), (H[0], .36, H[1])], .016, n), tube("HEAD SHAFT", red, [(H[0] - APEX, .0, H[1]), (H[0] + APEX, .0, H[1])], .014, 6))
    for y in (.32, -.32):
        s.put(tube("HEAD SHAFT", red, [(H[0] - APEX, y, H[1]), (H[0] + APEX, y, H[1])], .013, 6))
    if v.full:
        whole.head(s, w, float(H[0]), float(H[1]))
        whole.four(s, v, x0, x1, wy, base, z0, [((MID + k * FOOT, z0), (MID + k * kx, z0 + kz), (MID + k * APEX, z0 + top)) for k in (1, -1)], H, red)
        whole.frame_bolts(s, [(x, y) for x in (x0 + .06, x1 - .06) for y in (wy, -wy)], base + .060, base)
    else:
        from .roof_loco import _head
        _head(s, v, w, H, n)
    lead(s, v, x0, wy, base)
    s.boxes.append(((x1 - x0, .9, .10), (MID, 0, base + .10)))
    s.boxes.append(((.10, 2 * w, .06), (MID, 0, float(H[1]) + .05)))
    return s.ready()


def lead(s, v, x0, wy, base):
    """The cable that brings the current down: from the frame in a bow to a sealed gland in the roof; beside it the arrester against lightning."""
    if not v.near:
        return
    if v.full:
        return whole.cable_down(s, x0, base)
    from .roof_loco import insulator
    y = .22
    s.put(tube("ROOF CABLE", "hose", [(x0 + .02, y, base + .03), (x0 - .10, y, base + .06), (x0 - .17, y - .02, base - .08), (x0 - .15, y - .04, .09), (x0 - .15, y - .04, .02)], .019, v.pick(10, 7, 4), spline=v.pick(5, 3, 0)),
          M.turned("CABLE SHOE", "copper", [(0, -.012), (.032, -.012), (.032, .012), (0, .012)], v.pick(14, 8, 5)).moved(t=(x0 + .02, y, base + .045)),
          revolve("CABLE GLAND", "chassis", [(.0, .085), (.030, .085), (.036, .06), (.060, .055), (.070, .012), (.095, .010), (.095, 0), (0, 0)], v.pick(20, 10, 6), "z").moved(t=(x0 - .15, y - .04, 0)))
    s.put(insulator((x0 - .10, -.24, 0), .30, .052, 7, .030, "greypaint"), tube("ARRESTER LEAD", "copper", [(x0 - .10, -.24, .305), (x0 - .06, -.27, .37), (x0 + .02, -.30, base + .055)], .008, v.pick(7, 5, 3), spline=v.pick(3, 0, 0)))


MODULES = (Thing("air_flat", "Air conditioning, flat", flat, version=3, asks=("wide",), weight=2, kinds=("rail_metro",), room=lambda v: v.long, grow="long", likes=3.6, fields=(LONG,), high=lambda v: .24, most=4, mass=.5),
           Thing("cabinet", "Electric cabinets", cabinet, version=2, asks=("wide",), weight=3, kinds=CITY, room=lambda v: v.long, grow="long", likes=2.2, fields=(LONG,), high=lambda v: HIGH, most=4, mass=.5),
           Thing("resistor", "Brake resistors in a cage", resistor, version=2, asks=("wide",), weight=3, kinds=CITY, room=lambda v: v.long, grow="long", likes=1.6, fields=(LONG,), high=lambda v: HIGH, most=3, mass=.25))
