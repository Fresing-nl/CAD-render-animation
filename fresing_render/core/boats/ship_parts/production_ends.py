"""0890e5 · stern delivery station, refuge with a landing pad and the isolated flare."""
import math
from types import SimpleNamespace

import numpy as np

from .. import dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from ..production import angles, block, station
from ..ship_frame import shifted
from . import heavy_gear, heavy_house, roof_things


def _pad(g, p, x, y, z):
    r = min(13., p.hab / 2 - 1.7)
    a = angles(8) + math.pi / 8
    ring = np.stack((np.cos(a), np.sin(a)), 1) / math.cos(math.pi / 8)
    outline = [tuple(q) for q in ring * r + [x, y]]
    g.parts.append(K.plate("HELIDECK EDGE", "upper", outline, z - 1.2, z - .12))
    g.parts.append(K.plate("HELIDECK", "green", outline, z - .12, z))
    for s in (-1, 1):
        u = x + s * r * .42
        g.beam("CANTILEVER", "upper", (u, y - r, z - 1.4), (u, y + r, z - 1.4), .45)
        for t in (0, 1):
            g.beam("KNEE", "upper", (u, y - 10, 18.7), (u, y + t * (r - 1), z - 1.5), .55)
        if g.v.near:
            for j in np.linspace(-r, r, 9):
                g.beam("TRUSS", "upper", (u, y + j, z - 1.4), (u, y + .82 * j, z - 3.6), .18)
            g.beam("TRUSS", "upper", (u, y - .82 * r, z - 3.6), (u, y + .82 * r, z - 3.6), .32)
            g.box("H", "white", (x, y + s * 1.65, z + .018), (5.5, .76, .035))
    if not g.v.near:
        return
    g.box("H", "white", (x, y, z + .018), (.75, 3, .035))
    for u in (-.14, 0, .14):
        g.parts.append(PL.tube("TOUCHDOWN", "yellow", [(x + (r * .54 + u) * math.cos(t), y + (r * .54 + u) * math.sin(t), z + .016)
                                                        for t in angles(64)], .08, 4, closed=True, flat=.14))
    for i, t in enumerate(ring):
        a, b = t, ring[(i + 1) % 8]
        for j in np.arange(0, 1, .1 if g.v.close else .25):
            d = a + j * (b - a)
            u, w = d * r + (x, y)
            g.rod("NET ARM", "rail", (u, w, z - .35), (u + 1.7 * d[0], w + 1.7 * d[1], z - .05), .055, 6)
        for j in np.linspace(.2, 1.7, 6 if g.v.close else 1):
            g.rod("NET", "rail", (*((r + j) * a + (x, y)), z - .35 + .176 * j),
                  (*((r + j) * b + (x, y)), z - .35 + .176 * j), .025, 5)
        g.post("LANDING LIGHT", "lit_green", *(a * r + (x, y)), z, z + .16, .095)
    for i in (-1, 1):
        # two flights from the bridge roof up to the inboard edge of the pad
        u = x + i * r * .33
        g.parts += K.stair((u, y - r - 8, 22.82), (u, y - r, z), 1.05)


def _house(g, p):
    b, x, l = min(15, p.beam / 2 - 7), p.hx + p.hab / 2, p.hab / 2 - 1.5
    walls = S.Walls([(x - l, -b), (x + l, -b), (x + l, b), (x - l, b)], 0, 19.2)
    if g.v.near:
        for i in range(6):
            z = 3.2 * i
            for j in (0, 2):
                walls.row(j, z + 1.62, 12, size=(.52, .74), side=3.5, step=2.15)
                walls.door(j, 1.75, z, .34)
            walls.row(3, z + 1.62, 8, step=2.4)
            if i:
                for s in (-1, 1):
                    y = s * (b + .84)
                    g.box("GALLERY", "upper", (x, y - .21 * s, z - .1), (2 * l, 2.26, .2))
                    g.many += K.guard([(x - l, y + s * .87, z), (x + l, y + s * .87, z)])
                    if g.v.close:
                        for u in np.arange(x - l + .9, x + l, 2.4):
                            g.beam("STAY", "upper", (u, s * b, z - 1.6), (u, y + s * .75, z - .18), .095)
        for s in (-1, 1):
            walls.louvre(1, b + s * b * .6, 14.2, 3.6, 1.6)
            g.parts += S.cabinet((x + l + .22, s * 3, .9), (.4, 1, 1.75))
        g.lamps.append(S.rooms_lit(g.parts, (x, 0, 6)))
    g.parts += walls.parts()
    g.many += walls.many
    g.box("ROOF", "upper", (x, 0, 19.17), (2 * l + 1.2, 2 * b + 3.6, .32))
    # The shared bridge simplifies its interior at Light and keeps the same working doors and lights.
    heavy_house._bridge(g.v, g.parts, g.many, g.lamps, g.moves, (x - 8, x + 7, 8.5, 6.4, 19.33))
    _pad(g, p, x, b + 8, 30)
    if g.v.near:
        # External emergency descent on the aft wall. Openings at alternating stair ends.
        for j in range(6):
            z, t = 3.2 * j, (-1) ** j
            g.parts += K.stair((x - l - .75, t * 2.7, z), (x - l - .75, -t * 2.7, z + 3.2), 1.05)
            g.box("LANDING", "upper", (x - l - .75, -t * 3.4, z + 3.12), (1.5, 1.5, .16))
            for s in (-1, 1):
                g.box("AFT GALLERY", "upper", (x - l - .75, s * (b + 5.8) / 2, z + 3.12), (1.5, b - 2.2, .16))
                g.many += K.guard([(x - l - 1.44, s * 3.1, z + 3.2), (x - l - 1.44, s * (b + 1.8), z + 3.2)])
        for s in (-1, 1):
            g.run("DOWNPIPE", [(x - l, s * (b - 1), 18.5), (x - l - .4, s * (b - 1), 18.5),
                                (x - l - .4, s * (b - 1), 0)], .12, "white")
    for s in (-1, 1):
        for dx in ((-6, 6) if p.hab >= 25 else (0,)):
            g.unit("rescue_slide", x + dx, s * (b + 8), 12.5, s * math.pi / 2)
            g.box("BOARDING PLATE", "louvre", (x + dx, s * (b + 2.55), 15.92), (1.45, 1.6, .16))
            for t in (-1, 1):
                g.beam("BOAT DECK STAY", "upper", (x + dx + t * 1.55, s * b, .1),
                       (x + dx + t * 1.55, s * (b + 3.6), 3.3), .31)
            g.box("BOAT DECK", "upper", (x + dx, s * (b + 1.8), 3.4), (4.4, 4, .45))
        if g.v.near:
            for dx in (-2, 0, 2):
                g.rod("RAFT", "white", (x + dx, s * b, 7.1), (x + dx, s * (b + 1.55), 7.1), .39)
            g.parts += F.dome((x + s * 3.7, -5, 22.85), .88, 1.8)
            g.lamps.append(F.nav(g.parts, f"side.{s}", "side_red" if s > 0 else "side_green",
                                 (x + l, s * (b + 1.62), 19.46), d=.25, h=.31, board=True))
    mast = shifted(roof_things._mast(SimpleNamespace(high=7)), (x, -5, 22.85))
    g.parts += mast.parts
    g.moves.update(mast.moves)
    g.lamps += mast.lamps


def winding(x, y, n):
    # Hub elbow and outer tail both lie on the centre plane of their own turn.
    a = np.linspace(0, 18 * math.pi, n + 1)
    return [(x - 4.5 * math.sin(t), y + 3.825 - .85 * t / (2 * math.pi), 5.65 + 4.5 * math.cos(t)) for t in a]


def _export(g, p):
    x, y = p.aft + 9.5, p.reel
    z = 5.65
    g.box("DRIP TRAY", "worn", (x, y, .13), (11.8, 11.6, .26))
    g.rod("BARREL", "steel", (x, y - 4.7, z), (x, y + 4.7, z), 4.1, 56)
    g.rod("AXLE", "worn", (x, y - 5.6, z), (x, y + 5.6, z), .63, 24)
    for s in (-1, 1):
        b = y + s * 5.26
        for i in (-1, 1):
            g.beam("REEL STAND", "yellow", (x + i * 4.1, b, .2), (x, b, z), .68)
        g.rod("JOURNAL", "steel_blue", (x, b - .28, z), (x, b + .28, z), .89)
        if g.v.close:
            g.rod("END CAP", "worn", (x, y + s * 5.59, z), (x, y + s * 5.69, z), .7, 40)
            for a in angles(12):
                u, w = x + .56 * math.cos(a), z + .56 * math.sin(a)
                g.rod("CAP BOLT", "steel", (u, y + s * 5.69, w), (u, y + s * 5.77, w), .058, 6)
        if g.v.near:
            for a in angles(16):
                g.beam("SPOKE", "yellow", (x, y + s * 4.83, z), (x + 5.2 * math.sin(a), y + s * 4.83, z + 5.2 * math.cos(a)), .22)
            g.parts.append(PL.tube("REEL RIM", "yellow", [(x + 5.2 * math.sin(a), y + s * 4.83, z + 5.2 * math.cos(a)) for a in angles(64)], .16, 8, closed=True))
    if not g.v.near:
        return
    coil = winding(x, y, g.v.pick(432, 216, 72))
    e = coil[-1][1]
    g.run("ROTARY UNION", [(x, y + 6.7, 1.26), (x, y + 6.7, z), (x, y + 3.825, z), coil[0]], .275)
    g.parts.append(PL.tube("FLOATING HOSE", "rope", [*coil, (p.aft + 3, e, 10.15)], .4, g.v.pick(12, 6, 4)))
    for i in range(9):
        j = i * (len(coil) - 1) // 9
        g.rod("HOSE CUFF", "anthracite" if i % 2 else "orange", coil[j], coil[j + 1], .42)
    g.rod("BLANK FLANGE", "steel_blue", (p.aft + 3, e, 10.15), (p.aft + 2.76, e, 10.15), .54)
    if g.v.close:
        g.rod("COVER", "worn", (p.aft + 2.76, e, 10.15), (p.aft + 2.71, e, 10.15), .36, 36)
        for t in angles(12):
            u, w = e + .46 * math.cos(t), 10.15 + .46 * math.sin(t)
            g.rod("FLANGE BOLT", "steel", (p.aft + 2.68, u, w), (p.aft + 3.06, u, w), .038, 6)
    for k in (-1, 1):
        g.beam("GUIDE", "yellow", (p.aft + 3, e + k * .76, 0), (p.aft + 3, e + k * .76, 10.7), .28)
    for t in np.linspace(0, math.pi / 2, 10):
        u, h = p.aft + 3 - 4.6 * math.sin(t), 5 + 4.6 * math.cos(t)
        g.rod("ROLLER", "steel", (u, e - .8, h), (u, e + .8, h), .145)
    for s in (-1, 1):
        g.parts.append(PL.tube("QUADRANT", "yellow", [(p.aft + 3 - 4.6 * math.sin(t), e + .85 * s, 5 + 4.6 * math.cos(t))
                                                       for t in np.linspace(0, math.pi / 2, 20)], .18, 8))
        g.beam("GUIDE KNEE", "yellow", (p.aft + .25, e + s * .85, 0), (p.aft - 1.6, e + s * .85, 5), .28)
    # Metering skid on the stationary side of the reel.
    g.box("METER BED", "steel", (x + 2.4, y + 7.6, .39), (5, 2.4, .78))
    for k in (0, 1.1):
        v = y + 7.05 + k
        g.rod("METER", "steel_blue", (x + 1.85, v, 1.26), (x + 2.85, v, 1.26), .34)
        g.run("METER PIPE", [(x + 4.3, y + 7.6, 0), (x + 4.3, y + 7.6, 1.26), (x + 3.55, v, 1.26),
                             (x + 1, v, 1.26), (x, y + 6.7, 1.26)], .155)
        g.unit("line_valve", x + 1.14, v, 1.26)
    g.box("BEARING WALK", "grating", (x, y + 6.38, 4.1), (6.2, 1.6, .16))
    g.parts += K.stair((x - 3.1, y + 6.38, 4.18), (x - 8.6, y + 6.38, 0), 1)
    g.many += K.guard([(x - 3.1, y + 7.15, 4.18), (x + 3.1, y + 7.15, 4.18)])
    for k in (-1, 1):
        g.post("LANDING LEG", "yellow", x + k * 2.9, y + 6.1, 0, 4.1, .13)
    g.parts += heavy_gear.drum_winch((x, 5, 0), 1.65, turn=math.pi)
    g.box("WINCH BED", "ochre", (x, 5, .15), (6, 6, .3))
    g.box("BOLLARD BED", "worn", (p.aft + 2, 5, .15), (2, 4, .3))
    g.unit("bitts", p.aft + 2, 5, .3, math.pi / 2, high=1.1)
    g.light((p.aft + 3, e + .75, 10.7), (1, 1, -1))


def _flare(g, p):
    x, z = p.flare, p.tip - 3.8
    if g.v.near:
        for s in (-1, 1):
            g.unit("bitts", x + 7, s * 3.4, 0, math.pi / 2, high=1.22)
            g.parts += heavy_gear.drum_winch((x - 3, s * 8, 0), 1.24, drums=1)
    n = g.v.pick(14, 12, 4)
    for s in (-1, 1):
        for t in (-1, 1):
            def corner(f, s=s, t=t):
                return (x + 15 * f + s * (5.25 - 4 * f), t * (5.25 - 4 * f), (z - 4) * f)
            g.box("TOWER FOOT", "worn", (*corner(0)[:2], .32), (1.6, 1.6, .64))
            for j in range(n):
                a, b = corner(j / n), corner((j + 1) / n)
                mat = "red" if j in (n - 2, n - 5) else "silver"
                g.rod("CHORD", mat, a, b, .305, 10)
                u, v = corner((j + 1) / n, -s, t), corner((j + 1) / n, s, -t)
                g.rod("BRACING", mat, a, u if s == t else v, .12, 6)
                if g.v.near:
                    g.rod("BRACING", mat, a, v if s == t else u, .12, 6)
                if g.v.close and s == t == -1:
                    g.box("REST", "worn", (b[0] - .68, b[1], b[2]), (1.5, 1.4, .16))
                    for f in np.arange(.04, 1, .052):
                        i, k, h = corner((j + f) / n)
                        g.rod("RUNG", "rail", (i - .42, k - .3, h), (i - .42, k + .3, h), .024, 5)
                    for k in (-.3, .3):
                        g.rod("STILE", "rail", np.add(a, (-.42, k, 0)), np.add(b, (-.42, k, 0)), .04, 6)
    g.run("FLARE RISER", [(p.forecastle, 0, 13.2), (x + 2.3, 0, 13.6), (x + 15, 0, z - 3)], .45, "worn")
    g.post("BURNER", "black", x + 15, 0, z - 4, z, .625)
    if g.v.near:
        for s in (-1, 1):
            g.run("IGNITER", [(x + 2, .65 * s, 0), (x + 2.3, .65 * s, 13.6), (x + 15, .65 * s, z - .4)], .065)
            g.lamps.append(F.nav(g.parts, f"tip.{s}", "round_red", (x + 15, 1.25 * s, z - 4), d=.29, h=.34))
        for t in np.arange(.17, 1, .16):
            g.beam("GUIDE", "steel", (x + 15 * t, 4 * t - 5.25, t * (z - 4)), (x + 15 * t, 5.25 - 4 * t, t * (z - 4)), .3)


def _far(p):
    return [D.beam("FAR", "silver", (p.flare, 0, 0), (p.flare + 15, 0, p.tip - 3.8), 8, 8, w1=2, h1=2)]


MODULES = (
    station("refuge", "Refuge and helicopter deck", _house, lambda p: p.hx + p.hab / 2,
            lambda p: [(p.hx, p.hx + p.hab, -30, 30, 0, 31.7), (p.hx, p.hx + p.hab, 10, 40, 18, 31)],
            lambda p: 120 * p.hab, lambda p: 11, (80000, 14600, 1630),
            lambda p: [block("upper", (p.hx + p.hab / 2, 0, 11), (p.hab, 28, 22)), block("green", (p.hx + p.hab / 2, 20, 29), (22, 22, 2))]),
    station("offload", "Stern hose reel and winch", _export, lambda p: p.aft + 9.5,
            lambda p: [(p.aft - 2, p.aft + 15.8, -18, 13.5, 0, 11.3)],
            lambda p: 600, lambda p: 4.8, (27000, 7200, 200),
            lambda p: [block("rope", (p.aft + 9, p.reel, 5), (10, 10, 10))]),
    station("flare", "Flare tower", _flare, lambda p: p.flare,
            lambda p: [(p.forecastle, -p.aft, -14, 14, 0, p.tip - 3.8)],
            lambda p: 460, lambda p: .34 * p.tip, (23000, 6100, 550), _far),
)
