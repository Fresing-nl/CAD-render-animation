"""Task 0863f: the true roofs of a place in the Netherlands (core/place_nl_houses.py). The buildings are made up
(``tools/make_test_polder.py``), in the form of the 3DBAG's service. No network, no Blender."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_polder as MP  # noqa: E402
from fresing_render.core import mapdata as M, place_nl_houses as H, real_houses, real_place, workshop as W  # noqa: E402


def place(name, roofs=True, data=None):
    r = H.Roofs(H.unpack(H.pack(H.read(data or MP.roofs(name))[0])), *MP.AT[name]) if roofs else None
    side = MP.SIDE[name]
    from fresing_render.core import terrain as T
    t = T.Terrain.new(side, side, 1.0)
    x, y = t.grid(t.whole())
    return real_place.make(M.read(json.dumps(MP.street_map(name)).encode()), *MP.AT[name], side, step=1.0,
                           ground=MP.truth(name, x, y), roofs=r)


@pytest.fixture(scope="module")
def both():
    return {n: place(n) for n in MP.AT}


def rooms_of(pl, b):
    """The rooms on an invented building."""
    ws = pl.workshop
    out = []
    for r in ws.rooms:
        c = np.mean([ws.nodes[q] for q in r.nodes], axis=0)
        if MP._inside(np.array([c[0]]), np.array([c[1]]), b.ring)[0] or np.hypot(c[0] - b.x, c[1] - b.y) < 3:
            out.append(r)
    return out


@pytest.mark.parametrize("name", list(MP.AT))
def test_each_building_gets_its_own_roof(both, name):
    pl = both[name]
    want = {"flat": "flat", "gable": "pitched", "hip": "hipped", "mono": "mono", "pyramid": "hipped"}
    for b in MP.buildings(name):
        got = rooms_of(pl, b)
        assert sorted(r.roof for r in got) == sorted(want[p.roof] for p in b.parts), b
    assert pl.counts["roofs"] == pl.counts["buildings"] == len(MP.buildings(name))
    n = len(MP.buildings(name))
    assert f"{n} of {n} roofs from data" in pl.notes


@pytest.mark.parametrize("name", list(MP.AT))
def test_the_roofs_lie_where_the_data_has_them(both, name):
    """Every room's roof against the true one: under 0.35 m off on average, except where it is steeper than can be built."""
    pl = both[name]
    T = W._Topo(pl.workshop)
    for b in MP.buildings(name):
        faces = [([np.array(f)[:, :2]], H._plane(np.array(f, float))) for f in b.planes()]
        steep = any(np.hypot(*p[:2]) > 1.0 for _r, p in faces)
        base = float(MP.truth(name, b.x, b.y))
        off, n = 0.0, 0
        for r in rooms_of(pl, b):
            sh = next(s for s in T.shapes if s.r.id == r.id)
            pts = H._samples(np.array(sh.poly))
            true = np.full(len(pts), -99.0)
            for rings, (a, bb, c) in faces:
                k = MP._inside(pts[:, 0], pts[:, 1], rings[0])
                true[k] = np.maximum(true[k], a * pts[k, 0] + bb * pts[k, 1] + c)
            z = np.array([sh.frame.under_at(x, y) + sh.frame.th for x, y in pts]) + r.level + pl.zero - base
            k = true > -90
            off, n = off + np.abs(z - true)[k].sum(), n + k.sum()
        assert off / n < (2.5 if b.tags["building"] == "church" else 1.0 if steep else 0.35), (b, off / n)


def test_what_it_says_of_a_house(both):
    pl = both["dyke village"]
    f = [x for x in pl.facts if x.source == "roofs"]
    assert {x.what for x in f} == {"height", "roof"} and any("in 2 parts" in x.words for x in f)
    assert not [x for x in pl.facts if x.what in ("height", "roof") and x.source == "guess" and "House" in x.piece]
    assert any("steeper than the Workshop tab builds" in n for n in pl.notes)
    assert not [p for p in W.check(pl.workshop) if p.stops]


def test_a_house_the_data_does_not_know_keeps_the_guess():
    d = json.loads(MP.roofs("port"))
    d["features"] = d["features"][:4]
    some, none = place("port", data=json.dumps(d).encode()), place("port", roofs=False)
    assert some.counts["roofs"] == 4 and "4 of 10 roofs from data; the others are a guess: 6 not in the data" in some.notes
    key = lambda pl: [(r.roof, r.eaves, r.pitch) for r in pl.workshop.rooms]  # noqa: E731
    assert key(some)[-5:] == key(none)[-5:] and "roofs" not in none.counts and not any("roofs" in n for n in none.notes)


def test_a_shape_no_roof_is_like_keeps_the_guess():
    ring = np.array([(0, 0), (20, 0), (20, 20), (0, 20)], float)
    rng = np.random.default_rng(1)
    x = np.arange(0, 20, 2.0)
    faces = [H._Face([q := np.array([(a, b), (a + 2, b), (a + 2, b + 2), (a, b + 2)], float)], (0.0, 0.0, float(rng.uniform(3, 25))),
                     q.min(0), q.max(0), 4.0, 0.0) for a in x for b in x]
    roofs = H.Roofs([], 53.0, 3.6)
    roofs.faces, roofs.lo, roofs.hi = faces, np.array([f.lo for f in faces]), np.array([f.hi for f in faces])
    h = real_houses.House(SimpleNamespace(kind="building", tags={}, what="house", id="w"), ring, "square", ring)
    h.rooms = [(ring, False)]
    n = H.fit([h], roofs)
    assert n["unlike"] == 1 and not h.fits and h.rooms[0][0] is ring


def test_the_houses_come_page_after_page():
    a, nxt, total, ids = H.read(MP.roofs("dyke village", None, 0, 15, "https://x.example/items?limit=15"))
    assert len(a) == len(ids) == 15 and total == 40
    q = H.query(1, 2, 3, 4)
    assert H.next_page("https://a.example/" + q, "http://b.example/z?bbox=1,2,3,4&offset=15") == "https://a.example/" + q.partition(
        "?")[0] + "?bbox=1,2,3,4&offset=15", "never another server than the one that was asked"
    for bad in ("https://evil.example/", "", "?offset=3", "x?bbox=1 2", "x?bbox=1\r\nHost: y", "x?bbox=" + "1" * 600):
        assert H.next_page(q, bad) == ""
    b, nxt, *_t = H.read(MP.roofs("dyke village", None, 30, 15, "x"))
    assert len(b) == 10 and nxt == "" and not {r.id for r in a} & {r.id for r in b}


def test_kept_small_and_the_same_every_time():
    roofs = H.read(MP.roofs("dyke village"))[0]
    a = H.pack(roofs)
    assert a == H.pack(roofs[::-1]) == H.pack(roofs + roofs[:3]) and len(a) < 4000
    back = {r.id: r for r in H.unpack(a)}
    for r in roofs:
        assert r.ground == back[r.id].ground
        assert all(np.abs(p - q).max() < 0.006 for f, g in zip(r.faces, back[r.id].faces) for p, q in zip(f, g))
    assert H.unpack(H.pack([])) == []


def _broken():
    good = MP.roofs("port")

    def change(fn):
        e = json.loads(good)
        fn(e)
        return json.dumps(e).encode()
    yield from (b"", b"[]", b"null", b"{}", b"42", good[:-20], good[:500], b"\x1f\x8b\x08\x00abc", b"[" * 100000, b"\xff\xfe{}",
                b'{"features": 3}', b'{"features": [3]}', b'{"features": [{}]}')
    yield change(lambda e: [f.update(vertices="abc") for f in e["features"]])


def _one_broken():
    d = json.loads(MP.roofs("port"))
    first = next(iter(d["features"][0]["CityObjects"]))
    yield lambda f: f.update(vertices=[[0, 0, 0]])
    yield lambda f: f.update(vertices="abc")
    yield lambda f: f["transform"].update(scale=[1])
    yield lambda f: f["CityObjects"][first + "-0"]["geometry"][1].update(boundaries=5)
    yield lambda f: f["CityObjects"][first + "-0"]["geometry"][1].update(lod="LoD2")
    yield lambda f: f["vertices"][0].__setitem__(0, 1e999)


@pytest.mark.parametrize("fn", list(_one_broken()))
def test_one_broken_building_is_left_out_alone(fn):
    d = json.loads(MP.roofs("port"))
    fn(d["features"][0])
    roofs, _n, _t, ids = H.read(json.dumps(d).encode())
    assert len(roofs) == len(ids) - 1


def test_a_small_answer_that_unpacks_to_very_much_is_refused_soon():
    import gzip
    with pytest.raises(H.RoofError):
        H.read(gzip.compress(b" " * (H.PAGE_MOST + 1000) + b"{}"))


@pytest.mark.parametrize("data", list(_broken()), ids=lambda b: repr(b[:12]) + str(len(b)))
def test_a_broken_answer_is_said_and_never_a_crash(data):
    with pytest.raises(H.RoofError, match="cannot be read"):
        H.read(data)
    with pytest.raises(H.RoofError, match="cannot be read"):
        H.unpack(data)


def test_buildings_without_a_roof_are_no_fault():
    d = json.loads(MP.roofs("port"))
    for f in d["features"][:3]:
        for o in f["CityObjects"].values():
            o["geometry"] = []
    d["features"][3]["CityObjects"] = {}
    roofs, _n, total, ids = H.read(json.dumps(d).encode())
    assert len(roofs) == 6 and len(ids) == total == 10
    assert H.read(b'{"type": "FeatureCollection", "features": [], "numberMatched": 0}') == ([], "", 0, [])


def test_the_ground_is_the_buildings_own_floor_when_the_number_is_missing():
    d = json.loads(MP.roofs("port"))
    for f in d["features"]:
        for o in f["CityObjects"].values():
            o.pop("attributes", None)
    a, b = H.read(json.dumps(d).encode())[0], H.read(MP.roofs("port"))[0]
    assert [r.ground for r in a] == pytest.approx([r.ground for r in b], abs=0.002)
