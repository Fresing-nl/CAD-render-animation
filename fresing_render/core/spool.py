"""Spooling: a rope on a winch drum, a cable on a carousel, layer by layer, without Blender (task 0080).

**The spool frame.** The origin lies on the spool's axis and local **z is the axis**. A point of the rope's middle line
is ``(r cos phi, r sin phi, a)``: ``r`` its distance from the axis, ``phi`` its angle round it and ``a`` its place along
it. Metres and radians, NumPy only.

**The wound path.** The rope on a full spool is one path from its anchor (``L = 0``, the innermost turn) to its outer
end (``L = total``), laid layer by layer. The path is a list of **pieces**; in each piece ``phi``, ``a`` and ``r`` are
linear in one number ``u`` that runs from 0 to 1 (a helix, an Archimedean spiral, a climb), and ``L`` is the true
length along it (Gauss-Legendre; inside a piece whose radius changes, ``u`` is found from ``L`` by Newton), so ``L`` is
the rope's length to within 1e-9. On a helix ``phi`` is exactly linear in ``L``; pieces whose radius changes are cut
so small (the radius changes by at most 0.25 % in one) that ``phi`` is linear in ``L`` there to about 1e-5 rad (a
layer riding over the turns below, task 0409: pieces of at most ``RIDE_STEP`` (15°) of turn, ``phi`` linear in ``L``
to about 1e-4 rad – 0.02 mm at the leave point of a 0.2 m drum).
``hand`` (+1 / -1): ``phi`` grows (+1) or shrinks (-1) as ``L`` grows – the whole rope is wound the same way round;
the place along the axis goes back and forth.

*Drum* (``kind="DRUM"``): layer k has its rope's middle at ``r1 + k * d * cos 30°`` where it lies in the valleys
between the turns below it, and **rides over them** where it crosses one (task 0409, ``_Ride``: up to a whole d above
the layer below; ``ride_radius``). Before task 0409 (``Spool.ride`` False) every layer kept the valley radius. The rope's middle runs from ``a_lo + d/2`` to ``a_hi - d/2``: a layer is one helix piece with
``(a_hi - a_lo - d) / pitch`` turns (a real number: the layer fills from flange to flange). Layer 0 starts at the
``start`` side (+1: at ``a_lo``), the next layer runs back. Between two layers a **climb** at the flange: ``a``
stays, ``r`` rises from one layer to the next over ``climb`` of turn (default 90°), in small pieces (``SHARE``).
Layers are laid while their radius is at most ``r_max`` (and at most ``layers`` of them).

*Lebus* (``groove="LEBUS"``): in a layer the rope runs parallel to the flanges (``a`` stays) and moves over by half a
pitch in two **crossover** zones per turn, each ``crossover`` wide (default 35°), the first starting at the drum angle
``crossover_at``, the second half a turn later. The zones are fixed on the drum, so every layer crosses over in the
same places. Pieces: parallel, crossover, parallel, crossover …; the layer ends where it has moved over by the width.
Since task 0409 each layer **nests half a pitch** over the one below (in the valleys of the parallel runs, riding over
one turn in each crossover zone) and the climb at the flange moves the rope over into the first valley; a layer then
runs until its rope reaches the other flange (every other layer is half a pitch shorter).

*Carousel* (``kind="CAROUSEL"``): flat layers, layer k with its rope's middle at ``a = a_bot + d/2 + k * d``; in a
layer an Archimedean spiral from ``r_in + d/2`` to ``r_out - d/2`` (layer 0 from the inside out when ``start`` is +1)
or back, the radius changing by ``d`` per turn. Spiral pieces are at most ``min(10°, SPIRAL_SHARE * pi * r / d)`` of
turn each, so that the turn per metre is right to 0.1 % everywhere. The climb to the next layer takes the first
``climb`` of the next layer's turn (``a`` rises by ``d``; task 0489: it rises steeply first and leaves the wall as it
rises, to keep clear of the last turn of the layer below, which comes to meet it – ``_carousel_rise``; by its end it
is where the spiral would be), so that every layer covers exactly the ring between the rope's innermost and outermost
middle: a stack of k layers then holds the volume of a ring of that width and ``k * d`` high (``ring_volume``).

A climb piece belongs to the layer it climbs **from** (``Path.layer``). ``layer_start(path, k)`` is where the climb
into layer k begins (the end of layer k - 1's own pieces).

**Paying out.** With ``W0`` metres wound at the start and ``p`` metres paid out, the rope on the spool is the path from
0 to ``W0 - p``; its end there is the **leave point**. The spool turns by

    theta(p) = (psi(p) - psi(0)) - (phi(W0 - p) - phi(W0))

about +z (``angle_table``, ``exact_angle``): ``psi`` is the world angle at which the rope leaves the spool (0 when the
place the rope goes to does not move round the axis, see ``tangency``). Between two neighbouring ``breaks`` (the
payouts where a piece of the path begins or ends) ``phi(W0 - p)`` is linear (exactly on a helix, to about 1e-5 rad on
the other pieces), so a table with a key at every break is right for a fixed ``psi``.

**Drawing** (``polyline``): points so that the straight lines between them stay within ``sag`` of the true path, and so
that the straight distance between two neighbours equals their difference in ``L`` (to 1e-9): a curve trimmed by its
length then ends exactly at the leave point. Every second point lies on the path; the points between are moved out a
little (about ``r * step^2 / 12``), onto the circle of points that lie the right distances from both neighbours.

**The stack** (``stack``): only the top layers are drawn as rope, the full layers below as one solid (a drum: a
sleeve with the outer radius of the top full layer; a carousel: a ring as high as the full layers). Since task 0174
the app draws every layer as rope: the layer being paid out (``drawn_from`` … the leave point, trimmed at every frame)
and each full layer below it as a static stretch of the same path (``layer_spans``), shown while the leave point lies
above it (``shown_layers``). ``layer_switches`` is where each full layer's stretch comes and goes; the two use the same
comparison, so the drawn stretches always meet. ``turn_gaps`` measures how close the rope's middle comes to itself a
turn away (neighbouring turns touch, they do not overlap).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import units_text as ut

COS30 = math.cos(math.radians(30.0))
SPIRAL_MAX = math.radians(10.0)     # rad: a carousel spiral piece turns at most this much …
SPIRAL_SHARE = 0.0025               # … and at most SPIRAL_SHARE * pi * r / d (the radius changes by 0.125 %)
SHARE = 0.0025                      # a drum's climb: pieces in which the radius changes by at most this share
_GAUSS = np.polynomial.legendre.leggauss(20)    # nodes and weights for a piece's length
_GAUSS8 = np.polynomial.legendre.leggauss(8)
_TINY = 1e-12                       # m / rad: shorter than this is nothing

DRUM, CAROUSEL = "DRUM", "CAROUSEL"
SPIRAL, LEBUS = "SPIRAL", "LEBUS"
# the kinds of pieces (Path.kind)
HELIX = "HELIX"             # a drum layer in a spiral groove
PARALLEL = "PARALLEL"       # Lebus: the rope runs square to the axis
CROSSOVER = "CROSSOVER"     # Lebus: the rope moves over by half a pitch
CLIMB = "CLIMB"             # from one layer to the next
FLAT = "FLAT"               # a carousel layer's spiral


@dataclass
class Spool:
    """The numbers of one spool, metres and radians. A drum uses ``r1, a_lo, a_hi, pitch, r_max, groove, crossover,
    crossover_at``; a carousel ``r_in, r_out, a_bot, a_top``; both ``d, start, hand, climb, layers``."""
    kind: str                       # DRUM | CAROUSEL
    d: float                        # the rope's (cable's) diameter
    # drum
    r1: float = 0.0                 # the rope's middle in layer 0 (barrel radius + d/2)
    a_lo: float = 0.0               # the inner faces of the two flanges along the axis
    a_hi: float = 0.0
    pitch: float | None = None      # the groove's pitch (None: d)
    r_max: float = math.inf         # layers while the rope's middle is at most this far out
    groove: str = SPIRAL            # SPIRAL | LEBUS
    crossover: float = math.radians(35.0)   # Lebus: the width of a crossover zone (turn)
    crossover_at: float = 0.0       # Lebus: the drum angle where the first crossover zone starts
    # carousel
    r_in: float = 0.0               # the coil's inside (the core) and outside (the rim) radius
    r_out: float = 0.0
    a_bot: float = 0.0              # the turntable's top: the bottom of layer 0
    a_top: float = math.inf         # the coil may not be higher than this
    # both
    start: int = 1                  # drum +1: layer 0 from a_lo; carousel +1: layer 0 from the inside out
    hand: int = 1                   # +1: phi grows with L (the rope is wound about +z)
    climb: float = math.pi / 2      # turn taken to climb from one layer to the next
    layers: int | None = None       # at most this many layers (None: as many as r_max / a_top allow)
    ride: bool = True               # drum: each layer rides over the turns below it (task 0409); False: every layer
    #                                 at its valley radius r1 + k * d * cos 30° and a Lebus layer not nested (before)


@dataclass
class Path:
    """The wound path, one row per piece: phi, a and r are linear in u (0 … 1), L is the length along it."""
    L0: np.ndarray
    L1: np.ndarray
    phi0: np.ndarray
    phi1: np.ndarray
    a0: np.ndarray
    a1: np.ndarray
    r0: np.ndarray
    r1: np.ndarray
    layer: np.ndarray       # int: the layer the piece belongs to (a climb: the layer it climbs from)
    kind: np.ndarray        # str: HELIX, PARALLEL, CROSSOVER, CLIMB, FLAT
    total: float            # the whole length: a full spool
    spool: Spool
    c: np.ndarray | None = None       # drum that rides (task 0409): per layer, a = c[k] + going[k] * hand * lattice(phi)
    going: np.ndarray | None = None   # … +1 / -1: the way each layer runs along the axis
    ride: object | None = None        # … the _Ride that wound it (its layers' radius tables, task 0489)

    @property
    def layer_count(self) -> int:
        return int(self.layer.max()) + 1


# ---------------------------------------------------------------------------------------------------------
# building the path
# ---------------------------------------------------------------------------------------------------------

def _check(spool: Spool) -> None:
    def bad(text):
        raise ValueError(text)
    if spool.kind not in (DRUM, CAROUSEL):
        bad(f"A spool is a drum or a carousel, not '{spool.kind}'.")
    numbers = [spool.d, spool.climb]
    if not all(math.isfinite(x) for x in numbers) or spool.d <= 0.0:
        bad("The rope's diameter must be a number above 0.")
    if spool.climb < 0.0:
        bad("The turn to climb to the next layer cannot be less than nothing.")
    if spool.hand not in (1, -1) or spool.start not in (1, -1):
        bad("Hand and start are +1 or -1.")
    if spool.layers is not None and spool.layers < 1:
        bad("A spool needs at least one layer.")
    if spool.kind == DRUM:
        pitch = spool.d if spool.pitch is None else spool.pitch
        if not math.isfinite(pitch) or pitch <= 0.0:
            bad("The groove's pitch must be a number above 0.")
        if spool.a_hi - spool.a_lo - spool.d <= _TINY:
            bad("The drum is narrower between its flanges than one rope.")
        # task 0489 (0486 F3, F7): numbers that would wind turns into each other or through the drum
        if pitch < spool.d * (1.0 - 1e-9):
            bad(f"The groove's pitch ({ut.mm(pitch, 1)}) is smaller than the rope ({ut.mm(spool.d, 1)}): "
                "the turns would lie inside each other. Make the pitch at least the rope's diameter.")
        if pitch > spool.a_hi - spool.a_lo + _TINY:
            bad(f"The groove's pitch ({ut.mm(pitch, 1)}) is wider than the drum between its flanges "
                f"({ut.mm(spool.a_hi - spool.a_lo, 1)}): not one whole turn fits.")
        if spool.r1 <= 0.0:
            bad("The rope's first layer must lie outside the axis.")
        if spool.r1 < spool.d / 2.0 * (1.0 - 1e-9):
            bad(f"The rope's first layer lies {ut.mm(spool.r1, 1)} from the axis, less than half the rope "
                f"({ut.mm(spool.d / 2.0, 1)}): the rope would run through the axis. The first layer's radius is the "
                "drum's barrel radius plus half the rope.")
        if spool.r1 > spool.r_max:
            bad("The drum's first layer already lies beyond the largest radius allowed.")
        if spool.layers is None and not math.isfinite(spool.r_max):
            bad("A drum needs a largest radius or a number of layers.")
        if spool.groove not in (SPIRAL, LEBUS):
            bad(f"A drum's groove is spiral or Lebus, not '{spool.groove}'.")
        if spool.groove == LEBUS and not (0.0 < spool.crossover < math.pi):
            bad("A Lebus crossover zone is more than 0° and less than 180° wide.")
    else:
        if spool.r_out - spool.r_in - spool.d <= _TINY or spool.r_in < 0.0:
            bad("The carousel's coil is narrower than one cable.")
        if spool.a_top - spool.a_bot < spool.d - _TINY:
            bad("The carousel has no room for one layer.")
        if spool.layers is None and not math.isfinite(spool.a_top):
            bad("A carousel needs a top or a number of layers.")


def _drum_layers(spool: Spool) -> int:
    step = spool.d * COS30
    n = int(math.floor((spool.r_max - spool.r1) / step + 1e-9)) + 1 if math.isfinite(spool.r_max) else 10**9
    if spool.layers is not None:
        n = min(n, spool.layers)
    return n


def _carousel_layers(spool: Spool) -> int:
    n = int(math.floor((spool.a_top - spool.a_bot) / spool.d + 1e-9)) if math.isfinite(spool.a_top) else 10**9
    if spool.layers is not None:
        n = min(n, spool.layers)
    return n


class _Pieces:
    """Collects pieces one after another; phi is carried on (a piece is given by its turn)."""

    def __init__(self):
        self.rows = []          # (dphi, a0, a1, r0, r1, layer, kind)

    def add(self, dphi, a0, a1, r0, r1, layer, kind):
        if abs(dphi) < _TINY and abs(a1 - a0) < _TINY and abs(r1 - r0) < _TINY:
            return
        self.rows.append((dphi, a0, a1, r0, r1, layer, kind))

    def path(self, spool: Spool) -> Path:
        dphi, a0, a1, r0, r1, layer, kind = (np.array(c) for c in zip(*self.rows))
        phi1 = np.cumsum(dphi.astype(np.float64))
        phi0 = np.concatenate([[0.0], phi1[:-1]])
        length = _length(dphi, a1 - a0, r0, r1)
        L1 = np.cumsum(length)
        L0 = np.concatenate([[0.0], L1[:-1]])
        return Path(L0=L0, L1=L1, phi0=phi0, phi1=phi1, a0=a0.astype(np.float64), a1=a1.astype(np.float64),
                    r0=r0.astype(np.float64), r1=r1.astype(np.float64), layer=layer.astype(np.int64),
                    kind=kind.astype(str), total=float(L1[-1]), spool=spool)


def _length(dphi, da, r0, r1):
    """The true length of curves whose phi, a and r are linear in one parameter (Gauss-Legendre, 20 nodes)."""
    x, w = _GAUSS
    u = 0.5 * (x + 1.0)
    r = r0[:, None] + (r1 - r0)[:, None] * u[None, :]
    speed = np.sqrt((r * dphi[:, None]) ** 2 + ((r1 - r0) ** 2 + da ** 2)[:, None])
    return 0.5 * (speed * w[None, :]).sum(axis=1)


def _wind_drum(spool: Spool) -> _Pieces:
    """The drum as before task 0409 (``ride`` False): every layer at r1 + k * d * cos 30°."""
    pitch = spool.d if spool.pitch is None else spool.pitch
    lo, hi = spool.a_lo + spool.d / 2.0, spool.a_hi - spool.d / 2.0
    travel = hi - lo
    pieces = _Pieces()
    phi = 0.0
    n = _drum_layers(spool)
    for k in range(n):
        r = spool.r1 + k * spool.d * COS30
        going = spool.start if k % 2 == 0 else -spool.start
        a_from, a_to = (lo, hi) if going > 0 else (hi, lo)
        if spool.groove == LEBUS:
            phi = _lebus_layer(pieces, spool, phi, a_from, going, travel, pitch, r, k)
        else:
            dphi = spool.hand * 2.0 * math.pi * travel / pitch
            pieces.add(dphi, a_from, a_to, r, r, k, HELIX)
            phi += dphi
        if k < n - 1:
            r_next = spool.r1 + (k + 1) * spool.d * COS30
            parts = max(1, int(math.ceil((r_next - r) / (SHARE * r))))
            for j in range(parts):
                dphi = spool.hand * spool.climb / parts
                pieces.add(dphi, a_to, a_to, r + (r_next - r) * j / parts, r + (r_next - r) * (j + 1) / parts, k, CLIMB)
                phi += dphi
    return pieces


def _lebus_layer(pieces: _Pieces, spool: Spool, phi: float, a: float, going: int, travel: float,
                 pitch: float, r: float, k: int) -> float:
    """One Lebus layer from the drum angle phi: parallel runs and crossovers in the zones fixed on the drum (two per
    turn, half a turn apart), until the rope has moved over by ``travel``. Gives the angle where the layer ends."""
    w, hand = spool.crossover, spool.hand
    rate = 0.5 * pitch / w              # m along the axis per rad of turn in a crossover
    left = travel
    for _ in range(100000):
        if left <= _TINY:
            break
        x = (phi - spool.crossover_at) % math.pi       # where we are in the zone pattern (period half a turn)
        if hand > 0:
            inside = x < w - _TINY
            step = (w - x) if inside else (math.pi - x)
        else:
            inside = _TINY < x <= w + _TINY
            step = x if inside else ((x - w) if x > w else (math.pi - w + x))
        if step <= _TINY:               # standing on a zone's edge: take the next stretch
            step = (math.pi - w) if inside else w
            inside = not inside
        if inside:
            move = rate * step
            if move >= left:
                step, move = left / rate, left
            pieces.add(hand * step, a, a + going * move, r, r, k, CROSSOVER)
            a += going * move
            left -= move
        else:
            pieces.add(hand * step, a, a, r, r, k, PARALLEL)
        phi += hand * step
    return phi


# ---------------------------------------------------------------------------------------------------------
# a drum whose layers ride over the turns below them (task 0409)
# ---------------------------------------------------------------------------------------------------------

RIDE_STEP = math.radians(15.0)      # rad: where a layer's radius changes, a piece turns at most this much …
RIDE_SHARE = 0.01                   # … and its radius changes by at most this share (phi linear in L to ~1e-4 rad)
RIDE_LEAST = math.radians(1.0)      # … but no piece is cut shorter than this for it
RIDE_SAG = 0.005                    # … and its middle lies within this share of d of the straight between its ends
CORNER = 2.0                        # degrees: the drawing keeps a point where the path turns more than this at once
# task 0489 (0486 F1, F2): a layer keeps the true distance d from the layer below at every angle, and has no corners
BLEND = 0.25                         # Lebus: the share of a crossover zone at each end over which the move along the
#                                     axis starts and stops evenly (the rate grows from 0 – no corner at the zone's edge)
BRIDGE = 6.0                        # rope diameters: a layer bridges every hollow of the layer below tighter than this
#                                     (a stiff rope does not follow it down: it only ever lies further out)
GRID = 32                           # a layer's radius is worked out at points this many to a rope diameter of turn …
KINK = math.radians(1.0)            # … and drawn by pieces that meet at most at this angle (climbs left out) …
KINK_LEAST = 1.0 / 16.0             # … but none cut shorter than this share of d for it
FIX_LEAST = RIDE_STEP / 4.0         # rad: only pieces turning at least this much are made as long as their curve


def ride_height(x, d: float, pitch: float):
    """How far a rope's middle lies above the middles of the turns below it when it lies ``x`` (0 … pitch / 2) along
    the axis from the nearest of them: d * sqrt(1 - (x / pitch)^2) – a full diameter where it crosses over a turn
    (x = 0), d * cos 30° in the valley between two (x = pitch / 2). (Two round ropes touching: sqrt(d^2 - x^2) when the
    pitch is d; scaled by the pitch, so a valley is d * cos 30° for any pitch, as the layers were before task 0409.)"""
    x = np.minimum(np.abs(np.asarray(x, dtype=np.float64)), 0.5 * pitch)
    return d * np.sqrt(1.0 - (x / pitch) ** 2)


class _Ride:
    """The wound path of a drum whose layers ride over the turns below them (task 0409).

    **The lattice.** Along a layer the rope's place along the axis is ``a = c[k] + going[k] * hand * lattice(phi)``:
    ``lattice`` grows by one pitch per turn of the drum – evenly in a spiral groove (pitch * phi / 2 pi), only in the
    crossover zones on a Lebus drum (half a pitch in each, nothing between). The turns of layer k at a drum angle are
    then ``c[k] + going[k] * hand * lattice(phi) + n * pitch`` (n whole) – also where layer k itself is not (its
    pattern carried on), so a layer above knows where the turns below it lie at every angle.

    **The height.** Layer k + 1 lies ``x`` along the axis from the nearest turn of layer k (``x`` = the distance of
    ``a[k+1] - a[k]`` to a whole number of pitches) and ``ride_height(x)`` above it: every layer's radius depends only
    on the drum angle, ``R(k, phi) = r1 + sum over j = 1 … k of ride_height(x_j(phi))``. Two layers laid the opposite
    ways meet twice a turn: there the upper one rides over a turn below (a full diameter up), between it lies in the
    valley (d * cos 30°, the old constant step).

    **Lebus.** Each layer nests half a pitch over the one below: in a parallel zone it lies in the valleys (x = pitch /
    2), over a crossover zone – where both move half a pitch, the opposite ways – it rides over one turn (x = 0 in the
    zone's middle). At the flange the rope climbs (``climb`` of turn) and moves over half a pitch into the first valley
    of the layer below (the flange's corner counts as a valley), as on a Lebus drum. A layer then runs until its rope
    reaches the other flange. A spiral groove keeps its layers as before (flange to flange, the climb straight up).

    The radius is worked out at the ends of the pieces and where any x reaches 0 or pitch / 2 (the crests and the
    valleys), and linear between, the pieces cut at most ``RIDE_STEP`` of turn and ``RIDE_SHARE`` change of radius where
    it changes (a climb: at most a ``SHARE`` change of radius in one piece, as before). A climb blends the radius of the layer below into the one above, the place along the axis
    straight from where the layer ended to where the next begins.

    **Task 0489 (0486 F1, F2).** The height over the turn below at the *same* drum angle is not enough: where the layer
    below rises steeply (every Lebus layer crests in the same zones, so the ramps add up) the rope a degree on came to
    0.95 d of it. A layer's radius is now worked out on a grid of drum angles (``GRID`` points to a rope diameter of
    turn, half a turn – the pattern repeats every half turn): at each angle the smallest radius that keeps the true
    3D distance d from the two nearest turns of the layer below at every angle a rope diameter round (``_table``), at
    least the height over the turn at the same angle; then the hollows tighter than ``BRIDGE`` d are bridged (a
    closing: the radius only grows). A Lebus crossover starts and ends its move along the axis evenly (``BLEND``), so
    neither the move nor the ramps start with a corner; the pieces are cut until two of them meet at no more than
    ``KINK`` (``_refine``). A layer then lies at least d from the one below at every angle and has no corner but at the
    flanges (the climb, task 0409's known point 3, unchanged)."""

    def __init__(self, spool: Spool):
        self.s = spool
        self.d = spool.d
        self.p = spool.d if spool.pitch is None else spool.pitch
        self.hand = spool.hand
        self.lebus = spool.groove == LEBUS
        self.lo, self.hi = spool.a_lo + spool.d / 2.0, spool.a_hi - spool.d / 2.0
        self.c: list[float] = []
        self.going: list[int] = []
        w = spool.crossover
        self.b = BLEND * w if self.lebus else 0.0             # the zone's eased ends (rad of turn)
        self.rate = 0.5 * self.p / (w - self.b) if self.lebus else 0.0     # m / rad in the zone's straight middle
        self._tabs: dict = {}                                 # per layer: its radius on the grid (task 0489)

    # -- the lattice ---------------------------------------------------------------------------------------

    def lattice(self, phi):
        """Metres along the axis the turns of a layer laid with ``going * hand = +1`` have moved at drum angle phi:
        one pitch per turn (see the class)."""
        phi = np.asarray(phi, dtype=np.float64)
        if not self.lebus:
            return self.p * phi / (2.0 * math.pi)
        w, b, rho = self.s.crossover, self.b, self.rate
        x = phi - self.s.crossover_at
        whole = np.floor(x / math.pi)
        t = np.minimum(x - whole * math.pi, w)                # how far into this half turn's zone
        if b <= 0.0:
            m = rho * t
        else:                                                 # the rate grows evenly from 0, stays, falls to 0
            m = np.where(t < b, rho * t * t / (2.0 * b),
                         np.where(t <= w - b, rho * (t - 0.5 * b), 0.5 * self.p - rho * (w - t) ** 2 / (2.0 * b)))
        return 0.5 * self.p * whole + m

    def lattice_to(self, v: float, phi: float, way: int) -> float:
        """The drum angle where ``lattice`` reaches v first, going from phi the way ``way`` (+1: phi grows; the
        lattice grows with phi). Lebus only (a spiral groove: straight)."""
        half = 0.5 * self.p
        if not self.lebus:
            return phi + (v - float(self.lattice(phi))) * 2.0 * math.pi / self.p
        w, b, rho = self.s.crossover, self.b, self.rate
        whole = math.floor(v / half + 1e-12)
        rem = v - whole * half
        if rem <= 1e-12 * max(half, 1.0):                    # on a plateau (a parallel run): its near end
            if way > 0:
                return self.s.crossover_at + (whole - 1) * math.pi + w
            return self.s.crossover_at + whole * math.pi
        if b <= 0.0:
            t = rem / rho
        elif rem <= 0.5 * rho * b:
            t = math.sqrt(2.0 * b * rem / rho)
        elif rem <= half - 0.5 * rho * b:
            t = rem / rho + 0.5 * b
        else:
            t = w - math.sqrt(max(2.0 * b * (half - rem) / rho, 0.0))
        return self.s.crossover_at + whole * math.pi + min(max(t, 0.0), w)

    def edges(self, phi0: float, phi1: float) -> np.ndarray:
        """The Lebus zone edges strictly between two drum angles (none in a spiral groove)."""
        if not self.lebus:
            return np.zeros(0)
        lo, hi = min(phi0, phi1), max(phi0, phi1)
        base = self.s.crossover_at
        n0 = math.floor((lo - base) / math.pi) - 1
        n1 = math.ceil((hi - base) / math.pi) + 1
        n = np.arange(n0, n1 + 1, dtype=np.float64)
        # (not where the eased ends meet the straight middle: the move's rate runs on evenly there, no cut needed)
        e = np.concatenate([base + n * math.pi, base + n * math.pi + self.s.crossover])
        return np.sort(e[(e > lo + _TINY) & (e < hi - _TINY)])

    # -- heights -----------------------------------------------------------------------------------------

    def offsets(self, j: int, phi):
        """x_j(phi): how far along the axis layer j lies from the nearest turn of layer j - 1 (0 … pitch / 2)."""
        lat = self.lattice(phi)
        D = (self.c[j] - self.c[j - 1]) + (self.going[j] - self.going[j - 1]) * self.hand * lat
        return np.abs(D - self.p * np.round(D / self.p))

    def meridian(self, k: int, phi):
        """The radius of layer k at drum angle phi from the height over the turn below at the same angle only (task
        0409's model): r1 + the sum over the layers 1 … k of ride_height. Since task 0489 ``radius`` lies at least
        here, further out where the layer below rises steeply or hollows tightly."""
        phi = np.asarray(phi, dtype=np.float64)
        r = np.full(phi.shape, float(self.s.r1))
        for j in range(1, k + 1):
            r = r + ride_height(self.offsets(j, phi), self.d, self.p)
        return r

    def _grid(self):
        """(phi0, step, n): the grid of drum angles over half a turn the layers' radii are worked out on."""
        if "grid" not in self._tabs:
            reach = self.s.r1 + (len(self.c) + 1) * self.d
            n = int(min(max(math.ceil(math.pi * reach * GRID / self.d), 256), 1 << 15))
            self._tabs["grid"] = (float(self.s.crossover_at if self.lebus else 0.0), math.pi / n, n)
        return self._tabs["grid"]

    def _table(self, k: int) -> np.ndarray:
        """Layer k's radius at the grid's angles (task 0489): the smallest radius at which its rope's middle lies at
        least d from the middles of the two nearest turns of layer k - 1 at every angle round (their radius from
        layer k - 1's own table, their place along the axis from its lattice), and at least the height over the turn
        at the same angle (``meridian``'s step); then its hollows tighter than ``BRIDGE`` d bridged (``_close``)."""
        hit = self._tabs.get(k)
        if hit is not None:
            return hit
        phi0, step, n = self._grid()
        ph = phi0 + step * np.arange(n)
        below = np.full(n, float(self.s.r1)) if k == 1 else self._table(k - 1)
        lat = self.lattice(ph)
        gk, gb, hand, p, d = self.going[k], self.going[k - 1], self.hand, self.p, self.d
        A = (self.c[k] - self.c[k - 1]) + gk * hand * lat
        D0 = A - gb * hand * lat
        r = below + ride_height(np.abs(D0 - p * np.round(D0 / p)), d, p)
        lowest = float(below.min())
        reach = math.pi / 2.0 if lowest <= d else min(math.asin(d / lowest) * 1.05, math.pi / 2.0)
        for j in range(1, int(math.ceil(reach / step)) + 1):
            for sgn in (1, -1):
                dl = sgn * j * step
                rb = np.roll(below, -sgn * j)                 # layer k - 1 at phi + dl (the grid is half a turn)
                e = A - gb * hand * self.lattice(ph + dl)
                e = e - p * np.round(e / p)
                side = (rb * math.sin(dl)) ** 2
                for ee in (e, e - np.where(e >= 0.0, p, -p)):  # the nearest turn and the one beyond on the other side
                    arg = d * d - ee * ee - side
                    ok = arg > 0.0
                    if ok.any():
                        r = np.where(ok, np.maximum(r, rb * math.cos(dl) + np.sqrt(np.where(ok, arg, 0.0))), r)
        r = self._close(r, BRIDGE * d, float(r.min()) * step)
        self._tabs[k] = r
        return r

    @staticmethod
    def _close(r: np.ndarray, rho: float, ds: float) -> np.ndarray:
        """A closing of the radius (the region under it, a disc of radius ``rho``, ``ds`` m of arc between grid
        points, the grid round): hollows tighter than rho are bridged by an arc of rho, the rest stays. Never lower."""
        m = int(min(math.floor(rho / ds), len(r) // 2))
        if m < 1:
            return r
        w = np.sqrt(np.maximum(rho * rho - (ds * np.arange(1, m + 1)) ** 2, 0.0))
        up = r + rho
        for j in range(1, m + 1):
            up = np.maximum(up, np.maximum(np.roll(r, j), np.roll(r, -j)) + w[j - 1])
        out = up - rho
        for j in range(1, m + 1):
            out = np.minimum(out, np.minimum(np.roll(up, j), np.roll(up, -j)) - w[j - 1])
        return np.maximum(out, r)

    def radius(self, k: int, phi):
        """R(k, phi): the radius of layer k's rope middle at drum angle phi (layer 0: r1). Task 0489: from the layer's
        grid (``_table``), straight between its points."""
        phi = np.asarray(phi, dtype=np.float64)
        if k <= 0:
            return np.full(phi.shape, float(self.s.r1))
        tab = self._table(k)
        phi0, step, n = self._grid()
        x = (phi - phi0) / step
        i = np.floor(x)
        f = x - i
        i = i.astype(np.int64) % n
        return tab[i] * (1.0 - f) + tab[(i + 1) % n] * f

    @staticmethod
    def _shortfall(radius_at, a_at, ph, u, r, a) -> np.ndarray:
        """Per piece of one row: how much further out (m) both its points must lie for the piece (phi, a and r straight
        between them) to be as long as the curve it stands for – a straight line under a bent curve is short, and
        summed over a layer the rope came out ~1e-4 of its length short (the drum then turned 1.5° too far over 50 m
        of payout; with the fix ~1e-6). The curve's length by Gauss-Legendre (8 points) of its speed; 0 where the
        radius does not change along the piece (a helix on one radius is exact as it is)."""
        if len(ph) < 2:
            return np.zeros(0), np.zeros(0, dtype=bool)
        g, w = _GAUSS8
        s = 0.5 * (g + 1.0)
        h = 1e-6
        dphi, du = ph[1:] - ph[:-1], u[1:] - u[:-1]

        def at(x):
            pp = ph[:-1, None] + dphi[:, None] * x
            uu = np.broadcast_to(u[:-1, None] + du[:, None] * x, pp.shape)
            rr = np.asarray(radius_at(pp.reshape(-1), uu.reshape(-1))).reshape(pp.shape)
            return np.stack([rr * np.cos(pp), rr * np.sin(pp), np.asarray(a_at(uu))], axis=-1), rr

        lo, hi = np.clip(s - h, 0.0, 1.0), np.clip(s + h, 0.0, 1.0)
        p_lo, r_lo = at(lo[None, :])
        p_hi, r_hi = at(hi[None, :])
        speed = np.linalg.norm((p_hi - p_lo) / (hi - lo)[None, :, None], axis=-1)
        true = 0.5 * (speed * w[None, :]).sum(axis=1)
        straight = _length(dphi, a[1:] - a[:-1], r[:-1], r[1:])
        turn = np.abs(dphi)
        bent = (np.ptp(np.concatenate([r_lo, r_hi], axis=1), axis=1) > 1e-12) & (turn > 1e-9)
        # (a piece that hardly turns – a climb's sliver at a zone's edge – cannot make up length by its radius: none;
        # task 0489: nor one shorter than FIX_LEAST of turn – pieces are cut that short only where the radius bends,
        # their shortfall is next to nothing, and there a shift of one of its ends bends the rope (a corner) or, on a
        # steep ramp, changes its length far more than a shift of both: the fix ran away)
        fixable = bent & (turn >= FIX_LEAST)
        out = np.where(fixable, (true - straight) / np.where(fixable, turn, 1.0), 0.0)
        return out, bent

    # -- the layers --------------------------------------------------------------------------------------

    def _start(self, k: int, phi: float, a_end: float) -> float:
        """Where layer k (>= 1) begins along the axis at drum angle phi (after the climb out of layer k - 1, which ended
        at ``a_end``): a spiral groove: there; Lebus: at the place nearest that flange that nests it half a pitch over
        layer k - 1 in the parallel zones (in a valley there; the flange's corner counts)."""
        if not self.lebus:
            return a_end
        # nested where both lie still (the parallel zones): c[k] = c[k-1] + p/2 + n p, so layer k's places at this angle
        # are c[k-1] + p/2 + n p + going[k] * hand * lattice(phi) (at a zone's edge: the valleys of layer k - 1)
        first = self.c[k - 1] + 0.5 * self.p - self.going[k - 1] * self.hand * float(self.lattice(phi))
        n = np.arange(math.floor((self.lo - first) / self.p) - 1, math.ceil((self.hi - first) / self.p) + 2)
        cand = first + n * self.p
        cand = cand[(cand >= self.lo - 1e-9) & (cand <= self.hi + 1e-9)]
        if not len(cand):
            return a_end
        return float(np.clip(cand[np.argmin(np.abs(cand - a_end))], self.lo, self.hi))

    def skeleton(self) -> list:
        """The pieces without their radius: (dphi, a0, a1, layer, kind, blend0, blend1) – blend 0 … 1 from layer
        ``layer``'s radius to the next one's (a climb)."""
        s = self.s
        rows = []
        n = _drum_layers(s)
        phi, a = 0.0, (self.lo if s.start > 0 else self.hi)
        for k in range(n):
            going = s.start if k % 2 == 0 else -s.start
            self.going.append(going)
            self.c.append(a - going * self.hand * float(self.lattice(phi)))
            a_to = self.hi if going > 0 else self.lo
            travel = abs(a_to - a)
            if self.lebus:
                rows += self._lebus_rows(k, phi, a, a_to, travel)
                if travel > _TINY:
                    phi = self.lattice_to(float(self.lattice(phi)) + self.hand * travel, phi, self.hand)
            else:
                dphi = self.hand * 2.0 * math.pi * travel / self.p
                if abs(dphi) > _TINY:
                    rows.append((dphi, a, a_to, k, HELIX, 0.0, 0.0))
                phi += dphi
            a = a_to
            if k < n - 1:
                phi_next = phi + self.hand * s.climb
                self.going.append(-going)                # (for _start; set again at the top of the loop)
                a_next = self._start(k + 1, phi_next, a)
                self.going.pop()
                cuts = np.unique(np.concatenate([[phi, phi_next], self.edges(phi, phi_next)]))
                if self.hand < 0:
                    cuts = cuts[::-1]
                span = phi_next - phi
                for p0, p1 in zip(cuts[:-1], cuts[1:]):
                    u0 = 0.0 if abs(span) <= _TINY else (p0 - phi) / span
                    u1 = 1.0 if abs(span) <= _TINY else (p1 - phi) / span
                    rows.append((p1 - p0, a, a_next, k, CLIMB, u0, u1))     # (a: from where to where, see pieces)
                if abs(span) <= _TINY:                  # (no climb asked: the rope steps straight out)
                    rows.append((0.0, a, a_next, k, CLIMB, 0.0, 1.0))
                phi, a = phi_next, a_next
        # the climbs need the next layer's lattice: c and going of the layer above (the last layer has no climb)
        return rows

    def _lebus_rows(self, k: int, phi: float, a: float, a_to: float, travel: float) -> list:
        """One Lebus layer's rows from drum angle phi (place a) until it has moved over by ``travel`` to a_to: cut at
        the zones' edges (``edges``); CROSSOVER where the lattice moves, PARALLEL where it stands (task 0489: the move
        eased, ``lattice``)."""
        if travel <= _TINY:
            return []
        end = self.lattice_to(float(self.lattice(phi)) + self.hand * travel, phi, self.hand)
        cuts = np.unique(np.concatenate([[phi, end], self.edges(phi, end)]))
        if self.hand < 0:
            cuts = cuts[::-1]
        lat = self.lattice(cuts)
        places = self.c[k] + self.going[k] * self.hand * lat
        places[0], places[-1] = a, a_to
        rows = []
        for i in range(len(cuts) - 1):
            moves = abs(lat[i + 1] - lat[i]) > _TINY
            rows.append((cuts[i + 1] - cuts[i], places[i], places[i + 1] if moves else places[i], k,
                         CROSSOVER if moves else PARALLEL, 0.0, 0.0))
        return rows

    def _row_funcs(self, k, kind, a0, a1, b0, b1, p0=0.0, dphi=0.0):
        """(radius_at(phi, u), a_at(u)) along one row of the skeleton (u: 0 … 1 along it; the row starts at drum
        angle p0 and turns by dphi)."""
        if kind == CROSSOVER:                           # task 0489: the lattice's eased move, ends exact
            l0, l1 = float(self.lattice(p0)), float(self.lattice(p0 + dphi))
            span = l1 - l0 if abs(l1 - l0) > _TINY else 1.0

        def a_at(uu):
            if kind == CLIMB:                           # over to the next layer's first valley once it has risen
                blend = b0 + (b1 - b0) * np.asarray(uu)
                return a0 + (a1 - a0) * blend * blend
            if kind == CROSSOVER:
                return a0 + (a1 - a0) * (self.lattice(p0 + dphi * np.asarray(uu, dtype=np.float64)) - l0) / span
            return a0 + (a1 - a0) * np.asarray(uu)

        def radius_at(ph, u):
            lower = self.radius(k, ph)
            if kind != CLIMB:
                return lower
            r = lower + (b0 + (b1 - b0) * np.asarray(u)) * (self.radius(k + 1, ph) - lower)
            # … and never into the turn of its own layer laid a turn before beside it (on Lebus that turn comes up to
            # half a pitch nearer the flange while the rope climbs): at least touching it, sqrt(d^2 - x^2) over it
            # (where that turn comes within d the rope rolls up over it: a corner in its slope there)
            beside = self.c[k] + self.going[k] * self.hand * self.lattice(ph) - self.going[k] * self.p
            x = np.abs(np.broadcast_to(a_at(u), np.shape(ph)) - beside)
            clear = lower + np.sqrt(np.maximum(self.d * self.d - x * x, 0.0))
            return np.maximum(r, clear)
        return radius_at, a_at

    def _nodes(self, row, p0: float, radius_at, a_at) -> np.ndarray:
        """(n, 2): (phi, u) of the points of one row: its ends, at most ``RIDE_STEP`` of turn apart, and between them
        as many as ``RIDE_SHARE`` (a climb: ``SHARE``) and ``RIDE_SAG`` ask – of the radius, and (task 0489: a
        crossover's eased move) of the place along the axis; no piece of at least ``RIDE_LEAST`` of turn is cut."""
        dphi, a0, a1, k, kind, _b0, _b1 = row
        top = k + 1 if kind == CLIMB else k
        if top == 0 and kind != CROSSOVER:            # layer 0 lies in the barrel's groove: r1, a straight
            return np.array([[p0, 0.0], [p0 + dphi, 1.0]])
        u = np.linspace(0.0, 1.0, max(int(math.ceil(abs(dphi) / RIDE_STEP - 1e-9)), 1) + 1)
        share = SHARE if kind == CLIMB else RIDE_SHARE
        sag = RIDE_SAG * self.d
        for _ in range(16):
            ph = p0 + dphi * u
            r, a = radius_at(ph, u), a_at(u)
            um = 0.5 * (u[:-1] + u[1:])
            rm, am = radius_at(p0 + dphi * um, um), a_at(um)
            bad = (np.abs(np.diff(r)) > share * np.minimum(r[:-1], r[1:])) | \
                (np.abs(rm - 0.5 * (r[:-1] + r[1:])) > sag)
            if kind != CLIMB:
                bad |= np.abs(am - 0.5 * (a[:-1] + a[1:])) > sag
            if abs(dphi) > _TINY:
                bad &= np.abs(dphi) * np.diff(u) >= RIDE_LEAST    # (a corner – where a climb meets the turn beside it)
            if not bad.any():
                break
            u = np.sort(np.concatenate([u, um[bad]]))
        return np.stack([p0 + dphi * u, u], axis=1)

    def _refine(self, made: list) -> None:
        """Task 0489 (0486 F2): cut the pieces of the layers' own rows (not the climbs) until two neighbours – also
        across rows – meet at no more than ``KINK`` (none cut shorter than ``KINK_LEAST`` d). ``made``: per row
        [row, phi, u, a, r, radius_at, a_at], changed in place."""
        least = KINK_LEAST * self.d
        own = [m_[0][4] != CLIMB for m_ in made]
        for _ in range(12):
            heads, tails, longs = [], [], []
            for row, ph, u, a, r, _ra, _aa in made:
                dp, da, dr = np.diff(ph), np.diff(a), np.diff(r)
                t0 = np.stack([dr, r[:-1] * dp, da], axis=1)
                t1 = np.stack([dr, r[1:] * dp, da], axis=1)
                n0 = np.linalg.norm(t0, axis=1)
                n1 = np.linalg.norm(t1, axis=1)
                heads.append(t0 / np.maximum(n0, 1e-300)[:, None])
                tails.append(t1 / np.maximum(n1, 1e-300)[:, None])
                longs.append(np.minimum(n0, n1) > least)
            split = [np.zeros(len(h), dtype=bool) for h in heads]
            for j in range(len(made)):
                if not own[j] or not len(heads[j]):
                    continue
                cos = np.einsum("ij,ij->i", tails[j][:-1], heads[j][1:])
                sharp = cos < math.cos(KINK)
                split[j][:-1] |= sharp
                split[j][1:] |= sharp
                if j + 1 < len(made) and own[j + 1] and len(heads[j + 1]):
                    if float(tails[j][-1] @ heads[j + 1][0]) < math.cos(KINK):
                        split[j][-1] = True
                        split[j + 1][0] = True
            any_cut = False
            for j, m_ in enumerate(made):
                cut = split[j] & longs[j]
                if not cut.any():
                    continue
                any_cut = True
                row, ph, u, _a, _r, radius_at, a_at = m_
                um = 0.5 * (u[:-1] + u[1:])[cut]
                u = np.sort(np.concatenate([u, um]))
                p0, dphi = ph[0], row[0]
                ph = p0 + dphi * u
                m_[1], m_[2], m_[3], m_[4] = ph, u, a_at(u), radius_at(ph, u)
            if not any_cut:
                break

    def pieces(self) -> _Pieces:
        rows = self.skeleton()
        out = _Pieces()
        phi = 0.0
        made = []                                     # per row: (row, phi, u, a, r, funcs)
        for row in rows:
            dphi, a0, a1, k, kind, b0, b1 = row
            radius_at, a_at = self._row_funcs(k, kind, a0, a1, b0, b1, phi, dphi)
            pts = self._nodes(row, phi, radius_at, a_at)
            ph, u = pts[:, 0], pts[:, 1]
            made.append([row, ph, u, a_at(u), radius_at(ph, u), radius_at, a_at])
            phi = phi + dphi
        self._refine(made)
        # each piece as long as the curve it stands for (see _shortfall): the shortfalls of the pieces on both sides
        # of a point, over all rows at once (a row's last point is the next row's first); a point next to a piece on
        # one radius (layer 0, a parallel Lebus run in a valley) stays where it is
        for _ in range(2):
            fixes, counts, still = [], [], []
            for row, ph, u, a, r, radius_at, a_at in made:
                short, bent = self._shortfall(radius_at, a_at, ph, u, r, a)
                f, n, s0 = np.zeros(len(ph)), np.zeros(len(ph)), np.zeros(len(ph), dtype=bool)
                f[:-1] += short
                f[1:] += short
                n[:-1] += 1.0
                n[1:] += 1.0
                s0[:-1] |= ~bent
                s0[1:] |= ~bent
                fixes.append(f)
                counts.append(n)
                still.append(s0)
            for j in range(len(made) - 1):           # (the point the two rows share)
                f = fixes[j][-1] + fixes[j + 1][0]
                n = counts[j][-1] + counts[j + 1][0]
                s0 = still[j][-1] | still[j + 1][0]
                fixes[j][-1] = fixes[j + 1][0] = f
                counts[j][-1] = counts[j + 1][0] = n
                still[j][-1] = still[j + 1][0] = s0
            for m_, f, n, s0 in zip(made, fixes, counts, still):
                m_[4] = m_[4] + np.where(s0, 0.0, np.clip(f / np.maximum(n, 1.0), -0.01 * self.d, 0.01 * self.d))
        for row, ph, u, a, r, _ra, _aa in made:
            _dphi, _a0, _a1, k, kind, _b0, _b1 = row
            for i in range(len(ph) - 1):
                out.add(ph[i + 1] - ph[i], a[i], a[i + 1], r[i], r[i + 1], k, kind)
        self.out_c = np.array(self.c, dtype=np.float64)
        self.out_going = np.array(self.going, dtype=np.int64)
        return out


def _wind_carousel(spool: Spool) -> _Pieces:
    d = spool.d
    r_a, r_b = spool.r_in + d / 2.0, spool.r_out - d / 2.0
    turn_all = 2.0 * math.pi * (r_b - r_a) / d      # turn of one layer
    pieces = _Pieces()
    n = _carousel_layers(spool)
    for k in range(n):
        out = spool.start if k % 2 == 0 else -spool.start
        r_from = r_a if out > 0 else r_b
        a = spool.a_bot + d / 2.0 + k * d
        climb = 0.0 if k == 0 else min(spool.climb, turn_all)
        if climb > 0.0:     # the first part of this layer's turn, rising from the layer below (task 0489: off the
            turn, rise, off = _carousel_climb(climb)    # wall as it rises, see _carousel_rise)
            for j in range(len(rise) - 1):
                pieces.add(spool.hand * (turn[j + 1] - turn[j]), a - d + d * rise[j], a - d + d * rise[j + 1],
                           r_from + out * d * off[j], r_from + out * d * off[j + 1], k - 1, CLIMB)
        r_climbed = r_from + out * d * climb / (2.0 * math.pi)
        _spiral(pieces, spool, r_climbed, out, turn_all - climb, a, a, k, FLAT)
    return pieces


CLIMB_KNOTS = 33          # a carousel's climb: its rise is drawn by this many points …
CLIMB_CLEAR = 0.996       # … and keeps this share of d from the turn below it (task 0489, 0486 F9)


def _carousel_rise(climb: float) -> np.ndarray:
    """Task 0489 (0486 F9): how far a carousel's climb has risen (share of d) at CLIMB_KNOTS evenly spread points of
    its turn; it moves off the wall it starts at (core or rim) by ``rise`` times as much as a spiral would
    (``_carousel_climb``). The last turn of the layer below comes nearer that wall by d per turn, a spiral leaving the
    wall goes towards it as fast: a climb that spiralled off and rose evenly came to 0.894 d of that turn. Now it
    starts along the wall and leaves it as it rises; the rise is 1 - (1 - t)^n (steep at the start, level at the top:
    no kink into the layer), n the least that keeps CLIMB_CLEAR d from the turn below (the side gap: the nearest whole
    turn below, at the same angle). Its own layer's next turn lies a whole turn further out: at least d beside it."""
    t = np.linspace(0.0, 1.0, CLIMB_KNOTS)
    fine = np.linspace(0.0, 1.0, 200 * CLIMB_KNOTS)
    y = fine * climb / (2.0 * math.pi)            # turns since the wall
    yk = t * climb / (2.0 * math.pi)
    n = 1.0
    while True:
        rise = 1.0 - (1.0 - t) ** n
        up = np.interp(fine, t, rise)             # (as drawn: straight between the points)
        x = y + np.interp(fine, t, yk * rise)     # side gap to the turns below, in d: |1 - x + j|, j = 0, 1, …
        side = np.where(x <= 1.0, 1.0 - x, np.abs(x - 1.0 - np.round(x - 1.0)))
        if n >= 64.0 or np.min(side ** 2 + up ** 2) >= CLIMB_CLEAR ** 2:
            return rise
        n += 0.25


def _carousel_climb(climb: float) -> tuple:
    """(turn, rise, off) at the climb's points: turn (rad) from its start, the rise (share of d) and how far it has
    moved off the wall (share of d: a spiral's d * turn / 2 pi, times the rise)."""
    rise = _carousel_rise(climb)
    turn = np.linspace(0.0, climb, len(rise))
    return turn, rise, turn / (2.0 * math.pi) * rise


def _spiral(pieces: _Pieces, spool: Spool, r: float, out: int, turn: float, a0: float, a1: float, layer: int,
            kind: str) -> None:
    """An Archimedean spiral from radius r over ``turn`` (rad), outwards (out +1) or inwards, a rising from a0 to a1,
    cut into pieces that turn at most min(SPIRAL_MAX, SPIRAL_SHARE * pi * r / d)."""
    d = spool.d
    grow = out * d / (2.0 * math.pi)        # m of radius per rad
    done = 0.0
    while turn - done > _TINY:
        r_here = r + grow * done
        step = min(SPIRAL_MAX, SPIRAL_SHARE * math.pi * r_here / d, turn - done)
        r_end = r_here + grow * step        # the smaller end decides (inwards it is the end)
        step = min(step, max(SPIRAL_SHARE * math.pi * min(r_here, r_end) / d, 1e-9))
        u0, u1 = done / turn, (done + step) / turn
        pieces.add(spool.hand * step, a0 + (a1 - a0) * u0, a0 + (a1 - a0) * u1,
                   r_here, r_here + grow * step, layer, kind)
        done += step


def wind(spool: Spool) -> Path:
    """The whole spool, from the anchor (L = 0) to full (L = total). Refuses impossible numbers in plain words
    (ValueError)."""
    _check(spool)
    if spool.kind == DRUM and spool.ride:
        ride = _Ride(spool)
        path = ride.pieces().path(spool)
        path.c, path.going, path.ride = ride.out_c, ride.out_going, ride
        return path
    pieces = _wind_drum(spool) if spool.kind == DRUM else _wind_carousel(spool)
    return pieces.path(spool)


# ---------------------------------------------------------------------------------------------------------
# reading the path
# ---------------------------------------------------------------------------------------------------------

def _index(path: Path, L, upper: bool = False):
    """The piece that holds L: L0 <= L < L1 (the last piece holds total), or with ``upper`` L0 < L <= L1 (the first
    piece holds 0) – at a boundary the piece before it."""
    L = np.clip(np.asarray(L, dtype=np.float64), 0.0, path.total)
    if upper:
        i = np.searchsorted(path.L1, L, side="left")
    else:
        i = np.searchsorted(path.L1, L, side="right")
    return np.clip(i, 0, len(path.L1) - 1), L


def _speed(path: Path, i, u):
    """|d point / du| on piece i at u."""
    r = path.r0[i] + (path.r1[i] - path.r0[i]) * u
    rest = (path.r1[i] - path.r0[i]) ** 2 + (path.a1[i] - path.a0[i]) ** 2
    return np.sqrt((r * (path.phi1[i] - path.phi0[i])) ** 2 + rest)


def _length_to(path: Path, i, u):
    """The length along piece i from its start to u (Gauss-Legendre on [0, u])."""
    x, w = _GAUSS
    nodes = 0.5 * (x + 1.0)
    sp = _speed(path, np.asarray(i)[..., None], np.asarray(u)[..., None] * nodes)
    return 0.5 * np.asarray(u) * (sp * w).sum(axis=-1)


def _u_of(path: Path, i, L):
    """The u of length L on piece i: linear where the radius stays (a helix), else by Newton on the length."""
    span = path.L1[i] - path.L0[i]
    t = L - path.L0[i]
    u = t / span
    bent = path.r1[i] != path.r0[i]
    if np.any(bent):
        ib, tb, ub = i[bent], t[bent], u[bent]
        for _ in range(12):                 # (a climb rolling up over a turn changes its radius steeply: 6 were short)
            step = (_length_to(path, ib, ub) - tb) / _speed(path, ib, ub)
            ub = np.clip(ub - step, 0.0, 1.0)
            if np.max(np.abs(step), initial=0.0) < 1e-15:
                break
        u = u.copy()
        u[bent] = ub
    return u


def _eval(path: Path, i, L):
    i = np.asarray(i)
    L = np.asarray(L, dtype=np.float64)
    shape = np.broadcast(i, L).shape
    i, L = np.broadcast_to(i, shape).reshape(-1), np.broadcast_to(L, shape).reshape(-1)
    u = _u_of(path, i, L)
    phi = path.phi0[i] + (path.phi1[i] - path.phi0[i]) * u
    a = path.a0[i] + (path.a1[i] - path.a0[i]) * u
    r = path.r0[i] + (path.r1[i] - path.r0[i]) * u
    return phi.reshape(shape), a.reshape(shape), r.reshape(shape)


def at(path: Path, L):
    """(phi, a, r, layer) of the rope's middle at length L from the anchor; L is clipped to [0, total]. Vectorised:
    arrays of L's shape (0-d for a number)."""
    i, L = _index(path, L)
    phi, a, r = _eval(path, i, L)
    return phi, a, r, path.layer[i]


def xyz(phi, a, r):
    """The point (..., 3) in the spool frame."""
    phi, a, r = np.broadcast_arrays(*(np.asarray(v, dtype=np.float64) for v in (phi, a, r)))
    return np.stack([r * np.cos(phi), r * np.sin(phi), a], axis=-1)


def tangent(path: Path, L):
    """The rope's direction (..., 3), unit, the way L grows (towards the free rope)."""
    i, L = _index(path, L)
    phi, a, r = _eval(path, i, L)
    dphi = path.phi1[i] - path.phi0[i]          # per unit of u: the direction is the same
    da = path.a1[i] - path.a0[i]
    dr = path.r1[i] - path.r0[i]
    c, s = np.cos(phi), np.sin(phi)
    t = np.stack([dr * c - r * dphi * s, dr * s + r * dphi * c, da], axis=-1)
    return t / np.linalg.norm(t, axis=-1, keepdims=True)


def turn_per_metre(path: Path, L):
    """dphi / dL at L (rad per metre of rope; the sign of ``hand``), exact: on a carousel's spiral
    1 / sqrt(r^2 + (d / 2 pi)^2). Vectorised."""
    i, L = _index(path, L)
    i = np.asarray(i)
    shape = np.broadcast(i, L).shape
    ii, LL = np.broadcast_to(i, shape).reshape(-1), np.broadcast_to(L, shape).reshape(-1)
    u = _u_of(path, ii, LL)
    return ((path.phi1[ii] - path.phi0[ii]) / _speed(path, ii, u)).reshape(shape)


def layer_radius(path: Path, k):
    """The radius of a drum layer's rope middle in the valleys: r1 + k * d * cos 30° (where it rides over a crossing
    it lies further out: ``ride_radius``)."""
    s = path.spool
    if s.kind != DRUM:
        raise ValueError("Only a drum's layers have a radius; a carousel's have a place along the axis.")
    return s.r1 + np.asarray(k, dtype=np.float64) * s.d * COS30


def ride_radius(path: Path, k, phi):
    """The radius of drum layer k's rope middle at drum angle phi (task 0409): it rides over the turns below it
    (see ``_Ride``); a drum wound without riding (``Spool.ride`` False) has ``layer_radius`` everywhere. Vectorised
    over phi (k one whole number)."""
    s = path.spool
    if s.kind != DRUM:
        raise ValueError("Only a drum's layers have a radius; a carousel's have a place along the axis.")
    phi = np.asarray(phi, dtype=np.float64)
    if path.c is None:
        return np.broadcast_to(np.asarray(layer_radius(path, k), dtype=np.float64), phi.shape).copy()
    ride = path.ride
    if ride is None:                                  # (a path made by hand: its tables once)
        ride = _Ride(s)
        ride.c, ride.going = list(path.c), [int(g) for g in path.going]
        path.ride = ride
    return ride.radius(int(k), phi)


def layer_place(path: Path, k):
    """The place along the axis of a carousel layer's rope middle: a_bot + d/2 + k * d."""
    s = path.spool
    if s.kind != CAROUSEL:
        raise ValueError("Only a carousel's layers have a place along the axis; a drum's have a radius.")
    return s.a_bot + s.d / 2.0 + np.asarray(k, dtype=np.float64) * s.d


def layer_start(path: Path, k: int) -> float:
    """Where layer k begins: the start of the climb into it (0 for layer 0; total beyond the last layer)."""
    if k <= 0:
        return 0.0
    if k >= path.layer_count:
        return path.total
    climbs = np.nonzero((path.layer == k - 1) & (path.kind == CLIMB))[0]
    if len(climbs):
        return float(path.L0[climbs[0]])
    return float(path.L0[np.nonzero(path.layer == k)[0][0]])     # no climb (climb = 0)


def layer_end(path: Path, k: int) -> float:
    """Where layer k's own pieces end (the start of the climb out of it; total for the last layer)."""
    return layer_start(path, k + 1)


def _first_of_layer(path: Path, k: int) -> float:
    """The L where the pieces labelled layer k begin (after the climb into it)."""
    if k <= 0:
        return 0.0
    if k >= path.layer_count:
        return path.total
    return float(path.L0[np.nonzero(path.layer == k)[0][0]])


def capacity(path: Path) -> float:
    """The rope a full spool holds (m)."""
    return path.total


def status(path: Path, W0, p):
    """'' when the leave point is on the spool, 'empty' when more is paid out than was wound (W0 - p < 0), 'full'
    when more is wound than the spool holds (W0 - p > total). A string for a number, an array of strings for an
    array."""
    left = np.asarray(W0, dtype=np.float64) - np.asarray(p, dtype=np.float64)
    out = np.where(left < -1e-9, "empty", np.where(left > path.total + 1e-9, "full", ""))
    return str(out) if out.ndim == 0 else out


def _valley_radii(path: Path):
    """(r0, r1) per piece as if every layer lay at its valley radius (``layer_radius``; a climb rising evenly along
    its length from one to the next): a drum that rides over its crossings (task 0409) read as a CAD coil is drawn –
    layers on one radius each – so its radius tells the layer, not the turn. Other paths: their own radii."""
    if path.c is None or path.spool.kind != DRUM:
        return path.r0, path.r1
    rv = np.asarray(layer_radius(path, path.layer), dtype=np.float64)
    r0, r1 = rv.copy(), rv.copy()
    climb = np.flatnonzero(path.kind == CLIMB)
    if len(climb):
        runs = np.split(climb, np.flatnonzero(np.diff(climb) > 1) + 1)
        step = path.spool.d * COS30
        for run in runs:
            lo, hi = path.L0[run[0]], path.L1[run[-1]]
            span = max(hi - lo, _TINY)
            r0[run] = rv[run] + step * (path.L0[run] - lo) / span
            r1[run] = rv[run] + step * (path.L1[run] - lo) / span
    return r0, r1


def wound_at(path: Path, a, r):
    """The L whose point is nearest (a, r) – seen along the axis the turn does not count: the leave point of a CAD
    rope. Where several L share (a, r) (a Lebus parallel run, a layer's end and its climb) the smallest. On a drum
    whose layers ride over their crossings (task 0409) r is compared with the layers' valley radii (a CAD coil's
    layers each lie on one radius; ``_valley_radii``). Vectorised."""
    a = np.asarray(a, dtype=np.float64)
    r = np.asarray(r, dtype=np.float64)
    shape = np.broadcast(a, r).shape
    q = np.stack(np.broadcast_arrays(a, r), axis=-1).reshape(-1, 2)
    r0, r1 = _valley_radii(path)
    A = np.stack([path.a0, r0], axis=-1)
    D = np.stack([path.a1 - path.a0, r1 - r0], axis=-1)
    dd = np.einsum("ij,ij->i", D, D)
    out = np.empty(len(q))
    for s in range(0, len(q), 256):     # a block of points against every piece
        rel = q[s:s + 256, None, :] - A[None, :, :]
        t = np.where(dd > 0.0, np.einsum("pij,ij->pi", rel, D) / np.where(dd > 0.0, dd, 1.0), 0.0)
        t = np.clip(t, 0.0, 1.0)
        gap = np.linalg.norm(rel - t[..., None] * D[None, :, :], axis=-1)
        best = np.argmin(gap + 1e-12 * np.arange(len(dd))[None, :] / len(dd), axis=1)
        tb = t[np.arange(len(best)), best]
        out[s:s + 256] = path.L0[best] + _length_to(path, best, tb)
    return out.reshape(shape) if shape else float(out[0])


# ---------------------------------------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------------------------------------

def _curvature(path: Path, i):
    """The largest curvature of piece(s) i (at their two ends and their middles). Vectorised (task 0159: a full
    carousel has some 60,000 pieces; one at a time took seconds at every Build)."""
    i = np.asarray(i)
    dphi = path.phi1[i] - path.phi0[i]          # derivatives by u: the curvature does not depend on the parameter
    da = path.a1[i] - path.a0[i]
    dr = path.r1[i] - path.r0[i]
    worst = np.zeros(i.shape)
    for u in (0.0, 0.5, 1.0):
        r = path.r0[i] + (path.r1[i] - path.r0[i]) * u
        d1 = np.stack([dr, r * dphi, da], axis=-1)              # in the (radial, round, axis) frame at that point
        d2 = np.stack([-r * dphi * dphi, 2.0 * dr * dphi, np.zeros(i.shape)], axis=-1)
        worst = np.fmax(worst, np.linalg.norm(np.cross(d1, d2), axis=-1) / np.linalg.norm(d1, axis=-1) ** 3)
    return worst if worst.ndim else float(worst)


def polyline(path: Path, L_lo: float, L_hi: float, sag: float):
    """Points for drawing the rope from L_lo to L_hi: the straight lines between them stay within ``sag`` of the true
    path, and the straight distance between two neighbours equals their difference in L (to 1e-9), so a curve
    trimmed by its length ends at the true L. Gives (pts (n, 3) in the spool frame, L (n,)); the first and last
    points are L_lo and L_hi exactly, on the path."""
    if not (sag > 0.0):
        raise ValueError("The drawing tolerance must be above 0.")
    L_lo = float(np.clip(L_lo, 0.0, path.total))
    L_hi = float(np.clip(L_hi, 0.0, path.total))
    if L_hi < L_lo:
        L_lo, L_hi = L_hi, L_lo
    if L_hi - L_lo <= _TINY:
        phi, a, r, _ = at(path, np.array([L_lo, L_lo]))
        return xyz(phi, a, r), np.array([L_lo, L_lo])
    first = int(_index(path, L_lo)[0])
    last = int(_index(path, L_hi, upper=True)[0])
    # every piece at once (task 0159): 2 m + 1 points of equal steps in L per piece, its last one exactly at its end,
    # the first one dropped after the first piece (it is the piece before's last)
    idx = np.arange(first, last + 1)
    lo, hi = np.maximum(path.L0[idx], L_lo), np.minimum(path.L1[idx], L_hi)
    keep = hi - lo > _TINY
    idx, lo, hi = idx[keep], lo[keep], hi[keep]
    kappa = np.atleast_1d(_curvature(path, idx))
    if path.c is not None and len(idx) > 1:
        # a drum riding over its crossings (task 0409) has short pieces (15° at most): a layer's own pieces are drawn
        # as one stretch (its sharpest bend decides the step), so the drawing has as many points as a plain helix's –
        # the layers' ends and the climbs keep a point at every piece's end
        own = path.kind[idx] != CLIMB
        # (… but not over a corner of the path: a Lebus run turning into a crossover keeps its point there)
        t_end = tangent(path, np.maximum(path.L1[idx[:-1]] - 1e-9, path.L0[idx[:-1]]))
        t_start = tangent(path, path.L0[idx[1:]] + np.minimum(1e-9, 0.5 * (path.L1[idx[1:]] - path.L0[idx[1:]])))
        corner = np.einsum("ij,ij->i", t_end, t_start) < math.cos(math.radians(CORNER))
        new = np.r_[True, (path.layer[idx][1:] != path.layer[idx][:-1]) | ~own[1:] | ~own[:-1] | corner]
        g = np.cumsum(new) - 1
        n_g = int(g[-1]) + 1
        g_lo = np.full(n_g, np.inf)
        g_hi = np.full(n_g, -np.inf)
        g_k = np.zeros(n_g)
        np.minimum.at(g_lo, g, lo)
        np.maximum.at(g_hi, g, hi)
        np.maximum.at(g_k, g, kappa)
        many = np.bincount(g, minlength=n_g) > 1
        # (the small corners left inside a stretch – a riding layer's radius is straight between its points – cost
        # sag too: a stretch of many pieces is drawn as if it bent 1.4 x as sharply, on Lebus 2 x: measured within the sag)
        lo, hi, kappa = g_lo, g_hi, np.where(many, (2.0 if path.spool.groove == LEBUS else 1.4) * g_k, g_k)
        idx = idx[np.r_[np.flatnonzero(new)]]           # (only for the count below; the pieces come from L)
    h = np.where(kappa > 0.0, np.sqrt(8.0 * sag / np.where(kappa > 0.0, kappa, 1.0)), hi - lo)  # one segment's length
    m = np.maximum(1, np.ceil((hi - lo) / (2.0 * h))).astype(np.int64)                         # pairs of segments
    count = 2 * m + 1
    k = np.repeat(np.arange(len(idx)), count)
    j = np.arange(len(k)) - np.repeat(np.cumsum(count) - count, count)
    L = lo[k] + (hi[k] - lo[k]) * j / (2 * m[k])
    L[j == 2 * m[k]] = hi[k[j == 2 * m[k]]]
    drop = (j == 0) & (k > 0)
    L, piece = L[~drop], idx[k[~drop]]
    L[0], L[-1] = L_lo, L_hi
    if path.c is not None:
        piece = _index(path, L)[0]
        ends = (j == 2 * m[k])[~drop]                   # (a stretch's last point: on the piece it ends)
        piece = np.where(ends, _index(path, L, upper=True)[0], piece)
    phi, a, r = _eval(path, piece, L)
    # a point that ends a piece is worked out on that piece (the same point as on the next, to rounding)
    pts = xyz(phi, a, r)
    # every odd point: on the circle of points L[j] - L[j-1] from the one before and L[j+1] - L[j] from the one after,
    # the point of that circle nearest the true one
    j = np.arange(1, len(L) - 1, 2)
    A, B, C = pts[j - 1], pts[j + 1], pts[j]
    l1, l2 = L[j] - L[j - 1], L[j + 1] - L[j]
    ab = B - A
    c = np.linalg.norm(ab, axis=-1)
    n = ab / c[:, None]
    x = (c * c + l1 * l1 - l2 * l2) / (2.0 * c)
    h = np.sqrt(np.maximum(l1 * l1 - x * x, 0.0))
    foot = A + x[:, None] * n
    off = C - foot
    off = off - np.einsum("ij,ij->i", off, n)[:, None] * n
    size = np.linalg.norm(off, axis=-1)
    m = off / np.where(size > 0.0, size, 1.0)[:, None]
    pts[j] = foot + h[:, None] * m
    return pts, L


# ---------------------------------------------------------------------------------------------------------
# paying out: the leave point, the spool's turn, followers
# ---------------------------------------------------------------------------------------------------------

def tangency(rho, alpha, r, hand):
    """The angle psi at which a rope paid out towards a point at polar (rho, alpha) (seen along the axis) leaves
    the circle r: psi = alpha - hand * acos(min(1, r / rho)). The rope then runs from (r, psi) to the point along the
    rope's own direction there – the way L grows on the spool (see ``tangent``) – square to the radius. Vectorised.

    (The Design wrote ``alpha + hand * acos``; that is the other tangent, where the rope would have to run back
    over itself: tests/test_spool_core.py checks the sign.)"""
    rho = np.asarray(rho, dtype=np.float64)
    ratio = np.minimum(1.0, np.asarray(r, dtype=np.float64) / np.where(rho > 0.0, rho, 1e-300))
    return np.asarray(alpha, dtype=np.float64) - np.asarray(hand) * np.arccos(ratio)


THIN_TURN = 3e-5        # rad: a riding drum's table leaves out a break where the turn …
THIN_PLACE = RIDE_SAG       # share of d: … and the leave point's place along the axis and radius stay this near straight


def breaks(path: Path, W0: float, p_lo: float, p_hi: float):
    """The payouts between p_lo and p_hi where the leave point (L = W0 - p) passes the start or end of a piece,
    with p_lo and p_hi: sorted, each once. Between two neighbours phi(W0 - p) is linear in p (to about 1e-5 rad).
    A drum whose layers ride (task 0489: its pieces are cut short where they bend) keeps only the breaks the table
    needs: one is left out where phi, a and r at the breaks it stands for lie within ``THIN_TURN`` / ``THIN_PLACE``
    (times d) of straight between the two kept on either side (``_thin``); where the pieces change kind one always
    stays."""
    edges = W0 - np.concatenate([[0.0], path.L1])
    inside = edges[(edges > p_lo) & (edges < p_hi)]
    out = np.unique(np.concatenate([[p_lo, p_hi], inside]))
    if path.c is not None and len(out) > 2:
        phi, a, r, _k = at(path, W0 - out)
        tol = THIN_PLACE * path.spool.d
        # where the pieces change kind (a crossover zone's edges, a climb) a break always stays: a level wind
        # stands exactly still in the parallel runs
        L = W0 - out
        last = len(path.L1) - 1
        eps = 1e-9 * max(float(path.total), 1.0)      # (task 0501: W0 - (W0 - edge) is not exactly the edge)
        before = np.clip(np.searchsorted(path.L1, L - eps, side="left"), 0, last)
        after = np.clip(np.searchsorted(path.L1, L + eps, side="right"), 0, last)
        out = out[_thin(out, [(phi, THIN_TURN), (a, tol), (r, tol)], path.kind[before] != path.kind[after])]
    return out


def _thin(x: np.ndarray, rows: list, fixed: np.ndarray | None = None) -> np.ndarray:
    """Bool mask of the points of (x, value) rows to keep so that every point left out lies within its row's
    tolerance of the straight between the kept points on either side: the first and last kept; in passes, every
    other point of a run that may go is taken out while all the points between its neighbours stay near their
    straight."""
    n = len(x)
    keep = np.ones(n, dtype=bool)
    for _ in range(64):
        kept = np.flatnonzero(keep)
        if len(kept) < 3:
            break
        left, mid, right = kept[:-2], kept[1:-1], kept[2:]
        ok = np.ones(len(mid), dtype=bool)
        # every original point between left and right against the straight left – right
        span = right - left - 1
        owner = np.repeat(np.arange(len(mid)), span)
        idx = np.repeat(left + 1, span) + (np.arange(span.sum()) - np.repeat(np.cumsum(span) - span, span))
        t = (x[idx] - x[left[owner]]) / np.maximum(x[right[owner]] - x[left[owner]], 1e-300)
        for v, tol in rows:
            v = np.asarray(v, dtype=np.float64)
            dev = np.abs(v[idx] - (v[left[owner]] + t * (v[right[owner]] - v[left[owner]])))
            worst = np.zeros(len(mid))
            np.maximum.at(worst, owner, dev)
            ok &= worst <= tol
        # take out every other one of each run that may go (so no two neighbours go at once)
        if fixed is not None:
            ok &= ~fixed[mid]
        go = ok.copy()
        go[1:] &= ~(ok[:-1] & (np.arange(1, len(ok)) % 2 == 1))
        go &= ~np.r_[False, go[:-1]]
        if not go.any():
            break
        keep[mid[go]] = False
    return keep


def _psi(psi, p, psi0):
    if psi is None:
        return np.zeros_like(p), 0.0
    if callable(psi):
        return np.asarray(psi(p), dtype=np.float64), float(psi(0.0)) if psi0 is None else psi0
    psi = np.broadcast_to(np.asarray(psi, dtype=np.float64), p.shape)
    if psi0 is None:
        if psi.ndim == 0 or psi.size == 1:
            psi0 = float(psi.reshape(-1)[0]) if psi.size else 0.0
        else:
            order = np.argsort(p.reshape(-1))
            psi0 = float(np.interp(0.0, p.reshape(-1)[order], psi.reshape(-1)[order]))
    return psi, psi0


def angle_table(path: Path, W0: float, psi, p, psi0: float | None = None):
    """The spool's turn about +z after paying out p (array), to be written as a table at ``breaks``:

        theta(p) = (psi(p) - psi(0)) - (phi(W0 - p) - phi(W0))

    ``psi``: None (0), a number, an array like p, or a function of p. psi(0) is ``psi0``; when not given, the
    function's value at 0, or the array's interpolated at p = 0 (its first value when p does not reach 0). W0 - p is
    clipped to [0, total]: an empty or full spool stands still. Same shape as p."""
    p = np.asarray(p, dtype=np.float64)
    psi_p, psi_0 = _psi(psi, p, psi0)
    phi_p = at(path, W0 - p)[0]
    phi_0 = at(path, W0)[0]
    return (psi_p - psi_0) - (phi_p - phi_0)


def exact_angle(path: Path, W0: float, p, psi=None, psi0: float | None = None):
    """The spool's turn at any payout p – the same formula as ``angle_table`` (the table is this function written
    at the breaks; between them it is linear to about 1e-5 rad for a fixed psi, exactly on a helix)."""
    return angle_table(path, W0, psi, p, psi0)


def arm_angle(c_s, c_a, a0, r_target, prefer=0.0):
    """Plane geometry (2-vectors, seen along the axis): the turn about c_a that brings the point a0 to the distance
    r_target from c_s – an arm on its own pivot whose guide must stand over the leave radius. Of the two answers the
    one nearest ``prefer`` (also over whole turns); nan when no turn reaches r_target. Vectorised over r_target and
    prefer."""
    c_s = np.asarray(c_s, dtype=np.float64)
    c_a = np.asarray(c_a, dtype=np.float64)
    v = np.asarray(a0, dtype=np.float64) - c_a
    D = c_a - c_s
    rv, rd = float(np.hypot(*v)), float(np.hypot(*D))
    r_target = np.asarray(r_target, dtype=np.float64)
    prefer = np.asarray(prefer, dtype=np.float64)
    if rv == 0.0 or rd == 0.0:      # the point on the pivot, or the pivot on the spool's axis: any turn or none
        same = np.isclose(r_target, math.hypot(*(np.asarray(a0, float) - c_s)), rtol=0.0, atol=1e-12)
        return np.where(same, prefer, np.nan) + 0.0 * r_target
    c = (r_target ** 2 - rd * rd - rv * rv) / (2.0 * rd * rv)
    beta = math.atan2(v[1], v[0])
    gamma = math.atan2(D[1], D[0])
    with np.errstate(invalid="ignore"):
        spread = np.arccos(np.clip(c, -1.0, 1.0))
    best = None
    for sign in (1.0, -1.0):
        t = gamma - beta + sign * spread       # cos(beta + t - gamma) = c
        t = t + 2.0 * math.pi * np.round((prefer - t) / (2.0 * math.pi))
        best = t if best is None else np.where(np.abs(t - prefer) < np.abs(best - prefer), t, best)
    return np.where(np.abs(c) <= 1.0 + 1e-12, best, np.nan)


def fleet_angles(path: Path, q):
    """Drum only: the fleet angle (rad, >= 0) of the rope from the top layer's middle at each flange to the point q
    (spool frame; the first sheave's groove): the angle between the rope and the plane square to the axis.
    Gives (at a_lo, at a_hi)."""
    s = path.spool
    if s.kind != DRUM:
        raise ValueError("Fleet angles are worked out for drums.")
    q = np.asarray(q, dtype=np.float64)
    r = float(layer_radius(path, path.layer_count - 1))
    rho = math.hypot(q[0], q[1])
    run = math.sqrt(max(rho * rho - r * r, 0.0))       # the rope's length seen along the axis (tangent)
    out = []
    for a in (s.a_lo + s.d / 2.0, s.a_hi - s.d / 2.0):
        out.append(math.atan2(abs(q[2] - a), run))
    return out[0], out[1]


# ---------------------------------------------------------------------------------------------------------
# the stack: rope on top, a solid below
# ---------------------------------------------------------------------------------------------------------

def _stack_low(path: Path, W0, p, drawn_layers: int):
    left = np.asarray(W0, dtype=np.float64) - np.asarray(p, dtype=np.float64)
    i, _ = _index(path, left - 1e-9, upper=True)     # a hair below: W0 - p keyed at a step may round up past it
    current = path.layer[i]
    return current - int(drawn_layers) + 1


def _layer_tops(path: Path) -> np.ndarray:
    """(n,): each drum layer's outermost rope middle – its valley radius, or where it rides highest over the turns
    below it (task 0409; its own pieces, not its climb)."""
    out = np.asarray(layer_radius(path, np.arange(path.layer_count)), dtype=np.float64).copy()
    if path.c is not None:
        own = path.kind != CLIMB
        np.maximum.at(out, path.layer[own], np.maximum(path.r0[own], path.r1[own]))
    return out


def stack(path: Path, W0, p, drawn_layers: int):
    """Vectorised over p: (L_low, solid). Draw the rope from L_low to W0 - p; the full layers below it as one solid:
    a drum's is the outer radius of the top full layer (its outermost rope middle + d/2 – where it rides highest over
    a crossing, task 0409; 0: none), a carousel's its height
    above a_bot (k * d; 0: none). ``drawn_layers``: how many layers are drawn as rope – the current one (the layer
    of W0 - p; on a climb the layer it climbs from) and those just below it. At a step (``stack_breaks``) the value
    is the one for the payouts just after it."""
    s = path.spool
    low = np.maximum(_stack_low(path, W0, p, drawn_layers), 0)
    starts = np.array([layer_start(path, k) for k in range(path.layer_count + 1)])
    L_low = starts[low]
    if s.kind == DRUM:
        tops = _layer_tops(path)
        solid = np.where(low >= 1, tops[np.maximum(low - 1, 0)] + s.d / 2.0, 0.0)
    else:
        solid = low * s.d
    return L_low, solid.astype(np.float64)


def stack_breaks(path: Path, W0: float, p_lo: float, p_hi: float, drawn_layers: int):
    """The payouts between p_lo and p_hi (both left out) where stack's L_low and solid step: where the leave point
    passes the start of a layer's own pieces (the end of the climb into it) of a layer k >= drawn_layers. Sorted;
    the steps belong to the payouts after them (a CONSTANT table keyed here)."""
    ks = range(max(int(drawn_layers), 1), path.layer_count)
    p = np.array([W0 - _first_of_layer(path, k) for k in ks], dtype=np.float64)
    return np.sort(p[(p > p_lo) & (p < p_hi)])


# ---------------------------------------------------------------------------------------------------------
# every layer as rope (task 0174)
# ---------------------------------------------------------------------------------------------------------

SWITCH_EPS = 1e-9   # m: the leave point must lie this far above a layer's switch to cover it (as ``_stack_low``)


def layer_spans(path: Path) -> np.ndarray:
    """(n, 2): the stretch of the wound path each layer's rope is drawn over – from where the climb into it begins
    to where the climb out of it begins (the last layer to the end). They follow each other without a gap."""
    starts = np.array([layer_start(path, k) for k in range(path.layer_count + 1)], dtype=np.float64)
    return np.stack([starts[:-1], starts[1:]], axis=1)


SHOW_EARLY = 1e-3   # m: a full layer's own stretch shows at least this much before the moving rope leaves it


def layer_switches(path: Path) -> np.ndarray:
    """(n - 1,): for each layer below the top one, the length on the spool above which the rope that changes with
    the payout begins above it (the start of the next layer's own pieces, after the climb; as ``stack``)."""
    return np.array([_first_of_layer(path, k + 1) for k in range(path.layer_count - 1)], dtype=np.float64)


def layer_shows(path: Path) -> np.ndarray:
    """(n - 1,): for each layer below the top one, the length on the spool above which its own stretch is drawn as a
    whole: half way up the climb out of it (it is full from the climb's start on), and at least ``SHOW_EARLY`` before
    its switch. So it shows a little *before* the moving rope gives it up (both draw it for a moment: the same points,
    no gap even when the two read the payout a hair apart – 32-bit keys)."""
    spans = layer_spans(path)
    sw = layer_switches(path)
    return np.minimum(0.5 * (spans[:-1, 1] + sw), sw - SHOW_EARLY)


def shown_layers(path: Path, W0, p):
    """Bool (..., n - 1): which full layers are drawn as a whole after paying out p (W0 - p on the spool)."""
    left = np.asarray(W0, dtype=np.float64) - np.asarray(p, dtype=np.float64)
    return left[..., None] > layer_shows(path)


def drawn_from(path: Path, W0, p):
    """The length where the rope that changes with the payout begins (the start of the layer being paid out, with
    its climb). The same as ``stack(path, W0, p, 1)[0]``. Vectorised over p."""
    spans = layer_spans(path)
    left = np.asarray(W0, dtype=np.float64) - np.asarray(p, dtype=np.float64)
    past = left[..., None] - SWITCH_EPS > layer_switches(path)
    return (past * (spans[:-1, 1] - spans[:-1, 0])).sum(axis=-1) + spans[0, 0]


def turn_gaps(path: Path, L_lo: float = 0.0, L_hi: float | None = None, step: float | None = None,
              apart: float = 0.75):
    """How close the rope's middle comes to itself further along the path (at least ``apart`` of a turn further:
    the turns beside it in its layer and the layers below and above). Samples the path every ``step`` (default
    d / 4) from L_lo to L_hi; gives (L (m,), the smallest distance from each sample to any other sample at least
    ``apart`` turn away along the path (m,)). For small test spools: it compares every pair (O(m^2) in blocks)."""
    L_hi = path.total if L_hi is None else float(L_hi)
    d = path.spool.d
    step = d / 4.0 if step is None else float(step)
    L = np.arange(float(L_lo), L_hi + 0.5 * step, step)
    L = L[L <= L_hi + 1e-12]
    phi, a, r, _k = at(path, L)
    pts = xyz(phi, a, r)
    circ = 2.0 * math.pi * np.asarray(r, dtype=np.float64)          # one turn's length here
    out = np.full(len(L), np.inf)
    for s in range(0, len(L), 512):
        dd = np.linalg.norm(pts[s:s + 512, None, :] - pts[None, :, :], axis=-1)
        far = np.abs(L[s:s + 512, None] - L[None, :]) >= apart * circ[s:s + 512, None]
        dd = np.where(far, dd, np.inf)
        out[s:s + 512] = dd.min(axis=1)
    return L, out


# ---------------------------------------------------------------------------------------------------------
# volumes (a carousel's solid keeps the rope's volume)
# ---------------------------------------------------------------------------------------------------------

def ring_radii(spool: Spool) -> tuple[float, float]:
    """The inner and outer radius of the solid that stands for a carousel's full layers: the rope's innermost and
    outermost middle. (A spiral of pitch d fills exactly that ring at the density of square packing.)"""
    return spool.r_in + spool.d / 2.0, spool.r_out - spool.d / 2.0


def ring_volume(spool: Spool, layers) -> float:
    """The volume of the solid ring of ``layers`` full carousel layers (``ring_radii``, layers * d high). Times
    pi / 4 it is the volume of the rope those layers hold."""
    lo, hi = ring_radii(spool)
    return math.pi * (hi * hi - lo * lo) * np.asarray(layers, dtype=np.float64) * spool.d


def rope_volume(length, d: float):
    """The volume of a round rope: length * pi * d^2 / 4."""
    return np.asarray(length, dtype=np.float64) * math.pi * d * d / 4.0
