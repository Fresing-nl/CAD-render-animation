"""Truck winch geometry (1048b). Distances are rope centreline distances in metres.

The head axle travels with the last telescope. The block stays under that axle.
The lead runs parallel to the boom from a guide to the crown of the first wheel.
The contact angle changes as the boom pitches. Only the first wheel has that
variable arc. The other wraps are constant and are left out of the stock balance.
"""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass

import numpy as np

from ... import spool
from ..kit import revolve, tube
from . import _shape, _tools

ARC = 12


@dataclass(frozen=True)
class Winch:
    falls: int
    offset: float
    nose: float
    height: float
    r: float
    d: float
    barrel: float
    width: float
    drum_x: float
    guide: float
    short: float
    link: float
    hook: float

    @property
    def seat(self):
        return self.link + .86 * self.hook

    @property
    def lane(self):
        return -.72*self.r if self.falls == 4 else 0.

    @property
    def stock(self):
        # Line on the drum with telescope in and block up, before wrapping the lead wheel.
        return path(self).total - .04

    @property
    def reserve(self):
        return 3 * math.tau * (self.barrel + self.d / 2)

    @property
    def centre(self):
        z = self.height + self.r - self.barrel - 2 * self.d
        return self.drum_x, -self.offset, z + (1.25*self.barrel if self.falls > 1 else 0.)


def of(w, straight):
    k = w.k
    if straight:
        # Keep the inside fall outside the end of the box even at steep reach.
        return Winch(4 if w.p.n > 2 else 2, 0., .62 * k, .28 * k + .04, .095 * k, .011 * k,
                     .105 * k, .24 * k, -.24 * k, 1.5 * k, .34 * k + .12, .24 * k, .32 * k + .06)
    # The folding boom carries the single line outside its wide face, clear
    # of the extension cylinders even when the arm is fully tucked in.
    return Winch(1, w.off + w.bw / 2 + .14 * k, .0, .0, .08 * k, .01 * k,
                 .09 * k, .17 * k, .35 * k, 1.35 * k, .16 * k + .06, .17 * k, .24 * k + .05)


@functools.lru_cache(maxsize=32)
def path(w):
    return spool.wind(spool.Spool(spool.DRUM, d=w.d, r1=w.barrel + w.d / 2,
                                  a_lo=-w.width / 2, a_hi=w.width / 2, layers=5))


def head(c, st):
    from . import moving as M
    w = c.winch
    base = c.p1 if c.stiff else M.N_along(c.p1, st.a, c.S.main)
    x, z = M.N_along(base, st.b, c.shortest + st.ext + w.nose, w.height)
    x += w.r if w.falls == 1 else 0.
    cs, sn = np.cos(st.slew), np.sin(st.slew)
    return np.stack((x * cs + c.off * sn, x * sn - c.off * cs, z), 1)


def winding(c, st):
    """Remaining length, angular position, traverse and radius. Solve the short
    changing span between the moving leave point and the fixed guide too."""
    w = c.winch
    fixed = c.stock - st.ext - w.falls * (st.drop - w.short) - w.r * np.abs(math.pi / 2 + st.b)
    L = fixed
    span = w.guide - w.drum_x
    for _ in range(5):
        _, y, r, _ = spool.at(path(w), L)
        L = fixed - (np.sqrt(span**2 + (y - w.lane)**2 + (r + w.centre[2] - w.height - w.r)**2) - span)
    phi, y, r, _ = spool.at(path(w), L)
    return L, phi, y, r


def check(c, st):
    from ...loader_crane_move import No
    w = c.winch
    least = float(winding(c, st)[0].min())
    if least < w.reserve:
        raise No(f"Not enough rope. This move needs {w.reserve - least:.2f} m more line to leave three turns on the drum. Raise the landing or shorten the reach.")
    if st.drop.min() < w.short - 1e-6:
        raise No("The block would hit the head. Choose a lower place or a crane with more reach.")


def poses(c, st, out, boom):
    from . import moving as M
    w = c.winch
    P = M._turn(st.slew)
    block_top = M._T(*head(c, st).T) @ P
    out["head"] = block_top @ M._T(-w.r if w.falls == 1 else 0., 0., 0.)
    out["block"] = block_top @ M._T(0., 0., -st.drop)
    out["hook"] = M._T(*out["block"][:, :3, 3].T) @ M._turn(st.yaw) @ M._T(0., 0., -w.link)
    _, phi, y, r = winding(c, st)
    drum = boom @ M._T(*w.centre)
    out["drum"] = drum @ M._tilt(phi + math.pi / 2)
    out["leave"] = drum @ M._T(0., y, r)
    for i in range(ARC):
        out[f"wrap{i}"] = out["head"] @ M._tilt((st.b + math.pi / 2) * (1 - i / ARC))
    return out


def draw(work, c, out):
    """The tube is pinned at each tangent, round the wheels and at the dead end.
    The two lower wheels on a four-part block share an axle, on separate tracks."""
    from .moving import Hose
    w, k = c.winch, c.k
    boom = out["main" if c.stiff else "outer"]
    end = out[f"ext{c.n}"]
    r, d, y = w.r, w.d, -c.off
    x, z = c.shortest + w.nose, w.height
    start = (c.shortest - .11 * k, 0 if c.stiff else -work.off, work.last.pin[1])
    if c.stiff:
        for s in (-1, 1):
            # Two cheek plates run outside the rope to the axle.
            side = s*(abs(w.lane)+.035)
            end.append(work.flat("HEAD CHEEK", "chassis", _shape.hull((start[0], start[2], .072*k), (x, z, .065*k)), side, .013))
        end.append(work.disc("HEAD PIN", "steel", x, z, .03*k, -side-.012, side+.012))
    else:
        end.append(tube("HEAD SUPPORT", "chassis", [start, (x, y, z)], .032*k, 12))
    head_parts, block = [], []
    out["head"], out["block"] = head_parts, block
    box = _shape.rbox
    f = w.width / 2
    R = w.barrel + 6 * d
    out["drum"] = [revolve("WINCH DRUM", "chassis",
        [(0, -f-d), (R, -f-d), (R, -f), (w.barrel, -f), (w.barrel, f), (R, f), (R, f+d), (0, f+d)], 36, "y")]
    for s in (-1, 1):
        out["drum"].append(box("DRUM MARK", "yellow_hose", (.028*k, .006, .075*k),
                               (0, s*(f+d+.002), .62*R), .002, 1))
        boom.append(box("WINCH BRACKET", "chassis", (.09*k, .015, .24*k),
                        (w.drum_x, y+s*(f+d+.014), w.centre[2]-.10*k), .005, 1))
    boom.append(box("WINCH BED", "chassis", (.27*k, w.width+.07, .04*k),
                    (w.drum_x, y, w.centre[2]-.20*k), .005, 1))
    boom.append(work.disc("WINCH AXLE", "steel", w.drum_x, w.centre[2], .033*k, y-f-d-.035, y+f+d+.035))
    if not c.stiff:
        boom.append(box("WINCH MOUNT", "chassis", (.26*k, .23*k, .13*k),
                        (w.drum_x, y+.10*k, w.centre[2]-.15*k), .008, 1))
    low = work.box()[1]/2 if c.stiff else 0.
    boom.append(box("LINE GUIDE", "steel", (.045*k, .05*k, z+r-low),
                    (w.guide, y+w.lane, (low+z+r)/2), .003, 1))
    if not c.stiff:
        boom.append(tube("GUIDE POST", "chassis", [(w.guide, -work.off, 0.), (w.guide, y, 0.)], .02*k, 8))
    # One uninterrupted centreline, in the coordinates of the part at each point.
    line = [("leave", (0., 0., 0.)), ("main" if c.stiff else "outer", (w.guide, y+w.lane, z+r))]
    line.extend((f"wrap{i}", (r, w.lane, 0.)) for i in range(ARC))
    line.append(("head", (r, w.lane, 0.)))

    def wheel(ps, lane, r=r):
        prof = [(0., -d), (r+d*.6, -d), (r+d*.6, -d*.6), (r-d*.55, -d*.38),
                (r-d*.55, d*.38), (r+d*.6, d*.6), (r+d*.6, d), (0., d)]
        ps.append(revolve("ROPE SHEAVE", "steel", prof, 32, "y").moved(t=(0, lane, 0)))

    wheel(head_parts, w.lane)
    if w.falls == 1:
        line.append(("block", (0., 0., 0.)))
        block.extend(_tools.winch(work)[2][:1])
    else:
        wheel(block, w.lane)
        arc = np.linspace(0, math.pi, 17)
        line.extend(("block", (r*math.cos(t), w.lane, -r*math.sin(t))) for t in arc)
        anchor = -r
        if w.falls == 4:
            # A transverse return wheel joins the two tracks. Its tangent
            # points lie directly above the inner tangents of the lower pair.
            b = -w.lane
            back = []
            wheel(back, 0., b)
            head_parts.extend(p.moved(t=(-r, 0, -r)) for p in _tools.turned(back, math.pi/2))
            head_parts.append(tube("RETURN PIN", "steel", [(-r-.03, 0, -r), (0., 0, 0.)], .018*k, 10))
            line.extend(("head", (-r, -b*math.cos(t), b*math.sin(t)-r)) for t in arc)
            wheel(block, b)
            line.extend(("block", (-r*math.cos(t), b, -r*math.sin(t))) for t in arc)
            anchor = r
        line.append(("head", (anchor, -w.lane, 0.)))
        head_parts.append(box("ROPE ANCHOR", "chassis", (.045, .045, .07), (anchor, -w.lane, 0), .004, 1))
        head_parts.append(tube("ANCHOR LINK", "steel", [(0., -w.lane, 0.), (anchor, -w.lane, 0.)], .015*k, 10))
        half = abs(w.lane) + .032
        block.append(work.disc("SHEAVE AXLE", "steel", 0., 0., .28*r, -half, half))
        for s in (-1, 1):
            block.append(work.flat("HOOK BLOCK", "yellow_hose", _shape.hull((0., 0., r+.017), (0., -w.link+.03, r*.68)), s*half, .014))
            for u, h, rad in [(0., 0., .37*r), (-.55*r, -.65*r, .011), (.55*r, -.65*r, .011), (0., -w.link+.03, .014)]:
                block.append(work.disc("BLOCK PIN", "steel", u, h, rad, *sorted((s*half, s*(half+.016))), n=12))
        block.append(box("BLOCK CROSS", "chassis", (.115*k, 2*half, .08*k), (0, 0, -w.link+.015), .006, 1))
    block.append(revolve("SWIVEL", "steel", [(0, -.05), (.032, -.05), (.032, .05), (0, .05)], 16, "z").moved(t=(0, 0, -w.link)))
    out["hook"] = _tools.hook_shape(work, w.hook, "chassis", latch=False)
    h = w.hook
    out["hook"].append(work.disc("LATCH PIN", "steel", 0., -.29*h, .026*h, -.07*h, .07*h))
    out["hook"].append(tube("SAFETY LATCH", "galv", [(0, 0, -.29*h), (-.369*h, 0, -.678*h)], .009*k, 8, flat=.65))
    return [Hose("HOIST ROPE", "steel", d/2, tuple(a for a, _ in line), np.array([[p for _, p in line]]))]
