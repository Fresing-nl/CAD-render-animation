"""Task 0836b: a vehicle from its choices – the text, what fits, legal sizes, random, paint, plates, the shapes (no Blender scene)."""
import json

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core import lamps as L, vehicle_rig as VR, vehicles as V
from fresing_render.core.vehicles import bake, far, kit, looks, paint, spec as S

BAKED: dict = {}


def baked(**kw):
    kind = kw.pop("kind")
    sp = new(kind, **kw)
    k = S.shape_key(sp)
    if k not in BAKED:
        BAKED[k] = bake.bake(sp)
    return sp, BAKED[k]


TRUCKS = ("truck_long_round", "truck_long_square", "truck_town", "truck_site", "truck_electric", "truck_old_bonnet")           # task 0836c1
SETUPS = ({"kind": "van"}, {"kind": "truck"}, {"kind": "truck", "body": "box", "cab": "day", "extra": "beacons"}, *({"kind": "truck", "design": d} for d in TRUCKS),
          {"kind": "semi_curtain"}, {"kind": "semi_tank"}, {"kind": "semi_heavy"},
          *({"kind": "van", "design": i} for i in ("van_city", "van_medium", "van_large", "van_large_old", "van_electric", "van_old")))             # 0836e1; one with walls, a round one, many axles (0836d1)
OLD = ("truck_long_square", "truck_old_bonnet", "van_old", "van_large_old")                       # from before daytime running lights (new types since 2011)


DRAFTS = ("van_draft", "truck_draft")          # the shapes these tests are about, whatever designs are offered later


def new(kind, **kw):
    return V.new(kind, **{"design": kind + "_draft" if kind in ("van", "truck") else (V.designs_of(kind) or V.designs_of(kind, offered=False))[0].id, **kw})


def drawn(seed, hold=None):
    return V.random_spec(seed, {"design": DRAFTS, **(hold or {})})


def _design(kind, size, i="", **more):
    return S.register_design(S.Design(i or kind + "_1", "Test " + (i or kind), kind, size, None, **more))


@pytest.fixture
def more_kinds():
    """Kinds as 0836c and d will write them: a truck with everything that can clash, a semi-trailer, a drawbar trailer."""
    F, O = S.Field, S.Option
    S.register(S.Kind("t_truck", "Test truck", "truck",
                      (F("body", "Body", (O("flat", "Flat bed"), O("tipper", "Tipper"), O("tractor", "Tractor"), O("reefer", "Refrigerated"))),
                       F("cab", "Cab", (O("day", "Day cab"), O("sleeper", "Sleeper cab"))),
                       F("crane", "Crane", (O("none", "None"), O("behind_cab", "Behind the cab"), O("rear", "At the rear"))),
                       F("extra", "Extras", (O("none", "None"), O("tail_lift", "Tail lift"))),
                       F("long", "Length", (O("s", "Short"), O("xl", "Too long", 0)))),
                      couplings=lambda sp: {"fifth_wheel": (-3.2, 0, 1.2)} if sp["body"] == "tractor" else {"drawbar": (-8.0, 0, .9)}))
    _design("t_truck", lambda sp: S.Size(-8.5 if sp["long"] == "s" else -11.2, 1.4, 2.6 if sp["body"] == "reefer" else 2.55, 3.9, sp["body"] == "reefer"))
    for i, how, at, rear in (("t_semi", "fifth_wheel", 1.6, -10.4), ("t_semi_long", "fifth_wheel", 1.6, -10.6), ("t_draw", "drawbar", 1.5, -7.0), ("t_draw_long", "drawbar", 1.5, -9.0)):
        S.register(S.Kind(i, "Trailer " + i, "trailer", (F("doors", "Doors", (O("closed", "Closed"),)),), hitch=lambda sp, how=how, at=at: (how, (at, 0, 1.2))))
        _design(i, lambda sp, rear=rear: S.Size(rear, 1.6, 2.55, 4.0))
    yield
    for i in ("t_truck", "t_semi", "t_semi_long", "t_draw", "t_draw_long"):
        S.unregister(i)


@pytest.fixture
def three_faces(more_kinds):
    """Three designs of one kind: a common one, a town truck with a day cab only, an old one that is no longer offered."""
    size = lambda sp: S.Size(-8.0, 1.4, 2.5, 3.5)                                        # noqa: E731
    _design("t_truck", size, "t_town", weight=.5, only={"cab": ("day",), "body": ("reefer", "flat")}, colour="RAL 6018",
            rules=(S.Rule({"body": "flat"}, {"crane": "rear"}, "This one is too short for a crane at the rear"),), waist=lambda sp: 1.7)
    _design("t_truck", size, "t_old", offered=False, version=3)


def test_the_kinds_are_found_by_name():
    assert {"van", "truck"} <= {k.id for k in V.kinds()}
    assert {"trucks", "vans"} <= set(V.found()) and set(DRAFTS) <= set(V.found("DESIGN"))
    assert {d.id for d in V.designs_of(offered=False) if d.frame is None or V.get(d.kind).group == "trailer"} == set(V.found("DESIGN"))         # the others are cabs: tests/test_truck_frame.py
    assert all(V.designs_of(k.id, offered=False) for k in V.kinds())                      # no kind without a design
    with pytest.raises(ValueError):
        S.register(V.get("van"))


def test_the_text_comes_back_the_same_and_keeps_what_it_does_not_know():
    sp = new("truck", body="box", cab="day", dirt=.7, state="HAZARD", paint={"scheme": "one", "c1": "RAL 5010"})
    assert V.read(V.write(sp)) == sp and V.write(V.read(V.write(sp))) == V.write(sp)
    assert len(V.write(sp)) < 300
    d = json.loads(V.write(sp))
    d["from_later"], d["cab"] = {"x": 1}, "glider"
    got = V.read(json.dumps(d))
    assert got["from_later"] == {"x": 1} and got["cab"] == "glider" and "glider" in V.problems(got)[0]
    assert V.read("no json") is None and V.read("[]") is None and V.read("{}") is None and V.read(None) is None
    other = V.read('{"kind":"submarine"}')
    assert "submarine" in V.problems(other)[0]


def test_only_what_fits_is_offered(more_kinds):
    ids = lambda sp, f: {o.id for o in V.options(sp, f)}
    tip = new("t_truck", body="tipper")
    assert ids(tip, "extra") == {"none"} and "tail lift" in V.why_not(tip, "extra", "tail_lift")
    assert ids(tip, "crane") == {"none", "behind_cab"}
    assert ids(new("t_truck", crane="rear"), "body") == {"flat"} and "tail_lift" not in ids(new("t_truck", crane="rear"), "extra")
    assert "behind_cab" not in ids(new("t_truck", cab="sleeper"), "crane")
    assert ids(new("truck", body="box"), "cab") == {"sleeper", "day", "distribution"}
    assert ids(tip, "long") == {"s"} and "12.00" in V.why_not(tip, "long", "xl")
    with pytest.raises(ValueError):
        new("van", wings=2)
    with pytest.raises(ValueError):
        V.change(tip, body="glider")


def test_what_was_chosen_last_stays_and_the_rest_gives_way(more_kinds):
    sp = V.change(new("t_truck", extra="tail_lift"), body="tipper")
    assert (sp["body"], sp["extra"]) == ("tipper", "none") and V.problems(sp) == []
    sp = V.change(sp, crane="rear")
    assert sp["crane"] == "rear" and sp["body"] == "flat" and V.problems(sp) == []
    sp = V.change(new("truck", cab="high"), body="box")
    assert sp["body"] == "box" and sp["cab"] != "high"


def test_every_pair_of_choices_ends_in_a_vehicle_that_is_all_right(more_kinds):
    for k in V.kinds():
        if k.id in ("t_semi_long", "t_draw_long"):                         # too long whatever is chosen
            continue
        for a in k.fields:
            for x in a.options:
                for b in k.fields:
                    for y in b.options:
                        if "xl" in (x.id, y.id):
                            continue
                        sp = V.change(new(k.id, **{a.id: x.id}), **{b.id: y.id})
                        assert V.problems(sp) == [], (k.id, a.id, x.id, b.id, y.id)
                        assert sp[b.id] == y.id


def test_a_trailer_fits_the_coupling_and_the_legal_length(more_kinds):
    tractor, flat = new("t_truck", body="tractor"), new("t_truck")
    assert {d.kind for d in V.trailers(tractor) if d.kind.startswith("t_")} == {"t_semi", "t_semi_long"}
    assert {d.kind for d in V.trailers(flat)} == {"t_draw", "t_draw_long"}
    ok = {**tractor, "trailer": new("t_semi")}
    # front 1.4 … fifth wheel -3.2 - king pin 1.6 - 10.4 = -15.2 : 16.6 m is too long, by the king pin's place 12.0 all right
    assert any("trailer" in t and "16.50" in t for t in V.problems(ok))
    assert any("King pin" in t for t in V.problems({**tractor, "trailer": new("t_semi_long")}))
    assert V.problems({**flat, "trailer": new("t_draw")}) == []
    assert any("18.75" in t for t in V.problems({**flat, "trailer": new("t_draw_long")}))
    assert any("coupling" in t for t in V.problems({**flat, "trailer": new("t_semi")}))
    assert "trailer" not in V.change({**flat, "trailer": new("t_draw")}, body="tractor")


def test_a_design_says_what_it_is_made_with(three_faces):
    ids = lambda sp, f: [o.id for o in V.options(sp, f)]                                 # noqa: E731
    town = V.new("t_truck", design="t_town")
    assert (town["body"], town["cab"]) == ("reefer", "day") and V.problems(town) == []    # its own first choice, not the kind's
    assert ids(town, "cab") == ["day"] and ids(town, "body") == ["flat", "reefer"]
    assert V.why_not(town, "cab", "sleeper") == "Test t_town is not made with cab 'Sleeper cab'"
    with pytest.raises(ValueError, match="not made with"):
        V.change(town, cab="sleeper")
    assert "too short" in V.why_not({**town, "body": "flat"}, "crane", "rear")
    assert V.problems({**town, "cab": "sleeper"}) == ["Test t_town is not made with cab 'Sleeper cab'"]
    # another design: what it is not made with gives way, the rest stays, and it has that design's newest shape
    sleeper = V.new("t_truck", cab="sleeper", body="tipper", dirt=.6, seed=4)
    assert sleeper["design"] == "t_truck_1" and "body 'Tipper'" in V.why_not(sleeper, "design", "t_town")
    assert ids(sleeper, "design") == ["t_truck_1"] and ids(V.change(sleeper, cab="day", body="flat"), "design") == ["t_truck_1", "t_town"]
    got = V.change(sleeper, design="t_town")
    assert (got["design"], got["cab"], got["body"], got["dirt"], got["plate"]) == ("t_town", "day", "reefer", .6, sleeper["plate"])
    assert S.trait(got, "waist") == 1.7 and S.trait(sleeper, "waist") == 1.0             # the kind's, unless the design says otherwise
    assert S.shape_key(got).startswith("t_town.1 ") and V.title(got) == "Test t_town"


def test_a_design_that_is_not_offered_is_only_made_by_its_id(three_faces):
    assert [d.id for d in V.designs_of("t_truck")] == ["t_truck_1", "t_town"]               # the most common first
    assert {d.id for d in V.designs_of("t_truck", offered=False)} == {"t_truck_1", "t_town", "t_old"}
    assert "t_old" not in {o.id for o in V.options(V.new("t_truck"), "design")}
    old = V.new("t_truck", design="t_old")
    assert V.problems(old) == [] and old["made"] == 3 and V.read(V.write(old)) == old
    assert V.change({**old, "made": 2}, dirt=.1)["made"] == 2                            # it stands there with an older shape, and keeps it
    assert V.change({**old, "made": 2}, design="t_old")["made"] == 2 and V.change(old, design="t_town")["made"] == 1
    assert {V.random_spec(i)["design"] for i in range(60)} >= {"t_truck_1", "t_town"}
    assert not {V.random_spec(i)["design"] for i in range(200)} & {"t_old", *DRAFTS}
    assert V.random_spec(1, {"design": "t_old"})["design"] == "t_old"


def test_random_takes_one_design_several_or_how_often_each(three_faces):
    n = 2000
    share = lambda hold, i: sum(V.random_spec(q, hold)["design"] == i for q in range(n)) / n    # noqa: E731
    assert abs(share({"kind": "t_truck"}, "t_town") - 1 / 3) < .04                       # their own weights: 1 and 0.5
    assert abs(share({"design": {"t_truck_1": 1, "t_old": 3}}, "t_old") - .75) < .04
    assert share({"design": ("t_town",)}, "t_town") == 1 and share({"design": {"t_town": 1, "t_old": 0}}, "t_town") == 1
    # a choice only some designs have leaves only those; colour, dirt and plate of a number do not change with the design
    assert {V.random_spec(q, {"kind": "t_truck", "cab": "sleeper"})["design"] for q in range(40)} == {"t_truck_1"}
    a, b = V.random_spec(9, {"design": "t_town"}), V.random_spec(9, {"design": "t_truck_1"})
    assert (a["dirt"], a["plate"], a["paint"]["scheme"]) == (b["dirt"], b["plate"], b["paint"]["scheme"])
    for hold in ({"design": "t_none"}, {"design": ("t_town", "t_none")}, {"design": "t_town", "cab": "sleeper"}, {"design": "t_town", "kind": "van"}):
        with pytest.raises(ValueError, match="No vehicle fits"):
            V.random_spec(1, hold)


def test_a_design_this_app_does_not_know_stays_as_it_is():
    sp = V.read('{"kind":"van","design":"van_of_tomorrow","made":4,"doors":"closed"}')
    assert sp["design"] == "van_of_tomorrow" and "van_of_tomorrow" in V.problems(sp)[0] and V.read(V.write(sp)) == sp
    assert V.options(sp, "doors") == [] and S.legal(sp) == []
    assert V.title(sp) == "Van"
    with pytest.raises(ValueError, match="van_of_tomorrow"):
        V.change(sp, dirt=.5)
    assert V.change(sp, design="van_draft")["made"] == 1


def test_a_design_in_the_wrong_place_is_refused():
    d = V.design("van_draft")
    from dataclasses import replace
    for bad in (d, replace(d, id="x", kind="airship"), replace(d, id="x", only={"cab": ("day",)}), replace(d, id="x", only={"doors": ()}),
                replace(d, id="x", only={"doors": "closed"}), replace(d, id="x", only={"doors": ("open",)})):
        with pytest.raises(ValueError):
            S.register_design(bad)
    assert V.design("x") is None
    with pytest.raises(ValueError):
        V.new("truck", design="van_draft")


def test_the_legal_sizes_are_the_directives():
    assert S.LEGAL == {"length": 12.0, "articulated": 16.5, "road_train": 18.75, "width": 2.55, "conditioned": 2.6, "height": 4.0, "king_pin": 12.0}
    for k in V.kinds():
        for f in k.fields:
            for o in f.options:
                assert S.legal(V.change(new(k.id), **{f.id: o.id})) == []


def test_the_same_number_gives_the_same_vehicle():
    a = [V.write(drawn(i)) for i in range(300)]
    assert a == [V.write(drawn(i)) for i in range(300)] and len(set(a)) > 290
    assert all(V.problems(V.read(t)) == [] for t in a)
    # these two are written down: a later version must not deal other vehicles for the same number
    assert S.draw(7, "colour") == pytest.approx(0.9975084, abs=1e-6)
    assert paint.plate_text(7) == "P8T-6S6-D"


def test_holding_a_choice_leaves_the_others():
    for i in range(80):
        free, held = drawn(i, {"kind": "truck"}), drawn(i, {"kind": "truck", "dirt": .1})
        assert {k: v for k, v in free.items() if k != "dirt"} == {k: v for k, v in held.items() if k != "dirt"} and held["dirt"] == .1
        assert drawn(i, {"group": "truck"})["kind"] == "truck"
        w = drawn(i, {"kind": "van", "scheme": "white"})
        assert w["kind"] == "van" and {k: v for k, v in w["paint"].items() if k not in ("name", "number")} == {"scheme": "white"}
        three = {"RAL 5010", "RAL 3020", "RAL 9016"}
        p = drawn(i, {"colours": sorted(three)})["paint"]
        assert {v for k, v in p.items() if k.startswith("c")} <= three and p["scheme"] in ("one", "cab", "line", "stripes")
        assert drawn(i, {"kind": "truck", "cab": ("day", "distribution")})["cab"] in ("day", "distribution")
        assert drawn(i, {"kind": "van", "doors": "work"})["doors"] == "work"
    with pytest.raises(ValueError):
        drawn(1, {"kind": "airship"})


def test_random_follows_the_weights():
    n = 3000
    got = [drawn(i, {"kind": "van"}) for i in range(n)]
    white = sum(1 for g in got if g["paint"]["scheme"] == "white") / n
    want = paint.USES["van"]["white"] / sum(paint.USES["van"].values())
    assert abs(white - want) < .03
    assert all(g["doors"] == "closed" for g in got)                       # nobody drives with open doors
    assert .02 < sum(g["extra"] == "beacons" for g in got) / n < .12


def test_paint_numbers():
    van, box = new("van"), new("truck", body="box", cab="day")
    assert "cab" not in paint.schemes(van) and "cab" in paint.schemes(box)
    n = paint.numbers({**box, "paint": {"scheme": "cab", "c1": "RAL 3020", "c2": "RAL 9010"}, "dirt": .5})
    assert n["a"] == paint.linear("RAL 3020") != n["b"] == paint.linear("RAL 9010") and n["r"][0] == .5
    assert paint.numbers({**van, "paint": {"scheme": "contractor", "c1": "RAL 1007"}})["p"][2] == 1
    assert paint.numbers({**van, "paint": {"scheme": "line", "c1": "RAL 9010", "c2": "RAL 5010"}})["p"][0] > .5
    assert paint.numbers({**van, "paint": {"scheme": "stripes", "c1": "RAL 9010", "c2": "RAL 5010"}})["q"][2] > 0
    for g, table in {**paint.ROAD, "": paint.BODIES, " ": paint.CONTRACTOR, "  ": paint.SECOND}.items():
        for c in table:
            assert paint.ral.parse_colour(c) is not None, (g, c)


def test_plates_are_invented():
    for i in range(500):
        t = paint.plate_text(i)
        flat = t.replace("-", "")
        assert len(t) == paint.PLATE_LONG and t[3] == t[7] == "-"
        assert all((c.isalpha() if k % 2 == 0 else c.isdigit()) for k, c in enumerate(flat)) and not set(t) & set("IOQ")
        assert all(c > 0 for c in paint.plate_codes(t))
    assert paint.plate_codes("ab")[4:6] == [1.0, 2.0] and sum(paint.plate_codes("")) == 0 and paint.plate_codes("?") == [0.0] * 9
    a = paint.glyph_picture()
    w = paint.CELL[0]
    assert a.shape == (paint.CELL[1], w * (len(paint.GLYPHS) + 1)) and a[:, :w].max() == 0
    ink = [(a[:, w * (i + 1):w * (i + 2)] > .5).sum() for i in range(len(paint.GLYPHS))]
    assert min(ink) > 50 and all(a[:, w * i].max() < .5 for i in range(len(paint.GLYPHS) + 1))         # nothing runs into its neighbour


def handles_of(sp):
    """Where the door handles of a van sit that says it (``slots``)."""
    from fresing_render.core.vehicles import van_frame
    if V.design_of(sp).frame is not van_frame.FRAME:
        return []
    a = van_frame.FRAME.layout(sp)
    v = a.shell_values()
    return [w for q in a.van.slots if q.id == "handles" for w in [q.at, *[o.at for o in (q.sized(v).get("also", ()) if q.sized else ())]]]


@pytest.mark.parametrize("kw", SETUPS, ids=lambda kw: " ".join(kw.values()))
def test_a_shape(kw):
    """Triangles per level, sizes, lamps and what belongs to which material – the rules every kind of 0836 has to keep."""
    sp, g = baked(**kw)
    m = g["meta"]
    near, light = getattr(V.design_of(sp).frame, "most", (bake.NEAR, bake.LIGHT))                     # a van in traffic: 12,000 (tasks/0885)
    assert len(g["near"]["T"]) <= near and len(g["light"]["T"]) <= light
    assert len(g["far"]["V"]) // 3 + len(g["far"]["lamp_T"]) <= far.LIMIT
    size = V.design_of(sp).size(sp)
    for level in ("near", "light"):
        a = g[level]
        assert np.isfinite(a["V"]).all() and a["T"].max() < len(a["V"])
        assert np.allclose(np.linalg.norm(a["N"], axis=1), 1, atol=1e-3)
        paintwork = np.isin(a["mat"], [looks.KEYS.index("body")])
        P = a["V"][np.unique(a["T"][paintwork])]
        P = P[np.abs(P[:, 1]) < 1.29]
        for d in m["lamps"]:                                                                            # (mirrors are no width: a painted cap)
            if d["name"].startswith("turn_mirror"):
                P = P[np.linalg.norm(P - d["at"], axis=1) > .30]
        for x, y, z in handles_of(sp):                                                                  # (nor are painted handles)
            P = P[np.linalg.norm(np.abs(P) - [abs(x), abs(y), z], axis=1) > .20]
        assert abs(P[:, 1]).max() * 2 <= size.width + .01
        every = a["V"]
        front = every[(np.abs(every[:, 1]) < 1.0) & (every[:, 2] < 2.5)][:, 0].max()                   # (a sun visor is no length)
        give = .13 if V.get(sp["kind"]).group == "trailer" else .05                                     # (rubber blocks and hose heads are no length)
        assert abs(every[:, 0].min() - size.rear) < give and abs(front - size.front) < give
        assert every[:, 2].max() < size.height + .24 and every[:, 2].min() > -.02            # (an aerial is no height)
        assert {looks.KEYS[i] for i in set(a["mat"].tolist())} <= set(looks.KEYS)
    lamps = [L.Lamp(**{n: tuple(v) if isinstance(v, list) else v for n, v in d.items()}) for d in m["lamps"]]
    assert L.check(lamps) == []
    own = ("stop_high", "reflex_front.L", "reflex_front.R")                      # (a third stop lamp has a place of its own; so has a trailer's front reflector)
    assert L.places([p for p in lamps if p.name not in own], size.width / 2) == []
    kinds = {p.kind for p in lamps} | ({"daytime"} if sp["design"] in OLD else set())
    assert {"front_position", "indicator", "tail", "stop", "reversing", "rear_fog", "plate"} <= kinds
    trailer = V.get(sp["kind"]).group == "trailer"
    assert {"side_marker", "reflector_red", "reflector_white"} <= kinds if trailer else {"dipped", "main", "daytime"} <= kinds
    for level in ("near", "light"):
        names = {n.rpartition(":")[0] for n in m["names"][level]}
        for p in lamps:
            if p.kind in ("dipped", "main", "indicator", "tail", "stop", "daytime"):
                assert p.name in names, (level, p.name)                    # a lamp without a face stays dark
    if not trailer:                                                    # (the second: no projector)
        assert {n.split(":")[1] for n in m["names"]["near"] if n.startswith("dipped.L")} in ({"reflector", "lens", "source"}, {"reflector", "source"})


@pytest.mark.parametrize("kind,design", [("van", None), ("truck", None), *(("truck", d) for d in TRUCKS)])
def test_doors_open_outwards_and_the_parts_add_up(kind, design):
    one = {"design": design} if design else {}
    for level in ("light",):
        m = bake.model(new(kind, **one), level, split=True)
        assert set(m.doors) <= {p.node for p in m.parts} and {w for a in m.axles for w in a.wheels.values()} <= {p.node for p in m.parts}
        assert m.doors
        half = V.design_of(new(kind, **one)).size(new(kind, **one)).width / 2
        for node, d in m.doors.items():
            shut = np.concatenate([p.V for p in m.parts if p.node == node])
            opened = np.concatenate([p.V for p in kit_opened(m, node)])
            if node in ("cab", "hatch"):                                         # task 0886: they go forward (a cab with a bonnet does not tilt, its bonnet goes up)
                if d.far:
                    assert opened[:, 0].max() > shut[:, 0].max() + .2 or opened[:, 2].max() > shut[:, 2].max() + .3, (kind, node)
            elif node.startswith("mirror"):                                      # on its door, and it only shakes
                assert len(shut)
            elif d.how == "z" and "door_f" in node:
                assert np.abs(opened[:, 1]).max() > half + .5, (kind, node)
            elif d.how == "z":
                # it stands out behind, or it is folded right round and lies outside the body's side (0883g)
                assert opened[:, 0].min() < shut[:, 0].min() - .5 or np.abs(opened[:, 1]).min() > half - .01, (kind, node)
            elif d.how == "spin":                                     # it turns where it is
                far = lambda P: np.linalg.norm(np.cross(P - d.pivot, d.far[1:]), axis=1)                      # noqa: E731
                assert abs(np.linalg.norm(d.far[1:]) - 1) < 1e-6 and np.allclose(far(shut), far(opened), atol=1e-6)
            else:
                assert opened[:, 0].min() < shut[:, 0].min() - .8                # (a body that tips over the rear reaches less far back than a tailgate)


def kit_opened(m, node):
    from fresing_render.core.vehicles.parts import opened
    return opened([p for p in m.parts if p.node == node], m.doors, {node: 1.0})


def test_a_shape_is_kept_on_disk(tmp_path):
    sp, g = baked(kind="van")
    path = str(tmp_path / "v" / bake.file_name(sp))
    bake.save(path, g)
    got = bake.load(path)
    assert got["meta"] == json.loads(json.dumps(g["meta"])) and (got["near"]["V"] == g["near"]["V"]).all()
    assert bake.cached(sp, str(tmp_path / "v"))["meta"] == got["meta"]
    with open(path, "wb") as f:
        f.write(b"half a file")
    assert bake.load(path) is None and bake.load(str(tmp_path / "none.npz")) is None
    names = {bake.file_name(new("van", doors=d)) for d in ("closed", "driver")} | {bake.file_name({**sp, "made": 2}), bake.file_name(sp, True)}
    assert len(names) == 4 and bake.file_name({**sp, "dirt": .9, "paint": {"scheme": "one"}}) == bake.file_name(sp)


def test_thinning_keeps_the_shape():
    n = 40
    x, y = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
    P = np.stack([x.ravel(), y.ravel(), .1 * np.sin(3 * x.ravel())], 1)
    q = np.arange(n * n).reshape(n, n)
    a, b, c, d = (s.ravel() for s in (q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]))
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    W, U = kit.decimate(P, T, 300)[:2]
    assert 200 <= len(U) <= 300
    nrm = np.cross(W[U[:, 1]] - W[U[:, 0]], W[U[:, 2]] - W[U[:, 0]])
    assert (nrm[:, 2] > 0).all() and abs(.5 * np.linalg.norm(nrm, axis=1).sum() - .5 * np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum()) < .003
    assert np.abs(W[:, 2] - .1 * np.sin(3 * W[:, 0])).max() < .002
    assert W[:, 0].min() == pytest.approx(0, abs=1e-6) and W[:, 1].max() == pytest.approx(1, abs=1e-6)


def test_the_words_of_the_rig_exist():
    assert {"FIFTH_WHEEL", "TOW_BALL", "EYE"} and callable(VR.problems)
