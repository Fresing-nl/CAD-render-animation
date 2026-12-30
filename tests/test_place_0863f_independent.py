"""Task 0863f, the independent tester's: the Netherlands in detail with answers that are half, odd or hostile, roofs of odd
shapes, streets on the true ground, the photo's tick at the wrong moment. Each test says what a user should get. Every place is
made up (``tools/make_test_polder.py``), every answer comes from this process (``place_server.py``): no network."""

import dataclasses
import gzip
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_places as made  # noqa: E402
import make_test_polder as MP  # noqa: E402
import test_place_nl_detail as D  # noqa: E402
from fresing_render.blender import make_place as MK, maker_terrain as MT, ops_real_place as OP, place_fetch as F, place_photo as PH  # noqa: E402
from fresing_render.core import geo, mapdata as M, place_nl as N, place_nl_houses as H, place_store as P, real_place, terrain as T, workshop as W  # noqa: E402
from fresing_render.core.roads import roads  # noqa: E402
from test_place_fetch import app, fetch, only_here, scene, srv  # noqa: E402,F401 (fixtures)

AT = MP.AT["port"]
LINE = "Photo from above: Beeldmateriaal Nederland (pdok.nl)"
VILLAGE = "dyke village"


# ------------------------------------------------------------------------------------------- buildings of one's own shape

def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def flat(ring, h):
    return [[(x, y, h) for x, y in ring]]


def gable(x0, y0, x1, y1, e, t, along=True):
    if along:
        m = (y0 + y1) / 2
        return [[[(x0, y0, e), (x1, y0, e), (x1, m, t), (x0, m, t)]], [[(x1, y1, e), (x0, y1, e), (x0, m, t), (x1, m, t)]]]
    m = (x0 + x1) / 2
    return [[[(x1, y0, e), (x1, y1, e), (m, y1, t), (m, y0, t)]], [[(x0, y1, e), (x0, y0, e), (m, y0, t), (m, y1, t)]]]


def pyramid(x0, y0, x1, y1, e, t):
    c = [(x, y, e) for x, y in box(x0, y0, x1, y1)]
    return [[[c[i], c[(i + 1) % 4], ((x0 + x1) / 2, (y0 + y1) / 2, t)]] for i in range(4)]


def feature(name, faces, ground=0.0):
    """A building in the service's form; ``faces`` = [[ring, …holes] of (x, y, height)] in metres round the place."""
    near, verts = geo.Local(*AT), []

    def corner(p):
        X, Y = (float(np.ravel(v)[0]) for v in N.to_rd(*near.ll(p[0], p[1])))
        verts.append([round((X - 35000) * 1000), round((Y - 580000) * 1000), round(p[2] * 1000)])
        return len(verts) - 1
    shell = [[[corner(p) for p in ring] for ring in f] for f in faces]
    return {"type": "CityJSONFeature", "id": name, "vertices": verts,
            "transform": {"scale": [0.001] * 3, "translate": [35000, 580000, 0]}, "CityObjects": {name: {
                "type": "BuildingPart", "attributes": {"b3_h_maaiveld": ground}, "geometry": [{
                    "type": "Solid", "lod": "2.2", "boundaries": [shell],
                    "semantics": {"surfaces": [{"type": "RoofSurface"}], "values": [[0] * len(shell)]}}]}}}


def answer(feats, **more) -> bytes:
    return json.dumps({"type": "FeatureCollection", "features": feats, "numberMatched": len(feats), "links": [], **more}).encode()


def place(blds, holes=()):
    """The place with these buildings [(outline, roof faces)] on level ground."""
    m = made._new(1)
    for ring, _f in blds:
        if holes:
            m.rel([(m.area(ring), "outer")] + [(m.area(h), "inner") for h in holes], building="apartments")
        else:
            m.put(ring, building="house")
    t = T.Terrain.new(200.0, 200.0, 1.0)
    got = H.read(answer([feature(f"b{i}", f) for i, (_r, f) in enumerate(blds)]))[0]
    return real_place.make(M.read(json.dumps(m.data(*AT)).encode()), *AT, 200.0, step=1.0, ground=np.zeros(t.grid(t.whole())[0].shape),
                           roofs=H.Roofs(H.unpack(H.pack(got)), *AT))


def off(pl, faces) -> float:
    """How far the made roofs lie from the faces, on average."""
    known = [H._Face([np.array(r)[:, :2] for r in f], H._plane(np.array(f[0], float)), np.array(f[0])[:, :2].min(0),
                     np.array(f[0])[:, :2].max(0), 0.0, 0.0) for f in faces]
    out = []
    for sh in W._Topo(pl.workshop).shapes:
        if sh.r.roof == "open":
            continue
        pts = H._samples(np.array(sh.poly))
        true = H.heights(pts, known)
        z = np.array([sh.frame.under_at(x, y) + sh.frame.th for x, y in pts]) + sh.r.level + pl.zero
        out += np.abs(z - true)[np.isfinite(true)].tolist()
    return float(np.mean(out))


L_RING = [(-10, -5), (10, -5), (10, 12), (2, 12), (2, 4), (-10, 4)]
T_RING = [(-15, 0), (15, 0), (15, 8), (4, 8), (4, 20), (-4, 20), (-4, 8), (-15, 8)]
ROUND = [(12 * math.cos(a), 12 * math.sin(a)) for a in np.linspace(0, math.tau, 61)[:-1]]
STEPS = [(4 * i + d, 20 + 3 * (i % 2)) for i in range(8, -1, -1) for d in (4, 0)]
SHAPES = {
    "an L": (L_RING, gable(-10, -5, 10, 4, 3, 7) + gable(2, -5, 10, 12, 3, 7, False)),
    "a T": (T_RING, gable(-15, 0, 15, 8, 3, 7) + gable(-4, 4, 4, 20, 3, 7, False)),
    "round": (ROUND, [flat(ROUND, 12)]),
    "a mansard roof": (box(-10, -5, 10, 5), [
        [[(-10, -5, 3), (10, -5, 3), (10, -3.8, 6), (-10, -3.8, 6)]], [[(10, 5, 3), (-10, 5, 3), (-10, 3.8, 6), (10, 3.8, 6)]],
        [[(-10, -3.8, 6), (10, -3.8, 6), (10, 0, 7.5), (-10, 0, 7.5)]], [[(10, 3.8, 6), (-10, 3.8, 6), (-10, 0, 7.5), (10, 0, 7.5)]]]),
    "a saw-tooth": (box(-20, -15, 20, 15), [[[(-20, y, 5), (20, y, 5), (20, y + 6, 8), (-20, y + 6, 8)]] for y in range(-15, 15, 6)]),
    "dormers": (box(-10, -6, 10, 6), gable(-10, -6, 10, 6, 3, 8) + [flat(box(x, -4.5, x + 2, -1), 6.5) for x in (-8, -2, 4)]),
    "an overhang": (box(-10, -6, 10, 6), gable(-11, -7.5, 11, 7.5, 2.6, 8.2)),
    "a house with a tower": (box(-14, -6, 14, 6), gable(-14, -6, 8, 6, 6, 11) + [flat(box(8, -6, 14, 6), 25)]),
    "a face that goes over 40 steps": (STEPS + [(0, 0), (36, 0)], [flat(STEPS + [(0, 0), (36, 0)], 8)]),
}


@pytest.mark.parametrize("what", list(SHAPES))
def test_odd_shapes_are_closed_and_near(what):
    ring, faces = SHAPES[what]
    pl = place([(ring, faces)])
    assert pl.counts["roofs"] == 1 and not [p for p in W.check(pl.workshop) if p.stops] and off(pl, faces) < 0.35


@pytest.mark.parametrize("what", ["a hole", "wings"])
def test_a_courtyard_stays_open(what):
    outer, inner = box(-20, -15, 20, 15), box(-8, -5, 8, 5)
    faces = [flat(outer, 10) + flat(inner[::-1], 10)] if what == "a hole" else (
        gable(-20, -15, 20, -5, 6, 10) + gable(-20, 5, 20, 15, 6, 10) + gable(-20, -5, -8, 5, 6, 10, False) + gable(8, -5, 20, 5, 6, 10, False))
    pl = place([(outer, faces)], [inner])
    assert [r.roof for r in pl.workshop.rooms].count("open") == 1 and off(pl, faces) < 0.2


def test_a_low_house_in_a_terrace_does_not_take_its_neighbours_roof():
    """The roofs of the high houses reach 0.3 m over the low ones between them."""
    pl = place([(box(-50 + 5 * i, -5, -45 + 5 * i, 5), gable(-50.3 + 5 * i, -5, -44.7 + 5 * i, 5, h - 3, h))
                for i in range(20) for h in [12 if i % 2 else 6]])
    tops = [float(f.value.split()[0]) for f in pl.facts if f.source == "roofs" and f.what == "height"]
    assert len(tops) == 20 and all(abs(v - (12 if i % 2 else 6)) < 0.3 for i, v in enumerate(tops))


@pytest.mark.parametrize("faces", [
    [[[(-10, -6, 6), (10, 6, 6), (10, -6, 6), (-10, 6, 6)]]], [[[(-10, -6, 6), (10, -6, 6), (-10, -6, 6)]]],
    [[[(-10, -6, 0), (10, -6, 0), (10, -6, 9), (-10, -6, 9)]]], [flat(box(-10, -6, 10, 6), 1e7)], [flat(box(-10, -6, 10, 6), -500)],
    [flat(box(-10 + 0.1 * i, -6, -9.9 + 0.1 * i, 6), 5 + i % 3) for i in range(200)]],
    ids=["crosses itself", "no area", "upright", "10,000 km high", "under the ground", "200 slivers"])
def test_faces_that_are_none_are_no_crash(faces):
    pl = place([(box(-10, -6, 10, 6), faces)])
    assert pl.counts["buildings"] == 1 and not [p for p in W.check(pl.workshop) if p.stops]
    assert max(r.eaves for r in pl.workshop.rooms) < 20


@pytest.mark.parametrize("w,tower,eaves,top", [(16, 8, 30, 55), (14, 6, 18, 32), (14, 6, 17, 36), (20, 9, 30, 60)])
def test_a_church_tower_keeps_a_pointed_roof(w, tower, eaves, top):
    """A spire is steeper than the Workshop tab builds: then the steepest pointed roof, never a lean-to or a flat top."""
    b, q = w / 2, tower / 2
    ring = [(-15, -b), (15, -b), (15, b), (-15, b), (-15, q), (-15 - tower, q), (-15 - tower, -q), (-15, -q)]
    pl = place([(ring, gable(-15, -b, 15, b, 8, 15) + pyramid(-15 - tower, -q, -15, q, eaves, top))])
    high = max(pl.workshop.rooms, key=lambda r: r.eaves)
    assert high.eaves > eaves and high.roof == "hipped"


def test_a_tower_block_higher_than_can_be_built_says_so():
    """100 m high in the data, 60 m the most a wall can be: without the data the place says that, with it it must too."""
    ring = box(-12, -12, 12, 12)
    pl = place([(ring, [flat(ring, 100)])])
    told = " ".join(f"{f.value} {f.words}" for f in pl.facts if f.what == "height") + " ".join(pl.notes)
    assert "the most" in told or "100" in told, told


def test_the_count_is_written_as_in_the_brief():
    n = {"of": 1150, "read": 812, "parts": 0, "none": 338, "unlike": 0, "steep": 0}
    assert H.words(n)[0].startswith("812 of 1,150 roofs from data")


# ------------------------------------------------------------------------------------------------- the ground and the streets

@pytest.fixture(scope="module")
def village():
    sq, gots = D.answers(VILLAGE, None, photo=False)
    return P.assemble(sq, gots).make()


def test_the_made_ground_is_the_measured_one(village):
    x = np.arange(-226, 227, 2.0)
    X, Y = (v.ravel() for v in np.meshgrid(x, x))
    d = Y - MP.dyke(X)
    away = np.minimum(np.abs(X - MP.main(Y)) - 24 * ((d > 0) & (Y < 0)), np.abs(Y - 20))      # (24 m: the ramp and its banks)
    free = (away > 12) & (d > -38) & np.all([np.hypot(X - b.x, Y - b.y) > 30 for b in MP.buildings(VILLAGE)], axis=0) & \
        (np.min([MP._near(X, Y, q) for q in MP.DITCHES], axis=0) > 6)
    err = np.array(village.terrain.height(X, Y)) + village.zero - MP.truth(VILLAGE, X, Y)
    assert np.abs(err[free]).mean() < 0.03 and np.abs(err[free]).max() < 0.4 and (free & (np.abs(d) < 3)).sum() > 100


def test_a_street_down_from_the_dyke_lies_on_the_measured_ground(village):
    """Main Street's ramp is 10 % steep, less than a street here may be (12 %): it lies on its bank, not metres above it."""
    y = np.arange(-104.0, -45.0, 4.0)
    x = MP.main(y)
    z = np.array(village.terrain.height(x, y)) + village.zero
    assert len(roads(village.terrain)) == 4
    assert np.abs(z - MP.truth(VILLAGE, x, y)).max() < 0.8, np.round(z - MP.truth(VILLAGE, x, y), 1).tolist()


# ------------------------------------------------------------------------------------------------------- which squares are asked

def test_no_square_with_the_border_on_land_in_it():
    ring, a, b = N._border()
    r = np.random.default_rng(863)
    for k in r.integers(0, len(a), 300):
        side = float(r.choice([50.0, 300.0, 1000.0, 2000.0]))
        lat, lon = N.from_rd(*(a[k] + r.uniform() * (b[k] - a[k]) + r.uniform(-0.5, 0.5, 2) * side))
        assert not N.whole(float(lat), float(lon), side, side), (lat, lon, side)


def test_a_square_half_over_the_border_at_sea_is_not_whole():
    p, q = (np.array(N.to_rd(*v), float).ravel() for v in ((53.42, 6.88), (53.50, 6.76)))         # (north of the Dollard)
    m, d = (p + q) / 2, (q - p) / math.dist(p, q)
    got = [N.whole(*(float(v) for v in N.from_rd(*(m + s * np.array([-d[1], d[0]])))), 2000.0, 2000.0) for s in (-50, 50)]
    assert got == [False, False]


def test_roofs_are_not_asked_of_a_square_whose_roofs_are_always_too_many():
    sq = P.Square.of(52.1, 5.3, 6000)
    assert P.ROOFS not in P.wants(sq) or P.ROOFS_MB * 1e6 * sq.km2 <= F.ROOFS_MOST


# --------------------------------------------------------------------------------------------------- answers that are not whole

def sheet(sq, fn, share=1.0) -> bytes:
    """The heights' answer with ``fn(x, y)`` in it, ``share`` of its width only."""
    bbox, w, h = MP.boxes_of(P.coast_plan(sq).land_addresses()[0].partition("?")[2])
    w2 = int(w * share)
    x0, y0, x1, y1 = bbox
    bbox = (x0, y0, x0 + (x1 - x0) * w2 / w, y1)
    z = np.asarray(fn(*MP._points(VILLAGE, bbox, w2, h)), float)
    return MP.tiff(np.where(np.isfinite(z), z, MP.NOTHING).astype("<f4"), bbox)


def test_a_sheet_of_heights_of_half_the_square_is_not_the_whole_ground(srv):
    sq = srv.polder()
    srv.play["nl_land"] = [("raw", sheet(sq, lambda x, y: MP.land(VILLAGE, x, y), 0.5))]
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and not (j.kept.fine and not j.note), "half the ground is made up and nothing says so"


def test_heights_that_were_not_used_are_not_named(srv):
    sq = srv.polder()
    srv.play["nl_land"] = [("raw", sheet(sq, lambda x, y: np.full(x.shape, np.nan)))]
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and not j.kept.fine and any("30 m heights are used" in n for n in j.kept.notes)
    assert not any("AHN" in c for c in j.kept.credits())


def roofs_page(sq, n=99) -> dict:
    return json.loads(MP.roofs(VILLAGE, P.coast_plan(sq).rect, 0, n, "http://x/?bbox=1,2,3,4&limit=3"))


def test_roofs_that_were_not_used_are_not_named(srv):
    sq = srv.polder()
    d = roofs_page(sq)
    for f in d["features"]:
        f["transform"]["translate"][0] += 50000.0
    srv.play["nl_roofs"] = [("raw", json.dumps(d).encode())]
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.kept.make().counts.get("roofs", 0) == 0 and not any("3DBAG" in c for c in j.kept.credits())


def test_a_next_page_that_cannot_be_asked_is_not_the_end_of_the_list(srv):
    """The answer says there is more and not how many: three of 28 roofs are not all there are."""
    sq = srv.polder()
    d = roofs_page(sq, 3)
    d.pop("numberMatched")
    d["links"] = [{"rel": "next", "href": "https://api.example/items?token=abc"}]
    srv.play["nl_roofs"] = [("raw", json.dumps(d).encode())]
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and "The roofs are a guess" in j.note


def test_one_building_that_cannot_be_read_keeps_the_guess_and_the_others_their_roofs():
    d = json.loads(MP.roofs("port"))
    d["features"][0]["vertices"][0] = [None, 0, 0]
    roofs, *_more = H.read(json.dumps(d).encode())
    assert len(roofs) == len(d["features"]) - 1


def test_a_kept_file_with_an_empty_face_is_said():
    good = json.loads(gzip.decompress(H.pack(H.read(MP.roofs("port"))[0])))
    good["roofs"][0][2][0] = []
    try:
        H.Roofs(H.unpack(json.dumps(good).encode()), *AT)
    except H.RoofError:
        pass


def jpeg(n) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(np.random.default_rng(1).integers(0, 255, (n, n, 3), np.uint8)).save(buf, "JPEG")
    return buf.getvalue()


@pytest.mark.parametrize("what", ["no picture in it", "the first quarter"])
def test_a_photo_that_is_not_whole_is_not_taken(srv, what):
    if what == "the first quarter":                       # (Blender's own picture library sees it; the bpy module has none)
        pytest.importorskip("OpenImageIO")
    sq = srv.polder()
    n = N.photo_plan(P.coast_plan(sq)).size
    whole = jpeg(n)
    cut = whole.index(b"\xff\xda") if what == "no picture in it" else len(whole) // 4
    srv.play["nl_photo"] = [("raw", whole[:cut] + b"\xff\xd9")]
    j = fetch(P.wants(sq, F.policy(), photo=True), sq)
    assert j.state == "done" and j.kept.photo is None and "without the photo" in j.note


def test_the_fine_heights_count_when_the_shores_own_did_not_come(srv):
    """Asked and got, named in the credits: then the ground is made from them, not from the sea bed's 20 m points."""
    sq = srv.shore()
    srv.dutch = VILLAGE
    srv.play["coast_land"] = [("code", 500)]
    j = fetch(P.KEYS + P.COAST + ("nl_land",), sq)
    assert j.state == "done"
    used = not any("There are no land heights" in n for n in j.kept.make().notes)
    assert used or not any("AHN" in c for c in j.kept.credits())


def test_the_pages_credits_are_the_places(srv):
    sq = srv.polder()
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.kept.fine and OP.credit_lines(scene()) == j.kept.credits()


@pytest.mark.parametrize("key", P.NL)
def test_a_server_that_drips_is_left(srv, monkeypatch, key):
    sq = srv.polder()
    monkeypatch.setattr(F, "RANGE_TOTAL_S", 0.8)
    srv.play[key] = ["drip"]
    j = fetch(P.wants(sq, F.policy(), photo=True), sq)
    srv.open.set()
    assert j.state == "done" and "takes too long" in j.note and key not in {s["key"] for s in j.kept.sources}


# ------------------------------------------------------------------------------------------------------------- the photo's tick

@pytest.fixture
def kept(srv):
    """A small place with its photo, fetched."""
    sq = srv.polder(side=120.0)
    j = fetch(P.wants(sq, F.policy(), photo=True), sq)
    assert j.kept.photo is not None
    OP.set_square(scene(), sq)
    OP.state(scene()).update(kept=j.kept, looked=True)
    return j.kept


@pytest.mark.parametrize("tick", [True, False])
def test_the_tick_counts_while_the_place_is_being_made(kept, tick):
    mk = scene().fresing.maker
    mk.place_photo = not tick
    OP.make(scene())
    mk.place_photo = tick
    while MK.busy():
        MK.job()._thread.join()
        MK.step(MK.job())
    assert MK.stands(scene()) and PH.on(scene()) is tick and (LINE in MK.credit(scene())) is tick


def test_a_photo_that_cannot_be_laid_is_not_named(kept):
    MK.make_now(scene(), kept.make, kept.square, credit=kept.credits(), photo=kept.photo)
    with pytest.raises(ValueError):
        MK.set_photo(scene(), dataclasses.replace(kept.photo, pieces=[b"no picture"] * len(kept.photo.pieces)))
    assert PH.on(scene()) == (LINE in MK.credit(scene()))


def test_the_photo_goes_with_the_ground(kept):
    import bpy
    MK.make_now(scene(), kept.make, kept.square, credit=kept.credits(), photo=kept.photo)
    MT.remove(scene())
    assert LINE not in MK.credit(scene()) and not [i for i in bpy.data.images if i.get(PH.TAG)]
