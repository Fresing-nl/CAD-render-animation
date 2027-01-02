"""A real place kept beside the project (task 0863b, study 0636 R4): the square, where its data comes from, and the folder
``<project>_place/`` it lies in. **No Blender, no network** – what fetches it is ``blender/place_fetch.py``, the one file
that may. The hand-over note: ``tasks/0863/FETCH-API.md``.

**One table** (``SOURCES``): the map, the heights, the land cover, the Dutch shore, the Dutch railways – what is sent, to whom, why, whose data it is. The
question before the first request, the page for a company's IT (``docs/COMPANY-USE.md``), the credits and the check on every
address read this table and nothing else.

**The folder** holds the answers as they came (each file named after its content), ``place.json`` (the square; per source its
date, credit, files with size and checksum) and ``CREDITS.txt``. ``place.json`` is replaced last, in one go: until then the
place of before is whole; a folder without one counts as not there. ``load`` reads it on any machine, without a network, into a ``Kept``: ``map``, ``ground``,
``cover`` and ``make()`` – the place in the Outdoor tab's own data (``core/real_place.py``).

Everything that cannot be used raises ``PlaceStoreError``: one plain sentence.
"""

from __future__ import annotations

import datetime as _dt
import functools
import gzip
import hashlib
import io
import json
import math
import os
import re
import shutil
import time
import urllib.parse as _parse
import uuid
import zipfile
from dataclasses import dataclass, field, replace

import numpy as np

from . import geo, geotiff, mapdata, place_far, place_nl, place_nl_houses, place_prorail, real_place, real_shapes

FORMAT = "fresing-place"
FORMAT_VERSION = 1
PLACE_JSON = "place.json"
CREDITS_TXT = "CREDITS.txt"
FOLDER_END = "_place"
STAGE = ".new-"                         # the folder new files wait in, inside the place's folder
MAP_FILE = "map.json.gz"                # (in the folder with the first 8 characters of its checksum in the name)
OURS = re.compile(r"(map|heights|cover|coast_land|coast_bed|nl_land|nl_roofs|nl_photo|rail_nl|far_heights|far_cover|photo)-[A-Za-z0-9-]{1,30}\.(json\.gz|zip|jpg)")
FILE_MOST = 400_000_000                 # bytes of one kept file
POINTS_MOST = 16_000_000                # points read from the height file at once; a bigger square is read coarser


class PlaceStoreError(ValueError):
    """A place that cannot be kept or read; the message says why in plain words."""


# ------------------------------------------------------------------------------------------------------------ the table

@dataclass(frozen=True)
class Source:
    key: str
    title: str                          # "Streets, water, buildings"
    sends: str                          # what goes out, in words
    why: str
    to: str                             # whose server
    base: str                           # every address asked starts with this
    credit: str
    link: str                           # where the credit points (printed as it is)
    licence: str
    note: str = ""
    state: str = ""                     # of when the data is, where the answer does not say it
    short: str = ""                     # the credit where the whole one does not fit (a picture's stamp): the makers' names


SOURCES = (
    Source("map", "Map: streets, water, land use, buildings, trees",
           "the four corners of the square (latitude and longitude)",
           "the map inside that square",
           "a public server with OpenStreetMap's map (overpass.private.coffee, run by the association Private.coffee, "
           "Graz, Austria)",
           # its terms, read 23 Dec 2026: any project, commercial use too, no rate limit; not for military use; a
           # User-Agent with a contact, POST. Not overpass-api.de: that one is for OpenStreetMap's own community, "usage in
           # commercial apps … is against the usage policy in pretty much all cases" (its operators, OSM wiki).
           "https://overpass.private.coffee/api/",
           "© OpenStreetMap contributors", "openstreetmap.org/copyright",
           "Open Database License (ODbL) 1.0",
           "Ground, streets and buildings made from this map stay under the ODbL when the project itself is given to "
           "someone else. Pictures and films are free to sell, with the credit."),
    Source("heights", "Heights of the ground, 30 m",
           "which file of 1 degree by 1 degree (about 70 x 110 km) and which part of it",
           "how high the ground lies",
           "Amazon's public file store (copernicus-dem-30m, Frankfurt)",
           "https://copernicus-dem-30m.s3.amazonaws.com/",
           "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 "
           "provided under COPERNICUS by the European Union and ESA; all rights reserved",
           "dataspace.copernicus.eu", "Copernicus DEM licence (free, also for commercial use)",
           "The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability "
           "for any use of the Copernicus WorldDEM-30.", "2011 to 2015",
           "Heights: Copernicus WorldDEM-30 © DLR e.V. 2010-2014, © Airbus Defence and Space GmbH 2014-2018, all rights reserved"),
    Source("cover", "Land cover, 10 m: woods, fields, bare ground",
           "which file of 3 degrees by 3 degrees (about 200 x 330 km) and which part of it",
           "what grows where the map says nothing",
           "Amazon's public file store (esa-worldcover, Frankfurt)",
           "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/",
           "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover "
           "consortium", "esa-worldcover.org", "Creative Commons Attribution 4.0 (CC BY 4.0)", "", "2021",
           "Land cover: © ESA WorldCover 2021, modified Copernicus Sentinel data"),
    # task 0863c: the Dutch shore (``place_nl``). Only asked of a square near it, and only when the map shows a shore in it
    Source("coast_land", "Dutch shore: heights of the land, 0.5 m",
           "the corners of the square in metres of the Dutch grid", "dunes, dykes and quays as they are",
           "the Dutch government's map service (PDOK, service.pdok.nl)",
           "https://service.pdok.nl/rws/ahn/wcs/", "Land heights: AHN", "ahn.nl", "CC0 1.0", "", "2020 to 2022"),
    Source("coast_bed", "Dutch shore: the sea bed, 20 m",
           "which part of its one file for the whole coast", "how deep the water is and how the beach runs into it",
           "Rijkswaterstaat's public file store (downloads.rijkswaterstaatdata.nl)",
           "https://downloads.rijkswaterstaatdata.nl/bodemhoogte_20mtr/", "Sea bed: Rijkswaterstaat", "data.overheid.nl",
           "CC0 1.0", "", "up to 2025", "Rijkswaterstaat"),
    # task 0863f: the Netherlands in detail (``place_nl``). Only asked of a square that lies in the country altogether
    Source("nl_land", "Netherlands: heights of the ground, measured from the air",
           "the corners of the square in metres of the Dutch grid",
           "dykes, ditches and mounds as they are, a height every metre (every 2 m in a square over 4 km²)",
           "the Dutch government's map service (PDOK, service.pdok.nl)",
           "https://service.pdok.nl/rws/ahn/wcs/", "Land heights: AHN", "ahn.nl", "CC0 1.0", "", "2020 to 2022"),
    Source("nl_roofs", "Netherlands: true roofs of the buildings",
           "the corners of the square in metres of the Dutch grid", "each building's own roof shape and height",
           "3DBAG, TU Delft and 3DGI (api.3dbag.nl)", "https://api.3dbag.nl/latest/features/", place_nl_houses.CREDIT,
           "docs.3dbag.nl/en/copyright", "Creative Commons Attribution 4.0 (CC BY 4.0)",
           "changed: only the roof faces are kept, and a roof of the app is fitted to each building's"),
    Source("nl_photo", "Netherlands: photo from above, 25 cm",
           "the corners of the square in metres of the Dutch grid", "how the ground looks from the air",
           "the Dutch government's map service (PDOK, service.pdok.nl)",
           "https://service.pdok.nl/hwh/luchtfotorgb/wms/", "Photo from above: Beeldmateriaal Nederland", "pdok.nl",
           "Creative Commons Attribution 4.0 (CC BY 4.0)",
           "changed: its colours are shown a little darker, and it is mixed with the app's own ground where the camera is low",
           "summer 2025", "Beeldmateriaal Nederland"),
    # task 0906c: the Netherlands' railways (``place_prorail``). Only asked when railways are wanted, of a square in the
    # Netherlands, and only when the map shows a railway in it
    Source("rail_nl", "Dutch railways: tracks, turnouts, platforms, masts",
           "the corners of the square in metres of the Dutch grid", "the railway at its true place, with its bends and heights",
           "ProRail's map service (maps.prorail.nl)", "https://maps.prorail.nl/arcgis/rest/services/", "Railways: ProRail, CC BY 4.0", "maps.prorail.nl",
           "Creative Commons Attribution 4.0 (CC BY 4.0)", short="ProRail, CC BY 4.0"),
    # task 0863d: only asked for with the tick "Satellite photo on it". Licence and credit as the files' own tags and Amazon's
    # register of open data say them (read 30 Dec 2026)
    Source("photo", "Satellite photo of the far land",
           "which files of 1 degree by 1 degree (about 70 x 110 km) and which parts of them",
           "what the land looks like from above, out to 30 km",
           "Amazon's public file store (esa-worldcover-s2, Frankfurt)",
           "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/",
           "Land cover and satellite photo: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by "
           "ESA WorldCover consortium", "esa-worldcover.org", "Creative Commons Attribution 4.0 (CC BY 4.0)", "", "2021",
           "Land cover, satellite photo: © ESA WorldCover 2021, modified Copernicus Sentinel data"),
    Source("weather", "Weather of that day",
           "latitude and longitude to four decimal places", "the forecast and, if requested, waves",
           "MET Norway (api.met.no)", "https://api.met.no/weatherapi/",
           "Based on data from MET Norway", "api.met.no", "CC BY 4.0"),
)
COAST = ("coast_land", "coast_bed")
PHOTO = "nl_photo"
ROOFS = "nl_roofs"
RAIL_NL = "rail_nl"                     # task 0906c: only when railways are wanted
NL = ("nl_land", ROOFS, PHOTO)
ROW = {"far_heights": "heights", "far_cover": "cover"}     # task 0863d: more parts of the same servers' files, the same yes
FAR = (*ROW, "photo")                                     # what the far land is made from (``place_far``)
ALL_KEYS = tuple(s.key for s in SOURCES if s.key not in FAR and s.key != "weather")
EVERY = ALL_KEYS + FAR
KEYS = tuple(k for k in ALL_KEYS if k not in COAST + NL + (RAIL_NL,))    # what every place needs
MAYBE = COAST + NL + (RAIL_NL,)         # a place can be made without these: one that fails is said, never in the way
SHORE_KM = 40.0                         # km from the nearest tide gauge: further inland no Dutch shore is asked for
# Optional transports of the map share its project entry. They are never extra files to fetch for a square.
MAP_SERVICES = (
    Source("map_tiles", "Simpler map if the first server is busy", "the numbers of the tiles covering the square",
           "streets, buildings, land and water", "OpenFreeMap (tiles.openfreemap.org)",
           "https://tiles.openfreemap.org/", "OpenFreeMap © OpenMapTiles · © OpenStreetMap contributors",
           "openstreetmap.org/copyright", "ODbL 1.0, OpenMapTiles schema CC BY"),
    Source("region", "Keep a region", "the region name", "a detailed offline map",
           "Geofabrik (download.geofabrik.de)", "https://download.geofabrik.de/",
           "© OpenStreetMap contributors", "openstreetmap.org/copyright", "ODbL 1.0"),
)
SOURCES += MAP_SERVICES
BY_KEY = {s.key: s for s in SOURCES}
NEVER_SENT = "Never sent: your project, your model, file or part names, your name, an account."
OWN_SERVER = "your organisation's own server"


def row(key: str) -> Source:
    """The table's row a source belongs to; the far land's heights and land cover under a title of their own."""
    s = BY_KEY[ROW.get(key, key)]
    return s if key not in ROW else replace(s, key=key, title=f"The far land: {s.title[0].lower()}{s.title[1:]}")


@dataclass(frozen=True)
class Policy:
    """What the company's set-up files say (``policy``): ``use`` "off" / "ask" / "on", ``servers`` {source: address}."""
    use: str = "ask"
    servers: dict = field(default_factory=dict)
    by: str = ""                        # the set-up's badge that says "off"

    def base(self, key: str) -> str:
        key = ROW.get(key, key)
        return self.servers.get(key) or BY_KEY[key].base

    def own(self, key: str) -> bool:
        return bool(self.servers.get(ROW.get(key, key)))


def server_address(text) -> str:
    """A company's own server address, checked: ``https://…/`` (or ``http://`` on its own network), ending on "/".
    ValueError in words. For the map it is the folder ``interpreter`` lies in."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("no address")
    text = text.strip()
    if any(c.isspace() or ord(c) < 33 for c in text) or "\\" in text:
        raise ValueError("an address has no spaces and no backslashes")
    try:
        p = _parse.urlsplit(text)
        host, _port = p.hostname, p.port
    except ValueError:
        raise ValueError("this is not a web address") from None
    if p.scheme.lower() not in ("https", "http") or not host:
        raise ValueError("an address starts with https:// or http://")
    if p.username is not None or p.password is not None:
        raise ValueError("an address holds no user name or password")
    if p.query or p.fragment or "?" in text or "#" in text:
        raise ValueError("an address ends at its folder: nothing after a ? or #")
    if ".." in p.path.split("/"):
        raise ValueError("an address has no '..'")
    try:
        netloc = host.encode("idna").decode("ascii") if ":" not in host else f"[{host}]"
    except UnicodeError:
        raise ValueError("this is not a web address") from None
    netloc += f":{_port}" if _port else ""
    path = _parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._")
    if path.rstrip("/").endswith("/interpreter"):
        path = path.rstrip("/")[:-len("interpreter")]
    return f"{p.scheme.lower()}://{netloc}{path if path.endswith('/') else path + '/'}"


def policy(setups) -> Policy:
    """The company's word over every set-up in use, the strictest wins: one "off" is enough, "ask" beats "on"; nothing
    said = "ask". A set-up that keeps the app to the organisation's own assets (``"assets": {"online": false}``, written before
    this key was there) and says nothing about real places says "off". A company's servers come before a department's. ``setups``: [(Setup, …)] as ``locations`` gives them."""
    said, by, servers = [], "", {}
    for level in ("company", "department"):
        for item in setups:
            s = item[0]
            if s.level != level:
                continue
            word = s.real_place or ("off" if s.assets.get("online") is False else "")
            if word:
                said.append(word)
                if word == "off" and not by:
                    by = s.badge
            for key, url in s.real_place_servers.items():
                servers.setdefault(key, url)
    use = next((u for u in ("off", "ask", "on") if u in said), "ask")
    return Policy(use, servers, by)


def table(pol: Policy | None = None, want=KEYS) -> list:
    """The rows of the question "what goes where": [{"key", "title", "sends", "to", "host", "why"}]."""
    pol = pol or Policy()
    out, want = [], {ROW.get(k, k) for k in want}
    for s in SOURCES:
        if s.key in want:
            host = _parse.urlsplit(pol.base(s.key)).netloc
            out.append({"key": s.key, "title": s.title, "sends": s.sends, "why": s.why, "host": host,
                        "to": f"{OWN_SERVER} ({host})" if pol.own(s.key) else s.to})
    return out


def allowed(url: str, key: str, pol: Policy | None = None) -> bool:
    """Is this an address under the table's row ``key``? Any other is never asked."""
    plain = _parse.unquote(url)
    return url.isascii() and not any(c.isspace() or ord(c) < 33 for c in url) and ".." not in plain and "\\" not in plain \
        and url.startswith((pol or Policy()).base(key))


def in_table(url: str, pol: Policy | None = None) -> str:
    """Match project sources before optional public services so a company address takes priority."""
    return _project_source(url, pol) or next((s.key for s in MAP_SERVICES if allowed(url, s.key, pol)), "")


def _project_source(url: str, pol: Policy | None = None) -> str:
    """The key of the (first) row an address belongs to, "" when it is in none."""
    return next((k for k in (*ALL_KEYS, "photo", "weather") if allowed(url, k, pol)), "")


# ----------------------------------------------------------------------------------------------------------- the square

@dataclass(frozen=True)
class Square:
    """The picked square: its middle and its sides in metres. Two are the same when they are the same to 10 cm."""
    lat: float
    lon: float
    width: float
    depth: float

    @classmethod
    def of(cls, lat, lon, width, depth=None) -> "Square":
        depth = width if depth is None else depth
        try:
            real_place.box_of(lat, lon, width, depth)
        except real_place.PlaceError as ex:
            raise PlaceStoreError(str(ex)) from None
        lon = (float(lon) + 180.0) % 360.0 - 180.0
        return cls(round(float(lat), 6) + 0.0, round(lon, 6) + 0.0, round(float(width), 1), round(float(depth), 1))

    @classmethod
    def from_data(cls, d) -> "Square":
        try:
            return cls.of(d["lat"], d["lon"], d["width"], d["depth"])
        except (KeyError, TypeError):
            raise PlaceStoreError("This place does not say where it is") from None

    def to_data(self) -> dict:
        return {"lat": self.lat, "lon": self.lon, "width": self.width, "depth": self.depth}

    @property
    def key(self) -> str:
        return hashlib.sha256(json.dumps(self.to_data()).encode()).hexdigest()[:12]

    @property
    def km2(self) -> float:
        return self.width * self.depth / 1e6

    @property
    def step(self) -> float:
        return real_place.step_for(self.width, self.depth)

    def words(self) -> str:
        return f"{geo.in_words(self.lat, self.lon)}, {self.width:,.0f} x {self.depth:,.0f} m"

    def file_name(self) -> str:
        """A folder name for a library: "53.5373 N 9.918 E 1000 x 1000 m" (no character Windows refuses)."""
        return f"{geo.in_words(self.lat, self.lon)} {self.width:.0f} x {self.depth:.0f} m"

    def box(self) -> tuple:
        """(south, west, north, east) in degrees, as the map is asked for."""
        return real_place.box_of(self.lat, self.lon, self.width, self.depth)

    def ll(self, x, y):
        return geo.Local(self.lat, self.lon).ll(x, y)

    def coarser(self) -> int:
        """How many ground points apart the height file is read (1 = at every point of the ground)."""
        x0, y0, x1, y1 = real_place.rect_of(self.width, self.depth)
        n = ((x1 - x0) / self.step + 1) * ((y1 - y0) / self.step + 1)
        k = 1
        while n / (k * k) > POINTS_MOST:
            k *= 2
        return k

    def area(self) -> geotiff.Area:
        return geotiff.Area(real_place.rect_of(self.width, self.depth), self.step * self.coarser())


@dataclass(frozen=True)
class Expect:
    level: str                          # "none" / "note" / "warning" (from 4 km²) – never a block
    mb: float
    seconds: float
    words: str


ROOFS_KM2 = 25.0                        # a bigger square's roofs are more than is fetched (``place_fetch.ROOFS_MOST``)
ROOFS_MB = 12.0                         # a square kilometre of roofs: an estimate from the form's own example (task 0863f)


def expect(sq: Square, want=KEYS) -> Expect:
    """The line under the size before anything is asked: how much comes in and how long it takes. The heights and the
    land cover were measured (task 0863b, four squares of 1 to 100 km²: 3.5 to 7 MB, 4 to 11 s together), the map's share
    is an estimate from study 0636 with 15% extra per km² for the added details."""
    side = math.sqrt(sq.km2)
    mb = (0.3 + 0.40 * sq.km2 if "map" in want else 0) + (3.0 + 0.3 * side if "heights" in want else 0) + (
        0.5 + 0.07 * side if "cover" in want else 0)
    if set(COAST + NL) & set(want):
        p = coast_plan(sq)
        mb += (p.land_mb + p.bed_mb if COAST[0] in want else 0) + (0.75 * p.land_mb if "nl_land" in want and COAST[0] not in want
                                                                   else 0)
        mb += place_nl.photo_plan(p).mb if PHOTO in want else 0
        mb += ROOFS_MB * sq.km2 if ROOFS in want else 0
    if RAIL_NL in want:
        mb += place_prorail.expect_mb(sq.km2)
    mb += sum(v for k, v in place_far.MB.items() if k in want)
    seconds = (10 + 2.3 * sq.km2 if "map" in want else 0) + 5 * sum(k != "map" for k in want) + 20 * ("photo" in want)
    level, size = real_place.size_words(sq.width, sq.depth)
    long = "half a minute" if seconds <= 40 else "a minute" if seconds <= 80 else f"{math.ceil(seconds / 60)} minutes"
    return Expect(level, mb, seconds, f"{size} To fetch: about {max(1, round(mb))} MB, about {long}; longer when the map "
                                      "server is busy.")


# ----------------------------------------------------------------------------------------------- what the servers are asked

_WAYS = ("highway", "railway", "waterway", "water", "natural", "landuse", "leisure", "amenity", "aeroway", "man_made",
         "building", "barrier", "building:part", "historic", "heritage", "lock", "lock_name", "covered",
         "bridge:structure", "bridge:movable")
# areas made of several ways: never the ones that can be as big as a country (a bay, a strait, a nature reserve) – the
# server would send their whole outline
_AREAS = ('["highway"]', '["water"]', '["natural"~"^(' + "|".join(sorted(mapdata.LAND_NATURAL | {"water"})) + ')$"]',
          '["landuse"]', '["leisure"]["leisure"!="nature_reserve"]', '["amenity"]', '["aeroway"]', '["man_made"]',
          '["building"]', '["building:part"]', '["waterway"]')


def query(sq: Square) -> str:
    """The one question to the map server. Only building groups and selected multipolygons. A river's or a country's
    relation would bring its whole course. The time and memory it may take are said and small: the server lets a question in
    only when it has twice that to spare (the Overpass manual, "Commons")."""
    s, w, n, e = sq.box()
    seconds = min(180, int(30 + 5 * sq.km2))
    memory = min(1024, int(128 + 10 * sq.km2)) * 1024 * 1024
    rows = [f'way["{k}"];' for k in _WAYS] + ['way["place"~"^(square|island|islet)$"];'] + \
           [f'relation["type"="multipolygon"]{k};' for k in _AREAS] + \
           ['node["natural"="tree"];', f'node["railway"~"^({"|".join(sorted(mapdata.RAIL_POINTS))})$"];']
    rows += ['relation["type"="building"];', 'way["tunnel"~"^(culvert|building_passage)$"];',
             'node["historic"];', 'node["heritage"];', 'node["lock"];', 'node["lock_name"];']
    for key, values in (("natural", mapdata.TERRAIN), ("man_made", mapdata.STRUCTURES),
                        ("waterway", mapdata.WATER_FEATURES)):
        rows.append(f'node["{key}"~"^({"|".join(sorted(values))})$"];')
    for element in ("way", "node"):
        rows += [f'{element}["tourism"~"^(artwork|attraction)$"];', f'{element}[~"^whitewater(:|$)"~"."];']
    # A count at the front distinguishes this answer from older kept maps without changing their format.
    return (f"[out:json][timeout:{seconds}][maxsize:{memory}][bbox:{s:.6f},{w:.6f},{n:.6f},{e:.6f}];\n(\n"
            + "\n".join(rows) + "\n);\nout count;\nout body;\n>;\nout skel qt;\n")


def degree_files(sq: Square, size: int) -> list:
    """The south-west corners (lat, lon) of the ``size`` x ``size`` degree files the square touches, two file points of
    30 m round it included (a point between two files needs both)."""
    x0, y0, x1, y1 = real_place.rect_of(sq.width, sq.depth)
    by = 100.0 / max(0.05, math.cos(math.radians(min(89.0, abs(sq.lat)))))
    t = np.linspace(0.0, 1.0, 33)
    xs, ys = x0 - by + t * (x1 - x0 + 2 * by), y0 - by + t * (y1 - y0 + 2 * by)
    X = np.concatenate([xs, xs, np.full(33, xs[0]), np.full(33, xs[-1])])
    Y = np.concatenate([np.full(33, ys[0]), np.full(33, ys[-1]), ys, ys])
    lat, lon = sq.ll(X, Y)
    lon = (np.asarray(lon) + 180.0) % 360.0 - 180.0
    out = {(int(math.floor(a / size) * size), int(math.floor(b / size) * size)) for a, b in zip(lat, lon)}
    return sorted(out)


def _corner(lat: int, lon: int, digits: str = "") -> tuple:
    return f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}{digits}", f"{'E' if lon >= 0 else 'W'}{abs(lon):03d}{digits}"


def wants(sq: Square, pol: Policy | None = None, rails: bool = False, *, far: bool = False, photo: bool = False,
          air: bool = False) -> tuple:
    """The sources of this square: ``KEYS``, near the Dutch shore ``COAST`` too, in the Netherlands ``NL`` (the photo from above
    only with ``air``) and, when real tracks are wanted (``rails``), ``RAIL_NL``. An organisation with servers of its own is asked
    for nothing else: without its own ones the heights every place has and the map's railway are used. ``far``: and what the far
    land is made from, ``photo``: with the satellite photo on it (task 0863d)."""
    pol = pol or Policy()
    if far:
        photo = photo and (pol.own("photo") or not pol.servers)
        return wants(sq, pol, rails, air=air) + tuple(k for k in FAR if k != "photo" or photo)
    out = KEYS
    if not (pol.servers and not all(pol.own(k) for k in COAST)) and _near_shore(sq):
        out += COAST
    if _dutch(sq):
        out += tuple(k for k in NL if (air or k != PHOTO) and (k != ROOFS or sq.km2 <= ROOFS_KM2)
                     and (pol.own(k) or not pol.servers))
    if rails and _some_dutch(sq) and (pol.own(RAIL_NL) or not pol.servers):
        out += (RAIL_NL,)
    return out


def has_photo(sq: Square, pol: Policy | None = None) -> bool:
    """A photo from above can be had of this square."""
    return PHOTO in wants(sq, pol, air=True)


@functools.lru_cache(64)
def _dutch(sq: Square) -> bool:
    """The whole square lies in the Netherlands and is not too big for its fine heights."""
    if not place_nl.whole(sq.lat, sq.lon, sq.width, sq.depth):
        return False
    try:
        coast_plan(sq)
    except place_nl.CoastError:
        return False
    return True


def _some_dutch(sq: Square) -> bool:
    """Some of the square lies in the Netherlands (its middle, a corner or the middle of a side): enough for its railways, while
    ``_dutch`` asks for the whole square."""
    x, y = 0.5 * sq.width, 0.5 * sq.depth
    return any(place_nl.inside(*map(float, sq.ll(a * x, b * y))) for a in (0, -1, 1) for b in (0, -1, 1))


def railway(m: mapdata.MapData, sq: Square) -> bool:
    """The map shows a railway inside the square (trams and metros are none)."""
    rect = real_place.rect_of(sq.width, sq.depth)
    loc = geo.Local(sq.lat, sq.lon)
    return any(len(ll) > 1 and real_shapes.clip_line(np.stack(loc.xy(ll[:, 0], ll[:, 1]), axis=1), rect)
               for th in m.of("rail") if th.what == "rail" for ll in th.arrays())


@functools.lru_cache(64)                        # (a page asks at every redraw)
def _near_shore(sq: Square) -> bool:
    if not place_nl.inside(sq.lat, sq.lon):          # (a Belgian or German shore: the Dutch services have nothing of it)
        return False
    away = place_nl.tide_at(sq.lat, sq.lon).away - math.hypot(sq.width, sq.depth) / 2
    if away >= SHORE_KM * 1000.0:
        return False
    try:
        coast_plan(sq)
    except place_nl.CoastError:
        return False
    return True


def shore(m: mapdata.MapData, sq: Square) -> bool:
    """The map shows the sea's own shore inside the square (a lake's is none)."""
    rect = real_place.rect_of(sq.width, sq.depth)
    loc = geo.Local(sq.lat, sq.lon)
    for th in m.of("coast"):
        for ll in th.arrays():
            if len(ll) > 1 and real_shapes.clip_line(np.stack(loc.xy(ll[:, 0], ll[:, 1]), axis=1), rect):
                return True
    return False


@functools.lru_cache(2)
def coast_plan(sq: Square) -> "place_nl.Plan":
    return place_nl.plan(sq.lat, sq.lon, sq.width, sq.depth)


def files_of(sq: Square, key: str) -> list:
    """[(name to keep it under, its address after the base, (lat, lon) of its corner)] of a source's files."""
    out, kind = [], ROW.get(key, key)
    size = 3 if kind == "cover" else 1
    for lat, lon in place_far.corners(sq, size) if key in FAR else degree_files(sq, size):
        if kind == "heights":
            a, b = _corner(lat, lon, "_00")
            name = f"Copernicus_DSM_COG_10_{a}_{b}_DEM"
            out.append((f"{key}-{a[:3]}{b[:4]}.zip", f"{name}/{name}.tif", (lat, lon)))
        elif kind == "photo":
            a, b = _corner(lat, lon)
            out.append((f"photo-{a}{b}.zip", f"{a}/ESA_WorldCover_10m_2021_v200_{a}{b}_S2RGBNIR.tif", (lat, lon)))
        else:
            a, b = _corner(lat, lon)
            out.append((f"{key}-{a}{b}.zip", f"ESA_WorldCover_10m_2021_v200_{a}{b}_Map.tif", (lat, lon)))
    return out


# ------------------------------------------------------------------------------------------------ the parts of a big file

class Pieces:
    """The parts of one big file that were fetched, as they came: ``add(start, data)``; ``size`` = the whole file's length.
    Kept as a plain zip whose entries are named after the byte they start at."""

    def __init__(self, size: int = 0, parts=()):
        self.size, self.parts = int(size), {int(a): bytes(b) for a, b in parts}

    def add(self, start: int, data: bytes) -> None:
        if len(data) > len(self.parts.get(start, b"")):
            self.parts[start] = bytes(data)

    def get(self, start: int, n: int) -> bytes:
        """The bytes from ``start`` (fewer only at the file's own end). PlaceStoreError when they were not kept."""
        end = min(start + n, self.size) if self.size else start + n
        out, at = [], start
        for a in sorted(self.parts):
            d = self.parts[a]
            if a <= at < a + len(d):
                piece = d[at - a:end - a]
                out.append(piece)
                at += len(piece)
            if at >= end:
                return b"".join(out)
        if at >= end:
            return b"".join(out)
        raise PlaceStoreError("A part of this file was not kept: get the place again")

    def to_bytes(self) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
            for a in sorted(self.parts):
                zf.writestr(zipfile.ZipInfo(f"{a:015d}.bin", (2020, 1, 1, 0, 0, 0)), self.parts[a])
        return buf.getvalue()

    @classmethod
    def from_bytes(cls, data: bytes, size: int = 0) -> "Pieces":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                infos = zf.infolist()
                if sum(i.file_size for i in infos) > FILE_MOST or any(
                        not re.fullmatch(r"[0-9]{15}\.bin", i.filename) for i in infos):
                    raise PlaceStoreError("This file does not hold the parts of a height file")
                return cls(size, [(int(i.filename[:15]), zf.read(i)) for i in infos])
        except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError, EOFError) as ex:
            if isinstance(ex, PlaceStoreError):
                raise
            raise PlaceStoreError("This file is damaged") from None

    def answer(self, ask: geotiff.Request) -> "geotiff.Raster":
        """A ``geotiff.Request`` answered from what was kept (``held``: it is given all there is, it does not say what it lacks)."""
        if ask.held:
            for start in sorted(self.parts):
                ask.feed(start, self.parts[start])
        while todo := ask.needs():
            for start, n in todo:
                ask.feed(start, self.get(start, n))
        return ask.raster()


def request(sq: Square, key: str, size: int | None = None, metres: bool = False, crs: int = 4326, corner=None):
    """What one file must give for the square (``key``: "heights" or "cover"; the far land's: the file at ``corner``)."""
    if key in FAR:
        return place_far.request(sq, key, corner, size)
    return geotiff.Request(sq.area(), geotiff.file_xy(sq.ll, crs), crs, cover=key == "cover", size=size, metres=metres)


# -------------------------------------------------------------------------------------------- numbers for real_place.make

def _finer(a: np.ndarray, k: int, shape: tuple, smooth: bool) -> np.ndarray:
    """An array read at every ``k``-th ground point, at every one: straight in between (``smooth``) or the nearest."""
    if k == 1:
        return a
    out = a
    for axis in (0, 1):
        at = np.arange(shape[axis]) / k
        last = out.shape[axis] - 1
        if not smooth:
            out = np.take(out, np.minimum(np.floor(at + 0.5).astype(int), last), axis)
            continue
        i = np.minimum(np.floor(at).astype(int), last)
        t = (at - i).astype(np.float32)
        t = t[:, None] if axis == 0 else t[None, :]
        out = np.take(out, i, axis) * (1 - t) + np.take(out, np.minimum(i + 1, last), axis) * t
    return out


def _shape(sq: Square) -> tuple:
    x0, y0, x1, y1 = real_place.rect_of(sq.width, sq.depth)
    return int(round((y1 - y0) / sq.step)) + 1, int(round((x1 - x0) / sq.step)) + 1


def heights_of(sq: Square, rasters, empty=(), land=None) -> tuple:
    """(heights above the sea at every ground point, notes). ``empty`` = the corners of the 1 degree files the server does
    not have: open sea, height 0 – where the land cover (``land``) shows ground there, the note says so."""
    area = sq.area()
    notes = []
    if rasters:
        h = geotiff.Heights(area)
        for r in rasters:
            h.add(r)
        try:
            ground = h.finish()
            z, words = ground.z, ground.words()
        except geotiff.HeightFileError:
            if not empty:
                raise
            z, words = np.zeros(area.shape, np.float32), ""
    else:
        z, words = np.zeros(area.shape, np.float32), ""
    if empty:
        X, Y = np.meshgrid(area.x0 + np.arange(area.nx) * area.step, area.y0 + np.arange(area.ny) * area.step)
        lat, lon = sq.ll(X, Y)
        lon = (lon + 180.0) % 360.0 - 180.0
        sea = np.zeros(area.shape, bool)
        for a, b in empty:
            sea |= (np.floor(lat) == a) & (np.floor(lon) == b)
        z = np.where(sea, np.float32(0), z)
        dry = land is not None and bool(sea.any()) and float(np.mean((land[sea] != 80) & (land[sea] != 0))) > 0.02
        part = "this square" if sea.all() else f"{max(1, round(100 * sea.mean()))} % of this square"
        notes.append(f"There are no heights for {part}" + (", though there is land: that ground is made flat, at sea level."
                                                           if dry else " (open sea): taken as sea level.")
                     if sea.any() else "")
    elif words:
        notes.append(words)
    return _finer(z, sq.coarser(), _shape(sq), True), [n for n in notes if n]


def cover_of(sq: Square, rasters) -> np.ndarray | None:
    if not rasters:
        return None
    c = geotiff.Cover(sq.area())
    for r in rasters:
        c.add(r)
    return _finer(c.finish()[0], sq.coarser(), _shape(sq), False)


# -------------------------------------------------------------------------------------------------- one source, ready to keep

@dataclass
class Got:
    """One source's answer: ``files`` {name: bytes} as they came, ``about`` = its lines in ``place.json``."""
    key: str
    files: dict
    about: dict


def got(key: str, files: dict, *, origin: str, date: str = "", sizes: dict | None = None, empty=(), credit: str = "",
        own_file: bool = False, **more) -> Got:
    """``origin``: the server or the user's file, in words. An own server's address and a file's folder never go in: the
    folder may be sent to a client."""
    s = row(key)
    called = {n: _named(n, b) for n, b in files.items()}
    files, sizes = {called[n]: b for n, b in files.items()}, {called[n]: v for n, v in (sizes or {}).items() if n in called}
    about = {"key": key, "title": s.title, "from": origin, "date": date or ("" if own_file else s.state),
             "fetched": _now()}
    if own_file:
        about.update(credit=credit or f"From your own file ({origin}): add the credit its publisher asks for", link="",
                     licence="", own_file=True)
    else:
        about.update(credit=s.credit, link=s.link, licence=s.licence, **({"note": s.note} if s.note else {}))
    about["files"] = [{"name": n, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
                       **({"whole": sizes[n]} if sizes and n in sizes else {})} for n, b in files.items()]
    if empty:
        about["empty"] = [list(c) for c in empty]
    about.update(more)
    return Got(key, files, about)


def _named(name: str, data: bytes) -> str:
    """A name of its own for each content: a new answer never has to replace a file in use, the old place stays whole until
    the new list is there."""
    stem, dot, end = name.partition(".")
    return f"{stem}-{hashlib.sha256(data).hexdigest()[:8]}{dot}{end}"


def _now() -> str:
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def map_got(data: bytes, m: mapdata.MapData, origin: str, own_file: bool = False) -> Got:
    """The map's answer (packed as it came, or packed here)."""
    if data[:2] != b"\x1f\x8b":
        data = gzip.compress(data, 6, mtime=0)
    g = got("map", {MAP_FILE: data}, origin=origin, date=m.date)
    if own_file:                                 # an .osm export is OpenStreetMap's map too: the credit stays
        g.about["own_file"] = True
    return g


# ------------------------------------------------------------------------------------------------------------- the folder

def folder_for(project: str) -> str:
    """``<project>_place`` beside a project file."""
    return os.path.splitext(os.path.abspath(project))[0] + FOLDER_END


def _safe(name) -> bool:
    return isinstance(name, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", name)) and ".." not in name \
        and not name.endswith(".") and name not in (PLACE_JSON, CREDITS_TXT)


def read(folder: str) -> dict:
    """``place.json`` of a folder, checked. PlaceStoreError when there is none or it cannot be used."""
    name = os.path.basename(os.path.normpath(folder))
    try:
        with open(os.path.join(folder, PLACE_JSON), "rb") as fh:
            raw = fh.read(5_000_000)
        d = json.loads(raw.decode("utf-8"))
    except FileNotFoundError:
        raise PlaceStoreError(f"The folder {name} holds no fetched place") from None
    except (OSError, UnicodeDecodeError, ValueError, RecursionError):
        raise PlaceStoreError(f"The list in the folder {name} ({PLACE_JSON}) cannot be read: get the place again") from None
    if not isinstance(d, dict) or d.get("format") != FORMAT or not isinstance(d.get("format_version"), int):
        raise PlaceStoreError(f"The folder {name} holds no fetched place")
    if d["format_version"] > FORMAT_VERSION:
        raise PlaceStoreError(f"The place in the folder {name} was fetched by a newer Fresing Render: update the app")
    square = Square.from_data(d.get("square"))
    sources = []
    for s in d.get("sources") if isinstance(d.get("sources"), list) else ():
        if not isinstance(s, dict) or not isinstance(s.get("key"), str) or s["key"] not in EVERY:
            continue                            # a source a later version added: not for this one
        if not _plausible(s) or any(s["key"] == x["key"] for x in sources):
            raise PlaceStoreError(f"The list in the folder {name} names files that cannot be right: get the place again")
        sources.append(s)
    return dict(d, square=square, sources=sources)


def _plausible(s: dict) -> bool:
    """One source's lines in ``place.json``: every value of the kind the readers take (the file may come from anyone)."""
    def number(v, most=10 ** 13):
        return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= most
    files, empty = s.get("files"), s.get("empty", [])
    return isinstance(files, list) and all(
        isinstance(f, dict) and _safe(f.get("name")) and number(f.get("bytes")) and number(f.get("whole", 0))
        for f in files) and isinstance(empty, list) and len(empty) < 1000 and all(
        isinstance(c, list) and len(c) == 2 and all(isinstance(v, int) and abs(v) <= 180 for v in c) for c in empty) and \
        s.get("crs", 4326) in (4326, 3857) and (s["key"] != PHOTO or _photo_plausible(s)) and all(
        isinstance(s.get(k, ""), str) for k in ("title", "from", "date", "fetched", "credit", "link", "licence", "note", "failed", "report"))


_PIECE = re.compile(r"nl_photo-(\d{3})(?:-[0-9a-f]{8})?\.jpg")


def _photo_plausible(s: dict) -> bool:
    """The photo's pieces must be the ones this app asks for, each with a number of its own."""
    no = [_PIECE.fullmatch(f["name"]) for f in s["files"]]
    return len(no) <= 100 and all(no) and len({m[1] for m in no}) == len(no)


def _pieces(sq: Square, names) -> list | None:
    """The photo's files in the order of its pieces – by the number in their names, whatever the order of the list; None when
    one is not there."""
    try:
        of = {int(m[1]): n for n in names if (m := _PIECE.fullmatch(n))}
        want = range(1, len(place_nl.photo_plan(coast_plan(sq)).boxes) + 1)
    except place_nl.CoastError:
        return None
    return [of[i] for i in want] if set(of) == set(want) else None


def there(sq: Square, s: dict) -> bool:
    """This source's lines in the list say that it was fetched, and wholly."""
    return not s.get("failed") and (s.get("key") != PHOTO or _pieces(sq, [f["name"] for f in s["files"]]) is not None)


def failed(key: str, why: str) -> Got:
    """A source a place was made without: kept with the reason, asked for again the next time."""
    return got(key, {}, origin="", failed=why)


def look(folder: str, sq: Square | None = None, want=()) -> bool:
    """A whole place in this folder – of this square, with these sources? Never raises."""
    try:
        d = read(folder)
        return (sq is None or d["square"] == sq) and set(want) <= {s["key"] for s in d["sources"] if there(d["square"], s)} and all(
            os.path.getsize(os.path.join(folder, f["name"])) == f["bytes"] for s in d["sources"] for f in s["files"])
    except (PlaceStoreError, OSError):
        return False


def _move(src: str, dst: str) -> None:
    """``os.replace``, tried again for half a second: on Windows another program may hold the file for a moment."""
    for i in range(6):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == 5:
                raise
            time.sleep(0.1)


def _remove(path: str) -> None:
    for i in range(6):
        try:
            os.remove(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if i == 5:
                raise
            time.sleep(0.1)


def write(folder: str, sq: Square, gots, app: str = "", stop=None, commit=None) -> str:
    """Keep a place. Every new file waits in a folder inside until all are written, then each takes its place under a name of
    its own, then the new ``place.json`` replaces the one of before in one go – until that moment the old place is whole.
    What the old list named and the new one does not goes last. Files that are not ours stay. ``stop()`` true while the new
    files are written, or ``commit()`` false right before the first change = nothing is changed. PlaceStoreError in words
    when the disk says no: the place of before is still there."""
    gots = [g for k in EVERY for g in gots if g.key == k]
    data = {"format": FORMAT, "format_version": FORMAT_VERSION, "square": sq.to_data(), "app": app, "fetched": _now(),
            "sources": [g.about for g in gots]}
    files = {n: b for g in gots for n, b in g.files.items()}
    texts = {PLACE_JSON: json.dumps(data, indent=1, ensure_ascii=False).encode("utf-8"),
             CREDITS_TXT: credits_text(data).encode("utf-8-sig")}      # (the mark: Notepad then shows © right everywhere)
    made = not os.path.isdir(folder)
    stage = os.path.join(folder, STAGE + uuid.uuid4().hex[:8])
    moved = []
    try:
        os.makedirs(stage)
        for n, b in {**files, **texts}.items():
            if stop and stop():
                raise PlaceStoreError("Stopped")
            with open(os.path.join(stage, n), "wb") as fh:
                fh.write(b)
                fh.flush()
                os.fsync(fh.fileno())
        if commit and not commit():
            raise PlaceStoreError("Stopped")
        for n, b in files.items():
            if not _same(os.path.join(folder, n), b):
                there = os.path.exists(os.path.join(folder, n))
                _move(os.path.join(stage, n), os.path.join(folder, n))
                moved += [] if there else [n]
        _move(os.path.join(stage, PLACE_JSON), os.path.join(folder, PLACE_JSON))
        moved = []
        try:                                    # the place is kept: what follows may wait for the next time
            _move(os.path.join(stage, CREDITS_TXT), os.path.join(folder, CREDITS_TXT))
            for n in os.listdir(folder):
                if OURS.fullmatch(n) and n not in files:
                    _remove(os.path.join(folder, n))
        except OSError:
            pass
    except OSError as ex:
        why = "the disk is full" if ex.errno == 28 or getattr(ex, "winerror", 0) in (39, 112) else (
            "the folder may not be written to, or another program holds a file in it (try again in a moment)"
            if isinstance(ex, PermissionError) else ex.strerror or str(ex))
        raise PlaceStoreError(f"The place could not be kept in {folder}: {why}") from None
    finally:
        for n in moved:                         # it was not finished: only what this call brought goes again
            try:
                _remove(os.path.join(folder, n))
            except OSError:
                pass
        shutil.rmtree(stage, ignore_errors=True)
        if made and not look(folder):
            try:
                os.rmdir(folder)                # only when it is empty
            except OSError:
                pass
    return folder


def _same(path: str, data: bytes) -> bool:
    try:
        if os.path.getsize(path) != len(data):
            return False
        with open(path, "rb") as fh:
            return fh.read() == data
    except OSError:
        return False


def remove(folder: str) -> None:
    """Take a kept place away: the list first, then our own files; the folder itself only when nothing else is in it."""
    for n in (PLACE_JSON, CREDITS_TXT, *(n for n in os.listdir(folder) if OURS.fullmatch(n))):
        _remove(os.path.join(folder, n))
    try:
        os.rmdir(folder)
    except OSError:
        pass


def copy(src: str, dst: str, app: str = "") -> str:
    """The place of one folder kept in another too (a project saved under a new name, a library)."""
    k = files(src)
    return write(dst, k["square"], [Got(s["key"], {f["name"]: k["bytes"][f["name"]] for f in s["files"]}, s)
                                    for s in k["sources"]], app or k.get("app", ""))


def files(folder: str) -> dict:
    """``read`` + ``bytes`` {name: the file}, each checked against its size and checksum."""
    d = read(folder)
    name = os.path.basename(os.path.normpath(folder))
    out = {}
    for s in d["sources"]:
        for f in s["files"]:
            path = os.path.join(folder, f["name"])
            try:
                if os.path.getsize(path) > FILE_MOST:
                    raise ValueError
                with open(path, "rb") as fh:
                    b = fh.read()
                if len(b) != f["bytes"] or hashlib.sha256(b).hexdigest() != f.get("sha256"):
                    raise ValueError
            except FileNotFoundError:
                raise PlaceStoreError(f"The file {f['name']} is gone from the folder {name}: get the place again") from None
            except (OSError, ValueError):
                raise PlaceStoreError(f"The file {f['name']} in the folder {name} is damaged or was changed: get the "
                                      "place again") from None
            out[f["name"]] = b
    return dict(d, bytes=out)


@dataclass
class Kept:
    """A place ready to be made: ``map`` (MapData), ``heights`` and ``cover`` at every ground point (None = not fetched),
    ``surface`` = the heights hold roofs and tree tops, ``notes`` in words."""
    square: Square
    map: mapdata.MapData
    heights: np.ndarray | None = None
    cover: np.ndarray | None = None
    surface: bool = True
    notes: list = field(default_factory=list)
    sources: list = field(default_factory=list)
    folder: str = ""
    coast: tuple | None = None                  # the Dutch shore: (land, bed), either None when it was not to be had
    prorail: object | None = None               # the Dutch railways (``place_prorail.Railway``): for ``make(rails=True)``
    fine: bool = False                          # the heights are the Netherlands' own fine ones (task 0863f)
    mixed: bool = False                         # … with the 30 m ones where nothing is measured far and wide
    roofs: "place_nl_houses.Roofs | None" = None        # the buildings' true roofs, when they were fetched
    photo: "place_nl.Photo | None" = None       # the photo from above, when it was fetched
    far: dict = field(default_factory=dict)     # {key: (its lines, {name: bytes})} the far land is made from (``place_far``)

    def make(self, water="mean", **more) -> "real_place.Place":
        """The place in the Outdoor tab's own data (``real_place.make``). ``water``: on a Dutch shore where the sea stands –
        "mean" / "low" / "high" of the nearest gauge, or metres above NAP."""
        q = self.square
        if more.get("rails") and self.prorail is not None and self.prorail.tracks:
            more = {"prorail": self.prorail, "country": "NL", **more}
        if self.roofs is not None:
            more = {"roofs": self.roofs, **more}
        if self.coast is not None:
            pl = place_nl.make(self.map, coast_plan(q), *self.coast, water, cover=self.cover, **more)
            pl.notes[:0] = [n for n in self.notes if n not in pl.notes]
            return pl
        if self.fine:
            more = {"close_roads": True, **more}
        pl = real_place.make(self.map, q.lat, q.lon, q.width, q.depth, ground=self.heights, cover=self.cover,
                             **{"surface_model": self.surface, **more})
        pl.notes[:0] = [n for n in self.notes if n not in pl.notes]
        return pl

    def missing(self, want) -> tuple:
        """Which of ``want`` were not fetched yet (a place from the user's own files misses nothing)."""
        if any(s.get("own_file") for s in self.sources):
            return ()
        have = {s.get("key") for s in self.sources if there(self.square, s)}
        return tuple(k for k in want if k not in have)

    def credits(self, photo: bool = False, rails: bool = True) -> list:
        """The lines of what the place is made from: not the 30 m heights where finer ones were used, the photo's only when it
        lies on the ground (``photo``), ProRail's not when the place is made without its tracks (``rails=False``)."""
        not_used = {"heights"} if self.coast is not None or self.fine and not self.mixed else set()
        if not self.fine and (self.coast is None or self.coast[0] is None or not np.isfinite(self.coast[0].known()).any()):
            not_used |= {"nl_land", "coast_land"}
        not_used |= {ROOFS} if self.roofs is None else set()
        not_used |= {RAIL_NL} if self.prorail is None or not rails else set()
        return used_lines([s for s in self.sources if s.get("key") not in FAR], not_used, photo and self.photo is not None)

    def far_credits(self, photo: bool = False) -> list:
        """Whose data the far land is made from."""
        return credit_lines([s for s in self.sources if s.get("key") in FAR and (photo or s.get("key") != "photo")])


def load(folder: str) -> Kept:
    """A kept place, read on any machine without a network."""
    d = files(folder)
    try:
        return assemble(d["square"], [Got(s["key"], {f["name"]: d["bytes"][f["name"]] for f in s["files"]}, s)
                                      for s in d["sources"]], folder)
    except (mapdata.MapError, geotiff.HeightFileError) as ex:
        raise PlaceStoreError(f"The place in the folder {os.path.basename(os.path.normpath(folder))} cannot be used: "
                              f"{ex}") from None


def assemble(sq: Square, gots, folder: str = "", known_map: mapdata.MapData | None = None) -> Kept:
    """The answers as they came -> the numbers ``real_place.make`` takes."""
    by = {g.key: g for g in gots}
    if "map" not in by:
        raise PlaceStoreError("There is no map in this place: get it again")
    m = known_map or mapdata.read([b for b in by["map"].files.values()])
    k = Kept(sq, m, notes=[], sources=[g.about for g in gots], folder=folder,
             far={g.key: (g.about, g.files) for g in gots if g.key in ("heights", "cover", *FAR)})
    if by["map"].about.get("report"):
        k.notes.append(by["map"].about["report"])
    if any(by[c].files for c in COAST if c in by):
        if not (g := by.get("coast_land")) or not g.files:  # (the same heights under their other name: task 0863f)
            by = {**by, "coast_land": by["nl_land"]} if "nl_land" in by and by["nl_land"].files else by
        plan, both = coast_plan(sq), []
        for key in COAST:
            g, sheets = by.get(key), geotiff.Heights(plan.area)
            for f in g.about["files"] if g is not None else ():
                whole = int(f.get("whole") or 0) or None
                ask = plan.land(whole) if key == "coast_land" else plan.bed(whole)
                sheets.add(Pieces.from_bytes(g.files[f["name"]], whole or 0).answer(ask))
            both.append(sheets if g is not None and g.files else None)
        k.coast = tuple(both)
    if RAIL_NL in by and by[RAIL_NL].files:
        try:
            k.prorail = place_prorail.read({place_prorail.key_of(n): b for n, b in by[RAIL_NL].files.items()}, sq.lat, sq.lon)
        except Exception as ex:                    # (words, or a fault nobody thought of: neither may cost the place)
            why = str(ex) if isinstance(ex, place_prorail.ProRailError) else type(ex).__name__
            k.notes.append(f"ProRail's railways cannot be used ({why}): the map's are drawn.")
        gone = by[RAIL_NL].about.get("without")
        if isinstance(gone, list) and gone:
            k.notes.append(f"ProRail gave no list of {', '.join(str(g)[:40] for g in gone[:20])}: Get it again tries once more.")
    if ROOFS in by and by[ROOFS].files:
        try:
            k.roofs = place_nl_houses.Roofs([r for b in by[ROOFS].files.values() for r in place_nl_houses.unpack(b)],
                                            sq.lat, sq.lon)
        except place_nl_houses.RoofError as ex:
            raise PlaceStoreError(f"{ex}: get the place again") from None
        if not k.roofs.over(np.array([[-sq.width, -sq.depth], [sq.width, sq.depth]]) / 2.0):
            k.roofs = None
    if k.roofs is None and (ROOFS in by or "nl_land" in by) and k.map.of("building"):
        why = by[ROOFS].about.get("failed") if ROOFS in by else ""
        k.notes.append(f"The true roofs did not come, the roofs are a guess. {why}." if why else
                       "The true roofs' data has no building in this square: the roofs are a guess." if ROOFS in by else
                       f"The square is larger than {ROOFS_KM2:.0f} km²: its true roofs are not fetched, the roofs are a guess."
                       if sq.km2 > ROOFS_KM2 else "The true roofs were not fetched: the roofs are a guess.")
    if ROOFS in by and by[ROOFS].about.get("report"):
        k.notes.append(by[ROOFS].about["report"])
    if PHOTO in by and (names := _pieces(sq, by[PHOTO].files)):
        k.photo = place_nl.Photo(place_nl.photo_plan(coast_plan(sq)), [by[PHOTO].files[n] for n in names])
    if k.coast is None and "nl_land" in by and by["nl_land"].files:
        g, sheets = by["nl_land"], geotiff.Heights(coast_plan(sq).area)
        for f in g.about["files"]:
            whole = int(f.get("whole") or 0) or None
            sheets.add(Pieces.from_bytes(g.files[f["name"]], whole or 0).answer(coast_plan(sq).land(whole)))
        z, notes = place_nl.inland(coast_plan(sq), sheets, lambda: _coarse(sq, by.get("heights")))
        k.notes += notes
        if z is not None:
            k.mixed = any("the 30 m heights are used there" in n for n in notes)
            k.heights, k.surface, k.fine = z, False, True
    coarse = None                               # the land cover at the points the heights are read at
    for key in ("cover", "heights"):
        g = by.get(key)
        if g is None or key == "heights" and k.fine:
            continue
        rasters = _rasters(sq, key, g)
        if key == "heights":
            k.heights, notes = heights_of(sq, rasters, [tuple(c) for c in g.about.get("empty", ())], coarse)
            k.surface = bool(g.about.get("surface", True))
            k.notes += notes
        else:
            k.cover = cover_of(sq, rasters)
            if k.cover is not None:
                c = sq.coarser()
                coarse = k.cover[::c, ::c]
                coarse = coarse if coarse.shape == sq.area().shape else None
    return k


def _rasters(sq: Square, key: str, g: Got) -> list:
    whole = {f["name"]: int(f.get("whole") or 0) for f in g.about["files"]}
    crs = int(g.about.get("crs") or 4326)
    return [Pieces.from_bytes(b, whole.get(n, 0)).answer(
        request(sq, key, whole.get(n) or None, bool(g.about.get("metres")), crs)) for n, b in g.files.items()]


def _coarse(sq: Square, g: Got | None):
    """The 30 m heights at every ground point, None without them."""
    if g is None or not g.files:
        return None
    try:
        z = heights_of(sq, _rasters(sq, "heights", g), [tuple(c) for c in g.about.get("empty", ())])[0]
    except geotiff.HeightFileError:
        return None
    n, shape = sq.coarser(), coast_plan(sq).area.shape
    return z if n == 1 else np.repeat(np.repeat(z, n, 0), n, 1)[:shape[0], :shape[1]]


# ----------------------------------------------------------------------------------------------------------- the credits

def far_of(folder: str, sq: Square) -> Kept:
    """What the far land is made from, read from a place's folder (``place_far.Source``); the map is not looked at."""
    d = files(folder)
    return Kept(sq, None, sources=d["sources"], folder=folder,
                far={s["key"]: (s, {f["name"]: d["bytes"][f["name"]] for f in s["files"]}) for s in d["sources"]
                     if s["key"] in ("heights", "cover", *FAR)})


def credit_lines(sources) -> list:
    """The lines a picture, a film or a page made with this place carries – one per source, in the table's order."""
    out = []
    for s in sources:
        if s.get("key") in MAYBE and not s.get("files"):
            continue                            # (the square has no shore, no railway: nothing of it was used)
        line = str(s.get("credit") or "") + (f" ({s['link']})" if s.get("link") else "")
        if line and line not in out:
            out.append(line)
    return out


def short_line(line: str) -> str:
    """A credit line with the makers' names only, for where the whole one does not fit (``CREDITS.txt`` has it)."""
    return next((s.short for s in SOURCES if s.short and line.startswith(s.credit)), line)


def used_lines(sources, not_used=None, photo: bool = False) -> list:
    """``credit_lines`` of what a place was made from: without the sources ``not_used`` (None = not known: the 30 m heights
    where the Netherlands' own fine ones stand in for them), ``photo`` = the photo lies on the ground."""
    if not_used is None:
        not_used = {"heights"} if any(s.get("key") == "nl_land" and s.get("files") for s in sources) else ()
    return credit_lines([s for s in sources if s.get("key") not in not_used and not (s.get("key") == PHOTO and not photo)])


def credits_text(data: dict) -> str:
    sq = data["square"] if isinstance(data["square"], Square) else Square.from_data(data["square"])
    out = ["WHERE THE DATA OF THIS PLACE COMES FROM", "",
           f"The place: {sq.words()}. Fetched {data.get('fetched', '')} with Fresing Render {data.get('app', '')}".rstrip()
           + ".", "",
           "Put these lines where a viewer looks for them: under a published picture, at the end of a film or in its "
           "description, on a 3D page.", ""]
    out += [f"  {line}" for line in credit_lines(data["sources"])]
    out += ["", "", "PER SOURCE", ""]
    for s in data["sources"]:
        if s.get("failed"):
            continue
        out.append(s.get("title", s["key"]))
        out.append(f"  From: {s.get('from', '')}" + (f", state of {s['date']}" if s.get("date") else ""))
        out.append(f"  Credit: {s.get('credit', '')}")
        if "CC BY 4.0" in s.get("licence", ""):
            out.append("  The licence's text: creativecommons.org/licenses/by/4.0/")
        for word, key in (("Licence", "licence"), ("More", "link"), ("Note", "note")):
            if s.get(key):
                out.append(f"  {word}: {s[key]}")
        out.append("")
    return "\r\n".join(out) + "\r\n"


# ------------------------------------------------------------------------------------------------------------ own files

def from_files(sq: Square, map_path: str, height_paths=(), cover_paths=(), metres: bool = False,
               surface: bool = True, progress=lambda share: None) -> tuple:
    """"From files…": a map file (``.osm`` or a saved answer) and GeoTIFF heights / land cover the user downloaded, through
    the same readers. ([Got], Kept). MapError / HeightFileError in words; ``geotiff.HeightUnitUnknown`` = ask, then come
    back with ``metres=True``. ``surface``: the heights hold roofs and tree tops (Copernicus does; a "DTM" does not)."""
    if os.fspath(map_path).lower().endswith(".pbf"):
        from . import map_region
        data = map_region.from_file(map_path, sq.box(), progress)
        m = mapdata.read(data)
    else:
        m = mapdata.read(map_path)
        with open(map_path, "rb") as fh:
            data = fh.read()
    if not _touches(m, sq):
        raise PlaceStoreError(f"This map file lies somewhere else: nothing of it is in the square {sq.words()}")
    gots = [map_got(data, m, _file_name(map_path), own_file=True)]
    for key, paths in (("heights", height_paths), ("cover", cover_paths)):
        names, sizes, crs_all, n = {}, {}, set(), 0
        for p in paths:
            pieces, crs = _from_disk(sq, key, p, metres)
            n += 1
            nm = f"{key}-file{n}.zip"
            names[nm], sizes[nm] = pieces.to_bytes(), pieces.size
            crs_all.add(crs)
        if len(crs_all) > 1:
            raise PlaceStoreError("These files give their place in two different ways: take files of one kind")
        if names:
            more = {"crs": crs_all.pop()}
            if key == "heights":
                more.update(surface=surface, **({"metres": True} if metres else {}))
            gots.append(got(key, names, origin=", ".join(_file_name(p) for p in paths), sizes=sizes, own_file=True, **more))
    return gots, assemble(sq, gots, known_map=m)


def _file_name(path) -> str:
    return re.split(r"[\\/]", os.fspath(path))[-1]


def _touches(m: mapdata.MapData, sq: Square) -> bool:
    box = m.box or m.bounds()
    if box is None:
        return True                             # an empty map: its own note says so
    s, w, n, e = box
    a, b, c, d = sq.box()
    if n < a or s > c:
        return False
    mid, half = (w + ((e - w) % 360.0) / 2), ((e - w) % 360.0) / 2
    mine, own = (b + ((d - b) % 360.0) / 2), ((d - b) % 360.0) / 2
    return abs((mid - mine + 180.0) % 360.0 - 180.0) <= half + own


def _from_disk(sq: Square, key: str, path: str, metres: bool) -> tuple:
    """(the parts of a GeoTIFF this square needs, the way it gives its place)."""
    last = None
    for crs in (4326, 3857):
        ask = request(sq, key, metres=metres, crs=crs)
        try:
            size = os.path.getsize(path)
            pieces = Pieces(size)
            with open(path, "rb") as fh:
                while todo := ask.needs():
                    for start, n in todo:
                        fh.seek(start)
                        d = fh.read(n)
                        ask.feed(start, d)
                        pieces.add(start, d)
        except OSError as ex:
            raise geotiff.HeightFileError(f"The file {_file_name(path)} cannot be opened: {ex.strerror or ex}") from None
        except geotiff.HeightUnitUnknown:
            raise
        except geotiff.HeightFileError as ex:
            if last is None:
                last = ex
            if "was expected" in str(ex):       # another way of giving its place: the next one
                continue
            raise geotiff.HeightFileError(f"{_file_name(path)}: {ex}") from None
        ask.raster()
        return pieces, crs
    raise geotiff.HeightFileError(f"{_file_name(path)}: {last}")
