"""Waters that look different (task 1035i): what is dissolved and what floats in a water gives its colour by depth, how far
one sees the bed and how clear it is. No Blender. Hand-over note ``tasks/1035/i-API.md``, sources ``tasks/1035/REF-i.md``.

``KINDS`` = nineteen waters, each a :class:`Stuff` (what is in a litre of it), never a colour. ``optics(stuff)`` works out,
wavelength by wavelength (400 … 700 nm), what the eye gets of it: ``deep`` = the colour of water so deep that no bed shows,
``down`` / ``up`` = what a metre takes off the light on its way to the bed and back, ``secchi`` = the depth (m) at which a
white disc is lost from sight – the "clarity in metres" a user types (``with_clarity``). ``seen(optics, bed, depth)`` = the
colour over a bed: white sand turns shallow clear water turquoise by itself.

``mix`` (two waters that meet: what is in them mixes, never their colours), ``along`` (one river from clear to dark),
``plume`` (a river's water in the water it ends in), ``shelter`` (where the wind does not reach), ``guess`` (the water of a
place, with its reason in words), ``Pick`` = what a body of water keeps: kind, clarity typed, what lies on it; as one short
text (``core/water.py``'s ``look``; "" = the water as it always was).

Units: m, g/m3 (= mg/l) of mineral grains, mg/m3 of chlorophyll, 1/m of absorption; colours are linear RGB (sRGB's).
"""

from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass, field, replace

import numpy as np

# ---------------------------------------------------------------------------------------- the measured tables (every 10 nm)

NM = np.arange(400.0, 701.0, 10.0)
# pure water's absorption, 1/m: Mason, Cone and Fry 2016 up to 550 nm, Pope and Fry 1997 from there
WATER_A = np.array((
    0.00222, 0.00266, 0.00312, 0.00376, 0.00522, 0.00808, 0.00909, 0.0103, 0.01214, 0.0146, 0.02073, 0.033, 0.03917, 0.04242,
    0.04754, 0.05629, 0.0619, 0.0695, 0.0896, 0.1351, 0.2224, 0.2644, 0.2755, 0.2916, 0.318, 0.34, 0.41, 0.439, 0.465, 0.516,
    0.624))
WATER_BB = 0.00251 * (440.0 / NM) ** 4.32                         # sea water scatters back so much (Morel 1974), 1/m
# algae's absorption, 1 at 440 nm (the shape of Ciotti and Cullen 2002)
ALGAE_A = np.array((
    0.673, 0.767, 0.861, 0.95, 1.0, 0.945, 0.872, 0.796, 0.71, 0.657, 0.56, 0.434, 0.341, 0.276, 0.235, 0.191, 0.144, 0.112,
    0.113, 0.112, 0.101, 0.109, 0.127, 0.145, 0.149, 0.148, 0.244, 0.42, 0.394, 0.164, 0.035))
# the eye (CIE 1931, 2 degrees) under daylight D65
_CMF = np.array((
    (0.0143, 0.0004, 0.0679), (0.0435, 0.0012, 0.2074), (0.1344, 0.004, 0.6456), (0.2839, 0.0116, 1.3856),
    (0.3483, 0.023, 1.7471), (0.3362, 0.038, 1.7721), (0.2908, 0.06, 1.6692), (0.1954, 0.091, 1.2876), (0.0956, 0.139, 0.813),
    (0.032, 0.208, 0.4652), (0.0049, 0.323, 0.272), (0.0093, 0.503, 0.1582), (0.0633, 0.71, 0.0782), (0.1655, 0.862, 0.0422),
    (0.2904, 0.954, 0.0203), (0.4334, 0.995, 0.0087), (0.5945, 0.995, 0.0039), (0.7621, 0.952, 0.0021), (0.9163, 0.87, 0.0017),
    (1.0263, 0.757, 0.0011), (1.0622, 0.631, 0.0008), (1.0026, 0.503, 0.0003), (0.8544, 0.381, 0.0002), (0.6424, 0.265, 0.0),
    (0.4479, 0.175, 0.0), (0.2835, 0.107, 0.0), (0.1649, 0.061, 0.0), (0.0874, 0.032, 0.0), (0.0468, 0.017, 0.0),
    (0.0227, 0.0082, 0.0), (0.0114, 0.0041, 0.0)))
_D65 = np.array((
    82.75, 91.49, 93.43, 86.68, 104.86, 117.01, 117.81, 114.86, 115.92, 108.81, 109.35, 107.8, 104.79, 107.69, 104.41, 104.05,
    100.0, 96.33, 95.79, 88.69, 90.01, 89.6, 87.7, 83.29, 83.7, 80.03, 80.21, 82.28, 78.28, 69.72, 71.61))
_XYZ_RGB = np.array(((3.2406, -1.5372, -0.4986), (-0.9689, 1.8758, 0.0415), (0.0557, -0.2040, 1.0570)))
_W = (_CMF * _D65[:, None]) @ _XYZ_RGB.T
_W = _W / _W.sum(axis=0)                                          # a white thing comes out as (1, 1, 1)

SUN_IN_WATER = 0.87                # the sun some 50 degrees up runs so steeply under water (cosine)
LEAST = 2e-4                       # no colour is darker than this (a blue sea's red is out of what a screen can show)
CLEAREST = 80.0                    # m: no water on earth is clearer (Secchi: Blue Lake, New Zealand; Weddell Sea)
CLARITY = (0.03, CLEAREST)         # m: what may be typed


def rgb(spectrum) -> np.ndarray:
    """A reflecting spectrum (last axis = ``NM``) in daylight as linear RGB."""
    return np.maximum(np.asarray(spectrum, float) @ _W, LEAST)


# --------------------------------------------------------------------------------------------------------- what is in it

@dataclass(frozen=True)
class Stuff:
    """What a water holds: ``algae`` (mg/m3 chlorophyll), ``silt`` (g/m3 of clay, sand, soil: brown), ``flour`` (g/m3 of rock
    ground by a glacier: pale, hardly takes light), ``brown`` (1/m at 440 nm: peat and leaf water, dissolved), ``red`` (1/m at
    500 nm: the red life of salt pans)."""
    algae: float = 0.0
    silt: float = 0.0
    flour: float = 0.0
    brown: float = 0.0
    red: float = 0.0

    def times(self, k: float) -> "Stuff":
        return Stuff(*(max(float(v), 0.0) * float(k) for v in self.values()))

    def values(self) -> tuple:
        return (self.algae, self.silt, self.flour, self.brown, self.red)


def mix(a: Stuff, b: Stuff, share: float) -> Stuff:
    """``share`` of ``b`` in ``a``: what is in them mixes by volume (the colour in between is then not halfway)."""
    s = min(max(float(share), 0.0), 1.0)
    return Stuff(*((1.0 - s) * x + s * y for x, y in zip(a.values(), b.values())))


def _iop(v: np.ndarray):
    """(absorption, scattering back, all scattering) per wavelength of n waters, ``v`` = n x 5 (``Stuff.values``)."""
    algae, silt, flour, brown, red = (np.maximum(v[:, i:i + 1], 0.0) for i in range(5))
    a = (WATER_A + 0.06 * algae ** 0.65 * ALGAE_A                                       # Prieur and Sathyendranath 1981
         + 0.0070 * np.maximum(algae - 10.0, 0.0) * np.exp(-((NM - 622.0) / 26.0) ** 2)  # the blue-greens of a bloom (Simis 2005)
         + silt * (0.016 * np.exp(-0.0105 * (NM - 443.0)) + 0.003)                       # Babin et al. 2003, the pale side of it; grey: guess
         + flour * 0.0045 * np.exp(-0.011 * (NM - 443.0))                               # guess: ground rock, no soil in it
         + brown * np.exp(-0.016 * (NM - 440.0))
         + red * (np.exp(-((NM - 500.0) / 28.0) ** 2) + 0.85 * np.exp(-((NM - 535.0) / 22.0) ** 2)
                  + 0.3 * np.exp(-((NM - 465.0) / 28.0) ** 2)))
    b_algae = 0.416 * algae ** 0.766                                                    # Morel and Maritorena 2001
    back = np.clip(0.002 + 0.01 * (0.5 - 0.25 * np.log10(np.maximum(algae, 0.02))), 0.004, 0.012)
    back = back + 0.014 * np.clip((algae - 20.0) / 100.0, 0.0, 1.0)                     # gas in the cells of a bloom: guess
    b_min = 0.5 * silt * (550.0 / NM) ** 0.3 + 0.9 * flour * (550.0 / NM) ** 0.7         # Babin 2003: 0.5 m2/g; flour: guess
    bb = WATER_BB + b_algae * back * (550.0 / NM) ** 0.5 + 0.019 * b_min                # Petzold: 1.9 % goes back
    b = 2.0 * WATER_BB + b_algae + b_min
    return a, bb, b


@dataclass(frozen=True)
class Optics:
    """What the eye gets of a water: ``deep`` = its own colour, no bed in sight (a surface that throws so much daylight
    back); ``down`` / ``up`` = 1/m, what the light loses on its way to the bed / back up along its path; ``glow`` = its colour
    with light in it (a thin crest, and seen from inside); ``secchi`` = its clarity (m); ``sight`` = how far a diver sees a dark
    thing (m)."""
    deep: tuple
    down: tuple
    up: tuple
    glow: tuple
    secchi: float
    sight: float


def _work_out(v: np.ndarray):
    a, bb, b = _iop(np.atleast_2d(np.asarray(v, float)))
    k = a + bb
    u = bb / k
    under = (0.089 + 0.1245 * u) * u                                                    # Lee et al. 2002
    above = 0.52 * under / (1.0 - 1.7 * under)                                          # Lee et al. 1998: through the surface
    deep = rgb(math.pi * above)
    way_up = 1.04 * np.sqrt(1.0 + 5.4 * u)
    kd = (1.0 + 0.005 * 30.0) * a + 4.2 * (1.0 - 0.52 * np.exp(-10.8 * a)) * bb         # Lee et al. 2005 / 2013
    total = kd + k * way_up
    # what a metre takes, per colour: fitted on what comes back from a white bed, over the depths where half of it is gone
    d = np.geomspace(0.004, 6.0, 40)[None, :] / total.min(axis=1)[:, None]              # n x depths
    back = np.exp(-total[:, None, :] * d[:, :, None])                                   # n x depths x wavelengths
    t = back @ _W
    w = np.where(t > 0.03, t * np.clip(1.0 - t, 0.0, 1.0), 0.0) + 1e-12
    both = (w * -np.log(np.clip(t, 1e-9, 1.0)) / d[:, :, None]).sum(1) / w.sum(1)
    mid = np.argmin(np.abs(t - 0.45), axis=1)                                           # n x 3: where about half is left
    at = np.exp(-total[:, None, :] * np.take_along_axis(d, mid, 1)[:, :, None]) * np.abs(_W.T)[None]
    part = (at * kd[:, None, :]).sum(2) / (at * total[:, None, :]).sum(2)               # the way down's part of it
    both = np.clip(both, 1e-3, 1e4)
    # peat and leaf water takes blue, then green: what is left is a red no screen has. An eye and a film see brown, so the green
    # goes with the red at last
    tea = both[:, 2] > both[:, 1]
    # Strong dissolved colour still leaves an amber band over pale stones.
    # Gradual screen gamut limit so that a tributary never draws a line.
    limit = 1.45 + 1.40 * np.clip((np.atleast_2d(v)[:, 3] - 5.) / 30., 0., 1.)
    both[:, 1] = np.where(tea, np.minimum(both[:, 1], limit * both[:, 0]), both[:, 1])
    down, up = both * part, both * (1.0 - part)
    clearest = kd.min(axis=1)
    rrs = above[np.arange(len(kd)), np.argmin(kd, axis=1)]
    secchi = np.log(np.maximum(np.abs(0.14 - rrs), 0.02) / 0.013) / (2.5 * clearest)    # Lee et al. 2015
    sight = 4.8 / (a + b)[:, 15]                                                        # Davies-Colley 1988: a black disc
    glow = 1.0 - (1.0 - np.minimum(deep, 0.95)) ** 3.5
    return deep, down, up, glow, secchi, sight


@functools.lru_cache(maxsize=512)
def optics(stuff: Stuff) -> Optics:
    d, kd, ku, g, s, h = _work_out(np.array([stuff.values()]))
    t = lambda x: tuple(float(c) for c in x[0])                                         # noqa: E731
    return Optics(t(d), t(kd), t(ku), t(g), float(s[0]), float(h[0]))


def many(values) -> tuple:
    """``(deep, down, up, secchi)`` of n waters at once (n x 5 numbers, ``Stuff.values``): a map's points. What differs by less
    than 1 % is one water: a map of half a million points has a few hundred."""
    v = np.round(np.log(np.maximum(np.atleast_2d(np.asarray(values, float)), 0.0) + 1e-3) * 100.0).astype(np.int64)
    one, back = np.unique(v, axis=0, return_inverse=True)
    one = np.maximum(np.exp(one / 100.0) - 1e-3, 0.0)
    got = [_work_out(one[i:i + 2048]) for i in range(0, len(one), 2048)]                # (a map that is all different: bit by bit)
    d, kd, ku, s = (np.concatenate([g[k] for g in got])[back.ravel()] for k in (0, 1, 2, 4))
    return d, kd, ku, s


def left(o: Optics, depth, slant: float = 1.0):
    """The share of daylight (RGB) that goes down to the bed at ``depth`` m and comes back up to an eye that looks through the
    water at a slant (the cosine under water; 1 = straight down)."""
    d = np.asarray(depth, float)[..., None]
    return np.exp(-(np.asarray(o.down) + np.asarray(o.up) / max(float(slant), 0.05)) * np.maximum(d, 0.0))


def seen(o: Optics, bed, depth, slant: float = 1.0) -> np.ndarray:
    """The colour (linear RGB) of water ``depth`` m deep over a bed of the colour ``bed`` (Lee et al. 1998's form)."""
    t = left(o, depth, slant)
    return np.asarray(o.deep) * (1.0 - t) + np.asarray(bed, float) * t


def bed_shows_to(o: Optics, least: float = 0.02) -> float:
    """The depth (m) under which no bed shows: less than ``least`` of the light comes back from it in every colour."""
    return -math.log(least) / min(d + u for d, u in zip(o.down, o.up))


PURE = Stuff()


@functools.lru_cache(maxsize=512)
def with_clarity(stuff: Stuff, secchi: float) -> Stuff:
    """The same water, clearer or murkier: all that is in it x one factor, so that a white disc is lost at ``secchi`` m. Asked
    for clearer than water can be: pure water."""
    want = min(max(float(secchi), CLARITY[0]), CLEAREST)
    base = stuff if any(stuff.values()) else Stuff(algae=0.05, silt=0.02, brown=0.005)
    lo, hi = 1e-6, 1.0
    while optics(base.times(hi)).secchi > want and hi < 1e7:
        lo, hi = hi, hi * 4.0
    if optics(base.times(lo)).secchi <= want:
        return PURE
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        if optics(base.times(mid)).secchi > want:
            lo = mid
        else:
            hi = mid
    return base.times(math.sqrt(lo * hi))


# ----------------------------------------------------------------------------------------------------------- the waters

BEDS = {                                     # what lies under a water, its colour when wet (linear RGB)
    "white sand": (0.62, 0.55, 0.43), "sand": (0.27, 0.21, 0.135), "gravel": (0.17, 0.155, 0.13), "rock": (0.11, 0.105, 0.095),
    "mud": (0.055, 0.044, 0.030), "peat": (0.030, 0.021, 0.014), "weed": (0.030, 0.050, 0.014), "salt": (0.68, 0.66, 0.62),
    "pool": (0.47, 0.66, 0.70),
}


@dataclass(frozen=True)
class Cover:
    """What lies on a water, 0 … 1 each: ``foam`` (streaks along the wind), ``duckweed`` (1 = closed), ``leaves``, ``pollen``,
    ``oil`` (a thin film), ``scum`` (algae that float up), ``ice`` (0 none, up to 0.5 thin and dark, 1 thick, white, snow on it)."""
    foam: float = 0.0
    duckweed: float = 0.0
    leaves: float = 0.0
    pollen: float = 0.0
    oil: float = 0.0
    ice: float = 0.0
    scum: float = 0.0

    def any(self) -> bool:
        return any(v > 0.0 for v in vars(self).values())


COVERS = tuple(Cover.__dataclass_fields__)


@dataclass(frozen=True)
class Kind:
    id: str
    title: str
    what: str
    stuff: Stuff
    clear: tuple                             # (from, to) m: the Secchi depths measured in such waters (REF-i.md)
    bed: str                                 # what usually lies under it (``BEDS``)
    cover: Cover = Cover()
    froth: tuple = (0.80, 0.82, 0.80)        # its foam's colour: white, or yellow where there is much life or peat in it
    sea: bool = False


_K = Kind
KINDS = {k.id: k for k in (
    _K("SPRING", "Mountain spring", "Ground water that filtered through rock: every stone shows, blue where it is deep",
       Stuff(algae=0.05, silt=0.04, flour=0.06, brown=0.008), (20, 80), "gravel"),
    _K("GLACIER", "Glacier milk", "Melt water full of ground rock: pale turquoise and grey, no bed after half a metre",
       Stuff(algae=0.3, silt=0.8, flour=14.0, brown=0.02), (0.2, 3), "gravel"),
    _K("ALPINE", "Alpine lake", "A cold, deep lake with little life in it: green at the shore, dark blue-green beyond",
       Stuff(algae=0.7, silt=0.25, flour=0.12, brown=0.045), (6, 18), "gravel"),
    _K("PEAT", "Peat water", "Moor and forest water, brown as tea and yet clear: stones look golden, then it is black",
       Stuff(algae=2.0, silt=0.8, brown=40.0), (0.6, 2.5), "gravel", Cover(foam=0.10), (0.66, 0.58, 0.42)),
    _K("RIVER", "Lowland river", "A large river on its usual days: grey-green and dull",
       Stuff(algae=9.0, silt=15.0, brown=0.5), (0.4, 1.5), "sand", froth=(0.70, 0.68, 0.58)),
    _K("FLOOD", "River in flood", "High water that carries the fields with it: brown as milk coffee",
       Stuff(algae=3.0, silt=420.0, brown=1.0), (0.03, 0.2), "mud", Cover(foam=0.18), (0.62, 0.53, 0.38)),
    _K("CANAL", "Dutch canal", "Still town and polder water: olive green, the bed shows only at the edge",
       Stuff(algae=28.0, silt=7.0, brown=0.9), (0.4, 1.3), "mud", froth=(0.66, 0.64, 0.50)),
    _K("DITCH", "Ditch with duckweed", "A polder ditch in summer: a green carpet, dark water in the holes",
       Stuff(algae=16.0, silt=8.0, brown=3.2), (0.3, 1.0), "mud", Cover(duckweed=0.72), (0.62, 0.60, 0.44)),
    _K("ALGAE", "Algae pond", "Water in bloom: pea green, nothing shows under the surface",
       Stuff(algae=190.0, silt=4.0, brown=1.4), (0.1, 0.5), "mud", Cover(scum=0.22), (0.52, 0.60, 0.30)),
    _K("HARBOUR", "Harbour", "A port basin: dark grey-green, a film of oil here and there",
       Stuff(algae=5.0, silt=8.0, brown=0.4), (0.8, 2.5), "mud", Cover(oil=0.10), (0.66, 0.65, 0.56), sea=True),
    _K("ESTUARY", "Estuary", "Where a river meets the tide: the finest mud never settles, grey-brown",
       Stuff(algae=5.0, silt=75.0, brown=0.9), (0.1, 0.6), "mud", Cover(foam=0.10), (0.68, 0.64, 0.54), sea=True),
    _K("NORTH_SEA", "North Sea", "The southern North Sea off the coast: grey-green",
       Stuff(algae=4.5, silt=9.0, brown=0.18), (1, 6), "sand", sea=True),
    _K("FJORD", "Norwegian fjord", "Deep and dark: river water with a little brown over clear sea water",
       Stuff(algae=0.6, silt=0.25, brown=0.08), (5, 12), "rock", sea=True),
    _K("MEDITERRANEAN", "Mediterranean", "Clear and deep blue, turquoise in the bays",
       Stuff(algae=0.10, silt=0.02, brown=0.014), (20, 45), "sand", sea=True),
    _K("LAGOON", "Coral lagoon", "Shallow clear sea over white coral sand: turquoise by itself",
       Stuff(algae=0.15, flour=0.25, brown=0.010), (12, 30), "white sand", sea=True),
    _K("OCEAN", "Open ocean", "Far from land, hardly any life: ink blue",
       Stuff(algae=0.04, silt=0.0, brown=0.003), (30, 65), "sand", sea=True),
    _K("SALT", "Salt lake", "No river runs out of it: milky blue-green over a white crust",
       Stuff(algae=0.5, silt=0.4, flour=3.2, brown=0.03), (0.5, 4), "salt", Cover(foam=0.12)),
    _K("PINK", "Pink salt lake", "A salt pan so salt that only red life is left in it",
       Stuff(algae=0.5, silt=0.3, flour=36.0, brown=0.16, red=1.6), (0.1, 1), "salt", Cover(foam=0.10)),
    _K("POOL", "Swimming pool", "Filtered tap water over blue-white tiles",
       Stuff(algae=0.02, silt=0.03, brown=0.008), (20, 80), "pool"),
)}
ORDER = tuple(KINDS)                         # stored by id; new ones only at the end


def title(kind: str) -> str:
    return KINDS[kind].title if kind in KINDS else "As it always was"


# ---------------------------------------------------------------------------------------------- what a body of water keeps

class PickError(ValueError):
    """A pick that cannot be, in plain words."""


@dataclass(frozen=True)
class Pick:
    """The water of one body: its ``kind``; ``clear`` = the clarity typed (m, 0 = the kind's own); ``cover`` = what lies on it
    (None = the kind's own); ``stops`` = a river that changes along its way: ((share of its length 0 … 1, kind, clarity or
    0), …); ``guess`` = the app chose it (said so on the screen), the user has not touched it; ``why`` = its reason."""
    kind: str
    clear: float = 0.0
    cover: Cover | None = None
    stops: tuple = ()
    guess: bool = False
    why: str = ""

    def stuff(self) -> Stuff:
        return _of(self.kind, self.clear)

    def lies(self) -> Cover:
        return self.cover if self.cover is not None else KINDS[self.kind].cover

    def optics(self) -> Optics:
        return optics(self.stuff())

    def text(self) -> str:
        """The pick as one short text; the same pick gives the same text."""
        d = {"kind": self.kind}
        if self.clear:
            d["clear"] = round(float(self.clear), 3)
        if self.cover is not None:
            d["on"] = {k: round(float(v), 3) for k, v in vars(self.cover).items() if v}
        if self.stops:
            d["stops"] = [[round(float(s), 4), k, round(float(c), 3)] for s, k, c in self.stops]
        if self.guess:
            d["guess"] = 1
        if self.why:
            d["why"] = self.why
        return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


def _of(kind: str, clear: float) -> Stuff:
    st = KINDS[kind].stuff
    return with_clarity(st, round(float(clear), 4)) if clear else st


def pick(kind: str, clear: float = 0.0, cover: Cover | None = None, stops=(), guess: bool = False, why: str = "") -> Pick:
    """A pick checked: refused in words (``PickError``)."""
    def known(k):
        if k not in KINDS:
            raise PickError(f"'{k}' is no water this version of the app knows")
        return k

    def clarity(v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            raise PickError("The clarity of a water is a number of metres") from None
        if not math.isfinite(v) or v < 0.0:
            raise PickError("The clarity of a water is a number of metres above 0")
        return min(max(v, CLARITY[0]), CLARITY[1]) if v else 0.0
    known(kind)
    if cover is not None:
        vals = {}
        for k in COVERS:
            v = float(getattr(cover, k))
            if not math.isfinite(v):
                raise PickError("What lies on the water is a share from 0 to 1")
            vals[k] = min(max(v, 0.0), 1.0)
        cover = Cover(**vals)
    out = []
    for s in stops:
        try:
            at, k, c = s
            at = float(at)
        except (TypeError, ValueError):
            raise PickError("A river's change of water is a place along it, a kind and a clarity") from None
        if not 0.0 <= at <= 1.0:
            raise PickError("A river's change of water lies between its start (0) and its end (1)")
        out.append((at, known(k), clarity(c)))
    out.sort(key=lambda s: s[0])
    return Pick(kind, clarity(clear), cover, tuple(out), bool(guess), str(why or ""))


@functools.lru_cache(maxsize=256)
def read(text: str) -> Pick | None:
    """A pick back from its text; "" or a text this version cannot read: None (the water as it always was)."""
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        d = json.loads(text)
        on = d.get("on")
        cover = None if on is None else Cover(**{k: float(v) for k, v in on.items() if k in COVERS})
        return pick(d["kind"], d.get("clear", 0.0), cover, tuple(tuple(s) for s in d.get("stops", ())), bool(d.get("guess")),
                    d.get("why", ""))
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def colours(text: str):
    """((deep), (lit up)) of a pick's text in ``core/sea_types``' form, or None: ``core/water.spec_of`` asks it."""
    p = read(text)
    if p is None:
        return None
    o = p.optics()
    return o.deep, o.glow


# ------------------------------------------------------------------------------------------------ waters that meet, change

def _smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def along(p: Pick, share) -> np.ndarray:
    """What is in a river's water at ``share`` (0 … 1, any shape) of its way: n x 5 (``Stuff.values``); between two stops it
    changes evenly by what the eye sees (the logarithm). It starts as the pick's own water; after the last stop it stays."""
    s = np.asarray(share, float).ravel()
    if not p.stops:
        return np.repeat(np.array([p.stuff().values()]), len(s), axis=0)
    stops = p.stops if p.stops[0][0] <= 0.0 else ((0.0, p.kind, p.clear),) + p.stops
    at = np.array([q[0] for q in stops])
    v = np.array([_of(k, c).values() for _a, k, c in stops])
    low = 1e-3
    return np.maximum(np.stack([np.exp(np.interp(s, at, np.log(v[:, i] + low))) - low for i in range(v.shape[1])], 1), 0.0)


def blend(v, other, share) -> np.ndarray:
    """What is in a water (n x 5) of which ``share`` (n, 0 … 1) is ``other``, evenly by what the eye sees: mud shows at one part
    in a hundred, so mixed by volume a brown river would end in a line where hardly any of it is left."""
    k, low = np.asarray(share, float).ravel()[:, None], 0.02
    return np.maximum(np.exp((1.0 - k) * np.log(np.asarray(v, float) + low) + k * np.log(np.asarray(other, float) + low)) - low, 0.0)


def _noise(x, y, seed: int) -> np.ndarray:
    """Even noise, 0 … 1, one cell = 1 (value noise, smooth), the same for the same ``seed``."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(i, j):
        n = (i * 374761393 + j * 668265263 + int(seed) * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy


def plume(X, Y, mouth, toward, width: float, reach: float = 0.0, seed: int = 1, swept=(0.0, 0.0)) -> np.ndarray:
    """The share (0 … 1) of a river's water in the water it ends in: ``mouth`` = where (x, y), ``toward`` = the way it runs
    there (x, y), ``width`` = the river's (m), ``reach`` = how far (m) until half of it is mixed in (0 = 12 widths, at least
    40 m); ``swept`` = the way a current or the tide carries it. It widens as a jet does (0.2 m per metre), thins as it
    widens and has billows at its rim, so there is a border tens of metres wide and never a line."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    t = np.asarray(toward, float)
    n = math.hypot(*t)
    t = t / n if n > 0 else np.array((1.0, 0.0))
    reach = float(reach) if reach else max(12.0 * float(width), 40.0)
    dx, dy = X - float(mouth[0]), Y - float(mouth[1])
    s0 = dx * t[0] + dy * t[1]
    far = np.maximum(s0, 0.0)
    bend = 0.5 * (far / reach) ** 2 * reach
    dx, dy = dx - swept[0] * bend, dy - swept[1] * bend
    s, c = dx * t[0] + dy * t[1], dy * t[0] - dx * t[1]
    far = np.maximum(s, 0.0)
    half = 0.5 * float(width) + 0.2 * far
    cell = np.maximum(0.55 * half, 0.5 * float(width))
    size = max(0.8 * float(width), 4.0)
    bill = (_noise(X / size, Y / size, seed) - 0.5) + 0.45 * (_noise(X / size * 2.3, Y / size * 2.3, seed + 1) - 0.5)
    off = np.abs(c) + 0.9 * bill * np.minimum(cell, 0.35 * reach) * _smooth(0.0, 3.0 * float(width), far)
    wide = _smooth(0.0, 5.0 * float(width), far)                     # at the mouth the river fills its bed from bank to bank
    side = 1.0 - _smooth((0.95 - 0.45 * wide) * half, (1.15 + 0.55 * wide) * half + 0.35 * float(width) + 2.0 * wide, off)
    thin = 1.0 / (1.0 + (far / reach) ** 1.5)
    # behind the mouth: the river's own water, fading out over half a width beside and behind
    back = 1.0 - _smooth(0.0, max(float(width), 3.0), np.maximum(-s, 0.0))
    out = side * thin * back
    return out * (1.0 - _smooth(1.2 * reach, 2.7 * reach, far))


def shelter(h, water, step: float, toward_deg: float, most: float = 400.0) -> np.ndarray:
    """How much of the wind reaches the water, 0 … 1 per grid point: ``h`` = heights of ground and what stands on it (m, a grid
    y by x), ``water`` = the level per point (or one number), ``toward_deg`` = where the wind blows to. Behind a bank, a house
    or trees ``H`` high it is still over 5 H and back after 15 H; ripples also need some metres of open water to grow."""
    h = np.asarray(h, float)
    level = np.broadcast_to(np.asarray(water, float), h.shape)
    a = math.radians(float(toward_deg))
    ux, uy = math.cos(a), math.sin(a)
    out = np.ones(h.shape)
    ny, nx = h.shape
    J, I = np.mgrid[0:ny, 0:nx]
    # every cell near by, then 12 % further each time: a bank is met once, a hill far off is not missed
    ways = [float(step) * k for k in range(1, 9)]
    while ways[-1] < most:
        ways.append(ways[-1] * 1.12)
    for d in ways:
        i, j = np.rint(I - ux * d / step).astype(int), np.rint(J - uy * d / step).astype(int)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        if not ok.any():
            break
        up = np.where(ok, h[np.clip(j, 0, ny - 1), np.clip(i, 0, nx - 1)] - level, 0.0)
        out = np.minimum(out, np.where(up > 0.05, _smooth(5.0, 15.0, d / np.maximum(up, 0.05)), 1.0))
    return out


# ------------------------------------------------------------------------------------------------------ chosen by itself

WHAT = ("spring", "stream", "river", "canal", "ditch", "pond", "lake", "reservoir", "pool", "harbour", "estuary", "lagoon", "sea",
        "salt", "fountain")
BOG = ("peat", "bog", "moor", "heath", "marsh")
# seas by their place: (lat from, to, lon from, to, kind) – the first that fits; coarse, a guess
SEAS = ((30.0, 45.6, -5.6, 36.5, "MEDITERRANEAN"), (50.5, 60.5, -4.0, 9.5, "NORTH_SEA"), (58.0, 71.5, 4.0, 31.0, "FJORD"),
        (53.0, 66.0, 9.5, 30.5, "NORTH_SEA"), (48.0, 51.2, -6.0, 2.2, "NORTH_SEA"), (-31.0, 31.0, -180.0, 180.0, "OCEAN"))
RIVER_LAND = ("NL", "BE", "DE", "PL", "HU", "GB", "FR", "DK", "IT")


def what_of(tags: dict) -> str:
    """The kind of thing (``WHAT``) a water of the map is, from its tags."""
    g = {str(k): str(v).lower() for k, v in (tags or {}).items()}
    way, water, nat = g.get("waterway", ""), g.get("water", ""), g.get("natural", "")
    if g.get("leisure") == "swimming_pool" or g.get("sport") == "swimming" and "natural" not in g:
        return "pool"
    if g.get("landuse") in ("salt_pond",) or g.get("salt") == "yes" and water not in ("lagoon", "river") and nat != "coastline":
        return "salt"
    if g.get("amenity") == "fountain":
        return "fountain"
    if nat == "spring":
        return "spring"
    if g.get("tidal") == "yes" and (way or water == "river") or g.get("estuary") == "yes":
        return "estuary"
    if water == "lagoon":
        return "lagoon"
    if water in ("harbour", "dock", "basin") and g.get("harbour") or g.get("landuse") == "harbour" or way == "dock" \
            or water in ("harbour", "dock"):
        return "harbour"
    if nat in ("coastline", "bay", "strait") or g.get("place") in ("sea", "ocean"):
        return "sea"
    if way in ("ditch", "drain") or water in ("ditch", "drain", "moat"):
        return "ditch"
    if way == "canal" or water in ("canal", "lock"):
        return "canal"
    if way in ("stream", "tidal_channel") or water in ("stream", "stream_pool"):
        return "stream"
    if way in ("river", "riverbank", "fairway") or water in ("river", "rapids", "oxbow"):
        return "river"
    if water == "reservoir" or g.get("landuse") in ("reservoir", "basin") or water == "basin":
        return "reservoir"
    return "pond" if water in ("pond", "fishpond", "wastewater") else "lake"


def _month(m) -> int:
    try:
        return min(max(int(m), 1), 12)
    except (TypeError, ValueError):
        return 6


def coldest(lat: float, height: float) -> float:
    """The mean temperature (C) of the coldest month, roughly, near sea level's rule and 6.5 C less per km up – a guess for
    ice only: Europe's west is as warm as this, the inland colder."""
    a = abs(float(lat))
    return 27.0 - 0.0105 * a * a + 0.05 * a - 0.0065 * max(float(height), 0.0)


def guess(what: str, country: str = "", lat: float = 52.0, lon: float | None = None, height: float = 0.0, slope: float = 0.0,
          ground: str = "", month: int = 6, area: float = 0.0, width: float = 0.0, glacier: bool = False, trees: bool = False,
          flood: bool = False, temperature: float | None = None) -> Pick:
    """The water of a place, said as a guess: ``what`` it is (``WHAT``), the ``country`` (two letters), ``lat`` / ``lon``,
    ``height`` over the sea (m), its ``slope`` (fall per metre), the ``ground`` round it (peat, clay, sand, rock, chalk), the
    ``month`` (1 … 12), its ``area`` (m2) or ``width`` (m), a ``glacier`` above it, ``trees`` beside it, a ``flood``; the month's
    mean ``temperature`` (C) when it is known (ice). The same place gives the same answer; ``Pick.why`` says it in a sentence."""
    what = what if what in WHAT else "lake"
    m = _month(month)
    south = float(lat) < 0.0
    season = (m + 5) % 12 + 1 if south else m                       # the northern month with this season
    warm, autumn = 5 <= season <= 9, season in (10, 11)
    height, slope, area, width = (max(float(v or 0.0), 0.0) for v in (height, slope, area, width))
    ground = str(ground or "").lower()
    boggy = any(w in ground for w in BOG)
    steep = height > 1200.0 or slope > 0.02
    kind, why, clear = "CANAL", "still water in low land", 0.0
    if what in ("pool", "fountain"):
        kind, why = "POOL", "a swimming pool" if what == "pool" else "a fountain's basin"
    elif what == "salt":
        kind, why = "SALT", "the map calls it salt"
        if warm and height < 200.0 and area and area < 2.0e6:
            kind, why = "PINK", "a small salt pan in the warm months"
    elif what in ("sea", "lagoon", "harbour", "estuary"):
        if what == "estuary":
            kind, why = "ESTUARY", "a river with tide in it"
        elif what == "harbour":
            kind, why = "HARBOUR", "a port basin"
        elif what == "lagoon":
            kind, why = ("LAGOON", "a lagoon in warm seas") if abs(float(lat)) < 31.0 else ("ESTUARY", "a lagoon behind a flat coast")
        else:
            kind, why = "NORTH_SEA", "a sea on the edge of the land"
            for a, b, c, d, k in SEAS:
                if a <= float(lat) <= b and (lon is None or c <= float(lon) <= d):
                    kind, why = k, f"the sea at this place is like the {KINDS[k].title}" if k != "OCEAN" else "warm open sea"
                    break
            if abs(float(lat)) < 31.0 and "sand" in ground:
                kind, why = "LAGOON", "white sand in a warm sea"
    elif flood and what in ("river", "stream", "canal"):
        kind, why = "FLOOD", "high water"
    elif glacier and what in ("stream", "river", "lake", "reservoir", "pond"):
        if 4 <= season <= 10:
            kind, why = "GLACIER", "a glacier melts above it"
        else:
            kind, why, clear = "ALPINE", "a glacier above it, frozen in this month", 6.0
    elif boggy:
        kind, why = "PEAT", "peat and moor round it"
    elif what == "spring":
        kind, why = "SPRING", "a spring"
    elif what == "stream":
        if steep:
            kind, why, clear = "SPRING", "a steep brook over stones", 12.0
        else:
            kind, why, clear = "RIVER", "a brook in low land", 1.5
    elif what == "river":
        if steep:
            kind, why, clear = "ALPINE", "a mountain river", 5.0
        else:
            kind, why = "RIVER", "a large river in low land" if width > 60.0 else "a river in low land"
            clear = 0.0 if width > 60.0 or country in RIVER_LAND else 1.4
    elif what in ("lake", "reservoir"):
        if steep or height > 600.0:
            kind, why = "ALPINE", "a lake in the mountains"
        elif country in ("NO", "SE", "FI"):
            kind, why, clear = "PEAT", "forest and moor feed it", 2.5
        elif warm and area and area < 4.0e4:
            kind, why, clear = "ALGAE", "a small lake in summer", 0.6
        elif area > 2.0e6:
            kind, why, clear = "RIVER", "a large lake in low land", 1.6
        else:
            kind, why, clear = "CANAL", "a lake in low land", 1.3
    elif what == "pond":
        kind, why, clear = ("ALGAE", "a pond in summer", 0.4) if warm and season >= 7 else ("CANAL", "a pond in low land", 0.9)
    elif what == "ditch":
        kind, why = ("DITCH", "a ditch in the warm months") if warm else ("CANAL", "a ditch outside the growing season")
    elif country == "GB":
        why = "a canal"
    own = KINDS[kind].cover
    cover = own
    if what in ("ditch", "pond", "canal", "lake", "stream") and kind not in ("SPRING", "ALPINE", "GLACIER"):
        if trees and autumn:
            cover, why = replace(cover, leaves=0.35), why + ", trees lose their leaves"
        elif trees and season in (4, 5):
            cover, why = replace(cover, pollen=0.35), why + ", trees in flower"
    t = float(temperature) if temperature is not None else (coldest(lat, height) if season in (1, 2) else 99.0)
    if t < -1.0 and season in (12, 1, 2, 3) and kind not in ("POOL", "SALT", "PINK") and not KINDS[kind].sea \
            and what in ("pond", "lake", "ditch", "canal", "reservoir"):
        cover = replace(cover, ice=1.0 if t < -6.0 else 0.35, duckweed=0.0)
        why += ", frozen over in this month"
    return pick(kind, clear, None if cover == own else cover, (), True, why)


def words(p: Pick | None) -> str:
    """One line for the screen: "Peat water, clear to 1.2 m – a guess: peat and moor round it"."""
    if p is None:
        return "As it always was"
    c = p.optics().secchi
    line = f"{title(p.kind)}, clear to {c:.0f} m" if c >= 10 else f"{title(p.kind)}, clear to {c:.1f} m" if c >= 0.95 \
        else f"{title(p.kind)}, clear to {100 * c:.0f} cm"
    lies = [n for n, v in vars(p.lies()).items() if v > 0.0]
    if lies:
        line += ", " + ", ".join("thin ice" if n == "ice" and p.lies().ice <= 0.5 else "algae on it" if n == "scum" else n for n in lies)
    if p.guess:
        line += " – a guess" + (f": {p.why}" if p.why else "")
    return line


# ------------------------------------------------------------------------------------------------ a map of one body's water

@dataclass
class Field:
    """A body whose water is not the same all over: per point of a grid (y by x) its colour (``deep``), what a metre takes
    (``both`` = down + up) and how much wind reaches it (``wind``); the grid lies over ``box`` = (x0, y0, x1, y1), its first
    and last points on the box's edges."""
    box: tuple
    deep: np.ndarray
    down: np.ndarray
    up: np.ndarray
    wind: np.ndarray
    secchi: np.ndarray = field(default=None)


def field_of(box, shape, values, wind=None) -> Field:
    """``values`` = what is in the water per point (y x x x 5, ``Stuff.values``)."""
    ny, nx = shape
    d, kd, ku, s = many(np.asarray(values, float).reshape(-1, 5))
    w = np.ones((ny, nx)) if wind is None else np.asarray(wind, float)
    return Field(tuple(float(v) for v in box), d.reshape(ny, nx, 3), kd.reshape(ny, nx, 3), ku.reshape(ny, nx, 3), w,
                 s.reshape(ny, nx))
