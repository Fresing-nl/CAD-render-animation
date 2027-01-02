"""Reading the map of a real place (task 0863a, study 0636): what the map service sends (Overpass JSON or XML) and
``.osm`` files -> **things**: streets, railways, water, coast, land, buildings, tanks, quays, fences, trees. No Blender,
no network, nothing about sizes or looks (those are ``core/real_place.py``'s tables): only what the map says, in lat / lon.

``read(source, …)`` takes a path or the bytes themselves (one or several: a big square fetched in pieces is put together,
a thing in two pieces counts once) and gives a ``MapData``. A file that cannot be used is refused with a ``MapError`` –
one plain sentence; a file with holes in it is read as far as it goes and ``notes`` says what was missing. Nothing here
follows a link, an entity or a file name found in the data.

The map is (c) OpenStreetMap contributors, ODbL: ``CREDIT`` goes with everything made from it.
"""

from __future__ import annotations

import gzip
import io
import json
import math
import os
import re
import zlib
from dataclasses import dataclass, field
from xml.parsers import expat

import numpy as np

CREDIT = "© OpenStreetMap contributors"
CREDIT_LINK = "openstreetmap.org/copyright"
FILE_MOST = 300_000_000        # bytes, unpacked: a bigger answer is refused (25 km² of a big city: ~100 MB)
POINTS_MOST = 8_000_000        # points of the map in memory
TAG_MOST = 400                 # characters of one tag's value kept

KINDS = ("road", "rail", "river", "water", "coast", "land", "building", "tank", "quay", "fence", "tree", "trees", "rail_point",
         "rail_old", "building_part", "building_relation", "water_feature", "terrain", "structure", "landmark", "passage")
WATER_FEATURES = {"waterfall", "rapids", "weir", "dam", "lock_gate", "sluice_gate"}
TERRAIN = {"cliff", "ridge", "arete", "peak", "saddle", "cave_entrance", "spring", "earth_bank"}
STRUCTURES = {"embankment", "cutting", "tower", "chimney", "lighthouse", "windmill", "obelisk", "water_tower",
              "communications_tower"}
AREAS = ("water", "land", "building", "tank", "building_part", "building_relation")

NO_ROAD = {"proposed", "construction", "razed", "abandoned", "disused", "planned", "demolished", "corridor", "elevator",
           "via_ferrata", "no", "bus_stop", "platform", "rest_area", "services", "traffic_island",
           "emergency_access_point", "street_lamp"}
RAILS = {"rail", "light_rail", "tram", "narrow_gauge", "subway", "monorail", "funicular", "preserved", "miniature"}
RAIL_POINTS = {"switch", "railway_crossing", "buffer_stop", "derail", "turntable", "traverser", "level_crossing", "crossing",
               "tram_level_crossing", "tram_crossing", "signal", "milestone", "stop", "halt", "station", "tram_stop"}
RAIL_OLD = ("abandoned", "disused", "razed", "dismantled", "demolished", "construction", "proposed", "planned")
RIVERS = {"river", "canal", "stream", "ditch", "drain", "tidal_channel"}
QUAYS = {"pier", "quay", "breakwater", "groyne", "jetty"}
TANKS = {"storage_tank", "silo", "gasometer", "water_tank", "tank"}
FENCES = {"fence", "wall", "hedge", "retaining_wall", "city_wall", "guard_rail", "handrail", "cable_barrier", "jersey_barrier"}
LAND_KEYS = ("landuse", "natural", "leisure", "amenity", "aeroway", "place", "man_made", "highway", "public_transport",
             "railway", "tourism")
LAND_NATURAL = {"wood", "scrub", "heath", "grassland", "fell", "moor", "tundra", "sand", "beach", "dune", "shingle", "scree",
                "bare_rock", "rock", "mud", "wetland", "glacier", "shrubbery"}
LAND_AMENITY = {"parking", "school", "university", "college", "hospital", "kindergarten", "marketplace", "bicycle_parking",
                "fuel", "bus_station", "grave_yard", "recycling", "motorcycle_parking"}
LAND_LEISURE = {"park", "garden", "pitch", "playground", "golf_course", "common", "nature_reserve", "track",
                "sports_centre", "marina", "recreation_ground", "dog_park", "schoolyard"}
LAND_AERO = {"runway", "taxiway", "apron", "helipad", "aerodrome"}
LAND_MADE = {"works", "wastewater_plant", "water_works", "bridge"}


class MapError(ValueError):
    """A map file that cannot be used; the message says why in one plain sentence."""


@dataclass
class Thing:
    """One thing of the map. ``points`` = the line (N x 2: latitude, longitude); an area has ``rings`` instead: every
    closed outline, islands and courtyards among them (inside = an odd number of outlines round a point), and ``open`` =
    pieces of its outline whose ends the file does not hold (it was cut at the edge of the map). ``nodes`` = the map's
    point numbers along a line: two streets that share one meet there. ``what`` = the value it was read by ("residential",
    "canal", "forest" …)."""
    id: str
    kind: str
    what: str
    tags: dict
    points: np.ndarray | None = None
    nodes: tuple = ()
    rings: list = field(default_factory=list)
    open: list = field(default_factory=list)
    members: tuple = ()  # building group: (role, typed id) pairs

    @property
    def is_area(self) -> bool:
        return self.points is None

    def arrays(self) -> list:
        return ([self.points] if self.points is not None else []) + list(self.rings) + list(self.open)


@dataclass
class MapData:
    """What a map holds: ``things`` (in the map's own order of numbers), ``notes`` = what was missing or left out, in
    words, ``incomplete`` = the service stopped before it was done, ``box`` = (south, west, north, east) the file says it
    covers (None: not said), ``date`` = the state of the map ("" = not said)."""
    things: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    incomplete: bool = False
    box: tuple | None = None
    date: str = ""
    credit: str = CREDIT
    tagged_nodes: list = field(default_factory=list)  # (ref, (lat, lon), tags), including entrances and stops
    ground_points: list = field(default_factory=list)  # lat, lon, use. Separate from counted map features.

    def of(self, *kinds) -> list:
        return [t for t in self.things if t.kind in kinds]

    def counts(self) -> dict:
        out = {k: 0 for k in KINDS}
        for t in self.things:
            out[t.kind] += 1
        return out

    @property
    def points(self) -> int:
        return sum(len(a) for t in self.things for a in t.arrays())

    def bounds(self) -> tuple | None:
        """(south, west, north, east) of everything read; None for an empty map."""
        arrays = [a for t in self.things for a in t.arrays() if len(a)]
        if not arrays:
            return None
        lo = np.min([a.min(0) for a in arrays], 0)
        hi = np.max([a.max(0) for a in arrays], 0)
        return float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])


# ------------------------------------------------------------------------------------------------------- raw elements

class _Raw:
    """Nodes, ways and relations as the files give them, before anything is made of them."""

    def __init__(self):
        self.nodes: dict = {}            # number -> (lat, lon)
        self.node_tags: dict = {}
        self.ways: dict = {}             # number -> [node numbers | None, points | None, tags]
        self.rels: dict = {}             # number -> [members [(type, ref, role, points | None)], tags]
        self.count = 0
        self.bad_places = 0
        self.older_download = False
        self.no_shape = 0
        self.damaged = 0
        self.remark = ""
        self.box = None
        self.date = ""

    def grew(self, n: int) -> None:
        self.count += n
        if self.count > POINTS_MOST:
            raise MapError(f"This map is too big: more than {POINTS_MOST / 1e6:.0f} million points. Take a smaller square.")

    def node(self, ref, lat, lon, tags) -> None:
        p = _latlon(lat, lon)
        if ref is None:
            self.damaged += 1
            return
        if p is None:
            self.bad_places += 1
            return
        if ref not in self.nodes:
            self.grew(1)
        self.nodes[ref] = p
        if tags:
            self.node_tags[ref] = tags

    def way(self, ref, refs, points, tags) -> None:
        if ref is None:
            self.damaged += 1
            return
        self.grew(len(points) if points else len(refs or ()))
        old = self.ways.get(ref)
        if old is not None:              # the same way in two answers, or once with its tags and once with its shape
            refs = refs or old[0]
            points = points if points and (not old[1] or len(_there(points)) >= len(_there(old[1]))) else old[1]
            tags = {**old[2], **tags}
        self.ways[ref] = [refs, points, tags]

    def rel(self, ref, members, tags) -> None:
        if ref is None:
            self.damaged += 1
            return
        old = self.rels.get(ref)
        if old is not None:
            members = members if len(members) >= len(old[0]) else old[0]
            tags = {**old[1], **tags}
        self.rels[ref] = [members, tags]


def _there(points) -> list:
    return [p for p in points if p is not None]


def _number(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return f if math.isfinite(f) else None


def _latlon(lat, lon) -> tuple | None:
    a, b = _number(lat), _number(lon)
    if a is None or b is None or not (-90.0 <= a <= 90.0 and -180.0 <= b <= 180.0):
        return None
    return a, b


def _ref(v):
    """A map number (whole, may be negative: a file saved before upload) or None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if abs(v) < 10 ** 18 else None
    if isinstance(v, str) and re.fullmatch(r"-?[0-9]{1,18}", v):
        return int(v)
    return None


def _text(v) -> str:
    """A word of the map as a project can store it (JSON may hold half of a two-part letter)."""
    word = str(v).strip()[:TAG_MOST]
    return word if word.isascii() else word.encode("utf-8", "ignore").decode("utf-8")


def _tags(d) -> dict:
    if not isinstance(d, dict):
        return {}
    return {_text(k): _text(v) for k, v in d.items()
            if isinstance(k, str) and isinstance(v, (str, int, float))}


# ------------------------------------------------------------------------------------------------------------- the file

def _bytes_of(source) -> bytes:
    if isinstance(source, (bytes, bytearray, memoryview)):
        data = bytes(source)
    elif isinstance(source, (str, os.PathLike)):
        name = os.path.basename(os.fspath(source))
        try:
            size = os.path.getsize(source)
            if size > FILE_MOST:
                raise MapError(f"'{name}' is too big ({size / 1e6:.0f} MB; {FILE_MOST / 1e6:.0f} MB at most). Take a "
                               "smaller square.")
            with open(source, "rb") as fh:
                data = fh.read()
        except FileNotFoundError:
            raise MapError(f"The map file '{name}' is not there.") from None
        except IsADirectoryError:
            raise MapError(f"'{name}' is a folder, not a map file.") from None
        except (OSError, ValueError) as e:
            why = getattr(e, "strerror", None) or "its name is not usable"
            raise MapError(f"The map file '{name}' cannot be read ({why}).") from None
    else:
        raise MapError("A map is read from a file or from the answer's bytes.")
    if data[:2] == b"\x1f\x8b":
        data = _unpacked(data)
    if len(data) > FILE_MOST:
        raise MapError(f"This map is too big ({len(data) / 1e6:.0f} MB; {FILE_MOST / 1e6:.0f} MB at most). Take a "
                       "smaller square.")
    return data


def _unpacked(data: bytes) -> bytes:
    """A packed file (.osm.gz), never more than ``FILE_MOST`` of it (a small file can unpack to thousands of GB)."""
    out, size = [], 0
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as fh:
            while True:
                piece = fh.read(1 << 20)
                if not piece:
                    return b"".join(out)
                size += len(piece)
                if size > FILE_MOST:
                    raise MapError(f"This packed map is too big: more than {FILE_MOST / 1e6:.0f} MB. Take a smaller "
                                   "square.")
                out.append(piece)
    except (EOFError, OSError, zlib.error):
        raise MapError("This packed map file is damaged or was not downloaded completely. Download it again.") from None


CUT_OFF = "This map file stops in the middle: it was not downloaded completely. Download it again."


def _words_of_page(text: str) -> str:
    """What an error page says, on one short line."""
    text = re.sub(r"(?is)<(script|style|head)\b.*?</\1\s*>", " ", text[:20000])
    text = re.sub(r"<[^>]*>", " ", text)
    text = re.sub(r"&[a-z]+;|&#[0-9]+;", " ", text)
    text = " ".join(text.split())
    i = text.lower().find("error")
    text = text[i:] if i > 0 else text
    return text[:160]


def _load(raw: _Raw, data: bytes) -> None:
    head = data[:4096].lstrip(b"\xef\xbb\xbf \t\r\n\x00")
    low = head.lower()
    if not data.strip(b" \t\r\n\x00\xef\xbb\xbf"):
        raise MapError("This map file is empty.")
    if data[:2] == b"PK":
        raise MapError("This is a zip file. Unpack it first and choose the .osm file inside.")
    if b"OSMHeader" in data[:64]:
        raise MapError("This is a packed .pbf map of a whole region. Take an .osm file of the square instead (on "
                       "openstreetmap.org: Export).")
    if low.startswith((b"<!doctype html", b"<html")) or (low.startswith(b"<?xml") and b"<html" in low):
        said = _words_of_page(data[:40000].decode("utf-8", "replace"))
        raise MapError("The map service sent a message instead of a map" + (f": {said}" if said else "."))
    wide = data[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in data[:4]
    if low[:1] in (b"{", b"[") or (wide and (b"{" in data[:8])):
        _load_json(raw, data)
    elif low[:1] == b"<" or wide:
        _load_xml(raw, data)
    else:
        raise MapError("This is not a map file. Take the map service's answer (.json) or an .osm file.")


def _load_json(raw: _Raw, data: bytes) -> None:
    try:
        d = json.loads(data.rstrip(b"\x00"))
    except json.JSONDecodeError as e:
        end = len(e.doc.rstrip())
        if e.pos >= end - 1 or e.msg.startswith("Unterminated string"):
            raise MapError(CUT_OFF) from None
        raise MapError(f"This map file is damaged (line {e.lineno}). Download it again.") from None
    except (UnicodeDecodeError, ValueError, RecursionError, MemoryError):
        raise MapError("This map file is damaged. Download it again.") from None
    if isinstance(d, dict) and d.get("type") in ("FeatureCollection", "Feature", "Topology"):
        raise MapError("This is a GeoJSON file. Take the map service's own answer or an .osm file.")
    if not isinstance(d, dict) or not isinstance(d.get("elements"), list):
        raise MapError("This is not a map: it has no list of map elements.")
    if isinstance(d.get("remark"), str):
        raw.remark = " ".join(d["remark"].split())[:200]
    o = d.get("osm3s")
    if isinstance(o, dict) and isinstance(o.get("timestamp_osm_base"), str):
        raw.date = o["timestamp_osm_base"][:10]
    # The new query prints a count before its elements, even in an empty square.
    elements = d["elements"]
    if str(d.get("generator", "")).lower().startswith("overpass") or (isinstance(o, dict) and "timestamp_osm_base" in o):
        if not elements or not isinstance(elements[0], dict) or elements[0].get("type") != "count":
            raw.older_download = True
    for e in elements:
        if not isinstance(e, dict):
            raw.damaged += 1
            continue
        kind, ref, tags = e.get("type"), _ref(e.get("id")), _tags(e.get("tags"))
        if kind == "node":
            raw.node(ref, e.get("lat"), e.get("lon"), tags)
        elif kind == "way":
            refs = e.get("nodes")
            refs = [_ref(r) for r in refs] if isinstance(refs, list) else None
            raw.way(ref, refs, _geometry(e.get("geometry")), tags)
        elif kind == "relation":
            ms = []
            for m in e.get("members") if isinstance(e.get("members"), list) else ():
                if isinstance(m, dict) and _ref(m.get("ref")) is not None:
                    pts = _geometry(m.get("geometry"))
                    if pts:
                        raw.grew(len(pts))
                    ms.append((m.get("type"), _ref(m.get("ref")), str(m.get("role") or ""), pts))
            raw.rel(ref, ms, tags)
        elif kind not in ("count", "area", "changeset", "timeline"):
            raw.damaged += 1


def _geometry(g) -> list | None:
    """The points of ``out geom``: a list of {"lat", "lon"}; null = a point outside the asked square."""
    if not isinstance(g, list):
        return None
    return [_latlon(p.get("lat"), p.get("lon")) if isinstance(p, dict) else None for p in g]


class _Stop(Exception):
    pass


def _load_xml(raw: _Raw, data: bytes) -> None:
    cur: list = [None]                    # the element being read: [kind, ref, tags, refs, points, members, skip, lat, lon]
    root: list = [None]
    member: list = [None]
    in_remark: list = [False]

    def start(name, a):
        if root[0] is None:
            root[0] = name
            if name != "osm":
                raise _Stop
            raw.date = raw.date or a.get("timestamp_osm_base", "")[:10]
            return
        c = cur[0]
        if name in ("node", "way", "relation"):
            skip = a.get("action") == "delete" or a.get("visible") == "false"
            cur[0] = [name, _ref(a.get("id")), {}, [], [], [], skip, a.get("lat"), a.get("lon")]
        elif name == "tag" and c is not None:
            k = a.get("k")
            if k:
                c[2][k[:TAG_MOST]] = a.get("v", "").strip()[:TAG_MOST]
        elif name == "nd" and c is not None:
            p = _latlon(a["lat"], a["lon"]) if "lat" in a and "lon" in a else None
            if member[0] is not None:
                member[0][3].append(p)
            else:
                c[3].append(_ref(a.get("ref")))
                c[4].append(p)
        elif name == "member" and c is not None:
            member[0] = [a.get("type"), _ref(a.get("ref")), a.get("role", ""), []]
        elif name == "bounds" and c is None:
            lo, hi = _latlon(a.get("minlat"), a.get("minlon")), _latlon(a.get("maxlat"), a.get("maxlon"))
            if lo and hi and lo[0] < hi[0] and lo[1] < hi[1] and raw.box is None:
                raw.box = (*lo, *hi)
        elif name == "remark":
            in_remark[0] = True
        elif name == "meta" and "osm_base" in a:
            raw.date = raw.date or a["osm_base"][:10]

    def end(name):
        c = cur[0]
        if name == "remark":
            in_remark[0] = False
        elif name == "member" and member[0] is not None:
            m, member[0] = member[0], None
            if c is not None and m[1] is not None:
                raw.grew(len(m[3]))
                c[5].append((m[0], m[1], m[2], m[3] or None))
        elif name in ("node", "way", "relation") and c is not None:
            cur[0] = None
            if c[6]:
                return
            if name == "node":
                raw.node(c[1], c[7], c[8], c[2])
            elif name == "way":
                raw.way(c[1], c[3], c[4] if any(p is not None for p in c[4]) else None, c[2])
            else:
                raw.rel(c[1], c[5], c[2])

    def text(s):
        if in_remark[0] and len(raw.remark) < 200:
            raw.remark = " ".join((raw.remark + s).split())[:200]

    def doctype(*_a):
        raise MapError("This file holds more than a map (its own document rules), so it is not opened.")

    p = expat.ParserCreate()
    p.buffer_text = True
    p.StartElementHandler, p.EndElementHandler, p.CharacterDataHandler = start, end, text
    p.StartDoctypeDeclHandler = doctype
    try:
        for i in range(0, len(data), 1 << 20):
            p.Parse(data[i:i + (1 << 20)], False)
        p.Parse(b"", True)
    except _Stop:
        if root[0] == "osmChange":
            raise MapError("This is a list of map changes, not a map. Take an .osm file.") from None
        name = {"gpx": "a GPS track (GPX)", "kml": "a Google Earth file (KML)", "svg": "a drawing (SVG)",
                "html": "a web page"}.get(str(root[0]).split(":")[-1].lower(), "another kind of file")
        raise MapError(f"This is {name}, not a map. Take an .osm file.") from None
    except expat.ExpatError as e:
        code = expat.errors.codes
        if e.code in (code[expat.errors.XML_ERROR_NO_ELEMENTS], code[expat.errors.XML_ERROR_UNCLOSED_TOKEN],
                      code[expat.errors.XML_ERROR_UNCLOSED_CDATA_SECTION], code[expat.errors.XML_ERROR_PARTIAL_CHAR]):
            raise MapError(CUT_OFF) from None
        raise MapError(f"This map file is damaged (line {e.lineno}). Download it again.") from None
    except (ValueError, LookupError, RecursionError) as e:
        if isinstance(e, MapError):
            raise
        raise MapError("This map file is damaged. Download it again.") from None


# --------------------------------------------------------------------------------------------------- what a thing is

YES = {"yes", "true", "1"}


def _is_area(tags: dict, closed: bool) -> bool:
    return closed and tags.get("area") != "no"


def _land(tags: dict) -> str:
    """The value that says what the ground is there ("" = nothing we know)."""
    v = tags.get("landuse", "")
    if v and v not in ("no", "reservoir", "basin"):
        return v
    v = tags.get("natural", "")
    if v in LAND_NATURAL:
        return v
    for key, known in (("leisure", LAND_LEISURE), ("amenity", LAND_AMENITY), ("aeroway", LAND_AERO),
                       ("man_made", LAND_MADE)):
        if tags.get(key) in known:
            return tags[key]
    if tags.get("place") == "square" or tags.get("highway") in ("pedestrian", "footway"):
        return "square"
    if tags.get("highway") in ("rest_area", "services"):
        return "parking"
    if tags.get("highway") and tags["highway"] not in NO_ROAD:
        return "roadway"
    if tags.get("railway") == "platform" or tags.get("public_transport") == "platform" \
            or tags.get("highway") == "platform":
        return "platform"
    if tags.get("power") in ("substation", "plant"):
        return "substation"
    return ""


def _water(tags: dict) -> str:
    """The kind of standing or wide water an area is ("" = none)."""
    if tags.get("natural") == "water":
        return tags.get("water") or "water"
    if tags.get("waterway") in ("riverbank", "dock"):
        return {"riverbank": "river"}.get(tags["waterway"], tags["waterway"])
    if tags.get("landuse") in ("reservoir", "basin"):
        return tags["landuse"]
    return ""                                         # (a bay's or a sea's area only names it: the coast line draws it)


def _old_rail(tags: dict) -> str:
    """Why no train runs on this line ("" = one does, or it is no railway): "abandoned", "disused", "construction" …"""
    v = tags.get("railway", "")
    if v in RAIL_OLD:
        return v
    if v in RAILS:
        return next((k for k in ("abandoned", "disused") if tags.get(k) in YES), "")
    return next((k for k in RAIL_OLD if tags.get(f"{k}:railway") in RAILS), "") if not v else ""


def _details(tags, area):
    """Details shared by tagged points, lines and areas. Keep the original kind too."""
    water = tags.get("waterway")
    if water in WATER_FEATURES:
        yield "water_feature", water, area
    elif tags.get("lock", "no") != "no" or tags.get("lock_name"):
        yield "water_feature", "lock", area
    elif "whitewater" in tags or any(k.startswith("whitewater:") for k in tags):
        yield "water_feature", "whitewater", area
    if tags.get("natural") in TERRAIN:
        yield "terrain", tags["natural"], area
    if tags.get("man_made") in STRUCTURES:
        yield "structure", tags["man_made"], area
    tourism = tags.get("tourism")
    landmark = tags.get("historic") or (tourism if tourism in ("artwork", "attraction") else tags.get("heritage"))
    if landmark and landmark != "no":
        yield "landmark", landmark, area


def kinds_of(tags: dict, closed: bool) -> list:
    """What a way or an area with these tags is: [(kind, what, is an area)] – mostly one, none for what is left alone."""
    out = []
    if not tags:
        return out
    area = _is_area(tags, closed)
    if area:
        b = tags.get("building", "")
        water = _water(tags)
        if tags.get("man_made") in TANKS:
            out.append(("tank", tags["man_made"], True))
        elif b and b != "no":
            out.append(("building", b, True))
        elif water:
            out.append(("water", water, True))
        elif tags.get("man_made") in QUAYS:
            out.append(("quay", tags["man_made"], True))
        else:
            land = _land(tags)
            roadish = land in ("square", "roadway") and tags.get("area") not in YES and tags.get("place") != "square"
            if land and not roadish:
                out.append(("land", land, True))
        if tags.get("railway") in ("turntable", "traverser"):
            out.append(("rail_point", tags["railway"], True))
    if tags.get("natural") == "coastline":
        out.append(("coast", "coastline", False))
    h = tags.get("highway", "")
    if h and h not in NO_ROAD and not (area and tags.get("area") in YES):
        out.append(("road", h, False))
    old = _old_rail(tags)
    if old:
        out.append(("rail_old", old, False))
    elif tags.get("railway") in RAILS:
        out.append(("rail", tags["railway"], False))
    elif tags.get("railway") == "platform" and not area:
        out.append(("rail_point", "platform", False))
    if tags.get("waterway") in RIVERS:
        out.append(("river", tags["waterway"], False))
    if tags.get("man_made") in QUAYS and not area:
        out.append(("quay", tags["man_made"], False))
    if tags.get("barrier") in FENCES:
        out.append(("fence", tags["barrier"], False))
    if tags.get("natural") == "tree_row":
        out.append(("trees", "tree_row", False))
    if area and tags.get("building:part", "no") != "no":
        out.append(("building_part", tags["building:part"], True))
    if not out:
        if tags.get("tunnel") in ("culvert", "building_passage"):
            out.append(("passage", tags["tunnel"], area))
        elif "bridge:structure" in tags or "bridge:movable" in tags:
            out.append(("passage", "bridge", area))
        elif tags.get("covered", "no") != "no":
            out.append(("passage", "covered", area))
    out.extend(_details(tags, area))
    return out


# ----------------------------------------------------------------------------------------------- things from raw ways

def _line_of(raw: _Raw, way: list) -> tuple:
    """([(points, node numbers)], how many points are missing): a way's line, in runs between missing points."""
    refs, pts, _t = way
    n = max(len(refs or ()), len(pts or ()))
    runs, cur, ids, missing = [], [], [], 0
    for i in range(n):
        ref = refs[i] if refs and i < len(refs) else None
        p = pts[i] if pts and i < len(pts) else None
        if p is None and ref is not None:
            p = raw.nodes.get(ref)
        if p is None:
            missing += 1
            if len(cur) >= 2:
                runs.append((cur, ids))
            cur, ids = [], []
            continue
        if cur and cur[-1] == p:
            continue                                   # a point twice in a row
        cur.append(p)
        ids.append(ref)
    if len(cur) >= 2:
        runs.append((cur, ids))
    return runs, missing


def _key(p):
    """What two ends of outline pieces are compared by: the place (a file may give shapes without numbers)."""
    return (round(p[0], 7), round(p[1], 7))


def join_rings(pieces: list) -> tuple:
    """(closed outlines, open pieces) from pieces of outlines (lists of (lat, lon)), joined end to end wherever two
    meet – in any order and any direction, as a relation holds them."""
    rings, chains = [], []
    for p in pieces:
        (rings if len(p) >= 4 and _key(p[0]) == _key(p[-1]) else chains).append(list(p))
    ends: dict = {}
    for i, c in enumerate(chains):
        if len(c) < 2 or _key(c[0]) == _key(c[-1]):
            continue                                   # a point, or there and back: no outline
        for e in (0, -1):
            ends.setdefault(_key(c[e]), []).append(i)
    used = [len(c) < 2 or _key(c[0]) == _key(c[-1]) for c in chains]
    open_ = []

    def grow(line):
        while _key(line[0]) != _key(line[-1]) or len(line) < 4:
            k = _key(line[-1])
            j = next((j for j in ends.get(k, ()) if not used[j]), None)
            if j is None:
                return False
            used[j] = True
            c = chains[j]
            line.extend((c if _key(c[0]) == k else c[::-1])[1:])
        return True

    for i, c in enumerate(chains):
        if used[i]:
            continue
        used[i] = True
        line = list(c)
        if grow(line):
            rings.append(line)
            continue
        line.reverse()
        if grow(line):
            rings.append(line)
        else:
            open_.append(line)
    return rings, open_


def _ring_array(points) -> np.ndarray | None:
    a = np.asarray(points, float).reshape(-1, 2)
    if len(a) > 1 and (a[0] == a[-1]).all():
        a = a[:-1]
    if len(a) > 1:
        a = a[np.r_[True, (a[1:] != a[:-1]).any(1)]]
    return a if len(a) >= 3 else None


def _things(raw: _Raw) -> tuple:
    things, missing, holes = [], 0, 0
    in_relation = set()                                # ways whose tags count through their relation
    members_of = {m[1] for _ref, (members, _t) in raw.rels.items() for m in members}
    # A building relation groups outlines and parts. Never subtract parts as courtyard rings.
    # A member sent only by the downward recursion has its role but no tags.
    for members, tags in raw.rels.values():
        if tags.get("type") != "building":
            continue
        for typ, ref, role, pts in members:
            if typ != "way" or role not in ("outline", "part"):
                continue
            if ref not in raw.ways and pts:
                raw.way(ref, None, pts, {})
            if ref in raw.ways:
                raw.ways[ref][2].setdefault("building:part" if role == "part" else "building", "yes")
    for ref in sorted(raw.rels):
        members, tags = raw.rels[ref]
        group = tags.get("type") == "building"
        default = "multipolygon" if tags.get("building") or tags.get("building:part") or tags.get("natural") else ""
        if not group and tags.get("type", default) != "multipolygon":
            continue
        kinds = ([("building_relation", tags.get("building") or "yes", True)] if group else
                 [k for k in kinds_of(tags, True) if k[2]])
        pieces, lost, had = [], 0, set()
        for typ, mref, role, pts in members:
            if typ not in ("way", None) or role not in ("outer", "inner", "", "outline"):
                continue
            if mref is not None and mref in had:
                continue                               # named twice: it would take itself away
            had.add(mref)
            way = raw.ways.get(mref)
            if way is None and not pts:
                lost += 1
                continue
            runs, miss = _line_of(raw, [way[0] if way else None, pts or way[1], {}])
            lost += bool(miss)
            pieces += [r[0] for r in runs]
            if way is not None and role != "inner" and kinds and not group:
                # A repeated outline counts once, but it may also be a separate building part.
                own = {(k, v) for k, v, area in kinds_of(way[2], True) if area}
                in_relation.update((mref, k) for k, v, _ in kinds if (k, v) in own)
        if not kinds:
            continue
        rings, open_ = join_rings(pieces)
        rings = [r for r in (_ring_array(r) for r in rings) if r is not None]
        open_ = [np.asarray(o, float) for o in open_ if len(o) >= 2]
        if not group and not rings and not open_:
            missing += 1
            continue
        holes += bool(lost)
        for kind, what, _a in kinds:
            links = tuple((role, f"{typ}/{mid}") for typ, mid, role, _ in members) if group else ()
            things.append(Thing(f"relation/{ref}", kind, what, tags, rings=rings, open=open_, members=links))
    for ref in sorted(raw.ways):
        way = raw.ways[ref]
        tags = way[2]
        if not tags:
            continue
        runs, miss = _line_of(raw, way)
        refs = way[0] or ()
        closed = len(refs) >= 4 and refs[0] is not None and refs[0] == refs[-1]
        if not closed and not miss and len(runs) == 1 and len(runs[0][0]) >= 4:
            closed = _key(runs[0][0][0]) == _key(runs[0][0][-1])
        kinds = kinds_of(tags, closed)
        if not kinds:
            missing += not closed and ref not in members_of and any(
                k[2] for k in kinds_of(tags, True))    # an area whose outline does not close
            continue
        if not runs:
            missing += 1
            continue
        holes += bool(miss)
        for kind, what, area in kinds:
            if area:
                if (ref, kind) in in_relation:
                    continue
                if miss:
                    rings, open_ = join_rings([r[0] for r in runs])
                else:
                    rings, open_ = [runs[0][0]], []
                rings = [r for r in (_ring_array(r) for r in rings) if r is not None]
                open_ = [np.asarray(o, float) for o in open_]
                if rings or open_:
                    things.append(Thing(f"way/{ref}", kind, what, tags, rings=rings, open=open_))
                else:
                    missing += 1
            else:
                for i, (pts, ids) in enumerate(runs):
                    things.append(Thing(f"way/{ref}" + (f"#{i + 1}" if len(runs) > 1 else ""), kind, what, tags,
                                        points=np.asarray(pts, float), nodes=tuple(ids)))
    for ref in sorted(raw.node_tags):
        tags = raw.node_tags[ref]
        for kind, what, _ in _details(tags, False):
            things.append(Thing(f"node/{ref}", kind, what, tags, points=np.asarray([raw.nodes[ref]], float), nodes=(ref,)))
        if tags.get("natural") == "tree":
            things.append(Thing(f"node/{ref}", "tree", tags.get("leaf_type") or "tree", tags,
                                points=np.asarray([raw.nodes[ref]], float), nodes=(ref,)))
        if tags.get("railway") in RAIL_POINTS:
            things.append(Thing(f"node/{ref}", "rail_point", tags["railway"], tags,
                                points=np.asarray([raw.nodes[ref]], float), nodes=(ref,)))
    return things, missing, holes


def _n(k: int, one: str, more: str) -> str:
    return f"{k} {one if k == 1 else more}"


def read(*sources) -> MapData:
    """The map from one or several files or answers (paths or bytes). ``MapError`` in words for one that cannot be used."""
    if len(sources) == 1 and isinstance(sources[0], (list, tuple)):
        sources = tuple(sources[0])
    if not sources:
        raise MapError("There is no map file to read.")
    raw = _Raw()
    remarks = []
    size = 0
    for s in sources:
        raw.remark = ""
        data = _bytes_of(s)
        size += len(data)
        if size > FILE_MOST:
            raise MapError(f"These maps together are too big (more than {FILE_MOST / 1e6:.0f} MB). Take a smaller square.")
        try:
            _load(raw, data)
        except MemoryError:
            raise MapError("This map is too big for this computer's memory. Take a smaller square.") from None
        del data
        if raw.remark:
            remarks.append(raw.remark)
    if len(sources) > 1:
        raw.box = None                                 # each piece names its own square
    errors = [r for r in remarks if "error" in r.lower() or "timed out" in r.lower()]
    if errors and not (raw.nodes or raw.ways or raw.rels):
        raise MapError(f"The map service gave up before it sent anything ({errors[0]}). Try again in a minute, or take a "
                       "smaller square.")
    things, missing, holes = _things(raw)
    m = MapData(things, box=raw.box, date=raw.date, incomplete=bool(errors))
    m.tagged_nodes = [(ref, raw.nodes[ref], tags) for ref, tags in sorted(raw.node_tags.items())]
    for ref, tags in raw.node_tags.items():
        kind = ("stop" if tags.get("highway") == "bus_stop" or tags.get("public_transport") == "platform" else
                "bench" if tags.get("amenity") == "bench" else "swing" if tags.get("playground") == "swing" else
                "gate" if tags.get("barrier") in ("gate", "lift_gate", "swing_gate") else
                "door" if tags.get("entrance") not in (None, "no") else "")
        if kind and ref in raw.nodes:
            m.ground_points.append((*raw.nodes[ref], kind))
    if errors:
        m.notes.append("The map service stopped before it was done: a part of this place is missing. Fetch it again.")
    if raw.older_download:
        m.notes.append("This map may lack newer details. Use Get it again to fetch them.")
    if holes:
        m.notes.append(_n(holes, "thing reaches", "things reach") + " past the edge of the map file: drawn as far as "
                       "the file goes.")
    if missing:
        m.notes.append(_n(missing, "thing has", "things have") + " no usable shape in this file: left out.")
    if raw.bad_places:
        m.notes.append(_n(raw.bad_places, "point has", "points have") + " no real place on earth: left out.")
    if raw.damaged:
        m.notes.append(_n(raw.damaged, "entry is", "entries are") + " damaged: left out.")
    if not things:
        m.notes.append("This map is empty here: no streets, water or buildings.")
    return m
