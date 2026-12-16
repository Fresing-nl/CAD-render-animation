"""Task 0755 – independent tester, round 2: try to break the FIXES of round 1 (``test_break.py``), then anything new.
Same rules: a failing test = a real fault, with a one-line comment saying what is wrong. ~10 s.
"""

from __future__ import annotations

import copy
import math
import os
import random
import sys

import pytest

PROTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "proto"))
sys.path.insert(0, PROTO)

import checks  # noqa: E402
import gen  # noqa: E402
import geom as G  # noqa: E402
import inside  # noqa: E402
import mesh  # noqa: E402

PRODUCT = {"name": "x", "w": 0.42, "d": 0.42, "h": 1.05, "rooms": ["living", "main_bedroom"], "keep": 0.8,
           "side": 0.3}


def _ov(a, b, e=1e-6):
    return a[0] < b[2] - e and b[0] < a[2] - e and a[1] < b[3] - e and b[1] < a[3] - e


def _ok_plans(regions=("nl", "uk"), kinds=("detached", "semi", "row", "farm"), seeds=range(10)):
    for region in regions:
        for kind in kinds:
            for s in seeds:
                d = gen.generate(kind, s, region)
                if checks.check(d):
                    continue
                o = inside.plan(d, PRODUCT)
                if not o["problems"]:
                    yield d, o


def _street_overlaps(road, side, seed, mix=None):
    bs = gen.street(road, side, "nl", mix, seed)
    wo = [gen.world_outline(b) for b in bs]
    hits = []
    for i in range(len(wo)):
        x0, y0, x1, y1 = G.bbox(wo[i])
        pts = [p for p in ((x0 + (x1 - x0) * a / 14, y0 + (y1 - y0) * c / 14) for a in range(1, 14)
                           for c in range(1, 14)) if G.inside(p, wo[i])]
        hits += [(i, j) for j in range(i + 1, len(wo)) if any(G.inside(p, wo[j]) for p in pts)]
    return bs, hits


# ================================================================== the inside (fix: hall = stair + walkway, modes)


def test_the_front_door_opens_into_the_hall():
    # FAULT (high): when the first layout fails, plan() moves the hall to a side wall ("near" / "far") but the front
    # door stays where it is – generate("detached", 0, "nl"): door at x 6.61, hall 8.47–10.27, the door opens into the
    # kitchen; _walk_ok clamps the front door into the hall's raster, so no check sees it (83 of 237 good plans).
    bad = []
    for d, o in _ok_plans():
        hall = next(r for r in o["rooms"] if r.id == "hall")
        fx = hall.front[0]
        if not hall.rect[0] + inside.DOOR_W / 2 - 1e-6 <= fx <= hall.rect[2] - inside.DOOR_W / 2 + 1e-6:
            bad.append((d["name"], o["tried"], fx, hall.rect[:3:2]))
    assert not bad, f"{len(bad)} plans, e.g. {bad[:2]}"


def test_hall_walkway_reaches_every_hall_door_past_the_stair():
    bad = []
    for d, o in _ok_plans():
        st = o["stair"]
        if not st:
            continue
        hall = next(r for r in o["rooms"] if r.id == "hall")
        beside = max(st["x0"] - hall.rect[0], hall.rect[2] - st["x1"])
        if beside < 0.85:
            bad.append((d["name"], beside))
        for dx, dy, ax, other in hall.doors:     # a side-wall door must not open onto the flight
            if ax == "y" and st["y0"] - 0.05 < dy < st["y1"] + 0.05 and (abs(dx - st["x0"]) < 0.05 or
                                                                         abs(dx - st["x1"]) < 0.05):
                bad.append((d["name"], other, "door onto the flight"))
    assert not bad


def test_no_wet_room_or_cupboard_is_a_passage_and_doors_sit_on_shared_walls():
    bad = []
    for d, o in _ok_plans():
        ids = {r.id: r for r in o["rooms"]}
        for r in o["rooms"]:
            if r.kind in ("toilet", "bathroom", "cupboard") and len({x[3] for x in r.doors}) > 1:
                bad.append((d["name"], r.id, "passage"))
            for dx, dy, ax, other in r.doors:
                if inside._touch(r.rect, ids[other].rect) is None:
                    bad.append((d["name"], r.id, other, "no shared wall"))
    assert not bad


def test_furniture_and_product_stay_clear_after_the_fixes():
    bad = []
    for d, o in _ok_plans():
        for r in o["rooms"]:
            for k, it in enumerate(r.items):
                bad += [(d["name"], r.id, it[0], j[0]) for j in r.items[:k] if _ov(it[1:5], j[1:5])]
            pr = o["product"]
            if pr and pr["room"] == r.id:
                bad += [(d["name"], it[0], "keep") for it in r.items if _ov(it[1:5], pr["keep"])]
    assert not bad


@pytest.mark.parametrize("kind,storeys", [("flats", None), ("office", None), ("row", 3)])
def test_inside_refuses_what_it_cannot_plan(kind, storeys):
    d = gen.generate(kind, 3, "nl", fixed={"storeys": storeys} if storeys else None)
    assert inside.plan(d, PRODUCT)["problems"]


# ================================================================== narrowness (fix: grown pieces, hull width)


def test_a_thin_wing_under_one_metre_is_refused():
    # FAULT: narrowest() skips every cell under 1 m as "a jog" – an 8 x 8 m house with a 0.9 m wide, 12 m long wing
    # reads 8.0 m and passes: generate("detached", 1, outline=[(0,0),(8,0),(8,8),(4.45,8),(4.45,20),(3.55,20),
    # (3.55,8),(0,8)]).
    o = [(0, 0), (8, 0), (8, 8), (4.45, 8), (4.45, 20), (3.55, 20), (3.55, 8), (0, 8)]
    d = gen.generate("detached", 1, "nl", outline=o)
    assert any("narrowest" in p for p in checks.check(d))


def test_a_skewed_l_with_three_metre_arms_is_refused():
    # FAULT: for a non-right-angled outline narrowest = min(hull width, 4·area/perimeter); an L of 3 m arms turned 45°
    # reads 5.55 m (3.2 m arms at 30°: 6.06 m) and passes a detached's 5.5 m.
    o = G.rotate([(0, 0), (20, 0), (20, 3), (3, 3), (3, 20), (0, 20)], math.radians(45))
    d = gen.generate("detached", 1, "nl", outline=o)
    assert any("narrowest" in p for p in checks.check(d))


def test_map_rectangles_at_any_angle_are_square_now():
    for k in range(40):
        P = G.rotate([(0, 0), (9, 0), (9, 7), (0, 7)], math.radians(k * 2.17))
        d = gen.from_map(P, {"building": "house"})
        assert not checks.check(d) and len(d["roof"]["parts"]) == 1, k


# ================================================================== roof parts (fix: on and covering the outline)


def _pitched(outline):
    for s in range(40):
        d = gen.generate("detached", s, "nl", outline=outline)
        if d["roof"]["type"] != "flat" and not checks.check(d):
            return d
    pytest.skip("no pitched roof drawn")


def test_two_roof_parts_on_top_of_each_other_are_caught():
    # FAULT: the cover check adds the parts' areas, so part 1 edited onto part 0 of an L (6 x 12 + 4 x 6) sums to
    # 144 m² ≥ 84 m² – the 4 x 6 m wing has no roof and the checks pass.
    d = _pitched([(0, 0), (10, 0), (10, 6), (6, 6), (6, 12), (0, 12)])
    e = gen.edit(d, "roof/parts/1/rect", d["roof"]["parts"][0]["rect"])
    assert checks.check(e)


def test_a_roof_part_over_a_notch_is_caught():
    # FAULT: a part is tested only at its 4 corners and its centre – a roof over the whole 20 x 10 m box of a house with
    # a 4 x 4 m notch in its back wall (corners on the walls, centre inside) passes, roofing the notch.
    d = _pitched([(0, 0), (20, 0), (20, 10), (12, 10), (12, 6), (8, 6), (8, 10), (0, 10)])
    e = gen.edit(d, "roof/parts/0/rect", [0, 0, 20, 10])
    assert checks.check(e)


# ================================================================== number ranges (fix: plinth, eaves, wall, window)


@pytest.mark.parametrize("sill", [2.4, 3.0])
def test_a_sill_too_high_for_the_storey_is_caught(sill):
    # FAULT: the sill has no upper bound – sill 2.4 gives a 0.32 m slit, sill 3.0 a window whose bottom (3.15 m) is
    # above its top (2.87 m); both pass: edit(generate("detached", 1, "nl"), "win/sill", 3.0).
    d = gen.generate("detached", 1, "nl")
    assert checks.check(gen.edit(d, "win/sill", sill))


@pytest.mark.parametrize("value", [float("inf"), -float("inf")])
def test_an_infinite_coordinate_is_caught(value):
    # FAULT: an outline corner of inf passes every check (NaN is caught only by accident, via the roof parts)
    d = gen.generate("detached", 1, "nl")
    e = copy.deepcopy(d)
    e["outline"][2][0] = value
    assert checks.check(e)


@pytest.mark.parametrize("path,value", [("extras/porch", 5), ("extras/porch", "x"), ("roof/overhang", None),
                                        ("roof/overhang", 1e9),
                                        ("extras/dormers", [{"edge": 9, "at": 1, "w": 1}]),
                                        ("extras/bay_windows", [{"edge": 0, "bay": 99}])])
def test_extras_and_overhang_are_checked(path, value):
    # FAULT: extras (porch, dormers, bay windows) and the roof's overhang are never checked – these pass the checks and
    # then make mesh.build crash (IndexError / TypeError) or draw a 1e9 m overhang / a bay window off the wall.
    d = gen.generate("detached", 1, "nl")
    e = copy.deepcopy(d)
    cur = e
    ks = path.split("/")
    for k in ks[:-1]:
        cur = cur[k]
    cur[ks[-1]] = value
    assert checks.check(e)


def test_check_never_raises_on_odd_values():
    r = random.Random(5)
    base = [gen.generate(k, s, "nl") for k in ("detached", "row", "flats", "barn") for s in range(3)]
    vals = [None, "x", float("nan"), float("inf"), -1, 0, 1e9, [], {}, True, [1, 2]]

    def paths(x, pre=""):
        if isinstance(x, dict):
            for k, v in x.items():
                yield from paths(v, pre + k + "/")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                yield from paths(v, pre + str(i) + "/")
        else:
            yield pre[:-1]
    for _ in range(600):
        d = copy.deepcopy(r.choice(base))
        p = r.choice([q for q in paths(d) if not q.startswith(("generated", "overrides"))])
        cur, ks = d, p.split("/")
        for k in ks[:-1]:
            cur = cur[int(k)] if isinstance(cur, list) else cur[k]
        if isinstance(cur, list):
            cur[int(ks[-1])] = r.choice(vals)
        else:
            cur[ks[-1]] = r.choice(vals)
        assert isinstance(checks.check(d), list)


# ================================================================== streets (fix: overlaps / road skipped, side −1)


@pytest.mark.parametrize("name,road,side", [
    ("circle r30 inside", [(30 * math.cos(t / 40 * 2 * math.pi), 30 * math.sin(t / 40 * 2 * math.pi))
                           for t in range(41)], 1),
    ("S-bend", [(0, 0), (40, 0), (60, 20), (60, 60), (80, 80), (140, 80)], 1),
    ("zigzag", [(0, 0), (30, 10), (60, 0), (90, 10), (120, 0), (150, 10)], -1),
])
def test_houses_of_one_group_on_a_bend_do_not_overlap(name, road, side):
    # FAULT: the new clash test compares a group with the buildings placed BEFORE it, never its own houses with each
    # other – a terrace bent round a curve overlaps itself (circle r = 30 m, side 1, seed 1: houses 2/3, 2/4, 3/4 …).
    _bs, hits = _street_overlaps(road, side, 1)
    assert not hits, hits[:4]


def test_corner_and_straight_streets_do_not_overlap():
    for road in ([(0, 0), (200, 0)], [(0, 0), (100, 0), (100, 100)], [(0, 0), (100, 0), (20, 40)]):
        for side in (1, -1):
            assert not _street_overlaps(road, side, 2)[1]


@pytest.mark.parametrize("region", ["nl", "uk"])
def test_a_shopping_street_has_shops(region):
    # FAULT: shops stand on the pavement (setback 0, front 3.0 m from the road's centre) but the clash rule wants every
    # corner 3.5 m away – every shop group is skipped: street([(0,0),(300,0)], 1, region, {"shop": 1}, 3) → [].
    assert gen.street([(0, 0), (300, 0)], 1, region, {"shop": 1}, 3)


def test_street_right_side_still_has_no_windows_into_neighbours():
    bs = gen.street([(0, 0), (200, 0)], -1, "nl", None, 1)
    wo = [gen.world_outline(b) for b in bs]
    probs = [p for i, b in enumerate(bs) for p in checks.check(b, neighbours=[w for j, w in enumerate(wo) if j != i])]
    assert not probs


# ================================================================== annex (fix: only behind a front at -y)


def test_an_annex_on_an_l_shaped_row_house_touches_the_house():
    # FAULT: the annex still spans the bounding box's back (y = max) – on an L row house (6 m front, back wall at y 10
    # only for x 0–4) it covers x 0–6, so its x 4–6 part floats 4 m behind the house: generate("row", 0, "uk",
    # outline=[(0,0),(6,0),(6,6),(4,6),(4,10),(0,10)], front=[0]); checks pass.
    ol = [(0, 0), (6, 0), (6, 6), (4, 6), (4, 10), (0, 10)]
    for s in range(60):
        d = gen.generate("row", s, "uk", outline=ol, front=[0])
        if d["extras"]["annex"]:
            break
    else:
        pytest.skip("no annex drawn")
    x0, y0, x1, y1 = d["extras"]["annex"][0]["rect"]
    o = [tuple(p) for p in d["outline"]]
    off = [x for x in (x0 + (x1 - x0) * k / 10 for k in range(11))
           if not any(gen._seg_dist((x, y0), e[0], e[1])[0] < 1e-3 for e in G.edges(o))]
    assert not off or checks.check(d), f"annex edge off the house at x = {off}"


def test_the_annex_coping_stays_on_its_own_plot():
    # FAULT (low): the annex's coping is drawn 5 cm wider than the plot on both sides, so in a terrace it pokes 5 cm
    # over the party line into the neighbour's coping: street([(0,0),(300,0)], 1, "nl", {"row": 1}, 3).
    bad = []
    for b in gen.street([(0, 0), (300, 0)], 1, "nl", {"row": 1}, 3):
        w = b["outline"][1][0]
        party = [i for i, e in enumerate(b["edges"]) if e["role"] == "party"]
        p = mesh.build(b, "full")
        k = 0
        for i, n in enumerate(p.N):
            pts = p.V[k:k + n]
            k += n
            if p.K[i] in ("roof_out", "gutter", "trim") and ((3 in party and min(q[0] for q in pts) < -1e-3) or
                                                            (1 in party and max(q[0] for q in pts) > w + 1e-3)):
                bad.append((b["name"], p.K[i]))
    assert not bad, f"{len(bad)} faces over a party line, e.g. {bad[:2]}"
