"""Decks that carry cars: which car stands where, how each deck piece is tilted for it, and the way on (task 0894c; no Blender, nothing is drawn here).

A deck of a car transporter is made of pieces with hinges. ``arrange(carrier, cars)`` takes a truck or a trailer as numbers (``Carrier``) and the cars that
are to stand on it, and works out the heights and angles of the pieces: every roof stays under 4.00 m, every car clear of the next one, of the car below
and of the cab. ``Load.words`` says in sentences what does not fit. ``places(load)`` = the same places as ``core/park_slots`` has them, for the planner.
``car_deck_parts.py`` draws it. How another body or trailer uses both: ``tasks/0894/DECK-API.md``.

Places are ``(d, z)``: ``d`` metres back from the body's front wall, ``z`` metres above **the road**. Angles in degrees, + = the end towards the cab is higher.
Sizes: tasks/0894/REF-special.md, "Car transporter".
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np

TOP = 4.00                              # Directive 96/53/EC, Annex I 1.3
LONG = 12.00                            # … 1.1: a truck, its load counted
STEP = .08                              # the grid the outlines are compared on
OVER, BESIDE, ABOVE_CAB = .10, .07, .035     # metres kept: over a roof below (ECG guideline: 100 mm), from the next car, from the cab's roof
PLATE = .06                             # a wheel track with its edge
FOOT = .30                              # what a wheel needs of a track, before and behind its middle
STEEP = 17.0                            # the steepest a piece stands on the road


# --------------------------------------------------------------------------------------------- cars
@dataclass(frozen=True)
class Car:
    """What a deck has to know of a vehicle. ``line`` = its upper outline [(share of the length from the nose, height in metres)]; ``under`` = the height
    of its lower edge at the nose, between the axles and at the tail; ``axle`` = nose to front axle."""
    id: str
    label: str
    length: float
    width: float
    height: float
    axle: float
    base: float
    weight: float                       # kg
    line: tuple
    under: tuple = (.21, .15, .27)
    tyre: float = .32

    def sized(self, **new) -> "Car":
        """The same car in other sizes: its outline goes with its height, its axles with its length."""
        k, h = new.get("length", self.length) / self.length, new.get("height", self.height) / self.height
        return replace(self, **{"axle": self.axle * k, "base": self.base * k, "line": tuple((u, z * h) for u, z in self.line), **new})


def _car(i, label, length, width, height, axle, base, weight, line, **kw) -> Car:
    return Car(i, label, length, width, height, axle, base, weight, tuple((u, z * height) for u, z in line), **kw)


# outlines as shares of the height, from the nose back
_HATCH = ((0, .36), (.015, .47), (.06, .55), (.23, .65), (.27, .68), (.43, .96), (.52, 1.0), (.72, .985), (.88, .90), (.97, .64), (1.0, .56), (1.0, .36))
_ESTATE = ((0, .36), (.015, .46), (.06, .54), (.23, .64), (.27, .67), (.41, .96), (.50, 1.0), (.78, .985), (.90, .93), (.98, .64), (1.0, .55), (1.0, .36))
_SALOON = ((0, .36), (.015, .46), (.06, .54), (.25, .66), (.29, .69), (.45, .97), (.53, 1.0), (.66, .97), (.83, .75), (.97, .72), (1.0, .62), (1.0, .36))
_SUV = ((0, .36), (.015, .50), (.05, .58), (.22, .67), (.26, .70), (.39, .96), (.48, 1.0), (.76, .985), (.89, .92), (.98, .62), (1.0, .54), (1.0, .36))
_LOW = ((0, .36), (.015, .46), (.06, .52), (.27, .68), (.31, .71), (.48, .98), (.55, 1.0), (.68, .95), (.90, .74), (.98, .72), (1.0, .62), (1.0, .36))
_VAN = ((0, .30), (.015, .42), (.05, .50), (.17, .60), (.21, .64), (.34, .95), (.41, 1.0), (.90, .99), (.98, .955), (1.0, .85), (1.0, .28))
# Our own cars in the sizes usual for the class; no make.
CARS = {c.id: c for c in (
    _car("small", "Small car", 3.72, 1.66, 1.49, .72, 2.40, 1000, _HATCH, tyre=.30),
    _car("hatch", "Hatchback", 4.24, 1.79, 1.46, .84, 2.62, 1350, _HATCH),
    _car("estate", "Estate car", 4.66, 1.83, 1.49, .88, 2.74, 1600, _ESTATE),
    _car("saloon", "Saloon", 4.74, 1.84, 1.44, .84, 2.84, 1650, _SALOON),
    _car("electric", "Electric car", 4.32, 1.81, 1.55, .80, 2.76, 1850, _HATCH, tyre=.34),
    _car("suv", "Off-road car", 4.50, 1.86, 1.67, .88, 2.68, 1750, _SUV, under=(.24, .19, .32), tyre=.35),
    _car("suv_large", "Large off-road car", 4.88, 1.95, 1.75, .90, 2.90, 2250, _SUV, under=(.26, .21, .34), tyre=.37),
    _car("sports", "Sports car", 4.42, 1.86, 1.28, .95, 2.46, 1500, _LOW, under=(.17, .12, .21), tyre=.33),
    _car("van", "Small van", 4.40, 1.81, 1.84, .86, 2.72, 1500, _VAN, under=(.22, .16, .30)))}


def measured(points, label="Your own car", id="own", weight=None) -> Car:
    """A car read from its own shape: points (n, 3) as a vehicle stands, x forward, y left, z up, metres. Its outline, its wheels and what is under it are
    found from the points themselves."""
    P = np.asarray(points, float).reshape(-1, 3)
    if len(P) < 50 or not np.isfinite(P).all():
        raise ValueError("That is no shape of a car.")
    lo, hi = P.min(0), P.max(0)
    L, H = hi[0] - lo[0], hi[2] - lo[2]
    if not (1.5 < L < 9.0 and .8 < H < 4.0):
        raise ValueError(f"A car on a deck is 1.50 to 9.00 m long and up to 4.00 m high; this one is {L:.2f} m long and {H:.2f} m high.")
    u, z = (hi[0] - P[:, 0]) / L, P[:, 2] - lo[2]
    n = 28
    k = np.clip((u * n).astype(int), 0, n - 1)
    mid = np.abs(P[:, 1] - (lo[1] + hi[1]) / 2) < (hi[1] - lo[1]) * .52
    top = np.array([z[(k == q) & mid].max() if ((k == q) & mid).any() else np.nan for q in range(n)])
    ok = ~np.isnan(top)
    x = (np.arange(n) + .5) / n
    top = np.interp(x, x[ok], top[ok])
    line = [(0.0, float(top[0]) * .8), *((float(a), float(b)) for a, b in zip(x, top)), (1.0, float(top[-1]) * .8)]
    foot = u[z < .035] * L                                                # where it touches the ground
    cut = L / 2 if len(foot) < 2 else foot.min() + (foot.max() - foot.min()) / 2
    front, rear = foot[foot < cut], foot[foot >= cut]
    a = float((front.min() + front.max()) / 2) if len(front) else .19 * L
    b = float((rear.min() + rear.max()) / 2) if len(rear) else .81 * L
    if b - a < .4 * L:
        a, b = .19 * L, .81 * L
    body = lambda q0, q1, d: float(np.clip(z[(u * L > q0) & (u * L < q1) & (z > .06)].min(), .08, .6)) if ((u * L > q0) & (u * L < q1) & (z > .06)).any() else d       # noqa: E731
    side = np.array([np.abs(P[k == q, 1] - (lo[1] + hi[1]) / 2).max() if (k == q).any() else 0.0 for q in range(n)])
    wide = 2 * float(side[side <= np.median(side) + .06].max())            # (its mirrors are folded in for the journey)
    return Car(id, label, float(L), wide, float(H), a, b - a, weight or round(95 * L * wide * H + 350, -1), tuple(line),
               (body(0, max(.1, a - .45), .21), body(a + .5, b - .5, .15), body(b + .45, L, .27)), .32)


# --------------------------------------------------------------------------------------------- what carries them
@dataclass(frozen=True)
class Carrier:
    """A truck's body or a trailer, as numbers. ``wheels`` = ((d of the axle, tyre radius), …) of those the lower deck passes over; ``cab`` = (d of its front,
    d of its back wall, its roof's height) or None; ``frame`` = the frame's upper edge, the lower deck lies on it as far as ``bare``; from there back the deck
    carries itself and may lie lower, down to ``rear_z``. ``front`` / ``rear`` = as far as a car may reach."""
    length: float
    frame: float
    wheels: tuple
    cab: tuple = None
    front: float = 0.0
    rear: float = 0.0                   # 0 = as far as the law lets it
    bare: float = 0.0                   # 0 = just behind the last wheel
    rear_z: float = .62
    top: float = TOP
    decks: int = 2
    room: float = 2.24                  # between the posts
    weight: float = 0.0                 # kg it may carry; 0 = not said
    lifted: bool = False                # cars are put on by a crane: how steep the deck lies while loading does not matter

    @property
    def ends(self) -> tuple:
        return self.front, self.rear or self.length + 1.6

    def floor(self) -> tuple:
        """The lower deck's line [(d, z)] of the tracks' upper face: on the frame, over the wheels, down behind them."""
        mid, L = self.frame + .045, self.length
        w = [(d, r) for d, r in self.wheels if d + r > .1 and d < L]
        if not w:
            return ((.06, mid), (L, max(self.rear_z, mid - .30)))
        (a, ra), (b, rb) = w[0], w[-1]
        over = max(mid, 2 * max(r for _d, r in w) * .978 + .115)
        out = [(.06, mid)]
        if over > mid + .01:
            out += [(max(.10, a - ra - .60), mid), (max(.14, a - .55 * ra), over)]
        out.append((b + .72 * rb, over))
        d = out[-1][0]
        z = max(self.rear_z, over - (L - d) * math.tan(math.radians(6.5)))
        turn = d + (over - z) / math.tan(math.radians(6.5))
        if turn < L - .4:                                                  # … and level again
            out.append((turn, z))
        if L - d > .3:
            out.append((L, z))
        return tuple((round(d, 4), round(z, 4)) for d, z in out)

    def tail(self) -> float:
        """Where the truck's own frame ends."""
        w = [d + .30 * r for d, r in self.wheels if d < self.length]
        return self.bare or (max(w) if w else self.length)


# --------------------------------------------------------------------------------------------- one car standing somewhere
@dataclass(frozen=True)
class Stand:
    """A car in its place on the road: ``d``, ``z`` = where the middle between its axles touches the track, ``pitch`` = + the end towards the cab is higher,
    ``way`` "forwards" = its nose towards the cab."""
    car: Car
    place: str
    d: float
    z: float
    pitch: float
    way: str = "forwards"
    upper: bool = False

    @property
    def half(self) -> float:
        return self.car.base / 2

    @property
    def middle(self) -> float:
        """How far the car's own middle lies behind the middle of its axles, along the deck."""
        m = self.car.length / 2 - self.car.axle - self.car.base / 2
        return m if self.way == "forwards" else -m

    def at(self, s, h=0.0) -> tuple:
        """A point ``s`` metres back along the deck from the middle of the axles and ``h`` above it."""
        t = math.radians(self.pitch)
        return self.d + s * math.cos(t) + h * math.sin(t), self.z - s * math.sin(t) + h * math.cos(t)

    def wheels(self) -> tuple:
        """Where its axles touch: ((d, z) of the one nearer the cab, … of the other)."""
        return self.at(-self.half), self.at(self.half)

    def ends(self) -> tuple:
        lo, _hi, _low = outline(self.car, self.way, self.pitch)
        return self.d + lo[0] * STEP, self.d + (lo[0] + lo[1] - 1) * STEP

    def matrix(self, frame=0.0, x0=0.0) -> np.ndarray:
        """Puts a vehicle (its own zero: the front axle's middle on the ground, x forward, z up) there; ``frame`` = where z = 0 is above the road, ``x0`` =
        x of the body's front wall."""
        t = math.radians(self.pitch)
        s = 1.0 if self.way == "forwards" else -1.0
        d, z = self.at(-self.half if s > 0 else self.half)
        M = np.eye(4)
        M[:3, 0] = (s * math.cos(t), 0, s * math.sin(t))
        M[:3, 1] = (0, s, 0)
        M[:3, 2] = (-math.sin(t), 0, math.cos(t))
        M[:3, 3] = (x0 - d, 0, z - frame)
        return M


@lru_cache(4096)
def outline(car: Car, way: str, pitch: float) -> tuple:
    """The car's upper and lower outline on the grid when it stands tilted, round the middle between its axles: ((first cell, how many), upper, lower)."""
    t = math.radians(pitch)
    c, s = math.cos(t), math.sin(t)
    L, mid = car.length, car.axle + car.base / 2
    a, b, e = car.under
    f0, f1 = car.axle, car.axle + car.base
    up = [(u * L - mid, z) for u, z in car.line]
    lo = [(-mid, car.line[0][1]), (-mid + .02, a), (f0 - mid, b), (f1 - mid, b), (L - .02 - mid, e), (L - mid, car.line[-1][1])]        # (as the planner has it)
    if way != "forwards":
        up, lo = [(-u, z) for u, z in up[::-1]], [(-u, z) for u, z in lo[::-1]]
    U, W = np.array(up, float), np.array(lo, float)
    turned = lambda P: np.column_stack([P[:, 0] * c + P[:, 1] * s, -P[:, 0] * s + P[:, 1] * c])        # noqa: E731
    U, W = turned(_dense(U)), turned(_dense(W))
    k0, k1 = math.floor(min(U[:, 0].min(), W[:, 0].min()) / STEP), math.ceil(max(U[:, 0].max(), W[:, 0].max()) / STEP)
    n = k1 - k0 + 1
    top, low = np.full(n, -9.0), np.full(n, 9.0)
    for P in (U, W):
        for q in (np.floor(P[:, 0] / STEP), np.ceil(P[:, 0] / STEP)):
            i = (q - k0).astype(int)
            np.maximum.at(top, i, P[:, 1])
            np.minimum.at(low, i, P[:, 1])
    top.setflags(write=False), low.setflags(write=False)
    return (k0, n), top, low


def _dense(P):
    """More points along a line, so that no cell of the grid is missed."""
    n = np.maximum(1, np.ceil(np.linalg.norm(np.diff(P, axis=0), axis=1) / (STEP * .8)).astype(int))
    out = [P[:1]]
    for a, b, k in zip(P, P[1:], n):
        out.append(a + (b - a) * (np.arange(1, k + 1) / k)[:, None])
    return np.concatenate(out)


# --------------------------------------------------------------------------------------------- the deck pieces
@dataclass(frozen=True)
class Pan:
    """A piece of the upper deck under one car: its tracks' upper face from ``(d0, z0)`` to ``(d1, z1)``."""
    place: str
    d0: float
    z0: float
    d1: float
    z1: float

    @property
    def pitch(self) -> float:
        return math.degrees(math.atan2(self.z0 - self.z1, self.d1 - self.d0))

    def z(self, d) -> float:
        return self.z0 + (self.z1 - self.z0) * (d - self.d0) / (self.d1 - self.d0)


@dataclass(frozen=True)
class Load:
    """What ``arrange`` came to. ``stands`` = the cars in their places, 1 at the front above; ``pans`` = the pieces they stand on; ``floor`` = the lower deck;
    ``front`` / ``rear`` = as far as cars reach; ``top`` = the highest roof; ``left`` = the cars that find no place, out of ``asked``; ``words`` = why
    (worked out when somebody asks), () = all is well."""
    carrier: Carrier
    stands: tuple
    pans: tuple
    floor: tuple
    left: tuple = ()
    asked: tuple = ()
    in_order: bool = False

    @property
    def words(self) -> tuple:
        no = [q for q in self.left if hopeless(self.carrier, q)]
        rest, asked, out = [q for q in self.left if q not in no], tuple(q for q in self.asked if q not in no), []
        for q in dict.fromkeys(no):
            who = _finds((q,) * no.count(q))
            out.append(f"{who}: {q.width:.2f} m wide, {self.carrier.room:.2f} m between the posts" if q.width > self.carrier.room else
                       f"{who}: {q.height:.2f} m high on a deck of {self.carrier.frame:.2f} m; {self.carrier.top:.2f} m is allowed")
        return (*out, *((_why(self.carrier, asked, len(self.stands), tuple(rest), self.in_order),) if rest else ()))

    @property
    def upper(self) -> tuple:
        return tuple(s for s in self.stands if s.upper)

    @property
    def lower(self) -> tuple:
        return tuple(s for s in self.stands if not s.upper)

    @property
    def ok(self) -> bool:
        return not self.left

    @property
    def front(self) -> float:
        return min([0.0] + [s.ends()[0] for s in self.stands] + [p.d0 for p in self.pans])

    @property
    def rear(self) -> float:
        return max([self.carrier.length] + [s.ends()[1] for s in self.stands] + [p.d1 for p in self.pans])

    @property
    def top(self) -> float:
        return max([0.0] + [_top(s) for s in self.stands])


def _top(s: Stand) -> float:
    return s.z + float(outline(s.car, s.way, s.pitch)[1].max())


D0 = -5.0                                # the grid starts here
CELLS = round(28.0 / STEP)
PITCHES = (0.0, 3.0, -3.0, 6.0, -6.0, 9.0, -9.0, 12.0, -12.0, 15.0, -15.0)
KEEP = 10                                # ways of standing kept from one car to the next


def _cell(d) -> int:
    return round((d - D0) / STEP)


def on_floor(floor: tuple, car: Car, way: str, d: float) -> tuple | None:
    """(z, pitch) of a car on the lower deck with the middle of its axles at ``d``; None where its belly would touch."""
    X, Z = [p[0] for p in floor], [p[1] for p in floor]
    h, t = car.base / 2, 0.0
    for _ in range(4):
        a, b = d - h * math.cos(t), d + h * math.cos(t)
        za, zb = np.interp(a, X, Z), np.interp(b, X, Z)
        t = math.asin(max(-.5, min(.5, (za - zb) / car.base)))
    if a < X[0] or b > X[-1] - .05 or abs(math.degrees(t)) > STEEP:
        return None
    z, p = float(za + zb) / 2, math.degrees(t)
    (k0, _n), _top_, low = outline(car, way, round(p, 2))
    at = d + (k0 + np.arange(len(low))) * STEP
    in_ = (at > a + .1) & (at < b - .1)
    if (z + low[in_] - np.interp(at[in_], X, Z)).min() < .02:
        return None
    return z, round(p, 2)


def _lower(c: Carrier, floor, cars, ways, back: bool):
    """The cars of the lower deck one behind the other; ``back`` = the last one as far back as it goes. None = no room."""
    front, rear = c.ends
    out, at = [], max(.10, front)
    for k, (car, way) in enumerate(zip(cars, ways)):
        got = None
        lead = car.axle if way == "forwards" else car.length - car.axle - car.base
        d = at + lead + car.base / 2
        for _ in range(60):
            q = on_floor(floor, car, way, d)
            if q:
                s = Stand(car, "", round(d, 3), q[0], q[1], way)
                a, _b = s.ends()
                if a >= at - .001:
                    got = s
                    break
            d += .05
        if got is None or got.ends()[1] > rear + 1e-6 or _top(got) > c.top and not back:
            return None
        out.append(got)
        at = got.ends()[1] + BESIDE
    if back and out:
        s, spare = out[-1], rear - out[-1].ends()[1]
        while spare > .04:
            q = on_floor(floor, s.car, s.way, s.d + spare)
            if q and Stand(s.car, "", s.d + spare, q[0], q[1], s.way).ends()[1] <= rear + 1e-6:
                out[-1] = Stand(s.car, "", round(s.d + spare, 3), q[0], q[1], s.way)
                break
            spare -= .05
    return out if all(_top(s) <= c.top for s in out) else None


def _roofs(c: Carrier, floor, low, reserve=0.) -> np.ndarray:
    """What the upper deck must stay above, along the grid: the cab, the cars below with the distance to keep, else room to work under."""
    env = np.full(CELLS, -9.0)
    env[_cell(c.length):] = c.frame + .60                                  # (behind the deck too: nothing hangs down to the road)
    env[_cell(0):_cell(c.length) + 1] = c.frame + 1.05
    if c.cab:
        a, b, z = c.cab
        env[_cell(a) - 1:_cell(b) + 2] = z + ABOVE_CAB
        env[_cell(b) + 1:_cell(.05)] = c.frame + 1.05
    for s in low:
        (k0, n), top, _low = outline(s.car, s.way, s.pitch)
        i = _cell(s.d) + k0
        # Allow for the planner’s 100 mm roof slices across the slope of a raised rear floor where the extra room is available.
        np.maximum(env[i:i + n], top + s.z + OVER + (reserve if s.pitch else 0), out=env[i:i + n])
    return env


@lru_cache(2048)
def _shape(car: Car, way: str, pitch: float) -> tuple:
    """(first cell, upper line, lower line with the track under it, the track's half length) of a car on its own piece of deck."""
    (k0, n), top, low = outline(car, way, pitch)
    t = math.radians(pitch)
    half = (car.base / 2 + FOOT) * math.cos(t)
    d = (k0 + np.arange(n)) * STEP
    track = np.where(np.abs(d) <= half + STEP / 2, -d * math.tan(t) - PLATE / math.cos(t) - abs(math.tan(t)) * STEP / 2, 9.0)
    return k0, top, np.minimum(low, track), half


def _upper(c: Carrier, env, cars, calm: float) -> list | None:
    """The cars of the upper deck, from the front: for every angle and both ways round each as far forward as the one before lets it; the best line kept."""
    front, rear = c.ends
    first_cell, last_cell = math.ceil((front - D0) / STEP - 1e-6), math.floor((rear - D0) / STEP + 1e-6)
    lines, costs, start = [()], np.zeros(1), np.zeros(1, int)              # the stands so far, what they cost, where the last one begins
    over = under = None                                                    # … and its upper and lower line on the grid, a cell wider each way
    view = np.lib.stride_tricks.sliding_window_view
    for car in cars:
        got = []
        for pitch, way in itertools.product(PITCHES, ("forwards", "reversed")):
            k0, top, bot, _half = _shape(car, way, pitch)
            n = len(top)
            i0 = np.arange(max(first_cell, int(start.min())), last_cell - n + 2)
            if not len(i0):
                continue
            least = (view(env, n)[i0] - bot).max(1)
            most = c.top - .005 - float(top.max())
            fine = least <= most
            if not fine.any():
                continue
            i0, least = i0[fine], least[fine]
            for hi in ((False, True) if (most - least).max() > .06 else (False,)):
                z = np.full(len(i0), most) if hi else least
                if over is None:
                    q, good = np.zeros(1, int), np.ones(1, bool)
                else:
                    zz = z[None, :, None]
                    ok = ((zz + bot - view(over, n, axis=1)[:, i0]).min(2) >= BESIDE) | ((view(under, n, axis=1)[:, i0] - zz - top).min(2) >= BESIDE)
                    ok &= i0[None, :] > start[:, None]
                    q, good = ok.argmax(1), ok.any(1)
                if not good.any():
                    continue
                cost = costs + calm * abs(pitch) + (.08 if way != "forwards" else 0) + (.02 if hi else 0)
                full = np.where(good, cost + i0[q] * STEP, 1e9)
                k = int(full.argmin())
                i = int(i0[q[k]])
                got.append((full[k] + n * STEP, cost[k], k, Stand(car, "", round((i - k0) * STEP + D0, 3), round(float(z[q[k]]), 4), pitch, way, True), i, top, bot, float(z[q[k]])))
        if not got:
            return None
        got.sort(key=lambda g: g[0])
        got = got[:KEEP]
        lines, costs, start = [(*lines[g[2]], g[3]) for g in got], np.array([g[1] for g in got]), np.array([g[4] for g in got])
        over, under = np.full((len(got), CELLS), -99.0), np.full((len(got), CELLS), 99.0)
        for r, (*_a, i, top, bot, z) in enumerate(got):
            for off in (-1, 0, 1):
                w = slice(i + off, i + off + len(top))
                np.maximum(over[r, w], top + z, out=over[r, w])
                np.minimum(under[r, w], bot + z, out=under[r, w])
    return list(lines[0])


def _pan(s: Stand) -> Pan:
    a, b = s.at(-s.half - FOOT), s.at(s.half + FOOT)
    return Pan(s.place, round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4))


CALM = (.10, .035, .006)                  # metres of length a degree of tilt is worth: level first, tilted when it does not fit
LOW_WAYS = {0: ((),), 1: (("forwards",), ("reversed",)), 2: (("reversed", "forwards"), ("forwards", "forwards"), ("reversed", "reversed"), ("forwards", "reversed"))}


def low_ways(n) -> tuple:
    """Which way round the cars below may stand: on a long trailer all alike or in turns."""
    ab = ("forwards", "reversed")
    return LOW_WAYS.get(n) or (("forwards",) * n, tuple(ab[(k + 1) % 2] for k in range(n)), tuple(ab[k % 2] for k in range(n)))


def hopeless(c: Carrier, q: Car) -> bool:
    """Wider than the posts let it, or higher than may be even alone on the lower deck."""
    return q.width > c.room or q.height + min(z for _d, z in c.floor()) - .05 > c.top


@lru_cache(512)
def arrange(c: Carrier, cars: tuple, keep_order: bool = False) -> Load:
    """The best way ``cars`` stand on ``c``. ``keep_order``: the first of the list stands at the front above and so on – else the lowest go where the room
    is least. What does not fit is left on the ground, and ``words`` says so."""
    cars = tuple(cars)
    got = _fit(c, cars, keep_order)
    if got:
        return got
    out = [q for q in cars if hopeless(c, q)]                              # who stays behind: those with no hope at all …
    left = [q for q in cars if q not in out]
    got = _fit(c, tuple(left), keep_order)
    while left and not got:                                                # … then the one without whom the rest fits, else the highest
        high = sorted(dict.fromkeys(left), key=lambda q: (-q.height, -q.length))
        gone = high[0]
        for q in high if len(left) <= 4 else high[:1]:
            rest = list(left)
            rest.remove(q)
            got = _fit(c, tuple(rest), keep_order)
            if got:
                gone = q
                break
        left.remove(gone)
        out.append(gone)
    return replace(got, left=tuple(out), asked=cars, in_order=keep_order)


@lru_cache(512)
def _fit(c, cars, keep_order) -> Load | None:
    floor, n = c.floor(), len(cars)
    if not n:
        return Load(c, (), (), floor)
    if any(hopeless(c, q) for q in cars):
        return None
    lows = [n] if c.decks < 2 else [k for k in ((1, 0) if n == 1 else (1, 2, 0) if n < 4 else (n // 2, n // 2 - 1, n // 2 + 1)) if k <= n]
    orders = [cars]
    if not keep_order:
        by = sorted(cars, key=lambda q: (q.height, q.length))
        orders = list(dict.fromkeys([cars, tuple(by), tuple(by[::-1])]))
    floors = {}
    for low in lows:
        for order in orders:
            for ways in low_ways(low):
                for back in (True, False):
                    floors[low, order, ways, back] = _lower(c, floor, order[n - low:], ways, back) if low else []
    tries = {(k[1][:n - k[0]], tuple(v)): None for k, v in floors.items() if v is not None}
    bare = {high: _upper(c, _roofs(c, floor, ()), high, CALM[-1]) is not None if high else True for high in dict.fromkeys(h for h, _u in tries)}
    tries = [q for q in tries if bare[q[0]]]                               # (nothing below, and still no room up there: no need to look further)
    for calm in (CALM[-1], *CALM[:-1]):                                    # is there any way at all? then the calmest one of them
        found = [q for q in ((_try(c, floor, high, under, calm), high, under) for high, under in tries) if q[0]] if calm == CALM[-1] else found
        if not found:
            return None
        if calm != CALM[-1]:
            for _g, high, under in found:
                got = _try(c, floor, high, under, calm)
                if got:
                    return got
    return found[0][0]


def _try(c, floor, high, under, calm) -> Load | None:
    above = _upper(c, _roofs(c, floor, under, .015 if calm != CALM[-1] else 0.), high, calm) if high else []
    if above is None:
        return None
    stands = tuple(replace(s, place=str(k + 1)) for k, s in enumerate((*above, *under)))
    got = Load(c, stands, tuple(_pan(s) for s in stands[:len(above)]), floor)
    return None if not c.lifted and drives_up(got) else got


def _names(cars) -> str:
    """"two small cars and an estate car"."""
    out, labels = [], [q.label for q in cars]
    for name in dict.fromkeys(labels):
        n = labels.count(name)
        low = name[:1].lower() + name[1:] if name[1:2].islower() else name
        own = low.startswith(("your", "the "))
        out.append((low if own else f"{'an' if low[:1] in 'aeio' else 'a'} {low}") if n == 1 else f"{count(n)} of {low}s" if own else f"{count(n)} {low}s")
    return out[0] if len(out) == 1 else ", ".join(out[:-1]) + " and " + out[-1]


def _finds(cars) -> str:
    who = _names(cars)
    return f"{who[:1].upper()}{who[1:]} {'finds' if len(cars) == 1 else 'find'} no place"


_COUNT = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def count(n) -> str:
    return _COUNT[n] if n < len(_COUNT) else str(n)


@lru_cache(256)
def _why(c, cars, k, out, keep) -> str:
    """Why not all of them fit, in one sentence."""
    n = len(cars)
    who = _finds(out)
    if not c.lifted and (_fit(replace(c, lifted=True), cars, keep) or not k and arrange(replace(c, lifted=True), cars, keep).stands):
        return f"{who}: the ramps and the deck lie too steep for so low a nose while it is loaded"
    if keep and _fit(c, cars, False):
        return f"{who} in this order; in another one there is room for all {count(n)}"
    longer = _fit(replace(c, rear=c.ends[1] + 2.5), cars, keep) if n < 5 else None
    if longer:
        return f"{who}: with {_names(cars)} the load would reach {longer.rear - c.ends[1]:.2f} m further back than it may"
    for top in (.10, .20, .30, .40):
        if _fit(replace(c, top=c.top + top), cars, keep):
            return f"{who}: with {_names(cars)} it would be {c.top + top:.2f} m high; {c.top:.2f} m is allowed"
    return f"{who}: there is room for {count(k)} of these {count(n)}" if k else f"{who}: the deck is too short"


# --------------------------------------------------------------------------------------------- is it really clear
def swapped(s: Stand, car: Car) -> Stand:
    """Another car in the same place: its middle where the other's was."""
    t, m = math.radians(s.pitch), s.middle
    q = replace(s, car=car)
    k = m - q.middle
    return replace(q, d=s.d + k * math.cos(t), z=s.z - k * math.sin(t))


def _lines(s: Stand, grow=0) -> tuple:
    (k0, _n), top, low = outline(s.car, s.way, s.pitch)
    if s.upper:
        k0, top, low, _h = _shape(s.car, s.way, s.pitch)
    i, up, lo = _cell(s.d) + k0, top + s.z, low + s.z
    for _ in range(grow):
        up, lo, i = np.maximum.reduce([np.r_[up, -99, -99], np.r_[-99, up, -99], np.r_[-99, -99, up]]), np.minimum.reduce([np.r_[lo, 99, 99], np.r_[99, lo, 99], np.r_[99, 99, lo]]), i - 1
    return i, up, lo


def touching(c: Carrier, stands, room=.03) -> list:
    """What comes nearer than ``room`` to what: [(place, place or "cab" / "top" / "front" / "rear")]; [] = clear."""
    out, got = [], [_lines(s) for s in stands]
    front, rear = c.ends
    for k, (s, (i, up, lo)) in enumerate(zip(stands, got)):
        if _top(s) > c.top + .001:
            out.append((s.place, "top"))
        if s.ends()[0] < front - STEP / 2:
            out.append((s.place, "front"))
        if s.ends()[1] > rear + STEP / 2:
            out.append((s.place, "rear"))
        if c.cab and s.upper:
            a, b = max(i, _cell(c.cab[0])), min(i + len(up), _cell(c.cab[1]) + 1)
            if b > a and lo[a - i:b - i].min() < c.cab[2] + .01:
                out.append((s.place, "cab"))
        elif c.cab and s.ends()[0] < c.cab[1]:
            out.append((s.place, "cab"))
        for q, (j, vp, vo) in zip(stands[k + 1:], got[k + 1:]):
            a, b = max(i, j), min(i + len(up), j + len(vp))
            if b > a and (lo[a - i:b - i] - vp[a - j:b - j]).min() < room and (vo[a - j:b - j] - up[a - i:b - i]).min() < room:
                out.append((s.place, q.place))
    return out


@lru_cache(256)
def room_for(load: Load) -> tuple:
    """((longest, highest), …) that may stand in each place with the others as they are."""
    out = []
    for k, s in enumerate(load.stands):
        def fine(**kw):
            q = swapped(s, s.car.sized(**kw))
            return q.car.base <= s.car.base + 2 * FOOT - .2 and not touching(load.carrier, (*load.stands[:k], q, *load.stands[k + 1:]))
        best = []
        for name, now, most in (("length", s.car.length, 1.2), ("height", s.car.height, .8)):
            lo, hi = 0.0, most
            for _ in range(6):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if fine(**{name: now + mid}) else (lo, mid)
            best.append(math.floor((now + lo) * 100) / 100)
        out.append(tuple(best))
    return tuple(out)


# --------------------------------------------------------------------------------------------- what holds the upper deck
@dataclass(frozen=True)
class Rig:
    """The upper deck as a machine: its side beams from the hinge ``a`` in the front posts, held at ``b`` by the lifting arms that stand on ``foot``.
    The beams' line is where the tracks' upper face lies when every piece lies flat in them. ``flat`` = where each piece's middle lies then, metres back."""
    load: Load
    a: tuple
    pitch: float
    end: float                          # how far the beams reach
    b: tuple
    foot: tuple
    flat: tuple
    halves: tuple
    down: float                         # the beams' angle with the rear end down, for loading
    front: float                        # as far as the piece over the cab reaches, flat

    def z(self, d, pitch=None) -> float:
        return self.a[1] - (d - self.a[0]) * math.tan(math.radians(self.pitch if pitch is None else pitch))

    @property
    def last(self) -> float:
        """Where the upper deck ends while it is loaded: pulled out over the lower deck's rear end, so that the ramps lie flat."""
        return max([self.end, self.load.carrier.length - .10] + [f + h for f, h in zip(self.flat, self.halves)])

    def lip(self) -> tuple:
        """(d, z) of that end while the deck is down."""
        n, d = (self.last - self.a[0]) / math.cos(math.radians(self.pitch)), math.radians(self.down)
        return self.a[0] + n * math.cos(d), self.a[1] - n * math.sin(d)

    def moves(self) -> tuple:
        """For every piece (ahead, lift, tilt in degrees) from lying flat in the beams to how it stands on the road."""
        out = []
        for f, p in zip(self.flat, self.load.pans):
            m = (p.d0 + p.d1) / 2
            out.append((f - m, p.z(m) - self.z(f), p.pitch - self.pitch))
        return tuple(out)

    def pan(self, k, share=1.0, down=0.0) -> tuple:
        """(d, z, pitch) of the middle of a piece: ``share`` 0 = flat in the beams, 1 = as on the road; ``down`` 0 … 1 = the deck's rear end down."""
        ahead, lift, tilt = self.moves()[k]
        t = math.radians(-self.pitch)
        d, z = self.flat[k] - ahead * share, self.z(self.flat[k]) + lift * share
        q = self.pitch + (self.down - self.pitch) * down
        c, s = math.cos(math.radians(q) + t), math.sin(math.radians(q) + t)
        x, y = d - self.a[0], z - self.a[1]
        return self.a[0] + x * c + y * s, self.a[1] - x * s + y * c, q + tilt * share


POST = .30                               # the front posts stand this far behind the body's front


@lru_cache(256)
def rig(load: Load) -> Rig | None:
    c, pans = load.carrier, load.pans
    if not pans:
        return None
    L, floor = c.length, load.floor
    P = [(d, p.z(d)) for p in pans for d in np.linspace(p.d0, p.d1, 9) if d > -.2] or [(p.d0, p.z0) for p in pans]
    X, Z = np.array(P).T
    slope = float(np.polyfit(X, Z, 1)[0]) if np.ptp(X) > .5 else 0.0
    pitch = round(max(-6.0, min(7.0, math.degrees(math.atan(-slope)))), 2)
    a = (POST, round(float((Z + (X - POST) * math.tan(math.radians(pitch))).mean()), 4))
    if c.cab and pans[0].d0 < c.cab[1]:                                    # the piece over the cab stays above it when it lies flat in the beams
        a = (POST, max(a[1], round(c.cab[2] + .10, 4)))
    behind = max([d + r for d, r in c.wheels if d < L], default=.5 * L)
    bd = round(min(max(behind + .30, .66 * L), L - .75), 3)
    end = round(min(max(bd + .30, pans[-1].d1 + .04), L - .10), 3)          # no longer than its last piece: the car below at the rear stands free
    line = lambda d: a[1] - (d - a[0]) * math.tan(math.radians(pitch))        # noqa: E731
    foot = (round(min(bd + .10, L - .55), 3), round(float(np.interp(bd, [p[0] for p in floor], [p[1] for p in floor])) - .22, 3))
    halves = tuple((p.d1 - p.d0) / 2 for p in pans)
    flat, at = [], None
    for s, p in zip(load.upper, pans):                                     # lying flat no car reaches under the next one: the pieces slide apart
        lead = (s.car.axle if s.way == "forwards" else s.car.length - s.car.axle - s.car.base) + s.car.base / 2
        d = (p.d0 + p.d1) / 2
        d = d if at is None else max(d, at + .20 + lead)
        flat.append(round(d, 3))
        at = d + s.car.length - lead
    e = floor[-1]
    down = math.degrees(math.atan((a[1] - e[1] - .15) / (L - a[0])))       # (its cross tubes stay above the lower deck)
    r = Rig(load, a, pitch, end, (bd, round(line(bd), 4)), foot, tuple(flat), halves, round(down, 3), round(min(0.0, pans[0].d0), 3))
    for _ in range(12):                                                    # its end stays so high that the shortest ramp still lies half as steep
        down = min(down, math.degrees(math.atan((a[1] - RAMP[0] * math.sin(math.radians(down / 2))) / (r.last - a[0]))))
    return replace(r, down=round(down, 3))


def climbs(car: Car, bend: float) -> bool:
    """Whether a car gets over a bend of ``bend`` degrees with its nose and its tail clear of the ground."""
    k, n = math.tan(math.radians(bend)), car.length - car.axle - car.base
    return car.axle * k < car.under[0] - .015 and n * k < car.under[2] - .015


def drives_up(load: Load) -> tuple:
    """The places whose car cannot drive up: too low a nose for how steep the ramps and the deck lie while it is loaded."""
    r, (d, z), low = rig(load), load.floor[-1], tail_slope(load)
    ramp = math.degrees(math.atan2(z, ramp_foot(d, z, low) - d))
    below = above = max(ramp, abs(ramp - low))
    if r:
        d, z = r.lip()
        ramp = math.degrees(math.atan2(z, ramp_foot(d, z, r.down) - d))
        above = max(ramp, abs(r.down - ramp))
    return tuple(s.place for s in load.stands if not climbs(s.car, above if s.upper else below))


RAMP = (2.8, 6.6)                        # pieces that slide out of each other: as short and as long as they get
HIGH = (.32, .80)                        # the upper deck is lifted at least and at most so much while cars drive in below


@lru_cache(256)
def lifted_by(load: Load) -> float:
    """How far the upper deck is raised, its pieces flat in it, so that every car for the lower deck passes under it on its way in, over the wheels too."""
    r, floor, need = rig(load), load.floor, HIGH[0]
    for s in load.lower if r else ():
        for d in np.arange(s.d, load.carrier.length - s.half, .15):
            q = on_floor(floor, s.car, s.way, float(d))
            if q:
                (k0, _n), top, _low = outline(s.car, s.way, q[1])
                at = d + (k0 + np.arange(len(top))) * STEP
                in_ = (at > r.front - .1) & (at < r.last + .1)
                if in_.any():
                    need = max(need, float((q[0] + top[in_] + .10 - (r.z(at[in_]) - PLATE)).max()))
    return round(min(need, HIGH[1]), 3)


ENTER = {"forwards": ("forwards",), "reversed": ("backwards",)}


def ramp_foot(d, z, beyond=0.0) -> float:
    """Where a ramp that begins at ``(d, z)`` meets the road: drawn out until it lies half as steep as the deck ``beyond`` it (degrees), so that a low
    nose has the same small bend at both of its ends."""
    n = min(RAMP[1], max(RAMP[0], z / math.sin(math.radians(max(beyond / 2, 1.0)))))
    return d + math.sqrt(max(.2, n ** 2 - z ** 2))


def tail_slope(load: Load) -> float:
    """How steep the lower deck's rear end lies (degrees)."""
    (d0, z0), (d1, z1) = load.floor[-2:]
    return math.degrees(math.atan2(z0 - z1, max(d1 - d0, .01)))


def places(load: Load, x0: float = 0.0, name: str = "Car transporter", weight: float = 2600.0):
    """The same as ``core/park_slots`` says it: a ``Site`` in the vehicle's own frame (x ahead, z = 0 the road); ``x0`` = x of the body's front."""
    from .. import park_slots as P
    c, r, floor = load.carrier, rig(load), load.floor
    L, out = c.length, {"ramps": "out"}
    fits_, box = room_for(load), lambda a, b, w: ((x0 - b, -w), (x0 - a, -w), (x0 - a, w), (x0 - b, w))
    ramps = P.Deck("ramps", {"road": P.At(ahead=RAMP[1]), "out": P.At()}, (x0 - L, 0, floor[-1][1]), 0.0, seconds=8)
    decks, slots, need = [], [], out
    lanes = [P.Lane("ramps", [(x0 - ramp_foot(*floor[-1], tail_slope(load)), 0, 0), (x0 - L, 0, floor[-1][1])], 2.26, needs=out)]
    blocks = [P.Block(f"lower deck {k + 1}", box(a[0], b[0], 1.12), min(a[1], b[1]) - .08, min(a[1], b[1]) - .005) for k, (a, b) in enumerate(zip(floor, floor[1:])) if b[0] - a[0] > .05]
    if c.cab:
        blocks.append(P.Block("cab", box(c.cab[0], c.cab[1], 1.2), .4, c.cab[2]))
    if r:                                                                  # written down level at the height of its hinge; every state tilts it
        level = r.a[1]
        along = lambda d: r.a[0] + (d - r.a[0]) / math.cos(math.radians(r.pitch))        # noqa: E731
        lies = {f"piece {k + 1}": "load" for k in range(len(load.pans))}
        need, up = {**lies, "upper deck": "high"}, {**lies, "upper deck": "load", "ramps": "up"}
        e, d = along(r.last), math.radians(r.down)
        lip = r.lip()
        ramps = P.Deck("ramps", {**ramps.states, "up": P.At(ahead=L - lip[0])}, ramps.hinge, 0.0, seconds=8)
        for k, (s, p, f, h, m) in enumerate(zip(load.upper, load.pans, r.flat, r.halves, r.moves())):
            i, f, t = f"piece {k + 1}", along(f), math.radians(r.pitch)
            ahead, lift = m[0] * math.cos(t) + m[1] * math.sin(t), m[1] * math.cos(t) - m[0] * math.sin(t)
            # (tilted first, still apart, then drawn together: two pieces that turn beside each other would touch)
            decks.append(P.Deck(i, {"road": P.At(lift, math.radians(m[2]), ahead), "tilted": P.At(lift, math.radians(m[2])), "load": P.At()}, (x0 - f, 0, level), 0.0, seconds=6, weight=max(weight, s.car.weight), on="upper deck"))
            blocks.append(P.Block(f"{i}, its tracks", box(f - h, f + h, 1.1), level - .06, level - .005, on=i))
            slots.append(P.Slot(s.place, (x0 - f - s.middle, 0, level), 0.0, fits_[k][0], c.room, fits_[k][1], max(weight, s.car.weight), enter=ENTER[s.way], lane="upper deck", on=i, needs=up, title=f"Place {s.place}, upper deck"))
        decks.append(P.Deck("upper deck", {"road": P.At(tilt=math.radians(r.pitch)), "load": P.At(tilt=d), "high": P.At(lifted_by(load), math.radians(r.pitch))}, (x0 - r.a[0], 0, level), 0.0, seconds=25))
        lanes += [P.Lane("ramps to the upper deck", [(x0 - ramp_foot(*lip, r.down), 0, 0), (x0 - lip[0], 0, lip[1])], 2.26, needs=up),
                  P.Lane("upper deck", [(x0 - e, 0, level), (x0 - along(min(r.front, load.front)), 0, level)], 2.26, on="upper deck", needs=up)]
        blocks += [P.post(f"front post {s}", x0 - r.a[0], y, .12, 3.3, .8) for s, y in (("left", 1.235), ("right", -1.235))]
    lanes.append(P.Lane("lower deck", [(x0 - d, 0, z) for d, z in floor[::-1]], 2.26, needs=need))
    for s, (n, h) in zip(load.lower, fits_[len(load.pans):]):
        d, z = s.at(s.middle)
        slots.append(P.Slot(s.place, (x0 - d, 0, z), 0.0, n, c.room, h, max(weight, s.car.weight), math.radians(s.pitch), enter=ENTER[s.way], lane="lower deck", needs=need, title=f"Place {s.place}, lower deck"))
    return P.Site(name, tuple(slots), tuple(lanes), (*decks, ramps), tuple(blocks), weight=c.weight or None)


def vehicle(car: Car, name: str, at=None):
    """The car as the planner knows vehicles."""
    from .. import drive_car as D, park_slots as P
    q = D.PRESETS["car"][1]
    a, b = q.chassis.axles
    spec = replace(q, title=car.label, chassis=replace(q.chassis, axles=(replace(a, r=car.tyre), replace(b, x=-car.base, r=car.tyre))), front=car.axle, rear=car.length - car.axle - car.base, width=car.width)
    top = max(z for _u, z in car.line)
    glass = min(1.12, float(np.interp((car.axle + .43) / car.length, *np.array(car.line).T)) - .03)        # its mirrors: no higher than its own outline there
    return P.Vehicle(name, D.Wheeled(spec, "car"), at, car.height, car.weight, car.under[1], car.under[0], car.under[2], (-.55, .12, glass - .24, glass), tuple((u, z / top) for u, z in car.line), car.label)
