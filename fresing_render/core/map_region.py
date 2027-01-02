"""Index a region once, cut squares without the network. Only working files, never a project folder."""
from __future__ import annotations

import contextlib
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


def _build(db, path, progress):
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
    db.execute("INSERT INTO metadata VALUES (?)", (json.dumps(meta),))
    db.commit()
    return meta


def build(path, target, progress=lambda share: None):
    """Keep the previous copy on error, cancellation or full disk."""
    target = Path(target)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        part = Path(f.name)
    try:
        with contextlib.closing(sqlite3.connect(part)) as db:
            meta = _build(db, Path(path), progress)
        progress(1.0)
        os.replace(part, target)
        return meta
    except (sqlite3.Error, OverflowError) as ex:
        raise mapdata.MapError("The region could not be indexed. Check the file and free disk space.") from ex
    finally:
        part.unlink(missing_ok=True)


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
        members = [dict(type=k, ref=r, role=role) for k, r, role in json.loads(members)]
        elements.append(dict(type="relation", id=i, members=members, tags=json.loads(tags)))
        ways.update(m["ref"] for m in members if m["type"] == "way")
        nodes.update(m["ref"] for m in members if m["type"] == "node")
    for i, refs, tags in _rows(db, "ways", ways):
        refs = json.loads(refs)
        elements.append(dict(type="way", id=i, nodes=refs, tags=json.loads(tags)))
        nodes.update(refs)
        if len(nodes) > mapdata.POINTS_MOST // 4:
            raise mapdata.MapError("Too many points in this square. Take a smaller area.")
    for i, y, x, tags in _rows(db, "nodes", nodes):
        point = dict(type="node", id=i, lat=y / SCALE, lon=x / SCALE)
        if tags:
            point["tags"] = json.loads(tags)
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


def from_file(path, box):
    with tempfile.TemporaryDirectory() as folder:
        index = Path(folder) / "region.db"
        build(path, index)
        return cut(index, box)
