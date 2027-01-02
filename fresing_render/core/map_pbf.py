"""Small, streaming reader for current OSM PBF snapshots. No generated code or external library.
Wire definitions: wiki.openstreetmap.org/wiki/PBF_Format and github.com/openstreetmap/OSM-binary.
"""
from __future__ import annotations

import datetime
import itertools
import struct
import zlib

from .mapdata import MapError

LIMIT = 32 << 20
KINDS = ("node", "way", "relation")


def number(data, pos):
    n = 0
    for shift in range(0, 70, 7):
        byte = data[pos]
        pos += 1
        n |= (byte & 127) << shift
        if byte < 128:
            return n, pos
    raise ValueError("long integer")


def zig(n):
    return (n >> 1) ^ -(n & 1)


def signed(n):
    return n - (1 << 64) if n >= 1 << 63 else n


def numbers(data):
    pos = 0
    while pos < len(data):
        n, pos = number(data, pos)
        yield n


def deltas(data):
    return itertools.accumulate(map(zig, numbers(data)))


def fields(data):
    pos = 0
    while pos < len(data):
        key, pos = number(data, pos)
        wire = key & 7
        if not key >> 3 or wire not in (0, 1, 2, 5):
            raise ValueError("field")
        if wire == 0:
            val, pos = number(data, pos)
        else:
            if wire == 2:
                size, pos = number(data, pos)
            else:
                size = 8 if wire == 1 else 4
            if pos + size > len(data):
                raise ValueError("short field")
            val = data[pos:pos + size]
            pos += size
        yield key >> 3, val


def _block(file, size):
    if not 0 < size < 65536:
        raise ValueError("header")
    header = dict(fields(file.read(size)))
    size = header[3]
    if not 0 < size <= LIMIT:
        raise ValueError("block")
    raw = file.read(size)
    if len(raw) != size:
        raise ValueError("short block")
    blob = dict(fields(raw))
    if 1 in blob:
        data = blob[1]
    elif 3 in blob:
        dec = zlib.decompressobj()
        data = dec.decompress(blob[3], LIMIT + 1)
        if not dec.eof or len(data) != blob[2] or len(data) > LIMIT:
            raise ValueError("broken block")
    else:
        raise MapError("This PBF uses another packing method. Take a normal .osm.pbf from Geofabrik.")
    return header[1], data


def _objects(raw):
    block = dict(fields(raw))
    strings = [v.decode("utf8") for k, v in fields(block[1]) if k == 1]
    unit = block.get(17, 100)
    lat, lon = signed(block.get(19, 0)), signed(block.get(20, 0))

    def point(y, x):
        a, b = round((lat + unit * y) / 100), round((lon + unit * x) / 100)
        if abs(a) > 900000000 or abs(b) > 1800000000:
            raise ValueError("coordinate")
        return a, b

    for key, group in fields(raw):
        if key != 2:
            continue
        for kind, body in fields(group):
            d = dict(fields(body))
            if kind == 2:  # DenseNodes: id, lat and lon are separate delta streams
                tags = numbers(d[10]) if d.get(10) else None
                for ref, y, x in zip(deltas(d[1]), deltas(d[8]), deltas(d[9]), strict=True):
                    t = {}
                    if tags is not None:
                        while k := next(tags, None):
                            t[strings[k]] = strings[next(tags)]
                        if k is None:
                            raise ValueError("short tag list")
                    yield "node", ref, point(y, x), t
                continue
            t = {strings[k]: strings[v] for k, v in zip(numbers(d.get(2, b"")), numbers(d.get(3, b"")), strict=True)}
            if kind == 1:
                yield "node", zig(d[1]), point(zig(d[8]), zig(d[9])), t
            elif kind == 3:
                yield "way", signed(d[1]), list(deltas(d.get(8, b""))), t
            elif kind == 4 and t.get("type") in ("multipolygon", "building"):
                members = [(KINDS[typ], i, strings[role]) for typ, i, role in
                           zip(numbers(d.get(10, b"")), deltas(d.get(9, b"")), numbers(d.get(8, b"")), strict=True)]
                yield "relation", signed(d[1]), members, t


def read(file, progress):
    """Yield header, then objects. Coordinates are integers in ten-millionths of a degree."""
    header = data = False
    try:
        while head := file.read(4):
            kind, raw = _block(file, struct.unpack(">I", head)[0])
            progress(file.tell())
            if kind == b"OSMHeader" and not header:
                header = True
                meta = {}
                for k, v in fields(raw):
                    if k == 4 and v not in (b"OsmSchema-V0.6", b"DenseNodes", b"Sort.Type_then_ID"):
                        raise MapError("This PBF needs another reader. Take a current Geofabrik file without history.")
                    if k == 1:
                        box = dict(fields(v))
                        meta["box"] = [zig(box[j]) / 1e9 for j in (4, 1, 3, 2)]
                    if k == 32:
                        meta["date"] = datetime.datetime.fromtimestamp(v, datetime.timezone.utc).date().isoformat()
                yield "header", 0, meta, {}
            elif kind == b"OSMData" and header:
                data = True
                yield from _objects(raw)
            else:
                raise ValueError("block order")
        if not data:
            raise ValueError("empty")
    except MapError:
        raise
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, struct.error, zlib.error, RuntimeError) as ex:
        raise MapError("This PBF is damaged or incomplete. Download the region again.") from ex
