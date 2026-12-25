"""Exhaust extraction: a rail under the ceiling with a trolley (``trolley`` = where along it), a hose of constant length on its balancer and the funnel for the
tail pipe. ``height`` = the funnel: parked high, or pulled down to a pipe."""
from __future__ import annotations

import numpy as np

from . import Kind, Lift, Number
from . import _kit as K


def _size(label, long, r, hose):
    return {"label": label, "load": 0, "long": long, "r": r, "hose": hose}


SIZES = {"5": _size("5 m, hose 100 mm", 5.0, .052, 5.6), "10": _size("10 m, hose 150 mm", 10.0, .078, 5.8)}

SADDLE = 14 + 4                                                            # the hose's point on top of the saddle


class ExhaustRail(Lift):
    def setup(self):
        n = self.n
        self.L, self.top = float(self.sp.get("length") or n["long"]), float(self.sp["under"])
        self.low, self.high = .32, min(2.1, self.top - 1.6)
        self.x = min(self.L / 2 - .4, max(-self.L / 2 + .4, self.sp["trolley"]))
        self.hose = None
        P = self._hose(self.low)                                                                        # so long that its bow stays off the floor with the funnel down
        self.hose = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())

    def end(self, h):
        return np.array([self.x + 1.15, 0, h])

    def nodes(self, h):
        P = self._hose(h)
        d = P[-1] - P[-2]
        d /= np.linalg.norm(d)
        x = np.array([-d[1], d[0], 0]) if np.hypot(d[0], d[1]) > 1e-6 else np.array([0, 1., 0])
        x /= np.linalg.norm(x)
        F = np.stack([x, np.cross(d, x), d], 1)                                                       # z along the hose, out of its end
        return {"trolley": K.at(self.x, 0, self.top - .22), "funnel": K.at(*P[-1], F), "saddle": K.at(*P[SADDLE])}

    def _hose(self, h):
        """From the trolley down in a slack bow to the saddle on its rope, over it, and down to the funnel: always ``hose`` long."""
        a, e, q = np.array([self.x - .12, 0, self.top - .36]), self.end(h), .17
        s = np.array([self.x + .62, 0, max(1.45, min(self.top - .95, h + 1.05))])                      # the middle of the saddle's bow
        over = K._arc(s, (-1, 0, 0), (0, 0, 1), q, 0, np.pi, 9)
        gap = float(np.linalg.norm(e - over[-1]))
        second = K.sag(over[-1], e, gap * 1.06, 9)
        size = [float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) for p in (over, second)]
        r = (over[0][0] - a[0]) / 2
        want = more = self.hose - sum(size) if self.hose else a[2] + over[0][2] + np.pi * r - 2 * (.45 + r)
        for _ in range(3):                                                                             # drawn in pieces it is a little shorter: put that back
            first = K.loop(a, over[0], more, 13)
            more += want - float(np.linalg.norm(np.diff(first, axis=0), axis=1).sum())
        return np.concatenate([first, over[1:], second[1:]])

    def lines(self, h):
        P = self._hose(h)
        q = P[SADDLE] + [0, 0, self.n["r"] + .03]
        return [K.Line("EXHAUST HOSE", "spiral", self.n["r"], P), K.Line("BALANCER ROPE", "rope", .003, np.array([[self.x + .62, 0, self.top - .40], q]), True)]

    def shapes(self, b):
        L, z = self.L / 2, self.top
        if b.light:
            b.box("RAIL", "alu", -L, L, -.09, .09, z - .22, z - .02)
        else:                                                                                                  # a hollow profile with rubber lips below
            o = [(-.085, z - .20), (-.085, z - .03), (-.06, z), (.06, z), (.085, z - .03), (.085, z - .20), (.022, z - .22), (.022, z - .213), (.078, z - .195), (.078, z - .034), (.057, z - .007),
                 (-.057, z - .007), (-.078, z - .034), (-.078, z - .195), (-.022, z - .213), (-.022, z - .22)]
            b.plate("RAIL", "alu", o[::-1], K.FRONT, -L, L, 0)
            for s in (1, -1):
                b.box("RAIL LIP", "rubber", -L, L, s * .021, s * .001, z - .222, z - .214, 0)
            for x in np.arange(-L + .4, L, 2.2):
                b.box("RAIL HANGER", "galv", x - .02, x + .02, -.10, .10, z, z + .012, .002)
                b.rod("HANGER ROD", "zinc", (x, 0, z), (x, 0, z + .30), .006)
        for x in (-L, L):
            b.box("RAIL END", "dark", x - .012, x + .012, -.092, .092, z - .225, z + .004, .004)
        r = self.n["r"]
        b.rod("DUCT", "galv", (-L + .30, 0, z - .005), (-L + .30, 0, z + .42), .10, 24 if b.close else 14 if b.near else 8)
        with b.on("trolley"):
            b.box("TROLLEY", "dark", -.26, .74, -.075, .075, -.055, -.012, .008)
            b.rod("TROLLEY SPIGOT", "galv", (-.12, 0, -.05), (-.12, 0, -.145), r * .97, 24 if b.close else 14 if b.near else 8)
            b.rod("BALANCER", "red", (.62, -.045, -.12), (.62, .045, -.12), .070)
            if b.near:
                b.box("BALANCER HOOK", "zinc", .61, .63, -.006, .006, -.08, -.04, .001)
                for x in (-.22, .70):
                    for s in (1, -1):
                        b.rod("TROLLEY WHEEL", "plastic", (x, s * .030, .012), (x, s * .060, .012), .022)
        with b.on("saddle"):
            if b.near:
                b.box("SADDLE", "dark", -.09, .09, -r * .8, r * .8, -r - .016, -r - .004, .003)
            for k in (-1, 1) if b.near else ():
                b.turn("HOSE CLAMP", "zinc", [(r + .002, -.012), (r + .006, -.012), (r + .006, .012), (r + .002, .012)], (k * .05, 0, 0), (1, 0, 0), closed=True)
        with b.on("funnel"):
            c = b.close
            b.turn("FUNNEL", "rubber", [(r * .95, -.05), (r * 1.10, -.05), (r * 1.12, .05), (r * 1.60, .16), (r * 1.62, .26), (r * 1.55, .26), (r * 1.52, .165), (r * 1.02, .055)], n=22 if c else 12 if b.near else 7, closed=True)
            if b.near:
                b.turn("FUNNEL CLAMP", "zinc", [(r * 1.10, -.035), (r * 1.17, -.035), (r * 1.17, -.018), (r * 1.10, -.018)], closed=True)
                b.tube("FUNNEL GRIP", "black", K.rounded_line([(r * 1.12, 0, .02), (r * 2.2, 0, .02), (r * 2.2, 0, .17), (r * 1.55, 0, .17)], .02), .010)

    def takes(self):
        return {}


KIND = Kind("exhaust_rail", "Exhaust hose on a rail", "beside", SIZES, ExhaustRail, "5", (), (Number("length", "Rail length", None, 2.5, 20.0), Number("under", "Rail hangs at", 4.2, 3.0, 7.0),
                                                                                       Number("trolley", "Trolley stands at", 0.0, -9.6, 9.6)), (), "RAL 7016")
