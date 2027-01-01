"""What makes a bulldozer (task 0891g): its body between the tracks, the blade on a frame inside them (six ways to move) or on arms outside, the ripper, the winch.

The numbers belong to a 19 t; ``s`` = ``n["big"]`` = this one's size against that. A blade is drawn from the ball it turns on: x forward, its edge ``-sizes[3]`` below.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, Model, part, rbox, revolve
from ..machine_arm import Line
from . import _service
from ._kit import Arm, Bench, Body, Extra, Move, Node, Number, Put, Ram, Rig, Shape, hose
from .loader_bodies import lamp, rail
from .site_shell import AHEAD, UP, latch, letters, shell, tread, z_at
from .site_tracks import DOZER, frames

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "tyre_r", "tyre_w", "lifts", "n", "arm", "arm_wide", "exhaust")


@dataclass(frozen=True)
class Look:
    fall: float = .30                                                 # how much the hood falls to the front
    edge: float = .06
    nose: float = .20                                                 # how round its front edge is
    tank: str = "body"
    round_tank: bool = False
    front: bool = False                                               # the cooler in front instead of behind


NOW, OLD = Look(), Look(.03, .02, .035, "body", True, True)


def places(v) -> dict:
    s, r = dict(v.n)["big"], v.tyre_r
    return {"s": s, "top": 2 * r + .05 * s, "inner": v.width / 2 - v.tyre_w, "x1": v.seat[0] + v.room[0] / 2, "x0": v.seat[0] - v.room[0] / 2, "h": v.arm_wide}


def lift_at(v) -> tuple:
    """(x, y, z) of the left lifting cylinder's upper pin, beside the hood."""
    p = places(v)
    return v.nose - .82 * p["s"], p["h"] + .13 * p["s"], v.deck - .36 * p["s"]


def body(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, zc, h, x1, x0 = p["s"], p["top"], p["h"], p["x1"], p["x0"]
        W, xn, zf, zd = v.width / 2, v.nose, v.floor, v.deck
        near = X.near()
        service = v.full and v.lifts == 19
        b.add(*frames(v, DOZER, ((-1.78,-1.34),) if service else ()))
        # ---- the hull between the tracks, its belly plate bent up in front, the beam across that carries the track frames
        hb = min(h - .02, p["inner"] - .10 * s)
        # The quoted clearance is to the underside of the guard fixings.
        bottom = v.under + (.035 if service else 0)
        o = [(xn - .02, v.under + .22 * s), (xn - .30 * s, bottom), (v.rear + .45 * s, bottom), (v.rear + .20 * s, v.under + .18 * s), (v.rear + .20 * s, zc + .10 * s), (xn - .02, zc + .10 * s)]
        b.add(X.slab("HULL", "chassis", rounded(o, .04 * s, pick(4, 1, 1)), SIDE, -hb, hb, pick(.006, 0, 0), seg=1))
        yt = (v.width - v.tyre_w) / 2
        for x in (-1.64 * s, -.82 * v.wheelbase):
            b.add(rbox("TRACK BEAM", "chassis", (.26 * s, 2 * yt, .16 * s), (x, 0, 1.05 * v.tyre_r), 0, 0))
        # ---- the hood
        P = [(x1 - .03, zc + .06 * s), (x1 - .03, zd), (xn - .34 * s, zd - q.fall * s * .72), (xn, zd - (q.fall + .34) * s), (xn, zc - .16 * s)] if q.fall > .1 else [(x1 - .03, zc + .06 * s), (x1 - .03, zd), (xn, zd - q.fall * s), (xn, zc - .16 * s)]
        rr = [.02, .05, .50 * s, q.nose * s, .04 * s] if q.fall > .1 else [.02, .03, q.nose, .03]
        gz = (zc + .02 * s, zd - (q.fall + .44) * s if q.fall > .1 else zd - .16 * s)
        zm = (zc + .20 * s, zc + .56 * s)
        cover = rounded([(x1 + .10 * s, zc + .14 * s), (xn - .16 * s, zc + .14 * s), (xn - .16 * s, z_at(P, xn - .16 * s) - .16 * s), (x1 + .10 * s, z_at(P, x1 + .10 * s) - .14 * s)], .05 * s, pick(5, 1, 1))
        if service:
            _service.dozer_front(b, P, rr, h, zc, x1, xn)
        else:
            b.add(*shell("HOOD", "body", P, rr, h, q.edge * s, gaps=(cover,), pockets=((x1 + .20 * s, x1 + .72 * s, *zm, 7),), front=(h * .80, *gz, 10), top=(x1 + .06 * s,)))
        for e in BOTH if near and not service else ():
            b.add(*latch(xn - .24 * s, e * h, zc + .28 * s, e), *latch(x1 + .16 * s, e * h, zc + .72 * s, e))
        # ---- the trunnions of the lifting cylinders, hoses into the hood
        xl, yl, zl = lift_at(v)
        for e in BOTH:
            for d in (.075, -.075) if near else ():
                o = rounded([(xl - .16 * s, zl - .20 * s), (xl + .16 * s, zl - .20 * s), (xl + .06 * s, zl + .075 * s), (xl - .06 * s, zl + .075 * s)], .05 * s, pick(5, 3, 1))
                b.add(X.slab("CYLINDER BRACKET", "body", o, SIDE, *sorted((e * (yl + d * s - .012), e * (yl + d * s + .012))), 0))
            b.add(rbox("CYLINDER BRACKET", "body", (.14 * s, yl - h + .10 * s, .03 * s), (xl - .09 * s, e * (h + yl + .08 * s) / 2, zl - .20 * s), 0, 0), *(X.flat(X.pin("CYLINDER PIN", (xl, e * yl, zl), .105 * s, .030 * s, e, 90, side=(e,))) if near else ()))
        # ---- beside the cab: boxes over the tracks (battery left, tank right), their tops to walk on, arms to climb by
        yb = (h + .03, W - .05)
        zp, z1 = zc + .06 * s, zf + .10 * s
        for e in BOTH:
            a, c = x1 - .06 * s, x0 - .10 * s
            o = [(c, zp), (a - .30 * s, zp), (a, zp + .16 * s), (a, z1), (c, z1)]
            y = e * (yb[0] + yb[1]) / 2
            hw = (yb[1] - yb[0]) / 2
            low = z1 - .12 * s
            if service:
                _service.side_box(b, o, hw, y, e)
            else:
                b.add(*shell("SIDE BOX", "body", o, [.03, .06, .05, .04, .04], hw, .03 * s, y=y, sides=(e,), gaps=(rounded([(c + .16 * s, zp + .06 * s), (a - .36 * s, zp + .06 * s), (a - .36 * s, low), (c + .16 * s, low)], .03, 3),), pockets=((c + .30 * s, c + .62 * s, zp + .10 * s, low - .05 * s, 4),) if e < 0 else ()))
            if near:
                if not service:
                    b.add(*latch(a - .44 * s, e * yb[1], (zp + low) / 2, e))
                b.add(*tread("WALKWAY", "blackpaint", c + .06 * s, a - .05 * s, *sorted((e * (v.room[1] / 2 + .02), e * (yb[1] - .04))), z1 + .006))
                b.add(*few(X.turned("TANK CAP", "blackpaint", [(0, 0), (.055, 0), (.055, .028), (.046, .040), (0, .040)], 20).moved(UP, (c + .20 * s, e * (yb[1] - .14), z1)) if e < 0 and not service else None))
                if not service:
                    b.add(*rail([(a - .02, e * (h + .015), z1 + .05), (a - .02, e * (h + .09), z1 + .10), (a + .02, e * (h + .09), zd - .05), (a + .40 * s, e * (h + .09), z_at(P, a + .4 * s) - .06), (a + .40 * s, e * (h - .002), z_at(P, a + .4 * s) - .16)], .015, .06))
        # ---- behind the cab: the tank, or the cooler with its fan
        xt = x0 - .035
        ht, z2 = min(.66 * s, W - .5), zf + .92 * s
        lo = zc + .02 * s
        if q.round_tank:
            R = .36 * s
            c = (v.rear + R + .05 * s, lo + R + .22 * s)
            t = [(0, -ht), (R - .03, -ht), (R - .008, -ht + .008), (R, -ht + .03), (R, ht - .03), (R - .008, ht - .008), (R - .03, ht), (0, ht)]
            b.add(X.turned("FUEL TANK", q.tank, t if K.close() else [t[i] for i in (0, 2, 5, 7)], pick(48, 20, 8)).moved(t=(c[0], 0, c[1])))
            b.add(rbox("TANK BED", "chassis", (xt - v.rear + .1, 1.7 * ht, .05), ((xt + v.rear) / 2, 0, c[1] - R - .01), 0, 0), rbox("TANK BED", "chassis", (xt - v.rear - .2 * s, 1.2 * ht, c[1] - R - v.under - .3 * s), ((xt + v.rear) / 2, 0, (c[1] - R + v.under + .3 * s) / 2), 0, 0))
            for y in (-.62 * ht, .62 * ht) if near else ():
                b.add(X.turned("TANK STRAP", "blackpaint", [(R - .002, y - .03), (R + .006, y - .03), (R + .006, y + .03), (R - .002, y + .03)], pick(48, 20, 8)).moved(t=(c[0], 0, c[1])))
            b.add(*few(X.turned("TANK CAP", "blackpaint", [(0, 0), (.06, 0), (.06, .03), (.05, .045), (0, .045)], 20).moved(UP, (c[0], ht * .3, c[1] + R - .004))))
            zr = c[1] - R - .16 * s
        else:
            o = [(xt, lo), (xt, z2), (v.rear + .22 * s, z2), (v.rear + .02, z2 - .30 * s), (v.rear, lo)]
            if service:
                _service.dozer_rear(b, o, ht, lo, z2)
            else:
                b.add(*shell("REAR HOOD", "body", o, [.02, .05, .30 * s, .10 * s, .06 * s], ht, .07 * s, back=(ht * .66, lo + .20 * s, z2 - .36 * s, 9), gaps=(rounded([(xt - .08 * s, lo + .08 * s), (v.rear + .16 * s, lo + .08 * s), (v.rear + .16 * s, z2 - .34 * s), (xt - .08 * s, z2 - .16 * s)], .05, 4),)))
            zr = lo + .14 * s
        for e in BOTH:                                                # its name behind the cab, clear of the cylinders; on the old one in front
            xn_, zn_, wn = ((xt + v.rear) / 2 + .02 * s, zf + .52 * s, .60 * (xt - v.rear)) if not q.round_tank else (xn - .30 * s, zd - .30 * s, .38 * s)
            b.add(*letters(f"FR {v.lifts:.0f}", .19 * s, (xn_, e * ((h if q.round_tank else ht) + .0008), zn_), (0, e, 0), wn))
        for e in BOTH if near else ():                                # rear lamps, the hitch
            y = e * ht * .84
            b.lamp("REAR LAMP", f"tail.{'L' if e > 0 else 'R'}", "tail", (.012, .07, .07), (v.rear + .004, y, zr), (-1, 0, 0), .006, "lens_red") if not q.round_tank else None
        # ---- in front: two work lamps in the hood's edge
        zl_ = gz[1] + .13 * s
        for e in BOTH:
            if near:
                lamp(b, xn - .015 if q.fall > .1 else xn + .10, e * h * (.60 if q.fall > .1 else 1.12), zl_ if q.fall > .1 else zd - .045 * s, e, .16 * s ** .5)
        if q.front:                                                   # the old one breathes through a filter on its hood
            b.add(revolve("AIR CLEANER", "blackpaint", [(0, .44 * s), (.10 * s, .43 * s), (.13 * s, .40 * s), (.13 * s, .30 * s), (.075 * s, .28 * s), (.075 * s, 0), (0, 0)], pick(28, 12, 6), "z").moved(t=(x1 + .42 * s, -.22 * s, z_at(P, x1 + .42 * s) - .01)))
        b.boxes = [((xn - x1, 2 * h, zd - zc), ((x1 + xn) / 2, 0, (zc + zd) / 2 - .08 * s)), ((x1 - x0, 2 * W - .1, z1 - zp), ((x1 + x0) / 2, 0, (zp + z1) / 2)), ((xt - v.rear, 2 * ht, z2 - lo), ((xt + v.rear) / 2, 0, (lo + z2) / 2))]
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- the blade
def bow(h, fwd, n) -> np.ndarray:
    """The blade's hollow front from its edge up, x from the ball."""
    t = np.linspace(0, 1, n)
    return np.stack([fwd - .80 * h * t * (1 - t) - .02 * h * t, h * t], 1)


def behind(h, xe, z) -> float:
    """x of the blade's back at a height: its skin, or the beams across it."""
    t, s = z / h, h / 1.195
    skin = lambda t: xe - .80 * h * t * (1 - t) - .02 * h * t - .022 * s          # noqa: E731
    for a, b in ((.10, .30), (.70, .84)):
        if a - .03 < t < b + .03:
            return min(skin(a), skin(b)) - .13 * s
    return skin(t)


def sheared(p, ym, a):
    """A piece with everything past ``ym`` to the sides brought forward: the wings of a U-shaped blade."""
    V = p.V.copy()
    V[:, 0] += np.maximum(np.abs(V[:, 1]) - ym, 0) * math.tan(math.radians(a))
    return part(p.name, p.mat, V, p.T, 36, p.node)


@drawn
def blade(v):
    """``sizes`` = (width, height, how far its edge is before the ball, how far below it); ``bend`` = degrees its wings stand forward (0 = straight)."""
    (W, h, fwd, low), s = v.sizes, v.high / 1.195
    n, H = pick(15, 8, 4), W / 2
    F = bow(h, fwd, n) - [0, low]
    t = .022 * s
    B = X.shifted(F, t)
    e = .24 * h
    out = []
    ym = .36 * W
    e1 = H - .008 * s                                                 # the side plate alone lies outside
    spans = [(-e1, e1)] if not v.bend else [(-e1, -ym), (-ym, ym), (ym, e1)]
    for a, b in spans:
        out.append(X.slab("BLADE", "body", np.concatenate([F, B[::-1]]), SIDE, a, b, 0))
    k = int(np.searchsorted(F[:, 1] + low, e))
    E = np.vstack([F[:k], [[np.interp(e - low, F[:, 1], F[:, 0]), e - low]]])
    Eo = X.shifted(E, -.018 * s)
    N = max(2, round(W / .9))
    ys = np.linspace(-H + .22 * s, H - .22 * s, N + 1) if not v.bend else np.array([-H + .22 * s, -ym, 0, ym, H - .22 * s])
    if X.near():
        for a, b in zip(ys, ys[1:]):
            out.append(X.slab("CUTTING EDGE", "worn", np.concatenate([Eo + [0, -.012], E[::-1] + [0, -.012]]), SIDE, a + .002, b - .002, 0))
            for y in np.linspace(a + .09, b - .09, max(2, round((b - a) / .2))) if K.close() else ():
                for z in (.45, .80):
                    x = np.interp(z * e - low, Eo[:, 1], Eo[:, 0])
                    d = np.interp((z + .1) * e - low, Eo[:, 1], Eo[:, 0]) - x
                    out += X.screw((x - .002, y, z * e - low), (.1 * e, 0, -d), .020 * s, "castiron", washer=False)
        for q in BOTH:                                                # the end bits, a little deeper
            out.append(X.slab("END BIT", "worn", np.concatenate([Eo + [0, -.020], E[::-1] + [0, -.020]]), SIDE, *sorted((q * (H - .22 * s), q * (H + .012 * s))), 0))
            for y, z in ((H - .16 * s, .45), (H - .05 * s, .45), (H - .16 * s, .80), (H - .05 * s, .80)) if K.close() else ():
                x, d = (float(np.interp(c * e - low, Eo[:, 1], Eo[:, 0])) for c in (z, z + .1))
                out += X.screw((x - .002, q * y, z * e - low), (.1 * e, 0, x - d), .020 * s, "castiron", washer=False)
        # ---- its back: two beams, ribs between, the rolled top edge
        xb = lambda z: float(np.interp(z - low, B[:, 1], B[:, 0]))    # noqa: E731
        deep = .13 * s
        for z0, z1 in ((.10 * h, .30 * h), (.70 * h, .84 * h)):
            x = min(xb(z0), xb(z1))
            o = [(xb(z0) + .004, z0 - low), (xb((z0 + z1) / 2) + .004, (z0 + z1) / 2 - low), (xb(z1) + .004, z1 - low), (x - deep * .7, z1 - low), (x - deep, z1 - .03 * s - low), (x - deep, z0 + .03 * s - low), (x - deep * .7, z0 - low)]
            for a, b in ([(-H + .04, H - .04)] if not v.bend else [(-e1 + .01, -ym), (-ym, ym), (ym, e1 - .01)]):
                out.append(X.slab("BLADE BEAM", "body", o, SIDE, a, b, 0))
        m = max(3, round(W / .62))
        for y in np.linspace(-H + .03, H - .03, m + 1):
            x = min(xb(.3 * h), xb(.7 * h)) - deep * .8
            o = [(xb(.29 * h) + .004, .29 * h - low), (xb(.5 * h) + .004, .5 * h - low), (xb(.71 * h) + .004, .71 * h - low), (x, .71 * h - low), (x + .05 * s, .5 * h - low), (x, .29 * h - low)]
            out.append(X.slab("BLADE RIB", "body", rounded(o, [0, 0, 0, 0, .3 * s, 0], pick(5, 2, 1)), SIDE, y - .010, y + .010, 0))
        for q in BOTH:
            o = np.concatenate([F, (F + np.stack([-(deep + .02) * np.sin(np.linspace(.25, math.pi - .35, n)), 0 * F[:, 1]], 1))[::-1]])
            out.append(X.slab("BLADE SIDE", "body", o, SIDE, *sorted((q * (H - .018 * s), q * H)), 0))
        out.append(X.slab("BLADE TOP", "body", rounded([(F[-1][0] - .004, h - low - .05 * s), (F[-1][0] + .010 * s, h - low), (B[-1][0] - .035 * s, h - low + .004), (B[-1][0] - .035 * s, h - low - .05 * s)], .010 * s, 4), SIDE, -e1, e1, 0) if not v.bend else None)
    out = [p for p in out if p is not None]
    if v.bend:
        out = [sheared(p, ym, v.bend) for p in out]
    m = Model(out)
    m.boxes = [((.18 * s, W, h), (fwd - .16 * h, 0, h / 2 - low))]
    return m


@drawn
def blade_ears(v):
    """What the blade's cylinders and arms hold on to, on its back: ``points`` = ((x, y, z, how far forward its back is), …) from the ball, ``r`` = the pin."""
    r, out = v.r, []
    for x, y, z, back in v.points:
        o = rounded([(x - 1.5 * r, z - 1.5 * r), (back, z - 2.6 * r), (back, z + 2.6 * r), (x - 1.5 * r, z + 1.5 * r)], [1.4 * r, 0, 0, 1.4 * r], pick(6, 2, 1)) if back - x > .5 * r else [(back - 2 * r, z - 2.6 * r), (back, z - 2.6 * r), (back, z + 2.6 * r), (back - 2 * r, z + 2.6 * r)]
        out += [X.slab("PIN EAR", "castiron", o, SIDE, *sorted((y + q * 1.7 * r, y + q * 2.4 * r)), 0) for q in BOTH]
        out += X.flat(X.pin("CYLINDER PIN", (x, y, z), 3.0 * r, .9 * r, 1, 90))
    return Model(out)


def sizes_of(v) -> tuple:
    n = dict(v.n)
    W, h = n["blade"], n["high"]
    return (W if v.wide is None else v.wide), h, n


def work(v):
    W = dict(v.n)["blade"]
    if v.wide is None:
        return {"wide": W}, []
    lo, hi = max(v.width + .10, W * .88), W * 1.30
    return {"wide": min(hi, max(lo, v.wide))}, [] if lo - .006 <= v.wide <= hi + .006 else [(f"On this machine the blade is {lo:.2f} to {hi:.2f} m wide, not {v.wide:g}: narrower than its tracks it could not drive where it cut, wider it would not push it", ("wide",))]


def light(v):
    got, bad = work(v)
    return got, [*bad, *([("A blade on a frame inside the tracks is made for bulldozers up to 30 t; heavier ones push with arms outside them", ())] if v.lifts > 30 else [])]


def swing(xh, zh, xe, moves):
    """The angle that brings the blade's edge (drawn at (``xe``, 0)) to a height, for arms hinged at (``xh``, ``zh``)."""
    R, a0 = math.hypot(xe - xh, zh), math.atan2(-zh, xe - xh)
    return lambda h: math.degrees(math.asin(max(-1, min(1, (h - zh) / R))) - a0)


def work_hose(v):
    # The extra circuits are only drawn on the fully fitted machine.
    if not v.full:
        return Model([])
    from .shapes import hose as draw
    return draw(v)


def circuits(v, base, rams):
    """Two lines per barrel. The connection follows the barrel, never the sliding rod."""
    if v.lifts != 19:
        return []
    out = []
    for r in rams:
        rear = r.id.startswith("rip_")
        tilt = r.id == "tilt"
        if not (rear or tilt or r.id.startswith("angle_")):
            continue
        side = 1 if r.a[1][1] > 0 else -1
        for port in (-1, 1):
            def path(at, pose, r=r, side=side, port=port, rear=rear, tilt=tilt):
                a, b = (np.array(at(*point, base)) for point in (r.a,r.b))
                u = (b-a)/np.linalg.norm(b-a)
                n = np.cross(u,(0,1,0) if not tilt else (-1,0,0))
                n /= np.linalg.norm(n)
                if n[2] < 0:
                    n *= -1
                tap = a + u*(.21+port*.048)
                if rear:
                    start = (v.rear-.018,side*.442,1.304+port*.028)
                    bend = (v.rear-.25,side*.50,1.62+port*.044)
                elif tilt:
                    start = at("swivel",(1.04,.075+port*.025,v.arm[2]+.46),base)
                    bend = a+(-.073,-.03,.15+port*.03)
                else:
                    start = (.278,side*.38,1.20+port*.027)
                    bend = a+(.26,side*.043,.40+port*.04)
                return K.through([start,bend,tap+n*(.136+port*.02),tap+n*(r.r*.85)],.042)
            out.append(Line(f"{r.id}_feed_{1 if port<0 else 2}", "Oil to cylinder",base,path,
                            "dozer_hose",{"r":.009},False))
    return out


def lift_hoses(v, base, rams) -> list:
    """Each lifting cylinder's two hoses: out of the hood beside its pin and along the barrel."""
    s, out = dict(v.n)["big"], []
    for r in rams:
        if not r.id.startswith("lift_"):
            continue
        for k, (f, up) in enumerate(((.20, .0), (.42, .035))):
            def path(at, p, r=r, f=f, up=up):
                A, B = np.array(r.a[1], float), np.asarray(at(*r.b, base), float)
                u = (B - A) / np.linalg.norm(B - A)
                q = np.sign(A[1])
                n = np.array([u[2], 0, -u[0]]) * (1 if u[2] > 0 else -1)          # square to the barrel, ahead and up
                n = n if n[2] > 0 else -n
                P = [A + [-.10 * s - up, -q * .16 * s, .13 * s], A + [-.05 * s - up, -q * .02 * s, .15 * s], A + u * .10 * s + n * (r.r * 1.35 + up * .5), A + u * f * s + n * r.r * 1.22, A + u * (f + .05) * s + n * r.r * .7]
                return [tuple(c) for c in K.through(P, .03)]
            out.append(Line(f"{r.id}_hose_{k + 1}", "Hose to the lifting cylinder", base, path, "hose", {"r": .010}, False))
    return out


def inside(v, base) -> Rig:
    """The frame inside the tracks; the blade turns on its ball, tilts and lifts: six ways."""
    W, h, n = sizes_of(v)
    s = n["big"]
    xh, _y, zh = v.arm
    xb, zb, xe = 1.08 * s, zh - .06 * s, v.face
    ang = swing(xh, zh, xe, None)
    yf = v.width / 2 - v.tyre_w - .075 * s                            # the frame's two beams, just inside the tracks
    nodes = [Node("blade_frame", "Blade's frame", base, (xh, 0, zh), "y", lambda p, at: ang(p["raise"])), Node("swivel", "Blade turned", "blade_frame", (xb, 0, zb), "z", lambda p, at: p["angle"]), Node("blade", "Blade", "swivel", (xb, 0, zb), "x", lambda p, at: p["tilt"])]
    back = xe - .30 * h - .14 * s
    yt = yf + .055 * s
    puts = [Put("dozer_frame", {"sizes": (round(xb - xh, 3), round(zb - zh, 3), round(yf, 3), round(.64 * s - xh, 3)), "r": round(.05 * s, 3)}, "blade_frame", (xh, 0, zh), "arm"),
            Put("swivel_mast", {"high": round(.60 * s, 3), "r": round(.05 * s, 3)}, "swivel", (xb, 0, zb), "arm"),
            Put("dozer_blade", {"sizes": (round(W, 3), h, round(xe - xb, 3), round(zb, 3)), "bend": 0.0, "high": h}, "blade", (xb, 0, zb), "tool"),
            Put("blade_ears", {"points": tuple((round(back - .09 * s - xb, 3), q * yt, round(.17 * s, 3), round(behind(h, xe, zb + .17 * s) + .006 - xb, 3)) for q in BOTH), "r": round(.034 * s, 3)}, "blade", (xb, 0, zb), "arm"),
            Put("tilt_ear", {"high": round(.60 * s, 3), "long": round(.60 * s, 3), "r": round(.034 * s, 3), "sizes": (round(back - xb, 3),)}, "blade", (xb, 0, zb), "arm")]
    xl, yl, zl = lift_at(v)
    rams = [Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, (xl, q * yl, zl)), ("blade_frame", (.74 * s, q * (yf - .115 * s), zh + .13 * s)), .052 * s) for q, t in ((1, "left"), (-1, "right"))]
    rams += [Ram(f"angle_{t}", f"Turning cylinder, {t}", ("blade_frame", (-.25 * s, q * (yf - .01 * s), zh + .24 * s)), ("blade", (back - .09 * s, q * yt, zb + .17 * s)), .042 * s, (0, 0, 1)) for q, t in ((1, "left"), (-1, "right"))]
    rams.append(Ram("tilt", "Tilting cylinder", ("swivel", (xb + .02 * s, -.24 * s, zb + .60 * s)), ("blade", (back - .10 * s, .60 * s, zb + .60 * s)), .048 * s, (1, 0, 0)))
    lines = [hose(f"blade_hose_{k + 1}", "Hose to the blade", base, (base, (v.nose + .01, (.10 + .07 * k) * s, zh + .42 * s)), (1, 0, .2), ("swivel", (xb - .04 * s, (.05 + .05 * k) * s, zb + .52 * s)), (-1, 0, .5), .012, 1.03) for k in range(2)]
    # 435 mm between the two corners of a 3.25 m blade (D61EX, dimension B).
    limit = 7.7 if v.lifts == 19 else 7.5
    moves = [Move("raise", MOVES[0].label, -n["down"], n["up"], "m", .005, .30),
             Move("angle", MOVES[1].label, -24.0, 24.0), Move("tilt", MOVES[2].label, -limit, limit, "°", .1)]
    marks = [("blade", (x, q * W / 2, z)) for q in BOTH for x, z in ((xe, 0.0), (xe - .02 * h, h))]
    return Rig(moves, nodes, puts, rams, lines + lift_hoses(v, base, rams) + circuits(v, base, rams), ("blade", (xe, 0, .02)), marks)


def outside(v, base) -> Rig:
    """Two arms outside the tracks push a blade whose wings stand forward; it lifts and tilts."""
    W, h, n = sizes_of(v)
    s = n["big"]
    xh, zh = -.46 * v.wheelbase, 1.0 * v.tyre_r
    xe, xb, zb = v.face + .06 * s, 1.30 * s, .30 * s
    ang = swing(xh, zh, xe, None)
    ya = v.width / 2 + .075 * s + .03
    back = xe - .30 * h - .14 * s
    side = max(0, ya - .36 * W) * math.tan(math.radians(20)) + .006 - xb       # its wings stand forward
    pin = (back - .06 * s, .30 * s)
    nodes = [Node("blade_frame", "Blade", base, (xh, 0, zh), "y", lambda p, at: ang(p["raise"])), Node("blade", "Blade tilted", "blade_frame", (xb, 0, zb), "x", lambda p, at: p["tilt"])]
    puts = [Put("dozer_blade", {"sizes": (round(W, 3), h, round(xe - xb, 3), round(zb, 3)), "bend": 20.0, "high": h}, "blade", (xb, 0, zb), "tool"),
            Put("blade_ears", {"points": tuple((round(back - .09 * s - xb, 3), q * y, round(z * s, 3), round(behind(h, xe, zb + z * s) + .006 - xb, 3)) for q in BOTH for y, z in ((round(v.arm_wide + .10 * s, 3), .14),)), "r": round(.036 * s, 3)}, "blade", (xb, 0, zb), "arm")]
    rams, L = [], math.hypot(pin[0] - xh, pin[1] - zh)
    a0 = math.degrees(math.atan2(pin[1] - zh, pin[0] - xh))
    for q, t in ((1, "left"), (-1, "right")):
        def value(p, at, q=q):
            P = at("blade", (pin[0], q * ya, pin[1]), base)
            return math.degrees(math.atan2(P[2] - zh, P[0] - xh)) - a0
        puts.append(Put("trunnion", {"long": round(ya + .02 - (v.width - v.tyre_w) / 2, 3), "r": round(.07 * s, 3)}, base, (xh, q * (v.width - v.tyre_w) / 2, zh), "arm", (1, q)))
        nodes.append(Node(f"push_{t}", f"Push arm, {t}", base, (xh, q * ya, zh), "y", value))
        puts.append(Put("push_arm", {"long": round(L, 3), "sizes": (round(pin[0] - xh, 3), round(pin[1] - zh, 3)), "high": round(.27 * s, 3), "wide": round(.12 * s, 3), "r": round(.05 * s, 3)}, f"push_{t}", (xh, q * ya, zh), "arm", (1, q)))
        rams.append(Ram(f"tilt_{t}", f"Tilting cylinder, {t}", (f"push_{t}", (xh + .42 * (pin[0] - xh), q * ya, zh + .42 * (pin[1] - zh) + .20 * s)), ("blade", (back - .09 * s, q * ya, zb + .56 * h)), .046 * s))
        puts.append(Put("blade_ears", {"points": ((round(back - .09 * s - xb, 3), q * round(ya, 3), round(.56 * h, 3), round(behind(h, xe, zb + .56 * h) + side, 3)), (round(pin[0] - xb, 3), q * round(ya, 3), round(pin[1] - zb, 3), round(behind(h, xe, pin[1]) + side, 3))), "r": round(.036 * s, 3)}, "blade", (xb, 0, zb), "arm"))
        xl, yl, zl = lift_at(v)
        rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, (xl, q * yl, zl)), ("blade", (back - .09 * s, q * round(v.arm_wide + .10 * s, 3), zb + .14 * s)), .055 * s))
    moves = [Move("raise", MOVES[0].label, -round(n["down"], 2), round(n["up"], 2), "m", .01, .30), Move("tilt", MOVES[2].label, -4.0, 4.0, "°", .5)]
    w = (W * .14) * math.tan(math.radians(20))
    marks = [("blade", (x + w, q * W / 2, z)) for q in BOTH for x, z in ((xe, 0.0), (xe - .02 * h, h))]
    return Rig(moves, nodes, puts, rams, lift_hoses(v, base, rams), ("blade", (xe, 0, .02)), marks)


MOVES = (Move("raise", "Blade's edge at", -.80, 1.50, "m", .005, .30), Move("angle", "Blade turned", -24.0, 24.0), Move("tilt", "Blade tilted", -7.7, 7.7, "°", .1))


@drawn
def frame(v):
    """The frame inside the tracks, from its hinge at 0: ``sizes`` = (x, z of the ball, half width, x where it runs in)."""
    (xb, zb, y, xf), r = v.sizes, v.r
    s = r / .05
    w, h = .055 * s, .10 * s
    o = [(-.10 * s, y - w), (xf - .14 * s, y - w), (xb - .32 * s, .11 * s), (xb - .32 * s, -.11 * s), (xf - .14 * s, -y + w), (-.10 * s, -y + w), (-.10 * s, -y - w), (xf, -y - w), (xb - .13 * s, -.17 * s), (xb - .13 * s, .17 * s), (xf, y + w), (-.10 * s, y + w)]
    rr = np.array([.02, .20, .10, .10, .20, .02, .02, .24, .10, .10, .24, .02]) * s
    side = [(-.12 * s, -h), (xf, zb - h), (xb + .1, zb - h), (xb + .1, zb + h), (xf, zb + h), (-.12 * s, h)]
    M = X.K.m3.Manifold.extrude(X.K.m3.CrossSection([K._ccw(rounded(o, rr, pick(8, 3, 1)))]), 2.0).translate((0, 0, -1.0)) ^ X.prism(X.cross(side), SIDE, -2, 2)
    out = [X.solid("BLADE FRAME", "body", M, 34)]
    if X.near():
        out += X.flat([X.boss("FRAME EYE", (0, q * y, 0), .075 * s, 2.0 * r) for q in BOTH] + [X.pin("FRAME PIN", (0, q * y, 0), .085 * s, r, q, 90) for q in BOTH])
        for q in BOTH:                                                # ears for the lifting and the turning cylinders
            xl, zl = .74 * s - v.sizes[0] * 0 + 1.35 * s, .13 * s
            out += [X.slab("CYLINDER EAR", "body", rounded([(xl - .09 * s, 0), (xl + .09 * s, 0), (xl + .05 * s, zl + .055 * s), (xl - .05 * s, zl + .055 * s)], .04 * s, pick(4, 1, 1)), SIDE, *sorted((q * (y - .115 * s + d * .052 * s - .010), q * (y - .115 * s + d * .052 * s + .010))), 0) for d in BOTH]
            out += X.flat(X.pin("CYLINDER PIN", (xl, q * (y - .115 * s), zl), .085 * s, .028 * s, -q, 90))
            xa = 1.10 * s
            out += [rbox("CYLINDER EAR", "body", (.13 * s, .09 * s, .018 * s), (xa - .015 * s, q * (y - .01 * s), .24 * s + d * .070 * s), 0, 0) for d in BOTH]
            out += [rbox("CYLINDER EAR", "body", (.05 * s, .09 * s, .30 * s), (xa - .10 * s, q * (y - .01 * s), .18 * s), 0, 0), tube("CYLINDER PIN", "castiron", [(xa, q * (y - .01 * s), .15 * s), (xa, q * (y - .01 * s), .33 * s)], .028 * s, pick(14, 7, 4))]
        out += [X.turned("BALL", "worn", [(0, -.10 * s), (.075 * s, -.09 * s), (.105 * s, -.04 * s), (.105 * s, .04 * s), (.075 * s, .09 * s), (0, .10 * s)], pick(24, 12, 6)).moved(UP, (xb, 0, zb)), tube("BALL", "castiron", [(xb - .16 * s, 0, zb), (xb, 0, zb)], .055 * s, pick(18, 8, 5))]
    m = Model(out)
    m.boxes = [((xf, .11 * s, .2 * s), (xf / 2, q * y, 0)) for q in BOTH]
    return m


@drawn
def mast(v):
    """On the ball: the upright the tilting cylinder pushes from; it turns with the blade but does not tilt."""
    h, r = v.high, v.r
    s = r / .05
    o = rounded([(-.20 * s, .108 * s), (.20 * s, .108 * s), (.10 * s, h + .05 * s), (-.30 * s, h + .05 * s), (-.30 * s, h - .06 * s)], [.05 * s, .05 * s, .06 * s, .05 * s, .06 * s], pick(5, 2, 1))
    out = [X.slab("SWIVEL", "castiron", o, FRONT, -.085 * s, -.060 * s, pick(.004, 0, 0), seg=1), X.slab("SWIVEL", "castiron", o, FRONT, .100 * s, .125 * s, pick(.004, 0, 0), seg=1),
           rbox("SWIVEL", "castiron", (.20 * s, .30 * s, .07 * s), (.02 * s, 0, .142 * s), 0, 0)]
    if X.near():
        out.append(tube("CYLINDER PIN", "castiron", [(-.095 * s, -.24 * s, h), (.135 * s, -.24 * s, h)], .026 * s, pick(14, 7, 4)))
    return Model(out)


@drawn
def tilt_ear(v):
    """On the blade's back: the ear the tilting cylinder pushes."""
    (back,), r, s = v.sizes, v.r, v.r / .034
    out = [X.turned("BLADE SOCKET", "castiron", [(0, .112 * s), (.08 * s, .112 * s), (.10 * s, .14 * s), (.12 * s, back + .02 * s), (0, back + .02 * s)], pick(24, 10, 5)).moved(AHEAD)]
    x = back - .10 * s
    o = lambda: rounded([(v.long - .055 * s, v.high - .055 * s), (v.long + .055 * s, v.high - .055 * s), (v.long + .055 * s, v.high + .055 * s), (v.long - .055 * s, v.high + .055 * s)], .045 * s, pick(6, 2, 1))        # noqa: E731
    out += [X.slab("PIN EAR", "castiron", o(), FRONT, x + d - .009 * s, x + d + .009 * s, 0) for d in (-.060 * s, .060 * s)]
    out += [rbox("PIN EAR", "castiron", (.20 * s, .024 * s, .13 * s), (x + .035 * s, v.long + .066 * s, v.high), 0, 0), tube("CYLINDER PIN", "castiron", [(x - .075 * s, v.long, v.high), (x + .075 * s, v.long, v.high)], .026 * s, pick(14, 7, 4))]
    return Model(out)


@drawn
def trunnion(v):
    """The stub on the track's frame a push arm turns on; outwards from the frame's middle."""
    L, r, k = v.long, v.r, v.r / .07
    return Model([X.turned("TRUNNION PIN", "castiron", [(0, .10 * k), (1.7 * r, .10 * k), (1.7 * r, .215 * k), (r * 1.05, .245 * k), (r * .75, .26 * k), (r * .75, L), (0, L)], pick(28, 12, 6))])


@drawn
def push_arm(v):
    """A push arm drawn from its ball on the track frame to its pin at the blade."""
    L, h, w, r, (dx, dz) = v.long, v.high / 2, v.wide / 2, v.r, v.sizes
    s = r / .05
    a = math.atan2(dz, dx)
    o = rounded([(-1.6 * r, -1.6 * r), (.25 * L, -h), (L - .30 * s, -h), (L + 1.6 * r, -1.6 * r), (L + 1.6 * r, 1.6 * r), (L - .30 * s, h), (.25 * L, h), (-1.6 * r, 1.6 * r)], [1.5 * r, .3 * s, .2 * s, 1.5 * r, 1.5 * r, .2 * s, .3 * s, 1.5 * r], pick(6, 2, 1))
    out = [X.slab("PUSH ARM", "body", o, SIDE, -w, w, pick(.012, 0, 0), seg=pick(2, 1, 1))]
    if X.near():
        out += X.flat([X.boss("ARM EYE", (0, 0, 0), w + .02 * s, 2.0 * r), X.pin("ARM PIN", (0, 0, 0), w + .035 * s, 1.0 * r, 1, 90, side=(1,)), X.boss("ARM EYE", (L, 0, 0), w * .9, 1.7 * r)])
        x = .42 * L
        z = .20 * s
        out += [X.slab("CYLINDER EAR", "body", rounded([(x - .13 * s, h - .02), (x + .13 * s, h - .02), (x + .05 * s, z + .05 * s), (x - .05 * s, z + .05 * s)], .04 * s, pick(4, 1, 1)), SIDE, d * .066 * s - .010, d * .066 * s + .010, 0) for d in BOTH]
        out += X.flat(X.pin("CYLINDER PIN", (x, 0, z), .085 * s, .028 * s, 1, 90))
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1.0, 0], [math.sin(a), 0, math.cos(a)]])
    return Model([p.moved(R) for p in out])


# --------------------------------------------------------------------------------------------- behind
def ripper(v, base) -> Rig:
    """Teeth on a beam that a parallelogram keeps upright."""
    n = dict(v.n)
    s = n["big"]
    x, z = v.rear - .18 * s, 1.52 * v.tyre_r
    L, up = .92 * s, .46 * s
    lo, hi = -round(.54 * s, 2), round(.48 * s, 2)
    if v.lifts == 19:
        lo, hi = -.665, .56
    zero = z - round(z, 3)
    ang = lambda p, at: -math.degrees(math.asin(max(-1, min(1, (p["rip"] - zero) / L))))      # noqa: E731    (behind: down lifts)
    nodes = [Node("rip_low", "Ripper's lower arms", base, (x, 0, z), "y", ang), Node("rip_top", "Ripper's upper arms", base, (x + .02 * s, 0, z + up), "y", ang), Node("ripper", "Ripper", "rip_low", (x - L, 0, z), "y", lambda p, at: -ang(p, at))]
    W = min(2.0 * s, v.width * .86)
    puts = [Put("rip_mount", {"sizes": (round(up, 3), .55 * s), "r": round(.04 * s, 3), "drop": round(z - v.under - .1, 3)}, base, (x, 0, z), "arm"),
            *(Put("rip_arm", {"long": round(L, 3), "wide": round(q * 2 * s, 3), "r": round(.04 * s, 3), "part": k}, node, at, "arm") for k, (node, at, q) in enumerate((("rip_low", (x, 0, z), .46), ("rip_top", (x + .02 * s, 0, z + up), .20)))),
            Put("rip_beam", {"wide": round(W, 3), "high": round(up, 3), "drop": round(z, 3), "count": n["shanks"], "r": round(.04 * s, 3), "back": 0}, "ripper", (x - L, 0, z), "arm")]
    puts[-1].v.pop("back")
    rams = [Ram(f"rip_{t}", f"Ripper's cylinder, {t}", (base, (x + .11 * s, q * .33 * s, z + up + .40 * s)), ("ripper", (x - L + .02 * s, q * .33 * s, z - .10 * s)), .048 * s) for q, t in ((1, "left"), (-1, "right"))]
    return Rig([Move("rip", RIP[0].label, lo, hi, "m", .005, round(.40 * s, 2))], nodes, puts, rams, circuits(v,base,rams), None, [("ripper", (x - L - .30 * s, q * W / 2, z)) for q in BOTH])


RIP = (Move("rip", "Ripper's teeth at", -.90, .80, "m", .005, .46),)


@drawn
def rip_mount(v):
    """On the machine's back: the two tall plates the arms and cylinders are pinned to."""
    (up, y), r = v.sizes, v.r
    s = r / .04
    out = []
    o = rounded([(.30 * s, -v.drop * .6), (-.03 * s, -.13 * s), (-.10 * s, 0), (-.09 * s, up + .06 * s), (.02 * s, up + .42 * s), (.11 * s, up + .49 * s), (.18 * s, up + .45 * s), (.185 * s, up * .5), (.30 * s, up * .4)], .05 * s, pick(5, 2, 1))
    for q in BOTH:
        out.append(X.slab("RIPPER MOUNT", "body", o, SIDE, *sorted((q * .24 * s, q * .27 * s)), pick(.004, 0, 0), seg=1))
        out.append(X.slab("RIPPER MOUNT", "body", o, SIDE, *sorted((q * .395 * s, q * .425 * s)), pick(.004, 0, 0), seg=1))
    out.append(rbox("RIPPER MOUNT", "body", (.05 * s, .85 * s, up * .4 + v.drop * .5), (.27 * s, 0, (up * .4 - v.drop * .5) / 2), 0, 0))
    for z, x, h in ((0, 0, .46), (up, .02 * s, .31), (up + .40 * s, .11 * s, .46)) if X.near() else ():
        out.append(tube("RIPPER PIN", "castiron", [(x, -h * s, z), (x, h * s, z)], r * .9, pick(18, 9, 5)))
    return Model(out)


@drawn
def rip_arm(v):
    """Two arms backwards from their pins at 0, ``wide`` apart outside, a plate between them."""
    L, w, r = v.long, v.wide / 2, v.r
    t = .035 * r / .04
    o = rounded([(-L - 1.8 * r, -1.8 * r), (1.8 * r, -1.8 * r), (1.8 * r, 1.8 * r), (-L - 1.8 * r, 1.8 * r)], 1.75 * r, pick(7, 2, 1))
    out = [X.slab("RIPPER ARM", "body", o, SIDE, *sorted((q * w, q * (w - t))), pick(.005, 0, 0), seg=1) for q in BOTH]
    out.append(rbox("RIPPER ARM", "body", (L * .5, 2 * w - 2 * t, .03 * r / .04), (-L * .5, 0, 0), 0, 0))
    if X.near():
        out += X.flat([X.pin("RIPPER PIN", (-L, q * (w - t / 2), 0), t, r * .9, q, 90, side=(q,)) for q in BOTH])
    return Model(out)


@drawn
def rip_beam(v):
    """The upright and the beam with its shanks, from the lower arms' pin at 0; the teeth's points at -``drop``."""
    W, up, r, n = v.wide / 2, v.high, v.r, int(v.count)
    s = r / .04
    out = []
    zb = -.02 * s
    out.append(X.slab("RIPPER BEAM", "body", rounded([(-.34 * s, zb - .13 * s), (-.10 * s, zb - .13 * s), (-.10 * s, zb + .13 * s), (-.34 * s, zb + .13 * s)], .03 * s, pick(3, 1, 1)), SIDE, -W, W, pick(.006, 0, 0), seg=1))
    o = rounded([(-.14 * s, zb - .10 * s), (.03 * s, -.07 * s), (.06 * s, 0), (.06 * s, up), (.02 * s, up + .06 * s), (-.05 * s, up + .05 * s), (-.20 * s, zb + .12 * s)], .05 * s, pick(5, 2, 1))
    for q in BOTH:
        for y in (.335, .17):
            out.append(X.slab("RIPPER BEAM", "body", o, SIDE, *sorted((q * (y * s - .055 * s if y < .2 else y * s + .055 * s), q * (y * s - .035 * s if y < .2 else y * s + .075 * s))), 0))
    if X.near():
        out += [tube("RIPPER PIN", "castiron", [(0, -.43 * s, 0), (0, .43 * s, 0)], r * .85, pick(16, 8, 5)), tube("RIPPER PIN", "castiron", [(.02 * s, -.42 * s, -.10 * s), (.02 * s, .42 * s, -.10 * s)], r * .8, pick(16, 8, 5)), tube("RIPPER PIN", "castiron", [(.02 * s, -.24 * s, up), (.02 * s, .24 * s, up)], r * .85, pick(16, 8, 5))]
    d = v.drop
    sh = rounded([(-.16 * s, zb + .24 * s), (-.29 * s, zb + .24 * s), (-.29 * s, -d * .52), (-.24 * s, -d * .80), (-.06 * s, -d + .035 * s), (.02 * s, -d + .02 * s), (.02 * s, -d + .07 * s), (-.10 * s, -d * .76), (-.16 * s, -d * .50)], [.01, .01, .3 * s, .2 * s, .02, .01, .01, .16 * s, .2 * s], pick(6, 2, 1))
    tip = [(-.13 * s, -d + .10 * s), (-.10 * s, -d + .035 * s), (.10 * s, -d), (-.02 * s, -d + .125 * s), (-.09 * s, -d + .16 * s)]
    for y in np.linspace(-W + .06 * s, W - .06 * s, n):
        out += [X.slab("RIPPER SHANK", "castiron", sh, SIDE, y - .030 * s, y + .030 * s, pick(.004, 0, 0), seg=1), X.slab("RIPPER TOOTH", "worn", tip, SIDE, y - .042 * s, y + .042 * s, pick(.004, 0, 0), seg=1)]
        if v.full:
            for q in BOTH:
                yy = y+q*.067*s
                out.append(tube("COTTER","steel",[(-.225*s,yy,zb+.156*s),(-.225*s,yy,zb+.226*s)],.004*s,10))
                out.append(revolve("SHANK WASHER","zinc",[(.017,-.003),(.031,-.003),(.031,.003),(.017,.003)],18,"y",closed=True).moved(t=(-.225*s,y+q*.056*s,zb+.19*s)))
        if X.near():
            out += [rbox("SHANK BOX", "body", (.30 * s, .10 * s, .30 * s), (-.225 * s, y, zb), 0, 0), tube("SHANK PIN", "zinc", [(-.225 * s, y - .075 * s, zb + .19 * s), (-.225 * s, y + .075 * s, zb + .19 * s)], .016 * s, pick(10, 5, 4))]
    return Model(out)


def winch(v, base) -> Rig:
    s = dict(v.n)["big"]
    return Rig([], [], [Put("dozer_winch", {"r": round(.20 * s, 3), "drop": round(1.35 * v.tyre_r - v.under, 3)}, base, (v.rear - .035 * s, 0, 1.35 * v.tyre_r), "arm")], [], [], None, [(base, (v.rear - .50 * s, 0, 1.35 * v.tyre_r))])


@drawn
def winch_drum(v):
    """A winch on the back: its cast case, the drum with its rope, the hook on it."""
    r = v.r
    s = r / .20
    out = [X.slab("WINCH", "body", rounded([(.24 * s, -.26 * s), (.24 * s, .26 * s), (-.06 * s, .28 * s), (-.24 * s, .12 * s), (-.24 * s, -.14 * s), (-.06 * s, -.26 * s)], .07 * s, pick(6, 2, 1)), SIDE, *sorted((q * .27 * s, q * .42 * s)), pick(.010, 0, 0), seg=1) for q in BOTH]
    out.append(rbox("WINCH", "body", (.06 * s, .80 * s, .50 * s), (.21 * s, 0, 0), 0, 0))
    out.append(X.turned("WINCH DRUM", "castiron", [(0, -.268 * s), (.215 * s, -.268 * s), (.215 * s, -.245 * s), (.12 * s, -.245 * s), (.12 * s, .245 * s), (.215 * s, .245 * s), (.215 * s, .268 * s), (0, .268 * s)], pick(36, 16, 7)))
    m = pick(19, 7, 1)
    for i in range(m):
        y = (-.235 + .47 * (i + .5) / m) * s
        w = .47 * s / m / 2
        out.append(X.turned("WIRE ROPE", "worn", [(.12 * s, y - w), (.165 * s, y - w), (.178 * s, y), (.165 * s, y + w), (.12 * s, y + w)], pick(28, 14, 7)))
    if X.near():
        out.append(tube("WIRE ROPE", "worn", K.through([(-.02 * s, .10 * s, -.170 * s), (-.20 * s, .06 * s, -.19 * s), (-.29 * s, .02 * s, -.26 * s), (-.30 * s, 0, -.34 * s)], pick(.01, .03, .1)), .011 * s, pick(8, 5, 3)))
        a = np.radians(np.linspace(90, -160, pick(16, 8, 5)))
        out.append(tube("HOOK", "castiron", [(-.30 * s + .055 * s * math.cos(t) * 1.0, 0, -.44 * s + .055 * s * math.sin(t)) for t in a], .016 * s, pick(10, 5, 3)))
        out.append(tube("HOOK", "castiron", [(-.30 * s, 0, -.33 * s), (-.30 * s, 0, -.385 * s)], .020 * s, pick(10, 5, 3)))
    return Model(out)


ARM = ("n", "arm", "arm_wide", "face", "width", "wheelbase", "tyre_r", "tyre_w", "nose", "deck", "seat", "room", "rear", "lifts")
WIDE = (Number("wide", "Blade's width", 2.2, 5.6, .01),)
STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0, "rip": 1.0}, "out": {"raise": (0.0,), "angle": (24.0,), "tilt": (3.0,), "rip": (-.3,)}}
MODULES = (
    Body("dozer", "Today's", body(NOW), weight=5, version=2, asks=ASKS, full=True, fields=(*_service.COVERS, Number("boxes", "Side lockers open (Full)", 0., 100., 1., "%"))), Body("dozer_old", "Of the eighties", body(OLD), weight=1, asks=ASKS),
    Arm("dozer_blade", "Blade that turns, tilts and lifts", None, weight=4, asks=ARM, work=light, rig=inside, moves=MOVES, head="blade", stands=STANDS, digs=True, fields=WIDE),
    Arm("dozer_push", "Blade on arms outside the tracks", None, weight=2, asks=ARM, work=work, rig=outside, moves=(MOVES[0], MOVES[2]), head="blade", stands=STANDS, digs=True, fields=WIDE),
    Shape("dozer_blade", "Blade", blade, asks=("sizes", "bend", "high")), Shape("blade_ears", "Ears on the blade", blade_ears, asks=("points", "r")), Shape("dozer_frame", "Blade's frame", frame, asks=("sizes", "r")), Shape("swivel_mast", "Upright on the ball", mast, asks=("high", "r")),
    Shape("tilt_ear", "Tilting cylinder's ear", tilt_ear, asks=("sizes", "high", "long", "r")), Shape("trunnion", "Push arm's stub", trunnion, asks=("long", "r")), Shape("push_arm", "Push arm", push_arm, asks=("sizes", "long", "high", "wide", "r")),
    Extra("ripper", "Ripper behind", None, weight=3, asks=ARM + ("under",), rig=ripper, moves=RIP), Extra("winch", "Winch behind", None, weight=1, asks=ARM + ("under",), rig=winch),
    Shape("rip_mount", "Ripper's mount", rip_mount, asks=("sizes", "r", "drop")), Shape("rip_arm", "Ripper's arms", rip_arm, asks=("long", "wide", "r")), Shape("rip_beam", "Ripper's beam", rip_beam, full=True, asks=("wide", "high", "drop", "count", "r")),
    Shape("dozer_hose", "Oil hose with fittings", work_hose, full=True, asks=("points","r")),
    Shape("dozer_winch", "Winch", winch_drum, asks=("r", "drop")))
