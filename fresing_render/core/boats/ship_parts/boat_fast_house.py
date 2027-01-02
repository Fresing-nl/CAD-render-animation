"""The houses of the fast boats (task 0892c): one low cabin with a band of glass and a trunk in front of it, in five characters – pilot boat, crew boat with
the wheelhouse forward, rescue boat whose front glass leans back, patrol boat, survey boat with its long work room.

``Style`` holds what was read off the drawings: shares of the house's length and heights over the deck. ``_one`` builds a house of it. Its own zero = the
middle of its foot, on the deck; x forward. Heights keep their size on any boat; a longer house gets more windows and seats.
"""
import math
from dataclasses import dataclass

import numpy as np
from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..cabin import Ring, plate as wall_plate
from ..model import Model
from ..ship_frame import Field, House, Number, Option
from ...vehicles import kit
from ...vehicles.kit import Part, part, tube

E = np.array


@dataclass(frozen=True)
class Style:
    long: float                          # the house's length as a share of the boat's
    wide: float                          # its breadth as a share of the beam
    trunk: float                         # how much of it is the low trunk in front of the glass
    sill: float                          # where the glass begins and ends over the deck
    head: float
    lean: float                          # how far the front glass leans out over its foot (below 0: back)
    tuck: float                          # how far the sides lean in up to the roof
    nose: float = .62                    # the front's breadth as a share of the house's
    corner: float = .75                  # how long the slanting corner is
    cabin: float = 0.0                   # a work room behind the wheelhouse, with small windows, as a share
    over: float = .0                     # metres of roof over the deck behind it, on posts
    pitch: float = 1.25                  # metres of side glass from post to post
    band: bool = True                    # one dark band, or single windows in the white wall
    trunk_high: tuple = (1.15, .72)      # the trunk's top over the deck, at the glass and at its front


PILOT = Style(.5485, .515, .426, 1.03, 2.13, .46, .05, trunk_high=(1.12, .74))
CREW = Style(.4144, .765, .176, 1.18, 2.19, .80, .04, nose=.66, corner=.62, over=3.2, pitch=1.36, trunk_high=(1.06, .62))
RESCUE = Style(.4124, .60, .2625, 1.44, 2.32, -1.0, .20, nose=.60, corner=.62, pitch=1.05, trunk_high=(1.32, .62))
PATROL = Style(.462, .64, .348, 1.52, 2.64, .40, .10, pitch=1.45, trunk_high=(1.45, .92))
SURVEY = Style(.52, .66, .17, 1.28, 2.24, .55, .05, cabin=.46, pitch=1.15, trunk_high=(1.20, .80))
STYLES = {"pilot": PILOT, "crew": CREW, "rescue": RESCUE, "patrol": PATROL, "survey": SURVEY}


class Plan_:
    """The places of a house's walls from its length and breadth."""
    def __init__(self, s, long, wide):
        self.s, self.l, self.w = s, long, wide / 2
        self.aft, self.tip = -long / 2, long / 2
        self.front = self.tip - s.trunk * long                         # the foot of the front glass
        self.mid = self.aft + s.cabin * long                           # where the wheelhouse begins
        self.top = s.head + .30                                        # the roof's crown
        self.eaves = self.front + max(s.lean, 0) + .32

    def outline(self, x0, x1, w, nose=None, corner=None):
        n, c = nose or self.s.nose, corner or self.s.corner
        return tuple(K.mirrored([(x1, n * w), (x1 - c, w), (x0, w)]))


def loft(lo, hi, z0, z1):
    """A solid between two outlines with as many points: a round front stays one smooth face (``Cabin`` rounds every corner by itself)."""
    n = len(lo)
    V = E([(*p, z0) for p in lo] + [(*p, z1) for p in hi], float)
    i = np.arange(n)
    j = (i + 1) % n
    f = np.asarray(kit.m3.triangulate([E(lo, float)]), int)
    return H.solid(V, np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1), f[:, ::-1], np.asarray(kit.m3.triangulate([E(hi, float)]), int) + n]))


def nose(b, e, w, n, px=2.5, py=3.2):
    """Half a round front seen from above, from its tip at ``b`` back over ``e`` metres to the straight side at ``w``: points as far apart as they are bent alike."""
    t = np.linspace(0, math.pi / 2, 721)
    P = np.stack([b - e + e * np.sin(t) ** (2 / px), w * np.cos(t) ** (2 / py)], 1)[::-1]
    P[0] = (b, 0)
    d = np.diff(P, axis=0)
    turn = np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))
    far = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]
    way = far / far[-1] + np.r_[0, 0, np.cumsum(turn)] / max(turn.sum(), 1e-9)
    return [tuple(q) for q in np.stack([np.interp(np.linspace(.5 / (n - .5), 1, n) * way[-1], way, P[:, k]) for k in (0, 1)], 1)]                      # (the first one half a step from the middle: its mirror is the next)


def roof(parts, T, z, crown=.10, over=.16, trim="trim"):
    """A roof on the walls' upper outline: a slanting edge in the second colour, a crowned top, a gutter. Drawn as shells between outlines with as many points."""
    from ...vehicles.kit import rounded
    B = rounded(K.ccw(T), .16, by(8, 4, 1))
    out = lambda d, B=B: K.ring_out(B, d)                                                   # noqa: E731
    L = [(out(.02), z - .02), (out(over), z + .02), (out(over * .62), z + .17), (out(over * .3), z + .19)]
    for k, (lo, hi) in enumerate(zip(L[:-1], L[1:])):
        parts.append(part("ROOF EDGE" if k == 1 else "ROOF", trim if k == 1 else "house", *H.arrays(loft(lo[0], hi[0], lo[1], hi[1])), 26 if k == 1 else 10))
    C = rounded(K.ccw(T), .80, by(9, 5, 2))
    u = np.linspace(0, 1, by(12, 5, 2)) ** 1.5
    rows = [K.ring_out(C, .03 - .66 * q) for q in u]                                          # it rises quickly at its edge and runs out level
    hs = z + .185 + (crown + .005) * np.sin(u * math.pi / 2)
    V = E([(*p, h) for r, h in zip(rows, hs) for p in r])
    n = len(C)
    i = np.arange(n)
    j = (i + 1) % n
    F_ = [np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)]) + n * k for k in range(len(rows) - 1)]
    parts.append(part("ROOF", "house", V, np.concatenate([*F_, np.asarray(kit.m3.triangulate([E(rows[-1], float)]), int) + n * (len(rows) - 1)]), 40))
    if not light():
        parts.append(tube("ROOF GUTTER", "house", [(*p, z + .182) for p in K.ring_out(T, over * .42)], .013, by(6, 5, 3), closed=True))


def trunk(p, parts):
    """The low part in front of the glass: rounded in front, its top falling towards the bow, with hatches and a rail."""
    s, w = p.s, p.w
    if s.trunk <= .001:
        return
    a, b = p.front - s.corner - .12, p.tip                                               # back to the straight side of the house: its slanting corner stands on the trunk
    z0, z1 = s.trunk_high
    long = b - p.front
    q = min(.9, long * .45)
    e = max(q * 1.9, long * .8)                                                              # from above: straight sides, then a fair curve round to the front
    half = [*nose(b, e, .97 * w, by(33, 14, 5)), (a, .97 * w)]
    lo, hi = tuple(K.mirrored(half)), tuple(K.mirrored([(x - (.10 if x > a else 0), y - .05) for x, y in half]))
    big = 9
    cut = H.side_prism([(a - 1, z0), (p.front + .1, z0), (b - .1, z1 + .03), (b + 1, z1 - .10), (b + 1, 9), (a - 1, 9)], -big, big)
    V, T = H.arrays(loft(lo, hi, -.12, z0 + .05) - cut)
    parts.append(part("HOUSE", "house", V, T, 42))
    top = lambda x: float(np.interp(x, (p.front, b), (z0, z1)))                               # noqa: E731
    n = max(1, int(round(long / 1.9)))
    tilt = math.degrees(math.atan2(z0 - z1, long))
    for k in range(n):                                                                    # hatches of dark glass that light the cabin below
        x = p.front + long * (k + .55) / (n + .1)
        if x < b - .5 and long > 1.2:
            parts += F.turned([box("HATCH COAMING", "house", (.66, .66, .08), (0, 0, .03), .03), box("HATCH LID", "frame", (.60, .60, .03), (0, 0, .08), .02), *([] if light() else [box("HATCH GRIP", "steel", (.03, .16, .02), (.22, 0, .10), .006)])], y=tilt, t=(x, 0, top(x)))
    if long > 1.1:                                                                         # a low rail to hold on to along both edges, round the front
        L = [(b - e + e * math.sin(u) ** .80 - .10, .97 * w * math.cos(u) ** .62 - .13) for u in (0, .35, .65, .88, 1.12)]
        L = [(x, y, top(x) - .01) for x, y in ((p.front + .10, w - .13), *L)]
        parts += K.rail([*L, *[(x, -y, z) for x, y, z in L[::-1]]], .42, (), 1.05, .021)
    if not light() and s.trunk_high[0] > .9 and long > 1.6:                                      # small windows in its sides
        for x in np.arange(p.front + .5, b - max(q * 1.9, long * .8) - .1, 1.25):
            for sg in (1, -1):
                f = K.face((x + (.34 if sg > 0 else -.34), sg * (w - .028), z1 * .42), (-sg, 0, 0), (0, 0, 1), .68, .30)
                parts += port_light(f, .04, .02, .60, .26)


def port_light(w, a, b, wide, high):
    """A small window with round ends, set on a wall: its frame proud, the glass behind it."""
    from ...vehicles.kit import rounded
    P = [(a, b), (a + wide, b), (a + wide, b + high), (a, b + high)]
    r = high * .42
    n = by(6, 3, 1)
    if light():
        return [Part("PANE", "glass", w.space(E(P), .012), E([[0, 1, 2], [0, 2, 3]]), np.repeat(w.n[None], 4, 0))]
    put = lambda cs, d0, d1: H.arrays(cs.extrude(d1 - d0).transform(np.stack([w.u, w.v, w.n, w.o + w.n * d0], 1)))        # noqa: E731
    cs = lambda d: kit.m3.CrossSection([K.ccw(rounded(H.inset(P, d) if d else P, max(r - d, .01), n))])             # noqa: E731
    g = K.ccw(cs(.015).to_polygons()[0])
    return [part("WINDOW FRAME", "frame", *put(cs(-.035) - cs(.01), -.01, .030), 30), Part("PANE", "glass", w.space(g, .008), np.asarray(kit.m3.triangulate([g]), int), np.repeat(w.n[None], len(g), 0))]


def walls(v, p, parts, moves):
    """The walls, the glass, the doors, and what hangs on them. Seen from above: front, slanting corners, one slanting side pane, the straight sides, aft."""
    s, w = p.s, p.w
    lo, hi = s.sill, s.head
    lean, tuck = s.lean, s.tuck
    c0, c1 = s.corner, s.corner * (1.0 if lean > 0 else .8)
    fore = p.front + min(0, lean) - max(c0, c1) - .95                                            # aft of here all posts stand upright
    n0, n1 = s.nose, s.nose + (.08 if lean > 0 else -.02)
    ring = lambda z, x, y, n, c, a=0.0: Ring(z, tuple(K.mirrored([(x, n * y), (x - c, y), (fore, y), (p.aft + a, y)])))        # noqa: E731
    c = K.House([ring(-.12, p.front, w, n0, c0), ring(lo, p.front, w - .02, n0, c0), ring(hi, p.front + lean, w - tuck, n1, c1, 0 if lean > 0 else .10)], .07, .06, bands={1: "frame"} if s.band else {})
    c.drop = .14
    h = c.wall(1, 2).h
    kw = dict(rim=.040, r=.10 if s.band else .13, stand=.016)
    m = max(2, int(round(c.wall(1, 7).w / 1.05)))
    c.panes(1, 7, min(m, 3), .07, c.wall(1, 7).h - .07, .06, .10, **kw)
    for i in (0, 6):
        c.panes(1, i, 1, .07, c.wall(1, i).h - .07, .07, **kw)
    for i in (1, 5):
        c.panes(1, i, 1, .07, c.wall(1, i).h - .07, .07, **kw)
    side = c.wall(1, 2).w
    glass = side if not s.cabin else max(.9, fore - p.mid)
    n = max(1, int(round((glass - .1) / s.pitch)))
    g = .10 if s.band else .16
    each = (glass - .14 - (n - 1) * g) / n
    for i, sg in ((2, 1), (4, -1)):
        for k in range(n):
            a = .07 + k * (each + g)
            a0, a1 = (a, a + each) if sg > 0 else (side - a - each, side - a)
            c.pane(1, i, a0, .07, a1, h - .07, **kw)
        if s.cabin:                                                                          # the work room: a white wall with small windows
            q = side - glass
            u0, u1 = (glass + .02, side) if sg > 0 else (0, side - glass - .02)
            wl = c.wall(1, i)
            c.bits.append(wall_plate("HOUSE CABIN", "house", wl, strip(wl, u0, u1, -.01, h + .01), -.006, .012))
            for k in range(max(1, int(q / 1.35))):
                x = u0 + (k + .5) * q / max(1, int(q / 1.35))
                if not light():
                    c.bits += port_light(wl.__class__(wl.o + wl.n * .012, wl.u, wl.v, wl.n, wl.quad, wl.w, wl.h), x - .32, h * .5 - .17, .64, .34)
    aft = c.wall(0, 3)
    x = p.aft
    casing = K.face((x - .02, .50, 0), (0, -1, 0), (0, 0, 1), 1.0, hi)
    c.leaf(casing, None, .50, .12, .70, 1.74, "door_aft", title="Door aft", window=(.50, .88))              # the way out aft: a door in its own upright casing
    cased(c, (x - .02, x + (.12 if lean > 0 else .30)), (-.50, .50), (-.10, hi - .004))
    wa = c.wall(1, 3)
    for sg in (-1, 1):
        a = wa.w / 2 + sg * (.60 + (wa.w / 2 - .60) / 2)
        d = (wa.w / 2 - .60) / 2 - .09
        if d > .12:
            c.pane(1, 3, a - d, .16, a + d, h - .07, **kw)
    if v.style in SIDE_DOORS:                                                           # a low door in each side as well
        for i, sg in ((2, 1), (4, -1)):
            wl = c.wall(0, i)
            c.leaf(0, i, wl.w - .62 if sg > 0 else .62, .20, .66, wl.h - .26, "door_side_" + "ps"[sg < 0], left=sg < 0, window=(.60, .92), title="Side door")
    if not light():
        dress(v, p, c, aft)
    c.corner_beads(0, (2, 5))
    for q in c.parts():                                                                          # the band ends at the aft corners: her aft wall is white from the deck to the roof
        n = np.cross(q.V[q.T[:, 1]] - q.V[q.T[:, 0]], q.V[q.T[:, 2]] - q.V[q.T[:, 0]])
        mid = q.V[q.T].mean(1)
        back = (n[:, 0] < -.9 * np.linalg.norm(n, axis=1)) | ((mid[:, 0] < p.aft + .3) & (np.abs(mid[:, 1]) < .6)) if q.name == "HOUSE" and q.mat == "frame" else np.zeros(len(n), bool)
        parts += [Part(q.name, m, *kit.auto_smooth(*H.weld(q.V, q.T[k], 1e-5), 24)) for m, k in (("frame", ~back), ("house", back)) if k.any()] if back.any() else [q]
    moves.update(c.moves)
    return c


def cased(c, x, y, z):
    """The upright casing round the door drawn last: a piece of its own, or the dark band of the glass would run down over it."""
    M = S.box(x, y, z)
    if not light():
        M = M - c.holes[-1]
    c.bits.append(part("DOOR CASING", "house", *H.arrays(M), 25))


#: the styles with a low door in each side too
SIDE_DOORS = ("bridge", "cutter")


def strip(w, a0, a1, z0, z1):
    e = lambda a, z: (w.flat(w.at(a / w.w, z / w.h))[0], z)                                 # noqa: E731
    return [e(a0, z0), e(a1, z0), e(a1, z1), e(a0, z1)]


def dress(v, p, c, aft):
    add, s = c.bits.extend, p.s
    fr = c.wall(1, 7)
    m = 3 if fr.w > 1.9 else 2
    for k in range(m):                                                                          # a wiper on each front pane
        u, d = fr.w * (k + .5) / m, 1 if k < m / 2 else -1
        q = fr.h
        add(K.wiper(fr, (u - d * .12, .03), (u + d * .10, q * .32), (u + d * .34, q * .80)))
    for i in (1, 5):
        w1 = c.wall(1, i)
        c.bits.append(wall_plate("HOUSE SILL", "house", w1, strip(w1, -.01, w1.w + .01, -.03, .022), .0, .030))
    for i in (2, 4):                                                                           # a sill and a hand rail under the side windows, a drip over them
        w1, w0 = c.wall(1, i), c.wall(0, i)
        c.bits.append(wall_plate("HOUSE SILL", "house", w1, strip(w1, -.01, w1.w + .01, -.03, .022), .0, .030))
        add(K.grab(w0, .08, w0.w - .08, w0.h - .14, r=.020))
        by_door = 1.13 if v.style in SIDE_DOORS else .30                                     # (beside the door; the middle is the word's)
        add(K.wall_lamp(w0, w0.w - by_door if i == 2 else by_door, w0.h - .30, .075) if p.w > 1.4 else [])
    c.bits.append(wall_plate("HOUSE SILL", "house", fr, strip(fr, -.01, fr.w + .01, -.03, .018), .0, .026))
    w = aft.w
    add(K.wall_lamp(aft, w / 2 - .56, 1.95 if s.head > 2 else 1.7, .075) + K.extinguisher(aft, w / 2 + .62, .55) + K.sign(aft, w / 2 - .60, 1.35, .14, .18, "white", "red"))
    if w > 2.9:
        add(K.wall_box(aft, w / 2 - 1.05, 1.0, .30, .40, .14, "louvre", "signal") + K.hose_reel(aft, w / 2 + 1.12, .72, .22))
    if v.style == "patrol":                                                                    # small windows of the cabins below, before and behind the word
        for i in (2, 4):
            q = c.wall(0, i)
            for a in (.10 * q.w, .90 * q.w):
                c.bits.extend(port_light(q.__class__(q.o + q.n * .002, q.u, q.v, q.n, q.quad, q.w, q.h), a - .32, .58, .64, .28) if q.w > 3.6 else [])
    word = {"pilot": "PILOT", "rescue": "RESCUE", "survey": "SURVEY", "patrol": "PATROL", "name": v.name, "none": ""}[v.word]
    if word:
        for i in (2, 4):
            q = c.wall(0, i)
            free = q.w - (1.05 if v.style in SIDE_DOORS else 0)                                    # beside the side door, never over it
            hh = min(.44, .36 * q.h, (free - .5) / max(1, len(word)) * 1.25)
            add(K.letters(word, hh, lambda a, b, q=q, m=free / 2 if i == 2 else q.w - free / 2: (q.space(E([m + a, q.h * .30 + b]), .002), q.n), "black", "LETTERS", bold=.22))


def inside(v, p, parts):
    """Floor, ceiling, consoles, seats: what one sees through the glass."""
    s, w = p.s, p.w
    if light():
        return
    z = min(.20, s.sill - 1.0)
    parts += [part("CABIN FLOOR", "lining", *H.arrays(H.prism(p.outline(p.aft + .1, p.front - .08, w - .12), z - .03, z)), 30), part("CABIN CEILING", "ceiling", *H.arrays(H.prism(p.outline(p.aft + .16, p.front + min(0, s.lean) - .12, w - .16 - s.tuck), s.head - .06, s.head - .03)), 30)]
    parts += K.console(p.front - .12 + min(0, s.lean * .35), 0, z, 2 * w * s.nose - .12, .62, max(3, int(2 * w / .75)), min(.95, s.sill - z - .1))
    x = p.front - 1.35 + min(0, s.lean * .35)
    y = .30 * w + .12
    for q in (y, -y):
        parts += K.chair((x, q, z), 0)
    first, step = x - 1.15, .92
    rows = int(max(0, (first - p.aft - .6)) // step) + 1 if not s.cabin else int(max(0, first - p.mid - .3) // step) + 1
    ys = [q for q in ((.95 if w < 1.5 else .72) * w - (.08 if w < 1.5 else .0) - .22, *((w - .98,) if w > 1.55 else ()))]
    for k in range(rows if v.seats != "none" else 0):
        for q in ys:
            for sg in (1, -1):
                parts += K.chair((first - k * step, sg * q, z), 0, .86, base=False)
    if s.cabin:                                                                             # screens and racks in the work room
        parts += [box("BULKHEAD", "lining", (.05, 2 * w - .3, s.head - z - .1), (p.mid, 0, (s.head + z) / 2), 0), box("SCREEN", "screen", (.9, .03, .5), ((p.mid + p.aft) / 2, w - .2, z + 1.2), .01)]
    if v.helm == "yes":
        parts += K.person((x + .02, y, z), 0, "SITTING", "OFFICE", 1.80, 1, helmet=False)


#: how much larger the mast of a large boat is
MAST = {"bridge": 1.75, "cutter": 2.3}


def mast(v, p, parts, moves, lamps, x, r):
    """The mast on the roof: a leaning foot of plate, a radar, a pole with lamps and aerials; what stands about it."""
    s = p.s
    big = MAST.get(v.style, 1.0 if p.l > 6 else .85)
    parts += K.pylon((x, 0, r - .06), .74 * big, 1.05 * big, .46, .42, .26, -.32)
    top = r - .06 + .74 * big
    mx = x - .32
    got, mv = K.radar((mx + .46, 0, top), 1.15 * big, "radar", 30)
    parts += K.shelf((mx + .30, 0, top - .012), .95, .36) + got
    moves.update(mv)
    pole = {"tall": 1.95, "short": 1.05}[v.mast] * big
    parts += [tube("MAST POLE", "house", [(mx, 0, top - .05), (mx - .06, 0, top + pole)], [.050 * big ** .8, .030 * big ** .8], by(14, 9, 5))]
    for h, wide in ((.62, 1.05), *(((1.22, .62),) if v.mast == "tall" else ())):
        parts += [tube("MAST YARD", "house", [(mx - .03, -wide / 2, top + h * big), (mx - .03, wide / 2, top + h * big)], .018, by(9, 6, 4))]
    if not light():
        parts += K.mushroom((mx - .03, .48, top + .62 * big)) + K.mushroom((mx - .03, -.48, top + .62 * big), .055, .10) + K.wind_vane((mx - .03, -.24, top + .62 * big)) + K.camera((mx + .10, .14, top - .02)) + F.horn((p.front - .55, -.36, r - .05))
        parts += [tube("CABLE", "black", [(mx - .07, y, top + pole * .8), (mx - .06, y, top + .02), (x - .56, y, r)], .008, 5) for y in (-.02, .02)][:by(2, 1, 0)]
    with kit.at_level("close" if K.close() else "light"):
        lamps += S.lights(parts, (p.front + min(0, s.lean) - s.corner - .25, p.w - s.tuck + .27, s.head + .13), (mx + .09, 0, top + .30), (p.aft + (.02 - s.over if s.over else 0) - .10, 0, s.head + .10), (mx - .06, 0, top + pole + .09))
        q, mv = F.search(parts, "search", (p.front - .30 + min(0, s.lean), .0, r - .07), .13)
    lamps.append(q)
    moves.update(mv)
    if v.style == "pilot":                                                                      # white over red: a pilot boat at work
        parts.append(tube("LAMP POLE", "house", [(mx - .03, -.29, top + .62 * big), (mx - .03, -.29, top + 1.24)], .014, by(8, 5, 4)))
        lamps += [F.nav(parts, n, kind, (mx - .03, -.29, top + h), function="ram", d=.10, h=.12) for n, kind, h in (("pilot.red", "round_red", .92), ("pilot.white", "round_white", 1.32))]
    if v.style == "patrol":                                                                     # a blue lamp either side of the mast's foot
        parts += [q for sg in (1, -1) for q in (cyl("BLUE LAMP FOOT", "black", (x + .75, sg * .42, r - .08), (x + .75, sg * .42, r - .01), .10), cyl("BLUE LAMP", "crate_blue", (x + .75, sg * .42, r - .01), (x + .75, sg * .42, r + .16), .088, bevel=.02))]
    e = p.front + s.lean
    for sg in (1, -1):
        lamps.append(K.flood(parts, f"flood.{'ps'[sg < 0]}.0", (e - .05, sg * p.w * .46, s.head + .275), (1, .1 * sg, -.4), .22, .15))
        lamps.append(K.flood(parts, f"flood.{'ps'[sg < 0]}.1", (p.aft + .18 - s.over, sg * p.w * .55, s.head + (.25 if s.over else .275)), (-1, .1 * sg, -.6), .22, .15))


def on_roof(v, p, parts):
    """Low cowls, an air conditioner, whips, a rail."""
    s, r = p.s, p.top
    x0, x1 = p.aft + .2 - s.over * .6, p.front + min(0, s.lean) - .6
    if v.roof in ("cowls", "all") and not light():
        n = max(2, int((x1 - x0) / 1.35))
        for k in range(n):
            x = x0 + 1.3 + (x1 - x0 - 1.6) * k / max(1, n - 1)
            for sg in (1, -1):                                                                     # flat units of the air conditioning, louvres at their sides
                parts += [box("ROOF UNIT", "white", (.78, .52, .17), (x, sg * p.w * .56, r - .02), .055), box("ROOF UNIT", "white", (.86, .60, .05), (x, sg * p.w * .56, r - .08), .015)]
                parts += [box("ROOF UNIT LOUVRE", "louvre", (.40, .004, .05), (x, sg * p.w * .56 + q * .261, r - .015), .001, seg=0) for q in (1, -1)] if K.close() else []
    if v.roof in ("domes", "all"):
        parts += K.dome((x0 + .5, p.w * .5, r - .08), .27, .62) + K.dome((x0 + .5, -p.w * .5, r - .08), .20, .42, .08)
    for sg in (1, -1):
        parts += K.whip((p.aft + .25, sg * (p.w - s.tuck - .05), r - .10), 4.6 if sg > 0 else 3.1, (-.9, sg * .06), .015)
    if v.style == "survey":                                                                     # two satellite aerials far apart: from them she knows where she is and where she heads
        for sg in (1, -1):
            a, y = p.aft + .75, sg * (p.w - .42)
            parts += [tube("AERIAL POST", "house", [(a, y, r - .10), (a, y, r + .40)], .028, by(10, 7, 4)), cyl("AERIAL", "white", (a, y, r + .40), (a, y, r + .49), .16, by(36, 18, 8), r2=.11)]
    if not light():
        parts += K.cooler((x0 + .15, 0, r - .10), 180, .75, .34, .55) if v.roof != "cowls" else []
        q = p.w - s.tuck - .20
        L = [(x1 - .1, r - .07), (x0 + .4, r - .07)]
        parts += F.both(K.rail([(L[0][0], q, L[0][1]), (L[1][0], q, L[1][1])], .11, (), 1.1, .015))


def porch(p, parts):
    """The roof goes on aft over the deck, on two posts, with a ladder up."""
    s = p.s
    if not s.over:
        return
    a, b, w = p.aft - s.over, p.aft + .3, p.w - .10
    P = [(b, w), (a + .25, w), (a, w - .25)]
    P += [(x, -y) for x, y in P[::-1]]
    z = s.head
    V, T = H.arrays(kit.m3.Manifold.hull_points(E([(x, y, z + .06) for x, y in P] + [(x, y, z + .13) for x, y in P] + [(x + (.3 if x < p.aft - .2 else 0), y * .7, z + .19) for x, y in P])))
    parts.append(part("ROOF", "house", V, T, 24))
    parts += [tube("ROOF POST", "house", [(a + .35, sg * (w - .12), 0), (a + .35, sg * (w - .12), z + .08)], .045, by(14, 8, 5)) for sg in (1, -1)]
    parts += F.ladder((a + .20, -w + .62, 0), (a + .20, -w + .62, z + .5), .38)


def _style(v):
    return STYLES[v.style]


def _one(v):
    s = _style(v)
    p = Plan_(s, v.long, v.wide)
    parts, moves, lamps = [], {}, []
    trunk(p, parts)
    c = walls(v, p, parts, moves)
    porch(p, parts)
    roof(parts, c.rings[2].outline, s.head, .10, .17, "trim")
    inside(v, p, parts)
    x = {"pilot": p.aft + .95, "crew": p.aft + 1.0, "rescue": p.aft + .75, "patrol": p.aft + .95, "survey": max(p.mid, p.aft + 1.0)}.get(v.style, p.aft + 1.7)
    mast(v, p, parts, moves, lamps, x, p.top)
    on_roof(v, p, parts)
    parts = K.dressed(K.seen(parts))
    if v.style not in ("cutter", "bridge"):                                                   # the small ones' houses come out of a mould: no plates, no seams
        for q in parts:
            q.mat = "house" if q.mat == "walls" else q.mat
    return Model(parts, (), lamps, moves, [((p.front - 1.2, sg * (p.w + .005), s.sill * .8), (0, sg, 0), 1.2, .2) for sg in (1, -1)])


def _far(v):
    s = _style(v)
    p = Plan_(s, v.long, v.wide)
    f = p.front + s.lean / 2
    B = [("HOUSE", "house", p.aft, p.front, p.w, 0, s.sill), ("GLASS BAND", "frame", p.aft, f, p.w - .02, s.sill, s.head), ("ROOF", "funnel", p.aft - s.over, p.front + s.lean + .1, p.w + .05, s.head, s.head + .25), ("MAST", "house", p.aft + .7, p.aft + .9, .08, p.top, p.top + 2.2)]
    if s.trunk:
        B.append(("HOUSE", "house", p.front, p.tip, p.w * .85, 0, sum(s.trunk_high) / 2))
    return [box(n, m, (x1 - x0, 2 * y, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), 0) for n, m, x0, x1, y, z0, z1 in B]


def _rooms(v):
    s = _style(v)
    p = Plan_(s, v.long, v.wide)
    r, e = p.top, p.front + max(s.lean, 0) + .35
    big = MAST.get(v.style, 1.0 if p.l > 6 else .85)
    t = p.tip - p.front                                                 # (the trunk narrows towards the bow, as the deck does)
    cut = p.front + .45 * t
    low = [(p.aft - .25, p.front, p.w + .16), (p.front, cut, p.w), (cut, p.tip - .22 * t, .93 * p.w), (p.tip - .22 * t, p.tip - .10 * t, .80 * p.w), (p.tip - .10 * t, p.tip + .02, .66 * p.w)] if s.trunk > .15 else [(p.aft - .25, p.front - 1.1 * s.corner, p.w + .10), (p.front - 1.1 * s.corner, p.front - .4 * s.corner, .92 * p.w), (p.front - .4 * s.corner, p.tip + .02, (s.nose + .10) * p.w)]
    out = [*((a, b, -y, y, 0.0, min(s.sill, .99)) for a, b, y in low), (p.aft - .25, p.tip if s.trunk <= .15 else p.front + .1, -p.w - .16, p.w + .16, min(s.sill, 1.01), s.sill + .02), (p.aft - .2, e, -p.w - .24, p.w + .24, s.sill, r + .65), (p.aft - 1.0, p.front, -.58 * big - .1, .58 * big + .1, r + .65, r + 2.85 * big + .35)]
    if v.style in MAST:
        out.append((p.aft, p.front, -p.w - .75, p.w + .75, s.head - .15, r + .3))                 # her side lamps on their shelves
    if s.over:
        out += [(p.aft - s.over - .35, p.aft - .2, -p.w - .1, p.w + .1, s.head, r + .5), (p.aft - s.over - .05, p.aft - s.over + .65, -p.w + .30, -p.w + 1.15, 0, s.head)]
        out += [(p.aft - s.over + .20, p.aft - s.over + .50, sg * (p.w - .22) - .15, sg * (p.w - .22) + .15, 0, s.head) for sg in (1, -1)]      # the posts under the roof's end
    if s.trunk > .15:
        out.append((p.front, p.tip, -p.w, p.w, min(s.sill, 1.01), s.trunk_high[0] + .75))
    out += [(p.aft - 1.2, p.aft + .4, sg * (p.w - .05) - .4, sg * (p.w - .05) + .4, r + .3, r + 5.1) for sg in (1, -1)]
    return tuple(out)


def INDOORS(v):
    """[(x, y, z, watt)]: lamps under the ceiling, for a picture at dusk."""
    p = Plan_(_style(v), v.long, v.wide)
    n = max(2, int((p.front - p.aft) / 2))
    return [(p.aft + (p.front - p.aft) * (k + .5) / n, 0, p.s.head - .25, 110) for k in range(n)]


def _pick(i, label, options, group="House"):
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


WORDS = (("name", "Her name"), ("pilot", "PILOT"), ("rescue", "RESCUE"), ("patrol", "PATROL"), ("survey", "SURVEY"), ("none", "Nothing", .5))


def house(style, i, label, ships, tonnes, word="name", roof_="cowls"):
    s = STYLES[style]
    first = lambda opts, k: tuple(sorted(opts, key=lambda o: o[0] != k))                        # noqa: E731
    size = lambda v: (v.long, v.wide, s.head + .30)                                          # noqa: E731
    return House(i, label, lambda v: _one(v), ships=ships, weight=0, share=0, places=("middle",), asks=("name", "beam"), size=size, rooms=_rooms,
                 roof=lambda v: (Plan_(s, v.long, v.wide).aft + 1.6, Plan_(s, v.long, v.wide).front - .8, v.wide * .3, s.head + .22), eye=lambda v: (Plan_(s, v.long, v.wide).front, (s.sill + s.head) / 2),
                 mass=lambda v: tonnes * v.long * v.wide / 10, high=lambda v: 1.3, distant=_far, limits=(90000, 36000, 3600),
                 fields=(_pick("style", "Character", ((style, label),)), Number("long", "Length", 4.0, 16.0, .05, "m", True, "House"), Number("wide", "Breadth", 1.8, 5.2, .05, "m", True, "House"),
                         _pick("mast", "Mast", (("tall", "Tall"), ("short", "Short", .5))), _pick("roof", "On its roof", first((("cowls", "Low cowls over the air inlets"), ("domes", "Domes and air conditioner", .6), ("all", "Both", .4), ("bare", "Nothing", .3)), roof_)),
                         _pick("word", "Word on the side", first(WORDS, word)), _pick("seats", "Seats behind the wheel", (("rows", "Rows"), ("none", "None", .3))), _pick("helm", "Someone at the wheel", (("yes", "Yes"), ("no", "No", .5)))),
                 auto={"long": lambda f: s.long * f["length"], "wide": lambda f: s.wide * f["beam"]})


MODULES = (
    house("pilot", "fast_pilot_house", "Pilot boat's house, a trunk in front", (13, 29), 1.3, "pilot", "cowls"),
    house("crew", "fast_crew_house", "Broad cabin forward, roof over the deck behind it", (13, 29), 1.2, "name", "cowls"),
    house("rescue", "fast_rescue_house", "Rescue boat's house, front glass leaning back", (13, 29), 1.4, "rescue", "domes"),
    house("patrol", "fast_patrol_house", "Patrol boat's house, a long trunk in front", (13, 29), 1.3, "patrol", "domes"),
    house("survey", "fast_survey_house", "Wheelhouse with a work room behind it", (13, 29), 1.3, "survey", "all"),
)
