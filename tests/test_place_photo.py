"""Task 0863f in Blender: the photo from above on the ground of a real place (blender/place_photo.py) and its tick on the
page. An invented place (tools/make_test_polder.py), kept in a folder as the fetch keeps it; no network."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import ground_looks, make_place as MP, maker_terrain as MT, ops_real_place as OP, place_fetch as F, place_photo as PH
from fresing_render.core import mapdata, place_nl as N, place_store as P

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_test_polder as POL  # noqa: E402

SIDE = 120.0
LINE = "Photo from above: Beeldmateriaal Nederland (pdok.nl)"


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    sq = POL.square("dyke village", SIDE)
    plan = P.coast_plan(sq)
    files, sizes = {}, {}
    for i, a in enumerate(plan.land_addresses()):
        d = POL.dtm("dyke village", *POL.boxes_of(a.partition("?")[2]))
        files[f"nl_land-{i + 1}.zip"], sizes[f"nl_land-{i + 1}.zip"] = P.Pieces(len(d), [(0, d)]).to_bytes(), len(d)
    pics = {f"nl_photo-{i + 1:03d}.jpg": POL.photo("dyke village", *POL.boxes_of(q[1:]))
            for i, q in enumerate(N.photo_plan(plan).queries())}
    raw = json.dumps(POL.street_map("dyke village")).encode()
    return P.write(str(tmp_path_factory.mktemp("kept") / "x_place"), sq, [
        P.map_got(raw, mapdata.read(raw), "made up"), P.got("nl_land", files, origin="made up", sizes=sizes),
        P.got("nl_photo", pics, origin="made up")], "1.0")


@pytest.fixture(autouse=True)
def app(monkeypatch, tmp_path, folder):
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


def make(folder, photo=True):
    k = P.load(folder)
    OP.set_square(scene(), k.square)
    F._use(scene(), k.square, folder)
    OP.state(scene()).update(kept=k, looked=True)
    return k, MP.make_now(scene(), k.make, k.square, credit=k.credits(), photo=k.photo if photo else None)


def shader(mat):
    """The links of a material's tree, to see that it is as it was."""
    return sorted((lk.from_node.name, lk.from_socket.identifier, lk.to_node.name, lk.to_socket.identifier) for lk in mat.node_tree.links)


def counts():
    return len(bpy.data.images), len(bpy.data.node_groups), len(bpy.data.materials)


def test_the_tick_lays_it_down_and_takes_it_off(folder):
    sc = scene()
    k, got = make(folder, photo=False)
    mats = PH._materials(sc)
    before, n = [shader(m) for m in mats], counts()
    assert mats and not PH.on(sc) and LINE not in MP.credit(sc)
    sc.fresing.maker.place_air = True
    assert PH.on(sc) and LINE in MP.credit(sc) and all(m.get(PH.TAG) for m in mats) and LINE in OP.credit_lines(sc)
    im = next(i for i in bpy.data.images if i.get(PH.TAG))
    assert im.source == "TILED" and len(im.packed_files) == len(k.photo.pieces) == len(im.tiles)
    assert MP.changes(sc) == [], "the photo is no change to the place"
    sc.fresing.maker.place_air = True                                                # (set again: one photo, not two)
    assert sum(1 for i in bpy.data.images if i.get(PH.TAG)) == 1
    sc.fresing.maker.place_air = False
    assert not PH.on(sc) and LINE not in MP.credit(sc) and [shader(m) for m in mats] == before
    assert PH.kept(sc) and MP.changes(sc) == []                                         # (it waits in the project for the tick)
    MP.set_photo(sc, None)
    assert not PH.kept(sc) and counts() == n


def test_it_is_in_the_project_and_nowhere_else(folder, tmp_path):
    make(folder)
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert PH.on(scene()) and LINE in MP.credit(scene())
    im = next(i for i in bpy.data.images if i.get(PH.TAG))
    assert len(im.packed_files) == len(im.tiles) and im.size[0] > 100 and im.has_data
    MP.make_now(scene(), P.load(folder).make, P.load(folder).square)                   # made again without it
    assert not PH.on(scene()) and not [i for i in bpy.data.images if i.get(PH.TAG)]


def test_a_ground_made_anew_keeps_it(folder):
    make(folder)
    sc = scene()
    was = [m[ground_looks.MAT_KEY] for m in PH._materials(sc)]
    assert MT.set_kind(sc, 0, "gravel")
    assert [m[ground_looks.MAT_KEY] for m in PH._materials(sc)] != was
    n = 0
    for x in PH._materials(sc):
        if json.loads(x[ground_looks.MAT_KEY])["full"]:                                # (a ground no face has yet has no look)
            n += 1
            assert sum(PH._mine(y) for y in x.node_tree.nodes) == 1
    assert n >= 2


def _look(height, at=(0.0, 0.0), size=240):
    """What a camera straight above sees of the ground: size x size x 3 (emission of nothing: the bare colours)."""
    sc = scene()
    for o in [o for o in sc.objects if o.type == "CAMERA"]:
        bpy.data.objects.remove(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", 40.0, 5000.0
    cam.location = (*at, height)
    sc.camera = cam
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 8, False
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = bpy.app.tempdir + f"look_{height}.png"
    sc.render.use_compositing = False
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    px = np.array(im.pixels[:]).reshape(size, size, 4)[..., :3]
    bpy.data.images.remove(im)
    return px


def test_from_above_it_is_the_photo_and_near_the_ground_it_is_not(folder):
    """A photo of four plain colours, one a quarter: each lies in its own quarter seen from 200 m, and none from 40 m."""
    import dataclasses
    import io
    from PIL import Image
    k = P.load(folder)
    pl = k.photo.plan
    s = pl.size * pl.columns
    big = np.zeros((s, s, 3), np.uint8)
    big[: s // 2, : s // 2], big[: s // 2, s // 2:] = (255, 0, 0), (0, 255, 0)                 # north west, north east
    big[s // 2:, : s // 2], big[s // 2:, s // 2:] = (0, 0, 255), (255, 255, 0)                 # south west, south east
    pieces = []
    for i in range(pl.columns * pl.rows):
        c, r = i % pl.columns, pl.rows - 1 - i // pl.columns                                  # (pieces go from the south west)
        buf = io.BytesIO()
        Image.fromarray(big[r * pl.size:(r + 1) * pl.size, c * pl.size:(c + 1) * pl.size]).save(buf, "JPEG", quality=95)
        pieces.append(buf.getvalue())
    MP.make_now(scene(), k.make, k.square, credit=k.credits(), photo=dataclasses.replace(k.photo, pieces=pieces))
    for o in list(scene().objects):
        if o.name not in {t.name for t in MT.tiles(scene())}:
            o.hide_render = True
    high, low = _look(200.0), _look(40.0)
    up, down = slice(150, 170), slice(20, 90)                                             # (the credit lines stand at the top)
    nw, ne, sw, se = (high[a, b].mean((0, 1)) for a in (up, down) for b in (slice(0, 20), slice(-20, None)))
    assert nw[0] > 3 * max(nw[1:]) and ne[1] > 3 * max(ne[0], ne[2]) and sw[2] > 3 * max(sw[:2]) and min(se[:2]) > 3 * se[2]
    assert low[up, :20].mean((0, 1))[1] > low[up, :20].mean((0, 1))[2] and np.ptp(low[up, :20].mean((0, 1))) < 0.2


def test_a_picture_that_is_none_leaves_the_place_standing(folder):
    import dataclasses
    k = P.load(folder)
    bad = dataclasses.replace(k.photo, pieces=[b"no picture"] * len(k.photo.pieces))
    got = MP.make_now(scene(), k.make, k.square, credit=k.credits(), photo=bad)
    assert MP.stands(scene()) and LINE not in MP.credit(scene())
    assert any("photo" in w.lower() for w in got["warnings"]) and not [i for i in bpy.data.images if i.get(PH.TAG)]
    few = dataclasses.replace(k.photo, pieces=k.photo.pieces[:1] * (len(k.photo.pieces) + 1))
    with pytest.raises(ValueError, match="do not fit"):
        PH.apply(scene(), few)


def test_a_3d_page_shows_the_apps_own_ground(folder, monkeypatch):
    """The ground's picture of a 3D page is baked without a camera's height: the same with the photo as without it."""
    from fresing_render.blender import web3d_around as A
    monkeypatch.setattr(A.core, "SHEET_PX", 64)
    seen = []
    for photo in (False, True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        make(folder, photo)
        assert PH.on(scene()) == photo
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        scene().collection.objects.link(cam)
        cam.location, scene().camera = (0, 0, 300), cam
        a = A.Around.__new__(A.Around)
        a.scene, a.ids, a.centre, a._object = scene(), [], np.zeros(3), lambda me: me
        a._sheet(MT.tiles(scene())[:1], 4)
        im = next(i for i in a.ids if isinstance(i, bpy.types.Image))
        seen.append(np.array(im.pixels[:]))
    assert seen[0].std() > 0.01 and np.abs(seen[0] - seen[1]).max() < 0.02
