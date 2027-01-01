"""Rams let into the floor: one or two for cars and vans (their carriers lie flush when down), two or three in a row for trucks and buses. In the row the first
stands still, the others run along a covered slot to the axles (``axles``)."""
from __future__ import annotations

from . import Choice, Kind, Lift, axles_wrong
from . import _kit as K


def _size(label, load, rams, high, r, long=0.0, wide=0.0, gap=0.0, slot=0.0):
    return {"label": label, "load": load, "rams": rams, "high": high, "r": r, "long": long, "wide": wide, "gap": gap, "slot": slot}


SIZES = {  # r = a ram's radius; the carriers' length, width and gap; for trucks the length of a slot
    "car1": _size("one ram, 3.5 t", 3500, 1, 1.93, .075, 1.70, .46, .36),
    "car2": _size("two rams, 4 t", 4000, 2, 2.00, .0625, 1.90, .56, 1.01),
    "van2": _size("two rams, 6.5 t", 6500, 2, 2.05, .0750, 2.40, .62, 1.05),
    "truck2": _size("two rams, 32 t", 32000, 2, 1.90, .135, slot=3.20),
    "truck3": _size("three rams, 45 t", 45000, 3, 1.90, .135, slot=2.80),
}
DEEP = .13                                                                    # the shallow pan the carriers lie in


class InGround(Lift):
    def setup(self):
        n = self.n
        self.truck = bool(n["slot"])
        self.high = n["high"]
        self.low = .22 if self.truck else (.0 if self.sp["carrier"] == "tracks" else .04)
        self.tracks = not self.truck and self.sp["carrier"] == "tracks"
        self.L = n["long"] if not self.tracks else (4.5 if n["load"] < 6000 else 5.2)
        if self.truck:
            back = 0.0
            self.slots = [(back + 1.7 + k * (n["slot"] + .55), back + 1.7 + k * (n["slot"] + .55) + n["slot"]) for k in range(n["rams"] - 1)]
            want = list(self.sp.get("axles") or [s[0] + .55 * n["slot"] for s in self.slots])
            self.x = [0.0] + [min(b - .34, max(a + .34, float(x))) for (a, b), x in zip(self.slots, want)]
            mid = (self.slots[-1][1]) / 2                                       # the lift's middle is the middle of its whole length
            self.x, self.slots = [x - mid for x in self.x], [(a - mid, b - mid) for a, b in self.slots]
        else:
            self.y = [0.0] if n["rams"] == 1 else [n["gap"] / 2 + n["wide"] / 2, -n["gap"] / 2 - n["wide"] / 2]

    @property
    def rams(self):
        return [(x, 0.0) for x in self.x] if self.truck else [(0.0, y) for y in self.y]

    def nodes(self, h):
        d = h - self.low
        return {f"ram_{k}": K.at(x, y, d) for k, (x, y) in enumerate(self.rams)}

    def pans(self):
        """Where carriers lie: (x0, y0, x1, y1)."""
        n = self.n
        if self.truck:
            return []
        w = n["wide"] / 2 + .015
        if n["rams"] == 1:
            g = n["gap"] / 2
            return \
                [(-self.L / 2 - .015, -g - n["wide"] - .015, self.L / 2 + .015, g + n["wide"] + .015)]
        return [(-self.L / 2 - .015, y - w, self.L / 2 + .015, y + w) for y in self.y]

    def holes(self):
        if self.truck:
            x = self.x[0]
            return [(x - .42, -.34, x + .42, .34, .40)] + [(a, -.34, b, .34, .40) for a, b in self.slots]
        return [(*p, DEEP) for p in self.pans()]

    def shapes(self, b):
        self._floor(b)
        n, r = self.n, self.n["r"]
        for k, (x, y) in enumerate(self.rams):
            top = -.05 if not self.truck else .02
            b.turned(K.at(x, y, 0), lambda: self._gland(b, r))
            with b.on(f"ram_{k}"):
                b.rod("RAM", "chrome", (0, 0, top - self.high - .10), (0, 0, top), r, None if not b.light else 8)
                if self.truck:
                    self._saddle(b, r)
                elif n["rams"] == 1:
                    self._frame(b)
                else:
                    self._carrier(b, self.L, n["wide"], 1 if y > 0 else -1)
        if not self.truck or b.near:
            self._post(b)

    def _gland(self, b, r):
        z = -DEEP if not self.truck else -.10
        b.rod("GLAND PLATE", "steel_worn", (0, 0, z), (0, 0, z + .014), r + .085, None if not b.light else 8, .003, hole=0)
        if b.near:
            b.rod("GLAND", "dark", (0, 0, z + .014), (0, 0, z + .042), r + .030, None, .004)
            b.rod("WIPER", "rubber", (0, 0, z + .042), (0, 0, z + .050), r + .012)
        if b.close:
            import math
            b.bolts([((r + .062) * math.cos(a), (r + .062) * math.sin(a), z + .014) for a in (i * math.pi / 4 for i in range(8))], "z", .008, .009)

    def _floor(self, b):
        """Frames, pans and the sliding covers."""
        for k, (x0, y0, x1, y1, d) in enumerate(self.holes()):
            w = .035
            for a0, a1, c0, c1 in ((x0 - w, x1 + w, y0 - w, y0), (x0 - w, x1 + w, y1, y1 + w), (x0 - w, x0, y0, y1), (x1, x1 + w, y0, y1)):
                b.box("FLOOR FRAME", "galv", a0, a1, c0, c1, -d if b.light else -.03, .002, .001)
                if b.near:
                    b.box("PAN WALL", "dark", a0 + .008, a1 - .008, c0 + .008, c1 - .008, -d, -.03, 0)
            b.box("PAN", "dark", x0 - .01, x1 + .01, y0 - .01, y1 + .01, -d - .012, -d, 0)
            if self.truck:
                x = self.x[k]
                self._covers(b, x0, x1, x, y0, y1, k)

    def _covers(self, b, x0, x1, x, y0, y1, k):
        """Steel plates lie over the slot on both sides of the ram; the ram's own plate runs with it."""
        g = .30 if k else .41
        r = self.n["r"]
        b.plate("RAM COVER", "steel_worn", [(x - g, y0 + .012), (x + g, y0 + .012), (x + g, y1 - .012), (x - g, y1 - .012)], K.TOP, -.014, -.001, .002,
                [K.circle(x, 0, r + .035, 28 if b.close else 14)])
        if not k:
            return
        for a, c in ((x0 + .006, x - g - .006), (x + g + .006, x1 - .006)):
            if c - a < .03:
                continue
            m = max(1, round((c - a) / .32)) if b.near else 1
            for i in range(m):
                b.box("SLOT COVER", "steel_worn", a + (c - a) * i / m + .002, a + (c - a) * (i + 1) / m - .002, y0 + .012, y1 - .012, -.014, -.001, .002)
            b.tread(a, c, y0 + .03, y1 - .03, -.001, .085)
        if b.near:
            for s in (y0 + .05, y1 - .05):
                b.box("SLOT RAIL", "steel_worn", x0, x1, s - .02, s + .02, -.12, -.09, .002)

    def _saddle(self, b, r):
        """The cross beam on a truck ram with two forks that take the axle; its top is at ``low``."""
        lo = self.low
        b.rod("HEAD", "dark", (0, 0, .006), (0, 0, .055), r + .02, None if not b.light else 8, .006)
        b.box("AXLE BEAM", "paint", -.10, .10, -.52, .52, .055, .125, .008)
        for s in (-1, 1):
            y = s * .40
            if b.near:
                b.box("SLIDE", "steel_worn", -.115, .115, y - .07, y + .07, .048, .136, .005)
                b.plate("AXLE FORK", "paint", [(-.10, .136), (.10, .136), (.10, lo + .035), (.065, lo + .035), (.045, lo), (-.045, lo), (-.065, lo + .035), (-.10, lo + .035)], K.SIDE, y - .045, y + .045, .004)
                b.box("FORK LINING", "rubber", -.044, .044, y - .04, y + .04, lo - .004, lo, .001)
                b.rod("FORK PIN", "zinc", (0, y + s * .06, .09), (0, y + s * .11, .09), .012)
            else:
                b.box("AXLE FORK", "paint", -.10, .10, y - .045, y + .045, .125, lo)
        if b.near:
            b.stripes(-.10, .10, -.30, -.12, .1252, .05, along="y")
            b.stripes(-.10, .10, .12, .30, .1252, .05, along="y")

    def _carrier(self, b, L, wide, side):
        """A flat box that lies flush with the floor; its top is at ``low`` with blocks, at 0 as a track."""
        w = wide / 2
        t = .010
        if b.light:
            b.box("CARRIER", "paint", -L / 2, L / 2, -w, w, -.10, 0)
        else:
            o = [(-w, -.10), (-w + t, -.10), (-w + t, -t), (w - t, -t), (w - t, -.10), (w, -.10), (w, 0), (-w, 0)]
            b.plate("CARRIER", "paint", o, K.FRONT, -L / 2, L / 2, .002)
            b.box("CARRIER HEAD", "dark", -.16, .16, -w + t, w - t, -.085, -t, .004)
            for x in [L * (i / 6 - .5) for i in range(1, 6)]:
                if abs(x) > .2:
                    b.box("CARRIER RIB", "dark", x - .004, x + .004, -w + t, w - t, -.085, -t, 0)
            for x in (-L / 2, L / 2):
                b.box("CARRIER END", "paint", x - .006, x + .006, -w + .001, w - .001, -.099, -.001, .001)
            b.tread(-L / 2 + .04, L / 2 - .04, -w + .03, w - .03, 0, .115)
            b.box("EDGE MARK", "yellow", -L / 2 + .02, L / 2 - .02, side * (w - .03), side * (w - .003), 0, .0012, 0)
        if self.tracks:
            if b.near:
                b.box("WHEEL STOP", "yellow", L / 2 - .04, L / 2 - .028, -w + .02, w - .02, -.02, .10, .004)
        else:
            self._blocks(b, [(k * (L / 2 - .30), -side * (w - .11)) for k in (-1, 1)])

    def _blocks(self, b, places):
        for x, y in places:
            b.box("RUBBER BLOCK", "rubber", x - .13, x + .13, y - .07, y + .07, -.004, self.low, .008)

    def _frame(self, b):
        """One ram carries an H: two beams along the sills on a cross piece."""
        n, L = self.n, self.L
        y = n["gap"] / 2 + n["wide"] / 2
        b.box("CROSS PIECE", "dark", -.18, .18, -y, y, -.09, -.012, .006)
        for s in (1, -1):
            b.turned(K.at(0, s * y, 0), lambda s=s: self._carrier(b, L, n["wide"], s))

    def _post(self, b):
        """The post with its switches and the oil unit beside it."""
        x = (self.slots[-1][1] if self.truck else self.L / 2) + .6
        y = 1.9 if self.truck else (self.n["gap"] / 2 + self.n["wide"] + .75)
        b.box("SWITCH POST", "light_grey", x - .11, x + .11, y - .07, y + .07, .02, 1.35, .01)
        if b.near:
            b.box("SWITCH POST FOOT", "dark", x - .14, x + .14, y - .10, y + .10, 0, .02, .003)
            b.box("PANEL", "dark", x - .085, x + .085, y - .075, y - .069, 1.0, 1.28, .001)
            b.rod("MAIN SWITCH", "red", (x + .04, y - .075, 1.21), (x + .04, y - .102, 1.21), .024)
            for k, m in enumerate(("label", "black", "green_lamp")):
                b.rod("SWITCH", m, (x - .04, y - .075, 1.23 - k * .06), (x - .04, y - .09, 1.23 - k * .06), .014)
            b.words(self.n["label"].split(", ")[1].replace(" ", ""), (x, y - .0705, .78), (1, 0, 0), (0, 0, 1), .09, "black")

    def takes(self):
        n = self.n
        t = {"load": self.load, "low": self.low, "high": self.high, "height": None, "width": None, "length": None,
             "way": {"heading": 0.0, "enter": ("forward", "backward"), "sill": 0.0, "width": None}}
        if self.truck:
            return {**t, "how": "axles", "axles": [{"x": x, "from": (s[0] + .34 if s else x), "to": (s[1] - .34 if s else x), "half": .40} for x, s in zip(self.x, [None, *self.slots])]}
        y = n["gap"] / 2 + n["wide"] / 2
        if self.tracks:
            return {**t, "how": "tracks", "length": self.L + 1.0, "tracks": [{"y": s * y, "width": n["wide"], "x0": -self.L / 2 + .1, "x1": self.L / 2 - .1} for s in (1, -1)]}
        return {**t, "how": "blocks", "between": n["gap"] + 2 * n["wide"], "blocks": [(sx * (self.L / 2 - .30), sy * (n["gap"] / 2 + .11), self.low) for sx in (1, -1) for sy in (1, -1)]}


def _refuse(sp):
    if sp.get("carrier") == "tracks" and sp["size"] in ("car1", "truck2", "truck3"):
        return "Tracks go with two rams side by side"
    n = SIZES[sp["size"]]
    return axles_wrong(sp, n["rams"] - 1, f"{n['label'].split(',')[0].capitalize()}, the first stands still; the rest go to") if n["slot"] else ""


KIND = Kind("in_ground", "Rams in the floor", "lift", SIZES, InGround, "car2", (Choice("carrier", "Carries on", (("blocks", "rubber blocks or forks"), ("tracks", "tracks to drive on"))),),
            (), ("axles",), "RAL 7015", _refuse)
