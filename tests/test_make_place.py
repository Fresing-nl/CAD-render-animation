"""Task 0863c in Blender: a real place put into the project (blender/make_place.py) and the page's own functions
(blender/ops_real_place.py). Invented places; the fetch is played by files, no network."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import make_place as MP, maker_roads as MR, maker_scatter as MS, maker_site, maker_terrain as MT, maker_water
from fresing_render.blender import maker_workshop as MW, ops_real_place as OP, place_fetch as F, queue, surroundings
from fresing_render.core import mapdata, place_store as P, real_place, terrain as T

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_test_places as TP  # noqa: E402

DATA = ROOT / "tests" / "data" / "place"
CREDIT = ["© OpenStreetMap contributors (openstreetmap.org/copyright)", "Heights of somebody (example.org)"]


@pytest.fixture(autouse=True)
def app(monkeypatch, tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    monkeypatch.setattr(F, "_temp_root", lambda: str(tmp_path / "temp"))
    monkeypatch.setenv(F.ENV, str(tmp_path / "yes.json"))
    for d in (F._PARTS, F._AT, F._LOOKED, F._BEFORE, F._BAD, OP.S):
        d.clear()
    F._JOB[0] = MP._JOB[0] = None
    yield
    MP.cancel()
    fresing_render.unregister()


def scene():
    return bpy.context.scene


def small(name, side):
    t = T.Terrain.new(side, side, 1.0)
    return real_place.make(mapdata.read(DATA / f"{name}.json"), TP.LAT, TP.LON, side, step=1.0,
                           ground=TP.ground(name, *t.grid(t.whole())))


def make(name="village", side=200.0, **more):
    return MP.make_now(scene(), lambda: small(name, side), P.Square.of(TP.LAT, TP.LON, side), credit=CREDIT, **more)


def kinds():
    return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", "scenes")}


def test_a_place_is_the_outdoor_tabs_own_pieces():
    sc = scene()
    got = make()
    t = MT.current(sc)
    assert t.h.shape[0] >= 200 and "buildings" in got["words"] and MP.stands(sc) and MP.changes(sc) == []
    assert len(maker_site.buildings(sc)) == got["counts"]["buildings"] > 10
    assert MR.R.roads(t) and MS.layers(sc) and MP.made(sc)["credit"] == CREDIT
    assert len(bpy.data.scenes) == 1 and not MP._builders()
    # each piece is changed as one made by hand, and that is known
    b = maker_site.buildings(sc)[0]
    maker_site.move(sc, b.id, 3.0, 0.0)
    maker_site.remove(sc, maker_site.buildings(sc)[-1].id)
    assert any("building" in x for x in MP.changes(sc))
    # made again: the old one is gone, nothing is left of it
    n = kinds()
    make()
    assert MP.changes(sc) == [] and abs(kinds()["objects"] - n["objects"]) <= 12 and kinds()["scenes"] == 1


@pytest.mark.parametrize("when", [0.0, 0.2, 0.5, 0.7])
def test_cancel_at_every_stage_leaves_the_project_as_it_was(when):
    sc = scene()
    bpy.ops.mesh.primitive_cube_add()
    before, names = kinds(), {o.name for o in bpy.data.objects}
    j = MP.start(sc, lambda: small("village", 200.0))
    assert MP.busy() and pytest.raises(MP.PlaceRefused, MP.start, sc, None)
    if when:
        j._thread.join()
        while j.running and j.share < MP.WORK + MP.PUT * when:
            MP.step(j)
        assert j.putting and queue.busy_job(sc) == "Making of the place"
    assert MP.cancel() and j.state == "stopped" and not MP.busy() and queue.busy_job(sc) == ""
    j._thread.join(30)
    now = kinds()
    assert {k: now[k] for k in ("objects", "scenes")} == {k: before[k] for k in ("objects", "scenes")}
    assert {o.name for o in bpy.data.objects} == names and MT.collection(sc) is None and not MP.made(sc)
    assert make()["words"]                                    # and it can be made after that


def test_a_fault_is_said_and_changes_nothing():
    before = kinds()

    def bad():
        raise mapdata.MapError("This map is empty")
    with pytest.raises(MP.PlaceRefused, match="This map is empty"):
        MP.make_now(scene(), bad)
    assert kinds() == before


def test_a_fault_at_the_very_end_is_said_and_the_place_stands(monkeypatch):
    """The sea fails after the place went into the project: it is still a whole place, that can be made again."""
    def bad(*_a):
        raise ValueError("no sea")
    monkeypatch.setattr(MP, "set_sea", bad)
    got = make("port", 300.0)
    assert MP.stands(scene()) and "The sea could not be set up (ValueError)" in got["warnings"]
    assert "The sea could not be set up (ValueError)" in MP.made(scene())["notes"]


def test_a_machine_over_the_water_is_put_on_dry_ground():
    from fresing_render.importer import runner  # noqa: F401 – (the import needs it)
    bpy.ops.fresing.import_step(filepath=str(ROOT / "tests" / "data" / "test_crane_a.step"), quality="draft")
    got = make("port", 400.0)
    assert not [w for w in got["warnings"] if "could not" in w]
    root = OP.machines(scene())[0]
    x, y = MP._middle(scene(), [root])
    t = MT.current(scene())
    wet_middle = t.height(0.0, 0.0) < maker_water.sea_level(scene())
    assert wet_middle and t.height(x, y) > maker_water.sea_level(scene()) + 0.3
    assert any("nearest dry ground" in n for n in MP.made(scene())["notes"])


def test_the_sea_stands_at_its_level():
    sc = scene()
    make("coast", 300.0)
    t = MT.current(sc)
    assert sc.fresing.background == "SEA"
    bpy.context.view_layer.update()
    level = surroundings.waterline(sc)
    assert level is not None and float(np.asarray(t.h).min()) < level < float(np.asarray(t.h).max())
    make("village", 200.0)                                    # inland after the coast: no sea stands on the village
    assert sc.fresing.background != "SEA"


# ------------------------------------------------------------------------------------------------------------ whose data

def _wrong_wet(scene):
    """How many tiles are drawn wet otherwise than the water wets them."""
    t = MT.current(scene)
    want = maker_water.wetness(t, maker_water.water(scene), maker_water.shore(scene, t))
    n = 0
    for tid, ob in MT._tile_map(MT.collection(scene)).items():
        w = want[t.tile_window(*tid)]
        v = np.zeros(w.size, np.float32)
        a = ob.data.attributes.get("fr_wet")
        if a is not None:
            a.data.foreach_get("value", v)
        n += int(np.abs(v - w.ravel()).max() > 0.01)
    return n


def test_a_quay_is_dry_also_when_the_project_is_opened_again(tmp_path):
    """The sea lies 6 m under the quay: the ground is wet at the water only (it was wet all over: the wetness was worked out
    before the sea stood at its level – at Make, and at every opening of a project)."""
    make("port", 400.0)
    assert maker_water.sea_level(scene()) < -3 and _wrong_wet(scene()) == 0
    path = str(tmp_path / "port.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert _wrong_wet(scene()) == 0
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    assert maker_water.sea_level(scene()) < -3 and _wrong_wet(scene()) == 0


def test_the_credit_goes_into_every_picture_and_goes_with_the_place(tmp_path):
    sc = scene()
    assert MP.credit(sc) == []
    make()
    assert MP.credit(sc) == CREDIT
    r = sc.render
    r.engine, sc.cycles.samples = "CYCLES", 1
    r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    cam.location = (0, 0, 900)                                 # high above: the picture's corner is empty
    cam.data.clip_end = 5000
    sc.camera = cam
    r.filepath = str(tmp_path / "a.png")
    bpy.ops.render.render(write_still=True)
    assert r.use_stamp and "OpenStreetMap" in r.stamp_note_text and r.stamp_font_size >= 8

    def corner(path):
        im = bpy.data.images.load(path)
        a = np.array(im.pixels[:], np.float32).reshape(360, 640, 4)[-14:, :300, :3]
        bpy.data.images.remove(im)
        return float(a.max() - a.min())
    assert corner(r.filepath) > 0.2                            # letters
    MT.remove(sc)
    MW.remove(sc)
    MS.remove(sc) if hasattr(MS, "remove") else None
    if MP.credit(sc) == []:
        MP.sign(sc)
        assert not r.use_stamp


def test_the_users_own_line_in_a_picture_stays():
    sc = scene()
    make()
    r = sc.render
    r.use_stamp = r.use_stamp_note = True
    r.stamp_note_text = "Concept 12"
    MP.sign(sc)
    MP.sign(sc)
    assert r.stamp_note_text.startswith("Concept 12\n©") and r.stamp_note_text.count("Concept 12") == 1


def test_a_credit_fits_its_picture():
    for w, h in ((640, 360), (1920, 1080), (3840, 2160), (1080, 1920)):
        text, px = MP.note(CREDIT * 2, w, h)
        assert 8 <= px <= 64 and max(len(x) for x in text.split("\n")) * 0.62 * px <= w
    assert MP.note(CREDIT, 1920, 1080, 0.1)[0].startswith("\n")              # under a logo in that corner


def test_the_3d_page_names_the_sources():
    from fresing_render.core import web3d_env as E
    assert E.credit_note("Made with Fresing Render", []) == "Made with Fresing Render"
    n = E.credit_note("Made with Fresing Render", [*CREDIT, "<b>x</b>"])
    assert 'href="https://openstreetmap.org/copyright"' in n and "<summary" in n and "<b>x" not in n
    assert "OpenStreetMap contributors" in n.split("<details")[0]


# ------------------------------------------------------------------------------------------------------------- the page

def test_a_link_is_read_and_an_unsure_one_asks():
    sc = scene()
    mk = sc.fresing.maker
    mk.place_text = "https://www.openstreetmap.org/#map=16/44.0000/-30.0000"
    assert OP.at(sc) == (44.0, -30.0) and OP.square(sc).width == 500.0
    mk.place_text = "44.1, 30.2"
    assert len(OP.state(sc)["choices"]) == 2
    mk.place_text = "somewhere nice"
    assert OP.at(sc) is None and OP.state(sc)["message"]


def test_from_files_to_a_place_with_the_pages_own_functions():
    sc = scene()
    mk = sc.fresing.maker
    mk.place_text = "44.0, -30.0"
    if OP.state(sc)["choices"]:
        OP.set_at(sc, 44.0, -30.0)
    mk.place_width = mk.place_depth = 200.0
    j = OP.from_files(sc, [str(DATA / "village.json")])
    assert j is not None and j.wait(60) == "done", OP.state(sc)["error"]
    F.tick()
    assert OP.fits(sc) and OP.replaces(sc) == []
    k = OP.make(sc)
    assert k is not None, OP.state(sc)["error"]
    k._thread.join()
    while k.running:
        MP.step(k)
    assert k.state == "done" and any("OpenStreetMap" in x for x in MP.made(sc)["credit"])
    maker_site.remove(sc, maker_site.buildings(sc)[0].id)
    assert OP.make(sc) is None and any("building" in x for x in OP.state(sc)["sure"])      # asked first
    mk.place_width = 300.0
    assert not OP.fits(sc)


def test_no_place_is_kept_outside_the_project(tmp_path):
    sc = scene()
    sc.fresing.maker.place_text = "https://www.openstreetmap.org/#map=16/44.0000/-30.0000"
    cfg = Path(bpy.utils.user_resource("CONFIG"))
    for p in cfg.glob("*.json") if cfg.exists() else ():
        assert "44.0" not in p.read_text(encoding="utf-8", errors="ignore")
    assert not (tmp_path / "yes.json").exists() or "44" not in json.dumps((tmp_path / "yes.json").read_text())
