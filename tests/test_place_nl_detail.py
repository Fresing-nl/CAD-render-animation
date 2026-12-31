"""Task 0863f: the Netherlands in detail – which squares lie in it, the ground inland from the fine heights, the photo from
above, kept beside the project. Everything is made up (``tools/make_test_polder.py``; it lies in the open sea). No network."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_polder as MP  # noqa: E402
from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import place_nl as N  # noqa: E402
from fresing_render.core import place_store as P  # noqa: E402
from fresing_render.core.roads import roads  # noqa: E402

_made: dict = {}


def answers(name="dyke village", side=None, photo=True, land=True) -> list:
    """The invented servers' answers as the fetch keeps them."""
    key = (name, side)
    if key not in _made:
        sq = MP.square(name, side)
        plan = P.coast_plan(sq)
        files, sizes = {}, {}
        for i, a in enumerate(plan.land_addresses()):
            d = MP.dtm(name, *MP.boxes_of(a.partition("?")[2]))
            files[f"nl_land-{i + 1}.zip"], sizes[f"nl_land-{i + 1}.zip"] = P.Pieces(len(d), [(0, d)]).to_bytes(), len(d)
        pics = {f"nl_photo-{i + 1:03d}.jpg": MP.photo(name, *MP.boxes_of(q[1:]))
                for i, q in enumerate(N.photo_plan(plan).queries())}
        raw = json.dumps(MP.street_map(name)).encode()
        _made[key] = (sq, P.map_got(raw, M.read(raw), "made up"), P.got("nl_land", files, origin="made up", sizes=sizes),
                      P.got("nl_photo", pics, origin="made up"))
    sq, m, la, ph = _made[key]
    return sq, [m] + [la] * land + [ph] * photo


# -------------------------------------------------------------------------------------------------- where the country ends

@pytest.mark.parametrize("words,at,side,there", [
    ("a town", (52.011, 4.357), 1000, True), ("a dyke", (51.883, 4.638), 2000, True), ("an island", (53.05, 4.75), 1000, True),
    ("the sea", (53.0, 3.6), 1000, True), ("the parts of Baarle", (51.443, 4.930), 1000, False),
    ("half in Belgium", (51.2130, 3.8200), 1000, False), ("on the German border", (51.8645, 6.487), 1000, False),
    ("Antwerp", (51.22, 4.40), 1000, False), ("Aachen", (50.77, 6.09), 1000, False), ("the ocean", (44.0, -30.0), 500, False),
    ("the other side of the world", (-52.0, -175.0), 500, False), ("the pole", (89.0, 5.0), 500, False)])
def test_only_a_square_that_lies_in_the_country_altogether(words, at, side, there):
    assert N.whole(*at, float(side), float(side)) is there
    sq = P.Square.of(*at, side) if abs(at[0]) < 85 else None
    if sq is not None:
        want = P.wants(sq, None, air=True)
        assert (set(P.NL) <= set(want)) is there and P.has_photo(sq) is there
        if not there:
            assert want == P.KEYS or want == P.KEYS + P.COAST


def test_a_bigger_square_reaches_the_border():
    """The same spot, 400 m from the border: a small square is Dutch, a big one is not."""
    a, _b = N._border()[1:]
    x, y = a[len(a) // 3]
    for turn in range(16):
        w = np.exp(1j * turn * np.pi / 8) * 500
        lat, lon = N.from_rd(x + w.real, y + w.imag)
        if N.whole(float(lat), float(lon), 100.0, 100.0):
            break
    else:
        raise AssertionError("no spot beside the border")
    assert not N.whole(float(lat), float(lon), 1500.0, 1500.0)


def test_the_photo_is_asked_for_only_when_it_is_wanted_and_never_past_the_organisations_servers():
    sq = MP.square("dyke village")
    assert P.PHOTO not in P.wants(sq) and P.PHOTO in P.wants(sq, None, air=True) and "nl_land" in P.wants(sq)
    own = {k: "https://maps.example/" for k in P.KEYS}
    assert P.wants(sq, P.Policy("on", own), air=True) == P.KEYS and not P.has_photo(sq, P.Policy("on", own))
    assert P.wants(sq, P.Policy("on", {**own, "nl_land": "https://maps.example/"}), air=True) == P.KEYS + ("nl_land",)
    rows = P.table(None, P.wants(sq, None, air=True))
    assert [r["key"] for r in rows][-1] == P.PHOTO and \
        [r["host"] for r in rows if r["key"] in P.NL] == ["service.pdok.nl", "api.3dbag.nl", "service.pdok.nl"]
    plan = P.coast_plan(sq)
    assert all(P.allowed(a, "nl_land") for a in plan.land_addresses())
    assert all(P.allowed(N.PHOTO_SOURCE.address + q, P.PHOTO) for q in N.photo_plan(plan).queries())
    assert P.expect(sq, P.wants(sq, None, air=True)).mb > P.expect(sq, P.wants(sq)).mb > P.expect(sq, P.KEYS).mb


# ------------------------------------------------------------------------------------------------------- the ground inland

def test_the_dyke_the_ditches_and_the_mound_are_in_the_ground():
    sq, gots = answers()
    k = P.assemble(sq, gots)
    assert k.fine and not k.surface and k.coast is None
    a = sq.area()
    X, Y = np.meshgrid(a.x0 + np.arange(a.nx) * a.step, a.y0 + np.arange(a.ny) * a.step)
    z = k.heights

    def at(x, y):
        return float(z[int(round((y - a.y0) / a.step)), int(round((x - a.x0) / a.step))])
    assert at(-90, float(MP.dyke(-90))) == pytest.approx(5.2, abs=0.1)                      # its crest
    assert at(-90, float(MP.dyke(-90)) + 30) < -1.0 and at(MP.TERP[0], MP.TERP[1] - 18) == pytest.approx(1.2, abs=0.1)
    ditch = [float(z[(np.abs(X - x) < 1.2) & (np.abs(Y - 210) < 8)].min()) for x in (-200, -150, -100)]
    assert max(ditch) < -2.0                                                                # a ditch 1.4 m wide is there
    known = np.isfinite(MP.land("dyke village", X, Y))
    assert np.abs(z - MP.truth("dyke village", X, Y))[known].mean() < 0.03
    assert np.isfinite(z).all() and any("no measured height (21 %" in n for n in k.notes)
    under = np.zeros(z.shape, bool)
    for b in MP.buildings("dyke village"):
        under |= MP._inside(X, Y, b.ring)
    assert np.abs(z - MP.truth("dyke village", X, Y))[under].max() < 1.0                    # under a house: as round it


def test_the_place_on_it_streets_and_water_still_join():
    sq, gots = answers()
    pl = P.assemble(sq, gots).make()
    assert pl.counts["buildings"] == 40 and pl.counts["roads"] == 4
    run = {id(r): pl.zero + r.z_centre(np.linspace(0, r.line().length, 60)) for r in roads(pl.terrain)}
    road = max(roads(pl.terrain), key=lambda r: run[id(r)].min())                           # (Dyke Road)
    s = np.linspace(20, road.line().length - 20, 40)
    assert np.abs(pl.zero + road.z_centre(s) - 5.2).max() < 0.35                                      # the road runs on the crest
    main = max(roads(pl.terrain), key=lambda r: np.ptp(run[id(r)]))                         # (Main Street)
    s = np.linspace(0, main.line().length, 60)
    zs = pl.zero + main.z_centre(s)
    assert zs.max() > 4.5 and zs.min() < 0.2 and np.abs(np.diff(zs) / np.diff(s)).max() < 0.16   # … and the ramp leads down


def test_heights_that_say_nothing_fall_back_to_the_30_m_ones():
    p = N.plan(*MP.AT["dyke village"], 200.0)
    z, notes = N.inland(p, np.full(p.area.shape, np.nan))
    assert z is None and "30 m heights are used" in notes[0]
    few = np.full(p.area.shape, np.nan)
    few[:5] = 1.0
    assert N.inland(p, few)[0] is None
    z, notes = N.inland(p, np.full(p.area.shape, 12000.0))
    assert z is None and "30 m heights" in notes[0]
    half = np.full(p.area.shape, 2.0)
    half[:, : half.shape[1] // 2] = np.nan
    z, notes = N.inland(p, half)
    assert np.allclose(z, 2.0) and "%" in notes[0]


# -------------------------------------------------------------------------------------------------------------- the photo

@pytest.mark.parametrize("side,pixel", [(300, 0.25), (1000, 0.25), (2000, 0.25), (3500, 0.5), (4000, 0.5)])
def test_the_photos_pieces_cover_the_place(side, pixel):
    p = N.plan(52.01, 4.36, float(side))
    ph = N.photo_plan(p)
    assert ph.pixel == pixel and ph.size <= 2500 and ph.columns <= 10 and len(ph.boxes) == ph.columns * ph.rows
    assert ph.boxes[0][0] <= p.rect[0] and ph.boxes[-1][2] >= p.rect[2] and ph.boxes[-1][3] >= p.rect[3]
    s, an, dx, dy = ph.turn
    x = np.linspace(-side / 2, side / 2, 9)
    X, Y = np.meshgrid(x, x)
    u = (X + 1j * Y) * s * np.exp(1j * an) + dx + 1j * dy
    gx, gy = p.to_file(X, Y)
    metres = ph.size * ph.pixel
    assert np.abs((gx - p.rect[0] + 1j * (gy - p.rect[1])) / metres - u).max() * metres < 0.02


def test_a_jpeg_is_looked_at_before_it_is_kept():
    good = MP.photo("port", (0, 0, 40, 20), 40, 20)
    assert N.jpeg_size(good) == (40, 20)
    for bad in (b"", b"\xff\xd8", good[:len(good) // 2], b"\x89PNG" + good, b"<?xml version='1.0'?>", good[:-2],
                b"\xff\xd8" + b"\xff" * 50 + b"\xff\xd9", b"\xff\xd8\xff\xe0\x00\x00\xff\xd9"):
        assert N.jpeg_size(bad) == (0, 0)


# --------------------------------------------------------------------------------------------- kept beside the project

def test_kept_and_read_again_without_a_network(tmp_path):
    sq, gots = answers("port", 200.0)
    folder = P.write(str(tmp_path / "x_place"), sq, gots, "1.0")
    k = P.load(folder)
    assert k.photo is not None and [len(b) for b in k.photo.pieces] == [f["bytes"] for f in gots[2].about["files"]]
    assert k.credits() == ["© OpenStreetMap contributors (openstreetmap.org/copyright)", "Land heights: AHN (ahn.nl)"]
    assert k.credits(photo=True)[-1] == "Photo from above: Beeldmateriaal Nederland (pdok.nl)"
    text = (tmp_path / "x_place" / "CREDITS.txt").read_text("utf-8-sig")
    assert "CC BY 4.0" in text and "AHN" in text and "summer 2025" in text
    assert k.missing(P.wants(sq, None, air=True)) == ("heights", "cover", "nl_roofs") and k.missing(("map", "nl_land")) == ()
    P.write(folder, sq, gots[:2], "1.0")                          # the photo is not wanted any more: its files go
    assert not list((tmp_path / "x_place").glob("*.jpg")) and P.load(folder).photo is None
    P.remove(folder)
    assert not (tmp_path / "x_place").exists()


def test_a_list_with_other_pictures_in_it_is_refused(tmp_path):
    sq, gots = answers("port", 200.0)
    folder = Path(P.write(str(tmp_path / "x_place"), sq, gots, "1.0"))
    d = json.loads((folder / P.PLACE_JSON).read_text("utf-8"))
    d["sources"][-1]["files"][0]["name"] = "picture.exe"
    (folder / P.PLACE_JSON).write_text(json.dumps(d), "utf-8")
    with pytest.raises(P.PlaceStoreError, match="cannot be right"):
        P.load(str(folder))
    d["sources"][-1]["files"] = []
    (folder / P.PLACE_JSON).write_text(json.dumps(d), "utf-8")
    assert P.load(str(folder)).photo is None


def test_the_border_file_says_whose_it_is():
    d = json.loads((ROOT / "fresing_render" / "data" / N.BORDER_FILE).read_text("utf-8"))
    assert "Kadaster" in d["source"] and "CC BY 4.0" in d["licence"]
    assert "nl_border.json" in (ROOT / "THIRD-PARTY-NOTICES.md").read_text("utf-8")




def test_far_from_every_measured_height_the_30_m_ones_are_used():
    """A corner the service has nothing of: no smooth sheet over a quarter of the square, and it is said and named."""
    sq, gots = answers()
    p = P.coast_plan(sq)
    z = np.full(p.area.shape, 2.0)
    n = int(N.UNKNOWN / p.area.step)
    if min(z.shape) <= n + 70:
        z = np.full((n + 110, n + 110), 2.0)
        p = __import__("types").SimpleNamespace(area=__import__("types").SimpleNamespace(shape=z.shape, step=p.area.step))
    z[:, 60:] = np.nan
    asked = []

    def coarse():
        asked.append(1)
        return np.full(z.shape, 7.0)
    real, N._numbers = N._numbers, lambda land, *_a: land
    try:
        got, notes = N.inland(p, z, coarse)
        near, words = N.inland(p, np.where(np.isnan(z), 2.0, z), coarse)
    finally:
        N._numbers = real
    assert asked == [1] and got[0, -1] == 7.0 and got[0, 0] == 2.0 and 2.0 < got[5, 60 + n // 2] < 7.0
    assert any("the 30 m heights are used there" in x for x in notes) and not words


def test_the_3d_page_does_not_name_a_photo_it_does_not_show(monkeypatch):
    from fresing_render.blender import make_place as MK
    line = MK._photo_line()
    assert len(line) == 1 and "Beeldmateriaal" in line[0]
    part = {MK.PART: 1}

    class Coll(dict):
        hide_render, objects, children = False, [__import__("types").SimpleNamespace(hide_render=False, type="LIGHT")], ()
    monkeypatch.setattr(MK, "made", lambda _s: {"credit": ["map", *line]})
    monkeypatch.setattr(MK, "_parts", lambda _s: [Coll(part)])
    assert MK.credit(None) == ["map", *line] and MK.credit(None, photo=False) == ["map"]
    src = Path(MK.__file__).with_name("web3d.py").read_text(encoding="utf-8")
    assert "make_place.credit(self.scene, photo=False)" in src
