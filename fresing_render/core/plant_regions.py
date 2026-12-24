"""Which plants belong at a place (task 0818a): regions of the earth, the region of a latitude and longitude, what stands
in a wood / along a road / in a yard / at the shore / on wet ground there, and what a map says about a single tree. Pure
Python + NumPy, no network. Hand-over note: ``tasks/0818/PLANT-API.md``; every ecoregion's region: ``tasks/0818/REGIONS.md``.

* ``region_at(lat, lon)`` → a ``Place``: its region, the ecoregion it lies in, how far the sea is. Read from
  ``data/plant_regions.npz`` (fields of 0.05° made from RESOLVE Ecoregions 2017, CC BY 4.0, by
  ``tools/make_plant_regions.py``). At sea: the nearest land within ``NEAR_LAND`` km – further off nothing grows, said so.
* ``mix(region, place, kind)`` → the plants a painted layer uses there, with their shares.
* ``pick(tags, cover, region, …)`` → one plant from what a map says: species, then genus, then leaf type and leaf cycle
  (OpenStreetMap), then the kind of cover (WorldCover), then the region's own mix.

A region is a list of plants, not a border: the region ``""`` is "none picked" – the plants of the Netherlands as task
0814 made them, what every older project shows.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import plant_sets

DATA = Path(__file__).resolve().parents[1] / "data" / "plant_regions.npz"
NEAR_LAND = 300.0                 # km: from a point at sea the nearest land within this gives the region
SHORE = 15.0                      # km from the sea: the coast's own regions (dunes)
WARM_SHORE = 40.0                 # km: a warm wet coast (coconut palms, mangroves)
KM = 111.195                      # km in a degree of latitude

REGIONS = {                       # id: (words, what it means in one line)
    "taiga": ("Northern forest", "Norway, Sweden, Canada, Siberia; the high forests of the Alps and the Rockies"),
    "temperate": ("Temperate Europe and North America", "from Paris to Moscow, New York to Seattle"),
    "dunes": ("North Sea coast and dunes", "within 15 km of the North Sea, the Channel and the Baltic"),
    "mediterranean": ("Mediterranean", "round the Mediterranean; also California, central Chile and the Cape"),
    "east_asia": ("East Asia, temperate", "Japan, Korea, eastern and central China"),
    "tundra": ("Mountain and tundra", "the far north, above the trees, Iceland, Tibet, the high Andes"),
    "tropic_coast": ("Tropical coast", "warm wet coasts: the Caribbean, West Africa, Taiwan, Singapore, Hawaii"),
    "rainforest": ("Rain forest", "Amazon, Congo, Borneo, New Guinea away from the coast"),
    "monsoon": ("Monsoon Asia", "India, Myanmar, Thailand, southern China away from the coast"),
    "savanna": ("Savanna", "East and southern Africa, the Sahel, Cerrado, Llanos"),
    "desert": ("Desert and Gulf coast", "Sahara, Arabia, the Gulf, the Red Sea, Iran, Pakistan"),
    "desert_america": ("American desert", "Arizona, northern Mexico, Peru and northern Chile"),
    "australia": ("Australia", "all of Australia but its rain forest"),
    "steppe": ("Prairie and steppe", "the Great Plains, Ukraine to Mongolia, Pampas, Patagonia"),
    "ice": ("Ice", "Antarctica, Greenland's ice: nothing grows"),
}
PLACES = {"wood": "Wood", "road": "Row along a road", "yard": "Yard or town", "shore": "Dune or shore",
          "wet": "Wet ground"}
_REALMS = ("", "Afrotropic", "Antarctica", "Australasia", "Indomalayan", "Nearctic", "Neotropic", "Oceania", "Palearctic")

# ------------------------------------------------------------------------------- which ecoregion gives which region
# first the ecoregions named here, then their biome (with its realm)


def _ids(text: str) -> set:
    out = set()
    for part in text.split():
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


_NAMED = {
    "taiga": _ids("708 689 692 695 700 705 707 709 690 693 698 699 718 712 713 715 716 353 356 361 367 368 350 355 345 "
                  "358 309 310 702 697 704 706 333 420"),
    "east_asia": _ids("236 653 655 656 657 659 666 667 669 670 671 673 677 680 681 682 683 685 642 741 742 743 746 748 626"),
    "mediterranean": _ids("385 422-425 89 90 596 787 668 645 701 703 758 422 658 88 694 688 756"),
    "australia": _ids("168 176 177 178 179 181-187 189 191 192 193 197-206 207-216"),
    "desert_america": _ids("426 428 431 432 433 435 436 437 598 608 607 610 592"),
    "steppe": _ids("429 430 434 438 402 578 577 575 576 574 595 586 684 190 194 196 81 41 101 662 696 391 652 761 765"),
    "tundra": _ids("711 729 750 751 754 759 760 762 768 769 587-591 593 594 757 752 753 766 195 313 78 80 86 133 129 131 "
                  "167 561"),
    "savanna": _ids("79 567 569-572 565 566 584 585 525 583 98 97 104 50 45 51 53 55 57 106 32 100 99 74 71 72 69 70 73 "
                  "75 76 38 47 48 64-66 8 9"),
    "desert": _ids("744 747 745 312 320 115 722 723 739 59 56 317 318 314 93 107 108 109 105 830 833 837 836 797 796 688 "
                  "95 96 92 102"),
    "temperate": _ids("169-175 180 563 560 364 351 349 365 360 359 357 352 354 348 362 346 347 363 384 393 399 400 403 387 "
                  "390 392 388 332 401 15 142 147 441 440 574 665 649 650 306 307 308 643 303 304 305 325 40 552 624 "
                  "427"),
    "rainforest": _ids("150 188"),
}
_NAMED["temperate"] -= _ids("441 552 574 388 392 401 40 305 304 325")
_NAMED["steppe"] |= _ids("388 392 401 40")
_NAMED["desert"] -= _ids("688")
_NAMED["taiga"] -= _ids("333 695")
_NAMED["ice"] = {0} | _ids("117 118 119 120-125 128 130 132 134")
_ID_REGION = {n: region for region, ids in _NAMED.items() for n in ids}

_BIOME = {1: "rainforest", 2: "monsoon", 3: "savanna", 4: "temperate", 5: "temperate", 6: "taiga", 7: "savanna", 8: "steppe",
          9: "savanna", 10: "tundra", 11: "tundra", 12: "mediterranean", 13: "desert", 14: "tropic_coast"}
_BIOME_IN = {(1, "Indomalayan"): "monsoon", (2, "Afrotropic"): "savanna", (2, "Neotropic"): "savanna",
             (2, "Nearctic"): "desert_america", (3, "Indomalayan"): "monsoon", (1, "Palearctic"): "east_asia",
             (1, "Oceania"): "tropic_coast", (2, "Oceania"): "tropic_coast", (7, "Oceania"): "tropic_coast",
             (13, "Neotropic"): "savanna", (13, "Nearctic"): "desert_america", (13, "Australasia"): "australia",
             (7, "Australasia"): "australia", (12, "Australasia"): "australia", (4, "Australasia"): "australia",
             (10, "Afrotropic"): "savanna", (2, "Australasia"): "monsoon",
             (13, "Indomalayan"): "monsoon"}
_SOUTHEAST_ASIA_RAIN = _ids("219-221 273 277-281 245 263-265 247 246 248 231 230 229 288 289 262 276 240 241 223 252 218")
# at the sea these biomes are the tropical coast – and these ecoregions the North Sea's dunes
_WARM_COAST = {1, 2, 3, 7, 9, 14}
_WARM_COAST_ALSO = _ids("251 626 316 597 599 600 601 602 603 606 604 609 552 485 441 283 269 268 581 25 28 19")
_DRY_COAST = _ids("236 642 643 142 147 624 15 16 440 628 741-743 746 748 312 320 115 744 745 747 574 577 585 586 384 "
                  "56 59 45 51 55 37 60 71 72 74 95 38-41 545 544 50 81 181-189")
_DUNES = _ids("654 664 647 651 663 672 679 686")


def base_region(eco: int, biome: int, realm: str) -> str:
    """The region of an ecoregion away from the sea."""
    if eco in _ID_REGION:
        return _ID_REGION[eco]
    if eco in _SOUTHEAST_ASIA_RAIN:
        return "rainforest"
    return _BIOME_IN.get((biome, realm)) or _BIOME.get(biome, "temperate")


def coast_region(eco: int, biome: int, realm: str) -> tuple:
    """(the region of an ecoregion near the sea, within how many km) – ("", 0) where the coast has none of its own."""
    if eco in _DUNES:
        return "dunes", SHORE
    if (biome in _WARM_COAST and eco not in _DRY_COAST) or eco in _WARM_COAST_ALSO:
        return "tropic_coast", WARM_SHORE
    return "", 0.0


# ---------------------------------------------------------------------------------------------- a place on the earth


class RegionError(ValueError):
    """A place that is none, in words."""


@dataclass(frozen=True)
class Place:
    """What is known about a latitude and longitude."""
    region: str                  # one of REGIONS; "" = open sea, too far from land
    words: str                   # for the owner
    ecoregion: str = ""          # its name
    eco: int = -1                # its number in RESOLVE 2017
    at_sea: bool = False
    land_km: float = 0.0         # at sea: how far the land is that gave the region
    sea_km: float = 1e9          # on land: how far the sea is (1e9 = more than WARM_SHORE)


@lru_cache(maxsize=1)
def _data() -> dict:
    with np.load(DATA) as z:
        grid = z["low"].astype(np.uint16) | (z["high"].astype(np.uint16) << 8)
        out = {k: z[k] for k in ("ids", "biomes", "realms")}
        out["names"] = z["names"].tobytes().decode("utf-8").split("\n")
        out["step"] = float(z["step"])
    out["grid"] = np.bitwise_xor.accumulate(grid, axis=0)
    return out


def _number(v, words: str) -> float:
    try:
        v = float(v)
    except (TypeError, ValueError, OverflowError):
        raise RegionError(f"The {words} is a number of degrees") from None
    if not math.isfinite(v):
        raise RegionError(f"The {words} is a number of degrees")
    return v


def _around(lat: float, lon: float, km: float):
    """(the numbers of the fields round a point, how far each is in km), out to ``km`` – across the date line and the
    poles."""
    d = _data()
    g, step = d["grid"], d["step"]
    rows, cols = g.shape
    r = np.arange(max(int((lat + 90 - km / KM) / step) - 1, 0), min(int((lat + 90 + km / KM) / step) + 2, rows))
    far = min(abs(lat) + km / KM + 0.2, 90.0)
    wide = km / KM / max(math.cos(math.radians(far)), 1e-3) / step + 2
    if 2 * wide + 1 >= cols:
        c = np.arange(cols)
    else:
        c0 = int((lon + 180) / step)
        c = np.arange(c0 - int(wide), c0 + int(wide) + 1) % cols
    la, lo = np.radians((r + 0.5) * step - 90.0)[:, None], np.radians((c + 0.5) * step - 180.0)[None]
    p, q = math.radians(lat), math.radians(lon)
    h = np.sin((la - p) / 2) ** 2 + math.cos(p) * np.cos(la) * np.sin((lo - q) / 2) ** 2
    return g[np.ix_(r, c)], 2 * 6371.0 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def region_at(lat, lon) -> Place:
    """The region of a place. A latitude outside -90 … 90 or something that is no number is refused in words; a
    longitude goes round (190 = -170)."""
    lat, lon = _number(lat, "latitude"), _number(lon, "longitude")
    if not -90.0 <= lat <= 90.0:
        raise RegionError("A latitude lies between -90 (the south pole) and 90 (the north pole)")
    if abs(lon) > 1e6:
        raise RegionError("A longitude lies between -180 and 180")
    lon = round((lon + 180.0) % 360.0 - 180.0, 9)
    d = _data()
    g, step = d["grid"], d["step"]
    row, col = min(int((lat + 90.0) / step), g.shape[0] - 1), min(int((lon + 180.0) / step), g.shape[1] - 1)
    n = int(g[row, col])
    land_km, at_sea = 0.0, n == 0
    if at_sea:
        if lat < -89.0:                                     # the south pole itself: land, whatever the fields say
            return Place("ice", "Ice: nothing grows here", "Rock and Ice", 0)
        for km in (25.0, NEAR_LAND):                        # most ports are a field away from land
            near, dist = _around(lat, lon, km)
            dist = np.where(near > 0, dist, np.inf)
            k = int(dist.argmin())
            if dist.flat[k] <= km:
                break
        else:
            return Place("", f"Open sea: no land within {NEAR_LAND:.0f} km, so no plants of its own", at_sea=True,
                         land_km=float("inf"))
        n, land_km = int(near.flat[k]), float(dist.flat[k])
        sea_km = 0.0
    else:
        near, dist = _around(lat, lon, WARM_SHORE)
        sea_km = float(np.where(near == 0, dist, 1e9).min())
        sea_km = sea_km if sea_km <= WARM_SHORE else 1e9
    eco, biome, realm = int(d["ids"][n - 1]), int(d["biomes"][n - 1]), _REALMS[int(d["realms"][n - 1])]
    region = base_region(eco, biome, realm)
    coast, within = coast_region(eco, biome, realm)
    if coast and sea_km <= within:
        region = coast
    words = REGIONS[region][0]
    if region == "ice":
        words = "Ice: nothing grows here"
    if at_sea:
        words += f" (on the water; the nearest land is {max(land_km, 1.0):.0f} km away)"
    return Place(region, words, d["names"][n - 1], eco, at_sea, land_km, sea_km)


def table_text() -> str:
    """Every ecoregion with its region, as the document ``tasks/0818/REGIONS.md``."""
    d = _data()
    by: dict = {}
    for eco, biome, realm, name in zip(d["ids"], d["biomes"], d["realms"], d["names"]):
        e, b, r = int(eco), int(biome), _REALMS[int(realm)]
        coast = coast_region(e, b, r)[0]
        by.setdefault(base_region(e, b, r), []).append((e, name, coast))
    out = ["# Which ecoregion gives which region", "",
           "Written by `~/venv/bin/python tools/make_plant_regions.py --table` from `core/plant_regions.py` – do not edit. The",
           "ecoregions are those of RESOLVE Ecoregions 2017 (© Resolve, CC BY 4.0) with their numbers. ◦ = within "
           f"{SHORE:.0f} km of", f"the sea it is *{REGIONS['dunes'][0]}*, ≈ = within {WARM_SHORE:.0f} km of the sea "
           f"*{REGIONS['tropic_coast'][0]}*.", ""]
    for region, (words, note) in REGIONS.items():
        rows = sorted(by.get(region, []), key=lambda e: e[1])
        out += [f"## {words} (`{region}`) – {len(rows)}", "", f"{note[0].upper()}{note[1:]}.", ""]
        out += [", ".join(f"{name} {e}{'◦' if c == 'dunes' else '≈' if c and region != c else ''}" for e, name, c in rows)
                or "Only as a coast (see the signs above).", ""]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------- what stands there


@dataclass(frozen=True)
class Mix:
    """The plants of one layer kind in one kind of place, the most frequent first."""
    region: str
    place: str
    kind: str
    plants: tuple                # plant_sets.Plant
    shares: tuple                # their shares, adding up to 1
    patch: float = 0.0           # 0 = strewn through each other · 1 = patches where one plant rules

    @property
    def firsts(self) -> tuple:
        """Where each plant's shapes start in the row of all shapes of the mix."""
        out, n = [], 0
        for p in self.plants:
            out.append(n)
            n += p.shapes
        return tuple(out)

    @property
    def shapes(self) -> tuple:
        """(plant id, shape number) in the order of the points' variant number."""
        return tuple((p.id, v) for p in self.plants for v in range(p.shapes))

    @property
    def key(self) -> str:
        """The mix in short: two layers with the same share the same collections."""
        return "+".join(f"{p.id}" for p in self.plants)


PATCH = {"wood": 0.85, "": 0.85, "road": 0.55, "yard": 0.0, "shore": 0.5, "wet": 0.6}


def mix(region: str, place: str = "", kind: str = "broadleaf", own: dict | None = None) -> Mix | None:
    """The mix a layer uses – ``own`` = {plant id: share} picked by the user instead. None: no region picked or it has no
    plants of this kind yet (then the layer shows the plants of the Netherlands, as before). A region without conifers
    shows its broadleaf trees where conifers were painted: no spruces under the palms."""
    if region and region not in REGIONS:
        raise RegionError(f"There is no region '{region}'")
    place = place or ""
    if place and place not in PLACES:
        raise RegionError(f"There is no kind of place '{place}' (there are: {', '.join(PLACES)})")
    shares = own
    if not shares:
        every = plant_sets.mixes().get(region, {})
        kinds = every.get(kind) or (every.get("broadleaf", {}) if kind == "conifer" else {})
        shares = kinds.get(place) or kinds.get("") or next(iter(kinds.values()), None)
    if not shares:
        return None
    known = plant_sets.plants()
    for pid, s in shares.items():
        if pid not in known:
            raise RegionError(f"There is no plant '{pid}'")
        if known[pid].kind != kind and (own or (known[pid].kind, kind) != ("broadleaf", "conifer")):
            raise RegionError(f"{known[pid].name} does not belong to this kind of layer")
        if isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) or s < 0:
            raise RegionError(f"The share of {known[pid].name} is a number from 0")
    rows = sorted(((pid, float(s)) for pid, s in shares.items() if s > 0), key=lambda e: (-e[1], e[0]))
    if not rows:
        return None
    total = 0.0
    for _pid, s in rows:
        total += s
    return Mix(region, place, kind, tuple(known[pid] for pid, _s in rows), tuple(s / total for _p, s in rows), PATCH[place])


# ---------------------------------------------------------------------------------------------- what a map says

# WorldCover's classes (ESA WorldCover 2021, product user manual): 10 trees, 20 shrubs, 30 grass, 40 crops, 50 built-up,
# 60 bare, 70 snow and ice, 80 water, 90 wetland, 95 mangroves, 100 moss and lichen → (layer kind, place)
COVER = {10: ("broadleaf", "wood"), 20: ("bush", ""), 30: ("grass", ""), 40: ("grass", ""), 50: ("broadleaf", "yard"),
         60: None, 70: None, 80: None, 90: ("grass", "wet"), 95: ("broadleaf", "wet"), 100: ("bush", "")}
MANGROVES = ("rhizophora", "avicennia", "bruguiera", "sonneratia", "laguncularia", "ceriops")


@dataclass(frozen=True)
class Pick:
    """What stands at one place: a layer kind, and a plant when one could be told (None: the region's mix)."""
    kind: str                    # "" = nothing grows
    plant: object = None         # plant_sets.Plant
    place: str = ""
    why: str = ""                # in words: species | genus | leaf type | cover | region


def _word(tags, *names) -> str:
    for n in names:
        v = tags.get(n) if hasattr(tags, "get") else None
        if isinstance(v, str) and v.strip():
            return " ".join(v.split(";")[0].replace("_", " ").replace("×", "x").lower().split())
    return ""


@lru_cache(maxsize=None)
def _grows_in(region: str) -> frozenset:
    """The ids of every plant of a region's mixes."""
    return frozenset(p.id for kind in ("broadleaf", "conifer", "bush", "grass") for place in PLACES
                     if (m := mix(region, place, kind)) for p in m.plants) if region in REGIONS else frozenset()


def _match(words: str, region: str = ""):
    """(plant, "species" | "genus") of a Latin name; (None, "") when it is not known. A genus several plants stand for
    (Acacia: an umbrella in Africa, a wattle in Australia) is the one that grows in ``region``, else the first."""
    parts = [p.strip(".,()'\"") for p in words.split() if p != "x"]
    if not parts or not parts[0].isalpha():
        return None, ""
    known = plant_sets.plants().values()
    two = " ".join(parts[:2])
    for p in known:
        if len(parts) > 1 and two in (p.latin.lower(), *p.species):
            return p, "species"
    same = [p for p in known if parts[0] in p.genera]
    if same:
        here = _grows_in(region)
        return next((p for p in same if p.id in here), same[0]), "genus"
    pid = plant_sets.like().get(parts[0])
    if pid:
        return plant_sets.plants()[pid], "genus"
    if parts[0] in MANGROVES:
        return plant_sets.plants().get("red_mangrove"), "genus"
    return None, ""


def _of_leaf(region: str, place: str, leaf: str, cycle: str):
    """(kind, plant) in the region with this leaf type and cycle: the most frequent one that fits (None: none does)."""
    kinds = ("conifer", "broadleaf") if leaf == "needleleaved" else ("broadleaf", "conifer")
    best = None
    for kind in kinds:
        m = mix(region, place, kind)
        for p in m.plants if m else ():
            fits = (2 if p.leaf == leaf else 0 if leaf else 1) + (1 if cycle and p.cycle == cycle else 0)
            if (p.leaf == leaf or not leaf) and (best is None or fits > best[0]):
                best = (fits, kind, p)
    return (best[1], best[2]) if best else (None, None)


def pick(tags: dict | None = None, cover: int | None = None, region: str = "", place: str = "") -> Pick:
    """What a map says wins over the region: ``tags`` = OpenStreetMap's of a tree, a row or a wood (``species``, ``genus``,
    ``leaf_type``, ``leaf_cycle``, also with ``:la`` / ``taxon``; ``natural`` = scrub), ``cover`` = WorldCover's class at
    the point. A name nobody knows falls back to its leaf type, then the cover, then the region's own mix."""
    tags = tags if hasattr(tags, "get") else {}
    for names in (("species", "species:la", "taxon"), ("genus", "genus:la", "taxon:genus")):
        p, how = _match(_word(tags, *names), region)
        if p is not None:
            return Pick(p.kind, p, place, how)
    leaf, cycle = _word(tags, "leaf_type"), _word(tags, "leaf_cycle").replace(" ", "_").removeprefix("semi_")
    cycle = cycle if cycle in ("evergreen", "deciduous") else ""
    known = {"broadleaved": "broadleaf", "needleleaved": "conifer", "leafless": "broadleaf", "palm": "broadleaf"}
    if leaf in known or cycle:
        kind, p = _of_leaf(region, place, leaf if leaf in known else "", cycle)
        if kind:
            return Pick(kind, p, place, "leaf type")
        if leaf in known:
            return Pick(known[leaf], None, place, "leaf type")
    if _word(tags, "natural") in ("scrub", "heath") or _word(tags, "natural") == "shrub":
        return Pick("bush", None, place, "leaf type")
    code = None
    if cover is not None and not isinstance(cover, bool):
        try:
            code = int(cover)
        except (TypeError, ValueError, OverflowError):
            code = None
    if code == 95:
        return Pick("broadleaf", plant_sets.plants().get("red_mangrove"), "wet", "cover")
    if code in COVER:
        got = COVER[code]
        if got is None:
            return Pick("", None, place, "cover")
        return Pick(got[0], None, got[1] if got[1] == "wet" or not place else place, "cover")
    if region == "ice":
        return Pick("", None, place, "region")
    return Pick("broadleaf" if mix(region, place, "broadleaf") or not mix(region, place, "conifer") else "conifer", None, place,
                "region")
