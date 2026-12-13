"""Study 0636 prototype: ALL network code of the study, in one place.

What it calls (10 Dec 2026, from a Claude Code web session whose network allows only these hosts):

- ``overturemaps-us-west-2.s3.amazonaws.com`` – Overture Maps release 2026-11-18.0 (GeoParquet): buildings, roads,
  water, land use, land cover, piers / quays / bridges. It is OpenStreetMap's data repackaged (ODbL), plus other open
  sets. **The app would not use this** (reading it needs the 40 MB ``pyarrow`` library): the app asks OpenStreetMap's
  Overpass API for the same things as JSON. This session could not reach OpenStreetMap's own servers, so the
  prototype reads Overture instead.
- ``copernicus-dem-30m.s3.amazonaws.com`` – Copernicus DEM GLO-30, one GeoTIFF per 1 x 1 degree.
- ``s3.amazonaws.com/elevation-tiles-prod`` – the Mapzen / Tilezen terrain tiles ("terrarium" PNGs, zoom 0 … 15).
- ``esa-worldcover.s3.eu-central-1.amazonaws.com`` – ESA WorldCover 10 m land cover 2021 (GeoTIFF windows).

Nothing but the area's corners (as tile numbers / byte ranges / a box filter) goes out. Raw data is kept OUTSIDE the
repository (``--cache``); the repository gets numbers and pictures with their credits only.

Run with a Python that has pyarrow, rasterio, numpy:  python fetch_proto.py <place> --km 10 --cache <dir>
"""

from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import geo  # noqa: E402

RELEASE = "2026-11-18.0"
BUCKET = "overturemaps-us-west-2"
PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
CA = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE") or os.environ.get("CURL_CA_BUNDLE")

# three public, well-known places, none connected to the owner
PLACES = {
    "quay": dict(title="Port quay – Hamburg, Burchardkai container terminal (Germany)", lat=53.5373, lon=9.9180),
    "estate": dict(title="Industrial estate – Trafford Park, Manchester (England)", lat=53.4668, lon=-2.3190),
    "lake": dict(title="Country road with water – Borrowdale road at Derwentwater (England)", lat=54.5668, lon=-3.1335),
}

OVERTURE = {
    "building": ("buildings", "building", ["id", "geometry", "subtype", "class", "height", "num_floors",
                                            "roof_shape", "roof_height", "roof_direction", "roof_orientation",
                                            "min_height", "facade_material", "roof_material", "has_parts",
                                            "is_underground", "sources"]),
    "building_part": ("buildings", "building_part", ["id", "geometry", "building_id", "height", "min_height",
                                                      "num_floors", "roof_shape", "roof_height"]),
    "segment": ("transportation", "segment", ["id", "geometry", "subtype", "class", "subclass", "road_surface",
                                               "road_flags", "width_rules", "level_rules", "names"]),
    "water": ("base", "water", ["id", "geometry", "subtype", "class", "is_salt", "is_intermittent", "names"]),
    "land_use": ("base", "land_use", ["id", "geometry", "subtype", "class", "surface", "names"]),
    "land": ("base", "land", ["id", "geometry", "subtype", "class", "surface", "names", "elevation"]),
    "land_cover": ("base", "land_cover", ["id", "geometry", "subtype", "cartography"]),
    "infrastructure": ("base", "infrastructure", ["id", "geometry", "subtype", "class", "height", "surface",
                                                    "names"]),
    "bathymetry": ("base", "bathymetry", ["id", "geometry", "depth", "cartography"]),
}


def s3fs():
    from pyarrow import fs
    kw = dict(anonymous=True, region="us-west-2")
    if PROXY:
        kw["proxy_options"] = PROXY
    if CA:
        kw["tls_ca_file_path"] = CA
    return fs.S3FileSystem(**kw)


def overture(kind: str, box, out: str) -> dict:
    """One Overture type inside ``box`` = (west, south, east, north) → a small Parquet file. Returns counts + bytes."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.parquet as pq

    theme, typ, cols = OVERTURE[kind]
    t0 = time.time()
    d = ds.dataset(f"{BUCKET}/release/{RELEASE}/theme={theme}/type={typ}/", filesystem=s3fs(), format="parquet")
    w, s, e, n = box
    f = ((pc.field("bbox", "xmin") < e) & (pc.field("bbox", "xmax") > w)
         & (pc.field("bbox", "ymin") < n) & (pc.field("bbox", "ymax") > s))
    cols = [c for c in cols if c in d.schema.names]
    tab = d.to_table(filter=f, columns=cols)
    pq.write_table(tab, out, compression="zstd")
    return dict(kind=kind, rows=tab.num_rows, seconds=round(time.time() - t0, 1), bytes=os.path.getsize(out),
                files=len(d.files))


def _get(url: str, tries: int = 4) -> bytes:
    import urllib.request
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as ex:  # noqa: BLE001
            last = ex
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"{url}: {last}")


def copdem_tile(lat: int, lon: int, cache: str) -> str | None:
    """The GLO-30 tile whose south-west corner is (lat, lon). None over open sea (no tile)."""
    ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
    name = f"Copernicus_DSM_COG_10_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"
    path = os.path.join(cache, name + ".tif")
    if not os.path.exists(path):
        try:
            data = _get(f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif")
        except RuntimeError:
            return None
        with open(path, "wb") as fh:
            fh.write(data)
    return path


def copdem(box, cache: str):
    """Heights (m above EGM2008) on the DEM's own grid over ``box``: (lats, lons, z, bytes downloaded)."""
    import rasterio
    from rasterio.windows import from_bounds
    w, s, e, n = box
    pieces, size = [], 0
    for lat in range(math.floor(s), math.floor(n) + 1):
        for lon in range(math.floor(w), math.floor(e) + 1):
            p = copdem_tile(lat, lon, cache)
            if p is None:
                continue
            size += os.path.getsize(p)
            with rasterio.open(p) as src:
                win = from_bounds(max(w, lon), max(s, lat), min(e, lon + 1), min(n, lat + 1), src.transform)
                win = win.round_offsets().round_lengths()
                z = src.read(1, window=win)
                tr = src.window_transform(win)
                lons = tr.c + tr.a * (np.arange(z.shape[1]) + 0.5)
                lats = tr.f + tr.e * (np.arange(z.shape[0]) + 0.5)
                pieces.append((lats, lons, z))
    return pieces, size


def terrarium(box, zoom: int, cache: str):
    """The terrain tiles over ``box`` at ``zoom`` as one array: (z, (x0, y0, zoom), bytes, tiles)."""
    from PIL import Image
    w, s, e, n = box
    x0, y1 = geo.tile_of(s, w, zoom)
    x1, y0 = geo.tile_of(n, e, zoom)
    rows, size, count = [], 0, 0
    for ty in range(y0, y1 + 1):
        row = []
        for tx in range(x0, x1 + 1):
            p = os.path.join(cache, f"terrarium_{zoom}_{tx}_{ty}.png")
            if not os.path.exists(p):
                with open(p, "wb") as fh:
                    fh.write(_get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{tx}/{ty}.png"))
            size += os.path.getsize(p)
            count += 1
            a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64)
            row.append(a[..., 0] * 256.0 + a[..., 1] + a[..., 2] / 256.0 - 32768.0)
        rows.append(np.hstack(row))
    return np.vstack(rows), (x0, y0, zoom), size, count


def worldcover(box, cache: str):
    """ESA WorldCover 2021 v200 classes over ``box`` (10 m): (lats, lons, classes, bytes read ~)."""
    import rasterio
    from rasterio.windows import from_bounds
    w, s, e, n = box
    lat0, lon0 = math.floor(s / 3) * 3, math.floor(w / 3) * 3
    ns, ew = ("N" if lat0 >= 0 else "S"), ("E" if lon0 >= 0 else "W")
    name = f"ESA_WorldCover_10m_2021_v200_{ns}{abs(lat0):02d}{ew}{abs(lon0):03d}_Map.tif"
    url = f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{name}"
    out = os.path.join(cache, f"worldcover_{w:.4f}_{s:.4f}_{e:.4f}_{n:.4f}.npz")
    if os.path.exists(out):
        d = np.load(out)
        return d["lats"], d["lons"], d["c"], int(d["bytes"])
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY or "", CURL_CA_BUNDLE=CA or "", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        with rasterio.open("/vsicurl/" + url) as src:
            win = from_bounds(w, s, e, n, src.transform).round_offsets().round_lengths()
            c = src.read(1, window=win)
            tr = src.window_transform(win)
            lons = tr.c + tr.a * (np.arange(c.shape[1]) + 0.5)
            lats = tr.f + tr.e * (np.arange(c.shape[0]) + 0.5)
    np.savez_compressed(out, lats=lats, lons=lons, c=c, bytes=os.path.getsize(out) if os.path.exists(out) else 0)
    return lats, lons, c, os.path.getsize(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("place", choices=sorted(PLACES))
    ap.add_argument("--km", type=float, default=10.0, help="side of the square fetched, km")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    pl = PLACES[a.place]
    os.makedirs(a.cache, exist_ok=True)
    box = geo.box_around(pl["lat"], pl["lon"], a.km * 1000.0, a.km * 1000.0)
    log = dict(place=a.place, box=box, km=a.km, overture=[])
    kinds = a.only.split(",") if a.only else list(OVERTURE)
    for kind in kinds:
        out = os.path.join(a.cache, f"{a.place}_{kind}.parquet")
        r = overture(kind, box, out)
        print(r, flush=True)
        log["overture"].append(r)
    with open(os.path.join(a.cache, f"{a.place}_fetch.json"), "w") as fh:
        json.dump(log, fh, indent=1)


if __name__ == "__main__":
    main()
