"""Index a region once, cut squares without the network. Only working files, never a project folder."""
from __future__ import annotations

import contextlib
import functools
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from . import map_pbf, mapdata

SCALE = 10_000_000


def contains(outer, inner):
    south, west, north, east = outer
    s, w, n, e = inner
    return south <= s <= n <= north and (w - west) % 360 + (e - w) % 360 <= (east - west) % 360 + 1e-10


def _rows(db, table, ids):
    ids = list(ids)
    for start in range(0, len(ids), 500):
        chunk = ids[start:start + 500]
        marks = ",".join("?" for _ in chunk)
        yield from db.execute(f"SELECT * FROM {table} WHERE id IN ({marks})", chunk)


def _build(db, path, progress, details):
    # A disposable database until closed and renamed. Bound the page cache even for a country.
    db.executescript("""
        PRAGMA journal_mode=OFF;
        PRAGMA synchronous=OFF;
        PRAGMA cache_size=-98304;
        CREATE TABLE nodes(id INTEGER PRIMARY KEY, y INTEGER, x INTEGER, tags TEXT);
        CREATE TABLE ways(id INTEGER PRIMARY KEY, refs TEXT, tags TEXT);
        CREATE TABLE relations(id INTEGER PRIMARY KEY, members TEXT, tags TEXT);
        CREATE TABLE parents(id INTEGER, parent INTEGER, PRIMARY KEY(id,parent)) WITHOUT ROWID;
        CREATE TABLE metadata(data TEXT);
    """)
    # Positive keys are ways. Negative keys are tagged points.
    try:
        db.execute("CREATE VIRTUAL TABLE boxes USING rtree_i32(id, s, n, w, e)")
    except sqlite3.OperationalError:  # Python builds without RTree
        db.execute("CREATE TABLE boxes(id INTEGER PRIMARY KEY, s INTEGER, n INTEGER, w INTEGER, e INTEGER)")
        db.execute("CREATE INDEX south ON boxes(s)")
    size = path.stat().st_size
    bounds = [900000000, 1800000000, -900000000, -1800000000]
    with path.open("rb") as f:
        objects = map_pbf.read(f, lambda n: progress(n / size))
        _, _, meta, _ = next(objects)
        for kind, i, value, tags in objects:
            if i <= 0 or i >= 1 << 63:
                raise mapdata.MapError("Take a published PBF with positive map numbers.")
            if kind == "node":
                y, x = value
                db.execute("INSERT INTO nodes VALUES (?,?,?,?)", (i, y, x, json.dumps(tags) if tags else None))
                if tags:
                    db.execute("INSERT INTO boxes VALUES (?,?,?,?,?)", (-i, y, y, x, x))
                bounds = min(bounds[0], y), min(bounds[1], x), max(bounds[2], y), max(bounds[3], x)
            elif kind == "way":
                coords = [(y, x) for _, y, x, _ in _rows(db, "nodes", set(value))]
                if not coords:
                    continue
                ys, xs = zip(*coords)
                db.execute("INSERT INTO ways VALUES (?,?,?)", (i, json.dumps(value), json.dumps(tags)))
                db.execute("INSERT INTO boxes VALUES (?,?,?,?,?)", (i, min(ys), max(ys), min(xs), max(xs)))
            else:
                db.execute("INSERT INTO relations VALUES (?,?,?)", (i, json.dumps(value), json.dumps(tags)))
                db.executemany("INSERT OR IGNORE INTO parents VALUES (?,?)",
                               ((ref, i) for typ, ref, role in value if typ == "way"))
    if bounds[0] > bounds[2]:
        raise mapdata.MapError("This PBF has no points. Choose a region that covers the square.")
    meta.setdefault("box", [v / SCALE for v in bounds])
    meta.update(details)
    db.execute("INSERT INTO metadata VALUES (?)", (json.dumps(meta),))
    db.commit()
    return meta


def build(path, target, progress=lambda share: None, **details):
    """Keep the previous copy on error, cancellation or full disk."""
    target = Path(target)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        part = Path(f.name)
    try:
        with contextlib.closing(sqlite3.connect(part)) as db:
            meta = _build(db, Path(path), progress, details)
        progress(1.0)
        os.replace(part, target)
        return meta
    except (sqlite3.Error, OverflowError) as ex:
        raise mapdata.MapError("The region could not be indexed. Check the file and free disk space.") from ex
    finally:
        part.unlink(missing_ok=True)


def _selected(kind, t):
    """Match place_store.query. Members brought in only to complete an outline get geometry without tags."""
    from . import place_store as store
    if kind == "relation":
        return t.get("type") == "building" or (t.get("type") == "multipolygon" and (
            t.keys() & {"highway", "water", "landuse", "amenity", "aeroway", "man_made", "building", "building:part", "waterway"}
            or t.get("natural") in mapdata.LAND_NATURAL | {"water"} or t.get("leisure", "nature_reserve") != "nature_reserve"))
    if t.get("tourism") in ("artwork", "attraction") or any(k == "whitewater" or k.startswith("whitewater:") for k in t):
        return True
    if kind == "way":
        return t.keys() & set(store._WAYS) or t.get("place") in ("square", "island", "islet") or (
            t.get("tunnel") in ("culvert", "building_passage"))
    return (t.get("natural") == "tree" or t.get("natural") in mapdata.TERRAIN
            or t.get("railway") in mapdata.RAIL_POINTS or t.get("waterway") in mapdata.WATER_FEATURES
            or t.get("man_made") in mapdata.STRUCTURES or t.keys() & {"historic", "heritage", "lock", "lock_name"})


def _cut(db, box):
    meta = json.loads(db.execute("SELECT data FROM metadata").fetchone()[0])
    s, w, n, e = box
    if w > e:
        ids = _hits(db, (s, w, n, 180)) | _hits(db, (s, -180, n, e))
    else:
        ids = _hits(db, box)
    nodes = {-i for i in ids if i < 0}
    ways = {i for i in ids if i > 0}
    parents = {parent for _, parent in _rows(db, "parents", ways)}
    elements = []
    for i, members, tags in _rows(db, "relations", parents):
        if not _selected("relation", json.loads(tags)):
            continue
        members = [dict(type=k, ref=r, role=role) for k, r, role in json.loads(members)]
        elements.append(dict(type="relation", id=i, members=members, tags=json.loads(tags)))
        ways.update(m["ref"] for m in members if m["type"] == "way")
        nodes.update(m["ref"] for m in members if m["type"] == "node")
    for i, refs, tags in _rows(db, "ways", ways):
        refs = json.loads(refs)
        t = json.loads(tags)
        elements.append(dict(type="way", id=i, nodes=refs, tags=t if i in ids and _selected("way", t) else {}))
        nodes.update(refs)
        if len(nodes) > mapdata.POINTS_MOST // 4:
            raise mapdata.MapError("Too many points in this square. Take a smaller area.")
    for i, y, x, tags in _rows(db, "nodes", nodes):
        point = dict(type="node", id=i, lat=y / SCALE, lon=x / SCALE)
        if tags and -i in ids:
            t = json.loads(tags)
            if _selected("node", t):
                point["tags"] = t
        elements.append(point)
    if not elements and not contains(meta["box"], box):
        raise mapdata.MapError("This region lies somewhere else. Take a file covering the square.")
    return encode(elements, meta.get("date", ""))


def _hits(db, box):
    s, w, n, e = [round(v * SCALE) for v in box]
    return {i for i, in db.execute("SELECT id FROM boxes WHERE n>=? AND s<=? AND e>=? AND w<=?", (s, n, w, e))}


def encode(elements, date=""):
    return json.dumps({"osm3s": {"timestamp_osm_base": date}, "elements": [{"type": "count"}, *elements]},
                      separators=(",", ":")).encode()


def cut(index, box):
    with contextlib.closing(sqlite3.connect(Path(index).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return _cut(db, box)


def from_file(path, box, progress=lambda share: None):
    with tempfile.TemporaryDirectory() as folder:
        index = Path(folder) / "region.db"
        build(path, index, progress)
        return cut(index, box)


# A project always has a separate, complete copy. This directory holds only disposable answers.
CACHE_BYTES = 2_000_000_000


def save_square(folder, box, data, simple=False):
    import gzip
    folder.mkdir(parents=True, exist_ok=True)
    name = ("simple" if simple else "full") + "_" + "_".join(map(str, box)) + ".gz"
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
        part = Path(f.name)
    try:
        if not data.startswith(b"\x1f\x8b"):
            data = gzip.compress(data, 3, mtime=0)
        if len(data) > CACHE_BYTES:
            return
        part.write_bytes(data)
        os.replace(part, folder / name)
        files = sorted((p.stat().st_mtime_ns, p.stat().st_size, p) for p in folder.glob("*_*.gz"))
        total = sum(size for _, size, _ in files)
        for _, size, path in files:
            if total <= CACHE_BYTES:
                break
            path.unlink()
            total -= size
    finally:
        part.unlink(missing_ok=True)


def squares(folder, box):
    for p in folder.glob("*_*.gz"):
        try:
            kind, *coords = p.stem.split("_")
            bounds = tuple(map(float, coords))
            if kind in {"simple", "full"} and contains(bounds, box):
                yield kind, bounds, p
        except ValueError:
            continue


def subset(data, box):
    """Filter a larger answer while keeping complete ways, parent relations and all their members."""
    s, w, n, e = box
    doc = json.loads(mapdata._unpacked(data) if data.startswith(b"\x1f\x8b") else data)
    rows = doc["elements"]
    nodes = {a["id"]: a for a in rows if a["type"] == "node"}
    ways = {a["id"]: a for a in rows if a["type"] == "way"}

    def hit(pts):
        pts = [p for p in pts if p]
        if not pts or max(p["lat"] for p in pts) < s or min(p["lat"] for p in pts) > n:
            return False
        return (max(p["lon"] for p in pts) >= w and min(p["lon"] for p in pts) <= e if w <= e else
                any(p["lon"] >= w or p["lon"] <= e for p in pts))

    near = {i for i, a in nodes.items() if hit([a])}
    ids = {i for i, a in ways.items() if hit(a.get("geometry") or [nodes.get(j) for j in a.get("nodes", ())])}
    parents = [a for a in rows if a["type"] == "relation" and any(
        m["type"] == "way" and m["ref"] in ids for m in a.get("members", ()))]
    # Outlying members complete an outline but should not draw a second feature outside the square.
    for a in parents:
        for member in a["members"]:
            i = member["ref"]
            if member["type"] == "way" and i in ways and i not in ids:
                ways[i].pop("tags", None)
                ids.add(i)
    for i, a in nodes.items():
        if i not in near:
            a.pop("tags", None)
    near.update(m["ref"] for a in parents for m in a["members"] if m["type"] == "node")
    near.update(j for i in ids if i in ways for j in ways[i].get("nodes", ()))
    return encode(parents + [ways[i] for i in ids if i in ways] + [nodes[i] for i in near if i in nodes],
                  doc.get("osm3s", {}).get("timestamp_osm_base", ""))


def parts(sq):
    """Subdivide the actual padded request, with no gaps, even across the date line."""
    import math
    s, w, n, e = sq.box()
    nx, ny = math.ceil(sq.width / 2000), math.ceil(sq.depth / 2000)
    if nx * ny == 1:
        return [(s, w, n, e)]
    xs = [w] + [(w + (e-w) % 360 * i / nx + 180) % 360 - 180 for i in range(1, nx)] + [e]
    ys = [s + (n-s) * j / ny for j in range(ny)] + [n]
    return [(ys[j], xs[i], ys[j+1], xs[i+1]) for j in range(ny) for i in range(nx)]


def metadata(index):
    st = Path(index).stat()
    return _metadata(index, st.st_mtime_ns, st.st_size)


@functools.lru_cache(maxsize=32)
def _metadata(index, stamp, size):
    with contextlib.closing(sqlite3.connect(Path(index).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return json.loads(db.execute("SELECT data FROM metadata").fetchone()[0])


def covers(index, box):
    try:
        st = Path(index).stat()
        return _covers(index, st.st_mtime_ns, st.st_size, box)
    except (OSError, ValueError, KeyError, TypeError, IndexError, sqlite3.Error):
        return False


@functools.lru_cache(maxsize=128)
def _covers(index, stamp, size, box):
    info = _metadata(index, stamp, size)
    return includes(info["geometry"], box) if "geometry" in info else contains(info["box"], box)


def _inside(ring, x, y):
    inside = False
    a, b = ring[-1]
    for c, d in ring:
        if (b > y) != (d > y) and x < a + (c - a) * (y - b) / (d - b):
            inside = not inside
        a, b = c, d
    return inside


def includes(geometry, box):
    """Use Geofabrik's clipping polygon, not the rectangular PBF header of a neighbouring region."""
    s, w, n, e = box
    if w > e:
        return False
    polys = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        polys = [polys]
    for poly in polys:
        if not all(_inside(poly[0], x, y) for x in (w, e) for y in (s, n)):
            continue
        if any(_inside(hole, w, s) for hole in poly[1:]):
            continue
        # A hole or an indentation may cut through the box despite all four corners being inside.
        if not any(_crosses(ring, box) for ring in poly):
            return True
    return False


def _crosses(ring, box):
    s, w, n, e = box
    a, b = ring[-1]
    for x, y in ring:
        if w <= x <= e and s <= y <= n:
            return True
        if a != x and any(min(a, x) <= c <= max(a, x) and s <= b+(y-b)*(c-a)/(x-a) <= n for c in (w, e)):
            return True
        if b != y and any(min(b, y) <= c <= max(b, y) and w <= a+(x-a)*(c-b)/(y-b) <= e for c in (s, n)):
            return True
        a, b = x, y
    return False


def choose(index, base, box):
    """Prefer a province to a country and exclude continental downloads."""
    import re
    choices = []
    for f in index["features"]:
        props, geometry = f["properties"], f.get("geometry")
        url = props.get("urls", {}).get("pbf", "")
        if not url.startswith(base) or not geometry or not props.get("parent"):
            continue
        path = url[len(base):]
        if not re.fullmatch(r"[a-z0-9_/-]+-latest\.osm\.pbf", path) or not includes(geometry, box):
            continue
        choices.append(dict(path=path, name=props["name"], geometry=geometry))
    return max(choices, key=lambda a: a["path"].count("/"), default=None)
