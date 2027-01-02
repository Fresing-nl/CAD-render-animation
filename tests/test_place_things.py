"""Task 1031b: "Street things" and "Land in detail" of a real place – off unless asked for, written into the Outdoor tab's own data or
standing as single objects, counted when changed by hand. Invented places, no network."""

SECS = 175      # until a run has recorded it (task 1022)

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import make_test_places as TP  # noqa: E402
from test_make_place import app, make, scene  # noqa: E402,F401

from fresing_render.blender import make_place as MP, maker_site, maker_scatter as MS, maker_terrain as MT, maker_things as MK, web3d_around  # noqa: E402
from fresing_render.core import mapdata, place_fit as PF, place_things as TH, real_place, terrain as T  # noqa: E402


def worked(name, side=300.0, step=1.0, **more):
    def go():
        t = T.Terrain.new(side, side, step)
        m = mapdata.read(ROOT / f"tests/data/place/{name}.json")
        return real_place.make(m, TP.LAT, TP.LON, side, step=step, ground=TP.ground(name, *t.grid(t.whole())))
    return PF.work_out(go, **more)


def t_paint(t, i, x, y):
    n = np.abs(t.grid(t.whole())[0][0] - x).argmin(), np.abs(t.grid(t.whole())[1][:, 0] - y).argmin()
    return float(t.paint[i][n[1], n[0]])


def test_off_by_default_nothing_of_it_is_there():
    a, b = worked("village"), worked("village", street="OFF", land=False)
    assert not a.things and T.store_text(a.place.terrain) == T.store_text(b.place.terrain)
    assert not [n for n in a.notes if n.startswith(("Put in", "Not drawn"))]


@pytest.mark.parametrize("name", ("village", "port", "farmland"))
def test_the_land_is_written_into_the_grounds_own_data(name):
    was, rd = worked(name, 600.0), worked(name, 600.0, street="USUAL", land=True)
    t = rd.place.terrain
    assert np.allclose(t.paint.sum(0), 1.0, atol=1e-5) and t.paint.min() >= 0.0 and np.isfinite(t.h).all()
    t2 = T.from_store(T.store_text(t))
    assert np.array_equal(t2.h, t.h) and np.array_equal(t2.paint, t.paint) and len(t2.stamps) == len(t.stamps)
    assert np.array_equal(t.paint, was.place.terrain.paint) == (name == "port")          # (no farm or park in the port)
    assert len({th.id for th in rd.things}) == len(rd.things) > 5
    for th in rd.things:
        assert np.isfinite([*th.at, th.turn, *th.lean]).all() and abs(math.dist(th.lean, (0, 0, 0)) - 1) < 1e-6
    said = " ".join(rd.notes)
    assert "Put in: " in said and "lamps" in said and "bins" in said
    assert any(th.shape[:2] == ("street", "bin") for th in rd.things)
    assert not any("bin" in n for n in rd.notes if n.startswith("Not drawn yet:"))


def test_a_farms_ditch_track_fence_and_hedge(monkeypatch):
    rows, build = [], TH.place_land.build
    monkeypatch.setattr(TH.place_land, "build", lambda *a, **k: rows.append(build(*a, **k)) or rows[-1])
    was, rd = worked("farmland", 600.0), worked("farmland", 600.0, land=True)
    a, b = was.place.terrain, rd.place.terrain
    assert 0.2 < float((a.base - b.base).max()) <= 0.5 and float((b.base - a.base).max()) <= 0.0
    new = {s.id for s in b.stamps} - {s.id for s in a.stamps}
    assert len(new) == 17 and all("/fence/" in i for i in new) and all(b.stamp(i)._on() is b for i in new)
    assert new <= set(rd.pieces)                                          # drawn, picked and changed like the map's own fences
    mud = [k.kind for k in b.slots].index("mud")
    track = [p for p in rows[0]["pieces"] if p["role"] == "tramline"]
    more = []
    for p in track:                                                       # a wheel track is barer than the crop 2 m beside it
        (x, y), (c, s) = p["place"][:2], (math.cos(p["turn"]), math.sin(p["turn"]))
        at = [t_paint(b, mud, x + d * -s, y + d * c) for d in (0.0, 2.0)]
        more.append(at[0] - at[1])
    assert len(track) > 20 and np.median(more) > 0.1
    kinds = {th.shape[1] for th in rd.things}
    assert kinds == {"hazel", "pollard_willow"}
    for th in rd.things:
        assert abs(th.at[2] - float(b.height(*th.at[:2]))) < 1e-6 and th.high > 1.0


def test_a_narrow_track_keeps_its_share_of_the_ground():
    t = T.Terrain.new(100, 100, 1.0)
    for turn in (0.0, 0.3, math.pi / 2):
        win, share = TH._strip(t, {"place": [3.3, 2.7, 0.0], "turn": turn, "size": [40.0, 0.4, 0.0]})
        assert 0.8 * 16.0 < share.sum() < 1.25 * 16.0 and share.max() <= 0.4 + 1e-9
    assert TH._strip(t, {"place": [900.0, 0.0, 0.0], "turn": 0.0, "size": [4.0, 4.0, 0.0]}) == (None, None)


def test_no_foot_is_under_the_ground_beside_a_steep_street():
    def go():
        t = T.Terrain.new(300.0, 300.0, 1.0)
        x, y = t.grid(t.whole())
        m = mapdata.read(ROOT / "tests/data/place/village.json")
        return real_place.make(m, TP.LAT, TP.LON, 300.0, step=1.0, ground=60 + 0.10 * y + 14 * np.sin(x / 65) * np.cos(y / 80))
    rd = PF.work_out(go, street="USUAL")
    t = rd.place.terrain
    from test_planners_fit import ribbon_height
    # The coarse terrain faces under the ribbon are hidden (roads.hidden_faces).
    # Read the drawn pavement where it exists and the bare ground elsewhere.
    feet = [th for th in rd.things if th.shape[0] in ("lamp", "sign", "bollard")]
    assert len(feet) > 20
    for th in feet:
        x, y, z = th.at
        rid = next(s.id for s in t.stamps if s.KIND == "road" and th.id.startswith(s.id + "/"))
        support = ribbon_height(rd.ribbons[rid], x, y) if rid in rd.ribbons else None
        if support is None:
            assert -1e-6 <= z - float(t.height(x, y)) < .2
        else:
            assert abs(z - support) <= .010
    lamp = next(th for th in rd.things if th.shape[0] == "lamp")
    x, y = lamp.at[:2]
    t.h += 0.4                                                             # (the bank slides over the pavement)
    assert abs(float(TH._Top(t)(next(s.id for s in t.stamps if s.KIND == "road" and lamp.id.startswith(s.id + "/")), x, y)[0])
               - float(t.height(x, y))) < 1e-6


def test_a_car_stands_on_all_four_wheels_on_a_slope():
    top = lambda rid, x, y: 0.10 * np.asarray(x) - 0.03 * np.asarray(y)
    for turn in (0.0, 1.0, 2.5):
        at, up = TH._wheels(top, {"place": [10.0, 5.0, 0.0], "turn": turn, "size": [4.5, 1.8, 1.5], "road": "r"})
        th = TH.Thing("c", ("car", "suv"), at, turn, up)
        m = MK.matrix(th)
        for u, v in ((1.35, 0.75), (1.35, -0.75), (-1.35, 0.75), (-1.35, -0.75)):
            p = m @ __import__("mathutils").Vector((u, v, 0.0))
            assert abs(p.z - float(top("r", p.x, p.y))) < 1e-4
        ahead = m.to_3x3() @ __import__("mathutils").Vector((1, 0, 0))
        assert abs(math.atan2(ahead.y, ahead.x) - turn) < 0.01


def test_a_place_takes_so_many_loose_things_and_says_the_rest(monkeypatch):
    monkeypatch.setattr(TH, "MOST", 7)
    rd = worked("village", street="MANY")
    assert len(rd.things) == 7 and any("left out: a place takes 7" in n for n in rd.notes)


def test_in_the_project_one_object_each_counted_when_changed_and_gone_with_the_ground(tmp_path):
    sc = scene()
    mk = sc.fresing.maker
    assert mk.place_street == "OFF" and not mk.place_land
    make(side=300.0)
    assert MK.collection(sc) is None and not MP.changes(sc)
    mk.place_street, mk.place_land = "USUAL", True
    make(side=300.0)
    obs = MK.objects(sc)
    ids = {o[MK.TAG] for o in obs}
    kinds = {o.data.name.split()[2] for o in obs}
    assert len(obs) == len(ids) > 60 and {"lamp", "broadleaf", "bollard"} <= kinds
    assert len({o.data for o in obs}) < len(obs) / 2                       # (the same shape is one mesh)
    for o in obs:
        me = o.data
        assert len(me.polygons) and all(me.materials) and not me.validate()
    bins = [o for o in obs if o.data.name.startswith("FR thing bin")]
    assert len(bins) > 1 and len({o.data for o in bins}) == 1
    assert all(MK.garden_looks.COLOUR in o and MK.garden_looks.WEAR in o for o in bins)
    car = next(o for o in obs if MK.PAINT in o)
    assert len(car[MK.PAINT]) == 4
    assert MP.changes(sc) == []
    assert not [o for o in web3d_around.sources(sc)["ground"]["objects"] if MS.SHAPE_KEY in o.data]
    lamp = next(o for o in obs if o.data.name.startswith("FR thing lamp"))
    lamp.location.x += 1.0
    assert MP.changes(sc) == ["1 changed part"]
    lamp.location.x -= 1.0
    assert MP.changes(sc) == []
    path = str(tmp_path / "things.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = scene()
    again = MK.objects(sc)
    assert {o[MK.TAG] for o in again} == ids and all(len(o.data.polygons) for o in again) and MP.changes(sc) == []
    bpy.data.objects.remove(again[0], do_unlink=True)
    assert MP.changes(sc) == ["1 changed part"]
    maker_site.move(sc, maker_site.buildings(sc)[0].id, 2.0, 0.0)           # … also beside a changed building
    assert MP.changes(sc) == ["1 building", "1 changed part"]
    make(side=300.0, approved=MP._stamp(sc))                               # approved replacement restores each object once
    assert {o[MK.TAG] for o in MK.objects(sc)} == ids and MP.changes(sc) == []
    n = len(bpy.data.objects)
    MT.remove(sc)
    assert not [o for o in bpy.data.objects if MK.TAG in o] and len(bpy.data.objects) < n - len(ids)
    assert not [m for m in bpy.data.meshes if m.name.startswith("FR thing")]
    assert not json.loads(sc.get(MP.MADE) or "{}") or not MP.stands(sc)
