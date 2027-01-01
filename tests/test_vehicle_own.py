"""Task 0883m, the page's rules and the user's own vehicles (no Blender needed but its math): Back, Random for a group, locks, paint, the file."""
from __future__ import annotations

import json
import os

import numpy as np
import pytest

pytest.importorskip("bpy")                                               # (its math; nothing of a scene)

from fresing_render.core import vehicle_presets
from fresing_render.core.vehicles import own as OW, page as PG, paint, picture as P, spec as S, truck_uses as U


def truck(**more) -> dict:
    return S.change(PG.sample(S.design("truck_town")), **more)


def other_groups(sp, heading) -> dict:
    return {f.id: sp.get(f.id) for h, fs in PG.groups_of(sp) for f in fs if h != heading}


# ---- the page -------------------------------------------------------------------------------------------------------------

def test_back_goes_through_the_last_ten_and_a_slider_is_one_step():
    p = PG.Page(truck())
    assert not p.back()
    start = dict(p.sp)
    for v in (4.4, 4.5, 4.6, 4.7):
        assert p.choose("wheelbase", v)
    p.colour("c1", "RAL 3020")
    p.colour("c1", "RAL 3003")
    assert len(p.past) == 2
    assert p.back() and p.sp["paint"] == start["paint"] and p.sp["wheelbase"] is not None
    assert p.back() and p.sp == start and not p.back()
    for i in range(14):
        p.random(i + 1)
    n = 0
    while p.back():
        n += 1
    assert n == PG.BACK


def test_a_choice_that_cannot_be_is_no_step():
    p = PG.Page(truck(body="tractor"))
    n = len(p.past)
    f = S.field_of(p.sp, "body")
    bad = next((i for i in f.ids() if S.why_not(p.sp, "body", i)), None)
    if bad is not None and not p.choose("body", bad):
        assert p.said and len(p.past) == n


@pytest.mark.parametrize("design", ["truck_town", "truck_long_square", "truck_site", "truck_old_bonnet"])
def test_random_for_one_group_leaves_the_others(design):
    sp = PG.sample(S.design(design))
    for heading, _fs in PG.groups_of(sp):
        seen = set()
        for seed in range(12):
            new = PG.another_group(sp, heading, seed)
            assert not S.problems(new), (heading, seed, S.problems(new))
            was = {k: v for k, v in other_groups(sp, heading).items() if v is not None or k in new}      # (a choice nobody made goes with its wall)
            assert {k: v for k, v in other_groups(new, heading).items() if k in was} == was, (heading, seed)
            assert new["paint"] == sp["paint"] and new["plate"] == sp["plate"]
            seen.add(S.write(new))
        if heading in ("Body", "Wheels", "On the frame"):
            assert len(seen) > 5, heading
    assert PG.another_group(sp, PG.PAINT, 3)["paint"] != sp["paint"]


def test_random_for_a_group_keeps_what_is_locked():
    p = PG.Page(truck(rim="alu") if "alu" in S.field_of(truck(), "rim").ids() else truck())
    rim = p.sp["rim"]
    p.lock("rim")
    for seed in range(15):
        before = dict(p.sp)
        p.random(seed, "Wheels")
        assert p.sp["rim"] == rim and p.sp != before                     # every press shows something else
    p.lock_group("Wheels")
    was = dict(p.sp)
    p.random(3, "Wheels")
    assert p.sp == was and p.ids_of("Wheels") <= p.locks
    p.lock_group("Wheels")
    assert not p.ids_of("Wheels") & p.locks


def test_random_makes_what_it_is_for():
    p = PG.Page(truck())
    p.use = "builder"
    for seed in range(6):
        p.random(seed)
        assert p.sp.get("use") == "builder" and p.group == "truck", p.sp.get("use")
    assert PG.has_uses("truck") and not PG.has_uses("car")
    assert all(u.id for u in U.uses("port"))


def test_random_from_ones_own():
    mine = [truck(body="box"), PG.sample(S.design("truck_site"))]
    p = PG.Page(PG.sample(S.design("truck_long_round")))
    p.mine = "ONLY"
    got = set()
    for seed in range(12):
        p.random(seed, "", mine)
        got.add(p.sp["design"])
    assert got == {"truck_town", "truck_site"}
    p.locks.add("design")
    p.random(5, "", mine)
    assert p.sp["design"] in got
    van = PG.Page(PG.first("van"))
    van.mine = "ONLY"
    with pytest.raises(ValueError, match="Save as mine"):
        van.random(1, "", mine)
    van.mine = "HALF"
    van.random(1, "", mine)                                              # none of this type: a new one


def test_every_scheme_names_its_colours_and_keeps_the_rest():
    assert set(PG.SCHEME_WORDS) == set(paint.SCHEMES)
    p = PG.Page(truck(body="box"))
    p.set_paint(frame="RAL 3020", wheels="RAL 1021")
    p.name("Tamsloot")
    for s in paint.schemes(p.sp):
        p.scheme(s)
        pt = p.sp["paint"]
        assert (pt["scheme"], pt["frame"], pt["wheels"], pt["name"]) == (s, "RAL 3020", "RAL 1021", "Tamsloot")
        for k in ("c1", "c2", "c3")[:PG.SCHEME_COLOURS[s]]:
            n = {**p.sp, "paint": {**pt, k: "RAL 4010"}}
            assert paint.numbers(n) != paint.numbers({**p.sp, "paint": {**pt, k: "RAL 6038"}}), (s, k)      # every colour the page offers changes something
            assert paint.linear(PG.shown_colour(pt, k))
        assert not S.problems(p.sp)


def test_name_and_logo_share_their_place():
    p = PG.Page(truck())
    p.name("Tamsloot")
    p.logo("Our kit")
    assert "name" not in p.sp["paint"] and p.sp["paint"]["kit"] == "Our kit" and p.sp["paint"]["logo_at"] == ["side"]
    p.logo_on("rear")
    assert p.sp["paint"]["logo_at"] == ["side", "rear"]
    p.logo_on("side")
    p.logo_on("rear")                                                    # the last one stays
    assert p.sp["paint"]["logo_at"] == ["rear"]
    p.name("NORVAREL")
    assert not {"kit", "logo_at"} & set(p.sp["paint"])
    p.wear("muddy")
    assert p.sp["dirt"] == paint.WEAR["muddy"][1]


def test_several_at_once_get_one_group():
    olds = [truck(body="box"), PG.sample(S.design("truck_site"))]
    p = PG.Page(truck(body="flat"), ["a", "b"])
    p.scheme("swoosh")
    p.give = "Body"
    for old in olds:
        new = p.for_vehicle(old)
        assert new["body"] == "flat" and new["design"] == old["design"] and new["paint"] == old["paint"] and new["rim"] == old["rim"]
    p.give = PG.PAINT
    for old in olds:
        new = p.for_vehicle(old)
        assert new["paint"]["scheme"] == "swoosh" and new["body"] == old["body"]
    p.give = PG.ALL
    assert p.for_vehicle(olds[1]) == p.sp


# ---- the picture ------------------------------------------------------------------------------------------------------------

def test_the_picture_paints_every_pixel_as_the_material_does():
    rng = np.random.default_rng(2)
    Q = np.stack([rng.uniform(-8, 1.4, 200), rng.choice([-1.2, 1.2], 200), rng.uniform(.3, 3.2, 200)], 1)
    sp = truck(body="box")
    for s in paint.SCHEMES:
        n = paint.numbers({**sp, "paint": paint.random_paint(3, sp, (s,))})
        zone = (Q[:, 0] < -1).astype(float)
        many = paint.colours_at(n, Q, zone, False, (0.0, 1.0, 0.0))
        for i in range(0, 200, 23):
            assert np.allclose(many[i], paint.colour_at(n, *Q[i], zone=zone[i])), s


def test_the_key_knows_letters_only_when_there_are_some():
    a, b = truck(), truck()
    b["paint"] = {**b["paint"], "name": "Tamsloot"}
    was, P.LETTERS[0] = P.LETTERS[0], None
    try:
        assert P.key(a) == P.key(b)
        P.LETTERS[0] = np.zeros((8, 8, 2), np.float32)
        assert P.key(a) != P.key(b)
    finally:
        P.LETTERS[0] = was


def test_each_large_and_small_triangle_is_drawn_and_the_nearest_wins():
    X = np.array([[10, 90, 10], [10, 90, 10], [50, 52, 50.]])
    Y = np.array([[10, 10, 90], [10, 10, 90], [20, 20, 22.]])
    Z = np.array([[0, 0, 0], [1, 1, 1], [2, 2, 2.]])
    t = P._raster(X, Y, Z, 100)
    assert set(np.unique(t)) == {-1, 1, 2} and t[20, 50] == 2 and t[30, 30] == 1 and t[95, 95] == -1


# ---- the file ----------------------------------------------------------------------------------------------------------------

def test_a_vehicle_of_every_type_comes_back_the_same(tmp_path):
    from fresing_render.core.vehicles import many as M
    for g in M.groups():
        for seed in (3, 8):
            sp = S.random_spec(seed, {"group": g})
            path = OW.save(sp, str(tmp_path), f"{g} {seed}", "0.3.0")
            assert S.write(OW.load(path, "0.3.0")) == S.write({**sp, "state": "AUTO"})
            assert os.path.getsize(path) < 20_000


def test_names_copies_and_deleting(tmp_path):
    sp, f = truck(), str(tmp_path)
    a = OW.save(sp, f, "Our truck")
    b = OW.save(truck(body="flat"), f, "our TRUCK")
    assert OW.name_of(b) == "our TRUCK (2)"
    c = OW.save(truck(body="flat"), f, "OUR truck", replace=True)
    assert c == a and OW.load(a)["body"] == "flat" and len(os.listdir(f)) == 2
    d = OW.copy(a)
    assert OW.name_of(d) == "Our truck (3)"
    e = OW.rename(d, "Third")
    assert not os.path.exists(d) and OW.load(e)["body"] == "flat"
    with pytest.raises(OW.OwnError, match="already"):
        OW.rename(e, "our truck")
    assert OW.name_of(OW.rename(e, "THIRD")) == "THIRD"
    OW.delete(e)
    OW.delete(e)
    with pytest.raises(OW.OwnError):
        OW.delete(str(tmp_path / "x.txt"))
    for bad in ("", "  ", "a/b", "con", "x" * 300):
        with pytest.raises(OW.OwnError):
            OW.save(sp, f, bad)
    assert not [n for n in os.listdir(f) if n.endswith(".tmp")]


def test_what_a_file_says_that_cannot_be_used(tmp_path):
    good = json.loads(OW.text(truck(), "x", "0.3.0"))

    def refused(d, words, app="0.3.0"):
        with pytest.raises(OW.OwnError, match=words):
            OW.read(d if isinstance(d, str) else json.dumps(d), app)
    refused("{", "damaged")
    refused("[" * 100_000, "damaged")
    refused("[]", "no vehicle")
    refused({"fresing": "vehicle set-up", "format": 1}, "set-up of wheels")
    refused({**good, "format": 2}, "newer Fresing Render")
    refused({**good, "format": "1"}, "format")
    refused({**good, "vehicle": None}, "choices")
    v = good["vehicle"]
    refused({**good, "app": "9.0.0", "vehicle": {**v, "design": "hover_truck"}}, "newer Fresing Render")
    refused({**good, "vehicle": {**v, "design": "hover_truck"}}, "cannot be made")
    refused({**good, "vehicle": {**v, "paint": {"scheme": "plaid"}}}, "paint")
    refused({**good, "vehicle": {**v, "paint": {**v["paint"], "c1": 4}}}, "paint")
    refused({**good, "vehicle": {**v, "wheelbase": "long"}}, "cannot be made")
    refused({**good, "vehicle": {**v, "left": [[["x"], {}]]}}, "cannot be made")
    p = tmp_path / "big.frvehicle"
    p.write_text("x" * (OW.BIGGEST + 1))
    with pytest.raises(OW.OwnError, match="too big"):
        OW.load(str(p))
    p.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(OW.OwnError, match="cannot be read"):
        OW.load(str(p))
    with pytest.raises(OW.OwnError, match="gone"):
        OW.load(str(tmp_path / "none.frvehicle"))
    with pytest.raises(vehicle_presets.PresetError, match="Mine"):       # the other sort with this ending names it
        vehicle_presets.read(json.dumps(good))


def test_twelve_ready_trucks_two_of_each_type():
    got = [r for r in OW.ready("truck") if not isinstance(r[2].get("trailer"), dict)]      # (the ten with a trailer: test_vehicle_trains.py)
    n = {}
    for i, name, sp in got:
        n[sp["design"]] = n.get(sp["design"], 0) + 1
        assert not S.problems(sp) and name, i
    assert len(got) == 12 and set(n.values()) == {2} and set(n) == {d.id for d in PG.designs("truck")}
    assert len({i for i, _n, _s in got}) == 12 and OW.ready("van") == []


def test_the_assets_window_lists_them(tmp_path):
    from fresing_render.blender import ops_truck_page as T
    path = OW.save(truck(), str(tmp_path), "Our truck")
    it = T.item(path, "mine", "Mine")
    assert (it.name, it.kind, it.source, it.file) == ("Our truck", "vehicle", "mine", path) and it.size_m[0] > 5 and T.of_code(it.code)["design"] == "truck_town"
    bad = tmp_path / "Broken.frvehicle"
    bad.write_text("{")
    it = T.item(str(bad), "company", "Company")                         # listed, with what is wrong
    assert it.name == "Broken" and "damaged" in it.note and it.icon == "ERROR"
    items = T.ready_items("GPL")
    assert len(items) == 22 + 12 + len(OW.ready("rail")) and all(T.of_code(i.code) and i.size_m[0] > 5 for i in items)


def test_the_pictures_of_options_differ(tmp_path_factory):
    """Grilles, lamps, rims and a load looked the same in the small picture of the whole truck: each is shown close by, with all its detail."""
    from fresing_render.blender import ops_truck_page as T
    folder, kept = str(tmp_path_factory.mktemp("shapes")), {}

    def shape_of(sp, level):
        k = S.shape_key(sp), level
        if k not in kept:
            kept[k] = P.shape(sp, folder, level)
        return kept[k]
    sp = PG.sample(S.design("truck_town"))
    for name, options in (("grille", ("slim_bars", "upright_bars")), ("headlamps", ("lamp_blocks", "twin_rounds")), ("rim", ("steel", "cover")),
                          ("body_cargo", ("none", "pallets"))):
        a, b = (P.option(*T.plain_and(sp, name, o), shape_of) for o in options)
        assert int((np.abs(a - b).max(2) > .03).sum()) > 150, name                            # (dark bars before a dark grille: little contrast, clear shapes)


def test_the_picture_shows_what_a_mixer_has_of_its_own(monkeypatch):
    """0894b's drum on this page: its ready paints, its colours, a logo laid round it."""
    from fresing_render.core.vehicles import picture as P
    p = PG.Page(S.change(PG.sample(S.design("truck_site")), axles="8x4", cab="day", body="mixer"))
    a = P.shape(p.sp)
    assert len({P.key(p.in_ready(r.id)) for r in p.ready()}) == len(p.ready()) >= 6
    p.set_paint(vessel="RAL 6018", works="RAL 3020")
    px = P.seen(a, 300)
    got, zone = P.colours(a, {**p.sp, "dirt": 0.0}, px), np.asarray(a["zone"])[px["tri"]]
    body = np.isin(np.asarray(a["mat"])[px["tri"]], [P.looks.KEYS.index("body")])
    drum = body & (np.round(zone) == 4)
    assert drum.sum() > 300 and np.allclose(got[drum], P._srgb(paint.linear("RAL 6018")), atol=.02)
    red = np.zeros((40, 120, 4), np.float32)
    red[..., 0] = red[..., 3] = 1
    p.logo("Our kit")
    assert p.logo_at() == ["drum"] and set(p.places()) >= {"drum", "tank", "cab"}
    monkeypatch.setitem(P.LOGOS, ("Our kit", paint.name_colour(p.sp)), red)
    on = np.all(P.colours(a, {**p.sp, "dirt": 0.0}, px) == (1, 0, 0), 1)
    assert on.sum() > 100 and (np.round(zone[on]) >= 4).mean() > .95      # on the drum, nowhere else
