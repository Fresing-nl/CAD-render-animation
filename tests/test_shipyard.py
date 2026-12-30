"""What takes a boat or ship out of the water (task 0900a, ``core/shipyard/``): fits any hull, holds her, moves, refuses in words."""
import math

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import shipyard as Y
from fresing_render.core.shipyard import samples, spec

IDS = "pile_lift floating_lift post_lift davits yard_crane boat_forklift stands boat_ramp slipway ship_lift floating_dock dry_dock ways_end ways_side airbags loadout building_dock side_slip spmt rail_bogies".split()


def box(x0, x1, y0, y1, z0, z1):
    P = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return P, [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), *(t for i in range(4) for j in [(i + 1) % 4] for t in ((i, j, j + 4), (i, j + 4, i + 4)))]


def catamaran():
    P, T = [], []
    for b in (box(-11, 9, 2.6, 4.4, -1.4, 1.2), box(-11, 9, -4.4, -2.6, -1.4, 1.2), box(-10, 8, -4.4, 4.4, 1.0, 2.0)):
        T += [tuple(i + len(P) for i in t) for t in b[1]]
        P += b[0]
    return P, T


@pytest.fixture(scope="module")
def boats():
    b = {n: Y.Boat(*samples.hull(n)) for n in samples.NAMES}
    b["catamaran"] = Y.Boat(*catamaran(), 0.0)
    b["numbers"] = Y.Boat.numbers(80, 14, 4.5, 2600)
    return b


def every(boats):
    return [(k, n) for k in Y.kinds() for n, b in boats.items() if not Y.why_not(k.id, b)]


def test_all_twenty_kinds_are_found_and_each_has_a_boat(boats):
    assert {k.id for k in Y.kinds()} == set(IDS)
    assert {k.id for k, _n in every(boats)} == set(IDS)
    for n, b in boats.items():
        assert Y.fitting(b), n


@pytest.mark.parametrize("kind", IDS)
def test_dry_at_rest_afloat_at_one_end_and_not_too_heavy(boats, kind):
    for n, boat in boats.items():
        if Y.why_not(kind, boat):
            continue
        m = Y.make(kind, boat)
        M, floats = m.boat_at()
        assert not floats and m.triangles() <= (110000 if "dock" in kind else 80000), (kind, n, m.triangles())
        assert m.triangles() > Y.make(kind, boat, "light").triangles()
        # at rest she is clear of the water, but for a stern over the end of a slope
        if kind not in ("ways_end", "airbags"):
            low = (boat.V @ M[:3, :3].T + M[:3, 3])[:, 2].min()
            assert low > m.water - .05 or kind in ("dry_dock", "building_dock"), (kind, n, low, m.water)
        v = m.afloat()
        assert bool(v) == (kind not in ("stands", "loadout")), (kind, n)
        if v:
            M, _ = m.boat_at(v)
            assert abs(M[2, 3] + boat.z - m.level(v)) < 1e-6 and np.allclose(M[:3, :3] @ (0, 0, 1), (0, 0, 1)), (kind, n)   # level, on her marks
            assert m.level(v) - (M[2, 3] + boat.bottom) == pytest.approx(boat.draught, abs=1e-6)
        assert all(isinstance(q, (int, float, str)) for f in m.facts.values() for q in (f if isinstance(f, tuple) else (f,)))


def test_every_choice_makes_something(boats):
    for k in Y.kinds():
        n = next(n for q, n in every(boats) if q is k)
        for f in k.fields:
            for c in ([c[0] for c in f.options] if f.options else [f.lo, f.hi]):
                m = Y.make(k.id, boats[n], "light", **{f.id: c})
                assert m.places and not m.boat_at()[1], (k.id, f.id, c)
        assert Y.make(k.id, boats[n], "light", ground="off").triangles(True) < Y.make(k.id, boats[n], "light").triangles(True) or k.id in IDS[:4]


def test_numbers_that_move_do_move_and_ropes_follow(boats):
    for k, n in every(boats):
        m = Y.make(k.id, boats[n], "light")
        rest = m.pose({})
        for c in m.controls.values():
            if c.id == "water":
                assert m.level({"water": c.hi}) > m.level({"water": c.lo})
                continue
            at = m.pose({c.id: c.hi if abs(c.hi - c.rest) > abs(c.lo - c.rest) else c.lo})
            assert any(not np.allclose(at[i], rest[i], atol=1e-4) for i in rest), (k.id, c.id)
        with pytest.raises(Y.YardError):
            m.values({"not there": 1})
        ends = m.rope_ends({})
        assert len(ends) == len(m.ropes) and all(np.isfinite(np.asarray(e[:2] if isinstance(e, tuple) else e, float)).all() for e in ends)


def test_blocks_stand_under_her_and_none_goes_into_her(boats):
    boat = boats["coaster"]
    for kind in ("dry_dock", "floating_dock"):
        m = Y.make(kind, boat)
        assert m.facts["keel_blocks"] > 30 and m.facts["bilge_blocks"] > 10
    cat = Y.make("dry_dock", boats["catamaran"])
    assert cat.facts["keel_blocks"] >= 12                                              # a row under each hull
    fin = Y.make("stands", boats["yacht"])
    assert boats["yacht"].fin and fin.facts["supports"] >= 6 and fin.facts["keel_blocks"] >= 1


def test_her_numbers_size_the_yard():
    small, big = Y.Boat.numbers(30, 7, 2.2, 260), Y.Boat.numbers(110, 19, 5.8, 8800)
    a, b = Y.make("ship_lift", small, "light").facts, Y.make("ship_lift", big, "light").facts
    assert b["platform"][0] > a["platform"][0] and b["hoists"] > a["hoists"] and b["cradles"] > a["cradles"]
    assert a["hoists"] * a["hoist"] >= 1.2 * 260 and b["hoists"] * b["hoist"] >= 1.2 * 8800
    f = Y.make("floating_dock", big, "light").facts
    assert f["lifts"] >= 8800 and 20 < f["inside"] < 27                                # a real one for 9,500 t: 23.8 m (REF-yard.md)
    assert Y.make("airbags", big, "light").facts["bags"] > Y.make("airbags", small, "light").facts["bags"]


def test_refusals_say_why(boats):
    assert "80 m long" in Y.why_not("pile_lift", boats["numbers"]) or "t at most" in Y.why_not("pile_lift", boats["numbers"])
    assert "short, deep keel" in Y.why_not("floating_dock", Y.Boat(boats["yacht"].V * 2, boats["yacht"].T, 0.0))
    assert "from 18 m" in Y.why_not("dry_dock", boats["motor"])
    with pytest.raises(Y.YardError):
        Y.make("pile_lift", boats["coaster"])
    with pytest.raises(Y.YardError):
        Y.make("no such thing", boats["motor"])


def test_the_boat_is_measured_right():
    b = Y.Boat(*box(-10, 10, -3, 3, -1.5, 2), 0.0)
    assert (b.length, b.beam, b.draught) == pytest.approx((20, 6, 1.5)) and b.weight == pytest.approx(20 * 6 * 1.5 * 1.025, rel=.03)
    assert b.flat(0.0) == pytest.approx(3, abs=.2) and len(b.keel) == 1 and not b.fin
    c = Y.Boat(*catamaran(), 0.0)
    assert len(c.keel) == 2 and abs(abs(c.keel[0].y) - 3.5) < 1.0
    flipped = Y.Boat(b.V, b.T[:, ::-1], 0.0)                                           # patches turned inside out weigh the same
    assert flipped.weight == pytest.approx(b.weight, rel=.05)


def test_her_heel_going_in_sideways_ends_level(boats):
    m = Y.make("ways_side", boats["coaster"], "light")
    heel = lambda v: math.degrees(math.acos(min(1, (m.boat_at(v)[0][:3, :3] @ (0, 0, 1))[2])))          # noqa: E731
    assert heel({}) == pytest.approx(math.degrees(math.atan(1 / 8)), abs=.05) and heel(m.afloat()) < 1e-3


def test_every_material_and_the_scene(boats):
    from fresing_render.blender import shipyard as B
    from fresing_render.core.shipyard import looks
    used = {p.mat for k, n in every(boats) for ps in Y.make(k.id, boats[n], "light").pieces.values() for p in ps}
    assert used <= set(looks.PLAIN), used - set(looks.PLAIN)
    sc = bpy.context.scene
    before = len(bpy.data.objects)
    m = Y.make("floating_dock", boats["coaster"], "light")
    y = B.Yard(sc, m, at=(5, 0, 1))
    hull = bpy.data.objects.new("her", B.mesh("her", samples.dressed("coaster")))
    sc.collection.objects.link(hull)
    y.carry(hull)
    y.pose(m.afloat())
    bpy.context.view_layer.update()
    assert hull.matrix_world.translation.z == pytest.approx(m.boat_at(m.afloat())[0][2, 3] + 1, abs=1e-3)
    bpy.data.objects.remove(hull)
    y.remove()
    assert len(bpy.data.objects) == before
    assert isinstance(m, spec.Model)


def test_what_floats_carries_what_it_promises(boats):
    """0976/i: the tanks as they are drawn, as deep as they lie at rest, hold up her weight and their own – in sea water, with nothing to spare counted."""
    seen = set()
    for n, boat in {**boats, "0976/i": Y.Boat.numbers(7, 2.3, .4, 1.7)}.items():
        for kind, name in (("floating_lift", "AIR TANK"), ("floating_dock", "PONTOON"), ("spmt", "PONTOON"), ("rail_bogies", "PONTOON"), ("loadout", "BARGE")):
            if Y.why_not(kind, boat):
                continue
            m = Y.make(kind, boat)
            up = 0.0
            for i, P in m.pieces.items():
                for p in P:
                    if p.name == name:
                        lo, hi = p.V.min(0), p.V.max(0)
                        up += (hi[0] - lo[0]) * (hi[1] - lo[1]) * max(0.0, min(hi[2], m.water) - lo[2]) * 1.025
            f = m.facts
            load = f.get("capacity") or f.get("lifts") or f.get("carries") or boat.weight
            assert up >= load + f["own_weight"], (kind, n, round(up, 1), load, f["own_weight"])
            assert load >= boat.weight, (kind, n)
            seen.add(kind)
    assert len(seen) == 5


def test_supports_stand_along_the_whole_ship(boats):
    """The ways of a launch sideways and a barge's shoes stood bunched at one end of a long ship."""
    b = Y.Boat.numbers(110, 11.4, 3.2, 3600)
    for kind, name in (("ways_side", "GROUND WAY"), ("loadout", "SKID SHOE"), ("side_slip", "CRADLE")):
        m = Y.make(kind, b)
        x = [M[0, 3] + p.V[:, 0].mean() for i, node, M in m.places for p in m.pieces[i] if name in p.name]
        assert max(x) - min(x) > .6 * b.length, (kind, min(x), max(x))


def test_people_work_there_and_stand_on_something(boats):
    for k in Y.kinds():
        b = next(b for n, b in boats.items() if not Y.why_not(k.id, b))
        assert Y.make(k.id, b).people, k.id
        assert not Y.make(k.id, b, "light").people, k.id


def test_large_ships(boats):
    """A hull of 330 m and one of 230 m, without cargo: what is made for them takes them and moves them."""
    big, long_ = Y.Boat.numbers(330, 48, 6.2, 58000), Y.Boat.numbers(230, 32, 3.0, 16700)
    assert not Y.why_not("building_dock", big) and not Y.why_not("ways_end", big) and not Y.why_not("dry_dock", big)
    assert "30,000 t" in Y.why_not("ship_lift", big)
    for kind in ("ways_end", "ship_lift", "rail_bogies", "spmt"):
        m = Y.make(kind, long_)
        assert m.afloat(), kind
    m = Y.make("ways_side", Y.Boat.numbers(110, 11.4, 1.2, 1200))
    assert any(q.node == "tilting ways" for q in m.motions)
    assert not any(q.node == "tilting ways" for q in Y.make("ways_side", Y.Boat.numbers(110, 11.4, 1.2, 1200), ways="fixed").motions)
    assert Y.make("ship_lift", long_, field="4").controls["aside"].hi > 32


# ---------------------------------------------------------------------------- round 3: what cannot work as an engineer sees it
A, _MADE = samples, {}


def made(kind, boat):
    if (kind, boat) not in _MADE:
        _MADE[kind, boat] = Y.make(kind, Y.Boat(*samples.hull(boat)))
    return _MADE[kind, boat]


def _through(m, values):
    """How deep the points she rests on stand inside her there (m)."""
    from mathutils import Matrix, Vector
    M, _floats = m.boat_at(values)
    P = m.pose(values)[m.rest.on or ""]
    A = Matrix(M.tolist()).inverted()
    M0, _f = m.boat_at({})
    P0 = m.pose({})[m.rest.on or ""]
    deep = 0.0
    for x, y in m.holds:
        h = m.boat.height(x, y)
        if h is None:
            continue
        p = P @ np.linalg.inv(P0) @ M0 @ [x, y, h, 1]                                  # the support's top, where it has gone
        q = A @ Vector(p[:3])
        low = m.boat.height(q.x, q.y)
        deep = max(deep, 0.0 if low is None else q.z - low)
    return deep


@pytest.mark.parametrize("kind,number", [("boat_ramp", "cradle"), ("slipway", "cradle"), ("ways_end", "launch"), ("ways_side", "launch"), ("airbags", "launch"), ("ship_lift", "platform"), ("side_slip", "cradle")])
def test_nothing_she_stood_on_goes_through_her_as_she_lifts(kind, number):
    m = made(kind, "motor" if kind == "boat_ramp" else "coaster")
    assert m.holds
    c = m.controls[number]
    for v in np.linspace(c.lo, c.hi, 13):
        assert _through(m, {number: v}) < .02, (kind, v)


def test_nobody_and_no_loose_gear_stays_under_water():
    for kind, down in (("ship_lift", {"platform": "lo"}), ("floating_dock", {"sink": "lo"}), ("dry_dock", {"water": "hi"}), ("spmt", {"pontoon": "lo"})):
        m = made(kind, "coaster")
        assert m.cleared({}) == (set(), set()), kind
        values = {k: getattr(m.controls[k], v) for k, v in down.items()}
        gone, off = m.cleared(values)
        P = m.pose(values)
        for i, (_pose, node, M, *_o) in enumerate(m.people):
            z = (P.get(node, np.eye(4)) @ M[:, 3])[2]
            assert i in gone or z > (m.level(values) if node in m.inside else m.water) - .05, kind
        if kind in ("floating_dock", "dry_dock"):
            assert gone and off


def test_the_lifts_drums_pay_out_what_four_falls_need():
    m = made("ship_lift", "coaster")
    drum = next(q for q in m.motions if q.node.startswith("hoist "))
    wound = 1.05 * max(np.ptp(p.V[:, 2]) for p in m.pieces["hoist drum"] if p.name == "DRUM") / 2 / .86
    down = 5.0
    assert abs(math.radians(abs(drum.per)) * down * wound - 4 * down) < .02 * 4 * down
    x0 = m.ropes[0].a[0]
    falls = [r for r in m.ropes if r.name == "lift rope" and r.a[0] == x0 and r.a[1] > 0]
    assert len(falls) == 4 and all(abs(r.a[0] - r.b[0]) < 1e-9 and abs(r.a[1] - r.b[1]) < 1e-9 for r in falls)      # they hang plumb


def test_rails_go_on_from_platform_to_shore():
    m = made("ship_lift", "coaster")
    noses = [q for q in m.motions if q.node.startswith("nose")]
    assert len(noses) == m.facts["rails"]
    assert all(q.amount(0.0) == 0 and abs(q.amount(m.controls["platform"].lo)) == 90 for q in noses)
    tops = {p.name: p.V[:, 2].max() for i, _n, _M in m.places for p in m.pieces[i] if p.name in ("NOSE RAIL", "CARRIER RAIL")}
    rail = max(p.V[:, 2].max() for i, node, M in m.places if node == "platform" for p in [q.moved(M[:3, :3], M[:3, 3]) for q in m.pieces[i]] if p.name == "CRANE RAIL")
    assert abs(tops["NOSE RAIL"] - rail) < .006


def test_her_stem_stays_clear_of_the_shore_going_down():
    for boat in ("coaster",):
        m = made("ship_lift", boat)
        M, _f = m.boat_at({"platform": m.controls["platform"].lo})
        assert M[0, 3] + m.boat.x1 < -.5


def _box(m, node, *names, values=None):
    P = m.pose(values)
    V = np.concatenate([(p.V @ (P[n] @ M)[:3, :3].T + (P[n] @ M)[:3, 3]) for i, n, M in m.places if n == node for p in m.pieces[i] if p.name in names])
    return V.min(0), V.max(0)


def test_dock_gates_bear_all_round_and_clear_the_way():
    boat = Y.Boat(*A.hull("coaster"))
    for gate in ("floating", "flap", "leaves"):
        m = Y.make("dry_dock", boat, gate=gate)
        half = m.facts["entrance"] / 2
        if gate == "leaves":
            lo, hi = _box(m, "gate leaf 1", "GATE LEAF", "MEETING POST")
            lo2, hi2 = _box(m, "gate leaf 2", "GATE LEAF", "MEETING POST")
            assert lo[1] >= -.002 and hi2[1] <= .002 and lo[1] < .05                    # they meet in the middle and do not pass it
            assert lo[0] < lo2[0] + .1 and lo[0] < hi[0] - .3 * half                    # the point looks out to the sea
            a, _b = _box(m, "gate leaf 1", "GATE LEAF", "MEETING POST", "LEAF WALK", values={"gate": 1})
            assert a[1] > half - .05                                                    # open it lies in the wall
        else:
            lo, hi = _box(m, "gate", "GATE")
            assert hi[1] > half + .35 and lo[1] < -half - .35 and lo[2] < m.facts["floor_level"] + .1
            lo, hi = _box(m, "gate", "GATE", values={"gate": 1})
            assert lo[1] > half if gate == "floating" else hi[2] < m.facts["floor_level"] + .5


def test_the_way_ashore_runs_on_its_plate_as_the_dock_sinks():
    m = made("floating_dock", "coaster")
    plate = max(p.V[:, 2].max() for i, n, M in m.places for p in m.pieces[i] if p.name == "LANDING PLATE")
    for v in np.linspace(m.controls["sink"].lo, 0, 9):
        lo, _hi = _box(m, "way ashore", "BRIDGE WHEEL", values={"sink": v})
        assert abs(lo[2] - plate) < .02, v


def test_trolleys_keep_apart_and_she_is_set_down():
    m = made("building_dock", "coaster")
    P = m.pose({"portal crane trolley 1": 1e9, "portal crane trolley 2": -1e9})
    y = [next((P[n] @ M)[1, 3] for i, n, M in m.places if n == f"portal crane trolley {k}" and i == "portal trolley") for k in (1, 2)]
    assert y[1] - y[0] > 8.7
    for kind, node, foot in (("spmt", "legs", "LEG TIMBER"), ("rail_bogies", "load", "STOOL FOOT")):
        m = made(kind, "coaster")
        gap = lambda v: _box(m, node, foot, values=v)[0][2]                            # noqa: E731, B023
        assert gap({"drive": 1e9}) > .05 and abs(gap({"drive": 1e9, "back": 1e9})) < .002


def test_wheels_turn_on_the_rails():
    for kind, number in (("slipway", "cradle"), ("side_slip", "cradle"), ("ship_lift", "cradle"), ("ship_lift", "aside")):
        m = made(kind, "coaster") if number != "aside" else Y.make("ship_lift", Y.Boat(*A.hull("coaster")), field="4")
        turns = [q for q in m.motions if q.control == number and q.how == "turn"]
        assert turns, (kind, number)
        r = {round(1 / math.radians(abs(q.per)), 3) for q in turns if "axle" in q.node}
        assert r and all(.1 < v < .8 for v in r)


def test_a_slack_hose_keeps_its_length():
    r = spec.Rope("hose", (0, 0, 0), (1, 0, 0), "", "", .02, "black", 3.0, (0, 1))
    for b in ((1, 0, 0), (2, 0, -1), (.2, .1, .4)):
        L = sum(float(np.linalg.norm(q - p)) for k in range(14) for p, q in [spec.Rope("hose", (0, 0, 0), b, "", "", .02, "black", 3.0, (k, 14)).ends(np.zeros(3), np.array(b, float))])
        assert abs(L - 3.0) < .06, b
