"""Silo for powder: a tank with cones under it (or one that tips), lids on top, the blower and its pipes (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import REAR, SUB, Shop, circle, loft, math, np, oval

R = 1.20


def make(v):
    b, L, tips = Shop(v), v.length, v.style == "tipping"
    n = v.pick(72, 40, 14)
    zc = SUB + .08 + R
    a, c = .20, L - .30
    b.subframe()
    now = -45.0 if tips and v.pose == "tipped" else 0.0
    piv = (L - .45, 0, SUB + .10)

    def ring(r, d=0.0, z=zc):
        return circle(0, z, r, n)

    def tank():
        N = max(2, round(L / 2.4))
        if tips:                                                          # one cone, at the rear, slanting down to the outlet
            cone = 1.5
            st = [(a, ring(R)), (c - cone, ring(R))]
            for t in np.linspace(0, 1, 5)[1:]:
                r = R * (1 - t) + .16 * t
                st.append((c - cone + cone * t, circle(0, zc - (R - r) * .92, r, n)))
            b.shell("SILO", "body", [(d, np.asarray(o)) for d, o in st], .05, .24)
            hoops = np.linspace(a, c - cone, 4)
        else:
            b.shell("SILO", "body", [(a, np.asarray(ring(R))), (c, np.asarray(ring(R)))], .24)
            hoops = np.linspace(a, c, N + 1)
        if b.near:
            for d in hoops:
                b.hoop("SILO HOOP", "body", d, np.asarray(ring(R)), .012, .08)
        N = N if not tips else max(2, round(L / 2.2))
        lid = np.linspace(a, c - (1.3 if tips else 0), N + 1)
        for q, d in enumerate((lid[1:] + lid[:-1]) / 2):
            b.manhole(d, zc + R, .24, 0, "alu", False, f"lid_{q + 1}")
        z = zc + R + .02
        b.grating((a + .15, c - (1.55 if tips else .15)), (.34, .74), z)
        b.box("CATWALK FOOT", "alu", (a + .3, c - (1.6 if tips else .3)), (.52, .56), (zc + R * .88, z - .03), 0)
        with b.move("top_rail", ((a + c) / 2, .72, z), "x", 90.0, 82.0 if v.rail == "down" else 0.0):
            b.handrail([(a + .2, .72), (c - (1.65 if tips else .25), .72)], z, 1.0, "alu")
        if tips:                                                          # the way up lies on the cone
            b.ladder(c - 1.50, -.52, SUB + .62, zc + R + .10, .36, lean=1.42, off=-.02)
            b.flange((c + .05, 0, zc - (R - .16) * .92), "x", .19, .05)
            b.pipe("OUTLET", "alu", [(c + .02, 0, zc - (R - .16) * .92), (c + .16, 0, zc - (R - .16) * .92), (c + .16, 0, zc - (R - .16) * .92 - .25)], .075, 14, bend=.10)
        if b.near:                                                        # the air line along the shell, with its branch and tap to every room
            t = math.radians(-22)
            y, zz = (R + .06) * math.cos(t), zc + (R + .06) * math.sin(t)
            b.pipe("AIR LINE", "alu", [(a + .05, y, zz), (c - (1.55 if tips else .15), y, zz)], .038, 12)
            for d in np.linspace(a + .5, c - (1.8 if tips else .6), 3):
                b.box("PIPE CLAMP", "alu", (d - .02, d + .02), (y - .07, y + .05), (zz - .05, zz + .05), .01)
            b.lathe("SAFETY VALVE", "alu", [(0, 0), (.04, 0), (.04, .08), (.055, .09), (.055, .16), (0, .17)], (a + .5, -.30, zc + R - .04), "z", 14)
            b.lathe("GAUGE", "black", [(0, -.03), (.07, -.03), (.07, .03), (0, .03)], (a + .4, y + .05, zz + .16), "y", 18)

    if tips:
        for s in (1, -1):
            b.box("SILO CRADLE", "chassis", (a + .10, c - .15), (s * .50 - .05, s * .50 + .05), (SUB + .01, SUB + .07), .008) if not now else None
        with b.move("silo", piv, "y", -45.0, now):
            for s in (1, -1):
                b.box("SILO SOLE", "body", (a + .10, c - .05), (s * .50 - .045, s * .50 + .045), (SUB + .07, SUB + .15), .006)
            for d in np.linspace(a + .4, c - 1.7, 3 if b.near else 2):
                low = sorted((y, z) for y, z in circle(0, zc, R + .003, 160) if z < zc - .45 and abs(y) < .86)
                b.sheet("SILO SADDLE", "body", [(-.60, SUB + .14), (.60, SUB + .14), (.86, low[-1][1]), *low[::-1][::3], (-.86, low[0][1])], "front", d - .05, d + .05)
            tank()
        b.lathe("TIP HINGE", "steel", [(0, -.58), (.05, -.58), (.05, .58), (0, .58)], piv, "y", 16)
        b.sheet("HINGE PLATE", "chassis", [(L - .62, -.10), (L - .28, -.10), (L - .36, SUB + .18), (L - .54, SUB + .18)], "side", .56, .585, both=True)
        # the ram stands behind the cab in stages
        x0, z0 = .12, SUB - .02
        t = math.radians(now)
        top = np.array([-.12 + (piv[0]), zc - .2 - piv[2]])
        q = np.array([top[0] * math.cos(t) + top[1] * math.sin(t) - piv[0], -top[0] * math.sin(t) + top[1] * math.cos(t) + piv[2]])
        e = np.array([-q[0], 0, q[1]])
        s0 = np.array([x0, 0, z0])
        for k, r in enumerate((.09, .075, .06)):
            m0, m1 = s0 + (e - s0) * (k / 3 if now else 0), s0 + (e - s0) * ((k + 1) / 3 if now else 1 - .02 * (2 - k))
            b.pipe("TIP RAM", "body" if k == 0 else "chrome", [m0, m1], r, 16)
    else:
        tank()
        N = max(2, min(3, round(L / 2.4)))
        ds = np.linspace(a, c, N + 1)
        for q, d in enumerate((ds[1:] + ds[:-1]) / 2):                    # the cones between the rails, each with its butterfly valve
            w = (c - a) / N * .46
            m = v.pick(40, 24, 10)
            t = np.linspace(0, 2 * np.pi, m, endpoint=False)
            top = np.column_stack([-d + w * np.cos(t), .36 * np.sin(t) * 1.0, np.full(m, SUB + .30)])
            low = np.column_stack([-d + .14 * np.cos(t), .14 * np.sin(t), np.full(m, .0)])
            b.add(loft("SILO CONE", "body", [low, top], True, 40))
            b.pipe("SILO OUTLET", "body", [(d, 0, .01), (d, 0, -.43)], .125, v.pick(28, 16, 8))
            b.flange((d, 0, -.44), "z", .15, .04)
            b.pipe("OUTLET", "alu", [(d, 0, -.46), (d, 0, -.60), (d + .25, 0, -.60)], .055, 12, bend=.08)
        b.pipe("POWDER LINE", "alu", [(ds[0] + .6, 0, -.60), (L - .42, 0, -.60)], .055, 14, bend=.15)
        b.pipe("POWDER LINE", "alu", [(L - .43, 0, -.60), (L - .40, .02, -.585), (L - .30, .30, -.40), (L - .10, .30, -.40)], .055, 14, bend=.08)
        for d in np.linspace(a + .30, c - .30, N + 1):
            low = sorted((y, z) for y, z in circle(0, zc, R + .003, 160) if z < zc - .45 and abs(y) < .86)
            b.sheet("SILO SADDLE", "chassis", [(-.60, SUB), (.60, SUB), (.86, low[-1][1]), *low[::-1][::3], (-.86, low[0][1])], "front", d - .03, d + .03)
    b.valve((L - .06, .30, -.40 if not tips else SUB + .04), "x", .060)
    if not tips:
        b.ladder(L - .10, -.78, .0, zc + R * .80, .36, off=.12)
    b.box("REAR BUMPER", "chassis", (L - .10, L - .02), (-1.20, 1.20), (-.02, .10), .012)
    b.beam("REAR BUMPER ARM", "chassis", (L - .40, .42, .05), (L - .06, .42, .04), .07, .09, both=True)
    for s in (1, -1):
        b.box("SIDE RAIL", "alu", (.15, L - .45), (s * 1.225 - .02, s * 1.225 + .02), (SUB - .03, SUB + .05), .010)
        for d in np.linspace(.4, L - .8, max(3, round(L / 1.3))) if b.near else ():
            b.beam("SIDE RAIL STAY", "chassis", (d, s * .46, SUB - .02), (d, s * 1.205, SUB - .02), .05, .035)
    b.side_markers(1.247, SUB + .01, .5, L - .8)
    b.tape(.4, L - .6, 1.2465, SUB - .015, .018)
    b.tape_rear(L - .018, .30, 1.15, .04)
    b.end_lamps(L - .06, 1.12, .24)
    if not now:
        b.boxes = [((c - a, 2.2, 2.2), (-(a + c) / 2, 0, zc))]
        b.logo = [(s, -(a + c - (1.2 if tips else 0)) / 2, zc, .5 * (c - a), .9, R + .002) for s in (1, -1)]
    return b.done(1)


def high(v):
    return SUB + .08 + 2 * R + .30


_ = oval
MODULE = Body("silo", "Silo for powder", make, weight=0, length=(5.4, 8.8, .05, 7.2), high=high, gives=("closed", "tank", "silo"), usual={"rear": ("lamps", "underrun"), "left": ("blower",)},
              fields=(Field("style", "Shape", (Option("cones", "Lying, cones under it", 5), Option("tipping", "Tipping, one cone", 4))),
                      Field("rail", "Rail on top", (Option("down", "Folded down", 9), Option("up", "Up", 0))), Field("pose", "Stands", (Option("road", "On the road", 9), Option("tipped", "Tipped up", 0)))),
              mass=lambda v: 1.1 + .33 * v.bed, asks=("bed",), least=lambda v: 8.0)
_ = REAR
