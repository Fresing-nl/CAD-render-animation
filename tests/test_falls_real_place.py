"""Task 0850b in a real place (0863c): the drops' buttons on a stream that came from map data – its own name, 2 m wide, ending
in a lake –, what a click on the wide river (drawn as a lake) says, and nothing left when the place is made again.
An invented place, no network.

    ~/venv/bin/python -m pytest -q tests/test_falls_real_place.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import make_place as MP, maker_falls as MF, maker_terrain as MT, ops_maker_falls as OF  # noqa: E402
from fresing_render.blender import ops_maker_water as OW, ops_panels  # noqa: E402
from fresing_render.core import mapdata, place_store as PS, real_place, terrain as T, water as W  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_test_places as TP  # noqa: E402

SPLIT_FROM = "test_maker_water_step"
SIDE = 600.0
BECK = "Alder Brook"


def small():
    t = T.Terrain.new(SIDE, SIDE, 1.0)
    return real_place.make(mapdata.read(ROOT / "tests" / "data" / "place" / "river.json"), TP.LAT, TP.LON, SIDE, step=1.0,
                           ground=TP.ground("river", *t.grid(t.whole())))


def put(approved=None):
    MP.make_now(bpy.context.scene, small, PS.Square.of(TP.LAT, TP.LON, SIDE), credit=["© somebody"], approved=approved)


@pytest.fixture(scope="module", autouse=True)
def place():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    put()
    yield
    MP.cancel()
    fresing_render.unregister()


def along(share):
    r = MT.current(bpy.context.scene).stamp(BECK)
    P = r._P()
    L = W._arc(P)
    return [float(np.interp(share * L[-1], L, P[:, k])) for k in (0, 1)]


def tool(px_per_m):
    cls, op = OF.FRESING_OT_fall_drop, SimpleNamespace(_made=0, _end_asked=False, _beside=OF.BESIDE)
    for n in ("click", "near"):
        setattr(op, n, getattr(cls, n).__get__(op))
    op.pixels = lambda a, b: float(np.hypot(a[0] - b[0], a[1] - b[1])) * px_per_m
    return op


def test_the_drops_in_a_real_places_stream(monkeypatch):
    sc = bpy.context.scene
    steps = []
    monkeypatch.setattr(ops_panels, "undo_step", lambda m: steps.append(m))
    r = MT.current(sc).stamp(BECK)
    assert isinstance(r, W.River) and r.into                              # it ends in the wide river, which is a "lake"

    # the whole place in the view: 2 pixels a metre. A click 4 m beside the stream still means it, close by it does not
    x, y = along(0.35)
    far, close = tool(2.0), tool(40.0)
    assert far.near((x, y, 0.0)) == 6.0 and close.near((x, y, 0.0)) == OF.BESIDE and tool(0.01).near((x, y, 0.0)) == OF.NEAR_M
    a, b = np.array(along(0.34)), np.array(along(0.36))
    side = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a)) * 5.0
    sc.fresing.maker.fall_height = 1.0
    assert not close.click(sc, x + side[0], y + side[1]) and "river's water" in OW.SAID["text"] and not OF.places(sc)
    far._beside = far.near((x, y, 0.0))
    assert far.click(sc, x + side[0], y + side[1]), OW.SAID
    assert steps == ["Make a drop"] and [round(p.fall.height, 2) for p in OF.places(sc)] == [1.0]
    OF.set_kind(sc, OF.places(sc)[0], "WEIR")
    assert OF.name(sc, OF.places(sc)[0]) == f"drop 1 of {BECK}"

    # a high one below it: the stream ends in the lake, so its water stands up and drowns half of the weir – and it says so
    sc.fresing.maker.fall_height = 2.0
    assert far.click(sc, *along(0.6))
    low, high = OF.places(sc)
    assert high.fall.height == pytest.approx(2.0, abs=0.01) and 0.3 < low.fall.height < 0.9
    assert f"drop 1 of {BECK} is {OF.show(low.fall.height)} now, not {OF.show(1.0)}" in OW.SAID["text"], OW.SAID
    OF.set_kind(sc, high, "WATERFALL")
    obs = MF.objects(sc)
    assert [p.choice.kind for p in OF.places(sc)] == ["weir", "waterfall"]
    assert all(len(obs[(p.choice.id, "water")].data.polygons) for p in OF.places(sc))


def test_the_wide_river_says_why_it_takes_no_drop():
    sc = bpy.context.scene
    lake = next(b for b in OW.bodies(sc) if isinstance(b, W.Lake))
    n = len(OF.places(sc))
    assert not tool(40.0).click(sc, *lake.seed)
    assert OW.SAID["bad"] and "has one level all over: a drop needs a river" in OW.SAID["text"] and len(OF.places(sc)) == n


def test_made_again_the_place_has_no_fall_left():
    """(That it says so first is task 1015a's.)"""
    sc = bpy.context.scene
    assert MF.objects(sc)
    with pytest.raises(MP.PlaceRefused, match="Make the place"):
        put()
    assert MF.objects(sc) and MP.changes(sc)
    put(approved=MP._stamp(sc))
    assert not MF.choices(sc) and not MF.objects(sc) and not OF.places(sc)
