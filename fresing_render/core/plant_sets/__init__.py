"""The plants of the world, one file per set (task 0818a; hand-over note ``tasks/0818/PLANT-API.md``).

A **plant** is a row of numbers: which way it grows (``core/plant_ways.WAYS``), what differs from that way's own numbers,
how tall it gets, its colours, what a map calls it. A **set** file holds rows, their colours and the **mixes** of its
regions – what stands in a wood, along a road, in a yard, at the shore, on wet ground:

* ``PLANTS = (Plant(...), …)`` · ``MATS = {material: (what, dark, pale)}`` (as ``maker_scatter.MATS``)
* ``MIXES = {region: {layer kind: {place: {plant id: share}}}}`` – the place ``""`` stands for every place not named
* ``STOPGAP_MIXES`` = the same, used only while no set's ``MIXES`` names that region and layer kind (``base.py`` fills the
  regions with what there is until 0818b and 0818c bring their own)
* ``LIKE = {genus: plant id}`` – a genus without a shape of its own, drawn as one that has

Every module of this package is a set, found by its file name in alphabetical order: a new set is a new file, no list to
edit. Two sets may both name a region: their mixes are joined (a plant named twice: the later file's share).
"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field

from .. import plant_shapes as P
from .. import plant_ways as W

LEAF_TYPES = ("broadleaved", "needleleaved", "leafless", "")
CYCLES = ("evergreen", "deciduous", "")


@dataclass(frozen=True)
class Plant:
    """One kind of plant. Sizes in m."""
    id: str
    name: str                    # in words, as the owner reads it
    latin: str
    kind: str                    # the painted layer it belongs to: core/scatter.KINDS' id (broadleaf, conifer, bush, grass)
    way: str                     # core/plant_ways.WAYS – or "dutch": one of plant_shapes' own plants (0814)
    tall: tuple                  # (least, most) height it is drawn at when nobody says how tall
    grow: dict = field(default_factory=dict)     # what differs from the way's own numbers
    shapes: int = 4              # different shapes made; at least 4 or two neighbours would share one
    reach: float = 0.0           # m at its own height: how far its crown spreads (stamps keep it that far off); 0 = read
    leaf: str = "broadleaved"    # LEAF_TYPES, as OpenStreetMap's leaf_type
    cycle: str = "evergreen"     # CYCLES, as OpenStreetMap's leaf_cycle
    genera: tuple = ()           # what a map may call it: small letters
    species: tuple = ()          # "genus species", small letters: before the genus
    ground: dict = field(default_factory=dict)   # ground kind -> share, on top of the layer kind's (a palm on sand)
    steep: float = 0.0           # the least ground normal's z when less than the layer kind's (a cushion on a slope)
    wades: float = 0.0           # m of water it stands in at most (a mangrove); 0 = water keeps it off
    autumn: tuple | None = None  # KEPT FREE (0818, season): its leaves' two colours in autumn; None = as in summer
    bare: bool = False           # KEPT FREE (0818, season): stands without leaves out of season
    close: dict = field(default_factory=dict)    # what it looks like from 0.5 – 5 m (core/plant_close.Close's numbers)
    source: tuple = ()           # links: where its height, crown, bark and leaf were looked up

    @property
    def height(self) -> float:
        """m its shapes are made at (scale 1)."""
        if self.way == "dutch":
            return _DUTCH[self.grow["what"]][0]
        return float(W.numbers(self.way, self.grow).height)

    @property
    def windy(self) -> bool:
        """Bent by the wind: every one of them leans the same way (``core/scatter.WIND_FROM``)."""
        return bool(self.grow.get("wind"))

    @property
    def spread(self) -> float:
        """m its crown reaches from its foot at scale 1."""
        if self.reach:
            return self.reach
        n = W.numbers(self.way, self.grow)
        return float(getattr(n, "radius", 0.0) or getattr(n, "leaf", 0.0))


# plant_shapes' own plants: what → (their height, a shape of seed and version)
_DUTCH = {**{T.name.lower(): (12.0, lambda s, lod, k=i: P.tree(s, 12.0, lod, k)) for i, T in enumerate(P.TREES)},
          "spruce": (14.0, lambda s, lod: P.spruce(s, 14.0, lod)), "pine": (14.0, lambda s, lod: P.pine(s, 14.0, lod)),
          **{B.name.lower(): (1.4, lambda s, lod, k=i: P.bush(s, 1.4, lod, k)) for i, B in enumerate(P.BUSHES)},
          "meadow": (0.28, lambda s, lod: P.grass_clump(s, {"DETAILED": None, "LIGHT": 6}.get(lod, 5)))}
# which view shape of plant_shapes stands for each (kind, variant)
_DUTCH_VIEW = {"oak": ("broadleaf", 0), "birch": ("broadleaf", 1), "alder": ("broadleaf", 2), "spruce": ("conifer", 0),
               "pine": ("conifer", 2), "hawthorn": ("bush", 0), "dogwood": ("bush", 1), "grey willow": ("bush", 2),
               "meadow": ("grass", 0)}


class PlantError(ValueError):
    """A plant or a set that does not fit together, in words."""


OWN_MATS = ("bark", "bark_red", "bark_birch", "bark_pine", "leaf_oak", "leaf_birch", "leaf_alder", "leaf_hawthorn",
            "leaf_dogwood", "leaf_willow", "needles_spruce", "needles_pine", "grass_blade")   # maker_scatter.MATS' plants

_SETS: list = []


def sets() -> list:
    """The set modules, in the order of their names (read once)."""
    if not _SETS:
        _SETS.extend(importlib.import_module(f"{__name__}.{m.name}")
                     for m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name))
    return _SETS


_ALL: dict = {}


def plants() -> dict:
    """{id: Plant} of every set."""
    if not _ALL:
        for m in sets():
            for p in getattr(m, "PLANTS", ()):
                if p.id in _ALL:
                    raise PlantError(f"Two sets have a plant '{p.id}'")
                _ALL[p.id] = p
    return _ALL


def mats() -> dict:
    """{material: (what, dark, pale)} of every set."""
    out: dict = {}
    for m in sets():
        out.update(getattr(m, "MATS", {}))
    return out


def like() -> dict:
    """{genus: plant id} for genera without a shape of their own."""
    out: dict = {}
    for m in sets():
        out.update(getattr(m, "LIKE", {}))
    return out


def mixes() -> dict:
    """{region: {layer kind: {place: {plant id: share}}}} of every set together."""
    out: dict = {}
    for m in sets():
        for region, kinds in getattr(m, "MIXES", {}).items():
            for kind, places in kinds.items():
                for place, shares in places.items():
                    out.setdefault(region, {}).setdefault(kind, {}).setdefault(place, {}).update(shares)
    for m in sets():
        for region, kinds in getattr(m, "STOPGAP_MIXES", {}).items():
            for kind, places in kinds.items():
                out.setdefault(region, {}).setdefault(kind, places)
    return out


def shape(name: str, variant: int = 0, lod: str = "DETAILED") -> P.MeshBuf:
    """The shape ``variant`` of a plant – or of one of ``core/scatter.KINDS`` (0814's own) – in one version."""
    from ..scatter import KINDS
    if name in KINDS:
        return P.shape(name, variant, lod)
    p = plants().get(name)
    if p is None:
        raise PlantError(f"There is no plant '{name}'")
    if lod not in P.LODS:
        raise PlantError(f"A shape's version is one of {', '.join(P.LODS)}, not '{lod}'")
    if isinstance(variant, bool) or not 0 <= int(variant) < p.shapes:
        raise PlantError(f"{p.name} has the shapes 0 … {p.shapes - 1}, not {variant!r}")
    if p.way == "dutch":
        what = p.grow["what"]
        if lod == "VIEW":
            return P._view(*_DUTCH_VIEW[what])
        return _DUTCH[what][1](int(variant) + 1, lod)
    return W.grow(p.way, p.grow, _seed(p.id, int(variant)), lod)


def has_close(name: str) -> bool:
    """Has this plant a Close-up shape (task 0918)?"""
    p = plants().get(name)
    return name in W.CLOSE or p is not None and p.way in W.CLOSE


def close(name: str, variant: int = 0) -> P.MeshBuf:
    """The Close-up shape of a plant's shape ``variant``: ``plant_ways.CLOSE``, asked with the same numbers and the same
    seed as its other versions, so it is the same plant."""
    p = plants().get(name)
    if p is None:                                                 # one of ``core/scatter.KINDS``: its own number is the seed
        return W.CLOSE[name](None, int(variant))
    fn = W.CLOSE.get(p.id) or W.CLOSE[p.way]
    return fn(p.grow if p.way == "dutch" else W.numbers(p.way, p.grow), _seed(p.id, int(variant)))


def _seed(name: str, variant: int) -> int:
    """A shape's own seed: from the plant's name (letters only – the same on any PC) and the shape's number."""
    n = 7
    for c in name:
        n = (n * 31 + ord(c)) % 99991
    return n * 16 + variant


def problems() -> list:
    """What does not fit in the sets, one line each (a test keeps this empty)."""
    from .. import scatter as S
    from ..plant_regions import PLACES, REGIONS
    out = []
    known = plants()
    colours = mats()
    for p in known.values():
        if p.kind not in S.KINDS or S.KINDS[p.kind].group != "plant":
            out.append(f"{p.id}: no layer kind '{p.kind}'")
        if p.shapes < 4:
            out.append(f"{p.id}: at least 4 shapes, or neighbours would share one")
        if not 0 < p.tall[0] <= p.tall[1]:
            out.append(f"{p.id}: tall is (least, most)")
        if p.leaf not in LEAF_TYPES or p.cycle not in CYCLES:
            out.append(f"{p.id}: leaf or cycle is not one of OpenStreetMap's words")
        if p.id in S.KINDS or not p.id.replace("_", "").isalnum() or p.id != p.id.lower():
            out.append(f"{p.id}: an id is small letters, digits and _, and no layer kind's")
        if any(g != g.lower() for g in (*p.genera, *p.species)):
            out.append(f"{p.id}: genera and species are written in small letters")
        if not p.source:
            out.append(f"{p.id}: no source")
        try:
            made = {lod: shape(p.id, 0, lod) for lod in P.LODS}
            used = {m for b in made.values() for m in b.m}
            out += [f"{p.id}: {b.tris:,} triangles in version {lod}, {W.MOST[lod]:,} at most" for lod, b in made.items()
                    if b.tris > (W.MOST[lod] if p.way != "dutch" or lod in ("FAR", "VIEW") else 150_000)]
        except ValueError as e:
            out.append(f"{p.id}: {e}")
            continue
        if p.way != "dutch":
            out += [f"{p.id}: no colours for '{m}'" for m in sorted(used) if m not in colours and m not in OWN_MATS]
    for g, pid in like().items():
        if pid not in known:
            out.append(f"LIKE {g}: there is no plant '{pid}'")
    for region, kinds in mixes().items():
        if region not in REGIONS:
            out.append(f"There is no region '{region}'")
        for kind, places in kinds.items():
            for place, shares in places.items():
                if place and place not in PLACES:
                    out.append(f"{region}, {kind}: there is no place '{place}'")
                for pid, share in shares.items():
                    if pid not in known:
                        out.append(f"{region}, {kind}: there is no plant '{pid}'")
                    elif known[pid].kind != kind:
                        out.append(f"{region}: {pid} is no {kind}")
                    if not share > 0:
                        out.append(f"{region}, {kind}: {pid} has no share")
    return out
