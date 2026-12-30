"""Task 0873b: the Dutch coast without Blender (core/place_nl.py) – the grid, one ground from a fine land sheet and a coarse
sea bed, the tides, the place made on it.

Every sheet in here is made up (tools/make_test_coast.py; the place lies in the open sea). No network."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import make_test_coast as C  # noqa: E402
import steady  # noqa: E402
from fresing_render.core import geotiff as G  # noqa: E402
from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import place_nl as N  # noqa: E402

DATA = ROOT / "tests" / "data" / "place"
_kept: dict = {}


def pair(width=1000.0, step=1.0):
    if (width, step) not in _kept:
        p = N.plan(C.LAT, C.LON, width, step=step)
        _kept[width, step] = (p, *C.sheets(p.area, p.to_file))
    return _kept[width, step]


def joined(**kw):
    p, land, bed = pair()
    return N.join(p.area, land, bed, grid=p.to_file, **kw)


def real(p):
    a = p.area
    x, y = np.meshgrid(a.x0 + np.arange(a.nx) * a.step, a.y0 + np.arange(a.ny) * a.step)
    X, Y = p.to_file(x, y)
    return C.truth(X, Y), X - C.X0, Y - C.Y0


def street_map():
    return M.read(json.dumps(C.street_map()).encode())


def test_no_network_and_no_blender_in_it():
    names = set()
    for node in ast.walk(ast.parse((ROOT / "fresing_render/core/place_nl.py").read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level:
            names.add(node.module.split(".")[0])
    assert names <= {"__future__", "math", "dataclasses", "functools", "json", "os", "numpy"}


# ------------------------------------------------------------------------------------------------------------- the grid

# The published control points of the official transformation RDNAPTRANS (ETRS89 lat, lon -> RD x, y)
CONTROL = [
    ("Texel", 53.160753042, 4.824761912, 117380.1200, 575040.3400),
    ("Noord-Groningen", 53.419482050, 6.776726674, 247380.5600, 604580.7800),
    ("Amersfoort", 52.155172897, 5.387203657, 155000.0000, 463000.0000),
    ("Zeeuws-Vlaanderen", 51.368607152, 3.397588595, 16460.9100, 377380.2300),
    ("Zuid-Limburg", 50.792584916, 5.773795548, 182260.4500, 311480.6700),
    ("Maasvlakte", 51.947393898, 4.072887101, 64640.8900, 440700.0101),
]


@pytest.mark.parametrize("name,lat,lon,x,y", CONTROL, ids=[c[0] for c in CONTROL])
def test_the_grid_meets_the_published_points_within_25_cm(name, lat, lon, x, y):
    a, b = N.to_rd(lat, lon)
    assert np.hypot(a - x, b - y) < 0.25, (a - x, b - y)
    back = N.from_rd(x, y)
    assert abs(back[0] - lat) * 111000 < 0.25 and abs(back[1] - lon) * 69000 < 0.25


def test_the_grid_there_and_back_is_one_millimetre():
    x, y = np.meshgrid(np.arange(-5000.0, 290000, 20000), np.arange(300000.0, 640000, 20000))
    a, b = N.to_rd(*N.from_rd(x, y))
    assert np.hypot(a - x, b - y).max() < 0.001


# ----------------------------------------------------------------------------------------------------------- one ground

def test_no_step_where_the_two_sheets_meet():
    p, land, _bed = pair()
    c = joined()
    t, x, y = real(p)
    assert np.isfinite(c.z).all()
    wall = C._in(x, y, tuple(v + d for v, d in zip(C.HARBOUR, (-6, 6, -6, 6))))
    for ax in (0, 1):
        step = np.abs(np.diff(c.z, axis=ax))
        own = np.abs(np.diff(t, axis=ax))
        cut = [slice(None)] * 2
        cut[ax] = slice(1, None)
        w2 = wall[tuple(cut)]
        cut[ax] = slice(None, -1)
        border = (np.diff(c.kind.astype(int), axis=ax) != 0) & ~(wall[tuple(cut)] | w2)
        assert border.sum() > 500
        assert (step - own)[border].max() < 0.1            # (the ground's own slope there is up to 0.2 m a metre)
    known = np.isfinite(land)
    assert np.array_equal(c.kind == N.LAND, known)
    assert np.abs(c.z - land)[known].max() < 1e-5          # what was measured on land is never moved


def test_the_strip_follows_the_slope_and_is_marked():
    p, _land, _bed = pair()
    c = joined()
    t, _x, _y = real(p)
    strip = c.kind == N.FILLED
    assert 0.02 < strip.mean() < 0.08
    assert np.abs(c.z - t)[strip].mean() < 0.3             # (the bed is three years older)
    assert f"{100 * c.share(N.FILLED, N.HOLE):.0f} % had no height in either: filled in" in c.words()
    assert any(f[2] == "filled" for f in c.facts)
    full = N.join(p.area, t, None)
    assert "Every point has a height" in full.words() and full.notes == ["There is no measured sea bed in this square."]


def test_the_quay_stays_upright():
    p, _land, _bed = pair()
    c = joined()
    _t, x, y = real(p)
    on = C._in(x, y, tuple(v + d for v, d in zip(C.HARBOUR, (2, -2, 2, -2)))) & ~C._in(
        x, y, tuple(v + d for v, d in zip(C.BASIN, (-2, 2, -2, 2))))
    assert np.abs(c.z - C.QUAY)[on].max() < 0.01
    foot = C._in(x, y, (C.BASIN[0] + 3, C.BASIN[1] - 3, C.BASIN[2] + 30, C.BASIN[3] - 3))
    assert c.z[foot].max() < -5.0


def test_the_sea_is_where_the_sea_bed_is_and_not_in_the_polder():
    p, _land, _bed = pair()
    _t, x, y = real(p)
    for water in ("low", "mean", "high"):
        c = joined(water=water)
        assert not c.sea[y > C.shore(x) + 60].any()        # the polder and its pond lie under NAP
        assert (c.z[(y > C.shore(x) + 300)] < c.level).any()
        assert c.sea[y < C.shore(x) - 60][~C._in(x, y, (160, 440, -270, 30))[y < C.shore(x) - 60]].mean() > 0.97
        assert (c.z[c.sea] < c.level).all()
    wide = [joined(water=w).sea.sum() for w in ("low", "mean", "high")]
    assert wide[0] < wide[1] < wide[2]


def test_the_water_level_is_typed_or_from_the_table_and_says_so():
    t = N.tide_at(*[float(v) for v in N.from_rd(78000, 457400)])
    assert (t.place, t.mean, t.low, t.high) == ("Scheveningen", 0.02, -0.69, 1.07)
    assert len(N.TIDES) == 33 and all(t.low < t.mean < t.high for t in N.TIDES)
    said = lambda c: next(f for f in c.facts if f[0] == "water level")                               # noqa: E731
    f = said(joined(water="low", tide=t))
    assert f[1] == "-0.69 m NAP" and f[2] == "table" and "average low tide at Scheveningen" in f[3] and "not today's" in f[3]
    f = said(joined(water=-1.25))
    assert f[1] == "-1.25 m NAP" and f[2] == "typed"
    for bad in ("spring", 40, None, float("nan")):
        with pytest.raises(N.CoastError):
            joined(water=bad)


def test_added_detail_only_when_asked_and_said():
    plain, more = joined(), joined(detail=0.3)
    assert not any("detail" in f[1] for f in plain.facts)
    f = next(f for f in more.facts if "added detail" in f[1])
    assert f[2] == "guess" and "nobody measured" in f[3]
    d = np.abs(more.z - plain.z)
    assert 0.05 < d.max() <= 0.301 and d[plain.kind == N.LAND].max() == 0


def test_land_heights_that_saw_the_water_are_not_ground():
    p, land, bed = pair()
    _t, x, y = real(p)
    patch = C._in(x, y, (-300, -200, -420, -350))
    c = N.join(p.area, np.where(patch, 0.1, land), bed)
    assert c.z[patch].max() < -2.0 and c.sea[patch].all()
    assert any("saw the water" in n for n in c.notes)


def test_numbers_that_cannot_be_heights_in_metres_are_refused():
    p, land, bed = pair()
    with pytest.raises(N.CoastError, match="centimetres"):
        N.join(p.area, land, bed * 100)
    with pytest.raises(N.CoastError, match="count downwards"):
        N.join(p.area, np.where(np.isnan(land), bed, land), -bed)
    with pytest.raises(N.CoastError, match="no heights here"):
        N.join(p.area, None, np.full(p.area.shape, np.nan))
    with pytest.raises(N.CoastError, match="another square"):
        N.join(p.area, land[:-1], bed)
    for wrong in ("heights", {"z": 1}):
        with pytest.raises(N.CoastError, match="not numbers"):
            N.join(p.area, wrong, bed)
    for spacing in (float("nan"), None, 0):
        with pytest.raises(N.CoastError, match="distance"):
            N.join(p.area, land, bed, bed_spacing=spacing)
    with pytest.raises(N.CoastError, match="three heights"):
        N.join(p.area, land, bed, tide=N.Tide("nowhere", float("nan"), -1.0, 1.0, "typed"))


# ------------------------------------------------------------------------------------------------------------ the plan

def test_what_it_fetches_is_said_before_anything_is_asked_for():
    p = N.plan(C.LAT, C.LON)
    assert p.words().startswith("To fetch: at most 4.4 MB of land heights and ") and "102 MB" in p.words()
    x0, y0, x1, y1 = p.rect
    X, Y = p.to_file(*p.area.border())
    assert x0 <= X.min() and X.max() <= x1 and y0 <= Y.min() and Y.max() <= y1
    assert p.bed_mb < 0.5                                  # (0.13 to 0.17 MB on three real squares)
    (a,) = p.land_addresses()
    assert a.startswith("https://service.pdok.nl/") and "&coverage=dtm_05m&" in a and "&width=1050&height=1050&" in a
    q = N.plan(C.LAT, C.LON, 2000, step=0.5)
    assert len(q.boxes) == 9 and all((b[2] - b[0]) / q.land_step <= N.WCS_MOST for b in q.boxes)
    assert sum((b[2] - b[0]) * (b[3] - b[1]) for b in q.boxes) == (q.rect[2] - q.rect[0]) * (q.rect[3] - q.rect[1])
    with pytest.raises(N.CoastError, match="not in the Netherlands"):
        N.plan(44.0, -30.0)
    with pytest.raises(N.CoastError, match="million points"):
        N.plan(C.LAT, C.LON, 3000, step=0.5)


def test_the_sheets_as_files_give_the_same_ground():
    """The pair written by rasterio in the Dutch grid, read as the app reads what it fetched."""
    x, y = C.X0 + 95, C.Y0 - 70
    p = N.plan(*[float(v) for v in N.from_rd(x, y)], 240.0)
    got = []
    for name, ask in (("land", p.land), ("bed", p.bed)):
        file = DATA / f"coast_nl_{name}.tif"
        h = G.Heights(p.area)
        h.add(G.read_file(file, ask(file.stat().st_size)))
        got.append(h)
    c = N.join(p.area, *got)
    d = N.join(p.area, *C.sheets(p.area, p.to_file))
    _t, x, _y = real(p)
    same = (c.kind == d.kind) & (x < 160)
    assert same.sum() > 0.97 * (x < 160).sum()
    assert np.abs(c.z - d.z)[same & (c.kind == N.LAND)].max() < 0.05
    assert np.abs(c.z - d.z)[same].max() < 0.2
    assert set(np.unique(c.kind)) >= {N.LAND, N.BED, N.FILLED}


# ----------------------------------------------------------------------------------------------------------- the place

def test_the_place_keeps_the_measured_bed_and_the_chosen_water():
    p, land, bed = pair()
    pl = N.make(street_map(), p, land, bed, "low", land_date="2020", bed_date="2023")
    c = pl.coast
    h = np.asarray(pl.terrain.h) + pl.zero
    assert np.abs(h - c.z)[c.sea].max() < 0.01             # (0863a's own waters get the depth of their class)
    assert abs(pl.sea + pl.zero - c.level) < 1e-6
    assert pl.counts["roads"] == 2 and pl.counts["buildings"] == len(C.HOUSES)
    assert any(k.startswith("lake") for k in pl.water_areas)                 # the pond behind the dunes, by the map
    for credit in ("OpenStreetMap", "AHN", "Sea bed: Rijkswaterstaat"):
        assert credit in pl.credit
    facts = {f.what: f for f in pl.facts if f.piece == "coast"}
    assert "measured 2020" in facts["land heights"].words and "measured 2023" in facts["sea bed"].words
    assert facts["water level"].source == "table" and "average low tide" in facts["water level"].words
    assert not any(f.piece == "sea" and f.what == "depth" for f in pl.facts)


def test_a_basin_neither_sheet_knows_is_dug_by_the_map():
    """Ports have basins without one sounding: the filled ground there is no reason to keep them dry (as real files are)."""
    p, land, bed = pair()
    _t, x, y = real(p)
    bed = np.where(C._in(x, y, (150, 450, -275, 40)), np.nan, bed)
    pl = N.make(street_map(), p, land, bed)
    h = np.asarray(pl.terrain.h) + pl.zero
    basin = C._in(x, y, (C.BASIN[0] + 12, C.BASIN[1] - 12, C.BASIN[2] + 5, C.BASIN[3] - 12))
    assert not np.isin(pl.coast.kind[basin], (N.LAND, N.BED, N.MOVED)).any()
    assert h[basin].max() < pl.coast.level - 1.0
    said = [f for f in pl.facts if f.what == "depth where nothing was measured"]
    if (~pl.coast.measured & (h < pl.coast.level) & basin).any():
        assert len(said) == 1 and said[0].source == "guess"
    alone = N.make(street_map(), p, land, None)            # no soundings at all: the whole sea is the map's
    assert any(f.what == "depth where nothing was measured" and f.source == "guess" for f in alone.facts)
    quay = C._in(x, y, (C.HARBOUR[0] + 4, C.BASIN[0] - 4, -220, 0))
    assert np.abs(h - C.QUAY)[quay].max() < 0.05


def test_a_map_without_a_coast_line_still_gets_its_sea():
    p, land, bed = pair()
    d = C.street_map()
    d["elements"] = [e for e in d["elements"] if e.get("tags", {}).get("natural") != "coastline"]
    pl = N.make(M.read(json.dumps(d).encode()), p, land, bed)
    assert abs(pl.sea + pl.zero - pl.coast.level) < 1e-6
    assert np.abs(np.asarray(pl.terrain.h) + pl.zero - pl.coast.z)[pl.coast.sea].max() < 0.01


def test_a_square_kilometre_within_ten_seconds():
    p, land, bed = pair()
    m = street_map()
    t, y = steady.best(lambda: N.make(m, p, land, bed), 2)
    assert steady.scaled(t, y) < 10.0                      # (1.4 s on the 4-core web machine)
