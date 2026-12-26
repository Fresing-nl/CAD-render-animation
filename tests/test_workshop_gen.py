"""Task 0860a: the workshop generator (``core/workshop_gen.py``). No Blender.

``FRESING_GEN_NUMBERS=2000`` runs the task's full sample here; ``tasks/0860/measure.py`` does the same on four cores.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import steady  # noqa: E402
import workshop_gen_checks as checks  # noqa: E402

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_kinds as K  # noqa: E402
from fresing_render.core import workshop_presets as WP  # noqa: E402

NUMBERS = int(os.environ.get("FRESING_GEN_NUMBERS", "500"))
GOLDEN = os.path.join(HERE, "data", "workshop_gen_golden.json")


# -- the same number, the same workshop -------------------------------------------------------------------------------

FIELDS = {"walls": ("id", "a", "b", "thickness", "height", "material", "lining"),
          "rooms": ("id", "nodes", "eaves", "roof", "pitch", "ridge", "teeth", "roof_lights", "steel", "columns",
                    "column_bay", "column_across", "roof_material", "floor", "lamps", "name"),
          "openings": ("id", "wall", "at", "kind", "width", "height", "sill", "material")}


def plain(ws) -> list:
    """What makes a workshop, by names written here: a setting that ``core/workshop.py`` gets one day changes nothing."""
    out = [sorted((k, list(p)) for k, p in ws.nodes.items()), ws.weather]
    for name, fields in FIELDS.items():
        out.append([[getattr(x, f, None) for f in fields] for x in getattr(ws, name)])
    return out + [ws.mezzanines, ws.markings, ws.cranes, [r.more for r in ws.rooms], ws.more]


def digest(kind: str, first: int, last: int) -> str:
    h = hashlib.sha256()
    for n in range(first, last):
        h.update(json.dumps(plain(G.make(kind, K.SIZES[n % 3], n, rules=1).ws), sort_keys=True).encode())
    return h.hexdigest()[:16]


def golden() -> dict:
    return {kind: {"digest": digest(kind, 0, 60), "far": digest(kind, 999900, 999930),
                   "number 7": plain(G.make(kind, "M", 7, rules=1).ws)} for kind in K.table(1)}


def test_a_number_gives_the_same_workshop_for_ever():
    """Never record version 1 anew once it is released: a better rule is version 2 (GEN-API.md)."""
    with open(GOLDEN, encoding="utf-8") as f:
        was = json.load(f)
    now = json.loads(json.dumps(golden()))
    for kind, rows in was.items():
        assert now[kind]["number 7"] == rows["number 7"], kind
        assert (now[kind]["digest"], now[kind]["far"]) == (rows["digest"], rows["far"]), kind


def test_the_random_numbers_are_ours():
    r = G.Rng(217, "size")
    assert [r.bits() for _ in range(3)] == GOLD_BITS
    assert G.fnv1a("") == 0xCBF29CE484222325 and G.fnv1a("a") == 0xAF63DC4C8601EC8C      # FNV-1a's published values


GOLD_BITS = [0x8645F03F39BFDC8D, 0x4857C2BCB70F5C99, 0x8464DBFB0A7B597B]


# -- never wrong --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", K.ORDER)
def test_every_number_gives_a_sound_workshop(kind):
    got = checks.run((kind, 0, NUMBERS, False))
    assert not got["bad"], got["ex"]


@pytest.mark.parametrize("kind", K.ORDER)
def test_what_the_user_fixed_stays_and_is_sound(kind):
    got = checks.run((kind, 0, NUMBERS // 2, True))
    assert not got["bad"], got["ex"]


def test_the_checks_do_find_faults():
    """The builder's check is no use if it never says anything."""
    from workshop_gen_checks import complaints
    ws = G.make("machine", "M", 3).ws
    assert complaints(ws) == []
    big = next(o for o in ws.openings if o.kind in ("roller", "sectional"))
    big.width += 4.0
    assert {c for c, _t in complaints(ws)} & {"column", "corner"}
    ws = G.make("machine", "M", 3).ws
    ws.openings = [o for o in ws.openings if o.kind == "window"]
    assert "reach" in {c for c, _t in complaints(ws)}
    ws = G.make("machine", "M", 3).ws
    q, x, y = ws.more["things"][0], *W.column_points(ws, ws.rooms[0].id)[0][:2]
    q["x"], q["y"] = x + 0.4, y + 0.4
    assert {c for c, _t in complaints(ws)} & {"thing_column", "thing_room"}


def test_each_kind_looks_like_its_kind():
    def many(kind, n=60):
        return [G.make(kind, K.SIZES[i % 3], i).ws for i in range(n)]

    def big(ws):
        return [o for o in ws.openings if o.kind in ("roller", "sectional")]
    for ws in many("shed"):
        assert not ws.cranes and not big(ws) and ws.rooms[0].eaves < 3.0
    assert all(big(ws) for ws in many("small"))
    assert sum(bool(ws.cranes) for ws in many("fabrication")) > 45
    ware = many("warehouse")
    assert all(len([o for o in big(ws) if o.wall == "wAB"]) >= 2 for ws in ware)          # docks in a row
    assert all(any(q["kind"] == "racking" for q in ws.more["things"]) for ws in ware)
    yard = many("shipyard")
    assert min(max(o.height for o in big(ws)) for ws in yard) >= 9.0
    area = {k: sum(math.dist(ws.nodes["A"], ws.nodes["B"]) for ws in many(k, 30)) / 30 for k in K.ORDER}
    assert area["shed"] < area["small"] < area["machine"] < area["fabrication"] < area["assembly"]


# -- what the user fixed ------------------------------------------------------------------------------------------------

def test_fixed_stays_through_again():
    fixed = {"eaves": 6.0, "doors": 2, "front": "gable", "width": 21.0}
    ws = G.make("machine", "M", 5, fixed=fixed).ws
    for _ in range(6):
        ws = G.again(ws).ws
        big = [o for o in ws.openings if o.kind in ("roller", "sectional")]
        assert ws.rooms[0].eaves == 6.0 and len(big) == 2 and {o.wall for o in big} == {"wDA"}
        assert math.isclose(math.dist(ws.nodes["B"], ws.nodes["C"]), 21.0)
    assert G.record(ws)["seed"] == 11 and G.record(ws)["fixed"] == fixed


def test_a_wish_moves_nothing_else():
    """Another looks wish leaves the walls alone; a wish for windows leaves size, doors and crane alone."""
    for n in range(20):
        a, b = G.make("fabrication", "M", n).ws, G.make("fabrication", "M", n, fixed={"looks": "farm"}).ws
        assert a.nodes == b.nodes and [vars(o) | {"material": 0} for o in a.openings] == \
            [vars(o) | {"material": 0} for o in b.openings]
        c = G.make("fabrication", "M", n, fixed={"windows": "none"}).ws
        assert c.nodes == a.nodes and c.cranes == a.cranes
        assert [vars(o) for o in c.openings if o.kind in ("roller", "sectional")] == \
            [vars(o) for o in a.openings if o.kind in ("roller", "sectional")]


@pytest.mark.parametrize("fixed", [{"nonsense": 1}, {"eaves": "high"}, {"eaves": True}, {"eaves": float("nan")},
                                   {"doors": 1.5}, {"roof": "dome"}, {"mezzanine": 3}, {"looks": "castle"}])
def test_a_wish_that_cannot_be_read_is_refused_in_words(fixed):
    with pytest.raises(W.WorkshopError) as e:
        G.make("machine", "M", 1, fixed=fixed)
    assert len(str(e.value)) > 15


def test_what_does_not_fit_is_said():
    made = G.make("shipyard", "L", 2, fixed={"crane": 50.0, "width": 60.0})
    assert not made.ws.cranes
    left = next(x for x in made.left_out if x.code == "crane")
    assert left.asked and "35" in left.sentence()
    assert "ft" in left.sentence(lambda v, what: f"{v / 0.3048:.0f} ft" if what == "distance" else str(v))


# -- again, and what was changed ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", K.ORDER)
def test_changed_says_what_was_changed(kind):
    for n in (2, 3, 4):
        ws = G.make(kind, K.SIZES[n % 3], n).ws
        assert G.changed(ws) == set()
        assert G.changed(W.from_data(json.loads(json.dumps(W.to_data(ws))))) == set()
        far = G._moved(ws, (0.0, 0.0), 37.0, (120.0, -45.0))
        far.rooms[0].level = 2.0
        assert G.changed(far) == set()
        a = copy.deepcopy(far)
        a.openings[0].width -= 0.1
        assert G.changed(a) == {"shape"}
        b = copy.deepcopy(far)
        b.walls[0].material = "plaster"
        assert G.changed(b) == {"looks"}
        c = copy.deepcopy(far)
        c.more["things"].pop()
        assert G.changed(c) == {"things"}
        d = copy.deepcopy(far)
        d.openings[0].open = 0.5
        assert G.changed(d) == set()


def test_again_stands_where_the_old_one_stood():
    ws = G._moved(G.make("machine", "M", 5).ws, (0.0, 0.0), 37.0, (120.0, -45.0))
    ws.rooms[0].level = 1.5
    ws.more["mine"] = {"a": 1}
    x, y, turn = G._frame_of(ws)
    new = G.again(ws).ws
    x1, y1, turn1 = G._frame_of(new)
    assert math.dist((x, y), (x1, y1)) < 1e-3 and abs(turn - turn1) < 1e-3
    assert all(r.level == 1.5 for r in new.rooms) and new.more["mine"] == {"a": 1}
    assert G.changed(new) == set() and W.check(new) == [] and D.problems(new) == []


def test_again_of_one_group_leaves_the_others():
    ws = G.make("machine", "M", 5).ws
    ws.openings[0].width -= 0.2                                         # by hand
    looks = G.again(ws, "looks").ws
    assert G._groups(looks)["shape"] == G._groups(ws)["shape"] and looks.more["things"] == ws.more["things"]
    assert G.record(looks)["looks"] == 6 and G.record(looks)["seed"] == 5
    assert G.changed(looks) == {"shape"}
    things = G.again(ws, "things").ws
    assert G._groups(things)["shape"] == G._groups(ws)["shape"] and G._groups(things)["looks"] == G._groups(ws)["looks"]
    assert things.more["things"] != ws.more["things"]
    with pytest.raises(W.WorkshopError):
        G.again(W.rectangle(20.0, 10.0))
    with pytest.raises(W.WorkshopError):
        G.again(ws, "doors")


def test_the_number_is_shown_and_typed():
    ws = G.make("machine", "M", 217).ws
    assert G.number_text(G.record(ws)) == "217"
    ws = G.again(G.again(ws, "looks").ws, "looks").ws
    text = G.number_text(G.record(ws))
    assert text == "217-219-217"
    got = G.read_number(" " + text + " ")
    assert G._groups(G.make("machine", "M", **got).ws) == G._groups(ws)
    for bad in ("", "abc", "12-3", "-4", "1234567", "Z12", "1.5", "²"):
        with pytest.raises(W.WorkshopError):
            G.read_number(bad)


@pytest.mark.parametrize("rec", [None, 5, {}, {"rules": 99, "kind": "machine", "seed": 1}, {"rules": 1, "kind": "x", "seed": 1},
                                 {"rules": 1, "kind": "machine", "seed": "a"}, {"rules": [1], "kind": "machine", "seed": 1},
                                 {"rules": 1, "kind": ["m"], "seed": 1}, {"rules": 1, "kind": "machine", "seed": 1, "fixed": 3}])
def test_a_damaged_record_is_no_record(rec):
    ws = G.make("machine", "M", 1).ws
    ws.more["generated"] = rec
    assert G.record(ws) is None and G.changed(ws) == {"shape", "looks", "things"}


def test_the_spot_for_the_machine_is_free():
    for kind in ("machine", "fabrication", "assembly", "shipyard"):
        for n in range(30):
            ws = G.make(kind, K.SIZES[n % 3], n).ws
            s = G.spot(ws)
            box = (s["x"] - s["length"] / 2, s["x"] + s["length"] / 2, s["y"] - s["width"] / 2, s["y"] + s["width"] / 2)
            assert s["length"] > 3.0 and s["width"] > 3.0 and s["height"] > 1.5
            for x, y, _z in W.column_points(ws, ws.rooms[0].id):
                assert not (box[0] < x < box[1] and box[2] < y < box[3])
            for q in ws.more["things"]:
                assert not (box[0] < q["x"] < box[1] and box[2] < q["y"] < box[3]), (kind, n, q)


def test_the_presets_name_it():
    assert "machine" in WP.line(WP.summary(G.make("machine", "M", 217).ws))


def test_quick():
    """Under 0.2 s for the biggest hall (the brief); 2 - 12 ms measured."""
    biggest = {"length": K.table()["warehouse"]["limits"]["length"][1], "width": K.table()["warehouse"]["limits"]["width"][1]}
    for kind, fixed in (("warehouse", biggest), ("shipyard", {"length": K.table()["shipyard"]["limits"]["length"][1]})):
        t, y = steady.best(lambda: G.make(kind, "L", 5, fixed=fixed), 5)
        assert steady.scaled(t, y) < 0.2                          # (the time is scaled, not the limit: tests/steady.py)


# -- what the independent tester found (23 Dec 2026) ----------------------------------------------------------------------

def _boxes(ws):
    for q in ws.more["things"]:
        a, b = (q["length"], q["depth"]) if q["turn"] % 180 == 0 else (q["depth"], q["length"])
        yield q, (q["x"] - a / 2, q["x"] + a / 2, q["y"] - b / 2, q["y"] + b / 2)


def _on(b, box) -> bool:
    return b[0] < box[1] and box[0] < b[1] and b[2] < box[3] and box[2] < b[3]


def test_a_small_workshop_has_windows():
    for size, n in (("S", 574562), ("S", 28825), ("S", 751801), ("M", 589509), ("M", 812302)):
        assert any(o.kind == "window" for o in G.make("small", size, n).ws.openings), (size, n)


@pytest.mark.parametrize("kind,size,n,fixed", [
    ("small", "M", 2000, {"roof": "sawtooth", "eaves": 3.0}), ("small", "S", 842144, {"eaves": 2.6, "roof": "sawtooth"}),
    ("machine", "L", 17838, {"eaves": 3.5}), ("fabrication", "M", 690410, {"width": 44.88, "eaves": 4.0, "roof": "flat"}),
    ("assembly", "S", 2000, {"width": 12.0, "pitch": 45.0}), ("shed", "S", 2000, {"roof": "sawtooth", "width": 1.8}),
    ("fabrication", "S", 9919, {"length": 15.0, "door_height": 13.0}), ("small", "S", 25757, {"doors": 3}),
    ("small", "M", 25757, {"doors": 6}), ("fabrication", "S", 89109, {"length": 15.0, "width": 10.0}),
    ("small", "M", 911500, {"eaves": 107.0, "door_height": 105.0, "mezzanine": True}),
    ("shed", "S", 615165, {"door_height": 2.6}), ("small", "S", 9919, {"windows": "low"})])
def test_wishes_at_the_edge(kind, size, n, fixed):
    from workshop_gen_checks import complaints
    m = G.make(kind, size, n, fixed=fixed)
    assert W.check(m.ws) + D.problems(m.ws) == [] and complaints(m.ws) == []


def test_a_roof_angle_asks_for_a_sloped_roof():
    n = next(n for n in range(200) if G.make("machine", "S", n).ws.rooms[0].roof == "flat")
    hall = G.make("machine", "S", n, fixed={"pitch": 18.0}).ws.rooms[0]
    assert (hall.roof, hall.pitch) == ("pitched", 18.0)
    m = G.make("machine", "S", n, fixed={"pitch": 18.0, "roof": "flat"})
    assert m.ws.rooms[0].roof == "flat" and "pitch" in {x.code for x in m.left_out}


def test_racks_stand_beside_the_inner_columns():
    for n in range(1, 60):
        ws = G.make("warehouse", K.SIZES[1 + n % 2], n).ws
        racks = [q["length"] for q in ws.more["things"] if q["kind"] == "racking"]
        assert sum(x < 7.0 for x in racks) <= 0.35 * len(racks), n


def test_again_after_an_inner_wall_stays_in_its_place():
    ws = G.make("shipyard", "S", 5).ws
    x, y, _t = G._frame_of(ws)
    length = ws.nodes["B"][0]
    ws.add_wall(ws.split_wall("wAB", 10.4), ws.split_wall("wCD", length - 10.4), 0.2)
    x1, y1, _t = G._frame_of(G.again(ws).ws)
    assert math.dist((x, y), (x1, y1)) < 1e-3


def test_again_things_keeps_off_what_was_drawn_by_hand():
    ws = G.make("warehouse", "M", 4).ws
    L, B = ws.nodes["C"]
    keep = (0.1 * L, 0.4 * L, 0.35 * B, 0.7 * B)
    ws.markings.append({"id": "mk9", "kind": "hatch", "closed": True, "width": 1.2, "line": 0.1, "look": "marking_yellow",
                        "points": [[keep[0], keep[2]], [keep[1], keep[2]], [keep[1], keep[3]], [keep[0], keep[3]]]})
    assert any(_on(b, keep) for _q, b in _boxes(ws))
    out = G.again(ws, "things").ws
    assert out.more["things"] and not any(_on(b, keep) for _q, b in _boxes(out))
    ws = G.make("warehouse", "S", 3, fixed={"mezzanine": False}).ws
    L, B = ws.nodes["C"]
    m = {"id": "m9", "x": 0.4 * L, "y": 0.6 * B, "length": 6.0, "depth": 4.0, "turn": 90.0, "deck": 3.0,
         "stairs": [{"edge": "right", "at": 0.0, "width": 1.0, "run": "out"}], "rails": "free", "deck_material": "",
         "steel_material": ""}
    ws.mezzanines.append(m)
    from workshop_gen_checks import complaints
    out = G.again(ws, "things").ws
    assert not {c for c, _t in complaints(out)} & {"thing_stair", "thing_mezz"}


def test_changed_names_only_what_was_touched():
    base = G.make("assembly", "M", 11).ws
    a = copy.deepcopy(base)
    a.rooms[0].name = "Halle 1"
    assert G.changed(a) == set()
    b = copy.deepcopy(base)
    b.openings.pop()
    b.columns.append(W.Column("c9", 20.0, 9.0, 0.3, 0.3))
    assert G.changed(b) == {"shape"}
    c = copy.deepcopy(base)
    for k in "AD":
        c.nodes[k] = (c.nodes[k][0] - 3.0, c.nodes[k][1])
    assert G.changed(c) == {"shape"}
    c.more["things"][2]["x"] += 1.0
    assert G.changed(c) == {"shape", "things"}


def test_again_says_what_was_limited():
    ws = G.make("machine", "M", 7).ws
    assert "width" in {x.code for x in G.again(ws, "everything", fixed={"width": 500}).left_out}


def test_damaged_rows_never_stop_it():
    for what in ("more", "cranes", "points", "huge", "nodes", "rooms"):
        ws = G.make("fabrication", "M", 4).ws
        if what == "more":
            ws.more = None
        elif what == "cranes":
            ws.cranes[0]["cranes"] = 5
        elif what == "points":
            ws.markings.append({"id": "mk8", "kind": "walkway", "points": [1, "a"], "width": "x"})
        elif what == "huge":
            ws.more["things"][0]["x"] = 10 ** 400
        else:
            setattr(ws, what, type(getattr(ws, what))())
        G.changed(ws)
        G.spot(ws)
        for part in G.WHAT:
            if G.record(ws):
                G.again(ws, part)
    for bad in ({"kind": [1]}, {"rules": {}}, {"rules": 9}, {"size": []}, {"detail": 1}, {"fixed": {"length": 10 ** 400}},
                {"number": -1}, {"number": "7"}, {"looks": 10 ** 7}):
        with pytest.raises(W.WorkshopError):
            G.make(**{"kind": "machine", **bad})
    assert G.read_number("217\u2013219\u2013217")["looks"] == 219
