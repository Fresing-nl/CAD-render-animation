"""The silo for cement, lime, flour or pellets (0883i, made again in 0894e): a lying tube with cones welded into its belly, air to every cone, one product pipe; or a tube that
tips on a telescopic cylinder and empties through one cone at its rear. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)`` as in ``_special``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._special import SUB, bar
from ._vessel import above, out_of, section, top_at, two_coloured, wide_at, within, wrapped, zones
from ._works import Part, auto_smooth, facing, math, np, rect, turn

R, LOW = 1.10, .52                                                               # the tube, its belly over the frame
TIP, TAIL = 45.0, 1.75


def shape(v):
    tips = v.style == "tipping"
    L, r = v.length, 1.14 if tips else R
    z0 = SUB + .20 if tips else LOW
    g = SimpleNamespace(L=L, tips=tips, R=r, z0=z0, z1=z0 + 2 * r, zm=z0 + r, a=.36 if tips else .52, c=L - (TAIL + .30 if tips else .60))
    g.o = section("round", 2 * r, z0, 2 * r, v.pick(96, 44, 18), 2.0)
    span = g.c - g.a
    n = max(2, round(span / 2.05))
    g.cut = g.zm - .13                                                              # under this height the tube goes over into its cones
    g.cones = [] if tips else [g.a + span * (k + .5) / n for k in range(n)]
    m = max(2, round(span / 1.9)) if tips else n
    g.lids = [g.a + span * (k + .5) / m for k in range(m)]
    g.walk = g.z1 + .055
    g.pivot = (L - .52, 0.0, SUB + .06)
    g.band = [(g.zm - .10, g.zm + .30)] if v.livery == "band" else [(g.zm + .62, 99.0)] if v.livery == "roof" else ()
    return g


def tube(b, v, g):
    skin = "alu" if v.finish == "bright" else "body"
    band = g.band if skin == "body" else ()
    n = max(2, round((g.c - g.a) / 1.6))
    rings = np.linspace(g.a, g.c, n + 1)[1:-1]
    b.hull("SILO", skin, g.o, g.a, g.c, .30, bands=band, rings=rings) if not g.tips else tipping(b, v, g, skin, band, rings)
    for d in np.linspace(g.a + .02, g.c - .02, len(g.lids) + 1) if b.near else ():       # stiffeners: flat rings where the walls between the rooms stand
        b.ring("SILO RING", skin, float(d), g.o, .012, .07)
    if band and b.close:
        on = lambda x, z: np.logical_or.reduce([(z > lo) & (z < hi) for lo, hi in band])                                              # noqa: E731
        b.out = two_coloured(two_coloured(b.out, "SILO WELD", on), "SILO RING", on)


def tipping(b, v, g, skin, band, rings):
    b.hull("SILO", skin, g.o, g.a, g.c, 0, front=.20, bands=band, rings=rings, bead=False)
    e = TAIL
    small = section("round", .40, g.z0 + .015, .40, len(g.o), 2.0)
    N2 = out_of(g.o)
    k = (g.o - [0, g.zm]) @ [0, 1.0] / g.R                                                       # -1 at its lowest line, 1 at its top
    fall = (g.R * (1 + k) - .20 * (1 + k)) / e
    N = np.column_stack([-fall, N2])
    N /= np.linalg.norm(N, axis=1)[:, None]
    A, B = np.column_stack([np.full(len(g.o), -g.c), g.o]), np.column_stack([np.full(len(g.o), -(g.c + e)), small])
    V, M = np.concatenate([A, B]), np.concatenate([N, N])
    m = len(g.o)
    i, j = np.arange(m), (np.arange(m) + 1) % m
    T = np.concatenate([np.stack([i, j, j + m], 1), np.stack([i, j + m, i + m], 1)])
    b.add(Part("SILO CONE", skin, V, facing(V, T, M), M))
    b.lathe("SILO FLANGE", "steel", [(0, -.03), (.26, -.03), (.26, .0), (.255, .004), (.255, .008), (.26, .012), (.26, .042), (0, .042)], (g.c + e, 0, g.z0 + .215), "x", 24)
    if b.near:
        b.bolts([(g.c + e + .03, .235 * math.cos(t), g.z0 + .215 + .235 * math.sin(t)) for t in np.arange(12) * math.pi / 6], "x", .013)


def outlet_cones(b, v, g, skin):
    """The belly: from its middle down the tube goes over into steep cones that meet in valleys, so that all powder runs to an outlet; on each a flange, a butterfly valve,
    the air ring round its foot; a leg under each valley."""
    lo, r0 = SUB + .02, .15
    b.out, rim = above(b.out, "SILO", g.cut)
    rim = np.unique(rim[:, :2].round(5), axis=0) * (-1, 1)                                         # the tube's outline there, (d, y)
    mid = np.array([(g.a + g.c) / 2, 0])
    rim = rim[np.argsort(np.arctan2(*(rim - mid).T[::-1]))]
    A, E = rim, np.roll(rim, -1, 0) - rim
    ends = [-9.0, *[(p + q) / 2 for p, q in zip(g.cones, g.cones[1:])], 99.0]
    step, n = 1 / math.tan(math.radians(40)), v.pick(112, 48, 16)

    def far(at, t):
        """How far from a cone's middle its room ends in a direction, and whether that is the tube's own side."""
        u = np.array([math.cos(t), math.sin(t)])
        den = u[0] * E[:, 1] - u[1] * E[:, 0]
        w = A - at
        with np.errstate(divide="ignore", invalid="ignore"):
            r, s = (w[:, 0] * E[:, 1] - w[:, 1] * E[:, 0]) / den, (w[:, 0] * u[1] - w[:, 1] * u[0]) / den
        side = r[(s >= -1e-6) & (s <= 1 + 1e-6) & (r > 0)].min()
        k = g.cones.index(at[0])
        wall = min([(e - at[0]) / u[0] for e in ends[k:k + 2] if (e - at[0]) * u[0] > 1e-9], default=99)
        return (side, True) if side <= wall + 1e-4 else (wall, False)
    g.foot = lambda r: lo + (r - r0) * min(step, (g.cut - .05 - lo) / (r - r0)) if r > r0 else lo
    for d in g.cones:
        at = np.array([d, 0.0])
        corners = [math.atan2(s * wide_at(g.o, g.cut), e - d) for e in ends if abs(e - d) < 3 for s in (1, -1)]
        ts = np.unique(np.round([*np.linspace(-math.pi, math.pi, n + 1)[:-1], *corners], 6))
        rs = [far(at, t) for t in ts]
        dirs = np.array([(math.cos(t), math.sin(t)) for t in ts])
        G = np.array([[(-(d + u * r0), w * r0, lo), (-(d + u * r), w * r, g.foot(r))] for (u, w), (r, _s) in zip(dirs, rs)]).transpose(1, 0, 2)
        slope = np.array([(g.foot(r) - lo) / (r - r0) for r, _s in rs])
        N = np.column_stack([-dirs[:, 0] * slope, dirs[:, 1] * slope, np.full(len(ts), -1.0)])
        N = np.stack([N / np.linalg.norm(N, axis=1)[:, None]] * 2)
        V, M = G.reshape(-1, 3), N.reshape(-1, 3)
        b.add(Part("SILO CONE", skin, V, facing(V, wrapped(2, len(ts)), M), M))
        T, m = [], len(ts)
        for i in range(m):
            if rs[i][1] and rs[(i + 1) % m][1]:
                T += [(i, (i + 1) % m, (i + 1) % m + m), (i, (i + 1) % m + m, i + m)]
        up = G[1] * (1, 1, 0) + (0, 0, g.cut)
        V = np.concatenate([G[1], up])
        M = np.tile(np.column_stack([-dirs[:, 0], dirs[:, 1], np.zeros(m)]), (2, 1))
        T = np.array(T)
        u, k = np.unique(T, return_inverse=True)
        b.add(Part("SILO SIDE", skin, *auto_smooth(V[u], facing(V[u], k.reshape(-1, 3), M[u]), 40)))
        if b.close:                                                                      # the seams: where the cone meets the side, and the valley to the next one
            for run in np.split(np.arange(2 * m), np.nonzero(np.diff([rs[i % m][1] for i in range(2 * m)]))[0] + 1)[1:-1]:
                run = run % m
                if len(run) > 1:
                    q = G[1][run]
                    b.add(bar("CONE WELD", skin, [tuple(p) for p in q], [(-.004, -.009), (.004, -.004), (.004, .004), (-.004, .009)], [tuple(N[1][i]) for i in run], angle=60))
        b.lathe("CONE FLANGE", "steel", [(0, lo - .02), (.185, lo - .02), (.185, lo), (.18, lo + .004), (.185, lo + .008), (.185, lo + .028), (0, lo + .028)], (d, 0, 0), "z", 22)
        b.lathe("BUTTERFLY VALVE", "castiron", [(0, -.10), (.15, -.10), (.15, -.075), (.12, -.07), (.12, .02), (.15, .03), (.15, .10), (0, .10)], (d, 0, 0), "z", 22) if b.near else None
        if b.near:
            b.pipe("AIR RING", "alu", [(d + .24 * math.cos(t), .24 * math.sin(t), lo + .10) for t in np.linspace(0, 2 * math.pi, 17)], .017, 6)
            b.pipe("VALVE SHAFT", "steel", [(d, .10, .045), (d, 1.10, .045)], .012, 6)                         # its lever is worked from the side
            b.beam("VALVE LEVER", "red_hose", (d, 1.10, .055), (d - .20, 1.115, .095), .010, .032, .003)


def legs(b, v, g):
    """A web under each valley and each end, cut to the cones, on a foot over both rails; a hole to pass pipes through, flanges at its edges."""
    under = lambda d, y: g.foot(min(math.hypot(d - c, y) for c in g.cones)) - .004                  # noqa: E731
    for d in (g.a + .02, *[(p + q) / 2 for p, q in zip(g.cones, g.cones[1:])], g.c - .02):
        ys = np.linspace(-.86, .86, 25 if b.close else 9 if b.near else 3)
        top = [(float(y), under(d, y)) for y in ys]
        out = [(-.53, SUB + .012), (.53, SUB + .012), (.86, top[-1][1] - .16), *top[::-1], (-.86, top[0][1] - .16)]
        zh = (SUB + top[len(top) // 2][1]) / 2 + .04
        hole = [(.26 * math.cos(t), zh + .26 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]
        b.sheet("SADDLE", "body", out, "front", d - .005, d + .005, holes=[hole])
        if b.near:
            b.box("SADDLE FOOT", "body", (d - .10, d + .10), (.33, .56), (SUB, SUB + .014), 0, both=True)
            b.beam("SADDLE FLANGE", "body", (d, .535, SUB + .014), (d, .865, top[-1][1] - .15), .09, .010, 0, both=True)
            b.lathe("SADDLE HOLE", "body", [(.255, -.022), (.265, -.022), (.265, .022), (.255, .022)], (d, 0, zh), "x", 24) if b.close else None


def piping(b, v, g):
    z = -.15
    b.pipe("PRODUCT PIPE", "alu", [(g.cones[0] - .20, 0, z), (g.L - .55, 0, z), (g.L - .32, .28, z + .02), (g.L - .07, .28, z + .02)], .062, 18, bend=.20)
    b.camlock((g.L - .07, .28, z + .02), (-1, 0, 0), .058, "black")
    # the air: from the blower along the left foot of the tube, a tap and a hose to every cone, one pipe up into the top
    y, za = .98, LOW + .02
    for s in (1,):
        b.pipe_run("AIR PIPE", "alu", [(g.a - .10, y, .16), (g.a - .10, y, za), (g.c + .06, y, za)], .040, .13, (.12, .6))
    for d in g.cones:
        b.tap((d + .30, y, za - .075), (0, 0, 1), .030, "yellow_hose")
        b.hose([(d + .30, y, za - .13), (d + .28, y - .06, SUB + .20), (d + .24, .55, SUB + .10), (d + .16, .24, SUB + .12)], .020, "rubber", 8)
    q = g.a + .30
    b.pipe_run("AIR PIPE", "alu", [(q, y, za + .02), (q, g.R + .09, za + .16), (q, g.R + .09, g.zm + .30), (q, .62, g.z1 + .02), (q, .30, g.z1 + .08), (q, .30, g.z1 - .06)], .036, .20, (.45,)) if b.near else None
    for zz in (g.zm - .30, g.zm + .15) if b.near else ():
        b.box("PIPE CLIP", "alu", (q - .045, q + .045), (wide_at(g.o, zz) - .02, g.R + .13), (zz - .014, zz + .014), .003)
    b.dial((g.a + .62, y + .06, za + .10), (0, 1, 0), .050, .35)
    if b.near:
        b.pipe("GAUGE STEM", "brass", [(g.a + .62, y, za), (g.a + .62, y + .04, za + .10)], .009, 6)


def on_top(b, v, g):
    z, up = g.z1 - .012, v.rail == "up"
    skin = "alu" if v.finish == "bright" else "body"
    for k, d in enumerate(g.lids):
        b.swing_lid(float(d), 0, z, k + 1, .245, .085, "alu", v.lids == "open", 6)
    if b.near:
        d = g.lids[0] + .62
        b.lathe("SAFETY VALVE", "brass", [(0, .19), (.022, .19), (.022, .15), (.040, .14), (.040, .08), (.028, .07), (.028, -.03), (0, -.03)], (d, -.20, z), "z", 12)
        b.lathe("SAFETY VALVE", "brass", [(0, .19), (.022, .19), (.022, .15), (.040, .14), (.040, .08), (.028, .07), (.028, -.03), (0, -.03)], (d + .16, -.20, z), "z", 12)
    y0, y1 = .34, .68
    d0, d1 = g.a + .12, g.c - .04
    b.gangway((d0, d1), (y0, y1), g.walk, "alu")
    if b.near:
        for d in np.arange(d0 + .15, d1, .85):
            for y in (y0 + .012, y1 - .012):
                b.box("GANGWAY FOOT", skin, (d - .025, d + .025), (y - .003, y + .003), (top_at(g.o, y) - .02, g.walk - .02), 0)
    b.folding_rail(d0 + .05, d1 - .05, y1 - .02, g.walk + .02, up, 1.0, "alu", 84.0)


def along(b, v, g):
    d0, d1 = g.a - .06, (g.L - .42)
    if v.apron == "panel" and not g.tips:
        y, z0, z1 = 1.235, .02, LOW + .28
        w = y - .24
        for s in (1, -1):
            n0, had = len(b.out), dict(b.doors)
            n = max(2, round((d1 - d0) / 1.9))
            step = (d1 - d0) / n
            for k in range(n):
                a, c = d0 + k * step + .003, d0 + (k + 1) * step - .003
                b.sheet("APRON", "body", rect(a, z0, c, z1, 0), "side", y - .022, y, .004)
                for t in (a + .22, c - .22) if b.near else ():
                    b.box("APRON HINGE", "steel", (t - .05, t + .05), (y - .012, y + .008), (z1 - .050, z1 + .004), .003)
                    b.latch(t, y, z0 + .06)
            b.sheet("APRON SHELF", "alu", rect(d0, w, d1, y - .004, 0), "top", z1 - .006, z1 - .002)
            if s < 0:
                b.flip(n0, had)
        for d in np.linspace(d0 + .3, d1 - .3, max(3, round((d1 - d0) / 1.2))) if b.near else ():
            b.beam("APRON ARM", "chassis", (d, .46, SUB - .05), (d, y - .03, SUB - .02), .05, .05, .004, both=True)
            b.beam("APRON POST", "chassis", (d, y - .040, z0 + .03), (d, y - .040, z1 - .02), .04, .03, .003, both=True)
            b.beam("APRON POST", "chassis", (d, y - .040, z1 - .028), (d, w + .01, z1 - .028), .04, .03, .003, both=True)
            b.beam("APRON POST", "chassis", (d, w + .02, z1 - .04), (d, .50, SUB + .02), .04, .03, .003, both=True)
        b.tape(d0 + .03, d1 - .03, y + .0015, z0 + .13, .05)
        b.side_markers(y, z0 + .20, d0 + .45, d1 - .45)
    elif v.apron == "hoses":
        b.hose_rack(d0 + .04, d1 - .10, "alu", z=SUB + .06)
        b.side_markers(1.2405, SUB + .01, d0 + .5, d1 - .5)
        b.tape(d0 + .1, d1 - .2, 1.2415, SUB + .005, .045)
    else:
        z = SUB - .01
        b.box("SIDE RAIL", "alu", (d0, d1), (1.20, 1.238), (z - .05, z + .05), .012, 2, both=True)
        for d in np.linspace(d0 + .1, d1 - .1, max(3, round((d1 - d0) / 1.1))) if b.near else ():
            b.beam("SIDE RAIL STAY", "chassis", (d, .46, z), (d, 1.205, z), .05, .040, .004, both=True)
        b.tape(d0 + .06, d1 - .06, 1.2395, z, .05)
        b.side_markers(1.238, z, d0 + .4, d1 - .4)


def rear(b, v, g):
    L, z = g.L, .03
    b.box("REAR BEAM", "body", (L - .13, L - .05), (-1.20, 1.20), (z - .055, z + .055), .012, 2)
    b.beam("REAR BEAM ARM", "chassis", (g.L - 1.0, .425, .05), (L - .12, .425, .05), .07, .10, .004, both=True)
    b.end_lamps(L - .055, 1.13, .19)
    if b.near:
        b.box("LAMP POST", "body", (L - .085, L - .065), (1.10, 1.15), (z, .25), 0, both=True)
    for s in (1, -1):
        y0, y1 = sorted((s * .62, s * 1.17))
        b.box("BOARD PLATE", "alu", (L - .050, L - .044), (y0, y1), (z - .052, z + .052), 0)
        if b.near:
            b.stripes("front", (y0 + .004, y1 - .004), (z - .048, z + .048), L - .044, lean=s, out=-1)


def way_up(b, v, g):
    """The ladder: on the left flank behind the cab, following the tube, or upright at the rear."""
    if v.ladder == "front":
        r, y = g.R + .10, 1.19
        t = np.radians([20, 38, 56])
        line = [(y, SUB - .04 if not g.tips else SUB + .12), (y, g.zm + .22), *[(r * math.cos(a), g.zm + r * math.sin(a)) for a in t]]
        d = g.a + (.62 if not g.tips else .30)
        b.side_ladder(d, line, "alu")
        for q in (d - .18, d + .18) if b.near else ():
            b.pipe("LADDER STAY", "alu", [(q, y, g.zm + .02), (q, wide_at(g.o, g.zm + .02) - .01, g.zm + .02)], .010, 6)
            b.pipe("LADDER STAY", "alu", [(q, y, SUB + .06), (q, .50, SUB + .06)], .012, 6) if not g.tips else b.pipe("LADDER STAY", "alu", [(q, y, SUB + .20), (q, wide_at(g.o, g.z0 + .35), g.z0 + .36)], .012, 6)
            b.pipe("LADDER GRIP", "alu", [(q, r * math.cos(t[2]), g.zm + r * math.sin(t[2])), (q, .74, g.walk + .16), (q, .62, g.walk + .16), (q, .62, g.walk)], .015, 8, bend=.05)
    elif not g.tips:
        d = g.L - .09
        b.ladder(d, -.72, .08, g.walk - .02, .36, "rear", "alu", off=.10)
        for q in (-.90, -.54) if b.near else ():
            for z in (g.zm + .30, g.cut - .02):
                b.pipe("LADDER STAY", "alu", [(d - .02, q, z), (g.c - .04, q, z)], .012, 6)
            b.pipe("LADDER GRIP", "alu", [(d, q, g.walk - .03), (d, q, g.walk + .12), (d - .55, q, g.walk + .12), (d - .55, q, top_at(g.o, abs(q)) - .02)], .015, 8, bend=.10)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("SILO RING", "SILO CONE", "SILO SIDE", "SADDLE", "LID", "LID NECK", "HAND RAIL", "RAIL POST", "APRON", "TIP RAM", "LADDER", "PRODUCT PIPE", "AIR PIPE", "SUCTION HOSE", "HOSE TRAY") if b.near else ()
    skin = "alu" if v.finish == "bright" else "body"
    b.subframe(.05, g.L - .12)
    if g.tips:
        up = v.pose == "tipped"
        with b.move("silo", g.pivot, "y", -TIP, -TIP if up else 0.0):
            tube(b, v, g)
            on_top(b, v, g)
            way_up(b, v, g)
            for d in np.linspace(g.a + .45, g.c - .25, max(3, round((g.c - g.a) / 1.5))):
                b.saddle(d, g.o, "body", .15, .30)
            b.box("SILO SOLE", "body", (g.a + .15, g.L - .40), (.37, .49), (SUB + .012, SUB + .11), .008, both=True)
            b.sheet("HINGE EYE", "body", [(g.L - .64, SUB + .11), (g.L - .40, SUB + .11), (g.L - .44, SUB - .02), (g.L - .60, SUB - .02)], "side", .50, .53, both=True)
            # the outlet: a tee with the air pipe that blows it on, the hose coupling
            zt, e = g.z0 + .215, g.c + TAIL
            b.pipe_run("PRODUCT PIPE", "alu", [(e + .03, 0, zt), (e + .17, 0, zt), (e + .17, 0, zt - .16), (e + .17, .32, zt - .16)], .058, .12)
            b.camlock((e + .17, .34, zt - .16), (0, 1, 0), .060, "black")
            b.tap((e + .06, 0, zt), (1, 0, 0), .070, "red_hose")
            b.pipe_run("AIR PIPE", "alu", [(g.a + .10, -1.0, g.z0 + .32), (g.c + .1, -1.0, g.z0 + .32), (e - .15, -.32, g.z0 + .26), (e + .17, -.25, zt - .16), (e + .17, 0, zt - .16)], .036, .16, (.4,))
            head = np.array([.17, 0, g.zm - .25])
            b.lathe("RAM HEAD", "steel", [(0, -.16), (.05, -.16), (.05, .16), (0, .16)], tuple(head), "y", 14)
            b.sheet("RAM PLATE", "body", [(.10, g.zm - .36), (g.a + .02, g.zm - .55), (g.a + .02, g.zm + .05), (.10, g.zm - .14)], "side", .11, .13, both=True)
        w = np.array([-head[0], 0, head[2]])
        c = np.array([-g.pivot[0], 0, g.pivot[2]])
        q = turn("y", -TIP if up else 0) @ (w - c) + c
        b.ram_stages((.17, 0, -.16), (-q[0], 0, q[2]), up)
        b.lathe("RAM FOOT", "steel", [(0, -.42), (.045, -.42), (.045, .42), (0, .42)], (.17, 0, -.16), "y", 14)
        b.lathe("TIP HINGE", "steel", [(0, -.58), (.045, -.58), (.045, .58), (0, .58)], g.pivot, "y", 16)
        b.sheet("HINGE PLATE", "chassis", [(g.L - .72, -.20), (g.L - .32, -.20), (g.L - .42, SUB + .14), (g.L - .62, SUB + .14)], "side", .55, .575, both=True)
    else:
        tube(b, v, g)
        outlet_cones(b, v, g, skin)
        on_top(b, v, g)
        way_up(b, v, g)
        piping(b, v, g)
        legs(b, v, g)
    along(b, v, g)
    rear(b, v, g)
    if v.used != "new":
        dusty(b, v, g, skin)
    if not (g.tips and v.pose == "tipped"):
        b.boxes = [((g.c - g.a, 2 * g.R * .95, 2 * g.R * .95), (-(g.a + g.c) / 2, 0, g.zm))]
        b.logo = [(s, -(g.a + g.c) / 2, g.zm + .1, .6 * (g.c - g.a), .7, g.R + .002) for s in (1, -1)] if g.tips else [(s, -(g.a + g.c) / 2, g.zm + .2, .6 * (g.c - g.a), .6, g.R + .002) for s in (1, -1)]
    return zones(b.done(1), [("SILO STRIPE", 5), ("SILO WELD STRIPE", 5), ("SILO RING STRIPE", 5), ("SILO SOLE", 6), ("SILO CONE", 5 if v.livery == "roof" else 4), ("SILO", 4), ("CONE WELD", 5 if v.livery == "roof" else 4), ("GANGWAY FOOT", 4), ("", 6)])


def dusty(b, v, g, skin):
    """What spilled beside the lids and ran down in the rain."""
    o, N2 = g.o, out_of(g.o)
    k = [i for i in range(len(o) // 4, len(o) // 2 + 1) if o[i, 0] < .95]
    much, node = (.12 if v.used == "worked" else .32), "silo" if g.tips else "body"
    for q, d in enumerate(g.lids):
        for s in (1, -1):
            G = np.array([[(-(d + w), s * o[i, 0], o[i, 1]) for w in np.linspace(-.30, .30, 11)] for i in k[::-1]])
            N = np.array([[(0, s * N2[i, 0], N2[i, 1])] * 11 for i in k[::-1]])
            if g.tips and v.pose == "tipped":
                c, Q = np.array([-g.pivot[0], 0, g.pivot[2]]), turn("y", -TIP)
                G, N = (G - c) @ Q.T + c, N @ Q.T
            b.runs(G, N, much * 2, 3 + 2 * q + s, lambda w: (1 - abs(2 * w - 1)) ** .5, "dried", node, "DUST RUN", .035)


def cubes(v):
    """Cubic metres it holds."""
    g = shape(v)
    return round(math.pi * g.R ** 2 * (g.c - g.a + (TAIL / 3 if g.tips else .40)) * (.97 if g.tips else .84), 1)


def high(v):
    g = shape(v)
    return max(g.walk + .165, g.z1 + .17)


def letters(v):
    g = shape(v)
    if g.tips and v.pose == "tipped":
        return []
    lo, hi = {"band": (g.zm - .09, g.zm + .29)}.get(v.livery, (g.zm - (.22 if g.tips else .08), g.zm + (.26 if g.tips else .40)))
    a = g.a + (.95 if v.ladder == "front" and not g.tips else .62 if v.ladder == "front" else .15)
    return [["side", -(g.c - .15), -a, lo, hi, 0.0]]


def check(v, lay):
    if v.pose == "tipped" and v.style != "tipping":
        return (("A silo with cones stays lying: only the tipping one tips up", ("body_pose", "body_style")),)
    if v.style == "tipping" and v.apron != "rail":
        return (("Panels and hose trays stand in the way of a silo that tips", ("body_apron", "body_style")),)
    if v.style == "tipping" and v.ladder == "rear":
        return (("At the rear of a tipping silo is its cone: the ladder stands behind the cab", ("body_ladder", "body_style")),)
    return ()


def _ready(key, label, cab, tank, second, works, livery, finish="paint", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tank, "vessel": tank, "second": second, "works": works, **more}, {"livery": livery, "finish": finish})


READY = (
    _ready("white", "All white", "RAL 9016", "RAL 9016", "RAL 5015", "RAL 9016", "plain", frame="RAL 7021"),
    _ready("alu_blue", "Bare aluminium, blue cab", "RAL 5010", "RAL 9016", "RAL 5010", "RAL 5010", "plain", "bright", frame="RAL 7021"),
    _ready("blue_roof", "White, blue on top and below", "RAL 5015", "RAL 9016", "RAL 5015", "RAL 5015", "roof", frame="RAL 7021"),
    _ready("yellow_blue", "Yellow with a blue band", "RAL 1023", "RAL 1023", "RAL 5010", "RAL 1023", "band", frame="RAL 5010"),
    _ready("green_white", "White, green band and panels", "RAL 6029", "RAL 9016", "RAL 6029", "RAL 6029", "band", frame="RAL 6005"),
    _ready("red_grey", "Light grey, red cab", "RAL 3020", "RAL 7035", "RAL 3020", "RAL 3020", "plain", frame="RAL 7043"),
)

O = Option
MODULE = Body("silo", "Silo for powder", make, weight=1, version=2, length=(5.4, 8.8, .05, 7.2), high=high, gives=("closed", "tank", "silo"), usual={"rear": ("lamps", "underrun"), "left": ("blower",)},
              standing=lambda v: v.pose == "tipped", check=check, letters=letters, ready=READY, painted={"vessel": "Tank", "second": "Band or top", "works": "Panels and frames"},
              fields=(Field("style", "Shape", (O("cones", "Lying, cones under it", 6), O("tipping", "Tipping, one cone", 3))),
                      Field("finish", "Outside", (O("paint", "Painted", 6), O("bright", "Bare aluminium", 4))),
                      Field("livery", "Tank's paint", (O("plain", "One colour", 6), O("band", "A band along it", 3), O("roof", "The top in the second colour", 3))),
                      Field("apron", "Along its foot", (O("rail", "A rail: cones and pipes in sight", 5), O("panel", "Painted panels", 5), O("hoses", "Hoses in trays", 4))),
                      Field("ladder", "Ladder", (O("front", "Behind the cab", 6), O("rear", "At the rear", 4))),
                      Field("lids", "Lids", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("rail", "Rail on top", (O("down", "Folded down", 9), O("up", "Up", 0))),
                      Field("pose", "Stands", (O("road", "On the road", 9), O("tipped", "Tipped up", 0))),
                      Field("used", "Dust round the lids", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: 1.1 + .33 * v.bed, asks=("bed",), least=lambda v: 8.0)

