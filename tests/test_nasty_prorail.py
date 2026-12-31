"""Task 0906c, the independent tester's railways: ProRail's form, filled with yards built from known geometry and with rows as
damaged as an answer can be. Everything is invented; nothing is asked of a server. The docstrings of the parts "gone wrong once"
say what the code did when the tester found it (28 Dec 2026)."""

import copy
import json
import math
import random
import re
import signal
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_places as MP  # noqa: E402
import make_test_prorail as T  # noqa: E402
import place_server as SV  # noqa: E402
import test_place_fetch as FT  # noqa: E402
from test_place_fetch import app, only_here, srv  # noqa: E402, F401 - the server, no network

from fresing_render.blender import place_fetch as F  # noqa: E402
from fresing_render.core import geo, mapdata, place_nl, place_store  # noqa: E402
from fresing_render.core import place_prorail as PR  # noqa: E402
from fresing_render.core import rail_line as L  # noqa: E402
from fresing_render.core import rail_points as RPT  # noqa: E402
from fresing_render.core import rail_types as RT  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import real_rail_heights as RH  # noqa: E402
from fresing_render.core import real_rails as RR  # noqa: E402

SIZE = 1000.0
RAIL = dict(railway="rail", gauge="1435")


# ------------------------------------------------------------------------------------------------- a railway that is known

class Yard(T._Rail):
    """Tracks built from known geometry in ProRail's own form, round the place ``at`` of the Dutch grid; the truth beside it."""

    def __init__(self, at=(150_000.0, 530_000.0), turn=0.0):
        super().__init__()
        self.o, self.w = np.array(at, float), turn
        self.lat, self.lon = (round(float(v), 7) for v in place_nl.from_rd(*at))
        self.loc = geo.Local(self.lat, self.lon)
        self.o = np.array([float(v) for v in place_nl.to_rd(self.lat, self.lon)])
        self.high = lambda x, y: 3.0 + 0.0 * x             # NAP, of the unturned plan
        self.cants, self.own = {}, {}                       # the cant of a line in its tightest bend; its own height by metre

    def pose(self, x, y, h=0.0):
        """A place of the plan (unturned) -> in the grid."""
        c, s = math.cos(self.w), math.sin(self.w)
        return (float(self.o[0] + c * x - s * y), float(self.o[1] + s * x + c * y), h + self.w)

    def plan(self, p):
        d = np.asarray(p, float).reshape(-1, 2) - self.o
        c, s = math.cos(self.w), math.sin(self.w)
        return np.column_stack([c * d[:, 0] + s * d[:, 1], c * d[:, 1] - s * d[:, 0]])

    def here(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        return np.column_stack(self.loc.xy(*place_nl.from_rd(p[:, 0], p[:, 1])))

    def z(self, p):
        q = self.plan(p)
        return self.high(q[:, 0], q[:, 1])

    def lay(self, name, at, pieces, switches=(), legs=(("", ""), ("", "")), cant=0.0, flip=False, z=None) -> L.Line:
        """One line, cut into ProRail's tracks at the blades of ``switches`` [(metre, 1 : n, +1 left | -1 right, +1 the branch goes
        on | -1 back, number)]. ``flip`` = ProRail counts it from its other end."""
        whole = L.Line(*at, [tuple(map(float, e)) for e in pieces if e[0] > 1e-9])
        cuts = sorted(switches)
        parts = T._split([e for e in pieces if e[0] > 1e-9], [c[0] for c in cuts])
        m = 0.0
        for i, part in enumerate(parts):
            p, h = whole.at(m)[0], float(whole.heading(m))
            leg = [legs[0] if i == 0 else None, legs[1] if i == len(parts) - 1 else None]
            for e, c in ((0, cuts[i - 1] if i else None), (1, cuts[i] if i < len(cuts) else None)):
                if c is not None:
                    ahead = (e == 0) == (c[3] > 0)         # behind the blades: the other side than the branch's
                    leg[e] = (T._id(c[4]), ("R" if c[2] > 0 else "L") if ahead else "V")
            long = sum(e[0] for e in part)
            if flip:
                part, leg = [(a, -k1, -k0) for a, k0, k1 in part[::-1]], leg[::-1]
                p, h = whole.at(m + long)[0], float(whole.heading(m + long)) + math.pi
            who = f"{name}.{i}"
            before = {k: len(self.rows[k]) for k in ("height", "cant")}
            sharp = [max((max(abs(b), abs(c)) for _a, b, c in e), default=0.0) for e in (part, pieces)]
            ln = self.track(who, (float(p[0]), float(p[1]), h), part, tuple(leg), cant * sharp[0] / max(sharp[1], 1e-12))
            del self.rows["height"][before["height"]:]
            self._heights(who, ln, z and (lambda m, ln=ln: z(whole.locate(*ln.at(np.atleast_1d(m))[0].T)[0])))
            self.truth.pop(who)
            m += long
        for mm, n, side, way, i in cuts:
            row = RT.POINTS[PR.row_of(n)[0]]
            q = whole.at(mm + way * RPT.sizes(row)[0])[0]
            self.turnout(T._id(i), i, "Links" if side > 0 else "Rechts", n, q)
        self.truth[name] = whole
        self.cants[name] = cant
        if z:
            self.own[name] = z
        return whole

    def _heights(self, name, ln, z=None):
        s = np.linspace(0.0, ln.length, max(2, math.ceil(ln.length / 20.0) + 1))
        f = z or (lambda m: self.z(ln.at(np.atleast_1d(m))[0]))
        e = 0.01
        for a, b in zip(s, s[1:]):
            u, v = float(f(a)[0]), float(f(b)[0])
            g = [1000.0 * float((f(q + e)[0] - f(q - e)[0]) / (2 * e)) for q in (a, b)]
            self.row("height", SIGMATRAJECT_GUID=T._id(name), M_SIGMATRAJECT_BEGIN=round(float(a), 4),
                     M_SIGMATRAJECT_EIND=round(float(b), 4), HOOGTE_BEGIN=round(u, 4), HOOGTE_EIND=round(v, 4),
                     HELLING_BEGIN=round(g[0], 4), HELLING_EIND=round(g[1], 4))

    def branch(self, host: L.Line, m, n, side, way, i, more, name, legs=("", ""), cant=0.0, **kw):
        """The track that leaves ``host`` at metre ``m`` through a turnout, then ``more`` pieces. Along a bent track the turnout is
        bent with it, and it lies in the plane of the host's rails (``cant`` = the host's in its tightest bend): from the turnout's
        end on the slope that gives goes over into the ground's own, rounded with 5 km or more."""
        p, h = host.at(m)[0], float(host.heading(m))
        first = self.through(n, side, host, m, way)
        at = (float(p[0]), float(p[1]), h + (0.0 if way > 0 else math.pi))
        if cant and np.abs(host.k(np.array([0.0, m, host.length]))).max() > 0.0:
            whole = L.Line(*at, [tuple(map(float, e)) for e in [*first, *more]])
            top = max(max(abs(b), abs(c)) for b, c in zip(host.k0, host.k1))
            u = np.arange(0.0, whole.length, 0.25)         # … so long as both lie on the same sleepers
            q = whole.at(u)[0]
            on = np.abs(np.asarray(host.locate(q[:, 0], q[:, 1])[1])) > 2.6
            end = max(sum(e[0] for e in first), float(u[on.argmax()]) if on.any() else 0.0)

            def plane(s):
                s = np.atleast_1d(np.asarray(s, float))
                q = whole.at(s)[0]
                u, o, _past = host.locate(q[:, 0], q[:, 1])
                return -np.asarray(host.k(u)) / top * cant / 1500.0 * np.asarray(o)
            d0, d1 = float(plane(end)[0]), float(plane(end)[0] - plane(end - 0.5)[0]) / 0.5
            far = max(40.0, 5000.0 * abs(d1))

            def z(s):
                s = np.atleast_1d(np.asarray(s, float))
                u = np.clip(s - end, 0.0, far)
                return self.z(whole.at(s)[0]) + np.where(s <= end, plane(np.minimum(s, end)), d0 + d1 * (u - u * u / (2.0 * far)))
            kw["z"] = z
        return self.lay(name, at, [*first, *more], (), ((T._id(i), "L" if side > 0 else "R"), legs), **kw)

    def track(self, name, at, pieces, *a, **k):
        """As the sample's, but each end of a piece says its own way round (a transition from a right bend to a left one)."""
        n = len(self.rows["line"])
        out = super().track(name, at, pieces, *a, **k)
        m, s = 0.0, out
        for r in self.rows["line"][n:]:
            b = r["attributes"]
            e = min(0.3 * b["ELEMENT_LENGTE"], 0.01)       # (a little inside the piece)
            for end, v in (("BEGIN", m + e), ("EIND", m + b["ELEMENT_LENGTE"] - e)):
                if b[f"STRAAL_{end}"] is not None:
                    b[f"ROTATIE_{end}"] = "CCW" if float(s.k(min(v, s.length))) > 0 else "CW"
            m += b["ELEMENT_LENGTE"]
        return out

    @staticmethod
    def through(n, side, host, m, way):
        """The branch's way through a turnout 1 : n that begins at metre ``m`` of ``host``: the host's own bends, and its own on top."""
        row = RT.POINTS[PR.row_of(n)[0]]
        a = RPT.angle(row) * row.r
        rest = max(RPT.sizes(row)[2], 0.5)
        x, y = (m, m + a + rest) if way > 0 else (m - a - rest, m)
        q = host.part(x, y)
        q = q if way > 0 else q.turned()
        one, two = T._split([(float(u), float(v), float(w)) for u, v, w in zip(q.L, q.k0, q.k1)], [a])
        return [*((u, v + side / row.r, w + side / row.r) for u, v, w in one), *two]

    def packed(self) -> dict:
        return {k: PR.pack(v) for k, v in self.rows.items()}

    def answers(self) -> dict:
        return {k: {"features": v} for k, v in self.rows.items()}

    def railway(self) -> PR.Railway:
        return PR.read(self.packed(), self.lat, self.lon)

    def map(self, extra=(), rough=0.4, shift=0.0, step=30.0, only=None, seed=1, **tags):
        """The map of the same tracks: ``rough`` m of drawing error, all of it ``shift`` m to the left."""
        m, r = MP.Map(seed), random.Random(seed)
        for name, line in self.truth.items():
            if only is not None and name not in only:
                continue
            s = np.linspace(0.0, line.length, max(2, math.ceil(line.length / step) + 1))
            p, h = line.at(s)[0], line.heading(s)
            p = self.here(p + shift * np.column_stack([-np.sin(h), np.cos(h)]))
            p = p + np.array([[r.uniform(-rough, rough) * 0.7 for _ in "xy"] for _ in s])
            m.way([tuple(e) for e in p.round(3).tolist()], **{**RAIL, **tags})
        for pts, tg in extra:
            q = self.here([self.pose(x, y)[:2] for x, y in pts])
            m.way([tuple(e) for e in q.round(3).tolist()], **tg)
        return m.data(self.lat, self.lon)


def build(y: Yard, street_map=None, railway=None, ground=None, size=SIZE, step=2.0, **more):
    d = mapdata.read(json.dumps(street_map if street_map is not None else y.map()).encode())
    if ground is None:
        n = RP.T.Terrain.new(size, size, step, (0.0, 0.0)).base.shape
        ground = np.full(n, 2.5)
    return RP.make(d, y.lat, y.lon, size, step=step, rails=True, country="NL", prorail=railway or y.railway(), ground=ground, **more)


def samples(y, step=2.0, by=2.0, size=SIZE):
    """{name: the truth's places inside the square}."""
    out = {}
    for name, line in y.truth.items():
        p = y.here(line.at(np.arange(0.0, line.length + 1e-9, step))[0])
        p = p[(np.abs(p) < size / 2 - by).all(1)]
        if len(p):
            out[name] = p
    return out


def tracks(pl):
    return {i: w for i, w in pl.rails.worked.tracks.items() if "/" not in i}


def geometry_faults(y, pl, near=0.25, size=SIZE, twice=True) -> list:
    """Where the tracks are not where the data puts them, in words."""
    if pl.rails is None:
        return ["no railway at all: " + "; ".join(pl.warnings)]
    lines, out = [w.line for w in tracks(pl).values()], []
    every = samples(y, size=size)
    for name, p in every.items():
        d = np.min([RR._off(ln, p) for ln in lines], 0)
        if d.max() > near:
            k = int(d.argmax())
            out.append(f"{name}: {d.max():.2f} m off at ({p[k][0]:.0f}, {p[k][1]:.0f}), {2 * int((d > near).sum())} m of {2 * len(p)}")
    long = sum(sum(P_inside(y, ln, size)) for ln in y.truth.values())
    got = 0.0
    truth = [y.here(ln.at(np.linspace(0.0, ln.length, max(2, int(ln.length) + 1)))[0]) for ln in y.truth.values()]
    A, B = np.vstack([q[:-1] for q in truth]), np.vstack([q[1:] for q in truth])
    for i, w in tracks(pl).items():
        q = w.line.at(np.arange(0.5, w.length, 1.0))[0]
        q = q[(np.abs(q) < size / 2).all(1)]
        got += len(q)
        if i in pl.rails.given and len(q):
            d = PR._nearest(q, A, B)[0]
            if d.max() > near:
                k = int(d.argmax())
                out.append(f"track {i} lies {d.max():.2f} m from every true track at ({q[k][0]:.0f}, {q[k][1]:.0f})")
    if twice and abs(got - long) > 5.0 + 0.01 * long:
        out.append(f"{got:.0f} m of track are drawn, there are {long:.0f} m")
    if not pl.rails.given:
        out.append("nothing of ProRail's was used")
    return out


def P_inside(y, ln, size):
    p = y.here(ln.at(np.arange(0.5, ln.length, 1.0))[0])
    return (np.abs(p) < size / 2).all(1)


def level_faults(y, pl, near=0.06) -> list:
    """The rails' heights and cant against the truth."""
    out, worst = [], {}
    for name, ln in y.truth.items():
        s = np.arange(6.0, ln.length - 6.0, 5.0)
        g = ln.at(s)[0]
        q = y.here(g)
        z, k = y.own[name](s) if name in y.own else y.z(g), ln.k(s)
        top = max((max(abs(b), abs(c)) for b, c in zip(ln.k0, ln.k1)), default=0.0)
        c = y.cants[name]
        for p, zz, kk, m in zip(q, z, k, s):
            if (np.abs(p) > SIZE / 2 - 8.0).any():
                continue
            i, w = min(((i, w) for i, w in tracks(pl).items()), key=lambda e: float(RR._off(e[1].line, p[None])[0]))
            mm = float(w.line.locate(p[0], p[1])[0])
            if not 1.0 < mm < w.length - 1.0:
                continue
            cant = float(np.interp(mm, *w.cant_at))
            dz = abs(float(RH._z(pl.rails, i, mm)) - 0.0005 * abs(cant) + pl.zero - zz)
            if dz > near and dz > worst.get((name, "z"), (0,))[0]:
                worst[name, "z"] = (dz, f"{name} at {m:.0f} m: {dz:.3f} m from its height {zz:.2f}")
            if c and top:
                true = c * abs(kk) / top
                d = w.line.at(mm)[1]
                want = -math.copysign(true, float(w.line.k(mm))) if true > 3.0 else 0.0
                if abs(cant - want) > 15.0 and abs(cant - want) > worst.get((name, "c"), (0,))[0]:
                    worst[name, "c"] = (abs(cant - want), f"{name} at {m:.0f} m: cant {cant:.0f} mm, ProRail says {want:.0f}")
    out += [v[1] for v in worst.values()]
    return out


def dubins(a, b, r):
    """Pieces bend - straight - bend from the pose ``a`` to the pose ``b``, the shortest without going round; None = none."""
    best = None
    for s in (1, -1):
        for t in (1, -1):
            ca = np.array(a[:2]) + s * r * np.array([-math.sin(a[2]), math.cos(a[2])])
            cb = np.array(b[:2]) + t * r * np.array([-math.sin(b[2]), math.cos(b[2])])
            d = cb - ca
            D = math.hypot(*d)
            if s == t:
                h, long = math.atan2(d[1], d[0]), D
            elif D > 2 * r:
                h, long = math.atan2(d[1], d[0]) + s * math.asin(2 * r / D), math.sqrt(D * D - 4 * r * r)
            else:
                continue
            u, v = s * (h - a[2]) % math.tau, t * (b[2] - h) % math.tau
            u, v = (0.0 if math.tau - e < 1e-9 else e for e in (u, v))
            if max(u, v) < 1.2 and (best is None or (u + v) * r + long < best[0]):
                best = ((u + v) * r + long, [(u * r, s / r, s / r), (long, 0.0, 0.0), (v * r, t / r, t / r)])
    return best and [e for e in best[1] if e[0] > 0.02]


def link(y, a, b, name, r=300.0, dry=False, **kw):
    """A track between two turnouts; ``a``, ``b`` = (host line, metre, n, side, way, number)."""
    q = []
    for host, m, n, side, way, _i in (a, b):
        p, h = host.at(m)[0], float(host.heading(m)) + (0.0 if way > 0 else math.pi)
        first = y.through(n, side, host, m, way)
        ln = L.Line(float(p[0]), float(p[1]), h, first)
        e = ln.at(ln.length)[0]
        q.append((first, (float(p[0]), float(p[1]), h), (float(e[0]), float(e[1]), float(ln.heading(ln.length)))))
    mid = dubins(q[0][2], (*q[1][2][:2], q[1][2][2] + math.pi), r)
    if mid is None:
        return None
    pieces = [*q[0][0], *mid, *[(long, -k1, -k0) for long, k0, k1 in q[1][0][::-1]]]
    if dry:
        return L.Line(*q[0][1], pieces)
    legs = tuple((T._id(e[5]), "L" if e[3] > 0 else "R") for e in (a, b))
    return y.lay(name, q[0][1], pieces, (), legs, **kw)


MAINS = {
    "straight": [(1300, 0, 0)],
    "left": [(350, 0, 0), (70, 0, 1 / 900), (300, 1 / 900, 1 / 900), (70, 1 / 900, 0), (600, 0, 0)],
    "right": [(350, 0, 0), (70, 0, -1 / 700), (300, -1 / 700, -1 / 700), (70, -1 / 700, 0), (600, 0, 0)],
    "s": [(250, 0, 0), (60, 0, 1 / 800), (150, 1 / 800, 1 / 800), (120, 1 / 800, -1 / 800), (150, -1 / 800, -1 / 800), (60, -1 / 800, 0),
          (600, 0, 0)],
    "compound": [(250, 0, 0), (60, 0, 1 / 1200), (150, 1 / 1200, 1 / 1200), (50, 1 / 1200, 1 / 600), (150, 1 / 600, 1 / 600),
                 (80, 1 / 600, 0), (600, 0, 0)]}


def beside(line, o):
    b = line.beside(o)
    return (float(b.x[0]), float(b.y[0]), float(b.h[0])), [(float(u), float(v), float(w)) for u, v, w in zip(b.L, b.k0, b.k1)]


def random_yard(seed, kind=None, lines=None, turnouts=10):
    """Two or three tracks 4 to 4.5 m apart along a main line of a known kind, joined at random by crossovers, passing loops and
    sidings that end; no two of them nearer than 3.6 m but at their turnouts."""
    r = random.Random(seed)
    kind = kind or r.choice(sorted(MAINS))
    at = r.choice([(150_000, 530_000), (200_000, 330_000), (35_000, 385_000), (262_000, 575_000), (120_000, 480_000)])
    y = Yard(at, r.uniform(-math.pi, math.pi))
    y.high = lambda x, yy: 4.0 + 0.004 * x + 1.0 * np.sin(x / 170.0) * 0.6
    base = L.Line(*y.pose(-620, r.uniform(-60, 60)), MAINS[kind])
    n = lines or r.randint(1, 3)
    gap = r.choice([4.0, 4.5])
    host = [L.Line(*(b := beside(base, gap * i) if i else ((float(base.x[0]), float(base.y[0]), float(base.h[0])), MAINS[kind]))[0], b[1])
            for i in range(n)]
    used, links = [[] for _ in host], []

    def free(i, m, way, n_):
        long = 2.0 * RPT.sizes(RT.POINTS[PR.row_of(n_)[0]])[0] + 6.0
        a, b = sorted((m - 4.0 * way, m + way * long))
        return 130.0 < a and b < host[i].length - 130.0 and all(b < u or a > v for u, v in used[i]) and (a, b)

    def clear(ln, ends):
        s = np.arange(0.0, ln.length, 3.0)
        p = ln.at(s)[0]
        ok = np.ones(len(s), bool)
        for e in ends:
            ok &= np.sqrt(((p - e) ** 2).sum(1)) > 58.0
        return not ok.any() or min(float(RR._off(q, p[ok]).min()) for q in [*host, *(e[0] for e in links)]) > 3.6
    for _ in range(turnouts * 6):
        if len(links) >= turnouts:
            break
        what = r.choice(["over", "over", "loop", "end"])
        n1, n2, i = r.choice([9, 9, 12, 15]), r.choice([9, 9, 12, 15]), r.randrange(len(host))
        way = r.choice([1, -1])
        m = r.uniform(130, host[i].length - 130)
        a = free(i, m, way, n1)
        if not a:
            continue
        if what == "over" and i + 1 < len(host):
            p = host[i].at(m)[0]
            m2 = float(host[i + 1].locate(p[0], p[1])[0]) + way * r.uniform(62.0, 120.0)
            one, two = (host[i], m, n1, way, way), (host[i + 1], m2, n2, way, -way)
            j = i + 1
        elif what == "loop" and i in (0, len(host) - 1):
            out = r.choice([1, -1]) if len(host) == 1 else -1 if i == 0 else 1
            m2, j = m + way * r.uniform(150.0, 420.0), i
            one, two = (host[i], m, n1, out * way, way), (host[i], m2, n2, out * way, -way)
        elif what == "end" and i in (0, len(host) - 1):
            out = r.choice([1, -1]) if len(host) == 1 else -1 if i == 0 else 1
            rr = r.choice([250.0, 400.0])
            more = [(r.uniform(5, 40), 0, 0), (rr * r.uniform(0.03, 0.11), -out * way / rr, -out * way / rr), (r.uniform(40, 200), 0, 0)]
            ln = L.Line(*host[i].at(m)[0].tolist(), float(host[i].heading(m)) + (0 if way > 0 else math.pi),
                        [*y.through(n1, out * way, host[i], m, way), *more])
            if clear(ln, [host[i].at(m)[0]]):
                used[i].append(a)
                links.append((ln, "end", (i, m, n1, out * way, way), more))
            continue
        else:
            continue
        b = free(j, m2, -way, n2)
        if not b or (i == j and not (b[0] > a[1] or b[1] < a[0])):
            continue
        rr = r.choice([200.0, 300.0, 500.0])
        ln = link(y, (*one, "x"), (*two, "x"), "x", rr, dry=True)
        if ln is None or not clear(ln, [host[i].at(m)[0], host[j].at(m2)[0]]) or \
                ln.length > 1.05 * math.dist(host[i].at(m)[0], host[j].at(m2)[0]) + 5.0:
            continue
        used[i].append(a)
        used[j].append(b)
        links.append((ln, "link", (i, *one[1:]), (j, *two[1:]), rr))
    sw = [[] for _ in host]
    for k, e in enumerate(links):
        for q, v in enumerate(e[2:4] if e[1] == "link" else e[2:3]):
            sw[v[0]].append((v[1], v[2], v[3] * v[4], v[4], f"t{k}{'ab'[q]}"))
    cants = []
    for i, h in enumerate(host):
        # (a side is seen along the branch's way out: turned round for a turnout the main line meets from behind)
        ln = h
        cants.append(0.0 if any(e[1] == "link" and i in (e[2][0], e[3][0]) for e in links) else r.choice([0.0, 60.0, 110.0]))
        y.lay(f"main{i}", (float(ln.x[0]), float(ln.y[0]), float(ln.h[0])), [(float(a), float(b), float(c)) for a, b, c in
                                                                            zip(ln.L, ln.k0, ln.k1)],
              [(m, n_, s * w, w, t) for m, n_, s, w, t in sw[i]], cant=cants[-1], flip=r.random() < 0.5)
    for k, e in enumerate(links):
        if e[1] == "link":
            a, b = ((host[v[0]], *v[1:], f"t{k}{'ab'[q]}") for q, v in enumerate(e[2:4]))
            link(y, a, b, f"link{k}", e[4], flip=r.random() < 0.5)
        else:
            i, m, n_, side, way = e[2]
            y.branch(host[i], m, n_, side, way, f"t{k}a", e[3], f"end{k}", cant=cants[i], flip=r.random() < 0.5)
    y.seed = (seed, kind, n)
    return y


# ------------------------------------------------------------------------------------------------------ guards of the tests

class TooMuch(BaseException):
    """Longer or more memory than a row of a list may ever cost (no ``Exception``: the app must not swallow it)."""


class within:
    """The work inside must end in so many seconds (where the system has an alarm)."""

    def __init__(self, seconds):
        self.seconds = seconds

    def __enter__(self):
        if hasattr(signal, "SIGALRM"):
            def late(*_a):
                raise TooMuch(f"still at work after {self.seconds} s")
            self.was = signal.signal(signal.SIGALRM, late)
            signal.setitimer(signal.ITIMER_REAL, self.seconds)

    def __exit__(self, *_a):
        if hasattr(signal, "SIGALRM"):
            signal.setitimer(signal.ITIMER_REAL, 0.0)
            signal.signal(signal.SIGALRM, self.was)


@pytest.fixture
def modest(monkeypatch):
    """Nobody asks for more than 5 million points at once (40 MB and more: from one bad number)."""
    real = np.linspace

    def linspace(a, b, num=50, *more, **kw):
        if num > 5e6:
            raise TooMuch(f"one bad number makes the app ask for {num:,.0f} points at once")
        return real(a, b, num, *more, **kw)
    monkeypatch.setattr(np, "linspace", linspace)


def small() -> Yard:
    """A main line with a bend and one siding."""
    y = Yard()
    a = y.lay("a", y.pose(-600, 0), [(500, 0, 0), (60, 0, 1 / 800), (200, 1 / 800, 1 / 800), (500, 0, 0)], [(400, 9, 1, 1, "t1")])
    y.branch(a, 400, 9, 1, 1, "t1", [(100, 0, 0)], "b")
    return y


def long_bend(y) -> dict:
    return next(r for r in y.rows["line"] if r["attributes"]["ELEMENT_TYPE"] == "Boog" and r["attributes"]["ELEMENT_LENGTE"] > 100.0)


def as_sent(y) -> dict:
    """The lists as a server's bytes (``pack`` refuses what a server may well send)."""
    return {k: json.dumps({"features": v}).encode() for k, v in y.rows.items()}


FAR_MAP = [([(-450, 420), (450, 420)], RAIL)]                  # a map that knows nothing of the tracks
HUGE = 10 ** 400                                               # valid JSON, no float


# =========================================================================================== gone wrong once: damaged answers

@pytest.mark.parametrize("key,column", [("line", "ELEMENT_LENGTE"), ("height", "HOOGTE_BEGIN"), ("turnout", "HOEKVERHOUDING"),
                                        ("line", None)])
def test_a_number_of_400_digits_is_said_in_words(key, column):
    """JSON knows no largest number and Python reads it as an int: ``float`` of it raises OverflowError, which nobody catches."""
    y = small()
    if column:
        y.rows[key][0]["attributes"][column] = HUGE
    else:
        y.rows[key][0]["geometry"]["paths"][0][0][0] = HUGE
    try:
        PR.read(as_sent(y), y.lat, y.lon)                      # (a row left out is as good as an error in words)
    except PR.ProRailError:
        pass


def test_a_track_with_one_piece_through_a_slip_is_read():
    """A track of which one piece carries a slip's code and the next none: ``min`` of the codes is "" and its first letter is
    asked for."""
    y = Yard()
    y.track("a", y.pose(-300, 0), [(290, 0, 0), (20, 0, 0), (290, 0, 0)])
    y.rows["line"][1]["attributes"].update(KANTCODE="S_T", REF_WISSEL_KRUISING_PUIC=T._id("slip"))
    y.railway()


@pytest.mark.parametrize("key,change", [
    ("line", {"ELEMENT_LENGTE": 1e9}), ("height", {"M_SIGMATRAJECT_EIND": 1e9, "HELLING_BEGIN": 1.0, "HELLING_EIND": 2.0})])
def test_one_absurd_length_does_not_eat_the_memory(modest, key, change):
    y = small()
    (long_bend(y) if key == "line" else y.rows[key][0])["attributes"].update(change)
    try:
        with within(10):
            build(y, railway=y.railway())
    except TooMuch as e:
        pytest.fail(str(e))


@pytest.mark.parametrize("change", [{"ELEMENT_LENGTE": 1e6}, {"STRAAL_EIND": 1e-4}])
def test_one_absurd_row_does_not_take_minutes(change):
    """The whole of ``small`` takes 0.3 s."""
    y = small()
    r = long_bend(y) if "ELEMENT_LENGTE" in change else next(r for r in y.rows["line"] if r["attributes"]["ELEMENT_TYPE"] == "Overgangsboog")
    r["attributes"].update(change)
    try:
        with within(2.5):
            build(y, railway=y.railway())
    except TooMuch as e:
        pytest.fail(str(e))


def test_hundreds_of_ends_in_one_place_do_not_take_minutes():
    """300 tracks that end in one place: the time grows with the square of their number and more (50: 4 s, 400: over 100 s)."""
    y = Yard()
    for i in range(300):
        y.track(f"s{i}", y.pose(0, 0, math.tau * i / 300), [(50, 0, 0)])
    try:
        with within(3):
            build(y, Yard().map(FAR_MAP))
    except TooMuch as e:
        pytest.fail(str(e))


@pytest.mark.parametrize("change", [{"ELEMENT_LENGTE": 1e300}, {"STRAAL_BEGIN": 1e-300}])
def test_one_bad_row_does_not_cost_the_whole_railway(change):
    """The other rows are good, and the map has all of the tracks: yet nothing but gravel is left."""
    y = small()
    long_bend(y)["attributes"].update(change)
    pl = build(y)
    assert pl.rails is not None and tracks(pl), pl.warnings


def test_a_turnout_said_to_lie_elsewhere_does_not_move_a_track():
    """The branch's own line is known to the millimetre; the turnout's point alone is wrong (0, 0)."""
    y = small()
    y.rows["turnout"][0]["geometry"] = {"x": 0.0, "y": 0.0}
    assert not geometry_faults(y, build(y), twice=False)


def test_a_turnout_without_its_angle_does_not_move_a_track():
    """A 1 : 15 whose angle is not said is laid as a 1 : 9, and the whole branch after it lies 2 m beside its own given line."""
    y = Yard()
    a = y.lay("a", y.pose(-600, 0), [(1200, 0, 0)], [(500, 15, 1, 1, "t1")])
    y.branch(a, 500, 15, 1, 1, "t1", [(200, 0, 0)], "b")
    y.rows["turnout"][0]["attributes"]["HOEKVERHOUDING"] = None
    assert not geometry_faults(y, build(y), twice=False)


def test_two_tracks_whose_numbers_begin_alike_stay_two():
    """A track is known by the first 8 characters of its number only: the second one takes the first one's line."""
    y = Yard()
    for i in range(3):
        y.lay(f"s{i}", y.pose(-600, 20 * i), [(1200, 0, 0)])
    for key in ("line", "height", "cant"):
        for r in y.rows[key]:
            r["attributes"]["SIGMATRAJECT_GUID"] = "AAAAAAAA" + r["attributes"]["SIGMATRAJECT_GUID"][8:]
    assert not geometry_faults(y, build(y))


# =========================================================================================== gone wrong once: where the tracks lie

@pytest.mark.parametrize("r,degrees,near", [(200.0, 90.0, 1.0), (300.0, 30.0, 1.0)])
def test_a_works_siding_that_goes_on_from_prorails_stays_on_the_map(r, degrees, near):
    """ProRail's track ends, the map's goes on: 60 m straight, then a bend. Without ProRail it lies 0.02 m from the map; with it its
    bend gets half its radius (``_given_line``: ``G.R[e] *= 0.5``), and the track lies 41 m beside the map."""
    y = Yard()
    y.lay("a", y.pose(-600, 0), [(500, 0, 0)])
    ln = L.Line(*y.pose(-100, 0), [(60, 0, 0), (r * math.radians(degrees), 1 / r, 1 / r), (80, 0, 0)])
    on = [tuple(e) for e in y.plan(ln.at(np.linspace(0.0, ln.length, int(ln.length / 8)))[0])]
    pl = build(y, y.map([([(-600, 0), (-300, 0), *on], dict(RAIL, service="spur"))], only=[]))
    q = y.here(ln.at(np.linspace(0.0, ln.length, 100))[0])
    off = np.min([RR._off(w.line, q) for w in tracks(pl).values()], 0).max()
    assert off < near, f"{off:.1f} m from the map's line"


def test_a_hole_in_prorails_track_is_closed_along_the_map():
    """One row of a bend cannot be read: 200 m of the map stand in for it. The map lies on the track, the result 4.6 m beside."""
    y = small()
    long_bend(y)["attributes"]["ARGUMENT_BEGIN"] = None
    assert not geometry_faults(y, build(y, y.map(rough=0.0, step=10.0)), near=1.0, twice=False)


@pytest.mark.parametrize("gap", [4.0, 4.5])
def test_a_scissors_has_its_four_turnouts(gap):
    """Two crossovers 1 : 9 through each other between tracks 4 m apart (the usual distance): one of the four turnouts and 16 m of
    track are missing (the notes speak of 8 m). At 4.5 m all is there."""
    y = Yard()
    long = 2 * RPT.sizes(RT.POINTS["NL 1:9"])[0] + gap * 9.0
    a, b = (L.Line(*y.pose(-600, v), [(1200, 0, 0)]) for v in (0.0, gap))
    y.lay("a", y.pose(-600, 0), [(1200, 0, 0)], [(560, 9, 1, 1, "t1"), (560 + long, 9, 1, -1, "t2")])
    y.lay("b", y.pose(-600, gap), [(1200, 0, 0)], [(560, 9, -1, 1, "t3"), (560 + long, 9, -1, -1, "t4")])
    y.turnout(T._id("k"), "K", "Kruis", 4.5, y.pose(-40 + long / 2, gap / 2)[:2])
    link(y, (a, 560, 9, 1, 1, "t1"), (b, 560 + long, 9, 1, -1, "t4"), "one")
    link(y, (b, 560, 9, -1, 1, "t3"), (a, 560 + long, 9, -1, -1, "t2"), "two")
    pl = build(y)
    assert not geometry_faults(y, pl)
    assert [p.row for p in pl.rails.net.points].count("NL 1:9") == 4


def only_the_edge_is_missing(y, pl, most):
    bad = geometry_faults(y, pl, twice=False)
    assert all(v.startswith("b: ") for v in bad), bad
    said = [re.match(r"([\d,]+) m of ProRail's tracks are not drawn", v) for v in pl.rails.notes]
    assert [m for m in said if m and 0 < int(m[1].replace(",", "")) <= most], pl.rails.notes


@pytest.mark.parametrize("n,at", [(9, 468), (15, 436)])
def test_a_turnout_too_near_the_edge_is_said(n, at):
    """The blades lie 32 (64) m inside the square, less than the turnout is long: it cannot be laid. The line it leaves is right, and
    the metres of the branch that are missing are said."""
    y = Yard()
    a = y.lay("a", y.pose(-600, 0), [(1200, 0, 0)], [(at + 600, n, 1, 1, "t1")])
    y.branch(a, at + 600, n, 1, 1, "t1", [(150, 0, 0)], "b")
    only_the_edge_is_missing(y, build(y), 500 - at + 12)


@pytest.mark.parametrize("n", [9, 15])
def test_the_branch_of_a_turnout_just_outside_the_square_is_said(n):
    """The blades lie 18 m outside; inside the square the branch begins 35 (62) m later, where it is clear of the other track. Said."""
    y = Yard()
    a = y.lay("a", y.pose(-600, 0), [(1200, 0, 0)], [(82, n, 1, 1, "t1")])
    y.branch(a, 82, n, 1, 1, "t1", [(200, 0, 0)], "b")
    only_the_edge_is_missing(y, build(y), {9: 45, 15: 80}[n])


@pytest.mark.parametrize("degrees", [190, 270])
def test_a_bend_of_more_than_half_a_circle(degrees):
    """A turning loop as one piece: its two directions differ by more than 180 degrees, so the code takes it for a bend the other
    way."""
    y = Yard()
    y.lay("a", y.pose(0, -200), [(100, 0, 0), (200 * math.radians(degrees), 1 / 200, 1 / 200), (60, 0, 0)])
    with within(20):
        assert not geometry_faults(y, build(y), near=0.5)


def test_a_transition_from_bend_to_bend_with_one_way_round_said():
    """Unsure whether ProRail ever writes it (the author's sample does): right to left, both ends "CW". The two directions and the ends
    say what it is – the track lies 10 m beside them, and no note."""
    y = Yard()
    k = 1 / 600
    y.lay("a", y.pose(-600, 0), [(200, 0, 0), (60, 0, -k), (150, -k, -k), (120, -k, k), (150, k, k), (60, k, 0), (500, 0, 0)])
    for r in y.rows["line"]:
        b = r["attributes"]
        if b["ROTATIE_BEGIN"] and b["ROTATIE_EIND"] and b["ROTATIE_BEGIN"] != b["ROTATIE_EIND"]:
            b["ROTATIE_EIND"] = b["ROTATIE_BEGIN"]
    assert not geometry_faults(y, build(y))


# ================================================================================================ gone wrong once: twice, heights

@pytest.mark.parametrize("shift", [3.0, -3.0])
def test_a_map_three_metres_beside_is_not_drawn_too(shift):
    """The old map lies 3 m beside: no two tracks can lie 3 m apart, so it is the same one. 1.2 km come out twice."""
    y = Yard(turn=0.4)
    y.lay("a", y.pose(-620, 0), MAINS["left"])
    assert not geometry_faults(y, build(y, y.map(shift=shift, rough=0.3, step=12.0)))


def test_the_same_track_under_two_numbers_is_one():
    """Unsure whether the lists ever hold it (an old and a new version of a track): the same line twice, drawn twice."""
    y = Yard()
    y.lay("a", y.pose(-600, 0), [(1200, 0, 0)])
    y.lay("b", y.pose(-600, 0), [(1200, 0, 0)])
    del y.truth["b"]
    assert not geometry_faults(y, build(y))


def test_a_track_seven_metres_over_another_one_is_no_crossing():
    """ProRail's own heights lie 7 m apart and its list has no crossing there; the map does not say "bridge". The upper track is laid
    7 m lower, with a diamond crossing in the lower one."""
    y = Yard()

    def ramp(s, x0=130.0, g=0.02, r=4000.0, top=7.0):
        fine = np.arange(0.0, 1400.0, 0.5)
        k = np.interp(fine, [x0, x0 + r * g, x0 + top / g, x0 + top / g + r * g], [0, g, g, 0])
        return 3.0 + np.interp(np.atleast_1d(s), fine, np.concatenate([[0], np.cumsum(0.25 * (k[1:] + k[:-1]))]))
    y.lay("low", y.pose(-600, 0), [(1200, 0, 0)])
    y.lay("up", y.pose(0, -600, math.pi / 2), [(1200, 0, 0)], z=ramp)
    pl = build(y)
    assert not geometry_faults(y, pl) and not level_faults(y, pl, 0.1)
    assert not [p for p in pl.rails.net.points if p.row.startswith("diamond")]


@pytest.mark.parametrize("kind,side,way", [("left", -1, 1)])
def test_a_branch_out_of_a_main_line_with_cant_has_its_heights(kind, side, way):
    """The main line has 100 mm of cant; the branch lies in its plane through the turnout and then goes over into its own slope, rounded
    with 5,000 m and more, as its heights in the list say. The app rounds it otherwise: up to 11 cm beside them for some metres
    (left so); without cant it is right."""
    y = Yard(turn=0.3)
    y.high = lambda x, yy: 4.0 + 0.004 * x + 0.6 * np.sin(x / 170.0)
    a = y.lay("a", y.pose(-620, 0), MAINS[kind], [(420, 9, side, way, "t1")], cant=100.0)
    k = float(a.k(420 + 20 * way)) * way
    y.branch(a, 420, 9, side, way, "t1", [(15, k, k), (33, k - side / 300, k - side / 300), (100, k, k)], "b", cant=100.0)
    pl = build(y)
    assert not geometry_faults(y, pl)
    assert not level_faults(y, pl, 0.12)


# ================================================================================================= gone wrong once: fetched places

@pytest.mark.parametrize("bad", ["NaN", str(HUGE)])
def test_a_number_that_is_none_does_not_cost_the_fetched_place(srv, monkeypatch, bad):
    """One cell of the signals' list holds what Python's reader takes and nothing else does: the whole place is not fetched
    ("could not be fetched (ValueError)" / "(OverflowError)")."""
    sq = srv.railway()
    real = SV.Server.rows

    def rows(self, path, ask):
        data = real(self, path, ask)
        return data.replace(b'"AZIMUT": 90.0', b'"AZIMUT": ' + bad.encode()) if "Treinbeveiliging" in path else data
    monkeypatch.setattr(SV.Server, "rows", rows)
    j = F.start(FT.scene(), sq, FT.RAILS)
    j.wait(60)
    assert j.state == "done", j.error
    assert j.kept.make(rails=True).rails.worked.tracks


def test_a_place_on_the_dutch_shore_can_be_made_with_its_railway(srv):
    """With the measured shore ``Kept.make`` goes through ``place_nl.make``, which does not know
    ``rails``: TypeError, no place."""
    j = F.start(FT.scene(), srv.shore(), place_store.KEYS + place_store.COAST)
    j.wait(60)
    assert j.state == "done" and j.kept.coast is not None, j.error
    assert j.kept.make().terrain is not None
    j.kept.make(rails=True)


# ======================================================================================================== what held

@pytest.mark.parametrize("seed", [2, 11])
def test_random_yards_lie_where_the_data_has_them(seed):
    """Crossovers, passing loops and sidings 1 : 9, 1 : 12 and 1 : 15 on straight and bent lines, turned any way, anywhere in the
    country, a third of the tracks counted from their other end."""
    y = random_yard(seed)
    assert not geometry_faults(y, build(y))


@pytest.mark.parametrize("kind", sorted(MAINS))
def test_bends_heights_and_cant(kind):
    for turn, flip, at in ((0.3, False, (30_000, 380_000)), (-2.5, True, (265_000, 590_000))):
        y = Yard(at, turn)
        y.high = lambda x, yy: 4.0 + 0.004 * x + 0.6 * np.sin(x / 170.0)
        y.lay("a", y.pose(-620, 0), MAINS[kind], cant=100.0, flip=flip)
        pl = build(y)
        assert not geometry_faults(y, pl) and not level_faults(y, pl)


@pytest.mark.parametrize("n,side,way", [(9, 1, 1), (12, -1, 1), (15, 1, -1), (15, -1, -1)])
def test_turnouts_on_a_tight_bend(n, side, way):
    k = 1 / 500
    y = Yard(turn=0.5)
    a = y.lay("a", y.pose(-600, -300), [(400, 0, 0), (60, 0, k), (400, k, k), (60, k, 0), (200, 0, 0)], [(620, n, side, way, "t1")])
    y.branch(a, 620, n, side, way, "t1", [(60, 0, 0)], "b")
    pl = build(y)
    assert not geometry_faults(y, pl) and f"NL 1:{n}" in [p.row for p in pl.rails.net.points]


@pytest.mark.parametrize("a,n,kind,ways,row", [
    (T.A9, 9, "Engels", ("S_T", "P_Q"), "double slip 1:9"), (-T.A9, 9, "Engels", ("S_T",), "single slip 1:9"),
    (math.atan(1 / 4.5), 4.5, "Kruis", (), "diamond 1:4.5")])
def test_slips_and_crossings_bent_and_turned(a, n, kind, ways, row):
    y, i, k = Yard(turn=2.2), T._id("x"), 1 / 500
    y.turnout(i, "9A/9B", kind, n, y.pose(0, 0)[:2])
    for side, h, kk in (("S", math.pi, -k), ("T", 0.0, k), ("Q", a, k), ("P", a + math.pi, -k)):
        y.track(side, y.pose(0, 0, h), [(130, kk, kk)], ((i, side), ("", "")))
    for w, h in (("S_T", 0.0), ("P_Q", math.pi)):
        if w in ways:
            y.track(w, y.pose(-10 * math.cos(h), 0, h), [(20, 1 / 190, 1 / 190)], ((i, w), ("", "")), way=w)
    pl = build(y)
    assert not geometry_faults(y, pl) and row in [p.row for p in pl.rails.net.points]


def test_rows_in_any_order_and_twice_give_the_same():
    y = random_yard(5)
    m, one = y.map(), build(y)
    r = random.Random(5)
    for k in y.rows:
        r.shuffle(y.rows[k])
    assert build(y, m).rails.net == one.rails.net
    y.rows = {k: v * 2 for k, v in y.rows.items()}
    r.shuffle(y.rows["line"])
    assert build(y, m).rails.net == one.rails.net


def test_a_track_of_the_works_four_metres_beside_stays():
    y = Yard()
    y.lay("a", y.pose(-600, 0), [(1200, 0, 0)])
    pl = build(y, y.map([([(-600, 4.0), (0, 4.1), (600, 4.0)], dict(RAIL, service="siding"))]))
    q = y.here([y.pose(x, 4.0)[:2] for x in range(-480, 480, 10)])
    assert len(tracks(pl)) == 2 and np.min([RR._off(w.line, q) for w in tracks(pl).values()], 0).max() < 0.3
    assert not geometry_faults(y, pl, twice=False)


def test_steep_and_rounded_and_side_by_side():
    """20 per mille rounded with 5,000 m; a track 4.2 m beside that lies 0.3 m higher; ground that is rough."""
    y = Yard()
    y.high = lambda x, yy: 3.0 + np.interp(x, np.arange(-700.0, 701.0), np.concatenate([[0.0], np.cumsum(
        np.interp(np.arange(-700.0, 700.0) + 0.5, [-200, -100, 100, 200], [0, 0.02, 0.02, 0]))])) + 0.3 * (yy > 2.0)
    y.lay("a", y.pose(-600, 0), [(1200, 0, 0)])
    y.lay("b", y.pose(-600, 4.2), [(1200, 0, 0)])
    n = RP.T.Terrain.new(SIZE, SIZE, 2.0, (0.0, 0.0)).base.shape
    pl = build(y, ground=2.5 + 2.0 * np.random.default_rng(1).random(n))
    assert not geometry_faults(y, pl) and not level_faults(y, pl)


ODD = [None, 0, -1, 1, 2.5, -7.25, 1e3, "", "x", "CW", "CCW", "Boog", "Rechtstand", "Overgangsboog", True, [], {}, "S", "V", 3.14159,
       190.0, 0.4, "nan", "-inf", float("nan"), float("inf")]


def test_cells_of_the_wrong_kind_never_stop_a_place():
    """The sample with 1 to 60 cells, rows and shapes made wrong at a time (100 more runs of this held too)."""
    answers, street_map, _truth = T.made()
    y = Yard()
    y.lat, y.lon = T.LAT, T.LON
    for seed in range(3):
        r, a = random.Random(seed), copy.deepcopy(answers)
        for _ in range(r.choice([1, 3, 10, 60])):
            rows = a[r.choice(["line", "line", "line", "height", "cant", "turnout", "turnout", *(k for k in a if a[k]["features"])])]["features"]
            row, what = r.choice(rows), r.random()
            if what < 0.7:
                row["attributes"][r.choice(list(row["attributes"]))] = r.choice(ODD)
            elif what < 0.8:
                rows.remove(row)
            elif what < 0.9:
                rows.append(copy.deepcopy(r.choice(rows)))
            else:
                row["geometry"] = r.choice([None, {}, [], {"paths": []}, {"paths": [[]]}, {"rings": [[[150_000, 530_000]]]},
                                            {"x": 150_010.0, "y": 530_010.0}, {"x": 1e30, "y": "NaN"}])
        got = PR.read({k: json.dumps(v).encode() for k, v in a.items()}, T.LAT, T.LON)
        pl = build(y, street_map, got)
        assert pl.rails is not None and not pl.warnings, (seed, pl.warnings)


def test_what_is_kept_comes_back_the_same(srv):
    sq = srv.railway()
    j = F.start(FT.scene(), sq, FT.RAILS)
    assert j.wait(60) == "done", j.error
    again = place_store.load(j.kept.folder)
    one, two = j.kept.make(rails=True), again.make(rails=True)
    assert one.rails.net == two.rails.net and one.notes == two.notes and one.credit == two.credit
    for p in srv.paths("rail_nl"):
        q = dict(SV.urllib.parse.parse_qsl(p.partition("?")[2]))
        assert all(v.lstrip("-").isdigit() for v in q["geometry"].split(",")) and set(q) <= {
            "where", "outFields", "geometry", "geometryType", "inSR", "outSR", "spatialRel", "returnGeometry", "f",
            "geometryPrecision", "maxAllowableOffset", "resultOffset"}
