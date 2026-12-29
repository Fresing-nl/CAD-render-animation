"""Boats and ships put together from modules (task 0890a): the hull from numbers, what fits, what gives way, the levels, the seven boats of 0837c1 as starts."""
from __future__ import annotations

import collections
import json
import math
import re
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import boats as B, hull_read, vessel_kinds as VK       # noqa: E402
from fresing_render.core.boats import ship_frame as F, ship_space, spec as SP    # noqa: E402
from fresing_render.core.boats.ship_form import BOWS, STERNS                     # noqa: E402
from fresing_render.core.vehicles import kit                                     # noqa: E402

TYPES = tuple(F._TYPES)
SEVEN = json.load(open(os.path.join(os.path.dirname(__file__), "data", "boats_0837c1.json"), encoding="utf-8"))
BIG = tuple(t for t in TYPES if t not in SEVEN)


def _new(design, **own):
    return B.new(F._TYPES[design].kind, design=design, **own)


def _lay(sp):
    return F.FRAME.layout(sp)


def _open_edges(V, T):
    """Edges that not exactly two triangles share, the points matched by place."""
    _u, i = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    E = np.sort(i.reshape(-1)[T][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1)
    E = E[E[:, 0] != E[:, 1]]
    _e, n = np.unique(E, axis=0, return_counts=True)
    return int((n % 2).sum())


# --------------------------------------------------------------------------------------------- the seven boats
@pytest.mark.parametrize("design", list(SEVEN))
def test_a_boat_of_before_comes_out_of_the_frame(design):
    was = SEVEN[design]
    one = next(iter(was.values()))
    sp = _new(design)
    L = _lay(sp)
    assert L.clashes == [] and B.problems(sp) == []
    assert L.weight == pytest.approx(was["hull"]["weight"], rel=.05)
    m = F.make(sp, "near")
    V = np.concatenate([p.V for p in m.parts])
    assert np.abs(V.min(0) - one["lo"]).max() < .02 and np.abs(V.max(0) - one["hi"]).max() < .02
    s = L.size()
    assert max(abs(s.stern - V[:, 0].min()), abs(s.bow - V[:, 0].max()), abs(s.width / 2 - V[:, 1].max()), abs(s.height - V[:, 2].max()), abs(s.deep + V[:, 2].min())) <= .0205
    assert sorted(m.moves) == sorted(one["nodes"]) and {q.name for q in m.lamps} == set(one["lamps"])
    assert not SP.design(design).offered


# --------------------------------------------------------------------------------------------- the hull
def _weighs(sp):
    L = _lay(sp)
    V, T = F.make(sp, "near").hull
    assert _open_edges(np.asarray(V), np.asarray(T)) == 0
    w = hull_read.Hull(V, T).at(0.0)
    assert not w.hollow and w.weight == pytest.approx(L.weight, rel=.02)
    return L, w


@pytest.mark.parametrize("design", TYPES)
def test_the_hull_is_closed_and_weighs_what_is_said(design):
    for length in (None, F._TYPES[design].length[0], F._TYPES[design].length[1]):
        sp = _new(design, **({"length": length} if length else {}))
        L, w = _weighs(sp)
        assert L.clashes == []
        assert VK.problems(B.floats(sp)) == []
        assert w.kb + w.below == pytest.approx(L.water.kb, rel=.08) and w.bm == pytest.approx(L.water.bm, rel=.06)


@pytest.mark.parametrize("bow", [b[0] for b in BOWS])
def test_every_bow_with_every_stern(bow):
    for stern in (s[0] for s in STERNS):
        sp, _ = B.change_said(_new("general_cargo", length=110), hull_bow=bow, hull_stern=stern, drive="pods" if stern == "pods" else "screws")
        assert (sp["hull_bow"], sp["hull_stern"]) == (bow, stern)
        _weighs(sp)


def test_her_side_is_smooth():
    """Light runs evenly along her: from one frame to the next the drawn normal hardly turns, at every size, and it is the surface's own."""
    for design, length in (("car_carrier", 140), ("car_carrier", 230), ("bulk_carrier", 300), ("general_cargo", 90)):
        L = _lay(_new(design, length=length))
        f = L.form
        z = -.45 * L.draught
        x = np.linspace(f.stern + .30 * L.length, f.bow - .12 * L.length, 160)
        y = np.array([f.side(float(q), z) for q in x])
        a = np.degrees(np.arctan(np.gradient(y, x)))
        assert np.abs(np.diff(a)).max() < 2.5, (design, length)
        d = np.diff(y)
        way = np.sign(d[np.abs(d) > 1e-4])
        assert (np.diff(way) != 0).sum() <= 1, (design, length)                      # no waves: out, straight, in
        for p in f.skin(f.solid((60, 160))):
            T = p.T[np.linalg.norm(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), axis=1) > 1e-3]
            n = np.cross(p.V[T[:, 1]] - p.V[T[:, 0]], p.V[T[:, 2]] - p.V[T[:, 0]])
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            assert (np.einsum("ij,ij->i", n, p.N[T].mean(1)) > .5).mean() > .985, (design, p.name)


def test_a_longer_ship_gets_more_not_larger():
    def count(length):
        many = collections.Counter()
        own = set()
        for i, c, P in F.make(_new("container_ship", length=length)).many:
            many[i] += len(P)
            own.add((i, str(sorted(c.items()))))
        return many, {o for o in own if o[0] in ("rail", "door", "hoop")}
    a, b = count(220), count(350)
    assert b[0]["rail"] > a[0]["rail"] * 1.2 and b[0]["container"] > a[0]["container"] * 1.5 and b[0]["window"] > a[0]["window"]
    assert a[1] == b[1]                                                 # the same rail and the same door


# --------------------------------------------------------------------------------------------- levels and rooms
@pytest.mark.parametrize("part", range(4))
@pytest.mark.parametrize("level", F.LEVELS)
def test_a_ship_keeps_its_triangles(level, part):
    most = F.WHOLE[F.LEVELS.index(level)]
    for design in TYPES[part::4]:
        if level == "close" and design not in ("heavy_transport", "ctv_large"):
            continue
        n = kit.triangles(F.make(_new(design), level).parts)
        assert 60 < n <= most, (design, n)


def _outside(p, level):
    """How far a module's shape stands out of the rooms it declares: (metres, part)."""
    with kit.at_level(level):
        parts = [q for q in p.module.make(p.v.at(level, False)).parts if "RAIL" not in q.name or "COVER" in q.name]
    if not parts:
        return 0.0, ""
    V = np.concatenate([q.V for q in parts])
    out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
    k = int(out.argmax())
    return float(out[k]), np.concatenate([[q.name] * len(q.V) for q in parts])[k]


@pytest.mark.parametrize("part", range(4))
def test_nothing_stands_out_of_its_room(part):
    seen = set()
    ships = [_new(d) for d in TYPES[part::4]] + [B.random_spec(s, {"design": TYPES}) for s in range(700 + 10 * part, 706 + 10 * part)]
    for sp in ships:
        for p in _lay(sp).puts:
            key = p.module.id, str(p.v._got)
            if key not in seen:
                seen.add(key)
                far, what = _outside(p, "near")
                assert far < .2, (p.module.id, what, round(far, 2), sp["design"])


def test_shapes_are_shared():
    L = _lay(_new("wind_installer"))
    pieces = L.pieces()
    legs = [p for p in pieces if p.module.id == "legs"]
    assert len(legs) == 4 and len({p.key for p in legs}) == 1
    assert {p.key for p in _lay(_new("wind_installer", paint={"scheme": "RED"})).pieces()} == {p.key for p in pieces}


# --------------------------------------------------------------------------------------------- what fits
@pytest.mark.parametrize("part", range(4))
def test_random_ships_fit_and_float(part):
    for s in range(1000 * part, 1000 * part + 45):
        sp = B.random_spec(s, {"design": TYPES})
        L = _lay(sp)
        assert L.clashes == [] and B.problems(sp) == [] and VK.problems(B.floats(sp)) == [], (s, sp["design"])
        assert L.gm >= ship_space.GM and L.light <= L.weight * 1.001
        assert B.write(B.read(B.write(sp))) == B.write(sp)
        assert B.random_spec(s, {"design": TYPES}) == sp
        t = F.type_of(sp)
        assert t.length[0] <= L.length <= t.length[1]


def test_what_does_not_fit_is_refused_in_a_sentence():
    sp = _new("general_cargo")
    for own in ({"beam": 25.0}, {"cranes": [["mast_crane", {"lift": 3000}]] * 4}, {"house": "console"}, {"drive": "outboards"}, {"hull": "rubber_tube"}, {"length": 900}):
        with pytest.raises(ValueError) as e:
            B.change(sp, **own)
        said = str(e.value)
        assert len(said) > 20 and "Traceback" not in said and said[0].isupper(), said
    assert B.why_not(sp, "house", "console").startswith("Open console") or "m" in B.why_not(sp, "house", "console")
    assert B.why_not(sp, "house", "tower") == ""


def test_the_newest_choice_stays_and_what_goes_is_said():
    sp = B.change(_new("heavy_lift"), load="none")
    sp, said = B.change_said(sp, length=120)
    assert sp["length"] == 120 and B.problems(sp) == []
    sp = B.change(sp, house="tower", house_floors=4)
    small, said = B.change_said(sp, cranes=[["mast_crane", {"stand": "port", "lift": 700}], ["mast_crane", {"stand": "port", "lift": 700}]])
    assert [F.entry(e)[0] for e in small["cranes"]] == ["mast_crane", "mast_crane"] and B.problems(small) == []
    for s in said:
        assert len(s) > 10


def test_every_choice_that_is_offered_can_be_chosen():
    for design in ("tanker", "work_boat", "ctv_axe_bows", "heavy_transport"):
        sp = _new(design)
        for f in B.fields(sp):
            if f.sort != "one":
                continue
            for o in B.options(sp, f.id):
                q = B.change(sp, **{f.id: o.id})
                assert q[f.id] == o.id and B.problems(q) == []


def test_what_a_type_usually_has_finds_its_place():
    for design in TYPES:
        t = F._TYPES[design]
        L = _lay(_new(design))
        for n in ("cranes", "stands", "ends", "top"):
            usual = {F.entry(e)[0] for e in F.said(t, n, L.length) or ()}
            assert usual - {F.entry(e)[0] for e in L.listed(n)} <= {"domes"}, (design, n)


def test_automatic_numbers_mend_themselves():
    """A type can be as short and as long as it says, empty and loaded; a deep ship gets a higher side, one that would fall over a broader hull."""
    for design in TYPES:
        for length in F._TYPES[design].length[:2]:
            assert B.problems(_new(design, length=length)) == [], (design, length)


def test_numbers_to_read():
    f = _lay(_new("bulk_carrier")).figures()
    assert f["carries"] == pytest.approx(f["weight"] - f["own_weight"], abs=.2) and f["freeboard"] > 1 and f["air_draught"] > f["freeboard"]
    assert f["roll_period"] == pytest.approx(.8 * f["beam"] / math.sqrt(f["gm"]), rel=.3)


# --------------------------------------------------------------------------------------------- texts
def test_nonsense_never_crashes():
    sp = _new("roro")
    for own in ({"cranes": "x"}, {"beam": float("nan")}, {"beam": "wide"}, {"house": 7}, {"nothing": 1}, {"length": None, "beam": -3}, {"ends": [["windlass", {"q": 1}]]}):
        with pytest.raises(ValueError):
            B.change(sp, **own)
    for bad in ({"length": 1e9}, {"cranes": 5}, {"hull": "gone"}, {"hull_full": "x"}, {"load": None}, {"deck": ["a"]}, {"ends": [["windlass"], "gone", 3]}):
        q = {**sp, **bad}
        _lay(q).figures()
        assert isinstance(B.problems(q), list)
        F.make(q, "far")
        assert B.problems(B.change(q, paint={"scheme": "RED"})) is not None
        B.read(json.dumps(q))


def test_a_design_drawn_whole_still_works_beside_them():
    """0892b's boats are drawn whole, without the frame: ``tasks/0837/BOAT-API.md``, section 4."""
    from fresing_render.core.boats.model import Model
    from fresing_render.core.vessel_kinds import BY_KEY
    d = SP.Design("whole_boat", "Whole boat", "ctv", lambda sp: SP.Size(-10, 10, 8, 9, 1.4), lambda sp, level: Model([kit.rbox("HULL", "hull", (20, 8, 3), (0, 0, 0), 0, 0)]), lambda sp: BY_KEY["CTV"])
    SP.register_design(d)
    try:
        sp = B.new("ctv", design="whole_boat")
        assert B.problems(sp) == [] and {f.id for f in B.fields(sp)} == {f.id for f in SP.get("ctv").fields}
        there = B.change(B.new("ctv", design="ctv_large", length=33), design="whole_boat")
        assert there["design"] == "whole_boat" and "length" not in there and B.problems(there) == []
        back = B.change(there, design="ctv_large")
        assert back["design"] == "ctv_large" and B.problems(back) == []
    finally:
        SP.unregister_design("whole_boat")


@pytest.mark.parametrize("part", range(4))
def test_a_type_is_whole_at_every_length(part):
    """Nothing in the way of anything, and all her usual things there, at 21 lengths."""
    for design in TYPES[part::4]:
        t = F._TYPES[design]
        for L in np.linspace(t.length[0], t.length[1], 21):
            lay = _lay({**_new(design), "length": round(float(L), 1)})
            assert not lay.clashes, (design, L, lay.clashes[0].text)
            for n in ("cranes", "stands", "ends", "top"):
                usual = [F.entry(e)[0] for e in F.usual_things(lay, n)]
                usual = [i for i in usual if F.module("thing", i).ships[0] <= lay.length <= F.module("thing", i).ships[1]]
                assert sorted(usual) == sorted(F.entry(e)[0] for e in lay.listed(n)), (design, L, n)


@pytest.mark.parametrize("part", range(4))
def test_names_lie_on_the_plating(part):
    """No letter is torn over a gap or hangs beside the hull; every ship has her name on both sides or on the stern."""
    from fresing_render.core.boats import fit
    for design in TYPES[part::4]:
        L = _lay(_new(design))
        p = next(q for q in L.pieces() if q.module.role == "hull")
        m = F.model_of(p, "near", 9.0)
        names = [q for q in m.parts if q.name in ("NAME", "DRAUGHT MARKS")]
        assert names, design
        tree = fit.tree_of(*m.hull) if m.hull and p.module.family != "tube" else None         # (the rubber tube is no part of it)
        for q in names:
            e = np.linalg.norm(q.V[q.T] - q.V[q.T[:, (1, 2, 0)]], axis=2)
            assert e.max() < 2.2, (design, q.name, e.max())
            for v in q.V[:: max(1, len(q.V) // 40)] if tree else ():
                off = tree.find_nearest(v)[3]
                if off >= .05:                                         # (find_nearest is centimetres off on long thin triangles: ask straight at the plate)
                    hits = [tree.ray_cast([v[0], v[1] + d, v[2]], [0, -d, 0])[0] for d in (-1, 1)]
                    off = min([abs(h[1] - v[1]) for h in hits if h is not None], default=off)
                assert off < .05, (design, q.name, v)


def _laden(design):
    """As many things on her as she takes."""
    sp = _new(design)
    for n in ("top", "ends", "stands", "cranes"):
        for o in F.FRAME.field(sp, n).options:
            for _ in range(3):
                now = F.FRAME.layout(sp).listed(n)
                if len(now) < 12 and not F.FRAME.why_not(sp, n, o.id):
                    sp = B.change(sp, **{n: [*now, o.id]})
    return sp


@pytest.mark.parametrize("part", range(4))
def test_a_laden_ship_keeps_its_triangles(part):
    for design in TYPES[part::4]:
        lay = _lay(_laden(design))
        for level, most in (("light", 8000), ("far", 400)):
            assert kit.triangles(F.joined(lay, level).parts) <= most, (design, level)


def test_what_goes_is_said():
    said = B.change_said(_new("bulk_carrier"), length=90)[1]
    assert said == ["Deck crane: all 3 went: a ship of 90 m like this usually has none"]
    assert B.change_said(_new("bulk_carrier"), dirt=.5)[1] == []


def test_refusals_are_sentences():
    """No name of the code, no error of Python: what is wrong and what is possible."""
    sp = _new("heavy_lift")
    for own, want in (({"cranes": [["mast_crane", {"lift": 99999}]]}, "Heavy mast crane: Lifts: from 80 to 3000 t, not 99999 t"), ({"cranes": ["mast"]}, "Cranes: the mast with radars has another place than this list"),
                      ({"cranes": ["warp"]}, "this app does not know 'warp'"), ({"cranes": 3}, "is not a list of things"), ({"hull_full": 7}, "to .*, not 7$"), ({"length": "long"}, "not 'long'"), ({"house": "warp"}, "House: this app does not know 'warp'"),
                      ({"length": 900}, "Length: from 100 to 220 m, not 900 m"), ({"cranes": [["mast_crane", {"warp": 1}]]}, "has no choice 'warp'")):
        with pytest.raises(ValueError, match=want):
            B.change_said(sp, **own)
        assert B.problems({**sp, **own}), own
    assert B.change(sp, house_floors=5.3)["house_floors"] == 5


def test_a_lopsided_ship_is_refused():
    most = {f.id: f.hi for f in F.module("thing", "big_crane").fields if f.id in ("lift", "reach")}
    said = B.problems({**_new("crane_platform", length=130), "cranes": [["big_crane", {"stand": "port", **most}]] * 2})
    assert any(re.match(r"She would lean \d+ degrees to port", t) for t in said), said


def test_rails_and_bollards_stand_free():
    for design in TYPES:
        L = _lay(_new(design))
        p = next(q for q in L.pieces() if q.module.role == "hull")
        if "busy" not in p.module.asks:
            continue
        rooms = np.array([b for q in L.puts if q.module.role != "drive" for b in q.boxes])
        for i, own, P in F.model_of(p, "near").many:
            if i not in ("rail", "bitts"):
                continue
            for x, y, z, _a in np.array(P, float).reshape(-1, 4):
                inside = (rooms[:, 0] < x) & (x < rooms[:, 1]) & (rooms[:, 2] < y) & (y < rooms[:, 3]) & (rooms[:, 4] < z + .6) & (z + .6 < rooms[:, 5])
                assert not inside.any(), (design, i, x, y)


def test_no_cable_lay_equipment():
    words = ("cable", "carousel", "tensioner", "chute", "quadrant", "a-frame", "aframe", "pipe-lay", "pipelay", "plough")
    said = " ".join([f"{m.id} {m.label}" for r in ("hull", "house", "funnel", "deck", "thing", "drive", "load", "unit") for m in F.modules(r)] + [f"{t.id} {t.label} {t.about}" for t in F._TYPES.values()]).lower()
    assert not [w for w in words if w in said]


def test_a_kept_shape_keeps_its_colours_when_the_vehicles_get_a_new_look(tmp_path, monkeypatch):
    """The shapes on the disk of an app that is updated (task 0890c): the numbers count in the ships' list of looks, not in the vehicles'."""
    from fresing_render.core.boats import bake
    from fresing_render.core.vehicles import looks as vehicle_looks
    p = _lay(_new("bulk_carrier")).pieces()[0]
    made = bake.piece(p, "light", folder=str(tmp_path))
    monkeypatch.setattr(vehicle_looks, "KEYS", ("milk_of_tomorrow", *vehicle_looks.KEYS))
    monkeypatch.setattr(bake, "_piece", lambda *a: pytest.fail("made again"))
    again = bake.piece(p, "light", folder=str(tmp_path))
    nodes = [n for n in made if n != "meta"]
    assert nodes and all((made[n]["mat"] == again[n]["mat"]).all() for n in nodes)
