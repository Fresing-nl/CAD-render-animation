"""Task 0887f: what goes in and on a van – every thing with every choice within its limits and its room, its lamps, the road, the trades (no scene)."""
from __future__ import annotations

SECS = 59      # until a run has recorded it (task 1022)

import itertools

import pytest

bpy = pytest.importorskip("bpy")

import numpy as np                                                   # noqa: E402

from fresing_render.core import lamps as LA, vehicles as V            # noqa: E402
from fresing_render.core.vehicles import modular as M, spec as S, van_frame as F  # noqa: E402
from fresing_render.core.vehicles.van_fit import _trades as TR        # noqa: E402

THINGS = [t for t in F.modules("thing") if ".van_fit." in t.make.__module__]
TYPES = tuple(t.id for t in F.modules("van"))
MANY = {"thing": (10 ** 9,) * 4}                                      # no thinning: the numbers as drawn


def van(i="large", **kw):
    return V.new("van", design="van_" + i, **{"roof": "high", "rear_doors": "glass", **kw})


FACTS = {n: F.FRAME.layout(van()).facts(side=1, **({"length": n})) for n in (2.4, 3.2)}


def choices(t):
    """Every choice once beside the usual ones, sizes at both ends, the longest with the fullest."""
    out = [{}]
    for f in t.fields:
        out += [{f.id: o.id} for o in f.options[1:]] if f.sort == "one" else [{f.id: f.lo}, {f.id: f.hi}]
    return out


CASES = [(t.id, i) for t in THINGS for i in range(len(choices(t)))]


def drawn(t, own, level, long=2.4):
    facts = dict(FACTS[long])
    if any(f.id == "length" for f in t.fields):
        f = next(f for f in t.fields if f.id == "length")
        own = {"length": min(f.hi, 1.6), **own}
    v = M.values(t, own, facts)
    return v, M.model_of(M.Piece(t, v, (0, 0, 0), kind="thing"), level, False, MANY)


@pytest.mark.parametrize("i,k", CASES, ids=[f"{i}-{k}" for i, k in CASES])
def test_within_its_limit_its_room_and_its_lamps(i, k):
    t = F.module("thing", i)
    own = choices(t)[k]
    names = None
    for level, most in zip(("close", "near", "light"), F.BUDGET["thing"]):
        v, m = drawn(t, own, level)
        n = sum(len(p.T) for p in m.parts)
        long = any(f.id == "length" and own.get("length") == f.hi for f in t.fields)
        assert 0 < n <= most * (2.6 if long else 1.8 if i == "lamps" else 1), (level, n)     # (a very long shelf is thinned; ``lamps`` is 0883's)
        P = np.concatenate([p.V for p in m.parts])
        assert np.isfinite(P).all() and all(np.isfinite(p.N).all() and p.T.max() < len(p.V) for p in m.parts)
        lo, hi = P.min(0), P.max(0)
        e = .012
        if t.where in ("wall", "floor"):
            assert -t.room(v) - e < lo[0] and hi[0] < e and lo[2] > -e and hi[2] < t.high(v) + e, (level, lo, hi)
            assert (-t.deep(v) - e < lo[1] and hi[1] < e) if t.where == "wall" else max(-lo[1], hi[1]) < t.wide(v) / 2 + e, (level, lo, hi)
        elif t.where == "roof":
            A = np.array(t.area(v))
            assert A[:, 0].min() - .035 < lo[1] and hi[1] < A[:, 1].max() + .035 and A[:, 2].min() - .03 < lo[0] and hi[0] < A[:, 3].max() + .03 and hi[2] < t.high(v) + (.07 if "rack" in t.gives else e) and lo[2] > -.09, (level, lo, hi)
        elif t.where in ("rear", "front"):
            out = -lo[0] if t.where == "rear" else hi[0]
            assert out < t.room(v) + (.06 if t.mount == "grille" else .015), (level, out)
        elif t.where == "inside":
            assert max(-lo[1], hi[1]) < FACTS[2.4]["half"] + e and -e < lo[2] and hi[2] < v.inside_high + e and hi[0] < v.bulkhead + e
        elif t.where == "outside":
            assert max(-lo[1], hi[1]) < v.van_width / 2 + .07 and lo[2] > .10
        faces = {p.lamp.rpartition(":")[0] for p in m.parts if p.lamp}
        assert faces == {q.name for q in m.lamps}, level
        assert len({q.name for q in m.lamps}) == len(m.lamps) <= 12
        assert names in (None, faces) or level == "light" or i.startswith("amber_bar"), "the same lamps from near and from close by"
        names = faces
        for q in m.lamps:
            assert q.kind in LA.KINDS and abs(np.linalg.norm(q.aim) - 1) < .25 or q.name.startswith("step")


def test_what_is_chosen_is_seen():
    """Full, half, empty: less and less in it, and lighter."""
    for i in ("shelves", "parcel_shelves", "pallet", "roll_cage", "crates", "cases"):
        t = F.module("thing", i)
        got = [drawn(t, {"fill": f}, "close") for f in ("full", "half", "empty")]
        n, kg = [sum(len(p.T) for p in m.parts) for _v, m in got], [t.tonnes(v) for v, _m in got]
        assert n[0] > n[1] > n[2] and kg[0] > kg[1] > kg[2], (i, n, kg)
    for i, field in (("bar", "lamps"), ("bar_low", "lamps"), ("guard", "lamps")):
        t = F.module("thing", i)
        f = next(f for f in t.fields if f.id == field)
        for o in f.options:
            m = drawn(t, {field: o.id}, "near")[1]
            assert len(m.lamps) == {"none": 0, "two": 2, "four": 4}[o.id] and all(q.kind == "main" and q.aim[0] > .99 for q in m.lamps)


def test_the_number_plate_stays_free():
    """Marks and plates on the doors begin over the number plate and its lamps."""
    for i in ("rear_marks", "orange_rear", "flash_rear", "work_rear"):
        t = F.module("thing", i)
        for own in choices(t):
            P = np.concatenate([p.V for p in drawn(t, own, "close")[1].parts])
            assert P[:, 2].min() > .90, (i, own)


def refused(i="large", **kw):
    """What is in the way when nothing may give way."""
    return V.problems(S.read(S.write({**van(i), **kw})))


def test_marks_leave_the_handle_free():
    """The same marks on a van that says where its handle is: no sheet over it, on that door only."""
    t, hole = F.module("thing", "rear_marks"), (-.35, -.05, 1.15, 1.25)
    for style in ("chevron", "orange"):
        v = M.values(t, {"style": style}, {**FACTS[2.4], "rear_free": (hole,)})
        m = M.model_of(M.Piece(t, v, (0, 0, 0), kind="thing"), "close", False, MANY)
        on = lambda s: sum(_area(p, lambda P: (P[:, 1] * s > .06) & (P[:, 1] * s < .34) & (P[:, 2] > 1.152) & (P[:, 2] < 1.248)) for p in m.parts if p.name == "MARK SHEET")      # noqa: E731
        assert on(-1) == 0 < on(1), style
        assert {p.mat for p in m.parts} >= ({"mark_red", "mark_yellow"} if style == "chevron" else {"orange_plate", "plate_white"})


def _area(p, inside):
    """How much of a part lies there, by points spread over its triangles."""
    rng = np.random.default_rng(1)
    r = rng.random((400, 2))
    r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
    A, B, C = (p.V[p.T[:, k]] for k in range(3))
    P = A[:, None] + r[None, :, :1] * (B - A)[:, None] + r[None, :, 1:] * (C - A)[:, None]
    return int(inside(P.reshape(-1, 3)).sum())


def road(sp):
    return F.FRAME.layout(sp).road()


def test_what_the_road_does_not_allow_is_said():
    assert road(van(on_roof=["rack", "ladder"], at_rear=["towbar", "step"], at_front=["bar_low"])) == []
    for kw, word in (({"on_roof": ["light_bar"]}, "6.1"), ({"on_roof": [["markers", {"style": "amber"}]]}, "6.13"), ({"at_front": ["flash_front"]}, "5.9"), ({"at_rear": ["work_rear"]}, "5.10"), ({"at_front": [["bar", {"lamps": "four"}]]}, "6.1"),
                     ({"on_roof": ["beacon"]}, "at work"), ({"outside": ["side_lamps"]}, "driving")):
        got = road(van(**kw))
        assert len(got) == 1 and word in got[0] and V.problems(van(**kw)) == [], (kw, got)         # said, never refused
    assert road(van(on_roof=["markers"])) == [] and road(van(at_front=["bar"])) == []           # two more main beams make four: allowed
    assert len(road(van(at_front=["flash_front"], at_rear=["flash_rear"]))) == 1                   # once, not twice


def test_main_beams_are_counted_over_the_whole_van():
    both = van(at_front=[["bar_low", {"lamps": "two"}], "spots"])
    assert V.problems(both) == [] and road(both)[0].startswith("With these lamps the van has 6 main beams") and len(road(both)) == 1
    assert "3 main beams" in road(van(on_roof=["light_bar"]))[0]


def test_a_lining_takes_its_room():
    a, b, c = (F.FRAME.layout(van(left=["shelves"], floor=["pallet"], inside=q)) for q in ([], ["lining"], [["lining", {"kind": "cooled"}]]))
    wall = [next(p[5] for p in q.places() if p[0] == "shelves") for q in (a, b, c)]
    assert wall[0] > wall[1] > wall[2] and abs(wall[0] - wall[2] - .055) < 1e-6
    high = a.high_inside()
    tall = [["shelves", {"height": round(np.floor((high - .001) / .05) * .05, 2) if high < 2 else 2.0}]]
    assert "are free inside" in "; ".join(refused("medium", roof="low", left=[["parcel_shelves", {"height": 1.90}]], inside=["lining"])) and tall
    two = refused(inside=["lining", ["lining", {"kind": "plastic"}]])
    assert len(two) == 1 and "ining" in two[0]


def test_what_the_page_shows_can_be_added_to():
    """The page writes a shelf's length out; adding a bench to that list still finds room, a length chosen by hand stays."""
    for own in (None, 1.8):
        sp = van("medium", form="crew", length="l2", roof="high", left=["shelves"] if own is None else [["shelves", {"length": 1.8}]])
        lay = F.FRAME.layout(sp)
        if own is None:
            assert lay.value("left")[0] != "shelves"
            sp = V.change(sp, left=[*lay.value("left"), "bench"])
            assert len(F.FRAME.layout(sp).puts) == 2 and V.problems(sp) == []
        else:
            assert lay.value("left")[0][1]["length"] == 1.8


def test_what_needs_another_thing_says_so():
    for kw, words in (({"on_roof": ["walkway"]}, "roof rack"), ({"at_front": ["guard"]}, "four-wheel drive"), ({"rear_doors": "doors", "at_rear": ["grilles"]}, "windows in the rear doors"), ({"side_door": "none", "outside": ["door_lamp"]}, "sliding door"),
                      ({"at_front": ["bar", "bar_low"]}, "tube before the grille")):
        got = "; ".join(refused(**kw))
        assert words in got, (kw, got)
    assert V.problems(van(drive="four", at_front=["guard"])) == []
    assert refused(on_roof=["markers", "light_bar", "aerials", "solar"]) != [] and V.problems(van(on_roof=["markers", "beacon", "cooling"])) == []


@pytest.mark.parametrize("i", TYPES)
def test_every_trade_on_every_van(i):
    """One click: what this van takes is on it, what it does not take says why, and nothing is left in the way."""
    assert len(TR.TRADES) == 10
    for n in TR.TRADES:
        sp, said = TR.trade(V.new("van", design="van_" + i), n)
        assert V.problems(S.read(S.write(sp))) == [], (n, V.problems(sp))
        assert all(len(q) > 20 for q in said) and len(said) <= (6 if i != "city" else 12), (n, said)
        assert any(sp[q] for q in TR.LISTS), n
    assert TR.trade(sp, "road")[0] == sp                                 # the same click again changes nothing


def test_the_trades_are_whole_on_the_large_van():
    for n, t in TR.TRADES.items():
        sp, said = TR.trade(van(length="l4" if n in ("offshore", "parcel", "port") else "l3"), n)
        assert said == [], (n, said)
        lay = F.FRAME.layout(sp)
        assert {p.thing.id for p in lay.puts} == {S.entry(e)[0] for q in t.lists.values() for e in TR.listed(q)}
        assert t.label and t.about and len(lay.places()) >= 3
    looks = [S.write(TR.trade(van(), n)[0]) for n in TR.TRADES]
    assert all(a != b for a, b in itertools.combinations(looks, 2))
