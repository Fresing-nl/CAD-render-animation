"""The four bogies of metro trains and trams as one sees them from the pit (task 0905h, the level Full): every part real, bolted or welded to the next, put together from ``gear_parts``.
What turns with the wheels stands in ``wheelset``, what steers in the bogie; the two motors of a bogie look half a turn apart, so the wheelset behind the pivot is turned as well
(``train_space.pieces``). Sizes: ``tasks/1024/f/REF.md``. x forward, z from the rail, a bogie's middle at x = 0."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, circle, rbox, revolve, rounded, tube
from . import gear_parts as G
from ._look import LIMITS, Look

B, V3 = "bogiegrey", G.V3


# ------------------------------------------------------------------------------- places both the bogie and the wheelset want to know
METRO = dict(motor=(.60, .44), disc=-.555, gear=(.305, .475), D=.62)           # the motor's middle (x, z), the disc's y on a driven axle, the gear case from … to; the disc's diameter
SMALL = dict(motor=(.605, .350), disc=-.555, gear=(.305, .465), D=.37)
OLD = dict(motor=(.545, .345), disc=None, gear=(.265, .415), D=0)
LOW_DISC = 1.050                                                            # the low tram's disc outside its frame


def _wheel(s, v, r, back):
    k = min(1.0, r / .46)
    hub, n = .115 * k, 88
    inner = [(hub, -.02), (hub + .03, .040), (r - .105 * k, .030), (r - .066 * k, 0), (r + .010, 0)]
    flange = [(r + .010, 0), (r + .028, .010), (r + .022, .024), (r + .009, .032), (r + .002, .042), (r - .001, .085), (r - .004, .130), (r - .010, .135)]
    outer = [(r - .010, .135), (r - .062 * k, .135), (r - .068 * k, .126), (r - .078 * k, .084), (r - .115 * k, .070), (hub + .03, .092), (hub + .010, .132), (.070, .140)]
    for name, mat, prof in (("WHEEL", "wheelrust", inner), ("WHEEL TREAD", "tread", flange), ("WHEEL", "wheelrust", outer)):
        s.both(M._revolved(name, mat, [(a, back + b) for a, b in prof], n, 34))
    a = r - .115 * k - .012                                                  # what damps the squeal: a ring of plates bolted into the web, outside
    seg = [*M.arc(0, 0, a, -16, 16, 7), *M.arc(0, 0, a - .055 * k - .012, 16, -16, 7)]
    s.both(M.around([M.slab("WHEEL DAMPER", "chassis", seg, SIDE, back + .066, back + .092, .003, seg=1), *G.lay(M.bolt((0, 0, 0), (0, 1, 0), .010), (a - .034, back + .091, 0))], 10))
    s.both(M.slab("WHEEL MARK", "plate_white", [(r - .058, -.010), (r - .014, -.010), (r - .014, .010), (r - .058, .010)], SIDE, back + .1345, back + .1356, 0))
    s.both(tube("OIL PLUG", "zinc", [((hub + .015) * .72, back + .10, (hub + .015) * .72), ((hub + .015) * .80, back + .112, (hub + .015) * .80)], .007, 6))


def wheelset(v):
    """x = z = 0 its axle. Behind the pivot it stands half a turn round (only when it is driven does that show)."""
    s, r, back, g = Look(v, LIMITS["set"]), v.wheel_r, (v.gauge - .075) / 2, (v.gauge - 1.435) / 2
    _wheel(s, v, r, back)
    if .28 < r < .32:                                                        # a low tram's: two stubs, the aisle between them
        s.both(M.turned("AXLE", "castiron", [(0, back - .070), (.050, back - .070), (.055, back - .064), (.055, back - .024), (.070, back - .020), (.070, back + .295), (.064, back + .300), (0, back + .300)], 36))
        out = back + .300
        if v.driven:                                                         # the hub that takes the torque: a sleeve in a ring with six links in rubber
            s.both(M.turned("TORQUE HUB", "castiron", [(0, out - .004), (.088, out - .004), (.095, out + .002), (.095, out + .162), (.088, out + .168), (.062, out + .168), (.058, out + .160), (0, out + .160)], 40),
                   M.around(G.lay(M.bolt((0, 0, 0), (0, 1, 0), .012), (.074, out + .167, 0)), 6), rbox("HUB MARK", "tap_yellow", (.030, .002, .008), (.030, out + .161, 0), 0, 0))
        else:                                                                # the disc on a hat bolted to the stub's end
            y = LOW_DISC + g
            s.both(G.lay(G.disc(.210, .128, .060, .072, 26, 6, hub=.030), (0, y, 0)), M.turned("DISC HAT", "castiron", [(0, out - .006), (.096, out - .006), (.100, out), (.100, y - .034), (.092, y - .030), (0, y - .030)], 40),
                   M.turned("HUB CAP", "castiron", [(0, y + .020), (.074, y + .020), (.074, y + .036), (.060, y + .046), (0, y + .046)], 36), M.around(G.lay(M.bolt((0, 0, 0), (0, 1, 0), .011), (.088, y + .029, 0)), 6, .5))
        return s.ready()
    old = .32 <= r < .34
    e = back + (.13 if old else .300)
    a = [(0, -e), (.066, -e), (.070, -e + .004), (.070, -back - .150 if not old else -back + .02), (.080, -back - .135 if not old else -back + .03), (.080, -back + .02), (.074, -back + .05)]
    prof = [*a, *((q, -y) for q, y in a[::-1])]
    s.put(M.turned("AXLE", "castiron", prof, 40))
    if old:
        s.both(M._revolved("HUB CAP", "wheelrust", [(.098, back + .10), (.098, back + .150), (.080, back + .162), (.030, back + .168), (0, back + .168)], 32),
               M.around(G.lay(M.bolt((0, 0, 0), (0, 1, 0), .011), (.084, back + .158, 0)), 6))
    set_ = METRO if r > .40 else SMALL if not old else OLD
    if v.driven:
        y0, y1 = set_["gear"]
        for y, k in ((y0, -1), (y1, 1)):                                     # the rings that run in the case's seals
            s.put(M.turned("OIL THROWER", "worn", [(0, 0), (.094, 0), (.094, .010), (.090, .014), (0, .014)][:: 1], 36).moved(np.diag([1, k, 1.0]), (0, y + k * .025, 0)))
        if set_["disc"] is not None:
            s.put(G.lay(G.disc(set_["D"] / 2, .150 if r > .40 else .112, .110, .078, 32, 6, hub=.070), (0, set_["disc"], 0)))
    elif old:
        s.put(G.lay(G.disc(r * .72, .135, .090, .078, 26, 6), (0, .23, 0)), G.lay(G.disc(r * .72, .135, .090, .078, 26, 6), (0, -.23, 0)))
    else:
        for y in (.42, -.42) if r < .40 else (.46, .20, -.46):
            s.put(G.lay(G.disc(set_["D"] / 2, .150 if r > .40 else .112, .110, .078, 32, 6, hub=.070), (0, y, 0)))
    return s.ready()


def disc_places(r, driven, g=0.0):
    """(y, radius, half its width) of the discs on an axle with wheels of ``r``: the same at every level, on the wheelset at Close-up and Full, on the bogie at Normal."""
    if .28 < r < .32:
        return () if driven else ((LOW_DISC + g, .210, .030), (-LOW_DISC - g, .210, .030))
    if .32 <= r < .34:
        return () if driven else ((.23, r * .72, .045), (-.23, r * .72, .045))
    R = (METRO if r > .40 else SMALL)["D"] / 2
    return tuple((y, R, .055) for y in ((-.555,) if driven else (.46, .20, -.46) if r > .40 else (.42, -.42)))


def discs_near(v):
    """Close-up: each disc a ring on its hub, a low tram's on a hat on the end of its stub, or there the hub that takes the torque."""
    r, g, back = v.wheel_r, (v.gauge - 1.435) / 2, (v.gauge - .075) / 2
    out, q = [], back + .300
    for y, R, h in disc_places(r, v.driven, g):
        ring = [(R * .52, y - h), (R - .003, y - h), (R, y - h + .003), (R, y + h - .003), (R - .003, y + h), (R * .52, y + h)]
        out.append(M._revolved("AXLE DISC", "discrust", ring, 36, 34))
        if .28 < r < .32:
            k = 1 if y > 0 else -1
            hat = [(0, q - .006), (.098, q - .006), (.098, abs(y) - h + .004), (.128, abs(y) - h + .004), (.128, abs(y) + h - .004), (.074, abs(y) + h - .004), (.066, abs(y) + .046), (0, abs(y) + .046)]
            out.append(M.turned("DISC HAT", "castiron", hat, 24).moved(np.diag([1, k, 1.0])))
        else:
            out.append(M._revolved("DISC HUB", "castiron", [(.070, y - h - .020), (.115, y - h - .020), (.115, y - h * .4), (R * .54, y - h * .4), (R * .54, y + h * .4), (.115, y + h * .4), (.115, y + h + .020), (.070, y + h + .020)], 24))
    if .28 < r < .32 and v.driven:
        out += [M.turned("TORQUE HUB", "castiron", [(0, q - .004), (.095, q - .004), (.095, q + .165), (.060, q + .168), (0, q + .160)], 22).moved(np.diag([1, k, 1.0])) for k in (1, -1)]
    return out


# --------------------------------------------------------------------------------------------- what the bogies share
def traction(s, y, z, x1, post, top, low=None, r=.024):
    """Two short rods from the pivot's yoke to a lug under a cross beam each: they pull and push the car. ``post`` = the pivot's radius."""
    s.put(revolve("PIVOT", "castiron", [(0, z - .045), (post * .95, z - .045), (post, z - .038), (post, z + .045), (post * .90, z + .055), (post * .90, top - .02), (post * 1.5, top), (0, top)], 40, "z"),
          M.slab("PIVOT YOKE", "castiron", rounded([(-.045, -y - .030), (.045, -y - .030), (.060, 0), (.045, y + .030), (-.045, y + .030), (-.060, 0)], .02, 4), TOP, z - .070, z - .044, .005, seg=2))
    s.put(*M.bolt((0, 0, z - .070), (0, 0, -1), .026), G.bead([(post * 1.02 * math.cos(t), post * 1.02 * math.sin(t), z - .043) for t in np.linspace(0, 6.2832, 40)], .005))
    for k in (1, -1):
        a, b = V3(0, k * y, z - .110), V3(k * x1, k * y, z - .110)
        s.put(G.link("TRACTION ROD", a, b, r, .036, .050, across=(0, 1, 0), reach=.108))
        s.put(G.clevis(a, a + V3(-.040, 0, .042), a + V3(.040, 0, .042), .034, (0, 1, 0), .064, .012, "PIVOT LUG", "castiron"))
    return x1, z - .110


def roll_bar(s, x, z, y, arm, up, seat, hang):
    """A torsion bar across, in two bearings (``seat`` = (y, the height of what they stand on)), a lever at each end, a link from it up to ``hang``."""
    s.put(tube("ROLL BAR", "castiron", [(x, -y - .03, z), (x, y + .03, z)], .024, 18))
    ys, zs = seat
    s.both(M.slab("ROLL BAR SEAT", B, rounded([(x - .055, zs), (x + .055, zs), (x + .040, z + .036), (x - .040, z + .036)], [0, 0, .035, .035], 4), SIDE, ys - .028, ys + .028, .004, seg=1), *M.bolt((x + .030, ys, z + .034), (0, 0, 1), .012), *M.bolt((x - .030, ys, z + .034), (0, 0, 1), .012),
           M.slab("ROLL BAR LEVER", "castiron", G.outline_of((x, z, .040), (x + arm, z, .026)), SIDE, y - .012, y + .014, .005, seg=1),
           G.link("ROLL BAR LINK", (x + arm, y + .042, z), (x + arm, y + .042, up), .011, .023, .030, reach=.050), G.eye_plate((x + arm, y, up), (x + arm - .035, y, hang), (x + arm + .035, y, hang), .024, (0, 1, 0), .072, .010, name="LINK LUG"))


def pipes(s, x0, z0, x1, z1, y, r=.008):
    """Two brake pipes clipped to the inner face of a side beam, on each side of the cross beams, from one block to the next."""
    q = [rbox("PIPE BLOCK", "alu", (.030, .026, .066), (x, y - .006, z + .015), .003, 1) for x, z in ((x0 - .012, z0), (x1 + .012, z1))]
    m = (x0 + x1) / 2
    for d in (0, .030):
        P = [(x0, y - .008, z0 + d), (x0 + .06, y - .008, z0 + d), (m, y - .008, (z0 + z1) / 2 + d), (x1 - .06, y - .008, z1 + d), (x1, y - .008, z1 + d)]
        q += G.cable(P, r, ("hose", "hose"), ((1, (0, -1, 0)), (3, (0, -1, 0))), "galv", "BRAKE PIPE", 6)
    s.put(G.four(q))


# --------------------------------------------------------------------------------------------- metro
def metro(v, shoes):
    """Frame of two swan-necked box beams on two cross tubes; motor – toothed coupling – gear case on the axle with a torque arm; an air spring on each side under a deep bearer; two traction rods."""
    s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y, lo, hi, dip, end = 1.0 + g, r + .155, r + .335, .25, X + .30
    w0, w1 = y - .080, y + .080
    s.boxes += [((2 * end, .2, top - lo + dip), (0, k * y, (top + lo - dip) / 2)) for k in (1, -1)]
    # ---- the side beams, the cross tubes with their collars
    under = [(0, lo - dip), (X * .36, lo - dip), (X * .66, lo), (X - .135, lo + .012), (X - .110, lo + .062), (X + .110, lo + .062), (X + .135, lo + .014), (end, lo + .05)]
    over = [(end, hi - .06), (X + .18, hi), (X * .70, hi), (X * .42, hi - dip + .03), (0, hi - dip + .03)]
    half = [*under, *over]
    full = [*half[1:-1], *((-a, b) for a, b in half[1:-1][::-1])]
    rs = [.20, .22, .03, .03, .03, .03, .03, .05, .10, .18, .22]
    outline = rounded(full, [*rs, *rs[::-1]], 7)
    tx, tz, tr = .165, .430, .085
    holes = [rounded([(k * .60 - .070, .548), (k * .60 + .050, .600), (k * .60 + .050, .640), (k * .60 - .070, .600)][::k], .016, 4) for k in (1, -1)]
    s.both(G.web(outline, w0, w1, holes=holes))
    for k in (1, -1):
        s.put(tube("CROSS TUBE", B, [(k * tx, -w1 - .020, tz), (k * tx, w1 + .020, tz)], tr, 40))
        for yy, d in ((w0 + .014, -.007), (w1 - .012, .007)):
            s.both(M._revolved("TUBE COLLAR", B, [(tr - .004, -.008), (tr + .026, -.008), (tr + .028, -.004), (tr + .028, .006), (tr + .024, .010), (tr - .004, .010)], 40).moved(t=(k * tx, yy, tz)),
                   G.bead([(k * tx + (tr + .004) * math.cos(t), yy + (.013 if d > 0 else -.011), tz + (tr + .004) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 60)], .0065))
        s.both(tube("TUBE CAP", B, [(k * tx, w1 + .014, tz), (k * tx, w1 + .0215, tz)], tr * .80, 28))
    for yy in (.30, -.30):                                                    # two bars tie the tubes together beside the pivot
        s.put(M.slab("TUBE TIE", B, rounded([(-tx, -.030), (tx, -.030), (tx, .030), (-tx, .030)], .005, 1), SIDE, yy - .012, yy + .012, .003, seg=1).moved(t=(0, 0, tz)), G.bead([(-tx + tr, yy + .013, tz + .028), (tx - tr, yy + .013, tz + .028)]), G.bead([(-tx + tr, yy + .013, tz - .028), (tx - tr, yy + .013, tz - .028)]))
    # ---- the bearer under the car on the two air springs
    z1 = hi - dip + .03
    beam = [(-.70, .765), (.70, .765), (.80, top + .012), (1.24, top + .012), (1.24, top + .049), (-1.24, top + .049), (-1.24, top + .012), (-.80, top + .012)]
    s.put(G.web(rounded(beam, [.03, .03, .03, 0, 0, 0, 0, .03], 4), -.21, .21, name="CAR BEARER", frame=FRONT, bead_on=()))
    s.both(G.lay(G.air_spring(.265, z1, top - .002), (0, y, 0)), revolve("SPRING PAD", "rubber", [(0, top - .002), (.200, top - .002), (.200, top + .013), (0, top + .013)], 36, "z").moved(t=(0, y, 0)))
    s.both(*(M.bolt((a, y + b, top + .049 - .036), (0, 0, -1), .016) for a in (.17, -.17) for b in (.215, -.225)))
    # ---- the pivot and its two rods, side stops, the damper across, the roll bar
    x1, zr = traction(s, .150, .400, .300, .060, .770)
    for k in (1, -1):
        s.put(G.clevis((k * x1, k * .150, zr), (k * (tx + .030), k * .150, tz - tr + .006), (k * (tx + .076), k * .150, tz - .050), .034, (0, 1, 0), .064, .014, "TRACTION LUG"))
        s.put(rbox("SIDE STOP", "rubber", (.10, .040, .09), (0, k * .115, .600), .012, 2), rbox("SIDE STOP PLATE", B, (.12, .012, .11), (0, k * .141, .600), .003, 1),
              M.slab("SIDE STOP PLATE", B, [(-.045, tz + .03), (.045, tz + .03), (.045, .650), (-.045, .650)], SIDE, k * .147 if k > 0 else -.161, .161 if k > 0 else -.147, .003, seg=1),
              rbox("SIDE STOP PLATE", B, (.26, .10, .014), (0, k * .195, tz + .036), .003, 1))
    s.put(G.damper("SIDE DAMPER", (-.130, -.700, .640), (-.130, -.300, .640), .032, (1, 0, 0), .044),
          G.eye_plate((-.130, -.300, .640), (-.130, -.345, .770), (-.130, -.255, .770), .032, (1, 0, 0), .032, .012, name="DAMPER LUG"), G.eye_plate((-.130, -.300, .640), (-.130, -.345, .770), (-.130, -.255, .770), .032, (1, 0, 0), -.032, .012, name="DAMPER LUG"),
          G.eye_plate((-.130, -.700, .640), (-.130, -.760, tz + tr - .012), (-.130, -.660, tz + tr - .012), .032, (1, 0, 0), .032, .012, name="DAMPER LUG"), G.eye_plate((-.130, -.700, .640), (-.130, -.760, tz + tr - .012), (-.130, -.660, tz + tr - .012), .032, (1, 0, 0), -.032, .012, name="DAMPER LUG"))
    roll_bar(s, tx, tz + tr + .095, .600, -.120, .715, (.400, tz + tr - .012), .768)
    # ---- dampers upright outside, one each side
    dx, dy = .385, w1 + .062
    s.both(G.damper("LIFT DAMPER", (dx, dy, .430), (dx, dy, top - .035), .036, wide=.046), G.clevis((dx, dy, top - .035), (dx - .045, dy, top + .014), (dx + .045, dy, top + .014), .032, (0, 1, 0), .058, .012, "DAMPER LUG"),
           rbox("DAMPER LUG", "chassis", (.13, .20, .014), (dx - .02, dy - .06, top + .020), .003, 1), M.slab("DAMPER LUG", "chassis", [(.18, 1.02 + g), (dx + .045, 1.02 + g), (dx + .045, 1.20 + g), (.18, 1.20 + g)], TOP, top + .014, top + .026, .003, seg=1),
           *(M.slab("DAMPER FOOT", B, rounded([(dx - .11, .372), (dx + .02, .378), (dx + .040, .430), (dx + .020, .466), (dx - .030, .466), (dx - .11, .455)], .015, 3), SIDE, dy + a - .006, dy + a + .006, .003, seg=1) for a in (.034, -.034)),
           M.slab("DAMPER FOOT", B, [(w1 - .010, .366), (dy + .042, .366), (dy + .042, .378), (w1 - .010, .378)], FRONT, dx - .11, dx + .02, .002, seg=1), G.bead([(dx - .11, w1 - .013, .364), (dx + .02, w1 - .013, .364)]))
    # ---- at each axle
    s.put(G.four(axle(X, r, y, lo, hi, w0, w1, end)))
    q = G.sand_nozzle([(X + .24, w0 - .030, lo + .070), (X + .32, w0 - .045, lo - .02), (X + .385, .875 + g, .40), (X + .395, .870 + g, .22), (X + .375, .815 + g, .115), (X + .345, .7475 + g, .062)], 3, (X + .285, w0 + .02, lo + .060))
    s.put(G.four(q))
    m = METRO
    if v.motor == "yes":
        s.put(G.half_turned(drive(X, r, tx + tr * .93, tz, m, (.195, .55), (.190, .100), top, lift=.012)))
        discs = ((m["disc"], 1),)
    else:
        discs = ((.46, 1), (.20, 1), (-.46, 1))
    for yy, _k in discs:
        s.put(G.half_turned(brake(X, r, yy, m["D"], tx + tr * .90, tz, top, trailer=v.motor != "yes")))
    pipes(s, .320, .400, X - .190, lo + .055, w0 + .016)
    s.both(G.plate_sign((-.12, w1 - .015, .430), (0, 1, 0), (.13, .075), "BG 4"), G.plate_sign((X * .74, w1 - .015, lo + .085), (0, 1, 0), (.10, .055), "T 15"))
    services(s, X, r, y, w1, lo, top)
    if shoes:
        shoe_gear(s, X, r, y + .200, 1.42 + g, r + .10, w1, top, 1.205 + g)
    return s.ready()


def axle(X, r, y, lo, hi, w0, w1, end):
    """A quarter: the axle box on its arm, the coil in a pot let into the beam, the cover, the arm's bush, the bracket it turns in, the stop."""
    o = y + .062
    body = M.join(M.rod((X, y - .10, r), (X, o, r), .140, .012), M.ext(rounded([(X - .08, r - .10), (X - .37, r - .040), (X - .41, r - .034), (X - .41, r + .028), (X - .37, r + .034), (X - .08, r + .10)], [.03, .03, .01, .01, .03, .03], 4), SIDE, y - .045, y + .045, .012), .035)
    body = M.join(body, M.ext(rounded([(X - .10, r + .09), (X + .10, r + .09), (X + .115, r + .135), (X - .115, r + .135)], .010, 3), SIDE, y - .10, y + .100, .006), .02)
    body = M.less(body, M.ext(rounded([(X - .33, r - .012), (X - .175, r - .040), (X - .175, r + .044), (X - .33, r + .012)], .014, 3), SIDE, y + .030, y + .09, .004), .006)
    q = [M.cast("AXLE BOX", "castiron", body, .014, tol=1.8)]
    q += G.coil("AXLE SPRING", (X, y), .092, .0165, r + .147, hi - .012, 3.6)
    q += [revolve("SPRING POT", B, [(.100, lo + .050), (.112, lo + .050), (.112, hi + .020), (.104, hi + .032), (.050, hi + .036), (0, hi + .036), (0, hi + .024), (.050, hi + .024), (.100, hi + .012)], 40, "z", closed=True).moved(t=(X, y, 0)),
          *M.bolt((X, y, hi + .036), (0, 0, 1), .020)]
    q += G.bead([(X + .114 * math.cos(t), y + .114 * math.sin(t), hi + .001) for t in np.linspace(0, 2 * math.pi, 50)], .006)
    q += G.lay(G.axle_cover(o), (X, 0, r)) + G.lay(G.sensor(o), (X, 0, r))
    # the arm's eye between two cheeks from the beam
    ax, az = X - .44, r - .003
    q += [tube("ARM BUSH", "castiron", [(ax, y - .052, az), (ax, y + .052, az)], .050, 26), tube("BUSH RUBBER", "rubber", [(ax, y - .058, az), (ax, y + .058, az)], .040, 24), *G.stud((ax, y, az), (0, 1, 0), .017, .172)]
    for k in (1, -1):
        w = y + k * .070
        q.append(M.slab("ARM BRACKET", B, rounded([(ax - .046, az - .020), (ax - .028, az - .050), (ax + .028, az - .050), (ax + .050, az - .010), (ax + .078, lo - .012), (ax - .110, lo - .155)], [.02, .03, .03, .03, 0, 0], 4), SIDE, w - .008, w + .008, .003, seg=1))
    # the damper beside the box, its two lugs
    dx, dy = X + .205, w1 + .030
    q += G.damper("AXLE DAMPER", (dx, dy, r + .020), (dx, dy, hi - .030), .026, wide=.034, mat="greypaint") + [rbox("DAMPER LUG", "castiron", (.13, .016, .055), (X + .165, dy - .030, r + .020), .004, 1)]
    q += [rbox("DAMPER LUG", B, (.055, .020, .075), (dx, w1 - .001, hi - .040), .003, 1)]
    # what hits before the spring is flat, a safety strap, the cable of the pickup
    q += [revolve("RUBBER STOP", "rubber", [(0, r + .137), (.028, r + .137), (.034, r + .148), (.026, r + .160), (0, r + .160)], 18, "z").moved(t=(X + .0, y, 0))]
    p = V3(X, 0, r) + G.sensor_port(o)
    q += G.cable([p, p + V3(.004, .004, .045), (X - .02, w1 + .040, lo - .028), (X - .11, w1 + .022, lo + .020), (X - .19, w1 - .006, lo + .062), (X - .33, w1 - .006, lo + .058), (X - .46, w1 - .006, lo + .004)], .0065, ("gland", "gland"), ((4, (0, 1, 0)), (5, (0, 1, 0))))
    # the end of the beam: a towing eye, a wedge plate below
    q += [M.slab("TOW LUG", B, G.outline_of((end + .030, lo + .085, .034), (end - .020, lo + .085, .050)), SIDE, y - .011, y + .011, .003, holes=[circle(end + .034, lo + .085, .018, 20)], seg=1)]
    return q


def drive(X, r, bx, bz, m, size, case, top, lift=0.0, y_brace=.05, leads=True, arm=True, flat=False, foot=.066):
    """The front motor with all that hangs on it: ``bx`` / ``bz`` = the cross beam's face and height it is bolted to; ``size`` = (radius, length), ``case`` = the gear case's radius round axle and pinion."""
    (mx, mz), (g0, g1), (R, L) = m["motor"], m["gear"], size
    y1 = g0 - .110                                                           # the end shield's face at the shaft
    ym = y1 - L / 2
    a0 = 180.0
    q = G.lay(G.motor(L, R, "along", free=((a0 - 22, a0 + 22), (66, 114))), (mx, ym, mz)) + G.lay(G.screen(L, R, -1), (mx, ym, mz))
    # three feet: two on the beam's face, one hangs from a strap to the bracket above
    for yy in (ym - L * .30, ym + L * .30):
        f = rounded([(mx - R * .93, mz - .055), (mx - R * .60, mz - .10), (mx - R * .60, mz + .10), (mx - R * .93, mz + .055), (mx - R - .012, mz + .060), (mx - R - .012, mz - .060)], .008, 2)
        q.append(M.slab("MOTOR FOOT", "chassis", f, SIDE, yy - .040, yy + .040, .005, seg=1))
        x0, x1 = bx, mx - R - .012
        b = [(x0 - .012, bz - foot), (x1 - .014, mz - .070), (x1 - .014, mz + .070), (x0 - .012, bz + foot)]
        for k in (1, -1):
            q.append(M.slab("MOTOR BRACKET", B, b, SIDE, yy + k * .030 - .006, yy + k * .030 + .006, .002, seg=1))
            q += G.bead([(x0 + .004, yy + k * .038, bz - foot + .004), (x0 + .004, yy + k * .038, bz + foot - .004)])
        q.append(rbox("MOTOR BRACKET", B, (.016, .110, .160), (x1 - .008, yy, mz), .003, 1))
        for k in (1, -1):
            q += M.bolt((x1 - .016, yy, mz + k * .066), (-1, 0, 0), .018)
    # the coupling and the gear case on the axle
    ax_, az_ = X, r
    q += G.lay(G.coupling(y1 + .022, g0 - .024, .0775, .026), (mx, 0, mz))
    q += [tube("MOTOR SHAFT", "worn", [(mx, g0 - .030, mz), (mx, g0 + .02, mz)], .034, 24)]
    q += G.gear_case((ax_, az_, case[0]), (mx, mz, case[1]), g0, g1, .094, .036, between=(((ax_ + mx) / 2 + .03, (az_ + mz) / 2, (case[0] + case[1]) / 2 - .012),))
    # a guard over the coupling, open below
    ring = [*M.arc(mx, mz, .094, -20, 200, 24), *M.arc(mx, mz, .091, 200, -20, 24)]
    q.append(M.slab("COUPLING GUARD", "tap_yellow", ring, SIDE, y1 + .014, g0 - .016, 0))
    q += [rbox("GUARD LUG", "tap_yellow", (.030, .012, .034), (mx + k * .086, y1 + .018, mz - .030), .002, 1) for k in (1, -1)]
    if arm:                                                                  # the torque arm: from the case's nose up to the bracket on the beam
        yy = (g0 + g1) / 2
        nx = mx - case[1] - .036
        up = (nx, yy, min(mz + .235, top - .045))
        q += [M.slab("TORQUE LUG", "castiron", G.outline_of((nx, mz, .034), (mx - case[1] * .5, mz, .060)), SIDE, yy + k * .036 - .009, yy + k * .036 + .009, .004, seg=1) for k in (1, -1)]
        q += G.link("TORQUE ARM", (nx, yy, mz), up, .018, .031, .046, reach=.102)
        for k in (1, -1):
            o = [(bx - .010, bz - .030), (nx - .052, mz + .060), (nx - .040, up[2] - .070), (nx + .030, up[2] - .020), (nx + .030, up[2] + .024), (nx - .020, up[2] + .036), (nx - .085, up[2] - .010), (bx - .050, bz + .078)]
            q.append(M.slab("TORQUE BRACKET", B, rounded(o, [0, .03, .03, .02, .02, .02, .03, 0], 3), SIDE, yy + k * .036 - .007, yy + k * .036 + .007, .003, seg=1))
            q += G.bead([(bx - .008, yy + k * .045, bz - .026), (bx - .046, yy + k * .045, bz + .070)])
    if leads:                                                                # the terminal box on top, three leads up to a bracket under the floor, the earth strap, the pickup's cable
        tz = mz + R - .008
        if flat:                                                             # no room above: the box sits on the side of the axle, its leads bow over the motor
            box, at = G.terminal_box((0, 0, 0), (.150, .24, .070), (-1, 0, 0), 3, .013, .056)
            U, f = np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]]), V3(mx + R - .010, ym, mz + .010)
            q += G.lay(box, f, U) + [rbox("TERMINAL FOOT", "chassis", (.030, .20, .130), tuple(f), .004, 1)]
            c, x1 = U @ at[1] + f, mx - .045
            q += [rbox("CABLE BRACKET", "galv", (.006, .20, .046), (x1, ym, top - .023), .002, 1), rbox("CABLE BRACKET", "galv", (.036, .20, .005), (x1 - .018, ym, top - .003), .002, 1)]
            q += G.three_leads(c, (x1 + .003, ym, top - .026), None, .012, side=(0, 1, 0), pitch=.056, mid=(c + V3(.002, 0, .030), c + V3(-.030, 0, .072), (mx + .06, ym, top - .024)))
            return q + strap(mx, mz, ym, R, L, bx, bz)
        box, at = G.terminal_box((mx, ym + .010, tz), (.20, .24, .085), (-1, 0, 0), 3, .013, .056)
        q += box + [rbox("TERMINAL FOOT", "chassis", (.17, .20, .030), (mx, ym + .010, tz - .010), .004, 1)]
        t = top
        cx, c = mx - .19, at[1]
        q += [rbox("CABLE BRACKET", "galv", (.006, .20, .070), (cx + .070, ym + .010, t + .010), .002, 1), rbox("CABLE BRACKET", "galv", (.045, .20, .006), (cx + .090, ym + .010, t + .044), .002, 1)]
        q += G.three_leads((c[0], c[1], c[2]), (cx + .066, c[1], t + .008), None, .013, side=(0, 1, 0), pitch=.056, mid=((c[0] - .050, c[1], c[2] - .004), (cx - .010, c[1], c[2] + .034), (cx - .012, c[1], t - .020), (cx + .022, c[1], t + .008)))
        q += strap(mx, mz, ym, R, L, bx, bz)
        h = V3(mx - .010, ym - L / 2 - .052, mz + .020)
        q += G.cable([h, h + V3(-.020, -.022, .020), (mx - R * .75, ym - L / 2 - .074, mz + .080), (mx - R - .012, ym - L / 2 - .036, mz + .100), (bx + .012, ym - L * .44, bz + .092), (bx - .060, ym - L * .40, bz + .092)], .0065)
    return q


def strap(mx, mz, ym, R, L, bx, bz):
    """The braid that earths the motor on the frame."""
    e = V3(mx - R * .70, ym - L * .30 - .046, mz - R * .72)
    return G.braid(e, (bx - .004, ym - L * .30 - .10, bz - .048), .040, across=(0, 1, 0)) + M.bolt(tuple(e + V3(-.006, 0, -.004)), (-.6, 0, -.8), .010, "brass")


def brake(X, r, yy, D, bx, bz, top, trailer=False, high=.070):
    """The front axle's caliper at the disc in ``yy``: its bracket on the cross beam, the hose to it."""
    rp, w = D / 2 - .048, .110
    reach = D / 2 + .105
    q = G.lay(G.caliper(rp, w, reach), (X, yy, r))
    q += G.caliper_seat(bx - .010, X - reach + .012, r, yy, bz - high, bz + high)
    p, e = V3(X, yy, r) + G.caliper_port(rp, w, reach), .115 if yy > -.5 else -.010                       # beside the roll bar's seat
    q += G.cable([p, p + V3(-.002, .030, .004), p + V3(-.060, .038, .070), (bx + .045, yy + e, bz + .100), (bx - .055, yy + e + .015, bz + .098)], .010, ("hose", "hose"))
    return q


def services(s, X, r, y, w1, lo, top):
    """What passes from the car to the bogie on each side: a bracket under the floor, two air hoses and a cable in a bow to the tee on the beam; the shut-off lever."""
    x, o = -.36, w1 + .050
    s.both(rbox("CABLE BRACKET", "galv", (.18, .006, .075), (x - .02, o + .020, top + .010), .002, 1), rbox("CABLE BRACKET", "galv", (.18, .050, .006), (x - .02, o + .045, top + .046), .002, 1))
    for k, rr in ((-.055, .013), (0, .013), (.050, .008)):
        s.both(G.cable([(x - .02 + k, o + .016, top + .004), (x - .02 + k, o - .010, top - .004), (x - .03 + k, o - .012, top - .10), (x - .07 + k, o + .020, top - .23), (x - .10 + k, o + .012, top - .34), (x - .06 + k, w1 + .024, .418 + abs(k) * .3), (x - .06 + k, w1 - .012, .420 + abs(k) * .3)], rr, ("hose", "hose") if rr > .01 else ("gland", "gland")))
    s.both(rbox("BRAKE VALVE", "alu", (.075, .040, .060), (-.350, w1 + .004, .425), .006, 1), tube("BRAKE VALVE", "zinc", [(-.350, w1 + .02, .425), (-.350, w1 + .034, .425)], .014, 12), rbox("BRAKE LEVER", "tap_yellow", (.018, .008, .110), (-.350, w1 + .036, .385), .003, 1))


def shoe_gear(s, X, r, o, out, zh, w1, top, up, beam=(.235, .355)):
    """The third rail's shoe: a beam that insulates on two holders from the axle boxes, an arm on a pin that a spring presses down, the shoe with its worn face, its lead in a loop to the fuse box,
    from there up to a bracket under the car at y = ``up``: inside its sole bar also when the bogie stands turned."""
    z0, z1 = beam
    L = X - .20
    s.both(M.slab("SHOE BEAM", "blackpaint", rounded([(-L, z0), (L, z0), (L, z1), (-L, z1)], .018, 4), SIDE, o - .034, o + .034, .006, seg=2))
    for k in (1, -1):
        x = k * (L - .075)
        s.both(M.slab("SHOE BEAM HOLDER", B, rounded([(x - .055, z0 + .012), (x + .055, z0 + .012), (x + .055, z1 - .008), (x - .055, z1 - .008)], .008, 2), SIDE, o - .046, o - .034, .003, seg=1),
               M.slab("SHOE BEAM HOLDER", "castiron", [(k * (L - .115), zh - .150), (k * (L - .020), zh - .150), (k * (X - .150), zh - .100), (k * (X - .150), zh - .030), (k * (L - .115), zh - .060)][::k], SIDE, w1 - .020, w1 - .006, .003, seg=1),
               rbox("SHOE BEAM HOLDER", "castiron", (.095, o - .040 - w1 + .020, .014), (x + k * .007, (o - .040 + w1 - .020) / 2, z1 - .015), .003, 1), *(p for a in (.034, -.034) for b in (z0 + .034, z1 - .032) for p in M.bolt((x + a, o + .034, b), (0, 1, 0), .013)))
    F, hinge = o + .060, V3(0, o + .072, z0 + .062)
    s.both(M.slab("SHOE HOLDER", "castiron", rounded([(-.125, z0 - .014), (.125, z0 - .014), (.125, z1 + .014), (-.125, z1 + .014)], .012, 3), SIDE, o + .034, F - .010, .004, seg=1), *(p for a in (.095, -.095) for b in (z0 + .016, z1 - .012) for p in M.bolt((a, F - .010, b), (0, 1, 0), .014)))
    for a in (.074, -.074):
        s.both(G.eye_plate(hinge, (a, F - .012, z0 + .020), (a, F - .012, z1 - .010), .024, (1, 0, 0), a, .012, name="SHOE LUG", mat="castiron"))
    s.both(G.stud(hinge, (1, 0, 0), .011, .176, "worn"))
    # the arm: two links with a cross piece; its hinge, the shoe's foot
    a0, a1 = (hinge[1], hinge[2]), (out - .060, .172)
    for a in (.050, -.050):
        s.both(M.slab("SHOE ARM", "castiron", G.outline_of((*a0, .021), (*a1, .017)), FRONT, a - .009, a + .009, .004, seg=1))
    m = ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2)
    s.both(rbox("SHOE ARM", "castiron", (.100, .024, .022), (0, *m), .004, 1))
    s.both(M.slab("SHOE", "castiron", rounded([(-.110, .150), (.110, .150), (.070, .186), (-.070, .186)], .010, 3), SIDE, out - .092, out - .028, .005, seg=1),
           M.slab("SHOE FACE", "tread", rounded([(-.148, .160), (-.105, .124), (.105, .124), (.148, .160), (.142, .164), (.110, .152), (-.110, .152), (-.142, .164)], .006, 2), SIDE, out - .100, out - .012, .003, seg=1),
           *G.stud((0, out - .060, .172), (1, 0, 0), .009, .124), *(p for a in (.085, -.085) for p in M.bolt((a, out - .060, .157), (0, 0, 1), .009, washer=False)))
    k0, k1 = V3(0, o + .064, z1 + .046), V3(0, m[0] + .010, m[1] + .016)             # the spring that presses it down, in its boot
    t = (k1 - k0) / np.linalg.norm(k1 - k0)
    n = 5
    prof = [(0, 0)] + [q for i in range(n) for q in ((.019, (i + .15) / n), (.027, (i + .5) / n), (.019, (i + .85) / n))] + [(0, 1.0)]
    H = np.linalg.norm(k1 - k0)
    s.both(M.turned("SHOE SPRING", "rubber", [(a, b * H) for a, b in prof], 22).moved(G.along(t), k0), rbox("SHOE SPRING SEAT", "castiron", (.075, .060, .016), (0, o + .056, z1 + .052), .004, 1), rbox("SHOE SPRING SEAT", "castiron", (.075, .014, .062), (0, o + .041, z1 + .028), .003, 1))
    # fuse box on the beam, the lead between them, on to the car
    fx = .41
    s.both(rbox("FUSE BOX", "blackpaint", (.230, .100, .135), (fx, o + .085, .300), .012, 2), rbox("FUSE BOX LID", "greypaint", (.214, .010, .119), (fx, o + .139, .300), .004, 1), *(p for a in (.095, -.095) for b in (.050, -.050) for p in M.bolt((fx + a, o + .143, .300 + b), (0, 1, 0), .007, washer=False)),
           [M.laid(p, M.against((fx, o + .1445, .302), (0, 1, 0))) for p in M.sticker("warn", .055)])
    s.both(G.cable([(.066, m[0], m[1] + .010), (.110, m[0] + .010, m[1] + .030), (.185, o + .150, .235), (.250, o + .110, .270), (.296, o + .088, .300)], .017, ("lug", "gland")))
    b = V3(fx + .030, up, top + .004)
    s.both(rbox("CABLE BRACKET", "galv", (.10, .080, .006), (b[0], b[1] - .010, top + .046), .002, 1), rbox("CABLE BRACKET", "galv", (.10, .006, .085), (b[0], b[1] - .046, top + .004), .002, 1),
           G.cable([(fx + .06, o + .085, .366), (fx + .062, o + .088, .41), (fx + .13, o + .080, .52), (fx + .17, (o + up) / 2 + .03, .66), (fx + .10, up - .005, top - .05), (b[0], up - .012, top - .002), (b[0], up - .012, top + .030)] if top > .6 else
                   [(fx + .06, o + .085, .366), (fx + .062, o + .078, .388), (fx + .075, (o + up) / 2 + .030, .396), (fx + .060, up + .012, .402), (fx + .040, up - .010, .425), (b[0], up - .012, top - .010), (b[0], up - .012, top + .030)], .017, ("gland", None), ((5, (0, 1, 0)),)))


# --------------------------------------------------------------------------------------------- the low ones
def horn(X, r, mid, foot=.050, roof=.135, crown=.180, legs=(.249, .201), n=6):
    """A side beam's outline that takes each axle box between two horns: ``mid`` = its middle part from the pivot on ((x, z) below …, (x, z) above …); ``legs`` = the slot's half width below and above."""
    b, t = legs
    low, high = mid
    z0 = r - .100
    half = [*low, (X - b - foot, z0), (X - b, z0), (X - t, r + roof), (X + t, r + roof), (X + b, z0), (X + b + foot, z0), (X + t + foot * 1.3, r + crown), (X - t - foot * 1.3, r + crown), *high]
    r_ = [.10] * len(low) + [.012, .008, .025, .025, .008, .012, .05, .05] + [.10] * len(high)
    full = [*half, *((-a, c) for a, c in half[::-1])]
    return rounded(full, [*r_, *r_[::-1]], n)


def box_in_rubber(X, r, y, h, out_, cover=.80, driven=False, brush=False):
    """A quarter: an axle box between two leaning packs of rubber and steel in the horns, a strap below that keeps it in, a cover (``out_`` = its outer face) or, where the axle goes on, a ring."""
    q = []
    body = [(X - .160, r - .085), (X + .160, r - .085), (X + .112, r + .115), (X - .112, r + .115)]
    q.append(M.slab("AXLE BOX", "castiron", rounded(body, .012, 3), SIDE, y - h, y + h, .008, seg=2))
    q += G.chevron(X, y - h, y + h, r, 1) + G.chevron(X, y - h, y + h, r, -1)
    q += [M.slab("BOX KEEPER", B, rounded([(X - .292, r - .118), (X + .292, r - .118), (X + .292, r - .102), (X - .292, r - .102)], .003, 1), SIDE, y - h + .006, y + h - .006, .002, seg=1),
          *(p for k in (1, -1) for p in M.bolt((X + k * .274, y, r - .118), (0, 0, -1), .015)), rbox("RUBBER STOP", "rubber", (.10, h * 1.3, .016), (X, y, r + .122), .004, 1)]
    if driven:
        q += [M._revolved("BEARING COVER", "castiron", [(.074, y + h - .004), (.118, y + h - .004), (.118, y + h + .008), (.112, y + h + .011), (.080, y + h + .012), (.074, y + h + .010)], 40).moved(t=(X, 0, r))]
    elif brush:
        q += G.lay(G.axle_cover(out_, cover), (X, 0, r)) + G.lay(G.brush_holder(out_, cover), (X, 0, r))
    else:
        q += G.lay(G.axle_cover(out_, cover), (X, 0, r)) + G.lay(G.sensor(out_, cover), (X, 0, r))
    q += [M._revolved("BEARING COVER", "castiron", [(.074, y - h + .004), (.074, y - h - .010), (.080, y - h - .012), (.108, y - h - .010), (.112, y - h - .007), (.112, y - h + .004)], 40).moved(t=(X, 0, r))]
    return q


def box_on_coil(X, r, y, h, roof):
    """A quarter of the old tram's: the box slides between the horns, a coil on it carries the frame."""
    q = [M.slab("AXLE BOX", "castiron", rounded([(X - .128, r - .095), (X + .128, r - .095), (X + .128, r + .040), (X + .090, r + .095), (X - .090, r + .095), (X - .128, r + .040)], .012, 3), SIDE, y - h - .010, y + h + .010, .008, seg=2)]
    q += [rbox("BOX GUIDE", "worn", (.008, 2 * h + .02, .16), (X + k * .133, y, r - .020), .001, 1) for k in (1, -1)]
    q += G.coil("AXLE SPRING", (X, y), .070, .0125, r + .110, r + roof - .004, 3.4)
    q += [M.slab("BOX KEEPER", B, rounded([(X - .185, r - .118), (X + .185, r - .118), (X + .185, r - .102), (X - .185, r - .102)], .003, 1), SIDE, y - h + .006, y + h - .006, .002, seg=1), *(p for k in (1, -1) for p in M.bolt((X + k * .162, y, r - .118), (0, 0, -1), .013))]
    for k in (1, -1):
        w = y + k * (h + .010)
        a = [(.074, w - k * .004), (.112, w - k * .004), (.112, w + k * .008), (.106, w + k * .012), (.080, w + k * .014), (.074, w + k * .012)]
        q += [M._revolved("BEARING COVER", "castiron", a, 40).moved(t=(X, 0, r)), *G.lay(M.around(G.lay(M.bolt((0, 0, 0), (0, k, 0), .010, washer=False), (.098, w + k * .012, 0)), 6), (X, 0, r))]
    q += [tube("GREASE NIPPLE", "brass", [(X + .100, y + h + .008, r + .055), (X + .100, y + h + .024, r + .055)], .006, 8)]
    return q


def beam_line(half, z0, z1, rail=None, over=0.0, dip=None, end=None):
    """The outline of a box beam across. Where the magnet brake lies under it (``rail`` = from … to) it goes over it at the height ``over``; ``end`` = (from, height) its ends reach deeper again."""
    low = [(half, z0 if not end else end[1])]
    if rail:
        low = ([(half, end[1]), (end[0], end[1]), (end[0] - .010, over)] if end else [(half, over)]) + [(rail[0], over), (rail[0] - .030, z0)]
    high = [(half, z1)] if not dip else [(half, dip[1]), (dip[0] + .045, dip[1]), (dip[0], z1)]
    o = [*((-a, b) for a, b in low), *low[::-1], *high, *((-a, b) for a, b in high[::-1])]
    return o


def cross_beam(x, half, wide, z0, z1, **kw):
    """The beam of that outline (``beam_line``) at x."""
    return G.web(rounded(beam_line(half, z0, z1, **kw), .012, 3), x - wide, x + wide, lip=.012, inset=.014, name="BOGIE MIDDLE", frame=FRONT)


def flat_frame(s, outline, y, h, holes=()):
    s.both(G.web(outline, y - h, y + h, lip=.012, inset=.013, holes=holes))


BEARER = .098                                                                # from the springs up to the low floor


def small(v, old, shoes=False):
    """Between small wheels under a low floor: a flat frame outside the wheels, rubber springs at the axles – or, the old tram's, a frame inside them with coils and iron blocks on the treads."""
    s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y, h, rail = (.955 if not old else .515) + g, .060 if not old else .055, .7175 + g
    m = OLD if old else SMALL
    drive_ = v.motor == "yes"
    end = X + (.299 if not old else .190)
    for k in (1, -1):
        s.boxes.append(((2 * end, .2, r), (0, k * y, .5 * r + .12)))
    z0, z1 = r - .130, r + .060
    if old:
        roof, xb, wb = .250, .200, .070
        flat_frame(s, horn(X, r, ([(X * .52, z0)], [(X * .50, z1)]), .046, roof, roof + .062, (.139, .139)), y, h)
        s.put(G.four(box_on_coil(X, r, y, h, roof)))
        zb0, zb1 = r - .160, r - .030
        for x in (xb, -xb):
            s.put(cross_beam(x, y - h + .008, wb, zb0, zb1))
    else:
        xb, wb = .250, .070
        flat_frame(s, horn(X, r, ([(X * .50, z0)], [(X * .48, z1)])), y, h, [M.rect(k * .50 - .05, r - .085, k * .50 + .05, r - .02, .025, 4) for k in (1, -1)])
        for k in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = box_in_rubber(X, r, y, h, y + h + .006, brush=k == (1, -1))
            s.put(G.lay(q, R=np.diag([k[0], k[1], 1.0])))
        zb0, zb1 = r - .160, r - .030
        for x in (xb, -xb):
            s.put(cross_beam(x, y - h + .008, wb, zb0, zb1, rail=(.640 + g, .80 + g), over=.232))
    # ---- the pivot, its rods, the springs under the car on their seats
    zp = zb0 + .070
    x1, zr = traction(s, .150, zp, .285, .055, top - .004, r=.022)
    for k in (1, -1):
        s.put(G.clevis((k * x1, k * .150, zr), (k * (x1 - .040), k * .150, zb0 + .004), (k * min(x1 + .036, xb + wb - .004), k * .150, zb0 + .004), .034, (0, 1, 0), .064, .013, "TRACTION LUG"))
    R = .175 if old else .160                                                                                             # (its plate stays inside the car's sole bar)
    s.both(revolve("SPRING SEAT", B, [(0, z1 - .012), (R * 1.24, z1 - .012), (R * 1.24, z1 + .002), (0, z1 + .002)], 40, "z").moved(t=(0, y, 0)), G.lay(G.layer_spring(R, z1 + .002, top, 4 if not old else 6), (0, y, 0)),
           *(M.slab("SEAT RIB", B, [(y + k * (h - .012), z0 + .030), (y + k * (h - .012), z1 - .008), (y + k * R * 1.16, z1 - .008), (y + k * R * 1.16, z1 - .026)], FRONT, a - .005, a + .005, .002, seg=1) for k in (1, -1) for a in (-.075, .075)),
           G.bead([(R * 1.0, y + h + .001, z1 - .014), (-R * 1.0, y + h + .001, z1 - .014)]))
    if not old:                                                              # the car's own beam that stands on the two springs
        s.put(G.web(rounded([(-1.12, top + .001), (1.12, top + .001), (1.12, top + BEARER), (-1.12, top + BEARER)], .006, 1), -.13, .13, name="CAR BEARER", frame=FRONT, bead_on=()))
    # ---- upright dampers, small stops
    dx, dy = -.450 if old else .345, y + h + .034
    s.both(G.damper("LIFT DAMPER", (dx, dy, z0 + .050), (dx, dy, top - .030), .027, wide=.036), rbox("DAMPER LUG", B, (.050, .024, .060), (dx, y + h + .002, z0 + .050), .004, 1), M.slab("DAMPER LUG", "chassis", G.outline_of((dx, top - .030, .026), (dx, top - .008, .030)), SIDE, dy - .028, dy - .019, .002, seg=1),
           rbox("DAMPER LUG", "chassis", (.110, .070, .010), (dx, dy, top - .001), .002, 1))
    # ---- the magnet brakes, hung from shelves at the cross beams
    mm, hx = X - math.sqrt((r + .028) ** 2 - (r - .19) ** 2) - .035, xb + wb + (.080 if not old else .015)
    seat = .312
    s.both(G.lay(magnet_set(mm, hx, seat, xb, .232, rail, y - h if not old else y + h, old), (0, 0, 0)))
    # ---- sand, guard, pipes
    c = lambda z: X + math.sqrt((r + .028) ** 2 - (r - z) ** 2)                                                           # noqa: E731
    if not old:
        q = G.sand_nozzle([(X + .285, y - h - .004, r + .060), (X + .330, y - h - .020, r + .030), (min(X + .400, v.gear_half - .03), .866 + g, r - .060), (c(.16) + .050, .858 + g, .16), (c(.10) + .045, .800 + g, .100), (c(.06) + .040, .7475 + g, .060)], 3, (X + .290, y - h + .006, r - .040), .0145)
    else:
        q = G.sand_nozzle([(X + .150, y + h + .004, r + .200), (X + .200, y + h + .020, r + .175), (X + .235, .636 + g, r + .070), (X + .300, .640 + g, r - .060), (c(.10) + .050, .700 + g, .110), (c(.06) + .040, .7475 + g, .060)], 3, (X + .186, y + h - .006, r + .02), .0145)
    s.put(G.four(q))
    pipes(s, .345 if not old else .300, z0 + .045, X - .330 if not old else X - .300, z0 + .055, y - h + .013, .007)
    s.both(G.plate_sign((X * .44, y + h - .012, r + .010), (0, 1, 0), (.11, .060), "BG 7" if not old else "D 2"))
    # ---- what drives and brakes it
    bz = (zb0 + zb1) / 2
    if drive_:
        s.put(G.half_turned(drive(X, r, xb + wb, bz, m, (.158, .540) if not old else (.160, .470), (.178, .092), top, y_brace=0, flat=not old, foot=.058)))
    if not drive_ or not old:
        for yy in (m["disc"],) if drive_ else (.42, -.42) if not old else (.23, -.23):
            D = m["D"] if not old else 2 * r * .72
            s.put(G.half_turned(brake(X, r, yy, D, xb + wb, bz, top, high=.056)))
    else:
        t = V3(X - r - .062, rail + .030, r + .150)
        s.put(G.four([*G.tread_brake(X, r, .7475 + g, (t[0] + .004, t[2])), M.slab("BLOCK BRACKET", B, [(y + h - .010, t[2] - .020), (.7475 + g - .042, t[2] - .020), (.7475 + g + .046, t[2] - .012), (.7475 + g + .046, t[2] + .030), (y + h - .010, t[2] + .060)], FRONT, t[0] - .030, t[0] - .016, .003, seg=1),
                      M.slab("BLOCK BRACKET", B, G.outline_of((t[0] + .004, t[2], .020), (t[0] - .020, t[2] + .010, .018)), SIDE, .7475 + g - .012, .7475 + g + .012, .003, seg=1),
                      M.turned("BRAKE CYLINDER", "chassis", [(0, 0), (.044, 0), (.050, .006), (.050, .070), (.044, .076), (.018, .078), (.018, .110), (0, .110)], 32).moved(G.TO_X, (X - r - .185, .7475 + g, r)), rbox("CYLINDER BRACKET", B, (.014, .7475 + g - y - h + .062, .110), (X - r - .190, (.7475 + g + .052 + y + h - .010) / 2, r + .010), .003, 1),
                      *G.cable([(X - r - .150, .7475 + g + .050, r + .004), (X - r - .150, .7475 + g + .085, r + .030), (X - r - .20, .7475 + g + .060, r + .100), (X - r - .24, y + h + .03, r + .070), (X - r - .24, y + h - .014, r + .020)], .009, ("hose", "hose"))]))
    if not old:
        services_low(s, y, h, top - .047, r)
        if shoes:
            shoe_gear(s, X, r, y + .175, 1.30 + g, r + .10, y + h + .0205, top - .080, 1.065 + g)
    else:
        services_mid(s, y - h, top - .022, r)
    return s.ready()


def magnet_set(m, hx, seat, xb, over, rail, face, old, low=.098, high=.186):
    """The magnet over the left rail with the shelves its springs stand on, a link each way that takes its drag, its cable."""
    q = G.lay(G.magnet(m, low, high, (hx, seat)), (0, rail, 0))
    a, b = sorted((face, rail - .050 if old else rail - .055))
    a, b = (a - .010, rail + .052) if old else (rail - .052, face + .010)
    for k in (1, -1):
        x = k * hx
        q += [M.slab("MAGNET SHELF", B, [(x - .045, a), (x + .045, a), (x + .045, b), (x - .045, b)], TOP, seat + .001, seat + .013, .003, holes=[circle(x, rail, .0145, 16)], seg=1)]
        e = b if not old else a
        s_ = -1 if not old else 1
        for d in (.038, -.038):
            q.append(M.slab("SHELF RIB", B, [(e, seat + .010), (e + s_ * .110, seat + .010), (e, seat + .060 if not old else seat - .070)], FRONT, x + d - .004, x + d + .004, .001, seg=1))
    if not old:                                                              # a link takes the drag to a lug under the cross beam
        z, yy = (low + high) / 2 + .006, rail - .080
        x1 = xb - .020
        q += [rbox("MAGNET LUG", "blackpaint", (.056, .012, .052), (.030, rail - .052, z), .003, 1), *G.link("MAGNET LINK", (.030, yy, z), (x1, yy, z), .010, .021, .034, reach=.052), *G.clevis((x1, yy, z), (x1 - .036, yy, over + .004), (x1 + .036, yy, over + .004), .020, (0, 1, 0), .040, .008, "MAGNET LUG")]
    return q


def services_mid(s, f, top, r):
    """The old tram's: the frame lies between the wheels, so the hoses come down near the pivot, where the car hardly moves, to a tee on the beam's inner face ``f``."""
    s.both(rbox("CABLE BRACKET", "galv", (.15, .006, .060), (0, .262, top - .016), .002, 1), rbox("CABLE BRACKET", "galv", (.15, .044, .006), (0, .243, top + .014), .002, 1), rbox("BRAKE VALVE", "alu", (.130, .034, .045), (0, f - .006, r - .040), .005, 1),
           rbox("BRAKE LEVER", "tap_yellow", (.014, .006, .070), (.045, f - .026, r - .055), .002, 1))
    for k, rr in ((-.045, .011), (0, .011), (.045, .007)):
        s.both(G.cable([(k, .266, top - .018), (k, .248, top - .026), (k, .238, top - .11), (k, .252, r + .070), (k, .330, r - .020), (k, f - .060, r - .050), (k, f - .014, r - .040)], rr, ("hose", "hose") if rr > .01 else ("gland", "gland")))


def services_low(s, y, h, top, r, x=.62, side=1):
    """What passes from the car: a bracket under the floor, two hoses and a cable in a bow down to the tee on the beam."""
    f = y + h
    s.both(rbox("CABLE BRACKET", "galv", (.15, .006, .060), (-x, f + .050, top - .016), .002, 1), rbox("CABLE BRACKET", "galv", (.15, .034, .006), (-x, f + .064, top + .014), .002, 1), rbox("BRAKE VALVE", "alu", (.140, .034, .045), (-x + .13, f + .006, r - .040), .005, 1),
           rbox("BRAKE LEVER", "tap_yellow", (.014, .006, .080), (-x + .165, f + .026, r - .060), .002, 1))
    for k, rr in ((-.045, .011), (0, .011), (.045, .007)):
        s.both(G.cable([(-x + k, f + .046, top - .018), (-x + k, f + .024, top - .022), (-x + k - .02, f + .028, top - .10), (-x + k + .03, f + .046, r - .030), (-x + .13 + k, f + .050, r - .090), (-x + .13 + k, f + .012, r - .068)], rr, ("hose", "hose") if rr > .01 else ("gland", "gland")))


def tram(v):
    """A tram whose aisle lies between its wheels: no axle but stubs, a low bridge from side to side; along each side, outside, one motor that drives the wheel before and the wheel behind it."""
    s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y, h, rail = .915 + g, .055, .7175 + g
    drive_ = v.motor == "yes"
    for k in (1, -1):
        s.boxes.append(((2 * (X + .24), .2, r), (0, k * .955, .5 * r + .12)))
    z0, z1 = .115, .215
    flat_frame(s, horn(X, r, ([(.545, z0), (.590, .185)], [(.600, .415), (.560, z1)]), .048), y, h)
    for k in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        q = box_in_rubber(X, r, y, h, y + h + .004, cover=.80, driven=True)
        s.put(G.lay(q, R=np.diag([k[0], k[1], 1.0])))
    # ---- two cross beams: low under the aisle, over the magnets, down to the side beams; the springs stand on them beside the wheels
    xb, over = .416, .245
    for x in (xb, -xb):
        s.put(cross_beam(x, y - h + .008, .070, .140, .270, rail=(.655 + g, .790 + g), over=over, dip=(.632, .360), end=(.800 + g, .118)))
    sx, sy = .400, .775 + g
    for x in (sx, -sx):
        s.both(G.lay(G.layer_spring(.098, .360, top, 7), (x, sy, 0)), revolve("SPRING PAD", "chassis", [(0, top - .001), (.085, top - .001), (.085, top + .104), (0, top + .104)], 28, "z").moved(t=(x, sy, 0)))
    # ---- the bridges between the stubs, each held lengthwise by two rods
    for x in (X, -X):
        s.put(M.slab("AXLE BRIDGE", B, rounded([(-.665, .112), (.665, .112), (.665, .200), (.600, .200), (.565, .168), (-.565, .168), (-.600, .200), (-.665, .200)], .014, 3), FRONT, x - .062, x + .062, .010, seg=2))
        s.both(M.slab("BRIDGE CHEEK", B, rounded([(x - .062, .196), (x + .062, .196), (x + .085, r), (x + .060, r + .072), (x - .060, r + .072), (x - .085, r)], [.004, .004, .05, .05, .05, .05], 5), SIDE, .612 + g, .654 + g, .008, seg=2),
               G.lay(M.around(G.bolt_at(.064, -1, 0), 6), (x, .613 + g, r)), M.turned("BRIDGE CAP", "castiron", [(0, 0), (.050, 0), (.053, -.002), (.053, -.007), (.047, -.010), (0, -.010)], 30).moved(t=(x, .613 + g, r)),
               *(M.bolt((x + a, .633 + g, .112), (0, 0, -1), .014) for a in (.040, -.040)), *(G.bead([(x - .060, w, .200), (x + .060, w, .200)]) for w in (.613 + g, .653 + g)))
        k = 1 if x > 0 else -1
        a, b = V3(x - k * .102, .420, .150), V3(k * (xb + .110), .420, .190)
        s.both(G.link("BRIDGE ROD", a, b, .013, .026, .036, reach=.060), G.clevis(a, a + V3(k * .044, 0, -.030), a + V3(k * .044, 0, .012), .024, (0, 1, 0), .044, .010, "BRIDGE LUG"), G.clevis(b, (k * (xb + .068), .420, .160), (k * (xb + .068), .420, .235), .024, (0, 1, 0), .044, .010, "BRIDGE LUG"))
    # ---- the rod that pulls the car, from the front cross beam to a bracket under its floor
    a, b = V3(xb - .115, 0, .205), V3(-.190, 0, .205)
    s.put(G.link("TRACTION ROD", a, b, .024, .032, .056, reach=.100), G.clevis(a, (xb - .068, 0, .165), (xb - .068, 0, .245), .032, (0, 1, 0), .066, .014, "TRACTION LUG"), G.clevis(b, (-.250, 0, .292), (-.130, 0, .292), .032, (0, 1, 0), .066, .014, "CAR BRACKET", "chassis"), rbox("CAR BRACKET", "chassis", (.15, .16, .055), (-.190, 0, .3325), .004, 1),
          rbox("CAR BRACKET", "chassis", (.17, .20, .014), (-.190, 0, .299), .003, 1), *(M.bolt((-.190 + k * .066, j * .078, .292), (0, 0, -1), .013) for k in (1, -1) for j in (1, -1)))
    # ---- dampers between car and frame, the magnets
    s.both(G.damper("LIFT DAMPER", (0, sy + .035, .262), (0, sy + .035, top - .032), .028, wide=.036), G.clevis((0, sy + .035, .262), (-.045, sy + .035, z1 - .006), (.045, sy + .035, z1 - .006), .026, (0, 1, 0), .046, .010, "DAMPER LUG"),
           rbox("DAMPER LUG", B, (.10, .075, .012), (0, sy + .062, z1 - .004), .002, 1), rbox("DAMPER LUG", "chassis", (.110, .070, .010), (0, sy + .035, top - .001), .002, 1), M.slab("DAMPER LUG", "chassis", G.outline_of((0, top - .032, .026), (0, top - .010, .030)), SIDE, sy + .057, sy + .067, .002, seg=1))
    mm = X - math.sqrt((r + .028) ** 2 - (r - .19) ** 2) - .030
    q = G.lay(G.magnet(mm, .098, .188, (.275, .300)), (0, rail, 0))
    for k in (1, -1):
        q += [M.slab("MAGNET SHELF", B, [(k * .238, rail - .046), (k * .350, rail - .046), (k * .350, rail + .046), (k * .238, rail + .046)][::k], TOP, .301, .313, .003, holes=[circle(k * .275, rail, .0145, 16)], seg=1),
              *(M.slab("SHELF RIB", B, [(k * .349, .312), (k * .349, .260), (k * .335, .260), (k * .330, .302), (k * .255, .302), (k * .255, .312)][::k], SIDE, rail + j * .041 - .003, rail + j * .041 + .003, 0) for j in (1, -1))]
    z, yy = .152, rail - .080
    q += [rbox("MAGNET LUG", "blackpaint", (.056, .012, .052), (.130, rail - .052, z), .003, 1), *G.link("MAGNET LINK", (.130, yy, z), (.310, yy, z), .010, .021, .034, reach=.052), *G.clevis((.310, yy, z), (.350, yy, z + .100), (.350, yy, z + .160), .020, (0, 1, 0), .040, .008, "MAGNET LUG")]
    q += G.cable([(.06, rail + .054, .158), (.062, rail + .080, .175), (.03, rail + .098, .200), (-.10, y - h - .010, .185), (-.24, y - h - .010, .170), (-.30, y - h + .010, .170)], .008, ("gland", "gland"), ((4, (0, -1, 0)),))
    s.both(q)
    # ---- before the wheel: guard, sand
    c = lambda z: X + math.sqrt((r + .028) ** 2 - (r - z) ** 2)                                                           # noqa: E731
    s.put(G.four(G.sand_nozzle([(X + .240, y - h - .004, r + .120), (X + .272, y - h - .016, r + .080), (X + .290, .838 + g, r - .030), (c(.16) + .030, .838 + g, .165), (c(.10) + .040, .795 + g, .100), (c(.06) + .036, .7475 + g, .060)], 3, (X + .262, y - h + .006, r - .060), .0125)))
    for a0, a1 in ((32, 57), (123, 158)):                                    # guards over the wheel, below the seat over it, on a stay from the frame each
        q = [*M.arc(X, r, r + .036, a0, a1, 12), *M.arc(X, r, r + .045, a1, a0, 12)]
        t = math.radians((a0 + a1) / 2)
        cx, cz = X + (r + .040) * math.cos(t), r + (r + .040) * math.sin(t)
        s.put(G.four([M.slab("WHEEL GUARD", "blackpaint", q, SIDE, rail - .060, rail + .100, .002, seg=1), rbox("GUARD STAY", B, (.030, .070, .006), (cx, y - h - .014, cz + .007), .001, 1), rbox("GUARD STAY", B, (.030, .006, .090), (cx, y - h + .000, cz - .034), .001, 1)]))
    s.both(G.plate_sign((-.10, y + h - .013, .166), (0, 1, 0), (.10, .050), "BG 3"))
    if drive_:
        s.put(G.half_turned(long_drive(X, r, y, h, g, top)))
    else:
        for k in (1, -1):
            s.both([p.moved(np.diag([k, 1.0, 1.0])) for p in stub_brake(X, r, y, h, LOW_DISC + g, top)])
    return s.ready()


def long_drive(X, r, y, h, g, top):
    """The left side: the motor in its cradle, at each end a toothed coupling and a case with a bevel gear round the stub; a disc on the shaft with its own small brake; leads, box, torque arms."""
    my, mz, R, L = 1.030 + g, .360, .1225, .650
    y0, y1 = .992 + g, 1.128 + g
    q = [p.moved(G.TO_X, (0, my, mz)) for p in G.motor(L, R, "round", shafts=(1, -1))]
    for x in (.215, -.215):                                                  # cradle: two saddles on the side beam, a strap over the motor
        q += [M.slab("MOTOR CRADLE", B, [*[(my + a, mz + b) for a, b in M.arc(0, 0, R + .003, 200, 340, 16)], (my + R + .010, .200), (y + .030, .200), (y - h + .012, .200)][::-1], FRONT, x - .026, x + .026, .003, seg=1),
              M.slab("MOTOR STRAP", "galv", [(my + a, mz + b) for a, b in (*M.arc(0, 0, R + .002, -8, 188, 24), *M.arc(0, 0, R + .007, 188, -8, 24))], FRONT, x - .020, x + .020, 0), rbox("CRADLE FOOT", B, (.090, .200, .014), (x, y + .055, .2085), .003, 1),
              *(p for j in (1, -1) for p in M.bolt((x + j * .036, y + .115, .2155), (0, 0, 1), .013)), *(p for j in (1, -1) for p in M.bolt((x, my + j * (R + .010), mz - .010), (0, 0, -1), .010))]
        q += [rbox("STRAP LUG", "galv", (.034, .022, .012), (x, my + j * (R + .012), mz - .012), .002, 1) for j in (1, -1)]
    for k in (1, -1):
        D = np.diag([k, 1.0, 1.0])
        e = [p.moved(G.TO_X, (0, my, mz)) for p in G.coupling(.366, .462, .062, .024)]
        e += [tube("MOTOR SHAFT", "worn", [(.340, my, mz), (.600, my, mz)], .024, 20)]
        # the case: round the stub, a neck for the shaft with its bearing's flange
        in_ = (X - .205, mz - .010, .108)
        e += G.gear_case((X, r, .175), in_, y0, y1, .098, .030, side=True)
        n0, n1 = X - .330, X - .235
        e += [M.turned("GEAR NECK", "castiron", [(.026, n0), (.070, n0), (.078, n0 + .008), (.078, n0 + .026), (.060, n0 + .034), (.066, n1), (.026, n1)], 36).moved(G.TO_X, (0, my, mz)), *(p.moved(G.TO_X, (0, my, mz)) for p in G.lay(M.around(G.bolt_at(.064, -1, 0), 8), (0, n0, 0)))]
        # the torque arm: from the case down to the side beam
        px, pz = X - .285, .262
        e += [M.slab("TORQUE LUG", "castiron", G.outline_of((px - .012, pz, .024), (X - .215, .290, .050)), SIDE, y1 - .052 + j * .026 - .007, y1 - .052 + j * .026 + .007, .003, seg=1) for j in (1, -1)]
        e += G.link("TORQUE ARM", (px - .012, y1 - .052, pz), (px - .012 - .105, y1 - .052, .176), .012, .022, .032, reach=.076) + G.clevis((px - .117, y1 - .052, .176), (px - .160, y1 - .052, .132), (px - .080, y1 - .052, .132), .022, (0, 1, 0), .038, .010, "TORQUE BRACKET")
        e += [M.slab("TORQUE BRACKET", B, [(y + h - .012, .118), (y1 - .015, .118), (y1 - .015, .134), (y + h - .012, .134)], FRONT, px - .165, px - .072, .003, seg=1)]
        if k > 0:                                                            # the brake on the motor's shaft
            e += [M._revolved("SHAFT DISC", "discrust", [(.026, -.009), (.030, -.012), (.1205, -.009), (.1225, -.007), (.1225, .007), (.1205, .009), (.030, .012), (.026, .009)][::1], 60).moved(G.TO_X, (.500, my, mz)),
                  M._revolved("SHAFT DISC HUB", "castiron", [(.024, -.022), (.044, -.022), (.044, .022), (.024, .022)], 30).moved(G.TO_X, (.500, my, mz))]
            for j in (1, -1):
                e += [rbox("BRAKE PAD", "dark", (.014, .090, .040), (.500 + j * .0165, my, mz + .096), .002, 1), rbox("SHAFT BRAKE", "chassis", (.034, .110, .056), (.500 + j * .040, my, mz + .098), .008, 2)]
            e += [rbox("SHAFT BRAKE", "chassis", (.112, .090, .030), (.500, my, mz + .1430), .008, 2), M.turned("SHAFT BRAKE SPRING", "chassis", [(0, 0), (.030, 0), (.034, .004), (.034, .030), (.028, .036), (0, .036)], 26).moved(G.TO_X, (.556, my, mz + .100)),
                  M.slab("SHAFT BRAKE BRACKET", B, [(.532, mz + .070), (.556, mz + .070), (X - .300, mz + .060), (X - .300, mz + .090), (.556, mz + .126), (.532, mz + .126)], SIDE, my - .058, my - .048, .002, seg=1),
                  *G.cable([(.500, my - .046, mz + .146), (.500, my - .080, mz + .150), (.44, my - .130, mz + .140), (.36, my - .148, mz + .080), (.33, y - .030, .230), (.33, y - .030, .212)], .007, ("hose", "hose"))]
        q += [p.moved(D) for p in e]
    tz = mz + R - .006
    box, at = G.terminal_box((0, my - .010, tz), (.21, .13, .060), (0, -1, 0), 3, .012, .058)
    q += box + [rbox("TERMINAL FOOT", "chassis", (.18, .10, .030), (0, my - .010, tz - .010), .004, 1)]
    c = at[1]
    q += [rbox("CABLE BRACKET", "galv", (.21, .006, .050), (0, c[1] - .120, top - .025), .002, 1), rbox("CABLE BRACKET", "galv", (.21, .040, .005), (0, c[1] - .138, top - .003), .002, 1)]
    q += G.three_leads(c, (0, c[1] - .117, top - .028), None, .012, side=(1, 0, 0), pitch=.058, mid=(c + V3(0, -.034, -.002), (0, c[1] - .066, c[2] - .030), (0, c[1] - .090, top - .032)))
    q += G.braid((-.300, my - R * .62, mz - R * .80), (-.330, y + .010, .2185), .012, across=(0, 1, 0), bow=(-1, 0, 0))
    return q


def stub_brake(X, r, y, h, yd, top):
    """The front left trailing wheel's disc outside the frame: its caliper towards the middle on a console from the side beam."""
    rp, w, reach = .162, .060, .316
    q = G.lay(G.caliper(rp, w, reach, act=.045, pad=.088, seal=False), (X, yd, r))
    x1 = X - reach + .012
    q += G.caliper_seat(x1 - .075, x1, r, yd, r - .150, r + .020)
    q += [rbox("CALIPER CONSOLE", B, (.016, .175, .170), (x1 - .082, yd - .040, r - .065), .003, 1), M.slab("CALIPER CONSOLE", B, [(y + h - .014, .122), (yd + .046, .122), (yd + .046, .136), (y + h - .014, .136)], FRONT, x1 - .150, x1 - .078, .003, seg=1),
          *(M.slab("CALIPER CONSOLE", B, [(x1 - .150, .134), (x1 - .088, .134), (x1 - .088, .290)], SIDE, yd + j - .004, yd + j + .004, .001, seg=1) for j in (-.030, .036))]
    p = V3(X, yd, r) + G.caliper_port(rp, w, reach) + V3(0, -.0, 0)
    q += G.cable([p, p + V3(-.004, .014, .010), p + V3(-.070, .006, .060), (x1 - .180, yd + .030, r + .100), (x1 - .300, y + h + .030, .280), (x1 - .330, y + .010, .240), (x1 - .330, y + .010, .212)], .009, ("hose", "hose"))
    return q
