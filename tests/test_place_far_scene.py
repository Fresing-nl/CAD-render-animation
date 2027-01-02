"""Task 0863d in Blender: the far land put down behind a real place (blender/place_far.py), its edge followed, taken away, fetched
later for a place that stands. Everything is invented; no network."""

import os
import socket

import bpy
import far_world as W
import numpy as np
import place_server as SV
import pytest

import fresing_render
from fresing_render.blender import make_place as MP, maker_terrain as MT, ops_maker_terrain as OT, ops_real_place as OP
from fresing_render.blender import place_far as PL, place_fetch as F, surroundings
from fresing_render.core import place_far as L, place_store as P, terrain as T

SIDE = 200.0


@pytest.fixture(autouse=True)
def app(monkeypatch, tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    monkeypatch.setattr(F, "_temp_root", lambda: str(tmp_path / "temp"))
    monkeypatch.setenv(F.ENV, str(tmp_path / "yes.json"))
    real = socket.socket.connect

    def connect(self, to):
        assert to[0] == "127.0.0.1", f"a test went to the network: {to}"
        return real(self, to)
    monkeypatch.setattr(socket.socket, "connect", connect)
    for d in (F._PARTS, F._AT, F._LOOKED, F._BEFORE, F._BAD, OP.S):
        d.clear()
    F._JOB[0] = MP._JOB[0] = PL._JOB[0] = None
    yield
    PL.cancel()
    MP.cancel()
    fresing_render.unregister()


def scene():
    return bpy.context.scene


def make(far=True, side=SIDE):
    return OP.set_up_test(scene(), side, far)


def co(ob):
    a = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def kinds():
    return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", "materials", "images")}


def edge_fits(sc):
    """The far land's edge row lies on the terrain's own edge points."""
    b = PL.border(sc)
    z = co(PL.objects(sc)["land"])[:len(b.z)]
    return np.array_equal(z[:, :2], b.xy.astype(np.float32)) and np.abs(z[:, 2] - b.z).max() < 1e-4


def test_it_stands_with_the_place_and_nobody_can_pick_it():
    sc = scene()
    make()
    obs = PL.objects(sc)
    assert set(obs) == {"land", "woods", "trees", "houses"} and edge_fits(sc) and MP.stands(sc) and MP.changes(sc) == []
    assert PL.about(sc)["triangles"] <= L.TRIANGLES == 150_000
    for ob in obs.values():
        assert ob.hide_select and not ob.visible_shadow and "fr_env" not in ob and "fr_kind" not in ob
        assert not ob.data.validate(verbose=False)
    assert max(p.dimensions.x for p in obs.values()) > 1.9 * L.REACH
    from fresing_render.blender import build
    assert not set(obs.values()) & set(build.iter_parts(sc))
    assert surroundings._own_ground(sc)
    sc.camera = cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    surroundings.fix_clip(sc)
    assert cam.data.clip_end >= 2 * L.REACH


def test_its_edge_follows_the_ground():
    sc = scene()
    make()
    t, land = MT.current(sc), PL.objects(sc)["land"]
    was = co(land)
    b = t.base
    b[:40, 30:80] += 4.0                                       # raised by hand at the lower edge
    t.refresh_all()
    MT.update(sc)
    now = co(land)
    assert edge_fits(sc) and not np.array_equal(now, was)
    moved = np.abs(now[:, 2] - was[:, 2]) > 0.02
    assert moved.any() and np.hypot(*now[moved][:, :2].T).max() < 2_000.0
    key = PL.about(sc)["key"]
    assert PL.refresh(sc) is False and PL.about(sc)["key"] == key


def test_a_stroke_moves_it_once_at_its_end(monkeypatch):
    from fresing_render.blender import maker_water
    sc = scene()
    make()
    monkeypatch.setattr(maker_water, "_stroking", lambda: True)
    t = MT.current(sc)
    t.base[:20] += 2.0
    t.refresh_all()
    MT.update(sc)
    assert not edge_fits(sc)
    monkeypatch.setattr(maker_water, "_stroking", lambda: False)
    for fn in OT.STROKE_END:
        fn(sc)
    assert edge_fits(sc)


def test_it_goes_with_the_tick_with_the_place_and_leaves_nothing():
    sc = scene()
    make(far=False)
    plain, ground = kinds(), surroundings._own_ground(sc)
    assert not PL.stands(sc) and PL.credit(sc) == [] and PL.reach(sc) == 0.0
    make()
    make()                                                     # (a new one takes the old one's place)
    assert kinds()["objects"] == plain["objects"] + 4 or not ground
    assert sum(o.get(PL.TAG) is not None for o in bpy.data.objects) == 4
    sc.fresing.maker.place_far = False
    assert not PL.stands(sc) and kinds()["images"] == plain["images"] and kinds()["collections"] == plain["collections"] + 1  # (its empty one: place_far._drop)
    sc.fresing.maker.place_far = True
    assert not PL.stands(sc)                                   # (the button makes it, not the tick)
    make()
    MT.remove(sc)
    assert not any(o.get(PL.TAG) is not None for o in bpy.data.objects) and not any(m.get(PL.MAT) for m in bpy.data.materials)
    assert not any(c.get(PL.TAG) is not None or c.get(PL.EMPTY) is not None for c in bpy.data.collections)


def test_a_project_opens_with_it_and_its_edge_still_follows(tmp_path):
    make()
    path = str(tmp_path / "far.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    before = PL.about(scene())
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = scene()
    assert PL.stands(sc) and PL.about(sc) == before and edge_fits(sc)
    img = next(i for i in bpy.data.images if i.name.startswith(PL.PICTURE))
    assert img.packed_file is not None and tuple(img.size) == (L.WIDE, L.HIGH)
    t = MT.current(sc)
    t.base[:20] += 2.0
    t.refresh_all()
    MT.update(sc)
    assert edge_fits(sc)


@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920)])
def test_the_longest_credit_is_drawn_whole(size):
    """Blender draws the first 511 bytes of that text and stops in the middle of a word."""
    lines = P.credit_lines([{"key": s.key, "credit": s.credit, "link": s.link, "files": [1]} for s in P.SOURCES])
    lines = [v for v in lines if not any(v in w and v != w for w in lines)]
    text, px = MP.note(lines, *size)
    assert len(text.encode()) <= MP.NOTE_MOST
    assert len(text.splitlines()) * 1.25 * px <= size[1]
    flat = " ".join(text.split())
    for name in ("© OpenStreetMap contributors (openstreetmap.org/copyright)", P.BY_KEY["heights"].credit,
                 "AHN", "Rijkswaterstaat", "© 3DBAG by tudelft3d and 3DGI (docs.3dbag.nl/en/copyright)",
                 "Beeldmateriaal Nederland", "ProRail, CC BY 4.0", "satellite photo", "ESA WorldCover",
                 "modified Copernicus Sentinel data", "Based on data from MET Norway"):
        assert name in flat, name


# --------------------------------------------------------------------------------- a place fetched before this task

@pytest.fixture(scope="module")
def world():
    w = W.World(W.TP.LAT, W.TP.LON, lambda x, y: 62 + 90 * W.waves(x, y, 4000, 3) * W.place_far._smooth(200, 900, np.hypot(x, y)),
                W.hills_kind, W.seen_as(W.hills_kind))
    sq = P.Square.of(W.TP.LAT, W.TP.LON, 400)
    return w, sq, w.paths(sq)


@pytest.fixture
def srv(world, monkeypatch):
    """Servers with the invented world; the public ones' names point at them."""
    from dataclasses import replace
    s = SV.Server((W.TP.FOLDER / "village.json").read_bytes())
    s.files = {f"/{row}/{path}": data for (row, path), data in world[2].items()}
    s.play["photo"] = []
    monkeypatch.setattr(P, "BY_KEY", {k: replace(v, base=(s.url + ("/api/" if k == "map" else f"/{k}/"))) if k in (*P.KEYS, "photo") else v
                                      for k, v in P.BY_KEY.items()})
    monkeypatch.setattr(F, "policy", lambda: P.Policy("ask"))
    monkeypatch.setattr(F, "_online", lambda: True)
    monkeypatch.setattr(F, "WAITS", (0.05, 0.05))
    monkeypatch.setattr(F, "LOOK_S", 0.0)
    monkeypatch.setattr(F, "STEP_S", 0.05)
    yield s
    if F.job():
        F.job().cancel()
    s.close()


def old_place(sq):
    """As 0863c left it: map, heights and land cover kept, the place made."""
    sc = scene()
    F.agree(P.KEYS)
    j = F.start(sc, sq, P.KEYS)
    assert j.wait(60) == "done", j.error
    OP.set_at(sc, sq.lat, sq.lon)
    OP.set_square(sc, sq)
    OP.state(sc).update(kept=j.kept, looked=True)
    MP.make_now(sc, j.kept.make, sq, credit=j.kept.credits())
    return sc


def finish_far():
    F.job().wait(60)
    for lst in list(F.job().__dict__.get("after", ()) or ()):
        lst()
    j = PL.job()
    assert j is not None
    j._thread.join()
    j.finish()
    return j


def test_an_older_place_gets_it_with_one_button_and_only_what_is_missing(srv, world):
    sq = world[1]
    sc = old_place(sq)
    sizes = {(s["key"], f["name"]) for s in P.files(F.folder(sc))["sources"] for f in s["files"]}
    n = len(srv.seen)
    want = OP.far_wants(sc, sq)
    assert want == ("map", "far_heights", "far_cover") and not OP.far_there(sc, sq) and not F.question(sq, want)["ask"]
    assert OP.far_land(sc) is not None
    j = finish_far()
    assert j.state == "done", j.error
    assert PL.stands(sc) and edge_fits(sc) and MP.changes(sc) == []
    new = srv.seen[n:]
    assert new and not srv.paths("photo") and not [s for s in new if s[1].startswith("/api/")]       # the map was not asked again
    assert sizes <= {(s["key"], f["name"]) for s in P.files(F.folder(sc))["sources"] for f in s["files"]}
    assert any("Copernicus" in v for v in MP.credit(sc)) and not any("photo" in v for v in MP.credit(sc))
    # the photo: asked about first, and nothing else is fetched again
    sc.fresing.maker.place_photo = True
    q, n = F.question(sq, OP.far_wants(sc, sq)), len(srv.seen)
    assert [r["key"] for r in q["rows"] if r["key"] != "map"][-1] == "photo" and q["ask"]
    assert OP.far_land(sc) is None and "agreed" in OP.state(sc)["far_error"] and len(srv.seen) == n
    assert OP.far_land(sc, agree=True) is not None
    j = finish_far()
    assert j.state == "done", j.error
    assert PL.about(sc)["photo"] and any("satellite photo" in v for v in MP.credit(sc))
    assert all(s[1].startswith("/photo/") for s in srv.seen[n:])
    # kept: made again without the network
    n = len(srv.seen)
    PL.remove(sc)
    assert not any("satellite photo" in v for v in MP.credit(sc))
    PL.make_now(sc, photo=False)
    assert PL.stands(sc) and len(srv.seen) == n


def test_cancel_and_a_server_that_is_down_leave_the_place_alone(srv, world):
    sq = world[1]
    sc = old_place(sq)
    before = {o.name for o in bpy.data.objects}
    srv.files = {k: v for k, v in srv.files.items() if not k.startswith("/heights/")}
    srv.play["heights"] = [("code", 500)] * 40
    assert OP.far_land(sc) is not None
    F.job().wait(60)
    assert not PL.stands(sc) and OP.state(sc)["far_error"] and {o.name for o in bpy.data.objects} == before
    srv.files = {f"/{row}/{path}": data for (row, path), data in world[2].items()}
    srv.play["heights"] = []
    F._LATER.clear()
    OP.far_land(sc)
    F.job().wait(60)
    j = PL.job()
    assert PL.cancel() and j.state == "stopped"
    j._thread.join()
    j.finish()
    assert not PL.stands(sc) and {o.name for o in bpy.data.objects} == before


def test_a_whole_fetch_brings_it_and_a_failure_of_it_is_only_a_note(srv, world):
    sc, sq = scene(), world[1]
    OP.set_at(sc, sq.lat, sq.lon)
    OP.set_square(sc, sq)
    assert OP.wants(sc, sq) == P.KEYS + P.FAR[:2]
    assert OP.fetch(sc, agree=True) is not None
    F.job().wait(60)
    k = F.job().kept
    assert OP._far(sc, k) == (k, False)
    MP.make_now(sc, k.make, sq, credit=k.credits(), far=OP._far(sc, k))
    assert PL.stands(sc) and edge_fits(sc)
    # the far land cannot be read: the place is made all the same
    about, files = k.far["far_heights"]
    k.far["far_heights"] = (about, {n: b"no" for n in files})
    MP.make_now(sc, k.make, sq, credit=k.credits(), far=(k, False))
    assert MP.stands(sc) and not PL.stands(sc) and any("far land" in n for n in MP.made(sc)["notes"])


def test_what_may_not_start_says_why(world):
    sc = scene()
    with pytest.raises(L.FarError, match="Make the place first"):
        PL.start(sc)
    make(far=False)
    with pytest.raises(L.FarError):
        PL.start(sc)                                           # (nothing was fetched for it)
    assert not PL.stands(sc)


def test_a_kept_file_that_broke_is_asked_for_again(srv, world):
    sc = old_place(world[1])
    OP.far_land(sc)
    assert finish_far().state == "done"
    folder = F.folder(sc)
    name = next(f for f in os.listdir(folder) if f.startswith("far_heights"))
    path = os.path.join(folder, name)
    data = open(path, "rb").read()
    with open(path, "wb") as fh:
        fh.write(data[:len(data) // 2] + bytes([data[len(data) // 2] ^ 255]) + data[len(data) // 2 + 1:])
    n = len(srv.seen)
    PL.start(sc)._thread.join()
    PL.job().finish()
    assert PL.job().state == "failed" and "damaged" in PL.job().error and PL.stands(sc)      # (the old one is still there)
    assert not OP.far_there(sc, world[1]) and "MB" in OP.far_size(sc, world[1])
    assert OP.far_land(sc) is not None
    j = finish_far()
    assert j.state == "done", j.error
    have = {s["key"] for s in P.read(F.folder(sc))["sources"]}
    assert srv.seen[n:] and OP.far_there(sc, world[1]) and {"map", "heights", "cover", "far_heights", "far_cover"} <= have


def test_snow_and_rain_lie_on_it_too():
    from fresing_render.blender import weather, weather_look
    make()
    sc = scene()
    mats = [m for o in PL.objects(sc).values() for m in o.data.materials]
    assert not any(weather_look.is_wrapped(m) for m in mats)
    sc.fresing.weather.enabled = True
    weather.use_preset(sc, "SNOW_QUAY")
    weather_look.apply(sc, True)
    assert mats and all(weather_look.is_wrapped(m) for m in mats)
    PL.put(sc, PL._work(L.Invented(), False, PL.border(sc), None, lambda: False))              # (one made later has it at once)
    assert all(weather_look.is_wrapped(m) for o in PL.objects(sc).values() for m in o.data.materials)


def test_the_far_hills_go_in_fog(tmp_path):
    """The weather's fog is laid over the picture by each pixel's distance; the far land's haze sends most rays on to the sky, which left
    its mountains standing in the thickest fog as a speckled shape."""
    from fresing_render.blender import weather
    make()
    sc = scene()
    sc.fresing.weather.enabled = True
    weather.use_preset(sc, "SNOW_QUAY")
    assert sc.compositing_node_group is not None
    OP.far_camera(sc, "far")
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 240, 146, 100
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", 4, False
    r.image_settings.file_format = "PNG"
    r.use_stamp = False

    def shot(name):
        r.filepath = str(tmp_path / name)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(r.filepath)
        a = np.empty(240 * 146 * 4, np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(146, 240, 4)[::-1, :, :3].mean(axis=2)
    a = shot("fog.png")
    hills, sky = a[31:44, :90], np.median(a[21:28, :90])         # (the mountains, 8 km and more away; under the credit)
    out = float((np.abs(hills - sky) > 0.03).mean())
    print("standing out:", out)
    assert abs(float(np.median(hills)) - sky) < 0.02 and out < 0.05
