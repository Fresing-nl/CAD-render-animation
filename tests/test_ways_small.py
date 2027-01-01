"""Offline geometry contracts for the foot and cycle network."""

SECS = 3      # until a run has recorded it (task 1022)
import json
import math
import random

import pytest

from fresing_render.core import ways_small as ways


def row(name="x", highway="footway", line=((0, 0, 0), (12, 0, 0)), events=(), **tags):
    return dict(id=name, tags=dict(highway=highway, **tags), line=line, events=events)


def one(*args, detail="near", **kw):
    result = ways.build([row(*args, **kw)], detail=detail)
    assert not result["left_out"]
    return result["pieces"][0]


def test_built_surface():
    p = one(surface="clinker", width="2.4 m")
    assert p["width"] == 2.4
    m = p["mesh"]
    assert "clinker" in m["materials"]
    assert min(z for x, y, z in m["verts"]) < -.05


def sound(p):
    m = p["mesh"]
    assert m["verts"] and m["faces"]
    assert len(m["materials"]) == len(m["faces"])
    assert set(m["materials"]) <= ways.FINISH.keys()
    for face in m["faces"]:
        assert len(face) >= 3 and len(set(face)) == len(face)
        pts = [m["verts"][i] for i in face]
        assert len(set(pts)) == len(pts), (p["id"], pts)
    json.dumps(p, allow_nan=False)


@pytest.mark.parametrize("surface", "red asphalt concrete:plates paving_stones clinker gravel shells woodchips wood "
                         "forest trail sand grass".split())
def test_relief_and_detail(surface):
    versions = [one(surface=surface, detail=d) for d in ("near", "normal", "far")]
    for p in versions:
        sound(p)
        assert p["surface"] == ways.ALIASES.get(surface, surface)
    a, b, c = (len(p["mesh"]["faces"]) for p in versions)
    assert a > b >= c


@pytest.mark.parametrize("country", "NL BE DE DK GB FR NO ES US".split())
def test_country_and_mapped_sides(country):
    r = row(highway="residential", width="7", sidewalk="both",
            **{"sidewalk:left": "separate", "cycleway:left": "lane",
               "cycleway:right": "track", "cycleway:right:oneway": "no"})
    out = ways.build([r], country=country)
    a, b, c = out["pieces"]
    assert [a["kind"], b["kind"], c["kind"]] == ["lane", "track", "sidewalk"]
    assert a["line"][0][1] == pytest.approx((7-a["width"])/2)
    assert b["line"][0][1]+b["width"]/2 < -3.5
    assert b["line"][0][2] > a["line"][0][2]
    assert c["line"][0][1]+c["width"]/2 == pytest.approx(b["line"][0][1]-b["width"]/2)
    assert b["two_way"] and "white" in b["mesh"]["materials"]
    for p in a, b, c:
        sound(p)
    assert a["driving"] == ("left" if country == "GB" else "right")


def test_no_extra_pavement():
    r = dict(row(highway="residential"), urban=True)
    assert len(ways.build([r], country="NL")["pieces"]) == 2
    assert not ways.build([r], country="US")["pieces"]
    for tag in ("no", "none", "separate"):
        r["tags"]["sidewalk"] = tag
        assert not ways.build([r], country="NL")["pieces"]


@pytest.mark.parametrize("kind", ["crossing", "door", "stop", "square", "drive"])
def test_contacts_are_not_cuts(kind):
    r = row(highway="residential", sidewalk="right", events=[dict(kind=kind, at=6, z=.42, width=2)],
            **{"cycleway:right": "track"})
    out = ways.build([r], country="DK", detail="near")
    track, walk = out["pieces"]
    for p in (track, walk):
        assert {x: z for x, y, z in p["line"] if 5 <= x <= 7} == {5: .42, 6: .42, 7: .42}
        # On the slab walk the middle falls in a 4 mm recessed joint.
        for side in (-1, 1):
            assert any(abs(z-.42) <= .001 and 0 <= side*(x-6) <= .005 for x, y, z in p["mesh"]["verts"])
    assert ("blue" in track["mesh"]["materials"]) == (kind == "crossing")
    if kind in ("crossing", "stop"):
        assert walk["mesh"]["materials"].count("yellow") > 300


def test_edits_and_tag_precedence_survive_another_order():
    r = row(highway="cycleway", surface="asphalt", width="2.29", events=[
        dict(id="pit", at=7, kind="puddle"), dict(id="meet", at=4, z=2, kind="drive")])
    other = row("Y", line=((2, 4, 0), (12, 4, 0)))
    raw = json.dumps(r)
    p = ways.build([r], country="NL")["pieces"][0]
    assert p["surface"] == "asphalt" and p["width"] == 2.29
    edits = {"Y": {"delete": True}, "x": {"move": (1, 2, 3), "tags": {"surface": "gravel"}, "width": 3},
             "meet": {"delete": True}, "pit": {"at": 9}}
    a = ways.build([r, other], country="NL", edits=edits, seed=3)
    b = ways.build([other, r], country="NL", edits=edits, seed=3)
    assert a == b and len(a["pieces"]) == 1
    assert a != ways.build([r], country="NL", edits=edits, seed=4)
    p = a["pieces"][0]
    assert p["surface"] == "gravel" and p["width"] == 3
    assert p["line"] == [(1, 2, 3), (13, 2, 3)] and p["events"][0]["at"] == 9
    assert json.dumps(r) == raw


@pytest.mark.parametrize("rise", [-3.2, 3.2])
@pytest.mark.parametrize("material", ["wood", "stone", "concrete", "steel"])
def test_steps_meet_banks(rise, material):
    tags = {"material": material, "ramp:bicycle": "yes", "wall": "yes", "handrail": "yes"}
    line = [(0, 0, 2), (9, 0, 2+rise)]
    p = one(highway="steps", line=line, step_count="18", **tags)
    assert p["count"] == 18 and p["rise"] == pytest.approx(rise/18) and p["landings"] == 1
    for x, y, z in line:
        assert any(u == x and abs(k-z) < 1e-8 for u, v, k in p["mesh"]["verts"])
    assert {"stone", material, "steel"} <= set(p["mesh"]["materials"])
    sound(p)
    guessed = one(highway="steps", line=line, **tags)
    assert guessed["count"] == 20 and "count" in guessed["guesses"]


@pytest.mark.parametrize("material", ["wood", "steel", "concrete", "rope"])
def test_span_at_limit_and_after(material):
    r = row(bridge="yes", material=material, line=((0, 0, 2), (60, 0, 2)))
    out = ways.build([r])
    p, = out["pieces"]
    assert p["bridge"] == material
    assert [e["level"] for e in out["ends"]] == [2, 2]
    assert min(q[2] for q in p["line"]) < 1 if material == "rope" else len(p["line"]) == 2
    sound(p)
    r["line"] = [(0, 0, 2), (60.01, 0, 2)]
    out = ways.build([r])
    assert not out["pieces"] and "1035e" in out["left_out"][0]["reason"]


def test_trail_features_and_crossings():
    events = [dict(kind=k, at=2+i*3, width=2) for i, k in
              enumerate("root wet waymark gate stile stones plank ford puddle".split())]
    p = one(highway="path", line=((0, 0, 0), (28, 0, 0)), events=events, sac_scale="hiking")
    assert p["surface"] == "trail"
    assert {"wood", "water", "stone", "mud", "root", "steel"} <= set(p["mesh"]["materials"])
    assert [a["model"] for a in p["assets"]] == ["wayside_sign", "field_gate", "stile"]
    sound(p)


def test_trees_and_bike_street():
    p = one(highway="residential", sidewalk="left", events=[dict(kind="tree", at=4)])
    assert p["pits"][0][0] == 4
    q = one(highway="residential", bicycle_road="yes", width=5)
    assert q["kind"] == "bike_street" and q["width"] == 5


def test_shared_cut_and_level_even_reversed():
    rows = [row("a", line=((0, 0, 0), (3, 0, .35))), row("b", line=((3, 4, .4), (3, 0, .3)))]
    out = ways.build(rows)
    a, b = out["pieces"]
    assert a["line"][-1] == b["line"][-1] == (3, 0, .35)
    assert set(a["mesh"]["verts"][8:12]) == set(b["mesh"]["verts"][8:12])
    assert out["ends"][1]["cross_fall"] == 0
    assert out["ends"][1]["direction"] == (1, 0)
    assert out["ends"][3]["direction"] == (0, -1)


def test_invalid_and_separate_layers():
    items = [row("a", line=[(1, 2, 0)]*2), row("b", tunnel="yes"),
             row("c", line=[(0, 0, 0), (math.inf, 0, 2)]), row("d", width="nan")]
    out = ways.build(items)
    assert len(out["left_out"]) == 3
    assert out["pieces"][0]["id"] == "d"
    rows = [row("a"), row("b", layer="1", line=[(0, 0, 5), (12, 0, 5)])]
    assert ways.build(rows)["ends"][2]["level"] == 5
    assert ways.build([]) == dict(pieces=[], ends=[], left_out=[])


def _samples(pieces):
    """Feed 1020a real ribbon sections, including their outer corners and feet."""
    from fresing_render.core.world_check import Piece
    for p in pieces:
        verts = p["mesh"]["verts"]
        for i in range(len(p["line"])-1):
            # In normal detail on hard tops without events, four vertices per ring.
            corners = [verts[4*i+k] for k in (3, 7, 6, 2)]
            centre = tuple(sum(axis)/4 for axis in zip(*corners))
            yield Piece(f'{p["id"]}/{i}', "way", at=centre, height=.1,
                        outline=tuple(q[:2] for q in corners))
        for a in p.get("assets", []):
            yield Piece(a["id"], "post", at=a["at"], radius=.065, height=2.3)


@pytest.mark.parametrize("seed", range(20))
def test_random_fitted_maps(seed):
    from fresing_render.core import world_check as wc

    rng = random.Random(seed)
    country = rng.choice(list(ways.BIKE))
    width = rng.uniform(5.5, 9.5)
    street = [(x, rng.uniform(-.6, .6), 0.) for x in range(-40, 41, 10)]
    rows = [row("street", "residential", street, width=width, sidewalk="both",
                **{"cycleway:right": "track", "cycleway:right:oneway": "no"})]
    for i in range(3):
        pts = [(x, 12+6*i+rng.uniform(-.8, .8), 0.) for x in range(-40, 41, 8)]
        rows.append(row(f"path/{i}", rng.choice(["cycleway", "footway"]), pts, width=rng.uniform(1, 3.5)))
    out = ways.build(rows, country=country, seed=seed)
    assert len(out["pieces"]) == 6 and len(out["ends"]) == 12
    extras = list(_samples(out["pieces"]))
    extras.extend([wc.Piece("road", "road", line=tuple(street), width=width),
                   wc.Piece("pond", "water", at=(0, 30, .1), outline=((-20, 27), (20, 27), (20, 33), (-20, 33)))])
    assert not [f for f in wc.check(pieces=extras, seed=seed) if f.severity == "wrong"]


def test_world_check_positive_control():
    from fresing_render.core import world_check as wc

    p = one(detail="normal", line=[(0, 0, .35), (5, 0, .35)])
    samples = list(_samples([p]))
    samples.append(wc.Piece("road", "road", line=((0, 0, 0), (5, 0, 0)), width=4))
    assert {"street", "floating"} <= {f.code for f in wc.check(pieces=samples)}


def test_both_offset_ways_continue_around_a_split_street():
    a = row("A", "residential", ((0, 0, 0), (12, 0, 0)), sidewalk="both", cycleway="track")
    b = row("B", "residential", ((22, 5, 0), (12, 0, 0)), sidewalk="both", cycleway="track")
    ends = ways.build([a, b])["ends"]
    cuts = [e["line"][-1] for e in ends[1::2]]
    assert len(set(cuts)) == 4 and all(cuts.count(pt) == 2 for pt in cuts)


def test_painted_route_over_deck():
    p = one(highway="cycleway", surface="red", bridge="yes", material="steel")
    assert p["surface"] == "red"
    assert {"red", "steel", "white"} <= set(p["mesh"]["materials"])


@pytest.mark.parametrize("d", [-1, 1])
@pytest.mark.parametrize("reverse", [True, False])
def test_sloping_tee_opens_just_the_joined_kerb(d, reverse):
    trunk = row("A", line=((-8, 0, -.8), (0, 0, 0), (8, 0, .8)), width=2)
    branch = [(0, 0, 0), (2, d*8, .9)]
    arm = row("B", line=branch[::-1] if reverse else branch, width=1.5)
    result = ways.build([trunk, arm])
    a, b = result["pieces"]
    assert a["mouths"][0][-1] == d
    assert b["line"][-1 if reverse else 0] == pytest.approx((.25, d, .025))
    # Top corners of the branch lie exactly on the trunk edge.
    verts = b["mesh"]["verts"]
    corners = [v for v in verts if abs(v[1]-d) < .00001 and abs(v[2]-v[0]*.1) < 1e-8]
    assert len(corners) == 2
    assert sorted(v[0]+8 for v in corners) == pytest.approx(a["mouths"][0][:2])


def test_one_way_and_contraflow_and_shared_path():
    for country, side in (("US", "right"), ("GB", "left")):
        r = row(highway="residential", oneway="yes", cycleway="lane")
        p, = ways.build([r], country=country)["pieces"]
        assert p["tags"]["side"] == side
        r["tags"]["cycleway"] = "opposite_lane"
        q, = ways.build([r], country=country)["pieces"]
        assert q["tags"]["side"] != side
    shared = one(highway="path", bicycle="designated", segregated="yes")
    assert shared["kind"] == "cycleway"
    assert "white" in shared["mesh"]["materials"]


def test_cut_orientation_and_named_furniture_replacement():
    r = row(highway="path", width=2, events=[dict(kind="gate", id="G", at=5)])
    out = ways.build([r])
    p, = out["pieces"]
    a, b = p["events"][0]["faces"]
    assert a < b <= len(p["mesh"]["faces"]) and p["assets"][0]["id"] == "G"
    for end in out["ends"]:
        right, left = end["across"]
        assert math.dist(right[:2], left[:2]) == pytest.approx(end["width"])
        assert (left[2]-right[2])/end["width"] == pytest.approx(end["cross_fall"])
    edited = ways.build([r], edits={"G": {"delete": True}})["pieces"][0]
    assert not edited.get("assets") and not edited["events"]


def test_long_way_keeps_both_ends_with_bounded_close_detail():
    p = one(surface="clinker", line=((0, 0, 0), (2000, 0, 4)))
    assert p["detail"] == "normal" and p["line"][-1] == (2000, 0, 4)
    assert len(p["mesh"]["faces"]) < 100


def test_worn_section_and_level_pool():
    path = row("mud", "path", ((0, 0, .1), (12, 0, .15)),
               [dict(kind="puddle", at=6)], surface="clay", width=2)
    result = ways.build([path], ground=lambda x, y: .1*y, detail="near")
    p, = result["pieces"]
    sound(p)
    assert p["surface"] == "clay"
    m = p["mesh"]
    pool = [m["verts"][v][2] for f, mat in zip(m["faces"], m["materials"]) if mat == "water" for v in f]
    assert len(pool) > 10 and max(pool)-min(pool) < 1e-8
    cross = [(y, z) for x, y, z in m["verts"] if abs(x-6) < 1e-6]
    assert min(z for y, z in cross if abs(y) < .3) < min(pool)
    assert max(y for y, z in cross) > 1.5
    assert len(m["margin"]) == len(m["verts"])


def test_track_ruts_and_user_surface():
    track = row("cart", "track", surface="ground", width=3)
    p, = ways.build([track], detail="near")["pieces"]
    sound(p)
    assert {"grass", "earth", "blade"} <= set(p["mesh"]["materials"])
    assert ways.build([track], edits={"cart": {"tags": {"surface": "chalk"}}})["pieces"][0]["surface"] == "chalk"
    assert not ways.build([track], edits={"cart": {"delete": True}})["pieces"]


def test_stonework_follows_country_and_keeps_bank_levels():
    r = row("steps", "steps", ((0,0,0), (6,0,2)), material="stone", step_count=12)
    cases = [ways.build([r], country=c, detail="near") for c in ("NO", "IT")]
    for case in cases:
        p, = case["pieces"]
        sound(p)
        assert [e["level"] for e in case["ends"]] == [0,2]
        assert "joint" in p["mesh"]["materials"]
    assert cases[0]["pieces"][0]["mesh"] != cases[1]["pieces"][0]["mesh"]


def test_real_place_uses_margin_and_road_finishes():
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import maker_world_parts as draw
    from fresing_render.core.place_details import Mesh
    p = one(highway="path", surface="chalk")
    m = p["mesh"]
    data = draw._mesh(Mesh("trail","way",m["verts"],m["faces"],m["materials"],
                           {"fr_margin":m["margin"]}), None)
    try:
        assert max(v.value for v in data.attributes["fr_margin"].data) == 1
        mat = draw.material("chalk","way")
        assert any(n.type == "ATTRIBUTE" and n.attribute_name == "fr_margin" for n in mat.node_tree.nodes)
        assert draw.material("rock","climb").diffuse_color[:] != draw.material("concrete","climb").diffuse_color[:]
        assert draw.material("repair","climb").diffuse_color[0] < draw.material("asphalt","climb").diffuse_color[0]
    finally:
        bpy.data.meshes.remove(data)


def test_real_place_unpaved_track_gets_one_fitted_tread(monkeypatch):
    from pathlib import Path
    from fresing_render.core import mapdata, real_place, place_fit, place_details as details
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"tools"))
    import make_test_places as sample

    def place():
        m = sample._new(35)
        m.street([(-35,3),(20,4)],"track",surface="dirt")
        m.way([(-35,-12),(20,-10)],highway="path",surface="gravel")
        return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON, 120)

    drawing = place_fit.work_out(place,details=details.Options(frozenset({"ways"}))).details
    assert {q.name for q in drawing.meshes if "fr_margin" in q.attrs} == {"way/1", "way/2"}
    assert drawing.skip_roads == {"road 1"}


def test_cobbles_follow_the_bedding_on_a_cross_slope():
    p = one(highway="path", surface="cobblestone", width=2, cross_fall=.1, edge="none")
    mesh = p["mesh"]
    tops = [mesh["verts"][v] for face,mat in zip(mesh["faces"],mesh["materials"])
            if mat in ("cobblestone","granite","bluestone","stone") and len(face)==8
            for v in face]
    assert tops
    assert max(z-.1*y for x,y,z in tops) < .024
    assert min(z-.1*y for x,y,z in tops) > -.09


def test_bad_bank_height_is_reported():
    out = ways.build([row(highway="path")],ground=lambda x,y: float("nan"))
    assert not out["pieces"] and "height" in out["left_out"][0]["reason"]


def test_foot_traffic_cuts_inside_a_bend():
    def edges(line):
        p = one(highway="path",surface="earth",line=line,width=1.6)
        m = p["mesh"]
        last = max(i for i,v in enumerate(m["margin"]) if v)+1
        rows = [m["verts"][j:j+13] for j in range(0,last,13)]
        cross = rows[len(rows)//2]
        return [math.dist(cross[6][:2],cross[j][:2]) for j in (2,10)]
    straight = edges([(0,0,0),(10,0,0),(20,0,0)])
    left = edges([(0,0,0),(10,0,0),(18,6,0)])
    assert left[0] == pytest.approx(straight[0])
    assert left[1] > straight[1]+.06


def test_cobbles_fill_most_of_their_bed():
    m = one(highway="path",surface="cobblestone",width=2,edge="none")["mesh"]
    area = 0.
    for face,mat in zip(m["faces"],m["materials"]):
        if len(face) == 8 and mat in ("cobblestone","granite","bluestone","stone"):
            ring = [m["verts"][i] for i in face]
            area += max(0.,sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]+ring[:1]))/2)
    assert .64 < area/(2*12) < .96
