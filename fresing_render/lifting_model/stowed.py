"""What a real crane carries along (task 0807b, the owner's wish of 22 Dec 2026): slings and shackles on their frame, mats
for under the outriggers, wooden mats, a storage chest, cones, chocks, a fire extinguisher, jerrycans, air tanks,
batteries, aerials, horns, a cable reel, the wind meter and lamp on the boom head. OpenCascade, no Blender; mm.

Every function gives rows ``(Part, 4 x 4)`` in its own frame: x along the machine, +y outwards, standing on z = 0, centred
in x and y unless it says otherwise (``put`` places them; for the right side of a crane ``side=-1`` turns the whole thing
half round). ``light=True``: the same size, plain shapes. Generic shapes, nobody's product, no names or signs on them.

Their weight does not count in a made crane's centre of gravity (``common.STOWED``: they are carried, a few hundred kg).
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from ..core.lifting_gear import SHACKLES
from ..demo_model import geom as g
from ..demo_model.geom import Part
from . import common as K
from . import details as D

RED = (0.72, 0.07, 0.06)
WOOD = (0.52, 0.40, 0.25)
BLUE = (0.05, 0.24, 0.55)
GREEN = (0.10, 0.46, 0.22)
STRAP = (0.85, 0.36, 0.03)
FRAME = K.CARRIER_GREY
HALF_TURN = g.Rot((0, 0, 1), 180.0)


def put(asm, rows, x: float, y: float, z: float, side: float = 1.0) -> None:
    """Rows into ``asm``: their origin at x, side * y, z."""
    turn = g.T(x, side * y, z) @ (HALF_TURN if side < 0 else g.T())
    for part, m in rows:
        K.put(asm, part, turn @ m)


def _box(x0, x1, y0, y1, z0, z1):
    return g.box(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0)


def _rbox(x0, x1, y0, y1, z0, z1, r, light=False):
    if light:
        return _box(x0, x1, y0, y1, z0, z1)
    return g.prism(D.round_rect(x1 - x0, y1 - y0, r, (0.5 * (x0 + x1), 0.5 * (y0 + y1))), z1 - z0, g.T(0, 0, z0))


# ---------------------------------------------------------------------------------------------------------------------
# on the deck

def _bar(r: float, R: float, n: int = 10) -> list:
    """A round bar's section as ``n`` flats at distance ``R`` from the axis it is turned about: a true torus came out at 9,000
    triangles a ring, six of them were a quarter of the smallest crane's."""
    return [(R + r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]


class Sling(NamedTuple):
    wll: float                    # t, straight
    width: float                  # mm, one strand
    t: float                      # mm, its thickness
    colour: tuple


class Gear(NamedTuple):
    slings: tuple                 # three sizes
    shackles: tuple               # the bow's Ø of the big and the small one, mm
    wire: float                   # a wire sling's Ø, mm
    heavy: bool                   # shackles too big for a rail on the sling frame


SLING_STEPS = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0, 125.0, 150.0)
#: EN 1492: the colour says the working load (t); 10 t and above is orange
SLING_COLOURS = ((1.0, (0.33, 0.13, 0.45)), (2.0, GREEN), (3.0, D.YELLOW), (4.0, (0.42, 0.43, 0.44)), (5.0, RED), (6.0, (0.30, 0.16, 0.08)),
                 (8.0, BLUE), (10.0, STRAP))


def duty(rated: float) -> Gear:
    """The lifting gear a crane of this rated load (t) carries (the owner, 22 Dec 2026: "lifting equipment for a large crane is
    typically not light duty"): a load hangs on four legs, so one sling, one shackle and one wire carry about an eighth
    to a sixteenth of it. Sizes as in ``core/lifting_gear`` (round slings, shackle pin 9.8 x root of the t, wire ropes)."""
    slings = []
    for part in (16.0, 11.0, 8.0):
        w = min(SLING_STEPS, key=lambda q: abs(math.log(q * part / max(rated, 1.0))))
        wide = 98.0 * (w / 10.0) ** 0.45 if w > 10.0 else 45.0 + 5.3 * w
        colour = [c for q, c in SLING_COLOURS if q <= w][-1]
        slings.append(Sling(w, min(wide, 230.0), min(max(11.0, 15.0 * math.sqrt(w / 10.0)), 38.0), colour))
    fits = [q for q in SHACKLES if q >= rated / 8.0] or [SHACKLES[-1]]
    k = SHACKLES.index(fits[0])
    bow = tuple(0.85 * 9.8 * math.sqrt(SHACKLES[max(0, i)]) for i in (k, k - 2))
    return Gear(tuple(slings), bow, min(max(14.0, 40.0 * math.sqrt(rated / 168.0)), 76.0), bow[0] > 26.5)


def loop(length: float, width: float, r: float = 22.0, t: float = 14.0):
    """A round sling hanging over a peg of radius ``r`` - 2 that lies along y at the origin: a flat endless loop."""
    lo = (0.0, -(length - 2 * r))
    rl = 2.1 * r
    outer, inner = D.hull((0.0, 0.0), r + t, lo, rl + t), D.hull((0.0, 0.0), r, lo, rl)
    return g.cut(D.across(outer, -width / 2, width / 2), D.across(inner, -width / 2 - 1, width / 2 + 1))


def _facets(sections):
    """A closed solid of flat triangles through sections (lists of points): meshed as it is, whatever the quality."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def face(points):
        poly = BRepBuilderAPI_MakePolygon()
        for q in points:
            poly.Add(g.P(q))
        poly.Close()
        return BRepBuilderAPI_MakeFace(poly.Wire(), True).Face()

    sew = BRepBuilderAPI_Sewing(1e-3)
    n = len(sections[0])
    for a, b in zip(sections[:-1], sections[1:]):
        for k in range(n):
            j = (k + 1) % n
            sew.Add(face([a[k], a[j], b[j]]))
            sew.Add(face([a[k], b[j], b[k]]))
    sew.Add(face(sections[0][::-1]))
    sew.Add(face(sections[-1]))
    sew.Perform()
    shell = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL).Current()
    solid = BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(shell) if hasattr(TopoDS, "Shell_s") else TopoDS.Shell(shell)).Solid()
    return solid if g.volume(solid) > 0 else solid.Reversed()


def _strands(line, r: float, light: bool = False, tight: bool = False):
    """A wire rope along a line of points: six strands laid round each other (its lay 6.5 x its Ø). Light: a plain bar.
    ``tight``: a rope bent round something – flat facets (the importer cuts twisted faces this small into 20,000 triangles)."""
    line = np.asarray(line, float)
    way = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    if light or tight:
        P_ = line
    else:                                                          # evenly: a smooth surface through uneven sections runs wild
        n = int(math.ceil(way[-1] / (1.7 * r)))
        P_ = np.array([np.interp(np.linspace(0.0, way[-1], n + 1), way, line[:, k]) for k in range(3)]).T
    t = np.gradient(P_, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    if tight:
        t[0], t[-1] = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)            # an eye stands square on its ferrule
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    u = np.cross(t[0], (0.0, 1.0, 0.0))
    out = []
    for q, d, along in zip(P_, t, s):
        u = u - d * (u @ d)                                        # carried along without turning; the lay is the turn
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        if light:
            out.append([q + r * (math.cos(a) * u + math.sin(a) * v) for a in (math.pi * (k + 0.5) / 2 for k in range(4))])
            continue
        lay = 2 * math.pi * along / (13.0 * r)
        out.append([q + (r if k % 2 == 0 else 0.76 * r) * (math.cos(lay + math.pi * k / 6) * u + math.sin(lay + math.pi * k / 6) * v)
                    for k in range(12)])
    return _facets(out) if tight and not light else g.loft(out, ruled=light)


def wire_sling(drop: float, R: float, d: float, rp: float, light: bool = False):
    """A wire rope sling as a rigger hangs it away: both spliced eyes over one peg (radius ``rp``, along y at the origin), each
    closed with a pressed ferrule, the rope a wide bight below. ``drop`` = how far it hangs, ``R`` = the bight's radius,
    ``d`` = the rope's Ø. It takes ``wire_sling_room(d)`` along the peg. (Drawn as plain rings first: "circles", the owner.)
    Rows (part, place): rope, two eyes, two ferrules, each ending where the next begins – joining them to one solid takes
    OpenCascade minutes."""
    r = d / 2
    o = 1.02 * r                                                   # the rope and its dead end side by side in the ferrule
    down = drop - R - r                                            # the bight's middle below the peg
    lean = math.asin((R - o) / down)
    run = down * math.cos(lean)                                    # along a leg to where the bight begins
    re = rp + 1.5 + r                                              # the eye's middle line round the peg
    e1 = re + 1.8 * d                                              # the ferrule: from here …
    e2 = e1 + 2.6 * d                                              # … to here down the leg
    ya = 1.4 * r
    far = math.hypot(o, e1)
    a = math.atan2(-e1, o) + math.acos(re / far)                   # where the eye leaves the peg's round
    n = 4 if light else 8
    eye = [(-o, 0.0, 0.2 - e1)] + [(re * math.cos(q), 0.0, re * math.sin(q)) for q in np.linspace(math.pi - a, a, n + 1)] + [(o, 0.0, 0.2 - e1)]
    c, w = math.cos(lean), math.sin(lean)
    leg = [(o * c + z * w, o * w - z * c) for z in (e2, run)]      # leaning out to +x
    m = 6 if light else 48
    line = [(x, -ya, z) for x, z in leg]
    for k in range(1, m):
        f = k / m
        q = lean - (math.pi + 2 * lean) * f
        line.append((R * math.cos(q), -ya + 2 * ya * f * f * (3 - 2 * f), -down + R * math.sin(q)))
    line += [(-x, ya, z) for x, z in leg[::-1]]
    rope = Part("WIRE SLING", _strands(line, r, light), K.STEEL)
    eye = Part("WIRE SLING EYE", _strands(eye, r, light, tight=True), K.STEEL)
    ferrule = Part("WIRE SLING FERRULE", g.xform(g.prism(D.hull((-o, 0.0), 1.27 * r, (o, 0.0), 1.27 * r), e2 - e1), g.T(0, 0, -e2)), K.STEEL)
    rows = [(rope, g.T())]
    for turn in (0.0, 180.0):
        m = g.Rot((0, 0, 1), turn) @ g.T(0, -ya, 0) @ g.Rot((0, 1, 0), -math.degrees(lean))
        rows += [(eye, m), (ferrule, m)]
    return rows


def wire_sling_bight(drop: float, R: float, d: float, rp: float) -> float:
    """The widest bight up to ``R`` that leaves a straight piece of rope below the ferrules (0: no room for a sling)."""
    while R >= 2.2 * d:
        down = drop - R - d / 2
        if down > 2.0 * R and down * math.cos(math.asin(R / down)) > rp + 1.5 + d / 2 + 5.2 * d:
            return R
        R -= 0.1 * d
    return 0.0


def wire_sling_room(d: float) -> float:
    return 2.75 * d


def shackle(d: float, light: bool = False):
    """A bow shackle hanging with its bow over a bar along x at the origin (the bar's radius: up to 0.9 x d)."""
    ri = 1.35 * d
    r = d / 2
    zc = 0.9 * d + 0.4 - ri                                        # the bow's middle: its inside rests on the bar
    leg = 1.9 * d
    if light:
        return g.fuse(_box(-r, r, -ri - d, ri + d, zc + ri, zc + ri + d), _box(-r, r, -ri - d, -ri, zc - leg, zc + ri + 1),
                      _box(-r, r, ri, ri + d, zc - leg, zc + ri + 1), _box(-r, r, -ri - d, ri + d, zc - leg - d, zc - leg))
    ring = g.revolve(_bar(r, ri + r), (0, 0, zc), (1, 0, 0))
    bow = g.cut(ring, _box(-2 * r, 2 * r, -ri - 3 * d, ri + 3 * d, zc - ri - 3 * d, zc))
    legs = [g.cyl(r, leg, (0, sy * (ri + r), zc - leg)) for sy in (-1, 1)]
    eyes = [g.cyl(1.05 * d, 1.1 * d, (0, sy * (ri + r) - 0.55 * d, zc - leg - 0.5 * d), (0, 1, 0)) for sy in (-1, 1)]
    pin = g.cyl(0.56 * d, 2 * (ri + d) + 1.5 * d, (0, -(ri + d) - 0.6 * d, zc - leg - 0.5 * d), (0, 1, 0))
    return g.fuse(bow, *legs, *eyes, pin)


def sling_frame(l: float, d: float, h: float, light: bool = False, gear: Gear | None = None) -> list:
    """An open steel frame: round slings and wire rope slings on pegs under its top bar, on a small crane shackles on a
    rail below; heavy ones have a rack of their own (``shackle_rack``)."""
    gear = gear or duty(40.0)
    b = 50.0
    x, y = l / 2, d / 2
    rail, zr = (0.0, 0.08 * h) if gear.heavy else (14.0, 0.40 * h)
    solid = _frame(x, y, h, b, (0.0, 0.42 * h, h - b))
    solid += [_box(-x + 1, x - 1, -b / 2, b / 2, h - b, h)]        # the bar the pegs stand on
    if rail:
        solid.append(g.cyl(rail, 2 * x - 20.0, (-x + 10.0, y - b / 2, zr), (1, 0, 0)))  # the shackles' rail, outside
    t = max(q.t for q in gear.slings)
    rp = 20.0 if not gear.heavy else min(34.0, 14.0 + 0.8 * t)
    zp = h - b - rp - 14.0
    # what hangs there, along the bar: loops, a wire sling, loops, a wire sling …
    rw = gear.wire / 2
    drop = zp - zr - (60.0 if gear.heavy else 75.0)                # clear of the shackles
    R = min(0.30 * drop, 0.13 * l if not gear.heavy else 0.20 * l, 190.0 if not gear.heavy else 300.0)     # a sling's bight
    R = wire_sling_bight(drop, R, 2 * rw, rp)
    slots, left = [], l - 2 * b - 30.0
    lw = 2 * (2.1 * (rp + 2.0) + t) + 14.0
    order = ("loop", "loop", "wire", "loop", "loop", "loop", "wire", "loop", "loop", "loop") if not gear.heavy else ("wire",) + 6 * ("loop",)
    for kind in order:
        w = lw if kind == "loop" else 2 * (R + rw) + 14.0
        if w <= left and not (kind == "wire" and not R):
            slots.append((kind, w))
            left -= w
    at, u = [], -l / 2 + b + 15.0
    for kind, w in slots:
        w += left / len(slots)
        at.append((kind, u + 0.5 * w))
        u += w
    pegs = [g.fuse(g.cyl(rp, 2 * (y - 70.0), (u, -(y - 70.0), zp), (0, 1, 0)), _box(u - 12, u + 12, -b / 2 + 1, b / 2 - 1, zp, h - b + 5)) for _k, u in at]
    rows = [(Part("STOWAGE FRAME", g.fuse(*solid, *pegs), FRAME), g.T())]
    room = y - 70.0 - b / 2
    wire = wire_sling(drop, R, 2 * rw, rp, light) if any(k == "wire" for k, _u in at) else []
    pitch = wire_sling_room(2 * rw)
    turns = max(1, min(2, int(room // pitch)))
    made = {}
    for k, (kind, u) in enumerate(at):
        for sy in (-1, 1):
            yc = sy * 0.5 * (b / 2 + y - 70.0)
            if kind == "wire":
                rows += [(q, g.T(u, yc + (i - 0.5 * (turns - 1)) * pitch, zp) @ m) for i in range(turns) for q, m in wire]
                continue
            q = gear.slings[(k + (sy > 0)) % len(gear.slings)]
            ln = (0.80 * zp if sy < 0 or not rail else zp - zr - 75.0) * (1.0 - 0.09 * ((k + (sy > 0)) % 3))     # outside: clear of the shackles
            if ln < 120.0:
                continue
            key = (q, round(ln))
            if key not in made:
                made[key] = Part("WEBBING LOOP", loop(ln, min(q.width, room - 8.0), rp + 2.0, q.t), q.colour)
            rows.append((made[key], g.T(u, yc, zp)))
    if rail:
        m = max(2, int((l - 2 * b - 60.0) // 190.0))
        q = Part("BOW SHACKLE", shackle(gear.shackles[0], light), K.STEEL)
        for k in range(m):
            rows.append((q, g.T(-x + b + 30.0 + (k + 0.5) * (l - 2 * b - 60.0) / m, y - b / 2, zr)))
    return rows


def _frame(x, y, h, b, crosses):
    """Four posts, cross bars at both ends at these heights, a rail along each foot."""
    out = [_box(sx * x - (b if sx > 0 else 0), sx * x + (0 if sx > 0 else b), sy * y - (b if sy > 0 else 0), sy * y + (0 if sy > 0 else b), 0, h)
           for sx in (-1, 1) for sy in (-1, 1)]
    for sx in (-1, 1):
        a, e = (x - b, x) if sx > 0 else (-x, -x + b)
        out += [_box(a, e, -y + 1, y - 1, z, z + b) for z in crosses]
    return out + [_box(-x + 1, x - 1, sy * y - (b if sy > 0 else 0), sy * y + (0 if sy > 0 else b), 0.0, 0.8 * b) for sy in (-1, 1)]


def shackle_rack(l: float, d: float, h: float, light: bool = False, gear: Gear | None = None) -> list:
    """Heavy bow shackles on two bars through a frame, the biggest on top (a man lifts them off with the crane's hook)."""
    gear = gear or duty(250.0)
    b = 60.0
    x, y = l / 2, d / 2
    big, small = gear.shackles
    r1, r2 = 0.42 * big, 0.42 * small
    z1 = h - 0.9 * big - big - 12.0
    z2 = z1 - 3.45 * big - 1.95 * small - 30.0
    bars = [(z1, r1, big)] + ([(z2, r2, small)] if z2 - 3.45 * small > 60.0 else [])
    solid = _frame(x, y, h, b, (0.0, h - b))
    for z, r, _q in bars:
        solid.append(g.cyl(r, 2 * x - 20.0, (-x + 10.0, 0.0, z), (1, 0, 0)))
        solid += [_box(sx * x - (b if sx > 0 else 0), sx * x + (0 if sx > 0 else b), -y + 1, y - 1, z - 0.5 * b, z + 0.5 * b) for sx in (-1, 1)]
    rows = [(Part("STOWAGE FRAME", g.fuse(*solid), FRAME), g.T())]
    free = l - 2 * b - 30.0
    for z, _r, q in bars:
        part = Part("BOW SHACKLE", shackle(q, light), K.STEEL)
        m = max(1, int(free // (2.1 * q + 28.0)))
        rows += [(part, g.T(-free / 2 + (k + 0.5) * free / m, 0.0, z)) for k in range(m)]
    return rows


def wooden_mats(l: float, d: float, n: int, light: bool = False, t: float = 95.0) -> list:
    """``n`` mats of thick planks on bearers, two straps over the stack."""
    gap = 45.0
    planks = max(3, int(round(d / 210.0)))
    w = d / planks
    s = _box(-l / 2, l / 2, -d / 2, d / 2, 0, t)
    if not light:                                                  # the joints between the planks, the rods' heads
        cuts = [_box(-l / 2 - 1, l / 2 + 1, -d / 2 + k * w - 4, -d / 2 + k * w + 4, z0, z1) for k in range(1, planks) for z0, z1 in ((-1, 30), (t - 30, t + 1))]
        cuts += [g.cyl(26.0, 12.0, (u * l, sy * d / 2 - (11.0 if sy > 0 else 1.0), t / 2), (0, 1, 0)) for u in (-0.38, 0.38) for sy in (-1, 1)]
        s = g.cut(s, *cuts)
    mat = Part("WOODEN MAT", s, WOOD)
    bearer = Part("WOODEN BEARER", _box(-45, 45, -d / 2 + 15, d / 2 - 15, 0, gap), (0.44, 0.33, 0.20))
    rows, z = [], 0.0
    for _k in range(n):
        rows += [(bearer, g.T(u * l, 0, z)) for u in (-0.3, 0.3)]
        rows.append((mat, g.T(0, 0, z + gap)))
        z += gap + t
    if not light:
        o, i = 6.0, 2.0
        band = g.cut(_box(-24, 24, -d / 2 - o, d / 2 + o, 0, z + o), _box(-25, 25, -d / 2 - i, d / 2 + i, -1, z + i))
        ratchet = _box(-32, 32, d / 2 + o - 1, d / 2 + o + 30, 0.45 * z, 0.45 * z + 120.0)
        strap = Part("LASHING STRAP", g.fuse(band, ratchet), STRAP)
        rows += [(strap, g.T(u * l, 0, 0)) for u in (-0.17, 0.17)]
    return rows


def outrigger_mats(size: float, n: int, light: bool = False, t: float = 60.0) -> list:
    """Square plastic mats for under the outriggers, on edge in their holder, a rope grip on each."""
    gap = 14.0
    d = n * (t + gap) + gap
    e = 12.0
    base = 40.0
    s = [_box(-size / 2, size / 2, -d / 2 - e, d / 2 + e, 0, base)]
    for sy in (-1, 1):                                             # two posts on either side
        a, b = sorted((sy * d / 2, sy * (d / 2 + e)))
        s += [_box(u * size - 35, u * size + 35, a, b, 1.0, 0.62 * size) for u in (-0.32, 0.32)]
    rows = [(Part("MAT HOLDER", g.fuse(*s), FRAME), g.T())]
    r = 0.12 * size
    hole = D.round_rect(0.24 * size, 0.075 * size, 0.036 * size, (0, 0.40 * size))
    m = g.cut(D.across(D.round_rect(size, size, r), -t / 2, t / 2), D.across(hole, -t, t)) if not light else _box(-size / 2, size / 2, -t / 2, t / 2, -size / 2, size / 2)
    mat = Part("OUTRIGGER MAT", m, D.BLACK)
    for k in range(n):
        rows.append((mat, g.T(0, -d / 2 + gap + t / 2 + k * (t + gap), base + size / 2 + 0.5)))
    return rows


def chest(l: float, d: float, h: float, light: bool = False, color=None) -> list:
    """A steel storage chest: a lid with a lip, ribs, two latches in front, a grip at each end, feet."""
    color = color or K.BOOM_YELLOW
    zl = 0.80 * h
    foot = 40.0
    s = [_rbox(-l / 2 + 12, l / 2 - 12, -d / 2 + 12, d / 2 - 12, foot, zl, 18.0, light)]
    s += [_box(u * l - 45, u * l + 45, -d / 2 + 20, d / 2 - 20, 0, foot + 2) for u in (-0.36, 0.36)]
    if not light:
        s += [_box(u * l - 18, u * l + 18, -d / 2 + 4, d / 2 - 4, foot + 25, zl - 60) for u in (-0.20, 0.20)]
    body = Part("STORAGE CHEST", g.fuse(*s), color)
    lid = Part("STORAGE CHEST LID", _lid(l, d, zl + 1.0, h, light), color)
    rows = [(body, g.T()), (lid, g.T())]
    if light:
        return rows
    latch = Part("CHEST LATCH", g.fuse(_box(-24, 24, 0, 8, -70, 34), g.cyl(7.0, 60.0, (-30, 13.0, -58), (1, 0, 0)),
                                       _box(-10, 10, 4, 18, -64, -10)), D.BLACK)
    rows += [(latch, g.T(u * l, d / 2 + 0.6, zl - 10)) for u in (-0.30, 0.30)]
    grip = Part("CHEST GRIP", g.fuse(*[_box(0, 34, sy * 62 - 7, sy * 62 + 7, -7, 7) for sy in (-1, 1)], g.cyl(8.0, 140.0, (30.0, -70.0, 0), (0, 1, 0))), D.BLACK)
    rows += [(grip, g.T(l / 2 - 11.4, 0, 0.55 * h)), (grip, g.T(-l / 2 + 11.4, 0, 0.55 * h) @ HALF_TURN)]
    return rows


def _lid(l, d, z0, z1, light):
    if light:
        return _box(-l / 2, l / 2, -d / 2, d / 2, z0, z1)
    top = g.prism(D.rounded([(-d / 2, z0), (d / 2, z0), (d / 2, z1 - 22), (d / 2 - 90, z1), (-d / 2 + 90, z1), (-d / 2, z1 - 22)], [0, 0, 14, 40, 40, 14]),
                  l, D._face((-l / 2, 0, 0)))
    return top


def cones(n: int = 4, h: float = 520.0, light: bool = False) -> list:
    """Traffic cones, one on the other; the top one shows its white sleeve."""
    r0, r1, wall, plate = 0.215 * h, 0.05 * h, 6.0, 24.0
    k = (r0 - r1) / (h - plate)
    pitch = wall / k + 0.4
    ri = r0 - wall + k * plate                                     # inside it widens on down to the ground: they nest
    shell = g.revolve([(ri, 0.0), (r0 + 4.0, 0.0), (r0 + 4.0, plate - 4.0), (r0, plate), (r1, h), (r1 - wall, h)])
    b = 0.36 * h
    foot = g.cut(_rbox(-b, b, -b, b, 0, plate, 60.0, light), g.cyl(r0 + 2.0, plate + 2, (0, 0, -1)))
    cone = Part("TRAFFIC CONE", g.fuse(shell, foot), D.AMBER)
    rows = [(cone, g.T(0, 0, j * pitch)) for j in range(n)]
    za, zb = 0.42 * h, 0.72 * h
    ra, rb = r0 - k * (za - plate) + 0.6, r0 - k * (zb - plate) + 0.6
    rows.append((Part("TRAFFIC CONE SLEEVE", g.revolve([(ra, za), (ra + 2.0, za), (rb + 2.0, zb), (rb, zb)]), D.WHITE), g.T(0, 0, (n - 1) * pitch)))
    return rows


def jerrycans(n: int = 2, light: bool = False) -> list:
    """Jerrycans side by side (along x) in a low holder."""
    l, d, h, gap = 170.0, 345.0, 465.0, 18.0
    w = n * (l + gap) + gap
    tray = g.cut(_box(-w / 2 - 8, w / 2 + 8, -d / 2 - 14, d / 2 + 14, 0, 130.0),
                 *[_box(-w / 2 + gap / 2 + k * (l + gap) + 2, -w / 2 + gap / 2 + (k + 1) * (l + gap) - 2, -d / 2 - 6, d / 2 + 6, 8.0, 140.0) for k in range(n)])
    side = [(-d / 2, 0), (d / 2, 0), (d / 2, 0.80 * h), (0.10 * d, h - 40), (-d / 2, h - 40)]
    can = g.prism(side if light else D.rounded(side, [28, 28, 40, 30, 45]), l, D._face((-l / 2, 0, 0)))
    if not light:
        grip = [_box(-10 + u, 10 + u, -0.40 * d, -0.32 * d, h - 42, h) for u in (-50, 0, 50)] + [_box(-10 + u, 10 + u, 0.0, 0.08 * d, h - 42, h) for u in (-50, 0, 50)]
        grip += [_box(-10 + u, 10 + u, -0.40 * d, 0.08 * d, h - 16, h) for u in (-50, 0, 50)]
        can = g.fuse(can, *grip, g.cyl(26.0, 34.0, (0, 0.30 * d, 0.86 * h), K.unit((0, 0.5, 1))))
        for sx in (-1, 1):                                         # the pressed cross on its sides
            for sg in (-1, 1):
                bar = g.xform(_box(-4, 4, -0.42 * d, 0.42 * d, -9, 9), g.T(sx * l / 2, 0, 0.42 * h) @ g.Rot((1, 0, 0), 42.0 * sg))
                can = g.cut(can, bar)
    part = Part("JERRYCAN", can, RED)
    return [(Part("JERRYCAN HOLDER", tray, FRAME), g.T())] + [(part, g.T(-w / 2 + gap + l / 2 + k * (l + gap), 0, 8.5)) for k in range(n)]


def extinguisher(light: bool = False) -> list:
    """A fire extinguisher on its bracket. Frame: the wall it hangs on is the plane y = 0, it stands out to +y; z = 0 its foot."""
    r, h, y = 78.0, 430.0, 104.0
    prof = [(0, 0), (r - 8, 0), (r, 8), (r, h - 60), (0.80 * r, h - 22), (0.35 * r, h), (0, h)]
    body = Part("FIRE EXTINGUISHER", g.revolve(prof, (0, y, 0)), RED)
    head = [g.cyl(17.0, 45.0, (0, y, h + 0.3)), _box(-14, 14, y - 14, y + 85, h + 38, h + 50), _box(-14, 14, y - 14, y + 70, h + 62, h + 72), _box(-14, 14, y - 14, y + 6, h + 38, h + 72)]
    if not light:
        head.append(D._rod_chain([(10, y, h + 24), (r + 24, y, h + 24), (r + 24, y, 90)], 10.0))
        head.append(g.cone(11.0, 20.0, 90.0, (r + 24, y, 91.0), (0, 0, -1)))
    rows = [(body, g.T()), (Part("EXTINGUISHER HEAD", g.fuse(*head), D.BLACK), g.T())]
    plate = [_box(-45, 45, 0, 8, 20, h - 60), _box(-60, 60, 0, y + 40, -12, -0.5), _box(-60, 60, 0, 8, -12, 40)]
    band = g.cut(g.cyl(r + 6, 30.0, (0, y, 0.62 * h)), g.cyl(r + 1.0, 32.0, (0, y, 0.62 * h - 1)))
    neck = g.cut(_box(-20, 20, 4, y, 0.62 * h, 0.62 * h + 30), g.cyl(r + 1.0, 32.0, (0, y, 0.62 * h - 1)))
    rows.append((Part("EXTINGUISHER BRACKET", g.fuse(*plate, band, neck), D.BLACK), g.T()))
    return rows


# ---------------------------------------------------------------------------------------------------------------------
# under the deck, at the side: between y ya and yb, z z0 and z1, x round 0

def air_tanks(l: float, ya, yb, z0, z1, light: bool = False) -> list:
    """Two brake-air tanks lying one above the other, on two straps down from the deck."""
    r = min(0.23 * (z1 - z0), 0.40 * (yb - ya), 150.0)
    y = yb - r - 16.0
    zs = [z1 - r - 24.0, z1 - 3 * r - 60.0]
    e = 0.45 * r
    prof = [(0, -l / 2), (0.62 * r, -l / 2 + 0.12 * e), (r, -l / 2 + e), (r, l / 2 - e), (0.62 * r, l / 2 - 0.12 * e), (0, l / 2)]
    tank = Part("AIR TANK", g.revolve(prof, (0, 0, 0), (1, 0, 0)), D.BLACK)
    rows = [(tank, g.T(0, y, z)) for z in zs]
    w = 40.0
    hang = _box(-w / 2, w / 2, y - r - 12, y + r + 12, zs[1] - r - 12, z1)
    hang = g.cut(hang, *[g.cyl(r + 1.0, w + 2, (-w / 2 - 1, y, z), (1, 0, 0)) for z in zs])
    if not light:
        hang = g.cut(hang, g.box(-w / 2 + 8, y - r + 4, zs[1] + r + 8, w + 2, 2 * r - 8, zs[0] - zs[1] - 2 * r - 16)) if zs[0] - zs[1] - 2 * r > 34 else hang
    rows += [(Part("AIR TANK STRAP", K.largest(hang), D.BLACK), g.T(u * l, 0, 0)) for u in (-0.27, 0.27)]
    return rows


def batteries(l: float, ya, yb, z0, z1, light: bool = False) -> list:
    """The battery box: a ribbed cover with a lid, two rubber straps, on a shelf from the frame."""
    zb = max(z0, z1 - 430.0)
    s = _rbox(-l / 2, l / 2, ya + 10, yb, zb, z1 - 10, 24.0, light)
    if not light:
        s = g.cut(s, *[_box(-l / 2 + 40 + k * (l - 80) / 7, -l / 2 + 40 + (k + 0.45) * (l - 80) / 7, yb - 8, yb + 1, zb + 40, z1 - 130) for k in range(7)],
                  g.cut(_box(-l / 2 - 1, l / 2 + 1, ya, yb + 1, z1 - 104, z1 - 96), _box(-l / 2 + 6, l / 2 - 6, ya + 16, yb - 6, z1 - 110, z1 - 90)))
    rows = [(Part("BATTERY BOX", s, D.BLACK), g.T())]
    if not light:
        catch = Part("BATTERY BOX CATCH", _box(-16, 16, yb + 0.6, yb + 10, z1 - 160, z1 - 60), K.STEEL)
        rows += [(catch, g.T(u * l, 0, 0)) for u in (-0.30, 0.30)]
    return rows


def additive_tank(l: float, ya, yb, z0, z1, light: bool = False) -> list:
    """The exhaust additive's small black tank with its blue cap."""
    zb = max(z0, z1 - 520.0)
    s = _rbox(-l / 2, l / 2, ya + 10, yb - 14, zb, z1 - 70, 60.0, light)
    zc = z1 - 200.0
    s = g.fuse(s, g.cyl(44.0, 14.0, (0, yb - 16, zc), (0, 1, 0)), _box(-30, 30, ya + 30, ya + 60, z1 - 71, z1))
    rows = [(Part("ADDITIVE TANK", s, D.BLACK), g.T())]
    cap = g.cyl(38.0, 26.0, (0, yb - 1.7, zc), (0, 1, 0))
    if not light:
        cap = g.cut(cap, *[_box(-6, 6, yb + 14, yb + 40, zc + 12, zc + 40), _box(-6, 6, yb + 14, yb + 40, zc - 40, zc - 12)])
    rows.append((Part("ADDITIVE TANK CAP", cap, BLUE), g.T()))
    return rows


def chocks(ya, yb, z0, z1, light: bool = False) -> list:
    """Two wheel chocks on a bracket down from the deck (420 mm long)."""
    d = min(160.0, 0.5 * (yb - ya))
    zf = max(z0 + 20, z1 - 330.0)
    y1 = yb - 6.0
    side = [(-95, 0), (95, 0), (95, 30), (40, 165), (10, 175), (-95, 60)]
    s = D.across(side if light else D.rounded(side, [10, 10, 10, 25, 20, 15]), -d / 2, d / 2)
    if not light:
        s = g.cut(s, *[_box(-60, 60, sy * d / 2 - (12 if sy > 0 else 1), sy * d / 2 + (1 if sy > 0 else 12), 18, 45) for sy in (-1, 1)],
                  g.cyl(16.0, d + 4, (25, -d / 2 - 2, 120), (0, 1, 0)))
    c = Part("WHEEL CHOCK", s, D.YELLOW)
    b = [_box(-210, 210, y1 - d - 14, y1 + 4, zf - 10, zf - 0.5), _box(-210, 210, y1 - d - 14, y1 - d - 6, zf - 10, z1),
         _box(-210, 210, y1 - 4, y1 + 4, zf - 10, zf + 35), *[_box(u - 4, u + 4, y1 - d - 14, y1 + 4, zf - 10, zf + 35) for u in (-206, 0, 206)]]
    return [(Part("CHOCK HOLDER", g.fuse(*b), FRAME), g.T()), (c, g.T(-103.0, y1 - d / 2 - 5, zf)), (c, g.T(103.0, y1 - d / 2 - 5, zf))]


# ---------------------------------------------------------------------------------------------------------------------
# on the cabs and the boom

def horns(light: bool = False) -> list:
    """Two air horns lying on a roof, 95 mm high, sounding along +x (420 mm long)."""
    out = []
    for y, l in ((-60.0, 420.0), (60.0, 340.0)):
        prof = [(0, 0), (16, 0), (16, 60), (13, 80), (18, 0.75 * l), (44, l), (0, l)] if not light else [(0, 0), (16, 0), (18, 0.75 * l), (44, l), (0, l)]
        out.append(g.revolve(prof, (-l / 2, y, 50.0), (1, 0, 0)))
        out += [_box(-l / 2 + u - 12, -l / 2 + u + 12, y - 18, y + 18, 0, 50) for u in (40.0, 0.6 * l)]
    out.append(_box(-190, 50, -76, 76, 0, 10))                    # their plate
    return [(Part("AIR HORN", K.one(*out), K.STEEL), g.T())]


def aerial(h: float = 620.0) -> list:
    """A whip aerial on its foot."""
    return [(Part("AERIAL", g.fuse(g.cone(24.0, 14.0, 42.0), g.cyl(8.0, 80.0, (0, 0, 41.0)), g.cone(5.0, 3.0, h - 120.0, (0, 0, 120.0))), D.BLACK), g.T())]


def cable_reel(r: float, light: bool = False) -> list:
    """The spring reel of the head's cable, on a wall y = 0 (axle along y, it stands out to +y 0.75 x r)."""
    w = 0.36 * r
    y0 = 40.0
    prof = [(0, 0), (r, 0), (r, 8), (0.86 * r, 8), (0.86 * r, w - 8), (r, w - 8), (r, w), (0, w)]
    body = g.revolve(prof, (0, y0, 0), (0, 1, 0))
    extra = [g.cyl(0.30 * r, 0.32 * r, (0, y0 + w - 1, 0), (0, 1, 0)), _box(-0.3 * r, 0.3 * r, 0, y0 + 1, -0.3 * r, 0.3 * r)]
    if not light:
        body = g.cut(body, *[g.cyl(0.13 * r, 12.0, (0.62 * r * math.cos(a), y0 + w - 8, 0.62 * r * math.sin(a)), (0, 1, 0)) for a in (k * math.pi / 3 for k in range(6))])
    return [(Part("CABLE REEL", g.fuse(body, *extra), D.BLACK), g.T())]


def head_mast(h: float, light: bool = False) -> list:
    """What stands on a boom head, on a wall y = 0 (out to +y): a bracket with a mast, the wind meter on it, a red lamp."""
    y = 70.0
    s = [_box(-50, 50, 0, 10, -60, 60), _box(-12, 12, 5, y, -12, 12), g.cyl(14.0, h + 12, (0, y, -12.0))]
    arm = _box(-10, 170, y - 8, y + 8, h - 60, h - 44)
    foot = g.cyl(34.0, 10.0, (150, y, h - 45.0))
    rows = [(Part("HEAD MAST", g.fuse(*s, arm, foot), K.STEEL), g.T())]
    rows.append((Part("WARNING LIGHT", g.revolve([(0, 0), (32, 0), (32, 14), (27, 60), (16, 78), (0, 78)], (150, y, h - 34.5)), RED), g.T()))
    cups = [g.cyl(20.0, 46.0, (0, y, h + 0.5))]
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        u = (math.cos(a), math.sin(a), 0.0)
        e = (72 * u[0], y + 72 * u[1], h + 26)
        cups += [g.rod((0, y, h + 26), e, 4.0), g.revolve([(0, -19), (12, -17), (20, -7), (20, 7), (12, 17), (0, 19)], e) if not light else _box(e[0] - 18, e[0] + 18, e[1] - 18, e[1] + 18, h + 8, h + 44)]
    rows.append((Part("WIND METER", g.fuse(*cups), D.BLACK), g.T()))
    return rows
