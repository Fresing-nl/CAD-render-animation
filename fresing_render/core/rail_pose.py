"""How a train stands on a track: every body, beam, bogie and wheelset at any metre (task 0905e). No Blender.

**The line** (``Line``) is the way the train lies on, seen the way its front looks: stretches of the net's tracks behind one
another. Its metre ``s`` is the train's own: the front of the first vehicle stands at ``s``, everything else behind it. Driving
forward ``s`` grows, backwards it falls.

**A train** (``Train``) is a list of ``Vehicle``s: from a ``consist.Row`` (``of_row``), or the user's own model on rails, by the places
of its axles (``of_axles``).

**How it stands** (``stand``): every axle is on the track at its own metre; a bogie lies between its axles, a beam between its bogies,
a body between its two pivots, exactly as long as it is. A vehicle that hangs between its neighbours lies between their joints. Two
coupled vehicles keep their faces together. All of it is worked out for all moments at once, from the front to the rear, by the same
few steps whatever the moment: a jump gives what playing gives.

Metres and radians in the world. A pose is a place (n x 3) and three unit vectors as the columns of (n x 3 x 3): the vehicle's own
x (to its own front), y (left), z (up). Places are at the height of the rail's top, a wheelset's at its axle.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .rail_net import Place

STEP = 0.25                 # m between the places kept of a line; between them a cubic: under 0.05 mm beside the track
CLOSE = 1e-10               # m: solved
ROUNDS = 12
SPARE = 2.0                 # m kept beyond both ends of what was asked


def unit(v):
    return v / np.sqrt((v * v).sum(-1))[..., None]


def dot(a, b):
    return (a * b).sum(-1)


def axes(X, U):
    """(x, y, z) as columns from a direction and about which way is up."""
    Y = unit(np.cross(U, X))
    return np.stack([X, Y, np.cross(X, Y)], -1)


def quats(R):
    """(w, x, y, z) of n rotation matrices, each the near one of the row before (no jumps)."""
    R = np.asarray(R, float)
    m = np.moveaxis(R, 0, -1)
    t = np.stack([1 + m[0, 0] + m[1, 1] + m[2, 2], 1 + m[0, 0] - m[1, 1] - m[2, 2],
                  1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2]])
    a, b, c = m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]
    d, e, f = m[1, 0] + m[0, 1], m[0, 2] + m[2, 0], m[2, 1] + m[1, 2]
    rows = np.array([[t[0], a, b, c], [a, t[1], d, e], [b, d, t[2], f], [c, e, f, t[3]]])
    q = np.take_along_axis(rows, t.argmax(0)[None, None], 0)[0].T
    q = q / np.sqrt((q * q).sum(1))[:, None]
    if len(q):
        turn = np.where((q[1:] * q[:-1]).sum(1) < 0.0, -1.0, 1.0)
        q[1:] *= np.cumprod(turn)[:, None]
        if q[0, 0] < 0.0:
            q = -q
    return q


# --------------------------------------------------------------------------------------------------------------------
# the line
# --------------------------------------------------------------------------------------------------------------------

class Line:
    """``legs`` = ((track, from metre, to metre, way), …) one after the other the way the train's front looks; the first begins at
    the metre ``s0``. Beyond both ends it goes on through the turnouts as they ``stand``, and past a track's end straight on."""

    def __init__(self, worked, legs, s0: float = 0.0, stand: dict | None = None):
        self.worked, self.stand = worked, dict(worked.stands() if stand is None else stand)
        self.legs = [tuple(g) for g in legs if abs(g[2] - g[1]) > 1e-12] or [tuple(legs[0])]
        self.s0 = float(s0)
        self._ends()
        self.short = [0.0, 0.0]                            # m asked for beyond the end of the last track: (behind, ahead)
        self._grid = None

    def _ends(self):
        one = [self.legs[0]]                               # stretches of one track that go on from each other are one
        for g in self.legs[1:]:
            q = one[-1]
            if q[0] == g[0] and q[3] == g[3] and abs(q[2] - g[1]) < 1e-9:
                one[-1] = (g[0], q[1], g[2], g[3])
            else:
                one.append(g)
        self.legs = one
        self.starts = self.s0 + np.concatenate([[0.0], np.cumsum([abs(g[2] - g[1]) for g in self.legs])])

    @property
    def first(self) -> float:
        return float(self.starts[0])

    @property
    def last(self) -> float:
        return float(self.starts[-1])

    def reach(self, lo: float, hi: float) -> None:
        """Makes it at least from ``lo`` to ``hi``."""
        if hi > self.last + 1e-9 and not self.short[1]:
            tid, _a, b, d = self.legs[-1]
            more, left, _w = self.worked._run(Place(tid, b, d), hi - self.last, self.stand)
            self.legs += [g for g in more if abs(g[2] - g[1]) > 1e-12]
            self.short[1] = left
        if lo < self.first - 1e-9 and not self.short[0]:
            tid, a, _b, d = self.legs[0]
            more, left, _w = self.worked._run(Place(tid, a, -d), self.first - lo, self.stand)
            more = [g for g in more if abs(g[2] - g[1]) > 1e-12]
            self.s0 -= sum(abs(g[2] - g[1]) for g in more)
            self.legs = [(t, b, a, -d) for t, a, b, d in reversed(more)] + self.legs
            self.short[0] = left
        self._ends()

    def leg(self, s: float) -> int:
        return int(np.clip(np.searchsorted(self.starts, s, "right") - 1, 0, len(self.legs) - 1))

    def place(self, s: float, before: bool = True) -> Place:
        """Where on the net the metre ``s`` lies, looking ahead; where two tracks meet: on the one ``before`` it, or behind it."""
        self.reach(s, s)
        i = max(int(np.searchsorted(self.starts, s - 1e-9)) - 1, 0) if before else self.leg(s + 1e-9)
        tid, a, b, d = self.legs[i]
        return Place(tid, float(np.clip(a + d * (s - self.starts[i]), min(a, b), max(a, b))), d)

    def cut(self, lo: float, hi: float) -> list:
        """The legs from ``lo`` to ``hi``."""
        self.reach(lo, hi)
        out = []
        for (tid, a, _b, d), s, e in zip(self.legs, self.starts, self.starts[1:]):
            x, y = max(lo, s), min(hi, e)
            if y - x > 1e-9:
                out.append((tid, float(a + d * (x - s)), float(a + d * (y - s)), d))
        return out

    def over(self, track: str, m0: float, m1: float) -> list:
        """[(from, to)]: the metres of this line that lie on ``track`` between ``m0`` and ``m1``."""
        lo, hi, out = min(m0, m1), max(m0, m1), []
        for (tid, a, b, d), s in zip(self.legs, self.starts):
            x, y = max(lo, min(a, b)), min(hi, max(a, b))
            if tid == track and y >= x:
                p, q = s + d * (x - a), s + d * (y - a)
                out.append((float(min(p, q)), float(max(p, q))))
        return out

    def needs(self, lo: float, hi: float) -> list:
        """[(metre, turnout, drive, position)]: how every turnout between ``lo`` and ``hi`` has to stand for a train on this line; the
        metre is the turnout's beginning (rail_net's ``Exit``)."""
        out = []
        for j, ((tid, a, b, d), s) in enumerate(zip(self.legs, self.starts)):
            nxt = self.legs[j + 1] if j + 1 < len(self.legs) else None
            for e in self.worked.exits[(tid, d)]:
                x, long = d * (e.m - a), abs(b - a)
                if not e.node or not -1e-9 <= x <= long + 1e-9 or not lo - 1e-9 <= s + x <= hi + 1e-9:
                    continue
                left = nxt is not None and x > long - 1e-7
                if left and e.to is not None and e.to[0] == nxt[0] and e.to[2] == nxt[3] and abs(e.to[1] - nxt[1]) < 1e-6:
                    out += [(float(s + x), *n) for n in e.needs]
                elif e.stay is not None and not left and not (j and x < 1e-7 and self._came(j, e)):
                    out += [(float(s + x), *n) for n in e.stay]
        return sorted(set(out))

    def _came(self, j: int, e) -> bool:
        """Did the line come on to its leg ``j`` through the turnout of ``e``, just there?"""
        tid, _a, b, d = self.legs[j - 1]
        to = self.legs[j]
        return any(o.node == e.node and abs(o.m - b) < 1e-6 and o.to is not None and o.to[0] == to[0] and abs(o.to[1] - to[1]) < 1e-6
                   for o in self.worked.exits[(tid, d)])

    # ---- where it lies
    def at(self, s) -> tuple:
        """Exactly: (mid, ahead, left, up, bend, slope, cant, limit) at the metres ``s``; ``limit`` = the track's speed there, m/s."""
        s = np.atleast_1d(np.asarray(s, float))
        n = len(s)
        out = [np.zeros((n, 3)) for _ in range(4)] + [np.zeros(n) for _ in range(4)]
        if not n:
            return tuple(out)
        self.reach(float(s.min()), float(s.max()))
        c = np.clip(s, self.first, self.last)
        i = np.clip(np.searchsorted(self.starts, c, "right") - 1, 0, len(self.legs) - 1)
        for j in np.unique(i):
            k = np.nonzero(i == j)[0]
            tid, a, _b, d = self.legs[j]
            m = a + d * (c[k] - self.starts[j])
            laid = self.worked.tracks[tid]
            w = laid.at(m)
            for o, v in zip(out, (w.mid, d * w.ahead, d * w.left, w.up, d * w.k, d * w.slope, d * w.cant, _limit(self.worked, laid, m))):
                o[k] = v
        far = s - c                                        # past the last track's end: straight on
        out[0] += out[1] * (far / np.hypot(out[1][:, 0], out[1][:, 1]))[:, None]
        return tuple(out)

    def ready(self, lo: float, hi: float) -> None:
        """Lays the places from ``lo`` to ``hi`` ready: from then on ``pos``, ``up`` and the others are quick there."""
        g = self._grid
        if g is not None and g[0] <= lo and hi <= g[1]:
            return
        if g is not None:
            lo, hi = min(lo, g[0] + SPARE), max(hi, g[1] - SPARE)
        lo = STEP * math.floor((lo - SPARE) / STEP)        # (on whole steps: the same places whatever was asked before)
        n = int(math.ceil((hi + SPARE - lo) / STEP))
        s = lo + STEP * np.arange(n + 1)
        p, t, left, up, k, slope, cant, limit = self.at(s)
        d = t / np.hypot(t[:, 0], t[:, 1])[:, None] * STEP          # metres are counted on the map
        a, b, da, db = p[:-1], p[1:], d[:-1], d[1:]
        coef = np.stack([a, da, 3.0 * (b - a) - 2.0 * da - db, 2.0 * (a - b) + da + db], 1)
        self._grid = (lo, lo + n * STEP, coef, t, up, k, slope, cant, limit)

    def _in(self, s):
        lo, _hi, coef = self._grid[:3]
        x = (s - lo) / STEP
        i = np.clip(x.astype(np.int64), 0, len(coef) - 1)
        return i, x - i

    def pos(self, s):
        i, u = self._in(s)
        c = self._grid[2][i]
        u = u[:, None]
        return ((c[:, 3] * u + c[:, 2]) * u + c[:, 1]) * u + c[:, 0]

    def _mix(self, row, s):
        i, u = self._in(s)
        q = self._grid[row]
        u = u[:, None] if q.ndim == 2 else u
        return q[i] + (q[i + 1] - q[i]) * u

    def ahead(self, s):
        return unit(self._mix(3, s))

    def up(self, s):
        return unit(self._mix(4, s))

    def bend(self, s):
        return self._mix(5, s)

    def cant(self, s):
        return self._mix(7, s)

    def limit(self, s):
        """The lowest speed (m/s) allowed near the metres ``s``."""
        i, _u = self._in(s)
        q = self._grid[8]
        return np.minimum(q[i], q[i + 1])


def _limit(worked, laid, m):
    """The track's speed at its metres ``m`` (m/s): in a turnout's branch the turnout's, in a tight bend what is still calm."""
    v = np.full(np.shape(m), laid.speed / 3.6)
    t = laid.track
    for k, e in enumerate((t.start, t.end)):
        node = worked.nodes.get(e.partition(":")[0]) if e and "." not in e else None
        if node is not None and node.speed > 0.0 and laid.lead[k] > 0.0:
            inside = m <= laid.lead[k] if k == 0 else m >= laid.length - laid.lead[k]
            v = np.where(inside, np.minimum(v, node.speed / 3.6), v)
    if "/" in laid.id:
        node = worked.nodes.get(laid.id.partition("/")[0])
        if node is not None and node.speed > 0.0:
            v = np.minimum(v, node.speed / 3.6)
    return v


# --------------------------------------------------------------------------------------------------------------------
# the train
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Under:
    """A bogie, a single axle or a beam under a vehicle. ``u`` = its pivot, metres to the train's front from the vehicle's middle; ``axles``
    = the same from the pivot, the foremost first; ``sets`` their names; ``r`` their radii; ``kids`` = what is under a beam."""
    name: str
    u: float
    axles: tuple = ()
    sets: tuple = ()
    r: tuple = ()
    kids: tuple = ()

    def ends(self) -> tuple:
        return (self.kids[0].u - self.u, self.kids[-1].u - self.u) if self.kids else (self.axles[0], self.axles[-1])


@dataclass(frozen=True)
class Vehicle:
    """A vehicle as it runs. ``way`` 1: its own front looks to the train's front, -1: turned. ``unders``: what stands on the rails, the
    foremost first. ``on``: the one or two that carry the body, the foremost first: a number = that one of ``unders``, "front" / "rear" =
    the neighbour there. ``ends``: {"front" | "rear": (own | shared | rests | carries, metres of the joint from the middle, the
    coupling's height, from its face to the body)} – front and rear of the **train**."""
    k: int
    name: str
    way: int
    length: float
    unders: tuple
    on: tuple
    ends: dict
    gauge: float = 1.435

    def u_of(self, what) -> float:
        return self.ends[what][1] if isinstance(what, str) else self.unders[what].u


@dataclass
class Train:
    vehicles: list
    length: float
    mass: float                          # t
    pull: float = 0.0                    # kN at the start
    power: float = 0.0                   # kW
    speed: float = 0.0                   # km/h, 0 = not known
    sort: str = "goods"                  # goods | coaches | set | tram | own: how it brakes and speeds up
    row: object = None
    notes: list = field(default_factory=list)
    cabs: tuple = (True, True)           # may its front, its rear go first at full speed (a cab, or a locomotive)

    def middle(self, k: int) -> float:
        """The middle of vehicle ``k``, metres to the front of the train's front (below 0), on straight track."""
        return -sum(v.length for v in self.vehicles[:k]) - self.vehicles[k].length / 2


def of_row(row) -> Train:
    """A ``consist.Row`` as it runs."""
    if not row.cars:
        raise ValueError("There is no vehicle in this train")
    out = [_vehicle(c, i) for i, c in enumerate(row.cars)]
    kinds = {c.sp["kind"] for c in row.cars}
    hauled = "rail_loco" in kinds
    sort = "goods" if "rail_wagon" in kinds else "tram" if kinds == {"rail_tram"} else "coaches" if hauled and len(row.cars) > 1 else \
        "goods" if hauled else "set"
    return Train(out, sum(v.length for v in out), row.mass, row.pull, row.power, row.speed, sort, row,
                 [q.text for q in row.faults()], (_cab(row.cars[0], "front"), _cab(row.cars[-1], "rear")))


def _cab(c, end: str) -> bool:
    head = c.lay.mod["head" if c.end(end) == "front" else "tail"].id
    return c.lay.power > 0.0 or "cab" in head


def _vehicle(c, k: int) -> Vehicle:
    lay, way = c.lay, -1 if c.turned else 1

    def under(s) -> Under:
        kids = tuple(sorted((under(q) for q in lay.supports if q.on == s.name), key=lambda q: -q.u)) if s.kind == "beam" else ()
        rows = sorted(((way * a, n) for a, n in zip(s.axles, s.sets)), reverse=True)
        return Under(s.name, way * s.x, tuple(a for a, _n in rows), tuple(n for _a, n in rows), (lay.wheel_r,) * len(rows), kids)

    unders = tuple(sorted((under(s) for s in lay.supports if not s.on), key=lambda q: -q.u))
    ends = {}
    for e in ("front", "rear"):
        own = c.end(e)
        m, sign = lay.mod[own], 1 if e == "front" else -1
        deep = m.deep if m.support == "rests" else -m.deep if m.support == "carries" else 0.0
        ends[e] = (m.support, sign * (lay.length / 2 + deep), m.height[2], m.reach)
    on = []
    for e, x in lay.pivot.items():
        if e in lay.rests:
            on.append((-way * x, "front" if way * x > 0 else "rear"))
        elif unders:
            on.append((-way * x, min(range(len(unders)), key=lambda i: abs(unders[i].u - way * x))))
    on = tuple(q for _u, q in sorted(on, key=lambda q: q[0]))[:2]
    return Vehicle(k, c.name, way, lay.length, unders, on, ends, lay.gauge)


def of_axles(axles, length: float = 0.0, mass: float = 0.0, gauge: float = 1.435, name: str = "Your model", speed: float = 0.0,
             middle: float = 0.0) -> Train:
    """The user's own model on rails: ``axles`` = [(metres to its front, wheel radius[, name])], in any order; ``middle`` = where the middle
    of its ``length`` lies in the same coordinates (0 with ``length`` 0: the middle of its axles is used). Axles near each other are
    taken as one bogie; two of these carry it, all of them follow the track."""
    rows = sorted(((float(a[0]), float(a[1]), str(a[2]) if len(a) > 2 else "") for a in axles), key=lambda a: -a[0])
    if not rows or not all(math.isfinite(x) and math.isfinite(r) and r > 0.0 for x, r, _n in rows):
        raise ValueError("A model on rails needs the place and the size of its wheels")
    rows = [r for i, r in enumerate(rows) if not i or rows[i - 1][0] - r[0] > 1e-3]
    if not length:
        middle = 0.5 * (rows[0][0] + rows[-1][0])
        length = rows[0][0] - rows[-1][0] + 2.0 * max(rows[0][1], rows[-1][1])
    if abs(rows[0][0] - middle) > length / 2 + 1e-6 or abs(rows[-1][0] - middle) > length / 2 + 1e-6:
        raise ValueError("Its wheels stand beyond its ends")
    names, unders = [], []

    def free(name: str) -> str:                            # every node has a name of its own
        k, out = 1, name
        while out in names:
            k, out = k + 1, f"{name}_{k + 1}"
        names.append(out)
        return out

    for i, (_x, _r, n) in enumerate(rows):
        free(n or f"set_{i + 1}")
    for i, g in enumerate(_groups([x for x, _r, _n in rows])):
        u = 0.5 * (rows[g[0]][0] + rows[g[-1]][0])
        unders.append(Under(free(f"bogie_{i + 1}"), u - middle, tuple(rows[j][0] - u for j in g), tuple(names[j] for j in g),
                            tuple(rows[j][1] for j in g)))
    on = (0,) if len(unders) == 1 else (0, len(unders) - 1)
    ends = {"front": ("own", length / 2, 1.0, 0.0), "rear": ("own", -length / 2, 1.0, 0.0)}
    v = Vehicle(0, name, 1, length, tuple(unders), on, ends, gauge)
    return Train([v], length, mass or 20.0 * len(rows), speed=speed, sort="own")


def _groups(x: list) -> list:
    """Which axles stand together: at a gap clearly wider than the narrowest one a new bogie begins."""
    gaps = [a - b for a, b in zip(x, x[1:])]
    if not gaps:
        return [[0]]
    if len(gaps) == 1:
        return [[0, 1]] if gaps[0] < 3.5 else [[0], [1]]
    if max(gaps) < 1.45 * min(gaps):                       # all alike: a stiff frame, or two halves of a long one
        if len(x) <= 3 and gaps[0] < 3.5:
            return [list(range(len(x)))]
        return [list(range(len(x) // 2)), list(range(len(x) // 2, len(x)))]
    wide, out = 1.45 * min(gaps), [[0]]
    for i, g in enumerate(gaps):
        if g >= wide:
            out.append([])
        out[-1].append(i + 1)
    return out


# --------------------------------------------------------------------------------------------------------------------
# standing on it
# --------------------------------------------------------------------------------------------------------------------

def _pivot(line: Line, s, q: Under):
    """Where the pivot of ``q`` is when it stands at the metres ``s``: between its axles, or between the two it lies on."""
    if len(q.axles) == 1:
        return line.pos(s + q.axles[0])
    a, b = q.ends()
    if q.kids:
        p, r = _pivot(line, s + a, q.kids[0]), _pivot(line, s + b, q.kids[-1])
    else:
        p, r = line.pos(s + a), line.pos(s + b)
    return p + (r - p) * (a / (a - b))


class Stood:
    """A train on a line, its front at the metres ``s`` (one row for each). ``arcs[k]`` = per vehicle the metres of its ``unders``;
    ``rear`` = the metres of the train's rear end. ``body(k)``, ``under(k)``, ``roll(k)``, ``coupling(k)`` = where everything is."""

    def __init__(self, train: Train, line: Line, s):
        self.train, self.line = train, line
        self.s = np.atleast_1d(np.asarray(s, float))
        if not len(self.s) or not np.isfinite(self.s).all():
            raise ValueError("The train stands at no metre")
        line.ready(float(self.s.min()) - 1.03 * train.length - 10.0, float(self.s.max()) + 10.0)
        n = len(train.vehicles)
        self.arcs = [None] * n
        self._O, self._X, self._U = [None] * n, [None] * n, [None] * n
        self._go()

    def _go(self):
        T, line = self.train.vehicles, self.line
        face, before, loose = self.s, None, []             # the metre of the next one's front; what it has to meet
        for k, v in enumerate(T):
            on = v.on or ("front", "rear")
            u = [v.u_of(q) for q in on]
            guess = [face - v.length / 2 + x for x in u]
            hangs = len(on) == 2 and on[1] == "rear" and k + 1 < len(T) and T[k + 1].ends["front"][0] in ("carries", "shared")
            first = guess[0]
            if on[0] == "front" and before is not None and before[0] == "joint":
                A = before[1]                              # its front end lies on the vehicle before it
            else:
                if before is not None:
                    first = self._meet(v, on, u, guess, before)
                A = self._point(v, on[0], first)
            if len(on) == 1:
                last, X = first, self._along(v.unders[on[0]], first)
                U = line.up(first)
            else:
                last = self._apart(v, on[1], A, u[0] - u[1], guess[1] + first - guess[0])
                X = unit(A - self._point(v, on[1], last))
                U = unit(line.up(first) + line.up(last))
            self._O[k], self._X[k], self._U[k] = A - X * u[0], X, U
            if hangs:                                      # its rear end lies on the next one: turned to it at the end
                loose.append((k, A, u[0]))
                before = ("hang", A, u[0] - u[1])
            else:
                kind, joint = v.ends["rear"][:2]
                before = ("joint" if kind in ("carries", "shared") else "face", self._O[k] + X * joint, X)
            self.arcs[k] = self._metres(v, on, u, first, last)
            face = last - u[-1] - v.length / 2
        for k, A, u0 in reversed(loose):
            X = unit(A - (self._O[k + 1] + self._X[k + 1] * T[k + 1].ends["front"][1]))
            self._O[k], self._X[k] = A - X * u0, X
        self.rear = face

    @staticmethod
    def _metres(v, on, u, first, last) -> list:
        """The metre of each thing under it; one that does not carry the body stands on the track between those that do."""
        out = []
        for j, q in enumerate(v.unders):
            if j == on[0]:
                out.append(first)
            elif j == on[-1]:
                out.append(last)
            elif len(on) == 1:
                out.append(first + q.u - u[0])
            else:
                out.append(first + (last - first) * ((q.u - u[0]) / (u[1] - u[0])))
        return out

    def _point(self, v, what, s):
        return self.line.pos(s) if isinstance(what, str) else _pivot(self.line, s, v.unders[what])

    def _along(self, q: Under, s):
        """The direction of a bogie or beam."""
        if len(q.axles) == 1:
            return self.line.ahead(s)
        a, b = q.ends()
        return unit(_pivot(self.line, s + a, q.kids[0]) - _pivot(self.line, s + b, q.kids[-1]) if q.kids else
                    self.line.pos(s + a) - self.line.pos(s + b))

    def _apart(self, v, what, A, d, s):
        """The metre of the carrier ``what`` that puts it ``d`` behind the point ``A``."""
        for _ in range(ROUNDS):
            D = A - self._point(v, what, s)
            r = np.sqrt((D * D).sum(1))
            off = r - d
            s = s + off / np.maximum(dot(D, self.line.ahead(s)) / np.maximum(r, 1e-9), 0.2)
            if np.abs(off).max() < CLOSE:
                break
        return s

    def _meet(self, v, on, u, guess, before):
        """The metre of its foremost carrier with which its front meets the vehicle before it."""
        s, back = guess[0], guess[-1] - guess[0]
        joint = v.ends["front"][1]
        for _ in range(ROUNDS):
            A = self._point(v, on[0], s)
            if len(on) == 1:
                X = self._along(v.unders[on[0]], s)
            else:
                last = self._apart(v, on[1], A, u[0] - u[1], s + back)
                back = last - s
                X = unit(A - self._point(v, on[1], last))
            D = before[1] - (A + X * (joint - u[0]))
            if before[0] == "hang":
                r = np.sqrt((D * D).sum(1))
                off = (r - before[2]) / np.maximum(dot(D, X) / np.maximum(r, 1e-9), 0.2)
            else:
                off = dot(D, unit(before[2] + X))
            s = s + off
            if np.abs(off).max() < CLOSE:
                break
        return s

    # ---- what comes out
    def body(self, k: int) -> tuple:
        """(places n x 3, axes n x 3 x 3) of vehicle ``k``: its zero on the rail's height, its own x to its own front."""
        return self._O[k], axes(self.train.vehicles[k].way * self._X[k], self._U[k])

    def under(self, k: int) -> dict:
        """{node: (places, axes)} of every beam, bogie and wheelset of vehicle ``k``, in the world; a wheelset not rolled."""
        v, out = self.train.vehicles[k], {}

        def put(q, s):
            X = self._along(q, s)
            if q.kids:
                a, b = q.ends()
                U = self.line.up(s + a) + self.line.up(s + b)
                for kid in q.kids:
                    put(kid, s + kid.u - q.u)
            else:
                U = self.line.up(s + q.axles[0]) + self.line.up(s + q.axles[-1])
                for a, r, n in zip(q.axles, q.r, q.sets):
                    up = self.line.up(s + a)
                    out[n] = (self.line.pos(s + a) + r * up, axes(v.way * X, up))
            out[q.name] = (_pivot(self.line, s, q), axes(v.way * X, U))

        for q, s in zip(v.unders, self.arcs[k]):
            put(q, s)
        return out

    def roll(self, k: int) -> dict:
        """{wheelset: how far it has rolled, radians, + = to the vehicle's own front} from the metre 0 of the line."""
        v, out = self.train.vehicles[k], {}

        def put(q, s):
            for kid in q.kids:
                put(kid, s + kid.u - q.u)
            for a, r, n in zip(q.axles, q.r, q.sets):
                out[n] = v.way * (s - (self.train_u(k) + q.u)) / r
        for q, s in zip(v.unders, self.arcs[k]):
            put(q, s)
        return out

    def train_u(self, k: int) -> float:
        return self.train.middle(k)

    def couplings(self) -> list:
        """The couplings, front to back: (vehicle, its own end, vehicle, its own end)."""
        out = []
        for a, b in zip(self.train.vehicles, self.train.vehicles[1:]):
            out.append((a.k, "rear" if a.way > 0 else "front", b.k, "front" if b.way > 0 else "rear"))
        return out

    def coupling(self, i: int, bodies: tuple | None = None) -> dict:
        """How coupling ``i`` stands (0 = the first), rows: ``a`` and ``b`` = where the bar, hose or gangway is fixed to the front and the rear
        vehicle (n x 3, the world); ``long`` = metres between them, ``more`` = that less what it is on straight track; ``turn_a`` / ``turn_b`` =
        (to the left, up), radians: how it stands to the vehicle it is fixed to, seen from there; ``gap`` = metres between the two
        faces 0.875 m to the left and to the right (below 0: buffers pressed in). ``bodies`` = other places than ``body`` gives (swaying)."""
        T = self.train.vehicles
        v, w = T[i], T[i + 1]
        (Oa, Ra), (Ob, Rb) = bodies or (self.body(i), self.body(i + 1))
        Xa, Xb = v.way * Ra[..., 0], w.way * Rb[..., 0]
        Ya, Yb = v.way * Ra[..., 1], w.way * Rb[..., 1]
        ua, za, ra = v.ends["rear"][1:]
        ub, zb, rb = w.ends["front"][1:]
        fa, fb = -v.length / 2, w.length / 2
        A = Oa + Xa * (fa + ra) + Ra[..., 2] * za
        B = Ob + Xb * (fb - rb) + Rb[..., 2] * zb
        D = A - B
        long = np.sqrt((D * D).sum(1))
        E = D / np.maximum(long, 1e-9)[:, None]
        out = {"a": A, "b": B, "long": long, "more": long - math.hypot(ra + rb, za - zb)}
        out["turn_a"] = (np.arctan2(dot(E, Ya), dot(E, Xa)), np.arcsin(np.clip(-dot(E, Ra[..., 2]), -1, 1)))
        out["turn_b"] = (np.arctan2(dot(E, Yb), dot(E, Xb)), np.arcsin(np.clip(dot(E, Rb[..., 2]), -1, 1)))
        gap = []
        for y in (0.875, -0.875):
            p = Oa + Xa * fa + Ya * y + Ra[..., 2] * za
            q = Ob + Xb * fb + Yb * y + Rb[..., 2] * zb
            gap.append(dot(p - q, unit(Xa + Xb)))
        out["gap"] = tuple(gap)
        return out
