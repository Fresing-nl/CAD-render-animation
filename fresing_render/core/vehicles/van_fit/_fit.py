"""What the things in and on a van are drawn with (task 0887f): where a van's sheet lies, finishes, lamps of their own housing, letters, stripes.

No thing knows its van. What stands on the sheet asks for the few numbers these take (``SIDE``, ``REAR``); they are the large van's own shape,
which the others follow within a finger's width: feet and brackets reach that far in.
"""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench                                                            # noqa: F401
from ..kit import FRONT, bar, cross, part, plate, rbox, revolve, tube
from ..paint import GLYPH
from ..parts import tagged
from ..van_frame import Field, Option
from ...lamps import Lamp

SIDE = ("van_width", "half_top", "roof_z")
REAR = ("panel",)
FINISH = Field("finish", "Finish", (Option("polished", "Polished", 5), Option("black", "Black", 4), Option("body", "Body colour", 1)))
METAL = {"polished": "stainless", "black": "bumper_black", "body": "body", "alu": "alu", "galv": "galv"}
FILL = Field("fill", "Filled", (Option("full", "Full", 4), Option("half", "Half full", 4), Option("empty", "Empty", 2)))
VAN = ("van", "This goes on a van, not on a chassis cab")


# --------------------------------------------------------------------------------------------- where the sheet lies
def flank(v, z, x=0.0, rear=None):
    """Half the van's width at height z above the road; narrower in the last metre before ``rear``."""
    top, w = v.roof_z - .17, v.van_width / 2 - .025
    t = max(0.0, (z - 1.20) / max(.3, top - 1.20))
    y = w - (w - v.half_top - .04) * min(t, 1.0) ** 1.15
    return y if rear is None else y - float(np.interp(x - rear, (.1, .4, .7, 1.4, 1.7), (.070, .046, .026, .004, 0)))


def crown(y):
    """How far the roof has gone down at y."""
    return .034 * (abs(y) / .7) ** 1.5


def leaf(v, z, y=0.0):
    """x of the rear doors' sheet at a height above the road, from the van's end ahead."""
    return v.panel + .045 * max(0.0, (z - .80) / 1.25) ** 1.2 + .034 * y * y


def nose(y):
    """How far the bumper has gone back at y."""
    return float(np.interp(abs(y), (0, .3, .5, .6, .7, .8, .9), (0, .003, .019, .055, .11, .195, .285)))


# --------------------------------------------------------------------------------------------- turning
def turn(a):
    """A quarter turn or any other about the upright axis, degrees."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def dip(a):
    """Looks down by so many degrees (about the y axis)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def laid(p, V, angle=40):
    """A part whose points have been moved about: its normals are worked out again."""
    V = np.asarray(V, float)
    u, i = np.unique(np.round(V, 7), axis=0, return_inverse=True)
    q = part(p.name, p.mat, u, i.reshape(-1)[p.T], angle, p.node)
    q.lamp, q.zone = p.lamp, p.zone
    return q


def put(parts, at, look=0.0, down=0.0):
    R = turn(look) @ dip(down)
    return [p.moved(R, at) for p in parts]


def aim(look=0.0, down=0.0):
    return tuple(float(q) for q in turn(look) @ dip(down) @ np.array([1.0, 0, 0]))


# --------------------------------------------------------------------------------------------- lamps
def lamp(b, name, kind, at, w, h, look=0.0, down=0.0, function="", mat="lens_white", cells=(0, 0), round_=False, foot=.05, body="black", colour=None, power=1.0, stem="WORK LAMP"):
    """A lamp in its own housing at ``at`` (the middle of its glass), looking along +x turned by ``look``. ``cells`` = LEDs across and up. The housing has
    fins behind; ``foot`` = the length of its bracket downwards (0: none)."""
    near, close = b.near, b.v.close
    d = .055 if not round_ else .075
    L = []
    if round_:
        r, n = w / 2, 28 if close else 10 if near else 5
        prof = [(0, -d), (.55 * r, -d), (1.02 * r, -.35 * d), (1.10 * r, 0), (1.10 * r, .012), (1.0 * r, .012), (.97 * r, .002)] if close else [(0, -d), (.55 * r, -d), (1.08 * r, -.2 * d), (1.10 * r, .012), (.97 * r, .010)] if near else [(0, -d), (1.08 * r, -.3 * d), (1.08 * r, .006)]
        L.append(revolve(stem, body, prof[::-1], n, "x", 40))
        L.append(tagged(revolve(stem + " LENS", mat, [(0, .010), (.6 * r, .008), (.985 * r, .002)][::-1] if near else [(0, .008), (r, .006)][::-1], n, "x", 60), name, "face"))
        if close:
            L.append(revolve(stem + " RING", "chrome", [(1.0 * r, .008), (1.03 * r, .016), (1.09 * r, .012), (1.09 * r, .004)][::-1], n, "x", 40))
    else:
        L.append(rbox(stem, body, (d, w + .012, h + .012), (-d / 2 - .002, 0, 0), .008, 2 if close else 1))
        if near and cells[0]:
            m, k = cells
            L.append(rbox(stem + " MASK", "gloss", (.004, w - .004, h - .004), (.000, 0, 0), .002, 0))
            s = min(w / m, h / k)
            for i in range(m):
                for j in range(k):
                    c = (.003, (i - (m - 1) / 2) * (w - .008) / m, (j - (k - 1) / 2) * (h - .008) / k)
                    L.append(tagged(revolve(stem + " CELL", mat, [(0, .002), (.42 * s, .002), (.44 * s, -.001)][::-1], 10 if close else 6, "x", 50).moved(t=c), name, "face"))
        else:
            L.append(tagged(rbox(stem + " LENS", mat, (.006, w - .004, h - .004), (.001, 0, 0), .002, 0), name, "face"))
        if close:
            for k in range(max(3, int(w / .018))):
                L.append(rbox(stem + " FIN", body, (.020, .003, h * .8), (-d - .010, (k + .5) * w / max(3, int(w / .018)) - w / 2, 0), 0, 0))
    if foot and near:
        hw = (w / 2 + .012) if not round_ else w / 2 + .014
        zf = -h / 2 - .012 - foot + .03
        for s in (1, -1):
            L.append(rbox(stem + " BRACKET", "steel", (.022, .004, h / 2 + .02 + foot - .03), (-.030, s * hw, (zf) / 2), .001, 0))
        L.append(rbox(stem + " BRACKET", "steel", (.030, 2 * hw + .004, .004), (-.030, 0, zf), .001, 0))
        L.append(tube(stem + " BRACKET", "steel", [(-.030, 0, zf), (-.030, 0, zf - .03)], .007, 6))
    b.add(*put(L, at, look, down))
    b.lamps.append(Lamp(name, kind, tuple(float(q) for q in at), aim(look, down), w, h, function=function, round=round_, colour=colour, power=power))


def dome(b, name, at, r=.068, high=.14, low=False):
    """A beacon: a black foot, a ribbed amber dome, the light in it."""
    n, near = b.v.pick(32, 14, 5), b.near
    h = high * (.62 if low else 1.0)
    L = [revolve("BEACON", "black", [(0, -.05), (.8 * r, -.05), (.85 * r, 0), (1.12 * r, .002), (1.12 * r, .022), (1.02 * r, .030), (0, .030)][::-1] if near else [(1.02 * r, .030), (1.1 * r, -.02)], n, "z")]
    prof = [(0, h), (.55 * r, .985 * h), (.86 * r, .88 * h), (.97 * r, .70 * h), (r, .030)] if near else [(0, h), (.86 * r, .88 * h), (r, .030)]
    if b.v.close:                                                  # rings round the dome, as the lens has them
        prof = [(0, h), (.55 * r, .985 * h), (.84 * r, .90 * h)] + [(r * (.95 + .02 * (k % 2)), .84 * h - k * (.84 * h - .032) / 13) for k in range(14)]
    L.append(tagged(revolve("BEACON", "lens_amber", prof, n, "z", 50), name, "lens" if near else "face"))
    if near:
        L += [tagged(revolve("BEACON", "white_lamp", [(0, .72 * h), (.022, .72 * h), (.022, .032)], 10, "z"), name, "source")]
        if b.v.close and not low:
            L.append(tagged(plate("BEACON MIRROR", "reflector", [(-.030, .034), (.030, .034), (.030, .78 * h), (-.030, .78 * h)], FRONT, -.030, -.028), name, "reflector"))
    b.add(*put(L, at))
    b.lamps.append(Lamp(name, "beacon", (at[0], at[1], at[2] + .6 * h), (1.0, 0.0, 0.0), 2 * r, h - .03))


def flasher(b, name, at, look=0.0, w=.115, h=.028, down=0.0):
    """A flat LED module that flashes amber."""
    lamp(b, name, "beacon", at, w, h, look, down, mat="lens_amber", cells=(6, 1), foot=0, stem="FLASHER")


# --------------------------------------------------------------------------------------------- letters, stripes
def letters(text, h, at, look=180.0, mat="black", thick=.004, name="LETTERS"):
    """Letters standing on a plate that looks along ``look`` (180: to the rear), their middle at ``at``."""
    w, gap, out = .58 * h, .24 * h, []
    y0 = -(len(text) * (w + gap) - gap) / 2
    for k, c in enumerate(text):
        for s in GLYPH.get(c, ()):
            q = [tuple(map(float, t.split(","))) for t in s.split()]
            P = [(0.0, y0 + k * (w + gap) + a * w, (e - .5) * h) for a, e in q]
            out.append(bar(name, mat, P, [(0, -.07 * h), (thick, -.07 * h), (thick, .07 * h), (0, .07 * h)], [1.0, 0, 0]))
    return put(out, at, look)


def stripes(w, h, step, lean=1.0, share=.5):
    """The slanting stripes on a board w x h (its middle at 0): outlines cut to the board."""
    B, out = cross([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]), []
    k = -int((w + h) / step) - 1
    while k * step < w + h:
        a = k * step
        q = [(a, -h / 2), (a + share * step, -h / 2), (a + share * step + lean * h, h / 2), (a + lean * h, h / 2)]
        for o in (B ^ cross(q)).to_polygons():
            if len(o) > 2:
                out.append(np.asarray(o, float))
        k += 1
    return out


def board(w, h, stripe, ground, step, at, look=180.0, lean=1.0, thick=.003, tilt=0.0, name="MARK BOARD"):
    """A reflecting board with slanting stripes, looking along ``look``; ``tilt`` = its top leans ahead (degrees)."""
    L = [rbox(name, ground, (thick, w, h), (thick / 2, 0, 0), .0008, 0)]
    L += [plate("MARK STRIPE", stripe, o, FRONT, thick, thick + .0008) for o in stripes(w, h, step, lean)]
    R = turn(look) @ dip(-tilt)
    return [p.moved(R, at) for p in L]


class Fit(Bench):
    """A bench that knows how much each level shows. ``lod``: 0 = from afar too, 1 = Normal and Close-up, 2 = only Close-up."""
    def __init__(self, v):
        super().__init__(v)
        self.close = v.close

    def shows(self, lod) -> bool:
        return lod == 0 or bool(self.close if lod == 2 else self.near)

    def box(self, name, mat, size, at, r=.003, seg=1, lod=1):
        """A box: its edges are round only from close by."""
        if self.shows(lod):
            self.out.append(rbox(name, mat, size, at, r if self.close else 0, seg if self.close else 0))

    def pipe(self, name, mat, pts, r, n=12, spline=0, lod=1, closed=False):
        """A bent tube; with fewer sides the further away."""
        if self.shows(lod):
            if not self.near and len(pts) > 6 and not closed:
                pts = [pts[round(k * (len(pts) - 1) / 4)] for k in range(5)]
            self.out.append(tube(name, mat, pts, r, self.v.pick(n, max(5, round(n * .42)), 4), spline=self.v.pick(spline, min(spline, 2 if len(pts) < 6 else 0), 0), closed=closed))

    def turned(self, name, mat, prof, at=(0, 0, 0), n=24, axis="z", lod=1):
        """A round thing from its outline [(radius, along)]."""
        if self.shows(lod):
            self.out.append(revolve(name, mat, prof if axis == "z" else prof, self.v.pick(n, max(8, round(n * .42)), 5), axis, 40).moved(t=at))

    def can(self, name, mat, r, h, at=(0, 0, 0), n=24, axis="z", lod=1, edge=.004):
        """A plain cylinder from ``at`` along ``axis``, its rims broken."""
        e = min(edge, .3 * r, .3 * h) if self.close else 0
        self.turned(name, mat, [(0, h), (r - e, h), (r, h - e), (r, e), (r - e, 0), (0, 0)] if e else [(0, h), (r, h), (r, 0), (0, 0)], at, n, axis, lod)

    def put(self, parts, at, look=0.0, down=0.0):
        self.out += put(parts, at, look, down)


def seed(*k):
    """The same things in the same places for the same choice."""
    import zlib
    return np.random.default_rng(zlib.crc32(repr(k).encode()))
