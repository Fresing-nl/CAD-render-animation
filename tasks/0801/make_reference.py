"""Task 0801: writes tests/data/place/geo_reference.json and sun_reference.json from pyproj and pvlib.

Run by hand in a Python of its own (never the app's or the tests'): pip install pyproj pvlib, then
python tasks/0801/make_reference.py. The tests read only the two tables.
"""
import json
import math
import random
import warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pvlib
import pyproj

warnings.simplefilter("ignore")
OUT = Path(__file__).resolve().parents[2] / "tests" / "data" / "place"
CENTRES = ((0.0, 10.0), (52.0, 4.5), (70.0, 25.0), (-35.0, -58.0), (10.0, 179.97), (-45.0, -179.98), (89.95, 30.0),
           (90.0, 0.0), (-90.0, 45.0))


def geo_rows():
    rng, rows = random.Random(801), []
    for lat0, lon0 in CENTRES:
        p = pyproj.Proj(f"+proj=tmerc +lat_0={lat0} +lon_0={lon0} +k=1 +x_0=0 +y_0=0 +ellps=WGS84")
        for k in range(12):
            r, a = 60_000.0 * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
            if k == 0:
                r = 1.0                                        # one metre from the centre
            x, y = r * math.cos(a), r * math.sin(a)
            lon, lat = p(x, y, inverse=True)
            f = p.get_factors(lon, lat)
            rows.append([lat0, lon0, x, y, lat, lon, float(f.meridian_convergence), float(f.meridional_scale)])
    return rows


def spa(when, lat, lon, height):
    r = pvlib.solarposition.get_solarposition(pd.DatetimeIndex([when]), lat, lon, altitude=height, method="nrel_numpy",
                                              temperature=12.0, delta_t=None).iloc[0]
    return [round(float(r[k]), 6) for k in ("azimuth", "elevation", "apparent_elevation")]


def sun_rows():
    rng, rows = random.Random(802), []
    t0 = datetime(1950, 1, 1, tzinfo=timezone.utc)
    span = (datetime(2100, 12, 31, tzinfo=timezone.utc) - t0).total_seconds()
    cases = [(t0 + timedelta(seconds=int(rng.uniform(0, span))), math.degrees(math.asin(rng.uniform(-1, 1))),
              rng.uniform(-180, 180), rng.choice((0.0, 0.0, 250.0, 1800.0))) for _ in range(120)]
    u = timezone.utc
    cases += [(datetime(2028, 2, 29, 12, 0, tzinfo=u), 52.0, 4.5, 0.0),                    # leap day, both ends
              (datetime(2028, 2, 28, 23, 59, 59, tzinfo=u), 52.0, -170.0, 0.0),
              (datetime(2028, 3, 1, 0, 0, tzinfo=u), 52.0, 170.0, 0.0),
              (datetime(2100, 2, 28, 12, 0, tzinfo=u), 52.0, 4.5, 0.0),                    # 2100 has no leap day
              (datetime(2100, 3, 1, 12, 0, tzinfo=u), 52.0, 4.5, 0.0),
              (datetime(2026, 6, 21, 12, 0, tzinfo=u), 90.0, 0.0, 0.0),                    # the poles
              (datetime(2026, 12, 21, 12, 0, tzinfo=u), 90.0, 0.0, 0.0),
              (datetime(2026, 12, 21, 12, 0, tzinfo=u), -90.0, 0.0, 0.0),
              (datetime(2026, 12, 21, 2, 0, tzinfo=u), -33.8568, 151.2153, 0.0),           # Sydney, midsummer noon
              (datetime(2026, 6, 21, 2, 0, tzinfo=u), -33.8568, 151.2153, 0.0),
              (datetime(2026, 3, 20, 0, 0, tzinfo=u), 10.0, 180.0, 0.0),                   # the date line, both names
              (datetime(2026, 3, 20, 0, 0, tzinfo=u), 10.0, -180.0, 0.0)]
    return [[w.strftime("%Y-%m-%dT%H:%M:%S"), lat, lon, h, *spa(w, lat, lon, h)] for w, lat, lon, h in cases]


def dump(name, about, columns, rows):
    body = ",\n".join("  " + json.dumps(r) for r in rows)
    (OUT / name).write_text(f'{{"about": {json.dumps(about)},\n "columns": {json.dumps(columns)},\n "rows": [\n{body}\n]}}\n',
                            encoding="utf-8")


dump("geo_reference.json", f"pyproj {pyproj.__version__}, transverse Mercator on WGS 84 (tasks/0801/make_reference.py)",
     ["lat0", "lon0", "x_m", "y_m", "lat", "lon", "convergence_deg", "scale"], geo_rows())
dump("sun_reference.json", f"NREL SPA of pvlib {pvlib.__version__}, UTC, 12 degC (tasks/0801/make_reference.py)",
     ["utc", "lat", "lon", "height_m", "azimuth", "elevation", "apparent_elevation"], sun_rows())
