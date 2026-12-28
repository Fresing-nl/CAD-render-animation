"""The Netherlands' railways as ProRail publishes them (task 0906c; note ``tasks/0906/PRORAIL.md``). **No Blender, no
network** – what asks is ``blender/place_fetch.py``.

``LAYERS`` = what is asked for, ``question`` = the address of one answer, ``page`` / ``pack`` = an answer read and kept,
``read`` -> ``Railway``: every track with its own straights, bends, transitions, heights and cant, the turnouts, crossings,
buffers, signals, level crossings, platforms and the masts of the overhead line, in the place's metres; ``with_map`` lays it
over the map's railway (what ProRail does not own – trams, metros, a works' own sidings – stays the map's).

ProRail's terms, read at the source 28 Dec 2026: every service of ``maps.prorail.nl`` says "Copyright ProRail. Deze mapservice
kan met een bronvermelding vrijelijk gebruikt worden. Er zijn geen gebruiksrestricties."; data.overheid.nl lists them under
CC BY 4.0. Not used: the layer with sleepers (it carries no licence).
"""

from __future__ import annotations

import gzip
import json
import math
import re
import urllib.parse as _parse
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import geo, place_nl
from . import rail_line as L
from . import rail_types as RT
from . import real_rails_given as GV
from . import real_shapes as P
from . import real_tables as TB
from .mapdata import Thing
from .words import plural

CREDIT = "ProRail, CC BY 4.0"
MOST_ROWS = 2000            # rows of one answer (the server's own limit)
MOST_PAGES = 60             # … and answers of one layer: more is no square
UNPACKED_MOST = 400_000_000 # bytes of one list, unpacked
MARGIN = 60.0               # m asked for round the square (a turnout lies partly outside: its point too)
MEET = 0.05                 # m: ends of tracks nearer than this are one place
SAME = 2.5                  # m: a line of the map this near to one of ProRail's is that track
LEFT = 25.0                 # m: a shorter rest of the map's line is only its drawing's error
BETWEEN = 120.0             # m: a shorter rest between two places on ProRail's tracks joins nothing: not drawn


class ProRailError(ValueError):
    """An answer that cannot be used; the message says why in plain words."""


@dataclass(frozen=True)
class Layer:
    """One table of ProRail's: ``path`` = service and number, ``fields`` = the columns asked for, ``shape`` "line" (only
    the two ends of each piece) | "all" | "" (no shape), ``need`` = without it there are no tracks."""
    key: str
    words: str
    path: str
    fields: tuple
    shape: str = "all"
    need: bool = False


_ON = ("SIGMATRAJECT_GUID", "M_SIGMATRAJECT_BEGIN", "M_SIGMATRAJECT_EIND")
LAYERS = (
    Layer("line", "tracks", "Spoorgeometrie/MapServer/11", (
        *_ON, "VOLGNUMMER", "ELEMENT_TYPE", "ELEMENT_LENGTE", "STRAAL_BEGIN", "STRAAL_EIND", "ROTATIE_BEGIN", "ROTATIE_EIND",
        "ARGUMENT_BEGIN", "ARGUMENT_EIND", "KANTCODE", "REF_WISSEL_KRUISING_PUIC", "REF_FUNCTIONELE_SPOORTAK_PUIC"), "line", True),
    Layer("height", "heights", "Spoorgeometrie/MapServer/12",
          (*_ON, "HOOGTE_BEGIN", "HOOGTE_EIND", "HELLING_BEGIN", "HELLING_EIND"), "", True),
    Layer("cant", "cant", "Spoorgeometrie/MapServer/13", (*_ON, "VERKANTING_BEGIN", "VERKANTING_EIND"), ""),
    Layer("turnout", "turnouts", "Spoorgeometrie/MapServer/14", (
        "REF_WISSEL_KRUISING_PUIC", "REF_WISSEL_KRUISING_NAAM", "HOEKVERHOUDING", "WISSEL_KRUISING_TYPE_SIGMA"), "all", True),
    Layer("buffer", "buffer stops", "Geleidingssysteem/MapServer/19", ("PUIC",)),
    Layer("branch", "power", "Geleidingssysteem/MapServer/39",
          ("PUIC", "NAAM", "ELEKTRISCHE_TRACTIE", "SPANNINGKLASSE", "IN_GEBRUIK"), ""),
    Layer("speed", "speeds", "Geleidingssysteem/MapServer/35", ("MAXIMALE_SNELHEID",)),
    Layer("post", "posts", "Energievoorzieningsysteem/MapServer/1", ("PUIC", "NAAM", "REF_BVL_DRAAGCONSTRUCTIE_PUIC")),
    Layer("arm", "arms", "Energievoorzieningsysteem/MapServer/2", ("PUIC", "REF_BVL_DRAAGCONSTRUCTIE_PUIC")),
    Layer("beam", "beams", "Energievoorzieningsysteem/MapServer/3", ("PUIC", "REF_BVL_DRAAGCONSTRUCTIE_PUIC")),
    Layer("stay", "stays", "Energievoorzieningsysteem/MapServer/4",
          ("PUIC", "BOVENLEIDING_SCHOOR_TYPE", "REF_BVL_DRAAGCONSTRUCTIE_PUIC")),
    Layer("signal", "signals", "Treinbeveiligingsysteem/MapServer/6",
          ("PUIC", "NAAM", "AZIMUT", "SEINPOSITIE", "AAN_PORTAAL", "SOORT_SEIN", "Z")),
    Layer("gantry", "signal gantries", "Treinbeveiligingsysteem/MapServer/14", ("PUIC", "SEINBRUG")),
    Layer("level_crossing", "level crossings", "Overwegen/MapServer/8",
          ("PUIC", "NAAM", "OVERWEG_TYPE", "AANTAL_SPOREN", "AANTAL_AHOB", "AANTAL_ANDREASKRUISEN")),
    Layer("crossing_floor", "crossing floors", "Overwegen/MapServer/11", ("FYSIEK_VOORKOMEN",)),
    Layer("platform", "platforms", "Transfer/MapServer/7", ("RELATIEVEHOOGTELIGGING",)),
    Layer("platform_edge", "platform edges", "Transfer/MapServer/2", ("PUIC", "DIENSTREGELPUNTSPOORNAAM")),
    Layer("roof", "platform roofs", "Transfer/MapServer/3", ("RELATIEVEHOOGTELIGGING",)),
)
BY_KEY = {a.key: a for a in LAYERS}


# ------------------------------------------------------------------------------------------------- what is asked, what came

def box_of(lat: float, lon: float, width: float, depth: float) -> tuple:
    """The square's box in the Dutch grid (whole metres): (x0, y0, x1, y1)."""
    x, y = 0.5 * width + MARGIN, 0.5 * depth + MARGIN
    X, Y = np.meshgrid([-x, 0.0, x], [-y, 0.0, y])
    e, n = place_nl.to_rd(*geo.Local(lat, lon).ll(X.ravel(), Y.ravel()))
    return math.floor(e.min()), math.floor(n.min()), math.ceil(e.max()), math.ceil(n.max())


def question(key: str, box, after: int = 0) -> str:
    """The end of the address (after the server's in ``place_store.SOURCES``) of the rows of one layer from row ``after`` on."""
    a = BY_KEY[key]
    d = {"where": "1=1", "outFields": ",".join(a.fields), "geometry": ",".join(f"{v:.0f}" for v in box),
         "geometryType": "esriGeometryEnvelope", "inSR": "28992", "outSR": "28992", "spatialRel": "esriSpatialRelIntersects",
         "returnGeometry": "true" if a.shape else "false", "f": "json"}
    if a.shape:
        d["geometryPrecision"] = "4"
    if a.shape == "line":
        d["maxAllowableOffset"] = "100000"                 # (only the two ends of each piece: its bend is in the columns)
    if after:
        d["resultOffset"] = str(after)
    return f"{a.path}/query?{_parse.urlencode(d)}"


def page(key: str, data: bytes) -> tuple:
    """(rows, whether there are more) of one answer; ``ProRailError`` in words when it is none."""
    what = BY_KEY[key].words
    if data[:2] == b"\x1f\x8b":
        try:
            z = zlib.decompressobj(31)
            data = z.decompress(data, UNPACKED_MOST)
        except zlib.error:
            raise ProRailError(f"the list of {what} is damaged") from None
        if not z.eof:
            raise ProRailError(f"the list of {what} is " + ("too long" if z.unconsumed_tail else "damaged"))
    try:
        d = json.loads(data)
    except (ValueError, RecursionError):
        raise ProRailError(f"the list of {what} cannot be read") from None
    if not isinstance(d, dict):
        raise ProRailError(f"the list of {what} is something else")
    if "error" in d:
        e = d["error"] if isinstance(d["error"], dict) else {}
        raise ProRailError(f"the server could not make the list of {what} (it says: {str(e.get('message', 'an error'))[:80]})")
    rows = d.get("features")
    if not isinstance(rows, list) or not all(isinstance(r, dict) and isinstance(r.get("attributes"), dict) for r in rows):
        raise ProRailError(f"the list of {what} has no rows")
    a = BY_KEY[key]
    if a.need and rows and any(f not in rows[0]["attributes"] for f in a.fields):
        gone = next(f for f in a.fields if f not in rows[0]["attributes"])
        raise ProRailError(f"the list of {what} has no column {gone} any more")
    return rows, bool(d.get("exceededTransferLimit")) and bool(rows)


def pack(rows: list) -> bytes:
    """The rows of one layer as one file (the same rows give the same bytes)."""
    text = json.dumps({"features": rows}, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return gzip.compress(text.encode("ascii"), 6, mtime=0)


def file_name(key: str) -> str:
    return f"rail_nl-{key.replace('_', '-')}.json.gz"


def key_of(name: str) -> str:
    """The layer of a kept file ("" = none): ``file_name`` with its checksum in it."""
    m = re.fullmatch(r"rail_nl-([a-z-]+?)(?:-[0-9a-f]{8})?\.json\.gz", name)
    key = m[1].replace("-", "_") if m else ""
    return key if key in BY_KEY else ""


def expect_mb(km2: float) -> float:
    """MB that come in for a square (measured, ``tasks/0906/PRORAIL.md``)."""
    return 0.1 + 0.25 * km2


# --------------------------------------------------------------------------------------------------------- the railway read

@dataclass
class Track:
    """One of ProRail's tracks between two of its ends: ``id``, its line (``Given``), what it is made for; ``legs`` = the
    numbers of the turnouts it begins and ends in ("" = none)."""
    id: str
    given: GV.Given
    speed: float = 0.0
    power: tuple = ("", 0.0, 0.0)
    legs: tuple = ("", "")
    name: str = ""


@dataclass
class Turnout:
    """``at`` = where its two ways meet as straight lines (the mathematical point), ``n`` = 1 : n, ``hand`` "left" | "right" |
    "" (both bend)."""
    id: str
    name: str
    kind: str                   # "simple" | "slip" | "crossing"
    n: float
    at: tuple
    hand: str = ""


@dataclass
class Railway:
    tracks: list = field(default_factory=list)
    turnouts: dict = field(default_factory=dict)           # number -> Turnout
    slips: dict = field(default_factory=dict)              # number -> "single" | "double"
    beside: list = field(default_factory=list)             # Thing: signals, platforms, posts … (their points in metres)
    level_crossings: list = field(default_factory=list)    # Thing
    buffers: list = field(default_factory=list)            # (x, y)
    notes: list = field(default_factory=list)

    @property
    def metres(self) -> float:
        return sum(t.given.length for t in self.tracks)


def _num(a, key):
    v = a.get(key)
    if isinstance(v, str):
        try:
            v = float(v.replace(",", "."))
        except ValueError:
            return None
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _text(a, key) -> str:
    v = a.get(key)
    return " ".join(str(v).split())[:80] if isinstance(v, (str, int)) and not isinstance(v, bool) else ""


def _xy(shape) -> list:
    """[N x 2 array, …] of a row's shape."""
    g = shape if isinstance(shape, dict) else {}
    parts = [[[g["x"], g["y"]]]] if "x" in g and "y" in g else g.get("paths") or g.get("rings") or []
    out = []
    for p in parts if isinstance(parts, list) else []:
        try:
            q = np.array([[float(v[0]), float(v[1])] for v in p], float).reshape(-1, 2)
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if len(q) and np.isfinite(q).all():
            out.append(q)
    return out


class _Reader:
    def __init__(self, files: dict, lat: float, lon: float):
        self.loc = geo.Local(lat, lon)
        self.rows = {}
        for key, data in files.items():
            if key in BY_KEY:
                self.rows[key] = page(key, data)[0]
        self.out = Railway()
        self.bad = 0

    def here(self, p) -> np.ndarray:
        p = np.asarray(p, float).reshape(-1, 2)
        x, y = self.loc.xy(*place_nl.from_rd(p[:, 0], p[:, 1]))
        return np.column_stack([x, y])

    def turned(self, p, h) -> np.ndarray:
        """Directions in the Dutch grid -> in the place."""
        p, h = np.asarray(p, float).reshape(-1, 2), np.asarray(h, float)
        u = np.column_stack([np.cos(h), np.sin(h)]) * 5.0
        d = self.here(p + u) - self.here(p - u)
        return np.arctan2(d[:, 1], d[:, 0])

    def attributes(self, key) -> list:
        return [r["attributes"] for r in self.rows.get(key, [])]

    # ---- the tracks
    def tracks(self) -> None:
        by: dict = {}
        seen = set()
        for r in self.rows.get("line", []):
            a, q = r["attributes"], _xy(r.get("geometry"))
            m0, long = _num(a, "M_SIGMATRAJECT_BEGIN"), _num(a, "ELEMENT_LENGTE")
            h0, h1 = _num(a, "ARGUMENT_BEGIN"), _num(a, "ARGUMENT_EIND")
            who = _text(a, "SIGMATRAJECT_GUID")
            if not who or m0 is None or h0 is None or h1 is None or not long or long <= 0.0 or not q or len(q) != 1 or len(q[0]) < 2:
                self.bad += 1
                continue
            if (who, round(m0, 3)) in seen:
                continue
            seen.add((who, round(m0, 3)))
            k = []
            for end in ("BEGIN", "EIND"):
                rad, way = _num(a, f"STRAAL_{end}"), _text(a, f"ROTATIE_{end}") or _text(a, "ROTATIE_BEGIN") or _text(a, "ROTATIE_EIND")
                k.append(0.0 if not rad or a.get("ELEMENT_TYPE") == "Rechtstand" else (1.0 if way != "CW" else -1.0) / abs(rad))
            by.setdefault(who, []).append((m0, long, k, (h0, h1), q[0][[0, -1]], a))
        # the direction and the bends must tell the same story: a row that contradicts itself is read by its directions
        heights, cants = self.along("height"), self.along("cant")
        power = {_text(a, "PUIC"): a for a in self.attributes("branch")}
        for who, rows in sorted(by.items()):
            rows.sort(key=lambda e: e[0])
            ends = self.here(np.vstack([e[4] for e in rows])).reshape(-1, 2, 2)
            heads = self.turned(np.vstack([e[4] for e in rows]), np.array([e[3] for e in rows]).ravel()).reshape(-1, 2)
            chain: list = []
            for (m0, long, k, _h, _q, a), p, h in zip(rows, ends, heads):
                if long < 0.002 or math.dist(*p) > long + 0.5:
                    self.bad += long >= 0.002
                    continue
                turn = float(L.wrap(h[1] - h[0]))
                if abs(turn) > 1e-3 and (k[0] + k[1]) * turn < 0.0:
                    k = [-k[0], -k[1]]
                row = GV.Row(long, k[0], k[1], (float(p[0][0]), float(p[0][1]), float(h[0])),
                             (float(p[1][0]), float(p[1][1]), float(h[1])))
                if chain and math.dist(chain[-1][1].b[:2], row.a[:2]) < MEET:
                    chain.append((m0, row, a))
                    continue
                self.track(who, chain, heights, cants, power)
                chain = [(m0, row, a)]
            self.track(who, chain, heights, cants, power)

    def along(self, key) -> dict:
        """Of every track: (metres, values) of its heights or cant, close enough to be straight between."""
        out: dict = {}
        for a in self.attributes(key):
            m = [_num(a, c) for c in _ON[1:]]
            v = [_num(a, c) for c in (("HOOGTE_BEGIN", "HOOGTE_EIND") if key == "height" else ("VERKANTING_BEGIN", "VERKANTING_EIND"))]
            if None in m or None in v or m[1] < m[0]:
                self.bad += 1
                continue
            M_, V = m, v
            if key == "height":
                g = [_num(a, c) for c in ("HELLING_BEGIN", "HELLING_EIND")]
                if None not in g and abs(g[1] - g[0]) > 1e-6 and m[1] - m[0] > 1.0:      # a rounding: the slope changes evenly
                    M_ = np.linspace(m[0], m[1], max(3, math.ceil((m[1] - m[0]) / 5.0) + 1))
                    u, n = M_ - m[0], m[1] - m[0]
                    V = v[0] + 0.001 * (g[0] * u + 0.5 * (g[1] - g[0]) * u * u / n)
                    V = V + (v[1] - V[-1]) * u / n
            out.setdefault(_text(a, _ON[0]), []).append((M_, V))
        done = {}
        for who, e in out.items():
            e.sort(key=lambda q: q[0][0])
            m, v = np.concatenate([q[0] for q in e]), np.concatenate([q[1] for q in e])
            keep = np.concatenate([[True], np.diff(np.maximum.accumulate(m)) > 1e-6])
            done[who] = (m[keep], v[keep])
        return done

    def track(self, who, chain, heights, cants, power) -> None:
        if not chain or sum(e[1].long for e in chain) < 0.05:
            return
        a0 = chain[0][0]
        rows = [e[1] for e in chain]
        slip = {_text(e[2], "KANTCODE") for e in chain}
        if slip & {"P_Q", "Q_P", "S_T", "T_S"}:            # the bent way through a slip: part of the slip itself
            i = _text(chain[0][2], "REF_WISSEL_KRUISING_PUIC")
            self.ways = getattr(self, "ways", {})
            self.ways.setdefault(i, set()).add(min(slip))
            return
        n = sum(r.long for r in rows)

        def part(v):
            m, z = v
            on = (m > a0 - 1.0) & (m < a0 + n + 1.0)
            if not on.any():
                return np.zeros(0), np.zeros(0)
            u = np.unique(np.concatenate([[0.0], np.clip(m[on] - a0, 0.0, n), [n]]))
            return u, np.interp(u + a0, m, z)
        empty = (np.zeros(0), np.zeros(0))
        t = Track(f"prorail-{who[:8]}" + (f"-{a0:.0f}" if a0 > 0.5 else ""),
                  GV.Given(rows, part(heights.get(who, empty)), part(cants.get(who, empty))))
        t.legs = tuple(_text(chain[e][2], "REF_WISSEL_KRUISING_PUIC") for e in (0, -1))
        b = power.get(_text(chain[0][2], "REF_FUNCTIONELE_SPOORTAK_PUIC"))
        if b is not None:
            t.name = _text(b, "NAAM")
            t.power = _power(_text(b, "ELEKTRISCHE_TRACTIE"), _text(b, "SPANNINGKLASSE"))
        self.out.tracks.append(t)

    def speeds(self) -> None:
        """The highest speed of each track: that of the pieces of ProRail's speed map that lie on it."""
        lines = [(q, v) for r in self.rows.get("speed", []) for v in [_num(r["attributes"], "MAXIMALE_SNELHEID")] if v and 0 < v < 400
                 for q in _xy(r.get("geometry")) if len(q) > 1]
        if not lines:
            return
        every = self.here(np.vstack([q for q, _v in lines]))
        cut = np.cumsum([0] + [len(q) for q, _v in lines])
        A = np.vstack([every[a:b - 1] for a, b in zip(cut, cut[1:])])
        B = np.vstack([every[a + 1:b] for a, b in zip(cut, cut[1:])])
        V = np.concatenate([[v] * (len(q) - 1) for q, v in lines])
        for t in self.out.tracks:
            q, _s = t.given.points()
            q = _even(q, 10.0)
            lo, hi = q.min(0) - 1.0, q.max(0) + 1.0
            on = (np.maximum(A, B) >= lo).all(1) & (np.minimum(A, B) <= hi).all(1)
            if not on.any():
                continue
            d, i = _nearest(q, A[on], B[on])
            v = V[on][i[d < 0.3]]
            if len(v) >= 0.6 * len(q):
                said, n = np.unique(v, return_counts=True)
                t.speed = float(said[n.argmax()])

    # ---- the rest
    def points_(self) -> None:
        for r in self.rows.get("turnout", []):
            a, q = r["attributes"], _xy(r.get("geometry"))
            i, kind = _text(a, "REF_WISSEL_KRUISING_PUIC"), _text(a, "WISSEL_KRUISING_TYPE_SIGMA")
            if not i or not q:
                self.bad += 1
                continue
            n = _num(a, "HOEKVERHOUDING") or 0.0
            self.out.turnouts[i] = Turnout(
                i, _text(a, "REF_WISSEL_KRUISING_NAAM"), {"Kruis": "crossing", "Engels": "slip"}.get(kind, "simple"),
                round(n, 2) if 1.0 < n < 100.0 else 0.0, tuple(map(float, self.here(q[0])[0])),
                {"Links": "left", "Rechts": "right"}.get(kind, ""))
        for i, ways in getattr(self, "ways", {}).items():
            self.out.slips[i] = "double" if len({w[0] in "PQ" for w in ways}) > 1 else "single"
        for i, t in self.out.turnouts.items():
            if t.kind == "slip":
                self.out.slips.setdefault(i, "double")
        for r in self.rows.get("buffer", []):
            for q in _xy(r.get("geometry")):
                self.out.buffers.append(tuple(map(float, self.here(q).mean(0))))

    def things(self) -> None:
        kinds = (("signal", "signal", _signal), ("gantry", "signal_gantry", None), ("platform", "platform", _platform),
                 ("platform_edge", "platform_edge", _edge), ("roof", "platform_roof", _platform), ("post", "mast", _post),
                 ("arm", "mast_arm", _post), ("beam", "mast_beam", _post), ("stay", "mast_stay", _post),
                 ("crossing_floor", "crossing_floor", None), ("level_crossing", "level_crossing", _level_crossing))
        for key, what, tags in kinds:
            for n, r in enumerate(self.rows.get(key, [])):
                a, q = r["attributes"], _xy(r.get("geometry"))
                if not q:
                    self.bad += 1
                    continue
                q = [self.here(v) for v in q]
                i = f"prorail-{key}-{(_text(a, 'PUIC') or str(n))[:8]}"
                if a.get("OBJECTID") is not None and not _text(a, "PUIC"):
                    i = f"prorail-{key}-{_text(a, 'OBJECTID')}"
                area = "rings" in (r.get("geometry") or {})
                t = dict(tags(a) if tags else {}, railway=what)
                if area:
                    th = Thing(i, "rail_point", what, t, None, (), q)
                else:
                    for k, v in enumerate(q):
                        th = Thing(i + (f"/{k}" if k else ""), "rail_point", what, t, v)
                        (self.out.level_crossings if key == "level_crossing" else self.out.beside).append(th)
                    continue
                self.out.beside.append(th)


def _post(a) -> dict:
    out = {"ref": _text(a, "NAAM"), "support": _text(a, "REF_BVL_DRAAGCONSTRUCTIE_PUIC")[:8],
           "stay": {"Trekschoor": "pull", "Drukschoor": "push"}.get(_text(a, "BOVENLEIDING_SCHOOR_TYPE"), "")}
    return {k: v for k, v in out.items() if v}


def _signal(a) -> dict:
    out = {"ref": _text(a, "NAAM"), "railway:signal:height": {"Hoog": "normal", "Laag": "dwarf"}.get(_text(a, "SEINPOSITIE"), "")}
    if _text(a, "AAN_PORTAAL") == "Ja":
        out["railway:signal:position"] = "bridge"
    v = _num(a, "AZIMUT")
    if v is not None and 0.0 <= v <= 360.0:
        out["direction"] = f"{v % 360.0:g}"
    return {k: v for k, v in out.items() if v}


def _platform(a) -> dict:
    return {"layer": f"{v:.0f}"} if (v := _num(a, "RELATIEVEHOOGTELIGGING")) and abs(v) < 10 else {}


def _edge(a) -> dict:
    return {"ref": v} if (v := _text(a, "DIENSTREGELPUNTSPOORNAAM")) else {}


def _level_crossing(a) -> dict:
    """In the map's own words (openstreetmap.org: railway=level_crossing)."""
    kind = _text(a, "OVERWEG_TYPE").upper()
    out = {"ref": _text(a, "NAAM"), "prorail:type": kind}
    out["crossing:barrier"] = "half" if kind.startswith(("AHOB", "MINI")) else "full" if kind.startswith(("AOB", "ADOB", "VSOB")) \
        else "no"
    if kind.startswith(("AHOB", "AOB", "ADOB", "AKI", "MINI", "VSOB", "AFO")):
        out["crossing:light"] = "yes"
        out["crossing:bell"] = "yes"
    if _num(a, "AANTAL_ANDREASKRUISEN"):
        out["crossing:saltire"] = "yes"
    return {k: v for k, v in out.items() if v}


def _power(wire: str, volts: str) -> tuple:
    if wire == "Nee":
        return ("none", 0.0, 0.0)
    if wire != "Ja":
        return ("", 0.0, 0.0)
    n = "".join(c if c.isdigit() or c in ".," else " " for c in volts).split()
    try:
        v = float(n[0].replace(",", ".")) if n else 0.0
    except ValueError:
        v = 0.0
    v *= 1000.0 if "kv" in volts.lower() and v < 1000.0 else 1.0
    return ("wire", v, 50.0 if v > 10_000.0 else 0.0)


def _even(p, step: float) -> np.ndarray:
    d = np.diff(p, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.sqrt((d * d).sum(1)))])
    m = np.linspace(0.0, s[-1], max(2, math.ceil(s[-1] / step) + 1))
    return np.column_stack([np.interp(m, s, p[:, 0]), np.interp(m, s, p[:, 1])])


def _nearest(q, A, B) -> tuple:
    """(m to the nearest of the pieces A-B, its number) of every point."""
    v = B - A
    n2 = np.maximum((v * v).sum(1), 1e-12)
    far, who = np.empty(len(q)), np.empty(len(q), int)
    for i in range(0, len(q), 400):
        w = q[i:i + 400, None] - A[None]
        t = np.clip((w * v[None]).sum(2) / n2, 0.0, 1.0)
        e = w - t[..., None] * v[None]
        d = (e * e).sum(2)
        who[i:i + 400] = d.argmin(1)
        far[i:i + 400] = np.sqrt(d.min(1))
    return far, who


def read(files: dict, lat: float, lon: float) -> Railway:
    """``files`` {key of the layer: bytes (an answer, or what ``pack`` made)} -> the railway in metres round (``lat``,
    ``lon``)."""
    r = _Reader(files, lat, lon)
    r.tracks()
    r.speeds()
    r.points_()
    r.things()
    out = r.out
    out.tracks.sort(key=lambda t: t.id)
    if r.bad:
        out.notes.append(f"{plural(r.bad, 'row')} of ProRail's lists could not be read: left out.")
    return out


# --------------------------------------------------------------------------------------------------- together with the map

ROWS = ("NL 1:7", "NL 1:9", "NL 1:12", "NL 1:15", "NL 1:18.5", "NL 1:34.7")


def row_of(n: float) -> tuple:
    """(the app's turnout nearest to 1 : ``n``, words)."""
    if not n:
        return "NL 1:9", "ProRail does not say its angle: the usual one"
    row = min(ROWS, key=lambda r: abs(math.log(RT.POINTS[r].n / n)))
    if abs(RT.POINTS[row].n / n - 1.0) < 0.02:
        return row, f"ProRail's 1 : {n:g}"
    return row, f"the nearest to ProRail's 1 : {n:g}"


def with_map(railway: Railway, lines, points, rect=None) -> tuple:
    """The map's railway (``lines``, ``points``: [(Thing, its places in metres)] as ``real_rails.make`` takes them) with
    ProRail's in its place: -> (lines, points, ``Known``, notes). From the map come only what a track is for, its bridges and
    tunnels, its number – and every line ProRail does not own. ``rect`` = the square (only for what is said)."""
    return _Together(railway, lines, points, rect).go()


class _Together:
    def __init__(self, railway, lines, points, rect=None):
        self.r, self.points, self.rect = railway, points, rect
        self.map = [(th, np.asarray(p, float)) for th, p in lines]
        self.known = GV.Known()
        self.notes = list(railway.notes)

    def go(self) -> tuple:
        tracks = self.r.tracks
        if not tracks:
            return self.map, self.points, GV.Known(), [*self.notes, "ProRail has no track in this square: the map's railway is drawn."]
        self.drawn = [t.given.points() for t in tracks]
        plain = [(th, p) for th, p in self.map if TB.RAIL_FAMILY.get(th.what, ("",))[0] == "rail" and len(p) > 1]
        self.A = np.vstack([p[:-1] for _th, p in plain]) if plain else np.zeros((0, 2))
        self.B = np.vstack([p[1:] for _th, p in plain]) if plain else np.zeros((0, 2))
        self.who = np.concatenate([[i] * (len(p) - 1) for i, (_th, p) in enumerate(plain)]).astype(int) if plain else np.zeros(0, int)
        self.nodes()
        out = []
        for i, t in enumerate(tracks):
            out += self.one(i, t, plain)
        rest = [(th, p) for th, p in self.map if not any(th is q for q, _p in plain)]
        out += rest + self.left(plain)
        return out, self.marks() + self.beside(), self.known, self.notes

    def nodes(self) -> None:
        """Track ends that lie on each other are one place."""
        self.places: list = []                             # [place, [(track, end)]]
        self.key = {}
        ends = np.array([p[e] for p, _s in self.drawn for e in (0, -1)])
        done = np.full(len(ends), -1)
        for i in range(len(ends)):
            if done[i] >= 0:
                continue
            on = (((ends - ends[i]) ** 2).sum(1) < MEET ** 2) & (done < 0)
            done[on] = len(self.places)
            self.places.append([ends[i], [(int(k) // 2, int(k) % 2) for k in np.nonzero(on)[0]]])
        for n, (_at, who) in enumerate(self.places):
            for e in who:
                self.key[e] = ("prorail", n)

    def one(self, i: int, t: Track, plain) -> list:
        """A track of ProRail's, in pieces where a bridge or a tunnel of the map begins or ends."""
        long = t.given.length
        q, s = self.drawn[i]
        m = np.linspace(0.0, long, max(2, math.ceil(long / 2.0) + 1))
        x = np.column_stack([np.interp(m, s, q[:, 0]), np.interp(m, s, q[:, 1])])
        who = self.on(x, self.A, self.B)
        who = np.where(who >= 0, self.who[who] if len(self.who) else -1, -1)
        most: dict = {}
        for v in who[who >= 0].tolist():
            tags = plain[v][0].tags
            for k in ("usage", "service", "railway:track_ref", "name", "highspeed"):
                most.setdefault(k, {}).setdefault(tags.get(k, ""), [0])[0] += 1
        tags = {"railway": "rail", "gauge": "1435", "operator": "ProRail"}
        for k, d in most.items():
            v = max(d.items(), key=lambda e: (e[1][0], e[0]))[0]
            if v:
                tags[k] = v
        if "usage" not in tags and "service" not in tags and t.speed >= 80.0:
            tags["usage"] = "main"
        if t.speed:
            tags["maxspeed"] = f"{t.speed:g}"
        if t.name:
            tags["ref"] = t.name
        if t.power[0]:
            tags["electrified"] = {"wire": "contact_line", "none": "no"}[t.power[0]]
            if t.power[1]:
                tags["voltage"] = f"{t.power[1]:g}"
            if t.power[2]:
                tags["frequency"] = f"{t.power[2]:g}"
        kinds = []
        for v in who.tolist():
            g = plain[v][0].tags if v >= 0 else {}
            kinds.append(tuple((k, g[k]) for k in ("bridge", "tunnel", "embankment", "cutting", "layer", "covered")
                               if g.get(k, "no") not in ("no", "0")))
        cuts = _stretches(kinds, m, 12.0, only=())
        out = []
        for n, (a, b, kind) in enumerate(cuts):
            piece = t.given if len(cuts) == 1 else t.given.cut(a, b)
            p, _s = piece.points()
            name = t.id + (f"/{n}" if n else "")
            keys = [("prorail", name, k) for k in range(len(p))]
            keys[0] = self.key[(i, 0)] if n == 0 else ("prorail", t.id, "cut", n)
            keys[-1] = self.key[(i, 1)] if n == len(cuts) - 1 else ("prorail", t.id, "cut", n + 1)
            for e, k in ((0, 0), (1, -1)):
                if keys[k] == self.key[(i, e)]:
                    p[k] = self.places[self.key[(i, e)][1]][0]
            self.known.pieces[name] = piece
            out.append((Thing(name, "rail", "rail", {**tags, **dict(kind)}, p, tuple(keys)), p))
        return out

    @staticmethod
    def on(x, A, B, far: float = SAME) -> np.ndarray:
        """Per point along a line: the number of the piece A-B it lies on, running the same way (-1 = none)."""
        lo, hi = x.min(0) - far, x.max(0) + far
        near = np.nonzero((np.maximum(A, B) >= lo).all(1) & (np.minimum(A, B) <= hi).all(1))[0]
        got = np.full(len(x), -1)
        if not len(near) or len(x) < 2:
            return got
        d = np.gradient(x, axis=0)
        d /= np.maximum(np.sqrt((d * d).sum(1)), 1e-9)[:, None]
        a, v = A[near], B[near] - A[near]
        n = np.maximum(np.sqrt((v * v).sum(1)), 1e-9)
        for i in range(0, len(x), 400):
            w = x[i:i + 400, None] - a[None]
            t = np.clip((w * v[None]).sum(2) / (n * n), 0.0, 1.0)
            e = w - t[..., None] * v[None]
            off = np.sqrt((e * e).sum(2))
            off[np.abs(d[i:i + 400] @ (v / n[:, None]).T) < 0.97] = 1e9
            k = off.argmin(1)
            got[i:i + 400] = np.where(off[np.arange(len(k)), k] < far, near[k], -1)
        return got

    def within(self, p) -> float:
        return P.length(p) if self.rect is None else sum(P.length(e[0]) for e in P.clip_line(p, self.rect) if len(e[0]) > 1)

    def left(self, plain) -> list:
        """The map's lines that are none of ProRail's."""
        A = np.vstack([p[:-1] for p, _s in self.drawn])
        B = np.vstack([p[1:] for p, _s in self.drawn])
        free = [(at, ("prorail", n)) for n, (at, who) in enumerate(self.places) if len(who) == 1]
        out, metres = [], 0.0
        for th, p in plain:
            x = _even(p, 4.0)
            long = P.length(p)
            m = np.linspace(0.0, long, len(x))
            alone = self.on(x, A, B) < 0
            if not alone.any():
                continue
            if alone.all():
                out.append((th, p))
                metres += self.within(p)
                continue
            for n, (a, b, yes) in enumerate(_stretches(alone.tolist(), m, LEFT)):
                if not yes or b - a < LEFT:
                    continue
                if a > 0.0 and b < long and b - a < BETWEEN:   # the middle of a crossover ProRail has elsewhere, or no more
                    continue
                s = np.concatenate([[0.0], np.cumsum(np.sqrt((np.diff(p, axis=0) ** 2).sum(1)))])
                inside = [k for k in range(len(p)) if a + 1.0 < s[k] < b - 1.0]
                rows = [(np.array([np.interp(v, s, p[:, 0]), np.interp(v, s, p[:, 1])]), None) for v in (a, b)]
                keys = [th.nodes[k] if k < len(th.nodes) and th.nodes[k] is not None else (th.id, k) for k in range(len(p))]
                q = [rows[0][0], *(p[k] for k in inside), rows[1][0]]
                ids = [keys[0] if a <= 0.0 else (th.id, "cut", n, 0), *(keys[k] for k in inside),
                       keys[-1] if b >= long else (th.id, "cut", n, 1)]
                for e in (0, -1):                          # it goes on where ProRail's track ends
                    near = min(((math.dist(q[e], at), at, k) for at, k in free), key=lambda v: v[0], default=None)
                    if near is not None and near[0] < 12.0:
                        q[e], ids[e] = np.array(near[1]), near[2]
                name = f"{th.id}/{n}"
                out.append((Thing(name, "rail", th.what, th.tags, np.array(q), tuple(ids)), np.array(q)))
                metres += self.within(np.array(q))
        if metres >= 1.0:
            self.notes.append(f"{metres:,.0f} m of railway in this square are not ProRail's: drawn from the map.")
        return out

    def marks(self) -> list:
        """The turnouts, slips and buffers, as points of the map."""
        out = []
        for n, (at, who) in enumerate(self.places):
            key, p = ("prorail", n), np.array([at])
            ids = [i for i in (self.r.tracks[t].legs[e] for t, e in who) if i]
            t = self.r.turnouts.get(max(set(ids), key=lambda i: (ids.count(i), i))) if ids else None
            if len(who) == 1:
                if any(math.dist(at, b) < 12.0 for b in self.r.buffers):
                    out.append((Thing(f"prorail-end-{n}", "rail_point", "buffer_stop", {"railway": "buffer_stop"}, p, (key,)), p))
                continue
            if t is None or len(who) < 3:
                continue
            tags = {"railway": "railway_crossing" if t.kind == "crossing" else "switch", "ref": t.name}
            name = f"prorail-{t.kind}-{t.id[:8]}"
            if t.kind == "slip":
                tags["railway:switch"] = f"{self.r.slips.get(t.id, 'double')}_slip"
            elif t.kind == "simple":
                if t.hand:
                    tags["railway:turnout_side"] = t.hand
                row, words = row_of(t.n)
                self.known.turnouts[name] = (row, t.at, words)
            out.append((Thing(name, "rail_point", tags["railway"], tags, p, (key,)), p))
        return out

    def beside(self) -> list:
        """ProRail's signals, platforms and masts; the map's own only where ProRail has none."""
        self.known.crossings = [(float(q[0][0]), float(q[0][1]), th.tags, th.id) for th in self.r.level_crossings
                                for q in [np.asarray(th.points, float)]]
        out = [(th, th.rings if th.is_area else th.points) for th in self.r.beside]
        walks = [ring for th in self.r.beside if th.what == "platform" for ring in th.rings]
        A = np.vstack([p[:-1] for p, _s in self.drawn])
        B = np.vstack([p[1:] for p, _s in self.drawn])
        for th, p in self.points:
            q = np.vstack(p) if isinstance(p, list) else np.asarray(p, float)
            if not len(q):
                continue
            c = q.mean(0)
            if th.what.startswith("platform"):
                if any(len(ring) > 2 and P.inside(ring, q[:, 0], q[:, 1]).any() for ring in walks):
                    continue
            elif float(_nearest(c[None], A, B)[0][0]) < (15.0 if "signal" in th.what else 4.0) and th.what not in (
                    "stop", "halt", "milestone", "level_crossing", "crossing"):
                continue
            out.append((th, p))
        return out


def _stretches(what: list, m, least: float, only=None) -> list:
    """[(from, to, what)] of a list of what lies at metres ``m``; one shorter than ``least`` between two that are the same
    becomes like them (``only`` = just the ones that are this)."""
    runs = []
    for i, v in enumerate(what):
        if runs and runs[-1][2] == v:
            runs[-1][1] = i
        else:
            runs.append([i, i, v])
    k = 1
    while k < len(runs) - 1:
        if runs[k - 1][2] == runs[k + 1][2] and (only is None or runs[k][2] == only) and float(m[runs[k][1]] - m[runs[k][0]]) < least:
            runs[k - 1:k + 2] = [[runs[k - 1][0], runs[k + 1][1], runs[k - 1][2]]]
            k = max(k - 1, 1)
        else:
            k += 1
    out = []
    for n, (i, j, v) in enumerate(runs):
        a = float(m[0]) if n == 0 else out[-1][1]
        b = float(m[-1]) if n == len(runs) - 1 else 0.5 * float(m[j] + m[j + 1])
        out.append((a, b, v))
    return out
