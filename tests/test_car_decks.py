"""The car transporter's decks (task 0894c): which cars find a place, how each piece is tilted for them, what is said when they do not fit – and that what is
drawn, what the numbers say and what the planner of 0895 knows are the same thing."""
from __future__ import annotations

import sys
from pathlib import Path

import bpy  # noqa: F401  (brings mathutils)
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import truck_special_sheet as sheet  # noqa: E402
from fresing_render.core import park_plan  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import car_deck_parts as D, car_decks as C, kit, stand_ins, truck_frame as F  # noqa: E402
from fresing_render.core.vehicles.bodies import car_transporter as T  # noqa: E402
from fresing_render.core.vehicles.modular import Values  # noqa: E402

A = C.CARS
TOWN = C.Carrier(8.4, .825, ((6.0, .394),), (-1.94, -.10, 2.615), -2.0, 10.0)


def layout(text):
    sp, _ = sheet.spec("car_transporter " + text)
    la = F.FRAME.layout(sp)
    assert la.body.id == "car_transporter" and not la.clashes, [c.text for c in la.clashes]
    return sp, la, la.body_values()


def drawn(v, level="near", **own):
    got = {**v._got, **own}
    with kit.at_level(level):
        return T.MODULE.make(Values(T.MODULE, got, level))


def points(parts, names=None):
    return np.concatenate([p.V for p in parts if names is None or any(p.name.startswith(n) for n in names)])


def exact(s):
    """The car's outline where it stands: (d, z)."""
    M = s.matrix()
    P = np.array([(s.car.axle - u * s.car.length, 0, z) for u, z in s.car.line]) @ M[:3, :3].T + M[:3, 3]
    return np.column_stack([-P[:, 0], P[:, 2]])


# --------------------------------------------------------------------------------------------- the solver
@pytest.mark.parametrize("cars", [("hatch",) * 4, ("sports", "small", "hatch", "small"), ("sports",) * 5, ("suv", "suv"), ("sports", "saloon", "suv_large", "suv"), ("van", "small"), ("small",)])
@pytest.mark.parametrize("length", (6.0, 8.4, 9.4))
def test_the_cars_stay_under_four_metres_and_clear_of_one_another(cars, length):
    c = C.replace(TOWN, length=length, wheels=((.70 * length, .394),), rear=length + 1.6)
    load = C.arrange(c, tuple(A[i] for i in cars))
    assert load.stands and len(load.stands) <= len(cars) and bool(load.words) == (len(load.stands) < len(cars))
    assert C.touching(c, load.stands) == []
    for s in load.stands:
        q = exact(s)
        assert q[:, 1].max() <= C.TOP + 1e-6 and q[:, 0].min() >= c.front - 1e-6 and q[:, 0].max() <= c.rear + 1e-6
        assert abs(s.pitch) <= C.STEEP
        for d, z in s.wheels():                                            # its wheels stand on something
            p = load.pans[int(s.place) - 1] if s.upper else None
            on = p.z(d) if p else np.interp(d, *np.array(load.floor).T)
            assert abs(z - on) < .012 and (p is None or p.d0 < d < p.d1), (s, d, z, on)
    for a in load.upper:                                                   # an independent look: the straight way down from every car above to every roof below
        for b in load.lower:
            up, lo = exact(a), exact(b)
            for d, z in lo:
                if a.wheels()[0][0] < d < a.wheels()[1][0]:
                    assert z < load.pans[int(a.place) - 1].z(d) - .10


def test_more_cars_find_a_place_when_the_decks_tilt():
    c = C.replace(TOWN, length=9.4, wheels=((7.0, .394),), rear=10.06)
    cars = tuple(A[i] for i in T.LOADS["mixed"])
    load = C.arrange(c, cars)
    assert load.ok and len(load.stands) == 5 and max(abs(s.pitch) for s in load.upper) >= 9


def test_it_says_what_does_not_fit_and_why():
    five = C.arrange(TOWN, (A["hatch"],) * 5)
    assert len(five.stands) == 4 and five.words == ("A hatchback finds no place: with five hatchbacks it would be 4.40 m high; 4.00 m is allowed",)
    wide = C.arrange(TOWN, (A["small"], A["hatch"].sized(width=2.40)))
    assert len(wide.stands) == 1 and "2.40 m wide, 2.24 m between the posts" in wide.words[0]
    high = C.arrange(TOWN, (A["van"].sized(height=3.40),))
    assert not high.stands and "with a small van it would be 4.20 m high; 4.00 m is allowed" in high.words[0]
    high = C.arrange(TOWN, (A["van"].sized(height=3.60),))
    assert not high.stands and "3.60 m high on a deck of 0.82 m; 4.00 m is allowed" in high.words[0]
    assert C.arrange(TOWN, ()).ok


def test_the_low_car_goes_where_the_room_is_least():
    four = tuple(A[i] for i in ("suv", "sports", "saloon", "suv"))         # as they are given there is no way: the low ones go up
    load = C.arrange(TOWN, four)
    assert load.ok and {s.car.id for s in load.upper} == {"sports", "saloon"}
    assert C.arrange(TOWN, four, keep_order=True).words == ("An off-road car finds no place in this order; in another one there is room for all four",)
    kept = C.arrange(TOWN, (A["sports"], A["hatch"], A["small"]), keep_order=True)
    assert [s.car.id for s in kept.stands] == ["sports", "hatch", "small"]


def test_a_car_of_the_user_is_read_from_its_shape():
    """A car given as points (any model of the user's): its size, outline and wheels come out as they were made."""
    c = A["estate"]
    own = C.measured(points(stand_ins.car(c, "close")))
    assert abs(own.length - c.length) < .08 and abs(own.height - c.height) < .03 and abs(own.axle - c.axle) < .08 and abs(own.base - c.base) < .10
    load = C.arrange(TOWN, (own, A["small"]))
    assert load.ok and C.touching(TOWN, load.stands) == []
    with pytest.raises(ValueError, match="1.50 to 9.00 m long"):
        C.measured(np.random.default_rng(1).random((500, 3)) * (12, 2, 2))


# --------------------------------------------------------------------------------------------- on a truck
@pytest.mark.parametrize("text", ["", "length=5.0", "length=6.6 axles=6x2", "length=9.4 axles=6x4", "axles=8x4", "axles=10x4", "design=truck_site", "load=offroad", "load=vans", "top=cover", "decks=one", "over=no",
                                  "carries=half", "carries=none", "look=yours", "lift=scissor", "load=high_below steel=painted hitch=drawbar"])
def test_what_is_drawn_is_as_large_as_it_says(text):
    _sp, la, v = layout(text)
    z = la.size()
    assert z.height <= 4.0 + 1e-6 and z.front - z.rear <= 12.0 + 1e-6 and z.width <= 2.55 + 1e-6
    mo = drawn(v)
    P = points(mo.parts) + (la.body_front, 0, la.frame_z)
    assert P[:, 2].max() <= z.height + .02 and (P[:, 2].max() >= z.height - .06 or z.height < v.cab_roof + .01)
    assert P[:, 0].min() >= z.rear - .03 and P[:, 0].max() <= z.front + .03 and np.abs(P[:, 1]).max() <= 1.275 + .002
    assert P[:, 2].min() >= .25                                            # nothing hangs lower than a car's sill
    names = {q.name for q in mo.lamps}
    assert {"stop.L", "stop.R", "tail.L", "tail.R", "turn_rear.L", "turn_rear.R", "plate", "reverse.L", "rear_fog", "reflex.L"} <= names
    for q in mo.lamps:
        assert .35 <= q.at[2] + la.frame_z <= 4.0 or q.kind in ("side_marker",), q.name        # UN R48: no lamp lower than 0.35 m


def test_every_choice_changes_what_is_drawn():
    _sp, _la, v = layout("")
    base = {f.id: v._got[f.id] for f in T.MODULE.fields}
    n0 = points(drawn(v).parts)
    for f in T.MODULE.fields:
        if f.sort != "one":
            continue
        for o in f.options[1:]:
            if f.id == "over" or (f.id, o.id) in (("places", "four"), ("places", "five")):        # (what comes out the same on this truck)
                continue
            P = drawn(v, **{f.id: o.id})
            Q = points(P.parts)
            assert Q.shape != n0.shape or not np.allclose(Q, n0) or {p.mat for p in P.parts} != {p.mat for p in drawn(v).parts}, (f.id, o.id)
    assert base["places"] == "auto"


def test_a_number_that_does_not_fit_is_refused_in_words():
    sp, _la, _v = layout("")
    with pytest.raises(ValueError, match="Three off-road cars find no place: there is room for two of these five"):
        V.change(sp, body_load="offroad", body_places="five")
    more, said = V.change_said(sp, body_places="four", body_load="electric")          # heavy ones: another axle, or a longer body, and it says so
    la = F.FRAME.layout(more)
    assert len(T.load_of(la.body_values()).stands) == 4 and not la.clashes


def test_cars_chosen_one_by_one():
    sp, _la, _v = layout("")
    sp = V.change(sp, body_cars=["sports", "suv", ["own", {"length": 3.9, "height": 1.40}]])
    got = T.load_of(F.FRAME.layout(sp).body_values()).stands
    assert sorted(s.car.id for s in got) == ["own", "sports", "suv"]
    assert next(s.car for s in got if s.car.id == "own").length == pytest.approx(3.9)


def test_it_carries_what_the_cars_weigh():
    _sp, la, v = layout("load=electric")
    kg = sum(s.car.weight for s in T.load_of(v).stands)
    assert T.MODULE.least(v) == pytest.approx(kg / 1000) and la.most - la.empty >= kg / 1000
    assert la.xs[-1][0] - la.rails_end() < .5 < la.xs[-1][0] - la.end       # the truck's own rails end behind the axle, the body goes on


def test_the_trailer_coupling_lies_under_the_deck():
    sp, la, _v = layout("hitch=drawbar")
    x, y, z = V.couplings(sp)["drawbar"] if hasattr(V, "couplings") else la.coupling()["drawbar"]
    assert y == 0 and .30 <= z <= .60 and x < la.xs[-1][0] - .5
    assert "drawbar" not in la.__class__(V.change(sp, body_hitch="none")).coupling()
    assert "own lamps" in V.why_not(sp, "rear", "drawbar")


def test_no_part_of_the_machine_runs_through_a_car():
    """Arms, posts, trays, beams, rams and ropes stay out of the cars' bodies, the cars out of one another."""
    for text in ("", "length=9.4", "length=5.0", "load=high_below lift=scissor", "axles=8x4"):
        _sp, la, v = layout(text)
        load = T.load_of(v)
        b = T.Shop(v)
        w = T.works(b, v)
        with kit.at_level("near"):
            mo = drawn(v)
        steel = points([p for p in mo.parts if not p.name.startswith(("CAR ", "WHEEL", "CHOCK", "RATCHET", "STRAP"))])
        more = [p for p in mo.parts if not p.name.startswith(("CAR ", "WHEEL", "CHOCK", "RATCHET", "STRAP"))]
        steel = np.concatenate([steel] + [p.V[p.T].mean(1) for p in more] + [(p.V[p.T[:, [0, 1, 2]]] + p.V[p.T[:, [1, 2, 0]]]).reshape(-1, 3) / 2 for p in more])
        for k, s in enumerate(load.stands):
            M = np.linalg.inv(w.car_matrix(k))
            Q = steel @ M[:3, :3].T + M[:3, 3]                             # in the car's own coordinates
            u = (s.car.axle - Q[:, 0]) / s.car.length
            top = np.interp(u, *np.array(s.car.line).T, left=-9, right=-9)
            shrink = np.interp(Q[:, 2], [.3, .75 * s.car.height, s.car.height], [.95, .90, .62])
            inside = (u > .05) & (u < .95) & (Q[:, 2] > s.car.under[1] + .06) & (Q[:, 2] < top - .05) & (np.abs(Q[:, 1]) < s.car.width / 2 * shrink)
            assert not inside.any(), (text, s.place, s.car.id, Q[inside][:3])


@pytest.mark.parametrize("text", ["", "length=9.4", "length=6.0", "axles=6x2 load=hatch"])
def test_loading_its_deck_comes_down_and_meets_the_ramps(text):
    _sp, la, v = layout(text)
    mo = drawn(v, pose="loading")
    P = points(mo.parts, ("RAMP SHOE",))
    assert abs(P[:, 2].min() + la.frame_z) < .02                           # on the road
    ramp = points(mo.parts, ("RAMP RUNG",))
    k = ramp[:, 0].argmax()
    w = T.works(T.Shop(Values(T.MODULE, {**v._got, "pose": "loading"}, "near")), Values(T.MODULE, {**v._got, "pose": "loading"}, "near"))
    lip = w.lip()
    assert abs(-ramp[k, 0] - lip[0]) < .25 and abs(ramp[k, 2] + la.frame_z - lip[1]) < .12
    assert lip[1] < 1.35


# --------------------------------------------------------------------------------------------- the places as data
@pytest.mark.parametrize("text", ["", "length=9.4", "length=6.0", "load=offroad", "design=truck_site", "decks=one", "load=high_below", "load=low", "length=5.0", "design=truck_site axles=6x4 length=9.4 load=low",
                                  "design=truck_site length=7.3", "top=cover length=8.0", "design=truck_site length=5.6 load=vans", "design=truck_site axles=8x4 length=8.85 load=estate", "design=truck_site axles=8x4 length=8.4 over=no load=hatch"])
def test_the_planner_drives_every_car_on(text):
    _sp, la, v = layout(text)
    load = T.load_of(v)
    site = T.site(v, la.body_front)
    assert site.check() == []
    assert [s.id for s in site.slots] == [s.place for s in load.stands]
    cars = [C.vehicle(s.car, f"car {s.place}", (-25 - 7 * (k // 2), -3 + 6 * (k % 2), 0)) for k, s in enumerate(load.stands)]
    got = park_plan.load(site, cars, {f"car {s.place}": park_plan.Wish(s.place) for s in load.stands})
    assert got.refused == {}, got.refused
    assert not [q for q in got.notes if "cannot" in q], got.notes          # … and the decks go to how they stand on the road
    assert {n: q[0] for n, q in got.standing.items()} == {f"car {s.place}": s.place for s in load.stands}
    for s, q in zip(load.stands, site.slots):
        assert q.length >= s.car.length - 1e-6 and q.height >= s.car.height - 1e-6 and q.weight >= s.car.weight


def test_a_real_van_of_the_app_stands_on_its_place():
    """The app's own van, put in a place by the same matrix: its wheels on the track, its roof under 4.00 m."""
    from fresing_render.core.vehicles.designs import van_draft
    design = next(d for d in V.designs_of("van", offered=False))
    sp = V.new("van", design=design.id)
    mo = V.make(sp, "near") if hasattr(V, "make") else van_draft.make(sp, "near")
    P = points(mo.parts)
    own = C.measured(P, "Van", "van_app", 2300)
    one = C.arrange(C.replace(TOWN, decks=1, cab=None, front=.06), (own,))
    assert one.ok
    s = one.stands[0]
    M = s.matrix(TOWN.frame)
    Q = P @ M[:3, :3].T + M[:3, 3]
    z = Q[:, 2] + TOWN.frame
    assert z.max() <= 4.0 and abs(z.min() - min(a for _d, a in s.wheels())) < .08


# --------------------------------------------------------------------------------------------- pieces
def test_the_tracks_have_real_holes():
    p = D.punched("T", "galv", 2.0, .4, 1.06)
    a = p.V[p.T]
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    flat = np.abs(p.V[p.T][:, :, 2]).max(1) < 1e-9
    assert (n[flat][:, 2] > 0).all()                                       # looks up
    area = np.linalg.norm(n[flat], axis=1).sum() / 2
    assert .80 < area / (2.0 * .66) < .97                                  # open where the holes are


@pytest.mark.parametrize("i", sorted(A))
def test_the_stand_ins_are_as_large_as_they_say(i):
    c = A[i]
    for level, most in (("close", 7500), ("near", 1500), ("light", 200)):
        for cover in (False, True):
            parts = stand_ins.car(c, level, cover)
            P = points([p for p in parts if p.name != "CAR MIRROR"])
            assert sum(len(p.T) for p in parts) <= most, (level, cover)
            assert abs(P[:, 0].max() - c.axle) < .10 and abs(np.ptp(P[:, 0]) - c.length) < .12 and P[:, 2].max() <= c.height + .012 and np.ptp(P[:, 1]) <= c.width + .02


def test_it_is_worked_out_quickly():
    import steady
    five = tuple(A[i] for i in T.LOADS["mixed"])

    def once():
        C._fit.cache_clear(), C.arrange.cache_clear()
        C.arrange(TOWN, five)
    assert steady.scaled(*steady.best(once, 3)) < 2.5


def test_a_trailer_and_a_long_one_are_made_from_the_same_kit():
    """What 0884h builds on: no cab in front, cars over the drawbar, more than five of them."""
    trailer = C.Carrier(9.0, .72, ((4.6, .40), (5.5, .40)), None, -.6, 9.9)
    long_ = C.Carrier(13.6, .80, ((8.6, .42), (9.6, .42), (10.6, .42)), None, -.9, 14.6)
    for c, cars, least in ((trailer, (A["hatch"],) * 4, 4), (long_, (A["hatch"], A["small"]) * 4, 7)):
        load = C.arrange(c, cars)
        assert len(load.stands) >= least and C.touching(c, load.stands) == [] and load.top <= 4.0
        assert bool(load.words) == (len(load.stands) < len(cars)) and all("seven of these eight" in q or "4.00 m" in q for q in load.words)
        assert len(C.places(load).slots) == len(load.stands)


def test_the_planner_counts_with_the_way_round_a_place_asks_for(monkeypatch):
    """While it looks for an order nobody stands there yet: a place entered only backwards must count as one standing backwards (a nose is lower than a tail)."""
    _sp, la, v = layout("load=high_below")
    load, seen, real = T.load_of(v), [], park_plan._deck_moves
    monkeypatch.setattr(park_plan, "_deck_moves", lambda scene, was, to, standing, who=None: seen.extend(standing) or real(scene, was, to, standing, who))
    site = T.site(v, la.body_front)
    park_plan.load(site, [C.vehicle(s.car, f"car {s.place}", (-25 - 7 * k, 0, 0)) for k, s in enumerate(load.stands)])
    turned = {q.id for q in site.slots if q.enter == ("backwards",)}
    assert turned and len(seen) > 8 and all(back == (i in turned) for _v, i, back in seen)


def test_who_stays_behind_and_what_is_said_of_it():
    """From the independent test: the wide one goes first, then the highest – and only the wide one is said to be too wide."""
    own = lambda n, w, h: C.replace(A["hatch"].sized(length=n, width=w, height=h), id="own", label="Your own car")        # noqa: E731
    got = C.arrange(TOWN, (A["electric"], own(2.5, 1.45, 2.6), A["suv"], A["suv_large"], own(2.5, 2.3, 1.0)))
    assert len(got.stands) == 3 and got.words[0] == "Your own car finds no place: 2.30 m wide, 2.24 m between the posts"
    assert "2.30" not in " ".join(got.words[1:])
    steep = C.arrange(C.replace(TOWN, length=5.0, rear=6.6, frame=1.12, wheels=((3.4, .52),)), (A["sports"].sized(length=4.9),) * 3)
    assert not steep.stands and "too steep for so low a nose" in steep.words[0]
    free = C.arrange(C.replace(TOWN, length=5.0, rear=10.0), (A["small"],) * 5)        # room behind a short deck: still nobody near the road
    assert min(s.z for s in free.stands) > .5
    two = C.arrange(TOWN, (own(4.2, 1.9, 1.5),) * 6)
    assert two.words and "your own cars find no place" in two.words[0] and " of your own cars" in two.words[0]


@pytest.mark.parametrize("name", list(A))
@pytest.mark.parametrize("level", ["near", "close"])
def test_a_drawn_car_stays_inside_the_outline_it_is_worked_out_with(name, level):
    from fresing_render.core.vehicles import stand_ins
    c = A[name]
    T = np.concatenate([p.V[p.T] for p in stand_ins.car(c, level) if p.name not in ("CAR TYRE", "CAR RIM", "CAR RIM GAP", "CAR MIRROR")])
    r = np.array([(a, b, 1 - a - b) for a in np.linspace(0, 1, 5) for b in np.linspace(0, 1, 5) if a + b <= 1])
    P = np.einsum("kj,tjc->tkc", r, T).reshape(-1, 3)
    u, (ul, zl), (a, b, e) = c.axle - P[:, 0], np.array(c.line).T, c.under
    in_ = (u > .05) & (u < c.length - .05)
    assert (P[:, 2] - np.interp(u / c.length, ul, zl))[in_].max() < .012
    assert (np.interp(u, [.02, c.axle, c.axle + c.base, c.length - .02], [a, b, b, e]) - P[:, 2])[in_].max() < .012
    assert c.height - .035 < P[:, 2].max() <= c.height


def test_wide_and_heavy_cars_that_find_a_place_are_let_onto_it():
    _sp, la, v = layout("")
    car = C.replace(A["estate"].sized(width=2.20), id="own", label="Your own car", weight=3000)
    load = C.arrange(T.carrier(v), (car, A["small"], car))
    assert len(load.stands) == 3
    got = park_plan.load(C.places(load, la.body_front), [C.vehicle(s.car, s.place, (-25 - 7 * k, 0, 0)) for k, s in enumerate(load.stands)], {s.place: park_plan.Wish(s.place) for s in load.stands})
    assert got.refused == {}


@pytest.mark.parametrize("text", ["", "length=5.5", "length=9.4", "design=truck_site", "lift=scissor", "decks=one", "top=cover"])
def test_nothing_goes_into_the_road_and_no_arm_through_the_levers(text):
    _sp, la, v = layout(text)
    mo = drawn(v, pose="loading")
    for p in mo.parts:
        assert p.V[:, 2].min() + la.frame_z > -.004, p.name
    if "decks=one" not in text:                                            # the racks stand ahead of where the arms lie now
        a, e = (points(mo.parts, q) for q in (("LIFTING ARM", "ARM FOOT"), ("LEVER BOX", "SPARE CHOCK", "STRAP ROLL", "RACK BAR")))
        assert e[:, 0].min() > a[:, 0].max() + .02


@pytest.mark.parametrize("text", ["carries=none", "", "carries=none length=6.0", "length=9.4 axles=6x2 carries=none"])
def test_the_pulled_out_deck_reaches_the_ramps_without_a_gap(text):
    _sp, la, v = layout(text)
    mo, load = drawn(v, pose="loading"), T.load_of(v)
    lip = C.rig(load).lip()[0]
    rows = sorted((float(-p.V[:, 0].max()), float(-p.V[:, 0].min())) for p in mo.parts if p.name in ("DECK TRACK", "PULL-OUT TRACK", "RAMP RUNG", "RAMP SHOE") and p.V[:, 1].min() > 0)
    end = rows[0][1]
    for a, b in rows:
        assert a < end + (.10 if end < lip - .05 else .25), (a, end)
        end = max(end, b)
    assert end > lip + 2.5
