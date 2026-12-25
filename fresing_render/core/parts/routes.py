"""Parts along a line on the floor or a wall (task 0859d): ``CableTray`` with its supports and cables, ``Fence`` with its door.
The line itself is ``access.Route``'s.

**Sizes** (mm), 24 Dec 2026, read **as search results: the makers' pages could not be opened**:

- cable tray: sides 35 / 60 / 85 / 110 high, 50 … 600 wide, sheet 0.75 up to 400 wide, 0.9 from 500, lengths of 3 m, slots 7 x 20 (Pohlcon RG 60,
  Pemsa, OBO RKSM lists); supports at most 1500 apart is the makers' usual load table, not a rule;
- machine fence: posts 50 x 50, mesh panels up to 1500 wide and 1300 / 1900 / 2200 high that stand 100 off the floor (1400 / 2000 / 2300 in
  all), mesh 50 x 30 of Ø 3 and Ø 2.5 wire (Axelent X-Guard's catalogue). How far a fence stands from the danger is EN ISO 13857's: not looked up here.

**Our own choice, no source:** arms, hangers, foot plates, clamps, the door's hinges, lock and handle, the slots' distances, the way cables lie.
"""
from __future__ import annotations

import math

import numpy as np

from . import Arrow, Field, Joint, Look, Typed, between, num, numbers, say, unused
from .access import FULL_LIGHT, Route, at, beside, post_places, ribbon, spread, stretch, turns
from .fasteners import hexes, nut_on
from .shapes import Copies, Geo, Plate, R, T, Turn, _Faces, _fill, along, area, bar, join, outline_points, poly
from .steel import UP_X, box, tube_outline


def frame(p, d, x) -> np.ndarray:
    """An upright frame on a level path at the distance ``x``: x along it, z up."""
    i = int(np.clip(np.searchsorted(d, x, "right") - 1, 0, len(p) - 2))
    u = p[i + 1] - p[i]
    a = math.atan2(u[1], u[0])
    c, s = math.cos(a), math.sin(a)
    m = T(*at(p, d, x))
    m[:2, :2] = ((c, -s), (s, c))
    return m


# ---- cable tray -------------------------------------------------------------------------------------------------------

SHEET = {50: (0.75,), 100: (0.75,), 200: (0.75,), 300: (0.75,), 400: (0.75,), 500: (0.9,), 600: (0.9,)}
SLOTS = 400                                                              # so many slots are cut one by one
FILL = (1.0, 0.72, 0.86, 0.6, 1.0, 0.5, 0.8)                             # how thick the cables are, one after the other


class Slotted(Plate):
    """A flat plate with many equal slots of 20 x 7, one at every matrix of ``at``: their walls are worked out once."""

    def __init__(self, segs, z0, z1, at_):
        super().__init__(segs, z0, z1)
        self.at = np.asarray(at_, float).reshape(-1, 4, 4)

    SLOT = np.array(((-10, -3.5, 0, 1), (10, -3.5, 0, 1), (10, 3.5, 0, 1), (-10, 3.5, 0, 1)))

    def cuts(self):
        return [poly(*c) for c in np.einsum("kij,pj->kpi", self.at, self.SLOT)[:, :, :2].tolist()]

    def geo(self) -> Geo:
        one = Plate(poly(*self.SLOT[:, :2].tolist()), self.z0, self.z1).geo()
        k = int(one.count[:4].sum())                                     # its four walls come first, then its two ends
        n = len(one.v) - 2 * 4
        walls = Geo(one.v[:n], -one.n[:n], one.t[:k][:, ::-1], one.first[:4], one.count[:4], one.ao[:4], one.ad[:4], one.ar[:4])
        b, loop = _Faces(), outline_points(self.segs)
        self._walls(b, self.segs, -1.0 if area(loop) > 0 else 1.0)
        loops = [loop, *np.einsum("kij,pj->kpi", self.at, self.SLOT)[:, :, :2]]
        self._caps(b, np.concatenate(loops), _fill(loops))
        return join([b.geo(), *([walls.copies(self.at)] if len(self.at) else [])]).copies([self.m])


class Wires(Plate):
    """``n`` flat wires as one outline, a comb: teeth ``t`` wide and ``long``, on a back 4 wide that the panel's frame hides. As a mesh one box a
    wire, their ends inside the back."""

    def __init__(self, n, long, across, t, z0, z1, m):
        self.comb = n, long, across, t
        p = [(0, 0), (0, across)]
        for y in self.ys()[::-1]:
            p += [(4, y + t / 2), (long, y + t / 2), (long, y - t / 2), (4, y - t / 2)]
        super().__init__(poly(*p, (4, 0)), z0, z1, m=m)

    def ys(self):
        n, _long, across, _t = self.comb
        return np.linspace(0, across, n + 2)[1:-1]

    def geo(self) -> Geo:
        _n, long, across, t = self.comb
        back = box(0, 4, 0, across, self.z0 + 0.05, self.z1 - 0.05).geo()
        return join([back, box(1, long, -t / 2, t / 2, self.z0, self.z1).geo().copies([T(0, y) for y in self.ys()])]).copies([self.m])


class CableTray(Route):
    """The underside of the tray is z = 0, the middle of its width runs along the line."""
    id, label, set = "cable_tray", "Cable tray", "Routes"
    words = ("cable duct", "cable ladder", "wire way", "kabelgoot", "kabelbaan", "Kabelrinne", "Kabeltrasse")
    looks = {"cable": Look("Cables", "cable_black"), "slotted": Look("Galvanised steel, slotted", "perforated")}
    start = {"length": 3000, "width": 300, "side": 60, "corner": 100, "every": 1500, "holds": "wall", "drop": 500, "cables": 6, "thick": 25,
             "drawn": "full", "more": []}
    fields = (Route.LENGTH, Field("width", "Width", 50, 600, table=tuple(SHEET)), Field("side", "Side height", 30, 120, table=(35, 60, 85, 110)),
              Field("corner", "Corner radius", 20, 1000, step=10, tip="Of the inside of its corners"),
              Field("every", "Supports at most", 300, 3000, step=50, tip="How far its supports stand apart"),
              Field("holds", "Held by", unit="", choices=(("wall", "Arms on a wall, on its right"), ("ceiling", "Rods from above"), ("none", "Nothing"))),
              Field("drop", "Rods", 100, 3000, step=10, tip="From its underside up to what the rods hang from"),
              Field("cables", "Cables", 0, 20, "", step=1, whole=True), Field("thick", "Thickest cable", 6, 60, step=1),
              FULL_LIGHT, Route.MORE)
    tries = ("4 m x 200", "6000 x 400 x 110", "2500 x 100")

    def read(self, text, s):
        ns = numbers(text)
        if not ns:
            return Typed(s, self.hint())
        t = self.with_(s, **{k: n.mm for k, n in zip(("length", "width", "side"), ns)})
        return Typed(t.s, say(t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        return f"{s['length']:g} x {s['width']:g} x {s['side']:g}"

    def drawn(self, s, points):
        """Two points: straight from one to the other, also up a wall. More: level."""
        p = [np.asarray(q, float) for q in points]
        d = p[-1] - p[0]
        ln = float(np.linalg.norm(d))
        if len(p) == 2 and abs(d[2]) > 1 and ln > 1:
            t = self.with_({**s, "more": []}, length=ln)
            u = d / ln
            side = np.cross((0, 0, 1.0), u) if math.hypot(d[0], d[1]) > 1e-3 * ln else np.array((0, 1.0, 0))
            m = T(*p[0])
            m[:3, 0], m[:3, 1] = u, side / np.linalg.norm(side)
            m[:3, 2] = np.cross(m[:3, 0], m[:3, 1])
            return Typed(t.s, t.note, t.anyway), m
        return super().drawn(s, points)

    def arrows(self, s):
        return [Arrow("length", self.end(s), (1, 0, 0), s["length"], label="Length"),
                Arrow("width", (s["length"] / 2, s["width"] / 2, s["side"]), (0, 1, 0), s["width"], 2.0, "Width")]

    def lie(self, s) -> list:
        """(aside, up, radius) of every cable that fits, the thick ones first in each row."""
        out, room, z = [], s["width"] / 2 - 4, 1.2
        y, high = -room, 0.0
        for i in range(s["cables"]):
            r = s["thick"] * FILL[i % len(FILL)] / 2
            if 2 * r > 2 * room:
                break
            if y + 2 * r > room:
                y, z, high = -room, z + high + 0.5, 0.0
            if z + 2 * r > s["side"] + 0.5 * s["thick"]:
                break
            out.append((y + r, z + r, r))
            y, high = y + 2 * r + 2.5, max(high, 2 * r)
        return out

    def bend(self, s):
        return s["corner"] + s["width"] / 2

    def wide(self, s):
        return -s["width"] / 2, s["width"] / 2, self.bend(s)

    def slots(self, s) -> list:
        """The middles of the slots in its bottom: on the straight stretches only."""
        p, R, out = self.path(s), self.bend(s), []
        lens, tu = np.diff(stretch(p)), turns(p)
        rows = max(1, int((s["width"] - 30) // 50))
        ys = (np.arange(rows) - (rows - 1) / 2) * 50
        for i, ln in enumerate(lens):
            a, b = ((min(R * math.tan(tu[j] / 2), 0.45 * ln) if tu[j] > 1e-3 else 0) + 40 for j in (i, i + 1))
            n = int((ln - a - b) // 60)
            if n < 1:
                continue
            m = frame(p, stretch(p), stretch(p)[i] + 1e-6)
            for k in range(n + 1):
                x = a + (ln - a - b) * k / n
                out += [m @ T(x, y) for y in ys]
        return out

    def notes(self, s):
        fit = len(self.lie(s))
        many = s["drawn"] == "full" and len(self.slots(s)) > SLOTS
        return say(super().notes(s), f"Only {fit} of the {s['cables']} cables fit" if fit < s["cables"] else "",
                   "Too many slots to cut one by one: drawn light" if many else "")

    def parts(self, s):
        p, w, H, bend = self.path(s), s["width"], s["side"], self.bend(s)
        d, t = stretch(p), between(SHEET, w)[0]
        slots = self.slots(s)
        light = s["drawn"] == "light" or len(slots) > SLOTS
        # each a hair askew, no two neighbours alike: no three corners in one line
        cut = [] if light else [q @ R("z", 0.1 * (i % 7 - 3)) for i, q in enumerate(slots)]
        tray = [Slotted(ribbon(p, -w / 2, w / 2, bend), 0, t, cut)]
        for k in (-1, 1):
            a, b = sorted((k * w / 2, k * (w / 2 - t)))
            tray.append(Plate(ribbon(p, a, b, bend), 0.5 * t, H))
            a, b = sorted((k * (w / 2 - 0.3 * t), k * (w / 2 - 12)))
            if w > 30:
                tray.append(Plate(ribbon(p, a, b, bend), H - 1.4 * t, H - 0.2 * t))
        out = {"Tray": ("slotted" if light else "galvanised", tray)}
        if s["holds"] != "none":
            spots = post_places(p, d, s["every"], min(250.0, d[-1] / 6), bend)
            ms = [frame(p, d, x) for x in spots]
            if s["holds"] == "wall":
                y = -w / 2 - 25                                          # the wall
                arm = [Plate(poly((y + 5, -1), (w / 2 + 10, -1), (w / 2 + 10, -16), (y + 5, -70)), -2, 2, m=T(0) @ _ACROSS),
                       box(-20, 20, y + 5, w / 2 + 10, -3, 0), box(-25, 25, y, y + 6, -110, 40)]
                bolts = [hexes(10, 0, 7)]
                turn = along((0, y + 5.8, 0), (0, 1, 0))
                heads = [T(0, 0, z) @ turn for z in (20, -90)]
            else:
                y = w / 2 + 25
                arm = [Plate(poly((-20, -21), (20, -21), (20, 0), (18, 0), (18, -19), (-18, -19), (-18, 0), (-20, 0)), -y - 25, y + 25, m=_THROUGH)]
                arm += [Turn(poly((0, -30), (5, -30), (5, s["drop"]), (0, s["drop"])), sides=12, m=T(0, k * y)) for k in (-1, 1)]
                arm += [box(-25, 25, k * y - 25, k * y + 25, s["drop"] - 5, s["drop"]) for k in (-1, 1)]
                bolts, heads = [hexes(10, -29, -21)], [T(0, -y), T(0, y)]
            out["Supports"] = ("galvanised", [Copies(arm, ms)])
            out["Bolts"] = ("bolts", [Copies([Copies(bolts, heads)], ms)])
        cables = []
        for y, z, r in self.lie(s):
            q = beside(p, y) + (0, 0, z)
            for a, b in ((0, 1), (-1, -2)):                              # they go on a little past its ends
                u = q[a] - q[b]
                q[a] += u / np.linalg.norm(u) * 40
            cables += bar(q, r, max(bend, 6 * r), sides=16)
        if cables:
            out["Cables"] = ("cable", cables)
        return {"": out}


_ACROSS = np.array(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)), float)                  # an outline in (y, z), thick along x
_THROUGH = np.array(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)), float)                # an outline in (−x, z), thick along y


# ---- safety fence -----------------------------------------------------------------------------------------------------

PANELS = 14                                                              # so many are drawn wire by wire


class Fence(Route):
    """Posts along the line on z = 0, a mesh panel between every two; its door opens to the left of the line."""
    id, label, set = "fence", "Safety fence", "Routes"
    words = ("machine guard", "guarding", "mesh panel", "enclosure", "hekwerk", "machineafscherming", "Schutzzaun", "EN ISO 14120")
    looks = {"mesh": Look("Fence panels", "paint_satin", "RAL 9005", 0.05), "sheer": Look("Fence panels, light", "expanded", "RAL 9005"),
             "post": Look("Fence posts", "paint_satin", "RAL 1018", 0.05)}
    start = {"length": 4000, "height": 2000, "every": 1500, "door": "left", "wide": 900, "at": 0, "drawn": "full", "more": []}
    fields = (Field("length", "Length", 1000, 30000, step=10, tip="Of the first straight run"),
              Field("height", "Height", 1000, 3000, table=(1400, 2000, 2300), tip="From the floor to the top of its panels"),
              Field("every", "Panels at most", 300, 2000, step=50, tip="From post to post"),
              Field("door", "Door", unit="", choices=(("left", "Hinged at its near post"), ("right", "Hinged at its far post"), ("none", "None"))),
              Field("wide", "Door width", 600, 1500, step=10), Field("at", "Door starts at", 0, 30000, step=10, tip="Along the first run"),
              FULL_LIGHT, Route.MORE)
    tries = ("6 m", "3000 x 2300", "5000 x 1400")
    POST, LOW = 50.0, 100.0

    def fix(self, s):
        t = super().fix(s)
        o = t.s
        room, note = o["length"] - self.POST - 300, ""                    # beside a door there is always a panel
        if o["door"] != "none" and o["wide"] > room:
            o, note = {**o, "wide": room}, "A narrower door: the fence is short"
        most = round(o["length"] - o["wide"] - self.POST, 1)
        return Typed({**o, "at": most} if o["at"] > most else o, note)

    def read(self, text, s):
        ns = numbers(text)
        if not ns:
            return Typed(s, self.hint())
        t = self.with_(s, **{k: n.mm for k, n in zip(("length", "height"), ns)})
        return Typed(t.s, say(t.note, unused(ns, 2)), t.anyway)

    def text(self, s):
        return f"{s['length']:g} x {s['height']:g}"

    def bays(self, s) -> tuple:
        """(posts' distances, bays (from, to), the door's bay or None)"""
        d = stretch(self.path(s))
        cuts = [(a, b) for a, b in zip(d, d[1:])]
        door = None
        if s["door"] != "none":
            bay = s["wide"] + self.POST
            a = s["at"] if s["at"] >= 250 else 0.0
            if s["length"] - a - bay < 250:                              # a rest too short for a panel goes away
                a = s["length"] - bay
            door = (a, a + bay)
            rest = [(0.0, a), door, (door[1], s["length"])]
            cuts[0:1] = [c for c in rest if c[1] - c[0] > 1]
        ps, bays = [0.0], []
        for c in cuts:
            q = [c[0], c[1]] if c == door else spread(c[0], c[1], s["every"]).tolist()
            bays += list(zip(q, q[1:]))
            ps += q[1:]
        return ps, bays, door

    def notes(self, s):
        ps, bays, door = self.bays(s)
        heavy = s["drawn"] == "full" and len(bays) > PANELS
        return say(super().notes(s), f"{len(ps)} posts, {len(bays) - bool(door)} panels", "Many panels: drawn light" if heavy else "", "Its distance to the danger: EN ISO 13857")

    def arrows(self, s):
        return [Arrow("length", self.end(s), (1, 0, 0), s["length"], label="Length"),
                Arrow("height", (0, 0, s["height"]), (0, 0, 1), s["height"], label="Height")]

    def joints(self, s):
        _ps, _bays, door = self.bays(s)
        if not door:
            return []
        near = s["door"] == "left"
        x = door[0] + 25 if near else door[1] - 25
        return [Joint("door", "Door", (x, 34.0, 0.0), (0, 0, 1.0 if near else -1.0), low=0.0, high=110.0)]

    def panel(self, w, h, light) -> tuple:
        """(frame, mesh) of a panel from x = 0 to ``w``, z = 0 to ``h``, its middle on y = 0."""
        f = 20.0
        ring = Plate(poly((0, 0), (w, 0), (w, h), (0, h)), -10, 10, inner=[poly((f, f), (w - f, f), (w - f, h - f), (f, h - f))], m=UP_X)
        if light:
            return [ring], [box(f - 2, w - f + 2, -1, 1, f - 2, h - f + 2)]

        nx, nz = max(1, round((w - 2 * f) / 50) - 1), max(1, round((h - 2 * f) / 30) - 1)
        lie = T(f - 6, 0, f) @ UP_X
        a = Wires(nz, w - 2 * f + 12, h - 2 * f, 2.5, 0.1, 2.6, lie)
        up = T(f, 0, f - 6) @ UP_X @ np.array(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1)), float)
        b = Wires(nx, h - 2 * f + 12, w - 2 * f, 3.0, 0.1, 3.1, up)
        return [ring], [a, b]

    def parts(self, s):
        p, H, half = self.path(s), s["height"], self.POST / 2
        d = stretch(p)
        ps, bays, door = self.bays(s)
        light = s["drawn"] == "light" or len(bays) > PANELS
        post = [Plate(tube_outline(50, 50, 2)[0], 7, H + 20, inner=[tube_outline(50, 50, 2)[1]]), box(-60, 60, -60, 60, 0, 8), box(-25, 25, -25, 25, H + 18, H + 22)]
        ms = [frame(p, d, min(x, d[-1] - 1e-6)) for x in ps]
        tu = turns(p)
        for i in range(1, len(p) - 1):                                   # a corner's post stands across the corner
            j = int(np.argmin(np.abs(np.array(ps) - d[i])))
            a, b = frame(p, d, d[i] - 1e-3), frame(p, d, d[i] + 1e-3)
            u = a[:2, 0] + b[:2, 0]
            u /= np.linalg.norm(u)
            ms[j] = T(*p[i])
            ms[j][:2, :2] = ((u[0], -u[1]), (u[1], u[0]))
        few = len(ps) <= PANELS
        bolt = [Copies(nut_on(10, 8, 6, 8) if few else [hexes(10, 8, 18)], [T(-42, -42), T(42, 42)])]
        out = {"Posts": ("post", [Copies(post, ms)]), "Bolts": ("bolts", [Copies(bolt, ms)])}
        high = H - self.LOW
        kinds = {}
        for a, b in bays:
            if (a, b) == door:
                continue
            ta, tb = (next((tu[i] for i in range(len(p)) if abs(d[i] - x) < 1e-6), 0.0) for x in (a, b))
            room = [half + 5 + (0 if t < 1e-3 else 25 * math.tan(t / 2) * 0.6) for t in (ta, tb)]
            w = b - a - sum(room)
            if w < 90:                                                   # two posts so close need no panel
                continue
            kinds.setdefault(round(w, 3), []).append((frame(p, d, a + 1e-6) @ T(room[0] - 1e-6, 0, self.LOW)))
        frames, mesh = [], []
        for w, at_ in kinds.items():
            r, q = self.panel(w, high, light)
            frames.append(Copies(r, at_))
            mesh.append(Copies(q, at_))
            clips = [box(k0, k1, -14, 14, z - 20, z + 20) for z in (120, high - 120) for k0, k1 in ((-14, 4), (w - 4, w + 14))]
            frames.append(Copies(clips, at_))
        if frames:
            if light:
                out["Frames"], out["Mesh"] = ("mesh", frames), ("sheer", mesh)
            else:
                out["Frames"], out["Mesh"] = ("mesh", frames), ("mesh", mesh)
        tree = {"": out}
        if door:
            w = door[1] - door[0] - 2 * half - 16
            m = T(door[0] + half + 8, 0, self.LOW)
            r, q = self.panel(w, high, light)
            near = s["door"] == "left"
            x, y = (-8, w) if near else (w + 8, 0)                       # the hinges' side, the handle's side
            hinge = [Turn(poly((0, z - 40), (8, z - 40), (8, z + 40), (0, z + 40)), sides=12, m=T(x, 34)) for z in (250, high - 250)]
            hinge += [box(*sorted((x, x + (30 if near else -30))), 9, 34, z - 30, z + 30) for z in (250, high - 250)]
            k = -1 if near else 1
            z = 1000 - self.LOW
            lock = [box(*sorted((y + k * 2, y + k * 62)), -24, 24, z - 90, z + 90)]
            grip = bar([(y + k * 32, 20, z - 60), (y + k * 32, 60, z - 60), (y + k * 32, 60, z + 60), (y + k * 32, 20, z + 60)], 8, 16, sides=16)
            tree["Door"] = {"Door frame": ("mesh", [Copies(r + hinge, [m])]), "Door mesh": ("sheer" if light else "mesh", [Copies(q, [m])]),
                            "Lock": ("post", [Copies(lock, [m])]), "Handle": ("bolts", [Copies(grip, [m])])}
        return tree


KINDS = (CableTray(), Fence())
