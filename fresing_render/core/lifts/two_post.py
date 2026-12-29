"""Two-post lifts, 2.5 – 8 t: four arms that swing and pull out, pads that screw up. ``link`` = what ties the posts: a bar above, a low plate on the floor,
or nothing (each post its own motor and spindle)."""
from __future__ import annotations

import math

import numpy as np

from . import Choice, Kind, Lift, Number, are_numbers
from . import _kit as K

ARMS = ("lf", "rf", "lr", "rr")                     # left / right, front (+x) / rear


def _size(label, load, high, low, wide, inside, bar, post, a, front, rear, stages, points):
    return {"label": label, "load": load, "high": high, "low": low, "wide": wide, "inside": inside, "bar": bar, "post": post, "a": a, "front": front,
            "rear": rear, "stages": stages, "points": points}


SIZES = {  # over all, between the posts, height with a bar / without, half the post's width, reach of the arms, stages, pads: front x, rear x, y
    "2.5": _size("2.5 t", 2500, 2.03, .095, 3.40, 2.84, 3.70, 2.84, .150, (.52, .90), (.80, 1.40), 3, (.62, -1.02, .74)),
    "3.5": _size("3.5 t", 3500, 2.00, .100, 3.45, 2.84, 4.04, 2.84, .160, (.47, .87), (.94, 1.50), 3, (.62, -1.10, .74)),
    "5": _size("5 t", 5000, 2.05, .120, 3.75, 3.02, 4.94, 2.95, .185, (.62, 1.30), (.86, 1.80), 3, (.95, -1.40, .70)),
    "6.5": _size("6.5 t", 6500, 2.00, .130, 4.00, 3.20, 5.15, 3.00, .205, (.70, 1.50), (.90, 1.90), 3, (1.15, -1.50, .66)),
    "8": _size("8 t", 8000, 1.95, .150, 4.30, 3.40, 5.30, 3.05, .230, (.80, 1.70), (1.00, 2.05), 3, (1.30, -1.60, .60)),
}


class TwoPost(Lift):
    def setup(self):
        n = self.n
        self.base = n["low"]                                    # the pads' height when they are screwed down
        self.screw = self.sp["link"] == "none"
        self.y0, self.y1, self.a = n["inside"] / 2, n["wide"] / 2, n["a"]
        self.top = n["bar"] if self.sp["link"] == "above" else n["post"]
        self.up = self.sp["pads"]
        self.low, self.high = self.base + self.up, n["high"] + self.up
        self.px = self.a * .62
        self.ah = self.base - .032                               # how thick an arm is with its pad down
        xf, xr, y = n["points"]
        self.arms = {}
        for i, (r, d) in (self.aim([(xf, y), (xf, -y), (xr, y), (xr, -y)]) or {}).items():
            self.arms[i] = (r, d)
        if self.sp.get("points") is not None:
            got = self.aim(self.sp["points"])
            if got is None:
                raise ValueError("Its arms do not reach these points")
            self.arms = got
        elif self.sp.get("arms"):
            for i, (deg, out) in self.sp["arms"].items():       # degrees from straight in to along the vehicle, 0 – 1 pulled out
                lo, hi = self.reach(i)
                self.arms[i] = (lo + (hi - lo) * min(1, max(0, out)), math.radians(min(SWING[1], max(SWING[0], deg))))

    def reach(self, arm):
        return self.n["front" if arm[1] == "f" else "rear"]

    def pivot(self, arm):
        return (1 if arm[1] == "f" else -1) * self.px, (1 if arm[0] == "l" else -1) * (self.y0 - .085)

    def turn(self, arm, deg):
        """The direction of an arm in the floor plan, from +x: ``deg`` (radians) 0 = straight in, 90° = along the vehicle."""
        sx, sy = 1 if arm[1] == "f" else -1, 1 if arm[0] == "l" else -1
        return math.atan2(-sy * math.cos(deg), sx * math.sin(deg))

    def aim(self, points):
        """{arm: (reach, swing)} with a pad under each of four points (x, y), or None when one cannot be reached."""
        out = {}
        for i in ARMS:
            sx, sy = 1 if i[1] == "f" else -1, 1 if i[0] == "l" else -1
            mine = [p for p in points if (p[0] >= np.mean([q[0] for q in points])) == (sx > 0) and (p[1] > 0) == (sy > 0)]
            if len(mine) != 1:
                return None
            x, y = self.pivot(i)
            dx, dy = (mine[0][0] - x) * sx, (y - mine[0][1]) * sy
            r, d = math.hypot(dx, dy), math.atan2(dx, dy)
            lo, hi = self.reach(i)
            if not lo - 1e-6 <= r <= hi + 1e-6 or not SWING[0] - .01 <= math.degrees(d) <= SWING[1] + .01:
                return None
            out[i] = (r, d)
        return out

    # ------------------------------------------------------------------------------------------ what moves
    def nodes(self, h):
        d = h - self.base - self.up
        d = max(0.0, d)
        out = {"carriage_l": K.at(0, 0, d), "carriage_r": K.at(0, 0, d, np.diag([-1., -1, 1]))}
        st = self.n["stages"]
        free = max(0.0, 1 - d / .04)                                               # on the floor the arms' locks are lifted
        for i in ARMS:
            r, t = self.arms[i]
            x, y = self.pivot(i)
            M = K.at(x, y, d, K.rz(self.turn(i, t)))
            e = (r - self.reach(i)[0]) / (st - 1)
            out["arm_" + i] = M
            for k in range(2, st + 1):
                out[f"arm_{i}.{k}"] = M @ K.at((k - 1) * e)
            out["pad_" + i] = M @ K.at(r, 0, self.up)
            out["lock_" + i] = K.at(x, y, d + .022 * free)
        for s, sy in (("l", 1), ("r", -1)):
            R = K.rz(0 if sy > 0 else math.pi)
            if self.screw:
                turn = -d / .012 * 2 * math.pi
                out["screw_" + s] = K.at(0, sy * self.ym, 0, K.rz(turn * sy))
            else:
                out["ram_" + s] = K.at(0, 0, d / 2, R)
                saw = K.smooth_saw(d, .10)
                out["catch_" + s] = K.at(0, 0, 0, R) @ K.at(self.a * .55, self.y1 - .012, .92, K.rx(.20 * saw))
        return out

    @property
    def ym(self):
        return (self.y0 + self.y1) / 2 + .015

    @property
    def rod_head(self):
        return (self.n["high"] - self.base) / 2 + .42

    def lines(self, h):
        if self.screw:
            return []
        d, out, ym, a = max(0.0, h - self.base - self.up), [], self.ym, self.a
        r = .046
        for s, sy in (("l", 1), ("r", -1)):
            zc = self.rod_head + d / 2
            x = -.004
            P = np.concatenate([[[x - r, ym, .24]], K._arc((x, ym, zc), (-1, 0, 0), (0, 0, 1), r, 0, math.pi, 9), [[x + r, ym, .14 + d]]])
            out.append(K.Line("CHAIN " + s, "chain", .012, P * [sy, sy, 1]))
        q = .042
        for s, sy in (("l", 1), ("r", -1)):                                           # each carriage hangs on the other one by a rope
            x, y = a * .52, ym - .02
            low = [(x, y, .30 + d)]
            if self.sp["link"] == "above":
                zt = self.top - .10
                P = np.concatenate([low, K._arc((x, y + q, .09), (0, -1, 0), (0, 0, -1), q, 0, math.pi, 7),
                                    K._arc((x, y + q, zt - q), (0, 1, 0), (0, 0, 1), q, 0, math.pi / 2, 4),
                                    K._arc((x, -y, zt - q), (0, 0, 1), (0, -1, 0), q, 0, math.pi / 2, 4) - [0, 0, 0], [(x, -y - q, .62 + d)]])
            else:
                zt = self.top - .10
                P = np.concatenate([low, K._arc((x, y - q, .012 + q), (0, 1, 0), (0, 0, -1), q, 0, math.pi / 2, 4),
                                    K._arc((x, -y - q, .012 + q), (0, 0, -1), (0, -1, 0), q, 0, math.pi / 2, 4),
                                    K._arc((x, -y - q, zt - q), (0, -1, 0), (0, 0, 1), q, 0, math.pi, 7)[:0].reshape(-1, 3),
                                    K._arc((x, -y - q, zt - q), (0, -1, 0), (0, 0, 1), q, 0, math.pi, 7), [(x, -y, .62 + d)]])
            out.append(K.Line("EQUAL ROPE " + s, "rope", .005, P * [sy, sy, 1]))
        return out

    # ------------------------------------------------------------------------------------------ its shape
    def shapes(self, b):
        for sy in (1, -1):
            b.turned(K.at(turn=np.diag([sy, sy, 1.])), lambda sy=sy: self._post(b, sy > 0))
        a, y0, y1, top = self.a, self.y0, self.y1, self.top
        if self.sp["link"] == "above":
            b.box("CROSS BEAM", "paint", -a * .62, a * .62, -y1 + .03, y1 - .03, top - .15, top, .012)
            if b.near:
                b.box("BEAM COVER", "dark", -a * .30, a * .30, -y0 - .02, y0 + .02, top - .168, top - .15, .004)
                z = top - .40                                                           # a padded bar: a high roof stops the lift
                b.rod("STOP BAR", "rubber", (a * .2, -y0 + .10, z), (a * .2, y0 - .10, z), .028)
                for y in (-y0 + .16, y0 - .16):
                    b.box("STOP BAR ARM", "zinc", a * .2 - .015, a * .2 + .015, y - .02, y + .02, z, top - .15, .003)
            if b.close:
                b.bolts([(x, s * (y1 - .07 - k), top) for s in (1, -1) for k in (0, .12) for x in (-a * .4, a * .4)], "z")
        elif self.sp["link"] == "floor":
            w = .20
            b.plate("FLOOR PLATE", "paint", [(-w, 0), (w, 0), (w - .035, .026), (-w + .035, .026)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), -y0 - .02, y0 + .02, .002)
            if b.near:
                for y in (-.55, .55):
                    b.box("PLATE JOINT", "dark", -w + .04, w - .04, y - .002, y + .002, .024, .0268, 0)
                b.tread(-w + .05, w - .05, -y0 + .06, y0 - .06, .026)
                b.bolts([(x, y, .026) for y in (-y0 + .1, -.62, -.48, .48, .62, y0 - .1) for x in (-.13, .13)], "z", .007, .004)
        if self.sp["link"] != "above" and b.near:
            for sy in (1, -1):
                b.box("POST CAP", "dark", -a - .006, a + .006, sy * (y0 - .006), sy * (y1 + .006), top - .002, top + .022, .008)
        self._arms(b)

    def _post(self, b, left):
        """The left post; the right one is the same turned half round."""
        a, y0, y1, top, t, lip = self.a, self.y0, self.y1, self.top, .009, self.a * .42
        half = np.diag([-1., -1, 1, 1])                                                       # what a node of the right side turns by itself
        o = [(-a, y0), (-a, y1), (a, y1), (a, y0), (a - lip, y0), (a - lip, y0 + t), (a - t, y0 + t), (a - t, y1 - t), (-a + t, y1 - t), (-a + t, y0 + t),
             (-a + lip, y0 + t), (-a + lip, y0)]
        if b.light:
            b.plate("POST", "paint", [(-a, y0), (-a, y1), (a, y1), (a, y0), (a - lip, y0), (a - lip, y1 - .05), (-a + lip, y1 - .05), (-a + lip, y0)], K.TOP, .02, top - .02, 0)
        else:
            r = [.018, .022, .022, .018, 0, 0, .010, .013, .013, .010, 0, 0]
            b.plate("POST", "paint", K.rounded(o, r, 4 if b.close else 2), K.TOP, .02, top - (.15 if self.sp["link"] == "above" else 0) + .002, 0)
        # the foot
        bx, by0, by1 = a + .11, y0 - .10, y1 + (.09 if self.sp["link"] != "above" else .06)
        b.box("BASE PLATE", "paint", -bx, bx, by0, by1, 0, .022, .004)
        if b.near:
            for x in (-a - .004, a + .004):
                s = 1 if x > 0 else -1
                b.plate("GUSSET", "paint", [(x, .022), (x + s * .09, .022), (x + s * .012, .26), (x, .26)], K.SIDE, y0 + .03, y0 + .045, .002)
                b.plate("GUSSET", "paint", [(x, .022), (x + s * .09, .022), (x + s * .012, .26), (x, .26)], K.SIDE, y1 - .045, y1 - .03, .002)
            b.bolts([(s * (bx - .045), y, .022) for s in (-1, 1) for y in (by0 + .06, (y0 + y1) / 2, by1 - .045)], "z", .013, .016)
            if b.close:
                for s in (-1, 1):
                    for y in (by0 + .06, (y0 + y1) / 2, by1 - .045):
                        b.rod("ANCHOR", "zinc", (s * (bx - .045), y, .03), (s * (bx - .045), y, .062), .008)
            for s in (-1, 1):                                                               # rubber against car doors
                b.box("DOOR GUARD", "rubber", s * (a - .012), s * (a - lip + .014), y0 - .016, y0 + .001, .75, 1.75, .006)
        if self.screw:
            with b.on("screw_" + ("l" if left else "r")):
                b.thread("SPINDLE", "steel_worn", (0, 0, .10), (0, 0, top - .10), .021)
            if b.near:
                b.box("DRIVE HOUSING", "dark", -a + .012, a - .012, y0 + .015, y1 - .012, top - .10, top - .01, .006)
                b.box("MOTOR FOOT", "paint", -a + .02, a - .02, y1 - .02, y1 + .02, top - .42, top - .02, .005)
            b.rod("MOTOR", "dark", (0, y1 + .09, top - .40), (0, y1 + .09, top - .10), .078)
            if b.near:
                b.rod("MOTOR HEAD", "grey", (0, y1 + .09, top - .10), (0, y1 + .09, top - .03), .085)
                if b.close:
                    for i in range(12):
                        t0 = 2 * math.pi * i / 12
                        b.turned(K.at(0, y1 + .09, 0, K.rz(t0)), lambda: b.box("MOTOR FIN", "dark", .074, .090, -.002, .002, top - .38, top - .13, 0))
        else:
            Lb = self.rod_head - .09
            b.rod("CYLINDER", "dark", (0, self.ym, .03), (0, self.ym, Lb), .034)
            if b.near:
                b.rod("GLAND", "zinc", (0, self.ym, Lb - .03), (0, self.ym, Lb + .008), .037)
            with b.on("ram_" + ("l" if left else "r")):
                b.turned(half if not left else np.eye(4), lambda: self._ram(b))
            with b.on("catch_" + ("l" if left else "r")):
                if b.near:
                    b.turned(half if not left else np.eye(4), lambda: b.box("SAFETY CATCH", "red", -.018, .018, -.030, .012, -.09, .05, .004))
            if b.near:
                b.box("CATCH HOUSING", "dark", a * .55 - .045, a * .55 + .045, y1 - .001, y1 + .055, .80, 1.02, .008)
            if b.close:
                z = .55
                while z < self.top - .75:                                                   # the slots the catch falls into
                    b.box("CATCH SLOT", "black", -a * .52 - .03, -a * .52 + .03, y1 - .0005, y1 + .0008, z, z + .03, 0)
                    z += .10
            for x, z in ((a * .52, .09), (a * .52, self.top - .14)):
                if b.near:
                    b.rod("ROPE WHEEL", "zinc", (x - .009, self.ym + .02, z), (x + .009, self.ym + .02, z), .038, None if b.close else 10)
        with b.on("carriage_" + ("l" if left else "r")):
            if not left:                                                                     # its node turns it half round: draw it as the left one
                b.turned(half, lambda: self._carriage(b))
            else:
                self._carriage(b)
        if left:
            self._drive(b)
        if b.near:
            b.words(self.n["label"].replace(" ", ""), (0, y1 + .0005, top - .42), (-1, 0, 0), (0, 0, 1), a * .82)
            # the rack with raising pieces for the pads
            x = -a - .055
            b.box("ADAPTER RACK", "dark", x - .05, x + .05, y0 + .05, y1 - .02, .86, .875, .003)
            b.box("ADAPTER RACK", "dark", x - .05, -a + .001, y0 + .05, y0 + .056, .875, .93, .002)
            for k, (hh, m) in enumerate(((.10, "zinc"), (.06, "zinc"))) if b.close else ():
                y = y0 + .10 + k * .085
                if y < y1 - .04:
                    b.rod("PAD RAISER", m, (x, y, .875), (x, y, .875 + hh), .030)
                    b.rod("PAD RAISER", "rubber", (x, y, .875 + hh), (x, y, .887 + hh), .034)

    def _ram(self, b):
        b.rod("RAM", "chrome", (0, self.ym, .16), (0, self.ym, self.rod_head - .055), .019)
        b.box("CHAIN HEAD", "dark", -.052, .052, self.ym - .022, self.ym - .016, self.rod_head - .06, self.rod_head + .052, .003)
        b.box("CHAIN HEAD", "dark", -.052, .052, self.ym + .016, self.ym + .022, self.rod_head - .06, self.rod_head + .052, .003)
        b.rod("CHAIN WHEEL", "steel_worn", (-.004, self.ym - .015, self.rod_head), (-.004, self.ym + .015, self.rod_head), .036)

    def _carriage(self, b):
        """What runs in the left post, drawn at its lowest."""
        a, y0, y1, lip, ah = self.a, self.y0, self.y1, self.a * .42, self.ah
        w = a - lip - .012
        zt = .78
        b.box("CARRIAGE", "grey_dark", -a + .022, a - .022, y0 + .018, y0 + .055, .05, zt, .004)
        b.box("CARRIAGE NECK", "grey_dark", -w, w, y0 - .045, y0 + .02, .03, zt - .10, .006)
        if b.near:
            for s in (-1, 1):
                for z in (.09, zt - .05):
                    b.box("SLIDER", "light_grey", s * (a - .024), s * (a - .0095), y0 + .012, y0 + .062, z - .035, z + .035, .003)
        # the arms' fork: two plates with the pins between
        o = K.rounded([(-self.px - .075, y0 - .155), (self.px + .075, y0 - .155), (self.px + .075, y0 - .06), (w + .02, y0 - .012), (-w - .02, y0 - .012), (-self.px - .075, y0 - .06)],
                      [.05, .05, .02, 0, 0, .02], 4 if b.near else 1)
        z0, z1 = .010, .030
        b.plate("ARM FORK", "grey_dark", o, K.TOP, z0, z1 - .004, .002)
        b.plate("ARM FORK", "grey_dark", o, K.TOP, .036 + ah, .056 + ah, .002)
        if b.near:
            b.plate("FORK RIB", "grey_dark", [(y0 - .13, .056 + ah), (y0 - .04, .056 + ah), (y0 - .04, .056 + ah + .22)], np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), -.008, .008, .002)
            for x in (-self.px, self.px):
                b.rod("ARM PIN", "zinc", (x, y0 - .085, .004), (x, y0 - .085, .075 + ah), .021)
            b.box("ROPE EYE", "zinc", a * .52 - .02, a * .52 + .02, self.ym - .035, self.ym - .005, .28, .32, .003)
            b.box("ROPE BRACKET", "dark", a * .52 - .012, a * .52 + .012, y0 + .05, self.ym - .01, .285, .315, .002)

    def _arms(self, b):
        ah, st = self.ah, self.n["stages"]
        for i in ARMS:
            lo, _hi = self.reach(i)
            z0, w = .032, ah * (.62 if self.load < 4000 else .72)
            with b.on("arm_" + i):
                L1 = lo - .075
                if b.near:
                    o = K.rounded([(-.045, -.050), (.05, -.052), (.14, -w), (.14, w), (.05, .052), (-.045, .050)], [.045, .03, 0, 0, .03, .045], 5)
                    b.plate("ARM HEAD", "paint", o, K.TOP, z0, z0 + ah, .003)
                    t = .007
                    q = [(-w, z0), (w, z0), (w, z0 + ah), (-w, z0 + ah)]
                    q2 = [(-w + t, z0 + t), (w - t, z0 + t), (w - t, z0 + ah - t), (-w + t, z0 + ah - t)]
                    b.plate("ARM", "paint", q, K.FRONT, .12, L1, .0015, [q2])
                    if b.close:                                                              # the toothed quarter the lock falls into, the bar that keeps feet away
                        n = 26
                        teeth = [((.064 if k % 2 else .056) * math.cos(u), (.064 if k % 2 else .056) * math.sin(u)) for k, u in enumerate(np.linspace(-1.9, 1.9, 2 * n))]
                        b.plate("ARM TEETH", "steel_worn", teeth, K.TOP, z0 + ah + .001, z0 + ah + .0035, 0)
                    s = 1 if i in ("lf", "rr") else -1
                    p = [(.16, s * w), (.20, s * (w + .10)), (lo * .55, s * (w + .13)), (L1 - .06, s * w)]
                    b.tube("FOOT GUARD", "yellow", [(x, y, z0 + .02) for x, y in K.rounded(p, [0, .05, .06, 0], 3)], .008)
                else:
                    b.box("ARM", "paint", -.04, lo, -w, w, z0, z0 + ah)
                    for k in range(2, st + 1):
                        with b.on(f"arm_{i}.{k}"):
                            b.box("ARM STAGE", "steel_worn", .13, lo, -w * .7, w * .7, z0 + .01, z0 + ah - .01)
            wk, hk = w, ah
            for k in range(2, st + 1) if b.near else ():
                wk, hk = wk - .0095, hk - .019
                with b.on(f"arm_{i}.{k}"):
                    x1 = lo - (.075 if k < st else .0) + (.0 if k < st else -.035) + (k - 2) * .012
                    b.box("ARM STAGE", "steel_worn" if b.near else "dark", .125 + .005 * k, x1, -wk, wk, z0 + (ah - hk) / 2, z0 + (ah + hk) / 2, .004)
                    if k == st:
                        zm = z0 + (ah - hk) / 2
                        b.rod("PAD EYE", "dark", (lo, 0, zm), (lo, 0, zm + hk), .044 if self.load < 6000 else .055)
                    elif b.close:
                        b.rod("STAGE STOP", "zinc", (x1 - .03, 0, z0 + ah / 2), (x1 - .03, 0, z0 + ah / 2 + hk / 2 + .008), .007)
            with b.on("pad_" + i):
                r = .055 if self.load < 6000 else .068
                if b.light:
                    b.rod("PAD", "rubber", (0, 0, .03), (0, 0, self.base), r)
                    continue
                b.thread("PAD SCREW", "zinc", (0, 0, .022), (0, 0, self.base - .016), .026, .008)
                b.turn("PAD", "dark", [(0, self.base - .017), (r * .8, self.base - .017), (r, self.base - .011), (r, self.base - .007), (0, self.base - .007)])
                prof = [(0, self.base - .008), (r * .96, self.base - .008), (r * .96, self.base - .002), (r * .90, self.base), (0, self.base)]
                b.turn("PAD RUBBER", "rubber", prof)
                if b.close:
                    for u in range(-3, 4):
                        w2 = math.sqrt(max(0, .8 - (u / 3.6) ** 2)) * r
                        b.box("PAD RIB", "rubber", u * r / 3.8 - .003, u * r / 3.8 + .003, -w2, w2, self.base - .001, self.base + .0008, 0)
            if b.near:
                with b.on("lock_" + i):
                    s = 1 if i[0] == "l" else -1
                    b.box("ARM LOCK", "zinc", -.022, .022, s * .040, s * .062, z0 + ah + .003, z0 + ah + .05, .003)
                    b.rod("LOCK RING", "red", (0, s * .051, z0 + ah + .05), (0, s * .051, z0 + ah + .11), .008, None if b.close else 5)

    def _drive(self, b):
        """Motor, tank and switches on the left post's outside."""
        a, y1 = self.a, self.y1
        if not self.screw:
            z = min(1.52, self.top - 1.2)
            b.box("OIL TANK", "dark", -.11, .11, y1 + .05, y1 + .24, z - .34, z, .02)
            b.rod("MOTOR", "grey", (0, y1 + .145, z + .06), (0, y1 + .145, z + .32), .075)
            if b.near:
                b.box("PUMP BLOCK", "alu", -.06, .06, y1 + .08, y1 + .21, z, z + .06, .004)
                b.rod("MOTOR HEAD", "dark", (0, y1 + .145, z + .32), (0, y1 + .145, z + .37), .079)
                b.box("BRACKET", "paint", -.09, .09, y1 - .001, y1 + .06, z - .26, z + .16, .004)
                b.box("SWITCH BOX", "light_grey", -.02, a + .02, y1, y1 + .09, z + .44, z + .72, .01)
                for k, m in enumerate(("green_lamp", "black", "red")):
                    b.rod("SWITCH", m, (a * .45, y1 + .088, z + .65 - k * .07), (a * .45, y1 + .108, z + .65 - k * .07), .016)
                b.tube("CONDUIT", "cable", [(.03, y1 + .05, z + .44), (.03, y1 + .10, z + .40), (0, y1 + .145, z + .36)], .009, spline=5)
                b.tube("OIL HOSE", "hose", [(.05, y1 + .12, z + .02), (.13, y1 + .10, z - .06), (.125, y1 + .025, z - .35), (.10, y1 + .02, .30), (.06, y1 + .008, .18)], .009, spline=6)
                if b.close:
                    b.rod("FILLER CAP", "black", (.07, y1 + .20, z), (.07, y1 + .20, z + .035), .022)
                    b.rod("LEVER", "zinc", (-.06, y1 + .15, z + .03), (-.13, y1 + .17, z + .05), .006)
                    b.rod("LEVER KNOB", "red", (-.13, y1 + .17, z + .05), (-.155, y1 + .177, z + .057), .013)
                    for i in range(12):
                        b.turned(K.at(0, y1 + .145, 0, K.rz(2 * math.pi * i / 12)), lambda: b.box("MOTOR FIN", "grey", .072, .086, -.002, .002, z + .08, z + .30, 0))
        elif b.near:
            b.box("SWITCH BOX", "light_grey", -.13, .13, y1, y1 + .13, 1.20, 1.66, .012)
            b.rod("MAIN SWITCH", "red", (.05, y1 + .128, 1.55), (.05, y1 + .155, 1.55), .028)
            for k, m in enumerate(("label", "black")):
                b.rod("SWITCH", m, (-.05, y1 + .128, 1.58 - k * .07), (-.05, y1 + .146, 1.58 - k * .07), .015)
            b.box("DISPLAY", "screen", -.09, .09, y1 + .129, y1 + .132, 1.30, 1.42, 0)
            b.box("CABLE DUCT", "light_grey", -.02, .02, y1, y1 + .03, 1.66, self.top - .45, .003)
        if b.close:
            b.box("LABEL", "label", -a * .7, a * .2, y1, y1 + .001, .50, .66, 0)
            for k in range(5):
                b.box("LABEL TEXT", "black", -a * .65, a * (.10 - .1 * (k % 2)), y1 + .001, y1 + .0014, .635 - k * .026, .643 - k * .026, 0)

    def takes(self):
        n = self.n
        clear = self.n["bar"] - .43 if self.sp["link"] == "above" else None                     # under the padded bar
        return {"how": "pads", "load": self.load, "width": n["inside"] - .34, "length": None, "height": clear, "low": self.low, "high": self.high,
                "pads": [{"arm": i, "pivot": self.pivot(i), "reach": self.reach(i), "swing": SWING} for i in ARMS],
                "way": {"heading": 0.0, "enter": ("forward", "backward"), "width": n["inside"], "sill": .026 if self.sp["link"] == "floor" else 0.0}}


SWING = (-8.0, 96.0)


def _refuse(sp):
    if sp["link"] == "none" and float(sp["size"]) > 5:
        return "Without a bar or plate it lifts 5 t at most"
    points, arms = sp.get("points"), sp.get("arms")
    if points is not None and not (isinstance(points, (list, tuple)) and len(points) == 4 and all(are_numbers(p, 2) for p in points)):
        return "It needs four lifting points, each (x, y) in metres"
    if arms is not None and not (isinstance(arms, dict) and all(i in ARMS and are_numbers(v, 2) for i, v in arms.items())):
        return f"Its arms are {', '.join(ARMS)}, each (degrees, pulled out 0 – 1)"
    if points is not None:
        try:
            TwoPost(sp)
        except ValueError as why:
            return str(why)
    return ""


KIND = Kind("two_post", "Two-post lift", "lift", SIZES, TwoPost, "3.5",
            (Choice("link", "The posts are tied by", (("above", "a bar above"), ("floor", "a plate on the floor"), ("none", "nothing: two motors"))),),
            (Number("pads", "Pads screwed up", 0.0, 0.0, .07),), ("arms", "points"), "RAL 5010", _refuse)
