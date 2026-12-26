"""An asphalt paver (task 0891g): the tractor with its conveyor, the hopper whose sides fold, the platform under a roof that comes down, the screed that slides out.

The numbers belong to a 19 t; ``s`` = ``n["big"]``. x forward from the front idler, the road z = 0.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, rbox
from . import earth_cabs as C
from ._kit import Arm, Bench, Body, Extra, Mount, Move, Node, Place, Put, Ram, Rig, Shape
from .loader_bodies import rail
from .site_shell import UP, grip, latch, letters, shell, tread
from .site_tracks import PAVER, frames

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "tyre_r", "tyre_w", "lifts", "n", "arm", "arm_wide", "exhaust", "top")


@dataclass(frozen=True)
class Look:
    e: float = .045                                                   # its rims
    slope: float = .22                                                # how its hood falls to the hopper
    r: float = .16


NOW, OLD = Look(), Look(.014, .05, .04)


def at_(v) -> dict:
    """Its places: s, the hopper's hinge (y, z), half its width as it drives, where the hood begins and ends."""
    n = dict(v.n)
    s = n["big"]
    full = round(max(n["full"], v.width + .22 * s), 2)                # wider tracks: a wider machine
    return {"s": s, "y": .30 * full, "z": 2 * v.tyre_r + .085 * s, "half": full / 2, "x1": -.42 * s, "x0": v.rear + v.room[0], "open": (n["hopper"] + full - n["full"]) / 2, "wide": round(n["wide"] + full - n["full"], 2), "full": full}


def body(q):
    @drawn
    def make(v):
        b, p, near = Bench(v), at_(v), X.near()
        s, H, zt, x1, x0 = p["s"], p["half"], 2 * v.tyre_r, p["x1"], p["x0"]
        hb = v.width / 2 - v.tyre_w - .05 * s                         # between the tracks
        b.add(*frames(v, PAVER))
        # ---- the frame between the tracks: a tunnel for the asphalt, two walls and the floor its chains run on
        xf, xr, zc = v.nose - .20 * s, v.rear - .12 * s, .36 * s
        for e in BOTH:
            o = [(xf, zc - .10 * s), (xf, p["z"] - .02), (x1, p["z"] - .02), (x1, zt + .10 * s), (xr + .3 * s, zt + .10 * s), (xr, zt - .10 * s), (xr, .30 * s), (xr + .30 * s, .24 * s), (0, v.under)]
            b.add(X.slab("FRAME", "chassis", rounded(o, .04 * s, pick(3, 1, 1)), SIDE, *sorted((e * (hb - .03 * s), e * hb)), pick(.004, 0, 0), seg=1))
        b.add(rbox("CONVEYOR FLOOR", "chassis", (xf - xr - .06, 2 * hb - .06 * s, .03 * s), ((xf + xr) / 2, 0, zc - .03 * s), 0, 0), rbox("CONVEYOR DIVIDER", "worn", (xf - x1, .10 * s, .16 * s), ((xf + x1) / 2, 0, zc + .07 * s), 0, 0))
        for i in range(pick(26, 9, 0)):                               # the slats that carry the asphalt back
            x = xf - .06 * s - i * (xf - .10 * s - xr) / (pick(26, 9, 1) - 1)
            for e in BOTH:
                b.add(rbox("SLAT", "worn", (.030 * s, hb - .11 * s, .028 * s), (x, e * (hb + .03 * s) / 2, zc + .002), 0, 0))
        for x in (-.30 * v.wheelbase, -.80 * v.wheelbase):
            b.add(rbox("TRACK BEAM", "chassis", (.20 * s, v.width - v.tyre_w, .10 * s), (x, 0, .235 * s), 0, 0))
        # ---- the hopper's walls beside the conveyor, its back, the rollers that push the truck
        for e in BOTH:
            b.add(X.slab("HOPPER FLOOR", "body", [(e * (hb - .03 * s), p["z"] - .06 * s), (e * (p["y"] - .035 * s), p["z"] - .03 * s), (e * (p["y"] - .035 * s), p["z"] - .005), (e * (hb - .03 * s), p["z"] - .035 * s)], FRONT, x1, xf, 0))
            for x in np.linspace(x1 + .12 * s, xf - .06 * s, 4):
                b.add(*([X.slab("HOPPER BRACKET", "chassis", [(e * hb, zc + .05 * s), (e * (p["y"] - .02), p["z"] - .06 * s), (e * (p["y"] - .02), p["z"] - .03 * s), (e * hb, p["z"] - .05 * s)], FRONT, x - .008, x + .008, 0)] if p["y"] - .04 > hb else []))
        z1 = v.deck - q.slope * s
        o = rounded([(-H * .98, p["z"] + .02), (H * .98, p["z"] + .02), (H * .98, z1 - .30 * s), (H * .78, z1 - .02), (-H * .78, z1 - .02), (-H * .98, z1 - .30 * s)], .04, pick(4, 1, 1))
        b.add(X.slab("HOPPER BACK", "body", o, FRONT, x1 - .012, x1 + .014, pick(.004, 0, 0), seg=1))
        xb = v.nose - .10 * s
        b.add(X.slab("BUMPER", "body", rounded([(xf - .14 * s, .22 * s), (xb, .30 * s), (xb, .62 * s), (xf - .14 * s, .62 * s)], .03, 2), SIDE, -hb - .16 * s, -hb + .02 * s, pick(.005, 0, 0), seg=1),
              X.slab("BUMPER", "body", rounded([(xf - .14 * s, .22 * s), (xb, .30 * s), (xb, .62 * s), (xf - .14 * s, .62 * s)], .03, 2), SIDE, hb - .02 * s, hb + .16 * s, pick(.005, 0, 0), seg=1),
              rbox("BUMPER", "body", (.09 * s, 2 * hb + .28 * s, .22 * s), (xb - .06 * s, 0, .42 * s), pick(.008, 0, 0), 1))
        for e in BOTH:                                                # push rollers, side by side on a swinging beam
            y = e * hb * .62
            b.add(X.turned("PUSH ROLLER", "worn", [(0, y - hb * .46), (.070 * s, y - hb * .46), (.080 * s, y - hb * .46 + .010), (.080 * s, y + hb * .46 - .010), (.070 * s, y + hb * .46), (0, y + hb * .46)], pick(26, 12, 6)).moved(t=(v.nose - .080 * s, 0, .46 * s)))
            if near:
                b.add(*(rbox("ROLLER BRACKET", "blackpaint", (.13 * s, .018, .11 * s), (v.nose - .09 * s, y + c * (hb * .46 + .014), .46 * s), .004, 1) for c in BOTH))
        # ---- the hood over the engine
        P = [(x0 - .02, zt + .06 * s), (x0 - .02, v.deck), (x1 - .42 * s, v.deck), (x1 - .02, z1), (x1 - .02, zt + .06 * s)]
        rr = [.02, q.r * .6 * s, q.r * 1.6 * s, q.r * s, .02]
        h = H - .105 * s
        zm = zt + .20 * s
        L = x1 - x0
        doors = [rounded([(x0 + a * L, zm), (x0 + c * L, zm), (x0 + c * L, v.deck - .20 * s - (.10 * s if c > .8 else 0)), (x0 + a * L, v.deck - .20 * s)], .03, 3) for a, c in ((.06, .48), (.52, .94))]
        b.add(*shell("HOOD", "body", P, rr, h, q.e * s, gaps=doors, pockets=((x0 + .58 * L, x0 + .88 * L, zm + .10 * s, zm + .62 * s, 9), (x0 + .12 * L, x0 + .42 * L, zm + .42 * s, zm + .74 * s, 6)), top=(x0 + .34 * L,)))
        for e in BOTH if near else ():
            b.add(*latch(x0 + .44 * L, e * h, zm + .30 * s, e), *latch(x0 + .56 * L, e * h, zm + .30 * s, e))
        b.add(*(X.flat([rbox("HOOD GRILLE", "blackpaint", (L * .5, h * 1.0, .012), (x0 + .42 * L - .06 * s, -.1 * h, v.deck + .002), .004, 1)])))
        for i in range(pick(9, 4, 0)):
            b.add(rbox("HOOD GRILLE", "ink", (L * .46, .020, .008), (x0 + .42 * L - .06 * s, -.1 * h + h * .92 * ((i + .5) / pick(9, 4, 1) - .5), v.deck + .009), 0, 0))
        # ---- under the platform: panels on both sides, the tank left, valves behind
        xe = v.rear
        zf = v.floor
        o = [(xe + .10 * s, zt + .08 * s), (x0 - .03, zt + .08 * s), (x0 - .03, zf - .035), (xe + .02, zf - .035), (xe + .02, zt + .26 * s)]
        lo, up = zt + .15 * s, zf - .12 * s
        cover = lambda a, c: rounded([(a, lo), (c, lo), (c, up), (a, up)], .03, 3)                        # noqa: E731
        m = (xe + x0) / 2
        b.add(*shell("SIDE PANEL", "body", o, [.12 * s, .034, .034, .05, .16 * s], h, q.e * .7 * s, gaps=(cover(m + .03, x0 - .10 * s), cover(xe + .14 * s, m - .03)), pockets=((xe + .26 * s, m - .14 * s, lo + .08 * s, up - .08 * s, 4),)))
        xl, xw = (m + .03 + x0 - .10 * s) / 2, x0 - .10 * s - m - .03
        b.add(*(p for e in BOTH for p in letters(f"FR {v.lifts:.0f}", .20 * s, (xl, e * (h + .0008), (lo + up) / 2), (0, e, 0), .74 * xw)))
        # ---- behind: the augers that spread, their box in the middle, what holds them
        xa, za, R = v.rear - .30 * s, .30 * s, .17 * s
        w = H - .06 * s
        for e in BOTH:
            b.add(tube("AUGER SHAFT", "worn", [(xa, e * .06 * s, za), (xa, e * w, za)], .032 * s, pick(14, 7, 4)), *([auger(xa, za, R, .10 * s, w - .02, .30 * s, e)] if near else [tube("AUGER", "worn", [(xa, e * .1 * s, za), (xa, e * w, za)], R * .8, 6)]))
            b.add(X.slab("AUGER HOLDER", "chassis", rounded([(xa - .05 * s, za + R * .9), (xa + .05 * s, za + R * .9), (xr + .16 * s, .62 * s), (xr + .16 * s, .78 * s), (xa - .02 * s, .72 * s)], .02, 2), SIDE, *sorted((e * (hb - .03 * s), e * (hb - .055 * s))), 0))
        b.add(X.slab("AUGER BOX", "body", rounded([(xa - .09 * s, za - .09 * s), (xa + .09 * s, za - .09 * s), (xa + .09 * s, .76 * s), (xa - .06 * s, .76 * s), (xa - .09 * s, .60 * s)], .04 * s, pick(4, 1, 1)), SIDE, -.055 * s, .055 * s, pick(.006, 0, 0), seg=1),
              rbox("AUGER BEAM", "body", (.12 * s, 2 * hb, .10 * s), (xa + .06 * s, 0, .72 * s), pick(.006, 0, 0), 1), rbox("AUGER BEAM", "chassis", (xr + .25 * s - xa, .10 * s, .08 * s), ((xr + .25 * s + xa) / 2, 0, .72 * s), 0, 0))
        # ---- where the screed's arms are pulled, its lifting cylinders' pins
        xh, _y, zh = v.arm
        for e in BOTH:
            ya = arm_y(v)
            b.add(X.slab("TOW POINT", "body", rounded([(xh - .10 * s, zh - .20 * s), (xh + .10 * s, zh - .20 * s), (xh + .10 * s, zh + .20 * s), (xh - .10 * s, zh + .20 * s)], .03 * s, pick(4, 1, 1)), SIDE, *sorted((e * (ya - .062 * s), e * (ya - .085 * s))), 0))
            b.add(X.slab("TOW POINT", "body", [(xh - .08 * s, zh + .16 * s), (xh + .08 * s, zh + .16 * s), (xh + .08 * s, zt + .16 * s), (xh - .08 * s, zt + .16 * s)], SIDE, *sorted((e * (ya - .063 * s), e * (h - .05 * s))), 0))
            b.add(*(X.flat(X.pin("TOW PIN", (xh, e * ya, zh), .070 * s, .030 * s, e, 90)) if near else ()))
            xl, yl, zl = lift_at(v)
            for d in BOTH if near else ():
                b.add(X.slab("CYLINDER BRACKET", "body", rounded([(xl + .12 * s, zl - .10 * s), (xl + .12 * s, zl + .10 * s), (xl - .05 * s, zl + .05 * s), (xl - .05 * s, zl - .05 * s)], .04 * s, pick(4, 1, 1)), SIDE, *sorted((e * yl + d * .055 * s, e * yl + d * .070 * s)), 0))
            b.add(*(X.flat(X.pin("CYLINDER PIN", (xl, e * yl, zl), .075 * s, .022 * s, e, 90)) if near else ()))
        # ---- up to the platform, lamps
        for e in BOTH:
            if near:
                b.lamp("REAR LAMP", f"tail.{'L' if e > 0 else 'R'}", "tail", (.012, .09, .07), (xe + .016, e * h * .86, zf - .16 * s), (-1, 0, 0), .006, "lens_red")
        b.boxes = [((L, 2 * h, v.deck - zt), ((x0 + x1) / 2, 0, (zt + v.deck) / 2)), ((x0 - xe, 2 * h, zf - zt), ((x0 + xe) / 2, 0, (zt + zf) / 2)), ((xf - x1, 2 * hb, .4 * s), ((xf + x1) / 2, 0, .5 * s))]
        return b.done()
    return make


def arm_y(v) -> float:
    return at_(v)["half"] - .055 * at_(v)["s"]


def lift_at(v) -> tuple:
    p = at_(v)
    return v.rear - .035 * p["s"], .62 * p["half"], v.floor - .22 * p["s"]


def auger(x, z, R, y0, y1, pitch, e):
    """A screw along y from ``y0`` to ``y1`` on the side ``e``: one sheet wound round its shaft, both screws turned so that they carry outwards."""
    n = pick(18, 9, 4)
    m = max(4, int(round((y1 - y0) / pitch * n)))
    t = np.linspace(0, (y1 - y0) / pitch * 2 * math.pi, m + 1)
    y = y0 + (y1 - y0) * np.linspace(0, 1, m + 1)
    V, T, d = [], [], .008
    for r, off in ((.028, -d), (R, -d), (R, d), (.028, d)):
        V.append(np.stack([x + r * np.cos(t), y + off, z + r * np.sin(t)], 1))
    N = m + 1
    V = np.concatenate(V)
    for k in range(4):
        a, b = k * N, (k + 1) % 4 * N
        for i in range(m):
            T += [(a + i, b + i, b + i + 1), (a + i, b + i + 1, a + i + 1)]
    T += [(0, 2 * N, N), (0, 3 * N, 2 * N), (m, N + m, 2 * N + m), (m, 2 * N + m, 3 * N + m)]
    from ..kit import part
    T = np.array(T)
    P = V[T]
    if np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() < 0:
        T = T[:, ::-1]
    if e < 0:
        V, T = V * [1, -1, 1], T[:, ::-1]
    return part("AUGER", "worn", V, T, 30)


# --------------------------------------------------------------------------------------------- platform
@drawn
def deck(v):
    """The platform: its floor, rails, the desk across in front."""
    p = at_(v)
    s, x0, x1, z, w = p["s"], v.rear, p["x0"], v.floor, v.room[1] / 2
    out = [rbox("PLATFORM", "body", (x1 - x0 + .04, 2 * w, .045), ((x0 + x1) / 2 - .02, 0, z - .024), pick(.008, 0, 0), 1), *tread("PLATFORM FLOOR", "blackpaint", x0 + .02, x1 - .03, -w + .03, w - .03, z + .006)]
    if X.near():
        for e in BOTH:
            y = e * (w - .03)
            out += rail([(x1 - .12, y, z), (x1 - .12, y, z + .72 * s), (x1 - .40 * s, y, z + .72 * s), (x1 - .40 * s, y, z)], .017, .08)
            out += rail([(x0 + .06, y - e * .20, z), (x0 + .06, y - e * .20, z + 1.0), (x0 + .06, e * .12, z + 1.0), (x0 + .06, e * .12, z)], .017, .09)
            out.append(tube("HAND RAIL", "blackpaint", [(x0 + .06, y - e * .20, z + .52), (x0 + .06, e * .12, z + .52)], .014, pick(8, 4, 3)))
    d = x1 - .10 * s
    m = Model(X.flat(out))
    m.parts += [X.pressed("DESK", "blackpaint", [(d + .06, z), (d + .06, z + .84), (d - .02, z + .98), (d - .30 * s, z + .84), (d - .27 * s, z + .72), (d - .10, z + .60), (d - .06, z)], [.02, .05, .06, .03, .04, .06, .02], SIDE, -.62 * w, .62 * w, .020, pick(5, 1, 1), pick(3, 1, 1))]
    a = math.atan2(.14, .30 * s - .02)
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1.0, 0], [math.sin(a), 0, math.cos(a)]])
    c = np.array([d - .16 * s, 0, z + .912])
    m.parts += few([rbox("SWITCH", ("greypaint", "ink", "greypaint", "lens_red")[(i + j) % 4], (.026, .030, .012), (0, 0, .004), 0, 0).moved(R, c + R @ [(.05, -.01, -.07)[j] * s, (i - 4.5) * .088 * w, .004]) for i in range(10) for j in range(3) if not 3 < i < 6])
    m.parts += X.flat([rbox("SCREEN CASE", "plastic", (.045, .30, .21), (0, 0, 0), pick(.010, 0, 0), 2).moved(t=(d - .06, 0, z + 1.09)), rbox("SCREEN", "ink", (.004, .25, .165), (d - .084, 0, z + 1.09), 0, 0)]) if X.near() else []
    m.boxes = [((x1 - x0, 2 * w, .06), ((x0 + x1) / 2, 0, z - .03)), ((.3, 1.2 * w, .9), (d - .1, 0, z + .45))]
    return m


def deck_mounts(v):
    p, w = at_(v), v.room[1] / 2
    x0, x1 = roof_x(v)
    return {"roof_front": ("roof", Mount((x1 - .16, 0, v.top - .001), (0, 0, 1), w - .20)), "roof_rear": ("roof", Mount((x0 + .20, 0, v.top - .001), (0, 0, 1), w - .20))} if p else {}


def roof_x(v) -> tuple:
    p = at_(v)
    return v.rear - .52 * p["s"], p["x0"] + .42 * p["s"]


@drawn
def roof(v):
    """The roof, on four thin posts that go down into others: drawn from the platform's floor at 0. ``sizes`` = (x0, x1, half width, its height, how far it comes down)."""
    x0, x1, w, h, down = v.sizes
    o = rounded([(x0, -w), (x1, -w), (x1, w), (x0, w)], .16, pick(8, 3, 1))
    out = [X.pressed("ROOF", "body", o, 0, TOP, h - .065, h, (.008, .028), 1, pick(4, 2, 1))]
    out += few(X.slab("ROOF LINING", "headliner", rounded([(x0 + .06, -w + .06), (x1 - .06, -w + .06), (x1 - .06, w - .06), (x0 + .06, w - .06)], .12, 6), TOP, h - .078, h - .062, .004))
    for x, y in v.points:
        out.append(tube("ROOF POST PIN", "greypaint", [(x, y, h - .07), (x, y, h - .07 - down - .30)], .022, pick(12, 6, 4)))
    if X.near():
        for y in np.linspace(-w * .72, w * .72, 3):                   # work lamps under both edges
            for x, e in ((x0 + .07, -1), (x1 - .07, 1)):
                out += X.flat([rbox("LAMP BRACKET", "blackpaint", (.03, .04, .05), (x, y, h - .085), 0, 0),
                               rbox("WORK LAMP CASE", "blackpaint", (.055, .13, .085), (x, y, h - .145), pick(.010, 0, 0), 2), rbox("WORK LAMP GLASS", "clear", (.004, .112, .068), (x + e * .028, y, h - .145), 0, 0)])
    m = Model(out)
    m.boxes = [((x1 - x0, 2 * w, .07), ((x0 + x1) / 2, 0, h - .035))]
    return m


@drawn
def roof_posts(v):
    """The lower posts the roof's own slide in, from the platform's floor."""
    out = []
    for x, y in v.points:
        for z0, z1, r in ((0, v.high, .032),):
            out.append(X.turned("ROOF POST", "blackpaint", [(.0232, z0 + .02), (r, z0 + .02), (r, z1), (.0232, z1)], pick(14, 7, 4)).moved(UP, (x, y, 0)) if X.near() else tube("ROOF POST", "blackpaint", [(x, y, z0), (x, y, z1)], r, 4))
        if X.near():
            out += [rbox("ROOF POST", "blackpaint", (.11, .10, .02), (x, y, .010), 0, 0), tube("POST CLAMP", "zinc", [(x, y + .03, v.high - .05), (x, y + .085, v.high - .05)], .012, pick(8, 4, 3))]
    return Model(out)


@drawn
def seat(v):
    """One of the two seats on its slide, with its own armrest: ``drop`` = 1 left, -1 right, from the floor at 0."""
    s = v.drop
    m = Model([rbox("SEAT SLIDE", "blackpaint", (.44, .62, .035), (0, -s * .06, .030), pick(.006, 0, 0), 1)])
    C.driver(m, 0, 0, .046, wheel=False, pedals=False, console=-s, slim=.92, high=.46)
    return m


def hopper(v, base) -> Rig:
    """The hopper's two sides, the roof, the two seats: all that moves on the tractor."""
    p = at_(v)
    s, y, z = p["s"], p["y"], p["z"]
    x0, x1 = p["x1"] + .035 * s, v.nose - .16 * s
    rx0, rx1 = roof_x(v)
    w, zf = v.room[1] / 2, v.floor
    down = round(v.top - .10 - zf - 1.62 * (.90 + .1 * s), 2)
    down = max(.40, round(min(down, .76 * s), 2))
    posts = tuple((round(x, 3), round(q * (w - .035), 3)) for x in (v.rear + .07, p["x0"] - .05) for q in BOTH)
    nodes = [Node(f"wing_{t}", f"Hopper's side, {t}", base, (0, q * y, z), "x", lambda p_, at, q=q: q * p_["wings"]) for q, t in ((1, "left"), (-1, "right"))]
    nodes += [Node("roof", "Roof", base, (0, 0, zf), "slide", lambda p_, at: -p_["roof"])]
    nodes += [Node(f"seat_{t}", f"Seat, {t}", base, (0, 0, zf), "slide", lambda p_, at: p_["seats"], (0, float(q), 0)) for q, t in ((1, "left"), (-1, "right"))]
    puts = [Put("hopper_side", {"sizes": (round(x0, 3), round(x1, 3), round(p["open"] - y, 3)), "high": round(.55 * s, 3), "r": round(s, 3)}, f"wing_{t}", (0, q * y, z), "arm", (1, q)) for q, t in ((1, "left"), (-1, "right"))]
    puts += [Put("paver_roof", {"sizes": (round(rx0, 3), round(rx1, 3), round(w - .01, 3), round(v.top - zf, 3), down), "points": posts}, "roof", (0, 0, zf), "arm"), Put("paver_posts", {"points": posts, "high": round(v.top - zf - .10 - down, 3)}, base, (0, 0, zf), "arm")]
    xs = v.rear + .30 + .36 * s
    puts += [Put("paver_seat", {"drop": q}, f"seat_{t}", (round(xs, 3), q * round(w - .44, 3), zf - .004), "cab") for q, t in ((1, "left"), (-1, "right"))]
    hb = v.width / 2 - v.tyre_w - .05 * s
    xr, yf = .80 * s, hb + .10 * s
    rams = [Ram(f"wing_{t}", f"Hopper's cylinder, {t}", (base, (xr, q * yf, .30 * s)), (f"wing_{t}", (xr, q * (y + .42 * s), z + .035 * s)), .034 * s, (1, 0, 0)) for q, t in ((1, "left"), (-1, "right"))]
    puts += [Put("hopper_foot", {"r": round(.022 * s, 3), "wide": round(.10 * s, 3), "long": round(.09 * s, 3)}, base, (xr, q * yf, .30 * s), "arm", (1, q)) for q in BOTH]
    W = p["open"] - y - .10 * s                                       # its lower corner: folded, it must be no wider than the machine
    fold = float(max(46, math.ceil(math.degrees(math.acos((p["half"] - y - .03) / math.hypot(W, .16 * s)) - math.atan2(.16 * s, W)))))
    return Rig([Move("wings", HOPPER[0].label, 0.0, fold, "°", 1.0, fold), Move("roof", HOPPER[1].label, 0.0, down, "m", .01), Move("seats", HOPPER[2].label, 0.0, .40, "m", .01)], nodes, puts, rams, [], None,
               [(f"wing_{t}", (xm, q * (y + a), z + b)) for q, t in ((1, "left"), (-1, "right")) for xm in (x0, x1) for a, b in ((p["open"] - y, .55 * s), (p["open"] - y - .10 * s, .16 * s))])


HOPPER = (Move("wings", "Hopper's sides folded in", 0.0, 70.0, "°", 1.0, 46.0), Move("roof", "Roof lowered", 0.0, .90, "m", .01), Move("seats", "Seats slid out", 0.0, .40, "m", .01))


@drawn
def hopper_foot(v):
    r, L = v.r, v.long
    return Model([X.slab("CYLINDER EAR", "castiron", rounded([(-2.3 * r, -2.4 * r), (2.3 * r, -2.4 * r), (2.3 * r, 2.2 * r), (-2.3 * r, 2.2 * r)], 1.6 * r, pick(5, 1, 1)), FRONT, d * .058 * r / .022 - .007, d * .058 * r / .022 + .007, 0) for d in BOTH]
                 + [rbox("CYLINDER EAR", "castiron", (.13 * r / .022, L + 1.0 * r, 1.6 * r), (0, -(L + 1.0 * r) / 2 - 1.8 * r, 0), 0, 0), tube("CYLINDER PIN", "castiron", [(-.072 * r / .022, 0, 0), (.072 * r / .022, 0, 0)], r, pick(12, 6, 4))])


@drawn
def side(v):
    """One side of the hopper, open, from its hinge at 0 outwards (+y): ``sizes`` = (x0, x1, how far out its rim is)."""
    (x0, x1, W), h, s = v.sizes, v.high, v.r
    t = .012 * s
    n = pick(7, 3, 1)
    b, z = W - .10 * s, .16 * s
    line = rounded([(0, 0), (b, z), (W, h), (W - .001, h + .001)], [0, .14 * s, 0, 0], n)[:-1]
    skin = np.concatenate([line, X.shifted(line, t)[::-1]])
    out = [X.slab("HOPPER SIDE", "body", skin, FRONT, x0, x1, 0)]
    # its two ends: sheets that keep the asphalt in
    for x, e in ((x0, 1), (x1, -1)):
        o = np.concatenate([X.shifted(line, t * .5), [(W - .16 * s, h - .02 * s), (.30 * s, z + .10 * s)] if e < 0 else [(W - .10 * s, h), (.06 * s, h * .86)]])
        out.append(X.slab("HOPPER END", "body", o, FRONT, *sorted((x, x + e * .010 * s)), 0))
    if X.near():
        out.append(tube("HOPPER RIM", "body", [(x0, W + .004, h), (x1, W + .004, h)], .022 * s, pick(12, 6, 4)))
        out.append(tube("HINGE", "castiron", [(x0 + .01, 0, -.004), (x1 - .01, 0, -.004)], .018 * s, pick(12, 6, 4)))
        for x in np.linspace(x0 + .10 * s, x1 - .10 * s, 5):         # ribs under it
            out.append(X.slab("HOPPER RIB", "body", np.concatenate([line[1:], (X.shifted(line, -.055 * s))[1:][::-1]]), FRONT, x - .006, x + .006, 0))
        xr, y, zz = .80 * s, .42 * s, .035 * s
        zb = lambda a: float(np.interp(a, line[:, 0], line[:, 1])) + .004      # noqa: E731    (inside the sheet, not through it)
        out += [X.slab("CYLINDER EAR", "castiron", rounded([(y - .06 * s, zb(y - .06 * s)), (y - .04 * s, zz - .035 * s), (y + .04 * s, zz - .035 * s), (y + .06 * s, zb(y + .06 * s))], .02 * s, pick(4, 1, 1)), FRONT, xr + d * .052 * s - .006, xr + d * .052 * s + .006, 0) for d in BOTH]
        out.append(tube("CYLINDER PIN", "castiron", [(xr - .068 * s, y, zz), (xr + .068 * s, y, zz)], .020 * s, pick(12, 6, 4)))
        o = [(-.02 * s, -.02), (b * .92, z * .8), (W - .14 * s, h * .9), (W - .18 * s, h * .9 + .005), (.20 * s, .34 * s), (-.02 * s, .30 * s)]
        out.append(X.slab("RUBBER APRON", "rubber", rounded(o, [0, .06, .02, .02, .10, .02], n), FRONT, x1 + .001, x1 + .009, 0))
    m = Model(out)
    m.boxes = [((x1 - x0, W, .03), ((x0 + x1) / 2, W / 2, z / 2)), ((x1 - x0, .03, h - z), ((x0 + x1) / 2, W - .05 * s, (h + z) / 2))]
    return m


# --------------------------------------------------------------------------------------------- the screed
def xs_(v) -> tuple:
    """x of the screed: its front, its back, the slid-out parts' back, the step's back – and half its width."""
    p = at_(v)
    s = p["s"]
    a = v.rear - .54 * s
    return a, a - .42 * s, a - .72 * s, a - .92 * s, p["half"]


def screed(v, base) -> Rig:
    p = at_(v)
    s = p["s"]
    xh, _y, zh = v.arm
    a, b, c, d, H = xs_(v)
    xm = (a + b) / 2
    R = math.hypot(xm - xh, zh)
    a0 = math.atan2(-zh, -(xm - xh))
    lift = lambda p_, at: -math.degrees(math.asin((p_["raise"] - zh) / R) - a0)                              # noqa: E731
    out_ = round((p["wide"] - p["full"]) / 2, 3)
    nodes = [Node("screed", "Screed", base, (xh, 0, zh), "y", lift)]
    nodes += [Node(f"screed_{t}", f"Screed slid out, {t}", "screed", (xh, 0, zh), "slide", lambda p_, at: (p_["wide"] - p["full"]) / 2, (0, float(q), 0)) for q, t in ((1, "left"), (-1, "right"))]
    ya = arm_y(v)
    puts = [Put("screed_arm", {"sizes": (round(a - xh, 3), round(b - xh, 3), round(zh, 3)), "r": round(.05 * s, 3)}, "screed", (xh, q * ya, zh), "arm", (1, q)) for q in BOTH]
    puts.append(Put("screed_main", {"sizes": (round(a, 3), round(b, 3), round(c, 3), round(H, 3)), "r": round(s, 3), "drop": round(.62 * H, 3)}, "screed", (0, 0, 0), "tool"))
    puts += [Put("screed_side", {"sizes": (round(b, 3), round(c, 3), round(d, 3), round(H, 3)), "r": round(s, 3), "part": 0 if q > 0 else 1, "long": round(H + out_ * .28, 3)}, f"screed_{t}", (0, 0, 0), "tool", (1, q)) for q, t in ((1, "left"), (-1, "right"))]
    xl, yl, zl = lift_at(v)
    rams = [Ram(f"screed_{t}", f"Screed's lifting cylinder, {t}", (base, (xl, q * yl, zl)), ("screed", (a - .16 * s, q * yl, .54 * s)), .036 * s) for q, t in ((1, "left"), (-1, "right"))]
    for q, t in ((1, "left"), (-1, "right")):
        x = guide_x(b, c, 0 if q > 0 else 1)
        rams.append(Ram(f"slide_{t}", f"Sliding cylinder, {t}", ("screed", (x, -q * .74 * H, .60 * s)), (f"screed_{t}", (x, q * (H - .06 * s), .60 * s)), .026 * s, (1, 0, 0)))
    return Rig([Move("raise", MOVES[0].label, 0.0, round(.36 * s, 2), "m", .01, .20), Move("wide", MOVES[1].label, p["full"], p["wide"], "m", .01, p["full"])], nodes, puts, rams, [], ("screed", (xm, 0, 0)),
               [(f"screed_{t}", (x, q * H, .1)) for q, t in ((1, "left"), (-1, "right")) for x in (a, d)])


def guide_x(b, c, k) -> float:
    return b + (c - b) * (.30 if k == 0 else .74)


MOVES = (Move("raise", "Screed above the road", 0.0, .40, "m", .01, .20), Move("wide", "Screed's width", 1.85, 5.0, "m", .01, 2.55))


@drawn
def screed_arm(v):
    """An arm from its tow pin at 0 back over the augers to the screed: ``sizes`` = (x of the screed's front, its back, how far the pin is above the road)."""
    (a, b, zh), r = v.sizes, v.r
    s = r / .05
    w = .032 * s
    lo, up = .10 * s - zh, .64 * s - zh
    o = rounded([(.09 * s, -.075 * s), (.09 * s, .075 * s), (a * .62, .10 * s), (a + .34 * s, up + .10 * s), (a - .02 * s, up + .10 * s), (b + .05 * s, up - .12 * s), (b + .05 * s, lo + .06 * s), (a - .03 * s, lo + .06 * s), (a - .03 * s, up - .10 * s), (a + .36 * s, up - .08 * s), (a * .62, -.075 * s)],
                np.array([.07, .07, .5, .3, .12, .10, .03, .03, .14, .25, .4]) * s, pick(8, 3, 1))
    out = [X.slab("SCREED ARM", "body", o, SIDE, -w, w, pick(.006, 0, 0), seg=1)]
    if X.near():
        out += X.flat([X.boss("ARM EYE", (0, 0, 0), .048 * s, .062 * s)])
        for x in (.4 * a, .62 * a):
            out += few(X.screw((x, w, 0), (0, 1, 0), .016 * s))
    return Model(out)


@drawn
def screed_main(v):
    """The screed's fixed middle, in the machine's own x and z; its sole on the road at z = 0."""
    (a, b, c, H), s = v.sizes, v.r
    w = H - .10 * s
    h = .42 * s
    o = [(a, .05 * s), (a, h - .10 * s), (a - .10 * s, h), (b + .03 * s, h), (b, h - .04 * s), (b, .02 * s), (a - .05 * s, .012)]
    out = [X.pressed("SCREED", "body", o, [.04 * s, .05 * s, .05 * s, .03 * s, .02 * s, .01, .04 * s], SIDE, -w, w, .012, pick(5, 1, 1), pick(3, 1, 1))]
    out.append(X.slab("SOLE PLATE", "worn", [(a + .012, .055 * s), (a + .012, .035 * s), (a - .05 * s, 0), (b, 0), (b, .016), (a - .045 * s, .016)], SIDE, -w, w, 0))
    out.append(X.slab("TAMPER", "worn", [(a + .013, .06 * s), (a + .040 * s, .06 * s), (a + .040 * s, .22 * s), (a + .001, .22 * s)], SIDE, -w + .01, w - .01, pick(.004, 0, 0), seg=1))
    out += tread("WALKWAY", "blackpaint", b + .05 * s, a - .13 * s, -w + .04, w - .04, h + .008)
    if X.near():
        for y in np.linspace(-w * .75, w * .75, 4):                   # covers of its heating
            out += few(rbox("SCREED COVER", "body", (.008, .34 * s, .16 * s), (a + .002, y, .30 * s), .003, 1))
        for q in BOTH:                                                # what the slid parts run in, and the cylinders push from
            y = q * .74 * H
            o = rounded([(b + .012, .40 * s), (b + .012, .66 * s), (c + .02 * s, .66 * s), (c + .02 * s, .41 * s)], .03 * s, pick(4, 1, 1))
            out += [X.slab("GUIDE POST", "body", o, SIDE, y + q * .05 * s - .011 * s, y + q * .05 * s + .011 * s, 0, holes=[K.circle(guide_x(b, c, 0 if q > 0 else 1), .60 * s, .042 * s, 16)]), rbox("GUIDE POST", "body", (.05 * s, .16 * s, .32 * s), (b + .022 * s, y + q * .05 * s, .50 * s), pick(.004, 0, 0), 1)]
            for x in (a - .10 * s, a - .22 * s):
                out.append(X.slab("CYLINDER EAR", "body", rounded([(a - .24 * s, h - .02 * s), (a - .08 * s, h - .02 * s), (a - .12 * s, .585 * s), (a - .20 * s, .585 * s)], .03 * s, pick(4, 1, 1)), SIDE, q * v.drop + (.052 * s if x == a - .10 * s else -.052 * s) - .007, q * v.drop + (.052 * s if x == a - .10 * s else -.052 * s) + .007, 0))
            out += X.flat(X.pin("CYLINDER PIN", (a - .16 * s, q * v.drop, .54 * s), .066 * s, .022 * s, q, 90))
        out += rail([(b + .07 * s, -.42 * H, h), (b + .07 * s, -.42 * H, h + .55), (b + .07 * s, .42 * H, h + .55), (b + .07 * s, .42 * H, h)], .016, .08)
    m = Model(X.flat(out))
    m.boxes = [((a - b, 2 * w, h), ((a + b) / 2, 0, h / 2))]
    return m


@drawn
def screed_side(v):
    """A part of the screed that slides out, drawn for the left; ``long`` = its guide, ``part`` = which of the two ways it runs in."""
    (b, c, d, H), s, k = v.sizes, v.r, v.part
    h, x0 = .36 * s, b - .012 * s
    o = [(x0, .03 * s), (x0, h - .04 * s), (x0 - .04 * s, h), (c + .03 * s, h), (c, h - .04 * s), (c, .02 * s), (x0 - .03 * s, .012)]
    out = [X.pressed("SCREED", "body", o, [.02, .03, .03, .03, .02, .01, .02], SIDE, .012, H - .02 * s, .010, pick(4, 1, 1), pick(3, 1, 1)), X.slab("SOLE PLATE", "worn", [(x0, .026 * s), (x0 - .035 * s, 0), (c, 0), (c, .016), (x0 - .03 * s, .016)], SIDE, .012, H - .02 * s, 0)]
    out.append(rbox("STEP", "body", (c - d, H - .10 * s, .018 * s), ((c + d) / 2, (H + .04 * s) / 2, .21 * s), 0, 0))
    out += tread("STEP", "blackpaint", d + .01, c - .01, .06 * s, H - .06 * s, .225 * s, .004) if K.close() else []
    out.append(X.slab("SIDE PLATE", "body", rounded([(x0, 0), (x0, .40 * s), (c + .02 * s, .40 * s), (d, .30 * s), (d, .06 * s), (d + .06 * s, 0)], .04 * s, pick(5, 1, 1)), SIDE, H - .018 * s, H, 0))
    if X.near():
        x = guide_x(b, c, k)
        L = v.long
        out.append(tube("GUIDE PIN", "chrome", [(x, H - .05 * s, .485 * s), (x, H - .05 * s - L - .30 * H, .485 * s)], .036 * s, pick(18, 9, 5)))
        out.append(rbox("GUIDE POST", "body", (.10 * s, .022 * s, .33 * s), (x, H - .05 * s, .50 * s), pick(.004, 0, 0), 1))
        # the box one steers it from, on its post
        xp, yp = c - .06 * s, H - .14 * s
        out += [tube("CONTROL POST", "blackpaint", [(xp, yp, .21 * s), (xp, yp, .98)], .018, pick(10, 5, 3)), X.pressed("CONTROL BOX", "plastic", [(xp + .10, .96), (xp + .10, 1.10), (xp + .05, 1.16), (xp - .10, 1.06), (xp - .08, .96)], [.02, .02, .02, .02, .02], SIDE, yp - .17, yp + .17, .012, pick(4, 1, 1), pick(2, 1, 1))]
        out += few([rbox("SWITCH", "greypaint" if (i + j) % 3 else "lens_red", (.022, .022, .010), (xp + .02 - .055 * j, yp + (i - 2) * .06, 1.146 - .036 * j), 0, 0) for i in range(5) for j in range(2)])
        out += grip((c + .02, .18 * H, h), (c + .02, .50 * H, h), (0, 0, 1), .012, .10)
    m = Model(X.flat(out))
    m.boxes = [((b - c, H, h), ((b + c) / 2, H / 2, h / 2))]
    return m


ARM = ("n", "arm", "arm_wide", "face", "width", "wheelbase", "tyre_r", "tyre_w", "nose", "deck", "seat", "room", "rear", "lifts", "floor", "top")
STANDS = {"half": {"raise": .5, "wide": .5}, "up": {"raise": 1.0, "wide": 0.0, "roof": 0.0}, "out": {"raise": (0.0,), "wide": 1.0, "wings": (0.0,), "seats": 1.0}}
MODULES = (
    Body("paver", "Today's", body(NOW), weight=5, asks=ASKS), Body("paver_old", "Of the nineties", body(OLD), weight=1, asks=ASKS),
    Place("paver_deck", "Platform with two seats under a roof", deck, asks=("floor", "top", "seat", "room", "rear", "n", "tyre_r", "width"), mounts=deck_mounts, gives=("roof",)),
    Arm("screed", "Screed that slides out", None, asks=ARM, rig=screed, moves=MOVES, head="blade", stands=STANDS, digs=True),
    Extra("paver_hopper", "Hopper with sides that fold", None, asks=ARM + ("under",), rig=hopper, moves=HOPPER),
    Shape("hopper_side", "Hopper's side", side, asks=("sizes", "high", "r")), Shape("hopper_foot", "Hopper cylinder's foot", hopper_foot, asks=("r", "wide", "long")), Shape("paver_roof", "Roof", roof, asks=("sizes", "points")), Shape("paver_posts", "Roof's posts", roof_posts, asks=("points", "high")),
    Shape("paver_seat", "Seat on its slide", seat, asks=("drop",)), Shape("screed_arm", "Screed's arm", screed_arm, asks=("sizes", "r")), Shape("screed_main", "Screed", screed_main, asks=("sizes", "r", "drop")),
    Shape("screed_side", "Screed's sliding part", screed_side, asks=("sizes", "r", "part", "long")))
