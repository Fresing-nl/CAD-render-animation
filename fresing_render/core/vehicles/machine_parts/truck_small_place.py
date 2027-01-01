"""The driver's place of today's small forklifts (task 0891c): a guard of two pressed frames leaning in, open or closed to a cab whose left door opens;
seat, wheel, dash, pedals, armrest, lamps and mirrors."""
from __future__ import annotations

import functools
import math

import numpy as np

from ..kit import Door
from ..machine_frame import Mount, Place
from . import _lift as L
from ._lift import FLAT, FRONT, SIDE, TOP, K, bolt, both, cast, circle, cross, drawn, ext, faired, few, grown, laid, less, m3, meet, pane_in, rbox, rect, rounded, sheet, shell, slab, soft, tube, turned, unit   # noqa: F401
from .truck_small import ASKS, beside_tyre, hoodline, lines, spare, thin
from .truck_small_hidden import box, lighter, revolve, sleek, sleeked

LEAN = .062                                                    # the sides lean in by this per metre
T = .050                                                       # the pressed frame's depth across


def pane(name, outline, *a, **k):
    """``pane_in`` with fewer points round its corners from some way off."""
    if not K.close() and not K.light():
        o = max(cross(np.asarray(outline, float)).simplify(.0022).to_polygons(), key=len)
        outline = o
    return pane_in(name, outline, *a, **k)


def base(q):
    """(half width where the guard stands, that height)."""
    return q.y - .028, q.za


def plane_of(q):
    """The plane of the left side: x, up along the slope, out."""
    y, z = base(q)
    c = 1 / math.hypot(1, LEAN)
    return np.array([[1, 0, 0], [0, -LEAN * c, c], [0, c, LEAN * c]]).T, np.array([0, y, z])


def half_at(q, z):
    y, z0 = base(q)
    return y - LEAN * (z - z0)


@functools.lru_cache(64)
def _loop(xa, za, xg, zg, top, k):
    """The outside of the guard seen from the left, from the front foot over the roof down to the rear one."""
    h, zt = top - za, top - .030
    s = h / 1.52
    p = [(xa, za), (xa - .040 * s, za + .20 * h), (xa - .120 * s, za + .42 * h), (xa - .225 * s, za + .655 * h), (xa - .320 * s, za + .840 * h), (xa - .395 * s, za + .920 * h), (xa - .510 * s, zt - .008)]
    xb = xg + .20 * s
    b = (top - zg)
    p += [((xa - .51 * s + xb) / 2, zt + .012), (xb + .10 * s, zt - .002), (xb + .020 * s, zt - .055 * s), (xb - .055 * s, zt - .18 * s), (xg + .055 * s, zg + .45 * b), (xg, zg)]
    return faired(p, .007, .02, bow=True)


def loop(q):
    return _loop(*(round(float(a), 4) for a in (q.xa, q.za, q.xg, q.zg, q.top, q.k)))


def inner(q, wide):
    """What the frame leaves open, down to the hood: a closed outline (x, z)."""
    o = loop(q)
    c = cross(np.concatenate([o, [(q.xg, q.f - .3), (q.xa, q.f - .3)]])).offset(-wide, m3.JoinType.Round, 2.0, 36)
    return c


def roof_ends(q):
    """x of the roof's front and rear, where its bars begin."""
    o = loop(q)
    z = o[:, 1]
    up = o[z > q.top - .095]
    return float(up[:, 0].max()), float(up[:, 0].min())


def flat(q, c):
    """A flat outline (x, z) as it lies in the leaning plane."""
    return c.simplify(.0005 if K.close() else .0022).translate((0, -base(q)[1]))


def frame(m, q, cabin):
    F, at = plane_of(q)
    b = .062 * max(q.k, .85)
    o = cross(np.concatenate([loop(q), [(q.xg, q.zg - .02), (q.xa, q.za)]]))
    ring = o - inner(q, b)
    m.two(sheet("GUARD", "blackpaint", flat(q, ring), FLAT, -T, 0, .014, seg=3 if m.close else 1).moved(F, at))
    xf, xr = roof_ends(q)
    zt = q.top - .035
    w = half_at(q, zt) - .012
    for x, a in ((xf - .035, 1), (xr + .035, -1)):                                   # the beams across
        c = soft([(x - .040, zt - .050), (x + .040, zt - .050 - a * .012), (x + .042, zt + .010 - a * .008), (x - .040, zt + .018)], .018, 9.0 if m.close else 16.0)
        m.add(slab("GUARD BEAM", "blackpaint", c, SIDE, -w, w, .006, seg=1) if m.near else rbox("GUARD BEAM", "blackpaint", (.08, 2 * w, .06), (x, 0, zt - .02), 0, 0))
    n = max(5, int((xf - xr - .14) / .105)) if m.near else 3
    for x in np.linspace(xf - .10, xr + .10, n):
        m.add(rbox("GUARD BAR", "blackpaint", (.046, 2 * w - .05, .009), (0, 0, 0), .003 if m.close else 0, 1 if m.close else 0).moved(R=[[.78, 0, .626], [0, 1, 0], [-.626, 0, .78]], t=(x, 0, zt - .012)))
    # its feet: a plate with two bolts each
    for x, z, l in ((q.xg + b * .5, q.zg, .15 * max(q.k, .8)), (q.xa - b * .5, q.za + .006, .11)):
        y = half_at(q, z) - T / 2 - .005
        m.two(slab("GUARD FOOT", "blackpaint", rounded([(x - l / 2, y - .055), (x + l / 2, y - .055), (x + l / 2, y + .026), (x - l / 2, y + .026)], .012, 4), TOP, z - .012, z + .010, .003), few([p for s in (1, -1) for p in bolt((x + s * l * .28, y - .034, z + .010), (0, 0, 1), .013, washer=False)]))
    if m.near:                                                                       # a clear sheet over the bars
        m.add(pane("ROOF", rounded([(xr + .085, -w + .055), (xf - .085, -w + .055), (xf - .085, w - .055), (xr + .085, w - .055)], .03, 4), (np.eye(3), np.array([0, 0, zt + .012])), rubber=.010, deep=.012))
    return xf, xr, w, b


def side_plane(q, o):
    """An outline (x, z) as drawn in the plane one sees from the left, whose u runs backwards."""
    o = np.asarray(o, float)
    return np.stack([-o[:, 0], o[:, 1] - base(q)[1]], 1)


def side_view(q, out=0.0):
    F, at = plane_of(q)
    n = F[:, 2]
    return np.stack([[-1, 0, 0], F[:, 1], n], 1).astype(float), at + n * out


def panes_front_rear(m, q, xf, xr, w):
    """Windscreen and rear window between the two frames."""
    from ..machine_looks.forklift_diesel import slope
    o = loop(q)
    i = int(np.argmax(o[:, 1]))
    f, r = o[:i], o[i:][::-1]
    X = lambda P, z: float(np.interp(z, P[:, 1], P[:, 0]))                             # noqa: E731
    zf0, zf1, zr0, zr1 = q.za + .055, q.top - .135, q.zg + .055, q.top - .150
    A, B = (X(f, zf0) - .030, zf0), (X(f, zf1) - .030, zf1)
    F2, a2, H = slope(A, B)
    w0, w1 = half_at(q, zf0) - T - .006, half_at(q, zf1) - T - .006
    n = F2[:, 2]
    bow = .020
    curve = lambda u, z: -bow * np.sin(np.clip(z / H, 0, 1) * math.pi) + 0 * u         # noqa: E731
    m.add(pane("WINDSCREEN", rounded([(-w0, 0), (w0, 0), (w1, H), (-w1, H)], [.05, .05, .06, .06], 14), (F2, a2), rubber=.013, deep=.024, curve=curve, fine=True))
    if m.near:
        P = lambda u, z, d: a2 + F2 @ [u, z, d + bow * math.sin(min(max(z / H, 0), 1) * math.pi)]       # noqa: E731
        k = H / 1.15
        m.add(slab("WIPER FOOT", "plastic", rounded([(.05, -.060), (.14, -.060), (.12, .010), (.07, .010)], .02, 4), FLAT, .004, .032, .008).moved(F2, a2), tube("WIPER ARM", "blackpaint", [P(.095, -.02, .038), P(.07, .18 * k, .036), P(.03, .40 * k, .028)], [.007, .006, .004], 8),
              tube("WIPER BLADE", "blackpaint", [P(.055, .13 * k, .021), P(.03, .40 * k, .022), P(.005, .68 * k, .021)], .005, 6))
    A, B = (X(r, zr0) + .030, zr0), (X(r, zr1) + .030, zr1)
    F3, a3, H3 = slope(A, B, -1)
    w0, w1 = half_at(q, zr0) - T - .006, half_at(q, zr1) - T - .006
    m.add(pane("REAR WINDOW", rounded([(-w0, 0), (w0, 0), (w1, H3), (-w1, H3)], .05, 14), (F3, a3), rubber=.013, deep=.022, fine=True))
    # what is left open below them
    m.add(rbox("REAR SILL", "blackpaint", (.030, 2 * half_at(q, zr0) - 2 * T, .075), (X(r, zr0) + .035, 0, zr0 - .040), .006, 1), rbox("FRONT SILL", "blackpaint", (.030, 2 * half_at(q, zf0) - 2 * T, .10), (X(f, zf0) - .040, 0, zf0 - .055), .006, 1))
    assert n is not None and w


def doors(m, v, q, b):
    """A door on both sides, the left one opens; behind it a fixed pane where there is room."""
    F, at = plane_of(q)
    hl = hoodline(q)
    # the opening: inside the frame, above floor, riser and hood
    line = faired([(q.xa + .2, q.za + .020), (q.xr + .050, q.za + .020)] if q.za > q.f + .02 else [(q.xa + .2, q.f + .02), (q.xr + .05, q.f + .02)], .01)
    under = [(q.xa + .3, q.za + .012), (min(q.xa - .03, q.xr + .10), q.za + .012), (hl[1][0] + .045, max(hl[1][1], q.za) + .03), (hl[2][0] + .015, hl[2][1] + .035), (hl[3][0], hl[3][1] + .035), (q.xg - .3, q.zg + .035), (q.xg - .3, 4), (q.xa + .3, 4)]
    open_ = inner(q, b - .004) ^ cross(rounded(under, [0, .02, .12, .2, .3, 0, 0, 0], 18 if m.close else 8))
    xq = q.xs - .335                                                                     # the door's rear edge
    lo, hi = open_.bounds()[0], open_.bounds()[2]
    split = xq - lo > .22
    assert hi and len(line)
    if split:
        cut = lambda a, c: cross(np.array([(a, 0), (c, 0), (c - .03, 4), (a - .03, 4)]))            # noqa: E731 – the post leans a little
        door_, back = open_ ^ cut(xq, 9), open_ ^ cut(-9, xq - .052)
        post = open_ ^ cut(xq - .052, xq)
        m.two(sheet("GUARD POST", "blackpaint", flat(q, post if m.close else post.simplify(.002)), FLAT, -T, -.002, .008, seg=4 if m.close else 1).moved(F, at))
        back = max((round_(back, .045)).to_polygons(), key=lambda p: abs(cross(p).area()))
        m.two(pane("QUARTER PANE", side_plane(q, back), side_view(q, -.024), rubber=.012, deep=.020))
        rest = open_ ^ cut(-9, xq - .052)
        m.two(sheet("GUARD POST", "blackpaint", flat(q, rest - round_(rest, .045)), FLAT, -T, -.004, .003, seg=1).moved(F, at)) if (rest - round_(rest, .045)).area() > 1e-5 else None
    else:
        door_ = open_
    D = round_(door_.offset(-.005, m3.JoinType.Round, 2.0, 32 if m.close else 20), .045)
    D = max(D.to_polygons(), key=lambda p: abs(cross(p).area()))
    n0 = len(m.parts)
    c = cross(D)
    c = c if c.area() > 0 else cross(np.asarray(D)[::-1])
    glass = c.offset(-.060, m3.JoinType.Round, 2.0, 32 if m.close else 20)
    x0, z0, x1, z1 = c.bounds()
    zb = q.zg + .075                                                                     # a bar across, above it the panes slide
    clip = lambda a, b_: max(round_(glass ^ cross(rect(-9, a, 9, b_, 0, 1)), .028).to_polygons(), key=lambda p: abs(cross(p).area()))              # noqa: E731
    up, low = clip(zb + .024, 9), clip(-1, zb - .024)
    frame_ = flat(q, c - cross(up) - cross(low))
    if m.light:                                                                          # a plate loses its openings there
        door = [K.solid("CAB DOOR", "blackpaint", K.prism(frame_.simplify(.012), FLAT, -.040, -.004), 40).moved(F, at)]
    else:
        door = [sheet("CAB DOOR", "blackpaint", frame_ if m.close else frame_.simplify(.004), FLAT, -.040, -.004, .009, seg=3 if m.close else 1).moved(F, at)]
    door += pane("DOOR PANE", side_plane(q, up), side_view(q, -.006), rubber=.012, deep=.020) + pane("DOOR PANE", side_plane(q, low), side_view(q, -.006), rubber=.012, deep=.020)
    V = side_view(q)
    z_of = lambda z: z - base(q)[1]                                                      # noqa: E731
    if m.near:
        xm = (np.min(np.asarray(up)[:, 0]) + np.max(np.asarray(up)[:, 0])) / 2 - .03
        zt = (cross(up) ^ cross(rect(xm - .01, 0, xm + .01, 4, 0, 1))).bounds()[3]
        door.append(laid(slab("PANE BAR", "plastic", side_plane(q, rect(xm - .012, zb + .028, xm + .012, zt - .006, .001, 1)), FLAT, -.015, -.004, .0015), V))
        zh = zb
        xh = float(np.max(np.asarray(low)[:, 0])) - .020
        door.append(laid(slab("DOOR HANDLE", "plastic", side_plane(q, rounded([(xh, zh - .030), (xh - .150, zh - .030), (xh - .150, zh + .030), (xh, zh + .030)], .024, 6)), FLAT, -.008, .010, .005), V))
        door.append(laid(slab("DOOR HANDLE LEVER", "greypaint", side_plane(q, rounded([(xh - .022, zh - .012), (xh - .132, zh - .012), (xh - .132, zh + .012), (xh - .022, zh + .012)], .008, 4)), FLAT, .004, .022, .005), V))
        for z in (zb + .10, z1 - .16):                                                       # hinges at the rear edge
            xe = float(np.min((c ^ cross(rect(-9, z - .01, 9, z + .01, 0, 1))).to_polygons()[0][:, 0]))
            door.append(laid(slab("DOOR HINGE", "blackpaint", side_plane(q, rounded([(xe - .030, z - .042), (xe + .050, z - .042), (xe + .050, z + .042), (xe - .030, z + .042)], .012, 3 if m.close else 1)), FLAT, -.004, .018, .006, seg=2 if m.close else 1), V))
            door += [laid(tube("DOOR HINGE", "blackpaint", [(-xe + .002, z_of(z) - .052, .016), (-xe + .002, z_of(z) + .052, .016)], .010, 10 if m.close else 6), V)]
            door += few([laid(p, V) for d in (-.022, .022) for p in bolt((-xe - .032, z_of(z) + d, .018), (0, 0, 1), .007, washer=False)])
    seal = laid(slab("DOOR SEAL", "seal", side_plane(q, _o(c.offset(.010, m3.JoinType.Round, 2.0, 32 if m.close else 20).simplify(.0006))), FLAT, -T + .002, -.041, 0, holes=[side_plane(q, _o(c.offset(-.02, m3.JoinType.Round, 2.0, 32 if m.close else 20).simplify(.0006)))]), V) if m.near else None
    xe, ze = x0 + .004, (z0 + z1) / 2
    hinge_at = (xe, half_at(q, ze) + .012, ze)
    for s, node in ((1, "door_fl"), (-1, "door_fr")):
        ps = [p if s > 0 else p.mirrored() for p in door]
        for p in ps:
            p.node = node
        a = (hinge_at[0], s * hinge_at[1], hinge_at[2])
        if s > 0 and v.doors == "open":
            R = L.turn_z(80.0)
            ps = [p.moved(R, np.array(a) - R @ np.array(a)) for p in ps]
        m.add(ps)
        m.doors[node] = Door(a, "z", s * 80.0)
        m.add(seal if s > 0 or seal is None else seal.mirrored())
    assert n0 is not None


def _o(c):
    return max(c.to_polygons(), key=lambda p: abs(cross(p).area()))


def round_(c, r):
    n = 36 if K.close() else 24
    return c.offset(-r, m3.JoinType.Round, 2.0, n).offset(r, m3.JoinType.Round, 2.0, n).simplify(.0002 if K.close() else .0015)


# --------------------------------------------------------------------------------------------- inside
def inside(m, v, q, cabin):
    ys = q.ys
    zs = q.d - .035
    k = .97 if q.k < .85 else 1.0
    m.add(seat((q.xs, ys, zs), k, m), L.armrest((q.xs, ys - .005, zs)))
    c = np.array([q.xs + .425, ys + .02, zs + .470])
    if m.light:
        m.add(tube("STEERING WHEEL", "rubber", [(c[0] + .15 * math.cos(a) * .87, c[1] + .15 * math.sin(a), c[2] + .15 * math.cos(a) * .5) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], .014, 5, closed=True), tube("COLUMN", "plastic", [c, (q.xa - .11, c[1], q.f)], .04, 6))
        return
    m.add([p.moved(t=c) for p in L._group("inside", ("STEERING",), (-.505, .10, 1.505))])
    t = unit(-.50, 0, .866)
    xw = q.xa - .080                                                                       # the front wall
    fx = (xw - .010 - c[0]) / .40
    g = q.f + .02 - c[2]
    o = [(.40 * fx, g), (.355 * fx, g * .52), (.22 * fx, -.090), (.075, -.035), (.030, -.100), (.170 * fx, g * .52), (.20 * fx, g)]
    m.add(slab("COLUMN", "plastic", soft([(c[0] + a, c[2] + b) for a, b in o], [.03, .10, .08, .04, .03, .15, .03], 8.0 if m.close else 18.0), SIDE, c[1] - .062, c[1] + .062, .022, seg=3 if m.close else 1), tube("COLUMN", "blackpaint", [c - t * .10, c - t * .012], .024, 12), few(tube("COLUMN LEVER", "plastic", [c - t * .055 + [0, .02, 0], c - t * .055 + [.02, .13, .01], c - t * .050 + [.03, .19, .02]], [.006, .006, .009], 8)))
    # a small wall of instruments to the right of the column
    zd = c[2] - .29
    y0, y1 = -min(q.y - .115, beside_tyre(q)), c[1] - .16
    o = soft([(xw - .006, q.f + .01), (xw - .012, zd + .010), (xw - .150, zd + .022), (xw - .215, zd - .060), (xw - .185, q.f + .20), (xw - .10, q.f + .01)], [.026, .04, .05, .05, .10, .026], 8.0 if m.close else 18.0)
    m.add(slab("DASH", "plastic", o, SIDE, y0, y1, .022, seg=3 if m.close else 1))
    m.add([p.moved(t=(q.xa - .175, c[1], q.f)) for p in _pedals()])
    m.add(L.screen((c[0] - .02, y0 + .10, zs + .60), (-1, .55, -.05), .165, .115, (q.xa - .16, y0 + .02, zs + .62)))
    if q.e:                                                                                 # a net pocket and a cup beside the seat
        m.add(few(revolve("CUP", "plastic", [(0, .002), (.034, .002), (.040, .030), (.043, .030), (.043, 0), (0, 0)], 22, "z").moved(t=(q.xs - .02, -q.y + .115, q.d + .045))))


def _pedals():
    return L.pedals((0, 0, 0))


def lamps(m, v, q, xf, xr, w):
    """Slim lamps on the front posts with their indicators, lamps at the back."""
    o = loop(q)
    i = int(np.argmax(o[:, 1]))
    X = lambda z: float(np.interp(z, o[:i, 1], o[:i, 0]))                                      # noqa: E731
    z = q.top - .235
    for s, t in ((1, "L"), (-1, "R")):
        y = half_at(q, z)
        p = np.array([X(z) + .070, s * (y + .018), z])
        L.work(m, f"dipped.{t}", p, (1, 0, -.12), (.105, .092, .046), "dipped")
        L.work(m, f"work_rear.{t}", (xr - .045, s * w * .80, q.top - .085), (-1, 0, -.45), (.105, .080, .042), "work")
        l_ = f"turn.{t}"
        b = np.array([X(z - .125) + .026, s * (half_at(q, z - .125) - .004), z - .125])
        if m.near:
            m.add(tube("LAMP ARM", "blackpaint", K.bent([(X(z) - .03, s * (y - .03), z - .075), (p[0] - .02, s * (y - .01), z - .078), (p[0] - .015, p[1], z - .070), (p[0] - .015, p[1], z - .040)], .02), .008, 10))
            m.add(tube("LAMP ARM", "blackpaint", [(xr + .03, s * w * .80, q.top - .070), (xr - .035, s * w * .80, q.top - .080)], .009, 10), rbox("FRONT INDICATOR", "black", (.026, .064, .036), b - [.010, 0, 0], .007, 2))
        m.add(L.tagged(rbox("FRONT INDICATOR", "lens_amber", (.014, .056, .028), b + [.006, 0, 0], .005 if m.near else 0, 2 if m.near else 0), l_, "face"))
        m.lamps.append(L.Lamp(l_, "indicator", tuple((b + [.013, 0, 0]).tolist()), (1.0, 0, 0), .056, .028, function="left" if s > 0 else "right"))


def mirrors(m, q):
    """A mirror on an arm at each front post; grips to climb in by."""
    if not m.near:
        return
    o = loop(q)
    i = int(np.argmax(o[:, 1]))
    X = lambda z: float(np.interp(z, o[:i, 1], o[:i, 0]))                                      # noqa: E731
    z = q.za + .60 * (q.top - q.za)
    y, x = half_at(q, z), X(z)
    R4 = K.against((x + .070, y + .105, z), (-1, -.28, 0))
    a = rounded([(-.055, -.095), (.055, -.095), (.060, .088), (-.052, .095)], .024, 6 if m.close else 3)
    mi = [laid(slab("MIRROR", "plastic", a, FLAT, -.040, -.004, 0.017, seg=3 if m.close else 1), R4), laid(slab("MIRROR RIM", "plastic", a, FLAT, -.006, .004, .003, holes=[grown(a, -.007)], seg=2), R4), laid(slab("MIRROR GLASS", "chrome", grown(a, -.0065), FLAT, -.005, -.001, 0), R4)]
    mi += [tube("MIRROR ARM", "blackpaint", K.bent([(X(z - .16) - .030, half_at(q, z - .16) - .002, z - .16), (x + .03, y + .050, z - .150), (x + .085, y + .110, z - .115), (x + .085, y + .110, z)], .035), .0075, 10),
           turned("MIRROR FOOT", "blackpaint", [(0, .012), (.014, .012), (.018, .008), (.018, -.003), (0, -.003)], 18).moved(t=(X(z - .16) - .030, half_at(q, z - .16), z - .16))]
    m.two(mi)


def grips(m, q, b):
    if not m.near:
        return
    o = loop(q)
    i = int(np.argmax(o[:, 1]))
    r = o[i:][::-1]
    X = lambda z: float(np.interp(z, r[:, 1], r[:, 0]))                                        # noqa: E731
    z0, z1 = q.zg + .22, q.top - .34
    p = lambda z, out: (X(z) + b * .5, half_at(q, z) + out, z)                                  # noqa: E731
    m.two(tube("GRIP", "rubber", K.bent([p(z0, -.004), p(z0 + .015, .042), p(z1 - .015, .042), p(z1, -.004)], .03), .0115, 12))


MOST = (45000, 12000, 1300)
SMALL = ("WORK LAMP", "WORK LAMP CUP", "WORK LAMP BOW", "PEDAL RIB", "BOLT", "MIRROR RIM", "SEAT BELLOWS", "GRIP", "LEVER BOOT", "GUARD FOOT", "FRONT INDICATOR", "DOOR SEAL", "PEDAL", "DOOR HANDLE", "DOOR HANDLE LEVER", "LAMP ARM", "MIRROR ARM", "SWITCH", "LEVER", "WIPER FOOT", "WORK LAMP RIB")

RUBBER = tuple(a + b for a in ("DOOR PANE", "QUARTER PANE", "WINDSCREEN", "REAR WINDOW", "ROOF") for b in (" SEAL", " PRINT"))


@functools.lru_cache(8)
def cushions(close):
    """The seat's two cushions as they are close up; what their shine does not need is left out (their own coarse form from some way off is all facets)."""
    was, K.DETAIL[0] = K.DETAIL[0], "close"
    try:
        ps = [p for p in L.seat((0, 0, 0), 0, 1.0) if p.name in ("SEAT CUSHION", "SEAT BACK")]
    finally:
        K.DETAIL[0] = was
    return [sleeked(p, .0002 if close else .0014 if p.name == "SEAT CUSHION" else .0010, 4.5, 2) for p in ps]


def seat(at, k, m):
    ps = L.seat(at, 0, k)
    if m.light:
        return ps
    return [p for p in ps if p.name not in ("SEAT CUSHION", "SEAT BACK")] + [L._scaled(p, np.eye(3) * k, at) for p in cushions(m.close)]


def flat_dot(p):
    """A light's little disc without its rim: only its two faces."""
    d = np.ptp(p.V, 0)
    axis = np.linalg.svd(p.V - p.V.mean(0), full_matrices=False)[2][2]
    T = p.T[np.abs(p.N[p.T] @ axis).min(1) > .9]
    at, T = np.unique(T, return_inverse=True)
    return L.Part(p.name, p.mat, p.V[at], T.reshape(-1, 3), p.N[at], p.node, p.lamp, p.zone) if len(T) and d.max() < .02 else p


def dark(m):
    """From some way off: what is small, black or behind glass."""
    if m.near and not m.close:
        m.parts[:] = [flat_dot(p) if p.mat == "led" else p for p in m.parts if p.name != "WORK LAMP CUP"]
        thin(m, ("WORK LAMP", "SEAT BELLOWS", "MIRROR RIM", "MIRROR GLASS", "GUARD FOOT", "DOOR SEAL", "LEVER BOOT", "STEERING WHEEL", "DOOR HINGE"), 1, .36)
        thin(m, ("WORK LAMP GLASS", "WORK LAMP BOW", "FRONT INDICATOR", "PEDAL", "LAMP ARM", "MIRROR ARM", "MIRROR FOOT", "COLUMN", "ARMREST", "ARMREST PAD", "SEAT SHELL", "PANE BAR", "SCREEN HOUSING"), 1, .5)
        sleek(m, ("GUARD", "GUARD BEAM", "GUARD POST", "GUARD BAR", "MIRROR", "DASH", "CAB DOOR"), .0013)
        sleek(m, ("SEAT PAN",), .0016)


@drawn("cab", limits=MOST)
def guard(m, v):
    q = lines(v)
    xf, xr, w, b = frame(m, q, False)
    inside(m, v, q, False)
    lamps(m, v, q, xf, xr, w)
    grips(m, q, b)
    if not q.e:
        mirrors(m, q)
    boxes(m, q, xf, xr, w)
    spare(m, SMALL, .8 if m.close else .3)
    dark(m)
    lighter(m, under(q))


@drawn("cab", limits=MOST)
def cab(m, v):
    q = lines(v)
    xf, xr, w, b = frame(m, q, True)
    panes_front_rear(m, q, xf, xr, w)
    doors(m, v, q, b)
    inside(m, v, q, True)
    lamps(m, v, q, xf, xr, w)
    mirrors(m, q)
    m.box(xr, q.xa - .15, w, q.d + .1, q.top - .1)
    spare(m, SMALL, .26 if m.close else .20)
    thin(m, ("BOLT",), .6, 1)
    thin(m, RUBBER, .45, .28)
    thin(m, ("DOOR HINGE", "WORK LAMP", "WORK LAMP CUP", "DOOR SEAL", "GUARD FOOT", "MIRROR GLASS", "MIRROR RIM", "SEAT BELLOWS"), .75, 1)
    thin(m, ("CAB DOOR",), .74, .75)
    thin(m, ("COLUMN", "DASH", "ARMREST"), .74, 1)
    dark(m)
    lighter(m, under(q))
    boxes(m, q, xf, xr, w)


def under(q):
    """The hood and the floor under the driver's place: what they hide."""
    return [box(q.xg, q.xs - .01, -q.y + .06, q.y - .06, q.f, q.d - .012), box(q.xs, q.xa - .10, -q.y + .06, q.y - .06, q.f - .03, q.f - .004)]


def boxes(m, q, xf, xr, w):
    m.box(xr, xf, w, q.top - .07, q.top - .02)
    for s in (1, -1):
        m.box(q.xg, q.xg + .08, .03, q.zg, q.top - .05, s * (half_at(q, 1.5) - .03))
        m.box(q.xa - .18, q.xa - .10, .03, q.za, q.top - .05, s * (half_at(q, 1.5) - .03))
    m.box(q.xs - .3, q.xs + .2, .24, q.d, q.d + .30)


def mounts(v) -> dict:
    q = lines(v)
    xf, xr = roof_ends(q)
    w = half_at(q, q.top)
    o = loop(q)
    i = int(np.argmax(o[:, 1]))
    z = q.za + .45 * (q.top - q.za)
    x = float(np.interp(z, o[:i, 1], o[:i, 0])) - .03
    r = o[i:][::-1]
    zr = q.zg + .35
    y, yr = half_at(q, z), half_at(q, zr)
    return {"roof_front": Mount((xf - .035, 0, v.top - .018), (0, 0, 1), w - .10), "roof_rear": Mount((xr + .035, 0, v.top - .018), (0, 0, 1), w - .10), "post_l": Mount((x, y, z), (0, 1, 0), .12), "post_r": Mount((x, -y, z), (0, -1, 0), .12),
            "post_rear": Mount((float(np.interp(zr, r[:, 1], r[:, 0])) + .03, yr, zr), (0, 1, 0), .14)}


MODULES = (Place("truck_guard", "Roof guard", guard, budget=MOST, asks=ASKS, mounts=mounts, gives=("roof",)), Place("truck_cab", "Closed cab", cab, budget=MOST, asks=(*ASKS, "doors"), mounts=mounts, gives=("roof", "door")))
