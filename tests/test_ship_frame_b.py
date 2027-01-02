"""Cut from test_ship_frame.py (no file over 5 minutes): the texts and refusals of the frame, every type at every length, ships with all they take."""
from __future__ import annotations

import json
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import boats as B                                       # noqa: E402
from fresing_render.core.boats import ship_frame as F, spec as SP                # noqa: E402
from fresing_render.core.vehicles import kit                                     # noqa: E402
from test_ship_frame import _lay, _new, check_rooms                              # noqa: E402

SPLIT_FROM = "test_ship_frame"  # a lane run that picks that file picks this one too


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


def _laden(design):
    """As many things on her as she takes."""
    sp = _new(design)
    for n in ("top", "ends", "stands", "cranes"):
        for o in F.FRAME.field(sp, n).options:
            for _ in range(3):
                now = F.FRAME.layout(sp).listed(n)
                if len(now) >= 12 or F.FRAME.why_not(sp, n, o.id):
                    break  # Asking again on the same layout gives the same refusal.
                sp = B.change(sp, **{n: [*now, o.id]})
    return sp


def test_what_goes_is_said():
    said = B.change_said(_new("bulk_carrier"), length=90)[1]
    assert said == ["Crane between the hatches: all 4 went: a ship of 90 m like this usually has none"]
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
    said = B.problems({**_new("crane_platform", length=165), "cranes": [["big_crane", {"stand": "port", **most}]] * 3})
    assert any(re.match(r"She would lean \d+ degrees to port", t) for t in said), said


def test_no_cable_lay_equipment():
    words = ("cable", "carousel", "tensioner", "chute", "quadrant", "a-frame", "aframe", "pipe-lay", "pipelay", "plough")
    said = " ".join([f"{m.id} {m.label}" for r in ("hull", "house", "funnel", "deck", "thing", "drive", "load", "unit") for m in F.modules(r)] + [f"{t.id} {t.label} {t.about}" for t in F._TYPES.values()]).lower()
    assert not [w for w in words if w in said]


@pytest.mark.parametrize("part", (1, 3))
def test_nothing_stands_out_of_its_room(part):
    check_rooms(part)


class OutfitChecks:
    def test_a_type_is_whole_at_every_length(self, design):
        """Nothing in the way of anything, and all her usual things there, at 21 lengths."""
        t = F._TYPES[design]
        for L in np.linspace(t.length[0], t.length[1], 21):
            lay = _lay({**_new(design), "length": round(float(L), 1)})
            assert not lay.clashes, (design, L, lay.clashes[0].text)
            for n in ("cranes", "stands", "ends", "top"):
                usual = [F.entry(e)[0] for e in F.usual_things(lay, n)]
                usual = [i for i in usual if F.module("thing", i).ships[0] <= lay.length <= F.module("thing", i).ships[1]]
                assert sorted(usual) == sorted(F.entry(e)[0] for e in lay.listed(n)), (design, L, n)

    def test_names_lie_on_the_plating(self, design):
        """No letter is torn over a gap or hangs beside the hull; every ship has her name on both sides or on the stern."""
        from fresing_render.core.boats import fit
        L = _lay(_new(design))
        p = next(q for q in L.pieces() if q.module.role == "hull")
        m = F.model_of(p, "near", 9.0)
        names = [q for q in m.parts if q.name in ("NAME", "DRAUGHT MARKS")]
        assert names, design
        tree = fit.tree_of(*m.hull) if m.hull and p.module.family != "tube" else None         # (the rubber tube is no part of it)
        plate = [q for q in m.parts if q.name in ("BULWARK", "BULWARK HULL")]                 # (a bulwark that stands free is plating too)
        also = fit.tree_of(np.concatenate([q.V for q in plate]), np.concatenate([q.T + sum(len(r.V) for r in plate[:k]) for k, q in enumerate(plate)])) if plate else None
        for q in names:
            e = np.linalg.norm(q.V[q.T] - q.V[q.T[:, (1, 2, 0)]], axis=2)
            assert e.max() < 2.2, (design, q.name, e.max())
            for v in q.V[:: max(1, len(q.V) // 40)] if tree else ():
                off = tree.find_nearest(v)[3]
                if off >= .05:                                         # (find_nearest is centimetres off on long thin triangles: ask straight at the plate)
                    hits = [tree.ray_cast([v[0], v[1] + d, v[2]], [0, -d, 0])[0] for d in (-1, 1)]
                    off = min([abs(h[1] - v[1]) for h in hits if h is not None], default=off)
                if off >= .05 and also:
                    off = min(off, also.find_nearest(v)[3])
                assert off < .05, (design, q.name, v)

    def test_a_laden_ship_keeps_its_triangles(self, design):
        lay = _lay(_laden(design))
        for level, most in (("light", 8000), ("far", 400)):
            assert kit.triangles(F.joined(lay, level).parts) <= most, (design, level)

    def test_rails_and_bollards_stand_free(self, design):
        L = _lay(_new(design))
        p = next(q for q in L.pieces() if q.module.role == "hull")
        if "busy" not in p.module.asks:
            return
        rooms = np.array([b for q in L.puts if q.module.role != "drive" for b in q.boxes])
        for i, own, P in F.model_of(p, "near").many:
            if i not in ("rail", "bitts"):
                continue
            for x, y, z, _a in np.array(P, float).reshape(-1, 4):
                inside = (rooms[:, 0] < x) & (x < rooms[:, 1]) & (rooms[:, 2] < y) & (y < rooms[:, 3]) & (rooms[:, 4] < z + .6) & (z + .6 < rooms[:, 5])
                assert not inside.any(), (design, i, x, y)
