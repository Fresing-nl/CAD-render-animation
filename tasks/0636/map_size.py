"""Study 0636: how many bytes the map content of a square is, written as JSON (the form an Overpass answer has:
every thing with its coordinates in degrees and its tags) – plain and gzipped.

    python map_size.py <place> <cache folder> <half> [<half> …]

A stand-in measurement: the real Overpass answer could not be fetched from this session (host refused).
"""

from __future__ import annotations

import gzip
import json
import sys

import numpy as np

import data_in
import fetch_proto
import geo
import place


def size(key: str, cache: str, half: float) -> dict:
    p = fetch_proto.PLACES[key]
    loc = geo.Local(p["lat"], p["lon"])
    d = data_in.load(key, cache, loc, half)
    things, points = [], 0
    for kind, rows in d.items():
        for row in rows:
            g = row.get("g")
            if g is None or g.is_empty:
                continue
            rings = ([r for poly in place.rings_of(g) for r in poly] if g.geom_type.endswith("Polygon")
                     else [np.asarray(x.coords) for x in data_in.parts(g) if hasattr(x, "coords")])
            out = []
            for r in rings:
                r = np.asarray(r, float)[:, :2]
                lat, lon = (np.atleast_1d(v) for v in loc.ll(r[:, 0], r[:, 1]))
                out.append(np.round(np.column_stack([lat, lon]), 7).tolist())
                points += len(r)
            tags = {k: v for k, v in row.items() if k != "g" and v is not None and not isinstance(v, (bytes, np.ndarray))}
            things.append(dict(type=kind, tags=tags, geometry=out))
    raw = json.dumps(things, separators=(",", ":"), default=str).encode()
    return dict(half=half, things=len(things), points=points, json_bytes=len(raw), gzip_bytes=len(gzip.compress(raw, 6)))


if __name__ == "__main__":
    for h in sys.argv[3:]:
        print(json.dumps(size(sys.argv[1], sys.argv[2], float(h))))
