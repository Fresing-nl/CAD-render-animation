"""Task 0755 – independent tester: try to BREAK the building generator prototype and the checks meant to catch broken
buildings (tasks/0755/proto, read only). A test that exposes a real fault FAILS and carries a one-line comment saying
what is wrong; a test that passes shows the prototype held. Written without the author's tests; run with
``~/venv/bin/python -m pytest -q tasks/0755/tests/test_break.py`` (well under a minute).
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys

import pytest

PROTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "proto"))
sys.path.insert(0, PROTO)

import checks  # noqa: E402
import gen  # noqa: E402
import geom as G  # noqa: E402
import inside  # noqa: E402
import kinds as K  # noqa: E402
import mesh  # noqa: E402

PRODUCT = {"name": "x", "w": 0.42, "d": 0.42, "h": 1.05, "rooms": ["living", "main_bedroom"], "keep": 0.8,
           "side": 0.3}


# ------------------------------------------------------------------------------------------------ helpers (mine)

def _ov(a, b, e=1e-6):
    return a[0] < b[2] - e and b[0] < a[2] - e and a[1] < b[3] - e and b[1] < a[3] - e


def _within(a, b, e=1e-6):
    return a[0] >= b[0] - e and a[1] >= b[1] - e and a[2] <= b[2] + e and a[3] <= b[3] + e


def _faces(part):
    k = 0
    for i, n in enumerate(part.N):
        yield i, part.V[k:k + n], part.K[i]
        k += n


def _newell(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % len(pts)]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return nx / 2, ny / 2, nz / 2


def _unit(v):
    L = math.sqrt(sum(c * c for c in v))
    return tuple(c / L for c in v) if L else (0.0, 0.0, 0.0)


def _good(kind, region, n=40, **kw):
    """Seeds whose building passes the checks (the generator's 'OK' output)."""
    out = []
    for s in range(200):
        d = gen.generate(kind, s, region, **kw)
        if not checks.check(d):
            out.append(d)
            if len(out) >= n:
                break
    return out


def _ok_plans(kinds=("detached", "semi", "row"), regions=("nl", "uk"), seeds=range(12), **kw):
    """(d, plan) pairs where the building's checks AND the inside's own problems are empty."""
    for region in regions:
        for kind in kinds:
            for s in seeds:
                d = gen.generate(kind, s, region, **kw)
                if checks.check(d):
                    continue
                o = inside.plan(d, PRODUCT)
                if not o["problems"]:
                    yield d, o


# ============================================================================== 1. rooms without a door / reach


def test_every_room_has_a_door_by_the_plans_own_graph():
    # the plan's door graph: every room but cupboards reachable from its floor's hall / landing
    bad = []
    for d, o in _ok_plans():
        ids = {r.id: r for r in o["rooms"]}
        for f in {r.floor for r in o["rooms"]}:
            spine = next(r for r in o["rooms"] if r.floor == f and r.kind in ("hall", "landing"))
            seen, todo = {spine.id}, [spine.id]
            while todo:
                for *_xy, _a, other in ids[todo.pop()].doors:
                    if other not in seen:
                        seen.add(other)
                        todo.append(other)
            bad += [(d["name"], r.id) for r in o["rooms"] if r.floor == f and r.kind != "cupboard"
                    and r.id not in seen]
    assert not bad


def test_every_door_sits_on_the_wall_both_rooms_share():
    bad = []
    for d, o in _ok_plans():
        ids = {r.id: r for r in o["rooms"]}
        for r in o["rooms"]:
            for dx, dy, ax, other in r.doors:
                seg = inside._touch(r.rect, ids[other].rect)
                if seg is None:
                    bad.append((d["name"], r.id, other, "no shared wall"))
                    continue
                (sx, sy), (ex, ey) = seg
                lo, hi = (sy, ey) if ax == "y" else (sx, ex)
                c = dy if ax == "y" else dx
                if c - inside.DOOR_W / 2 < lo - 1e-6 or c + inside.DOOR_W / 2 > hi + 1e-6:
                    bad.append((d["name"], r.id, other, "door sticks past the wall"))
    assert not bad


def test_ground_floor_rooms_behind_the_stair_foot_can_be_reached():
    # FAULT: the hall is 1.10 m and the stair 0.90 m wide in it, so 0.10 m is left each side: every hall door past the
    # stair's foot (the living room's, always) cannot be reached on foot, yet check_inside passes (door graph only).
    bad = []
    for d, o in _ok_plans(fixed={"storeys": 2}):
        st = o["stair"]
        hall = next(r for r in o["rooms"] if r.id == "hall")
        beside = max(st["x0"] - hall.rect[0], hall.rect[2] - st["x1"])
        for dx, dy, ax, other in hall.doors:
            past_foot = (dy if ax == "y" else dy) > st["y0"] + 1e-6
            if past_foot and beside < 0.4:
                bad.append((d["name"], other, round(dy, 2), round(beside, 2)))
    assert not bad, f"{len(bad)} hall doors behind the stair, e.g. {bad[:3]}"


def test_a_wc_is_never_the_way_into_another_room():
    # FAULT: the toilet gets a door to the hall AND to the kitchen, and the kitchen's only door is the toilet's –
    # one walks through the WC to cook (e.g. generate("detached", 1, "nl")); no check looks at it.
    bad = []
    for d, o in _ok_plans():
        for r in o["rooms"]:
            if r.kind in ("toilet", "bathroom") and len({x[3] for x in r.doors}) > 1:
                bad.append((d["name"], r.id, [x[3] for x in r.doors]))
    assert not bad, f"{len(bad)} wet rooms used as a passage, e.g. {bad[:2]}"


# ============================================================================== 2. stairs


def test_stair_check_finds_a_stair_moved_into_a_wall():
    # hand-move the planned stair outside the hall: check_inside must say so (it does)
    d = gen.generate("detached", 0, "nl", fixed={"storeys": 2})
    o = inside.plan(d, None)
    o["stair"] = dict(o["stair"], x0=o["inner"][0] - 0.5, x1=o["inner"][0] + 0.4)
    assert any("not in the hall" in p for p in inside.check_inside(d, o))


def test_stair_check_finds_a_stair_without_a_landing():
    d = gen.generate("detached", 0, "nl", fixed={"storeys": 2})
    o = inside.plan(d, None)
    o["rooms"] = [r for r in o["rooms"] if r.kind != "landing"]
    assert any("no landing" in p for p in inside.check_inside(d, o))


def test_stair_check_finds_a_too_steep_step():
    d = gen.generate("detached", 0, "nl", fixed={"storeys": 2})
    o = inside.plan(d, None)
    o["stair"] = dict(o["stair"], rise=0.25)
    assert any("steeper" in p for p in inside.check_inside(d, o))


def test_the_second_flight_starts_where_the_first_floor_can_reach_it():
    # FAULT: with 3+ storeys every flight is drawn in the same place; the flight to floor 2 starts (its 0.9 m foot zone)
    # in "void1", a cupboard whose only door is a bedroom's – up to the second floor through a bedroom and a cupboard.
    # check_inside only asks for a landing at each head. Input: generate("row", 0, "nl", fixed={"storeys": 3}).
    bad = []
    for d, o in _ok_plans(kinds=("row", "detached"), regions=("nl",), seeds=range(6), fixed={"storeys": 3}):
        st = o["stair"]
        foot = ((st["x0"] + st["x1"]) / 2, st["y0"] - 0.45)
        rm = next((r for r in o["rooms"] if r.floor == 1 and r.rect[0] <= foot[0] <= r.rect[2]
                   and r.rect[1] <= foot[1] <= r.rect[3]), None)
        if rm is None or rm.kind != "landing":
            bad.append((d["name"], rm.id if rm else None, rm.doors if rm else None))
    assert not bad, f"{len(bad)} houses: the 2nd flight's foot is in {bad[:2]}"


# ============================================================================== 3. windows against a neighbour


A = [(0, 0), (6, 0), (6, 10), (0, 10)]
ROAD = [[(-10, -5), (30, -5)]]


def test_from_map_wall_fully_against_a_neighbour_gets_no_windows():
    B = [(6, 0), (12, 0), (12, 10), (6, 10)]
    for tags in ({}, {"building": "house"}, {"building": "terrace"}):
        d = gen.from_map(A, tags, neighbours=[B], roads=ROAD)
        assert d["edges"][1]["role"] == "party"
        assert not checks.check(d, neighbours=[B])


def test_from_map_wall_partly_against_a_neighbour_gets_no_windows_there():
    # FAULT: a neighbour along 40 % of a wall is no party wall (needs ≥ 50 %) and the check probes only the wall's
    # middle, so windows in the shared 4 m pass: from_map(A, {"building": "house"}, neighbours=[B3]) → [] from check.
    B3 = [(6, 0), (12, 0), (12, 4), (6, 4)]
    d = gen.from_map(A, {"building": "house"}, neighbours=[B3], roads=ROAD)
    i = 1
    L = G.length((tuple(d["outline"][1]), tuple(d["outline"][2])))
    wo = gen.world_outline(d)
    a, b = wo[i], wo[(i + 1) % 4]
    blocked = []
    for st in range(d["storeys"]):
        for ch, u0, u1, z0, z1 in mesh._openings(d, i, L, st):
            um = (u0 + u1) / 2
            p = (a[0] + (b[0] - a[0]) * um / L + 0.3, a[1] + (b[1] - a[1]) * um / L)
            if G.inside(p, B3):
                blocked.append((st, ch, round(um, 2)))
    assert not blocked or checks.check(d, neighbours=[B3]), f"windows into the neighbour, not caught: {blocked}"


def test_check_flags_a_neighbour_closer_than_one_metre():
    # FAULT (minor): checks.py says "windows facing a neighbour closer than 1 m" but probes 0.5 m out – a wall 0.7 m
    # from a neighbour's wall keeps its windows and passes.
    B = [(6.7, 0), (12, 0), (12, 10), (6.7, 10)]
    d = gen.from_map(A, {"building": "house"}, neighbours=[B], roads=ROAD)
    has_windows = any(set(ln) & set("WDSB") for ln in d["edges"][1]["lines"])
    assert not has_windows or checks.check(d, neighbours=[B])


def _street_problems(road, side, seed, mix=None):
    bs = gen.street(road, side, "nl", mix, seed)
    wo = [gen.world_outline(b) for b in bs]
    probs = []
    for i, b in enumerate(bs):
        probs += checks.check(b, neighbours=[w for j, w in enumerate(wo) if j != i])
    return bs, wo, probs


def test_street_left_side_has_no_windows_into_neighbours():
    bs, wo, probs = _street_problems([(0, 0), (200, 0)], 1, 1)
    assert not [p for p in probs if "neighbour" in p]


def test_street_right_side_has_no_windows_into_neighbours():
    # FAULT: on side −1 the plot is turned 180°, but party walls are still given as edge 3 for k > 0 and edge 1 for
    # k < count − 1 – the wrong ends: a group's end houses get windows in the wall against the next house (and a blank
    # wall to the open air). street([(0,0),(200,0)], -1, "nl", None, 1) – caught only when neighbours are passed.
    bs, wo, probs = _street_problems([(0, 0), (200, 0)], -1, 1)
    assert not [p for p in probs if "neighbour" in p], [p for p in probs if "neighbour" in p]


def test_street_round_a_corner_buildings_do_not_overlap():
    # FAULT: plots are laid out along the road's length only; at a corner (road [(0,0),(100,0),(100,100)], side 1,
    # seed 2) buildings stand inside each other and one on the road – no check compares buildings at all.
    road = [(0, 0), (100, 0), (100, 100)]
    bs, wo, probs = _street_problems(road, 1, 2)
    hits = []
    for i in range(len(wo)):
        x0, y0, x1, y1 = G.bbox(wo[i])
        for j in range(i + 1, len(wo)):
            if any(G.inside(p, wo[i]) and G.inside(p, wo[j])
                   for p in ((x0 + (x1 - x0) * a / 12, y0 + (y1 - y0) * c / 12) for a in range(1, 12)
                             for c in range(1, 12))):
                hits.append((i, j))
    assert not hits, f"overlapping buildings {hits}, checks said {len(probs)} problems"


# ============================================================================== 4. too narrow


def test_two_metre_wide_house_is_refused():
    d = gen.generate("detached", 1, "nl", fixed={"width": 2.0})
    assert any("wide at its narrowest" in p for p in checks.check(d))


def test_three_metre_wide_house_at_45_degrees_is_refused():
    # FAULT: for a non-right-angled outline the 'narrowest' is min(bbox, 4·area/perimeter) – a 3 m strip turned 45°
    # reads 5.58 m and passes a detached's 5.5 m: generate("detached", 1, outline=rotate(3 x 40 m, 45°)).
    R = G.rotate([(0, 0), (40, 0), (40, 3), (0, 3)], math.radians(45))
    d = gen.generate("detached", 1, "nl", outline=R)
    assert any("wide at its narrowest" in p for p in checks.check(d))


def test_a_small_jog_is_not_reported_as_a_narrow_building():
    # FAULT (false alarm): a 10 x 10 m house with a 0.4 m step in its back wall is reported "0.40 m wide at its
    # narrowest" – narrowest() takes the smallest rectangle of the cut, not the thinnest wing.
    J = [(0, 0), (10, 0), (10, 10), (5, 10), (5, 10.4), (0, 10.4)]
    d = gen.generate("detached", 1, "nl", outline=J)
    assert not [p for p in checks.check(d) if "narrowest" in p]


def test_a_small_inner_yard_does_not_make_the_building_narrow():
    # FAULT (false alarm): a 1 x 1 m light well in a 30 x 30 m block gives "1.00 m wide at its narrowest"
    d = gen.generate("flats", 1, "nl", outline=[(0, 0), (30, 0), (30, 30), (0, 30)],
                     holes=[[(10, 10), (11, 10), (11, 11), (10, 11)]])
    assert not [p for p in checks.check(d) if "narrowest" in p]


# ============================================================================== 5. odd outlines


@pytest.mark.parametrize("name,outline,holes", [
    ("yard", [(0, 0), (30, 0), (30, 30), (0, 30)], [[(10, 10), (20, 10), (20, 20), (10, 20)]]),
    ("L", [(0, 0), (12, 0), (12, 6), (6, 6), (6, 12), (0, 12)], []),
    ("T", [(0, 0), (18, 0), (18, 6), (12, 6), (12, 12), (6, 12), (6, 6), (0, 6)], []),
    ("U", [(0, 0), (18, 0), (18, 14), (12, 14), (12, 6), (6, 6), (6, 14), (0, 14)], []),
    ("clockwise", [(0, 0), (0, 10), (10, 10), (10, 0)], []),
    ("duplicates", [(0, 0), (0, 0), (10, 0), (10, 0), (10, 10), (0, 10), (0, 10)], []),
    ("long thin", [(0, 0), (60, 0), (60, 6), (0, 6)], []),
])
def test_odd_outline_gives_a_valid_building(name, outline, holes):
    d = gen.generate("flats" if name == "yard" else "detached", 1, "nl", outline=outline, holes=holes)
    assert abs(G.area([tuple(p) for p in d["outline"]])) > 0 and G.area([tuple(p) for p in d["outline"]]) > 0
    for lv in mesh.LEVELS:
        assert mesh.triangles(mesh.build(d, lv)) > 0


@pytest.mark.parametrize("name,outline,word", [
    ("self-crossing", [(0, 0), (10, 10), (10, 0), (0, 10)], "crosses itself"),
    ("tiny", [(0, 0), (1, 0), (1, 1), (0, 1)], "too small"),
    ("two points", [(0, 0), (10, 0)], "fewer than 3"),
    ("all on a line", [(0, 0), (5, 0), (10, 0)], "too small"),
])
def test_broken_outline_is_refused(name, outline, word):
    d = gen.generate("detached", 1, "nl", outline=outline)
    assert any(word in p for p in checks.check(d))


def test_map_building_not_on_a_half_degree_is_drawn_square():
    # FAULT (severe): from_map turns the outline by its main angle rounded to 0.5° and never snaps the rest, so a plain
    # 9 x 7 m map rectangle at 17.2° keeps corners 0.03 m off: sliver roof parts and "0.01 m wide at its narrowest".
    # 98 of 100 rectangles at angles k·0.37° fail; real map outlines are almost never on a half degree.
    bad = []
    for ang in (0.3, 7.7, 17.2, 33.3, 61.1):
        P = G.rotate([(0, 0), (9, 0), (9, 7), (0, 7)], math.radians(ang))
        d = gen.from_map(P, {"building": "house"})
        if checks.check(d) or len(d["roof"]["parts"]) != 1:
            bad.append((ang, len(d["roof"]["parts"]), checks.check(d)[:1]))
    assert not bad, bad


def test_from_map_puts_the_building_back_where_the_map_had_it():
    for ang in (0, 17, 37, 135, 271):
        for off in ((0, 0), (155000.123, 463000.456)):
            P = [(x + off[0], y + off[1]) for x, y in
                 G.rotate([(0, 0), (9, 0), (9, 7), (5, 7), (5, 11), (0, 11)], math.radians(ang))]
            d = gen.from_map(P + [P[0]], {"building": "house"})      # OSM repeats the first node
            W = gen.world_outline(d)
            assert max(min(math.dist(p, q) for q in W) for p in P) < 0.01


# ============================================================================== 6. hand edits


def test_door_on_an_upper_storey_is_caught_and_kept_by_again():
    d = gen.generate("row", 5, "nl")
    e = gen.edit(d, "e0/s1/b0", "D")
    assert any("door to nowhere" in p for p in checks.check(e))   # (worker: the sentence was reworded)
    assert any("door to nowhere" in p for p in checks.check(gen.again(e)))


def test_window_in_a_party_wall_is_caught():
    d = gen.generate("row", 5, "nl", party=[1, 3])
    e = gen.edit(d, "e1/s0/b0", "W")
    assert any("shared with the neighbour" in p for p in checks.check(e))


def test_again_keeps_the_party_walls_so_a_party_window_is_still_caught():
    # FAULT: again() keeps front / party only for map or plot outlines; a generated building given party=[1, 3] loses
    # its party walls on Again, and the hand-made window in the party wall then passes the checks.
    d = gen.generate("row", 5, "nl", party=[1, 3])
    e = gen.edit(d, "e1/s0/b0", "W")
    a = gen.again(e)
    assert [x["role"] for x in a["edges"]][1] == "party" and checks.check(a)


def test_again_keeps_a_plot_party_window_flagged():
    b = gen.street([(0, 0), (200, 0)], 1, "nl", {"row": 1}, 1)[1]
    pi = next(i for i, x in enumerate(b["edges"]) if x["role"] == "party")
    e = gen.edit(b, f"e{pi}/s0/b0", "W")
    assert any("shared with the neighbour" in p for p in checks.check(gen.again(e)))


@pytest.mark.parametrize("value", [0, 50, -1])
def test_storeys_out_of_range_by_edit_is_caught(value):
    d = gen.generate("row", 5, "nl")
    # (worker, after the fix: the edit itself is refused with a sentence – BuildingError – or the check says so)
    try:
        e = gen.edit(d, "storeys", value)
    except gen.BuildingError as err:
        assert "storeys" in str(err)
        return
    assert any("out of range" in p for p in checks.check(e))


def test_zero_storeys_fixed_before_generating_gives_a_sentence_not_a_crash():
    # FAULT: generate(..., fixed={"storeys": 0}) raises IndexError (front's lines[0]) instead of a building with a
    # problem or a BuildingError in plain words.
    try:
        d = gen.generate("detached", 1, "nl", fixed={"storeys": 0})
    except gen.BuildingError:
        return
    assert checks.check(d)


@pytest.mark.parametrize("value", ["two", 2.5])
def test_a_bad_storey_value_by_hand_gives_a_sentence_not_a_crash(value):
    # FAULT (minor): edit(d, "storeys", "two" | 2.5) raises TypeError, not BuildingError; check() itself also raises
    # on a text value – it promises "never an exception".
    d = gen.generate("row", 5, "nl")
    try:
        e = gen.edit(d, "storeys", value)
    except gen.BuildingError:
        return
    assert checks.check(e)


@pytest.mark.parametrize("path,value,why", [
    ("plinth", 5.0, "the front door 5 m above the ground"),
    ("eaves", 0.0, "every window above the top of the walls"),
    ("eaves", 50.0, "walls 50 m high for 3 storeys"),
    ("win/sill", -1.0, "ground-floor windows below the ground"),
    ("wall", 5.0, "5 m thick walls in a 5–6 m wide house"),
])
def test_a_hand_edit_that_breaks_the_building_is_caught(path, value, why):
    # FAULT: none of these is checked – plinth / eaves / sill / wall thickness can be edited to anything (why: see id)
    d = gen.generate("row", 5, "nl")
    assert checks.check(gen.edit(d, path, value)), why


def test_a_roof_that_no_longer_covers_the_outline_is_caught():
    # FAULT: roof parts are never compared with the outline – a hand-moved corner (outline/2/0 + 3 m) leaves the hip
    # roof over the old rectangle (and a pitched roof over a non-right-angled outline); a part edited to 1 x 1 m too.
    d = gen.generate("detached", 1, "uk")
    e1 = gen.edit(d, "outline/2/0", d["outline"][2][0] + 3)
    e2 = gen.edit(d, "roof/parts/0/rect", [0, 0, 1, 1])
    assert checks.check(e1) and checks.check(e2)


def test_chimney_moved_outside_is_caught():
    d = gen.generate("detached", 2, "uk")
    assert any("Chimney" in p for p in checks.check(gen.edit(d, "extras/chimneys/0", [50, 50])))


def test_an_unknown_letter_is_refused():
    with pytest.raises(gen.BuildingError):
        gen.edit(gen.generate("row", 5, "nl"), "e0/s0/b0", "w")


# ============================================================================== 7. same seed, same dict


_DIGEST = r"""
import sys, json, hashlib
sys.path.insert(0, %r)
import gen, kinds as K
h = hashlib.sha256()
for region in K.REGIONS:
    for kind in K.KIND_IDS:
        for seed in (0, 1, 7, 12345, 2 ** 40):
            h.update(json.dumps(gen.generate(kind, seed, region), sort_keys=True).encode())
h.update(json.dumps(gen.street([(0, 0), (80, 0), (120, 40)], 1, "nl", None, 3), sort_keys=True).encode())
h.update(json.dumps(gen.from_map([(3, 4), (13, 5), (12, 15), (2, 14)], {"building": "house"},
                                 roads=[[(0, -10), (20, -10)]]), sort_keys=True).encode())
print(h.hexdigest())
""" % PROTO


def test_same_seed_same_dict_across_processes_and_hash_seeds():
    outs = set()
    for hs in ("0", "1", "4242"):
        env = dict(os.environ, PYTHONHASHSEED=hs)
        outs.add(subprocess.run([sys.executable, "-c", _DIGEST], env=env, capture_output=True, text=True,
                                check=True).stdout.strip())
    assert len(outs) == 1


def test_same_seed_same_dict_in_process_and_inputs_not_changed():
    fixed = {"storeys": 2}
    outline = [(0, 0), (10, 0), (10, 8), (0, 8)]
    a = gen.generate("detached", 3, "nl", outline=outline, fixed=fixed)
    b = gen.generate("detached", 3, "nl", outline=outline, fixed=fixed)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert fixed == {"storeys": 2} and outline == [(0, 0), (10, 0), (10, 8), (0, 8)]


# ============================================================================== 8. meshes


def _mesh_faults(part):
    out = []
    for i, pts, k in _faces(part):
        if len(pts) < 3:
            out.append((i, k, "<3"))
            continue
        if any(not math.isfinite(c) for q in pts for c in q):
            out.append((i, k, "nan"))
            continue
        n = _newell(pts)
        A = math.sqrt(sum(c * c for c in n))
        if A < 1e-6:
            out.append((i, k, "zero area"))
            continue
        u = tuple(c / A for c in n)
        d0 = sum(u[j] * pts[0][j] for j in range(3))
        if max(abs(sum(u[j] * q[j] for j in range(3)) - d0) for q in pts) > 1e-4:
            out.append((i, k, "not flat"))
    return out


def test_mesh_faces_have_3_corners_finite_area_and_are_flat():
    bad = []
    for region in K.REGIONS:
        for kind in K.KIND_IDS:
            for s in range(4):
                d = gen.generate(kind, s, region)
                for lv in mesh.LEVELS:
                    bad += [(kind, s, lv, f) for f in _mesh_faults(mesh.build(d, lv))]
    assert not bad, bad[:5]


def test_mesh_levels_grow_block_light_full():
    bad = []
    for region in K.REGIONS:
        for kind in K.KIND_IDS:
            for s in range(4):
                d = gen.generate(kind, s, region)
                t = [mesh.triangles(mesh.build(d, lv)) for lv in mesh.LEVELS]
                if not t[0] <= t[1] <= t[2]:
                    bad.append((kind, s, t))
    assert not bad


def test_roof_faces_point_up():
    # FAULT: the bay window's little roof (and its glass / wall box, and the porch) is made by obox() with uy = the
    # wall's OUTWARD normal – a left-handed frame, so every face of those boxes points inward: generate("detached", 0,
    # "uk") at level full has a roof_out face with its normal pointing down.
    bad = []
    for region in K.REGIONS:
        for kind in ("detached", "semi"):
            for s in range(6):
                d = gen.generate(kind, s, region)
                for i, pts, k in _faces(mesh.build(d, "full")):
                    if k == "roof_out" and _unit(_newell(pts))[2] < -1e-6:
                        bad.append((region, kind, s, i))
    assert not bad, f"{len(bad)} roof faces point down, e.g. {bad[:2]}"


def test_no_wall_face_lies_on_an_outer_wall_facing_into_the_house():
    # FAULT: the rear annex is a closed box whose face at the house's back wall lies ON that wall, facing into the house
    # (coplanar with the outer wall – flicker in a cut-away) e.g. generate("row", 0, "nl") level full.
    bad = []
    for s in range(10):
        d = gen.generate("row", s, "nl")
        o = [tuple(p) for p in d["outline"]]
        for i, pts, k in _faces(mesh.build(d, "full")):
            u = _unit(_newell(pts))
            if k not in ("wall_out", "plinth") or abs(u[2]) > 0.1:
                continue
            cx = sum(q[0] for q in pts) / len(pts)
            cy = sum(q[1] for q in pts) / len(pts)
            for e in G.edges(o):
                if gen._seg_dist((cx, cy), e[0], e[1])[0] < 1e-3:
                    nx, ny = G.outward(e)
                    if u[0] * nx + u[1] * ny < -0.5:
                        bad.append((s, i))
                    break
    assert not bad, f"{len(bad)} faces, e.g. {bad[:3]}"


def test_no_opening_pokes_above_the_eaves():
    # FAULT: a one-storey NL farm takes its eaves from eaves_low (2.4–3.2 m) but its windows / door from plinth +
    # storey height, so they reach past the top of the wall: generate("farm", 0, "nl") window top 2.59 m, eaves 2.57;
    # generate("farm", 1, "nl") door top 2.58, eaves 2.41 – and checks() pass.
    bad = []
    for region in K.REGIONS:
        for kind in K.KIND_IDS:
            for s in range(10):
                d = gen.generate(kind, s, region)
                if checks.check(d):
                    continue
                o = [tuple(p) for p in d["outline"]]
                for i, (a, b) in enumerate(G.edges(o)):
                    L = G.length((a, b))
                    for st in range(d["storeys"]):
                        for ch, u0, u1, z0, z1 in mesh._openings(d, i, L, st):
                            if z1 > d["eaves"] + 1e-6:
                                bad.append((region, kind, s, ch, round(z1, 2), d["eaves"]))
    assert not bad, f"{len(bad)} openings above the eaves, e.g. {bad[:2]}"


def test_no_opening_is_wider_than_its_wall_or_below_the_ground():
    bad = []
    for region in K.REGIONS:
        for kind in K.KIND_IDS:
            for s in range(6):
                d = gen.generate(kind, s, region)
                o = [tuple(p) for p in d["outline"]]
                for i, (a, b) in enumerate(G.edges(o)):
                    L = G.length((a, b))
                    for st in range(d["storeys"]):
                        for ch, u0, u1, z0, z1 in mesh._openings(d, i, L, st):
                            if u0 < -1e-6 or u1 > L + 1e-6 or z0 < -1e-6:
                                bad.append((kind, s, i, ch))
    assert not bad


def test_rear_annex_does_not_cover_the_back_windows():
    # FAULT: the rear extension is a solid box across the whole back wall, 2.9 m high – the ground-floor back windows
    # (and any back door) open into it: generate("row", 0, "nl") back wall 'WW' at 1.08–2.66 m, annex up to 3.08 m.
    bad = []
    for region in ("nl", "uk"):
        for s in range(20):
            d = gen.generate("row", s, region)
            if not d["extras"]["annex"] or checks.check(d):
                continue
            x0, y0, x1, y1 = d["extras"]["annex"][0]["rect"]
            hh = d["plinth"] + 2.9
            o = [tuple(p) for p in d["outline"]]
            for i, (a, b) in enumerate(G.edges(o)):
                if abs(a[1] - y0) < 1e-6 and abs(b[1] - y0) < 1e-6:
                    L = G.length((a, b))
                    if any(z0 < hh for *_x, z0, z1 in mesh._openings(d, i, L, 0)):
                        bad.append((region, s))
    assert not bad, f"{len(bad)} houses, e.g. {bad[:3]}"


def test_rear_annex_is_not_built_on_the_street_side():
    # FAULT: the annex always goes on the frame's back (y = max) – for a map house whose road is on that side (front =
    # edge 2) it stands in front of the front door, 2.5 m from the road's centre line. No check sees it.
    for salt in range(60):
        d = gen.from_map([(0, 0), (5.5, 0), (5.5, 10), (0, 10)], {"building": "terrace"},
                         roads=[[(-20, 16), (30, 16)]], salt=str(salt))
        if d["extras"]["annex"]:
            break
    else:
        pytest.skip("no annex drawn")
    fronts = [i for i, e in enumerate(d["edges"]) if e["role"] == "front"]
    y_annex = d["extras"]["annex"][0]["rect"][1]
    o = [tuple(p) for p in d["outline"]]
    front_y = [o[i][1] for i in fronts if abs(o[i][1] - o[(i + 1) % len(o)][1]) < 1e-6]
    assert y_annex not in front_y, f"annex at y={y_annex} on the front wall (front edges {fronts})"


def test_houses_of_one_terrace_share_their_roof():
    # FAULT: street() fixes storeys / roof type / walls per group but each house draws its own pitch, storey height,
    # plinth, overhang and even ridge direction – one terrace gets pitches 41–47°, eaves 5.91–6.16 m and one house with
    # its ridge across, and every gable's overhang reaches 0.3–0.45 m over the party wall into the next roof.
    bs = gen.street([(0, 0), (200, 0)], 1, "nl", {"row": 1}, 1)
    grp = [b for b in bs if b["generated"]["plot"]["group"] == 1]
    assert len({(b["roof"]["pitch"], b["eaves"], b["roof"]["parts"][0]["ridge"]) for b in grp}) == 1


# ============================================================================== 9. the inside


def test_furniture_never_overlaps_and_stays_in_its_room():
    bad = []
    for d, o in _ok_plans():
        for r in o["rooms"]:
            boxes = [it[1:5] for it in r.items]
            for k, b in enumerate(boxes):
                if not _within(b, r.rect):
                    bad.append((d["name"], r.id, r.items[k][0], "outside"))
                for j in range(k):
                    if _ov(b, boxes[j]):
                        bad.append((d["name"], r.id, r.items[k][0], r.items[j][0]))
    assert not bad


def test_no_furniture_in_a_door_swing():
    bad = []
    for d, o in _ok_plans():
        for r in o["rooms"]:
            for dx, dy, ax, _o in r.doors:
                if ax == "y":
                    s = 1 if (r.rect[0] + r.rect[2]) / 2 > dx else -1
                    z = (min(dx, dx + s * inside.DOOR_W), dy - inside.DOOR_W / 2, max(dx, dx + s * inside.DOOR_W),
                         dy + inside.DOOR_W / 2)
                else:
                    s = 1 if (r.rect[1] + r.rect[3]) / 2 > dy else -1
                    z = (dx - inside.DOOR_W / 2, min(dy, dy + s * inside.DOOR_W), dx + inside.DOOR_W / 2,
                         max(dy, dy + s * inside.DOOR_W))
                bad += [(d["name"], r.id, it[0]) for it in r.items if _ov(it[1:5], z)]
    assert not bad


def test_product_keep_zone_stays_free_and_in_the_room():
    bad = []
    prods = [PRODUCT, {"name": "tv", "w": 1.2, "d": 0.4, "h": 0.6, "rooms": ["bedroom", "study"], "keep": 2.5,
                       "side": 0.0}, {"name": "big", "w": 3.0, "d": 1.0, "h": 2.0, "rooms": ["kitchen", "living"],
                                      "keep": 1.5, "side": 0.5}]
    for region in ("nl", "uk"):
        for kind in ("detached", "semi"):
            for s in range(6):
                d = gen.generate(kind, s, region)
                for P in prods:
                    o = inside.plan(d, P)
                    pr = o["product"]
                    if pr is None:
                        assert o["problems"]
                        continue
                    rm = next(r for r in o["rooms"] if r.id == pr["room"])
                    if not _within(pr["box"], rm.rect) or not _within(pr["keep"], rm.rect):
                        bad.append((d["name"], P["name"], "outside its room"))
                    bad += [(d["name"], P["name"], it[0]) for it in rm.items if _ov(it[1:5], pr["keep"])]
    assert not bad


def test_rooms_do_not_overlap_and_stay_inside_the_building():
    bad = []
    for d, o in _ok_plans():
        o_ = [tuple(p) for p in d["outline"]]
        rooms = o["rooms"]
        for i, a in enumerate(rooms):
            x0, y0, x1, y1 = a.rect
            if x1 <= x0 or y1 <= y0 or not all(G.inside((px, py), o_) for px, py in
                                               ((x0 + .01, y0 + .01), (x1 - .01, y1 - .01))):
                bad.append((d["name"], a.id, "outside"))
            bad += [(d["name"], a.id, b.id) for b in rooms[i + 1:] if a.floor == b.floor and _ov(a.rect, b.rect)]
    assert not bad


def test_a_room_too_small_for_its_furniture_is_reported():
    # FAULT: a 0.9 x 1.8 m "kitchen" without its kitchen run passes check_inside (min side 0.8 m for all but bedrooms;
    # key furniture left out is only listed): generate("detached", 2, "nl", fixed={"width": 7, "depth": 7,
    # "storeys": 1}).
    key = {"main_bedroom": "double_bed", "bedroom": "single_bed", "toilet": "wc", "bathroom": "bath",
           "kitchen": "kitchen_units", "living": "sofa"}
    bad = []
    for W in (5.5, 7.0, 8.0):
        for D in (7.0, 9.0):
            for st in (1, 2):
                for s in range(3):
                    d = gen.generate("detached", s, "nl", fixed={"width": W, "depth": D, "storeys": st})
                    if checks.check(d):
                        continue
                    o = inside.plan(d, None)
                    if o["problems"]:
                        continue
                    bad += [(W, D, st, s, r.id, r.rect) for r in o["rooms"]
                            if key.get(r.kind) in r.left_out]
    assert not bad, bad[:2]


def test_inside_planner_refuses_buildings_that_are_not_one_home():
    # FAULT: plan() lays out ONE family house in any kind – a 32 m flats block gets a 27 m wide "bedroom" on each of 5
    # floors, an office a kitchen, a shop a kitchen behind its shop window – and reports no problem.
    out = []
    for kind in ("flats", "office", "shop"):
        d = gen.generate(kind, 3, "nl")
        o = inside.plan(d, None)
        if not o["problems"]:
            out.append(kind)
    assert not out


# ============================================================================== the generator vs. its own checks


def test_generator_output_passes_its_own_checks():
    # FAULT: from a seed alone, NL / UK offices fail their own checks on about half the seeds and schools on a quarter
    # (and some NL rows): the window width is drawn without regard to the bay, e.g. generate("office", 8, "nl") – a 2.4 m
    # window in a 2.13 m bay. (The mesh then shrinks it to bay − 0.4 m silently, so drawing and check disagree.)
    bad = []
    for region in K.REGIONS:
        for kind in K.KIND_IDS:
            for s in range(10):
                p = checks.check(gen.generate(kind, s, region))
                if p:
                    bad.append((region, kind, s, re.sub(r"[0-9.]+", "#", p[0])[:40]))
    assert not bad, f"{len(bad)} of {len(K.REGIONS) * len(K.KIND_IDS) * 10} fail, e.g. {bad[:3]}"
