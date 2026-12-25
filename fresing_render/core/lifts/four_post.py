"""Four-post lifts with tracks, 3.5 – 25 t: the vehicle drives on. One cylinder under the left track pulls four ropes; between the tracks a small second lift
(``jack``) may run, which takes the wheels off the tracks."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift, Number
from . import _kit as K


def _size(label, load, high, low, long, track, gap, inside, post, height, heavy=False):
    return {"label": label, "load": load, "high": high, "low": low, "long": long, "track": track, "gap": gap, "inside": inside, "post": post, "height": height, "heavy": heavy}


SIZES = {  # track: length, width, the gap between them; clear between the posts; a post's side; its height
    "3.5": _size("3.5 t", 3500, 1.80, .150, 4.40, .48, .95, 2.80, .125, 2.12),
    "5": _size("5 t", 5000, 1.995, .180, 5.20, .60, .95, 2.865, .140, 2.32),
    "7": _size("7 t", 7000, 1.90, .200, 6.20, .62, .95, 3.05, .160, 2.30),
    "12": _size("12 t", 12000, 1.75, .260, 8.00, .72, 1.05, 3.25, .240, 2.32, True),
    "17.5": _size("17.5 t", 17500, 1.75, .290, 10.00, .75, 1.05, 3.35, .280, 2.38, True),
    "25": _size("25 t", 25000, 1.75, .320, 11.50, .80, 1.05, 3.45, .320, 2.42, True),
}
CORNERS = (("lf", 1, 1), ("rf", 1, -1), ("lr", -1, 1), ("rr", -1, -1))


class FourPost(Lift):
    def setup(self):
        n, sp = self.n, self.sp
        self.low, self.high, self.hv = n["low"], n["high"], n["heavy"]
        self.L = float(sp.get("length") or n["long"])
        self.yt = n["gap"] / 2 + n["track"] / 2
        self.p = n["post"]
        self.yp, self.xp = n["inside"] / 2 + self.p / 2, self.L / 2 - (.55 if self.hv else .30)
        self.td = self.low - .025 if not self.hv else self.low - .03              # the track's own depth
        self.jx = min(self.xp - .5, max(-self.xp + .5, sp.get("jack_x", -self.xp * .45)))
        self.jh = sp.get("jack", 0.0)
        self.ramp = .95 if not self.hv else 1.30

    def nodes(self, h):
        d = max(0.0, h - self.low)
        out = {"deck": K.at(0, 0, d), "yoke": K.at(-d, self.yt, d)}
        g = min(1.0, d / .35)
        down = -math.asin(min(1, (self.low - .012) / self.ramp))
        for s, sy in (("l", 1), ("r", -1)):                                     # the ramps lie on the floor and stand up as wheel stops
            out["ramp_" + s] = K.at(-self.L / 2, sy * self.yt, h - .008, K.rz(math.pi) @ K.ry(down + g * (math.radians(28) - down) if d else down))
        for i, sx, sy in CORNERS:
            out["catch_" + i] = K.at(sx * self.xp, sy * (self.yp - self.p / 2 - .035), d + .04 - self.low * 0, K.rx(-sy * .22 * K.smooth_saw(d, .10)))
        if self.sp["between"] == "jack":
            out.update(self._jack_nodes(d))
        return out

    def _jack_nodes(self, d, up=None):
        z = d + self.low - self.td * .60
        Lj = self.jl
        s = ((self.jh if up is None else up) * .92 + .035) / (Lj)
        a = math.asin(min(.98, s))
        legs, H = K.scissor("jack.leg", self.jx - Lj / 2, z, Lj, a, 1)
        return {"jack": K.at(self.jx, 0, z), **legs, "jack.top": K.at(self.jx, 0, z + H),
                **K.between("jack.cyl", (self.jx - Lj * .36, 0, z + .012), K.on(legs["jack.leg1a"], (Lj * .66, 0, 0)))}

    @property
    def jl(self):
        return .62 if not self.hv else .80

    def lines(self, h):
        d, out, r = max(0.0, h - self.low), [], .05
        z = d + self.low - self.td * .55
        yb = self.yp - self.p * .1
        xr = self.xp - .02
        for k, (i, sx, sy) in enumerate(CORNERS):
            yk = self.yt + (k - 1.5) * .028                                     # where this rope runs under the left track
            x0 = sx * self.xp
            side = 1 if sy > 0 else -1
            P = [(x0, side * yb, self.n["height"] - .07)]
            P += K._arc((x0, side * (yb - r), z + r), (0, side, 0), (0, 0, -1), r, 0, math.pi / 2, 5).tolist()
            t = 1 if yk < side * yb else -1                                     # which way it runs along the beam
            if sx > 0:
                P += [(x0, yk + t * r, z), (x0 - r, yk, z), (self.yoke0 - d, yk, z)]
            else:
                P += [(x0, yk + t * r, z), (x0 + r, yk, z), (xr, yk, z), *K._arc((xr, yk, z - .04), (0, 0, 1), (1, 0, 0), .04, .2, math.pi, 6).tolist(), (self.yoke0 - d, yk, z - .08)]
            out.append(K.Line("ROPE " + i, "rope", .0055 if not self.hv else .008, np.array(P)))
        zb, x, y = self.low + .05, self.xp - self.p * .95, self.yp                # the oil hose hangs from the front left post's inside, clipped half way up
        up = zb + (self.high - self.low) / 2 + .10
        out.append(K.Line("OIL HOSE", "hose", .011, K.loop((x, y + self.p * .1, up), (x - .09, y - self.p * .2, zb + d), up - zb + math.pi * math.hypot(.09, self.p * .3) / 2 + .01, 9)))
        return out

    @property
    def yoke0(self):
        return self.xp - .16

    def shapes(self, b):
        n, p, hgt = self.n, self.p, self.n["height"]
        for i, sx, sy in CORNERS:
            b.turned(K.at(sx * self.xp, sy * self.yp, 0, np.diag([1., sy, 1])), lambda i=i, sx=sx, sy=sy: self._post(b, sx, sy))
            if b.near:
                with b.on("catch_" + i):
                    b.box("SAFETY CATCH", "red", -.016, .016, -.012, .012, -.055, .05, .003)
        with b.on("deck"):
            self._deck(b)
        with b.on("yoke"):
            b.box("ROPE YOKE", "zinc", self.yoke0 - .03, self.yoke0, -.062, .062, self.low - self.td * .55 - .10, self.low - self.td * .55 + .02, .004)
            b.rod("ROD", "chrome", (self.yoke0 - .02 - self.high - .06, 0, self.low - self.td * .55 - .04), (self.yoke0 - .02, 0, self.low - self.td * .55 - .04), .022 if not self.hv else .032)
        for s in "lr":
            with b.on("ramp_" + s):
                w, R = n["track"] / 2, self.ramp
                b.plate("RAMP", "paint", [(0, -.004), (0, -.05), (R * .5, -.028), (R, -.010), (R, -.001)], K.SIDE, -w + .01, w - .01, .001)
                if b.near:
                    b.rod("RAMP HINGE", "zinc", (0, -w, -.006), (0, w, -.006), .012)
                    for x in np.arange(.12, R - .05, .11 if b.close else .28):
                        b.box("RAMP GRIP", "paint", x - .006, x + .006, -w + .05, w - .05, -.003, .004, .001)
        if self.sp["between"] == "jack":
            self._jack(b)
        # the box with the switches
        x, y = self.xp + p / 2 + .01, self.yp + p * .1
        b.box("SWITCH BOX", "light_grey", x, x + .16, y - .16, y + .16, 1.20, 1.62, .012)
        b.box("OIL UNIT", "dark", x, x + .20, y - .12, y + .12, .55, .95, .015)
        if b.near:
            b.rod("MOTOR", "grey", (x + .10, y, .95), (x + .10, y, 1.13), .065)
            b.rod("MAIN SWITCH", "red", (x + .16, y + .07, 1.52), (x + .185, y + .07, 1.52), .026)
            for k, m in enumerate(("green_lamp", "label", "black")):
                b.rod("SWITCH", m, (x + .16, y - .06, 1.55 - .07 * k), (x + .178, y - .06, 1.55 - .07 * k), .014)
            b.tube("CONDUIT", "cable", [(x + .05, y + .09, 1.2), (x + .06, y + .10, 1.1), (x + .10, y + .07, 1.05)], .009, spline=4)
            b.box("LABEL", "label", x + .16, x + .161, y - .11, y + .12, 1.24, 1.33, 0)

    def _post(self, b, sx, sy):
        """One post at the origin, open towards the vehicle (−y)."""
        p, hgt, h2 = self.p, self.n["height"], self.p / 2
        t = .008 if not self.hv else .012
        o = [(-h2, -h2), (-h2, h2), (h2, h2), (h2, -h2), (h2 * .42, -h2), (h2 * .42, -h2 + t), (h2 - t, -h2 + t), (h2 - t, h2 - t), (-h2 + t, h2 - t), (-h2 + t, -h2 + t), (-h2 * .42, -h2 + t), (-h2 * .42, -h2)]
        if b.light:
            b.box("POST", "paint", -h2, h2, -h2, h2, .015, hgt)
        else:
            b.plate("POST", "paint", K.rounded(o, [.01, .014, .014, .01, 0, 0, .006, .008, .008, .006, 0, 0], 3 if b.close else 1), K.TOP, .015, hgt, 0)
        g = h2 + (.07 if not self.hv else .10)
        b.box("BASE PLATE", "paint", -g, g, -h2 - .02, g, 0, .016, .003)
        if b.near:
            b.box("POST CAP", "dark", -h2 - .005, h2 + .005, -h2 - .005, h2 + .005, hgt - .002, hgt + .016, .005)
            for s in (-1, 1):
                b.plate("GUSSET", "paint", [(s * h2, .016), (s * (g - .012), .016), (s * h2, .14)], K.SIDE, -.006, .006, .001)
            b.rod("ROPE END", "zinc", (0, h2 * -.2, hgt - .10), (0, h2 * -.2, hgt + .05), .010)
            b.box("CATCH BAR", "zinc", -h2 * .22, h2 * .22, h2 - t - .012, h2 - t - .003, .10, hgt - .08, .001)
        b.bolts([(s * (g - .03), y, .016) for s in (-1, 1) for y in (-h2 + .02, g - .03)], "z", .010, .013)
        if b.close:
            z = .20
            while z < hgt - .2:
                b.box("CATCH SLOT", "black", -h2 * .15, h2 * .15, h2 - t - .0125, h2 - t - .0115, z, z + .035, 0)
                z += .10
        if sx > 0 and b.near:
            b.words(self.n["label"].replace(" ", ""), (h2 + .0005, 0, 1.75), (0, sy, 0), (0, 0, 1), p * .42)

    def _deck(self, b):
        n, lo, td = self.n, self.low, self.td
        w, L2, z0 = n["track"] / 2, self.L / 2, self.low - self.td
        for sy in (1, -1):
            y, t = sy * self.yt, .007 if not self.hv else .010
            if b.light:
                b.box("TRACK", "paint", -L2, L2, y - w, y + w, z0, lo)
            else:
                o = [(y - w, z0), (y - w + .055, z0), (y - w + .055, z0 + t), (y - w + t, z0 + t), (y - w + t, lo - t), (y + w - t, lo - t), (y + w - t, z0 + t), (y + w - .055, z0 + t),
                     (y + w - .055, z0), (y + w, z0), (y + w, lo), (y - w, lo)]
                b.plate("TRACK", "paint", o, K.FRONT, -L2, L2, .002)
                k = int(self.L / (.9 if b.close else 2.2))
                for i in range(k):
                    x = -L2 + (i + .5) * self.L / k
                    b.box("TRACK RIB", "paint", x - .004, x + .004, y - w + t, y + w - t, lo - .06, lo - t, 0)
                b.tread(-L2 + .04, L2 - .04, y - w + .03, y + w - .03, lo, .125 if self.L < 7 else .20)
                x = L2 - .10                                                        # the front wheels' stop
                b.box("WHEEL STOP", "yellow", x, x + .012, y - w + .02, y + w - .02, lo, lo + (.12 if not self.hv else .16), .004)
                b.box("WHEEL STOP", "yellow", x - .08, x, y - w + .05, y - w + .062, lo, lo + .09, .003)
                b.box("WHEEL STOP", "yellow", x - .08, x, y + w - .062, y + w - .05, lo, lo + .09, .003)
                b.box("EDGE MARK", "yellow", -L2 + .02, L2 - .12, y + sy * (w - .028), y + sy * (w - .002), lo, lo + .0012, 0)
                iy = y - sy * w                                                      # the rail the small lift runs on
                b.box("JACK RAIL", "steel_worn", -self.xp + .1, self.xp - .1, iy, iy - sy * .035, z0 + td * .30, z0 + td * .30 + .010, .002)
                if self.sp["lamps"] == "on":
                    for x in np.arange(-L2 + .7, L2 - .5, 1.25):
                        b.box("TRACK LAMP", "lamp", x, x + .60, iy - sy * .001, iy - sy * .014, z0 + td * .62, z0 + td * .62 + .024, .003)
        for sx in (1, -1):
            x, bw = sx * self.xp, self.p * .33
            y1 = self.yp + self.p * .25
            zb = z0 + td * .18
            if b.near:
                b.plate("CROSS BEAM", "paint", [(x - bw, zb), (x + bw, zb), (x + bw, lo - .020), (x - bw, lo - .020)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), -self.yp + self.p * .55, self.yp - self.p * .55, .003,
                        [[(x - bw + .008, zb + .008), (x + bw - .008, zb + .008), (x + bw - .008, lo - .028), (x - bw + .008, lo - .028)]])
                for sy in (1, -1):
                    b.box("BEAM END", "dark", x - bw * .8, x + bw * .8, sy * (self.yp - self.p * .62), sy * y1, zb, lo + .05, .004)
                    b.rod("ROPE WHEEL", "zinc", (x - .014, sy * (self.yp - self.p * .1 - .05), lo - td * .55 + .05), (x + .014, sy * (self.yp - self.p * .1 - .05), lo - td * .55 + .05), .047)
            else:
                b.box("CROSS BEAM", "paint", x - bw, x + bw, -y1, y1, zb, lo - .01)
        z = lo - td * .55 - .04
        Lb = self.high + .12
        x1 = self.yoke0 - self.high - .05
        b.rod("CYLINDER", "dark", (x1 - Lb, self.yt, z), (x1, self.yt, z), .042 if not self.hv else .062)
        if b.near:
            b.rod("GLAND", "zinc", (x1 - .06, self.yt, z), (x1 + .01, self.yt, z), .046 if not self.hv else .067)

    def _jack(self, b):
        g, td, Lj = self.n["gap"] / 2, self.td, self.jl
        wx = Lj / 2 + .06
        with b.on("jack"):
            for s in (-1, 1):
                b.box("JACK FRAME", "dark", -wx, wx, s * (g - .075), s * (g - .045), -.030, .045, .003)
                if b.near:
                    for x in (-wx + .05, wx - .05):
                        b.wheel("JACK ROLLER", (x, s * (g - .028), -self.td * .05 + .012), .022, .022, mat="steel_worn")
            for x in (-wx + .015, wx - .015):
                b.box("JACK FRAME", "dark", x - .015, x + .015, -g + .06, g - .06, -.030, .010, .003)
            if b.near:
                b.box("JACK PUMP", "red", -.10, .10, g - .24, g - .10, -.028, .038, .006)
                b.tube("JACK HOSE", "hose", [(-.05, g - .17, .036), (-.10, g - .22, .055), (-Lj * .30, .05, .03)], .006, spline=4)
        b.scissor("jack.leg", Lj, g * .55, .030, .010, 1, "dark")
        short = min(float(np.linalg.norm(M["jack.cyl.rod"][:3, 3] - M["jack.cyl.barrel"][:3, 3])) for M in (self._jack_nodes(0.0, u) for u in (0.0, .1, .2, .3, .4)))
        b.cylinder("jack.cyl", short, .026, paint="dark")
        with b.on("jack.top"):
            b.box("JACK BEAM", "red", -.05, .05, -g * .80, g * .80, .012, .062, .004)
            for s in (-1, 1):
                b.box("JACK ARM", "steel_worn", -.032, .032, s * g * .70, s * (g - .02), .020, .054, .003)
                b.rod("JACK PAD", "rubber", (0, s * (g - .07), .054), (0, s * (g - .07), .078), .05)
            if b.near:
                b.box("JACK BEAM", "red", -Lj * .5, Lj * .5, -.10, -.08, .004, .030, .002)
                b.box("JACK BEAM", "red", -Lj * .5, Lj * .5, .08, .10, .004, .030, .002)

    def takes(self):
        n, w = self.n, self.n["track"]
        return {"how": "tracks", "load": self.load, "width": n["inside"] - .15, "length": self.L + 1.6, "height": None, "low": self.low, "high": self.high,
                "tracks": [{"y": s * self.yt, "width": w, "x0": -self.L / 2 + .10, "x1": self.L / 2 - .15} for s in (1, -1)],
                "way": {"heading": 0.0, "enter": ("forward", "backward") if n["heavy"] else ("forward",), "width": n["inside"], "sill": self.low, "ramp": self.ramp,
                        "slope": math.degrees(math.asin((self.low - .012) / self.ramp))}}


KIND = Kind("four_post", "Four-post lift", "lift", SIZES, FourPost, "5",
            (Choice("between", "Between the tracks", (("jack", "A small second lift"), ("none", "Nothing"))), Choice("lamps", "Lamps along the tracks", (("on", "Yes"), ("off", "No")))),
            (Number("length", "Track length", None, 4.0, 14.5), Number("jack_x", "Second lift stands at", None, -6.5, 6.5), Number("jack", "Second lift raised", 0.0, 0.0, .40)),
            (), "RAL 7016")
