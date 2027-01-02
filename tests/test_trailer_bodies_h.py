"""Boats, cars, trucks and machines on trailers (task 0884h): what carries a boat touches it, decks fit their cars, what opens, what is refused."""
from __future__ import annotations

SECS = 66      # until a run has recorded it (task 1022)

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import boat_fit, car_decks, modular, parts as P, spec, trailer_frame as F
from fresing_render.core.vehicles.trailer_bodies import cars as C
from fresing_render.core.vehicles.trailer_loads import boats

BOATS = ("semi_boat_motor", "semi_boat_sail", "semi_boat_long", "trailer_boat_yard", "trailer_boat_slip", "trailer_boat_rib")
CARS = ("semi_cars_open", "semi_cars_closed", "trailer_cars_open")
MACHINES = ("trailer_machine_three", "trailer_machine_five", "semi_trucks_open")
NEW = (*BOATS, *CARS, *MACHINES)


def trailer(i, **choices):
    return V.new(spec.design(i).kind, design=i, **choices)


def layout(sp):
    return F.FRAME.layout(sp)


def parts(sp, kind, *names):
    """The parts of one role in the trailer's place, in detail as near."""
    p = next(p for p in layout(sp).pieces() if p.kind == kind)
    return [q for q in modular.placed(p.module.make(p.v.at("near", False)), p).parts if len(q.T) and (not names or q.name.startswith(names))]


def tree(got):
    V_, T, n = [], [], 0
    for q in got:
        V_ += [Vector(x) for x in q.V]
        T += (q.T + n).tolist()
        n += len(q.V)
    return BVHTree.FromPolygons(V_, T)


@pytest.mark.parametrize("i", NEW)
def test_a_start_is_what_it_says_and_waits_for_the_owner(i):
    d, sp = spec.design(i), trailer(i)
    assert not d.offered and V.problems(sp) == [] and spec.legal(sp) == []
    for name, want in F.STARTS[i].items():
        have = sp.get(name) if sp.get(name) is not None else V.value(sp, name)
        assert have == want or isinstance(want, (tuple, list)) or have == pytest.approx(want), (name, want, have)
    assert V.read(V.write(sp)) == sp


# --------------------------------------------------------------------------------------------- boats
HULLS = [("semi_boat_motor", dict(load_length=8.0)), ("semi_boat_motor", dict(load_length=11.0)), ("semi_boat_long", {}), ("semi_boat_sail", {}), ("semi_boat_sail", dict(load_length=8.5)), ("trailer_boat_yard", {}),
         ("trailer_boat_slip", {}), ("trailer_boat_slip", dict(load="boat_motor", load_length=8.0, permit="yes")), ("semi_boat_motor", dict(load="boat_work", load_length=9.0))]


@pytest.mark.parametrize("i,choices", HULLS)
def test_pads_and_blocks_touch_the_hull_and_nothing_else_does(i, choices):
    """Every pad lies on the hull, the keel on its blocks; beams, wheels and arms stay clear of the boat."""
    sp = trailer(i, **choices)
    assert V.problems(sp) == []
    hull = tree(parts(sp, "load", "HULL", "FIN", "BULB"))
    pads, blocks = parts(sp, "body", "PAD"), parts(sp, "body", "KEEL PAD")
    pads = [q for q in pads if q.name == "PAD"]
    assert len(pads) >= 4 and len(pads) % 2 == 0 and len(blocks) >= 2
    for q in pads:
        near = min(hull.find_nearest(Vector(x))[3] for x in q.V)
        assert near < .03, (q.node, near)
    for q in blocks:
        top = q.V[np.argmax(q.V[:, 2])]
        assert min(hull.find_nearest(Vector((x, 0, top[2])))[3] for x in np.linspace(q.V[:, 0].min(), q.V[:, 0].max(), 5)) < .03
    solid = [q for kind in ("frame", "front") for q in (parts(sp, kind) if any(p.kind == kind for p in layout(sp).pieces()) else [])]
    solid += [q for p in layout(sp).pieces() if p.kind == "wheel" for q in modular.placed(p.module.make(p.v.at("light", False)), p).parts]
    solid += parts(sp, "body", "ARM TUBE", "ARM FOOT")
    hits = tree(solid).overlap(hull)
    assert not hits, len(hits)


def test_a_trailer_pulls_out_as_far_as_the_yacht_asks():
    out = {n: V.value(trailer("semi_boat_long", load_length=n), "pull") for n in (11.0, 14.0, 16.0)}
    assert out[11.0] == 0 and 0 < out[14.0] < out[16.0] <= 6.0


def test_the_fin_goes_down_between_the_beams():
    sail, motor = layout(trailer("semi_boat_sail")), layout(trailer("semi_boat_motor"))
    assert sail.floor < .45 < sail.F.beams and sail.load_at[1] == sail.floor
    assert motor.floor > sail.floor                                    # (a flat bottom rests on nothing but its keel: high enough for the wheels)
    with pytest.raises(ValueError):
        trailer("trailer_boat_rib", load="boat_sail", body="boat_bunks")


def test_any_hull_that_is_given_finds_its_pads():
    """A plain barge of somebody else's: points and triangles are enough."""
    x, y = np.linspace(0, 9, 19), np.array([-1.4, -1.2, 0, 1.2, 1.4])
    bow = np.clip(x / 2.5, .08, 1)
    R = np.array([[[d, q * b, z + (1 - b) * .8] for q, z in zip(y, (1.5, .35, .10 * 0, .35, 1.5))] for d, b in zip(x, bow)])
    k, n = R.shape[:2]
    T = [(a * n + j, (a + 1) * n + j, (a + 1) * n + j + 1) for a in range(k - 1) for j in range(n - 1)] + [(a * n + j, (a + 1) * n + j + 1, a * n + j + 1) for a in range(k - 1) for j in range(n - 1)]
    m = boats.given("boat_mine", "My boat", R.reshape(-1, 3), np.array(T), 4.2)
    try:
        sp = trailer("semi_boat_motor", load="boat_mine")
        assert V.problems(sp) == [] and layout(sp).weight == 4.0
        hull = tree(parts(sp, "load"))
        pads = [q for q in parts(sp, "body") if q.name == "PAD"]
        assert len(pads) >= 4 and all(min(hull.find_nearest(Vector(x))[3] for x in q.V) < .03 for q in pads)
    finally:
        F.drop("load", m.id)
        boat_fit.SHAPES.pop("boat_mine")


def test_the_wheel_arms_keep_the_wheels_on_the_ground():
    """Up and low the hubs are where the wheels are."""
    for state in ("up", "low"):
        sp = trailer("trailer_boat_yard", set_down=state)
        for q in parts(sp, "frame", "AXLE STUB"):
            z = (q.V[:, 2].min() + q.V[:, 2].max()) / 2
            assert z == pytest.approx(.434, abs=.004), state


def test_the_yard_trailer_sinks_with_everything_on_it():
    up, low = trailer("trailer_boat_yard"), trailer("trailer_boat_yard", set_down="low")
    a, b = layout(up), layout(low)
    for kind in ("body", "load"):
        z = [min(q.V[:, 2].min() for q in parts(sp, kind)) for sp in (up, low)]
        assert z[0] - z[1] == pytest.approx(.34, abs=.002), kind
    assert [w.at for w in a.pieces() if w.kind == "wheel"] == [w.at for w in b.pieces() if w.kind == "wheel"]
    assert min(q.V[:, 2].min() for q in parts(low, "load")) > .03     # (the keel still clears the ground)


def test_the_way_in_is_free_when_the_yard_trailer_is_open():
    """A U: with its beams out and its arms back nothing stands between the wheels from the rear to the front beam."""
    sp = trailer("trailer_boat_yard", load="none", keel_beams="out", arms="away")
    lay = layout(sp)
    x0, x1 = lay.x(lay.rear) - .5, lay.x(lay.front_d + .5)
    for p in lay.pieces():
        for q in modular.placed(p.module.make(p.v.at("near", False)), p).parts if p.module.make else ():
            T = q.V[q.T].mean(1)
            inside = (T[:, 0] > x0) & (T[:, 0] < x1) & (np.abs(T[:, 1]) < .55) & (T[:, 2] > .1)
            assert not inside.any() or p.kind == "lamps", (p.module.id, q.name)


# --------------------------------------------------------------------------------------------- what opens
STATES = [(i, n, o) for i, n in (("semi_boat_motor", "arms"), ("semi_boat_sail", "arms"), ("trailer_boat_yard", "arms"), ("trailer_boat_yard", "keel_beams"), ("trailer_boat_yard", "set_down"), ("semi_cars_closed", "car_doors"),
                                 ("trailer_machine_three", "ramps"), ("semi_trucks_open", "ramps")) for o in V.field_of(trailer(i), n).ids()[1:]]


@pytest.mark.parametrize("i,name,option", STATES)
def test_parts_that_open_stand_where_the_whole_one_has_them(i, name, option):
    sp = trailer(i, **{name: option})
    whole, split = F.make(sp, "light"), F.make(sp, "light", split=True)
    share = F.pose(sp)
    named = {m["node"]: m["name"] for m in layout(sp).moves()}
    away = {n for n in share if n in split.doors and n in named}
    assert away and all(len(named[n]) > 4 and named[n][0].isupper() for n in away)
    opened = [q for q in P.opened(split.parts, split.doors, share) if q.node in split.doors]
    have = np.concatenate([q.V for q in whole.parts if len(q.T)])
    from mathutils.kdtree import KDTree
    k = KDTree(len(have))
    for j, x in enumerate(have):
        k.insert(x, j)
    k.balance()
    lost = max((k.find(x)[2] for q in opened for x in q.V), default=0)
    assert lost < .02, (name, option, lost)


# --------------------------------------------------------------------------------------------- cars
def _body(sp):
    lay = layout(sp)
    return next(p for p in lay.pieces() if p.kind == "body").v


@pytest.mark.parametrize("i,least", (("semi_cars_open", 5), ("semi_cars_closed", 4), ("trailer_cars_open", 4)))
def test_cars_stand_on_the_decks_and_clear_of_each_other(i, least):
    t = C.Deck(_body(trailer(i)))
    load = C.load_of(t)
    assert len(load.stands) >= least and load.upper and load.lower
    assert car_decks.touching(load.carrier, load.stands) == []
    assert load.top <= 4.0 and load.rear <= t.length + .02


def test_more_cars_than_fit_are_refused_with_a_reason():
    with pytest.raises(ValueError) as e:
        trailer("trailer_cars_open", body_cars=("van",) * 6)
    assert "van" in str(e.value) and str(e.value)[0].isupper()


def test_cars_weigh_what_they_weigh():
    full, bare = layout(trailer("semi_cars_open")), layout(trailer("semi_cars_open", body_carries="none"))
    assert bare.weight == 0 < 4 < full.weight < full.most


def test_the_closed_one_is_shut_all_round_and_as_high_as_the_law_lets_it():
    s = layout(trailer("semi_cars_closed")).size()
    assert s.height == pytest.approx(4.0, abs=.002) and s.width <= 2.55
    out = tree(parts(trailer("semi_cars_closed"), "body", "SIDE WALL", "SIDE DOOR", "ROOF", "REAR GATE", "FRONT WALL"))
    for d, axis in (((0, 1, 0), 1), ((0, -1, 0), 1), ((0, 0, 1), 2), ((-1, 0, 0), 0), ((1, 0, 0), 0)):
        for x in (5.0, -2.0):
            assert out.ray_cast(Vector((x, .1, 2.2)), Vector(d))[0] is not None, (d, x)


# --------------------------------------------------------------------------------------------- machines, trucks, buses
def test_an_excavator_lies_on_the_low_bed_with_its_arm_over_the_step():
    for t in (6.0, 14.0, 22.0):
        sp = trailer("trailer_machine_five", load_tonnes=t)
        lay = layout(sp)
        bed = lay.bearing
        tracks = parts(sp, "load", "TRACK")
        lo, hi = min(q.V[:, 0].min() for q in tracks), max(q.V[:, 0].max() for q in tracks)
        assert lay.x(bed.d1) - .02 <= lo and hi <= lay.x(bed.d0) + .02 and lay.weight == t
        assert min(q.V[:, 2].min() for q in parts(sp, "load")) == pytest.approx(lay.floor, abs=.02)
        out = [q.V[q.V[:, 0] > lay.x(bed.d0)][:, 2].min() for q in parts(sp, "load") if q.V[:, 0].max() > lay.x(bed.d0)]
        assert min(out, default=9) > lay.at.decks[0].z                 # (what hangs over the step touches nothing)


def test_trucks_and_buses_stand_in_the_troughs():
    for load in ("truck", "bus"):
        sp = trailer("semi_trucks_open", load=load)
        lay = layout(sp)
        wheels = [q for q in parts(sp, "load") if q.mat == "rubber"]
        assert min(q.V[:, 2].min() for q in wheels) == pytest.approx(lay.floor - .10, abs=.02)
        assert max(np.abs(q.V[:, 1]).max() for q in wheels if q.V[:, 2].min() < lay.floor + .05) < lay.width / 2 - .02
    assert V.value(trailer("semi_trucks_open", load="bus", load_length=12.0), "pull") > 0


@pytest.mark.parametrize("i,choices,word", (("semi_boat_motor", dict(load="excavator"), "bed"), ("semi_flat_long", dict(load="boat_motor"), "keel"), ("semi_flat_long", dict(load="truck"), "trough"), ("semi_flat_long", dict(body="car_decks"), "cars"),
                                            ("semi_boat_motor", dict(load="block"), "keel")))
def test_what_does_not_fit_is_said(i, choices, word):
    """Another frame comes along, or the reason is said in a sentence."""
    try:
        sp, said = spec.change_said(trailer(i), **choices)
        assert said and V.problems(sp) == []
    except ValueError as e:
        assert word in str(e)


@pytest.mark.parametrize("i", NEW)
def test_shapes_stay_within_their_triangles(i):
    for p in layout(trailer(i)).pieces():
        if p.module.make is None or p.kind not in F.BUDGET:
            continue
        n = [sum(len(q.T) for q in modular.model_of(p, level, False, F.BUDGET).parts) for level in ("near", "light")]
        assert n[0] <= F.BUDGET[p.kind][1] and n[1] <= F.BUDGET[p.kind][2], (p.module.id, n)


def test_the_car_trailer_hangs_behind_the_car_transporter_truck():
    """The road train as it is sold: the truck of 0894c with its low coupling, the trailer behind it, together not longer than the law."""
    truck, _said = spec.change_said(V.new("truck", design="truck_town"), body="car_transporter", body_hitch="drawbar", body_length=6.4)
    both = V.change(truck, trailer=trailer("trailer_cars_open", legs="up"))
    row = spec.train(both)
    front = V.design_of(row[0][0]).size(row[0][0]).front
    assert 16.0 < front - min(x + V.design_of(q).size(q).rear for q, x in row) <= 18.75


def test_no_car_stands_through_the_roof_or_the_sides_of_the_closed_one():
    for more in ({}, {"car_doors": "rear"}, {"body_decks": "one"}, {"body_load": "mixed"}):
        sp = trailer("semi_cars_closed", **more)
        for p in layout(sp).pieces():
            if p.kind != "body":
                continue
            m = modular.placed(p.module.make(p.v.at("near", False)), p)
            shell = tree([q for q in m.parts if q.name in ("SIDE WALL", "ROOF", "FRONT WALL")])
            cars = [q for q in m.parts if q.name.startswith(("CAR", "BODY", "TYRE"))]
            assert cars and not tree(cars).overlap(shell), more


@pytest.mark.parametrize("start, choices", [("semi_boat_motor", {"load_look": k, "load_length": n}) for k in ("open", "cabin", "fly") for n in (7.0, 12.0)] + [("semi_boat_sail", {}), ("trailer_boat_rib", {"load_length": 6.0}), ("trailer_boat_rib", {})]
                         + [("trailer_boat_slip", {"load_look": k, "load_length": n}) for k in ("rear", "wheelhouse") for n in (7.0, 10.0)])
def test_a_deck_sunk_into_a_boat_never_breaks_through_its_side(start, choices, monkeypatch):
    """Seen from the side the hull is the same as the one with nothing sunk into it, up to a little below its edge."""
    sp = trailer(start, permit="yes", **choices)
    piece = next(p for p in layout(sp).pieces() if p.kind == "load")

    def hull():
        return [q for q in piece.module.make(piece.v.at("near", False)).parts if q.name in ("HULL", "HULL BOTTOM", "HULL STRIPE")]
    skin = tree(hull())
    with monkeypatch.context() as m:
        m.setattr(boats, "_within", lambda *a: .002)
        whole = hull()
    solid, P = tree(whole), np.vstack([q.V for q in whole])
    seen = 0
    for x in np.linspace(P[:, 0].min() + .05, P[:, 0].max() - .05, 60):
        for z in np.linspace(P[:, 2].min() + .1, P[:, 2].max(), 24):
            a, b = (t.ray_cast(Vector((x, 9.0, z)), Vector((0, -1, 0)))[0] for t in (skin, solid))
            if b is None or b.y < .1 or solid.ray_cast(Vector((x, 9.0, z + .12)), Vector((0, -1, 0)))[0] is None:
                continue                                               # (beside the boat, at its stem, at its edge)
            seen += 1
            assert a is not None and abs(a.y - b.y) < .01, (round(x, 2), round(z, 2))
    assert seen > 200


def test_a_fin_keel_rests_on_its_middle():
    """The blocks lie under the bulb where it is lowest, and touch it."""
    sp = trailer("semi_boat_sail")
    keel = np.vstack([q.V for q in parts(sp, "load")])
    low = keel[keel[:, 2] < keel[:, 2].min() + .035]
    pads = parts(sp, "body", "KEEL PAD")
    assert len(pads) >= 2
    for q in pads:
        assert low[:, 0].min() - .12 < q.V[:, 0].mean() < low[:, 0].max() + .12
        assert abs(q.V[:, 2].max() - keel[:, 2].min()) < .035


def test_vehicle_loads_keep_the_library_details_and_leave_the_rig_behind():
    from fresing_render.core.vehicles import car_deck_parts as decks
    helm = parts(trailer("trailer_boat_rib"), "load")
    assert {"THROTTLE", "WHEEL HUB", "JOCKEY SEAT"} <= {p.name for p in helm}
    for name in ("van", "estate"):
        if name == "estate" and spec.design("car_estate") is None:
            continue
        car = car_decks.CARS[name]
        placed = decks.aboard(car, "near", False, "gloss")
        assert all(p.node == "body" and not p.lamp for p in placed)
        assert any(p.name.startswith("CAR TYRE") for p in placed)
        assert min(p.V[:, 2].min() for p in placed) == pytest.approx(0., abs=.002)
    machine = parts(trailer("trailer_machine_five"), "load")
    assert len([p for p in machine if p.name == "CHAIN EYE"]) == 4
    bus = parts(trailer("semi_trucks_open", load="bus"), "load")
    assert len([p for p in bus if p.name == "HOOK PIN"]) == 8
