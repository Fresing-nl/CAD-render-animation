"""Task 0863f: what the second AI's review found (tasks/0863f/REVIEW-2nd.md), each a test that failed before: work that was
lost, numbers that were wrong and read as right, answers that were not whole, the credit beside the far land's. Invented
buildings and servers, no network."""

import dataclasses
import json
import shutil

import numpy as np
import pytest

import bpy
import test_place_0863f_independent as I
from fresing_render.blender import make_place as MK, ops_real_place as OP, place_fetch as F, place_photo as PH
from fresing_render.core import place_nl as N, place_nl_houses as H, place_store as P, real_place, roads as R, terrain as T, workshop as W
from test_place_fetch import app, fetch, only_here, scene, srv  # noqa: F401 (fixtures)

AT, VILLAGE = I.AT, "dyke village"
HOUSE = I.box(-5, -4, 5, 4)


def made(feats, rings, ground=0.0, **more):
    """The place of these outlines with these buildings in the data."""
    m = I.made._new(1)
    for r in rings:
        m.put(r, building="house")
    t = T.Terrain.new(200.0, 200.0, 1.0)
    roofs = H.Roofs(H.unpack(H.pack(H.read(I.answer(feats))[0])), *AT) if feats is not None else None
    return real_place.make(I.M.read(json.dumps(m.data(*AT)).encode()), *AT, 200.0, step=1.0,
                           ground=np.full(t.grid(t.whole())[0].shape, ground), roofs=roofs, **more)


def tops(pl) -> list:
    return [sh.r.level + sh.frame.under_at(*np.mean(sh.poly, axis=0)) + sh.frame.th + pl.zero for sh in W._Topo(pl.workshop).shapes]


def height_words(pl) -> str:
    return " ".join(f"{f.value} {f.words} {f.source}" for f in pl.facts if f.what == "height")


# ------------------------------------------------------------------------------------------- wrong, and it read as right

@pytest.mark.parametrize("first", ["the house", "the neighbour"])
def test_a_neighbours_ground_does_not_move_a_house(first):
    """Its box holds the house's middle, its outline does not: the ground under a house is the one of the roof over it."""
    near = [(-7, -1), (-6, -1), (-6, 5), (1, 5), (1, 6), (-7, 6)]
    names = ("A", "B") if first == "the house" else ("B", "A")
    feats = [I.feature(names[0], [I.flat(HOUSE, 10.0)], 0.0), I.feature(names[1], [I.flat(near, 9.0)], 4.0)]
    pl = made(feats, [HOUSE])
    assert pl.counts["roofs"] == 1 and tops(pl) == pytest.approx([10.0], abs=0.06)


@pytest.mark.parametrize("top", [-7.0, 0.0, 1.0])
def test_a_roof_below_its_floor_is_a_guess(top):
    pl, plain = made([I.feature("a", [I.flat(I.box(-7.5, -4, 7.5, 4), top)])], [I.box(-7.5, -4, 7.5, 4)]), \
        made(None, [I.box(-7.5, -4, 7.5, 4)])
    assert not pl.counts["roofs"] and any(n.startswith("0 of 1 roof from data") for n in pl.notes)
    assert "3DBAG" not in height_words(pl) and tops(pl) == tops(plain)


def test_a_roof_that_is_refused_changes_nothing():
    """Squares of 2 x 2 m at 6 and 11 m, like a chessboard, on ground half a metre up: the guess, and its floor where it was."""
    faces = [I.flat(I.box(x, y, x + 2, y + 2), 6.0 if (x + y + 9) % 4 else 11.0) for x in range(-5, 5, 2) for y in range(-4, 4, 2)]
    pl, plain = made([I.feature("a", faces, 0.5)], [HOUSE]), made(None, [HOUSE])
    assert not pl.counts["roofs"] and [r.level for r in pl.workshop.rooms] == [r.level for r in plain.workshop.rooms]
    assert tops(pl) == tops(plain)


def test_the_limit_of_45_degrees_is_said_at_the_house():
    ring = I.box(-5, -4, 5, 4)
    right = made([I.feature("a", I.gable(-5, -4, 5, 4, 5.0, 9.0))], [ring])                   # 45 degrees: just as it is
    assert right.counts["roofs"] == 1 and "steep" not in height_words(right) and not any("steeper" in n for n in right.notes)
    top = 5.0 + 4.0 * np.tan(np.radians(52))
    steep = made([I.feature("a", I.gable(-5, -4, 5, 4, 5.0, top))], [ring])
    said = height_words(steep)
    assert "52° steep" in said and "45° at most" in said and f"{top - steep.workshop.rooms[0].level:.1f} m high" in said, said
    assert any("1 roof steeper than" in n for n in steep.notes)


def test_a_low_farm_keeps_its_own_roof():
    """Eaves a metre up are no fault of the data: lifted to the lowest the app builds, still its own roof."""
    ring = I.box(-10, -7, 10, 7)
    assert made([I.feature("a", I.gable(-10, -7, 10, 7, 1.2, 8.0))], [ring]).counts["roofs"] == 1


# ------------------------------------------------------------------------------------------------- answers that are not whole

def test_one_entry_that_is_nothing_costs_one_building():
    d = json.loads(I.MP.roofs("port"))
    n = len(d["features"])
    d["features"][3] = None
    odd: list = []
    roofs, _nxt, total, ids = H.read(json.dumps(d).encode(), odd)
    assert len(roofs) == len(ids) == n - 1 and total == n and len(odd) == 1 and "cannot be read" in odd[0]


@pytest.mark.parametrize("grid, good", [("https://www.opengis.net/def/crs/EPSG/0/7415", True), ("EPSG:28992", True), ("", True),
                                        ("https://www.opengis.net/def/crs/EPSG/0/4326", False), ("EPSG:17415", False)])
def test_an_answer_in_another_grid_is_refused(grid, good):
    d = json.loads(I.MP.roofs("port"))
    d["metadata"] = {**(d.get("metadata") or {}), "referenceSystem": grid}
    if good:
        assert H.read(json.dumps(d).encode())[0]
        return
    with pytest.raises(H.RoofError, match="not in the Dutch grid"):
        H.read(json.dumps(d).encode())


def pages(srv, counts, whole):  # noqa: F811
    """The village's buildings on pages: ``counts`` = [(how many, what the page says there are in all)]."""
    d = json.loads(I.MP.roofs(VILLAGE))
    feats, out, at = d["features"][:whole], [], 0
    for k, (many, says) in enumerate(counts):
        p = {**{q: v for q, v in d.items() if q not in ("features", "numberMatched", "links")}, "features": feats[at:at + many],
             "links": [{"rel": "next", "href": f"http://x/items?bbox=1,2,3,4&offset={k + 1}"}] if k + 1 < len(counts) else []}
        if says is not None:
            p["numberMatched"] = says
        out.append(("raw", json.dumps(p).encode()))
        at += many
    srv.play["nl_roofs"] = out


def test_the_roofs_are_asked_for_once_and_only_where_there_are_houses(srv):  # noqa: F811
    sq = srv.polder()
    fetch(P.wants(sq, F.policy()), sq)
    n = len(srv.paths("nl_roofs"))
    F.question(sq, P.wants(sq, F.policy(), air=True))                    # the page, and the photo's tick: not asked again
    fetch(P.wants(sq, F.policy(), air=True), sq)
    assert n == 1 and len(srv.paths("nl_roofs")) == n and srv.paths("nl_photo")
    F._PARTS.clear()
    for how, times in ((("code", 500), 1), (("code", 404), 1), (("code", 503), F.TRIES)):
        srv.play["nl_roofs"] = [how] * times
        n = len(srv.paths("nl_roofs"))
        fetch(P.wants(sq, F.policy()), sq, again=(P.ROOFS,))
        assert len(srv.paths("nl_roofs")) == n + times, "only a busy server is asked again by itself"


def test_a_square_without_a_house_asks_for_no_roofs(srv):  # noqa: F811
    sq = srv.polder()
    d = json.loads(srv.map)
    d["elements"] = [e for e in d["elements"] if "building" not in e.get("tags", {})]
    srv.map = json.dumps(d).encode()
    want = P.wants(sq, F.policy())
    j = fetch(want, sq)
    assert j.state == "done" and not j.note and P.ROOFS in want and not srv.paths("nl_roofs")
    k = P.load(j.kept.folder)
    assert not k.missing(want) and k.make().counts.get("buildings", 0) == 0 and not any("roofs" in n for n in k.make().notes)


def test_a_total_that_the_next_page_leaves_out_still_counts(srv):  # noqa: F811
    sq = srv.polder()
    pages(srv, [(5, 10), (1, None)], 6)
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and "stopped before it was done (6 of 10 buildings)" in j.note
    assert j.kept.roofs is None and j.kept.missing(P.NL[:2]) == (P.ROOFS,)
    again = P.load(j.kept.folder)                                        # opened later: the reason is still there
    assert any("did not come" in n and "6 of 10" in n for n in again.make().notes) and again.missing([P.ROOFS])


def test_a_few_too_few_are_said(srv, monkeypatch):  # noqa: F811
    monkeypatch.setattr(F, "ROOFS_LEAST", 0.8)                           # (the village has not a hundred houses)
    sq = srv.polder()
    pages(srv, [(6, 7)], 6)
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and any("It counts 7: 1 did not come" in n for n in j.kept.make().notes)


def test_the_places_report_names_the_roofs_service(srv):  # noqa: F811
    """One line for the first try on a real place: who was asked, how many, and what was not as expected."""
    sq = srv.polder()
    d = json.loads(I.MP.roofs(VILLAGE))
    d["features"][2]["vertices"] = "?"
    srv.play["nl_roofs"] = [("raw", json.dumps(d).encode())]
    j = fetch(P.wants(sq, F.policy()), sq)
    n = len(d["features"])
    line = next(x for x in P.load(j.kept.folder).make().notes if x.startswith("The true roofs were asked of"))
    assert f"{n} buildings, {n - 1} of them with a roof" in line and "First thing not as expected: building" in line, line


@pytest.mark.parametrize("code, login", [(404, False), (500, False), (403, True)])
def test_a_page_with_a_fault_is_no_login(code, login):
    job = type("J", (), {"policy": P.Policy()})()
    with pytest.raises(F.Refused) as e:
        F._good(job, "nl_roofs", code, {"content-type": "text/html"}, b"<html>no</html>")
    assert ("log-in" in str(e.value)) == login


def test_a_shores_place_says_that_its_roofs_are_a_guess(srv):  # noqa: F811
    sq = srv.shore()
    srv.dutch = VILLAGE
    srv.play["nl_roofs"] = [("code", 500)]
    j = fetch(P.KEYS + P.COAST + ("nl_land", P.ROOFS), sq)
    assert j.state == "done" and j.kept.coast is not None
    assert any("The true roofs did not come" in n for n in P.load(j.kept.folder).make().notes)


def test_the_photos_pieces_go_by_their_number(srv):  # noqa: F811
    sq = P.Square.of(srv.polder().lat, srv.polder().lon, 1400.0)
    plan = N.photo_plan(P.coast_plan(sq))
    assert len(plan.boxes) >= 4
    names = [f"nl_photo-{i + 1:03d}-{i:08x}.jpg" for i in range(len(plan.boxes))]
    lines = [{"name": n, "bytes": 1} for n in names]
    s = {"key": P.PHOTO, "files": [lines[1], lines[0], *lines[2:]]}
    assert P._plausible(s) and P.there(sq, s) and P._pieces(sq, [f["name"] for f in s["files"]]) == names
    assert not P.there(sq, {**s, "files": lines[1:]}), "a piece is gone: it is asked for again"
    assert not P._plausible({**s, "files": [lines[0], {"name": "nl_photo-001-ffffffff.jpg", "bytes": 1}]})


# --------------------------------------------------------------------------------------------------------------- lost work

def stand(srv, sq):  # noqa: F811
    """The place made with its photo, as the page does it."""
    sc = scene()
    OP.set_square(sc, sq)
    sc.fresing.maker.place_air = True
    j = fetch(P.wants(sq, F.policy(), air=True), sq)
    OP.state(sc).update(kept=j.kept, looked=True)
    MK.make_now(sc, j.kept.make, sq, credit=j.kept.credits(), photo=j.kept.photo)
    assert PH.on(sc) and I.LINE in MK.credit(sc)
    return j


@pytest.mark.parametrize("how", [("code", 500), "half", "html"], ids=str)
def test_get_it_again_never_leaves_less(srv, how):  # noqa: F811
    sq = srv.polder()
    j = fetch(P.wants(sq, F.policy(), air=True), sq)
    was = {f["name"]: f["sha256"] for s in P.read(j.kept.folder)["sources"] for f in s["files"]}
    for key in P.NL:
        srv.play[key] = [how]
    j = fetch(P.wants(sq, F.policy(), air=True), sq, again=True)
    assert j.state == "done" and j.note.count("What was there of it stays") == 3
    now = P.read(j.kept.folder)["sources"]
    assert {f["name"]: f["sha256"] for s in now for f in s["files"]} == was and P.look(j.kept.folder, sq, P.NL)
    k = P.load(j.kept.folder)
    assert k.fine and k.roofs is not None and k.photo is not None


def test_a_second_place_leaves_the_first_ones_photo(srv):  # noqa: F811
    sq, sc = srv.polder(), scene()
    stand(srv, sq)
    other = P.Square.of(sq.lat + 0.003, sq.lon, 120.0)
    OP.set_square(sc, other)
    j = fetch(P.KEYS, other)
    OP._fetched(j)
    assert MK.stands(sc) and PH.on(sc) and I.LINE in MK.credit(sc)


def test_the_photo_comes_back_from_the_project_alone(srv, tmp_path):  # noqa: F811
    sq = srv.polder()
    j = stand(srv, sq)
    where = str(tmp_path / "elsewhere" / "p.blend")
    (tmp_path / "elsewhere").mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=where)
    scene().fresing.maker.place_air = False
    assert not PH.on(scene()) and I.LINE not in MK.credit(scene())
    bpy.ops.wm.save_as_mainfile(filepath=where)
    for f in {j.kept.folder, F.folder(scene())} - {""}:
        shutil.rmtree(f, ignore_errors=True)
    for d in (F._AT, F._LOOKED, OP.S):
        d.clear()
    bpy.ops.wm.open_mainfile(filepath=where)
    assert not PH.on(scene()) and OP.kept(scene()) is None
    scene().fresing.maker.place_air = True
    assert PH.on(scene()) and I.LINE in MK.credit(scene())
    im = next(i for i in bpy.data.images if i.get(PH.TAG))
    assert len(im.packed_files) == len(im.tiles)
    from fresing_render.blender import maker_terrain as MT
    scene().fresing.maker.place_air = False
    MT.remove(scene())
    PH.clear()
    assert not [g for g in bpy.data.node_groups if g.get(PH.TAG)] and not [i for i in bpy.data.images if i.get(PH.TAG)]


# --------------------------------------------------------------------------------------------- the border, streets, the sum

def test_inside_an_enclave_nothing_dutch_is_asked():
    """Belgian ground with Dutch ground all round it, too large for the border to be near its middle."""
    with open(P.os.path.join(P.os.path.dirname(P.__file__), "..", "data", N.BORDER_FILE), encoding="utf-8") as fh:
        ring = np.array(json.load(fh)["enclaves"][29], float)
    x, y = ring.min(0) + (860.0, 730.0)
    at = [float(v) for v in N.from_rd(x, y)]
    for side in (50.0, 60.0):
        assert not set(P.wants(P.Square.of(*at, side), None, air=True)) & set(P.NL)


def test_a_street_outside_the_netherlands_stays_as_it_was():
    """Only a road that says so (a Dutch place's) stays near the ground on its way in."""
    t = T.Terrain.new(200.0, 100.0, 1.0)
    X, _Y = t.grid(t.whole())
    t.base[:] = np.maximum(4.0 - 0.08 * (X + 80.0), 0.0)
    road = R.new("road", [(-80, 0), (80, 0)], id="r", pins=((0, 4.0), (1, 0.0)), max_grade=0.08)
    s, _xy, g, z = R.profile(t, road)
    k = int(np.abs(s - 49.69).argmin())
    assert z[k] == pytest.approx(2.012, abs=0.03)                        # (as 0863c makes it)
    s, _xy, g, z = R.profile(t, dataclasses.replace(road, close=True))
    assert z[k] == pytest.approx(0.294, abs=0.06)
    assert R.Road(**{k: v for k, v in R._settings(road).items() if k != "close"}).close is False


def every_credit() -> list:
    return P.credit_lines([{"credit": P.BY_KEY[k].credit, "link": P.BY_KEY[k].link}
                           for k in ("map", "heights", "nl_land", "nl_roofs", "coast_bed", "nl_photo", "photo")])


@pytest.mark.parametrize("size", [(1920, 1080), (1400, 788), (3840, 2160), (1080, 1920), (800, 450)])
def test_every_credit_fits_with_a_users_note(size):
    own = ["Fresing · concept, not for construction"]
    text = MK.note(every_credit(), *size, 0.05, own)[0]
    flat = " ".join(text.split())
    assert len(text.encode()) <= MK.NOTE_MOST and own[0] in flat
    for name in ("OpenStreetMap contributors", "DLR e.V.", "Airbus Defence and Space GmbH 2014-2018", "AHN", "tudelft3d and 3DGI",
                 "Rijkswaterstaat", "Beeldmateriaal Nederland"):
        assert name in flat, name
    assert "ESA WorldCover 2021, modified Copernicus Sentinel data" in flat or "by ESA WorldCover consortium" in flat
    assert " ".join(MK.note(every_credit()[:1] + every_credit()[2:4], *size)[0].split()).count("(") >= 2, "whole where there is room"


def test_the_folders_text_has_every_credit_whole(srv):  # noqa: F811
    sq = srv.polder()
    j = fetch(P.wants(sq, F.policy(), air=True), sq)
    with open(P.os.path.join(j.kept.folder, P.CREDITS_TXT), encoding="utf-8-sig") as fh:
        text = fh.read()
    assert text.count("creativecommons.org/licenses/by/4.0/") >= 2 and "a little darker" in text and P.BY_KEY["heights"].credit in text


def test_whose_data_shows_by_what_is_drawn():
    sc = scene()
    top, sub = bpy.data.collections.new("place"), bpy.data.collections.new("inside")
    top.children.link(sub)
    none = bpy.data.objects.new("no plants", bpy.data.meshes.new("empty"))
    top.objects.link(none)
    assert not MK._draws(top)                                            # plants that were all taken away
    me = bpy.data.meshes.new("one")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    sub.objects.link(bpy.data.objects.new("house", me))
    assert MK._draws(top) and sc is not None                             # drawn in a collection inside it
    sub.hide_render = True
    assert not MK._draws(top)


def test_the_two_photos_have_a_tick_each():
    mk = scene().fresing.maker
    sq = P.Square.of(*[float(v) for v in N.from_rd(130000, 480000)], 600.0)
    mk.place_far = mk.place_photo = mk.place_air = False
    assert not {P.PHOTO, "photo"} & set(OP.wants(scene(), sq))
    mk.place_air = True
    assert P.PHOTO in OP.wants(scene(), sq) and "photo" not in OP.wants(scene(), sq)
    mk.place_air, mk.place_far, mk.place_photo = False, True, True
    assert "photo" in OP.wants(scene(), sq) and P.PHOTO not in OP.wants(scene(), sq)


def test_every_source_is_named_whole_in_a_picture():
    """Task 0863f: Blender writes 511 bytes of the text and no more – with six sources the photo's maker was cut off."""
    for keys in ([s for s in P.ALL_KEYS if s not in (*P.COAST, P.RAIL_NL)], [s for s in P.ALL_KEYS if s not in P.COAST], [s for s in P.ALL_KEYS if s not in ("heights", "nl_land")]):
        lines = P.credit_lines([{"credit": P.BY_KEY[k].credit, "link": P.BY_KEY[k].link} for k in keys])
        for w, h, above, own in ((1400, 788, 0.0, ()), (1920, 1080, 0.18, ()), (320, 180, 0.1, ()), (3840, 2160, 0.0, ["My words " * 30])):
            text = MK.note(lines, w, h, above, own)[0]
            assert len(text.encode()) <= MK.NOTE_MOST
            flat = " ".join(text.split())
            # (with the railways, task 0906c, all of them whole are more than Blender writes: the longest gives its makers' names)
            much = own or P.RAIL_NL in keys and "heights" in keys
            assert all(P.BY_KEY[k].credit in flat or much and P.BY_KEY[k].short and P.BY_KEY[k].short in flat for k in keys), flat
            assert own or P.RAIL_NL not in keys or sum(P.BY_KEY[k].credit not in flat for k in keys) <= 1, flat
            assert "openstreetmap.org/copyright" in flat and "docs.3dbag.nl/en/copyright" in flat
    assert MK.note(["My words"], 1920, 1080)[0] == "My words"
