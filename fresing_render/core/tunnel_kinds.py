"""1035d. Map choices and the clear section inside one tunnel. Local metres."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re

import numpy as np

from . import place_region, real_roads, tunnel_rules as R
from .extra_pieces import MOUTH_HIGH
from .place_extras import CLEAR

KINDS = ("rock", "stone", "slab", "bell", "slanted", "gallery", "twin", "city", "canal", "animal")
PATHS = ("footway", "cycleway", "pedestrian", "path", "steps", "bridleway")
WALL = .35
BAY = 2.8
OFF = ("", "no", "false", "0")


def applies(tags):
    """Also recognise covered paths without tunnel=yes. A layer alone can be a cutting."""
    if any(str(tags.get(k, "")).lower() not in OFF for k in ("tunnel", "covered", "building_passage")):
        return True
    return tags.get("location") == "underground" or ("tunnel" not in tags and real_roads.layer_of(tags) < 0)


def _metres(value, low, high):
    m = re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*m?\s*', str(value))
    if m and low <= (v := float(m[1].replace(",", "."))) <= high:
        return v
    raise ValueError(f"The size must be between {low:g} and {high:g} metres.")


@dataclass(frozen=True)
class Section:
    kind: str
    shape: str
    use: str
    width: float
    height: float
    surface: str
    paint: str
    bright: bool
    guesses: tuple
    profile_id: str
    mouth: str
    country: str
    lanes: int
    finish: str
    method: str
    tram: bool

    @property
    def half(self):
        return self.width / 2 + {"road": .95, "path": .35, "canal": .75, "rail": 1.15}.get(self.use, .1)

    @property
    def centres(self):
        if self.kind != "twin":
            return (0.,)
        # One bore widens towards the other in the escape bay. Leave both
        # shells and the bulge of a circular wall outside that clear gap.
        radius = self.radius if self.shape == "round" else self.half
        d = radius * (1 + (WALL + (BAY if self.country == "NO" else 0))/self.half) + .2
        return (-max(d, self.half+.9), max(d, self.half+.9))

    @property
    def radius(self):
        # A circular segment through both feet and both upper clearance corners.
        return math.hypot(self.half, self.height / 2)

    @property
    def crown(self):
        if self.shape == "round":
            return self.height / 2 + self.radius
        return self.height + (self.half * .48 if self.shape == "horseshoe" else 0)

    @property
    def fan_scale(self):
        # Scale the casing, support frame and signed clearance together.
        return .8 if self.width < 5 else 1.2 if self.width >= 10 else 1.

    def profile(self, n):
        """Right foot round to left foot. The invert closes this chain."""
        w, h = self.half, self.height
        if self.shape == "box":
            return np.array([[-w, 0], [-w, h], [w, h], [w, 0]])
        if self.shape == "round":
            a = math.atan2(h / 2, w)
            t = np.linspace(math.pi + a, -a, n + 1)
            p = np.column_stack((self.radius * np.cos(t), h / 2 + self.radius * np.sin(t)))
            p[[0, -1]] = ((-w, 0), (w, 0))
            return p
        t = np.linspace(math.pi, 0, n + 1)
        return np.vstack(([-w, 0], np.column_stack((w * np.cos(t), h + .48 * w * np.sin(t))), [w, 0]))

    def side(self, z):
        if self.shape == "round":
            return np.sqrt(np.maximum(0, self.radius**2 - (z - self.height / 2)**2))
        return np.zeros_like(z, dtype=float) + self.half


def choose(tags, country, year):
    """Declared dimensions take priority. Do not silently enlarge a mapped low opening."""
    guesses = []
    region = place_region.for_country(country)
    date = re.match(r'\d{4}', str(tags.get("start_date", "")))
    age = int(date[0]) if date else year
    old = age is not None and age < 1970
    t = tags.get("tunnel")
    use = "road"
    if tags.get("railway") not in (*OFF, None) and not (tags.get("railway") == "tram" and tags.get("highway")):
        use = "rail"
    elif t == "culvert" or tags.get("waterway") in ("stream", "ditch", "drain"):
        use = "culvert"
    elif tags.get("waterway"):
        use = "canal"
    elif t in ("wildlife_crossing", "animal") or tags.get("wildlife_crossing") == "yes":
        use = "animal"
    elif tags.get("highway") in PATHS:
        use = "path"
    code = str(country).upper()
    name = R.select(tags, code, old, use)
    spec = R.SECTIONS.get(name)
    if "tunnel:section" not in tags:
        guesses.append("section")
    elif not any(k in tags for k in ("highway", "railway", "waterway")):
        use = spec.use
    default = spec.mouth if spec else {"canal": "canal", "culvert": "slab", "path": "city"}[use]
    if t == "underpass":
        default = "city"
    if t in ("building_passage", "avalanche_protector") or tags.get("covered", "") not in OFF or tags.get("building_passage", "") not in OFF:
        default = "gallery" if t == "avalanche_protector" else "slab"
    mouth = tags.get("tunnel:portal", default)
    kind = R.FAMILY.get(mouth, mouth)
    if kind not in KINDS:
        raise ValueError("This tunnel entrance is unknown.")
    if "tunnel:portal" not in tags:
        guesses.append("portal")
    if kind in ("canal", "animal") and use != "rail":
        use = kind
    shape = "round" if use == "culvert" else "box" if kind in ("slab", "city", "animal", "gallery") else "horseshoe"
    if spec and mouth == spec.mouth:
        shape = spec.shape
    shape = tags.get("tunnel:shape", shape)
    if shape not in ("round", "horseshoe", "box"):
        raise ValueError("Choose a round, horseshoe or box tunnel.")
    path = 2.6 if old else 4.8 if region["country"] in ("NL", "DK") else 3.6
    w = dict(path=path, canal=4, culvert=1.6, animal=4, road=7, rail=5)[use]
    h = dict(path=2.9, canal=3, culvert=1.4, animal=2.5, road=MOUTH_HIGH, rail=5.6)[use]
    lanes = spec.lanes if spec else 1
    if spec and spec.use == use:
        w, h = spec.width, spec.height
    lane_key = "tracks" if use == "rail" else "lanes"
    if use in ("road", "rail") and lane_key in tags:
        raw = str(tags[lane_key])
        if raw in ("1", "2", "3", "4"):
            number = int(raw)
            w *= number/lanes
            lanes = number
    if "traffic:per_lane" not in tags and use == "road":
        guesses.append("traffic")
    for k in ("width", "height", "tunnel:shape", "surface"):
        if k not in tags:
            guesses.append(k)
    w = _metres(tags.get("width", w), .4, 24)
    h = _metres(tags.get("height", h), CLEAR.get(use, CLEAR["water"]), 12)
    surface = dict(canal="water", culvert="water", animal="earth").get(use, "asphalt")
    return Section(kind, shape, use, w, h, tags.get("surface", surface),
                   region["markings"]["centre"], region["country"] in ("NL", "DK") and not old, tuple(guesses),
                   name or use, mouth, code or (spec.country if "tunnel:section" in tags else ""), lanes,
                   tags.get("tunnel:lining", spec.finish if spec else "lining"),
                   tags.get("tunnel:construction", spec.build if spec else "cut and cover"),
                   name == "nl-tram" or tags.get("railway") == "tram")
