"""Task 0820b: more looks, the sets of looks that belong together, Shuffle, and the two looks that bring shapes of their own
(sheeting rails, solar panels) – ``core/workshop_looks.py``, ``core/workshop_sets.py``, ``core/workshop_fittings.py``. Pure
Python, no Blender. Written from the brief: an older workshop builds exactly as before; the same number gives the same
hall every time; one click sets walls, roof, floor, steel colour, lamps, doors and age together.

    ~/venv/bin/python -m pytest -q tests/test_workshop_sets.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys

import pytest

from fresing_render.core import ral
from fresing_render.core import workshop as W
from fresing_render.core import workshop_fittings as F
from fresing_render.core import workshop_looks as WL
from fresing_render.core import workshop_sets as WS

SETS = [s.id for s in WS.SETS]
ROOFS = ("flat", "pitched", "mono", "sawtooth")


def rgb(code):
    return tuple(ral.parse_colour(code)[1])


def hall(roof="pitched", eaves=7.0, level=0.0, turned=False):
    ws = W.rectangle(*((18.0, 30.0) if turned else (30.0, 18.0)), eaves=eaves, roof=roof, doors=False)
    ws.rooms[0].level = level
    ws.add_opening("wAB", 6.0, "roller", width=4.0, height=4.5)
    ws.add_opening("wAB", 12.0, "door", width=1.0, height=2.1)
    ws.add_opening("wBC", 5.0, "window", width=2.4, height=1.6, sill=1.0)
    return ws


def estate():
    """Two buildings in one workshop: r1 at the origin, a second one 20 m away."""
    ws = hall()
    for k, p in {"P": (50, 0), "Q": (62, 0), "R": (62, 9), "S": (50, 9)}.items():
        ws.add_node(*p, nid=k)
    for a, b in ("PQ", "QR", "RS", "SP"):
        ws.add_wall(a, b, 0.3)
    other = next(r for r in ws.rooms if "P" in r.nodes)
    other.eaves, other.roof = 5.0, "pitched"
    ws.add_opening(next(w.id for w in ws.walls if {w.a, w.b} == {"P", "Q"}), 5.0, "gate", width=3.0, height=3.0)
    return ws, ws.rooms[0].id, other.id


# ------------------------------------------------------------------------------------------------------- as before

def _digest(parts, ws):
    h = hashlib.sha256()
    res = WL.materials_of(parts, ws)
    for name in sorted(parts):
        p = parts[name]
        h.update(repr((name, p.V, p.UV, p.N, p.K, p.M)).encode())
    for k in sorted(res):
        r = res[k]
        h.update(repr((k, r.key, r.recipe, r.colour, r.age)).encode())
    return h.hexdigest()


def test_a_workshop_without_the_new_looks_gets_no_new_part_and_no_new_key():
    for ws in (W.example(), hall("flat"), hall("sawtooth")):
        parts = W.parts(ws, "full")
        assert not any(n.startswith(("rails ", "solar ")) for n in parts)
        for r in WL.materials_of(parts, ws).values():
            assert r.age == "" and not r.key.endswith("/frame")
            assert r.look.id in OLD or r.look.id in ("yard_concrete",), r.look.id


#: the looks a workshop saved before this task can show
OLD = {"sandwich", "trapezoid", "corrugated", "brick", "concrete_panel", "block", "timber", "liner", "roof_sandwich",
       "bitumen", "fibre_cement", "concrete", "epoxy", "epoxy_green", "door_steel", "roller_slats", "sectional_panels",
       "glass_clear", "glass_opal", "marking_yellow", "marking_white", "flashing", "concrete_plinth", "roof_liner",
       "deck_liner", "rooflight", "slab", "frame", "hardware", "column", "column_base", "lamp_body", "lamp_glow", "gutter",
       "steel", "handrail", "tread", "deck"}


def test_the_first_looks_kept_their_ids_numbers_and_keys():
    """The keys name the materials saved in a project: these are 0621's."""
    assert OLD <= set(WL.LOOK) | set(WL.FIXED)
    want = {("wall_out", ""): "sandwich:e7ebda", ("roof_out", ""): "trapezoid:293133/roof", ("wall_in", ""): "liner",
            ("wall_out", "brick red"): "brick:703626", ("reveal", ""): "flashing:e7ebda", ("steel", ""): "steel"}
    for (kind, choice), start in want.items():
        key = WL.resolve(kind, choice).key
        c = "".join(f"{round(x * 255):02x}" for x in WL.resolve(kind, choice).colour)
        assert key.split(":")[0] == start.split(":")[0] and c in key, (kind, choice, key)
        assert key.endswith("/roof") == start.endswith("/roof")


# ------------------------------------------------------------------------------------------------------ the new looks

NEW = {"wall": ("cassette", "cassette_mix", "perforated", "standing_seam", "larch", "plaster", "brick_painted", "cast_concrete"),
       "lining": ("steel_rails", "half_paint", "brick_white", "larch", "plaster", "cast_concrete"),
       "roof": ("standing_seam", "roof_tiles", "roof_green", "roof_solar"),
       "floor": ("concrete_worn", "concrete_stained", "concrete_patched", "floor_tiles", "wood_blocks"),
       "leaf": ("door_timber",)}


@pytest.mark.parametrize("field", NEW)
def test_the_new_looks_are_in_the_lists_after_the_standard(field):
    ids = [c[0] for c in WL.choices(field)]
    assert set(NEW[field]) <= set(ids) and ids[0] not in NEW[field]


def test_what_follows_a_new_wall_or_roof():
    r = WL.resolve
    for look in ("cassette", "perforated", "standing_seam"):          # folded sheet in the wall's colour
        assert r("reveal", f"{look} RAL 5010").look.id == "flashing" and r("reveal", f"{look} RAL 5010").colour == rgb("RAL 5010")
        assert r("plinth", look).look.id == "concrete_plinth"
        assert r("trim", f"{look} RAL 5010", field_name="wall").colour == rgb("RAL 5010")
    for look in ("brick_painted", "cast_concrete"):
        assert r("plinth", look).look.id == look and r("reveal", look).look.id == look
    assert r("dado", "steel_rails").look.id == "concrete_plinth" and r("dado", "half_paint").look.id == "half_paint"
    assert r("roof_in", "roof_tiles").look.id == "roof_boards" and r("roof_in", "roof_green").look.id == "deck_liner"
    assert r("roof_out", "standing_seam").recipe == "roof_standing_seam"
    assert r("wall_out", "standing_seam").recipe == "standing_seam"


def test_the_roof_under_solar_panels_is_the_standard_roof():
    assert WL.resolve("roof_out", "roof_solar", roof="flat").key == WL.resolve("roof_out", "", roof="flat").key
    assert WL.resolve("roof_out", "roof_solar").key == WL.resolve("roof_out", "").key
    ws = hall()
    ws.rooms[0].roof_material = "roof_solar"
    ctx = WL.Context(ws)
    assert ctx.face("solar r1", "roof_out", "roof_solar").recipe == "solar"
    assert ctx.face("solar r1", "hardware", "").look.id == "hardware"


# ------------------------------------------------------------------------------------------------ rails, solar panels

def _outwards(part, per):
    import numpy as np
    faces = list(part.faces())
    assert len(faces) % per == 0
    for i in range(0, len(faces), per):
        box = [np.array(f[0]) for f in faces[i:i + per]]
        mid = np.concatenate(box).mean(axis=0)
        for v in box:
            n = np.cross(v[1] - v[0], v[2] - v[0])
            assert np.dot(n, v.mean(axis=0) - mid) > 0


@pytest.mark.parametrize("turned", (False, True))
@pytest.mark.parametrize("roof", ROOFS)
def test_rails_lie_on_the_wall_under_the_roof_and_clear_of_the_doors(roof, turned):
    ws = hall(roof, level=1.5, turned=turned)
    for w in ws.walls:
        w.lining = "steel_rails"
    parts = W.parts(ws, "full")
    rails = {n: p for n, p in parts.items() if n.startswith("rails ")}
    assert set(rails) == {f"rails {w.id}" for w in ws.walls}
    rid = ws.rooms[0].id
    T = W._Topo(ws)
    fr = T.shape_of[rid].frame
    xs, ys = [p[0] for p in ws.nodes.values()], [p[1] for p in ws.nodes.values()]
    half = ws.walls[0].thickness / 2
    for p in rails.values():
        _outwards(p, 5)
        assert set(p.K) == {"steel"} and p.tris() < 200
        for x, y, z in p.V:
            assert min(xs) + half - 1e-6 <= x <= max(xs) - half + 1e-6 and min(ys) + half - 1e-6 <= y <= max(ys) - half + 1e-6
            assert 1.5 < z < 1.5 + fr.under_at(x, y)
    # the roller door 4 … 8 m along the first wall, 4.5 m high: no rail across it
    o = W.opening_spec(ws, ws.openings[0].id)
    along = lambda v: (v[0] - o["centre"][0]) * o["along"][0] + (v[1] - o["centre"][1]) * o["along"][1]      # noqa: E731
    first = rails["rails wAB"]
    for V, _uv, _k, _m in first.faces():
        if min(v[2] for v in V) < 1.5 + 4.5:
            a = [along(v) for v in V]
            assert max(a) < -2.0 or min(a) > 2.0
    # simple detail: none, and none without the look
    assert not any(n.startswith("rails ") for n in W.parts(ws, "simple"))


@pytest.mark.parametrize("roof", ROOFS)
def test_solar_panels_lie_on_the_roof_in_whole_modules(roof):
    ws = hall(roof, level=1.5)
    ws.rooms[0].roof_material = "roof_solar"
    ws.rooms[0].roof_lights = 1
    parts = W.parts(ws, "full")
    part = parts["solar r1"]
    _outwards(part, 6)
    assert 6 <= part.tris() <= 12 * F.MOST
    T = W._Topo(ws)
    fr = T.shape_of["r1"].frame
    sheet = [v for V, _u, k, _m in parts["roof r1"].faces() if k == "roof_out" for v in V]
    lo, hi = ([f(v[i] for v in sheet) for i in (0, 1)] for f in (min, max))
    lights = [V for V, _u, k, _m in parts["roof r1"].faces() if k == "roof_light"]
    for V, UV, kind, m in part.faces():
        if kind != "roof_out":
            continue
        assert m == "roof_solar"
        us, vs = [u for u, _v in UV], [v for _u, v in UV]
        assert (max(us) / F.MODULE[0]) == pytest.approx(round(max(us) / F.MODULE[0]), abs=1e-6) and min(us) == 0
        assert (max(vs) / F.MODULE[1]) == pytest.approx(round(max(vs) / F.MODULE[1]), abs=1e-6)
        for x, y, z in V:
            assert lo[0] < x < hi[0] and lo[1] < y < hi[1]                   # on the sheet, its overhang counted
            over = z - 1.5 - fr.under_at(x, y) - fr.th
            assert 0.0 < over < (0.6 if roof == "flat" else 0.25), over
        for L in lights:                                   # clear of every roof light, seen from above
            a, b = ([min(p[k] for p in V), max(p[k] for p in V)] for k in (0, 1))
            c, d = ([min(p[k] for p in L), max(p[k] for p in L)] for k in (0, 1))
            assert a[1] <= c[0] or a[0] >= c[1] or b[1] <= d[0] or b[0] >= d[1]


def test_a_roof_too_small_for_solar_panels_says_so():
    ws = W.rectangle(3.0, 2.0, eaves=2.5, roof="flat")
    ws.rooms[0].roof_material = "roof_solar"
    assert "solar r1" not in W.parts(ws, "full")
    p = [p for p in W.check(ws) if p.code == "solar_small"]
    assert len(p) == 1 and not p[0].stops


def test_a_moved_door_or_wall_names_the_rails():
    ws = hall()
    for w in ws.walls:
        w.lining = "steel_rails"
    ws.rooms[0].roof_material = "roof_solar"
    assert "rails wAB" in W.changes(ws, opening=ws.openings[0].id)
    assert {"rails wAB", "rails wCD", "solar r1"} <= W.changes(ws, room="r1")
    assert {"rails wAB", "solar r1"} <= W.changes(ws, node="A")
    # never too few: what changes() names, built, equals a whole build
    before = W.parts(ws, "full")
    ws.openings[0].at = 9.0
    names = W.changes(ws, opening=ws.openings[0].id)
    after = W.parts(ws, "full")
    for n in after:
        if n not in names:
            assert after[n].V == before[n].V, n


# --------------------------------------------------------------------------------------------------------- the sets

@pytest.mark.parametrize("sid", SETS)
def test_every_mix_of_a_set_reads_and_differs(sid):
    n = WS.count(sid)
    assert n >= 20
    seen = set()
    for i in range(n):
        v = WS.variant(sid, i)
        seen.add(json.dumps(v, sort_keys=True))
        for key, kind in (("wall", "wall_out"), ("front", "wall_out"), ("lining", "wall_in"), ("roof", "roof_out"),
                          ("roof_flat", "roof_out"), ("floor", "floor")):
            if v[key]:
                assert not WL.resolve(kind, v[key]).note, (key, v[key])
        for key in ("steel", "column", "frame", "lamp_body", "door"):
            assert WL.colour_of(v[key], WL.LOOK["trapezoid"]) is not None, (key, v[key])
        assert v["hinged"] in WL.LOOK and v["age"] in WL.AGE and v["lamps"] in ("highbay", "line")
        assert v["ceiling"] in ("",) + WL.CEILINGS
        assert v["roof_flat"].split()[0] != "roof_tiles"                    # no tiles on a flat roof
    assert len(seen) == n


def test_a_number_gives_the_same_hall_every_time():
    """Pinned: these are the halls of projects that exist. Another table or another step = other halls for old numbers."""
    text = json.dumps([[s, i, WS.variant(s, i)] for s in SETS for i in range(60)], sort_keys=True)
    again = subprocess.run([sys.executable, "-c", (
        "import json,sys; sys.path.insert(0, sys.argv[1]);"
        "from fresing_render.core import workshop_sets as WS;"
        "print(json.dumps([[s.id, i, WS.variant(s.id, i)] for s in WS.SETS for i in range(60)], sort_keys=True))"),
        str(__import__("pathlib").Path(__file__).parents[1])], capture_output=True, text=True, check=True,
        env={"PYTHONHASHSEED": "7", "PATH": ""}).stdout.strip()
    assert again == text
    assert WS.variant("farm", 0) == {**WS.SET["farm"].base, "front": "", "age": "used"}
    assert WS.variant("farm", WS.count("farm") + 5) == WS.variant("farm", 5)
    assert WS.variant("farm", -1) == WS.variant("farm", WS.count("farm") - 1)


@pytest.mark.parametrize("sid", SETS)
def test_ten_halls_of_one_set_look_different(sid):
    seen = {(v["wall"], v["front"], v["door"], v["age"]) for v in (WS.variant(sid, i) for i in range(10))}
    assert len(seen) == 10
    pairs = [(WS.variant(sid, i)["wall"], WS.variant(sid, i)["door"], WS.variant(sid, i)["front"]) for i in range(11)]
    assert all(a != b for a, b in zip(pairs, pairs[1:]))                   # Shuffle always shows something new
    s = WS.SET[sid]
    fronts = [WS.variant(sid, i)["front"].split(" ")[0] for i in range(6)]
    assert len(set(fronts)) == len({f.split(" ")[0] for f in s.fronts})    # every kind of front within six clicks
    assert all(WS.variant(sid, i)["wall"] != WS.variant(sid, i + 1)["wall"] for i in range(10)) or sid == "concrete70"


@pytest.mark.parametrize("roof", ROOFS)
@pytest.mark.parametrize("sid", SETS)
def test_one_click_sets_everything_together(sid, roof):
    ws = hall(roof)
    shape = {k: v for k, v in W.to_data(ws).items() if k in ("nodes", "columns")}
    v = WS.apply(ws, sid, 0)
    r = ws.rooms[0]
    assert ws.weather == v["age"] and "age" not in r.more["looks"]
    assert r.lamps == v["lamps"] and r.floor == v["floor"]
    assert r.roof_material == (v["roof_flat"] if roof == "flat" else v["roof"])
    assert r.roof == roof and {k: x for k, x in W.to_data(ws).items() if k in shape} == shape       # no shape changed
    assert ws.wall("wAB").material == (v["front"] or v["wall"]) and ws.wall("wCD").material == v["wall"]
    parts = W.parts(ws, "full")
    res = WL.materials_of(parts, ws)
    assert not [x.note for x in res.values() if x.note]
    kinds = {}
    for (name, kind, _m), x in res.items():
        kinds.setdefault(kind, set()).add(x.colour)
    for kind in ("frame", "lamp_body"):
        assert kinds[kind] == {WL.colour_of(v[kind], WL.FIXED[kind])}, kind
    assert W.check(ws) == [p for p in W.check(ws) if not p.stops]
    # saved, read back: the same hall
    back = W.from_data(json.loads(json.dumps(W.to_data(ws))))
    assert W.to_data(back) == W.to_data(ws)
    assert _digest(W.parts(back, "full"), back) == _digest(parts, ws)
    assert WS.read(back, "r1") == (sid, 0) and not WS.changed(back)


def test_the_steel_and_the_columns_take_the_sets_colour():
    ws = hall()
    r = ws.rooms[0]
    r.steel, r.columns = "rafters", "walls"
    ws.columns.append(W.Column("c1", 15.0, 9.0))
    WS.apply(ws, "shipyard")
    ctx = WL.Context(ws)
    red = rgb("RAL 3009")
    for part, kind in (("steel r1", "steel"), ("columns r1", "column"), ("columns", "column"), ("rails wAB", "steel")):
        assert ctx.face(part, kind, "").colour == red, part
    assert ctx.face("roof r1", "roof_in", "").look.id == "deck_liner"
    assert ctx.face("mezzanine m1", "handrail", "").colour == rgb("RAL 1023")            # safety yellow stays
    assert ctx.face("steel r1", "steel", "glulam").look.id == "glulam"                  # a timber structure stays timber


def test_the_front_is_the_wall_with_the_big_door():
    ws = hall()
    assert WS.front_walls(ws) == ["wAB"]
    ws.openings.clear()
    assert WS.front_walls(ws) in (["wAB"], ["wCD"])                         # none: a long one, always the same
    assert WS.front_walls(ws) == WS.front_walls(W.from_data(W.to_data(ws)))
    ws.add_opening("wBC", 9.0, "gate", width=4.0, height=4.0)
    assert WS.front_walls(ws) == ["wBC"]
    v = WS.apply(ws, "logistics", 0)
    assert ws.wall("wBC").material == v["front"] != v["wall"] == ws.wall("wAB").material


def test_one_building_of_an_estate_keeps_to_itself():
    ws, one, two = estate()
    before = W.to_data(ws)
    WS.apply(ws, "brickworks", 3, rooms=[two])                              # number 3: an old one
    assert ws.weather == "used" and ws.room(two).more["looks"]["age"] == "old"
    now = W.to_data(ws)
    assert [r for r in now["rooms"] if r["id"] == one] == [r for r in before["rooms"] if r["id"] == one]
    ids = {w.id for w in ws.walls if {w.a, w.b} <= set("PQRS")}
    assert {w.id for w in ws.walls if w.material} == ids
    ctx = WL.Context(ws)
    w2 = sorted(ids)[0]
    assert ctx.face(f"wall {w2}", "wall_out", ws.wall(w2).material).age == "old"
    assert ctx.face("wall wAB", "wall_out", "").age == ""
    gate = next(o.id for o in ws.openings if o.kind == "gate")
    assert ctx.face(f"opening {gate} frame", "frame", "").colour != WL.resolve("frame").colour
    assert ctx.face(f"opening {ws.openings[0].id} frame", "frame", "").key == "frame:" + WL.resolve("frame").key.split(":")[1]
    assert ctx.face("columns", "column", "").key == WL.resolve("column").key  # not of one building: the standard
    # the whole workshop again: one weather for all
    WS.apply(ws, "timber", 0)
    assert not WL.own_ages(ws) and ws.weather == "used"


def test_an_office_box_inside_a_hall_keeps_its_own_looks():
    ws = hall()
    for k, p in {"P": (20, 6), "Q": (26, 6), "R": (26, 11), "S": (20, 11)}.items():
        ws.add_node(*p, nid=k)
    for a, b in ("PQ", "QR", "RS", "SP"):
        ws.add_wall(a, b, 0.1)
    office = next(r for r in ws.rooms if "P" in r.nodes)
    office.floor, office.eaves = "epoxy", 2.8
    WS.apply(ws, "farm")
    assert office.floor == "epoxy" and "looks" not in office.more
    assert all(not w.material and not w.lining for w in ws.walls if w.a in "PQRS" and w.b in "PQRS")


def test_shuffle_takes_the_next_number_and_a_change_by_hand_shows():
    ws = hall()
    with pytest.raises(W.WorkshopError, match="Pick a set of looks first"):
        WS.shuffle(ws)
    WS.apply(ws, "farm")
    assert WS.shuffle(ws) == 1 and WS.read(ws, "r1") == ("farm", 1)
    other = hall()
    WS.apply(other, "farm", 1)
    assert W.to_data(other) == W.to_data(ws)                               # the number alone says it
    assert not WS.changed(ws)
    ws.rooms[0].floor = "epoxy"
    assert WS.changed(ws)
    with pytest.raises(W.WorkshopError, match="no set of looks called"):
        WS.apply(ws, "castle")
    WS.forget(ws)
    assert WS.read(ws, "r1") is None and WL.Context(ws).face("columns r1", "column", "").key == WL.resolve("column").key


@pytest.mark.parametrize("junk", [None, 7, "x", [1], {"steel": 5, "age": "ancient", "ceiling": "sky", "set": 3},
                                  {"steel": "RAL 99999", "frame": "", "number": "a", "set": "farm"}])
def test_a_damaged_entry_never_stops_the_building(junk):
    ws = hall()
    ws.rooms[0].steel = "rafters"

    def keys():            # the corner flashings of a set's hall follow its walls: nothing to do with the damage
        got = WL.materials_of(W.parts(ws, "full"), ws)
        return {k: r.key for k, r in got.items() if not k[0].startswith("flashings")}
    good = keys()
    ws.rooms[0].more["looks"] = junk
    assert keys() == good
    assert WS.read(ws, "r1") in (None, ("farm", 0))
