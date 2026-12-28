"""A typical sandy beach (task 0873a): dunes, dry beach, wet beach, sand bars under water and the falling bed – worked out
as the Outdoor tab's OWN data (a ``terrain.Terrain``: heights, paint, a plant layer's painting), so everything can be
changed by hand afterwards. There is no second format: the only thing kept besides is the list of choices (``Coast``), so
the window opens with them. No Blender.

**Whose beach.** Nobody's: an invented beach of the kind the southern North Sea has. No map, no measured profile of a real
place is in here.

**The frame.** x runs along the coast, **the sea lies towards +y**. ``s`` = metres from the dune foot towards the sea
(negative: into the dunes). Heights inside are metres above mean sea level ("+3 m"); the terrain and the scene count from the
beach at the origin – where the machine stands, on the dry beach – so that is z = 0 (``Coast.zero`` = its height above
mean sea level; ``Coast.world(level)`` turns a sea level into the scene's z).

**One function** (``height``) gives the ground at any x, y, on the terrain and beyond it: ``beyond`` draws the same coast on
to the left, the right and inland, so the terrain is no island in the sea.

**Where the numbers come from** (23 Dec 2026). None of the pages below could be opened from the machine this was written
on: the numbers marked (s) were read in a search service's summary of the page, not on the page; (g) = a guess that looks
right. Check a number at its source before anything is calculated with it – this makes a picture and a ground to drive on.

- Dune foot 3 m above mean sea level (s): "Duinvoet", iplo.nl/woordenlijst/duinvoet and DeltaExpertise.
- Dunes: high about 16 m, low about 8 m above mean sea level (s: averages of a mainland coast and of an island). Their front
  1 in 3, the hummocks and what lies behind (g).
- The land behind the dunes: nearly flat at 3.4 m above mean sea level, a farm track along it (g). Real fields there often lie
  lower, down to under the sea's level; here they stay above the highest water you can pick, because the app's sea is one
  level sheet and would show through a lower field.
- The gap through the dunes: 24 m of flat sand for a machine of 20 m, its floor at most 1 in 20 (g).
- Beach 100 – 200 m wide between dune foot and low water, its slope 1:35 – 1:60 on average (s: papers on the Holland
  coast) – default 140 m and 1:40.
- Tide: range about 1.6 m (s: Holland coast). High water +1.0 m, low water -0.7 m (g: they are not even round mean sea
  level).
- Under water: depth grows with the distance to the power 2/3 (the textbook equilibrium profile) from the wet beach's own
  slope; its factor 0.10 for fine sand (g). It meets the (s) slopes of 1:200 and flatter below about 8 m by itself.
- Up to three bars, the outer ones gone at about 8 m of water (s: "Nearshore sandbars", Coastal Wiki). How high they are and
  how far apart (g).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import numpy as np

from . import terrain as T

FORMAT = 1
FOOT = 3.0                       # m above mean sea level: the dune foot
HIGH, LOW = 1.0, -0.7            # m: high and low water
TIDES = {"LOW": LOW, "MIDDLE": 0.0, "HIGH": HIGH}
TIDE_WORDS = {"LOW": "low tide", "MIDDLE": "middle tide", "HIGH": "high tide", "TYPED": "the typed level"}
DUNES = {"NONE": 0.0, "LOW": 8.0, "HIGH": 16.0}       # the crests, m above mean sea level
BELT = {"NONE": 20.0, "LOW": 75.0, "HIGH": 130.0}     # m from the dune foot to the flat land behind the dunes
SILL = {"NONE": 0.0, "LOW": 0.8, "HIGH": 1.6}         # m: how far the gap's and the entrance's floor bulges on its way
FIELD = 3.4                      # m above mean sea level: the flat land behind the dunes
FARM = 14.0                      # m behind the dunes: the farm track's middle
INLAND_AT = 35.0                 # m behind the dunes: a machine's place inland
GAP = 24.0                       # m: the gap's flat width (a machine of 20 m and 2 m on each side)
GAP_TRACK = 5.5                  # m beside it: the middle of the entrance's track, when there is a gap
FRONT = 3.0                      # the dunes' front rises 1 in 3
DRY_LEAST = 20.0                 # m: the dry beach is never narrower (its slope 1 in 10)
DEAN = 0.10                      # depth = DEAN x distance^(2/3)
DEEPEST = 20.0                   # m under mean sea level: the bed falls no further
BARS = ((60.0, 0.75, 13.0), (180.0, 1.35, 26.0), (400.0, 1.35, 48.0))   # beyond low water (m), height (m), width (m)
EDGE = 30.0                      # m: over the last metres the bed runs out to one depth (``Coast.edge_depth``)
MOST = 1024.0                    # m: the longest side
STAND = 0.45                     # the origin's place on the dry beach: 0 dune foot … 1 high water
WAY = 7.0                        # m: the entrance's flat width between the dunes, without a gap
WAY_X = 34.0                     # m along the coast from the machine to the entrance
SHELLS = 1                       # the ground slot that becomes "Shells"
SAND, GRASS = 2, 0
FINE_POINTS = 700_000            # a terrain with more points than this at 0.5 m is made at 1 m
GRASS_LAYER, BUSH_LAYER = "Marram grass", "Dune bushes"

LIMITS = {"width": (40.0, 400.0), "slope": (10.0, 100.0), "sea": (20.0, 800.0), "along": (100.0, MOST), "land": (50.0, 300.0),
          "level": (-6.0, 2.5), "seed": (0, 100_000), "bars": (0, 3)}
WORDS = {"width": "The beach's width", "slope": "The wet beach's slope", "sea": "How far into the sea",
         "along": "The length along the coast", "land": "The land behind the dunes", "level": "The water level", "seed": "The number", "bars": "Sand bars"}


def _line(x, scale: float, octaves: int, seed: int, at: float = 0.0):
    """Noise along the coast alone (a function of x). A grid has the same x in every row: it is worked out once."""
    if np.ndim(x) == 2 and len(x) > 1 and np.array_equal(x[0], x[-1]):
        return np.broadcast_to(T.fbm(x[0], 0.0 * x[0] + at, scale, octaves, seed), x.shape)
    return T.fbm(x, 0.0 * x + at, scale, octaves, seed)


class CoastError(ValueError):
    """What cannot be made, in words for the user."""


@dataclass
class Coast:
    """The choices. ``width``: dune foot to low water; ``slope``: the wet beach falls 1 in this; ``sea``: metres beyond low
    water; ``along``: metres along the coast; ``tide``: a key of ``TIDES`` or "TYPED" (then ``level``, m above mean sea
    level); ``land``: metres of flat land behind the dunes; ``seed``: another beach of the same kind; ``entrance``: the way
    down through the dunes with its track; ``gap``: a gap as wide as a big machine, straight behind the machine's place – so one
    straight line goes from the sea bed to the field (``line``)."""
    dunes: str = "LOW"
    width: float = 140.0
    slope: float = 40.0
    bars: int = 2
    sea: float = 250.0
    along: float = 250.0
    tide: str = "MIDDLE"
    level: float = 0.0
    seed: int = 1
    land: float = 100.0
    entrance: bool = True
    gap: bool = True
    plants: bool = True
    beyond: bool = True
    at: tuple = (0.0, 0.0)          # the scene's x, y where the machine stands on it: the beach is laid round it
    notes: list = field(default_factory=list)

    def __post_init__(self):
        if self.dunes not in DUNES:
            raise CoastError("Dunes must be none, low or high")
        if self.tide not in TIDES and self.tide != "TYPED":
            raise CoastError("The water level must be low, middle or high tide, or typed")
        for k, (lo, hi) in LIMITS.items():
            v = getattr(self, k)
            if isinstance(v, bool) or not isinstance(v, (int, float, np.integer, np.floating)) or not math.isfinite(v):
                raise CoastError(f"{WORDS[k]} must be a number")
            if not lo <= v <= hi:
                raise CoastError(f"{WORDS[k]} goes from {lo:g} to {hi:g}")
            setattr(self, k, int(v) if k in ("seed", "bars") else float(v))
        try:
            self.at = tuple(float(v) for v in self.at)
        except (TypeError, ValueError):
            raise CoastError("The beach's place must be two numbers") from None
        if len(self.at) != 2 or not all(math.isfinite(v) and abs(v) < 1e6 for v in self.at):
            raise CoastError("The beach's place must be two numbers")
        self.notes = []
        least = self.wet + DRY_LEAST
        if self.width < least:
            self.notes.append(f"with a wet beach of 1 in {self.slope:g} the beach is at least {least:.0f} m wide: it is made so")
            self.width = least
        room = MOST - self.width - self.belt - self.sea
        if room < self.land:                                      # (first less sea, then less land)
            self.sea = max(LIMITS["sea"][0], self.sea - (self.land - room))
            self.land = min(self.land, MOST - self.width - self.belt - self.sea)
            self.notes.append(f"the ground is at most 1 km deep: it goes {self.sea:.0f} m into the sea")
        n = sum(at + w <= self.sea - EDGE for at, _h, w in BARS[:self.bars])
        if n < self.bars:
            self.notes.append(f"{n or 'none'} of the {self.bars} sand bars fit{'s' if n == 1 else ''} in {self.sea:.0f} m of sea"
                              if self.bars > 1 else f"the sand bar does not fit in {self.sea:.0f} m of sea")

    # ---- lengths across the beach (metres of s) ----------------------------------------------------------------------
    @property
    def belt(self) -> float:
        """The dunes' depth: dune foot to the flat land behind them."""
        return BELT[self.dunes]

    @property
    def open(self) -> bool:
        """There is a gap for a machine (without dunes there is nothing to go through)."""
        return bool(self.gap and self.dunes != "NONE")

    @property
    def wet(self) -> float:
        """The wet beach's width: high water to low water."""
        return (HIGH - LOW) * self.slope

    @property
    def dry(self) -> float:
        """The dry beach's width: dune foot to high water."""
        return self.width - self.wet

    @property
    def stand(self) -> float:
        """Where the origin is: metres from the dune foot, on the dry beach."""
        return STAND * self.dry

    @property
    def zero(self) -> float:
        """The origin's height above mean sea level = what the scene's z = 0 is."""
        return FOOT + (HIGH - FOOT) * STAND

    @property
    def sea_level(self) -> float:
        """The water, m above mean sea level."""
        return TIDES.get(self.tide, self.level)

    @property
    def edge_depth(self) -> float:
        """The bed's depth at the terrain's outer edge, m under mean sea level."""
        return self._edge(self.outer)

    @property
    def rect(self) -> tuple:
        """(x0, y0, x1, y1) asked for, in the scene's metres; the terrain rounds it out to whole tiles."""
        ax, ay = self.at
        return (ax - self.along / 2, ay - self.stand - self.belt - self.land,
                ax + self.along / 2, ay + self.width + self.sea - self.stand)

    @property
    def step(self) -> float:
        x0, y0, x1, y1 = self.rect
        return 0.5 if (x1 - x0) * (y1 - y0) * 4.0 <= FINE_POINTS else 1.0

    @property
    def tiles(self) -> tuple:
        t = T.TILE * self.step
        x0, y0, x1, y1 = self.rect
        return (math.floor(x0 / t), math.floor(y0 / t), math.ceil(x1 / t), math.ceil(y1 / t))

    @property
    def outer(self) -> float:
        """s at the terrain's outer edge, as made."""
        return self.tiles[3] * T.TILE * self.step - self.at[1] + self.stand

    def world(self, level: float | None = None) -> float:
        """The scene's z of a level above mean sea level (None: the water picked)."""
        return (self.sea_level if level is None else level) - self.zero

    def tide_of(self, z: float) -> float:
        """The level above mean sea level of a scene's z."""
        return z + self.zero

    # ---- the ground --------------------------------------------------------------------------------------------------
    def _own(self, x, y) -> tuple:
        """The scene's x, y counted from the machine's place."""
        return np.broadcast_arrays(np.asarray(x, float) - self.at[0], np.asarray(y, float) - self.at[1])

    def _sway(self, x):
        """Metres the whole beach lies further out or in along the coast – nought at the machine."""
        x = np.asarray(x, float)
        a = 7.0 * _line(x, 170.0, 2, 100 + self.seed) + 1.6 * _line(x, 34.0, 2, 200 + self.seed, 9.0)
        return a * T.smoothstep(4.0, 40.0, np.abs(x))

    def _bed(self, d):
        """The bed ``d`` metres beyond low water without bars, m above mean sea level: starts with the wet beach's slope."""
        r = 2.0 / 3.0 * DEAN * self.slope                     # the cube root of the place where the curve has that slope
        c = np.cbrt(np.maximum(d, 0.0) + r ** 3)
        return np.maximum(LOW - DEAN * (c * c - r * r), -DEEPEST)

    def _edge(self, s) -> float:
        return float(-self._bed(np.asarray(s - self.width)))

    def _bars(self, x, d):
        out = np.zeros(np.broadcast(x, d).shape)
        for k, (at, high, wide) in enumerate(BARS[:self.bars]):
            if at + wide > self.sea - EDGE:
                continue
            grow = 1.0 + 0.25 * k
            mid = at + 9.0 * grow * _line(x, 150.0, 2, 300 + 7 * k + self.seed)          # it winds along the coast
            much = 1.0 + 0.45 * _line(x, 90.0, 2, 400 + 7 * k + self.seed, 5.0)         # with lower places
            # the crest: gentle on the sea's side, steeper to the land; the trough on the land's side of it
            e = d - mid
            w = np.where(e > 0, wide, 0.62 * wide)
            crest = 1.0 / (1.0 + (e / w) ** 2) ** 2
            q = (e + 1.55 * wide) / (0.62 * wide)
            trough = 1.0 / (1.0 + q * q) ** 2
            out = out + high * much * (crest - 0.42 * trough)
        return out * T.smoothstep(0.0, 18.0, d)

    def _dunes(self, x, t):
        """The land ``t`` metres behind the dune foot (t >= 0), m above mean sea level, without the entrance."""
        k = self.seed
        if self.dunes == "NONE":
            return FOOT + (FIELD - FOOT) * T.smoothstep(0.0, 14.0, t)
        high = DUNES[self.dunes] - FOOT
        long = FRONT * high
        back = 0.42 * high                                         # the dune land behind the first row
        row = 1.0 + 0.30 * _line(x, 60.0, 3, 510 + k, 3.0)                 # crests and low places
        up = np.clip(t / long, 0.0, 1.0)
        up = up * (1.0 + 0.55 * up * (1.0 - up))                   # steep from the foot, round at the top
        down = T.smoothstep(1.15 * long, 2.9 * long, t)
        body = high * row * up * (1.0 - down) + back * down
        # hummocks: the grass catches the sand in heaps with sharp tops and hollows between
        n = T.fbm(x, t, 17.0 + 0.5 * high, 4, 520 + k)
        fine = T.fbm(x, t, 5.5, 3, 530 + k)
        lump = (0.62 - 1.7 * np.abs(n)) * 0.24 * high + 0.42 * fine
        return FOOT + np.maximum(body + lump * T.smoothstep(0.0, 0.7 * long, t), 0.02 * np.minimum(t, 10.0))

    def _land(self, x, t):
        """The dunes and the flat land behind them, ``t`` metres behind the dune foot, without the entrance and the gap."""
        flat = FIELD + 0.12 * T.fbm(x, t, 45.0, 3, 540 + self.seed)
        k = T.smoothstep(0.68 * self.belt, self.belt, t)
        return self._dunes(x, t) * (1.0 - k) + flat * k

    def way(self, t):
        """The entrance's middle line: x at ``t`` metres behind the dune foot (a slight bend: the wind has no way in)."""
        t = np.asarray(t, float)
        if self.open:                                              # beside the machine's way, in the same gap
            return np.full(t.shape, GAP / 2 + GAP_TRACK)
        return WAY_X + self._way_shift + 6.0 * T.smoothstep(4.0, 60.0, t) * (1 if self.seed % 2 else -1)

    @property
    def _way_shift(self) -> float:
        return float((self.seed * 7) % 9 - 4)

    def _way_height(self, t):
        """The floor of the gap and the entrance: from the dune foot over a low bulge to the land behind."""
        u = np.clip(t / self.belt, 0.0, 1.0)
        return FOOT + (FIELD - FOOT) * T.smoothstep(0.0, 1.0, u) + SILL[self.dunes] * np.sin(math.pi * u) ** 2

    def _beside(self, x, t):
        """Metres beside the open floor through the dunes (0 and less: on it); far away when they are closed."""
        if self.open:
            right = GAP / 2 + (GAP_TRACK + WAY / 2 if self.entrance else 0.0)
            return np.maximum(-GAP / 2 - x, x - right)
        if self.entrance:
            return np.abs(x - self.way(t)) - WAY / 2
        return np.full(np.shape(x), 1e6)

    def level_at(self, x, y):
        """The ground at the scene's (x, y), m above mean sea level."""
        x, y = self._own(x, y)
        if x.ndim == 0:                                            # one place
            return self.level_at(np.reshape(x, 1) + self.at[0], np.reshape(y, 1) + self.at[1])[0]
        s = np.asarray(y + self.stand - self._sway(x))
        dry = FOOT + (HIGH - FOOT) * np.clip(s / self.dry, 0.0, 1.0)
        wet = np.clip(s - self.dry, 0.0, self.wet) / self.slope
        d = s - self.width
        z = np.array(dry - wet)
        # what the wind and the tide leave: low ridges on the dry beach, a shallow gully along the wet one
        on = (s > 0) & (s < self.width)
        if on.any():
            z[on] += 0.07 * T.fbm(x[on], s[on], 9.0, 3, 600 + self.seed) * T.smoothstep(0.0, 6.0, s[on]) * (
                1.0 - T.smoothstep(self.dry, self.width, s[on])) * T.smoothstep(2.0, 12.0, np.abs(x[on]) + np.abs(y[on]))
        g = (s - self.dry - 0.42 * self.wet) / (0.13 * self.wet)
        z = z - 0.16 * (1.0 + _line(x, 45.0, 2, 610 + self.seed)) / (1.0 + g * g) ** 2
        sea = d > 0
        if sea.any():
            z = np.where(sea, self._bed(d) + self._bars(x, d), z)
        land = s < 0
        if land.any():
            t, xl = -s[land], x[land]
            h = self._land(xl, t)
            if self.entrance or self.open:
                w = self._way_height(t)
                w = w + (h - w) * T.smoothstep(0.85 * self.belt, 1.15 * self.belt, t)      # out into the field
                side = 1.5 + 2.4 * np.maximum(h - w, 0.0)          # its sides 1 in 2.4
                h = w + (h - w) * T.smoothstep(0.0, side, self._beside(xl, t))
            z[land] = h
        # the outer edge: one depth, where the sea bed beyond it lies
        out = self.outer
        k = T.smoothstep(out - EDGE, out - 2.0 * self.step, y + self.stand)
        return z + (-self.edge_depth - z) * k

    def height(self, x, y):
        """The ground at the scene's (x, y) in the scene's z."""
        return self.level_at(x, y) - self.zero

    # ---- its grounds -------------------------------------------------------------------------------------------------
    def grounds(self, x, y):
        """(slots, …) shares of the eight ground slots: sand; grass between the dunes' sand; shells where the last high
        waters left them."""
        x, y = self._own(x, y)
        s = np.asarray(y + self.stand - self._sway(x))
        k = self.seed
        out = np.zeros((T.SLOTS,) + x.shape)
        land = s < 0
        if land.any():
            xl, t = x[land], -s[land]
            n = T.fbm(xl, y[land], 11.0, 4, 700 + k)
            tuft = T.fbm(xl, y[land], 3.6, 2, 705 + k)
            if self.dunes == "NONE":
                grass = T.smoothstep(1.0, 13.0, t + 9.0 * n)
            else:
                # small patches between the sand: from afar, where no blade of grass is drawn, they are the grass
                grass = T.smoothstep(2.0, 12.0, t) * (0.30 + 0.35 * n + 1.3 * tuft)
            grass = np.clip(grass * T.smoothstep(0.0, 4.0, self._beside(xl, t)), 0.0, 0.85)
            field = T.smoothstep(0.80 * self.belt, self.belt + 4.0, t + 14.0 * n)          # the meadow behind
            out[GRASS][land] = grass + (1.0 - grass) * field
        beach = (s >= 0) & (s < self.width)
        if beach.any():
            # the lines the water left: at high water, and an older, higher one; broken, never a stripe
            shells = np.zeros(x.shape)
            for at, wide, much in ((self.dry - 1.0, 3.2, 1.3), (0.72 * self.dry, 1.8, 0.8)):
                near = 1.0 - np.abs(s - at - 3.0 * _line(x, 22.0, 3, 710 + k, at)) / wide
                on = near > 0
                shells[on] += much * near[on] * np.clip(0.50 + 2.0 * T.fbm(x[on], y[on], 6.0, 3, 720 + k), 0.0, 1.0)
            out[SHELLS] = np.where(beach, np.clip(shells, 0.0, 0.75), 0.0)
        out[SAND] = np.maximum(1.0 - out[GRASS] - out[SHELLS], 0.0)
        return out

    def wet_at(self, x, y, z):
        """0 … 1: how wet the falling tide left the beach at (x, y), its ground at the scene's ``z`` – soaked at the
        water, drying towards the high-water line, the gully still full of it."""
        x, y = self._own(x, y)
        s = np.asarray(y + self.stand - self._sway(x))
        out = np.zeros(x.shape)
        level = self.sea_level
        top = max(HIGH + 0.05, level + 0.1)
        on = (s > 0) & (s < self.width + 60.0)
        if on.any():
            h = np.broadcast_to(z, x.shape)[on] + self.zero
            n = T.fbm(x[on], y[on], 7.0, 3, 740 + self.seed)
            w = 1.0 - np.clip((h + 0.22 * n - level) / (top - level), 0.0, 1.0)
            g = (s[on] - self.dry - 0.42 * self.wet) / (0.16 * self.wet)
            out[on] = np.clip(1.25 * w + 0.35 * (w > 0) / (1.0 + g * g) ** 2, 0.0, 1.0)
        return out

    def plants_at(self, x, y):
        """(grass, bushes) 0 … 1: marram grass on the dunes, thickest on the first row; low bushes in the hollows behind."""
        x, y = self._own(x, y)
        s = np.asarray(y + self.stand - self._sway(x))
        grass, bush = np.zeros(x.shape), np.zeros(x.shape)
        land = s < 0
        if not land.any():
            return grass, bush
        x, y, t, k = x[land], y[land], -s[land], self.seed
        g = np.clip(0.72 + 1.3 * T.fbm(x, y, 8.0, 3, 800 + k), 0.0, 1.0) * T.smoothstep(1.0, 7.0, t)
        long = FRONT * max(DUNES[self.dunes] - FOOT, 4.0)
        b = np.clip(2.4 * T.fbm(x, y, 21.0, 3, 810 + k) - 0.15, 0.0, 1.0) * T.smoothstep(1.2 * long, 2.0 * long, t)
        free = T.smoothstep(0.5, 3.0, self._beside(x, t)) * T.smoothstep(self.belt - 2.0, self.belt - 14.0, t)
        g, b = g * free, b * free
        grass[land], bush[land] = g, b
        return grass, bush

    def track(self) -> list:
        """The entrance's hard track: (x, y) points from the farm track (its first point lies on it) down onto the beach."""
        if not self.entrance:
            return []
        ts = [0.8 * self.belt, 0.55 * self.belt, 0.3 * self.belt, 4.0, -min(10.0, 0.4 * self.dry)]
        x = [float(self.way(np.asarray(max(t, 0.0)))) for t in ts]
        down = [(a + self.at[0], float(-t - self.stand + self._sway(np.asarray(a))) + self.at[1]) for a, t in zip(x, ts)]
        return [(down[0][0], self.farm()[0][1])] + down

    def farm(self) -> list:
        """The farm track along the land behind the dunes: (x, y) points from one side of the terrain to the other."""
        x0, _y0, x1, _y1 = (v * T.TILE * self.step for v in self.tiles)
        y = self.at[1] - self.stand - self.belt - FARM
        return [(float(x), y) for x in np.linspace(x0 - 1.0, x1 + 1.0, 5)]

    def line(self, depth: float = 1.0) -> list:
        """A straight line to drive or to lay along (task 0879): (x, y) on the field behind the dunes, at the machine's place
        on the beach, and where the water is ``depth`` m deep – through the gap when there is one."""
        return [self.place("INLAND"), self.at, self._deep(depth)]

    # ---- places for a machine ----------------------------------------------------------------------------------------
    def place(self, where: str) -> tuple:
        """(x, y) of a machine's middle: "DRY" (where the beach was laid round it), "WATER_LINE", "IN_WATER" (about 1 m
        of water), "INLAND" (on the flat land behind the dunes, past the farm track)."""
        if where == "DRY":
            return self.at
        if where == "INLAND":
            return self.at[0], self.at[1] - self.stand - self.belt - INLAND_AT
        return self._deep({"WATER_LINE": 0.0, "IN_WATER": 1.0}[where])

    def _deep(self, depth: float) -> tuple:
        y = self.at[1] + np.arange(-self.stand, self.outer - self.stand - EDGE, 0.25)
        z = self.level_at(np.full(len(y), self.at[0]), y)
        ok = np.flatnonzero(z <= self.sea_level - depth)
        if not len(ok):
            raise CoastError(f"There is no place with {depth:g} m of water: go further into the sea")
        return self.at[0], float(y[ok[0]])

    # ---- keeping ----------------------------------------------------------------------------------------------------
    def to_data(self) -> dict:
        d = asdict(self)
        del d["notes"]
        return {"format": FORMAT, **d}

    @classmethod
    def from_data(cls, d: dict) -> "Coast":
        """Read back; what a newer app added is left out, a broken one is refused in words."""
        if not isinstance(d, dict):
            raise CoastError("The beach's choices could not be read")
        known = {k: d[k] for k in cls.__dataclass_fields__ if k != "notes" and k in d}
        return cls(**known)


def make(c: Coast, put=None) -> T.Terrain:
    """The beach as a terrain. ``put`` (a flat terrain of ``c.tiles`` at ``c.step``) is filled instead of a new one."""
    t = put if put is not None else T.Terrain(step=c.step, tiles=c.tiles)
    X, Y = t.grid(t.whole())
    t.base[...] = c.height(X, Y)
    t.paint[...] = c.grounds(X, Y)
    t.set_slot(SHELLS, name="Shells")
    t.refresh_all()
    t.version += 1
    return t


# ---------------------------------------------------------------------------------------------------- beyond the terrain

FAR_ALONG, FAR_INLAND = 2500.0, 1800.0
RIM = 8                          # points in under the terrain's edge


def _out(first: float, far: float, grow: float = 1.2) -> np.ndarray:
    """Distances from the terrain's edge outwards, growing."""
    out, at, st = [], 0.0, first
    while at < far:
        at += st
        out.append(at)
        st *= grow
    return np.array(out)


@dataclass
class Beyond:
    """The same coast on a grid that gets coarser away from the terrain, with a hole where the terrain lies: ``xs`` /
    ``ys``, ``z`` and ``shares`` on (rows, columns), ``quads`` (n, 4) point numbers, ``rim`` = the points on the terrain's
    edge."""
    xs: np.ndarray
    ys: np.ndarray
    z: np.ndarray
    shares: np.ndarray
    quads: np.ndarray
    rim: np.ndarray


def beyond(c: Coast, rect) -> Beyond:
    """The coast left and right of ``rect`` (the terrain as made) and inland of it. Under water it ends with the terrain's
    outer edge: there the sea bed goes on."""
    x0, y0, x1, y1 = rect
    st = 1.0                                         # (at 0.5 m every other point of the edge)
    gx, gy = _out(st, FAR_ALONG), _out(st, FAR_INLAND)
    mx = x0 + st * np.arange(int(round((x1 - x0) / st)) + 1)
    my = y0 + st * np.arange(int(round((y1 - y0) / st)) + 1)
    xs = np.concatenate([x0 - gx[::-1], mx, x1 + gx])
    ys = np.concatenate([y0 - gy[::-1], my])
    ny, nx = len(ys), len(xs)
    i0, i1, j0 = len(gx), len(gx) + len(mx) - 1, len(gy)
    J, I = np.mgrid[0:ny - 1, 0:nx - 1]
    keep = ~((I >= i0) & (I < i1) & (J >= j0))
    a = (J * nx + I)[keep]
    quads = np.stack([a, a + 1, a + nx + 1, a + nx], 1).astype(np.int32)
    on = np.zeros((ny, nx), bool)
    on[j0, i0:i1 + 1] = True
    on[j0:, [i0, i1]] = True
    # what lies under the terrain is not worked out (a million points), but for a rim: the grounds blend over a few points
    under = np.zeros((ny, nx), bool)
    under[j0 + RIM:, i0 + RIM:i1 + 1 - RIM] = True
    at = np.flatnonzero(~under)
    x, y = xs[at % nx], ys[at // nx]
    z, shares = np.zeros(ny * nx), np.zeros((T.SLOTS, ny * nx))
    z[at], shares[:, at] = c.height(x, y), c.grounds(x, y)
    return Beyond(xs, ys, z.reshape(ny, nx), shares.reshape(T.SLOTS, ny, nx), quads, np.flatnonzero(on.ravel()))


def summary(c: Coast) -> str:
    """The beach in a line of words."""
    d = {"NONE": "no dunes", "LOW": "low dunes", "HIGH": "high dunes"}[c.dunes]
    tide = TIDE_WORDS[c.tide]
    b = f", {c.bars} sand bar{'s' if c.bars != 1 else ''}" if c.bars else ""
    return f"{d}, beach {c.width:.0f} m wide{b}, {tide} (number {c.seed})"
