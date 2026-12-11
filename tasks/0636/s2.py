"""Study 0636 prototype: a free photo from above – Sentinel-2 (10 m per pixel), from the public archive on AWS
(``sentinel-cogs``, cloud-optimised GeoTIFF: only the window asked for is read).

Credit when shown: "Contains modified Copernicus Sentinel data <year>". ``photo(place, cache)`` picks the scene with the
least cloud in the months asked for and gives its true-colour picture over the place's square, north up, in the
scene's metres. Prototype only (rasterio); the app would read the same files' windows with plain HTTP range requests.
"""

from __future__ import annotations

import json
import os
import re
import sys

import numpy as np

import fetch_proto as fp
import geo

BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
TILES = {"quay": "32/U/NE", "estate": "30/U/WE", "lake": "30/U/VF"}          # the 100 km squares of the three places


def scenes(tile: str, year: int, month: int) -> list:
    xml = fp._get(f"{BUCKET}?list-type=2&prefix=sentinel-s2-l2a-cogs/{tile}/{year}/{month}/&delimiter=/").decode()
    return [p for p in re.findall(r"<Prefix>([^<]+)</Prefix>", xml) if p.endswith("_L2A/")]


def best(tile: str, months) -> tuple:
    out = []
    for year, month in months:
        for p in scenes(tile, year, month):
            name = p.rstrip("/").split("/")[-1]
            try:
                item = json.loads(fp._get(f"{BUCKET}{p}{name}.json"))
            except Exception:  # noqa: BLE001
                continue
            pr = item["properties"]
            out.append((pr.get("eo:cloud_cover", 100.0) + pr.get("s2:nodata_pixel_percentage", 0.0), p, pr.get("datetime")))
    return sorted(out)


def photo(key: str, cache: str, half: float = 5000.0, step: float = 10.0, months=((2025, 6), (2025, 5), (2025, 7))):
    import rasterio
    from pyproj import Transformer
    out = os.path.join(cache, f"s2_{key}_{int(half)}.npz")
    if os.path.exists(out):
        d = np.load(out, allow_pickle=True)
        return d["rgb"], str(d["scene"]), str(d["when"])
    pl = fp.PLACES[key]
    loc = geo.Local(pl["lat"], pl["lon"])
    n = int(round(2 * half / step))
    xs = -half + (np.arange(n) + 0.5) * step
    X, Y = np.meshgrid(xs, xs[::-1])                                   # row 0 = north
    lat, lon = loc.ll(X, Y)
    for score, p, when in best(TILES[key], months)[:3]:
        with rasterio.Env(GDAL_HTTP_PROXY=fp.PROXY or "", CURL_CA_BUNDLE=fp.CA or "",
                          GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
            with rasterio.open("/vsicurl/" + BUCKET + p + "TCI.tif") as src:
                ex, ny = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True).transform(lon, lat)
                rows, cols = rasterio.transform.rowcol(src.transform, ex.ravel(), ny.ravel())
                rows, cols = np.asarray(rows), np.asarray(cols)
                r0, r1, c0, c1 = max(rows.min(), 0), min(rows.max() + 1, src.height), max(cols.min(), 0), min(cols.max() + 1, src.width)
                if r1 <= r0 or c1 <= c0:
                    continue
                a = src.read(window=((r0, r1), (c0, c1)))
        rgb = a[:, np.clip(rows - r0, 0, a.shape[1] - 1), np.clip(cols - c0, 0, a.shape[2] - 1)].reshape(3, n, n)
        rgb = np.moveaxis(rgb, 0, 2)
        if (rgb.sum(2) == 0).mean() > 0.05:
            continue                                                    # the scene's edge: no picture here
        np.savez_compressed(out, rgb=rgb, scene=p, when=when or "")
        return rgb, p, when
    raise RuntimeError("no scene")


if __name__ == "__main__":
    from PIL import Image
    key, cache, half = sys.argv[1], sys.argv[2], float(sys.argv[3])
    rgb, scene, when = photo(key, cache, half)
    Image.fromarray(rgb).save(sys.argv[4])
    print(key, scene, when, rgb.shape, "cloud-ish (very bright) share", round(float((rgb.min(2) > 215).mean()), 3))
