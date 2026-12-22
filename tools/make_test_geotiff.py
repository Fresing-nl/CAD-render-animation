"""Makes ``tests/data/geotiff/`` (task 0802): small GeoTIFFs with invented heights, written by rasterio / GDAL – the
program most map offices use –, and ``expected.npz`` = what rasterio itself reads back from them. The app has no such
library: run this by hand in a venv of its own (``pip install rasterio numpy``), never in the tests::

    python tools/make_test_geotiff.py tests/data/geotiff

No map data: the heights are sines, the places are round numbers.
"""

from __future__ import annotations

import os
import sys

import numpy as np

AHN_NONE = 3.4028234663852886e+38
W, H = 90, 70


def ground(w=W, h=H):
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    return np.round((40 + 25 * np.sin(x / 11.0) + 18 * np.cos(y / 9.0) + x * 0.25) * 8) / 8


def main(out: str) -> None:
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.shutil import copy
    from rasterio.transform import Affine

    os.makedirs(out, exist_ok=True)
    expected = {}
    degrees = dict(crs="EPSG:4326", transform=Affine(0.0005, 0, 9.0, 0, -0.0003, 54.0))
    dutch = dict(crs="EPSG:28992", transform=Affine(0.5, 0, 100000.0, 0, -0.5, 400000.0))
    z = ground()
    holes = z.copy()
    holes[20:33, 40:60] = np.nan
    ahn = np.where(np.isnan(holes), AHN_NONE, holes).astype("f4")
    kinds = (np.digitize(z, [20, 40, 60, 80]) * 10).astype("u1")
    tiles = dict(tiled=True, blockxsize=32, blockysize=16)
    plain = dict(tiled=False, blockysize=7)
    jobs = {
        "float_deflate_p3": (z.astype("f4"), dict(compress="deflate", predictor=3, **tiles, **degrees)),
        "float_deflate_p2": (z.astype("f4"), dict(compress="deflate", predictor=2, **tiles, **degrees)),
        "float_lzw_p3_nodata": (ahn, dict(compress="lzw", predictor=3, nodata=AHN_NONE, **tiles, **dutch)),
        "float_lzw_strips": (z.astype("f4"), dict(compress="lzw", **plain, **degrees)),
        "double_lzw_p3": (z.astype("f8"), dict(compress="lzw", predictor=3, **tiles, **degrees)),
        "float_plain_strips": (ahn, dict(nodata=AHN_NONE, **plain, **dutch)),
        "float_plain_big_endian": (z.astype("f4"), dict(ENDIANNESS="BIG", **tiles, **degrees)),
        "float_deflate_p3_big_endian": (z.astype("f4"), dict(ENDIANNESS="BIG", compress="deflate", predictor=3,
                                                              **tiles, **degrees)),
        "int16_deflate_p2_bigtiff": (np.round(z).astype("i2"), dict(compress="deflate", predictor=2, BIGTIFF="YES",
                                                                     nodata=-32768, **tiles, **degrees)),
        "int16_lzw_p2_big_endian": (np.round(z).astype("i2"), dict(compress="lzw", predictor=2, ENDIANNESS="BIG",
                                                                    **plain, **degrees)),
        "int32_deflate_p2": (np.round(z * 70).astype("i4"), dict(compress="deflate", predictor=2, **tiles, **degrees)),
        "uint16_packbits": (np.round(z + 60).astype("u2"), dict(compress="packbits", **plain, **degrees)),
        "kinds_deflate": (kinds, dict(compress="deflate", nodata=0, **tiles, **degrees)),
        "kinds_lzw_p2": (kinds, dict(compress="lzw", predictor=2, nodata=0, **tiles, **degrees)),
        "kinds_packbits": (kinds, dict(compress="packbits", nodata=0, **plain, **degrees)),
    }
    noise = np.random.default_rng(1).normal(0, 30, (64, 64)).astype("f4")   # fills LZW's table, more than once
    jobs["noise_lzw"] = (noise, dict(compress="lzw", tiled=True, blockxsize=64, blockysize=64, **degrees))
    jobs["flat_lzw"] = (np.full((128, 96), 12.5, "f4"), dict(compress="lzw", tiled=True, blockxsize=96,
                                                              blockysize=128, **degrees))
    for name, (a, kw) in jobs.items():
        path = os.path.join(out, name + ".tif")
        with rasterio.open(path, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype,
                           **kw) as ds:
            ds.write(a, 1)
        with rasterio.open(path) as ds:
            expected[name] = ds.read(1)
    # cloud files as the map offices publish them: smaller copies inside
    for name, src, how in (("cog_float", "float_lzw_p3_nodata", "average"), ("cog_kinds", "kinds_deflate", "nearest")):
        path = os.path.join(out, name + ".tif")
        copy(os.path.join(out, src + ".tif"), path, driver="COG", compress="deflate", predictor="yes", blocksize=32,
             overview_resampling=how, overview_count=2)
        with rasterio.open(path) as ds:
            expected[name] = ds.read(1)
            n = len(ds.overviews(1))
        for k in range(n):
            with rasterio.open(path, overview_level=k) as ds:
                expected[f"{name}_{k + 1}"] = ds.read(1)
    # a place given for the middle of the first point (Copernicus does), and heights in centimetres
    path = os.path.join(out, "point_scaled.tif")
    with rasterio.open(path, "w", driver="GTiff", width=W, height=H, count=1, dtype="int16", nodata=-999,
                       compress="deflate", **degrees) as ds:
        a = np.round(z * 100).astype("i2")
        a[:5, :5] = -999
        ds.write(a, 1)
        ds.update_tags(AREA_OR_POINT="Point")
        ds.scales, ds.offsets = (0.01,), (5.0,)
    with rasterio.open(path) as ds:
        expected["point_scaled"] = ds.read(1)
        expected["point_scaled_at"] = np.array([ds.transform.c, ds.transform.f])
    # refused: feet, turned, a mask, three layers, another way of packing
    bad = dict(width=W, height=H, dtype="float32", driver="GTiff")
    with rasterio.open(os.path.join(out, "bad_feet.tif"), "w", count=1, **bad, **degrees) as ds:
        ds.write(z.astype("f4"), 1)
        ds.units = ("ft",)
    turned = dict(crs="EPSG:4326", transform=Affine(0.0005, 0.0001, 9.0, 0.0001, -0.0003, 54.0))
    with rasterio.open(os.path.join(out, "bad_turned.tif"), "w", count=1, compress="deflate", **bad, **turned) as ds:
        ds.write(z.astype("f4"), 1)
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True):
        with rasterio.open(os.path.join(out, "bad_mask.tif"), "w", count=1, compress="deflate", **bad, **degrees) as ds:
            ds.write(z.astype("f4"), 1)
            ds.write_mask(z > 40)
    with rasterio.open(os.path.join(out, "bad_layers.tif"), "w", count=3, compress="deflate", **bad, **degrees) as ds:
        ds.write(np.stack([z.astype("f4")] * 3))
    with rasterio.open(os.path.join(out, "bad_zstd.tif"), "w", count=1, compress="zstd", **bad, **degrees) as ds:
        ds.write(z.astype("f4"), 1)
    with rasterio.open(os.path.join(out, "bad_noplace.tif"), "w", count=1, compress="deflate", **bad) as ds:
        ds.write(z.astype("f4"), 1)
    np.savez_compressed(os.path.join(out, "expected.npz"), **expected)


if __name__ == "__main__":
    main(sys.argv[1])
