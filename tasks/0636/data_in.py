"""Study 0636 prototype: the fetched map data as shapes in the scene's metres (x east, y north, centre = origin).

Reads what ``fetch_proto.py`` kept in the cache (Overture GeoParquet) with pyarrow + shapely. **In the app this file
is a small JSON reader for Overpass answers** (nodes / ways / relations → lines and rings); shapely and pyarrow are
prototype conveniences, not app dependencies.
"""

from __future__ import annotations

import os

import numpy as np

import geo

KINDS = ("building", "building_part", "segment", "water", "land_use", "land", "infrastructure")


def _flag(v, name: str) -> bool:
    """Overture's road_flags: a list of {values: [...], between: [a, b] | None}. True when ``name`` covers most of it."""
    if v is None:
        return False
    share = 0.0
    for rule in v:
        if name in list(rule["values"]):
            b = rule.get("between")
            share += 1.0 if b is None else float(b[1] - b[0])
    return share > 0.5


def _first(v, key="value"):
    if v is None or len(v) == 0:
        return None
    return v[0].get(key)


def load(place: str, cache: str, loc: geo.Local, half: float, kinds=KINDS) -> dict:
    """{kind: list of dicts with 'g' (a shapely shape in local metres, clipped to the square) + its fields}."""
    import pyarrow.parquet as pq
    import shapely

    box = shapely.box(-half, -half, half, half)
    out = {}
    for kind in kinds:
        t = pq.read_table(os.path.join(cache, f"{place}_{kind}.parquet")).to_pandas()
        g = shapely.from_wkb(t["geometry"].values)
        g = shapely.transform(g, lambda c: np.column_stack(loc.xy(c[:, 1], c[:, 0])))
        hit = shapely.intersects(g, box)
        rows = []
        for i in np.nonzero(hit)[0]:
            r = t.iloc[i]
            gi = g[i]
            if kind in ("building", "building_part"):
                c = shapely.centroid(gi)
                if not box.contains(c):
                    continue                              # a building stays whole: in or out by its centre
            else:
                gi = shapely.intersection(gi, box)
                if shapely.is_empty(gi):
                    continue
            d = dict(g=gi, id=r["id"])
            for k in ("subtype", "class", "subclass", "height", "num_floors", "roof_shape", "roof_height",
                      "roof_direction", "min_height", "has_parts", "is_underground", "building_id", "is_salt",
                      "surface"):
                if k in t.columns:
                    v = r[k]
                    d[k] = None if (v is None or (isinstance(v, float) and np.isnan(v))) else v
            if kind == "segment":
                d["bridge"] = _flag(r["road_flags"], "is_bridge")
                d["tunnel"] = _flag(r["road_flags"], "is_tunnel") or _flag(r["road_flags"], "is_indoor")
                d["surface"] = _first(r["road_surface"])
                d["width"] = _first(r["width_rules"])
            if kind == "building":
                s = r["sources"]
                d["source"] = s[0]["dataset"] if s is not None and len(s) else None
            rows.append(d)
        out[kind] = rows
    return out


def parts(g):
    """The simple shapes of a (multi) shape."""
    import shapely
    return list(shapely.get_parts(g))
