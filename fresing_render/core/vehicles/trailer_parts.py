"""What semi-trailers are built from (task 0836d1, no Blender): beams, axles, wheels, landing legs, lamps, guards.

``Semi`` collects one trailer's parts. Places along it are counted **from the king pin to the rear** (``d``, metres; what stands ahead of
the pin is negative), as makers' drawings do; ``Semi.x(d)`` = the vehicle's own x (the first axle at x = 0). What stands on both sides is
written for the left one: ``both=True``. ``Semi.zone`` = the paint's part of what is added next (0 frame, 1 body, 2 hatched rear).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import contour, wheels
from .kit import *  # noqa: F401,F403
from . import kit
from .kit import Axle, Door, Model, Part, m3
from .parts import facing, lamp_over, mirrored, number_plate, opened, round_lamp, tagged
from .spec import Size

PIN_Z = 1.15                             # the coupling's height, empty: 1,100 – 1,200 mm in the sheets (tasks/0836/REF-d1.md)


@dataclass(frozen=True)
class Tyre:
    r: float                             # outside radius
    w: float
    rim: float                           # the bead's radius
    y: float                             # the middle of the (outer) wheel
    twin: float = 0.0                    # the inner tyre's middle; 0 = a single one


SINGLE = Tyre(.532, .385, .2858, 1.02)                   # 385/65 R 22.5
TWIN = Tyre(.507, .295, .2858, 1.10, .765)               # 295/80 R 22.5, twin
SMALL = Tyre(.389, .235, .2223, 1.115, .85)              # 235/75 R 17.5, twin: low loaders
HEAVY = Tyre(.383, .215, .2223, 1.25, 1.00)              # 215/75 R 17.5: heavy modules


def revolve(name, mat, prof, *a, **kw):
    """``kit.revolve`` with the outside out, whichever way the profile was written. (An open dish – a rim – stays as it is.)"""
    P = np.asarray(list(prof) + ([prof[0]] if kw.get("closed") else []), float)
    r2 = (P[:-1, 0] ** 2 + P[:-1, 0] * P[1:, 0] + P[1:, 0] ** 2) * np.diff(P[:, 1])
    return kit.revolve(name, mat, prof[::-1] if r2.sum() < 0 and name != "RIM" else prof, *a, **kw)


def loft(name, mat, rings, caps=True, angle=40.0, node="body"):
    """A skin over closed rings of equally many points (n, 3), one behind the other."""
    R = np.asarray(rings, float)
    k, n = R.shape[:2]
    V, i = R.reshape(-1, 3), np.arange(n)
    j = (i + 1) % n
    T = [np.concatenate([np.stack([q * n + i, q * n + j, (q + 1) * n + j], 1), np.stack([q * n + i, (q + 1) * n + j, (q + 1) * n + i], 1)]) for q in range(k - 1)]
    if caps:
        c = len(V)
        V = np.concatenate([V, [R[0].mean(0), R[-1].mean(0)]])
        T += [np.stack([np.full(n, c), j, i], 1), np.stack([np.full(n, c + 1), (k - 1) * n + i, (k - 1) * n + j], 1)]
    T = np.concatenate(T)
    if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle, node)


def _wheel(t: Tyre, near: bool, style: str, n: int = 40) -> list:
    """The outer wheel, its middle at the origin, outside +y. ``style``: "steel", "alu", "deep" (a twin's)."""
    if not near:
        b = t.w / 2
        return [revolve("TYRE", "rubber", [(t.rim, -b), (t.r, -b * .85), (t.r, b * .85), (t.rim, b * .9)], 12, angle=50),
                revolve("RIM", "alu" if style == "alu" else "rim", [(t.rim, b * .8), (t.rim * .7, b * (.2 if style == "deep" else .75)), (0, b * (.35 if style == "deep" else .8))], 10, angle=50)]
    k = t.rim / .2858
    out = [wheels.tyre(t.r, t.w, t.rim + .016, n, True, truck=True, block=.010)]
    if style == "alu":
        out += [_scaled(p, k) for p in _alu(t.w)]
    else:
        out += [_scaled(p, k) for p in wheels.steel_truck(.2858, t.w, True, rear=style == "deep")]
    return out


def _scaled(p, k):
    """The same wheel for another rim."""
    if k == 1:
        return p
    N = p.N / [k, 1.0, k]
    return replace(p, V=p.V * [k, 1.0, k], N=N / np.linalg.norm(N, axis=1, keepdims=True))


def _alu(w):
    """A forged wheel: a nearly flat bright face with ten round holes."""
    b, rim = w / 2 * .82, .2858
    out = [revolve("RIM", "alu", [(rim + .016, b), (rim + .004, b + .004), (rim - .014, b - .010), (rim - .030, b - .030), (rim - .034, -b)], 32, angle=45)]
    f = revolve("RIM", "alu", [(rim - .030, b - .030), (rim - .060, b - .040), (rim - .095, b - .022), (.180, b - .012), (.112, b - .012), (.112, b - .034), (.175, b - .034), (rim - .10, b - .046), (rim - .058, b - .064), (rim - .034, b - .052)], 32, closed=True, angle=50)
    M = manifold(f)
    for q in range(10):
        a = 2 * np.pi * (q + .5) / 10
        M = M - prism(cross(circle((rim - .078) * np.cos(a), (rim - .078) * np.sin(a), .026, 10)), SIDE, -.3, .3)
    out.append(solid("RIM", "alu", M, 40))
    out.append(revolve("HUB CAP", "black", [(0, b + .050), (.070, b + .048), (.092, b + .034), (.100, b - .01), (.112, b - .02)], 24))
    out.append(wheels.ring_of(wheels.nut(.030, .026).moved(t=(0, b - .012, 0)), 10, .1475, name="WHEEL NUTS"))
    out.append(revolve("BRAKE DRUM", "castiron", [(.10, b - .07), (.21, b - .07), (.215, b - .075), (.215, -b)], 20))
    return out


def rest(sp: dict, split: bool) -> dict:
    """The choices the shape is made with: in parts (``split``) everything stands at rest, ``Kind.pose`` says how far each part goes."""
    return {**sp, **{n: v for n, v in (("legs", "down"), ("tip", "down"), ("ramps", "up")) if n in sp}} if split else sp


class Semi:
    def __init__(self, first: float, near: bool, frame: str = "chassis"):
        self.first, self.near, self.frame = first, near, frame
        self.m, self.zone = Model([]), 0

    def x(self, d: float) -> float:
        return self.first - d

    # -- adding
    def add(self, *parts, both=False, zone=None):
        for p in parts:
            for q in p if isinstance(p, list) else [p]:
                q.zone = self.zone if zone is None else zone
                self.m.parts.append(q)
                if both:
                    self.m.parts.append(q.mirrored(node=q.node[:-1] + "r") if q.node == "door_rl" else q.mirrored())

    def box(self, name, mat, d, y, z, r=.006, seg=1, both=False, node="body", zone=None):
        """A box from ``d[0]`` to ``d[1]``, ``y[0]`` … and ``z[0]`` …"""
        s = (abs(d[1] - d[0]), abs(y[1] - y[0]), abs(z[1] - z[0]))
        seg = 0 if r < .0065 else seg                                                    # an edge nobody sees costs 96 triangles
        self.add(rbox(name, mat, s, (self.x((d[0] + d[1]) / 2), (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), r, seg, node), both=both, zone=zone)

    def tube(self, name, mat, pts, r, n=8, both=False, node="body", **kw):
        """A bar along points (d, y, z)."""
        self.add(tube(name, mat, [(self.x(d), y, z) for d, y, z in pts], r, n, node, **kw), both=both)

    def side_plate(self, name, mat, pts, y, both=True, node="body", bevel=0.0, holes=()):
        """A plate seen from the side: its outline (d, z), from ``y[0]`` to ``y[1]``."""
        f = lambda o: [(self.x(d), z) for d, z in o]                                    # noqa: E731
        self.add(plate(name, mat, f(pts), SIDE, y[0], y[1], bevel, node, [f(h) for h in holes]), both=both)

    def lamp(self, name, lamp, kind, size, at, aim, r=.006, mat="lens_red", both=False, node="body", **kw):
        """A small box whose skin is a lamp's glass; ``at`` = (d, y, z)."""
        p = tagged(rbox(name, mat, size, (self.x(at[0]), at[1], at[2]), r, 1, node), lamp, "face")
        self._lamp([p], lamp_over(lamp, kind, [p], aim, **kw), both)

    def round(self, name, lamp, kind, r, at, look, mat, both=False, **kw):
        """A round lamp standing on a face, looking along x."""
        c = (self.x(at[0]), at[1], at[2])
        prof = [(0, .030), (r * .6, .027), (r * .92, .018), (r, .006), (r, 0)]
        p = facing(revolve(name, mat, [(a, look * b) for a, b in prof], 20 if self.near else 8, "x", 50), look).moved(t=c)
        q = [tagged(p, lamp, "face")]
        if self.near:
            q.append(revolve(name + " RING", "black", [(r, .0), (r + .012, .0), (r + .012, .012), (r, .014)], 20, "x", 40).moved(t=c))
        self._lamp(q, round_lamp(lamp, kind, (c[0] + look * .03, c[1], c[2]), r, look, **kw), both)

    def _lamp(self, parts, lamp, both):
        self.add(parts, both=both)
        self.m.lamps.append(lamp)
        if both:
            self.m.lamps.append(mirrored(lamp))

    # -- the frame
    def girder(self, top, bottom, y=.60, flange=.14, t=.016, both=True, mat=None):
        """A welded I-beam along the trailer: its web between the lines ``top`` and ``bottom`` [(d, z)], a flange on each."""
        mat = mat or self.frame
        self.side_plate("GIRDER WEB", mat, list(top) + list(bottom)[::-1], (y - .006, y + .006), both)
        sec = [(-t / 2, -flange / 2), (t / 2, -flange / 2), (t / 2, flange / 2), (-t / 2, flange / 2)]
        for line in (top, bottom):
            self.add(bar("GIRDER FLANGE", mat, [(self.x(d), y, z) for d, z in line], sec, (0, 0, 1.0)), both=both)

    def bearers(self, d0, d1, z, w=2.40, step=.55, h=.09, mat=None):
        for d in np.arange(d0, d1 + .01, step if self.near else step * 3):
            self.box("CROSS BEARER", mat or self.frame, (d - .025, d + .025), (-w / 2, w / 2), (z - h, z), .003)

    def chassis(self, front, rear, floor, w=2.55, pin=PIN_Z, neck_end=1.75, deep=.44, rail="alu", rail_h=.15, floor_mat="wood", y=.60, tail=.26, bearer=.55):
        """Two welded beams with a low neck over the truck, bearers, the floor (its top at ``floor``) and a rail round it."""
        t = floor - .030
        a, b = -front + .04, rear - .04
        self.girder([(a, t), (b, t)], [(a, pin + .014), (neck_end, pin + .014), (neck_end + .95, t - deep), (rear - 1.3, t - deep), (b, t - tail)], y)
        self.bearers(neck_end + .5, b - .2, t - .012, 2.40, bearer, .085)
        self.box("FLOOR", floor_mat, (a, b), (-w / 2 + .05, w / 2 - .05), (t, floor), .002, 0)
        self.box("SIDE RAIL", rail, (a, b), (w / 2 - .055, w / 2), (floor + .012 - rail_h, floor + .012), .012, both=True)
        self.box("END RAIL", rail, (a - .035, a + .02), (-w / 2 + .056, w / 2 - .056), (floor - rail_h * .7, floor + .011), .010)
        self.king_pin(pin, -front + .12, 1.0)

    def king_pin(self, z=PIN_Z, front=-1.0, back=.75):
        """The rubbing plate over the fifth wheel, and the pin."""
        self.box("SKID PLATE", self.frame, (front, back), (-.60, .60), (z, z + .012), .003)
        self.add(revolve("KING PIN", "steel", [(0, -.085), (.045, -.085), (.045, -.062), (.0365, -.058), (.0365, -.028), (.045, -.024), (.045, .0)], 16, "z").moved(t=(self.x(0), 0, z)))

    def legs(self, d=2.45, top=1.05, y=.72, up=False, style="square", beam=.55, low=None):
        """Landing legs with foot plates; the inner tube is the part that slides (``legs``). ``beam`` = the middle of the beams they are braced to, ``low`` =
        what the shaft between them passes under (the lower edge of a beam in the middle)."""
        s, foot = .062 if style == "square" else .055, .42 if up else 0.0
        self.box("LEG", self.frame, (d - s, d + s), (y - s, y + s), (.46, top), .010, both=True)
        self.box("LEG HEAD", self.frame, (d - s - .03, d + s + .03), (y - s - .02, y + s + .012), (top - .30, top - .02), .008, both=True)
        rest = []
        for y0 in (y, -y):
            rest.append(rbox("LEG INNER", "steel", (.092, .092, .62), (self.x(d), y0, .38), .006, 1, "legs"))
            if style == "square":
                rest += [rbox("LEG FOOT", "chassis", (.30, .26, .016), (self.x(d), y0, .012), .004, 1, "legs"), rbox("LEG FOOT", "chassis", (.13, .15, .07), (self.x(d), y0, .055), .012, 1, "legs")]
            else:
                rest.append(revolve("LEG WHEEL", "chassis", [(0, -.07), (.15, -.07), (.15, .07), (0, .07)], 20, node="legs").moved(t=(self.x(d), y0, .15)))
        self.m.doors["legs"] = Door((self.x(d), 0.0, .38), "slide", (0.0, 0.0, .42))
        self.add(opened(rest, self.m.doors, {"legs": 1.0}) if foot else rest)
        shaft = top - .14 if low is None else min(top - .14, low - .04)
        self.tube("LEG SHAFT", self.frame, [(d, -y, shaft), (d, y, shaft)], .018, 6)
        for s_ in (-1, 1):                                                              # braces to the frame
            self.tube("LEG BRACE", self.frame, [(d, s_ * y, .62), (d + .38, s_ * max(.30, min(.55, beam)), top)], .022, 6)
            if low is None:
                self.tube("LEG BRACE", self.frame, [(d, -s_ * y, .62), (d, s_ * y * .1, top)], .018, 6)
            else:                                                                       # (a beam in the middle: up to its side)
                self.tube("LEG BRACE", self.frame, [(d, s_ * y, .62), (d, s_ * (beam + .02), top)], .018, 6)
        self.box("LEG GEARBOX", self.frame, (d - .07, d + .07), (-y - .15, -y - .06), (top - .24, top - .04), .012)
        self.tube("LEG CRANK", "steel", [(d, -y - .14, top - .14), (d, -1.13, top - .14), (d + .04, -1.15, top - .14), (d + .32, -1.15, top - .16), (d + .34, -1.19, top - .16)], .011, 6)

    # -- axles and wheels
    def axles(self, places, t: Tyre, style="steel", hang=1.02, steered=(), beam_y=None, gear=True):
        """An axle at every place (d): tube, trailing arms, air bags, brake cylinders, wheels, each wheel a part that turns. ``gear`` False: only
        a short axle through each pair of wheels (a swinging axle's own arm is drawn by who asks)."""
        near, one = self.near, _wheel(t, self.near, style, 40 if len(places) < 4 else 28)
        inner = [revolve("TYRE", "rubber", [(t.rim, -t.w * .45), (t.r * .97, -t.w * .45), (t.r, -t.w * .3), (t.r, t.w * .3), (t.r * .97, t.w * .45), (t.rim, t.w * .45)], (32 if len(places) < 4 else 24) if near else 8, angle=40)] if t.twin else []
        by = beam_y or t.y - t.w / 2 - (.36 if t.twin == 0 else .30)
        by = min(by, t.twin - t.w / 2 - .12) if t.twin else by
        for i, d in enumerate(places):
            n = f"wheel_{i + 1}"
            for s, node in ((1, n + "l"), (-1, n + "r")):
                got = [p.moved(t=(self.x(d), t.y, t.r - .012)) for p in one] + [p.moved(t=(self.x(d), t.twin, t.r - .012)) for p in inner]
                self.add([p.moved(node=node) if s > 0 else p.mirrored(node=node) for p in got], zone=0)
            z = t.r - .012
            self.m.axles.append(Axle(self.x(d), t.y, z, t.w, {"L": n + "l", "R": n + "r"}, steered=i in steered, twin=bool(t.twin)))
            if not gear:
                self.tube("AXLE", "castiron", [(d, t.twin - t.w / 2, z), (d, t.y - .1, z)], .055, 10, both=True)
                continue
            self.tube("AXLE", "castiron", [(d, -t.y + .1, z), (d, t.y - .1, z)], .063, 12 if near else 6)
            if near:
                h = hang - z
                self.add(bar("TRAILING ARM", self.frame, [(self.x(d + q), by, z + dz) for q, dz in ((-.50, .55 * h), (-.25, .30 * h), (0, .10), (.22, .08), (.40, .12))],
                             [(-.022, -.045), (.022, -.045), (.022, .045), (-.022, .045)], (0, 0, 1.0)), both=True)
                self.side_plate("AXLE HANGER", self.frame, [(d - .60, hang), (d - .40, hang), (d - .45, z + .42 * h), (d - .55, z + .42 * h)], (by - .06, by + .06))
                k = max(.05, (hang - z - .17) / .30)                                       # an air bag from the arm to the frame
                self.add(revolve("AIR SPRING", "rubber", [(0, .30 * k), (.12, .30 * k), (.145, .24 * k), (.135, .16 * k), (.15, .09 * k), (.12, .02), (.08, 0), (0, 0)], 18, "z").moved(t=(self.x(d + .38), by, z + .16)), both=True)
                self.tube("BRAKE CYLINDER", self.frame, [(d + .10, .36, z + .10), (d + .30, .36, z + .13)], .075, 12, both=True)
                self.tube("SHOCK", self.frame, [(d + .05, by - .10, z), (d - .22, by - .10, hang)], .028, 8, both=True)

    def guards(self, places, t: Tyre, style="each", top=1.10, gap=.075):
        """Mudguards of black plastic: "each" = an arc over every wheel, "wide" = flat covers with a rounded front and rear, "none"."""
        z, r = t.r - .012, t.r + gap
        w = t.w if not t.twin else t.y - t.twin + t.w
        y = t.y if not t.twin else (t.y + t.twin) / 2
        sec = [(0, -w / 2), (.006, -w / 2), (.006, w / 2), (.0, w / 2 + .012), (-.030, w / 2 + .012), (-.030, w / 2 + .004), (0, w / 2 - .002)]

        def arc(d, a0, a1, n):
            a = np.radians(np.linspace(a0, a1, n if self.near else 5))
            P = np.stack([self.x(d) + r * np.cos(a), np.full(len(a), y), np.minimum(z + r * np.sin(a), top)], 1)
            self.add(bar("MUDGUARD", "black", P, sec, np.stack([np.cos(a), 0 * a, np.sin(a)], 1), angle=30), both=True)
        if style == "each":
            for d in places:
                arc(d, 28, 152, 13)
        elif style == "wide":
            arc(places[0], 12, 88, 8)
            arc(places[-1], 92, 168, 8)
            self.box("MUDGUARD", "black", (places[0], places[-1]), (y - w / 2, y + w / 2 + .01), (min(z + r, top) - .004, min(z + r, top) + .004), .002, both=True)
        self.box("MUD FLAP", "black", (places[-1] + t.r + .09, places[-1] + t.r + .10), (y - w / 2, y + w / 2), (.16, .72), .003, both=True)

    # -- what stands along the sides
    def side_guard(self, d0, d1, style="rails", z=(.42, .95), y=1.215):
        """Between the legs and the wheels: "rails" = two or three light bars on posts, "panel" = a smooth skirt, "mesh" = one deep bar."""
        if style == "panel":
            o = [(d0 + .22, z[0]), (d1, z[0]), (d1, 1.12), (d0, 1.12), (d0, z[0] + .30)]
            self.side_plate("SIDE SKIRT", "body", rounded(o, [.10, .03, .01, .01, .14], 5), (y + .012, y + .032), bevel=.004)
            for q in np.linspace(d0, d1, 5)[1:-1]:
                self.box("SKIRT JOINT", "black", (q - .003, q + .003), (y + .026, y + .034), (z[0] + .01, 1.11), 0, 0, both=True)
        else:
            for q in np.linspace(z[0] + .05, z[1] - .05, 3 if style == "three" else 2):
                self.box("SIDE GUARD", "alu", (d0, d1), (y - .012, y + .018), (q - .05, q + .05), .008, both=True)
        for q in np.linspace(d0 + .18, d1 - .18, max(2, round((d1 - d0) / 1.3))):
            self.box("GUARD POST", self.frame, (q - .025, q + .025), (y - .05, y - .012), (z[0] + .02, 1.12), .004, both=True)

    def markers(self, places, z=.98, y=1.262, size=(.11, .016, .040)):
        """Amber side markers (at most 3 m apart, the last within 1 m of the rear: R48 6.18). A place = d, or (d, z)."""
        high = z
        for k, d in enumerate(places):
            d, z = d if isinstance(d, tuple) else (d, high)
            self.lamp("SIDE MARKER", f"side_{k + 1}.L", "side_marker", size, (d, y, z), (0, 1, 0), .005, "reflex_amber", both=True)

    def tape(self, d0, d1, z, y, rear=None, top=None):
        """Contour tape along the sides; ``rear`` = (d, half width, z), or with the height of its upper edge as a fourth number: all round. ``top`` = the
        upper edge of the sides' corners; None = a line only (open and low trailers)."""
        n = 0
        for d, u, dx, dz in contour.side(d0, d1, z, top or 0.0, "contour" if top else "line"):
            self.lamp("CONTOUR TAPE", f"tape_side{n or ''}.L", "tape_white", (dx, .002, dz), (d, y, u), (0, 1, 0), 0, "lens_white", both=True)
            n += 1
        for v, u, dy, dz in contour.rear(rear[1] - .03, rear[2], rear[3] if len(rear) > 3 else 0.0, "contour" if len(rear) > 3 else "line", .03) if rear else ():
            self.lamp("CONTOUR TAPE", f"tape_rear{n}.L", "tape_red", (.002, dy, dz), (rear[0], v, u), (-1, 0, 0), 0, "lens_red", both=True)
            n += 1

    def front_lamps(self, d, z=1.42, y=1.14, high=None):
        self.lamp("FRONT MARKER", "position.L", "front_position", (.02, .09, .045), (d - .006, y, z), (1, 0, 0), .008, "lens_white", both=True)
        # (above the 0.90 m of R48 6.16.4.2: ahead of the king pin nothing hangs lower; the rule then allows up to 1.50 m)
        self.lamp("FRONT MARKER", "reflex_front.L", "reflector_white", (.008, .055, .045), (d - .003, y - .085, z), (1, 0, 0), .002, "lens_white", both=True)
        if high:
            self.lamp("END MARKER", "outline_front.L", "outline_front", (.02, .09, .04), (d - .006, y, high), (1, 0, 0), .008, "lens_white", both=True)

    def tool_box(self, d0, d1, y=(.72, 1.22), z=(.48, 1.02), mat="black", side=1):
        self.box("TOOL BOX", mat, (d0, d1), (side * y[0], side * y[1]), z, .022, 2)
        self.box("TOOL BOX LID", mat, (d0 + .03, d1 - .03), (side * (y[1] - .005), side * (y[1] + .012)), (z[0] + .03, z[1] - .03), .010, 1)
        for q in (.25, .75):
            self.box("TOOL BOX CATCH", "steel", (d0 + (d1 - d0) * q - .025, d0 + (d1 - d0) * q + .025), (side * (y[1] + .01), side * (y[1] + .026)), (z[1] - .13, z[1] - .06), .004)

    def pallet_box(self, d0, d1, z=(.42, 1.05)):
        """A rack for empty pallets across the frame, with its flap."""
        self.box("PALLET BOX", "alu", (d0, d1), (-1.17, 1.17), z, .012, 1)
        self.box("PALLET BOX FLAP", "alu", (d0 + .04, d1 - .04), (1.165, 1.185), (z[0] + .04, z[1] - .04), .006, 1, both=True)
        for q in np.arange(z[0] + .12, z[1] - .08, .10):
            self.box("PALLET BOX RIB", "alu", (d0 + .08, d1 - .08), (1.18, 1.19), (q - .008, q + .008), 0, 0, both=True)

    def spare_wheel(self, d, t: Tyre, z=.74):
        """Lying in its basket under the frame."""
        q = _wheel(replace(t, twin=0), self.near, "steel")
        R = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])
        self.add([replace(p.moved(R, (self.x(d), 0, z)), node="body", name="SPARE " + p.name) for p in q])
        for s in (-.30, .30):
            self.tube("SPARE CARRIER", self.frame, [(d + s, -.62, 1.02), (d + s, -.55, z - .20), (d + s, .55, z - .20), (d + s, .62, 1.02)], .016, 6)

    def tanks(self, d, y=.0, n=2):
        for q in range(n):
            self.tube("AIR TANK", self.frame, [(d, y - .42 + .0, .84 - .0), (d, y + .42, .84)] if q == 0 else [(d + .34, y - .42, .84), (d + .34, y + .42, .84)], .125, 14)

    def chocks(self, d, y=1.17, z=.62):
        for q in (0, .17):
            self.side_plate("WHEEL CHOCK", "reflex_amber", [(d + q, z), (d + q + .13, z), (d + q + .13, z + .20)], (y - .10, y), both=False)

    def head(self, d, z=1.35):
        """The connections on the front: two hose heads, two sockets."""
        self.box("CONNECTION PLATE", self.frame, (d - .035, d), (-.42, .42), (z - .07, z + .07), .008)
        for y, mat in ((-.32, "red_hose"), (.32, "yellow_hose")):
            self.add(revolve("HOSE HEAD", mat, [(0, .06), (.035, .055), (.04, .0)], 12, "x").moved(t=(self.x(d - .035), y, z)))
        for y in (-.12, .12):
            self.add(revolve("SOCKET", "black", [(0, .05), (.036, .05), (.04, .0)], 12, "x").moved(t=(self.x(d - .035), y, z)))

    # -- the rear
    def rear(self, d, z=.56, style="strip", w=2.42, h=.14, arms=.45, plate_y=0.0, mat=None, triangles=True, arm_top=1.05):
        """The bumper beam that keeps cars out, with all lamps, the plate and the triangles in it. ``style`` = "strip" (one long lamp a side, a light
        guide round it), "round" (round lamps), "old" (a block of chambers), "small" (short blocks for low decks)."""
        mat, f = mat or self.frame, d + .0                                                # f = its outside face
        self.box("UNDERRUN BAR", mat, (f - .09, f), (-w / 2, w / 2), (z - h / 2, z + h / 2), .014)
        if arms:
            self.side_plate("UNDERRUN ARM", mat, [(f - .09, z - h / 2), (f - .02, z - h / 2), (f - .10, arm_top), (f - .34, arm_top)], (arms - .035, arms + .035))
        L = lambda nm, lamp, kind, size, y, zz, m_, **kw: self.lamp(nm, lamp + ".L", kind, size, (f + size[0] / 2 - .004, y, zz), (-1, 0, 0), .008, m_, both=True, **kw)      # noqa: E731
        y1 = w / 2 - .04
        low = style == "small" and y1 < .72                                               # a narrow one: the plate goes below the lamps (task 0884i)
        if style == "strip":
            self.box("REAR LAMP", "black", (f - .01, f + .016), (y1 - .60, y1), (z - .062, z + .062), .012, both=True)
            L("REAR LAMP", "tail", "tail", (.034, .56, .020), y1 - .30, z + .042, "lens_red")
            L("REAR LAMP", "turn_rear", "indicator", (.030, .15, .060), y1 - .10, z - .012, "lens_amber", function="left")
            L("REAR LAMP", "stop", "stop", (.030, .20, .060), y1 - .295, z - .012, "lens_red")
            L("REAR LAMP", "reverse", "reversing", (.030, .08, .060), y1 - .455, z - .012, "lens_white")
            L("REAR LAMP", "rear_fog", "rear_fog", (.030, .07, .060), y1 - .545, z - .012, "lens_red")
        elif style == "round":
            for y, lamp, kind, m_, fn in ((y1 - .08, "turn_rear", "indicator", "lens_amber", "left"), (y1 - .24, "tail", "tail", "lens_red", ""), (y1 - .40, "stop", "stop", "lens_red", ""), (y1 - .56, "reverse", "reversing", "lens_white", "")):
                self.round("REAR LAMP", lamp + ".L", kind, .060, (f, y, z), -1, m_, both=True, function=fn)
            L("REAR LAMP", "rear_fog", "rear_fog", (.03, .10, .06), y1 - .72, z, "lens_red")
        elif style == "old":
            self.box("REAR LAMP", "black", (f - .01, f + .040), (y1 - .44, y1), (z - .075, z + .075), .014, both=True)
            for y, lamp, kind, m_, fn, ww in ((y1 - .065, "turn_rear", "indicator", "lens_amber", "left", .105), (y1 - .175, "tail", "tail", "lens_red", "", .105), (y1 - .285, "stop", "stop", "lens_red", "", .105), (y1 - .38, "reverse", "reversing", "lens_white", "", .075)):
                self.lamp("REAR LAMP", lamp + ".L", kind, (.03, ww, .13), (f + .044, y, z), (-1, 0, 0), .010, m_, both=True, function=fn)
            L("REAR LAMP", "rear_fog", "rear_fog", (.05, .10, .08), y1 - .55, z, "lens_red")
        else:
            for y, lamp, kind, m_, fn, ww in ((y1 - .06, "turn_rear", "indicator", "lens_amber", "left", .10), (y1 - .17, "stop", "stop", "lens_red", "", .10), (y1 - .28, "tail", "tail", "lens_red", "", .10), (y1 - .37, "reverse", "reversing", "lens_white", "", .06), (y1 - .44, "rear_fog", "rear_fog", "lens_red", "", .06)):
                L("REAR LAMP", lamp, kind, (.03, ww, .075), y, z, m_, function=fn)
        if triangles:                                                                     # every trailer: two red triangles, a point up
            q, zz = .075, z - h / 2 - .085 if style != "small" else z - h / 2 - .07
            for s, tail in ((1, "L"), (-1, "R")):
                y = s * (y1 - (.05 if low else .16))
                if z < .25:                                                               # a bar close to the road: beside the lamps, nothing hangs below
                    y, zz = s * (y1 - .57), z - .005
                p = tagged(plate("REAR TRIANGLE", "lens_red", [(y - q, zz - .06), (y + q, zz - .06), (y, zz + .07)], FRONT, self.x(f + .006), self.x(f - .006), node="body"), f"reflex.{tail}", "face")
                self._lamp([p], lamp_over(f"reflex.{tail}", "reflector_red", [p], (-1, 0, 0)), False)
                if z >= .25:
                    self.box("TRIANGLE HOLDER", mat, (f - .012, f - .004), (y - .07, y + .07), (zz - .03, z), .002)
        if low:
            z -= h / 2 + .060
            self.box("PLATE HOLDER", "black", (f - .012, f + .001), (plate_y - .265, plate_y + .265), (z - .06, z + .07), .003)
        P = np.array([self.x(f + (.002 if style != "small" else .004)), plate_y, z])
        self.add(number_plate(P, np.array([-1.0, 0, 0])))
        self.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .010), (f + .035, plate_y, z + .068), (0, 0, -1), .002, "white_lamp")
        self.box("PLATE LAMP HOOD", "black", (f - .03, f + .05), (plate_y - .08, plate_y + .08), (z + min(.069, h / 2 - .002), z + .088), .004)

    def rubber_arms(self, d, z=1.10, y=1.20):
        """The bendable outline lamps at the rear corners."""
        self.tube("LAMP ARM", "black", [(d - .02, y - .02, z), (d - .01, y + .05, z - .03), (d, y + .085, z - .10)], .014, 8, both=True)
        self.lamp("ARM LAMP", "outline_rear.L", "outline_rear", (.03, .045, .06), (d + .005, y + .085, z - .13), (-1, 0, 0), .010, "lens_red", both=True)

    def outline_high(self, d, y, z):
        self.lamp("END MARKER", "outline_high.L", "outline_rear", (.02, .09, .035), (d + .004, y, z), (-1, 0, 0), .006, "lens_red", both=True)

    def marker_boards(self, d, y=1.33, z=.95, look=-1, node="body"):
        """Red and white boards for a wide load."""
        for s in (1, -1):
            self.box("MARKER BOARD", "plate_white", (d - .008, d + .008), (s * y - .15, s * y + .15), (z - .15, z + .15), .003, node=node)
            for k in range(-2, 3):
                a = np.array([[-.15 + .10 * k, -.15], [-.10 + .10 * k, -.15], [.20 + .10 * k, .15], [.15 + .10 * k, .15]])
                cs = cross(a) ^ cross(rect(-.148, -.148, .148, .148, 0))
                if cs.is_empty():
                    continue
                o = np.asarray(cs.to_polygons()[0]) * [s, 1] + [s * y, z]
                self.add(plate("MARKER BOARD STRIPE", "lens_red", o, FRONT, self.x(d + .011), self.x(d - .011), node=node))

    # -- finished
    def done(self, boxes, sp=None, shares=None, far=()) -> Model:
        """``boxes`` = the far shape's blocks [(d0, d1, y half, z0, z1)]; ``shares`` = {part that moves: 0 … 1}, None = everything as built."""
        self.m.boxes = [((d1 - d0, 2 * y, z1 - z0), (self.x((d0 + d1) / 2), 0.0, (z0 + z1) / 2)) for d0, d1, y, z0, z1 in boxes]
        self.m.far = list(far)
        if shares:
            self.m.parts = opened(self.m.parts, self.m.doors, shares)
        return self.m


def size(first, front, rear, w, h, **kw) -> Size:
    """From lengths counted from the king pin (``front`` ahead of it, ``rear`` behind it)."""
    return Size(first - rear, first + front, w, h, **kw)


def hitch(first, z=PIN_Z):
    return lambda sp: ("fifth_wheel", (first, 0.0, z))
