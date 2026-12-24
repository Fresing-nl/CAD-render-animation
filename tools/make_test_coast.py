"""An invented piece of coast as two height sheets (task 0873b): the land with a point every 0.5 m, the sea bed with one
every 20 m, both in the Dutch grid (EPSG 28992) – and a street map that goes with them. Everything in them is made up; the
place lies in the open North Sea, where there is no land. Never a real place's data in the repository.

The sheets as files, written by rasterio / GDAL – the program most map offices use – in a venv of its own (``pip install
rasterio numpy``), by hand, never in the tests::

    <that venv>/bin/python tools/make_test_coast.py            # writes tests/data/place/coast_nl_land.tif, _bed.tif

The tests and the hand-over note use the functions: ``truth(X, Y)`` = the ground as it "really" is (m above NAP, in the
grid's metres), ``land(X, Y)`` = what the land sheet says of it (nan: water, houses, a gap), ``bed()`` = the sea bed's
sheet, ``sheets(area, to_file)`` = both on an area's points as ``place_nl.join`` wants them, ``street_map()`` = the map.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "tests" / "data" / "place"
X0, Y0 = 60000.0, 500000.0              # the middle, in the Dutch grid: open sea
LAT, LON = 52.4794706632, 3.9887755090  # the same place
NONE_LAND, NONE_BED = 3.4028234663852886e+38, -9999.0
BED_STEP = 20.0
HARBOUR = (170.0, 430.0, -260.0, 20.0)  # x from, to, y from, to round the middle: a quay with a basin in it
BASIN = (230.0, 370.0, -260.0, -60.0)
QUAY = 3.6                              # m NAP


def shore(x):
    """How far north of the middle the waterline lies at ``x`` (m round the middle)."""
    return -60 * np.sin(x / 170) - 25 * np.sin(x / 61 + 1)


def _in(x, y, r):
    return (x > r[0]) & (x < r[1]) & (y > r[2]) & (y < r[3])


def truth(X, Y, years: float = 0.0):
    """The ground, m above NAP. ``years`` later the bars have moved and the beach is a little lower."""
    x, y = np.asarray(X, float) - X0, np.asarray(Y, float) - Y0
    s = y - shore(x)                                       # metres inland of the waterline
    z = np.where(s > 0, np.minimum(s / 38.0, 4.2), s / 75.0)
    z = z + 9 * np.exp(-((s - 190) / 42) ** 2) * (1 + 0.3 * np.sin(x / 37))                  # the dunes
    z = z - 5.0 / (1 + np.exp(-(s - 260) / 9))                                               # a polder under NAP behind them
    m = 6.0 * years
    z = z + 1.2 * np.exp(-((s + 190 + m) / 34) ** 2) - 0.8 * np.exp(-((s + 115 + m) / 30) ** 2)                 # two bars
    z = z + 1.0 * np.exp(-((s + 330 + m) / 44) ** 2) - 0.12 * years * np.exp(-(s / 60) ** 2)
    z = np.where(_in(x, y, HARBOUR), QUAY, z)
    return np.where(_in(x, y, BASIN), -7.0, z)


def wet(X, Y):
    """Where the land sheet has nothing: the plane flew at low tide and saw water."""
    x, y = np.asarray(X, float) - X0, np.asarray(Y, float) - Y0
    pond = (x + 210) ** 2 + ((y - 330) / 0.6) ** 2 < 34 ** 2
    return (truth(X, Y) < -0.55 + 0.12 * np.sin(x / 9) * np.sin(y / 7)) & (y < shore(x) + 40) | pond | _in(x, y, BASIN)


HOUSES = ((-60.0, 262.0, 14.0, 10.0), (-20.0, 268.0, 11.0, 9.0), (30.0, 275.0, 20.0, 12.0), (260.0, -20.0, 40.0, 18.0))


def land(X, Y):
    x, y = np.asarray(X, float) - X0, np.asarray(Y, float) - Y0
    z = np.where(wet(X, Y), np.nan, truth(X, Y))
    for a, b, w, d in HOUSES:
        z = np.where((abs(x - a) < w / 2) & (abs(y - b) < d / 2), np.nan, z)
    return z


def _bed_points(X, Y):
    z = truth(X, Y, years=3.0) + 0.15
    x, y = X - X0, Y - Y0
    quay = _in(x, y, HARBOUR) & ~_in(x, y, BASIN)
    return np.where((z > -1.2) | quay | (y > shore(x) + 60), np.nan, z)


def bed(X, Y):
    """The coarse sheet at (X, Y), straight lines between its points, as ``geotiff.Heights`` reads it."""
    u, v = np.asarray(X, float) / BED_STEP - 0.5, np.asarray(Y, float) / BED_STEP - 0.5
    i, j = np.floor(u), np.floor(v)
    total, weight = np.zeros(u.shape), np.zeros(u.shape)
    for di in (0, 1):
        for dj in (0, 1):
            z = _bed_points((i + di + 0.5) * BED_STEP, (j + dj + 0.5) * BED_STEP)
            w = abs(1 - di - (u - i)) * abs(1 - dj - (v - j)) * np.isfinite(z)
            total += np.where(w > 0, z, 0.0) * w
            weight += w
    return np.where(weight >= 0.5, total / np.maximum(weight, 1e-9), np.nan)


def sheets(area, to_file):
    """(land, sea bed) on the points of ``area``, nan where a sheet has nothing."""
    x, y = np.meshgrid(area.x0 + np.arange(area.nx) * area.step, area.y0 + np.arange(area.ny) * area.step)
    X, Y = to_file(x, y)
    return land(X, Y), bed(X, Y)


def street_map(lat: float = LAT, lon: float = LON) -> dict:
    """A made-up street map for the same place: a coast road, a beach, dunes, a harbour, a pond, houses."""
    if str(ROOT / "tools") not in sys.path:
        sys.path.insert(0, str(ROOT / "tools"))
    import make_test_places as made
    m = made._new(73)
    xs = np.arange(-620.0, 621.0, 20.0)
    line = [(float(x), float(shore(x))) for x in xs]
    west, east = [p for p in line if p[0] < HARBOUR[0]], [p for p in line if p[0] > HARBOUR[1]]
    a, b, c, d = HARBOUR
    e, f, _g, h = BASIN
    m.way(west + [(a, c), (e, c), (e, h), (f, h), (f, c), (b, c)] + east, natural="coastline")
    m.area(west + [(x, y + 90) for x, y in west][::-1], natural="beach", surface="sand")
    m.area([(x, y + 95) for x, y in west] + [(x, y + 235) for x, y in west][::-1], natural="dune")
    m.area([(a + 2, c + 2), (e - 2, c + 2), (e - 2, h + 2), (f + 2, h + 2), (f + 2, c + 2), (b - 2, c + 2), (b - 2, d - 2),
            (a + 2, d - 2)], landuse="harbour")
    m.street([(-600, 300), (-300, 290), (-60, 285), (120, 295), (300, 300), (600, 320)], "secondary", name="Dyke Road")
    m.street([(300, 300), (300, 120), (300, -10)], "tertiary", name="Harbour Lane")
    m.area(made.ring(-210, 330, 34, 20, 0.6), natural="water", water="pond")
    for x, y, w, dd in HOUSES:
        m.put(m.box(x, y, w, dd), building="yes")
    return m.data(lat, lon)


def main() -> None:
    import rasterio
    from rasterio.transform import Affine
    side = 520
    x = X0 - 40 + (np.arange(side) + 0.5) * 0.5            # 260 x 260 m: beach, quay, basin, water
    y = Y0 + 60 - (np.arange(side) + 0.5) * 0.5
    z = land(*np.meshgrid(x, y))
    z = np.where(np.isfinite(z), np.round(z * 32) / 32, NONE_LAND).astype("f4")
    common = dict(driver="GTiff", count=1, dtype="float32", crs="EPSG:28992", tiled=True, compress="deflate", predictor=3)
    with rasterio.open(FOLDER / "coast_nl_land.tif", "w", width=side, height=side, nodata=NONE_LAND, blockxsize=256,
                       blockysize=256, transform=Affine(0.5, 0, X0 - 40, 0, -0.5, Y0 + 60), **common) as f:
        f.write(z, 1)
        f.build_overviews([2, 4])
    n = 100
    x = X0 - 1000 + (np.arange(n) + 0.5) * BED_STEP
    y = Y0 + 1000 - (np.arange(n) + 0.5) * BED_STEP
    z = _bed_points(*np.meshgrid(x, y))
    z = np.where(np.isfinite(z), np.round(z * 100) / 100, NONE_BED).astype("f4")
    with rasterio.open(FOLDER / "coast_nl_bed.tif", "w", width=n, height=n, nodata=NONE_BED, blockxsize=64, blockysize=64,
                       transform=Affine(BED_STEP, 0, X0 - 1000, 0, -BED_STEP, Y0 + 1000), **common) as f:
        f.write(z, 1)


if __name__ == "__main__":
    main()
