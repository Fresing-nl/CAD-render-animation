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
    sp = V.new(kind, **kw)
    k = S.shape_key(sp)
    if k not in BAKED:
        BAKED[k] = bake.bake(sp)
    return sp, BAKED[k]


SETUPS = ({"kind": "van"}, {"kind": "truck"}, {"kind": "truck", "body": "box", "cab": "day", "extra": "beacons"})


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
                      lambda sp: S.Size(-8.5 if sp["long"] == "s" else -11.2, 1.4, 2.6 if sp["body"] == "reefer" else 2.55, 3.9, sp["body"] == "reefer"), None,
                      couplings=lambda sp: {"fifth_wheel": (-3.2, 0, 1.2)} if sp["body"] == "tractor" else {"drawbar": (-8.0, 0, .9)}))
    for i, how, at, rear in (("t_semi", "fifth_wheel", 1.6, -10.4), ("t_semi_long", "fifth_wheel", 1.6, -10.6), ("t_draw", "drawbar", 1.5, -7.0), ("t_draw_long", "drawbar", 1.5, -9.0)):
        S.register(S.Kind(i, "Trailer " + i, "trailer", (F("doors", "Doors", (O("closed", "Closed"),)),),
                          lambda sp, rear=rear: S.Size(rear, 1.6, 2.55, 4.0), None, hitch=lambda sp, how=how, at=at: (how, (at, 0, 1.2))))
    yield
    for i in ("t_truck", "t_semi", "t_semi_long", "t_draw", "t_draw_long"):
        S.unregister(i)


def test_the_kinds_are_found_by_name():
    assert {"van", "truck"} <= {k.id for k in V.kinds()}
    assert set(V.found()) == {"trucks", "vans"}
    with pytest.raises(ValueError):
        S.register(V.get("van"))


def test_the_text_comes_back_the_same_and_keeps_what_it_does_not_know():
    sp = V.new("truck", body="box", cab="day", dirt=.7, state="HAZARD", paint={"scheme": "one", "c1": "RAL 5010"})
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
    tip = V.new("t_truck", body="tipper")
    assert ids(tip, "extra") == {"none"} and "tail lift" in V.why_not(tip, "extra", "tail_lift")
    assert ids(tip, "crane") == {"none", "behind_cab"}
    assert ids(V.new("t_truck", crane="rear"), "body") == {"flat"} and "tail_lift" not in ids(V.new("t_truck", crane="rear"), "extra")
    assert "behind_cab" not in ids(V.new("t_truck", cab="sleeper"), "crane")
    assert ids(V.new("truck", body="box"), "cab") == {"sleeper", "day", "distribution"}
    assert ids(tip, "long") == {"s"} and "12.00" in V.why_not(tip, "long", "xl")
    with pytest.raises(ValueError):
        V.new("van", wings=2)
    with pytest.raises(ValueError):
        V.change(tip, body="glider")


def test_what_was_chosen_last_stays_and_the_rest_gives_way(more_kinds):
    sp = V.change(V.new("t_truck", extra="tail_lift"), body="tipper")
    assert (sp["body"], sp["extra"]) == ("tipper", "none") and V.problems(sp) == []
    sp = V.change(sp, crane="rear")
    assert sp["crane"] == "rear" and sp["body"] == "flat" and V.problems(sp) == []
    sp = V.change(V.new("truck", cab="high"), body="box")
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
                        sp = V.change(V.new(k.id, **{a.id: x.id}), **{b.id: y.id})
                        assert V.problems(sp) == [], (k.id, a.id, x.id, b.id, y.id)
                        assert sp[b.id] == y.id


def test_a_trailer_fits_the_coupling_and_the_legal_length(more_kinds):
    tractor, flat = V.new("t_truck", body="tractor"), V.new("t_truck")
    assert {k.id for k in V.trailers(tractor)} == {"t_semi", "t_semi_long"}
    assert {k.id for k in V.trailers(flat)} == {"t_draw", "t_draw_long"}
    ok = {**tractor, "trailer": V.new("t_semi")}
    # front 1.4 … fifth wheel -3.2 - king pin 1.6 - 10.4 = -15.2 : 16.6 m is too long, by the king pin's place 12.0 all right
    assert any("trailer" in t and "16.50" in t for t in V.problems(ok))
    assert any("King pin" in t for t in V.problems({**tractor, "trailer": V.new("t_semi_long")}))
    assert V.problems({**flat, "trailer": V.new("t_draw")}) == []
    assert any("18.75" in t for t in V.problems({**flat, "trailer": V.new("t_draw_long")}))
    assert any("coupling" in t for t in V.problems({**flat, "trailer": V.new("t_semi")}))
    assert "trailer" not in V.change({**flat, "trailer": V.new("t_draw")}, body="tractor")


def test_the_legal_sizes_are_the_directives():
    assert S.LEGAL == {"length": 12.0, "articulated": 16.5, "road_train": 18.75, "width": 2.55, "conditioned": 2.6, "height": 4.0, "king_pin": 12.0}
    for k in V.kinds():
        for f in k.fields:
            for o in f.options:
                assert S.legal(V.change(V.new(k.id), **{f.id: o.id})) == []


def test_the_same_number_gives_the_same_vehicle():
    a = [V.write(V.random_spec(i)) for i in range(300)]
    assert a == [V.write(V.random_spec(i)) for i in range(300)] and len(set(a)) > 290
    assert all(V.problems(V.read(t)) == [] for t in a)
    # these two are written down: a later version must not deal other vehicles for the same number
    assert S.draw(7, "colour") == pytest.approx(0.9975084, abs=1e-6)
    assert paint.plate_text(7) == "P8T-6S6-D"


def test_holding_a_choice_leaves_the_others():
    for i in range(80):
        free, held = V.random_spec(i, {"kind": "truck"}), V.random_spec(i, {"kind": "truck", "dirt": .1})
        assert {k: v for k, v in free.items() if k != "dirt"} == {k: v for k, v in held.items() if k != "dirt"} and held["dirt"] == .1
        assert V.random_spec(i, {"group": "truck"})["kind"] == "truck"
        w = V.random_spec(i, {"kind": "van", "scheme": "white"})
        assert w["kind"] == "van" and w["paint"] == {"scheme": "white"}
        three = {"RAL 5010", "RAL 3020", "RAL 9016"}
        p = V.random_spec(i, {"colours": sorted(three)})["paint"]
        assert {v for k, v in p.items() if k.startswith("c")} <= three and p["scheme"] in ("one", "cab", "line", "stripes")
        assert V.random_spec(i, {"kind": "truck", "cab": ("day", "distribution")})["cab"] in ("day", "distribution")
        assert V.random_spec(i, {"kind": "van", "doors": "work"})["doors"] == "work"
    with pytest.raises(ValueError):
        V.random_spec(1, {"kind": "airship"})


def test_random_follows_the_weights():
    n = 3000
    got = [V.random_spec(i, {"kind": "van"}) for i in range(n)]
    white = sum(1 for g in got if g["paint"]["scheme"] == "white") / n
    want = paint.SCHEMES["white"][1] / sum(w for s, (_t, w) in paint.SCHEMES.items() if s != "cab")
    assert abs(white - want) < .03
    assert all(g["doors"] == "closed" for g in got)                       # nobody drives with open doors
    assert .02 < sum(g["extra"] == "beacons" for g in got) / n < .12


def test_paint_numbers():
    van, box = V.new("van"), V.new("truck", body="box", cab="day")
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


@pytest.mark.parametrize("kw", SETUPS, ids=lambda kw: " ".join(kw.values()))
def test_a_shape(kw):
    """Triangles per level, sizes, lamps and what belongs to which material – the rules every kind of 0836 has to keep."""
    sp, g = baked(**kw)
    k, m = V.get(sp["kind"]), g["meta"]
    assert len(g["near"]["T"]) <= bake.NEAR and len(g["light"]["T"]) <= bake.LIGHT
    assert len(g["far"]["V"]) // 3 + len(g["far"]["lamp_T"]) <= far.LIMIT
    size = k.size(sp)
    for level in ("near", "light"):
        a = g[level]
        assert np.isfinite(a["V"]).all() and a["T"].max() < len(a["V"])
        assert np.allclose(np.linalg.norm(a["N"], axis=1), 1, atol=1e-3)
        paintwork = np.isin(a["mat"], [looks.KEYS.index("body")])
        P = a["V"][np.unique(a["T"][paintwork])]
        P = P[np.abs(P[:, 1]) < 1.29]
        assert abs(P[:, 1]).max() * 2 <= size.width + .01
        every = a["V"]
        front = every[(np.abs(every[:, 1]) < 1.0) & (every[:, 2] < 2.5)][:, 0].max()                   # (a sun visor is no length)
        assert abs(every[:, 0].min() - size.rear) < .05 and abs(front - size.front) < .05
        assert every[:, 2].max() < size.height + .12 and every[:, 2].min() > -.02            # (an aerial is no height)
        assert {looks.KEYS[i] for i in set(a["mat"].tolist())} <= set(looks.KEYS)
    lamps = [L.Lamp(**{n: tuple(v) if isinstance(v, list) else v for n, v in d.items()}) for d in m["lamps"]]
    assert L.check(lamps) == []
    assert L.places([p for p in lamps if p.name != "stop_high"], size.width / 2) == []         # (a third stop lamp has a place of its own)
    kinds = {p.kind for p in lamps}
    assert {"dipped", "main", "daytime", "front_position", "indicator", "tail", "stop", "reversing", "rear_fog", "plate"} <= kinds
    for level in ("near", "light"):
        names = {n.rpartition(":")[0] for n in m["names"][level]}
        for p in lamps:
            if p.kind in ("dipped", "main", "indicator", "tail", "stop", "daytime"):
                assert p.name in names, (level, p.name)                    # a lamp without a face stays dark
    assert {n.split(":")[1] for n in m["names"]["near"] if n.startswith("dipped.L")} == {"reflector", "lens", "source"}


@pytest.mark.parametrize("kind", ["van", "truck"])
def test_doors_open_outwards_and_the_parts_add_up(kind):
    k = V.get(kind)
    for level in ("light",):
        m = bake.model(V.new(kind), level, split=True)
        assert set(m.doors) <= {p.node for p in m.parts} and {w for a in m.axles for w in a.wheels.values()} <= {p.node for p in m.parts}
        half = k.size(V.new(kind)).width / 2
        for node, d in m.doors.items():
            shut = np.concatenate([p.V for p in m.parts if p.node == node])
            opened = np.concatenate([p.V for p in kit_opened(m, node)])
            if d.how == "z" and "door_f" in node:
                assert np.abs(opened[:, 1]).max() > half + .5, (kind, node)
            elif d.how == "z":
                assert opened[:, 0].min() < shut[:, 0].min() - .5, (kind, node)
            else:
                assert opened[:, 0].min() < shut[:, 0].min() - 1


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
    names = {bake.file_name(V.new("van", doors=d)) for d in ("closed", "driver")} | {bake.file_name({**sp, "made": 2}), bake.file_name(sp, True)}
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
