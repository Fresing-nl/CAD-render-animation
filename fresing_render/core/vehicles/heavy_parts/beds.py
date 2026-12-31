"""The beds of a modular transporter (task 0889a): a module of 2 – 8 lines, the half module, the spacer between two modules.

Own zero: the front end's middle, on the bed's top; it reaches back to −(lines x spacing). A steel frame: one deck plate with openings, a girder down the
middle, cross beams between the lines, a deep side beam with blocks for the chains; under it everything that carries oil.
"""
from __future__ import annotations

import math

import numpy as np

from ..spmt_frame import Bed
from ..wheels import nut
from ._kit import BED, CAPS, FRAME, FRONT, SIDE, TOP, TYPES, Bench, bolts, circle, end_free, hollow, plate, prism, cross, rbox, reach, rect, revolve, rounded, slab, solid, tube, web_half

SKIN = .022                                                     # the deck plate
BESIDE = .15                                                    # the half module's pairs stand this far outside its middle


def girder(b, t, L):
    """The middle girder: a box that narrows downwards so that the wheels can turn beside it, with openings you look through."""
    v, lo = b.v, t.web
    zs = [t.edge, t.edge + .10, .5 * (t.edge + lo), .75 * lo + .25 * t.edge, lo] if v.near else [t.edge, .5 * (t.edge + lo), lo]
    half = [web_half(t.id, z) for z in zs]
    for k in range(1, len(half)):
        half[k] = min(half[k], half[k - 1])
    own = [half[0], *(max(.018, h - .018) for h in half[1:])]    # (the flange below and the rims round its openings are wider than the web)
    right, g = [(h, -z) for h, z in zip(own, zs)], .20            # its ends stay clear of the next module's coupling plates
    o = [(-y, z) for y, z in right] + right[::-1] + [(.26, -SKIN), (-.26, -SKIN)]
    n, s, z0, z1 = round(L / t.spacing), t.spacing, -t.edge - .10, -lo + .09
    holes = []
    if v.near and z0 - z1 > .12:
        for k in range(n):
            for x in (-(k + .5) * s,):
                holes.append(rounded([(x - .24, z1), (x + .24, z1), (x + .17, z0), (x - .17, z0)], min(.07, (z0 - z1) * .45), v.pick(5, 2, 1)))
    if v.near:
        b.add(hollow("GIRDER", FRAME, o, wall=.016, x0=-L + g, x1=-g, side=holes))
    else:
        b.add(solid("GIRDER", FRAME, prism(cross(o), FRONT, -L + g, -g), 30))
    if v.close:                                                 # a lower flange, wider than the web: the edge that catches the light
        w = half[-1]
        b.block("GIRDER FLANGE", FRAME, (L - 2 * g, 2 * w, .022), (-L / 2, 0, -lo - .009), .003, 1)
        for h in holes:                                         # a rim round every opening
            c = h.mean(0)
            for y in (1, -1):
                q = plate("GIRDER RIM", FRAME, c + (h - c) * 1.10, SIDE, 0, .010, holes=(h,))
                z = -c[1]
                lean = (web_half(t.id, z + .1) - web_half(t.id, max(t.edge, z - .1))) / -.2
                y0 = web_half(t.id, z) - .017
                q.V[:, 1] = y * (q.V[:, 1] + y0 + (q.V[:, 2] - c[1]) * lean)
                if y < 0:
                    q.T, q.N = q.T[:, ::-1], q.N * [1, -1, 1]
                b.add(q)


def deck(b, t, L):
    """The plate on top with its openings, and the walls that go down round them."""
    v, w, s, n = b.v, t.width / 2, t.spacing, round(L / t.spacing)
    lid, room = .36, s / 2 - .075                               # over a turntable the deck is closed
    y0, y1 = .34, w - .30
    holes, small = [], []
    for k in range(n):
        c = -(k + .5) * s
        for side in (1, -1):
            for a, e in ((c + lid + .03, c + room), (c - room, c - lid - .03)):
                if e - a > .08:
                    holes.append(rect(a, min(side * y0, side * y1), e, max(side * y0, side * y1), min(.045, (e - a) * .4), v.pick(3, 1, 1)))
            small.append((c, side * t.pair))
        for x in (c + .28, c - .28) if v.close else ():
            holes.append(rounded([(x - .05, -.13), (x + .05, -.13), (x + .05, .13), (x - .05, .13)], .048, v.pick(3, 1, 1)))
    out = rect(-L + .002, -w + .008, -.002, w - .008, .004, 1)
    cut = tuple(holes) + tuple(circle(x, y, .15, v.pick(20, 8, 8)) for x, y in small if v.near)
    b.add(slab("DECK", BED, out, TOP, -SKIN, 0.0, .004 if v.close else 0.0, holes=cut if v.near else ()))
    if not v.near:
        return
    for k in range(1, n if v.near else 0):                      # the seams between its plates, and the two along the girder
        b.block("DECK SEAM", "dark", (.006, 2 * w - .05, .0012), (-k * s, 0, .0002), 0, 0)
    for side in (1, -1):
        b.block("DECK SEAM", "dark", (L - .04, .006, .0012), (-L / 2, side * .235, .0002), 0, 0)
    for x, y in small:                                          # the lid over a turntable's middle: a little sunk, with its bolts
        b.add(revolve("DECK LID", FRAME, [(0, -.010), (.142, -.010), (.142, -.03)], v.pick(24, 8, 8), "z"))
        b.out[-1].V += (x, y, 0)
        if v.close:
            b.add(bolts("DECK LID BOLTS", [(x + .118 * math.cos(a * math.pi / 4), y + .118 * math.sin(a * math.pi / 4), -.010) for a in range(0, 8, 4)], "z", .008, .007))
            b.add(tube("DECK LID EYE", "steel", [(x - .03, y, -.012), (x - .03, y, -.005), (x + .03, y, -.005), (x + .03, y, -.012)], .005, 6))
    down = -t.edge + .006
    for k in range(n + 1):                                      # cross beams between the lines: two walls and a foot
        x = min(-.062, max(-L + .062, -k * s))
        for side in (1, -1):
            m, d = side * (.26 + w - .06) / 2, w - .06 - .26
            for dx in ([d_ for d_ in (-.050, .050) if not (k == 0 and d_ > 0 or k == n and d_ < 0)] if v.close else (0,)):
                b.block("CROSS BEAM", BED, (.014 if v.close else .10, d, -SKIN - down), (x + dx, m, (down - SKIN) / 2), 0, 0)
            if v.close:
                b.block("CROSS BEAM FOOT", BED, (.13 if 0 < k < n else .12, d, .012), (x, m, down), 0, 0)
    for k in range(n):                                          # the thick plate a turntable hangs under, and the ribs that carry it
        c = -(k + .5) * s
        for side in (1, -1):
            b.add(revolve("TURNTABLE SEAT", BED, [(.355, down + .080), (.355, down + .035), (.29, down + .035)], v.pick(20, 10, 8), "z"))
            b.out[-1].V += (c, side * t.pair, 0)
            for x in (c + lid, c - lid) if v.close else ():
                b.block("DECK RIB", BED, (.012, y1 - y0 + .10, -SKIN - down - .02), (x, side * (y0 + y1) / 2, (down + .02 - SKIN) / 2), 0, 0)
            if v.close:
                for a in range(30, 360, 60):                     # gussets from the seat to the deck
                    q = plate("SEAT GUSSET", BED, [(.17, -SKIN), (.35, -SKIN), (.35, down + .07), (.30, down + .07)], SIDE, -.005, .005)
                    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                    b.add(q.moved([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]], (c, side * t.pair, 0)))


def flank(b, t, L):
    """The side beam: a wall set back, a lip under it, blocks out to the full width with an eye for a chain, the brackets between the wheels."""
    v, w, s, n, e = b.v, t.width / 2, t.spacing, round(L / t.spacing), t.edge
    out = []
    if not v.near:
        b.block("SIDE BEAM", BED, (L - .004, .02, e - SKIN), (-L / 2, w - .03, -(e + SKIN) / 2), 0, 0)
        b.block("SIDE BEAM", BED, (L - .004, .02, e - SKIN), (-L / 2, -w + .03, -(e + SKIN) / 2), 0, 0)
    else:
        out.append(rbox("SIDE BEAM", BED, (L - .006, .016, e - SKIN - .002), (-L / 2, w - .036, -(e + SKIN) / 2), 0, 0))
        out.append(rbox("SIDE LIP", BED, (L - .006, .070, .014), (-L / 2, w - .045, -e + .007), 0, 0))
        out.append(rbox("SIDE LIP", BED, (L - .006, .066, .012), (-L / 2, w - .045, -SKIN - .006), 0, 0))
    eye = min(.034, (e - .05) / 3)
    for k in range(n + 1):                                      # blocks where the cross beams end
        x, long = -k * s, .30
        if k in (0, n):
            long, x = .15, (-.0785 if k == 0 else -L + .0785)
        o = rect(x - long / 2, -e, x + long / 2, -.003, .010 if v.close else 0, 1)
        hole = circle(x, -e / 2 - .006, eye, v.pick(14, 6, 6))
        if v.near:
            out.append(slab("SIDE BLOCK", BED, o, SIDE, w - .062, w, .004 if v.close else 0, holes=(hole,)))
        if v.close:
            r = revolve("LASHING EYE", FRAME, [(eye - .002, -.004), (eye - .002, .006), (eye + .012, .006), (eye + .012, -.004)], 10, "y", closed=True)
            r.V = r.V * [1, 1, 1] + [x, w - .001, -e / 2 - .006]
            out.append(r)
    for k in range(n) if v.near else ():                        # in the middle of each line a narrower one with a slot, and a plate with ribs
        x = -(k + .5) * s
        out.append(slab("SIDE BLOCK", BED, rect(x - .10, -e, x + .10, -.003, .008, 1) if v.close else [(x - .10, -e), (x + .10, -e), (x + .10, -.003), (x - .10, -.003)], SIDE, w - .062, w - .006, .004 if v.close else 0,
                         holes=(rect(x - .055, -e / 2 - .024, x + .055, -e / 2 + .014, .018, 3),) if v.close else ()))
        if v.close:
            for dx in (-.27, .27):
                out.append(rbox("SIDE RIB", BED, (.012, .028, e - SKIN - .03), (x + dx, w - .025, -(e + SKIN) / 2), 0, 0))
    y = w - .032
    for k in range(1, n):                                       # brackets between the wheels: they carry the valves and a lamp
        x = -k * s
        if not v.near:
            break                                               # (from far away nobody sees them)
        ds = (.0, .10, .20, .30)                                # a tooth in the bed's paint, as wide as the turning wheels leave it
        half = [min(.215, s / 2 - math.sqrt(max(0.0, reach(t.id, e + d) ** 2 - (w - .05 - t.pair) ** 2)) - .015) for d in ds]
        half = [max(.05, min(half[:q + 1])) for q in range(4)]
        o = [*((x - h, -e - d) for h, d in zip(half, ds)), *((x + h, -e - d) for h, d in list(zip(half, ds))[::-1])]
        lo = half[3]
        hs = (rounded([(x - lo * .55, -e - .055), (x + lo * .55, -e - .055), (x + lo * .45, -e - .150), (x - lo * .45, -e - .150)], .018, 2),) if v.close else ()
        out.append(slab("TOOTH", BED, o, SIDE, y + .002, y + .016, .003 if v.close else 0, holes=hs))
        out.append(rbox("TOOTH RIM", BED, (2 * lo, .040, .014), (x, y + .002, -e - .294), 0, 0))
        if v.close:
            valves(out, x, y - .012, e, k, lo)
            out.append(slab("CHAIN BRACKET", "galv", rounded([(x - .040, -e - .195), (x + .040, -e - .195), (x + .030, -e - .275), (x - .030, -e - .275)], .012, 2), SIDE, y + .016, y + .024, .002, holes=(circle(x, -e - .232, .017, 8),)))
        else:
            out.append(rbox("VALVE BLOCK", "castiron", (.10, .05, .15), (x, y - .025, -e - .15), 0, 0))
        out.append(rbox("SIDE REFLECTOR", "reflex_amber", (.085, .008, .036), (x, y + .020, -e - .310), 0, 0))
    b.pair(out)


def valves(out, x, y, e, k, half):
    """Behind a tooth and below it: the block of valves of two lines, its motor, and thick hoses in loops that go up over the turntables."""
    a = min(.095, half - .02)
    out.append(rbox("VALVE BLOCK", "castiron", (2 * a, .085, .26), (x, y - .055, -e - .235), .008, 1))
    out.append(rbox("VALVE BLOCK", "alu", (2 * a - .03, .016, .055), (x, y - .006, -e - .335), 0, 0))
    for i, mat in enumerate(("red_hose", "yellow_hose", "black")):
        dx = (i - 1) * a * .60
        out.append(tube("VALVE HANDLE", "steel", [(x + dx, y - .012, -e - .345), (x + dx, y + .010, -e - .372)], .007, 5))
        out.append(rbox("VALVE KNOB", mat, (.022, .022, .030), (x + dx, y + .013, -e - .385), 0, 0))
    for i, dx in enumerate((-.75, -.25, .25, .75)):
        far = (1 if dx > 0 else -1)
        x0 = x + dx * a
        out.append(tube("VALVE HOSE", "rubber", [(x0, y - .060, -e - .36), (x0 + far * .004, y - .075, -e - .425), (x0 + far * .05, y - .115, -e - .40), (x0 + far * .06, y - .145, -e - .24), (x + far * (.15 + .05 * (i % 2)), y - .20, -e - .03), (x + far * .30, y - .24, -e + .025)],
                        .0145, 4, spline=1))
        out.append(tube("VALVE UNION", "steel", [(x0, y - .060, -e - .34), (x0, y - .060, -e - .385)], .020, 5))


def pipes(b, t, L):
    """Steel pipes along the girder on both sides, in clamps, and a flexible bend per line down to its turntable."""
    v, s, n, e = b.v, t.spacing, round(L / t.spacing), t.edge
    out, zs = [], (-e - .012,)
    y = .285
    lanes = [(y + .034 * i, zs[0] + .024) for i in range(4 if v.close else 2)]
    for i, (yy, z) in enumerate(lanes):
        z = -e + .030
        out.append(tube("OIL PIPE", "galv" if i % 2 else "steel", [(-.04, yy, z), (-L + .04, yy, z)], .011 if v.close else .016, 8 if v.close else 4))
    if v.close:
        for k in range(n):
            c = -(k + .5) * s
            for dx in (-.30, .30):
                out.append(rbox("PIPE CLAMP", "black", (.03, .15, .034), (c + dx, y + .051, -e + .030), 0, 0))
            for i, dx in enumerate((-.05, 0, .05)):
                out.append(tube("TURNTABLE HOSE", "rubber", [(c + dx + .10, y + .02 + .034 * i, -e + .03), (c + dx + .06, y + .10, -e + .075), (c + dx, t.pair - .10, -e + .085), (c + dx * .6, t.pair, -e + .02)], .011, 4, spline=1))
            out.append(tube("TURN MOTOR", "castiron", [(c + .315, t.pair - .30, -e + .075), (c + .315, t.pair - .02, -e + .075)], .042, 12))
            out.append(tube("TURN MOTOR", FRAME, [(c + .315, t.pair - .02, -e + .075), (c + .315, t.pair + .14, -e + .075)], .050, 14))
    b.pair(out)


def end(b, t, x, look, plates):
    """What closes a bed's end and couples it: a face with holes for the push rods, a wedge down to the plates with the pin's eye, the row of quick
    couplings. ``look`` 1 = the front end at x = 0. ``plates`` = where the coupling plates stand: those of one end fit between those of the other."""
    v, w, e = b.v, t.width / 2, t.edge
    X = lambda d: x - look * d                                                                # noqa: E731    (d metres into the bed)
    if v.near:
        o = rect(-w + .010, -e + .002, w - .010, -.004, .006, 1)
        rod = min(.052, e * .30)
        hs = [circle(s * y, -e / 2, r, v.pick(12, 7, 6)) for s in (1, -1) for y, r in ((.13, rod * .7), (.37, rod), (.62, rod), (w - .36, rod), (w - .12, rod))]
        b.add(slab("END FACE", "end_steel", o, FRONT, X(.020), X(.004), .003 if v.close else 0, holes=hs if v.close else hs[2:4] + hs[7:9]))
        low = t.eye - min(.10, (t.eye - e) * .3)                                       # the wedge: wide under the bed, narrow where the first pair turns
        while low > e + .06 and end_free(t.id, low)[0] < .262:       # … and not where the first pair would meet it
            low -= .01
        steps = [e + (low - e) * q for q in ((0, .22, 1.0) if v.close else (0, .3, 1.0))]
        half = [min(w - .30, end_free(t.id, d)[0] - .012) for d in steps]
        half = [min(h, (w - .30) + (.25 - w + .30) * max(0.0, (d - e - .05) / (low - e - .05))) for h, d in zip(half, steps)]
        half = [max(min(half[:k + 1]), .235) for k in range(len(half))]
        right = [(y, -d) for y, d in zip(half, steps)]
        R, slot = min(.17, t.hinge - t.eye + .01), .205             # the middle is open: there the other module's plates come in
        z0, x1, z1 = -e - .06, R * .259, -t.eye + R * .966          # (that plate's upper edge: ``_tongue``)
        top = min(-e - .004, z0 + (z1 - z0) * (.016 + R * .5) / (x1 + R * .5) + .050)
        o = [(-y, z) for y, z in right] + [(-slot, -low), (-slot, top), (slot, top), (slot, -low)] + right[::-1]
        hs = [circle(s * .32, -e - (t.eye - e) * .32, .032, 12) for s in (1, -1)] if v.close and t.eye - e > .22 else ()
        b.add(slab("END WEDGE", BED, o, FRONT, X(.036), X(.018), .004 if v.close else 0, holes=hs))
        if v.close:
            b.add(bolts("END BOLTS", [(X(.018), s * y, -e - .030) for s in (1, -1) for y in (.13, .28, half[0] - .06)], "x" if look > 0 else "-x", .013, .010))
            for s in (1, -1):                                   # ribs on the wedge down to the plates, and the push rods that wait beside them
                b.add(slab("END RIB", BED, [(s * .262, -e - .004), (s * .282, -e - .004), (s * .234, -low + .02), (s * .214, -low + .02)], FRONT, X(.018), X(.004)))
                if half[0] > .62:
                    b.add(revolve("PUSH ROD", "castiron", [(0, .004), (.030, .004), (.036, -.004), (.036, -.10)], 16, "x").moved(np.diag([look, 1, 1]), (X(.008), s * (half[0] - .19), -e - .052)))
    R = min(.17, t.hinge - t.eye + .01)
    for y in plates:                                           # the coupling plates, their round end just over the bed's end
        ex, ez = x, -t.eye
        if v.near:
            o = _tongue(ex, ez, look, R, -e, v.pick(10, 6, 4))
            b.add(slab("COUPLING PLATE", FRAME, o, SIDE, y - .024, y + .024, .004 if v.close else 0, holes=(circle(ex, ez, .062, v.pick(14, 7, 6)),), sides=2))
            if v.close:
                for d in (.0245, -.0305):
                    b.add(revolve("COUPLING BOSS", FRAME, [(.062, 0), (.062, .006), (.094, .006), (.094, 0)] if d > 0 else [(.094, .006), (.094, 0), (.062, 0), (.062, .006)], 8, "y").moved(t=(ex, y + d, ez)))
        else:
            b.block("COUPLING PLATE", FRAME, (.27, .30, .30), (ex - look * .06, 0, ez), 0, 0)
            break
    if v.close:
        couplings(b, t, X, look)


def _tongue(ex, ez, look, R, top, n):
    pts = [(ex - look * .36, top), (ex - look * R * .5, top - .06)]
    a = [math.radians(d) for d in np.linspace(75, -100, n)]
    pts += [(ex + look * R * math.cos(q), ez + R * math.sin(q)) for q in a]
    pts += [(ex - look * .34, ez - R + .05)]
    return pts


def couplings(b, t, X, look):
    """Behind the end face at the bed's outer edge, tapering down so that the first wheels turn past it: on one side a plate with quick couplings under
    coloured caps, on the other one with sockets for the leads and round openings."""
    e, w = t.edge, t.width / 2
    face, way = "x" if look > 0 else "-x", look * .055
    deep = .34
    out = [max(w - .30, end_free(t.id, e + deep * q, .05)[1] + .012) if end_free(t.id, e + deep * q, .05)[1] else w - .30 for q in (0, .35, .7, 1)]
    out = [max(out[:k + 1]) for k in range(4)]
    deep = deep * max([q for q, y in zip((0, .35, .7, 1), out) if y < w - .075] or [.2])
    qs = np.linspace(0, 1, 4)
    edge = [(min(y, w - .07), -e - deep * q) for y, q in zip(np.interp(qs, (0, .35, .7, 1), out), qs)]
    o = [*edge, (w - .02, -e - deep), (w - .02, -e)]
    for s in (1, -1):
        hs, z, k = [], -e - .050, 0
        while z > -e - deep + .025:
            y0 = np.interp((-z - e + .03) / deep, qs, [p[0] for p in edge])
            room = w - .03 - y0
            r = min(.036 if k < 1 else .028 if k < 3 else .022, room / 2 - .004)
            m = max(1, int(room / (2 * r + .016)))
            for i in range(m) if r > .010 else ():
                hs.append((y0 + room * (i + .5) / m, z, r))
            z -= 2 * r + .022
            k += 1
        side = s * look < 0                                     # the couplings on the left at the back, on the right in front
        b.add(slab("COUPLING PANEL", "galv" if side else FRAME, [(s * y, z) for y, z in o], FRONT, X(.040), X(.032), 0, holes=() if side else [circle(s * y, z, r * .92, 10) for y, z, r in hs]))
        # A four-port manifold bolted to the first transverse deck rib.
        if side and hs:
            rib = t.spacing / 2 - .36
            b.block("HOSE MANIFOLD", "steel", (.04, .18, .08), (X(rib - .023), s * (w - .21), -e + .075), .004, 1)
        for i, (y, z, r) in enumerate(hs) if side else ():
            b.add(tube("QUICK COUPLING", "steel", [(X(.075), s * y, z), (X(.028), s * y, z)], r * .74, 6))
            if i % 4 == 3:                                      # one without its cap: a dark mouth
                b.add(tube("QUICK COUPLING", "castiron", [(X(.030), s * y, z), (X(.012), s * y, z)], r * .86, 12), tube("QUICK COUPLING MOUTH", "dark", [(X(.013), s * y, z), (X(.0110), s * y, z)], r * .58, 6))
            else:
                b.add(tube("QUICK COUPLING CAP", CAPS[i % len(CAPS)], [(X(.030), s * y, z), (X(.030) + way * .6, s * y, z)], r * .95, 10))
            if i < 4:
                row, slot = divmod(i, 3)
                port = (X(rib - .04), s * (w - .27 + .06 * slot), -e + .095 - .04 * row)
                b.add(tube("END HOSE", "rubber", [(X(.07), s * y, z), (X(.15), s * y, z + .01),
                           (X(.24), s * (y - .03), port[2] - .04), port], r * .42, 5, spline=1))
    b.block("SOCKET BOX", "black", (.05, .16, .07), (X(.050), 0, -e - .052), .006, 1)
    for k in range(3):
        b.add(tube("SOCKET", "alu", [(X(.030), .05 - .05 * k, -e - .052), (X(.004), .05 - .05 * k, -e - .052)], .016, 6))
    if look > 0:                                               # the pin with the small cylinder that pushes it in
        far = min(.64, end_free(t.id, t.eye, .09)[0] - .05)
        far, r = max(far, .36), .052 if far > .5 else .040
        b.add(tube("COUPLING PIN", "chrome", [(X(0), -.200, -t.eye), (X(0), .215, -t.eye)], .058, 18), tube("PIN CYLINDER", "steel", [(X(0), .205, -t.eye), (X(0), far - .05, -t.eye)], r, 16),
              tube("PIN CYLINDER", FRAME, [(X(0), far - .10, -t.eye), (X(0), far - .045, -t.eye)], r + .008, 16), tube("PIN CYLINDER", FRAME, [(X(0), .205, -t.eye), (X(0), .245, -t.eye)], r + .008, 16))
        for d in (r + .016, -r - .016):                         # the frame it lies in: over and under it, you see the cylinder between
            b.block("PIN YOKE", FRAME, (.085, far - .19, .012), (X(0), (far + .19) / 2, -t.eye + d), .002, 1)
        b.block("PIN YOKE", FRAME, (.085, .016, 2 * r + .044), (X(0), far - .008, -t.eye), .002, 1)
        b.add(nut(.022, .02, "steel").moved(t=(X(0), far, -t.eye)))


def marks(b, t, L):
    """Our own badge on both sides, small signs, and the scrapes and bare patches of years of work."""
    from ..parts import fr_badge
    v, w, e, s = b.v, t.width / 2, t.edge, t.spacing
    if v.close:
        for side in (1, -1):
            b.add(*fr_badge((-(.75 * s), side * (w - .026), -e / 2 - .004), (0, side, 0), min(.09, e * .55), near=False))
        for side in (1, -1):
            for k in range(round(L / s)):
                for i, m in enumerate(("yellow_hose", "white_lamp", "mark_green")):
                    b.block("SMALL SIGN", m, (.045, .002, .016), (-(k + .5) * s - .16 - .055 * i, side * (w - .027), -e + .03), 0, 0)
        for x, on in ((-.018, 1), (-L + .018, -1)):                # on the end's plates: keep-hands-off signs
            for y in (-.62, .62):
                if t.width > 2:
                    b.add(revolve("SIGN", "white_lamp", [(0, .0015), (.045, .0015)], 16, "x").moved(np.diag([on, 1, 1]), (x, y, -e - .10)), revolve("SIGN", "red_hose", [(.036, .002), (.045, .002)], 16, "x").moved(np.diag([on, 1, 1]), (x, y, -e - .10)))
    if v.wear == "new" or not v.near:
        return
    import random
    dice, n = random.Random(f"{t.id}{round(L, 2)}{v.wear}"), round(L * (4 if v.wear == "used" else 7))
    for _k in range(n if v.close else n // 3):                  # bare steel where stools and chains stood: on the deck's edges and its closed parts
        c = -(dice.randrange(round(L / s)) + .5) * s
        x, y, a = c + dice.uniform(-.24, .24), dice.choice((1, -1)) * (t.pair + dice.choice((1, -1)) * dice.uniform(.17, .27)), dice.uniform(-.5, .5)
        l, d = dice.uniform(.03, .16), dice.uniform(.006, .030)
        o = [(math.cos(q) * l * dice.uniform(.6, 1), math.sin(q) * d * dice.uniform(.5, 1)) for q in [i * math.pi / 4 for i in range(8)]]
        ca, sa = math.cos(a), math.sin(a)
        b.add(plate("SCRAPE", dice.choice(("steel", "castiron")), [(x + p * ca - q * sa, y + p * sa + q * ca) for p, q in o], TOP, 0, .0012))


def make(v):
    b, t = Bench(v), TYPES[v.type]
    L = v.lines * t.spacing
    deck(b, t, L), girder(b, t, L), flank(b, t, L)
    if v.near:
        pipes(b, t, L)
    end(b, t, 0.0, 1, (-.150, 0.0, .150))
    end(b, t, -L, -1, (-.075, .075) if v.near else (0,))
    marks(b, t, L)
    b.boxes = [((L - .01, t.width, t.edge), (-L / 2, 0, -t.edge / 2)), ((L, .24, t.web - t.edge), (-L / 2, 0, -(t.web + t.edge) / 2))]
    return b.done()


def spacer(v):
    """A piece without wheels between two modules: the same bed, a deeper girder of two plates with crosses between."""
    b, t = Bench(v), TYPES[v.type]
    L, w, e = v.long, t.width / 2, t.edge
    n = max(2, round(L / 1.2))
    holes = [rect(-L * (k + 1) / n + .10, min(s * .34, s * (w - .2)), -L * k / n - .10, max(s * .34, s * (w - .2)), .06, v.pick(4, 1, 1)) for k in range(n) for s in (1, -1)]
    b.add(slab("DECK", BED, rect(-L + .002, -w + .008, -.002, w - .008, .004, 1), TOP, -SKIN, 0, .004 if v.close else 0, holes=holes if v.near else ()))
    deep = t.web - .06
    for s in (1, -1):
        cut = [circle(-L * (k + .5) / n, -(e + deep) / 2 - .02, min(.17, (deep - e) * .36), v.pick(20, 8, 6)) for k in range(n)] if v.near else ()
        b.add(slab("SPACER WEB", BED, rect(-L + .07, -deep, -.07, -SKIN, .004, 1), SIDE, s * .29 - .010, s * .29 + .010, holes=cut))
        b.block("SPACER FLANGE", BED, (L - .14, .16, .02), (-L / 2, s * .29, -deep), 0, 0)
        b.block("SIDE BEAM", BED, (L - .006, .016, e - SKIN), (-L / 2, s * (w - .036), -(e + SKIN) / 2), 0, 0)
        if v.near:
            b.block("SIDE LIP", BED, (L - .006, .070, .014), (-L / 2, s * (w - .045), -e + .007), 0, 0)
    for k in range(n + 1) if v.near else ():
        x = min(-.05, max(-L + .05, -L * k / n))
        b.block("CROSS BEAM", BED, (.09, 2 * w - .14, e - SKIN), (x, 0, -(e + SKIN) / 2), 0, 0)
        for s in (1, -1):
            b.add(slab("SIDE BLOCK", BED, rect(max(-L, x - .12), -e, min(0, x + .12), -.003, .008, 1), SIDE, s * (w - .062), s * w, .004 if v.close else 0,
                        holes=(circle(x, -e / 2, min(.03, e / 5), v.pick(16, 8, 6)),)))
    end(b, t, 0.0, 1, (-.150, 0.0, .150))
    end(b, t, -L, -1, (-.075, .075) if v.near else (0,))
    if v.near:
        for i in range(v.pick(4, 2, 0)):
            b.add(tube("OIL PIPE", "steel", [(-.04, .36 + .034 * i, -e - .03), (-L + .04, .36 + .034 * i, -e - .03)], .011, v.pick(8, 4, 4)))
    b.boxes = [((L - .01, t.width, e), (-L / 2, 0, -e / 2)), ((L, .6, deep - e), (-L / 2, 0, -(deep + e) / 2))]
    return b.done()


def half(v):
    """The half module beside a 3 m wide one: one row of wheel pairs, open lattice towards the full bed."""
    b, t = Bench(v), TYPES[v.type]
    L, e, s, n = v.lines * t.spacing, t.edge, t.spacing, v.lines
    w = t.width / 4                                             # its own half width: 1.5 m wide
    holes, room, lid = [], s / 2 - .075, .36
    for k in range(n):
        c = -(k + .5) * s
        holes += [rect(a, -w + .17, z, w - .17, .045, v.pick(4, 1, 1)) for a, z in ((c + lid + .03, c + room), (c - room, c - lid - .03)) if z - a > .08]
    b.add(slab("DECK", BED, rect(-L + .002, -w + .008, -.002, w - .008, .004, 1), TOP, -SKIN, 0, .004 if v.close else 0, holes=holes if v.near else ()))
    for y in (1, -1):
        b.block("SIDE BEAM", BED, (L - .006, .016, e - SKIN), (-L / 2, y * (w - .036), -(e + SKIN) / 2), 0, 0)
        b.block("SIDE LIP", BED, (L - .006, .070, .014), (-L / 2, y * (w - .045), -e + .007), 0, 0)
        for k in range(n + 1) if v.near else ():
            x = min(-.077, max(-L + .077, -k * s))
            b.add(slab("SIDE BLOCK", BED, rect(x - (.15 if 0 < k < n else .075), -e, x + (.15 if 0 < k < n else .075), -.003, .008, 1), SIDE, y * (w - .062), y * w,
                        .003 if v.close else 0, holes=(circle(x, -e / 2, min(.03, e / 5), v.pick(16, 8, 6)),)))
    for k in range(n + 1) if v.near else ():
        x = min(-.130, max(-L + .130, -k * s))
        b.block("CROSS BEAM", BED, (.10, 2 * w - .13, e - SKIN - .01), (x, 0, -(e + SKIN) / 2), 0, 0)
    for k in range(n):
        c = -(k + .5) * s
        if v.near:
            b.add(revolve("TURNTABLE SEAT", BED, [(0, -e + .04), (.355, -e + .04), (.355, -SKIN), (0, -SKIN)], v.pick(40, 14, 8), "z").moved(t=(c, BESIDE, 0)))
            b.add(revolve("DECK LID", FRAME, [(0, .002), (.142, .002), (.142, -.006)], v.pick(24, 10, 8), "z").moved(t=(c, BESIDE, 0)))
    for x, s in ((-.020, 1), (-L + .020, -1)):
        hs = [circle(y, -e / 2, min(.045, e * .28), 12) for y in (-w + .16, -.2, .2, w - .16)] if v.close else ()
        b.add(slab("END FACE", "end_steel", rect(-w + .010, -e + .003, w - .010, -.003, 0), FRONT, x, x + s * .016, .003 if v.close else 0, holes=hs))
    b.boxes = [((L - .01, 2 * w, e), (-L / 2, 0, -e / 2))]
    return b.done()


MODULES = (Bed("module", "Module", make, asks=("type", "lines", "wear")), Bed("spacer", "Spacer", spacer, asks=("type", "long")), Bed("half", "Half module", half, asks=("type", "lines")))
