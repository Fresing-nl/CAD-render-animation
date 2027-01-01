"""The passive heave unit (task 0858g, study 0616 SC7): a gas spring between the hook and the load that softens the
ship's motion – a cylinder, a rod, gas bottles and an eye at each end. No Blender.

**Numbers** of a unit (the node's inline numbers, or its library item's ``rigging``; WLL = the largest load):

* ``wll`` t – the largest load it is made for, ``load_min`` t – the smallest,
* ``mass`` kg, ``length_in`` / ``length_out`` m – eye to eye with the rod in and out (the stroke is the difference),
* its own period: typed (``period``, s), else worked out from the gas: ``gas_volume`` (litres) and ``piston`` (the
  piston's diameter, mm) by ``lifting_ship.gas_period``,
* ``charged`` t – the load its gas is charged for (none: charged for the load it carries, held inside its range).

**How far it is out** (``position``): charged for ``m0`` the rod stands in the middle of its stroke under ``m0``. A load
``m`` then moves it by x (+ out): the gas is squeezed isothermally (it hangs still), p0 · V = p · (V − A · x) with p =
m · g / A, so x = V / A · (1 − m0 / m). V / A is the gas volume over the piston area, or – for a typed period T – n · g ·
(T / 2π)², the same number ``gas_period`` gives (n = 1.4). Stopped at ± half the stroke.

**On land the unit is only a heavy link**: how much it softens is a question of the ship's motion and is not worked
out here (task 0858e's rows).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import lifting_shapes as S
from . import lifting_ship as K

KIND = "heave_unit"
N = 1.4                                       # the gas's exponent in a quick stroke (lifting_ship.gas_spring)
# invented SAMPLE sizes: class, largest and smallest load (t), mass (kg), eye to eye in / out (m), piston (mm), gas (l)
SIZES = (("HU-10", 10.0, 3.0, 900.0, 3.0, 4.5, 125.0, 150.0),
         ("HU-30", 30.0, 10.0, 2600.0, 3.8, 5.8, 220.0, 700.0),
         ("HU-80", 80.0, 30.0, 6500.0, 4.8, 7.3, 360.0, 2500.0))
FIELDS = ("wll", "load_min", "mass", "length_in", "length_out", "period", "gas_volume", "piston", "charged")


def rigging(row) -> dict:
    """A SAMPLE size's ``rigging`` table (``row`` of ``SIZES``)."""
    _cls, _max, lo, _mass, a, b, piston, gas = row
    return {"load_min": lo, "length_in": a, "length_out": b, "piston": piston, "gas_volume": gas}


@dataclass(frozen=True)
class Unit:
    """A unit's numbers, SI: kg, m, s. None = not known."""
    load_max: float | None = None
    load_min: float | None = None
    mass: float = 0.0
    length_in: float = 0.0
    length_out: float = 0.0
    period: float | None = None               # its own, typed or from the gas
    va: float | None = None                   # m: gas volume / piston area
    charged: float | None = None              # kg
    problems: tuple = ()

    @property
    def stroke(self) -> float:
        return max(0.0, self.length_out - self.length_in)


def _pos(d: dict, key: str) -> float | None:
    v = d.get(key)
    if v in (None, "", 0):
        return None
    v = float(v)
    if not (math.isfinite(v) and v > 0):
        raise ValueError(f"'{key}' must be a number above 0")
    return v


def unit_of(node: dict, lookup=None) -> Unit:
    """A heave unit node's numbers: its library item's (``ref``), then its own inline numbers over them."""
    from . import lifting_set as LS
    d = {}
    if node.get("ref"):
        data = (lookup or LS.default_lookup)(node["ref"])
        if data is None:
            return Unit(problems=(f"'{node['ref']}' is not in the library: pick the item again.",))
        d = LS._item_numbers(data)
    d.update({k: v for k, v in node.items() if k in FIELDS})
    try:
        hi, lo = _pos(d, "wll"), _pos(d, "load_min")
        a, b = _pos(d, "length_in"), _pos(d, "length_out")
        if a is None or b is None or not b > a:
            raise ValueError("the length with the rod out must be more than with the rod in")
        if hi is not None and lo is not None and lo > hi:
            raise ValueError("the smallest load is more than the largest")
        period, gas, piston, charged = (_pos(d, k) for k in ("period", "gas_volume", "piston", "charged"))
        va = None
        if gas is not None and piston is not None:
            area = math.pi * (piston / 2000.0) ** 2
            va = gas / 1000.0 / area
            if period is None:                # any load: the period of a gas spring does not depend on it
                period = K.gas_period(1000.0, 1000.0 * K.G / area, gas / 1000.0, N)
        elif period is not None:
            va = N * K.G * (period / (2.0 * math.pi)) ** 2
        t = lambda v: None if v is None else v * 1000.0    # noqa: E731
        return Unit(t(hi), t(lo), float(d.get("mass") or 0.0), a, b, period, va, t(charged))
    except (TypeError, ValueError) as exc:
        return Unit(problems=(str(exc),))


@dataclass(frozen=True)
class Position:
    length: float                             # m, eye to eye
    out: float                                # m, from the middle of the stroke (+ out)
    end: str = ""                             # "in" / "out" when the rod stands on an end stop


def position(u: Unit, carried: float | None) -> Position:
    """How far the unit is drawn out under ``carried`` kg (None: no load known – the middle)."""
    mid = 0.5 * (u.length_in + u.length_out)
    if carried is None:
        return Position(mid, 0.0)
    half = 0.5 * u.stroke
    if u.va is None:                          # its gas is not known: the middle, nothing promised
        return Position(mid, 0.0)
    m0 = u.charged
    if m0 is None:
        m0 = carried
        if u.load_min is not None:
            m0 = max(m0, u.load_min)
        if u.load_max is not None:
            m0 = min(m0, u.load_max)
    x = -half if carried <= 0 else u.va * (1.0 - m0 / carried)
    x = max(-half, min(half, x))
    end = "out" if half > 0 and x >= half - 1e-9 else "in" if half > 0 and x <= -half + 1e-9 else ""
    return Position(mid + x, x, end)


def words(u: Unit, carried: float | None, design: float | None = None) -> list:
    """[(words, 'bad' | 'warn')] of a unit that carries ``carried`` kg (``design``: with the contingency, for the largest
    load): outside its range, or its stroke ended."""
    from . import units_text as UT
    if carried is None or u.problems:
        return [(p, "bad") for p in u.problems]
    out = []
    worst = max(carried, design or carried)
    if u.load_max is not None and worst > u.load_max * (1 + 1e-9):
        out.append((f"The passive unit is made for {UT.t(u.load_max / 1000)} at most; it carries "
                    f"{UT.t(worst / 1000, 2)}: choose a bigger one", "bad"))
    if u.load_min is not None and carried < u.load_min * (1 - 1e-9):
        out.append((f"The passive unit needs at least {UT.t(u.load_min / 1000)}; it carries "
                    f"{UT.t(carried / 1000, 2)}: it hardly moves", "warn"))
    end = position(u, carried).end
    if end:
        out.append((f"The passive unit's stroke ends: the rod is fully {end}", "warn"))
    return out


def stiffness(u: Unit, carried: float) -> float | None:
    """N/m of the gas spring charged for the load (``lifting_ship.gas_spring``), None without its numbers."""
    if u.va is None or carried <= 0:
        return None
    area, volume = 1.0, u.va                   # only V / A counts: k = n · p · A² / V with p · A = m · g
    return K.gas_spring(carried * K.G / area, area, volume, N)


def comes_through(u: Unit, wave_period: float, damping: float = K.UNIT_DAMPING) -> float | None:
    """The share of a steady sine of ``wave_period`` s that the unit lets through (``lifting_ship.transmissibility``),
    for 0858e. None without the unit's own period."""
    if u.period is None or wave_period <= 0:
        return None
    return K.transmissibility(u.period / wave_period, damping)


# ---------------------------------------------------------------------------------------------------------------------
# in a set

def find(g) -> list:
    """The set's heave units (nodes)."""
    return [n for n in g.nodes if n.get("kind") == KIND]


def below(g, nid: str, lookup=None) -> float:
    """kg of the set's pieces that hang below the node ``nid`` (not the lift points)."""
    from . import lifting_set as LS
    total = 0.0
    for n in g.nodes:
        if n["id"] == nid or n.get("kind") in LS.STARTS + LS.END_KINDS or nid not in LS.path_up(g, n["id"]):
            continue
        total += float(LS.numbers(n, lookup).mass or 0.0)
    return total


def carried(g, nid: str, load_kg: float | None, lookup=None) -> float | None:
    """kg the unit ``nid`` carries: the load and the gear below it."""
    return None if load_kg is None or load_kg <= 0 else load_kg + below(g, nid, lookup)


def label_of(node: dict, lookup=None) -> str:
    u = unit_of(node, lookup)
    from . import units_text as UT
    return f"Heave unit {UT.t(u.load_max / 1000)}" if u.load_max else "Heave unit"


# ---------------------------------------------------------------------------------------------------------------------
# the shape

EYE = 0.10                                    # of the closed length: an eye's height


def mesh(u: Unit, length: float) -> S.Mesh:
    """The unit drawn ``length`` m eye to eye (m): the top eye's inner top at 0, the bottom eye's inner bottom at
    −length. A cylinder of a fixed length under the top eye, the rod out of it, two gas bottles beside the cylinder.
    ``points``: "top", "bottom"."""
    ref = max(u.length_in, 0.5)
    r = max(0.05, 0.035 * ref + 0.0000055 * u.mass)      # the cylinder's radius grows with the size
    eye_h = EYE * ref
    bar = 0.45 * r
    cyl_len = 0.62 * ref
    top = -eye_h - bar
    parts = [S.stadium(eye_h, 0.6 * eye_h, bar).moved(S.rot((0, 0, 1), math.pi / 2, (0, 0, -0.5 * eye_h))),
             S.cyl((0, 0, -eye_h), (0, 0, top - 0.05 * ref), 1.2 * bar)]
    a = top - 0.02 * ref
    b = a - cyl_len
    parts += [S.cyl((0, 0, a), (0, 0, b), r, n=24),
              S.cyl((0, 0, a + 0.02 * ref), (0, 0, a - 0.04 * ref), 1.25 * r, n=24),
              S.cyl((0, 0, b + 0.04 * ref), (0, 0, b - 0.02 * ref), 1.25 * r, n=24)]
    bottle = 0.6 * r
    x = r + bottle + 0.02
    for s in (-1, 1):
        parts.append(S.cyl((s * x, 0, a - 0.05 * ref), (s * x, 0, b + 0.05 * ref), bottle, n=16))
        for z in (a - 0.1 * ref, b + 0.1 * ref):
            parts.append(S.box((s * (r + 0.5 * bottle), 0, z), (x - r + 0.3 * bottle, 0.5 * bottle, 0.06)))
    low = -length + eye_h + bar               # the bottom eye's own block
    parts += [S.cyl((0, 0, b), (0, 0, min(b - 0.01, low)), 0.55 * r, n=20),
              S.cyl((0, 0, min(b - 0.01, low) + 0.05 * ref), (0, 0, -length + eye_h), 1.1 * bar)]
    parts.append(S.stadium(eye_h, 0.6 * eye_h, bar).moved(
        S.rot((0, 0, 1), math.pi / 2, (0, 0, -length + 0.5 * eye_h))))
    m = S.join(*parts)
    m.points = {"top": (0.0, 0.0, 0.0), "bottom": (0.0, 0.0, -length)}
    return m
