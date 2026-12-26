"""Concrete mixer: the drum on its slanting axis turns on two rollers, driven from the front; hopper, chutes, water tank, ladder and platform (task 0883i).

Real ones: a drum of 9 m3 is about 2.30 m thick and 5.6 m long, its hopper 2.5 m over the frame (``tasks/0883/REF-i.md``)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Door, Shop, loft, math, np, onto, plate, revolve, rounded, turn, SIDE

SIZES = {7: (5.20, 2.18), 8: (5.55, 2.26), 9: (5.90, 2.32), 10: (6.25, 2.38), 12: (6.95, 2.42)}          # m3 -> the body's length, the drum's diameter


def lean(L):
    """A longer drum lies flatter, so that the hopper stays under 4.00 m."""
    return float(np.interp(L, [5.2, 5.9, 6.95], [11.5, 11.0, 8.6]))


def make(v):
    b, L = Shop(v), v.length
    D = float(np.interp(L, [s[0] for s in SIZES.values()], [s[1] for s in SIZES.values()]))
    R, tilt = D / 2, lean(L)
    b.subframe(.0, L - .55)
    e = np.array([-math.cos(math.radians(tilt)), 0, math.sin(math.radians(tilt))])         # along the drum, to the rear and up
    base = np.array([-.62, 0, SUB + .16 + R * .86])                                          # the middle of its front end
    S = L - .62 - 1.05                                                                      # its length to the mouth
    k = S / 5.0
    # the outline: (from the front end along the axis, radius)
    prof = [(0.0, 0), (.0, .40), (.03, .52), (.20 * k, .74 * R), (.62 * k, .93 * R), (1.05 * k, R), (2.05 * k, R), (2.55 * k, .97 * R), (3.35 * k, .82 * R), (4.35 * k, .59 * R), (S - .06, .53 * R), (S, .535 * R), (S, .50 * R)]
    Q = onto(e)
    at = lambda s, r=0.0, a=0.0: base + e * s + Q[:, 1] * r * math.sin(a) + Q[:, 2] * r * math.cos(a)                              # noqa: E731
    drum = lambda name, mat, pr, angle=22, n=None: revolve(name, mat, pr, n if n and b.close else v.pick(80, 32, 10), "x", angle)                          # noqa: E731

    def put(p, flip=False):
        b.add(p.moved(Q, base, node="drum"))

    def round_(name, mat, pr, angle=22, n=None):
        p = drum(name, mat, pr, angle, n)
        if np.einsum("ij,ij->i", p.V[p.T[:, 0]], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])).sum() < 0:
            from dataclasses import replace
            p = replace(p, T=p.T[:, ::-1], N=-p.N)
        put(p)
    round_("MIXER DRUM", "body", [(r, s) for s, r in prof] + [(.50 * R, S - .9 * k), (0, S - 1.0 * k)])
    b.doors["drum"] = Door(tuple(float(c) for c in base), tuple(float(c) for c in e), 360.0)
    ridge = lambda s: float(np.interp(s, [p[0] for p in prof[3:]], [p[1] for p in prof[3:]]))                             # noqa: E731
    if b.near:
        for s in (.62 * k, 1.05 * k, 2.05 * k, 2.55 * k, 3.35 * k, 4.35 * k):               # weld seams where its rings meet
            r = ridge(s)
            round_("DRUM SEAM", "body", [(r - .01, s - .016), (r + .006, s - .010), (r + .006, s + .010), (r - .01, s + .016)], 60)
        round_("ROLLER RING", "steel", [(ridge(3.55 * k) - .03, 3.50 * k), (ridge(3.45 * k) + .035, 3.50 * k), (ridge(3.45 * k) + .035, 3.62 * k), (ridge(3.62 * k) - .03, 3.62 * k)], 60)
        # the hatch and the mark of the way it turns: what shows that it turns
        for a in (.6, .6 + math.pi):
            m = at(1.55 * k, R + .004, a) - base
            n = Q[:, 1] * math.sin(a) + Q[:, 2] * math.cos(a)
            F = np.column_stack([e, np.cross(n, e), n])
            o = rounded([(-.24, -.18), (.24, -.18), (.24, .18), (-.24, .18)], .06, 5)
            from ..kit import TOP
            h = plate("DRUM HATCH", "body", o, TOP, -.02, .022, .006).moved(F, base + m, node="drum")
            b.add(h)
            for x in (-.20, .20):
                for y in (-.14, .14):
                    b.add(revolve("HATCH NUT", "steel", [(0, .050), (.018, .050), (.018, .0), (0, .0)][::-1], 6, "z", 30).moved(F, base + m + F @ np.array([x, y, 0]), node="drum"))
        # the two spirals inside, seen in the mouth
        m = v.pick(48, 20, 8)
        for w in (0, math.pi):
            P0, P1 = [], []
            for t in np.linspace(0, 1, m):
                s, a = S - .10 - 1.5 * k * t, w + 2.2 * math.pi * t * .8
                r = ridge(s) - .015
                P0.append(at(s, r, a)), P1.append(at(s, r - .30 * R, a))
            rings = np.stack([np.array(P0), np.array(P1), np.array(P1) + e * .012, np.array(P0) + e * .012], 1)
            b.add(loft("MIXING BLADE", "castiron", rings, True, 40, node="drum"))
    # ---- the front: the drive's stand, its gearbox and motor
    f = base + [0, 0, 0]
    zf = f[2]
    for s in (1, -1):
        b.sheet("DRIVE STAND", "chassis", rounded([(.20, SUB), (.78, SUB), (.60, zf + .20), (.36, zf + .20)], .04, 3), "side", s * .43 - .012, s * .43 + .012, holes=[rounded([(.36, SUB + .16), (.60, SUB + .16), (.52, zf - .15), (.42, zf - .15)], .04, 3)])
    b.box("DRIVE PLATE", "chassis", (.34, .38), (-.44, .44), (SUB, zf + .24), .006)
    n0 = len(b.out)
    b.add(revolve("DRUM GEARBOX", "castiron", [(0, -.40), (.10, -.40), (.12, -.36), (.12, -.22), (.21, -.20), (.24, -.16), (.24, -.04), (.30, -.03), (.30, .01), (0, .01)][::1], v.pick(48, 24, 8), "x", 30))
    p = b.out.pop()
    if np.einsum("ij,ij->i", p.V[p.T[:, 0]], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])).sum() < 0:
        from dataclasses import replace
        p = replace(p, T=p.T[:, ::-1], N=-p.N)
    b.add(p.moved(Q, base))
    del n0
    if b.near:
        for y in (.05, -.06):
            b.hose([(.16, y, zf - .06), (.08, y + .10, zf - .30), (.20, y + .22, SUB + .10), (.55, y + .24, SUB + .04)], .019)
        b.lathe("OIL COOLER", "black", [(0, 0), (.20, 0), (.21, .02), (.21, .14), (0, .14)], (.22, -.72, SUB + .55), "x", 24)
        b.box("OIL COOLER", "alu", (.12, .20), (-.98, -.46), (SUB + .28, SUB + .84), .012)
        b.beam("COOLER STAY", "chassis", (.16, -.60, SUB), (.16, -.60, SUB + .30), .05, .05)
    # ---- the water tank, lying across behind the cab or standing
    if v.style == "modern":
        b.lathe("WATER TANK", "alu", [(0, -.62), (.14, -.60), (.21, -.54), (.22, -.48), (.22, .48), (.21, .54), (.14, .60), (0, .62)], (.27, .0, zf + R * .62), "y", 24)
        wt = (.27, .0, zf + R * .62)
        for y in (.36, -.36):
            b.beam("TANK STAY", "chassis", (.36, y, zf + .10), (.30, y, wt[2] - .18), .06, .05)
            if b.near:
                b.lathe("TANK BAND", "black", [(.222, -.025), (.228, -.025), (.228, .025), (.222, .025)], (wt[0], y, wt[2]), "y", 24)
    else:
        b.box("WATER TANK", "body", (.06, .38), (.52, 1.12), (SUB + .10, SUB + 1.15), .06, 3)
        b.box("WATER TANK FOOT", "chassis", (.10, .34), (.46, 1.0), (SUB, SUB + .10), .006)
    # ---- the rear stand with the rollers, the hopper and the chutes
    sr = 3.56 * k
    c, r = at(sr), ridge(sr) + .035
    zr = c[2] - r * math.cos(math.radians(38))
    dr = -c[0]
    for s in (1, -1):
        y = s * r * math.sin(math.radians(38))
        rp = np.array([dr + .03, y * 1.10, zr - .10 + .0])
        n0 = len(b.out)
        b.add(revolve("DRUM ROLLER", "steel", [(0, -.07), (.115, -.07), (.13, -.055), (.13, .055), (.115, .07), (0, .07)][::1], v.pick(40, 20, 8), "x", 35))
        p = b.out.pop(n0)
        if np.einsum("ij,ij->i", p.V[p.T[:, 0]], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])).sum() < 0:
            from dataclasses import replace
            p = replace(p, T=p.T[:, ::-1], N=-p.N)
        w = c + (Q[:, 1] * s * math.sin(math.radians(38)) * -1 * (-1) + Q[:, 2] * -math.cos(math.radians(38))) * (r + .13)
        w = c + (np.array([0, s, 0.0]) * math.sin(math.radians(38)) - Q[:, 2] * math.cos(math.radians(38))) * (r + .13)
        b.add(p.moved(Q, w, node="roller" + (".L" if s > 0 else ".R")))
        b.doors["roller" + (".L" if s > 0 else ".R")] = Door(tuple(float(x) for x in w), tuple(float(x) for x in e), 360.0)
        for o in (-.10, .10):
            b.sheet("ROLLER STAND", "chassis", rounded([(s * .34, SUB), (s * 1.02, SUB), (w[1] + s * .13, w[2] - .02), (w[1] + s * .06, w[2] + .10), (w[1] - s * .08, w[2] + .08)], .03, 3), "front", -w[0] + o - .010, -w[0] + o + .010)
        b.beam("ROLLER POST", "chassis", (dr + .10, s * .60, SUB), (dr + .10, s * .60, SUB + .02), .10, .10)
        # the frame that carries the hopper
        top = at(S)[2] + .46
        b.beam("REAR POST", "chassis", (dr + .32, s * .74, SUB - .04), (-at(S)[0] + .20, s * .66, top + .02), .08, .08)
        b.beam("HOPPER ARM", "chassis", (-at(S)[0] + .20, s * .69, top + .0), (-at(S)[0] + .20, s * .40, top + .0), .07, .07)
        b.beam("HOPPER ARM", "chassis", (-at(S)[0] + .10, s * .66, top - .30), (-at(S)[0] + .58, s * .50, top + .02), .05, .05)
        b.beam("REAR BRACE", "chassis", (dr - .45, s * .52, SUB + .04), (dr + .42, s * .72, SUB + .62), .06, .06)
        b.beam("REAR FOOT", "chassis", (dr - .3, s * .74, SUB + .04), (dr + .40, s * .74, SUB + .04), .09, .08)
    mouth = at(S)
    dm, zm = -mouth[0], mouth[2]
    b.beam("REAR BRIDGE", "chassis", (dr + .33, -.78, SUB + .05), (dr + .33, .78, SUB + .05), .08, .10)
    # the hopper: a funnel of plate, its rim turned over
    h = [(dm - .12, zm + .10), (dm + .62, zm + .52)]
    m = v.pick(32, 18, 8)
    t = np.linspace(0, 2 * math.pi, m, endpoint=False)
    sq = lambda a, p=2.8: np.sign(a) * np.abs(a) ** (2 / p)                                                          # noqa: E731
    up = np.column_stack([-(dm + .28 + .48 * sq(np.cos(t))), .56 * sq(np.sin(t)), np.full(m, zm + .66)])
    lo = np.column_stack([-(dm + .02 + .20 * np.cos(t)), .24 * np.sin(t), np.full(m, zm + .10)])
    th = .012
    inn = lambda P: P + (P.mean(0) - P) * (th * 2 / .4)                                                             # noqa: E731
    b.add(loft("HOPPER", "body", [lo, up, up + [0, 0, .02], inn(up) + [0, 0, .02], inn(up), inn(lo) + [0, 0, .01]], False, 35))
    if b.near:
        b.add(b_rim := loft("HOPPER RIM", "steel", [up * [1, 1, 1] + (up - up.mean(0)) * .05 + [0, 0, .005], up + (up - up.mean(0)) * .05 + [0, 0, .035], up + [0, 0, .035], up + [0, 0, .005], up + (up - up.mean(0)) * .05 + [0, 0, .005]], False, 60))
        del b_rim
    del h
    # the fixed funnel under the mouth, the swinging chute, two loose ones on their hooks
    b.add(loft("DISCHARGE FUNNEL", "body", [np.column_stack([-(dm + .22 + .34 * np.cos(t)), .50 * np.sin(t), np.full(m, zm - .30)]), np.column_stack([-(dm + .36 + .17 * np.cos(t)), .19 * np.sin(t), np.full(m, zm - .92)]),
                                                 np.column_stack([-(dm + .36 + .155 * np.cos(t)), .175 * np.sin(t), np.full(m, zm - .91)]), np.column_stack([-(dm + .22 + .325 * np.cos(t)), .485 * np.sin(t), np.full(m, zm - .30)])], False, 35))
    for s in (1, -1):
        b.beam("FUNNEL STAY", "chassis", (dm + .05, s * .62, zm - .30), (dm + .16, s * .47, zm - .34), .05, .05)

    def chute(name, L1, w0=.24, w1=.20, mat="steel", deep=.20):
        """A half round trough along -x from 0, its edges rolled."""
        n = v.pick(16, 9, 5)
        a = np.linspace(math.pi, 2 * math.pi, n)
        out = lambda w, x, o=0.0: np.column_stack([np.full(n, x), (w - o) * np.cos(a), (deep - o) * np.sin(a)])                        # noqa: E731
        rings = [np.concatenate([out(w, x), out(w, x, .006)[::-1]]) for w, x in ((w0, .05), (w0, 0), (w1, -L1))]
        b.add(loft(name, mat, rings, True, 40))
        if b.near:
            for s in (1, -1):
                b.pipe("CHUTE EDGE", mat, [(-.05, s * w0, 0), (0, s * w0, 0), (L1, s * w1, 0)], .012, 7)
            for x in (.15, L1 - .1):
                w = w0 + (w1 - w0) * x / L1
                q = np.linspace(math.pi, 2 * math.pi, 9)
                b.pipe("CHUTE BAND", mat, [(x, (w + .005) * math.cos(t0), (deep + .005) * math.sin(t0)) for t0 in q], .010, 5)
    work = v.pose == "work"
    zc = zm - .98
    hinge = np.array([dm + .36, 0, zc])
    R1 = turn("z", 0.0 if work else 82.0) @ turn("y", -24.0 if work else 20.0) if work else turn("z", 78.0) @ turn("y", 6.0)
    with b.move("chute", hinge, "z", 180.0, 0.0):
        with b.set_at(hinge, R1):
            chute("CHUTE", 1.15)
        b.lathe("CHUTE PIVOT", "steel", [(0, -.32), (.05, -.32), (.05, .0), (0, .0)], (hinge[0] - .26, 0, zc + .02), "z", 14)
    b.beam("CHUTE ARM", "chassis", (dr + .33, 0, zc - .20), (hinge[0] - .24, 0, zc - .20), .10, .10)
    b.beam("CHUTE ARM", "chassis", (dr + .33, 0, SUB + .05), (dr + .33, 0, zc - .16), .10, .10)
    if b.near:
        for q in range(2 if not work else 1):
            with b.set_at((dr + .02 - .0, -1.02 - .0 * q, SUB + .30 + .26 * q), turn("z", 0) @ turn("x", -90.0)):
                chute("LOOSE CHUTE", .95, .21, .19)
        b.box("CHUTE HOOK", "chassis", (dr + .30, dr + .34), (-1.12, -.70), (SUB + .05, SUB + .10), 0)
        b.box("CHUTE HOOK", "chassis", (dr + .80, dr + .84), (-1.12, -.70), (SUB + .05, SUB + .10), 0)
    # ---- the way up: ladder, platform, rail round the hopper
    zp = zm - .10
    dp = dm + .05
    b.grating((dp, dp + .72), (.66, 1.16), zp)
    b.beam("PLATFORM STAY", "chassis", (dp + .06, .60, zp - .06), (dp + .06, 1.14, zp - .06), .05, .05)
    b.beam("PLATFORM STAY", "chassis", (dp + .66, .52, zp - .06), (dp + .66, 1.14, zp - .06), .05, .05)
    b.handrail([(dp + .02, 1.14), (dp + .70, 1.14)], zp, .92, "galv")
    b.ladder(dp + .74, .92, .10, zp + .02, .36, mat="galv", off=.0)
    if b.near:
        for y in (.74, 1.10):
            b.pipe("LADDER GRIP", "galv", [(dp + .74, y, zp), (dp + .74, y, zp + .92), (dp + .70, y, zp + .92)], .017, 8, bend=.03)
        # water: gauge glass, hose with its gun, taps
        b.reel((dr + .52, .98, SUB + .42), .44, .20, .12, .024, .9, "galv", "red_hose", "y", thick=.008, node="hose_reel")
        b.beam("REEL STAY", "chassis", (dr + .52, .76, SUB + .08), (dr + .52, .88, SUB + .42), .05, .05)
        b.panel(L - .62, -.86, .42, "-x", .30, .42)
        b.beam("PANEL STAY", "chassis", (L - .70, -.86, SUB - .02), (L - .70, -.86, .30), .05, .05)
        b.beam("PANEL STAY", "chassis", (dr + .30, -.80, SUB + .02), (L - .70, -.86, SUB + .02), .05, .05)
    # ---- mudguards run along the drum: a bent plate each side with the markers
    for s in (1, -1):
        b.box("SIDE RAIL", "alu", (.45, dr + .05), (s * 1.215 - .015, s * 1.215 + .015), (SUB - .04, SUB + .04), .008)
        for d in np.linspace(.6, dr - .1, 4) if b.near else ():
            b.beam("SIDE RAIL STAY", "chassis", (d, s * .46, SUB - .04), (d, s * 1.20, SUB - .04), .05, .035)
    b.side_markers(1.2315, SUB - .0, .6, dr - .1)
    b.beacon(dm + .62, -.60, zm + .68, "body_beacon")
    b.work_lamp(dm + .30, -.66, zm + .30, "rear_work")
    b.box("BEACON FOOT", "chassis", (dm + .57, dm + .67), (-.66, -.50), (zm + .655, zm + .68), .004)
    b.boxes = [((S * .55, D * .86, D * .86), tuple(at(1.6 * k))), ((S * .4, D * .62, D * .60), tuple(at(3.7 * k))), ((.9, 1.1, .5), (-(dm + .28), 0, zm + .42))]
    _ = SIDE
    return b.done(1)


def high(v):
    L = v.length
    D = float(np.interp(L, [s[0] for s in SIZES.values()], [s[1] for s in SIZES.values()]))
    zm = SUB + .16 + D / 2 * .86 + (L - 1.67) * math.sin(math.radians(lean(L)))
    return max(zm + .68 + .15, SUB + .16 + D / 2 * 1.86 + .45 * math.sin(math.radians(lean(L))) / math.sin(math.radians(11.0)))


MODULE = Body("mixer", "Concrete mixer", make, weight=0, length=(5.2, 6.95, .05, 5.9), high=high, width=lambda v: 2.50, usual={"rear": ("lamps",)}, gives=("closed", "mixer"), least=lambda v: 12.0,
              fields=(Field("style", "Looks", (Option("modern", "Water tank on top", 6), Option("side", "Water tank at the side", 4))), Field("pose", "Chute", (Option("road", "Folded to the side", 9), Option("work", "At work", 0)))),
              mass=lambda v: 1.5 + .43 * v.bed, asks=("bed",))
