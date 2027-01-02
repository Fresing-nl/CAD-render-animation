"""Task 0863d, written from the brief by someone who did not write the far land: tries to break it. Steep ground, odd squares, borders
of files, islands, missing and damaged files, an edge changed by hand, jobs that are stopped, what must not count it. No network.

"""

import copy
import json
import socket

import bpy
import far_world as W
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import build, make_place as MP, maker_terrain as MT, maker_water, maker_workshop, ops_real_place as OP
from fresing_render.blender import place_far as PL, place_fetch as F, surroundings
from fresing_render.core import place_far as L, place_store as P, real_place, terrain as T, water as WA

AT = W.TP.LAT, W.TP.LON
GRASS, WOOD, SEA = 30, 10, 80
REAL_PICTURE = L.picture


@pytest.fixture(autouse=True)
def small_picture_and_no_network(monkeypatch):
    monkeypatch.setattr(L, "picture", lambda source, rays, photo, zero=0.0: REAL_PICTURE(source, rays, photo, zero, 256, 128))
    asked = []

    def no(*a, **_k):
        asked.append(a)
        raise OSError("a test went to the network")
    monkeypatch.setattr(socket.socket, "connect", no)
    monkeypatch.setattr(socket, "getaddrinfo", no)
    yield asked


class Land(L.Source):
    """Any land from two functions, without files."""

    def __init__(self, height, kind=lambda x, y: np.full(np.shape(x), GRASS)):
        self._h, self._k = height, kind
        self.stop, self.photo, self.far = (lambda: False), None, {}

    def height(self, x, y):
        return np.asarray(self._h(np.asarray(x, float), np.asarray(y, float)), np.float32)

    def kind(self, x, y):
        return np.asarray(self._k(np.asarray(x, float), np.asarray(y, float))).astype(np.uint8)

    def wood(self, x, y):
        return (self.kind(x, y) == WOOD).astype(np.float32)

    def far_credits(self, photo=False):
        return []


def ground(width, depth, height, zero=0.0):
    t = T.Terrain.new(width, depth, real_place.step_for(width, depth))
    x, y = t.grid(t.whole())
    t.base[:] = height(x, y) - zero
    t.refresh_all()
    return t


def edge(t, water=None):
    return L.Border.of(t, [(0.12, 0.165, 0.04)] * T.SLOTS, water)


def rolling(x, y):
    return 100 + 20 * W.waves(x, y, 2000, 2)


def sound(land, b):
    """One closed ground from every point of the edge to the horizon: nothing turned over, empty, unknown or over the budget."""
    g, n = land.ground, land.edge
    assert np.array_equal(g.xy[:n], b.xy) and np.array_equal(g.z[:n], b.z)
    assert np.isfinite(g.z).all() and np.isfinite(g.xy).all() and land.triangles <= 150_000
    for p in (land.woods, land.trees, land.town):
        assert p is None or np.isfinite(p.z).all()
    f = g.face[g.face[:, 0] >= n]                                  # (not the upright walls under water)
    tri = np.concatenate([f[:, :3], f[f[:, 3] >= 0][:, [0, 2, 3]]])
    p, q, r = (g.xy[tri[:, k]] for k in range(3))
    turned = 0.5 * ((q[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0]))
    assert turned.min() > 0.01                                     # (m²; seen from above all go round the same way)
    sides = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1)
    both, times = np.unique(sides, axis=0, return_counts=True)
    assert times.max() == 2
    open_ = set(np.unique(both[times == 1]))
    assert open_ == set(range(n, 2 * n)) | set(range(len(g.xy) - L.RAYS, len(g.xy)))       # only the edge and the rim are open
    return np.column_stack([g.xy, g.z])[2 * n:-L.RAYS]


# ------------------------------------------------------------------------------------------------- 1, 5: mountains, odd squares

STEEP = {"slope": lambda x, y: 1500 + x * np.exp(-(np.hypot(x, y) / 6000) ** 2) + 300 * W.waves(x, y, 3000, 1),
         "peak": lambda x, y: 200 + 2800 * np.exp(-np.hypot(x, y) / 1200),
         "cliff": lambda x, y: np.where(x + 0.2 * y > 150, 400.0, 10.0),
         "needle": lambda x, y: 100 + np.where(np.hypot(x - 400, y) < 60, 600.0, 0)}


@pytest.mark.parametrize("name", STEEP)
def test_steep_ground_over_the_edge(name):
    h = STEEP[name]
    t = ground(400, 400, h, 100.0)
    b = edge(t)
    land = L.work_out(Land(h), b, None, False)
    p = sound(land, b)
    real = h(p[:, 0], p[:, 1]) - land.zero - L.curve(p[:, 0], p[:, 1])
    assert abs(land.zero - 100.0) < 0.1 and np.abs(p[:, 2] - real).max() < 0.1        # the same heights inside: nothing is bent


@pytest.mark.parametrize("width, depth", [(50, 50), (3000, 3000), (12_000, 50), (12_000, 12_000)])
def test_the_smallest_the_longest_and_the_largest_square(width, depth):
    b = edge(ground(width, depth, rolling, 100.0))
    land = L.work_out(Land(rolling, lambda x, y: np.where(W.waves(x, y, 900, 3) > 0, WOOD, 50)), b, None, False)
    sound(land, b)
    assert land.woods is not None and land.town is not None


def test_nine_square_kilometres_beside_a_lake_all_round():
    b = edge(ground(3000, 3000, rolling, 100.0))
    b.water = b.z + 1.0
    land = L.work_out(Land(rolling), b, None, False)
    assert land.triangles <= 150_000 and np.array_equal(land.ground.z[land.edge:2 * land.edge], b.water)


def test_the_largest_square_in_a_lake_stays_inside_the_budget():
    b = edge(ground(12_000, 50, rolling, 100.0))
    b.water = b.z + 1.0
    assert L.work_out(Land(rolling), b, None, False).triangles <= 150_000


# ---------------------------------------------------------------------------------------------------- 6: the edge changed by hand

@pytest.mark.parametrize("at, much", [(slice(150, 190), 40.0), (slice(150, 152), 40.0), (slice(500, 530), -25.0), (slice(200, 206), -6.0),
                                      (slice(None), 30.0)], ids=["raised", "a post", "a pit", "a trench", "all of it"])
def test_an_edge_changed_by_hand_makes_no_step_and_no_spike(at, much):
    b = edge(ground(400, 400, rolling, 100.0))
    land = L.work_out(Land(rolling), b, None, False)
    was = land.ground.z.copy()
    c = L.Border(b.rect, b.xy, b.z.copy(), b.colour, b.water)
    c.z[at] += much
    L.heights_of(land, c)
    p = sound(land, c)
    by = land.ground.z - was
    lo, hi = min(much, 0) - 0.01, max(much, 0) + 0.01
    assert by.min() >= lo and by.max() <= hi                       # never further than the hand went
    assert land.ground.d[np.abs(by) > 0.05].max() < 1_000.0
    # The first strip now has one point per terrain vertex. Only the regular rings use RAYS.
    z, d = p[land.edge:, 2].reshape(-1, L.RAYS), land.ground.d[3 * land.edge:-L.RAYS].reshape(-1, L.RAYS)
    assert (np.abs(np.diff(z, axis=0)) / np.diff(d, axis=0)).max() < 1.0
    L.heights_of(land, b)
    assert np.allclose(land.ground.z, was)


# ------------------------------------------------------------------------------------------------------------- 3: islands, sea

def cone(radius, top, x0=0.0, y0=0.0):
    def height(x, y):
        r = np.hypot(x - x0, y - y0)
        return np.where(r < radius, np.maximum(0.3, top * (1 - r / radius)), 0.0)
    return height, lambda x, y: np.where(np.hypot(x - x0, y - y0) < radius, GRASS, SEA)


def by_the_sea(height, kind, sea):
    """(the land's points, how far each lies over the sea there, whether it is land), 60 m and more from the edge."""
    t = ground(600, 600, lambda x, y: np.where(kind(x, y) == SEA, -8.0, height(x, y)), -sea)
    b = edge(t)
    land = L.work_out(Land(height, kind), b, sea, False)
    p = sound(land, b)
    away = land.ground.d[2 * land.edge:-L.RAYS] > 60
    p = p[away]
    return land, p, p[:, 2] - (sea - L.curve(p[:, 0], p[:, 1])), kind(p[:, 0], p[:, 1]) != SEA


@pytest.mark.parametrize("sea", [0.0, -5.0])
def test_an_island_in_the_square_has_sea_to_the_horizon(sea):
    land, p, over, dry = by_the_sea(*cone(150, 40), sea)
    assert not dry.any() and (over <= -3.99).all() and abs(land.zero + sea) < 0.01
    assert np.hypot(p[:, 0], p[:, 1]).max() > 29_900 and (land.picture[..., 3] > 250).all()


@pytest.mark.parametrize("radius, top, y", [(2500, 40, 0), (900, 200, 5000), (3000, 5, 1000)])
def test_no_land_is_drowned_and_no_water_lies_on_gentle_shores(radius, top, y):
    _land, _p, over, dry = by_the_sea(*cone(radius, top, 0.0, y), 0.0)
    assert dry.any() and over[dry].min() > 0.0
    assert over[~dry].max() < 0.7


def test_a_steep_shore_starts_where_the_land_does():
    """A fjord 1.4 km wide between slopes of 45 degrees, from files as the servers have them; the square lies in its middle."""
    def height(x, y):
        return np.where(np.abs(x) < 700, 0.0, np.minimum(np.abs(x) - 695.0, 900.0))

    def kind(x, y):
        return np.where(np.abs(x) < 700, SEA, GRASS)
    k = W.World(20.0, -150.5, height, kind).kept(P.Square.of(20.0, -150.5, 400))
    b = edge(ground(400, 400, lambda x, y: np.full(np.shape(x), -6.0)))
    land = L.work_out(L.Source(k), b, 0.0, False)
    p, d = sound(land, b), land.ground.d[2 * land.edge:-L.RAYS]
    out = (np.abs(p[:, 0]) < 660) & (d > 60) & (d < 3000)          # (40 m and more from the shore: a point of the heights is 30 m)
    assert out.sum() > 5000 and (p[out][:, 2] + L.curve(p[out][:, 0], p[out][:, 1])).max() < 1.0


# -------------------------------------------------------------------------------------------------- 2, 4: the files

def world(at, height=rolling, kind=None, **more):
    return W.World(*at, height, kind, **more)


def around(w, photo=False, side=200.0):
    k = w.kept(P.Square.of(w.lat, w.lon, side), photo, near=False)
    s = L.Source(k, photo)
    b = edge(ground(side, side, rolling, 100.0))
    land = L.work_out(s, b, None, photo)
    sound(land, b)
    return k, s, land


@pytest.mark.parametrize("at", [(51.0002, 179.9998), (-54.0001, -69.0002), (71.99995, 27.0002)],
                         ids=["date line", "S 54", "N 72"])
def test_where_four_files_meet(at):
    """Each a border of a 1-degree and of a 3-degree file both ways; the first also the date line."""
    def h(x, y):
        return 300 + 0.004 * x + 120 * W.waves(x, y, 6000, 3)

    def kind(x, y):
        return np.where(W.waves(x, y, 3000, 5) > 0.05, WOOD, np.where(W.waves(x, y, 2500, 6) > 0.2, SEA, 40))
    k = world(at, h, kind).kept(P.Square.of(*at, 400), near=False)
    assert len(k.far["far_heights"][1]) >= 4 and len(k.far["far_cover"][1]) == 4
    assert sum(map(len, k.far["far_heights"][1].values())) < 3_000_000
    s = L.Source(k)
    x, y = np.random.default_rng(1).uniform(-20_000, 20_000, (2, 4000))
    x[:1000] /= 40                                                 # (along both borders)
    y[1000:2000] /= 40
    assert np.percentile(np.abs(s.height(x, y) - h(x, y)), 99.5) < 1.0
    got = s.kind(x, y)
    assert (got != 0).all() and (got == kind(x, y)).mean() > 0.95


@pytest.fixture(scope="module")
def plain():
    return world(AT)


def like(w, no=(), **other):
    """The same world, without some of its files or with others in their place (the rest is not made again)."""
    new = copy.copy(w)
    new.no, new._made = set(no), {k: v for k, v in w._made.items() if k[0] not in other}
    for key, (name, fn) in other.items():
        setattr(new, name, fn)
    return new


@pytest.mark.parametrize("no", [("heights",), ("cover", "photo"), ("heights", "cover", "photo")], ids="-".join)
def test_a_kind_of_file_that_is_not_there(plain, no):
    k, _s, land = around(like(plain, no), True)
    z = land.ground.z[2 * land.edge:-L.RAYS]
    assert z.max() < 20 and z.min() > -100 and land.photo == ("photo" not in no)
    assert any("photo" in v for v in k.far_credits(land.photo)) == land.photo


def test_heights_nobody_measured_are_filled(plain):
    """Strips without a height, each in another way a file may say it."""
    def h(x, y):
        x = np.asarray(x)
        z = rolling(x, y)
        for at, hole in ((-9000, -32767.0), (-5000, np.nan), (3000, -9999.0), (7000, np.inf), (12_000, 1e30)):
            z = np.where((x > at) & (x < at + 2500), hole, z)
        return z
    _k, _s, land = around(like(plain, heights=("height", h)))
    z = land.ground.z[2 * land.edge:-L.RAYS]
    assert z.max() < 15 and z.min() > -95


@pytest.mark.parametrize("key", ["far_heights", "far_cover", "photo"])
def test_a_damaged_file_is_said_in_words(plain, key):
    k = plain.kept(P.Square.of(*AT, 200), True, near=False)
    about, files = k.far[key]
    name = next(iter(files))
    d = files[name]
    for bad in (d[:len(d) // 2], d[:len(d) // 2] + bytes([d[len(d) // 2] ^ 255]) + d[len(d) // 2 + 1:]):
        k.far[key] = (about, {**files, name: bad})
        with pytest.raises(L.FarError, match="get it again"):
            L.Source(k, True)


@pytest.mark.parametrize("why", ["empty photo", "only sea"])
def test_the_photo_is_named_only_when_it_is_really_used(plain, why):
    if why == "empty photo":
        w = like(plain, photo=("colour", lambda x, y: np.zeros((*np.shape(x), 3))))
    else:                                                          # (open sea: the servers have no heights and no cover there)
        w = like(plain, ("heights", "cover"))
    k = w.kept(P.Square.of(*AT, 200), True, near=False)
    b = edge(ground(200, 200, rolling, 100.0))
    with_, without = (L.work_out(L.Source(k, v), b, None, v) for v in (True, False))
    assert np.array_equal(with_.picture, without.picture)          # not a point of it is seen …
    assert not any("photo" in v for v in k.far_credits(with_.photo))


# ------------------------------------------------------------------------------------------------------------ in Blender

@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """A machine of two parts and the invented village with its far land, saved once; what the app measured before it stood."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    real, L.picture = L.picture, lambda source, rays, photo, zero=0.0: REAL_PICTURE(source, rays, photo, zero, 256, 128)
    try:
        sc = bpy.context.scene
        me = bpy.data.meshes.new("box")
        me.from_pydata([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        root = bpy.data.objects.new("MACHINE", None)
        root[build.PROP_KIND], root[build.PROP_ROOT] = "assembly", True
        sc.collection.objects.link(root)
        for i in range(2):
            ob = bpy.data.objects.new(f"PART {i}", me)
            ob[build.PROP_KIND], ob[build.PROP_UID], ob[build.PROP_NAME] = "part", f"P{i}#1", f"PART {i}"
            ob.parent, ob.location = root, (3 * i, 0, 1)
            sc.collection.objects.link(ob)
        OP.set_up_test(sc, 100.0, True)
        path = str(tmp_path_factory.mktemp("far") / "far.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
    finally:
        L.picture = real
        fresing_render.unregister()
    return path


@pytest.fixture
def sc(project, monkeypatch, tmp_path):
    """The project open; the far land's job reads the invented land in place of a folder."""
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=project)
    monkeypatch.setattr(F, "_temp_root", lambda: str(tmp_path / "temp"))
    monkeypatch.setenv(F.ENV, str(tmp_path / "yes.json"))
    monkeypatch.setattr(P, "far_of", lambda _folder, _square: L.Invented())
    F._JOB[0] = MP._JOB[0] = PL._JOB[0] = None
    scene = bpy.context.scene
    monkeypatch.setattr(F, "said", lambda s: {"square": P.Square.from_data(MP.made(s)["square"])} if MP.made(s) else {})
    monkeypatch.setattr(F, "folder", lambda s: str(tmp_path))
    yield scene
    PL.cancel()
    MP.cancel()
    fresing_render.unregister()


def far_objects():
    return [o for o in bpy.data.objects if o.get(PL.TAG) is not None]


def test_nothing_of_the_app_counts_it(sc):
    from fresing_render.blender import cameras, clash, float_hits, floor_ways, logic, ops_export_mesh, ui_header, web3d_around

    def measured():
        sc.fresing.bounds_valid = False
        whole = ui_header.whole_model_objects(sc)
        src = web3d_around.sources(sc)
        sc.fresing.web3d.env_mode = "PROJECT"
        return {"parts": [o.name for o in build.iter_parts(sc)], "clash": [o.name for o in clash.objects(sc)],
                "float": [r[0].name for r in float_hits.Around(sc, []).rows],
                "bed": [o.name for o in floor_ways._parts(sc)], "whole": [o.name for o in whole],
                "box": np.round(ui_header.frame_box(whole), 3).tolist(), "bounds": np.round(logic.cached_bounds(sc), 3).tolist(),
                "camera": np.round(cameras._points(sc), 3).tolist(),
                "export": sorted(o.name for o in ops_export_mesh.objects(bpy.context, "MODEL")),
                "page": {k: len(v) for k, v in src["ground"].items() if k != "objects"}, "people": len(src["people"])}

    for o in far_objects():
        assert o.hide_select and not o.visible_shadow and o.name not in web_names(web3d_around.sources(sc))
    assert len(far_objects()) >= 3
    with_ = measured()
    assert with_["parts"] == ["PART 0", "PART 1"] and with_["export"] == with_["parts"]
    PL.remove(sc)
    assert measured() == with_


def web_names(src):
    flat = [o for v in src["ground"].values() for o in v] + src["hall"] + src["people"]
    return {(o[1] if isinstance(o, tuple) else o).name for o in flat}


def test_the_3d_views_see_as_far_as_the_cameras(sc):
    from fresing_render.blender import cameras
    cam = cameras.add_camera(sc, "HIGH", 28.0, "new")
    assert cam.data.clip_end >= 2 * L.REACH
    surroundings.fix_clip(sc)
    views = [sp for s in bpy.data.screens for a in s.areas for sp in a.spaces if sp.type == "VIEW_3D"]
    assert views and min(sp.clip_end for sp in views) >= L.REACH


def changed(scene, rows, cols, by):
    t = MT.current(scene)
    t.base[rows, cols] += by
    t.refresh_all()
    MT.update(scene)


def test_the_far_land_keeps_its_collection_under_the_terrain(sc):
    """Blender's Undo now and then forgot where a removed collection hung: it stays, empty and unmarked, and is used again."""
    top, c = MT.collection(sc), PL.collection(sc)
    assert PL.remove(sc) and PL.collection(sc) is None and not PL.stands(sc) and not far_objects()
    assert c.name in top.children and not c.objects
    PL.make_now(sc)
    assert PL.stands(sc) and PL.collection(sc) == c and sum(k.name.startswith(PL.COLL) for k in top.children) == 1


def test_the_edge_follows_undo_and_a_second_scene_has_its_own(sc):
    many = len(far_objects())
    changed(sc, slice(0, 14), slice(60, 74), 40.0)
    assert PL.gap(sc) == 0.0
    changed(sc, slice(-12, None), slice(20, 50), -20.0)
    changed(sc, slice(80, 84), slice(0, 30), -6.0)
    assert PL.gap(sc) == 0.0
    assert bpy.ops.ed.undo_push(message="before") == {"FINISHED"}
    assert PL.remove(sc)
    assert bpy.ops.ed.undo_push(message="taken away") == {"FINISHED"}
    assert not PL.stands(sc)
    assert bpy.ops.ed.undo() == {"FINISHED"}
    sc = bpy.context.scene
    assert PL.stands(sc), (sc.name, list(PL.objects(sc)), [o.name for o in far_objects()])
    assert PL.gap(sc) == 0.0
    bpy.ops.scene.new(type="FULL_COPY")
    two = bpy.context.scene
    assert two != sc and PL.stands(two) and PL.gap(two) == 0.0
    changed(two, slice(0, 20), slice(None), 5.0)
    assert PL.gap(two) == 0.0 and PL.gap(sc) == 0.0
    PL.remove(two)
    assert not PL.stands(two) and PL.stands(sc) and PL.credit(two) == [] and len(far_objects()) == many
    MT.remove(sc)
    assert not far_objects() and not [m for m in bpy.data.materials if m.get(PL.MAT)]


def test_one_undo_restores_the_far_land_tick_and_its_meshes(sc):
    """Use the page's actual switch, including its update callback (1038b)."""
    def meshes(scene):
        return {key: (len(ob.data.vertices), len(ob.data.polygons)) for key, ob in PL.objects(scene).items()}

    assert sc.fresing.maker.place_far and PL.stands(sc)
    before = meshes(sc)
    assert bpy.ops.ed.undo_push(message="with the far land") == {"FINISHED"}
    sc.fresing.maker.place_far = False
    assert not PL.stands(sc)
    assert bpy.ops.ed.undo_push(message="without the far land") == {"FINISHED"}
    assert bpy.ops.ed.undo() == {"FINISHED"}
    sc = bpy.context.scene
    assert sc.fresing.maker.place_far
    assert meshes(sc) == before
    assert PL.gap(sc) == 0.0


def test_a_larger_ground_gets_a_new_one_from_what_was_kept(sc):
    MT.grow(sc, 64.0)
    PL.make_now(sc)
    assert PL.gap(sc) == 0.0 and PL.about(sc)["rect"] == [round(v, 3) for v in MT.current(sc).rect] and len(far_objects()) == 4


def test_the_tick_twice_and_a_stop_at_every_stage(sc, monkeypatch):
    mk = sc.fresing.maker
    for _ in range(2):
        mk.place_far = False
        assert not far_objects()
        mk.place_far = True
        assert not far_objects()
    before = {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "images", "collections")}
    real, calls = L.Invented._check, [0]
    monkeypatch.setattr(L.Invented, "_check", lambda s: (calls.__setitem__(0, calls[0] + 1), real(s))[1])
    PL.make_now(sc)
    PL.remove(sc)
    many = calls[0]
    assert many >= 4
    for n in range(1, many + 1):
        left = [n]

        def check(s, left=left):
            left[0] -= 1
            if left[0] == 0:
                PL.cancel()
            return real(s)
        monkeypatch.setattr(L.Invented, "_check", check)
        j = PL.start(sc)
        j._thread.join()
        j.finish()
        assert j.state == "stopped" and not PL.stands(sc)
    after = {k: len(getattr(bpy.data, k)) for k in before}
    assert after == before


def test_a_job_whose_scene_or_place_is_gone_puts_nothing_down(sc):
    PL.remove(sc)
    j = PL.start(sc)
    j._thread.join()
    MT.remove(sc)
    j.finish()
    assert j.state == "stopped" and not far_objects()


def test_the_client_view_switched_on_meanwhile_stops_it(sc, monkeypatch):
    PL.remove(sc)
    j = PL.start(sc)
    j._thread.join()
    monkeypatch.setattr(maker_workshop, "locked", lambda _scene: True)
    j.finish()
    assert not PL.stands(sc)


def test_the_tick_taken_off_meanwhile_counts(sc):
    PL.remove(sc)
    j = PL.start(sc)
    j._thread.join()
    sc.fresing.maker.place_far = False
    j.finish()
    assert not PL.stands(sc)


def test_a_fault_while_it_is_put_down_leaves_the_old_one(sc, monkeypatch):
    monkeypatch.setattr(PL, "_material", lambda *_a, **_k: 1 / 0)
    j = PL.start(sc)
    j._thread.join()
    j.finish()
    assert j.state == "failed" and "Nothing in the project changed" in j.error
    assert PL.stands(sc)


def test_a_far_land_that_could_not_be_put_down_with_the_place_is_said(sc, monkeypatch):
    monkeypatch.setattr(PL, "put", lambda *_a, **_k: 1 / 0)
    got = OP.set_up_test(sc, 100.0, True)
    assert MP.stands(sc) and not PL.stands(sc)
    assert any("far land" in v.lower() for v in got["notes"] + got["warnings"] + MP.made(sc)["notes"])


def test_a_river_led_to_the_edge_later_has_no_open_end(sc):
    t = MT.current(sc)
    x0, _y0, x1, _y1 = t.rect
    WA.add_body(t, WA.fit_river(t, [(x0, -30), (0, -30), (x1, -30)], width=12.0, depth=2.0))
    MT.update(sc)
    b = PL.border(sc)
    n, wet = len(b.z), np.isfinite(b.water) & (b.water > b.z)
    assert wet.sum() > 10
    top = PL._get(PL.objects(sc)["land"].data, "position", 3)[n:2 * n, 2]
    assert np.abs(top[wet] - b.water[wet]).max() < 0.05


def test_a_sea_that_is_lowered_is_still_sea_far_out(sc, monkeypatch):
    sc.fresing.background = "SEA"
    bpy.context.view_layer.update()
    monkeypatch.setattr(P, "far_of", lambda *_a: Land(lambda x, y: np.where(y < -400, 0.0, 2.0), lambda x, y: np.where(y < -400, SEA, GRASS)))
    PL.make_now(sc)

    def sunk():
        me, level = PL.objects(sc)["land"].data, maker_water.sea_level(sc)
        p, d = PL._get(me, "position", 3), PL._get(me, "fr_far_d")
        bed = (PL._get(me, "fr_far_high") < 1e5) & (d > 60) & (np.hypot(p[:, 0], p[:, 1]) < 29_000)
        assert bed.sum() > 100
        return (p[bed][:, 2] < level - L.curve(p[bed][:, 0], p[bed][:, 1])).mean()
    assert sunk() == 1.0                                           # (as made: all of it is under water)
    sc.fresing.water_level -= 6.0
    bpy.context.view_layer.update()
    PL.refresh(sc)
    assert sunk() > 0.99


# --------------------------------------------------------------------------------------------------------------- 8: the yes

def test_nothing_is_asked_without_a_yes(sc, monkeypatch, small_picture_and_no_network):
    asked, sq = small_picture_and_no_network, P.Square.from_data(MP.made(sc)["square"])
    monkeypatch.setattr(F, "policy", lambda: P.Policy("ask"))
    monkeypatch.setattr(F, "_online", lambda: True)
    monkeypatch.setattr(OP, "far_there", lambda *_a: False)
    mk = sc.fresing.maker
    assert mk.place_photo is False                                 # the photo is never on by itself

    def refused():
        return OP.far_land(sc) is None and OP.state(sc)["far_error"] and not asked
    assert refused()
    F.agree(P.KEYS)
    assert not F.question(sq, OP.far_wants(sc, sq))["ask"]
    mk.place_photo = True
    q = F.question(sq, OP.far_wants(sc, sq))
    assert q["ask"] and "photo" in [r["key"] for r in q["rows"]] and refused()
    F.agree(P.KEYS + ("photo",))
    F.take_back()
    assert refused()
    F.agree(P.KEYS + ("photo",))
    monkeypatch.setattr(F, "policy", lambda: P.Policy("off"))
    assert refused()
    monkeypatch.setattr(F, "policy", lambda: P.Policy("ask"))
    monkeypatch.setattr(F, "_online", lambda: False)
    assert refused()


def test_the_size_the_page_names_holds_the_far_land(sc):
    sq = P.Square.of(*AT, 500)
    want = P.wants(sq, P.Policy("ask"), far=True)
    assert F.question(sq, want)["expect"].mb == pytest.approx(P.expect(sq, want).mb)


def test_what_it_was_made_from_is_kept_in_the_project(sc):
    c = PL.collection(sc)
    assert json.loads(c[PL.TAG])["triangles"] == PL.about(sc)["triangles"] <= 150_000
    c[PL.TAG] = "not JSON"                                         # (damaged: nothing falls over)
    assert PL.about(sc) == {} and PL.credit(sc) == [] and PL.refresh(sc) is False
    assert PL.stands(sc)


def test_undo_removing_one_scenes_far_land_keeps_linked_objects(sc):
    """The copy has its own terrain collection but Blender links the objects."""
    name = sc.name
    before = set(PL.objects(sc))
    two = bpy.data.scenes.new("Other terrain")
    two.collection.children.link(MT.collection(sc).copy())
    bpy.context.window.scene = two
    assert MT.collection(two) != MT.collection(sc)
    assert PL.objects(two)["land"] == PL.objects(sc)["land"]
    assert bpy.ops.ed.undo_push(message="both scenes") == {"FINISHED"}
    assert PL.remove(two)
    assert not PL.stands(two)
    assert set(PL.objects(sc)) == before
    assert bpy.ops.ed.undo_push(message="only the original") == {"FINISHED"}
    assert bpy.ops.ed.undo() == {"FINISHED"}
    for scene in (bpy.data.scenes[name], bpy.data.scenes["Other terrain"]):
        assert set(PL.objects(scene)) == before and PL.gap(scene) == 0
    assert bpy.ops.ed.redo() == {"FINISHED"}
    assert not PL.stands(bpy.data.scenes["Other terrain"]) and PL.stands(bpy.data.scenes[name])
