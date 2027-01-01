"""A boat lift with slings (task 0889e): 25 to 1,000 tonnes. A frame open at its front, so that a bow or a mast passes; hoists on the two top beams, slings
under the hull. Sizes: ``tasks/0889/REF-heavy.md`` part 3; between the sheets' rows they are worked out, and say so.
"""
from __future__ import annotations

import math

import numpy as np

from .. import slings
from ._loads import hull_mesh
from ._steel import BED, GREY, STEEL, TOP, Bench, badge, cab, engine_house, girder, gusset, joint, ladder, lettering, railing, rbox, revolve, slab, tube, walkway, winch
from ._straddle import CRAB, RADIUS, Corner, Number, Straddle, between, machine, one, shape, wheels_field
from . import _wheels                                                                         # noqa: F401 – brings the wheel set

# tonnes: inside width, clear height, wheelbase, own weight. 35 t and 1,100 t from data sheets, between them worked out
ROWS = ((25, 4.7, 5.0, 5.0, 9), (35, 5.18, 5.49, 5.64, 11.9), (100, 7.7, 8.5, 9.0, 36), (300, 11.0, 12.0, 14.0, 105), (1100, 16.5, 19.5, 23.5, 390))
# up to so many tonnes: wheel sets a corner, wheels in each, radius, width of the tyre
WHEELS = ((60, 1, 1, .62, .44), (130, 1, 2, .72, .50), (330, 2, 2, .82, .56), (600, 3, 2, .95, .62), (1000, 4, 2, 1.02, .68))
SLINGS = ((40, 2), (110, 4), (220, 6), (420, 8), (700, 12), (1001, 16))
HULL = {"motor": (3.35, .165, .185), "sail": (3.35, .125, .16)}          # width in length, depth in length; tonnes a cubic metre of their product


class Layout(Straddle):
    def work(self, got):
        S = got["tonnes"] if got["tonnes"] is not None else 100
        W, H, B, own = between(S, ROWS)
        step = lambda x, s: round(round(x / s) * s, 3)           # noqa: E731
        W, H, B = self.auto("width", step(W, .1)), self.auto("height", step(H, .1)), self.auto("wheelbase", step(B, .1))
        self.many = S > 420
        self.tonnes, self.own = S, round(own, 1)
        got["tonnes"] = S
        _m, sets, n, r, tw = next(q for q in WHEELS if S <= q[0])
        gap = tw + max(.34, .30 * r) + .10 if n == 2 else 0.0
        over = gap + tw if n == 2 else tw + .30
        k = S ** (1 / 3) / 100 ** (1 / 3)                         # how stout it is, 1 = 100 t
        leg = (.62 * k ** .9, .52 * k ** .9)                      # a leg: along, across
        yT = round(W / 2 + max(over / 2 - .10 * min(1, k), leg[1] / 2), 3)
        pitch = 2 * r + .22 if sets > 1 else 0.0
        ring = round(2 * r + (.42 if n == 1 else .30) + .10 * k, 3)
        low = .55 * k ** .9                                      # the side beam's height
        zl = ring + low / 2 + (.30 * k if sets > 1 else 0)         # its middle
        top = (.44 * k ** .9, .74 * k ** .9)                      # the top beam: across, high
        zt = H + top[1] / 2
        self.x0, self.x1 = -B - (sets - 1) * pitch / 2 - r - .30, (sets - 1) * pitch / 2 + r + .30
        self.wide, self.high = round(2 * yT + over + 1.4 + .55 * k, 3), round(zt + top[1] / 2 + (.25 if S < 60 else 1.20) + (.92 * k if S >= 200 else 0), 3)
        if B < (sets * pitch if sets > 1 else 2 * r) + 1.5:
            self.clash(f"The wheels of front and rear touch: from {math.ceil(((sets * pitch if sets > 1 else 2 * r) + 1.5) * 2) / 2:g} m from front to rear it works", "wheelbase")
        for e, x in (("f", 0.0), ("r", -B)):
            for i in range(sets):
                for s in (1, -1):
                    self.corners.append(Corner(f"corner_{e}{'l' if s > 0 else 'r'}{i + 1 if sets > 1 else ''}", round(x + ((sets - 1) / 2 - i) * pitch, 3), s * yT, s))
        rr = min(.42 * r + .12, .60)
        self.stand(got, dict(r=r, w=tw, n=n, gap=gap, ring=ring, rr=rr, solid=0, guard=1 if sets == 1 else 0), driven=(lambda c: c.x < -B / 2) if S <= 130 else (lambda c: True))
        with_cab = got["driver"] == "cab"
        self.put("boat_lift_frame", "frame", (0, 0, 0), W=W, H=H, B=B, y=yT, leg=leg, low=low, zl=zl, top=top, zt=zt, ring=ring, rr=rr, sets=sets, pitch=pitch, r=r, over=over, k=k, S=S, cab=with_cab, arch=S >= 200)
        if with_cab:
            self.put("boat_lift_cab", "cab", (.10, yT + max(leg[1], low * .6) / 2 + .72, max(zl - low / 2 - .3, .5)), (1, 1))
        # --- what hangs
        self.blocks = max(.13, min(.30, .17 * k))                # a sheave's radius
        r_, yb = self.blocks, round(W / 2 - .12 * k, 3)
        zu = H - 1.9 * r_                                        # the upper blocks' pin
        count = round(got["slings"]) if got["slings"] is not None else next(c for m, c in SLINGS if S <= m)
        got["slings"] = count
        half, wide, deep = self._boat(got, S, W, H)
        self.reach = (-.72 * k, -B + .80 * k)                    # where a block can stand on the top beam
        web = got["web"] = got["web"] if got["web"] is not None else .15 if S <= 40 else .20 if S <= 150 else .25 if S <= 500 else .30
        least = max(web + .12, 2.4 * r_)
        if count > 1 and (self.reach[0] - self.reach[1]) / (count - 1) < least:
            self.clash(f"{count} slings have no room side by side on beams of {B:g} m: at most {int((self.reach[0] - self.reach[1]) / least) + 1}", "slings", "wheelbase", "web")
        self._slings(got, count, web, k, zu, yb, deep, B, r_)

    def _boat(self, got, S, W, H):
        kind = got["load"]
        self.boat = None
        if kind not in HULL:
            return 0, 0, 0
        ratio, d, w = HULL[kind]
        want = .80 * S                                           # tonnes; a boat lift seldom carries all it may
        long = (want / w * ratio / d) ** (1 / 3)
        wide = min(long / ratio, W - 1.0 * (S / 100) ** (1 / 3) - .1)
        deep = d * long
        keel = .115 * long if kind == "sail" else 0.0
        self.boat = dict(kind=kind, long=round(long, 2), wide=round(wide, 2), deep=round(deep, 2), keel=round(keel, 2), under="castiron" if kind == "sail" else "red_hose", tonnes=want)
        return long / 2, wide, deep

    def _slings(self, got, n, web, k, zu, yb, deep, B, r_):
        bot, lift = self.boat, got["lift"]
        front, back = self.reach
        self.lines = []
        if got.get("hull") is not None:                              # a hull of the user's, worked out from its shape: lines as they hang on it
            self.lines = [dict(x=q[0], line=[tuple(p) for p in q[1]]) for q in got["hull"]["slings"]]
            base = 0.0
            zb = max(p[1] for q in self.lines for p in q["line"])
            room = zu - zb - 2.9 * r_
            up = min(lift if lift is not None else min(.6, room), max(0.0, room))
            if lift is not None and lift > room + 1e-6:
                self.clash(f"This hull hangs at most {max(0.0, room):.1f} m higher: then the blocks meet", "lift")
            got["lift"], self.hang, base = round(up, 3), zb + up, up
        elif bot is not None:
            above = zu - 2.9 * r_ - .15
            sheer = 1.10 * bot["deep"] + .35 * max(.6, k)          # the hang points stand over the deck
            room = above - sheer - bot["keel"]
            up = lift if lift is not None else min(.75, max(.3, room))
            if up > room + 1e-6:
                self.clash(f"This boat is lifted {max(0.0, room):.1f} m at most here: then the blocks meet", "lift", "load")
                up = max(0.0, room)
            got["lift"] = round(up, 3)
            base = up + bot["keel"]
            self.hang = base + sheer
            V, T = hull_mesh(bot["long"], bot["wide"], bot["deep"], bot["kind"])
            V = V + [-B / 2 - .02 * bot["long"], 0, base]
            self.at = (-B / 2 - .02 * bot["long"], 0.0, base)
            xs = self._places(V, T, n, front, back, web, bot)
            self.lines = [dict(x=q["x"], line=q["line"], touches=q["touches"]) for q in slings.fit(V, T, xs, (yb, self.hang), (-yb, self.hang), web, .014)]
        else:                                                    # empty: they hang through in a bow
            up = lift if lift is not None else 1.0
            drop = min(1.05 * yb * 2 * .62, .55 * zu)
            room = zu - 2.9 * r_ - drop
            if up > room + 1e-6:
                self.clash(f"The slings hang {drop:.1f} m deep: their lowest place comes to {room:.1f} m at most", "lift")
                up = room
            got["lift"], self.hang = round(up, 3), up + drop
            t = np.linspace(-1, 1, 21)
            a = 2.05
            z = self.hang - drop + drop * (np.cosh(a * t) - 1) / (math.cosh(a) - 1)
            line = [(round(float(-yb * s), 3), round(float(h), 3)) for s, h in zip(t, z)]
            m = min(.30 * (front - back), 4.5) if n == 2 else .5 * (front - back)
            c = (front + back) / 2
            self.lines = [dict(x=round(c + m - 2 * m * i / (n - 1), 3) if n > 1 else c, line=line) for i in range(n)]
        long = zu - self.hang - 1.40 * r_
        z0 = min(p[1] for q in self.lines for p in q["line"])
        self.moves("hoist", (0, 0, self.hang), "z", -max(0.0, z0 + .5 + 2.0 * k), max(0.0, long - 2.4 * r_))
        self.moves("rope", (0, 0, zu), "z", 0, 0)
        zlow = self.hang + 1.40 * r_                              # the lower blocks' pin
        falls = 2 if k < .85 else 3
        for q in self.lines:
            for s in (1, -1):
                ya, yy = s * yb, s * abs(q["line"][0][0])
                self.put("block", "block", (q["x"], ya, zu), r=r_, n=falls, wide=.16 * falls * r_ / .17 + .06, down=0, axis="x", pin=0)
                self.put("block", "block", (q["x"], yy, zlow), node="hoist", r=r_, n=falls, wide=.16 * falls * r_ / .17 + .06, down=1, axis="x", pin=web + .06)
            w = .13 * falls * r_ / .17
            P = [(round(dx * w / 2 / max(1, falls - 1) * 2, 4), round(s * yb + e * r_ * .86, 4), round(dx * w / 2 / max(1, falls - 1) * 2, 4), round(s * abs(q["line"][0][0]) + e * r_ * .86, 4))
                 for s in (1, -1) for dx in np.arange(falls) - (falls - 1) / 2 for e in (1, -1)]
            self.put("ropes", "rope", (q["x"], 0, zu), node="rope", p=tuple(P), long=round(zu - zlow, 4), r=.009 + .004 * min(1.5, k))
            L = [(y, round(z - self.hang, 4)) for y, z in q["line"]]
            self.put("sling", "sling", (q["x"], 0, self.hang), node="hoist", line=tuple(L), wide=web, thick=.014, eye=.055 if r_ > .16 else .038, mat="white_lamp" if got["slings_look"] == "white" else "mark_green" if got["slings_look"] == "green" else "yellow_hose",
                     pads=_pads(L) if q.get("touches") else ())
        if self.boat and got.get("hull") is None:
            b = {n: v for n, v in self.boat.items() if n != "tonnes"}
            self.put("boat", "load", self.at, node="hoist", **b)

    def _places(self, V, T, n, front, back, web, bot):
        if bot["kind"] == "sail" and n >= 2:                     # before and behind the keel fin
            xm, L = self.at[0], bot["long"]
            a, c = min(front, xm + .24 * L), max(back, xm - .27 * L)
            half = [n - n // 2, n // 2]
            out = [a - i * (web + .5) for i in range(half[0])] + [c + i * (web + .5) for i in range(half[1])][::-1]
            return [round(x, 3) for x in out]
        return slings.places(V, T, n, back, front, web)


def _pads(L):
    """Where a sling bends most on each side of the hull: a short stretch each, as shares of its length."""
    P = np.array(L, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    d = np.diff(P, axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    out = []
    for half in (1, -1):
        turn = [(abs(a[i] - a[i - 1]), s[i]) for i in range(1, len(a)) if (P[i, 0] > 0) == (half > 0) and abs(P[i, 0]) > .1]
        if turn:
            w = sum(t for t, _ in turn)
            c = sum(t * q for t, q in turn) / max(w, 1e-9)
            if w > .15:
                out.append((round(max(0, c - .5) / s[-1], 4), round(min(s[-1], c + .5) / s[-1], 4)))
    return tuple(out)


# --------------------------------------------------------------------------------------------- the frame
def frame(v, d):
    b = Bench(v)
    k, y, B, zl, zt = d.k, d.y, d.B, d.zl, d.zt
    la, lc = d.leg
    ta, th = d.top
    lw = lc * 1.06
    ztop, zlow = zt + th / 2, zt - th / 2
    yt = round(max(y - .30 * k, d.W / 2 + ta / 2 + .02), 3)        # the top beam stands a little further in: the legs lean
    for s in (1, -1):
        # the lower side beam: high in its middle, slimmer over the wheels
        x1, x0 = (d.sets - 1) * d.pitch / 2 + .30 * k + d.rr, -B - (d.sets - 1) * d.pitch / 2 - .30 * k - d.rr
        girder(b, "SIDE BEAM", (x1, s * y, zl), (x0, s * y, zl), (lw, d.low), ribs=5)
        if v.close:
            for x in (-.30 * B, -.70 * B):
                joint(b, (x, s * y, zl), (1, 0, 0), (lw, d.low))
        for xc in (0.0, -B):
            for i in range(d.sets):                              # its feet on the rings
                x = xc + ((d.sets - 1) / 2 - i) * d.pitch
                zf = zl - d.low / 2
                if v.near:
                    if zf - d.ring > .05:
                        b.add(revolve("RING SEAT", BED, [(0, zf + .01), (d.rr * .92, zf + .01), (d.rr * 1.02, d.ring), (0, d.ring)], v.pick(36, 16, 8), "z").moved(t=(x, s * y, 0)))
                    b.add(revolve("RING SEAT", BED, [(0, d.ring + .035), (d.rr * 1.10, d.ring + .035), (d.rr * 1.10, d.ring), (0, d.ring)], v.pick(36, 16, 8), "z").moved(t=(x, s * y, 0)))
                    if v.close:                                  # the drive that turns the wheels, beside the ring
                        q = [revolve("STEER DRIVE", GREY, [(0, .44), (.075, .44), (.085, .42), (.085, .26), (.12, .25), (.12, 0), (0, 0)], 20, "z"), rbox("STEER DRIVE", GREY, (.30, .30, .10), (0, 0, .05), .02, 1)]
                        b.add(*(p.moved(t=(x + (-1 if xc == 0 else 1) * (la * .5 + .75 * k), s * y, zl + d.low / 2 - .02)) for p in q))
        # legs
        for x, e in ((0.0, "f"), (-B, "r")):
            foot, head = (x, s * y, zl + d.low / 2 - .01), (x, s * yt, zlow + .02)
            girder(b, "LEG", foot, head, (la * 1.05, lc), (la * .86, lc * .92), up=(0, 1, 0), ribs=4)
            f = np.array(foot) + (np.array(head) - foot) * .10
            joint(b, f, np.array(head) - foot, (la * 1.03, lc * .99), up=(0, 1, 0))
            for a in (1, -1):
                gusset(b, (x + a * la * .52, s * y, zl + d.low / 2), (a, 0, 0), (0, 0, 1), .55 * k)
            inn = -1 if x == 0 else 1
            gusset(b, (x + inn * la * .43, s * yt, zlow), (inn, 0, 0), (0, 0, -1), .75 * k)
        # the top beam, with its rail for the hoists
        girder(b, "TOP BEAM", (.62 * k + la / 2, s * yt, zt), (-B - .40 * k - la / 2, s * yt, zt), (ta, th), ribs=7)
        if v.near:
            for q in (1, -1):
                b.block("HOIST RAIL", STEEL, (B - la, .05, .05), (-B / 2, s * (yt - ta / 2 - .055) if q > 0 else s * (yt + ta / 2 + .055), zlow + .04), 0, 0)
    # one cross beam, at the rear only: the front is open. The big ones carry it as an arch
    rise = (.9 * k if d.arch else .0)
    xr = -B - .10 * k
    ce = zt + rise * .0
    if d.arch:
        pts = [(xr, yt * a, zt + rise * (1 - a * a)) for a in (1, .5, 0, -.5, -1)]
        for p, q in zip(pts, pts[1:]):
            girder(b, "CROSS BEAM", p, q, (la * .95, th * 1.05), ribs=2)
    else:
        girder(b, "CROSS BEAM", (xr, yt - ta / 2 + .01, ce), (xr, -yt + ta / 2 - .01, ce), (la * .95, th * 1.05), ribs=5)
    for s in (1, -1):
        gusset(b, (xr, s * (yt - ta / 2), zlow), (0, -s, 0), (0, 0, -1), 1.0 * k)
        joint(b, (xr, s * (yt - ta / 2 - 1.05 * k), zt + (rise * (1 - ((yt - ta / 2 - 1.05 * k) / yt) ** 2) if d.arch else 0)), (0, 1, 0) if not d.arch else (0, 1, -s * rise * 1.6 / yt), (la * .95, th * 1.05))
    zc = zt + rise + th * .525
    # engine and pumps on the left beam's outer side, tank and valves on the right one
    L = min(max(2.0, 2.9 * k), B - 2.2 * k - 1.2)
    ey = y + lw / 2 + .06
    ew, eh = min(1.25, .82 * k + .22), min(2.1, 1.02 * k + .55)
    zb = zl - d.low / 2 - .02
    girder(b, "ENGINE BRACKET", (-B / 2 + L * .36, y, zb + .08), (-B / 2 + L * .36, ey + ew, zb + .08), (.16, .16), far=False)
    girder(b, "ENGINE BRACKET", (-B / 2 - L * .36, y, zb + .08), (-B / 2 - L * .36, ey + ew, zb + .08), (.16, .16), far=False)
    engine_house(b, -B / 2 - L / 2, -B / 2 + L / 2, ey, ey + ew, zb + .16, zb + .16 + eh, doors=max(2, round(L / .8)))
    girder(b, "TANK BRACKET", (-B / 2 + .5 * k, -y, zb + .08), (-B / 2 + .5 * k, -ey - .7 * k, zb + .08), (.14, .16), far=False)
    girder(b, "TANK BRACKET", (-B / 2 - .5 * k, -y, zb + .08), (-B / 2 - .5 * k, -ey - .7 * k, zb + .08), (.14, .16), far=False)
    b.block("OIL TANK", "panel_grey", (1.7 * k, .62 * k + .1, .75 * k + .1), (-B / 2, -ey - .36 * k, zb + .16 + .40 * k), .05 if v.close else 0, 2)
    if v.close:
        b.add(revolve("TANK CAP", "black", [(0, .07), (.07, .07), (.08, 0), (0, 0)], 18, "z").moved(t=(-B / 2 + .5 * k, -ey - .36 * k, zb + .21 + .77 * k)))
        for i in range(5):                                       # valve block with its hoses, up over the beam
            x = -B / 2 - .55 * k + i * .13
            b.block("VALVE", STEEL, (.10, .16, .24), (x, -y, zl + d.low / 2 + .12), .008, 1)
            b.add(tube("VALVE HOSE", "black", [(x, -y - .05, zl + d.low / 2 + .22), (x, -y - .25, zl + d.low / 2 + .40), (x + .06, -ey - .12, zl + d.low / 2 + .20), (x + .06, -ey - .20, zb + .8 * k)], .016, 7, spline=4))
    # winches inside the legs' line on the side beams: a drum for the front hoists, one for the rear ones, on each side
    wr = .20 * k + .04
    for s in (1, -1):
        for x in ((-.22 * B - .3 * k), (-.78 * B + .3 * k)):
            winch(b, (x, s * y, zl + d.low / 2 + wr * 1.24), wr, .70 * k + .15, "x")
            xe = -.34 * k if x > -B / 2 else -B + .34 * k                # its rope climbs along the leg to the beam's end sheave
            if v.near:
                b.add(tube("WINCH ROPE", STEEL, [(x, s * (y + wr * .8), zl + d.low / 2 + wr * 1.3), (xe, s * (yt + ta / 2 + .10), zlow - .05)], .010 + .003 * k, v.pick(6, 4, 3)))
                b.add(revolve("LEAD SHEAVE", "castiron", [(.03, .03), (.13 * k + .05, .03), (.11 * k + .05, 0), (.13 * k + .05, -.03), (.03, -.03)], v.pick(24, 10, 6)).moved(t=(xe, s * (yt + ta / 2 + .10), zlow + .02)))
    if v.close:                                                  # pipes along the beams and up a leg
        for i in range(3):
            o = .05 * i
            for s in (1, -1):
                b.add(tube("PIPE", STEEL, [(-.10 * B, s * (y - lw / 2 - .05), zl + .06 + o), (-.90 * B, s * (y - lw / 2 - .05), zl + .06 + o)], .014, 8))
            b.add(tube("PIPE", STEEL, [(-B + la / 2 + .06 + o, y, zl + d.low / 2), (-B + la / 2 * .9 + .06 + o, yt, zlow)], .014, 8))
        for x in np.linspace(-.12 * B, -.88 * B, 7):
            for s in (1, -1):
                b.block("PIPE CLAMP", GREY, (.04, .04, .18), (x, s * (y - lw / 2 - .035), zl + .11), 0, 0)
    # the way up and the platform on the cross beam
    if d.S >= 60:
        xl = -B - la / 2 - .22
        ladder(b, (xl, y, zl + d.low / 2 + .05), ztop + .02, (1, 0, 0), cage=d.S >= 90)
        walkway(b, xr - .36 * k - .40, xr - .36 * k + .18, -yt, yt + .35, zc + .02)
        railing(b, [(xr - .36 * k - .38, yt + .33, zc + .02), (xr - .36 * k - .38, -yt, zc + .02), (xr - .36 * k + .16, -yt, zc + .02), (xr - .36 * k + .16, yt - .4, zc + .02)])
    # words, colours, lamps
    t_ = f"{d.S:g}t"
    hh = min(.55, th * .62)
    for x, look in ((xr - la * .95 / 2 - .012, (-1, 0, 0)), (xr + la * .95 / 2 + .012, (1, 0, 0))):
        lettering(b, t_, (x, -.55 * yt if not d.arch else 0, zt + rise * (0 if not d.arch else 1)), look, hh, board=True)
        badge(b, (x, .50 * yt if not d.arch else 0, zt + (rise if d.arch else 0) - (0 if not d.arch else 0)), look, hh * 1.1) if not d.arch else None
    for s in (1, -1):
        badge(b, (-B * .5, s * (yt + ta / 2 + .015), zt), (0, s, 0), hh * 1.2)
        if v.near:                                               # black and yellow at the lower corners, reflectors
            for x in (x1 + .012, x0 - .012):
                m = 5
                for i in range(m):
                    w = lw / m
                    p = rect_(w, d.low)
                    b.add(slab("CORNER STRIPE", "yellow_hose" if i % 2 else "black", p, TOP, 0, .003, 0).moved(np.array([[0, 0, np.sign(x + B / 2)], [1, 0, 0], [0, 1, 0]]), (x, s * y - lw / 2 + w * (i + .5), zl)))
        for x in (.30 * k + la / 2, -B - .20 * k - la / 2):
            b.lamp("WORK LAMP", f"work_{'f' if x > 0 else 'r'}{'l' if s > 0 else 'r'}", "work", (.10, .22, .16), (x, s * yt, zlow - .12), (-.5 if x > 0 else .5, -.3 * s, -.8), .02, "white_lamp")
        b.lamp("BEACON", f"beacon_{'l' if s > 0 else 'r'}", "beacon", (.13, .13, .17), (.30 * k, s * yt, ztop + .12), (1, 0, 0), .05, "lens_amber")
    return b.done()


def rect_(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def small_cab(v, d):
    b = Bench(v)
    cab(b, (0, 0, 0), (1.35, 1.15, 2.05), (1, 0, 0), side=1, floor=False)
    return b.done()


shape("boat_lift_frame", "Frame", frame)
shape("boat_lift_cab", "Cab", small_cab)


# --------------------------------------------------------------------------------------------- the choices
class Hull:
    """The lines a user's own hull gives the slings: {"slings": [[x, [[y, z], …]], …]} (``straddle.slings_on`` works them out). None = none."""
    id, label, shape, group, sort, unit, lo, hi, step = "hull", "Slings on your hull", True, "What hangs in it", "number", "", 0, 0, 0

    @staticmethod
    def takes(v):
        if v is None:
            return True
        try:
            q = v["slings"]
            return 1 <= len(q) <= 24 and all(len(s) == 2 and isinstance(s[0], (int, float)) and 2 <= len(s[1]) <= 64 and all(len(p) == 2 and all(math.isfinite(float(c)) for c in p) for p in s[1]) for s in q)
        except (TypeError, KeyError, ValueError):
            return False

    @staticmethod
    def on_step(v, how=round):
        return v


_F = (Number("tonnes", "Lifts", 25, 1000, 5, "t", True, "Size"), Number("width", "Inside width", 4.0, 18.0, .1, "m", True, "Size"), Number("height", "Clear height", 4.5, 21.0, .1, "m", True, "Size"),
      Number("wheelbase", "From front to rear wheels", 4.0, 26.0, .1, "m", True, "Size"),
      Number("slings", "Slings", 2, 20, 1, "", True, "Slings"), Number("web", "Width of a sling", .10, .30, .05, "m", True, "Slings"),
      one("slings_look", "Colour of the slings", "Slings", ("yellow", "Yellow", 3), ("white", "White", 3), ("green", "Green", 1)),
      one("load", "It carries", "What hangs in it", ("none", "Nothing", 2), ("motor", "A motor boat", 4), ("sail", "A sailing boat", 3)),
      Number("lift", "Height under it", 0.0, 12.0, .1, "m", True, "What hangs in it"),
      one("driver", "Driven from", "Driver", ("radio", "A radio box, somebody walks beside it", 3), ("cab", "A low cab at the front leg", 2)))
_W = wheels_field("straight", "left", "right", "crab", "cross", "spot")


def fields(sp):
    more = (RADIUS,) if sp.get("wheels") in ("left", "right") else (CRAB,) if sp.get("wheels") == "crab" else ()
    return (*_F, *((Hull,) if sp.get("hull") is not None else ()), _W, *more)


KIND, DESIGN_, FRAME = machine("boat_lift", "Boat lift", "Lifts a boat out of the water in slings and drives off with it: 25 to 1,000 t", Layout, fields, lambda lay: f"Boat lift, {lay.tonnes:g} t",
                               "RAL 5012", order=("slings_look", "driver", "crab", "radius", "lift", "web", "slings", "load", "wheels", "wheelbase", "height", "width", "tonnes"), lead=("tonnes", "load"),
                               lucky={"tonnes": [(35, 3), (50, 3), (75, 3), (100, 4), (200, 2), (300, 2), (500, 1), (800, .5)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
