"""Concrete mixer (task 0894b; the first one: 0883i): a drum rolled from cones turns on two rollers, driven from the front; hopper, discharge hood, a chute that
swings and tips, loose chutes on their rack, water tank, ladder and platform.

The sizes were measured on makers' drawings (``tasks/0894/REF-special.md``): 9 m3 = a drum 2.30 m thick lying 11 degrees, the hopper's rim 2.47 m over the frame, the
whole of it 6.78 m long, of which the last 1.10 m reach behind the frame. ``shape(v)`` = the places everything else is worked out from.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

from ..truck_frame import Body, Field, Option
from ..paint import Ready
from ..spots import Spot
from ._works import DOWN, Bands, Works, circle, math, np, onto, rect, rounded, turn, up_lathe

SIZES = {6: 5.75, 7: 6.05, 8: 6.40, 9: 6.80, 10: 7.05, 12: 7.25}          # m3 -> the body's length
HATCH = .35                                                                         # where round the drum, from the top
OVER = 1.10                                                                         # what reaches behind the frame


def cubes(L):
    """How much concrete a mixer of this length carries (m3)."""
    return float(np.interp(L, list(SIZES.values()), list(SIZES)))


def shape(v):
    """The drum: its axis, its cones [(along, radius)], the middle of its mouth. Along = metres from the front edge of its first cone."""
    L = v.length
    t = math.radians(float(np.interp(L, [5.75, 6.4, 6.8, 7.05, 7.25], [12.4, 12.0, 11.1, 10.9, 10.2])))
    R = float(np.interp(L, [7.05, 7.25], [1.15, 1.20]))
    d0, dm = 1.103, L - .925
    T = (dm - d0) / math.cos(t)
    x = T - 4.843
    front, straight, ring, neck = 1.38 + .2 * x, 1.387 + .6 * x, 1.408 + .2 * x, .668
    z0 = .045 + R * math.cos(t) - front * math.sin(t)
    e = np.array([-math.cos(t), 0, math.sin(t)])
    s = np.cumsum([0, front, straight, ring, neck])
    prof = list(zip(s, (.89, R, R, .835, .625)))
    return SimpleNamespace(L=L, e=e, t=t, R=R, at=(d0, 0.0, z0), prof=prof, s=s, T=T, dm=dm, zm=z0 + T * math.sin(t), ring=float(s[3]),
                           r=lambda q: float(np.interp(q, s, [p[1] for p in prof])),
                           on=lambda q, r=0.0, a=0.0: (d0 + q * math.cos(t) + r * math.cos(a) * math.sin(t), r * math.sin(a), z0 + q * math.sin(t) + r * math.cos(a) * math.cos(t)))


# --------------------------------------------------------------------------------------------- the drum
def stripes(v, g):
    """Where the drum has its second colour, or None. As the drum stands when it is made, the middle of both sides is free of it: a name has its place there."""
    mid = (g.s[1] + g.s[2]) / 2
    q = .155 - .085 * mid                                                                           # so that the bands cross over the top and under the belly
    return {"bands": lambda: Bands([(q + a, q + c) for a, c in ((.25, .39), (.42, .44), (.75, .89), (.92, .94))], .085),
            "fields": lambda: Bands([(k / 6 - 1 / 24, k / 6 + 1 / 24) for k in range(6)]),
            "ring": lambda: Bands(rings=[(g.s[1] - .32, g.s[1] - .02), (g.s[2] + .02, g.s[2] + .32)]),
            "wind": lambda: Bands([(.425 - .20 * mid, .575 - .20 * mid)], .20),
            "halves": lambda: Bands(rings=[(g.s[2] - .02, g.T + .01)])}.get(v.drum_look, lambda: None)()


def free(v, g):
    """The part of both sides a name has to itself: (from, to) along the drum."""
    mid = (g.s[1] + g.s[2]) / 2
    half = {"wind": .84, "ring": mid - g.s[1], "halves": mid - g.s[1] - .06}.get(v.drum_look, mid - g.s[1] + .28)
    return mid - half, mid + half


def drum(b, v, g):
    second = stripes(v, g)
    skin = "bare_steel" if v.drum_look == "steel" else "body"
    prof = g.prof
    with b.move("drum", g.at, tuple(g.e), 360.0):
        b.drum("MIXER DRUM", prof, g.at, tuple(g.e), skin, 48, second=second)
        b.lathe("DRUM HEAD", skin, [(.89, .0), (.885, -.05), (.86, -.10), (.80, -.145), (.62, -.20), (.36, -.245), (.30, -.25), (0, -.25)], g.at, tuple(g.e), 40, angle=50)
        # the plate courses' welds, in the paint they lie under
        n0 = len(b.out)
        mid = [(a + c) / 2 for a, c in zip(g.s, g.s[1:])]
        b.round_seams("WELD SEAM", [(s, g.r(s)) for s in (.004, *g.s[1:3], *mid[:3])], g.at, g.e, skin)
        lines, cuts = [], sorted([0.02, *g.s[1:4], *mid[:3], g.T - .02])
        for k, (a, c) in enumerate(zip(cuts, cuts[1:])):
            lines += [((a + .008, g.r(a + .008)), (c - .008, g.r(c - .008)), .7 + 2.2 * k + q * math.pi) for q in (0, 1)]
        b.long_seams("WELD SEAM", lines, g.at, g.e, skin, cuts=24 if second else 1)
        if second and b.close:
            b.in_two_colours(n0, "WELD SEAM", second, g.at, tuple(g.e))
        # the running ring, welded round the drum, turned bright where the rollers run
        r = g.r(g.ring) + .062
        i = [(g.r(g.ring + k) - .010, g.ring + k) for k in (-.042, .042)]
        b.lathe("RUNNING RING", "steel", [i[0], (r - .004, g.ring - .042), (r, g.ring - .036), (r, g.ring + .036), (r - .004, g.ring + .042), i[1]], g.at, tuple(g.e), 96 if b.close else 48, angle=30)
        Q = onto(g.e)
        o = np.array([-g.at[0], 0, g.at[2]])
        # the mouth's own edge, the inside, the two spirals
        b.lathe("DRUM MOUTH", "worn_steel", [(.625, g.T - .05), (.634, g.T - .05), (.634, g.T + .004), (.612, g.T + .004), (.612, g.T - .05), (.625, g.T - .05)], g.at, tuple(g.e), 40, angle=30)
        deep, r1 = (g.s[2] - .5, g.R) if b.near else (g.T - .05, .63)
        if b.near:
            b.drum("DRUM INSIDE", [(g.s[2] - .5, g.R - .008), *[(s, q - .008) for s, q in g.prof if s > g.s[2] - .49]], g.at, tuple(g.e), "dried", 36, inside=True)
        b.lathe("DRUM DEPTH", "dark", [(0, deep), (r1 - .01, deep), (r1 - .01, deep - .01), (0, deep - .01)], g.at, tuple(g.e), 16)
        if b.near:
            m = 56 if b.close else 12
            for w in (0.0, math.pi):
                s = g.T - .015 - np.linspace(0, 1, m) * (g.T - g.s[2] + .35)
                a = w + .5 + 2 * math.pi * (g.T - s) / 1.85
                q = np.array([g.r(x) for x in s]) - .006
                high = np.minimum(.17 + .55 * (g.T - s), .43)
                P = lambda k, h, f=0.0: np.column_stack([s + f + .10 * k, (q - h) * np.sin(a), (q - h) * np.cos(a)]) @ Q.T + o           # noqa: E731, B023
                b.add(_blade("MIXING BLADE", "worn_steel", [P(0, 0 * high), P(1, high), P(1, high, .010), P(0, 0 * high, .010)]))
                if b.close:
                    b.add(_blade("BLADE EDGE", "steel", [P(1, high - .012, -.022), P(1, high + .004, -.022), P(1, high + .004, .034), P(1, high - .012, .034)]))
        # the hatch: a lid with its bolts on a frame, where the drum is thickest; a name has its place between the two
        for a in (HATCH, HATCH + math.pi):
            s = (g.s[1] + g.s[2]) / 2 + .02
            up = Q[:, 1] * math.sin(a) + Q[:, 2] * math.cos(a)
            F = np.column_stack([g.e, np.cross(up, g.e), up])
            n0 = len(b.out)
            b.sheet("HATCH FRAME", skin, [(q, w) for q, w in _oval(.255, .200, 28 if b.close else 12)], "top", -.03, .005, .002)
            b.sheet("HATCH LID", skin, [(q, w) for q, w in _oval(.215, .160, 28 if b.close else 12)], "top", .005, .014, .002)
            for k in range(8 if b.close else 0):
                q = 2 * math.pi * (k + .5) / 8
                b.pipe("HATCH BOLT", "steel", [(.190 * math.cos(q), .135 * math.sin(q), .01), (.190 * math.cos(q), .135 * math.sin(q), .026)], .010, 6)
            tail = " STRIPE" if second and second.on(a, s) else ""
            b.out[n0:] = [replace(p, name=p.name + tail if p.mat == "body" else p.name).moved(F, o + g.e * s + up * (g.R - .004)) for p in b.out[n0:]]
        # concrete that splashed over the neck and dried
        n = b.turned([(g.s[3] + .10, g.r(g.s[3] + .10)), (g.T - .055, g.r(g.T - .055))], g.at, g.e, 0, 2 * math.pi, 60)
        up = b.turned([(g.s[3] + .10, 9.0), (g.T - .055, 9.0)], g.at, g.e, 0, 2 * math.pi, 60) - n
        if v.used != "new":
            b.crust(n, up / np.linalg.norm(up, axis=2, keepdims=True), .24 if v.used == "worked" else .62, .004, 3, .045 if v.used == "worked" else .075, where=lambda u, w: .05 + .95 * u ** 3)


def _oval(a, c, n):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return [(a * math.copysign(abs(math.cos(x)) ** .8, math.cos(x)), c * math.copysign(abs(math.sin(x)) ** .8, math.sin(x))) for x in t]


def _blade(name, mat, lines):
    from ._works import loft
    return loft(name, mat, np.stack(lines, 1), True, 40)


# --------------------------------------------------------------------------------------------- what turns it
def drive(b, v, g):
    """The gearbox bolted to the drum's head, the motor behind it, the stand they lie on, cooler and hoses."""
    n0 = len(b.out)
    b.add(up_lathe("GEAR FLANGE", "steel", [(0, .0), (.30, .0), (.30, -.022), (.275, -.028), (0, -.028)], v.pick(40, 18, 8)),
          up_lathe("GEARBOX", "castiron", [(0, -.02), (.262, -.02), (.266, -.05), (.262, -.10), (.222, -.13), (.214, -.20), (.175, -.27), (.150, -.285), (.150, -.33), (.120, -.35), (0, -.35)], v.pick(40, 18, 8)),
          up_lathe("DRUM MOTOR", "black", [(0, -.35), (.105, -.35), (.108, -.42), (.092, -.43), (.092, -.52), (.070, -.545), (0, -.55)], v.pick(28, 12, 6)))
    if b.close:
        for k in range(16):
            a = 2 * math.pi * k / 16
            b.add(up_lathe("FLANGE BOLT", "steel", [(0, .0), (.014, .0), (.014, -.048), (0, -.048)][::1], 6).moved(t=(0, .283 * math.cos(a), .283 * math.sin(a))))
        for k in range(10):
            a = 2 * math.pi * k / 10
            b.block("GEAR RIB", "castiron", (.13, .012, .05), (-.19, 0, 0), .003)
            b.out[-1] = b.out[-1].moved(turn("x", 36.0 * k), (0, -math.sin(a) * .222, math.cos(a) * .222))
        b.block("MOTOR PORTS", "steel", (.10, .16, .07), (-.475, 0, -.09), .010, 2)
    f = np.array([-g.at[0], 0, g.at[2]]) + g.e * -.252
    b.out[n0:] = [p.moved(onto(g.e), f) for p in b.out[n0:]]
    d, z = -f[0], f[2]                                                                            # where the flange stands
    # the stand: two cheeks with feet on the rails, a cross box under the gearbox's neck, a plate behind the flange
    o = [(.36, .075), (.98, .075), (.98, .16), (.86, .30), (d - .12, z - .02), (d - .34, z - .06), (.45, .30)]
    b.box_beam("DRIVE STAND", v.stand, rounded(o, .03, 2), .36, .43, .010, .010, both=True)
    b.box("DRIVE SADDLE", v.stand, (d - .33, d - .20), (-.43, .43), (z - .27, z - .15), .008)
    b.box("DRIVE CROSS", v.stand, (.52, .60), (-.36, .36), (.14, .30), .008)
    for q in (.46, .86):
        b.u_bolts(q, .425, -.30, .045)
        b.box("STAND FOOT", v.stand, (q - .09, q + .09), (.34, .51), (.010, .080), .006, both=True)
    if b.near:
        mo = f - g.e * .50
        for y, t1 in ((.045, .30), (-.045, .20)):
            b.hose([(-mo[0], y, mo[2] - .11), (-mo[0] - .02, y * 2, mo[2] - .30), (.20, y * 4 + .06, t1), (.32, .30, .10), (.62, .31, -.02), (.98, .31, -.05)], .021)
        b.hose([(-mo[0], .0, mo[2] - .11), (-mo[0], -.12, mo[2] - .26), (.13, -.42, .34), (.20, -.62, .30)], .013)
        # the return filter and the pump's lines on the stand's side
        b.lathe("OIL FILTER", "black", [(0, .24), (.055, .24), (.062, .225), (.062, .03), (.050, .0), (0, 0)], (.50, .50, .22), "z", 16)
        b.lathe("FILTER HEAD", "castiron", [(0, .30), (.045, .30), (.070, .285), (.070, .235), (0, .235)], (.50, .50, .22), "z", 16)
        b.box("FILTER STAY", v.stand, (.46, .54), (.42, .50), (.46, .50), .004)
        b.hose([(.50, .57, .49), (.36, .66, .52), (.24, .56, .40), (.20, .40, .16), (.45, .36, .0)], .019)
        b.hose([(-mo[0] + .02, .10, mo[2] - .02), (-mo[0] - .10, .26, mo[2] + .06), (.26, .44, .66), (.42, .50, .54), (.47, .50, .50)], .019)
        # the oil cooler with its fan
        b.box("OIL COOLER", "alu", (.17, .27), (-1.08, -.52), (.16, .66), .010)
        for k in range(12 if b.close else 0):
            b.box("COOLER FIN", "alu", (.162, .172), (-1.05, -.55), (.20 + k * .037, .206 + k * .037), 0)
        b.lathe("FAN COWL", "black", [(.215, -.172), (.235, -.172), (.235, -.115), (.205, -.105), (.205, -.172)], (.0, -.80, .41), "x", 24)
        b.lathe("FAN HUB", "black", [(0, -.105), (.06, -.110), (.07, -.13), (0, -.14)], (.0, -.80, .41), "x", 12)
        for k in range(6):
            a = math.pi * 2 * k / 6
            b.sheet("FAN BLADE", "black", rounded([(-.80 + .05 * math.cos(a - .4), .41 + .05 * math.sin(a - .4)), (-.80 + .195 * math.cos(a - .22), .41 + .195 * math.sin(a - .22)), (-.80 + .195 * math.cos(a + .30), .41 + .195 * math.sin(a + .30)), (-.80 + .05 * math.cos(a + .4), .41 + .05 * math.sin(a + .4))], .02, 2), "front", .124, .128)
        b.beam("COOLER STAY", v.stand, (.22, -.46, .10), (.22, -1.04, .10), .05, .05)
        b.beam("COOLER STAY", v.stand, (.22, -.62, .10), (.22, -.62, .17), .05, .04)
        b.beam("COOLER STAY", v.stand, (.22, -.98, .10), (.22, -.98, .17), .05, .04)


# --------------------------------------------------------------------------------------------- the water
def across(v, g):
    """The tank that lies across: radius, half its straight part, its middle."""
    r, half = (.375, .80) if v.tank == "large" else (.32, .74)
    return r, half, r + .005, max(1.52, g.at[2] + .30 + r)


def water(b, v, g):
    look = {"paint": "body", "white": "plate_white", "alu": "alu"}[v.tank_look]
    if v.style == "modern":
        r, half, d, z = across(v, g)
        cap = [(r * math.sin(x), half + .13 * math.cos(x)) for x in np.linspace(.0, math.pi / 2, 7 if b.close else 4)]
        b.lathe("WATER TANK", look, [*cap, *[(q, -h) for q, h in cap[::-1]]], (d, 0, z), "y", 36, angle=50)
        for y in (.80, -.80) if b.close else ():
            b.lathe("TANK SEAM", look, [(r - .003, y - .007), (r + .003, y - .003), (r + .003, y + .003), (r - .003, y + .007)], (d, 0, z), "y", 36, angle=60)
        for y in (.44, -.44):                                                                      # the cradle and its straps
            b.sheet("TANK CRADLE", v.stand, [(d - .27, z - .24), (d - .20, z - .32), (d - .10, z - r + .01), (d + .10, z - r + .01), (d + .22, z - .30), (.74, g.at[2] - .02), (.42, g.at[2] - .04)], "side", y - .012, y + .012)
            if b.near:
                b.lathe("TANK STRAP", "stainless" if v.tank_look == "alu" else "galv", [(r + .001, y - .028), (r + .006, y - .028), (r + .006, y + .028), (r + .001, y + .028)], (d, 0, z), "y", 36, angle=30)
        b.beam("CRADLE FOOT", v.stand, (.58, -.45, g.at[2] - .06), (.58, .45, g.at[2] - .06), .10, .07)
        b.lathe("FILLER CAP", "black", [(0, .075), (.075, .070), (.082, .055), (.082, .03), (.066, .025), (.066, -.02), (0, -.02)], (d, .30, z + r), "z", 16)
        b.lathe("TANK VENT", "steel", [(0, .10), (.030, .095), (.034, .07), (.016, .065), (.016, -.01), (0, -.01)], (d, -.30, z + r), "z", 10)
        y1 = half + .13
        if b.near:                                                                                 # the gauge down its end, beside the name: a clear tube in a black ladder
            e = d - r * .62
            b.box("GAUGE BACK", "black", (e - .030, e + .030), (y1 + .012, y1 + .020), (z - r * .74, z + r * .74), .006)
            b.pipe("GAUGE TUBE", "plate_white", [(e, y1 + .030, z - r * .70), (e, y1 + .030, z + r * .15)], .009, 8)
            b.pipe("GAUGE TUBE", "clear", [(e, y1 + .030, z - r * .70), (e, y1 + .030, z + r * .70)], .012, 8)
            for k in range(13 if b.close else 0):
                q = z - r * .62 + k * r * .10
                b.box("GAUGE STEP", "plate_white" if k % 3 else "red_hose", (e + .013, e + .028), (y1 + .018, y1 + .022), (q - .003, q + .003), 0)
            for q in (z - r * .71, z + r * .71):
                b.pipe("GAUGE ELBOW", "steel", [(e, y1 - .10, q * .97 + z * .03), (e, y1 + .030, q)], .014, 8)
        out = (d + .05, half * .72, z - r + .02)
    else:                                                                                          # upright beside the gearbox
        b.box("WATER TANK", look, (.04, .42), (.56, 1.18), (.12, 1.30), .07, 4)
        for z in (.42, .98) if b.near else ():
            b.box("TANK STRAP", "galv", (.034, .426), (.554, 1.186), (z - .025, z + .025), .07, 4)
        b.box("TANK SHELF", v.stand, (.04, .44), (.44, 1.16), (.06, .12), .008)
        b.lathe("FILLER CAP", "black", [(0, .075), (.075, .070), (.082, .055), (.082, .03), (.066, .025), (.066, -.02), (0, -.02)], (.23, .87, 1.30), "z", 16)
        if b.near:
            b.pipe("GAUGE TUBE", "plate_white", [(.23, 1.200, .20), (.23, 1.200, .80)], .009, 8)
            b.pipe("GAUGE TUBE", "clear", [(.23, 1.200, .20), (.23, 1.200, 1.22)], .012, 8)
            for q in (.20, 1.22):
                b.pipe("GAUGE ELBOW", "steel", [(.23, 1.17, q), (.23, 1.200, q)], .014, 8)
        out = (.40, .72, .20)
    # the board one works the water at: meter, taps, pressure bottle, the hose from the tank
    p = (.66, .80, .33)
    b.box("WATER BOARD", "plate_white", (p[0] - .20, p[0] + .20), (p[1] - .10, p[1]), (p[2] - .13, p[2] + .13), .010, 2)
    b.beam("BOARD STAY", v.stand, (p[0], .43, .14), (p[0], p[1] - .02, .14), .06, .06)
    b.beam("BOARD STAY", v.stand, (p[0], p[1] - .05, .12), (p[0], p[1] - .05, .21), .05, .05)
    b.lathe("PRESSURE BOTTLE", "red_hose", [(0, .23), (.042, .225), (.062, .20), (.066, .16), (.066, .10), (.060, .07), (.036, .045), (.02, .04), (.02, 0), (0, 0)], (p[0] + .10, p[1] - .06, p[2] + .13), "z", 16)
    b.hose([out, (out[0] + .06, out[1] + .06, out[2] - .16), (p[0] - .10, p[1] - .08, p[2] + .36), (p[0] - .10, p[1] - .05, p[2] + .12)], .030, n=10)
    b.dial((p[0] - .10, p[1] + .012, p[2] + .045), (0, 1, 0), .052, .4)
    b.dial((p[0] + .02, p[1] + .012, p[2] + .055), (0, 1, 0), .034, .65)
    for k in range(3):
        b.tap((p[0] - .13 + k * .11, p[1] + .045, p[2] - .07), (0, 1, 0), .017, ("mark_blue", "yellow_hose", "red_hose")[k])
    b.hose([(p[0] + .15, p[1] - .05, p[2] - .12), (p[0] + .24, p[1] - .10, .10), (1.05, .50, .05), (1.6, .47, .03)], .018)
    b.warning(p[0] + .14, p[1] + .001, p[2] + .06, size=.034)


# --------------------------------------------------------------------------------------------- the rear stand, the hopper and the hood
def rear(b, v, g):
    D, Z = (lambda q: q - 5.856 + g.dm), (lambda q: q - 1.806 + g.zm)
    st = v.stand
    # what stands on the rails: two box cheeks, a front and a rear plate cut round the drum
    p0, p1, top = D(4.86), D(5.50), Z(.66)
    cheek = [(p0, .075), (p1, .075), (p1 - .03, top), (D(5.16), top), (p0 + .02, .24)]
    b.box_beam("ROLLER STAND", st, rounded(cheek, .02, 2), .40, .80, .014, .010, both=True, bolts=[(q, z) for q in (p1 - .30, p1 - .18) for z in (.15, .21)])
    for q in (p0 + .10, p1 - .09):
        b.u_bolts(q, .425, -.30, .045)
        b.box("STAND FOOT", st, (q - .10, q + .10), (.34, .52), (.010, .080), .006, both=True)
    b.box("STAND CROSS", st, (p1 - .14, p1), (-.41, .41), (.08, .34), .010)
    b.box("STAND CROSS", st, (p0 + .02, p0 + .10), (-.41, .41), (.03, .13), .008)
    # the rollers on their blocks
    c, r = g.ring, g.r(g.ring) + .062
    for s, name in ((1, ".L"), (-1, ".R")):
        a = DOWN - s * math.radians(37)
        q = g.on(c, r + .125, a)
        with b.move("roller" + name, q, tuple(g.e), 360.0):
            b.lathe("DRUM ROLLER", "steel", [(0, -.075), (.050, -.075), (.055, -.060), (.112, -.060), (.125, -.052), (.125, .052), (.112, .060), (.055, .060), (.050, .075), (0, .075)], q, tuple(g.e), 22, angle=30)
        for k in (-.105, .105):
            w = g.on(c + k, r + .125, a)
            n0 = len(b.out)
            b.block("ROLLER BEARING", "castiron", (.05, .15, .15), (0, 0, 0), .020, 2)
            b.block("ROLLER FOOT", st, (.05, .20, .16), (0, 0, -.13), .006)
            if b.close:
                b.add(up_lathe("BEARING CAP", "steel", [(0, .036), (.036, .034), (.045, .025), (0, .025)], 14).moved(None if k > 0 else np.diag([-1., -1, 1])))
            b.out[n0:] = [p.moved(turn("y", math.degrees(g.t)), (-w[0], w[1], w[2])) for p in b.out[n0:]]
        b.box("ROLLER TABLE", st, (-g.on(c, 0)[0] * 0 + q[0] - .22, q[0] + .20), tuple(sorted((s * .36, s * .80))), (q[2] - .24, q[2] - .20), .006)
        b.sheet("TABLE GUSSET", st, [(q[0] - .20, q[2] - .235), (q[0] + .14, q[2] - .235), (p0 + .16, max(.09, q[2] - .46))], "side", *sorted((s * .55, s * .565)))
    # behind: a bolted lid in each cheek's back, the block the hydraulic lines come together in
    for y in (.60, -.60):
        b.sheet("STAND LID", st, rounded([(y - .13, .16), (y + .13, .16), (y + .13, Z(.52)), (y - .13, Z(.52))], .03, 3), "front", p1 - .002, p1 + .006, .002)
    # the arms: a box beam each side, up beside the ring and level under the hopper
    arm = [(D(5.12), Z(.62)), (D(5.46), Z(.62)), (D(5.46), Z(1.00)), (D(5.90), Z(1.55)), (D(6.02), Z(1.60)), (D(6.50), Z(1.72)), (D(6.50), Z(1.82)), (D(5.78), Z(1.77)), (D(5.60), Z(1.62)), (D(5.14), Z(1.00))]
    b.box_beam("HOPPER ARM", st, rounded(arm, [.02, .02, .06, .05, .05, .02, .02, .08, .08, .06], 3), .665, .796, .014, .009, both=True)
    b.sheet("ARM LID", st, rounded([(D(5.17), Z(.70)), (D(5.41), Z(.70)), (D(5.41), Z(.95)), (D(5.17), Z(.95))], .02, 3), "side", .782, .792, .002, both=True)
    b.bolts([(d, .792, z) for d in (D(5.20), D(5.38)) for z in (Z(.73), Z(.92))], both=True)
    b.warning(D(5.45), .783, Z(1.16), size=.045)
    if b.near:                                                                                     # the eye it is lifted by
        for y in (.735, .795):
            b.sheet("LIFTING EYE", st, [(D(5.44) + .05 * math.cos(t), Z(1.50) + .05 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], "side", y - .008, y + .008, both=True, holes=[circle(D(5.44), Z(1.50), .024, 10)])
    # the discharge hood, folded from flat plates: upright cheeks beside the mouth, below them plates that run together to the narrow outlet, open to the drum
    lip = lambda z, more: 5.856 + (1.806 - z) * math.tan(g.t) + more                                # noqa: E731  behind the mouth's plane, clear of its edge
    folds = [(1.88, ((lip(1.88, -.04), .660), (6.28, .660), (6.50, .50)), 1.76), (1.60, ((lip(1.60, .02), .650), (6.31, .650), (6.54, .47)), 1.58), (1.18, ((lip(1.18, .02), .29), (6.44, .245), (6.59, .15)), 1.18)]
    rows = []
    for z, side, zr in folds:
        half = [(side[0], z), (side[1], z), ((side[2][0], side[2][1]), zr)]
        rows.append([(-D(d), y, Z(q)) for (d, y), q in half] + [(-D(d), -y, Z(q)) for (d, y), q in half[::-1]])
    I, N = b.bent_plate("DISCHARGE HOOD", rows, .006, "body", "worn_steel", away=(-D(6.15), 0, Z(1.5)), angle=12)
    if v.used != "new":
        b.crust(I, N, .9, .010, 11, .07, where=lambda u, w: .15 + .85 * u, run=3)
        b.crust(np.asarray(rows)[1:], -N[1:], .24 if v.used == "worked" else .62, .004, 12, .035 if v.used == "worked" else .07, where=lambda u, w: .05 + .95 * u ** 3)
    if b.near:
        b.rolled_edges("HOOD EDGE", "body", np.asarray(rows).transpose(1, 0, 2), .011, (0, -1))
        b.pipe("HOOD BAND", "body", [(-q[0], q[1], q[2]) for q in np.asarray(rows)[0]], .013, 8)
        b.pipe("HOOD BRACE", "body", [(D(6.28), -.655, Z(1.87)), (D(6.28), .655, Z(1.87))], .022, 12)
        low = np.asarray(rows)[-1]
        up = low + (np.asarray(rows)[-2] - low) * (.030 / (Z(1.60) - Z(1.18)))                      # the hood 30 mm above its edge
        out = lambda G, q: G + (G - G.mean(0)) / np.linalg.norm((G - G.mean(0))[:, :2], axis=1)[:, None] * [q, q, 0]          # noqa: E731
        b.bent_plate("RUBBER LIP", [out(up, .022), out(low, .020), out(low, .012) - [0, 0, .075]], .009, "rubber")
        b.bent_plate("LIP CLAMP", [out(up, .029) + [0, 0, .004], out(up, .029) - [0, 0, .026]], .005, "galv")
        b.sheet("HOOD FLANGE", "body", rounded([(D(6.00), Z(1.66)), (D(6.26), Z(1.70)), (D(6.26), Z(1.78)), (D(6.00), Z(1.72))], .012, 2), "side", .650, .672, both=True)
    hopper(b, v, g, D, Z)
    return D, Z


def hopper(b, v, g, D, Z):
    """The funnel the plant fills: its rim over the mouth, its throat in the mouth. It tips up round a pipe at its front to be washed (when chosen)."""
    st = v.stand
    n = v.pick(37, 17, 9)
    a = np.linspace(-math.pi, math.pi, n)
    p = lambda x, k: np.sign(x) * np.abs(x) ** (2 / k)                                            # noqa: E731
    ring = lambda d0, d1, w, z0, z1, k: np.column_stack([-(D(d0) + (D(d1) - D(d0)) * (.5 + .5 * p(np.cos(a), k))), w * p(np.sin(a), k), Z(z0) + (Z(z1) - Z(z0)) * (.5 + .5 * p(np.cos(a), k))])      # noqa: E731
    pivot = (D(5.90), 0, Z(2.40))
    now = -38.0 if v.hopper == "tips" and v.pose == "work" else 0.0
    ctx = b.move("hopper", pivot, "y", -45.0, now) if v.hopper == "tips" else _nothing()
    with ctx:
        G = np.array([ring(5.60, 5.72, .30, 2.20, 1.74, 2.6), ring(5.70, 6.05, .34, 2.30, 1.84, 2.7), ring(5.82, 6.45, .47, 2.40, 2.12, 3.0), ring(5.86, 6.76, .605, 2.445, 2.445, 3.2), ring(5.86, 6.77, .610, 2.47, 2.47, 3.2)])
        I, N = b.bent_plate("HOPPER", G, .006, "body", "worn_steel")
        b.pipe("HOPPER RIM", "body", [(-q[0], q[1], q[2]) for q in G[-1][:-1]], .014, 8, closed=True)
        if v.used != "new":
            b.crust(I[1:-1], N[1:-1], .95 if v.used == "worked" else 1.2, .009, 21, .10, where=lambda u, w: 1 - .7 * u ** 1.5, run=3)
            b.crust(G[1:-1], -N[1:-1], .17 if v.used == "worked" else .5, .004, 22, .035 if v.used == "worked" else .07, where=lambda u, w: .05 + .95 * u ** 3)
        # the rubber apron that keeps the fall in, held by a flat bar
        t = np.linspace(-.62, .62, v.pick(17, 9, 5)) * math.pi / 2
        A = np.array([[(-(D(5.825) + .34 * (1 - math.cos(q)) * 1.0), (.585 + .02 * k) * math.sin(q) / math.sin(.62 * math.pi / 2), Z(2.42 + .24 * k + .04 * k * math.cos(q))) for q in t] for k in (0, 1)])
        b.bent_plate("RUBBER APRON", A, .008, "rubber", away=(-D(6.6), 0, Z(2.5)))
        for s in (1, -1):
            b.box_beam("HOPPER BRACKET", "body", rounded([(D(5.86), Z(2.10)), (D(6.02), Z(2.06)), (D(6.30), Z(2.36)), (D(6.30), Z(2.43)), (D(5.84), Z(2.43))], .02, 2), *sorted((s * .598, s * .626)), .008, .008)
    # its two posts on the arms, the pipe between them
    b.box_beam("HOPPER POST", st, rounded([(D(5.80), Z(1.74)), (D(5.98), Z(1.76)), (D(5.96), Z(2.44)), (D(5.84), Z(2.44))], .02, 2), .705, .765, .010, .008, both=True)
    b.pipe("HOPPER PIVOT", "steel", [(D(5.90), .585, Z(2.40)), (D(5.90), .782, Z(2.40))], .022, 12, both=True)
    if v.hopper == "tips":
        up = turn("y", now) @ np.array([-(D(6.28) - D(5.90)), 0, Z(2.34) - Z(2.40)])
        b.ram((D(6.32), .735, Z(1.84)), (D(5.90) - up[0], .600, Z(2.40) + up[2]), .024, .5, "black")
    # the guards between drum and hopper: full of holes, one can look in but not reach in
    o = rounded([(D(5.80), Z(1.80)), (D(6.44), Z(1.86)), (D(6.46), Z(2.10)), (D(6.28), Z(2.34)), (D(5.98), Z(2.42)), (D(5.72), Z(2.36))], [.03, .05, .12, .12, .08, .05], 5)
    b.full_of_holes("HAND GUARD", "body", o, "side", .772, .777, .024, .066, .022, both=True, n=8 if b.close else 6)
    if b.near:                                                                                     # the wash-out hose looped over it, its gun in a clip
        c = (D(6.12), Z(2.10))
        loops = [(c[0] + (.215 + .012 * k) * math.cos(t), .800 + .012 * (k % 2) + .006 * math.sin(3 * t), c[1] + (.195 + .012 * k) * math.sin(t)) for k in range(3 if b.close else 1) for t in np.linspace(0, 2 * math.pi, 15)[:-1]]
        b.hose([*loops, (c[0] + .20, .82, c[1] - .16), (c[0] + .10, .84, c[1] - .40), (c[0] - .10, .84, c[1] - .50)], .013, "rubber", k=2)
        b.pipe("WASH GUN", "steel", [(c[0] - .10, .84, c[1] - .50), (c[0] - .30, .84, c[1] - .56)], .011, 8)
        b.box("WASH GUN", "red_hose", (c[0] - .15, c[0] - .08), (.825, .855), (c[1] - .535, c[1] - .485), .008)
        b.box("HOSE HOOK", "steel", (c[0] - .02, c[0] + .02), (.775, .86), (c[1] + .185, c[1] + .200), .003)
    if v.lid == "yes":                                                                             # the door that shuts the mouth on the road
        shut = v.pose != "work"
        with b.move("mouth_door", (D(5.93), 0, Z(1.24)), "y", 80.0, 0.0 if shut else 62.0):
            n0 = len(b.out)
            b.add(up_lathe("MOUTH DOOR", "body", [(0, .045), (.40, .040), (.55, .020), (.60, .006), (.60, 0), (0, 0)], v.pick(40, 20, 10)), up_lathe("DOOR SEAL", "rubber", [(.56, .0), (.615, .0), (.615, -.022), (.56, -.022)], v.pick(40, 20, 10)))
            b.out[n0:] = [q.moved(turn("y", math.degrees(g.t)) @ np.diag([-1., -1, 1]), (-g.on(g.T + .028)[0], 0, g.on(g.T + .028)[2] - .28)) for q in b.out[n0:]]


@__import__("contextlib").contextmanager
def _nothing():
    yield


# --------------------------------------------------------------------------------------------- the chutes
END, MAIN, LOOSE = .74, .86, .95                                    # metres
LOOSE_ONES = {"two": 2, "one": 1, "none": 0}


def chutes(b, v, g, D, Z):
    """The arm that swings, the chute that tips on it, its hinged end; loose ones lie on the rack, or hang on the end at work."""
    st, work = v.stand, v.pose == "work"
    c = (D(6.02), Z(.45))
    b.box_beam("CHUTE BRACKET", st, rounded([(D(5.46), Z(.29)), (c[0] - .05, Z(.33)), (c[0] - .05, Z(.57)), (D(5.46), Z(.61))], .02, 2), -.10, .10, .02, .010)
    b.lathe("CHUTE COLUMN", st, [(0, -.24), (.050, -.24), (.062, -.21), (.062, .21), (.050, .24), (0, .24)], (*c[:1], 0, c[1]), "z", 18)
    for z in (-.19, .17):
        b.lathe("COLUMN COLLAR", "steel", [(.061, z), (.076, z), (.076, z + .025), (.061, z + .025)], (c[0], 0, c[1]), "z", 18)
    yaw, slope = (0.0, 24.0) if work else (90.0, 68.0)
    look, inside = "body", "worn_steel"
    top = (D(6.28), 0, Z(1.02))
    main = min(MAIN, (Z(1.02) - .34) / math.sin(math.radians(68.0)))
    end = min(END, main - .02)                                                                # a small mixer's chute is shorter: folded away it ends above the frame
    much = {"new": 0, "worked": .5, "caked": 1.0}[v.used]

    def one(name, stations, seed, mat=look, inn=inside, p=2.3, holes=False):
        G = b.trough(stations, p=p)
        I, N = b.bent_plate(name, G, .005, mat, inn, away=None)
        b.rolled_edges(name + " EDGE", mat, G, .012)
        if much:
            b.crust(I, N, much * 1.5, .009 if v.used == "worked" else .016, seed, .055, where=lambda u, w: .10 + .90 * np.abs(2 * w - 1) ** 1.5, run=4)
            b.crust(G[-2:], -N[-2:], much * .45, .004, seed + 1, .045, where=lambda u, w: u)
        return G

    with b.move("chute", (c[0], 0, c[1]), "z", 100.0, yaw):
        # the arm on the column, the ram (or the crank) that tips the chute
        b.lathe("CHUTE ARM HUB", st, [(.064, -.10), (.086, -.10), (.086, .12), (.064, .12)], (c[0], 0, c[1]), "z", 18)
        b.box_beam("CHUTE ARM", st, rounded([(c[0] + .07, c[1] - .06), (c[0] + .14, c[1] - .04), (top[0] - .10, top[2] - .24), (top[0] - .10, top[2] - .10), (top[0] - .22, top[2] - .10), (c[0] + .07, c[1] + .10)], .02, 2), -.075, .075, .014, .008)
        with b.move("chute_tilt", (top[0] - .16, 0, top[2] - .16), "y", -46.0, -slope):
            with b.set_at(top):
                one("CHUTE", [(-.13, .50, .06, .02), (-.08, .53, .20, .0), (.04, .515, .30, 0), (.12, .485, .305, 0), (main, .235, .215, 0)], 31)
                if b.near:                                                                         # bands round it, the three-cornered plate it hangs on, the grip
                    for l, w, h in ((.40, .485 - .25 * .28 / (main - .12) + .006, .305 - .09 * .28 / (main - .12) + .006), (main - .03, .247, .225)):
                        b.pipe("CHUTE BAND", look, [(l, w * math.copysign(abs(math.cos(t)) ** .87, math.cos(t)), -h * abs(math.sin(t)) ** .87) for t in np.linspace(math.pi, 2 * math.pi, 13 if b.close else 7)], .009, 6)
                    b.box_beam("CHUTE PLATE", look, rounded([(.05, -.314), (.38, -.284), (.20, -.45), (.09, -.45)], .02, 2), -.11, .11, .012, .008)
                    for s in (1, -1):
                        w = [.485 - .25 * (l - .12) / (main - .12) + .008 for l in (.50, .64)]
                        b.pipe("CHUTE GRIP", "black", [(.50, s * w[0], -.015), (.50, s * (w[0] + .065), -.03), (.64, s * (w[1] + .065), -.03), (.64, s * w[1], -.015)], .010, 7, bend=.03)
                # the end piece turns on its upper edge: stretched out at work, laid back into the chute on the road
                with b.move("chute_end", (main + .006, 0, .010), "y", 180.0, 0.0 if work else 180.0):
                    with b.set_at((main + .010, 0, 0)):
                        one("CHUTE END", [(0, .245, .212, 0), (.03, .240, .208, 0), (end, .205, .185, 0)], 37)
                        if b.near:
                            b.pipe("CHUTE BAND", look, [(end - .03, .209 * math.copysign(abs(math.cos(t)) ** .87, math.cos(t)), -.189 * abs(math.sin(t)) ** .87) for t in np.linspace(math.pi, 2 * math.pi, 13 if b.close else 7)], .009, 6)
                            for s in (1, -1):
                                b.box("CHUTE HINGE", "steel", (-.05, .03), (s * .240 - .008, s * .240 + .008), (-.012, .034), .004)
                        for k in range(hung_on(v)):                                                # one hooked into the other
                            with b.set_at((end - .05 + k * (LOOSE - .05), 0, -.015 * (k + 1)), turn("y", -4.0 * k)):
                                loose(b, v, 41 + 7 * k, much)
        tip = turn("y", -slope) @ np.array([-.16 - .145, 0, .16 - .41])
        head = (top[0] - .16 - tip[0], 0, top[2] - .16 + tip[2])
        if v.drive == "hydraulic":
            b.block("RAM LUG", st, (.10, .05, .07), (-(c[0] + .10), 0, c[1] - .17), .010)
            b.ram((c[0] + .14, 0, c[1] - .17), head, .032, .55, "black")
        else:
            b.pipe("CHUTE SPINDLE", "steel", [(c[0] + .14, 0, c[1] - .02), head], .018, 10)
            b.pipe("CHUTE CRANK", "steel", [(c[0] + .14, 0, c[1] - .02), (c[0] + .11, 0, c[1] - .14), (c[0] + .11, .13, c[1] - .14), (c[0] + .11, .13, c[1] - .26)], .011, 8, bend=.02)
            b.pipe("CRANK GRIP", "black", [(c[0] + .11, .13, c[1] - .17), (c[0] + .11, .13, c[1] - .27)], .017, 8)
    if v.drive == "hydraulic" and b.near:
        z = Z(.59)
        b.box("VALVE BLOCK", "castiron", (D(5.62), D(5.78)), (-.06, .06), (z - .03, z + .07), .006)
        F = turn("z", yaw)
        for k in (-.035, .035):                                                                    # from the block round the column to the ram, which swings with the chute
            q = F @ np.array([-.24, k, 0])
            m = F @ np.array([-.10, k * 3, 0])
            b.hose([(D(5.77), k, z + .03), (D(5.86), k * 2, z + .10), (c[0] - m[0], m[1], c[1] + .10), (c[0] - q[0], q[1], c[1] - .13)], .009)
            b.pipe("HOSE END", "steel", [(D(5.76), k, z + .025), (D(5.81), k * 1.3, z + .055)], .013, 8)


def loose(b, v, seed, much, bands=True):
    """One loose chute along −x from 0."""
    mat, inn = ("black", "black") if v.chute_look == "plastic" else ("body", "worn_steel")
    G = b.trough([(0, .235, .245, 0), (.10, .232, .243, 0), (LOOSE, .195, .215, 0)], p=2.3)
    I, N = b.bent_plate("LOOSE CHUTE", G, .009 if v.chute_look == "plastic" else .005, mat, inn)
    b.rolled_edges("LOOSE CHUTE EDGE", mat, G, .012)
    if b.near and bands:
        for l in (.12, .52, LOOSE - .05):
            w = .232 - .037 * l / LOOSE + .003
            b.pipe("CHUTE RIB", mat, [(l, w * math.copysign(abs(math.cos(t)) ** .87, math.cos(t)), -w * 1.06 * abs(math.sin(t)) ** .87) for t in np.linspace(math.pi, 2 * math.pi, 13 if b.close else 7)], .010, 2)
        for s in (1, -1):
            b.box("CHUTE HOOK", "steel", (-.02, .04), (s * .240 - .006, s * .240 + .006), (-.018, .022), .004)
    if much:
        b.crust(I, N, much * (.6 if v.chute_look == "plastic" else .9), .007, seed, .05, where=lambda u, w: .10 + .90 * np.abs(2 * w - 1) ** 1.5, run=4)


def hung_on(v):
    """How many of the loose chutes hang on the chute at work."""
    return min(LOOSE_ONES[v.loose], {"short": 0, "one": 1, "long": 2}[v.chute]) if v.pose == "work" else 0


def rack(b, v, g, D):
    """The loose chutes lie above the rear wheels in a rack of bent pipe, one behind the other."""
    n = LOOSE_ONES[v.loose] - hung_on(v)
    much = {"new": 0, "worked": .35, "caked": .9}[v.used]
    end = D(4.70)
    for k in range(LOOSE_ONES[v.loose]):
        d = end - (k + 1) * (LOOSE + .06)
        y = -1.0 if v.rack == "right" else 1.0
        z = .455
        for q in (d + .14, d + LOOSE - .10):
            b.beam("RACK FOOT", "black", (q, y * .49, .125), (q, y * 1.225, .125), .05, .035)
            b.beam("RACK FOOT", "black", (q, y * .49, .03), (q, y * .49, .14), .05, .035)
            if b.near:
                b.pipe("RACK HOOP", "black", [(q, y * (1.0 - .235), .13), (q, y * (1.0 - .245), z + .06), (q, y * (1.0 - .20), z + .13), (q, y * 1.14, z + .13), (q, y * 1.225, z + .05), (q, y * 1.225, .13)], .011, 3, bend=.05)
        if b.near:
            b.pipe("RACK RAIL", "black", [(d + .14, y * 1.02, z + .13), (d + LOOSE - .10, y * 1.02, z + .13)], .011, 7)
            b.pipe("RACK RAIL", "black", [(d + .14, y * 1.225, .28), (d + LOOSE - .10, y * 1.225, .28)], .009, 6)
        if k < n:
            with b.set_at((d, y * 1.0, z - .10), turn("x", y * 14.0)):
                loose(b, v, 43 + k, much)


# --------------------------------------------------------------------------------------------- the way up
def way_up(b, v, g, D, Z):
    """Ladder and platform on the left, where the driver looks into the drum; hand rails, toe board, the control box beside the ladder."""
    st = v.ladder_look
    y0, y1, zp = .86, 1.215, Z(1.30)
    a, c, e = D(5.62), D(6.04), D(6.56)
    if v.steps == "both":
        n0 = len(b.out)
    foot, high = min(.12, Z(.12)), Z(2.36)
    # the ladder: two flat stiles, rungs with their grip
    for q in (a, c):
        b.box("LADDER STILE", st, (q - .012, q + .012), (y1 - .058, y1), (foot, high), .004)
    zs = np.arange(foot + .06, zp - .05, .28)
    for z in zs:
        b.box("LADDER RUNG", st, (a, c), (y1 - .050, y1 - .012), (z - .014, z + .014), .005)
        b.chequer((a + .02, c - .02), (y1 - .049, y1 - .013), z + .014, st, .018) if b.close else None
    for z in np.arange(zp + .30, high, .30):
        b.box("LADDER RUNG", st, (a, c), (y1 - .048, y1 - .014), (z - .010, z + .010), .004)
    # the platform behind it, a turned edge round it
    b.box("PLATFORM", "alu", (a - .036, e - .004), (y0 + .004, y1 - .066), (zp - .008, zp), 0)
    b.box("PLATFORM", "alu", (c + .018, e - .004), (y1 - .067, y1 - .004), (zp - .008, zp), 0)
    b.chequer((a - .02, e - .02), (y0 + .01, y1 - .07), zp, "alu", .040)
    b.box("PLATFORM EDGE", st, (a - .034, e - .006), (y0, y0 + .006), (zp - .045, zp + .006), 0)
    b.box("PLATFORM EDGE", st, (c + .015, e - .006), (y1 - .006, y1), (zp - .045, zp + .055), 0)
    b.box("PLATFORM EDGE", st, (e - .006, e), (y0, y1), (zp - .045, zp + .055), 0)
    b.box("PLATFORM EDGE", st, (a - .04, a - .034), (y0, y1 - .062), (zp - .045, zp + .006), 0)
    for d in (a + .04, c + .12, e - .06):                                                          # its beams out of the arm
        b.beam("PLATFORM BEAM", v.stand, (d, .80, zp - .030), (d, y1 - .065, zp - .030), .045, .045)
    b.box_beam("PLATFORM HANGER", v.stand, [(D(5.66), zp - .05), (D(5.80), zp - .05), (D(5.98), Z(1.62)), (D(5.84), Z(1.62))], .80, .845, .010, .008)
    b.box_beam("PLATFORM HANGER", v.stand, [(D(6.40), zp - .05), (D(6.50), zp - .05), (D(6.50), Z(1.72)), (D(6.40), Z(1.70))], .80, .845, .010, .008)
    # rails: round the platform's rear corner, a hoop over the ladder's head
    r = .017
    b.pipe("HAND RAIL", st, [(c, y1 - .02, high - .02), (c + .06, y1 - .02, zp + 1.0), (e - .02, y1 - .02, zp + 1.0), (e - .02, y0 + .02, zp + 1.0), (e - .02, y0 + .02, zp + .02)], r, 10, bend=.07)
    b.pipe("RAIL POST", st, [(e - .02, y1 - .02, zp + .02), (e - .02, y1 - .02, zp + 1.0)], r, 10)
    b.pipe("KNEE RAIL", st, [(c, y1 - .02, zp + .52), (e - .02, y1 - .02, zp + .52), (e - .02, y0 + .02, zp + .52)], r * .8, 8, bend=.05)
    if b.near:
        b.pipe("HAND RAIL", st, [(a, y1 - .03, high - .02), (a - .10, y1 - .05, high - .02), (a - .10, y0 + .02, high - .02), (a - .10, y0 + .02, Z(1.80))], r * .85, 8, bend=.06)
        b.pipe("CHAIN BAR", "yellow_hose", [(a, y1 - .06, zp + .60), (c, y1 - .06, zp + .60)], .012, 8)
        for q in (a, c):                                                                           # what holds the ladder's foot
            b.pipe("LADDER STAY", st, [(q, y1 - .05, foot + .20), (D(5.46), .78, foot + .14)], .013, 7)
    if v.steps == "both":                                                                          # the same on the right
        b.out += [p.mirrored() for p in b.out[n0:]]
    # the control box, the grease block and the black hose down the stand
    d = D(5.50)
    b.push_buttons(d - .13, .845, Z(.50), "y", 4, 2, "grey", .040)
    b.dial((d - .30, .812, Z(.56)), (0, 1, 0), .040, .55)
    b.hose([(d - .13, .80, Z(.34)), (d + .02, .80, Z(.22)), (d + .05, .60, Z(.18)), (d + .03, .47, .20), (d - .05, .34, .20)], .009)
    b.hose([(D(5.58), .84, Z(1.52)), (D(5.52), .88, Z(1.20)), (D(5.60), .87, Z(.80)), (D(5.58), .80, Z(.34)), (D(5.62), .60, .21), (D(5.62), .40, .20), (D(5.55), .355, .20), (D(5.48), .355, .20)], .022, n=10)
    b.pipe("HOSE END", "steel", [(D(5.55), .355, .20), (D(5.49), .355, .20)], .028, 12)
    if v.additive == "yes":                                                                        # the plasticiser: a white barrel on the platform's rear
        q = (e + .11, y0 + .16, zp + .34)
        b.lathe("ADDITIVE TANK", "plate_white", [(0, .44), (.05, .435), (.055, .40), (.12, .375), (.155, .33), (.160, .20), (.157, .19), (.160, .18), (.155, .04), (.13, .0), (0, 0)], q, "z", 26)
        b.lathe("ADDITIVE CAP", "black", [(0, .49), (.045, .485), (.05, .44), (0, .43)], q, "z", 14)
        b.box("ADDITIVE SHELF", st, (e - .01, e + .27), (y0 + .01, y0 + .31), (zp + .32, zp + .34), .004)
        b.beam("ADDITIVE STAY", st, (e, y0 + .05, zp + .10), (e + .22, y0 + .05, zp + .325), .025, .025)
        b.beam("ADDITIVE STAY", st, (e, y0 + .27, zp + .10), (e + .22, y0 + .27, zp + .325), .025, .025)


# --------------------------------------------------------------------------------------------- all of it
def make(v):
    b, g = Works(v), shape(v)
    b.keep = ("GEARBOX", "GEAR FLANGE", "DRUM MOTOR", "HAND GUARD", "HOPPER POST", "CHUTE ARM", "CHUTE BRACKET", "CHUTE COLUMN", "DRUM ROLLER", "CHUTE PLATE", "PRESSURE BOTTLE", "RACK HOOP", "HATCH LID", "FAN COWL", "CONTROL BOX", "RAM BARREL",
              "RAM ROD") if v.near else ()
    drum(b, v, g)
    drive(b, v, g)
    water(b, v, g)
    D, Z = rear(b, v, g)
    chutes(b, v, g, D, Z)
    if v.loose != "none":
        rack(b, v, g, D)
    way_up(b, v, g, D, Z)
    # the galvanised strip along both rails with its markers: pipes and cables lie under it
    end = D(4.80)
    b.box("CABLE COVER", "galv", (1.02, end), (.445, .54), (-.004, .030), .006, both=True)
    b.box("CABLE COVER", "galv", (1.02, end), (.532, .540), (-.080, .030), .003, both=True)
    for k, d in enumerate(np.linspace(1.3, end - .3, 3)) if b.close else ():
        b.warning(d, .541, -.022, size=.026)
    b.side_markers(.562, -.03, 1.4, end - .1)
    if v.lights in ("beacon", "both"):
        b.box("BEACON FOOT", v.stand, (D(5.80), D(5.92)), (-.84, -.72), (Z(2.43), Z(2.45)), .004)
        b.beacon(D(5.86), -.78, Z(2.45), "body_beacon")
    if v.lights in ("work", "both"):
        b.work_lamp(D(6.52), -.60, Z(1.96), "rear_work", (-.85, 0, -.5))
        b.pipe("LAMP STAY", v.stand, [(D(6.46), -.76, Z(1.84)), (D(6.50), -.60, Z(1.90))], .014, 8)
    if v.camera == "yes" and b.near:
        b.box("CAMERA", "black", (D(5.80), D(5.90)), (-.70, -.62), (Z(2.48), Z(2.54)), .012, 2)
        b.lathe("CAMERA EYE", "glass", [(0, .012), (.020, .008), (.024, 0), (0, 0)], (D(5.91), -.66, Z(2.51)), "x", 12)
        b.pipe("CAMERA STAY", v.stand, [(D(5.85), -.72, Z(2.42)), (D(5.85), -.66, Z(2.49))], .010, 6)
    q = lambda s: tuple([-g.on(s)[0], 0, g.on(s)[2]])                                              # noqa: E731
    b.boxes = [((g.s[2] * .95, g.R * 1.72, g.R * 1.72), q(g.s[2] / 2 + .1)), (((g.T - g.s[2]) * .95, 1.42, 1.42), q((g.s[2] + g.T) / 2)), ((.75, 1.1, .5), (-D(6.35), 0, Z(2.22))), ((.7, .9, .8), (-D(6.15), 0, Z(.70)))]
    if v.style == "modern":
        b.boxes.append(((.62, 1.7, .62), (-.38, 0, 1.52)))
    m = b.done(1)
    for p in m.parts if v.drum_look != "steel" else ():                                            # each in a colour of its own, when one is chosen
        if p.mat == "body" and p.node == "drum":
            p.zone = 5 if p.name.endswith(" STRIPE") else 4
    for p in m.parts:
        if p.mat == "body" and p.name.startswith(("HOPPER", "HOOD", "DISCHARGE HOOD", "CHUTE", "LOOSE", "MOUTH DOOR")):
            p.zone = 6
    return m


def letters(v):
    """The name on the drum, along its lean: the thickest course and a bit of the cones beside it (``lettering.free``'s form, the last number = how it climbs)."""
    if v.drum_look == "steel":
        return []
    g = shape(v)
    a, c = map(g.on, free(v, g))
    return [["drum", -c[0], -a[0], (a[2] + c[2]) / 2 - .40, (a[2] + c[2]) / 2 + .40, math.tan(g.t)]]


def spots(v):
    """Where the user's own logo goes: twice round the drum, on the water tank's ends."""
    g = shape(v)
    a, c = free(v, g)
    m, wide = g.on((a + c) / 2), min(c - a, 1.02 * (g.s[2] - g.s[1]))
    out = [Spot("drum", (-m[0], s * g.R, m[2]), tuple(float(c) * s for c in g.e), tuple(float(c) for c in np.cross((0, s, 0), g.e * s)), wide, .56 if v.drum_look == "fields" else .82, ("round", g.R), "drum") for s in (1, -1)]
    if v.style == "modern":
        r, half, d, z = across(v, g)
        out += [Spot("tank", (-d, s * (half + .13), z), (-s, 0.0, 0.0), (0.0, 0.0, 1.0), 1.06 * r, .92 * r, ("dish", r, .13)) for s in (1, -1)]
    return out


def high(v):
    g = shape(v)
    return max(g.zm - 1.806 + 2.71, g.on(g.s[2], g.R)[2] + .01, 1.90 if v.style == "modern" else 0.0)


def holds(v):
    """What ``tasks/0898/MATERIAL-API.md`` asks of a drum, in the body's own metres (x forward): its axis, a point on it, its mouth; it empties turning left-handed."""
    g = shape(v)
    return {"kind": "DRUM", "node": "drum", "axis": tuple(float(c) for c in g.e), "at": (-g.at[0], 0.0, g.at[2]), "mouth": (-g.dm, 0.0, g.zm), "out": -1,
            "inside": [(float(s), float(r) - .008) for s, r in g.prof], "usual": "Fresh concrete", "m3": round(cubes(v.length), 1)}


def check(v, lay):
    """The long chute is hung together from loose ones: they must be there."""
    if v.chute == "long" and v.loose != "two" and v.pose == "work":
        return (("The long chute at work needs two loose chutes", ("body_loose", "body_chute")),)
    return ()


def _ready(key, label, cab, body, look, second=None, **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, **({"second": second} if second else {}), **more}, {"drum_look": look})


READY = (
    _ready("white_green", "White, a green stripe winds round", "RAL 9016", "RAL 9016", "wind", "RAL 6029", frame="RAL 7043"),
    _ready("yellow_black", "Yellow and black", "RAL 1023", "RAL 1023", "wind", "RAL 9005", frame="RAL 9005", works="RAL 9005"),
    _ready("blue_white", "Blue cab, drum half white, half blue", "RAL 5002", "RAL 9010", "halves", "RAL 5002", frame="RAL 5002", works="RAL 5002"),
    _ready("red_grey", "Red cab, light grey drum with red rings", "RAL 3020", "RAL 7035", "ring", "RAL 3020", frame="RAL 3000", wheels="RAL 9006"),
    _ready("orange_grey", "Orange with grey fields", "RAL 2004", "RAL 2004", "fields", "RAL 7037", frame="RAL 7037", works="RAL 7037"),
    _ready("grey_lime", "Dark grey, lime bands", "RAL 7016", "RAL 7016", "bands", "RAL 6018", frame="RAL 7016", works="RAL 6018"),
    _ready("sand_brown", "Sand and brown", "RAL 8015", "RAL 1015", "bands", "RAL 8015", frame="RAL 8019", works="RAL 8015"),
    _ready("steel_blue", "Blue, the drum bare steel", "RAL 5010", "RAL 5010", "steel", frame="RAL 7043"),
)

O = Option
MODULE = Body("mixer", "Concrete mixer", make, weight=2, version=2, length=(5.75, 7.25, .05, 6.8), over=OVER, clear=.15, high=high, width=lambda v: 2.50, usual={"rear": ("lamps", "underrun")}, gives=("closed", "mixer"), least=lambda v: 12.0,
              fields=(Field("pose", "Chute", (O("road", "Folded away", 9), O("work", "At work", 0))),
                      Field("drum_look", "Drum's paint", (O("plain", "One colour", 5), O("bands", "Slanting bands", 4), O("ring", "Two rings", 2), O("fields", "Fields", 1), O("wind", "A stripe that winds round", 3), O("halves", "Two colours", 2),
                                                          O("steel", "Bare steel", 1))),
                      Field("stand", "Stands and arms", (O("body", "The body's colour", 6), O("grey", "Grey", 2), O("chassis", "The frame's colour", 2))),
                      Field("ladder_look", "Ladder and rails", (O("body", "The body's colour", 5), O("galv", "Galvanised", 3), O("alu", "Aluminium", 2))),
                      Field("steps", "Ladder", (O("left", "Left", 8), O("both", "Both sides", 1))),
                      Field("style", "Water tank", (O("modern", "Across, over the gearbox", 6), O("side", "Upright, at the side", 3))),
                      Field("tank", "Water", (O("large", "650 litres", 5), O("small", "450 litres", 4))),
                      Field("tank_look", "Water tank's look", (O("paint", "Painted", 5), O("white", "White plastic", 2), O("alu", "Aluminium", 3))),
                      Field("additive", "Plasticiser tank", (O("no", "None", 6), O("yes", "On the platform", 3))),
                      Field("hopper", "Hopper", (O("fixed", "Fixed", 5), O("tips", "Tips up to be washed", 3))),
                      Field("lid", "Door on the drum's mouth", (O("no", "None", 9), O("yes", "Shut on the road, open at work", 1))),
                      Field("drive", "Chute's drive", (O("hydraulic", "Hydraulic", 6), O("crank", "Crank by hand", 3))),
                      Field("loose", "Loose chutes", (O("two", "Two", 6), O("one", "One", 3), O("none", "None", 1))),
                      Field("chute", "Chute at work", (O("one", "With one loose piece", 5), O("short", "Without", 3), O("long", "Long, with two", 2))),
                      Field("chute_look", "Loose chutes' look", (O("plastic", "Black plastic", 5), O("steel", "Painted steel", 4))),
                      Field("rack", "Chutes lie", (O("left", "Left", 5), O("right", "Right", 4))),
                      Field("lights", "Lights", (O("both", "Beacon and work light", 5), O("beacon", "Beacon", 2), O("work", "Work light", 2), O("none", "None", 1))),
                      Field("camera", "Camera over the hopper", (O("no", "None", 5), O("yes", "Yes", 3))),
                      Field("used", "Dried concrete", (O("worked", "Some", 6), O("new", "None: new", 2), O("caked", "Much", 2)))),
              check=check, mass=lambda v: 1.6 + .43 * v.bed, asks=("bed",), letters=letters, spots=spots, logo_at=("drum", "tank"), ready=READY,
              painted={"vessel": "Drum", "second": "Drum's second colour", "works": "Hopper and chute"})
