"""The overhead line on bridges and in tunnels (task 0904i). No Blender.

``Zones(overhead, rests)`` knows for every path where it runs under a roof – a tunnel, a lattice bridge – and where it crosses an open bridge or runs between walls.
``rail_wire.Overhead`` asks it at a few places:

- ``fill(path)``: under a roof the wire is held every few metres from above by a short insulated hanger on a stiff rail, without posts.
- ``low(path, s)``: it comes down 1 in 300 to pass under the roof and goes up again behind it.
- ``keep(path, rows)``: no post on a short bridge; those before and behind it stand clear of its walls.
- ``stand(frame)``: a post on a deck stands on the deck, one beside a girder or an arch on a bracket, one beside a trough behind its wall.

``Hold.fixed`` = the height (world z) of what the wire hangs from, else None. What it looks like: ``hanger``, ``bracket``, called by ``rail_wire_parts``."""

from __future__ import annotations

import math

import numpy as np

EVERY = 9.0                 # m between two hangers in a tunnel (a stiff rail hangs through no more)
AIR = 0.62                  # m the wire hangs at least under what is above it: rail, insulator, plate (REF: 0.4-0.7)
LEAST = 4.65                # m: a wire lower than this no train of a main line passes under
RAMP = 300.0
NEARBY = 7.0                # m a post stands before a wall or a bridge without posts (its wing walls and stairs end before)
END = 3.2                   # m a post on a bridge stands at least from its end
SEAT = 0.46                 # m from the rails' tops to a deck's walkway
RISER = 0.32                # m to the top of the supports spanning the cable duct
RAIL_UP = 0.10              # m: a stiff rail's upper edge over the wire


class Stretch:
    """Where a path runs on a work: ``a`` … ``b`` its metres (``a`` may lie before 0 on a ring), ``S`` / ``U`` / ``Y`` rows of its metre, the work's metre and the
    metres it lies left of the work's own track."""

    def __init__(self, site, S, U, Y):
        self.site, self.S, self.U, self.Y = site, S, U, Y
        self.a, self.b = float(S[0]), float(S[-1])
        self.roofs: list = []                              # [(from, to, [(s, underside over the rails)])]
        self.least = math.inf                              # the lowest underside of all, also between the hangers
        self.bare: list = []                               # [(from, to)] no post stands here

    def u(self, s):
        return np.interp(s, self.S, self.U)

    def s(self, u):
        i = np.argsort(self.U)
        return np.interp(u, self.U[i], self.S[i])

    def y(self, s):
        return np.interp(s, self.S, self.Y)


class Zones:
    def __init__(self, o, rests=None):
        from . import rail_works as RW
        self.o, self.rests = o, rests or {}
        self.of: dict = {p.i: [] for p in o.paths}         # path -> [Stretch]
        self.lows: dict = {p.i: [] for p in o.paths}       # path -> [(a, b, height)]
        if not o.w.net.works:
            return
        self.RW = RW
        for site in RW.sites(o.w, 0.5):
            if site.length <= 0.0 or not (site.kind.group == "bridge" or site.kind.id in ("tunnel", "wall")) or site.kind.id == "culvert":
                continue
            for p in o.paths:
                if p.line is not None:
                    for q in self._runs(site, p):
                        self._plan(q, p)
                        self.of[p.i].append(q)
        for i, row in self.of.items():
            for q in row:
                for a, b, holds in q.roofs:
                    h = min(q.least, min(z for _s, z in holds)) - AIR
                    if h < o.paths[i].line.height:
                        self.lows[i].append((a, b, h))
                        if h < LEAST:
                            self._low(o.paths[i], 0.5 * (a + b), h, q.site)

    def _low(self, p, s, h, site):
        from . import rail_net as N
        t, m = p.where(s)
        x, y = p.at(np.array([s]))["mid"][0, :2]
        self.o.problems.append(N.Problem("wire", t, m, float(x), float(y), h, LEAST,
                                         f"{site.work.name or site.kind.name} is too low for an overhead line: the wire would hang {h:.1f} m over the rails"))

    # ---------------------------------------------------------------------------------------- where

    def _runs(self, site, p) -> list:
        """The stretches of a path that lie on a work."""
        mid = site.at(np.array([0.5 * site.length]))[0][0]
        far = 0.5 * site.length + 60.0
        near = np.flatnonzero(np.hypot(*(p.P - mid[:2]).T) < far + 8.0)
        if not len(near):
            return []
        if p.closed:                                       # a ring is looked at from the far side on, so that no stretch is cut in two
            c = float(p.S[near[np.argmin(np.hypot(*(p.P[near] - mid[:2]).T))]])
            half = min(0.5 * p.length, far * 2.0)
            s = np.arange(c - half, c + half, 1.0)
        else:
            s = np.linspace(max(float(p.S[near[0]]) - 8.0, 0.0), min(float(p.S[near[-1]]) + 8.0, p.length), max(3, int(p.S[near[-1]] - p.S[near[0]]) + 17))
        w = p.at(np.mod(s, p.length) if p.closed else s)
        t = site.track
        m, off, past = t.line.locate(w["mid"][:, 0], w["mid"][:, 1], far=45.0)
        u = np.mod(m - site.a, t.length) if t.closed else m - site.a
        ok = (past <= 0.0) & np.isfinite(off)
        u = np.where(ok, u, -9.0)
        l, r = site.edges(np.clip(u, 0.0, site.length))
        on = ok & (u >= 0.0) & (u <= site.length) & (off < l + 0.8) & (off > r - 0.8) & (np.abs(w["mid"][:, 2] - site.height(np.clip(u, 0.0, site.length))) < 1.5)
        out = []
        for part in np.split(np.arange(len(s)), np.flatnonzero(np.diff(on.astype(int))) + 1):
            if len(part) > 3 and on[part[0]]:
                out.append(Stretch(site, s[part], u[part], off[part]))
        return out

    def _plan(self, q: Stretch, p):
        site, k = q.site, q.site.kind
        span = p.line.span
        if k.id == "tunnel":
            from . import rail_tunnel_shapes as T
            from . import rail_work_kinds as WK
            f0, f1 = site.faces
            roof = [WK.MOUTH[i].MOUTH.roof for i in site.mouths]
            u0, u1 = (0.0 if roof[0] else f0), (site.length if roof[1] else f1)
            a, b = sorted((float(q.s(u0)), float(q.s(u1))))
            a, b = max(a, q.a), min(b, q.b)
            if b - a > 3.0:
                n = max(1, math.ceil((b - a - 3.0) / EVERY))
                rows = []
                for s in np.linspace(a + 1.5, b - 1.5, n + 1):
                    v = float(q.u(s))
                    l, r = (float(x[0]) for x in site.edges(np.array([v])))
                    ring = T.bore(site, l, r)
                    y = float(q.y(s))
                    x = np.interp([y - 0.45, y, y + 0.45], ring[2:-2, 0], ring[2:-2, 1])
                    top = float(x.min())
                    for i, v_ in ((0, f0 - v), (1, v - f1)):
                        if v_ > 0.0 and hasattr(WK.MOUTH[site.mouths[i]], "_roof"):
                            top = min(top, WK.MOUTH[site.mouths[i]]._roof(site) - 0.26)      # (under the beams across it)
                    rows.append((float(s), top))
                q.roofs.append((a, b, rows))
            for i, f, end in ((0, f0, 0.0), (1, site.length - f1, site.length)):
                if f > 0.5 and not roof[i] and f < 0.6 * span:
                    c, d = sorted((float(q.s(end)), float(q.s(f0 if i == 0 else f1))))
                    q.bare.append((c - 1.0, d + 1.0))
        elif k.group == "bridge":
            if k.posts == "roof":
                at = self.rests.get(site.id)
                if at is None:
                    at = self.RW.supports(site)
                rows = sorted((float(q.s(u)), z) for u, z in site.make.hangers(site, np.asarray(at, float)) if 0.0 < u < site.length)
                q.least = min((z for _s, z in rows), default=math.inf)
                keep = rows[:1]
                for r in rows[1:]:
                    if r[0] - keep[-1][0] > 0.75 * EVERY:
                        keep.append(r)
                parts = _parts(keep, 0.7 * span)            # (between two arches or towers the wire goes on by itself)
                for i, part in enumerate(parts):            # it is low already where it passes the first frame
                    q.roofs.append((max(part[0][0] - 9.0, q.a) if i == 0 else part[0][0], min(part[-1][0] + 9.0, q.b) if part is parts[-1] else part[-1][0], part))
                q.bare.append((q.a, q.b))
            elif k.posts == "past" and q.b - q.a < 0.8 * span or q.b - q.a < 0.4 * span:
                q.bare.append((q.a, q.b))

    # ---------------------------------------------------------------------------------------- what the line asks

    @staticmethod
    def _inside(p, s, a, b) -> float:
        """m a path's metre lies outside a … b (0: inside it)."""
        if p.closed:
            s = a + (s - a) % p.length
            return 0.0 if s <= b else min(s - b, a + p.length - s)
        return max(a - s, s - b, 0.0)

    def low(self, p, s: float, h: float) -> float:
        for a, b, z in self.lows[p.i]:
            h = min(h, z + self._inside(p, s, a, b) / RAMP)
        return h

    def roof(self, p, s: float):
        """What the wire hangs from at a path's metre: m over the rails, None in the open."""
        for q in self.of[p.i]:
            for a, b, rows in q.roofs:
                if self._inside(p, s, a, b) <= 0.0:
                    v = a + (s - a) % p.length if p.closed else s
                    return float(np.interp(v, [r[0] for r in rows], [r[1] for r in rows]))
        return None

    def on(self, p, s: float, more: float = 0.0) -> bool:
        """Whether a metre lies on or near a work: no wire is cut there."""
        return any(self._inside(p, s, q.a, q.b) <= more for q in self.of[p.i])

    def held(self, p) -> list:
        """The path's metres where it hangs from a roof."""
        return [r[0] % p.length if p.closed else r[0] for q in self.of[p.i] for _a, _b, rows in q.roofs for r in rows]

    def beside(self, p) -> list:
        """Where posts stand before and behind what has none."""
        out = []
        for a, b in self._bare(p):
            out += [a - NEARBY, b + NEARBY]
        return [s % p.length if p.closed else s for s in out if p.closed or 0.0 < s < p.length]

    def _bare(self, p) -> list:
        """Without posts: the bare stretches and the roofs, joined where they touch."""
        rows = sorted([ab for q in self.of[p.i] for ab in (*q.bare, *((a, b) for a, b, _r in q.roofs))])
        out: list = []
        for a, b in rows:
            if out and a <= out[-1][1] + 2 * NEARBY:
                out[-1] = (out[-1][0], max(out[-1][1], b))
            else:
                out.append((a, b))
        return out

    def free(self, p, s: float) -> bool:
        """Whether a post may stand at a path's metre."""
        return all(self._inside(p, s, a, b) > 0.6 * NEARBY for a, b in self._bare(p))

    def shift(self, p, s: float) -> float:
        """A post that would stand at a bridge's end, in its wall, goes a little further onto it."""
        for q in self.of[p.i]:
            if q.site.kind.group == "bridge" and q.b - q.a > 3 * END:
                for e, way in ((q.a, 1.0), (q.b, -1.0)):
                    d = (s - e + 0.5 * p.length) % p.length - 0.5 * p.length if p.closed else s - e
                    if -1.5 * END < d * way < END:
                        return s + (END - d * way) * way
        return s

    def above(self, p, s: float, k) -> float:
        """How far the carrying wire hangs over the contact wire at a post: less and less towards a roof."""
        most = k.above
        for q in self.of[p.i]:
            for a, b, _rows in q.roofs:
                most = min(most, 0.30 + 0.075 * self._inside(p, s, a, b))
        return most

    def stand(self, f) -> None:
        """The posts of a frame that stands on a bridge or between walls go where there is room, on what is there (``Frame.foot``)."""
        p = self.o.paths[f.path]
        for q in self.of[f.path]:
            if self._inside(p, f.s, q.a, q.b) > 0.0:
                continue
            site, k = q.site, q.site.kind
            v = q.a + (f.s - q.a) % p.length if p.closed else f.s
            u, y = float(q.u(v)), float(q.y(v))
            c, _d, n = site.at(np.array([u]))
            same = 1.0 if float(n[0] @ f.n[:2]) > 0 else -1.0
            l, r = (float(x[0]) for x in site.edges(np.array([u])))
            z = float(c[0, 2])
            for j, b in enumerate(f.posts):
                x = y + same * b                           # m to the left of the work's own track
                sg = 1.0 if x > 0.5 * (l + r) else -1.0
                off = sg * x - (l if sg > 0 else -r)       # outside the outermost track's middle
                if off < 0.0:
                    continue
                if k.group == "bridge":
                    out, how, foot = self._place(site, off)
                    f.foot[j] = (z + foot, how, sg * same)
                elif k.id == "tunnel":
                    out = max(off, site.beside + self.RW.thick(site.step) + 0.45)
                elif (1 if sg > 0 else -1) in site.sides:
                    out = max(off, site.beside + self.RW.thick(site.step) + 0.40)
                else:
                    continue
                f.posts[j] = b + sg * same * (out - off)

    def _place(self, site, off: float) -> tuple:
        """(m outside the outermost track a post stands on a bridge, "deck" | "raised" | "bracket", its foot over the rails)."""
        k = site.kind
        from .rail_works_things import RAILED
        if k.posts == "deck" and site.deck != "timber" and not getattr(site.make, "STEEP", False):
            if k.id in RAILED:
                # Stay inside the railing and the stay ropes, above any cable duct.
                centre = site.beside - 0.5 * (self.RW.WAY + 0.24)
                if off <= centre + 0.10:
                    return centre, "raised", -SEAT + RISER
            elif site.beside > off + 0.30:
                return off, "deck", -SEAT
        edge = site.beside + (getattr(site.make, "WIDER", 0.0)) + (0.20 if getattr(site.make, "STEEP", False) else 0.0)
        return max(off, edge + (1.00 if k.posts == "past" else 0.32)), "bracket", -1.05


def _parts(rows, most) -> list:
    out: list = []
    for r in rows:
        if out and r[0] - out[-1][-1][0] <= most:
            out[-1].append(r)
        else:
            out.append([r])
    return out


# -------------------------------------------------------------------------------------------- what it looks like

Z = np.array([0.0, 0.0, 1.0])


def hanger(b, f, h, c):
    """One wire held from above: a plate under the roof, two bars or a short tube, an insulator, the clamp on the stiff rail (``b``: ``rail_wire_parts._Builder``)."""
    q = b.q
    top = np.array([c[0], c[1], h.fixed])
    low = c + Z * RAIL_UP
    n = f.n
    long = float(top[2] - low[2])
    ins = min(0.20, 0.55 * long)
    q.put("beam_seat", top - Z * 0.004, f.a, n, (0.9, 0.9, 0.9))
    q.put("insulator_short", low + Z * 0.03, f.a, Z, (1.25, 1.25, ins / 0.20))
    if long > ins + 0.05:
        head = low + Z * (ins + 0.03)
        if long - ins > 0.55:                              # a frame of two tubes with a level bar under them
            for s in (-0.22, 0.22):
                q.rod("finish", head + n * s, top + n * s, 0.021)
            q.rod("finish", head - n * 0.30, head + n * 0.30, 0.024)
        else:
            q.rod("finish", head, top, 0.026)
    q.rod("steel", low - f.a * 0.09, low + f.a * 0.09, 0.034)


def rail(lines, C):
    """The stiff rail over the wire along the places ``C``."""
    lines.add(C + Z * 0.035, 0.020, "steel")
    lines.add(C + Z * 0.075, 0.026, "steel")


def over_duct(b, f, at, out):
    """Two crossbars over the duct, bearing on the ballast wall and the outer kerb (rail_bridge_shapes.box_deck)."""
    for s in (-0.17, 0.17):
        p = at + f.a * s - Z * 0.04
        inner, outer = p - out * 0.40, p + out * 0.36
        b.q.rod("finish", inner, outer, 0.04)
        b.q.rod("finish", inner, inner - Z * (RISER - 0.04 - 0.16), 0.04)
        b.q.rod("finish", outer, outer - Z * (RISER - 0.04 - 0.11), 0.04)


def bracket(b, f, j, at, out):
    """What carries a post beside a bridge: two arms back to it with a slanting strut under each. ``out`` (3,): away from the bridge."""
    q = b.q
    for s in (-0.17, 0.17):
        p = at + f.a * s
        q.rod("finish", p + out * 0.20 - Z * 0.03, p - out * 0.85 - Z * 0.03, 0.045)
        q.rod("finish", p + out * 0.12 - Z * 0.08, p - out * 0.62 - Z * 0.75, 0.034)
    q.rod("finish", at + out * 0.18 - f.a * 0.24 - Z * 0.03, at + out * 0.18 + f.a * 0.24 - Z * 0.03, 0.040)
