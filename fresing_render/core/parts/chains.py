"""Chains and belts with their two wheels (task 0859f): a roller chain on sprockets, a toothed belt on pulleys, V-belts on
pulleys. The number of links (the belt's length) is one that exists, the **centre distance is worked out from it** and said.

The way round the wheels is the app's own: ``core/tracks.py`` ``Loop`` – a pitch of chain is one tooth on a wheel –, so what
is drawn here is what ``blender/tracks.py`` lets run (``blender/parts_drives.run``). For that the links have to be parts of
their own: the setting ``apart``. Drawn whole, a chain is one part and light.

**Sizes** (mm), read 23 Dec 2026 from ``12sqawdwq/ForgeSpec-Studio`` (commit 594cfc3, MIT), a transcription of the "Machinery
Design Handbook", 6th edition:
- chains ISO 606 B (GB/T 1243-2006, vol. 3 p. 900); tooth gaps: its table 14-2-9 (seat, flank, seat angle: the middle between its
  biggest and smallest shape) and tip diameters (14-2-11). Tooth widths: ``solidcraft-sprockets`` (commit 9b38b96, MIT);
- toothed belts HTD (JB/T 7512.1-1994, 14-1-51 and -56: tooth, height, widths, lengths in teeth), pulleys (JB/T 7512.2-1994,
  14-1-58, -61, -62: grooves, widths, flanges; fewest teeth: 14-1-67);
- V-belt pulleys (GB/T 10412-2002, ISO 4183), their diameters (14-1-10), datum lengths (GB/T 11544-2012, ISO 4184); the section of the
  belts SPZ and SPA: ``cadbuildr-drives`` (commit 8fcc8cc, MIT); of SPB and SPC no table was found: width and height follow from the groove.
**Ours, no standard:** hubs, webs and their holes; the pin length of 16B (worked out between its neighbours).
A toothed belt lies on its wheels in straight pieces a tooth long, as a chain does: for the same teeth its pitch circle is up to
0.5 % bigger than the round one of the tables.
"""
from __future__ import annotations

import math
import re
from functools import lru_cache

import numpy as np

from . import Arrow, Field, Joint, Kind, Look, Typed, nearest, num, numbers, say, unused
from .. import tracks
from .drives import Port, key_size
from .rolling import keyed_bore
from .shapes import Copies, Plate, R, T, Turn, along, arc, circle, line, poly


# ---- the way round two wheels -----------------------------------------------------------------------------------------

def loop_for(z1, z2, p, c):
    """The app's own ``Loop`` round two wheels of ``z1`` and ``z2`` teeth, the first at the origin, the second at x = ``c``,
    run through anticlockwise. Lengths in the unit of ``p``."""
    X, Y, Z = np.eye(3)
    wheels = []
    for i, z in enumerate((z1, z2)):
        w = tracks.WheelFit(np.array((c * i, 0.0)), p / 2 / math.sin(math.pi / z), 1, True, i)
        w.tooth = 2 * math.pi / z
        wheels.append(w)
    (a, r1), (b, r2) = ((w.centre, w.radius) for w in wheels)
    k = math.acos((r1 - r2) / c)                                         # where the straight runs leave the wheels
    u = np.array((math.cos(k), math.sin(k)))
    d = u * (1, -1)
    wheels[0].wrap, wheels[1].wrap = 2 * math.pi - 2 * k, 2 * k
    out = tracks.Loop(np.zeros(3), X, Y, Z, float(p), wheels)
    out.kinds = ["ARC", "LINE", "ARC", "LINE"]
    out.data = [(0, k), (a + r1 * d, b + r2 * d), (1, -k), (b + r2 * u, a + r1 * u)]
    t = math.sqrt(c * c - (r1 - r2) ** 2)
    out.lengths = np.array((wheels[0].wrap * z1 * p / 2 / math.pi, t, wheels[1].wrap * z2 * p / 2 / math.pi, t))
    out.starts = np.concatenate(([0.0], np.cumsum(out.lengths)[:-1]))
    return out


def length_of(z1, z2, p, c):
    """The length of the loop, in pitches."""
    d = p / 2 / math.sin(math.pi / z1) - p / 2 / math.sin(math.pi / z2)
    k = math.acos(d / c)
    return (2 * math.sqrt(c * c - d * d)) / p + (1 - k / math.pi) * z1 + k / math.pi * z2


@lru_cache(4096)
def centre_for(z1, z2, p, n):
    """The centre distance at which ``n`` pitches fit round; 0 = they are too few for these wheels."""
    lo, hi = abs(p / 2 / math.sin(math.pi / z1) - p / 2 / math.sin(math.pi / z2)) * (1 + 1e-9) + 1e-6, n * p
    if length_of(z1, z2, p, lo) > n:
        return 0.0
    for _i in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if length_of(z1, z2, p, mid) < n else (lo, mid)
    return 0.5 * (lo + hi)


def first_pin(loop):
    """Where round the loop the pins stand: one of them in the middle of the first wheel's wrap."""
    return float(np.mod(0.5 * loop.lengths[0], loop.pitch))


def seat(loop, w, c0):
    """The angle (degrees) at which a pin lies on wheel ``w``: there it has a gap."""
    i = 0 if w == 0 else 2
    k = math.ceil((loop.starts[i] - c0) / loop.pitch - 1e-9)
    q = loop.point2(c0 + k * loop.pitch) - loop.wheels[w].centre
    return math.degrees(math.atan2(q[1], q[0]))


def tangent(loop, c):
    """A frame at ``c`` on the loop: x the way it runs, y outwards, z across (its bottom side up: a turn, no mirror)."""
    e = 1e-4 * loop.pitch
    a = loop.point2(c)
    d = loop.point2(c + e) - loop.point2(c - e)
    d /= np.linalg.norm(d)
    m = np.eye(4)
    m[:2, 0], m[:2, 1], m[2, 2], m[:2, 3] = d, (d[1], -d[0]), -1.0, a
    return m


# ---- what the three share ---------------------------------------------------------------------------------------------

def wheel_body(outline, turns, width, root, bore, hub, side, webbed=True, sides=None):
    """A wheel's body about z, its teeth ``width`` wide about z = 0: a hub to ``side`` (+1 / -1), holes where there is room."""
    hole = keyed_bore(bore)
    h = width / 2
    out = max(1.1 * bore, 1.0 * width, 0.6 * hub)
    n = 6
    mid = 0.5 * (hub + 0.94 * root)
    rh = min(0.30 * (0.94 * root - hub), 0.40 * mid)
    holes = [(mid * math.cos(q), mid * math.sin(q), rh) for q in (np.arange(n) + 0.5) * 2 * math.pi / n] if webbed and rh > 0.09 * root else []
    z0, z1 = sorted((-side * (h - 0.02 * width), side * (h + out)))
    return [Plate(outline, -h, h, holes=holes, inner=[circle(0.97 * hub)], turns=turns, sides=sides), Plate(circle(hub), z0, z1, inner=[hole])], out


def hub_for(bore):
    """The hub a bore needs: its keyway and some wall."""
    return bore / 2 + key_size(bore)[3] + 0.14 * bore + 1.5


def bore_in(room):
    """The biggest bore whose hub stays inside the radius ``room``."""
    lo, hi = 0.0, 2 * room
    for _i in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if hub_for(mid) <= room else (lo, mid)
    return math.floor(100 * lo) / 100


class TwoWheels(Kind):
    """The first wheel's middle at the origin, the second on +x; shafts along z."""
    set = "Drives"
    places = ("round", "face")
    many = 600                                                           # links at the most
    wheel = "Sprocket"

    def pitch(self, s):
        raise NotImplementedError

    def count(self, s, c) -> int:
        """How many pitches there are at about this centre distance: a number that exists."""
        raise NotImplementedError

    def least(self, s) -> float:
        """The least centre distance: the wheels clear of each other."""
        raise NotImplementedError

    def room(self, s, i) -> float:
        """How big wheel ``i``'s hub may be (radius)."""
        raise NotImplementedError

    def bores(self, o, notes):
        for i in (0, 1):
            k = f"bore{i + 1}"
            big = bore_in(self.room(o, i))
            if o[k] > big:
                o[k] = big
                notes.append(f"{self.field(k).label}: held at {num(big)} mm, the most in this wheel")

    def links(self, s) -> int:
        """The number of links (teeth of the belt) of settled settings."""
        return self.count(s, s["centre"])

    def loop(self, s):
        return loop_for(s["z1"], s["z2"], self.pitch(s), centre_for(s["z1"], s["z2"], self.pitch(s), self.links(s)))

    size_of = ("z1", "z2")                                               # what makes a wheel bigger

    def fit(self, s, dia):
        return self.bored(s, 0, dia)

    def bored(self, s, i, dia):
        """Wheel ``i`` for a shaft of this diameter: when its hub has no room for it, it gets bigger, and the other wheel with it."""
        k, other = self.size_of[i], self.size_of[1 - i]
        o, f = dict(s), self.field(k)
        steps = self.table(k, s) or range(int(s[k]), int(f.hi) + 1)
        for v in steps:
            if v < s[k]:
                continue
            o[k] = v
            if bore_in(self.room(o, i)) >= dia:
                break
        note = ""
        if o[k] != s[k]:
            q = s[other] * o[k] / s[k]
            o[other] = nearest(q, self.table(other, s)) if self.table(other, s) else min(round(q), int(self.field(other).hi))
            note = f"{f.label} {self.called(k, o[k], o)}: smaller has no room for a shaft of {num(dia)} mm"
        t = self.with_(o, **{f"bore{i + 1}": dia})
        return Typed(t.s, say(note, t.note), t.anyway)

    def ratio(self, s):
        return s["z1"] / s["z2"]

    def joints(self, s):
        a, b = f"{self.wheel.lower()} 1", f"{self.wheel.lower()} 2"
        return [Joint(a, f"{self.wheel} 1", (0, 0, 0), (0, 0, 1)), Joint(b, f"{self.wheel} 2", (s["centre"], 0, 0), (0, 0, 1), follows=a, ratio=self.ratio(s))]

    def faces(self, s, i) -> tuple:
        """(the lower, the upper end of wheel ``i``'s bore along z)."""
        raise NotImplementedError

    def ports(self, s):
        out = []
        for i, x in enumerate((0.0, s["centre"])):
            lo, hi = self.faces(s, i)
            j = f"{self.wheel.lower()} {i + 1}"
            up = self.key_up(s, i)
            out += [Port(f"bore {i + 1}", j, (x, 0, lo), (0, 0, 1), s[f"bore{i + 1}"], up, False, hi - lo),
                    Port(f"bore {i + 1} back", j, (x, 0, hi), (0, 0, -1), s[f"bore{i + 1}"], up, False, hi - lo)]
        return out

    def key_up(self, s, i):
        return (1, 0, 0)

    def hint(self):
        return "Type the size, the teeth and about how far apart: " + self.tries[0]


# ---- a roller chain ---------------------------------------------------------------------------------------------------

# pitch, roller, inner width, pin, inner plate's height, outer plate's height, inner link's width, between the outer plates, pin's length, tooth
CHAINS = {"05B": (8, 5, 3, 2.31, 7.11, 7.11, 4.77, 4.9, 8.6, 2.7), "06B": (9.525, 6.35, 5.72, 3.28, 8.26, 8.26, 8.53, 8.66, 13.5, 5.2),
          "08B": (12.7, 8.51, 7.75, 4.45, 11.81, 10.92, 11.3, 11.43, 17, 7.1), "10B": (15.875, 10.16, 9.65, 5.08, 14.73, 13.72, 13.28, 13.41, 19.6, 9),
          "12B": (19.05, 12.07, 11.68, 5.72, 16.13, 16.13, 15.62, 15.75, 22.7, 11), "16B": (25.4, 15.88, 17.02, 8.28, 21.08, 21.08, 25.45, 25.58, 36.1, 16),
          "20B": (31.75, 19.05, 19.56, 10.19, 26.42, 26.42, 29.01, 29.14, 43.2, 18.4), "24B": (38.1, 25.4, 25.4, 14.63, 33.4, 33.4, 37.92, 38.05, 53.4, 24),
          "28B": (44.45, 27.94, 30.99, 15.9, 37.08, 37.08, 46.58, 46.71, 65.1, 29.4), "32B": (50.8, 29.21, 30.99, 17.81, 42.29, 42.29, 45.57, 45.7, 67.4, 29.4)}


@lru_cache(256)
def sprocket(p, d1, z):
    """One gap of a sprocket and the tooth after it (an outline for ``Plate(turns=z)``, the gap on +x)."""
    rp = p / 2 / math.sin(math.pi / z)
    ri, re_ = 0.505 * d1, math.sqrt(0.12 * d1 * (z + 2) * 0.008 * d1 * (z * z + 180))
    a = math.radians(65 - 45 / z)                                        # half the seat's angle: 120 … 140 less 90 / z
    u = np.array((-math.cos(a), math.sin(a)))
    seat_, e = np.array((rp, 0.0)) + ri * u, np.array((rp, 0.0)) + (ri + re_) * u
    ra = 0.5 * (2 * rp + p * (1 - 1.6 / z) - d1 + 2 * rp + 1.25 * p - d1) / 2
    far = np.linalg.norm(e)
    for _i in range(200):                                                # where the flank reaches the tip circle, on the gap's side
        k = (far * far + re_ * re_ - ra * ra) / (2 * far * re_)
        if abs(k) < 1:
            b = math.atan2(-e[1], -e[0]) + math.acos(k) * 1.0
            q = e + re_ * np.array((math.cos(b), math.sin(b)))
            w = math.atan2(q[1], q[0])
            if 0 < w < 0.92 * math.pi / z:
                break
        ra -= 0.005 * p
    s0 = math.atan2(*(seat_ - e)[::-1])
    b = s0 + (b - s0 + math.pi) % (2 * math.pi) - math.pi
    deg = math.degrees
    m = e * (1, -1)
    return [arc(m, re_, -deg(b), -deg(s0)), arc((rp, 0), ri, 180 + deg(a), 180 - deg(a)), arc(e, re_, deg(s0), deg(b)), arc((0, 0), ra, deg(w), 360 / z - deg(w))], ra


class ChainDrive(TwoWheels):
    __doc__ = TwoWheels.__doc__
    id, label = "chain", "Chain with two sprockets"
    words = ("chain", "roller chain", "sprocket", "ketting", "tandwiel", "kettingwiel", "Kette", "Rollenkette", "Kettenrad")
    start = {"size": "08B", "z1": 17, "z2": 34, "centre": 306.044, "bore1": 24, "bore2": 30, "apart": False}
    fields = (Field("size", "Chain", unit="", choices=tuple((k, f"{k} ({num(v[0])} mm)") for k, v in CHAINS.items())),
              Field("z1", "Teeth", 11, 150, "", whole=True), Field("z2", "Teeth, second sprocket", 11, 150, "", whole=True),
              Field("centre", "Centres", 30, 20000, step=1, tip="About how far apart the shafts are: the chain has whole links, the nearest distance is taken"),
              Field("bore1", "Bore", 3, 500, step=1), Field("bore2", "Bore, second sprocket", 3, 500, step=1),
              Field("apart", "Links as parts of their own", tip="Needed to let the chain run"))
    looks = {"wheel": Look("Sprockets", "steel_machined", "", 0.08), "chain": Look("Chains", "black_oxide", "", 0.1)}
    tries = ("08B 17:34 x 310", "16B 17:51 x 900", "10B 1:3")

    def pitch(self, s):
        return CHAINS[s["size"]][0]

    def least(self, s):
        p, d1 = CHAINS[s["size"]][:2]
        return sum(sprocket(p, d1, s[k])[1] for k in ("z1", "z2")) + 0.8 * p

    def count(self, s, c):
        p, z = self.pitch(s), (s["z1"], s["z2"])
        c = max(c, self.least(s))
        n = 2 * round(length_of(*z, p, c) / 2)                           # even: inner and outer links take turns
        while centre_for(*z, p, n) < self.least(s) - 1e-6:
            n += 2
        return min(n, self.many)

    def room(self, s, i):
        p, _d1, _b, _d, h2, h3 = CHAINS[s["size"]][:6]
        return p / 2 / math.tan(math.pi / s[f"z{i + 1}"]) - max(h2, h3) / 2 - 0.03 * p

    def fix(self, s):
        o, notes = dict(s), []
        p, z = self.pitch(s), (o["z1"], o["z2"])
        top = centre_for(*z, p, self.many)
        if o["centre"] > top + 1e-3:
            notes.append(f"Centres: held at {num(round(top, 1))} mm, {self.many} links")
        elif o["centre"] < self.least(o) - 1e-3:
            notes.append(f"Centres: closer than {num(round(self.least(o), 1))} mm the sprockets touch")
        o["centre"] = round(centre_for(*z, p, self.count(o, o["centre"])), 4)
        self.bores(o, notes)
        return Typed(o, say(*notes))

    def read(self, text, s):
        t = re.sub(r"(\d),(\d)", r"\1.\2", str(text)[:200].lower())
        typed, o, notes = {}, dict(s), []
        m = re.search(r"(?<!\d)(\d{1,2})\s*b\b(?:\s*-\s*1)?", t)
        if m:
            k = f"{int(m[1]):02d}B"
            if k not in CHAINS:
                return Typed(s, f"There is no chain {k} here: {', '.join(CHAINS)}")
            if k != s["size"]:                                           # as many links as before, not as many mm
                q = CHAINS[k][0] / self.pitch(s)
                typed.update(centre=s["centre"] * q, bore1=round(s["bore1"] * q), bore2=round(s["bore2"] * q))
            o["size"], t = k, t[:m.start()] + " " + t[m.end():]
        t, notes = teeth_in(t, s, typed, 11)
        ns = numbers(t)
        typed.update(zip(("centre", "bore1", "bore2"), (n.mm for n in ns)))
        if not typed and o == s:
            return Typed(s, notes or self.hint())
        order = [k for k in ("z1", "z2", "centre", "bore1", "bore2") if k in typed]
        t = self.with_(o, **{k: typed[k] for k in order})
        return Typed(t.s, say(notes, t.note, unused(ns, 3)))

    def text(self, s):
        return f"{s['size']} {s['z1']}:{s['z2']} x {num(round(s['centre'], 2))} x {num(s['bore1'])} x {num(s['bore2'])}"

    def notes(self, s):
        n = self.links(s)
        return f"{n} links, {num(round(n * self.pitch(s)))} mm · centres {num(round(s['centre'], 2))} mm · {num(round(s['z2'] / s['z1'], 3))} : 1"

    def arrows(self, s):
        r2 = self.pitch(s) / 2 / math.sin(math.pi / s["z2"])
        return [Arrow("centre", (s["centre"], 0, 0.8 * CHAINS[s["size"]][8] + hub_for(s["bore2"])), (1, 0, 0), s["centre"], 1.0, "Centres"),
                Arrow("z2", (s["centre"] + r2, 0, 0), (1, 0, 0), s["z2"], 2 * math.pi / self.pitch(s), "Teeth")]

    def hub(self, s, i):
        return min(max(hub_for(s[f"bore{i + 1}"]), 0.0), self.room(s, i) + 0.02)

    def faces(self, s, i):
        b = CHAINS[s["size"]][9]
        bore = s[f"bore{i + 1}"]
        return -b / 2, b / 2 + max(1.1 * bore, b, 0.6 * self.hub(s, i))

    def key_up(self, s, i):
        loop = self.loop(s)
        a = math.radians(seat(loop, i, first_pin(loop)))
        return (math.cos(a), math.sin(a), 0)

    @staticmethod
    def link(size, outer):
        """A link between two hinges, the first at the origin, the second at x = pitch; z across the chain. The inner one has the
        rollers, the outer one the pins."""
        p, d1, b1, d2, h2, h3, b2, b3, b4, _bf = CHAINS[size]
        t = 0.46 * (b2 - b1)
        k = 12                                                           # a link is small and there are many: few facets
        h, z0 = (h3 / 2, b3 / 2) if outer else (h2 / 2, b1 / 2)
        plate = lambda a, b: Plate([arc((0, 0), h, 90, 270), line((0, -h), (p, -h)), arc((p, 0), h, -90, 90), line((p, h), (0, h))], a, b, sides=k)
        r, w = (d2 / 2, b4 / 2) if outer else (d1 / 2, b1 / 2 + 0.2 * t)
        rolls = Copies([Turn(poly((0, -w), (r, -w), (r, w), (0, w)), sides=k)], [T(), T(p)])
        return [plate(z0, z0 + t), plate(-z0 - t, -z0), rolls]

    def frames(self, s):
        """Of every link, in order: x from its first hinge to its second, z across."""
        loop = self.loop(s)
        m = loop.matrices(first_pin(loop) + np.arange(self.links(s)) * loop.pitch)
        out = np.array(m)
        out[:, :3, 1], out[:, :3, 2] = m[:, :3, 2], -m[:, :3, 1]         # x, outwards, across
        return list(out)

    def parts(self, s):
        p, d1 = CHAINS[s["size"]][:2]
        bf = CHAINS[s["size"]][9]
        loop = self.loop(s)
        c0 = first_pin(loop)
        out = {}
        for i, z in enumerate((s["z1"], s["z2"])):
            tooth_, _ra = sprocket(p, d1, z)
            root = p / 2 / math.sin(math.pi / z) - 0.505 * d1
            body, _ln = wheel_body(tooth_, z, bf, root, s[f"bore{i + 1}"], self.hub(s, i), 1)
            out[f"Sprocket {i + 1}"] = {"Sprocket": ("wheel", [Copies(body, [T(s["centre"] * i) @ R("z", seat(loop, i, c0))])])}
        at = self.frames(s)
        if s["apart"]:
            out["Chain"] = {f"Link {k + 1}": ("chain", [Copies(self.link(s["size"], k % 2), [m])]) for k, m in enumerate(at)}
        else:
            out["Chain"] = {"Chain": ("chain", [Copies(self.link(s["size"], True), at[1::2]), Copies(self.link(s["size"], False), at[::2])])}
        return out


def teeth_in(t, s, typed, least):
    """Two numbers of teeth ("19:38") or a ratio ("1:3") out of a text into ``typed``: (the rest of the text, a note)."""
    g = re.search(r"(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)", t)
    if not g:
        return t, ""
    a, b, note = float(g[1]), float(g[2]), ""
    if min(a, b) <= 0:
        return t[:g.start()] + " " + t[g.end():], "A wheel needs teeth"
    if min(a, b) < least and max(a, b) < 3 * least:
        typed["z2"] = round(s["z1"] * b / a)
        note = f"{num(a)}:{num(b)} with {s['z1']} teeth: {s['z1']}:{typed['z2']}"
    else:
        typed["z1"], typed["z2"] = round(a), round(b)
    return t[:g.start()] + " " + t[g.end():], note


# ---- a toothed belt ---------------------------------------------------------------------------------------------------

# pitch, belt: tooth's width, height, tip radius, whole height; widths; pulley: gap's depth, radius, mouth, corner, how much wider, flange's
# height and thickness; from the pitch line to the tip circle (half of 2 delta); fewest teeth
HTD = {"3M": (3, 1.78, 1.22, 0.87, 2.4, (6, 9, 15), 1.28, 0.91, 1.90, 0.30, 1.3, 2.2, 1.75, 0.381, 10),
       "5M": (5, 3.05, 2.06, 1.49, 3.8, (9, 15, 20, 25, 30, 40), 2.16, 1.56, 3.25, 0.50, 1.3, 3.0, 2.0, 0.572, 14),
       "8M": (8, 5.15, 3.38, 2.46, 6.0, (20, 25, 30, 40, 50, 60, 70, 85), 3.54, 2.57, 5.35, 0.81, 2.0, 4.7, 2.75, 0.686, 22),
       "14M": (14, 9.40, 6.02, 4.50, 10, (30, 40, 55, 85, 100, 115, 130, 150, 170), 6.20, 4.65, 9.80, 1.43, 3.5, 7.2, 3.25, 1.397, 28)}
TEETH = {"3M": (40, 48, 50, 59, 64, 67, 69, 75, 84, 88, 92, 100, 113, 128, 140, 153, 162, 167, 179, 188, 211, 250, 312, 600),
         "5M": (59, 60, 64, 70, 75, 80, 84, 90, 95, 100, 104, 110, 112, 113, 120, 123, 127, 129, 134, 139, 142, 148, 160, 166, 169, 172, 174, 178, 180, 184, 186, 188,
                190, 195, 200, 205, 210, 225, 229, 254, 259, 270, 276, 284, 319, 360, 374, 400, 470),
         "8M": (52, 53, 60, 70, 75, 80, 90, 95, 100, 105, 107, 110, 115, 120, 125, 130, 132, 135, 140, 150, 156, 160, 174, 175, 178, 180, 200, 220, 225, 250, 280, 284,
                300, 325, 350, 381, 400, 410, 450, 550),
         "14M": (69, 85, 100, 110, 115, 127, 135, 143, 150, 157, 165, 175, 185, 200, 225, 240, 250, 275, 309, 327, 354, 380)}


class ToothBelt(TwoWheels):
    __doc__ = TwoWheels.__doc__
    id, label, wheel = "toothbelt", "Toothed belt with two pulleys", "Pulley"
    words = ("timing belt", "toothed belt", "synchronous belt", "HTD", "pulley", "tandriem", "riem", "Zahnriemen", "Riemen")
    start = {"size": "8M", "z1": 24, "z2": 48, "centre": 254.1608, "w": 30, "bore1": 24, "bore2": 30, "apart": False}
    fields = (Field("size", "Belt", unit="", choices=tuple((k, f"HTD {k}") for k in HTD)), Field("z1", "Teeth", 10, 200, "", whole=True),
              Field("z2", "Teeth, second pulley", 10, 200, "", whole=True),
              Field("centre", "Centres", 15, 5000, step=1, tip="About how far apart the shafts are: the nearest belt that exists is taken"),
              Field("w", "Belt width", 6, 170, whole=True), Field("bore1", "Bore", 2, 500, step=1), Field("bore2", "Bore, second pulley", 2, 500, step=1),
              Field("apart", "Belt in pieces of a tooth", tip="Needed to let the belt run"))
    looks = {"wheel": Look("Pulleys", "aluminium_machined", "", 0.05), "belt": Look("Belts", "belt_rubber")}
    tries = ("8M 24:48 x 250 x 30", "5M 20:60 x 300", "14M 1:2")

    def table(self, key, s):
        return HTD[s["size"]][5] if key == "w" else ()

    def pitch(self, s):
        return HTD[s["size"]][0]

    def least(self, s):
        p, back, k = self.pitch(s), HTD[s["size"]], 0
        for i in ("z1", "z2"):
            k += p / 2 / math.sin(math.pi / s[i]) + back[11]
        return k + 1

    def belts(self, s) -> dict:
        """{teeth of a belt that exists: its centre distance} for these wheels."""
        out = {}
        for n in TEETH[s["size"]]:
            c = centre_for(s["z1"], s["z2"], self.pitch(s), n)
            if c >= self.least(s):
                out[n] = c
        if not out:                                                      # no belt of the table is long enough: made to length
            n = math.ceil(length_of(s["z1"], s["z2"], self.pitch(s), self.least(s)))
            out[n] = centre_for(s["z1"], s["z2"], self.pitch(s), n)
        return out

    def count(self, s, c):
        b = self.belts(s)
        return min(b, key=lambda n: (abs(b[n] - c), n))

    def room(self, s, i):
        x = HTD[s["size"]]
        return x[0] / 2 / math.sin(math.pi / s[f"z{i + 1}"]) - x[13] - x[6] - 0.25 * x[2]

    def fix(self, s):
        o, notes, x = dict(s), [], HTD[s["size"]]
        for i, k in enumerate(("z1", "z2")):
            if o[k] < x[14]:
                o[k] = x[14]
                notes.append(f"{x[14]} teeth are the least for HTD {s['size']}")
        w = nearest(o["w"], x[5])
        if w != o["w"]:
            notes.append(f"HTD {o['size']} comes {', '.join(map(str, x[5]))} mm wide: {w}")
            o["w"] = w
        b = self.belts(o)
        n = self.count(o, o["centre"])
        if n in TEETH[o["size"]] and abs(b[n] - o["centre"]) > 1e-3 and n in (min(b), max(b)):
            notes.append(f"The {'shortest' if n == min(b) else 'longest'} belt for these pulleys has {n} teeth")
        o["centre"] = round(b[n], 4)
        self.bores(o, notes)
        return Typed(o, say(*notes))

    def with_(self, s, **typed):
        t = super().with_(s, **typed)
        return Typed(t.s, t.note)                                        # a width in between is not made

    def read(self, text, s):
        t = re.sub(r"(\d),(\d)", r"\1.\2", str(text)[:200].lower())
        typed, o = {}, dict(s)
        m = re.search(r"(?<![\d.])(3|5|8|14|20)\s*m\b(?!\s*x)", t)
        if m:
            k = f"{m[1]}M"
            if k not in HTD:
                return Typed(s, f"There is no HTD {k} here: {', '.join(HTD)}")
            if k != s["size"]:
                q, ws = HTD[k][0] / self.pitch(s), HTD[k][5]
                typed.update(centre=s["centre"] * q, w=nearest(s["w"] * q, ws), bore1=round(s["bore1"] * q), bore2=round(s["bore2"] * q))
                if min(s["z1"], s["z2"]) < HTD[k][14]:
                    f = HTD[k][14] / min(s["z1"], s["z2"])
                    typed["z1"], typed["z2"] = round(s["z1"] * f), round(s["z2"] * f)
            o["size"], t = k, re.sub(r"htd", " ", t[:m.start()] + " " + t[m.end():])
        t, note = teeth_in(t, s, typed, 10)
        ns = numbers(t)
        typed.update(zip(("centre", "w", "bore1", "bore2"), (n.mm for n in ns)))
        if not typed and o == s:
            return Typed(s, note or self.hint())
        t = self.with_(o, **{k: typed[k] for k in ("z1", "z2", "centre", "w", "bore1", "bore2") if k in typed})
        return Typed(t.s, say(note, t.note, unused(ns, 4)))

    def text(self, s):
        return f"{s['size']} {s['z1']}:{s['z2']} x {num(round(s['centre'], 2))} x {num(s['w'])} x {num(s['bore1'])} x {num(s['bore2'])}"

    def notes(self, s):
        n = self.links(s)
        return ("" if n in TEETH[s["size"]] else "No belt of the table is long enough · ") + f"Belt with {n} teeth, {num(n * self.pitch(s))} mm · centres {num(round(s['centre'], 2))} mm · {num(round(s['z2'] / s['z1'], 3))} : 1"

    def pull(self, s, key, value):
        if key != "centre" or not math.isfinite(value):
            return super().pull(s, key, value)
        t = self.settle(dict(s, centre=min(max(value, 15), 5000)))
        return Typed(t.s, t.note)

    def arrows(self, s):
        r2 = self.pitch(s) / 2 / math.sin(math.pi / s["z2"])
        return [Arrow("centre", (s["centre"], 0, self.faces(s, 1)[1]), (1, 0, 0), s["centre"], 1.0, "Centres"),
                Arrow("z2", (s["centre"] + r2, 0, 0), (1, 0, 0), s["z2"], 2 * math.pi / self.pitch(s), "Teeth")]

    def hub(self, s, i):
        return min(hub_for(s[f"bore{i + 1}"]), self.room(s, i) + 0.02)

    def width(self, s):
        """Of a pulley's teeth."""
        x = HTD[s["size"]]
        return s["w"] + x[10] + (2 if s["w"] > 100 else 0)

    def faces(self, s, i):
        b, bore = self.width(s), s[f"bore{i + 1}"]
        h, t = self.hub(s, i), HTD[s["size"]][12]
        return -b / 2 - t, b / 2 + max(0.5 * bore, 0.35 * h, 2 * t)

    def key_up(self, s, i):
        loop = self.loop(s)
        a = math.radians(seat(loop, i, first_pin(loop)))
        return (math.cos(a), math.sin(a), 0)

    @staticmethod
    def gap(size, z):
        """One gap of a pulley and the tooth after it, the gap on +x."""
        p, _s, _h, _rt, _hs, _w, deep, rg, mouth, corner, _b, _k, _t, off, _n = HTD[size]
        ro = p / 2 / math.sin(math.pi / z) - off
        c = np.array((ro - deep + rg, 0.0))
        a = math.radians(97)
        q = c + rg * np.array((math.cos(a), math.sin(a)))
        e = 0.45 * corner
        m = np.array((ro - e, mouth / 2 - 0.1 * e))
        w = math.asin(min((mouth / 2 + 0.7 * e) / ro, 0.99))
        w = min(w, 0.92 * math.pi / z)
        tip = np.array((ro * math.cos(w), ro * math.sin(w)))
        f = np.array((1, -1))
        return [line(tip * f, m * f), line(m * f, q * f), arc(c, rg, 263, 97), line(q, m), line(m, tip), arc((0, 0), ro, math.degrees(w), 360 / z - math.degrees(w))], ro

    @staticmethod
    def tooth(size, up=0.0):
        """A belt's tooth, pointing to -y (inwards), its foot in the belt; y = 0 is the pitch line, ``up`` lifts it."""
        _p, wide, h, rt, _hs, *_x = HTD[size]
        off = HTD[size][13]
        c = -off - h + rt + up
        return [arc((0, c), rt, 180, 360), line((rt, c), (wide / 2, -off + up)), line((wide / 2, -off + up), (wide / 2, -off + up + 0.4 * off)),
                line((wide / 2, -off + up + 0.4 * off), (-wide / 2, -off + up + 0.4 * off)), line((-wide / 2, -off + up + 0.4 * off), (-wide / 2, -off + up)),
                line((-wide / 2, -off + up), (-rt, c))]

    def parts(self, s):
        x = HTD[s["size"]]
        p, off, back = x[0], x[13], x[4] - x[2] - x[13]
        loop, w = self.loop(s), s["w"]
        c0, n = first_pin(loop), self.links(s)
        out = {}
        b, tf = self.width(s), x[12]
        for i, z in enumerate((s["z1"], s["z2"])):
            teeth_, ro = self.gap(s["size"], z)
            hub, bore = self.hub(s, i), s[f"bore{i + 1}"]
            lo, hi = self.faces(s, i)
            root = ro - x[6]
            mid = 0.5 * (hub + 0.92 * root)
            rh = min(0.30 * (0.92 * root - hub), 0.40 * mid)
            holes = [(mid * math.cos(q), mid * math.sin(q), rh) for q in (np.arange(6) + 0.5) * math.pi / 3] if rh > 0.09 * root else []
            body = [Plate(teeth_, -b / 2, b / 2, holes=holes, inner=[circle(0.97 * hub)], turns=z), Plate(circle(hub), lo + 0.02 * tf, hi, inner=[keyed_bore(bore)])]
            if z == min(s["z1"], s["z2"]):                               # the small one keeps the belt on: a flange on each side
                e = 0.4 * tf
                for g in (-1, 1):
                    m = T(0, 0, g * b / 2) @ (np.eye(4) if g > 0 else R("x", 180))
                    body.append(Turn(poly((root - 0.1 * x[6], 0.01), (ro, 0.01), (ro + x[11], e), (ro + x[11], e + 0.6 * tf), (ro, tf), (root - 0.1 * x[6], tf)), m=m))
            out[f"Pulley {i + 1}"] = {"Pulley": ("wheel", [Copies(body, [T(s["centre"] * i) @ R("z", seat(loop, i, c0))])])}
        at = c0 + np.arange(n) * p
        if not s["apart"]:
            r1, r2 = (q.radius for q in loop.wheels)
            k = math.degrees(loop.data[0][1])
            cx = s["centre"]
            pt = lambda c, r, a: (c + r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
            band = lambda d: [arc((0, 0), r1 + d, k, 360 - k), line(pt(0, r1 + d, -k), pt(cx, r2 + d, -k)), arc((cx, 0), r2 + d, -k, k),
                              line(pt(cx, r2 + d, k), pt(0, r1 + d, k))]
            out["Belt"] = {"Belt": ("belt", [Plate(band(back), -w / 2, w / 2, inner=[band(-off)], sides=96),
                                             Copies([Plate(self.tooth(s["size"]), -w / 2 + 0.02, w / 2 - 0.02)], [tangent(loop, c) for c in at])])}
            return out
        lift = min(r.radius for r in loop.wheels) * (1 - math.cos(math.pi / min(s["z1"], s["z2"])))         # a piece's middle lies that much inside its hinges
        lo, hi = lift - off, lift + back
        ends = 0.5 * p + hi * math.tan(math.pi / min(s["z1"], s["z2"]))  # so long that the back stays closed on the small pulley
        cord = 0.4 * min(-lo, hi)
        m = loop.matrices(at - 0.5 * p)
        frames = np.array(m)
        frames[:, :3, 1], frames[:, :3, 2] = m[:, :3, 2], -m[:, :3, 1]
        made = {}
        for i in (0, 1):                                                 # every other one a hair thinner: no two faces in one plane
            e = 0.03 * i
            piece = [Plate(poly((p / 2 - ends, 0.4 * lo), (0, lo + e), (p, lo + e), (p / 2 + ends, 0.4 * lo), (p / 2 + ends, hi - e), (p / 2 - ends, hi - e)), -w / 2 + e, w / 2 - e),
                     Plate(self.tooth(s["size"], lift), -w / 2 + 0.05, w / 2 - 0.05, m=T(p / 2)),
                     Copies([Turn(poly((0, -0.3 * w), (cord, -0.3 * w), (cord, 0.3 * w), (0, 0.3 * w)), sides=8)], [T(), T(p)])]
            made[i] = piece
        out["Belt"] = {f"Tooth {k + 1}": ("belt", [Copies(made[k % 2], [f])]) for k, f in enumerate(frames)}
        return out


# ---- V-belts ----------------------------------------------------------------------------------------------------------

# datum width, above and below the datum line in the pulley, between two grooves, from a groove to the edge, rim; 34 degrees up to this diameter, else 38;
# belt: width on top, height; belts: datum lengths from … to
VEE = {"SPZ": (8.5, 2, 9, 12, 8, 5.5, 80, 9.7, 8, 630, 3550), "SPA": (11, 2.75, 11, 15, 10, 6, 118, 12.7, 10, 800, 4500),
       "SPB": (14, 3.5, 14, 19, 12.5, 7.5, 190, 16.3, 13, 1250, 8000), "SPC": (19, 4.8, 19, 25.5, 17, 10, 315, 22, 18, 2000, 12500)}
LONG = (630, 710, 800, 900, 1000, 1120, 1250, 1400, 1600, 1800, 2000, 2240, 2500, 2800, 3150, 3550, 4000, 4500, 5000, 5600, 6300, 7100, 8000, 9000, 10000, 11200, 12500)
DATUM = {"SPZ": (63, 71, 75, 80, 90, 100, 112, 125, 132, 140, 150, 160, 180, 200, 224, 250, 280, 315, 355, 400, 500, 630),
         "SPA": (90, 95, 100, 106, 112, 118, 125, 132, 140, 150, 160, 180, 200, 224, 250, 280, 315, 355, 400, 450, 500, 560, 630, 710, 800),
         "SPB": (140, 150, 160, 170, 180, 200, 224, 250, 280, 315, 355, 400, 450, 500, 560, 600, 630, 710, 750, 800, 900, 1000, 1120),
         "SPC": (224, 236, 250, 265, 280, 300, 315, 335, 355, 400, 450, 500, 560, 600, 630, 710, 750, 800, 900, 1000, 1120, 1250, 1400, 1600, 2000)}


class VBelt(TwoWheels):
    """The first pulley's middle at the origin, the second on +x; shafts along z. The pulleys turn, the belts are drawn as one piece
    that looks the same wherever it runs: they stand still."""
    id, label, wheel = "vbelt", "V-belts with two pulleys", "Pulley"
    words = ("V-belt", "vee belt", "belt drive", "pulley", "v-snaar", "V-riem", "riemschijf", "Keilriemen", "Riemenscheibe")
    start = {"size": "SPA", "d1": 125, "d2": 250, "centre": 501.5767, "belts": 2, "bore1": 38, "bore2": 42}
    fields = (Field("size", "Belt", unit="", choices=tuple((k, k) for k in VEE)), Field("d1", "Pulley", 63, 2000, step=1), Field("d2", "Second pulley", 63, 2000, step=1),
              Field("centre", "Centres", 50, 7000, step=1, tip="About how far apart the shafts are: the nearest belt that exists is taken"),
              Field("belts", "Belts", 1, 8, "", whole=True), Field("bore1", "Bore", 4, 500, step=1), Field("bore2", "Bore, second pulley", 4, 500, step=1))
    looks = {"wheel": Look("Pulleys", "cast_iron", "", 0.05), "belt": Look("Belts", "belt_rubber")}
    size_of = ("d1", "d2")
    tries = ("SPA 125:250 x 500", "3 x SPB 180:355 x 900", "SPZ 80:160")

    def table(self, key, s):
        return DATUM[s["size"]] if key in ("d1", "d2") else ()

    @staticmethod
    def around(d1, d2, c):
        """The datum length at a centre distance."""
        r1, r2 = d1 / 2, d2 / 2
        k = math.acos((r1 - r2) / c)
        return 2 * math.sqrt(c * c - (r1 - r2) ** 2) + 2 * (math.pi - k) * r1 + 2 * k * r2

    @staticmethod
    @lru_cache(4096)
    def apart(d1, d2, ln):
        """The centre distance of a belt of datum length ``ln``; 0 = too short."""
        lo, hi = abs(d1 - d2) / 2 * (1 + 1e-9) + 1e-6, ln
        if VBelt.around(d1, d2, lo) > ln:
            return 0.0
        for _i in range(80):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if VBelt.around(d1, d2, mid) < ln else (lo, mid)
        return 0.5 * (lo + hi)

    def least(self, s):
        x = VEE[s["size"]]
        return (s["d1"] + s["d2"]) / 2 + 2 * x[1] + 2

    def lengths(self, s) -> dict:
        x = VEE[s["size"]]
        out = {ln: self.apart(s["d1"], s["d2"], ln) for ln in LONG if x[9] <= ln <= x[10]}
        out = {ln: c for ln, c in out.items() if c >= self.least(s)}
        if not out:
            ln = math.ceil(self.around(s["d1"], s["d2"], self.least(s)))
            out[ln] = self.apart(s["d1"], s["d2"], ln)
        return out

    def links(self, s):
        """The belt's datum length, mm."""
        b = self.lengths(s)
        return min(b, key=lambda n: (abs(b[n] - s["centre"]), n))

    def ratio(self, s):
        return s["d1"] / s["d2"]

    def root(self, s, i):
        x = VEE[s["size"]]
        return s[f"d{i + 1}"] / 2 - x[2]

    def room(self, s, i):
        return self.root(s, i) - 1

    def fix(self, s):
        o, notes = dict(s), []
        least = DATUM[o["size"]][0]
        for k in ("d1", "d2"):
            if o[k] < least:
                o[k] = least
                notes.append(f"Ø {num(least)} is the smallest pulley for {o['size']}")
        b, ln = self.lengths(o), self.links(o)
        if abs(b[ln] - o["centre"]) > 1e-3 and ln in LONG and ln in (min(b), max(b)):
            notes.append(f"The {'shortest' if ln == min(b) else 'longest'} belt for these pulleys is {ln} mm")
        o["centre"] = round(b[ln], 4)
        self.bores(o, notes)
        return Typed(o, say(*notes))

    def read(self, text, s):
        t = re.sub(r"(\d),(\d)", r"\1.\2", str(text)[:200].lower())
        typed, o = {}, dict(s)
        m = re.search(r"(?:(\d+)\s*x\s*)?\b(sp[zabc])\b", t)
        if m:
            o["size"] = m[2].upper()
            if m[1]:
                typed["belts"] = float(m[1])
            if o["size"] != s["size"]:
                q = VEE[o["size"]][0] / VEE[s["size"]][0]
                for k in ("d1", "d2"):
                    typed[k] = nearest(s[k] * q, DATUM[o["size"]])
                typed.update(centre=s["centre"] * q, bore1=round(s["bore1"] * q), bore2=round(s["bore2"] * q))
            t = t[:m.start()] + " " + t[m.end():]
        g = re.search(r"(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)", t)
        note = ""
        if g:
            a, b = float(g[1]), float(g[2])
            t = t[:g.start()] + " " + t[g.end():]
            if min(a, b) > 0 and max(a, b) < 20:
                d1 = typed.get("d1", s["d1"])
                typed["d2"] = nearest(d1 * b / a, DATUM[o["size"]])
                note = f"{num(a)}:{num(b)} with Ø {num(d1)}: Ø {num(typed['d2'])}"
            else:
                typed["d1"], typed["d2"] = a, b
        ns = numbers(t)
        typed.update(zip(("centre", "bore1", "bore2"), (n.mm for n in ns)))
        if not typed and o == s:
            return Typed(s, self.hint())
        t = self.with_(o, **{k: typed[k] for k in ("d1", "d2", "centre", "belts", "bore1", "bore2") if k in typed})
        return Typed(t.s, say(note, t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        return f"{s['belts']} x {s['size']} {num(s['d1'])}:{num(s['d2'])} x {num(round(s['centre'], 2))} x {num(s['bore1'])} x {num(s['bore2'])}"

    def called(self, key, v, s):
        return f"Ø {num(v)}" if key in ("d1", "d2") else super().called(key, v, s)

    def notes(self, s):
        ln = self.links(s)
        return say(super().notes(s), "" if ln in LONG else f"No {s['size']} belt of the table is long enough", f"Belt {num(ln)} mm · centres {num(round(s['centre'], 2))} mm · {num(round(s['d2'] / s['d1'], 3))} : 1")

    def pull(self, s, key, value):
        if key != "centre" or not math.isfinite(value):
            return super().pull(s, key, value)
        t = self.settle(dict(s, centre=min(max(value, 50), 7000)))
        return Typed(t.s, t.note)

    def arrows(self, s):
        return [Arrow("centre", (s["centre"], 0, self.faces(s, 1)[1]), (1, 0, 0), s["centre"], 1.0, "Centres"),
                Arrow("d2", (s["centre"] + s["d2"] / 2, 0, 0), (1, 0, 0), s["d2"], 2.0, "Pulley")]

    def width(self, s):
        x = VEE[s["size"]]
        return (s["belts"] - 1) * x[3] + 2 * x[4]

    def hub(self, s, i):
        return min(hub_for(s[f"bore{i + 1}"]), self.room(s, i))

    def faces(self, s, i):
        b = self.width(s)
        return -b / 2 - 0.02 * b, max(b / 2 + 0.02 * b, -b / 2 + 1.5 * s[f"bore{i + 1}"])

    def pulley(self, s, i):
        bd, ha, hf, e, _f, rim, small, *_x = VEE[s["size"]]
        r, b, n = s[f"d{i + 1}"] / 2, self.width(s), s["belts"]
        t = math.tan(math.radians(17 if 2 * r <= small else 19))
        ro, rr = r + ha, r - hf
        hub, bore = self.hub(s, i), s[f"bore{i + 1}"]
        lo, hi = self.faces(s, i)
        ri = rr - rim
        solid = ri - hub < 0.16 * r                                      # no room for a web: one block
        inner = 0.97 * hub if solid else ri
        c = 0.04 * bd
        pts = [(inner, -b / 2), (ro, -b / 2, c)]
        for k in range(n):
            z = (k - (n - 1) / 2) * e
            pts += [(ro, z - bd / 2 - ha * t, c), (rr, z - bd / 2 + hf * t, c), (rr, z + bd / 2 - hf * t, c), (ro, z + bd / 2 + ha * t, c)]
        pts += [(ro, b / 2, c), (inner, b / 2)]
        out = [Turn(poly(*pts)), Plate(circle(hub), lo, hi, inner=[keyed_bore(bore)])]
        if not solid:
            tw, mid = 0.22 * b + 1, 0.5 * (hub + ri)
            rh = min(0.30 * (ri - hub), 0.45 * mid)
            out.append(Plate(circle(ri + 0.3 * rim), -tw / 2, tw / 2, inner=[circle(0.97 * hub)],
                             holes=[(mid * math.cos(q), mid * math.sin(q), rh) for q in np.arange(5) * 2 * math.pi / 5] if rh > 0.07 * r else []))
        return out

    def parts(self, s):
        bd, ha, hf, e, _f, _rim, _small, top, high, *_x = VEE[s["size"]]
        c, r1, r2 = s["centre"], s["d1"] / 2, s["d2"] / 2
        out = {f"Pulley {i + 1}": {"Pulley": ("wheel", [Copies(self.pulley(s, i), [T(c * i)])])} for i in (0, 1)}
        k = math.degrees(math.acos((r1 - r2) / c))
        t = math.tan(math.radians(17))                                   # narrower than every groove: it does not cut its flanks
        up = min(ha, (top - bd) / 2 / t)
        w = lambda q: bd / 2 + q * t - 0.05                              # half the belt's width, q above its datum line
        low = -(high - up)
        low = max(low, 0.4 - hf)
        sec = lambda r: poly((r + low, -w(low)), (r + up, -w(up)), (r + up, w(up)), (r + low, w(low)))
        d = np.array((math.cos(math.radians(k)), math.sin(math.radians(k))))
        ln = math.sqrt(c * c - (r1 - r2) ** 2)
        run = []
        for g in (1, -1):
            a = np.array((r1 * d[0], g * r1 * d[1], 0.0))
            b = np.array((c + r2 * d[0], g * r2 * d[1], 0.0))
            run.append(Plate(sec(0), 0, ln, m=along(a, b - a, (d[0], g * d[1], 0))))
        one = [Turn(sec(r1), k, 360 - k), Turn(sec(r2), -k, k, m=T(c)), *run]
        out["Belts"] = {"Belts": ("belt", [Copies(one, [T(0, 0, (i - (s["belts"] - 1) / 2) * e) for i in range(s["belts"])])])}
        return out


KINDS = (ChainDrive(), ToothBelt(), VBelt())
