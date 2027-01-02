"""What a real place needs before it goes into a project (task 0863c). No Blender, no network – it runs in a thread.

``core/real_place.py`` hands over a ``Place``: ground, streets, water, buildings and plants in the Outdoor tab's own data.
``work_out`` makes it ready to be drawn: land that lies lower than the sea is lifted (the sea is one level surface that
reaches everywhere: a polder behind the dunes would lie under water), streets that meet get crossings and roundabouts, the
plants of that part of the world, and everything heavy – the streets' surfaces, the plants' places, the walls and roofs, the
water – worked out here, so Blender's part is writing numbers.

``stamp`` / ``changed``: what a place looked like when it was made, in a few numbers, to tell later what the user changed.
"""

from __future__ import annotations

import math
import time
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import extra_pieces as XP
from . import ground_wear
from . import place_crossings as PC
from . import place_extras as PX
from . import place_things as TH
from . import place_land, place_nl, place_outline, place_region, place_street
from . import plant_regions as PR
from . import road_junctions as J
from . import roads as R
from . import scatter as S
from . import terrain as T
from . import water as W
from . import workshop as WS
from . import world_rules
from .words import plural

FREE = 0.3                # m: land beside the sea lies at least this much over it
WORDS = {"ground": "Working out the ground, water, streets and houses", "crossings": "Laying the crossings",
         "extras": "Building bridges, quays, fences and gardens",
         "land": "Working out the land between the streets",
         "plants": "Placing the trees and bushes", "streets": "Drawing the streets", "houses": "Building the houses",
         "water": "Filling the water"}


class Stopped(Exception):
    """Cancel was pressed."""


@dataclass
class Ready:
    """A place worked out: all that Blender still has to write."""
    place: object
    scatter: S.Scatter
    ribbons: dict = field(default_factory=dict)        # road or junction id -> its ribbon's numbers
    parts: dict = field(default_factory=dict)          # building part name -> workshop.Part
    water: dict = field(default_factory=dict)          # core/water.sync's cache
    crossings: PC.Done = field(default_factory=PC.Done)
    extras: PX.Extras = field(default_factory=PX.Extras)       # bridges, quays, fences, gardens (task 1015a) …
    pieces: dict = field(default_factory=dict)         # … and what each looks like: id -> extra_pieces.Shape
    things: list = field(default_factory=list)         # loose things to stand there: ``place_things.Thing`` (task 1031b)
    country: str = ""
    region: str = ""
    notes: list = field(default_factory=list)          # what is not there, or not as in the map, in words
    seconds: dict = field(default_factory=dict)
    details: object = None


def country_at(lat: float, lon: float) -> str:
    """The country whose crossings and signs a place gets by itself: the Netherlands, else plain ("") – a wrong country's
    signs are worse than none, and one click in step Roads picks another."""
    return "NL" if place_nl.inside(lat, lon) else ""


def region_of(lat: float, lon: float) -> tuple:
    """(the plants' region, a note) of a place."""
    try:
        got = PR.region_at(lat, lon)
    except PR.RegionError:
        return "", ""
    return got.region, got.words


def dry_land(pl) -> str:
    """Land lower than the sea lifted just over it (its own words when there was some)."""
    if pl.sea is None or pl.sea_points is None:
        return ""
    t = pl.terrain
    low = float(pl.sea) + FREE
    land = ~np.asarray(pl.sea_points, bool)
    under = land & (t.base < low)
    # beside the sea itself the beach runs down into it: only land with dry ground or more low land round it is lifted
    if not under.any():
        return ""
    near = _near(~land, int(round(12.0 / t.step)))
    lift = under & ~near
    if not lift.any():
        return ""
    deepest = float(low - t.base[lift].min())
    share = float(lift.mean())
    t.base[lift] = low
    t.refresh_all()
    if share < 0.002:
        return ""
    return (f"{share * 100:.0f} % of the square is land lower than the sea (up to {deepest - FREE:.1f} m): it is lifted to just "
            "over the water, or the sea would stand on it")


def _near(mask: np.ndarray, n: int) -> np.ndarray:
    """Points within ``n`` points of ``mask`` (a square reach)."""
    out = mask.astype(np.int32)
    for axis in (0, 1):
        k = np.apply_along_axis(np.cumsum, axis, np.pad(out, [(n + 1, n) if a == axis else (0, 0) for a in (0, 1)]))
        hi = np.take(k, range(2 * n + 1, k.shape[axis]), axis)
        lo = np.take(k, range(0, k.shape[axis] - 2 * n - 1), axis)
        out = (hi - lo > 0).astype(np.int32)
    return out.astype(bool)


# What a building's walls and roof look like when the map does not say it (it hardly ever does): ordinary choices of the
# Workshop tab, so each can be changed there. (walls, roof tiles) – a street mostly has one kind, with others between.
HOMES = (("brick red", "roof_tiles"), ("brick red", "roof_tiles #4b4a4a"), ("brick brown", "roof_tiles #4b4a4a"),
         ("brick yellow", "roof_tiles"), ("plaster", "roof_tiles #4b4a4a"), ("brick_white", "roof_tiles"))
FLATS = ("brick red", "plaster", "brick brown", "concrete_panel", "brick yellow")
BLOCK_M = 110.0           # m: houses this near mostly look alike


def _round(p: np.ndarray) -> bool:
    d = np.hypot(*(p - p.mean(0)).T)
    return bool(d.max() - d.min() < 0.12 * d.mean())


def dress(ws: WS.Workshop) -> int:
    """Walls and roofs for the buildings of a place: houses in brick or plaster under tiles, sheds in timber, offices and flats
    in brick or concrete; halls keep their sheet. By the building's size, roof and place alone – the same map gives the same
    town. Returns how many were dressed."""
    of = {}
    for w in ws.walls:
        of.setdefault(frozenset((w.a, w.b)), []).append(w)
    n = 0
    for r in ws.rooms:
        p = np.array([ws.nodes[k] for k in r.nodes], float)
        if len(p) < 3:
            continue
        q = np.roll(p, -1, 0)
        area = 0.5 * abs(float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()))
        c = p.mean(0)
        own = zlib.crc32(np.round(c, 1).tobytes())
        block = zlib.crc32(np.floor(c / BLOCK_M).astype(np.int64).tobytes())
        pick = own if own % 100 < 30 else block
        roof = ""
        if r.roof == "pitched" and r.pitch >= 25.0:
            walls, roof = HOMES[(pick >> 8) % len(HOMES)]
        elif area < 45.0:
            walls, roof = "timber", ""
        elif len(p) > 7 and r.roof == "flat" and area < 1200.0 and _round(p):
            continue                                       # a tank, a silo
        elif area < 1200.0 and r.eaves >= 5.5 and r.roof == "flat":
            walls = FLATS[(pick >> 8) % len(FLATS)]
        else:
            continue
        n += 1
        if roof and not r.roof_material:
            r.roof_material = roof
        for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1]):
            for w in of.get(frozenset((a, b)), ()):
                if not w.material:
                    w.material = walls
    return n


def _mow_walks(t, layers):
    """Point scatter asks each stamp at its actual position. Dense grass reads only the tile's channel."""
    for ly in layers:
        if ly.kind != "grass":
            continue
        grass = t.channels[ly.channel]
        for st in t.stamps:
            if st.KIND != "junction" and not (st.KIND == "garden" and st.path):
                continue
            win = t.window(*st.bounds(), pad=1)
            if win is not None:
                keep = st.keep(*t.grid(win), reach=t.step)
                if keep is not None:
                    grass[win][keep < 0.5] = 0.0


def drawn(t: T.Terrain) -> list:
    """The roads and junctions with a ribbon of their own (``blender/maker_roads.drawn``)."""
    return [r for r in R.roads(t) if r.surface == "ribbon"] + [j for j in J.junctions(t) if j.ribbon]


def ribbon(t: T.Terrain, road, rds):
    return J.mesh(t, road) if isinstance(road, J.Junction) else R.mesh(road, rds, t)


def work_out(make, country: str | None = None, region: str | None = None, say=None, stop=None, gardens: bool = True,
             street: str = "OFF", land: bool = False, placed=(), edits=None, details=None, outline=None) -> Ready:
    """``make()`` gives the ``Place`` (``place_store.Kept.make``). ``country`` / ``region`` None: the place's own. ``say(key,
    share)`` hears how far it is, ``stop()`` is asked between the parts: True ends it with ``Stopped``. ``gardens``: behind the houses.
    ``street`` (``place_things.AMOUNTS``): lamps, signs, cars and trees along the streets; ``land``: fields, orchards, woods and
    parks in detail (task 1031b, both off unless asked for). Pass world_draw.Written.things as placed to reserve accepted props."""
    clock: dict = {}
    t0 = time.perf_counter()

    def at(key, share):
        nonlocal t0
        now = time.perf_counter()
        if clock:
            clock[next(reversed(clock))] = round(now - t0, 3)
        t0 = now
        if stop is not None and stop():
            raise Stopped
        if key:
            clock[key] = 0.0
            if say is not None:
                say(key, share)

    at("ground", 0.0)
    pattern_walls = set()

    def prepare():
        nonlocal placed
        token = place_outline.selection.set(outline)
        try:
            pl = make()
        finally:
            place_outline.selection.reset(token)
        if edits is not None:
            written = edits(pl)  # before the scatter copy, dry land and all fitting
            if written is not None:
                placed = written.things
                pattern_walls.update(written.pattern_walls)
        return pl

    pl, t, out = S.for_fit(prepare, Ready)
    pl.raw.placed = tuple(placed)
    said = dry_land(pl)
    if said:
        out.notes.append(said)
    at("crossings", 0.40)
    if country is None and country_at(pl.lat, pl.lon):
        country = "NL"
    if details is not None and pl.raw.map is not None:
        from .place_details import Drawing
        out.country = country or ""
        out.details = Drawing(out, details, pattern_walls)
        out.details.waters()
        out.details.relief()
    with place_region.road_defaults(pl, country, out.notes) as look:
        out.country = look
        done = PC.build(t, pl.crossings, look, stop)
    if done is None:
        raise Stopped
    out.crossings = done
    if done.words():
        out.notes.append(done.words())
    at("extras", 0.55)
    out.extras = PX.build(t, pl, gardens, stop)
    if out.extras is None:
        raise Stopped
    if out.details:
        out.details.roads()
        out.details.crossings()
        out.details.buildings()
        out.details.drives()
    if land and pl.raw.map is not None:
        at("land", 0.62)
        W.sync(t, out.water)
        got = TH.land(pl, out.scatter, pl.raw.map, pl.raw.country, out.water.get("water"))
        out.things += got.things
        out.notes += got.notes()
    at("plants", 0.65)
    words = ""
    if region is None:
        region, words = region_of(pl.lat, pl.lon)
    out.region = region
    for ly in out.scatter.layers:
        if ly.channel not in t.channels:
            t.channel(ly.channel)
    if out.details:
        W.sync(t, out.water)
        out.details.plants()
    if getattr(t, "detail_wear", True):
        ground_wear.from_map(pl)
    _mow_walks(t, out.scatter.layers)
    if t.outline is not None and t.channels:
        outside = t.outside()
        for channel in t.channels.values():
            channel[outside] = 0
    out.scatter.region = region if region in PR.REGIONS else ""
    with t.still():
        out.scatter.update(t)
    at("streets", 0.75)
    rds = R.roads(t)
    with t.still():
        for r in drawn(t):
            if stop is not None and stop():
                raise Stopped
            m = ribbon(t, r, rds)
            if m is not None:
                out.ribbons[r.id] = m
        fine = XP.levels(t)
        for st in XP.pieces(t):
            if out.details and st.id in out.details.skip:
                continue
            m = XP.shape(t, st, fine.get(st.id, "NORMAL"))
            if m is not None:
                out.pieces[st.id] = m
    pl.scatter = out.scatter
    pl.raw.support = place_street.Support(t, out.ribbons)
    pl.raw.rail_space = world_rules.RailSpace(pl)
    at("water", 0.88)
    W.sync(t, out.water)
    pl.raw.water = out.water.get("water")
    if street != "OFF" and pl.raw.map is not None:
        got = TH.street(pl, out.scatter, pl.raw.map, street, pl.raw.country, out.water.get("water"))
        out.things += got.things
        out.notes += got.notes()
    if t.outline is not None:
        out.things = place_outline.keep_at(t.outline, out.things, lambda row: row.at)
        if out.details:
            out.details.green = place_outline.keep_at(t.outline, out.details.green, lambda row: row["place"])
            out.details.lights = place_outline.keep_at(t.outline, out.details.lights, lambda row: row)
    pl.counts["trees"] = place_land.tree_count(out.scatter, out.things)
    if out.details and out.details.green:
        from .green_plan import TREES
        pl.counts["trees"] += sum(row["role"] in TREES for row in out.details.green)
    at("houses", 0.90)
    if pl.workshop.rooms:
        dress(pl.workshop)
        out.parts = WS.parts(pl.workshop, detail="simple")
    at("", 1.0)
    out.notes += out.extras.notes() + missing(pl)
    out.seconds = clock
    return out


def dry_spot(pl, water, x: float, y: float, r: float):
    """The nearest point to (``x``, ``y``) with dry ground ``r`` m round it; None: it is dry there; False: there is water
    there and no such ground. ``water`` = ``water.Water`` of the place."""
    t = pl.terrain
    wet = np.zeros(t.h.shape, bool) if pl.sea is None else t.h < pl.sea + FREE
    for b in water.bodies:
        wet[b.win] |= b.wet
    if t.outline is not None:
        wet |= t.outside()
    if not wet.any():
        return None
    k = max(1, int(math.ceil(r / t.step)))
    c = np.pad(np.cumsum(np.cumsum(wet, 0, dtype=np.int64), 1), ((1, 0), (1, 0)))
    ny, nx = wet.shape
    i, j = int(round((x - t.origin[0]) / t.step)), int(round((y - t.origin[1]) / t.step))
    none = False if 0 <= i < nx and 0 <= j < ny and wet[j, i] else None
    if min(ny, nx) <= 2 * k + 1:
        return none
    n = c[2 * k + 1:, 2 * k + 1:] - c[:-2 * k - 1, 2 * k + 1:] - c[2 * k + 1:, :-2 * k - 1] + c[:-2 * k - 1, :-2 * k - 1]
    J, I = np.nonzero(n == 0)                                # (whole squares of dry points, by their lower left corner)
    if not len(J):
        return none
    X, Y = t.origin[0] + (I + k) * t.step, t.origin[1] + (J + k) * t.step
    d = np.hypot(X - x, Y - y)
    i = int(d.argmin())
    return None if d[i] < 1.5 * t.step and (t.outline is None or t.inside(x, y)) else (float(X[i]), float(Y[i]))


def _some(n: int, what: str) -> str:
    """"1 street shorter than …", "3 streets shorter than …"."""
    if n != 1:
        return f"{n:,} {what}"
    if what.startswith("the rails"):
        return what
    for many, one in (("streets ", "street "), ("buildings ", "building "), ("waters ", "water "), ("single trees ", "single tree "),
                      ("tunnels", "tunnel"), ("fences and walls", "fence or wall")):
        if what.startswith(many):
            what = one + what[len(many):]
            break
    return f"1 {what}"


def missing(pl) -> list:
    """What the map has and the place does not, in words."""
    out = []
    rows = sorted((kv for kv in pl.left_out.items() if kv[0] != "tunnels"), key=lambda kv: -kv[1][0])
    if rows:                                               # (bridges and tunnels: ``place_extras.Extras.notes``)
        out.append("Not made: " + ", ".join(_some(n, what) if n else what for what, (n, _m) in rows[:8])
                   + (" …" if len(rows) > 8 else ""))
    decks = {b.id for b in pl.bridges}
    guessed = len({f.piece for f in pl.facts if f.what == "height" and f.source == "guess"} - decks)
    if guessed:
        out.append(f"The height of {plural(guessed, 'building')} is a guess: the map does not say it")
    return out


# ----------------------------------------------------------------------------------------------- what the user changed

def _crc(v) -> int:
    return zlib.crc32(v if isinstance(v, bytes) else repr(v).encode())


def _paint_crc(paint, slots, block=262144):
    """Match the existing repr((rounded_bytes, slots)) exactly in bounded space.
    A four km² paint layer expands to half a GB of escaped text, then another
    half GB when encoded. Python uses double quotes only for a lone quote kind.
    Append one opposite quote to force that same delimiter on every block."""
    flat = np.asarray(paint, np.float32).reshape(-1)

    def chunks():
        for i in range(0, flat.size, block):
            yield np.round(flat[i:i+block], 2).tobytes()

    use_double = False
    for part in chunks():
        if b'"' in part:
            use_double = False
            break
        use_double = use_double or b"'" in part
    quote, other = (b'"', b"'") if use_double else (b"'", b'"')
    crc = zlib.crc32(b"(b" + quote)
    previous = encoded = None
    for part in chunks():
        if part != previous:  # most of the unused slots are the same run of zeroes
            encoded = repr(part + other)[2:-2].encode("ascii")
            previous = part
        crc = zlib.crc32(encoded, crc)
    return zlib.crc32(quote + b", " + repr(slots).encode() + b")", crc)


def _plain(v):
    if isinstance(v, (list, tuple)):
        return tuple(_plain(x) for x in v)
    if isinstance(v, dict):
        return tuple(sorted((k, _plain(x)) for k, x in v.items()))
    if isinstance(v, (float, np.floating)):
        return round(float(v), 4) + 0.0
    return v


def falls_number(text: str) -> int:
    """The choices of the waterfalls and rapids (``core/falls.to_text``) as one number; 0 = there are none."""
    return _crc(text) if (text or "").strip() not in ("", "[]") else 0


def read_stamp(was: dict | None) -> dict:
    """A kept ``stamp`` in today's form (task 1031b): ``extras`` = the settings of bridges, quays, fences and gardens (a
    number each), ``pieces`` = the drawn objects (``place_changes``: a row each), ``falls`` = the waterfalls' choices. Two
    tasks wrote ``pieces`` before, one the settings (1015a), one the rows (1025, and the falls' own text as ``drops``)."""
    was = dict(was or {})
    if was and "extras" not in was:
        rows = was.pop("pieces", None) or {}
        was["extras"] = {k: v for k, v in rows.items() if not isinstance(v, list)}
        objects = {k: v for k, v in rows.items() if isinstance(v, list)}
        if objects or "groups" in was:                         # (no rows: nobody noted the objects then)
            was["pieces"] = objects
    if "drops" in was:
        was["falls"] = falls_number(str(was.pop("drops") or ""))
    return was


def stamp(t: T.Terrain | None, layers, ws, region: str = "", falls: str = "") -> dict:
    """What stands, in a few numbers: per stamp and building one, the ground's own heights and paint one each. ``falls`` = the
    choices of the waterfalls and rapids on it (``maker_falls.DATA``: they go with the ground, task 1015a)."""
    d: dict = {"stamps": {}, "extras": {}, "falls": falls_number(falls), "rooms": {}, "ground": 0, "paint": 0, "plants": 0}
    if t is not None:
        for st in t.stamps:
            if st.KIND in ("pad", "building", "yard"):          # (they follow the machine and the houses)
                continue
            d["extras" if isinstance(st, XP.DRAWN) else "stamps"][st.id] = _crc(_plain(st.to_data()))
        d["ground"] = _crc(np.round(np.asarray(t.base, np.float32), 3).tobytes())
        d["paint"] = _paint_crc(t.paint, _plain([(s.kind, s.look) for s in t.slots]))
    # (where each kind of plant was painted or erased: a painted part of nothing at all is as good as none)
    painted = {k: _crc(np.round(np.asarray(a, np.float32), 2).tobytes()) for k, a in t.channels.items() if a.any()} if t else {}
    d["plants"] = _crc(_plain([[vars(ly) for ly in layers or ()], sorted(painted.items()), region or ""]))
    if ws is not None:
        nodes = {k: tuple(round(float(c), 3) for c in p) for k, p in ws.nodes.items()}
        walls = {}
        for w in ws.walls:
            walls.setdefault(frozenset((w.a, w.b)), w)
        for r in ws.rooms:
            d["rooms"][r.id] = _crc((_plain({k: v for k, v in vars(r).items() if not k.startswith("_")}),
                                     tuple(nodes.get(n) for n in r.nodes)))
        d["openings"] = _crc(_plain([vars(o) for o in ws.openings]))
        d["walls"] = _crc(_plain([vars(w) for w in ws.walls]))
        for what, _words in ADDED:
            d[what] = _crc(_plain([v if isinstance(v, dict) else vars(v) for v in getattr(ws, what)]))
        d["weather"] = ws.weather
    return d


ADDED = (("columns", "columns"), ("mezzanines", "mezzanines"), ("cranes", "cranes"), ("markings", "floor markings"),
         ("yards", "yards"))                              # what a user adds to a workshop: its field, its word


def changed(was: dict, now: dict) -> list:
    """What differs between two ``stamp``s, in words the user knows ([] = nothing)."""
    out = []
    was, now = read_stamp(was), read_stamp(now)
    a, b = was.get("stamps", {}), now.get("stamps", {})
    n = sum(1 for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    if n:
        out.append(plural(n, "street, crossing or water", "streets, crossings or waters"))
    a, b = was.get("extras", {}), now.get("extras", {})
    n = sum(1 for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    if n:
        out.append(plural(n, "bridge, quay, fence or garden", "bridges, quays, fences or gardens"))
    if was.get("falls", 0) != now.get("falls", 0):
        out.append("waterfalls or rapids")
    a, b = was.get("rooms", {}), now.get("rooms", {})
    n = sum(1 for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    if n:
        out.append(plural(n, "building"))
    if was.get("openings") != now.get("openings") or was.get("walls") != now.get("walls") and not n:
        out.append("walls, doors or windows")                 # (a building taken away takes its walls along)
    out += [words for what, words in ADDED if was.get(what) != now.get(what)]
    if was.get("weather") != now.get("weather"):
        out.append("the age of the buildings")
    if was.get("ground") != now.get("ground"):
        out.append("the shape of the ground")
    if was.get("paint") != now.get("paint"):
        out.append("the painted ground")
    if was.get("plants") != now.get("plants"):
        out.append("the plants")
    return out
