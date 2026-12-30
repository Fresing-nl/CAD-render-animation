"""Task 0906b: "Railways" in Real place – the tick, its words, and the map's railway as ordinary tracks (core/place_rails.py,
blender/place_rails.py). Invented railways, no network."""

import gzip
import json
import sys
from pathlib import Path

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import maker_rails, maker_rails_view, make_place as MP, maker_terrain as MT, ops_maker_rails, ops_real_place as OP
from fresing_render.blender import place_fetch as F, place_rails as R, rails
from fresing_render.core import mapdata, place_fit as PF, place_rails as C, place_store as P, rail_net as N

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_test_rails as TR  # noqa: E402

DATA = ROOT / "tests" / "data"
CREDIT = ["© OpenStreetMap contributors (openstreetmap.org/copyright)"]


@pytest.fixture(autouse=True)
def app(monkeypatch, tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    monkeypatch.setattr(F, "_temp_root", lambda: str(tmp_path / "temp"))
    monkeypatch.setenv(F.ENV, str(tmp_path / "yes.json"))
    for d in (F._PARTS, F._AT, F._LOOKED, F._BEFORE, F._BAD, OP.S, R._FOUND):
        d.clear()
    F._JOB[0] = MP._JOB[0] = None
    yield
    MP.cancel()
    fresing_render.unregister()


def scene():
    return bpy.context.scene


def kept(name, at=(0.0, 0.0), size=None):
    """A piece of an invented railway as if it had been fetched."""
    from fresing_render.core import geo
    size = size or (TR.SIZE[name],) * 2
    k = P.Kept(P.Square.of(*geo.Local(TR.LAT, TR.LON).ll(*at), *size), mapdata.read(DATA / "rails" / f"{name}.json"))
    a = k.square.area()
    n, m = a.shape
    y, x = np.mgrid[0:n, 0:m] * a.step - (np.array([n, m]) - 1)[:, None, None] * a.step / 2
    k.heights = TR.ground(name, x + at[0], y + at[1])
    k.surface = False
    return k


def make(k):
    return MP.make_now(scene(), R.making(scene(), k), k.square, None, None, CREDIT)


def half_station():
    return OP.test_kept(rails=True)


def tracks():
    return rails.worked(scene()).net.tracks


def kinds():
    return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", "scenes", "materials", "node_groups", "images")}


def test_the_railway_that_ships_is_the_invented_one():
    packed = ROOT / "fresing_render" / "data" / OP.RAILS_MAP
    assert gzip.decompress(packed.read_bytes()) == (DATA / "rails" / "station.json").read_bytes()


# ------------------------------------------------------------------------------------------------------------------ words

@pytest.mark.parametrize("name", TR.NAMES)
def test_the_words_before_are_the_words_after(name):
    k = kept(name)
    found = C.found(k)
    pl = C.ready(k.make(rails=True), rails.SUNK)
    made = C.words(pl.rails)
    assert "Sleepers: a guess" in found and "turnout" in found
    assert found.split(". ")[1] == made.split(". ")[1] and made.startswith(found.split(". ")[0]), (found, made)
    assert all(not t.follow and t.name for t in pl.rails.net.tracks) and pl.rail_cells


def test_what_does_not_fit_is_said_with_the_tracks_names():
    k = kept("country")
    pl = C.ready(k.make(rails=True), rails.SUNK)
    words = [p.words for p in pl.rails.worked.problems]
    assert words and all("'t" not in x and "'w" not in x for x in words) and any("'Track 3'" in x for x in words), words


def test_the_country_is_named_and_what_is_open_is_said():
    k = kept("country", (-400.0, -112.0), (340.0, 260.0))
    assert C.found(k, "NL").endswith("as usual in the Netherlands") and "usual" not in C.found(k)
    pl = C.ready(k.make(rails=True), rails.SUNK)
    said = PF.missing(pl)
    assert any(x.startswith("2 railway bridges left open") for x in said) and "The overhead line is not drawn yet" in said
    assert any(x.startswith("2 level crossings left open: the street stops at the tracks") for x in said)
    assert not any("stops at both ends" in x for x in said)           # (a railway's bridge is not one of the street's)


def test_a_map_without_a_railway():
    k = OP.test_kept()
    assert C.found(k) == "" and C.ready(k.make(rails=True), rails.SUNK).rail_cells is None
    R.look(scene(), k)
    assert R.said(scene(), k) == "The map has no railway here."
    make(k)
    assert rails.collection(scene()) is None and MP.made(scene())["rails"] == "" and MP.changes(scene()) == []


@pytest.mark.parametrize("n, what, words", [
    (1, "pieces of track too short to lay", "1 piece of track too short to lay"), (1, "metro tunnels", "1 metro tunnel"),
    (2, "metro tunnels", "2 metro tunnels"), (3, "railway marked 'disused': no trains, not drawn", "3 railways marked 'disused': no trains, not drawn"),
    (1, "railway marked 'disused': no trains, not drawn", "1 railway marked 'disused': no trains, not drawn")])
def test_one_and_more(n, what, words):
    assert PF._some(n, what) == words


def test_the_line_under_the_tick_and_another_country():
    sc, k = scene(), half_station()
    OP.set_square(sc, k.square)
    assert "real tracks" in R.said(sc, None)
    R.look(sc, k)
    a = R.said(sc, k)
    assert a.startswith("12 tracks") and "usual" not in a
    sc.fresing.maker.place_country = "NL"
    assert R.said(sc, k).endswith("in the Netherlands")
    sc.fresing.maker.place_rails = False
    assert "strip of gravel" in R.said(sc, k)


def test_a_railway_that_cannot_be_read_is_said(monkeypatch):
    def bad(*_a):
        raise ValueError("odd")
    monkeypatch.setattr(C, "found", bad)
    R.look(scene(), k := half_station())
    assert "shows when the place is made" in R.said(scene(), k)


def test_the_dutch_railways_are_asked_for_only_with_the_tick(monkeypatch):
    """Task 0906c gives ``place_store.wants`` a ``rails``: until then it is not passed."""
    asked = []
    monkeypatch.setattr(P, "wants", lambda _sq, _pol, **more: asked.append(more))
    monkeypatch.delattr(P, "RAIL_NL", raising=False)
    R.wants(scene(), None, None)
    monkeypatch.setattr(P, "RAIL_NL", "x", raising=False)
    R.wants(scene(), None, None)
    scene().fresing.maker.place_rails = False
    R.wants(scene(), None, None)
    assert asked == [{}, {"rails": True}, {}]


# -------------------------------------------------------------------------------------------------------------- the tracks

def test_the_tracks_are_the_pages_own(tmp_path):
    sc = scene()
    got = make(half_station())
    assert "12 railway tracks" in got["words"] and MP.changes(sc) == [] and MP.stands(sc)
    assert len(bpy.data.scenes) == 1 and not got["warnings"]
    was = rails.text(sc)
    # a brush stroke on the ground leaves them where the map has them
    maker_rails.refit(sc)
    assert rails.text(sc) == was
    # saved and opened again they are the same
    heights = {i: float(t.height(t.length / 2)[0]) for i, t in rails.worked(sc).tracks.items()}
    path = str(tmp_path / "a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = scene()
    assert rails.text(sc) == was and MP.changes(sc) == []
    assert {i: float(t.height(t.length / 2)[0]) for i, t in rails.worked(sc).tracks.items()} == pytest.approx(heights, abs=1e-3)
    # each can be taken away, and the page asks before it makes the place again
    n = len(tracks())
    maker_rails.remove(sc, "t12")
    assert len(tracks()) == n - 1 and MP.changes(sc) == ["the railway tracks"]


def test_made_again_leaves_nothing_of_the_old_one():
    k = half_station()
    make(k)
    n, was = kinds(), rails.text(scene())
    make(k)
    now = kinds()
    assert rails.text(scene()) == was and now["meshes"] == n["meshes"] and now["collections"] == n["collections"]
    scene().fresing.maker.place_rails = False
    make(k)
    assert rails.collection(scene()) is None and MP.made(scene())["rails"] == ""


@pytest.mark.parametrize("words", ["shapes", "tracks"])
def test_cancel_while_the_railway_is_put_down_leaves_nothing(words):
    sc, k = scene(), half_station()
    before = kinds()
    j = MP.start(sc, R.making(sc, k), k.square)
    j._thread.join()
    if words == "shapes":
        while j.running and j.words != R.WORDS:
            MP.step(j)
    else:
        while j.running and not any(rails.text(s) for s in bpy.data.scenes):
            MP.step(j)
    assert j.running and j.putting
    MP.cancel()
    assert kinds() == before and not rails.text(sc)


def test_tracks_drawn_on_the_bare_floor_are_asked_about():
    sc = scene()
    net = N.Net("").put(N.Track("a", ((-20.0, 0.0), (20.0, 0.0))))
    rails.put(sc, net)
    assert MT.collection(sc) is None and "the railway tracks" in MP.own_things(sc)
    make(half_station())
    assert len(tracks()) == 12


def test_a_turntable_is_drawn_and_shown():
    """A map's turntable is a point on no track: drawing it stopped with "There is no track ''"."""
    k = kept("yard", (-140.0, -80.0), (300.0, 200.0))
    make(k)
    w = rails.worked(scene())
    table = next(p for p in w.net.points if p.at)
    assert len(tracks()) >= 5 and not table.on and maker_rails_view.shape(scene())
    assert ops_maker_rails.label(w, table).startswith("Turntable 1 · Track ")


def test_the_example_of_the_tour_and_the_pc_check():
    sc = scene()
    bpy.ops.fresing.import_step(filepath=str(DATA / "test_crane_a.step"), quality="draft")
    R.example(sc)
    assert R.check_example(sc).startswith("12 tracks")
    assert json.loads(json.dumps(MP.made(sc)))["rails"] == R.check_example(sc)
    maker_rails.remove(sc, "t12")
    with pytest.raises(RuntimeError, match="railway tracks"):
        R.check_example(sc)


def test_worked_out_from_its_text_the_net_is_the_same():
    k = half_station()
    pl = C.ready(k.make(rails=True), rails.SUNK)
    again = N.work(N.from_text(N.to_text(pl.rails.net)))
    for i, t in pl.rails.worked.tracks.items():
        if "/" not in i:
            m = np.linspace(0.0, t.length, 9)
            assert np.abs(t.height(m)[0] - again.tracks[i].height(m)[0]).max() < 0.002


def test_the_tracks_marks_are_not_drawn_on_the_page_real_place(monkeypatch):
    monkeypatch.setattr(maker_rails_view.maker_window, "is_view", lambda _c: True)
    sc = scene()
    sc.fresing.maker.tab = "OUTDOOR"
    assert maker_rails_view._shown(bpy.context)
    OP.state(sc)["open"] = True
    assert not maker_rails_view._shown(bpy.context)
