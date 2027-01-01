"""Turnouts and crossings from a table row (task 0904a; note ``tasks/0904/RAIL-API.md``). No Blender.

A turnout is laid **on** a track: the track goes on through it, the branch leaves it at the turnout's beginning with
the row's bend *added* to the track's own – so on a bent track it is the curved turnout, either way, with no row of its
own. What stands where in it (blades, frogs, check rails, long sleepers) is worked out from the lines themselves, so
it is right on a bent track, in a wye, a three-way turnout, a crossing at any angle and a slip.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import rail_line as L
from . import rail_types as RT

SHARP = 0.52                # rad: a crossing more square than this (30 deg) has no long sleepers of its own


@dataclass(frozen=True)
class Blade:
    """One blade. It is the rail ``side`` (+1 left, -1 right) of the way ``way`` between the metres ``tip`` and
    ``heel`` of that way's line; it lies against its stock rail when drive ``drive`` stands at ``closed`` (0 or 1), and
    its tip stands ``throw`` off it (towards the middle of the way) at the other end."""
    way: str
    side: int
    tip: float
    heel: float
    throw: float
    drive: int
    closed: int


@dataclass(frozen=True)
class Frog:
    """Where the running edges of two rails cross: ``a`` / ``b`` = the ways, their metres and which rail (+1 left)."""
    x: float
    y: float
    a: str
    ma: float
    side_a: int
    b: str
    mb: float
    side_b: int
    angle: float            # between the rails, rad, always > 0
    obtuse: bool = False    # one of the two in the middle of a crossing


@dataclass(frozen=True)
class Check:
    """A check rail beside rail ``side`` of ``way``, from metre ``a`` to ``b``, ``groove`` from the running edge."""
    way: str
    side: int
    a: float
    b: float
    groove: float


@dataclass(frozen=True)
class Sleeper:
    x: float                # its middle
    y: float
    h: float                # its direction (rad)
    long: float


@dataclass(frozen=True)
class Gear:
    """Everything that lies in a turnout or crossing. ``ways``: name -> (track, metre where the way begins, +1 / -1 the
    way it runs along that track, line of the way itself). ``machine``: (x, y, direction) beside the tips."""
    ways: dict
    blades: tuple = ()
    frogs: tuple = ()
    checks: tuple = ()
    sleepers: tuple = ()
    machine: tuple = ()
    lie: str = "timber"     # the long sleepers' kind


# --------------------------------------------------------------------------------------------------------------------
# sizes of a row
# --------------------------------------------------------------------------------------------------------------------

def angle(row: RT.Points) -> float:
    return L.direction(row.n, 1.0) if row.n else 0.0


def sizes(row: RT.Points, gauge: float = 1.435) -> tuple:
    """(where the two ways' middle lines meet, the whole length along the track, straight of the branch after its bend)."""
    if row.shape in ("table", "traverser", "derailer", "buffer", "expansion"):
        return 0.0, row.long, 0.0
    a = angle(row)
    if row.shape in ("diamond", "single_slip", "double_slip"):
        return 0.5 * row.long, row.long, 0.0
    s, c = L.sc(0.5 * a)
    t = row.r * s / c
    long = max(row.long, 2.0 * t, t + 0.5 * gauge * c / s + 2.0)
    return t, long, long - 2.0 * t


def branch_pieces(row: RT.Points, hand: int, share: float = 1.0, gauge: float = 1.435) -> list:
    """The bends the branch adds to the track's own: (length, bend, bend) …; ``hand`` +1 left, -1 right. ``share`` 0.5:
    one of a wye's two."""
    a = angle(row) * share
    _t, _long, rest = sizes(row, gauge)
    k = hand * share / row.r
    out = [(a / abs(k), k, k)]
    if rest > L.TINY:
        out.append((rest, 0.0, 0.0))
    return out


def branch_speed(r: float) -> float:
    """km/h the usual push to the side (0.65 m/s²) allows in a bend without cant, in steps of 5."""
    return 5.0 * math.floor(3.6 * math.sqrt(0.65 * max(r, 0.0)) / 5.0 + 1e-9)


# --------------------------------------------------------------------------------------------------------------------
# what lies in it
# --------------------------------------------------------------------------------------------------------------------

def _pair(row, wa, a: L.Line, wb, b: L.Line, tip: float, drive: int, first: int = 0) -> list:
    """The two blades where way ``b`` leaves way ``a`` (both lines from the same place and direction). ``first`` = the
    drive's position for ``a``."""
    long = min(row.blade, 0.8 * min(a.length, b.length))
    if long <= 0.0:
        return []
    m = np.linspace(tip, b.length, 200)                       # an open blade leaves the wheels' flanges room all along: where it is a
    q = b.at(m)[0]                                            # whole head wide it must still stand well off (``bend``)
    wide = np.abs(a.locate(q[:, 0], q[:, 1])[1]) > (0.056 if row.street else 0.072)
    if wide.any():
        long = min(max(long, (float(m[wide.argmax()]) - tip) / (0.55 if row.street else 0.66)), 0.8 * min(a.length, b.length))
    p = b.at(min(tip + long, b.length))[0]
    left = 1 if float(a.locate(p[0], p[1])[1]) > 0 else -1            # b goes to this side
    return [Blade(wa, left, tip, tip + long, row.throw, drive, first),
            Blade(wb, -left, tip, tip + long, row.throw, drive, 1 - first)]


def bend(u):
    """How a blade bends: 1 at its tip (``u`` 0), 0 at its heel (1). Held at the heel, pushed by rods at the tip and further on."""
    return (1.0 - np.asarray(u, float) ** 2) ** 2


def blade_open(blade: Blade, m, at: float):
    """How far (m, towards the middle of its way) the blade stands off its closed place at the metres ``m`` of its way,
    with its drive at ``at`` (0 … 1)."""
    u = np.clip((np.asarray(m, float) - blade.tip) / (blade.heel - blade.tip), 0.0, 1.0)
    return blade.throw * abs(min(max(float(at), 0.0), 1.0) - blade.closed) * bend(u)


def blade_line(gear: Gear, blade: Blade, at: float, gauge: float = 1.435, step: float = 0.5):
    """(n, 2): the blade's running edge with its drive at ``at``."""
    ln = gear.ways[blade.way][3]
    m = np.linspace(blade.tip, blade.heel, max(2, math.ceil((blade.heel - blade.tip) / step) + 1))
    return ln.side(m, blade.side * (0.5 * gauge - blade_open(blade, m, at)))


def _frogs(wa, a: L.Line, wb, b: L.Line, gauge: float, shared: bool, obtuse: bool = False) -> list:
    """Every place where a running edge of ``a`` crosses one of ``b``. ``shared``: the two begin together, so the outer
    rails run on each other there and only the inner ones cross."""
    out = []
    half = 0.5 * gauge
    n = max(8, math.ceil(b.length / 0.75))
    mb = np.linspace(0.0, b.length, n + 1)
    for sb in (1, -1):
        q = b.side(mb, sb * half)
        ma, o, past = a.locate(q[:, 0], q[:, 1])
        for sa in (1, -1):
            if shared and sa == sb:
                continue
            f = o - sa * half
            for i in np.nonzero((f[:-1] < 0) != (f[1:] < 0))[0]:
                if past[i] > 0 and past[i + 1] > 0:
                    continue
                u, v = float(mb[i]), float(mb[i + 1])
                s = u + (v - u) * float(f[i] / (f[i] - f[i + 1]))
                for _ in range(20):                       # to the micrometre (secant, kept between the two)
                    p = b.side(s, sb * half)
                    m, oo, _p = a.locate(p[0], p[1])
                    e = float(oo) - sa * half
                    if abs(e) < 1e-9:
                        break
                    turn = b.heading(s) - a.heading(m)
                    sn, _c = L.sc(float(turn))
                    if abs(sn) < 1e-6:
                        break
                    s = min(max(s - e / (sn * (1.0 - sb * half * float(b.k(s)))), u - 0.5), v + 0.5)
                p = b.side(s, sb * half)
                m, oo, pp = a.locate(p[0], p[1])
                if abs(float(oo) - sa * half) > 1e-6 or float(pp) > 1e-6 or not -1e-6 <= s <= b.length + 1e-6:
                    continue
                turn = abs(L.wrap(b.heading(s) - a.heading(m)))
                out.append(Frog(float(p[0]), float(p[1]), wa, float(m), sa, wb, float(s), sb,
                                float(min(turn, math.pi - turn)), obtuse and sa == sb))
    return out


def _checks(row, frogs, ways) -> list:
    out = []
    if row.check <= 0:
        return out
    for f in frogs:
        for way, m, side in ((f.a, f.ma, f.side_a), (f.b, f.mb, f.side_b)):
            long = ways[way][3].length
            a, b = max(m - 0.6 * row.check, 0.0), min(m + 0.4 * row.check, long)
            if b - a > 0.3:
                out.append(Check(way, -side, a, b, row.groove))
    return out


def _sleepers(axis: L.Line, lines, long: float, spacing: float, a: float, b: float) -> list:
    """Long sleepers square to ``axis`` every ``spacing`` metres from ``a`` to ``b``, each as long as the ways over it
    need; a way that has left the others by a sleeper's length is not on them any more, and one way alone needs none."""
    if long <= 0.0 or b - a < spacing:
        return []
    n = math.floor((b - a) / spacing + 1e-6)
    s = a + spacing * (np.arange(n) + 0.5)
    p, t, _k = axis.at(s)
    offs = []
    for ln in lines:
        v = ln.locate(p[:, 0], p[:, 1])[0]
        for _ in range(6):                                 # the place of the way that lies on the sleeper's own line
            q, tq, _kq = ln.at(v)
            f = (q[:, 0] - p[:, 0]) * t[:, 0] + (q[:, 1] - p[:, 1]) * t[:, 1]
            v = v - f / np.maximum(tq[:, 0] * t[:, 0] + tq[:, 1] * t[:, 1], 0.2)
        q, _tq, _kq = ln.at(v)
        o = (q[:, 1] - p[:, 1]) * t[:, 0] - (q[:, 0] - p[:, 0]) * t[:, 1]
        offs.append(np.where((v >= -0.3) & (v <= ln.length + 0.3), o, np.nan))
    out = []
    for i, row in enumerate(np.stack(offs, 1).tolist()):
        row = sorted(o for o in row if o == o)
        k = 0
        while k < len(row):
            j = k
            while j + 1 < len(row) and row[j + 1] - row[j] <= long + 0.05:
                j += 1
            if j > k:
                mid, (tx, ty) = 0.5 * (row[k] + row[j]), t[i]
                out.append(Sleeper(float(p[i, 0] - mid * ty), float(p[i, 1] + mid * tx), float(L.direction(-ty, tx)),
                                   row[j] - row[k] + long))
            k = j + 1
    return out


def _machine(line: L.Line, m: float, side: int) -> tuple:
    p = line.side(m + 0.4, side * 1.65)
    return float(p[0]), float(p[1]), float(line.heading(m + 0.4))


def leaving(row: RT.Points, ways: dict, gauge: float, sleeper: float, spacing: float, on=None) -> Gear:
    """The gear of a turnout: ``ways`` in order, the first is the track itself (or one of a wye's two); the lines all
    begin where the turnout begins, but a three-way turnout's second branch (its line begins ``shift`` further on:
    ``ways[name][4]``). ``on``: the same lines as far as long sleepers may lie: they go on beyond the turnout until the
    ways are a sleeper's length apart."""
    names = list(ways)
    main = ways[names[0]][3]
    blades, frogs = [], []
    for i, w in enumerate(names[1:]):
        late = ways[w][4] if len(ways[w]) > 4 else 0.0
        a = main.part(late, main.length) if late else main
        for bl in _pair(row, names[0], a, w, ways[w][3], row.front, i):
            blades.append(Blade(bl.way, bl.side, bl.tip + (late if bl.way == names[0] else 0.0),
                                bl.heel + (late if bl.way == names[0] else 0.0), bl.throw, bl.drive, bl.closed))
        frogs += _frogs(names[0], main, w, ways[w][3], gauge, True)
    if len(names) == 3:
        frogs += _frogs(names[1], ways[names[1]][3], names[2], ways[names[2]][3], gauge, True)
    lines = on or [v[3] for v in ways.values()]
    axis = lines[0]
    if row.shape == "wye":                                # square to the middle between the two
        x, y, h = main.start
        axis = L.Line(x, y, h, [(p[0], 0.5 * (p[1] + q[1]), 0.5 * (p[2] + q[2]))
                                for p, q in zip(main.pieces(), ways[names[1]][3].pieces())]
                      + [(max(lines[0].length - main.length, 0.01), 0.0, 0.0)])
    ties = [] if row.street else _sleepers(axis, lines, sleeper, spacing, 0.0, axis.length)
    side = -blades[0].side if blades else 1
    return Gear(ways, tuple(blades), tuple(frogs), tuple(_checks(row, frogs, ways)), tuple(ties),
                _machine(main, row.front, side) if row.blade else (), row.sleepers)


def joint(row: RT.Points, way: tuple, sleeper: float, spacing: float) -> Gear:
    """The gear of an expansion joint: one way, sleepers of its own."""
    ln = way[3]
    n = max(int(round(ln.length / spacing)), 1)
    p, t, _k = ln.at(ln.length * (np.arange(n) + 0.5) / n)
    ties = [Sleeper(float(p[i, 0]), float(p[i, 1]), float(L.direction(-t[i, 1], t[i, 0])), sleeper) for i in range(n)] if sleeper > 0.0 else []
    return Gear({"main": way}, sleepers=tuple(ties), lie=row.sleepers)


def crossing(row: RT.Points, ways: dict, gauge: float, sleeper: float, spacing: float, on=None) -> Gear:
    """The gear of a crossing: ways "a" and "b" (lines through it, both running the same way), and with a slip "1"
    (a to b) and / or "2" (b to a), whose lines begin ``ways[w][4]`` metres on along the way they leave and end
    ``ways[w][5]`` metres before the end of the one they join. ``on``: (the two lines as far as its sleepers may lie, metres before the middle,
    metres behind it)."""
    a, b = ways["a"][3], ways["b"][3]
    frogs = _frogs("a", a, "b", b, gauge, False, True)
    blades = []
    for w, x, y in (("1", "a", "b"), ("2", "b", "a")):
        if w not in ways:
            continue
        s, off, end = ways[w][3], ways[w][4], ways[w][5]
        A, B = ways[x][3], ways[y][3]
        for bl in _pair(row, x, A.part(off, A.length), w, s, 0.0, 0):
            d = off if bl.way == x else 0.0
            blades.append(Blade(bl.way, bl.side, bl.tip + d, bl.heel + d, bl.throw, 0, bl.closed))
        B2, s2 = B.part(0.0, B.length - end).turned(), s.turned()
        for bl in _pair(row, y, B2, w, s2, 0.0, 1):       # seen from the other end: turned back
            long = B.length - end if bl.way == y else s.length
            blades.append(Blade(bl.way, -bl.side, long - bl.tip, long - bl.heel, bl.throw, 1, bl.closed))
    ties = []
    turn = L.wrap(b.heading(0.5 * b.length) - a.heading(0.5 * a.length))
    if abs(turn) < SHARP and not row.street:
        p, _t, _k = a.at(0.5 * a.length)
        h = float(a.heading(0.5 * a.length)) + 0.5 * turn
        lines, back, ahead = on or ([a, b], 0.5 * min(a.length, b.length), 0.5 * min(a.length, b.length))
        d = L.unit(h)
        axis = L.Line(p[0] - back * d[0], p[1] - back * d[1], h, [(back + ahead, 0.0, 0.0)])
        ties = _sleepers(a if row.shape == "gauntlet" else axis, lines, sleeper, spacing, 0.0, a.length if row.shape == "gauntlet" else axis.length)
    return Gear(ways, tuple(blades), tuple(frogs), tuple(_checks(row, [f for f in frogs if not f.obtuse], ways)),
                tuple(ties), _machine(a, blades[0].tip, blades[0].side) if blades else (), row.sleepers)
