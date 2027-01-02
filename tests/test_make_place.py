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
from fresing_render.core import mapdata, place_fit as PF, place_store as P, real_place, terrain as T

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
    return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", "scenes", "materials", "node_groups", "images")}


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
    removed = maker_site.buildings(sc)[-1].id
    maker_site.remove(sc, removed)
    assert any("building" in x for x in MP.changes(sc))
    # made again: the old one is gone, nothing is left of it
    n = kinds()
    with pytest.raises(MP.PlaceRefused, match="Make the place"):
        make()
    assert kinds() == n
    again = make(approved=MP._stamp(sc))
    assert again["counts"]["buildings"] == len(maker_site.buildings(sc)) == got["counts"]["buildings"] - 1
    assert removed not in {b.id for b in maker_site.buildings(sc)}
    assert MP.changes(sc) == [] and abs(kinds()["objects"] - n["objects"]) <= 12 and kinds()["scenes"] == 1


@pytest.mark.parametrize("when", [0.0, 0.2, 0.5, MP.BEFORE_SWITCH])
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
        tmp, = MP._builders()
        key = MT._key(tmp, MT.collection(tmp))
        assert key in MT._CACHE
    assert MP.cancel() and j.state == "stopped" and not MP.busy() and queue.busy_job(sc) == ""
    j._thread.join(30)
    assert j.ready is None
    if when:
        assert key not in MT._CACHE and key not in maker_water._SYNC
    now = kinds()
    assert now == before
    assert {o.name for o in bpy.data.objects} == names and MT.collection(sc) is None and not MP.made(sc)
    assert make()["words"]                                    # and it can be made after that
    assert MP.job().ready is None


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


# ---- what the independent tester found (task 0863c) ----------------------------------------------------------------------

def crane():
    bpy.ops.fresing.import_step(filepath=str(ROOT / "tests" / "data" / "test_crane_a.step"), quality="draft")
    return OP.machines(scene())[0]


def test_every_own_change_is_named_before_a_place_is_made_again():
    sc = scene()
    make()
    ws = MW.get(sc)
    t = MT.current(sc)
    was = MP.made(sc)["stamp"]

    def said(change, back):
        change()
        got = PF.changed(was, MP._stamp(sc))
        back()
        assert PF.changed(was, MP._stamp(sc)) == [], got
        return got
    ly = next(x for x in MS.layers(sc) if x.channel in t.channels)
    keep = t.channels[ly.channel].copy()
    assert said(lambda: t.channels[ly.channel].__iadd__(0.5), lambda: t.channels[ly.channel].__setitem__(..., keep)) == ["the plants"]
    for what, words in PF.ADDED:
        assert said(lambda: getattr(ws, what).append({"id": "x1"}), getattr(ws, what).pop) == [words], what
    slot = t.slots[2]
    assert said(lambda: t.slots.__setitem__(2, T.Slot("snow" if slot.kind != "snow" else "mud", "", "x")),
                lambda: t.slots.__setitem__(2, slot)) == ["the painted ground"]
    old = ws.weather
    assert said(lambda: setattr(ws, "weather", "old"), lambda: setattr(ws, "weather", old)) == ["the age of the buildings"]


def test_a_hidden_machine_is_left_alone_and_the_place_is_whole():
    from fresing_render.blender import build
    sc, root = scene(), crane()
    for p in list(build.iter_parts(sc)):
        p.hide_set(True)
        p.hide_viewport = p.hide_render = True
    before = root.matrix_world.copy()
    got = make()
    assert MP.stands(sc) and MP.credit(sc) == CREDIT and root.matrix_world == before
    assert any("hidden" in n for n in MP.made(sc)["notes"]) and not [w for w in got["warnings"] if "could not" in w]


def test_a_file_that_cannot_be_opened_leaves_nothing_half_made(tmp_path):
    before = kinds()
    j = MP.start(scene(), lambda: small("village", 200.0), P.Square.of(TP.LAT, TP.LON, 200.0))
    j._thread.join()
    while j.running and not (j.putting and j.share > 0.7):
        MP.step(j)
    assert MP._builders()
    with pytest.raises(RuntimeError):
        bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "nothing.blend"))
    assert kinds() == before and not MP._builders() and not MP.busy() and "Make again" in MP.job().error


def test_the_client_view_stops_a_place_being_made(monkeypatch):
    before = kinds()
    j = MP.start(scene(), lambda: small("village", 200.0), P.Square.of(TP.LAT, TP.LON, 200.0))
    j._thread.join()
    while j.running and not (j.putting and j.share > 0.6):
        MP.step(j)
    monkeypatch.setattr(MW, "locked", lambda _s: True)
    MP.step(j)
    assert j.state == "stopped" and "Client view" in j.error and kinds() == before


def test_a_redo_brings_the_fetched_map_back(monkeypatch):
    sc = scene()
    st = OP.state(sc)
    st.update(kept=None, looked=True)
    monkeypatch.setattr(OP.F, "said", lambda _s: {"square": P.Square.of(TP.LAT, TP.LON, 200.0)})
    OP._on_undo()
    assert st["looked"] is False


def test_the_users_own_stamp_comes_back_whole():
    sc = scene()
    r = sc.render
    r.use_stamp, r.use_stamp_note, r.stamp_note_text, r.stamp_font_size, r.use_stamp_date = True, True, "Concept 12", 21, True
    make()
    MP.sign(sc)
    assert r.stamp_note_text.strip().startswith("Concept 12\n") and "OpenStreetMap" in r.stamp_note_text
    MT.remove(sc)
    MS_coll = MS.collection(sc)
    if MS_coll is not None:
        MP._drop_collections([MS_coll])
    MW.remove(sc)
    MP.sign(sc)
    assert (r.use_stamp, r.use_stamp_note, r.stamp_note_text, r.stamp_font_size, r.use_stamp_date) == (True, True, "Concept 12", 21, True)


def no_place(sc):
    MT.remove(sc)
    if MS.collection(sc) is not None:
        MP._drop_collections([MS.collection(sc)])
    if MW.has_workshop(sc):
        MW.remove(sc)
    MP.sign(sc)


@pytest.mark.parametrize("typed", ["only their line", "in the whole text", "all replaced"])
def test_a_stamp_changed_since_counts(typed):
    """Task 0976h: signed with "Concept 12", then changed to "Concept 13" – 12 came back, in the picture and afterwards."""
    sc = scene()
    r = sc.render
    r.use_stamp, r.use_stamp_note, r.stamp_note_text = True, True, "Concept 12"
    make()
    MP.sign(sc)
    r.stamp_note_text = {"only their line": "Concept 13\n" + r.stamp_note_text.split("\n", 1)[1],
                         "in the whole text": r.stamp_note_text.replace("12", "13"), "all replaced": "Concept 13"}[typed]
    r.stamp_foreground = (1.0, 0.0, 0.0, 1.0)
    for _ in range(2):
        MP.sign(sc)
        assert r.stamp_note_text.startswith("Concept 13\n©") and "12" not in r.stamp_note_text
        assert r.stamp_note_text.count("OpenStreetMap") == 1
    no_place(sc)
    assert (r.use_stamp, r.stamp_note_text, tuple(r.stamp_foreground)) == (True, "Concept 13", (1.0, 0.0, 0.0, 1.0))


def test_a_stamp_first_typed_or_taken_out_under_the_credit():
    sc = scene()
    r = sc.render
    assert not r.use_stamp
    make()
    MP.sign(sc)
    r.stamp_note_text = "Offer A – a long line that has to go round the corner of a small picture, twice even\n" + r.stamp_note_text
    r.resolution_x, r.resolution_y = 320, 180
    MP.sign(sc)
    MP.sign(sc)
    assert r.stamp_note_text.startswith("Offer A") and r.stamp_note_text.replace("\n", " ").count("twice even") == 1
    lines = [ln for ln in r.stamp_note_text.split("\n") if "©" in ln]
    r.stamp_note_text = r.stamp_note_text[r.stamp_note_text.index(lines[0]):]            # their line taken out again
    MP.sign(sc)
    assert "Offer" not in r.stamp_note_text and "OpenStreetMap" in r.stamp_note_text
    r.stamp_note_text = ""                                                              # the credit itself cannot be left out
    r.use_stamp = False
    MP.sign(sc)
    assert "OpenStreetMap" in r.stamp_note_text and r.use_stamp
    no_place(sc)
    assert r.stamp_note_text == "" and not r.use_stamp and MP.SIGNED not in sc


def test_a_place_over_a_beach():
    """0873a's beach goes with everything of it when a place is made over it, and a beach over a place is no place."""
    from fresing_render.blender import maker_coast
    sc = scene()
    make("port", 300.0)
    no_place(sc)
    crane()
    maker_coast.set_up_test(sc)
    assert not MP.stands(sc) and MP.credit(sc) == []
    beach = maker_coast._collection(sc).name
    make("port", 300.0)
    assert MP.stands(sc) and maker_coast.current(sc) is None and beach not in bpy.data.collections


def test_an_own_terrain_afterwards_is_no_place():
    sc = scene()
    make()
    MT.remove(sc)
    MP._drop_collections([MS.collection(sc)])
    MW.remove(sc)
    MT.make(sc, 60.0, 60.0, 1.0)
    assert not MP.stands(sc) and MP.credit(sc) == [] and MP.own_things(sc) == ["the terrain"]


def test_the_background_the_user_had_comes_back():
    sc = scene()
    s = sc.fresing
    s.background = "SEA"
    make()
    assert s.background == "SKY"
    MT.remove(sc)
    assert s.background == "SEA"
    s.background = "SKY"
    make("port", 300.0)
    assert s.background == "SEA"
    MT.remove(sc)
    assert s.background == "SKY"


def test_a_built_animation_that_goes_is_said(monkeypatch):
    from fresing_render.blender import place
    sc = scene()
    crane()
    monkeypatch.setattr(place, "_take_build_off", lambda _s: True)
    make()
    assert MP.BUILD_OFF in MP.made(sc)["notes"]


def test_a_square_out_at_sea_is_sea():
    side = 300.0
    t = T.Terrain.new(side, side, 1.0)
    empty = mapdata.read(b'{"version": 0.6, "elements": []}')
    got = MP.make_now(scene(), lambda: real_place.make(empty, 54.5, 3.0, side, step=1.0, ground=np.zeros(t.h.shape),
                                                       cover=np.full(t.h.shape, 80)), P.Square.of(54.5, 3.0, side))
    assert scene().fresing.background == "SEA" and any("open water" in n for n in got["notes"])
    assert float(MT.current(scene()).h.max()) < maker_water.sea_level(scene()) - 1.0


def test_dense_grass_instances_stay_off_the_walk_drive_and_footway():
    """1020j: measure actual Geometry Nodes instances, including the last row of paving beyond the road paint."""
    from test_maker_scatter import _camera, _instances

    m = TP.Map(1020)
    m.street([(-65, 0), (65, 0)], "residential", sidewalk="both")
    m.street([(-4, 6), (-4, 36)], "service", service="driveway")
    m.street([(4, 6), (4, 36)], "footway")
    data = mapdata.read(json.dumps(m.data()).encode())
    pl = real_place.make(data, TP.LAT, TP.LON, 120, step=1.0, ground=np.zeros(T.Terrain.new(120, 120, 1.0).shape))
    sc = scene()
    MP.make_now(sc, lambda: pl, P.Square.of(TP.LAT, TP.LON, 120), country="NL", region="")
    _camera(sc, (0, -6, 5), (72, 0, 0))
    x, y = np.array([(x, y) for _, x, y, _ in _instances(sc)["grass"]]).T
    assert not (abs(y) < MR.R.roads(pl.terrain)[0].edge).any()
    along = (y > 6) & (y < 36)
    assert not (along & (abs(x + 4) < 1.5)).any()
    assert not (along & (abs(x - 4) < 0.9)).any()
    assert (along & (abs(x) < 1) & (y < 20)).sum() > 500


def test_tracks_drawn_before_a_real_place_are_laid_in_its_ground():
    from fresing_render.blender import maker_rails, rails
    from fresing_render.core import rail_draw

    sc = scene()
    assert MT.current(sc) is None
    ids = maker_rails.draw(sc, [(-70, 0), (70, 0)], rail_draw.Want("main"))
    make()
    assert MT.current(sc).stamp("rails") is not None
    assert rails.collection(sc).name in MT.collection(sc).children
    assert [track.id for track in rails.net(sc).tracks] == list(ids)
    assert not maker_rails.into_ground(sc) and MP.changes(sc) == []


def test_place_page_does_not_read_all_shapes_on_every_redraw(monkeypatch):
    sc = scene()
    coll = bpy.data.collections.new("ground")
    sc.collection.children.link(coll)
    coll[MT.COLL_TAG] = sc.name
    coll[MP.PART] = 1
    sc[MP.MADE] = json.dumps({"words": "test", "stamp": {"rooms": {"one": 1}}})
    loads = json.loads
    seen = []

    def read(raw, *args, **kwargs):
        if raw == sc[MP.MADE]:
            seen.append(True)
        return loads(raw, *args, **kwargs)

    monkeypatch.setattr(json, "loads", read)
    for _ in range(10):
        assert MP.stands(sc)
    assert len(seen) <= 1
    old = sc[MP.MADE]
    sc[MP.MADE] = '{}'
    assert not MP.stands(sc)
    sc[MP.MADE] = old
    assert MP.stands(sc)
    sc[MP.MADE] = '{"notes":1}'
    assert MP.stands(sc) and not MP.summary(sc)["notes"]


def test_recovery_copy_keeps_the_place_and_full_tiles(tmp_path, monkeypatch):
    from fresing_render.blender import backups
    make()
    sc = scene()
    ground = MT.current(sc).h.copy()
    terrain = MT.collection(sc)
    shapes = {ob.name: len(ob.data.vertices) for ob in sc.objects if ob.type == "MESH"}
    assert shapes and MP.stands(sc)
    monkeypatch.setattr(backups, "_free", lambda _: 0)
    assert not backups._full_place(str(tmp_path))
    monkeypatch.setattr(backups, "_free", lambda _: backups._UNKNOWN_SPACE)
    assert not backups._full_place(str(tmp_path))
    monkeypatch.setattr(backups, "_free", lambda _: 128 * 1024**3)
    monkeypatch.setattr(queue, "_app_memory_mb", lambda: (1024., 2048.))
    assert backups._full_place(str(tmp_path))
    visits = []

    def spy(*_):
        visits.append((backups.keeping_place(), MT.STORE in terrain, all(MT._full(ob) for ob in MT.tiles(sc))))

    bpy.app.handlers.save_pre.append(spy)
    try:
        path = backups.write_copy(str(tmp_path / "recovery.blend"))
    finally:
        bpy.app.handlers.save_pre.remove(spy)
    assert visits == [(True, False, True)]
    assert not backups.keeping_place() and not backups.saving()
    assert MP.stands(sc) and not MP.changes(sc)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert MP.stands(scene()) and not MP.changes(scene())
    assert np.array_equal(MT.current(scene()).h, ground)
    assert {ob.name: len(ob.data.vertices) for ob in scene().objects if ob.type == "MESH"} == shapes
