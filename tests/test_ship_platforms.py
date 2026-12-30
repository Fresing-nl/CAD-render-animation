"""The platforms on pontoons (task 0890c): the same things on board at every length, high or sunk to work; every piece in its own room; the hole through the deck open from the sky to the sea."""
import collections

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_space
from fresing_render.core.vehicles import kit

HAS = {"crane_platform": {"semi_house": 1, "bow_helideck": 1, "boat_row": 2, "post_crane": 1, "rigging": 1, "thrusters": 1},
       "drill_platform": {"semi_house": 1, "bow_helideck": 1, "boat_row": 2, "post_crane": 2, "drill": 1, "burner": 2, "thrusters": 1},
       "living_platform": {"semi_house": 1, "bow_helideck": 1, "boat_row": 2, "post_crane": 2, "platform_gangway": 1, "rigging": 1, "supplies": 1, "thrusters": 1}}
MINE = {"semi_house", "bow_helideck", "boat_row", "post_crane", "rigging", "offshore_crane", "drill", "burner", "platform_gangway", "supplies"}


def _new(design, **kw):
    return B.new("platform", design=design, **kw)


def _lay(design, **kw):
    return F.FRAME.layout(_new(design, **kw))


def _count(L):
    return collections.Counter(p.module.id for p in L.puts)


@pytest.mark.parametrize("design", HAS)
def test_the_same_things_on_board_at_every_length_high_and_at_work(design):
    """What does not fit is left out without a word: a crane that is there when she sails and gone when she works."""
    lo, hi, _usual = F._TYPES[design].length
    for length in np.linspace(lo, hi, 12).round(1):
        two = [_lay(design, length=float(length), afloat=a) for a in ("sails", "works")]
        for L in two:
            assert not L.clashes, (length, [c.text for c in L.clashes])
            n = _count(L)
            assert {k: n[k] for k in HAS[design]} == HAS[design], (length, dict(n))
        assert _count(two[0]) == _count(two[1]), length


def test_the_crane_vessel_has_two_great_cranes_from_130_m():
    for length in (130, 160, 201.6, 225):
        assert _count(_lay("crane_platform", length=length))["offshore_crane"] == 2, length


@pytest.mark.parametrize("design", HAS)
def test_sunk_to_work_she_floats_deeper_and_steady(design):
    high, low = _lay(design), _lay(design, afloat="works")
    assert low.draught > 1.6 * high.draught
    n = low.form.n
    assert high.draught < n.high + 3 < low.draught                      # her pontoons near the surface, then deep under it
    assert low.form.low - low.draught > 4                               # and air between the waves and the box
    for L in (high, low):
        assert L.gm > 1.0


def test_a_draught_chosen_by_hand_goes_when_she_is_sunk_or_raised():
    sp = B.change(_new("crane_platform"), draught=15.0)
    assert F.FRAME.layout(sp).draught == pytest.approx(15.0)
    assert F.FRAME.layout(B.change(sp, afloat="works")).draught == pytest.approx(_lay("crane_platform", afloat="works").draught)


@pytest.mark.parametrize("design,length,own", [("crane_platform", 201.6, {}), ("crane_platform", 137, {"afloat": "works"}), ("drill_platform", 112, {"afloat": "works"}), ("drill_platform", 92, {}), ("living_platform", 106, {"afloat": "works"}), ("living_platform", 92, {}), ("living_platform", 125, {})])
def test_every_piece_stays_in_its_room(design, length, own):
    seen = set()
    for p in _lay(design, length=length, **own).puts:
        if p.module.id not in MINE or (p.module.id, p.turn) in seen:
            continue
        seen.add((p.module.id, p.turn))
        with kit.at_level("near"):
            parts = p.module.make(p.v.at("near", False)).parts
        for q in parts:
            V = q.V if p.module.id != "drill" else q.V[q.V[:, 2] > -.12]   # (its pipe goes down through the hole to the sea)
            if not len(V):
                continue
            out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
            assert out.max() < .5, (p.module.id, q.name, round(float(out.max()), 2))


@pytest.mark.parametrize("design,own", [("crane_platform", {}), ("crane_platform", {"afloat": "works"}), ("drill_platform", {"afloat": "works"}), ("living_platform", {})])
def test_at_normal_nothing_large_is_thinned(design, own):
    sp = _new(design, **own)
    drawn = 0
    for p in F.FRAME.layout(sp).pieces():
        with kit.at_level("near"):
            n = kit.triangles(p.module.make(p.v.at("near", False)).parts)
        drawn += n
        assert n <= 1.01 * F.may(p, "near"), (p.module.id, n, F.may(p, "near"))
    assert drawn <= F.WHOLE[1]
    kept = kit.triangles(F.make(sp, "near").parts)
    assert abs(kept - drawn) < 200, (kept, drawn)


def test_the_hole_under_the_tower_is_open_down_to_the_sea():
    """Beside the pipe nothing lies between the drill floor and the water: no plate of the deck, none of the box, none of its underside."""
    L = _lay("drill_platform", afloat="works")
    p = next(p for p in L.puts if p.module.id == "drill")
    x0, x1, y0, y1, *_ = p.module.holes(p.v)[0]
    with kit.at_level("near"):
        hull = L.hull_put.module.make(L.hull_put.v.at("near", False))
    tree = BVHTree.FromPolygons(np.concatenate([q.V for q in hull.parts]).tolist(), np.concatenate([q.T + o for q, o in zip(hull.parts, np.cumsum([0] + [len(q.V) for q in hull.parts]))]).tolist())
    for u in (.25, .4, .6, .75):
        for v in (.25, .75):
            at = (p.at[0] + x0 + u * (x1 - x0), p.at[1] + y0 + v * (y1 - y0), p.at[2] + 1.0)
            assert tree.ray_cast(at, (0, 0, -1))[0] is None, (u, v)
    side = tree.ray_cast((p.at[0] + x1 + 3, p.at[1], p.at[2] + 1.0), (0, 0, -1))
    assert side[0] is not None                                          # (beside it there is deck)


def _names(design, **kw):
    sp = _new(design, **kw)
    return {q.name for q in F.make(sp, "near").parts}


def test_the_pipe_and_the_burner_arms_go_out_when_she_works():
    high, low = _lay("drill_platform"), _lay("drill_platform", afloat="works")
    reach = [max(abs(q) for p in L.puts if p.module.id == "burner" for b in p.boxes for q in b[2:4]) for L in (high, low)]
    assert reach[1] > reach[0] + 8
    names = _names("drill_platform"), _names("drill_platform", afloat="works")
    assert names[1] - names[0]


def test_the_bridge_to_a_platform_goes_out_when_she_works_and_can_be_told_to():
    def reach(**kw):
        L = _lay("living_platform", **kw)
        return max(b[3] for p in L.puts if p.module.id == "platform_gangway" for b in p.boxes) - L.beam / 2
    assert reach() < 6 and reach(afloat="works") > 20


def test_the_great_crane_carries_a_module_when_asked():
    sp = _new("crane_platform", length=201.6)
    sp = B.change(sp, cranes=[["offshore_crane", {"stand": "port", "lifted": 60, "carries": "module"}], ["offshore_crane", {"stand": "starboard"}]])
    L = F.FRAME.layout(sp)
    assert not L.clashes and _count(L)["offshore_crane"] == 2


def test_the_load_of_a_turned_crane_weighs_where_it_hangs():
    """0976/d: turned out over the side it pulls her over from 98 m beside her middle, not from the crane's foot (it was counted there: 60,700 tonne-metres short)."""
    def heel(**own):
        L = F.FRAME.layout(B.change(_new("crane_platform", length=201.6), cranes=[["offshore_crane", {"stand": "port", **own}], ["offshore_crane", {"stand": "starboard"}]]))
        return L, next(p for p in L.puts if p.module.id == "offshore_crane" and p.v.stand == "port")
    (_, ahead), (L, out), (_, bare) = heel(lifted=60, carries="module"), heel(lifted=60, turned=90, carries="module"), heel(lifted=60, turned=90)
    (load,) = out.cargo
    far = load.at[1]
    assert far > L.beam / 2 + 40 and load.tonnes == ahead.cargo[0].tonnes and out.tonnes == ahead.tonnes
    assert out.side - bare.side == pytest.approx(load.tonnes * far, rel=.03)
    assert out.side - ahead.side > 60000
    assert sum(q[3] for q in out.pulls) == pytest.approx(out.tonnes)


@pytest.mark.parametrize("design", HAS)
def test_ten_by_chance_are_whole(design):
    for seed in range(10):
        sp = B.random_spec(seed, {"kind": "platform", "design": design})
        assert B.problems(sp) == [], seed


# ------------------------------------------------------------------------------------------------- what an independent look found (they all failed before)
def _tree(parts):
    V, T, n = [], [], 0
    for p in parts:
        V += p.V.tolist()
        T += (p.T + n).tolist()
        n += len(p.V)
    return BVHTree.FromPolygons(V, T)


@pytest.mark.parametrize("design,length", [(d, x) for d in HAS for x in F._TYPES[d].length[:2]])
def test_one_can_stand_before_every_door_of_the_house(design, length):
    h = _lay(design, length=length).home
    with kit.at_level("close"):
        m = h.module.make(h.v.at("close", False))
    solid = _tree(m.parts)
    doors = [p for name, _own, P in m.many if name == "door" for p in P]
    assert len(doors) > 8
    for x, y, z, turn in doors:
        q = (x + .6 * np.cos(turn), y + .6 * np.sin(turn))
        hit = solid.ray_cast((*q, z + .9), (0, 0, -1))[3]
        assert z < .3 or hit is not None and hit < 1.3, (design, [round(v, 2) for v in (x, y, z)], hit)


@pytest.mark.parametrize("design", HAS)
def test_the_lifeboats_go_straight_down_to_the_sea(design):
    """Under every boat there is nothing: not the deck, not its own stage, not the walk along her side."""
    L = _lay(design, afloat="works")
    with kit.at_level("close"):
        ship = _tree(L.hull_put.module.make(L.hull_put.v.at("close", False)).parts)
        for p in (q for q in L.puts if q.module.id == "boat_row"):
            m = p.module.make(p.v.at("close", False))
            own = _tree([q for q in m.parts if q.node == "body" and q.name != "GRIPE"])       # (the straps that hold it at sea are let go first)
            hulls = [q.V for q in m.parts if q.node.startswith("lifeboat") and q.name == "LIFEBOAT"]
            assert hulls
            for V in hulls:
                for v in V[V[:, 2] < V[:, 2].min() + .75 * np.ptp(V[:, 2])][::7]:
                    assert own.ray_cast(tuple(v - [0, 0, .02]), (0, 0, -1))[3] is None, (design, v)
                    at = v * [1, p.turn[1], 1] + p.at
                    assert ship.ray_cast(tuple(at), (0, 0, -1), at[2] + L.draught)[3] is None, (design, at)


@pytest.mark.parametrize("design", HAS)
@pytest.mark.parametrize("afloat", ("sails", "works"))
def test_the_bridge_sees_the_water_over_the_helicopter_deck(design, afloat):
    """SOLAS V/22: from two ship's lengths, at most 500 m, before the bow on."""
    for length in F._TYPES[design].length:
        L = _lay(design, length=length, afloat=afloat)
        h, d = L.home, next(p for p in L.puts if p.module.id == "bow_helideck")
        eye = (h.at[0] + h.v.long / 2 - 1.0, h.at[2] + h.module.size(h.v)[2] - 1.6)
        boxes = d.boxes
        far = max(b[1] for b in boxes)
        plate = d.at[2] + d.v.high
        reach = (far - eye[0]) * eye[1] / max(.01, eye[1] - plate) + eye[0] - L.form.bow
        assert eye[1] > plate and reach < min(500.0, 2 * L.length), (length, round(reach), eye, plate)


def test_a_boom_never_rests_over_the_sea():
    for design in HAS:
        for length in np.linspace(*F._TYPES[design].length[:2], 9):
            L = _lay(design, length=float(length))
            for p in (q for q in L.puts if q.module.id == "post_crane"):
                for b in p.boxes:
                    if b[4] < p.at[2] + .1:
                        assert L.form.stern <= b[0] and b[1] <= L.form.bow and max(-b[2], b[3]) <= L.beam / 2 + .1, (design, length, b)


@pytest.mark.parametrize("design,own", [("living_platform", {"beam": 54.0}), ("drill_platform", {"beam": 56.0}), ("drill_platform", {"hull_box": 60.0})])
def test_a_small_change_never_takes_the_house_or_the_drill_floor(design, own):
    """It is refused with the reason, instead of done with a ship half of which is gone."""
    with pytest.raises(ValueError, match="would have to go: "):
        B.change(_new(design), **own)


def test_the_blowout_preventer_stands_free_of_the_floor_s_legs():
    for length in F._TYPES["drill_platform"].length:
        p = next(q for q in _lay("drill_platform", length=length).puts if q.module.id == "drill")
        with kit.at_level("close"):
            parts = p.module.make(p.v.at("close", False)).parts

        stack = np.concatenate([q.V for q in parts if q.name in ("BOP", "BOP RAM", "BOP TROLLEY", "BOP FRAME")])
        lo, hi = stack.min(0), stack.max(0)
        legs = np.concatenate([q.V for q in parts if q.name == "DRILL FLOOR LEG"])
        inside = np.all((legs[:, :2] > lo[:2]) & (legs[:, :2] < hi[:2]), 1)
        assert not inside.any(), (length, lo, hi)


# ------------------------------------------------------------------------------------------------- round 2: gear on deck, ladders, rails
def _through(parts, floors):
    """The ladders whose sides go through a floor: [(name of the floor, height)]."""
    out = []
    for q in (q for q in parts if q.name == "LADDER SIDE"):
        c = q.V.mean(0)
        lo, hi = q.V[q.V[:, 2] <= q.V[:, 2].min() + .2].mean(0), q.V[q.V[:, 2] >= q.V[:, 2].max() - .2].mean(0)
        for f in (f for f in parts if f.name in floors):
            a, b = f.V.min(0), f.V.max(0)
            z = (a[2] + b[2]) / 2
            if lo[2] + .3 < z < hi[2] - .3:
                at = lo + (hi - lo) * (z - lo[2]) / (hi[2] - lo[2])
                if a[0] < at[0] < b[0] and a[1] < at[1] < b[1]:
                    out.append((f.name, round(float(z), 1), c.round(1)))
    return out


@pytest.mark.parametrize("length", [130, 201.6, 225])
def test_no_ladder_of_a_great_crane_goes_through_a_platform(length):
    from fresing_render.core.boats.ship_parts import offshore_crane as O
    p = next(q for q in _lay("crane_platform", length=length).puts if q.module.id == "offshore_crane")
    with kit.at_level("close"):
        q = O.plan(p.v.at("close", False))
        parts = O._frame(q) + O._cabin(q)
    assert sum(k.name == "LADDER SIDE" for k in parts) >= 6 and any(k.name == "LADDER CAGE" for k in parts)
    assert not _through(parts, ("CRANE PLATFORM",))


def test_no_ladder_of_the_derrick_goes_through_a_walk():
    p = next(q for q in _lay("drill_platform").puts if q.module.id == "drill")
    from fresing_render.core.boats.ship_parts import drill_deck as D
    with kit.at_level("close"):
        v = p.v.at("close", False)
        parts, lamps = [], []
        D._derrick(D.Bed(v), v, parts, lamps)
    assert any(k.name == "LADDER CAGE" for k in parts) and not _through(parts, ("DERRICK WALK",))


def _units(L, level="close"):
    with kit.at_level(level):
        return [(i, own, np.asarray(P, float).reshape(-1, 4)) for i, own, P in L.hull_put.module.make(L.hull_put.v.at(level, False)).many]


@pytest.mark.parametrize("length", [130, 201.6])
def test_the_deck_has_a_rail_beside_the_foot_of_a_great_crane(length):
    """Its foot is round: only where it really stands at the edge there is no room for a rail."""
    L = _lay("crane_platform", length=length)
    A = L.areas["main"]
    P = np.concatenate([p for i, _o, p in _units(L) if i == "rail"])
    for c in (q for q in L.puts if q.module.id == "offshore_crane"):
        x, y = c.at[:2]
        s = np.sign(y)
        near = P[(np.abs(P[:, 2] - A.z) < .1) & (np.abs(P[:, 1] - s * A.half) < .8) & (np.abs(P[:, 0] - x) < 1.3 * F_radius(c))]
        assert len(near) and np.ptp(np.append(near[:, 0], x)) > .5 * F_radius(c), (length, s, len(near))


def F_radius(c):
    from fresing_render.core.boats.ship_parts.offshore_crane import plan
    return plan(c.v).R


SIZE = {"container": (6.06, 2.44), "basket": (3.6, 1.6), "deck_winch": (2, 2), "power_pack": (3.4, 1.4), "bottle_rack": (1.8, .8), "steel_pile": (6, 1.6), "drums": (1.4, 1.4), "small_store": (2.5, 2.5), "deck_lamp": (.4, .4), "bitts": (.8, .8), "hose_reel": (1.6, 1.6)}


@pytest.mark.parametrize("design,own", [("crane_platform", {}), ("crane_platform", {"length": 130.0, "load": "jacket"}), ("living_platform", {"afloat": "works"}), ("drill_platform", {})])
def test_what_stands_about_on_deck_stands_in_nothing(design, own):
    L = _lay(design, **own)
    z = L.areas["main"].z
    B_ = [(i, x, y, *(SIZE[i] if abs(np.cos(t)) > .7 else SIZE[i][::-1])) for i, _o, P in _units(L) if i in SIZE for x, y, h, t in P if abs(h - z) < .05]
    assert len(B_) > (25 if design == "crane_platform" and not own else 5)
    taken = [b for p in L.puts for b in p.boxes if p.module.role not in ("drive", "deck") and b[4] < z + 1.0 and b[5] > z + .4]
    for k, (i, x, y, l, w) in enumerate(B_):
        me = (x - l / 2 + .15, x + l / 2 - .15, y - w / 2 + .15, y + w / 2 - .15)
        assert not [b for b in taken if b[0] < me[1] and b[1] > me[0] and b[2] < me[3] and b[3] > me[2]], (i, x, y)
        for j, u, v, a, b in B_[k + 1:]:
            assert not (u - a / 2 < me[1] and u + a / 2 > me[0] and v - b / 2 < me[3] and v + b / 2 > me[2]), (i, j, x, y)


def test_the_crew_wears_helmets_and_bright_overalls():
    m = F.model_of(F.unit("worker", {"pose": "STANDING", "look": 1, "wears": "OFFSHORE"}), "close")
    assert {"orange", "white", "black", "skin"} <= {p.mat for p in m.parts}
    top = max(m.parts, key=lambda p: p.V[:, 2].max())
    assert top.mat == "white" and 1.7 < top.V[:, 2].max() < 2.0


def _pieces(parts, *names):
    """Least and most of every piece that hangs together, of the parts with these names (the parts of one paint are joined)."""
    out = []
    for q in (q for q in parts if q.name in names):
        T = np.asarray(q.T)
        mark = np.arange(len(q.V))
        while True:
            low = mark[T].min(1)
            new = mark.copy()
            np.minimum.at(new, T.ravel(), np.repeat(low, 3))
            if (new == mark).all():
                break
            mark = new
        out += [(q.V[mark == k].min(0), q.V[mark == k].max(0)) for k in np.unique(mark[T.ravel()])]
    return out


@pytest.mark.parametrize("design", HAS)
def test_the_supply_hoses_hang_free_of_ladders_and_timbers(design):
    lo, hi, usual = F._TYPES[design].length
    for length in (lo, usual, hi):
        L = _lay(design, length=float(length))
        with kit.at_level("close"):
            parts = L.hull_put.module.make(L.hull_put.v.at("close", False)).parts
        hoses, others = _pieces(parts, "SUPPLY HOSE"), _pieces(parts, "FENDER TIMBER", "LADDER SIDE", "LADDER RUNG")
        assert len(hoses) >= 6 and len(others) > 20, (length, len(hoses))
        for a, b in hoses:
            assert a[2] > .5, "a hose hangs in the sea"
            for c, d in others:
                assert not ((a < d) & (b > c)).all(), (length, a.round(1), b.round(1), c.round(1), d.round(1))


def test_the_rail_runs_on_under_a_burner_arm_at_rest():
    L = _lay("drill_platform")
    A = L.areas["main"]
    P = np.concatenate([p for i, _o, p in _units(L) if i == "rail"])
    arms = [p for p in L.puts if p.module.id == "burner"]
    assert len(arms) == 2
    for p in arms:
        s, b = np.sign(p.at[1]), max(p.boxes, key=lambda q: q[1] - q[0])
        x = np.sort(P[(np.abs(P[:, 2] - A.z) < .1) & (np.abs(P[:, 1] - s * A.half) < .8) & (P[:, 0] > b[0]) & (P[:, 0] < b[1]), 0])
        assert len(x) and np.diff(x).max() < 4.5, (s, x.round(1))


@pytest.mark.parametrize("design", HAS)
def test_from_far_away_she_stays_within_400_triangles_and_keeps_her_size(design):
    """Her columns ask for more than a plain hull: what is over is taken out of her hull, at every length (main's new way asked her form for its length, and a platform had none)."""
    lo, hi, _usual = F._TYPES[design].length
    for length in np.linspace(lo, hi, 7).round(1):
        for afloat in ("sails", "works"):
            L = _lay(design, length=float(length), afloat=afloat)
            parts = F.far(L).parts
            assert kit.triangles(parts) <= F.WHOLE[3], (length, afloat, kit.triangles(parts))
            V = np.concatenate([p.V for p in parts if p.name.startswith("HULL")])
            assert np.ptp(V[:, 0]) == pytest.approx(L.length, rel=.03) and np.ptp(V[:, 1]) == pytest.approx(L.form.beam, rel=.05), (length, np.ptp(V, axis=0))


@pytest.mark.parametrize("design", HAS)
def test_no_ladder_stands_before_her_name(design):
    from fresing_render.core.boats.ship_parts import semi_hull
    lo, hi, usual = F._TYPES[design].length
    for length in (lo, usual, hi):
        L = _lay(design, length=float(length))
        w = L.form.beam / 2
        ladders = np.concatenate([p[(np.abs(np.abs(p[:, 1]) - w) < .6) & (p[:, 2] > L.form.low - L.draught)] for i, _o, p in _units(L) if i in ("ladder", "ladder_cage")])[:, 0]
        assert len(ladders)
        for x, room in semi_hull._named(L.form):
            assert room > 5 and not (np.abs(ladders - x) < room / 2 + .4).any(), (length, x, room)
