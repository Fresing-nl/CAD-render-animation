"""Small, streaming reader for current OSM PBF snapshots. No generated code or external library.
Wire definitions: wiki.openstreetmap.org/wiki/PBF_Format and github.com/openstreetmap/OSM-binary.
"""
from __future__ import annotations

import datetime
import itertools
import struct
import zlib

from . import mapdata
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


# OpenFreeMap uses Mapbox Vector Tile protobuf, not OSM PBF. The wire reader above serves both.
def _value(data):
    for k, val in fields(data):
        if k == 1:
            return val.decode()
        if k in (2, 3):
            return str(struct.unpack("<f" if k == 2 else "<d", val)[0])
        if k in (4, 5, 6, 7):
            return str(zig(val) if k == 6 else val)
    return ""


def _tags(layer, p):
    kind = p.get("class", "")
    if layer == "building":
        t = {"building": "yes"}
        if p.get("render_height"):
            t["height"] = p["render_height"]
        return t
    if layer == "transportation":
        if kind in ("rail", "transit"):
            return {"railway": p.get("subclass", "rail")}
        if kind == "pier":
            return {"man_made": "pier"}
        if kind in ("ferry", "aerialway", "airport", "shipway", ""):
            return {}
        t = {"highway": {"minor": "residential", "path": p.get("subclass", "path")}.get(kind, kind)}
        if p.get("brunnel") in ("bridge", "tunnel"):
            t[p["brunnel"]] = "yes"
        return t
    if layer == "water":
        return {"natural": "water", "water": kind or "lake"}
    if layer == "waterway":
        return {"waterway": kind or "stream"}
    if layer == "park":
        return {"leisure": "park"}
    if layer in ("landuse", "landcover") and kind:
        return {"natural" if kind in mapdata.LAND_NATURAL else "landuse": kind}
    return {}


def _paths(data):
    x = y = 0
    cmds = iter(numbers(data))
    path = []
    for cmd in cmds:
        op, count = cmd & 7, cmd >> 3
        if not count or op not in (1, 2, 7):
            raise ValueError("geometry")
        if op == 7:
            if len(path) < 3 or count != 1:
                raise ValueError("ring")
            path.append(path[0])
            yield path
            path = []
            continue
        if op == 1 and path:
            yield path
            path = []
        for _ in range(count):
            x += zig(next(cmds))
            y += zig(next(cmds))
            path.append((x, y))
    if path:
        yield path


def _clip(path, extent, area):
    """Remove the overlap (buffer) shared by neighbouring tiles."""
    paths = [path]
    for axis, border, sign in ((0, 0, 1), (0, extent, -1), (1, 0, 1), (1, extent, -1)):
        pieces = []
        for line in paths:
            piece = []
            a = line[0]
            inside = (a[axis] - border) * sign >= 0
            if inside:
                piece.append(a)
            for b in line[1:]:
                keep = (b[axis] - border) * sign >= 0
                if keep != inside:
                    u = (border - a[axis]) / (b[axis] - a[axis])
                    edge = [a[j] + u * (b[j] - a[j]) for j in (0, 1)]
                    edge[axis] = border
                    piece.append(tuple(edge))
                    if not keep and not area:
                        if len(piece) > 1:
                            pieces.append(piece)
                        piece = []
                if keep:
                    piece.append(b)
                a, inside = b, keep
            if area and piece and piece[-1] != piece[0]:
                piece.append(piece[0])
            if len(piece) >= (4 if area else 2):
                pieces.append(piece)
        paths = pieces
    return paths


def tile(data, z, x, y, elements):
    """Add the static tile's lines and rings as map elements. Keep inner water rings together."""
    import math
    try:
        if data.startswith(b"\x1f\x8b"):
            dec = zlib.decompressobj(31)
            data = dec.decompress(data, LIMIT)
            if not dec.eof:
                raise ValueError("tile size")
        layers = 0
        for key, layer in fields(data):
            if key != 3:
                continue
            d = dict(fields(layer))
            name, extent = d[1].decode(), d.get(5, 4096)
            layers += 1
            if name not in ("building", "water", "waterway", "park", "landuse", "landcover", "transportation"):
                continue
            keys = [v.decode() for k, v in fields(layer) if k == 3]
            values = [_value(v) for k, v in fields(layer) if k == 4]
            for k, feature in fields(layer):
                if k != 2:
                    continue
                f = dict(fields(feature))
                pairs = numbers(f.get(2, b""))
                tags = _tags(name, {keys[a]: values[b] for a, b in zip(pairs, pairs, strict=True)})
                if not tags or f.get(3) not in (2, 3):
                    continue
                area = f[3] == 3
                members = []
                for line in _paths(f[4]):
                    if area and line[0] != line[-1]:
                        raise ValueError("open polygon")
                    for part in _clip(line, extent, area):
                        pts = []
                        for i, j in part:
                            v = math.pi * (1 - 2 * (y + j / extent) / (1 << z))
                            pts.append(dict(lat=math.degrees(math.atan(math.sinh(v))),
                                            lon=(x + i / extent) * 360 / (1 << z) - 180))
                        num = len(elements) + 1
                        if area:
                            outer = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(part, part[1:])) > 0
                            members.append(dict(type="way", ref=num, role="outer" if outer else "inner"))
                        elements.append(dict(type="way", id=num, geometry=pts, tags={} if area else tags))
                if members:
                    elements.append(dict(type="relation", id=len(elements)+1, members=members,
                                         tags=dict(tags, type="multipolygon")))
        if not layers:
            raise ValueError("no layers")
    except (IndexError, KeyError, ValueError, TypeError, struct.error, zlib.error, RuntimeError, OverflowError, ZeroDivisionError) as ex:
        raise MapError("A piece of the simpler map is damaged. Try again or use a regional file.") from ex
