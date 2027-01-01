"""Telehandlers on a fixed frame, drawn after real ones (task 0891d): what they all are made of, and the two compact ones.

**What they all are made of:** ``Fit`` takes a point measured on the maker's drawing to this machine's size; ``frame`` the two long plates with the boom between
them; ``fender`` a mudguard; ``Cabin`` + ``cab`` a cab beside the boom, one skin cut from its side view with panes in rubber, a door that opens, the driver's place;
``tread`` + ``dish`` a lugged tyre on its dished rim; ``lamp``, ``mirror``, ``tail_lamps``. Used by ``tele_farm``, ``tele_farm_old`` and ``tele_heavy`` too.

**The compact ones,** one body whose engine sits after the size (``beside``): ``small_rear`` (1.8 t: the engine across the back under a round bonnet, the boom low beside the cab) and ``small_side`` (2.5 and 3 t: the
engine in a box beside the boom, a tall rounded counterweight behind). Their numbers and where they come from: ``tasks/0891/REF-telehandlers.md``.
Metres; the front axle at x = 0, the road at z = 0, x forward, y left.
"""
from __future__ import annotations

import functools
from dataclasses import dataclass

from ..kit import Door
from ._kit import Body, Drive, Mount, Place, Run, Shape, bent, math, np  # noqa: F401
from ._lift import (BOTH, FLAT, FRONT, K, SIDE, TOP, Lamp, against, armrest, badge, ball_box, body_of, bolt, both, cast, circle, cross, drawn, light_wheel, ext, few, grown, hit, join, laid, less, letters, many, meet, pane_in, pedals,  # noqa: F401
                    plane, prism, rbox, rect, revolve, rod, rounded, seat, seen, shell, slab, soft, solid, tagged, tube, turned, unit, vents, wheel_column, wide, tyre_gives)
from .runs import ROWS, four
from .steering import Link
from .truck_small_hidden import skin

MOST = {"body": (65000, 18000, 900), "cab": (62000, 16000, 900)}         # triangles: close up, near, light


def own(v, name, usual):
    """A number of the size class, or the usual one."""
    return dict(v.n).get(name, usual)


class Fit:
    """Takes places of a drawing to this machine: the wheels keep their shape, what lies between and behind them is stretched."""
    def __init__(self, v, base, r, rear, top, r2=None):
        R, R2, r2, back = v.tyre_r, v.rear_r, r2 or r, v.rear + own(v, "eye", 0.0)
        self.xs = sorted([(rear, back), (-base - r2, -v.wheelbase - R2), (-base + r2, -v.wheelbase + R2), (-r, -R), (r, R)])
        if self.xs[0][0] != rear or self.xs[1][0] - self.xs[0][0] < .05:
            self.xs = [q for q in self.xs if q[0] != -base - r2]
        self.zs = [(0.0, 0.0), (2 * r, 2 * R), (top, v.top)]

    @staticmethod
    def _at(t, ks):
        i = min(max(sum(t > k for k, _q in ks) - 1, 0), len(ks) - 2)
        (a, p), (b, q) = ks[i], ks[i + 1]
        return p + (t - a) * (q - p) / (b - a)

    def x(self, x):
        return self._at(x, self.xs)

    def z(self, z):
        return self._at(z, self.zs)

    def __call__(self, P):
        return [(self.x(x), self.z(z)) for x, z in P]


def spot(q, line, x, y0, y1):
    """The place on a hood where small things stand: at ``x`` of its drawing, just in its skin; between ``y0`` and ``y1`` it is flat. (x, y, z), half of its width."""
    z = max(a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(line, line[1:] + line[:1]) if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[0] != b[0])
    return (q.x(x), (y0 + y1) / 2, q.z(z) - .006), (y1 - y0) / 2


def flowing(P, r, even):
    """A closed outline whose bend rises and falls evenly (as ``telehandler_site.flowing``, its points twice as close): the way it goes, along the line, without
    everything shorter than ``even``."""
    P = np.asarray(K.soft(P, r, 3.0), float)
    Q = np.concatenate([P, P[:1]])
    d = np.diff(Q, axis=0)
    at = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))])
    n = int(at[-1] / .003)
    ds = at[-1] / n
    u = (np.arange(n) + .5) * ds
    d = d[np.clip(np.searchsorted(at, u, "right") - 1, 0, len(P) - 1)]
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    slope = round((a[-1] - a[0]) / (2 * math.pi)) * 2 * math.pi * np.arange(n) / n
    a = np.fft.irfft(np.fft.rfft(a - slope) * np.exp(-.5 * (2 * math.pi * np.fft.rfftfreq(n, ds) * even) ** 2), n) + slope
    V = np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * ds, 0)
    V -= np.outer(np.arange(1, n + 1) / n, V[-1])
    V += np.stack([np.interp(u, at, Q[:, i]) for i in (0, 1)], 1).mean(0) - V.mean(0)
    keep = [0]
    for i in range(1, n):
        if abs(a[i] - a[keep[-1]]) > math.radians(2.5) or (i - keep[-1]) * ds > .06:
            keep.append(i)
    return V[keep]


def smooth(P, r, even=.02):
    """An outline for a skin that long lights run over."""
    return flowing(P, r, even) if K.close() else soft(P, r) if not K.light() else np.asarray(P, float)


def poured(name, mat, f, h, **k):
    """A black or grey body: from close by its triangles follow the light as on a painted one."""
    return skin(name, mat, f, h, most=.0005) if K.close() else cast(name, mat, f, h, **k)


def side(name, mat, o, y0, y1, r=.003, node="body", holes=(), **k):
    return slab(name, mat, o, SIDE, *sorted((y0, y1)), r, node, holes=holes, **k)


# --------------------------------------------------------------------------------------------- the frame
def frame(m, v, outline, rounds, back=None, belly=(.0, -1.0, .3, .5), t=.024, tubes=(), mat="body", even=.03, right=None, gap=.052):
    """Two long plates beside the boom, welded to a belly, a boss for the boom's pin on each. ``belly`` = (x, x, z, z) of the box between them; ``tubes`` = [(x, z, r)]
    across; ``right`` = another
    outline (and rounds) for the plate on the right, where the boom stands so far beside the middle that the wheels need its place. -> how far the plates' outsides
    are from the boom's middle."""
    (hx, hy, hz), s = v.arm, v.arm_wide / 2 + gap
    left = smooth(outline, rounds, even)
    ways = []                                                         # where a steering cylinder goes through the plates
    for x, _y, _front, steer, _driven, _twin in four(v) if m.near else ():
        R, w = (v.tyre_r, v.tyre_w) if x > -.1 else (v.rear_r, v.rear_w)
        k = steers_by(v.look, 1.10 if v.look.startswith("tele_h") else 1.0)(1 if x > -.1 else -1, v.width / 2, R, w)
        ways += [(x + (k.rod if x > -.1 else -k.rod), R * .985 + k.high + .3 * k.r, 2.1 * k.r)] if steer else []
    for q in BOTH:
        o = smooth(*right, even) if right and q < 0 else left
        inside = cross(o)
        m.add(side("CHASSIS PLATE", mat, o, hy + q * s, hy + q * (s + t), .005 if m.close else .003, holes=[h for h in (circle(x, z, r, 24 if m.close else 12) for x, z, r in ways) if (inside ^ cross(h)).area() > .97 * cross(h).area()]))
        if m.near:
            R = max(.075, .20 * own(v, "bh", .35))
            m.add(side("BOOM PIN PLATE", mat, circle(hx, hz, R * 1.35, 36 if m.close else 18), hy + q * (s + t - .002), hy + q * (s + t + .014), .004))
            m.add(turned("BOOM PIN BUSH", "blackpaint", [(R * .50, 0), (R * .50, .012), (R * .86, .012), (R * .90, .007), (R * .90, 0)], 32).moved(np.diag([1, q, 1.0]), (hx, hy + q * (s + t + .013), hz)),
                  revolve("BOOM PIN", "greased", [(0, .018), (R * .36, .018), (R * .44, .012), (R * .48, .003), (R * .48, 0)], 28 if m.close else 12, "y").moved(np.diag([1, q, 1.0]), (hx, hy + q * (s + t + .013), hz)))
            if gap > .05:                                                # the pin runs in a ring where the plates stand wide
                m.add(revolve("BOOM PIN SPACER", "blackpaint", [(R * .60, s - gap + .040), (R * .85, s - gap + .040), (R * .85, s + .002), (R * .60, s + .002)], 28 if m.close else 14, "y", closed=True).moved(np.diag([1, q, 1.0]), (hx, hy, hz)))
    m.parts = [_right_way(p) for p in m.parts]
    x0, x1, z0, z1 = belly
    ya, yb = max(hy - s - .002, -v.clear + .025), min(hy + s + .002, v.clear - .025)
    iron = mat if mat == "body" else "blackpaint"
    big = 1.10 if v.look.startswith("tele_h") else 1.0
    if not m.near:
        m.add(rbox("BELLY", iron, (abs(x1 - x0), yb - ya, z1 - z0), ((x0 + x1) / 2, (ya + yb) / 2, (z0 + z1) / 2), 0, 0))
    else:                                                               # open round the axles; the shaft runs in a lane under it
        (b0, b1, _u), (f0, f1, _w) = sorted(bays(v, big))
        r = max(v.tyre_r, v.rear_r) * .155 * big
        top = min(v.tyre_r * .985 + .8 * r, z1 - .010)
        mid = gear_y(v)
        lane = [(ya, z0), (mid - .8 * r, z0), (mid - .8 * r, top), (mid + .8 * r, top), (mid + .8 * r, z0), (yb, z0), (yb, z1), (ya, z1)]
        for a, b, o in ((max(b1, min(x0, x1)), f0, lane), (f1, max(x0, x1), [lane[0], lane[5], lane[6], lane[7]]), (min(x0, x1), b0, [lane[0], lane[5], lane[6], lane[7]])):
            if b - a > .04:
                m.add(slab("BELLY", iron, soft(o, .010) if m.close else o, FRONT, a, b, .006 if m.close else 0))
    if m.near:
        m.add(*(tube("CROSS TUBE", mat, [(x, hy - s - .002, z), (x, hy + s + .002, z)], r, 28 if m.close else 12) for x, z, r in tubes))
    lo, hi = np.min(outline, 0), np.max(outline, 0)
    if m.near and own(v, "bfx", None) is not None:                      # what the lifting cylinder stands on
        fx, fz, a, b = hx + own(v, "bfx", 0), hz + own(v, "bfz", 0), own(v, "br", .05) + .008, own(v, "bry", 0) if own(v, "brams", 1) > 1 else 0
        e, pl = 1.35 * own(v, "br", .05), .009 if own(v, "br", .05) < .05 else .015
        if own(v, "brams", 1) == 1 and all((cross(o_) ^ cross(circle(fx, fz, .8 * e, 12))).area() > .97 * cross(circle(fx, fz, .8 * e, 12)).area() for o_ in (left, smooth(*right, even) if right else left)):
            n = 24 if m.close else 10                                    # its pin goes from one plate to the other, a boss on each, a ring that keeps the eye in the middle
            m.add(tube("CYLINDER FOOT PIN", "zinc", [(fx, hy - s - t - .006, fz), (fx, hy + s + t + .006, fz)], e * .45, n))
            for q in BOTH:
                m.add(revolve("CYLINDER FOOT", mat, [(e * .44, a), (e * .70, a), (e * .70, s - .022), (e * .95, s - .016), (e * .95, s + .002), (e * .44, s + .002)], n, "y", closed=True).moved(np.diag([1, q, 1.0]), (fx, hy, fz)),
                      side("CYLINDER FOOT", mat, circle(fx, fz, e * .85, n), hy + q * (s + t - .002), hy + q * (s + t + .010), .003))
        else:
            for c in {hy + b, hy - b}:
                m.add(*(side("CYLINDER FOOT", mat, rounded([(fx - .72 * e, z0 + .02), (fx + 1.25 * e, z0 + .02), (fx + e, max(fz, z1)), (fx + .7 * e, fz + e), (fx - .7 * e, fz + e), (fx - .72 * e, max(fz, z1))], .02, 3), c + q * a, c + q * (a + pl), .003) for q in BOTH), tube("CYLINDER FOOT PIN", "zinc", [(fx, c - a - 1.5 * pl, fz), (fx, c + a + 1.5 * pl, fz)], e * .45, 20 if m.close else 8))
    m.box(lo[0], hi[0], (yb - ya) / 2, z0, max(z1, v.deck - .05), (ya + yb) / 2)
    return s + t


def _right_way(p):
    """A mirrored piece's triangles face out again."""
    if not len(p.T) or p.name not in ("BOOM PIN BUSH", "BOOM PIN", "BOOM PIN SPACER"):
        return p
    A = p.V[p.T]
    g = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    if np.einsum("ij,ij->", g, p.N[p.T].mean(1)) < 0:
        p.T = p.T[:, ::-1]
    return p


def fender(m, x, r, a0, a1, y0, y1, gap=.075, mat="plastic", stays=()):
    """A black guard over the wheel at ``x``: a bent sheet with rolled edges from ``a0`` to ``a1`` degrees (0 = ahead), its ends drawn out; ``stays`` = the
    tubes that hold it: (degrees where it is held, points from the frame on)."""
    a = np.radians(np.linspace(a0, a1, 46 if m.close else 18 if m.near else 7))
    R = r + gap + .030 * K.ease((np.abs(np.degrees(a) - (a0 + a1) / 2) - abs(a1 - a0) / 2 + 30) / 60)
    P = np.stack([x + R * np.cos(a), 0 * a, r * .985 + R * np.sin(a)], 1)
    out = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    y0, y1 = sorted((y0, y1))
    f = 1 if (y0 + y1) > 0 else -1
    s = [(-.026, y1), (-.024, y1 + .007), (.003, y1 + .007), (.012, y1 - .004), (.017, y1 - .03), (.021, (y0 + y1) / 2), (.017, y0 + .03), (.011, y0), (.004, y0), (.009, y0 + .03), (.013, (y0 + y1) / 2), (.009, y1 - .032), (.001, y1 - .006)]
    if m.close:                                                          # its back is one even bow, its outer edge a round one
        t, e = np.linspace(0, 1, 9), np.radians(np.linspace(0, 82, 6))
        w, q = y1 - .006 - y0, .010 + .011 * np.sin(math.pi * np.linspace(.0, 1, 9))
        s = [(-.026, y1), (-.026, y1 + .006), *((-.004 + .014 * math.sin(b), y1 - .008 + .014 * math.cos(b)) for b in e), *((c, y1 - .008 - .005 - (w - .010) * u) for u, c in zip(t[1:], q[1:])), (.004, y0), (.012, (y0 + y1) / 2), (.001, y1 - .006)]
    if f < 0:
        s = [(q, y0 + y1 - y) for q, y in s][::-1]
    if m.light:
        s = [(0, y0), (0, y1), (.015, y1), (.015, y0)]
    from ..kit import bar
    m.add(bar("FENDER", mat, P, [(q, -y) for q, y in s][::-1], out, angle=24))         # (a bar's section lies with y to the right, seen along the way)
    for g, P in stays if m.near else ():
        foot(m, P[0])
        b, q = math.radians(g), f * max(abs(y0), abs(y1))
        up = r + gap - .006 + .030 * float(K.ease((abs(g - (a0 + a1) / 2) - abs(a1 - a0) / 2 + 30) / 60))
        e = (x + up * math.cos(b), q - f * .07, r * .985 + up * math.sin(b))
        m.add(tube("FENDER STAY", "blackpaint", bent([*P, (e[0], (P[-1][1] + e[1]) / 2 if abs(P[-1][1] - e[1]) > .2 else P[-1][1] + .4 * (e[1] - P[-1][1]), e[2]), e], .05), .013, 12 if m.close else 7))


def foot(m, at):
    """The pad a tube is bolted to the frame with."""
    x, y, z = at
    m.add(rbox("TUBE FOOT", "blackpaint", (.085, .046, .062), (x, y, z), .008, 2 if m.close else 1))
    if m.close:
        m.add([bolt((x + a, y + b, z), (0, 1 if b > 0 else -1, 0), .0075) for a in (-.030, .030) for b in (-.022, .022)])


def tow(m, v, zs, half, t, jaw=False):
    """The eyes and the pin a trailer hangs on, the last thing at the back (``eye`` = how far they stand behind the weight). ``jaw`` = a farm's: a wide forked mouth of thick plates, webs to its back plate."""
    x0, x1, r = v.rear + own(v, "eye", .1) + .10, v.rear, .019 if jaw else .26 * half
    c = x1 + (.42 if jaw else .55) * half + r
    m.add(tube("TOW PIN", "worn", [(c, 0, zs[0] - .045), (c, 0, zs[1] + t + .034)], r, 22 if m.close else 14))
    m.add(*(slab("TOW EYE", "blackpaint", rounded([(x0, -half), (x1, -half), (x1, half), (x0, half)], half * (.62 if jaw else .5), 6 if m.close else 4), TOP, z, z + t, .004) for z in zs))
    if jaw:                                                            # both plates stand on a thick one, a web on each side between them
        xb = v.rear + own(v, "eye", .1)
        m.add(rbox("TOW BACK", "blackpaint", (.028, 2 * half + .05, zs[1] - zs[0] + t + .10), (xb - .002, 0, (zs[0] + zs[1] + t) / 2), .005, 2 if m.close else 1),
              *(slab("TOW WEB", "blackpaint", [(xb - .014, zs[0] + t), (xb - .014, zs[1]), (xb - .075, zs[1]), (xb - .045, (zs[0] + t + zs[1]) / 2), (xb - .075, zs[0] + t)], SIDE, *sorted((q * half * .97, q * (half * .97 - .016))), .002) for q in BOTH))
        if m.close:
            m.add([bolt((xb - .016, q * (half + .010), (zs[0] + zs[1] + t) / 2 + u * ((zs[1] - zs[0] + t) / 2 + .030)), (-1, 0, 0), .016) for q in BOTH for u in BOTH])
    if m.close:                                                        # the pin's head, its handle, the spring clip below
        z = zs[1] + t + .034
        m.add(tube("TOW PIN HEAD", "worn", [(c, 0, z - .012), (c, 0, z)], r * 1.5, 20), tube("TOW PIN HANDLE", "zinc", bent([(c, -r * .8, z - .002), (c, -r * .8, z + .075), (c, r * .8 + .02, z + .075), (c, r * .8, z - .002)], .018, 5), .005, 8),
              tube("TOW PIN CLIP", "zinc", [(c, -r * 1.7, zs[0] - .032), (c, r * 1.7, zs[0] - .032)], .003, 6))


def hub_out(R, w):
    """How far the middle of a hub's end is from the wheel's own middle: at the back of the wheel's disc (``dish``), which turns round the end of the axle's yoke."""
    return .25 * w - .016


def steers_by(look, k=1.0):
    """``Plan.link`` of the machines whose axles are ``axles``: the cylinder on the axle's side away from the engine, over its middle line."""
    def link(ahead, y, R, w):
        r, rim = R * .155 * k, WHEELS.get(look, {}).get("rim", R * .56)
        beam, c = r * .82, (.052 if k > 1 else .062) * R
        high = max(beam + c + .003, r * 1.02 + c * .84 + .005)         # the ends of its rod pass over the yokes
        return Link(round((.07 if k > 1 else .10) * R, 4), round(high, 4), round(c, 4), round(hub_out(R, w), 4), round(r * .74, 4), round(beam, 4), round(math.sqrt((.89 * rim) ** 2 - high ** 2) - .004, 4), round(.46 * R, 4))
    return link


def gear(R, k=1.0):
    """An axle's gear, seen along the machine: [(radius, how far from the axle towards the machine's middle)], from the lid with its bolts to the shaft's flange."""
    r = R * .155 * k
    return [(a * r, b * r) for a, b in ((0, .16), (1.24, .16), (1.36, .28), (1.38, .60), (1.24, 1.05), (.94, 1.60), (.66, 2.10), (.62, 2.60), (0, 2.60))]


def gear_y(v):
    """How far to the left the gears and the shaft between them lie: under the boom, but no nearer to a wheel that turns than this."""
    far = .34 * min(q[1] for q in four(v))
    return max(-far, min(far, v.arm[1]))


def bays(v, k=1.0):
    """What the frame leaves free at each axle, for the gear, the steering cylinder and its valve: [(x, x, up to z)]."""
    out = []
    for x, _y, _front, _steer, _driven, _twin in four(v):
        R, w, g = *((v.tyre_r, v.tyre_w) if x > -.1 else (v.rear_r, v.rear_w)), 1 if x > -.1 else -1
        q = steers_by(v.look, k)(g, v.width / 2, R, w)
        a, b = x - g * (gear(R, k)[-1][1] + .02), x + g * (q.rod + q.r * 1.3 + .02)
        out.append((min(a, b), max(a, b), R * .985 + q.high + 1.95 * q.r + .015))
    return out


def axles(m, v, k=1.0):
    """Both axles, fixed under the frame: tubes, the gear's housing towards the engine, a yoke at each end with the upright pins the wheel's hub turns on, the shaft between them. What turns and pushes comes from the
    frame (``steers_by``)."""
    rows, back = four(v), []
    for x, y, _front, steer, _driven, _twin in rows:
        R, w = (v.tyre_r, v.tyre_w) if x > -.1 else (v.rear_r, v.rear_w)
        z, e, g = R * .985, y - (w / 2 + .03), 1 if x > -.1 else -1
        if m.light:
            m.add(rbox("AXLE", "castiron", (.24 * R, 2 * (e if steer else y), .26 * R), (x, 0, z), 0))
            continue
        n, r = 40 if m.close else 18, R * .155 * k
        P = [(0, -e), (r * .82, -e), (r * .86, -e * .62), (r * 1.0, -.26), (r * 1.06, 0), (r * 1.0, .26), (r * .86, e * .62), (r * .82, e), (0, e)]
        m.add(revolve("AXLE", "castiron", P, n, "y").moved(t=(x, 0, z)))
        # the gear's housing: flat to the cylinder, a dome and the shaft's flange towards the machine's middle, under the boom
        c, F, mid = gear(R, k), np.array([[0, -g, 0], [g, 0, 0], [0, 0, 1.0]], float), gear_y(v)
        m.add(turned("AXLE HOUSING", "castiron", c, n).moved(F, (x, mid, z)))
        back.append((x - g * r * 2.60, mid, z, r))
        if m.near:
            m.add(turned("AXLE FLANGE", "castiron", [(0, 0), (r * .92, 0), (r * .92, r * .22), (r * .45, r * .26), (r * .42, r * .9), (0, r * .9)], n // 2).moved(F, (x - g * r * 2.60, mid, z)))
        if m.close:
            for q in range(10):
                t = math.tau * (q + .5) / 10
                p = (x - g * r * .17, mid + r * 1.13 * math.cos(t), z + r * 1.13 * math.sin(t))
                m.add(tube("AXLE BOLT", "zinc", [p, (p[0] + g * r * .14, p[1], p[2])], r * .085, 6) if abs(math.sin(t)) > .9 else None)
        t, o = r * .74, r * 1.02                                       # the yoke's ears: from inside to outside
        for s in BOTH:
            if not steer:
                m.add(revolve("AXLE END", "castiron", [(0, e), (r * .82, e), (r * 1.25, e + .04), (r * 1.25, y + .02), (r * .95, y + .05), (r * .95, y + hub_out(R, w)), (0, y + hub_out(R, w))][::1], n, "y").moved(t=(x, 0, z)) if s > 0 else
                      revolve("AXLE END", "castiron", [(0, -y - hub_out(R, w)), (r * .95, -y - hub_out(R, w)), (r * .95, -y - .05), (r * 1.25, -y - .02), (r * 1.25, -e - .04), (r * .82, -e), (0, -e)], n, "y").moved(t=(x, 0, z)))
                continue
            c = [(e - .05, -r * .80), (e + .01, -o), (y, -o), (y, -t), (y - r * 1.05, -t), (y - r * 1.20, -t * .72), (y - r * 1.20, t * .72), (y - r * 1.05, t), (y, t), (y, o), (e + .01, o), (e - .05, r * .80)]
            m.add(slab("AXLE YOKE", "castiron", [(s * a, b + z) for a, b in c][::s], FRONT, x - r * .66, x + r * .66, .008 if m.close else 0, seg=2))
            for a, b in ((-o, -t), (t, o)):                            # the ears' ends are round: the wheel's disc turns past them
                m.add(revolve("AXLE YOKE", "castiron", [(0, a), (r * .70, a), (r * .72, a + .004), (r * .72, b - .004), (r * .70, b), (0, b)], n, "z").moved(t=(x, s * y, z)))
            for u in BOTH:
                m.add(tube("AXLE PIN", "castiron", [(x, s * y, z + u * (o - .004)), (x, s * y, z + u * (o + r * .06))], r * .52, 24 if m.close else 10))
    if m.near and len(back) == 2:                                      # the shaft from one gear to the other
        (x0, y0, z0, r), (x1, y1, z1, _r) = back
        a, b = np.array([x0 - r * .9, y0, z0]), np.array([x1 + r * .9, y1, z1])
        d = (b - a) / np.linalg.norm(b - a)
        m.add(tube("SHAFT", "blackpaint", [a + d * r * .5, b - d * r * .5], r * .34, 20 if m.close else 8), *(tube("SHAFT JOINT", "castiron", [p - d * r * .06 * u, p + d * r * .7 * u], r * .52, 14 if m.close else 8) for p, u in ((a, 1), (b, -1))))


# --------------------------------------------------------------------------------------------- the cab
@dataclass
class Cabin:
    """A cab beside the boom, seen from the left. ``line`` = its side view (x, z) with a round per corner; ``y0`` its side at the boom, ``y1`` the door's side, leaning in by
    ``lean`` per metre above ``z0``. ``door`` … ``quarter``, ``right`` = (outline, rounds); ``wind`` / ``rear`` = the lower and upper edge of a pane across it."""
    line: tuple
    r: tuple
    y0: float
    y1: float
    z0: float
    door: tuple
    glass: tuple                                                      # the door's panes: ((outline, rounds), …)
    wind: tuple
    lean: float = .035
    rim: float = .050
    quarter: tuple = ()                                               # panes behind the door, or before it
    right: tuple = ()
    rear: tuple = ()
    roof: tuple = ()                                                  # a pane in the roof: x from, x to
    hinge: float = 0.0                                                # x of the door's hinges
    handle: tuple = (0.0, 0.0)
    mat: str = "blackpaint"
    door_mat: str = "blackpaint"
    even: float = .030
    bars: int = 0                                                     # bars over the roof's pane
    band: tuple = ()                                                  # a band across the door in the machine's colour

    @property
    def mid(self):
        return (self.y0 + self.y1) / 2

    def wall(self, z):
        return self.y1 - self.lean * max(z - self.z0, -.2)

    def left(self, out=0.0):
        """The door's side as one sees it: u backwards, v up along the slope from ``z0``, w outwards."""
        c = 1 / math.hypot(1, self.lean)
        v, n = np.array([0, -self.lean * c, c]), np.array([0, c, self.lean * c])
        return np.stack([[-1, 0, 0], v, n], 1).astype(float), np.array([0, self.y1, self.z0]) + n * out

    def on_left(self, o):
        o = np.asarray(o, float)
        return np.stack([-o[:, 0], o[:, 1] - self.z0], 1)


def across(a, b, out_=1.0):
    """The plane across a cab through two points of its side view: v from a to b, w outwards (forwards, or with -1 to the back). -> frame, zero, length."""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
    v = unit(*(b - a))
    n = np.array([v[2], 0, -v[0]]) * out_
    return np.stack([np.cross(v, n), v, n], 1), a, float(np.linalg.norm(b - a))


def _pane(c, ends, out_, inset=.075, low=.02, r=.06):
    F, a, L = across(*ends, out_)
    s = 1 if F[1, 0] > 0 else -1
    w = (c.y1 - c.y0) / 2 - inset
    top = c.lean * L / 2
    o = np.array([(-w, low), (w, low), (w - top, L - .01), (-w, L - .01)]) * [s, 1] + [s * (c.mid - c.lean * (ends[0][1] - c.z0) / 2), 0]
    return F, a, L, soft(o if s > 0 else o[::-1], r)


def _right(c):
    return ext(soft(*c.right), SIDE, c.y0 - .3, c.y0 + .06, 0)


def hull(c: Cabin):
    """The cab as one body: skin, posts and rims in one, leaning in on the door's side."""
    line = smooth(c.line, c.r, c.even)
    out = ext(line, SIDE, c.y0, c.y1, (.018, .040))
    inn = ext(grown(line, -c.rim), SIDE, c.y0 + .032, c.y1 - .048, .02)
    b = less(out, inn, .006)
    b = less(b, ext(grown(soft(*c.door), .007), SIDE, c.y1 - .10, c.y1 + .3, 0), .008)
    for o, r in c.quarter:
        b = less(b, ext(soft(o, r), SIDE, c.y1 - .10, c.y1 + .3, 0), .012)
    if c.right:
        b = less(b, _right(c), .012)
    for ends, way in ((c.wind, 1), (c.rear, -1)):
        if ends:
            F, a, _L, o = _pane(c, ends, way)
            b = less(b, ext(o, np.eye(3), -.16, .14, 0).at(a, F), .012)
    if c.roof:
        x0, x1 = c.roof
        z = max(q[1] for q in c.line)
        b = less(b, ext(_roof(c), TOP, z - .20, z + .1, 0), .012)
        del x0, x1
    lean = lambda P: P + np.stack([0 * P[:, 0], c.lean * np.maximum(P[:, 2] - c.z0, -.2) * np.clip((P[:, 1] - c.y0) / (c.y1 - c.y0), 0, 1.3), 0 * P[:, 0]], 1)          # noqa: E731
    return b.warped(lean, .02)


def _roof(c):
    x0, x1 = c.roof
    w = (c.y1 - c.y0) / 2 - .095
    y = c.mid - c.lean * .6
    return soft([(x0, y - w), (x1, y - w), (x1, y + w), (x0, y + w)], .06)


def cab(m, v, c: Cabin):
    """The cab's skin, its door with its panes, the other panes, the wiper."""
    if m.light:
        o, i = cross(np.asarray(c.line, float)), cross(np.asarray(c.line, float)).offset(-c.rim, K.m3.JoinType.Miter, 3.0)
        M = prism(o, SIDE, c.y0, c.y1) - prism(i, SIDE, c.y0 + .03, c.y1 - .03)
        for g, _r in (*c.glass, *c.quarter):
            M = M - prism(cross(np.asarray(g, float)).simplify(.03), SIDE, c.y1 - .1, c.y1 + .1)
            m.add(slab("CAB PANE", "pane", cross(np.asarray(g, float)).simplify(.03).to_polygons()[0], SIDE, c.y1 - .03, c.y1 - .025, 0))
        if c.right:
            M = M - prism(cross(np.asarray(c.right[0], float)).simplify(.03), SIDE, c.y0 - .1, c.y0 + .1)
        for ends, way in ((c.wind, 1), (c.rear, -1)):
            if ends:
                F, a, L, _o = _pane(c, ends, way)
                P = [np.array([ends[0][0], y, ends[0][1]]) for y in (c.y0 + .08, c.y1 - .08)] + [np.array([ends[1][0], y, ends[1][1]]) for y in (c.y1 - .08, c.y0 + .08)]
                del P, L
                M = M - prism(cross(np.asarray(_o)).simplify(.03), np.eye(3), -.12, .12).transform(np.column_stack([F, a]))
        m.add(solid("CAB", c.mat, M.simplify(.006), 38))
        x = [q[0] for q in c.line]
        m.box(min(x) + .1, max(x) - .15, (c.y1 - c.y0) / 2, min(q[1] for q in c.line), max(q[1] for q in c.line), c.mid)
        return
    m.add(poured("CAB", c.mat, hull(c), .0115 if m.close else .016, even=2.6, tol=1.6))
    P = c.left()
    D = soft(*c.door)
    panes = [soft(o, r) for o, r in c.glass]
    flat = cross(c.on_left(D))
    for o in panes:
        flat = flat - cross(c.on_left(o))
    left = [laid(K.sheet("CAB DOOR", c.door_mat, flat, FLAT, -.040, .006, .010 if m.close else .005), P), laid(slab("DOOR SEAL", "seal", c.on_left(grown(D, .011)), FLAT, -.050, -.039, 0, holes=[c.on_left(grown(D, -.020))]), P)]
    V = c.left(-.006)
    for o in panes:
        left += pane_in("DOOR PANE", c.on_left(o), V, rubber=.012, deep=.020, fine=m.close)
    if len(c.band):
        left.append(laid(slab("DOOR BAND", "body", c.on_left(soft(c.band, .02)), FLAT, .004, .012, .004), P))
    hx, hz = c.handle
    s = 1 if c.hinge < hx else -1                                       # the way from the hinge to the handle: forwards
    left += [laid(slab("DOOR HANDLE", "black", c.on_left(rounded([(hx - .062, hz - .032), (hx + .062, hz - .032), (hx + .062, hz + .032), (hx - .062, hz + .032)], .026, 6)), FLAT, .002, .013, .005), P),
             laid(slab("DOOR HANDLE LEVER", "greypaint", c.on_left(rounded([(hx - .046, hz - .012), (hx + .040, hz - .012), (hx + .040, hz + .014), (hx - .046, hz + .014)], .010, 4)), FLAT, .013, .026, .005), P)]
    top, low = max(q[1] for q in c.door[0]), min(q[1] for q in c.door[0])
    for z in (low + .14, top - .16) if top - low < 1.2 else (low + .14, (low + top) / 2, top - .16):
        x = c.hinge
        left.append(laid(slab("DOOR HINGE", "blackpaint", c.on_left(rounded([(x + s * .042, z - .036), (x + s * .042, z + .036), (x - s * .034, z + .036), (x - s * .034, z - .036)][::s], .010, 4)), FLAT, .003, .016, .004), P))
        left.append(laid(tube("DOOR HINGE", "blackpaint", [(-x, z - c.z0 - .046, .016), (-x, z - c.z0 + .046, .016)], .011, 12), P))
    zm = (low + top) / 2
    at = np.array((c.hinge, c.wall(zm) + .016, zm))
    turn = 78.0 * s
    if v.doors == "open":
        a = math.radians(turn)
        Q = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
        left = [p.moved(Q, at - Q @ at) for p in left]
    for p in left:
        p.node = "door_fl"
    m.add(left)
    m.doors["door_fl"] = Door(tuple(at.tolist()), "z", turn)
    for o, r in c.quarter:
        m.add(pane_in("QUARTER PANE", c.on_left(soft(o, r)), c.left(-.014), rubber=.012, deep=.020, fine=m.close))
    if c.right:
        m.add(pane_in("SIDE PANE", soft(*c.right), (np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T, np.array([0, c.y0 + .012, 0])), rubber=.012, deep=.018, fine=m.close))
    F, a, L, o = _pane(c, c.wind, 1)
    bow = lambda u, w: -.016 * np.sin(np.clip(w / L, 0, 1) * math.pi) + 0 * u                                          # noqa: E731
    m.add(pane_in("WINDSCREEN", o, (F, a - F[:, 2] * .006), rubber=.013, deep=.022, fine=m.close, curve=bow))
    if c.rear:
        G, b, _l, q = _pane(c, c.rear, -1)
        m.add(pane_in("REAR WINDOW", q, (G, b - G[:, 2] * .010), rubber=.013, deep=.020, fine=m.close))
    z = max(q[1] for q in c.line)
    if c.roof:
        x = sum(c.roof) / 2
        top = [q[1] for q in smooth(c.line, c.r, c.even) if abs(q[0] - x) < .25 and q[1] > z - .2]
        zr = float(np.mean(top)) if top else z
        m.add(pane_in("ROOF", _roof(c), (np.eye(3), np.array([0, 0, zr - .010])), rubber=.012, deep=.016, fine=m.close))
        for x in np.linspace(max(c.roof) - .09, min(c.roof) + .09, c.bars) if c.bars else ():
            m.add(rbox("ROOF BAR", "blackpaint", (.024, c.y1 - c.y0 - .20, .034), (x, c.mid - c.lean * .6, zr + .024), .004, 1))
    # ---- the wiper: its foot under the glass, an arm, the blade
    s = 1 if F[1, 0] > 0 else -1
    mid = c.mid - c.lean * (c.wind[0][1] - c.z0) / 2
    Q = lambda y, w, up: a + F @ np.array([s * (mid + y), w, up + .016 * math.sin(np.clip(w / L, 0, 1) * math.pi)])                # noqa: E731
    m.add(tube("WIPER ARM", "blackpaint", [Q(.02, .012, .030), Q(.05, .18 * L + .05, .040), Q(.09, .48 * L, .030)], [.010, .006, .005], 8), tube("WIPER BLADE", "blackpaint", [Q(.02, .16 * L, .018), Q(.09, .48 * L, .024), Q(.15, .80 * L, .018)], .0055, 6),
          turned("WIPER FOOT", "plastic", [(0, .036), (.020, .036), (.026, .028), (.028, 0), (0, 0)], 20).moved(np.stack([F[:, 0], F[:, 2], -F[:, 1]], 1), Q(.02, .012, -.004)))
    x = [q[0] for q in c.line]
    m.box(min(x) + .1, max(x) - .15, (c.y1 - c.y0) / 2, min(q[1] for q in c.line), max(q[1] for q in c.line), c.mid)


def driver(m, c: Cabin, floor, at, wheel, dash, k=1.0, stick=True, feet=0.0):
    """Floor, seat, steering wheel, dash and the console with the boom's lever. ``at`` = x of the seat, z of its foot; ``wheel`` = x, z of the wheel's middle;
    ``dash`` = the board's side view; ``feet`` = how far the pedals stand beside the wheel, to the inside."""
    y = c.mid - .01
    x0, x1 = floor[0], floor[1]
    w = (c.y1 - c.y0) / 2 - .058
    m.add(rbox("CAB FLOOR", "rubber", (abs(x1 - x0), 2 * w, .024), ((x0 + x1) / 2, c.mid - .008, floor[2]), .006 if m.near else 0, 1 if m.near else 0))
    if at[1] - floor[2] > .03:
        d, za, zb = .23 * k, floor[2] + .010, at[1] - .003               # as deep as the cab's sloping back leaves it
        back = cross([(at[0] + .02 - d, za), (at[0] + .02 + d, za), (at[0] + .02 + d, zb), (at[0] + .02 - d, zb)]) ^ cross(c.line).offset(-.035, K.m3.JoinType.Miter, 4.0)
        m.add(*(slab("SEAT BOX", "plastic", rounded(o, .02, 3) if m.close else o, SIDE, y - d, y + d, .010 if m.near else 0) for o in back.to_polygons()[:1]))
    m.add(seat((at[0], y, at[1]), 0.0, k), [p for p in wheel_column((wheel[0], y, wheel[1]), 0.0, .2) if p.name != "COLUMN"])
    # the column: out of the wheel as it leans, on into the dash
    D, w0 = np.asarray(dash[0], float), np.asarray(wheel, float)
    i = int(np.argmax(D @ (-.6, .8)))
    into = D[i] * .55 + D.mean(0) * .45
    P = [w0 + np.array((.50, -.866)) * .012, w0 + np.array((.50, -.866)) * .11, into]
    m.add(tube("COLUMN", "plastic", [(a, y, b) for a, b in P], [.032, .038, .040], 16 if m.close else 8))
    if m.light:
        return
    d = ext(smooth(*dash, .016), SIDE, c.y0 + .040, c.y1 - .062, .020)
    m.add(poured("DASH", "plastic", d, .013 if m.close else .02, tol=2, even=4))
    x, z = wheel
    if m.close:                                                        # the clocks in their hood on the dash's upper edge
        p = D[int(np.argmax(D @ (-.8, .6)))] + np.array((-.8, .6)) * .012
        U = _facing((float(p[0]), y, float(p[1])), (-.80, 0, .60))
        m.add(slab("CLOCK HOOD", "plastic", rect(-.112, -.057, .112, .057, .016, 4), FLAT, -.075, .001, .004).moved(*U), slab("CLOCKS", "gloss", rect(-.10, -.045, .10, .045, .012, 4), FLAT, 0, .004, .001).moved(*U))
    m.add(pedals((x + .16, y - feet, floor[2] - .022)))
    if stick:
        xs, yb = at[0] + .20, c.y0 + .040
        m.add(poured("CONSOLE", "plastic", ext(smooth([(xs + .16, floor[2] + .01), (xs + .18, at[1] + .22 * k), (xs + .10, at[1] + .31 * k), (xs - .40, at[1] + .30 * k), (xs - .40, floor[2] + .01)], [.02, .06, .05, .03, .02], .014), SIDE, yb, yb + .105, .018), .012, tol=2, even=4))
        b = np.array([xs - .02, yb + .054, at[1] + .30 * k])
        m.add(revolve("LEVER BOOT", "rubber", [(0, 0), (.042, 0), (.040, .006), (.030, .012), (.033, .020), (.022, .026), (.025, .034), (.016, .038), (.013, .046), (0, .048)], 20 if m.close else 10, "z").moved(t=b),
              tube("LEVER", "plastic", [b + [0, 0, .04], b + [-.006, 0, .100], b + [-.004, 0, .155]], [.012, .018, .021], 14 if m.close else 8))


def _facing(at, to):
    F, a = against(at, to)
    return F, a


# --------------------------------------------------------------------------------------------- lamps and mirrors
def lamp(m, name, at, kind="dipped", size=(.150, .125, .070), side_=1, amber=True, to=(1, 0, -.04)):
    """A square head lamp in its housing, an indicator beside it."""
    K.work_lamp(m, name, at, to, size, kind, bow=False)
    if not amber:
        return
    t = name[-1]
    x, y, z = at
    y = y + side_ * (size[0] / 2 + .030)
    m.add(rbox("FRONT INDICATOR", "black", (.040, .056, .070), (x - .035, y, z), .010 if m.near else 0, 2 if m.close else 1 if m.near else 0), tagged(rbox("FRONT INDICATOR", "lens_amber", (.018, .048, .060), (x - .012, y, z), .008 if m.near else 0, 2 if m.close else 1 if m.near else 0), f"turn.{t}", "face"))
    m.lamps.append(Lamp(f"turn.{t}", "indicator", (x - .002, y, z), (1.0, 0, 0), .048, .060, function="left" if side_ > 0 else "right"))


def mirror(m, at, to, w=.17, h=.26, arm=()):
    """A mirror in its housing on a bent tube through ``arm``."""
    if m.light:                                                              # a plain box, so that it is as wide from far away
        m.add(rbox("MIRROR", "plastic", (.044, w, h), np.asarray(at, float) - .022 * np.asarray(to, float) / np.linalg.norm(to), 0, 0))
        return
    o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], min(w, h) * .22, 10 if m.close else 3)
    Q = against(at, to)
    m.add(poured("MIRROR", "plastic", ext(o, FLAT, -.044, -.004, (min(w, h) * .18, .004)).at(Q[1], Q[0]), .010 if m.close else .016, tol=1.5), laid(slab("MIRROR RIM", "plastic", o, FLAT, -.006, .004, .003, holes=[grown(o, -.008)], seg=2), Q),
          laid(slab("MIRROR GLASS", "chrome", grown(o, -.0075), FLAT, -.005, .0005, 0), Q))
    if len(arm):
        m.add(tube("MIRROR ARM", "blackpaint", bent(arm, .04) if len(arm) > 2 else arm, .010, 10 if m.close else 6))


def tail_lamps(m, at, to=(-1, 0, 0), w=.24, h=.095, sides=BOTH):
    """Rear lamps lying across: indicator outside, tail and brake light, reversing light. ``at`` = the left one's middle."""
    for s in sides:
        t, fn = ("L", "left") if s > 0 else ("R", "right")
        F = against((at[0], s * at[1], at[2]), to)
        m.add(laid(slab("REAR LAMP", "black", rect(-w / 2 - .007, -h / 2 - .007, w / 2 + .007, h / 2 + .007, .012, 4), FLAT, -.030, .006, .004), F))
        e = -s                                                           # seen from behind, the left lamp's outside is on the left
        for nm, kind, mat, a, b in (("turn_rear", "indicator", "lens_amber", .20, .48), ("tail", "tail", "lens_red", -.20, .17), ("reverse", "reversing", "lens_white", -.48, -.23)):
            u0, u1 = sorted((e * a * w, e * b * w))
            q = laid(slab("REAR LAMP", mat, rect(u0, -h / 2 + .004, u1, h / 2 - .004, .008, 3), FLAT, .002, .016, .005), F)
            m.add(tagged(q, f"{nm}.{t}", "face"))
            m.lamps.append(Lamp(f"{nm}.{t}", kind, tuple((F[1] + F[0] @ [(u0 + u1) / 2, 0, .016]).tolist()), tuple(F[0][:, 2].tolist()), u1 - u0, h, function=fn if kind == "indicator" else ""))


# --------------------------------------------------------------------------------------------- wheels
def tread(m, R, W, rim, count=20, deep=.036, text="", kind="lug"):
    """A tyre for soft ground: heavy slanted lugs that meet in the middle and run down over the shoulder; ``kind`` "rock" = the large blocks of a loader's tyre."""
    lug = [(.50, 1.01), (.34, .70), (.10, .34), (-.28, -.06), (.10, -.06), (.62, .44), (.90, 1.01)] if kind == "lug" else [(.42, 1.01), (.34, .62), (.12, .40), (.02, .03), (.40, .03), (.62, .30), (.92, .52), (.98, 1.01)]
    other = [(u + .5, -y) for u, y in lug[::-1]]
    P, b = 2 * math.pi * R / count, W / 2
    if m.close:
        m.add(K.tyre(R, W, rim, [(lug, 0), (other, 0)], count, deep, crown=.10, text=text, n=48))
        for s in BOTH:                                                 # the lugs' feet on the shoulder
            r = np.array([R - deep * .6, R - deep * 1.5, R - deep * 2.6, R - deep * 3.1])
            u0, u1 = (.50, .90) if kind == "lug" else (.42, .98)
            a0, a1 = (u0 + np.array([0, .03, .10, .16])) * P / R, (u1 - np.array([0, .01, .04, .08])) * P / R
            o = np.concatenate([np.stack([r * np.cos(a0), r * np.sin(a0)], 1), np.stack([r * np.cos(a1), r * np.sin(a1)], 1)[::-1]])
            q = slab("TYRE BLOCK", "solid_rubber", o, SIDE, *sorted((s * b * .86, s * b * .985)), 0, angle=35)
            m.add(K.around([q], count, 0 if s > 0 else math.pi / count))
        return
    H, one = R - rim, []
    fall = lambda y: .10 * b * (abs(y) / b) ** 2.6                                                                      # noqa: E731
    half_ = [(rim, b * .78), (rim + .030, b * .865), (rim + .3 * H, b * .97), (rim + .55 * H, b), (rim + .82 * H, b * .955)] + [(R - deep - fall(y * b), y * b) for y in (.86, .45)]
    m.add(K._revolved("TYRE", "solid_rubber", [(r, -y) for r, y in half_] + half_[::-1], 32, 50))
    for o in ([lug[k] for k in (0, 2, 3, 4, 5, len(lug) - 1)], [other[k] for k in (0, 1, 2, 3, 4, len(lug) - 1)]):
        q = slab("TYRE BLOCK", "solid_rubber", np.array(o) * [P, b * .97], FLAT, -.024, deep, 0)
        q.T = q.T[~(q.V[q.T][:, :, 2] < -.0239).all(1)]
        one.append(K._wrapped(q, R - deep, lambda y: .10 * b * (np.abs(y) / b) ** 2.6))
    m.add(K.around([K.joined(one)], count))


def dish(m, rim, W, nuts=8, mat="wheelpaint", hub=.34, out=.10, cap="castiron"):
    """A dished steel rim, its disc with ``nuts`` nuts, the hub's round cap ``out`` before the disc."""
    b, r = W / 2, rim
    n = 48 if m.close else 32
    d = b * .50                                                        # the disc's face: so far out that the axle's yoke has room behind it
    m.add(turned("DISC", mat, [(0, d), (r * .60, d), (r * .70, d + .010), (r * .80, d + .012), (r * .86, d - .002), (r * .86, d - .016), (0, d - .016)], n, 18))
    if not m.close:                                                   # few corners from the start: thinned from the fine one the disc gets gaps at the rim
        m.parts.pop()
        h = r * hub
        m.add(turned("DISC", mat, [(0, d), (r * .62, d), (r * .80, d + .012), (r * .88, d - .002), (r * .88, d - .016), (0, d - .016)], n, 18), turned("HUB", cap, [(0, d + out), (h * .80, d + out), (h * .95, d + out * .72), (h * 1.05, d), (0, d - .006)], n, 32),
              turned("RIM", mat, [(r * .84, d - .006), (r * .90, d + .010), (r * .925, b * .72), (r * 1.045, b * .86), (r * .965, b * .68), (r * .955, -b * .8), (r * .89, -b * .8), (r * .87, d - .02)], n))
        p = r * .62 if hub < .5 else r * .74
        m.add(K.around([revolve("WHEEL BOLT", "zinc", [(0, .022), (.017, .018), (.017, 0)], 4, "y", 20).moved(t=(p, d + .001, 0))], nuts))
        return
    m.add(turned("RIM", mat, [(r * .84, d - .006), (r * .90, d + .012), (r * .925, b * .72), (r * .985, b * .79), (r * 1.045, b * .86), (r * 1.055, b * .835), (r * 1.03, b * .76), (r * .965, b * .68), (r * .955, -b * .8), (r * .89, -b * .8), (r * .89, d - .03), (r * .84, d - .022)], 56 if m.close else n, 20),
          turned("HUB", cap, [(0, d + out), (r * hub * .74, d + out), (r * hub * .86, d + out * .92), (r * hub * .93, d + out * .75), (r * hub, d + .012), (r * hub * 1.10, d + .006), (r * hub * 1.10, d - .006), (0, d - .006)], 36 if m.close else 26))
    p = r * .62 if hub < .5 else r * .74
    nut = [revolve("WHEEL NUT", "zinc", [(0, .026), (.007, .026), (.0085, .023), (.0085, .018), (.015, .017), (.017, .014), (.017, 0)], 6, "y", 20)] if m.close else [revolve("WHEEL BOLT", "zinc", [(0, .022), (.017, .018), (.017, 0)], 4, "y", 20)]
    m.add(K.around([q.moved(t=(p, d + .001, 0)) for q in nut], nuts))
    if m.close:
        m.add(revolve("OIL PLUG", "zinc", [(0, .010), (.011, .010), (.012, .008), (.012, 0)], 6, "y").moved(t=(r * hub * .5, d + out - .001, 0)), tube("VALVE", "seal", [(r * .90, d + .02, .03), (r * .92, d + .07, .03)], .0055, 8))
        m.add(few(K.around([revolve("HUB BOLT", "blackpaint", [(0, .008), (.008, .008), (.009, .006), (.009, 0)], 6, "y", 20).moved(t=(r * hub * .80, d + out * .97, 0))], 8, .1)))


WHEELS = {                                                             # by the plan's ``look``: rim's radius, lugs round it, how deep, nuts, in the machine's colour?, hub (share of the rim), how far out, a loader's tyre?
    "tele_1_8": dict(rim=.213, lugs=18, deep=.026, nuts=4, painted=True, hub=.50, out=.045),
    "tele_2_5": dict(rim=.222, lugs=18, deep=.028, nuts=8, painted=True, hub=.50, out=.045),
    "tele_3": dict(rim=.240, lugs=20, deep=.032, nuts=8, painted=True, hub=.48, out=.05),
    "tele_old_2_5": dict(rim=.320, lugs=22, deep=.040, nuts=10, hub=.46, out=.10), "tele_old_3": dict(rim=.320, lugs=22, deep=.040, nuts=10, hub=.46, out=.10),
    "tele_h12": dict(rim=.345, lugs=18, deep=.045, nuts=10, hub=.46, out=.10, rock=True), "tele_h18": dict(rim=.345, lugs=18, deep=.045, nuts=10, hub=.46, out=.10, rock=True), "tele_h23": dict(rim=.350, lugs=18, deep=.048, nuts=12, hub=.48, out=.10, rock=True),
    "tele_h30": dict(rim=.380, lugs=18, deep=.055, nuts=12, hub=.50, out=.12, rock=True),
    "tele_3_1": dict(rim=.325, lugs=22, deep=.040, nuts=8, painted=True, hub=.42, out=.07), "tele_4_2": dict(rim=.325, lugs=22, deep=.042, nuts=8, painted=True, hub=.42, out=.07), "tele_3_8": dict(rim=.325, lugs=22, deep=.040, nuts=8, painted=True, hub=.42, out=.07),
}


@drawn("wheel", limits=(11000, 1700, 110))
def wheel(m, v):
    """The left wheel, its middle at 0."""
    q = WHEELS.get(v.look, {})
    r = q.get("rim", v.tyre_r * .56)
    if m.light:
        light_wheel(m, v.tyre_r, v.tyre_w, r, "solid_rubber", "body" if q.get("painted") else "wheelpaint")
        return
    tread(m, v.tyre_r, v.tyre_w, r, q.get("lugs", 20), q.get("deep", .034), "", "rock" if q.get("rock") else "lug")
    dish(m, r, v.tyre_w, q.get("nuts", 8), "body" if q.get("painted") else "wheelpaint", q.get("hub", .40), q.get("out", .07))
    if m.near and not m.close:
        m.parts = tyre_gives(m.parts, 1690)


# --------------------------------------------------------------------------------------------- the engine
@drawn("drive")
def exhaust(m, v):
    """What one sees of its engine from outside: the exhaust."""
    if not v.exhaust:
        return
    x, y, z = v.exhaust
    r = own(v, "pipe", .032)
    m.add(tube("EXHAUST", "blackpaint", bent([(x, y, z - .10), (x, y, z + 3.2 * r), (x - 1.6 * r, y, z + 5.4 * r)], .06, 6) if m.near else [(x, y, z - .1), (x - r, y, z + 4.8 * r)], r, 20 if m.close else 10 if m.near else 5))
    if m.near:
        m.add(turned("EXHAUST COLLAR", "blackpaint", [(r, 0), (r * 1.7, 0), (r * 1.6, .012), (r * 1.1, .018), (r, .018)], 24).moved(K_UP, (x, y, z - .004)))


@drawn("drive")
def stack(m, v):
    """A tall exhaust with its silencer upright behind a shield, a flap on its end."""
    if not v.exhaust:
        return
    x, y, z = v.exhaust
    r = own(v, "pipe", .034)
    n = 24 if m.close else 12 if m.near else 5
    m.add(tube("EXHAUST", "blackpaint", bent([(x, y, z - .10), (x, y, z + .86), (x - .10, y, z + .97)], .07, 6) if m.near else [(x, y, z - .1), (x, y, z + .95)], r, n))
    if m.near:
        m.add(revolve("SILENCER", "castiron", [(0, .12), (r * 1.05, .12), (r * 2.05, .15), (r * 2.15, .17), (r * 2.15, .53), (r * 2.05, .55), (r * 1.05, .58), (0, .58)], 36 if m.close else 14, "z").moved(t=(x, y, z)),
              turned("EXHAUST COLLAR", "blackpaint", [(r, 0), (r * 1.8, 0), (r * 1.7, .012), (r * 1.1, .018), (r, .018)], 24).moved(K_UP, (x, y, z - .004)))


K_UP = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])


# --------------------------------------------------------------------------------------------- the smallest: its engine across the back
def _box(m, name, mat, cut, r=.02, holes=(), h=.0085, **k):
    if m.close:                                                        # as ``shell``, on a net as wide as such large covers need
        f = body_of(cut, r)
        for o, frame, a, b, *own_ in holes:
            f = less(f, ext(o, frame, a, b, .004 if len(own_) < 2 else own_[1]), own_[0] if own_ else .008)
        m.add(skin(name, mat, f, h if r < .028 else 1.4 * h, most=.0004))
        return
    m.add(shell(name, mat, cut, r, holes, h, **k) if m.light else shell(name, mat, cut, r, holes, h * 1.6, tol=2.4, even=2.4, **k))


def small_fit(v):
    return Fit(v, 1.90, .383, -2.52, 2.001)


SMALL_TOP = [(-1.225, .80), (-1.262, 1.322), (-1.423, 1.338), (-1.755, 1.357), (-2.136, 1.314), (-2.361, 1.206), (-2.459, 1.050), (-2.500, .960), (-2.500, .80)]


def small_spot(v):
    """Where something may stand on the bonnet."""
    return spot(small_fit(v), SMALL_TOP, -1.70, v.arm[1] + v.arm_wide / 2 + .11, v.width / 2 - .20)


@drawn("body", limits=MOST["body"])
def small_rear(m, v):
    """The frame, the round bonnet over the engine, the low box on the right, the bumper that runs round the back, guards over the wheels."""
    q, W, (hx, hy, hz) = small_fit(v), v.width, v.arm
    s = v.arm_wide / 2 + .052 + .020
    yl, yr = hy + s, hy - s
    w = W / 2
    frame(m, v, q([(-2.30, .36), (-2.36, .60), (-2.36, .80), (-2.24, 1.10)]) + [(hx - .11, hz + .11), (hx + .13, hz + .12)] + q([(-1.55, .92), (-1.10, .66), (.10, .60), (.44, .62), (.44, .40), (.20, .30), (-2.10, .30)]),
          [.05, .1, .1, .08, .07, .07, .2, .2, .2, .05, .08, .08, .1], belly=(q.x(.40), q.x(-2.25), q.z(.29), q.z(.46)), t=.020, tubes=((q.x(-2.20), q.z(.90), .035),),
          right=(q([(-2.36, .82), (-2.36, .92), (-2.24, 1.10)]) + [(hx - .11, hz + .11), (hx + .13, hz + .12)] + q([(-1.55, .92), (-1.10, .66), (-.47, .62), (-.47, .30), (-1.40, .30), (-1.50, .82)]), [.02, .05, .08, .07, .07, .2, .2, .05, .05, .08, .10]))
    # ---- the bonnet: its side view, drawn in at the top and round at the back
    top = smooth(q(SMALL_TOP), [.01, .05, .3, .6, .4, .25, .10, .04, .01], .045)
    sec = smooth([(yl + .002, q.z(.60)), (w - .015, q.z(.60)), (w - .020, q.z(1.02)), (w - .050, q.z(1.20)), (w - .150, q.z(1.40)), (yl + .002, q.z(1.40))], [.004, .01, .12, .16, .14, .004], .03)
    plan = smooth([(q.x(-1.10), yl), (q.x(-2.36), yl), (q.x(-2.52), yl + .10), (q.x(-2.52), w - .20), (q.x(-2.38), w - .02), (q.x(-1.10), w)], [.004, .05, .10, .16, .16, .004], .045)
    _box(m, "BONNET", "body", [(top, SIDE, -2, 2, 0), (sec, FRONT, -4, 0, 0), (plan, TOP, 0, 2, 0)], .030)
    # ---- the box on the right beside the boom: tank and valves
    low = smooth(q([(-.62, .62), (-.60, .92), (-.70, 1.16), (-.92, 1.27), (-1.55, 1.30), (-2.136, 1.27), (-2.361, 1.18), (-2.459, 1.04), (-2.500, .95), (-2.500, .80), (-1.40, .80), (-1.28, .62)]), [.03, .15, .14, .14, .5, .4, .2, .1, .04, .02, .10, .04], .045)
    sec = smooth([(yr - .002, q.z(.55)), (yr - .002, q.z(1.38)), (-w + .13, q.z(1.38)), (-w + .024, q.z(1.13)), (-w + .012, q.z(.55))], [.004, .004, .12, .22, .01], .03)
    _box(m, "SIDE BOX", "body", [(low, SIDE, -2, 2, 0), (sec, FRONT, -4, 0, 0)], .028)
    # ---- the bumper: a shelf with the lamps in it, above the rear wheels and round the back
    shelf = smooth(q([(-1.27, .84), (-1.45, .93), (-1.62, .955), (-2.14, .992), (-2.525, 1.004), (-2.522, .83), (-2.45, .79), (-1.95, .835), (-1.62, .80), (-1.38, .70)]), [.02, .10, .2, .5, .03, .04, .05, .3, .2, .05], .032)
    plan = smooth([(q.x(-1.2), -w + .004), (q.x(-1.2), w - .004), (q.x(-2.36), w - .004), (q.x(-2.524), w - .17), (q.x(-2.524), -w + .17), (q.x(-2.36), -w + .004)], [.004, .004, .12, .12, .12, .12], .045)
    _box(m, "BUMPER", "body", [(shelf, SIDE, -2, 2, .012), (plan, TOP, 0, 2, 0)], .014, holes=[([(q.x(-1.0), yr - .001), (q.x(-1.0), yl + .001), (hx - .16, yl + .001), (hx - .16, yr - .001)], TOP, -1, 3)])
    # ---- the counterweight under it
    back = smooth(q([(-2.33, .81), (-2.455, .81), (-2.47, .70), (-2.44, .52), (-2.36, .47), (-2.31, .30), (-2.20, .30), (-2.20, .81)]), [.01, .02, .06, .05, .05, .04, .01, .01], .012)
    _box(m, "COUNTERWEIGHT", "body", [(back, SIDE, -min(v.clear + .08, w - .12), min(v.clear + .08, w - .12), .020)], .02)
    if m.near:
        tow(m, v, (q.z(.44), q.z(.56)), .06, .014)
        # ---- the seam of the bonnet that opens, its grille behind, handle and lock
        z = q.z(1.05)
        m.add(vents((q.x(-2.462), (yl + w) / 2 - .02, z), (-1, 0, .10), (0, 1, 0), .42 * w, .10, 5))
    # ---- the sills between the wheels
    sill = q([(-.50, .322), (-.545, .268), (-1.45, .268), (-1.45, .322)])
    m.add(slab("SILL", "body", soft(sill, .012), SIDE, yl - .006, w - .10, .008), slab("SILL", "body", soft(sill, .012), SIDE, -w + .10, yr + .006, .008))
    side_ = smooth(q([(-1.02, .33), (-1.262, 1.00), (-1.45, .955), (-1.40, .72), (-1.30, .33)]), [.02, .02, .05, .15, .03], .032)
    _box(m, "FLANK", "body", [(side_, SIDE, yl - .004, w - .010, .016)], .016)
    fender(m, 0, v.tyre_r, 60, 170, w - v.tyre_w - .02, w - .004, .055, stays=((112, [(q.x(-.17), yl - .012, q.z(.52)), (q.x(-.17), yl - .012, q.z(.835))]),))
    fender(m, 0, v.tyre_r, 60, 170, -w + v.tyre_w + .02, -w + .004, .055, stays=((158, [(q.x(-.50), yr - .012, q.z(.56)), (q.x(-.50), yr - .03, q.z(.58))]),))
    axles(m, v)
    fronts(m, v, (q.x(.08), w - .10, q.z(1.37)), (q.x(.30), yl - .01, q.z(.56)), (q.x(-.62), yr + .01, q.z(.50)))
    tail_lamps(m, (q.x(-2.516), w - .30, q.z(.905)), w=.19, h=.075)
    if m.near:
        badge(m, (q.x(-2.52), 0, q.z(.93)), (-1, 0, 0), .05)
        names(m, "FR 18.40", (q.x(-1.72), w - .02, q.z(1.10)), .10)


def tail_box(m, v, o, r, yl, yr, slot, floor, end, corner=.10, mat="body", rnd=.03):
    """The rear of the frame round the boom's pin: a tower as wide as ``yl`` … ``yr`` with round corners, open in the middle for the boom (``slot`` to each side of it, down to
    ``floor``, back to x = ``end``)."""
    x0, x1 = min(q[0] for q in o), max(q[0] for q in o)
    plan = smooth([(x1 + .01, yr), (x1 + .01, yl), (x0, yl), (x0, yr)][::-1], [corner, corner, .002, .002], .025)
    y = v.arm[1]
    hole = ([(end, y - slot), (x1 + .5, y - slot), (x1 + .5, y + slot), (end, y + slot)], TOP, floor, 9)
    a, b, up = min(bays(v, 1.10 if v.look.startswith("tele_h") else 1.0))       # open below for the rear axle
    bay = ([(a, -.5), (b, -.5), (b, up - .04), (b - .04, up), (a + .04, up), (a, up - .04)], SIDE, -3, 3)
    _box(m, "TAIL", mat, [(smooth(o, r, .03), SIDE, -3, 3, 0), (plan, TOP, 0, 4, 0)], rnd, holes=[hole, bay] if m.near else [hole])


def pod(m, v, o, r, sec, sr, plan=None, split=None, grille=None, handle=None, name="ENGINE", rnd=.03, mats=("body", "body")):
    """The engine's box beside the boom: its side view ``o``, its section ``sec`` (y, z) and, if given, its plan. ``split`` = [(x, z), …]: above that line it is the hood that opens
    (its own sheet over a gap), under it the tub. ``grille`` = (x, y, z, long, high, slits): slits in its flank."""
    cut = [(smooth(o, r, .042), SIDE, -3, 3, 0), (smooth(sec, sr, .03), FRONT, -9, 3, 0)] + ([(smooth(*plan, .03), TOP, 0, 4, 0)] if plan else [])
    if not split or m.light:
        _box(m, name + " HOOD", mats[0], cut, rnd)
    else:
        a, b = [(x, z + .004) for x, z in split], [(x, z - .004) for x, z in split]
        up = [(split[0][0], 9.0), *a, (split[-1][0], 9.0)]
        lo = [(split[0][0], -1.0), *b, (split[-1][0], -1.0)]
        _box(m, name + " HOOD", mats[0], [*cut, (up, SIDE, -3, 3, 0)], rnd * .8)
        _box(m, name + " TUB", mats[1], [*cut, (lo, SIDE, -3, 3, 0)], rnd * .8)
        if m.near:                                                       # what closes the gap, set back
            k = [(x, z + d) for x, z, d in [(x, z, -.03) for x, z in split] + [(x, z, .03) for x, z in split[::-1]]]
            inner = grown(np.asarray(sec, float), -.022)
            M = prism(cross(np.asarray(k, float)), SIDE, -3, 3) ^ prism(cross(inner), FRONT, -9, 3) ^ prism(cross(grown(np.asarray(o, float), -.03)), SIDE, -3, 3)
            m.add(solid(name + " SEAL", "seal", M, 40))
    if grille and m.near:
        x, y, z, long, high, n = grille
        m.add(vents((x, y, z), (0, 1 if y > 0 else -1, .06), (1, 0, 0), long, high, n))
    if handle and m.near:
        x, y, z = handle
        f = 1 if y > 0 else -1
        m.add(rbox("HOOD HANDLE", "black", (.13, .012, .046), (x, y + f * .004, z), .010, 2 if m.close else 1), rbox("HOOD HANDLE", "blackpaint", (.085, .012, .016), (x, y + f * .012, z + .006), .004, 1))


def weight_bar(m, v, o, r, half, corner=.12, mat="body", rnd=.024, name="COUNTERWEIGHT", holes=()):
    """The cast weight across the back, behind the rear wheels: its side view, ``half`` its width, round corners."""
    x0, x1 = min(q[0] for q in o), max(q[0] for q in o)
    plan = smooth([(x1 + .01, half), (x0, half), (x0, -half), (x1 + .01, -half)], [.002, corner, corner, .002], max(.035, .28 * corner))
    _box(m, name, mat, [(smooth(o, r, .03), SIDE, -3, 3, 0), (plan, TOP, 0, 4, 0)], rnd, holes=holes)


def side_fit(v):
    return Fit(v, 2.39, .40, -2.995, 1.899)


SIDE_HOOD = [(-.47, .30), (-.44, .78), (-.50, 1.00), (-.66, 1.12), (-1.20, 1.165), (-2.10, 1.165), (-2.46, 1.10), (-2.60, .98), (-2.60, .885), (-2.08, .885), (-1.955, .68), (-1.86, .30)]


def side_ys(v):
    """Where the frame's plates end beside the boom: left, right."""
    s = v.arm_wide / 2 + .034 + .020
    return v.arm[1] + s, v.arm[1] - s


def side_spot(v):
    """Where something may stand on the hood beside the boom."""
    return spot(side_fit(v), SIDE_HOOD, -1.98, .195 - v.width / 2, side_ys(v)[1] - .01)


@drawn("body", limits=MOST["body"])
def small_side(m, v):
    """The frame with its round tail, the engine beside the boom on the right, the slanting oil tank behind the door, the weight across the back."""
    q, W, (hx, hy, hz) = side_fit(v), v.width, v.arm
    w, (yl, yr) = W / 2, side_ys(v)
    frame(m, v, q([(.33, .26), (.385, .46), (.34, .64), (.10, .70), (-.55, .70), (-1.50, .80), (-2.02, 1.10), (-2.30, 1.12), (-2.30, .50), (-1.95, .30), (-1.50, .24), (-.70, .24), (-.45, .30), (.05, .27)]),
          [.05, .08, .10, .1, .3, .4, .12, .03, .03, .2, .1, .1, .2, .2], belly=(q.x(.30), q.x(-2.60), q.z(.25), q.z(.46)), t=.020, tubes=((q.x(.33), q.z(.40), .034),), gap=.034)
    tail = q([(-1.955, .64), (-1.967, 1.150), (-2.30, 1.185), (-2.814, 1.226), (-2.950, 1.222), (-2.985, 1.16), (-2.985, .62), (-2.915, .37), (-2.80, .335), (-2.60, .36), (-2.30, .50)])
    tail_box(m, v, tail, [.05, .06, .6, .3, .05, .08, .12, .08, .06, .1, .1], yl + .004, yr - .004, v.arm_wide / 2 + .032, min(q.z(.52), hz + own(v, "bfz", -.5) - 1.8 * own(v, "br", .05)), hx - .20, .11)
    # ---- the engine: a tub under a round hood, over the right rear wheel at its back
    side_ = q(SIDE_HOOD)
    sec = [(yr - .002, q.z(.25)), (yr - .002, q.z(1.20)), (-w + .20, q.z(1.20)), (-w + .055, q.z(1.10)), (-w + .012, q.z(.92)), (-w + .012, q.z(.42)), (-w + .06, q.z(.25))]
    pod(m, v, side_, [.05, .12, .14, .16, .5, .5, .16, .06, .03, .10, .14, .06], sec, [.004, .004, .12, .12, .16, .10, .06], split=q([(-.2, .735), (-1.60, .735), (-1.80, .93), (-2.9, .93)]),
        grille=(q.x(-1.12), -w + .010, q.z(.60), .52, .19, 7), handle=(q.x(-1.15), -w + .012, q.z(.83)))
    if m.near:
        m.add(vents((q.x(-.478), -w + .27, q.z(.93)), (1, 0, .25), (0, 1, 0), .26, .15, 6))
    # ---- the weight behind the wheels with the lamps
    back = q([(-2.835, .42), (-2.84, .80), (-2.90, .845), (-3.000, .835), (-3.005, .56), (-2.955, .42)])
    weight_bar(m, v, back, [.03, .03, .04, .05, .08, .04], w - .10, .10)
    tail_lamps(m, (q.x(-3.003), w - .29, q.z(.755)), w=.21, h=.080)
    # ---- left: the oil tank that slants up behind the door, its cap; the step under the door
    tank = q([(-1.545, .300), (-2.215, 1.075), (-2.255, 1.055), (-2.14, .85), (-1.93, .60), (-1.90, .275), (-1.60, .245)])
    _box(m, "OIL TANK", "plastic", [(smooth(tank, [.04, .03, .04, .15, .15, .06, .05], .035), SIDE, yl + .003, w - .075, .016)], .018)
    if m.near:
        x, z = q.x(-2.205), q.z(1.055)
        F = np.stack([[.76, 0, .65], [-.65, 0, .76], [0, -1.0, 0]], 1)
        m.add(turned("TANK CAP", "black", [(0, .050), (.034, .050), (.040, .044), (.042, .012), (.036, .008), (.036, -.03), (0, -.03)], 28).moved(F, (x, w - .20, z)))
        step = q([(-.80, .240), (-1.50, .240), (-1.50, .222), (-.82, .222)])
        m.add(slab("STEP", "blackpaint", rounded(step, .004, 3), SIDE, w - .30, w - .055, .004), *(rbox("STEP STAY", "blackpaint", (.05, w - .28 - yl, .012), (x, (w - .28 + yl) / 2, q.z(.24) + .001), .003, 1) for x in (q.x(-.95), q.x(-1.35))))
    for x, rr, ww, a, b in ((0, v.tyre_r, v.tyre_w, 34, 146), (-v.wheelbase, v.rear_r, v.rear_w, 58, 168)):
        z = q.z(.62)
        fender(m, x, rr, a, b, w - ww - .015, w - .004, .062, stays=((98, [(x - .06, yl - .012, z), (x - .06, yl + .02, 2 * rr + .035)]),) if x > -.1 else ((70, [(q.x(-2.15), yl - .02, 2 * rr + .02), (q.x(-2.15), yl + .04, 2 * rr + .03)]),))
        if x > -.1:
            fender(m, x, rr, a, b, -w + ww + .015, -w + .004, .062, stays=((98, [(x - .06, yr + .012, z), (x - .06, yr - .02, 2 * rr + .035)]),))
        else:
            fender(m, x, rr, 100, b, -w + ww + .015, -w + .004, .062, stays=((130, [(q.x(-2.55), yr + .02, 2 * rr + .02), (q.x(-2.60), yr - .05, 2 * rr - .02)]),))
    axles(m, v)
    fronts(m, v, (q.x(.10), w - .13, q.z(1.115)), (q.x(.12), yl - .010, q.z(.60)), (q.x(.12), yr + .010, q.z(.60)))
    if m.near:
        badge(m, (q.x(-2.99), hy, q.z(1.00)), (-1, 0, 0), .06)
        tow(m, v, (q.z(.51), q.z(.64)), .07, .016)
        name = f"FR {int(round(v.lifts * 10))}.{int(round(own(v, 'lift', 6) * 10))}"
        names(m, name, (q.x(-2.44), yl, q.z(1.06)), .062, sides=(1,))
        names(m, name, (q.x(-1.55), -w + .05, q.z(1.03)), .095, sides=(-1,))


def side_cabin(v) -> Cabin:
    q = side_fit(v)
    return Cabin(
        line=q([(-.700, .252), (-.560, .60), (-.440, .905), (-.470, .985), (-.550, 1.10), (-.810, 1.780), (-.860, 1.852), (-.940, 1.878), (-1.40, 1.886), (-1.860, 1.876), (-1.905, 1.830), (-1.940, 1.60), (-1.984, 1.055), (-1.740, .64), (-1.514, .252)]),
        r=(.06, .3, .06, .06, .12, .3, .08, .08, .8, .06, .06, .4, .10, .3, .06), y0=side_ys(v)[0] + .014, y1=v.width / 2 - .010, z0=q.z(1.0), lean=.030,
        door=(q([(-.575, 1.090), (-.845, 1.800), (-.905, 1.832), (-1.480, 1.832), (-1.480, .300), (-.755, .300), (-.560, .820), (-.545, .960)]), [.05, .07, .05, .05, .05, .06, .2, .10]),
        glass=((q([(-.655, 1.080), (-.895, 1.745), (-.940, 1.775), (-1.425, 1.775), (-1.425, .960), (-1.070, .945), (-.700, 1.010)]), [.05, .06, .05, .06, .06, .3, .10]),
               (q([(-.635, .700), (-.700, .755), (-.960, .815), (-1.425, .860), (-1.425, .390), (-.790, .390), (-.700, .520)]), [.05, .1, .3, .06, .06, .06, .1])),
        quarter=((q([(-1.545, 1.812), (-1.825, 1.812), (-1.880, 1.690), (-1.930, 1.075), (-1.60, .640), (-1.545, .640)]), [.05, .07, .3, .10, .05, .04]),),
        wind=(q(((-.500, 1.020),))[0], q(((-.800, 1.775),))[0]), rear=(q(((-1.984, 1.18),))[0], q(((-1.932, 1.79),))[0]),
        right=(q([(-.640, 1.242), (-.880, 1.770), (-1.790, 1.790), (-1.850, 1.690), (-1.880, 1.248)]), [.05, .07, .07, .1, .05]),
        roof=(q.x(-.95), q.x(-1.42)), hinge=q.x(-1.515), handle=(q.x(-.72), q.z(.90)), bars=0)


def roof_cap(m, c: Cabin, o, r, rnd=.02, over=.012):
    """The rear half of the roof in the machine's colour, a hand's breadth over the rear window."""
    z = max(q[1] for q in c.line)
    _box(m, "ROOF CAP", "body", [(smooth(o, r, .035), SIDE, c.y0 - over, c.wall(z) + over, .010)], rnd)


@drawn("cab", limits=MOST["cab"])
def side_cab(m, v):
    """A square cab with a large door, a pane behind it down to the sill, the rear of its roof in the machine's colour."""
    q, c = side_fit(v), side_cabin(v)
    cab(m, v, c)
    roof_cap(m, c, q([(-1.500, 1.868), (-1.500, 1.898), (-1.930, 1.898), (-2.010, 1.880), (-2.020, 1.800), (-1.985, 1.785), (-1.930, 1.840), (-1.880, 1.866)]), [.004, .012, .05, .03, .012, .012, .04, .05])
    driver(m, c, (q.x(-.62), q.x(-1.55), q.z(.29)), (q.x(-1.43), q.z(.52)), (q.x(-.95), q.z(1.10)),
           (q([(-.49, .90), (-.56, 1.02), (-.70, 1.07), (-.78, 1.03), (-.75, .94), (-.80, .84), (-.74, .80)]), [.03, .04, .06, .03, .05, .04, .03]), .88)
    x, z, y = q.x(-.70), q.z(1.42), c.wall(q.z(1.42))
    mirror(m, (x + .10, y + .15, z), (-1, -.25, 0), .15, .25, [(x + .05, y - .012, z - .10), (x + .10, y + .08, z - .10), (x + .12, y + .15, z - .06), (x + .12, y + .15, z)])
    if m.near:
        m.add(tube("GRIP", "blackpaint", bent([(q.x(-1.935), y - .004, z + .13), (q.x(-2.02), y + .004, z + .11), (q.x(-2.04), y + .004, z - .13), (q.x(-1.955), y - .004, z - .16)], .04), .012, 12 if m.close else 7))


def side_mounts(v):
    c = side_cabin(v)
    return mounts_of(c.line, c.y0, c.y1, c.lean, c.z0, v.top)


def names(m, text, at, high, sides=BOTH, mat="ink"):
    """Its name on both flanks (or on the one side of ``sides``), laid onto the skin."""
    if m.light:
        return
    from ._lift import signs
    signs(m, [(text, high, (at[0], s * abs(at[1]) if len(sides) > 1 else at[1], at[2]), (0, s, .15), (0, 0, 1), mat) for s in sides])


def fronts(m, v, at, left, right, mirror_=True, size=(.135, .150, .065)):
    """The head lamps on bent arms, the right one with a mirror over it. ``at`` = the left lamp's middle; ``left`` / ``right`` = where the arms stand on the frame."""
    x, y, z = at
    for s, t, at_ in ((1, "L", left), (-1, "R", right)):
        if m.near:
            foot(m, at_)
        lamp(m, f"dipped.{t}", (x, s * y, z), size=size, side_=s)
        m.add(tube("LAMP ARM", "blackpaint", bent([at_, (at_[0], at_[1] + s * .004, at_[2] + .62 * (z - at_[2])), (x - size[2] - .02, s * (y - .03), z - .16), (x - size[2] - .02, s * y, z)], .07, 6) if m.near else [at_, (x - size[2], s * y, z)], .015, 14 if m.close else 8 if m.near else 4))
    if mirror_:
        mirror(m, (x - size[2] - .055, -y - .05, z + .30), (-1, .14, 0), .15, .24, [(x - size[2] - .02, -y, z), (x - size[2] - .02, -y, z + .30), (x - size[2] - .035, -y - .05, z + .30)])


def small_cabin(v) -> Cabin:
    q = small_fit(v)
    y1 = v.width / 2 - .070
    y0 = v.arm[1] + v.arm_wide / 2 + .052 + .020 + .022
    return Cabin(
        line=q([(-.113, 1.499), (-.289, 1.753), (-.378, 1.905), (-.460, 1.940), (-.856, 1.964), (-1.061, 1.957), (-1.250, 1.850), (-1.259, 1.323), (-1.192, .893), (-1.013, .385), (-.837, .327), (-.547, .327), (-.504, .424), (-.440, .610), (-.300, .800), (-.110, .885), (.060, .880), (.075, .905), (-.039, 1.323)]),
        r=(.8, .8, .04, .10, 1.2, .16, .15, 1.8, 1.4, .16, .12, .05, .15, .16, .16, .14, .03, .03, .6), y0=y0, y1=y1, z0=q.z(.90), lean=.045,
        door=(q([(-.165, 1.190), (-.416, 1.851), (-1.050, 1.868), (-1.185, 1.740), (-1.185, 1.226), (-1.110, .776), (-.983, .424), (-.856, .370), (-.580, .370), (-.500, .560), (-.330, .800), (-.110, .925), (-.090, 1.040)]), [.3, .09, .13, .12, .6, .6, .10, .10, .05, .2, .18, .06, .10]),
        glass=((q([(-.205, 1.215), (-.440, 1.788), (-1.030, 1.808), (-1.125, 1.710), (-1.125, 1.262), (-.817, 1.268), (-.500, 1.252)]), [.03, .07, .09, .08, .03, .6, .4]),
               (q([(-.160, 1.050), (-.220, 1.075), (-.920, 1.112), (-.918, .985), (-1.025, .850), (-.958, .640), (-.605, .600), (-.430, .815), (-.165, .960)]), [.03, .05, .04, .05, .06, .05, .06, .18, .04])),
        wind=(q((( -.012, 1.05),))[0], q(((-.350, 1.830),))[0]), rear=(q(((-1.259, 1.42),))[0], q(((-1.254, 1.78),))[0]),
        right=(q([(-.215, 1.330), (-.430, 1.780), (-1.020, 1.800), (-1.140, 1.700), (-1.160, 1.330)]), [.05, .08, .09, .08, .05]),
        roof=(q.x(-.52), q.x(-1.06)), hinge=q.x(-1.205), handle=(q.x(-1.02), q.z(1.00)), bars=5)


@drawn("cab", limits=MOST["cab"])
def small_cab(m, v):
    """The smallest one's cab: black, its lower pane cut round the front wheel, a grab rail behind."""
    q, c = small_fit(v), small_cabin(v)
    cab(m, v, c)
    driver(m, c, (q.x(-.52), q.x(-1.10), q.z(.40)), (q.x(-.88), q.z(.62)), (q.x(-.47), q.z(1.20)),
           (q([(-.06, .92), (-.10, 1.06), (-.24, 1.13), (-.33, 1.09), (-.30, 1.0), (-.34, .90), (-.30, .87)]), [.03, .04, .06, .03, .05, .04, .03]), .84, feet=.02 + .38 * max(1.56 - v.width, 0.0))
    yy = c.wall(q.z(1.4))
    mirror(m, (q.x(-.08), yy + .16, q.z(1.42)), (-1, -.25, 0), .13, .24, [(q.x(-.12), yy - .012, q.z(1.30)), (q.x(-.06), yy + .10, q.z(1.30)), (q.x(-.05), yy + .16, q.z(1.34)), (q.x(-.05), yy + .16, q.z(1.42))])
    if m.near:
        y = c.wall(q.z(1.5)) - .05
        m.add(tube("GRIP", "blackpaint", bent([(q.x(-1.235), y, q.z(1.656)), (q.x(-1.335), y, q.z(1.62)), (q.x(-1.335), y, q.z(1.42)), (q.x(-1.235), y, q.z(1.382))], .05), .014, 12 if m.close else 7))
        visor = q([(-.40, 1.925), (-.130, 1.905), (-.125, 1.893), (-.30, 1.872), (-.40, 1.880)])
        m.add(side("SUN VISOR", "blackpaint", visor, c.y0 + .03, c.wall(q.z(1.9)) - .02, .004))


def mounts_of(line, y0, y1, lean, z0, top):
    """Where small things stand on a cab's roof and sides."""
    xs = [x for x, z in line if z > top - .10]
    a, b = max(xs), min(xs)
    y, w = (y0 + y1) / 2 - lean * (top - z0) / 2, (y1 - y0) / 2 - .10
    return {"roof_front": Mount((a - .07, y, top - .03), (0, 0, 1), w), "roof_rear": Mount((b + .10, y, top - .025), (0, 0, 1), w), "post_l": Mount((a - .02, y1 - lean * (top - .35 - z0) - .004, top - .35), (0, 1, 0), .10),
            "post_rear": Mount((b + .02, y1 - lean * (top - .8 - z0) - .004, top - .8), (0, 1, 0), .10)}


def small_mounts(v):
    c = small_cabin(v)
    return mounts_of(c.line, c.y0, c.y1, c.lean, c.z0, v.top)


BODY = ("look", "steer", "wheelbase", "width", "top", "rear", "nose", "under", "floor", "deck", "seat", "room", "arm", "arm_wide", "tyre_r", "tyre_w", "rear_r", "rear_w", "swing", "clear", "n")
MODULES = (
    Run("tele_four", "Four lugged wheels", None, weight=6, asks=ROWS, wheels=four, wheel="tele_wheel", beam=False, angle={"front": 34.0, "all": 30.0, "rear": 30.0, "bent": 30.0}), Shape("tele_wheel", "Lugged wheel", wheel, asks=("tyre_r", "tyre_w", "look"), budget=(11000, 1700, 110)),
    Drive("tele_diesel", "Diesel", exhaust, weight=5, asks=("exhaust", "n"), gives=("engine",)), Drive("tele_stack", "Diesel, tall exhaust", stack, weight=3, asks=("exhaust", "n"), gives=("engine",)),
    Body("tele_small", "Engine behind or beside the boom, after its size", lambda v: small_side(v) if own(v, "beside", 0) else small_rear(v), asks=(*BODY, "lifts"), budget=MOST["body"]),
    Place("tele_small_cab", "Round or square cab, after its size", lambda v: side_cab(v) if own(v, "beside", 0) else small_cab(v), asks=(*BODY, "doors"), budget=MOST["cab"],
          mounts=lambda v: side_mounts(v) if own(v, "beside", 0) else small_mounts(v), gives=("roof", "door")))
