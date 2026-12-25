"""Things on the truck (task 0883f): guards, lights, boards, gear and what stands behind the windscreen – every option of every choice, their
lamps, what the app says when the law does not allow one on the road, and that two of them never stand in one place."""
from __future__ import annotations


from dataclasses import replace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import lamps as L, vehicles as V                                  # noqa: E402
from fresing_render.core.vehicles import looks, modular, truck_frame as F             # noqa: E402
from fresing_render.core.vehicles.extras import _kit as K, guards, lights, signs            # noqa: E402

PLACES = {"roof": "roof", "front": "front", "door": "side", "along": "along", "inside": "inside", "rear": "rear", "behind": "behind", "side": "left"}
OURS = [m for m in F.modules("thing") if m.where in ("roof", "front", "door", "along", "inside")] + [F.module("thing", i) for i in (
    "deck", "broom_shovel", "extinguisher", "cones", "water_can", "rear_work", "rear_reverse", "orange_rear", "heavy_plates", "wide_rear")]


@pytest.fixture(scope="module", autouse=True)
def a_windscreen():
    """The long-distance cab with the places behind its windscreen, as long as its own file does not name them."""
    old = F.module("cab", "long_round")
    bend = ((0, 0.0), (.5, -.03), (.8, -.09), (1.0, -.17))

    def seam(v):
        s = old.seam(v)
        more = {"pane": F.Mount((s.front - .38, 0.0, s.roof - .75), (1.0, 0.0, 0.0), 1.0, .30, bend), "dash": F.Mount((s.front - .25, 0.0, s.roof - 1.40), (1.0, 0.0, 0.0), 1.0, .30, bend)}
        return replace(s, mounts={**more, **s.mounts})
    F.drop("cab", "long_round")
    F.add(replace(old, seam=seam))
    yield
    F.drop("cab", "long_round")
    F.add(old)


def truck(cab="long_round", **choices):
    return V.change(V.new("truck", design="truck_" + cab), **choices)


def every(t) -> list:
    """Each option of each choice once, the others as they come."""
    out = [{}]
    for f in t.fields:
        out += [{f.id: o.id} for o in f.options] if getattr(f, "options", ()) else [{f.id: x} for x in {f.lo, f.hi}]
    if {"shape", "lamps"} <= {f.id for f in t.fields}:
        out += [{"shape": s, "lamps": 6 if t.id in ("bull_bar", "moose_guard") else 2} for s in next(f for f in t.fields if f.id == "shape").ids()]
    return out


def with_(t, own):
    """A truck that has it, on the first cab that can carry it."""
    more = {} if t.where != "rear" else {"rear": ["lamps", [t.id, own]]}
    last = None
    for cab in ("long_round", "site", "town", "electric", "old_bonnet"):
        try:
            return truck(cab, **{"roof": [], "front": [], PLACES[t.where]: [[t.id, own]], **more})
        except ValueError as e:
            last = e
    raise AssertionError(f"{t.id} {own}: {last}")


def piece(sp, i):
    return next(p for p in F.FRAME.layout(sp).pieces() if p.module.id == i)


def test_at_least_eight_guards_with_their_finishes_and_lamps():
    g = [t for t in guards.MODULES if t.where == "front"]
    assert len(g) >= 8
    full = [t for t in g if {"finish", "lamps"} <= {f.id for f in t.fields}]
    assert len(full) >= 7
    for t in full:
        f = {f.id: f for f in t.fields}
        assert set(f["finish"].ids()) >= {"polished", "black", "body"}
        assert (f["lamps"].lo, f["lamps"].hi, f["lamps"].step) == (0, 6, 2)
    lamps = lambda n: sum(q.kind in ("main", "work") for q in modular.model_of(piece(with_(F.module("thing", "bull_bar"), {"lamps": n}), "bull_bar"), "near", False, F.BUDGET).lamps)      # noqa: E731
    assert [lamps(n) for n in (0, 2, 4, 6)] == [0, 2, 4, 6]


@pytest.mark.parametrize("t", OURS, ids=lambda t: t.id)
def test_every_option_is_drawn_and_its_lamps_shine(t):
    for own in every(t):
        sp = with_(t, own)
        assert V.problems(sp) == []
        for level in ("near", "light"):
            m = modular.model_of(piece(sp, t.id), level, False, F.BUDGET)
            assert m.parts, (own, level)
            assert not {p.mat for p in m.parts} - set(looks.KEYS)
            assert all(np.isfinite(p.V).all() and len(p.T) for p in m.parts)
            assert L.check(m.lamps) == [], own
            lit = {p.lamp.split(":")[0] for p in m.parts if p.lamp}
            assert lit == {q.name for q in m.lamps}, (own, level, "a lamp without a face, or a face without a lamp")


def test_the_closest_level_has_more_and_stays_in_its_budget():
    for t in OURS:
        n = {}
        for level in ("close", "near"):
            sp = with_(t, {"lamps": 6} if t in guards.MODULES and any(f.id == "lamps" for f in t.fields) else {})
            n[level] = sum(len(p.T) for p in modular.model_of(piece(sp, t.id), level, False, F.BUDGET).parts)
        assert n["near"] < n["close"] <= 34000, (t.id, n)


def test_what_the_law_does_not_allow_is_said():
    said = lambda place, i, **own: " ".join(F.FRAME.layout(with_(F.module("thing", i), own)).notes())                     # noqa: E731
    assert "R48 6.1.2" in said("front", "bull_bar", lamps=4)
    assert said("front", "bull_bar", lamps=2) == ""
    assert "5.10.2" in said("along", "back_work")
    assert "6.24.9.1" in said("along", "under_glow")
    assert "police" in said("front", "grille_flash", colour="blue")
    assert "R48 5.15" in said("roof", "roof_markers", colour="amber")
    assert said("roof", "name_board", light="plain") == "" != said("roof", "name_board", light="lit")
    for t in OURS:
        for own in every(t):
            for s in F.FRAME.layout(with_(t, own)).notes():
                assert s[0].isupper() and not s.endswith(".") and "  " not in s and len(s) < 190, s


def test_each_says_where_it_is_seen():
    cabs = {c.id for c in F.modules("cab")}
    for t in OURS:
        assert set(t.types) <= cabs, t.id
        assert all(isinstance(u, str) and u for u in t.uses), t.id
    assert "town" not in F.module("thing", "light_bar").types and "refuse" not in F.module("thing", "light_bar").uses       # no long-distance bar on a dustcart


def test_two_things_in_one_place_are_refused_and_beside_each_other_are_not():
    for a, b in (("light_bar", "name_board"), ("beacons", "flags_roof"), ("spoiler", "air_con")):
        with pytest.raises(ValueError, match="taken"):
            truck("site", roof=[a, b])
    truck("site", roof=["light_bar", "beacons"], front=["lamp_guards", "site_beam"])
    truck("long_round", front=["bull_bar", "visor_lamps"], inside=["pelmet", "curtains", "table", "name_plate"])
    with pytest.raises(ValueError, match="taken"):
        truck("long_round", inside=["pelmet", "pennants"])


def test_letters_read_from_the_front_and_from_behind():
    """An L has its foot on the right of the one who reads it: -y seen from the front … +y looking at the truck is on the reader's right."""
    for near in (True, False):
        P = np.concatenate([p.V for p in K.letters("X", "dark", "L", .1, near=near)])
        low = P[P[:, 2] < -.03]
        assert low[:, 1].max() > P[P[:, 2] > .03][:, 1].max() + .02
    flaps = modular.model_of(piece(truck("site", along=[["mud_flaps", {"print": "name"}]]), "mud_flaps"), "close", False, F.BUDGET)
    left, right = ([p.V - [0, s * .9, 0] for p in flaps.parts if p.name == "MUD FLAP PRINT" and p.V[:, 1].mean() * s > 0] for s in (1, -1))
    assert np.allclose(np.concatenate(left), np.concatenate(right), atol=1e-6)            # both read the same, neither is a mirror picture


def test_stripes_stay_on_their_board():
    for w, h in ((.42, .42), (.56, .126)):
        P = np.concatenate([p.V for p in signs.stripes("S", "lens_red", w, h, 0.0)])
        assert np.abs(P[:, 1]).max() <= w / 2 + 1e-6 and np.abs(P[:, 2]).max() <= h / 2 + 1e-6
        area = sum(p.moved().T.shape[0] for p in signs.stripes("S", "lens_red", w, h, 0.0))
        assert area > 0


def test_the_roof_bar_has_three_heights():
    tops = [piece(truck("site", roof=[["light_bar", {"rise": r}]]), "light_bar") for r in ("low", "middle", "high")]
    z = [max(p.V[:, 2].max() for p in modular.model_of(q, "near", False, F.BUDGET).parts) for q in tops]
    assert z[0] + .1 < z[1] < z[2] - .1
    for q, high in zip(tops, z):
        t = q.module
        own = {"rise": ("low", "middle", "high")[z.index(high)]}
        assert high <= t.high(modular.values(t, own, {})) + 1e-3


def test_a_wide_load_brings_beacons_and_boards():
    lay = F.FRAME.layout(truck("long_round", permit="yes"))
    gives = {g for p in lay.puts for g in p.thing.gives}
    assert {"beacon", "marks"} <= gives


def test_the_kinds_of_lamps():
    got = {}
    for t in lights.MODULES:
        sp = with_(t, {})
        got[t.id] = {q.kind for q in modular.model_of(piece(sp, t.id), "near", False, F.BUDGET).lamps}
    assert got["beacons"] == got["amber_bar"] == got["grille_flash"] == {"beacon"}
    assert got["rear_reverse"] == {"reversing"} and got["roof_work"] == got["back_work"] == got["rear_work"] == got["side_work"] == {"work"}
    assert got["frame_row"] == got["cab_row"] == {"side_marker"} and got["bumper_lamps"] == {"front_fog"} and got["roof_markers"] == {"outline_front"}


