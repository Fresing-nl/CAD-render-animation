"""1035k. All sites and tags here are invented."""

SECS = 5      # until a run has recorded it (task 1022)
import json
import math
import random
from collections import Counter

import pytest

from fresing_render.core import building as B
from fresing_render.core import real_parts as rp
from fresing_render.core import world_check


def box(x, y, w, h):
    return [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]


def row(name, ring, height=None, roof=None, **tags):
    if height is not None:
        tags["height"] = str(height)
    if roof:
        tags["roof:shape"] = roof
    return dict(id=name, rings=[ring], tags=tags)


def info(b, p):
    return b.more["real_parts"][p.id]


def check_closed(s):
    assert s.volume() > 0
    edges = Counter((a, b) for a, b, c in s.to_mesh64().tri_verts for a, b in ((a, b), (b, c), (c, a)))
    assert edges and all(n == edges[b, a] == 1 for (a, b), n in edges.items())


skew = [(0, 0), (12, -1), (12, 4), (7, 4), (6, 8), (2, 9), (-1, 7)]
site = row("site", box(0, 0, 12, 8), 6, building="church")


@pytest.mark.parametrize("shape", "flat gabled hipped half-hipped gambrel mansard skillion pyramidal round dome onion cone saltbox sawtooth spire".split())
def test_roof(shape):
    b = rp.make(row("odd", skew, 12, shape, **{"roof:direction": "SE", "roof:height": "4"}), [])
    p, = b.parts
    assert info(b, p)["direction"] == 135
    assert B.eaves(p) == pytest.approx(12 if shape == "flat" else 8)
    for level in ("far", "normal", "near"):
        s = rp.solid(b, p, level)
        check_closed(s)
        assert s.bounding_box()[5] == pytest.approx(12, abs=1e-5)


def test_cut_and_stack():
    parts = [row("hall", box(1, 0, 11, 8), 8), row("tower", box(-2, 1, 6, 6), 15),
             row("drum", box(1, 2, 2, 2), 19, "dome", min_height="15")]
    b = rp.make(site, parts)
    assert len(b.parts) == 5
    solids = {}
    for p in b.parts:
        key = info(b, p)["source"]
        s = rp.solid(b, p)
        check_closed(s)
        solids[key] = solids[key] + s if key in solids else s
    assert solids["tower"].volume() == pytest.approx(24*15)
    assert solids["site"].volume() == pytest.approx(2*6)
    assert solids["hall"].volume() == pytest.approx((88-18)*8)
    for a, s in solids.items():
        check_closed(s)
        for c, t in solids.items():
            if a < c:
                assert (s ^ t).volume() == pytest.approx(0)
    assert B.to_data(b) == B.to_data(rp.make(site, parts[::-1]))
    assert B.to_data(B.from_data(json.loads(json.dumps(B.to_data(b))))) == B.to_data(b)


def test_pitch_direction_and_count_from_ground():
    def roof(direction):
        b = rp.make(row("level", box(0, 0, 10, 8), roof="gabled",
                        **{"building:levels": "2", "roof:angle": "45", "roof:direction": direction}), [])
        p, = b.parts
        assert p.heights == pytest.approx([3., 3.])
        return rp.solid(b, p)
    assert roof("N").bounding_box()[5] == pytest.approx(10)
    assert roof("90").bounding_box()[5] == pytest.approx(11)
    b = rp.make(site, [row("lower", site["rings"][0], 6),
                       row("upper", site["rings"][0], **{"building:min_level": "2", "building:levels": "5"})])
    assert b.parts[1].base == 6 and b.parts[1].heights == [3]*3


def test_compass_is_downhill():
    for direction, north_high in [("N", False), ("S", True)]:
        b = rp.make(row("lean", box(0, 0, 10, 8), 10, "skillion",
                        **{"roof:direction": direction, "roof:angle": "45°"}), [])
        high = rp.solid(b, b.parts[0]).slice(9).bounds()
        assert (high[1] > 6) == north_high


def test_peak_in_a_missing_corner_and_round_sill():
    for shape in ("hipped", "half-hipped", "mansard", "onion", "cone", "pyramidal"):
        ring = [(0, 0), (12, 0), (12, 2), (2, 2), (2, 12), (0, 12)]
        b = rp.make(row("elbow", ring, 12, shape, **{"roof:direction": "N", "roof:height": "4"}), [])
        s = rp.solid(b, b.parts[0])
        check_closed(s)
        assert s.bounding_box()[5] == pytest.approx(12)
    for shape, area in [("pyramidal", 25), ("cone", math.pi*2.5**2)]:
        b = rp.make(row("square", box(0, 0, 10, 10), 12, shape, **{"roof:height": "4"}), [])
        s = rp.solid(b, b.parts[0], "near")
        check_closed(s)
        assert s.slice(10).area() == pytest.approx(area, rel=.01)


def test_open_yard_and_closed_gap():
    courtyard = dict(site, rings=[*site["rings"], box(4, 3, 4, 2)])
    b = rp.make(courtyard, [row("all", box(-1, -1, 15, 11), 9, "round")])
    p, = b.parts
    assert len(p.yards) == 1
    assert rp.solid(b, p).slice(1).area() == pytest.approx(88)
    b = rp.make(site, [row("a", box(0, 0, 6, 8), 3), row("b", box(6.01, 0, 6, 8), 4)])
    assert len(b.parts) == 2
    assert sum(rp.solid(b, p).slice(1).area() for p in b.parts) == pytest.approx(96)
    assert any("closed gap" in info(b, p)["guesses"] for p in b.parts)


def test_unsupported_and_supported_by_outline():
    for base in (6, 7):
        b = rp.make(site, [row("drum", box(3, 3, 4, 4), 11, "dome", min_height=base)])
        if base == 6:
            assert b.parts[1].on == "main" and info(b, b.parts[1])["role"] == "dome"
        else:
            assert len(b.parts) == 1 and any("drum" in note for note in b.left_out)


def test_changes_hold_when_map_reordered():
    parts = [row("a", box(0, 0, 4, 8), 8), row("b", box(4, 0, 8, 8), 20)]
    edits = {"a": {"move": [2, 0], "tags": {"height": "10", "roof:shape": "gabled"}},
             "b": {"delete": True}}
    b = rp.make(site, parts, edits=edits)
    assert B.to_data(b) == B.to_data(rp.make(site, parts[::-1], edits=edits))
    a, = [p for p in b.parts if info(b, p)["source"] == "a"]
    assert rp.solid(b, a).bounding_box() == pytest.approx((2, 0, 0, 6, 8, 10))
    assert a.roof.type == "gable"
    assert all(info(b, p)["source"] != "b" for p in b.parts)
    assert parts[0]["tags"]["height"] == "8"


def test_map_and_neighbour_looks():
    a = row("tower", box(0, 0, 4, 8), 14, **{"building:colour": "#aB2", "roof:material": "copper"})
    b = rp.make(site, [a], country="NL", year=1934,
                neighbours=[{"building:material": "wood", "roof:colour": "gray"}])
    assert b.style == "nl_thirties"
    assert b.parts[1].looks["wall"] == "boards_upright #aabb22"
    assert b.parts[1].looks["roof"] == "sheet_seam grey"
    assert b.parts[0].looks["wall"] == "boards_upright #aabb22"


def test_real_thing_projection_and_relation():
    from types import SimpleNamespace
    import numpy as np
    from fresing_render.core import geo, mapdata

    local = geo.Local(44, -30)

    def thing(n, ring, kind="building_part"):
        ll = np.stack(local.ll(*np.array(ring).T), axis=1)
        return mapdata.Thing(n, kind, "yes", {"height": "8"}, rings=[ll])
    outline = thing("way/1", box(0, 0, 12, 8), "building")
    parts = [thing("way/2", box(2, 1, 5, 5)), thing("way/3", box(0, 0, 8, 8))]
    relation = SimpleNamespace(members=(("outline", "way/1"), ("part", "way/2"), ("part", "way/4")))
    b = rp.from_map(outline, parts, local, relation=relation)
    assert {info(b, p)["source"] for p in b.parts} == {"way/1", "way/2"}
    assert any("way/4" in s for s in b.left_out)


def test_many_parts_are_bounded_and_named():
    rows = [row(str(i), site["rings"][0], i+2) for i in range(900)]
    b = rp.make(site, rows)
    p, = b.parts
    assert info(b, p)["source"] == "899"
    assert len(b.left_out) == 899
    assert B.eaves(p) == pytest.approx(901)
    assert len(p.heights) == B.STOREYS_MOST


@pytest.mark.parametrize("text,metres", [
    ("10'", 3.048), ("10 ft", 3.048), ("10 feet", 3.048), ("10' 6\"", 3.2004),
    ("10′6″", 3.2004), ("120\"", 3.048), ("3,5 m", 3.5), ("12 metres", 12),
    ("ten", None), ("inf", None), ("3;8", None), ("-4", None), ("1e300", None),
    ("1234", None), ("4 levels", None), ("7m 2\"", None), ("", None), ("nan", None)])
def test_bad_heights_and_units(text, metres):
    b = rp.make(site, [row("test", site["rings"][0], text)])
    p, = b.parts
    assert B.eaves(p) == pytest.approx(metres or 6)
    assert ("ignored height" in info(b, p)["guesses"]) == (metres is None)


def test_nonsense_named_and_omitted():
    parts = [row("bad", [(0, 0), (1, 1), (float("nan"), 4)], 2),
             row("inverted", box(0, 0, 4, 4), 2, min_height=9), row("empty", [], 10),
             row("away", box(-5, -5, 4, 4), 3), row("zero", box(0, 0, 1, 1), 0)]
    b = rp.make(site, parts)
    assert len(b.parts) == 1
    for part in parts:
        assert any(part["id"] in text for text in b.left_out)


def test_roles_and_drawn_levels():
    roles = "nave aisle tower choir dome porch wing stair_tower chimney".split()
    parts = [row(role, box(i*6, 0, 6, 8), 12, "dome" if role == "dome" else "gabled",
                 **{"building:part": role}) for i, role in enumerate(roles)]
    b = rp.make(row("outer", box(0, 0, 54, 8)), parts)
    for p in b.parts:
        data = info(b, p)
        assert data["role"] == data["source"] and data["confidence"] == 1.
        assert len(p.walls) == len(B.wall_edges(p))
        for i, w in enumerate(p.walls):
            if w.role == "joint":
                assert not B.openings(b, p, i)
    for level in ("near", "normal", "far"):
        d = rp.draw(b, level)
        pack = d.whole()
        assert pack.V[:, 2].max() == pytest.approx(12, abs=.12)
        assert {d.place(t)[0] for t in pack.tag if d.place(t)[1] == "roof"} == {p.id for p in b.parts}


def test_twenty_random_maps():
    for seed in range(20):
        r = random.Random(seed)
        pieces = [world_check.Piece("water", "water", outline=tuple(box(-10, -5, 8, 90))),
                  world_check.Piece("road", "road", line=((0, -6, 0), (120, -6, 0)), width=6)]
        for i in range(10):
            x, y = 22*(i % 5), (i//5)*20
            cut = r.uniform(4, 12)
            b = rp.make(row("home", box(x, y, 16, 12)), [
                row("a", box(x-1, y, cut+1, 12), r.randint(6, 11), "gabled"),
                row("b", box(x+cut-.5, y, 18-cut, 12), r.randint(7, 14), "hipped")])
            assert len(b.parts) == 2
            for p in b.parts:
                cx, cy = (sum(q[j] for q in p.outline)/len(p.outline) for j in (0, 1))
                pieces.append(world_check.Piece(f"{i}/{p.id}", "building", (cx, cy, p.base),
                                                B.eaves(p)+info(b, p)["rise"], outline=tuple(p.outline)))
        assert not [f for f in world_check.check(pieces=pieces, seed=seed)
                    if f.code in ("water", "street", "overlap", "floating", "buried")]


def test_twelve_sites_remain_closed_and_disjoint():
    from real_parts_examples import sites as invented
    from fresing_render.core import building_shape as shape
    from fresing_render.core import building_check

    sites = list(invented())
    assert len(sites) == 12
    for name, rows in sites:
        b = rp.make(*rows)
        assert not b.left_out, name
        assert not [f for f in building_check.check(b) if f.code in
                    ("outline", "overlap", "on", "floats", "look", "broken", "read")], name
        seen = []
        for p in b.parts:
            assert not shape.self_crossing(p.outline)
            s = rp.solid(b, p)
            check_closed(s)
            for other in seen:
                assert (s ^ other).volume() < 1e-5, (name, p.id)
            seen.append(s)


def test_user_moves_the_whole_assembly_and_exact_height_beats_a_guess():
    parts = [row("known", box(0, 0, 3, 5), 4), row("guessed", site["rings"][0])]
    b = rp.make(site, parts, edits={"site": {"move": [-20, 10]}})
    assert len(b.parts) == 2
    p, = [p for p in b.parts if info(b, p)["source"] == "known"]
    assert rp.solid(b, p).bounding_box() == pytest.approx((-20, 10, 0, -17, 15, 4))


def test_barrel_verges_only_follow_the_curve():
    import numpy as np
    b = rp.make(row("hall", box(0, 0, 16, 10), 12, "round", **{"roof:height": 5}), [])
    d = rp.draw(b, "near")
    pack = d.mesh
    mask = np.repeat([d.place(tag)[1] == "verge" for tag in pack.tag], pack.N)
    pts = pack.V[mask]
    assert len(pts) > 0
    assert np.allclose(np.hypot(pts[:, 1]-5, pts[:, 2]-7), 5, atol=.15)


def test_dome_has_a_closed_ledge_over_square_corners():
    import numpy as np
    b = rp.make(row("tower", box(0, 0, 10, 10), 12, "dome", **{"roof:height": 4}), [])
    d = rp.draw(b)
    pack = d.mesh
    roof = [d.place(t)[1] == "roof" for t in pack.tag]
    tris = pack.V[np.repeat(roof, pack.N)].reshape(-1, 3, 3)
    normals = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
    assert normals[:, 2].sum()/2 == pytest.approx(100.)


def test_open_record_and_edit_precedence():
    b = rp.make(row("outer", box(0, 0, 10, 20), 11, building="church", **{"building:colour": "#aaa"}),
                [], country="GB", record={"start_date": "1410", "height": "22", "building:colour": "#888",
                                          "building:material": "brick", "building:architecture": "gothic"},
                edits={"outer": {"tags": {"building:colour": "#456"}}})
    p, = b.parts
    assert b.year == 1410 and B.eaves(p) == 11
    assert p.looks["wall"] == "brick #445566"
    assert "building:colour" not in info(b, p)["guesses"]


def test_seats_only_on_stands_facing_the_court_and_edits_persist():
    import numpy as np
    from real_parts_examples import sites
    b = rp.make(*dict(sites())["Stadium"])
    d = rp.draw(b, "near")
    slots = [d.place(t)[0] for t in d.mesh.tag]
    seats = {s for s in slots if s.endswith("/seats")}
    assert len(seats) == 4
    for p in b.parts:
        # Keep the first two metres behind the last row solid.
        assert all("W" not in wall.rows[0] for wall in p.walls)
    assert any("guess" in msg and "storeys" in msg for msg in d.said)
    vertices = d.mesh.V[np.repeat([s in seats for s in slots], d.mesh.N)]
    assert np.all(vertices[:, :2].min(0) >= (12, 12)) and np.all(vertices[:, :2].max(0) <= (63, 48))
    assert np.ptp(vertices[:, 2]) > 1
    assert not any(s.endswith("/seats") for s in rp.draw(b, "far").slots)
    one = sorted(seats)[0]
    again = rp.draw(b, "near", edits={one: {"delete": True}})
    assert seats.intersection(again.place(t)[0] for t in again.mesh.tag) == seats - {one}
