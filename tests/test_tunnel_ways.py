"""1035d. Invented map ways. No network, Blender or saved place."""

SECS = 8      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import tunnel_ways as T, tunnel_kinds as K


def make(**kw):
    tags = {"tunnel": "yes", **kw.pop("tags", {})}
    return T.build("42", kw.pop("line", [(0, 0, 0), (80, 0, 0)]), tags,
                   kw.pop("ground", lambda x, y: 12.), **kw)


def test_open_instead_of_a_dark_cap():
    t = make()
    assert not t.reason and t.parts and len(t.ends) == 2
    assert t.ends[0].direction == (-1., 0.) and t.ends[1].level == 0


def materials(t):
    assert not t.reason, t.reason
    return {p.material for p in t.parts}


@pytest.mark.parametrize("kind", K.KINDS)
def test_portal_mesh(kind):
    t = make(tags={"tunnel:portal": kind}, detail="near")
    assert t.kind == kind and t.parts
    assert len(t.ends) == len(t.cuts) == (4 if kind == "twin" else 2)
    assert len({p.name for p in t.parts}) == len(t.parts)
    for p in t.parts:
        assert np.isfinite(p.co).all()
        assert p.loops.min() >= 0 and p.loops.max() < len(p.co)
        assert p.counts.sum() == len(p.loops)
        assert set(p.counts) <= {3, 4}
    want = dict(rock="rock", stone="stone0", slab="concrete", gallery="concrete", bell="hood",
                slanted="hood", twin="hood", city="coping", animal="earth", canal="water")
    assert want[kind] in materials(t)


@pytest.mark.parametrize("shape", ("box", "horseshoe", "round"))
def test_bent_drive_has_no_light_seam(shape):
    # Every edge on the inside skin occurs twice, except at the two open ends.
    from collections import Counter

    angle = np.linspace(0, 1.28, 120)
    line = np.vstack((np.zeros(3), np.cumsum(np.column_stack((
        5*np.cos(angle), 5*np.sin(angle), np.full(120, .25))), axis=0)))
    t = make(line=line, ground=lambda x, y: 48, tags={"tunnel:shape": shape, "height": 6}, detail="near")
    assert {"damp", "joint", "lamp", "tray", "fan", "exit", "frame", "door", "drain", "kerb"} <= materials(t)
    assert t.ends[-1].level == pytest.approx(30)
    edges = Counter()
    for part in t.parts:
        if part.material not in ("lining", "soffit", "asphalt"):
            continue
        quads = part.loops.reshape(-1, 4)
        for face in quads:
            x = part.local[face, 0]
            if x.min() < 0 or x.max() > 600.00001:
                continue
            pts = [tuple(x) for x in part.co[face]]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                edges[tuple(sorted((a, b)))] += 1
    assert len(edges) > 400
    assert all(n == 2 or (n == 1 and (abs(a[0]) < 1e-8 and abs(b[0]) < 1e-8
               or all(abs((np.array(p[:2])-line[-1, :2]) @ np.array([np.cos(1.28), np.sin(1.28)])) < 1e-7
                      for p in (a, b)))) for (a, b), n in edges.items())
    lamps = next(p for p in t.parts if p.material == "lamp")
    xs = lamps.local[:, 0]
    assert (xs < 30).sum() > ((xs >= 60) & (xs < 90)).sum() > 0


def test_cut_only_the_approaches_and_retain_elevation():
    t = make()
    pts = np.array([[-10, -12], [90, -12], [90, 12], [-10, 12]])
    v = np.column_stack((pts, 12+pts[:, 0]*.01))
    tri = T.cut_ground(v[[[0, 1, 2], [2, 3, 0]]], t.cuts)
    assert np.allclose(tri[:, :, 2], 12+tri[:, :, 0]*.01)
    def area(p):
        return abs(np.linalg.det(p[1:3, :2]-p[0, :2]))
    assert sum(map(area, tri))/2 == pytest.approx(2400-sum(map(area, t.cuts)))
    for cut in t.cuts:
        assert np.all((cut[:, 0] <= 0) | (cut[:, 0] >= 80))


def test_cover_checks_shoulders_and_crossing_order():
    tags = {"tunnel:portal": "slab", "layer": -1}
    t = make(tags=tags, ground=lambda x, y: np.where(y < -3, 5.3, 9.))
    assert t.construction == "cut and cover" and t.cover == pytest.approx(.25)
    assert "more ground" in make(tags=tags, ground=lambda x, y: 4.9).reason
    assert not make(tags=tags, crossings=[(20, 6.1, "road", 0), (35, -5.95, "rail", -2)]).reason
    for level, other in [(-5.94, -2), (-10, 0), (6.04, 0), (6.5, -1)]:
        assert make(tags=tags, crossings=[(20, level, "rail" if level < 0 else "road", other)]).reason


def test_low_underpass_and_map_to_hand_to_remake():
    tags = {"highway": "cycleway", "layer": -1}
    path = make(tags=tags, country="NL", detail="near", ground=lambda x, y: 3.8)
    assert {"tile", "mirror", "blue", "aqua", "grout", "steel", "drain", "lamp"} <= materials(path)
    assert path.ends[0].width == make(tags=tags, country="DK").ends[0].width == 4.8
    assert make(tags=tags, country="DK", year=1950).ends[0].width == 2.6
    assert make(tags={**tags, "width": "3.25 m"}, country="NL").ends[0].width == 3.25
    edits = {path.name: {"tags": {"width": 4}, "move": [2, 4, 1]}, path.name+"/0/blue": {"delete": True}}
    a, b = [make(tags=tags, country="NL", edits=edits) for _ in range(2)]
    assert a.ends[0].width == 4 and a.ends[0].line[0] == (2, 2, 1)
    assert "blue" not in materials(a)
    for p, q in zip(a.parts, b.parts, strict=True):
        assert np.array_equal(p.co, q.co)
    assert not make(edits={a.name: {"delete": True}}).parts


def test_classification_and_failures():
    for tags in ({"tunnel": "building_passage"}, {"building_passage": "yes"}, {"covered": "yes"},
                 {"layer": "-1"}, {"location": "underground"}):
        assert T.applies(tags)
    assert not T.applies({"tunnel": "no", "layer": -1})
    for way in ("ditch", "stream"):
        t = make(tags={"waterway": way, "tunnel": "culvert"})
        assert t.section == "round" and "water" in materials(t)
    for invalid in ({"line": []}, {"line": [(0, 0, 0)]*2}, {"line": [(0, 0, 0), (1, 2, np.inf)]},
                    {"line": [(0, 0, 0), (1, 0, 0), (0, 0, 0)]}, {"tags": {"width": "?"}},
                    {"ground": lambda x, y: np.nan}):
        t = make(**invalid)
        assert t.reason and not t.parts and not t.cuts


def test_1015a_and_rail_reuse():
    from fresing_render.core.extra_pieces import TunnelMouth
    from test_rail_works import GROUND, site

    m = TunnelMouth(points=((-20, 0), (1, 0)), levels=(5., 1.))
    assert make(mouths=(m, None)).ends[0].level == 1.
    s = site("tunnel", bend=True)
    t = make(tags={"railway": "rail"}, rail_site=s, ground=GROUND["tunnel"])
    assert not t.parts and not t.reason
    assert np.array_equal(t.rail.data()["co"], T.rail_tunnel_shapes.build(s, GROUND["tunnel"]).data()["co"])


def test_lighter_at_distance():
    sizes = [sum(len(p.loops) for p in make(detail=k).parts) for k in ("near", "normal", "far")]
    assert sizes[0] > sizes[1] > sizes[2] > 0


def test_twenty_made_maps_with_world_check():
    """Pass the map reader's actual points through. Check feet of returns on
    the cut floor, approached at z=0 with an invented ridge above."""
    import test_nasty_maps as nasty
    from fresing_render.core import world_check as world

    rng = np.random.default_rng(1035)
    for i in range(20):
        offset, bend = rng.uniform(-12, 12, 2)
        width = round(rng.uniform(4.5, 9.5), 2)
        coords = [(-60, offset), (0, offset+bend), (60, offset)]
        tags = dict(tunnel="yes", layer="-1", width=str(width))
        def draw(m):
            m.street(coords, "residential", name="Below", **tags)
            m.street([(0, -70), (0, 70)], "primary", name="Above")
            m.area(m.box(40, 50, 14, 8), building="yes")
        pl = nasty.make(draw, lambda x, y: np.full_like(x, 12.), size=180)
        way, = pl.tunnels
        # Real place centres the terrain on z=0. The bore is 12 m below it.
        line = tuple((*q, -12.) for q in way.points)
        t = T.build(i, line, tags, pl.terrain.height, crossings=[(60, 0., "road", 0)], seed=i)
        assert not t.reason and t.parts
        road = world.Piece(t.name, "road", line=line, width=width)
        floor_line = tuple((*q, 0.) for q in way.points)
        pieces = [world.Piece(t.name, "road", line=floor_line, width=width)]
        for j, cut in enumerate(t.cuts):
            for k, point in enumerate(cut[:2]):
                pieces.append(world.Piece(f"return {j} {k}", "wall", (*point, 0.), height=12))
        # The ground at the approach is the new floor. The rest of the map
        # keeps its original elevation. Also check the through line in the map.
        assert not [f for f in world.check(pieces=pieces) if f.severity == "wrong"]
        assert not [f for f in world.check(pl, pieces=[road]) if t.name in (f.piece, f.other) and f.severity == "wrong"]
        if not i:
            pieces.append(world.Piece("bad", "wall", at=floor_line[1]))
            assert any(f.code == "street" for f in world.check(pieces=pieces))


def test_a_low_roof_keeps_the_road_clear_and_a_deleted_light_goes_dark():
    t = make(tags={"tunnel:shape": "box", "height": "4.2"})
    assert "fan" not in materials(t)
    for p in t.parts:
        if p.material in ("lamp", "housing"):
            assert np.min(np.abs(p.local[:, 1])) > t.ends[0].width/2
    dark = make(edits={"tunnel/42/0/lamp": {"delete": True}})
    assert not dark.lights and "lamp" not in materials(dark)


def test_slab_instead_of_a_guessed_arch_and_a_passage_at_street_level():
    t = make(ground=lambda x, y: 5.7)
    assert t.construction == "cut and cover" and t.kind == "slab"
    assert make(ground=lambda x, y: 5.7, tags={"tunnel:shape": "horseshoe"}).reason
    for tags in ({"tunnel": "building_passage"}, {"covered": "yes", "tunnel": "no"}):
        p = make(ground=lambda x, y: 0., tags=tags)
        assert p.construction == "covered passage" and not p.cuts and p.parts
    path = make(tags={"highway": "cycleway"}, ground=lambda x, y: 4.)
    assert path.approaches[0].level == 4 and path.approaches[0].line[0][0] == -80


@pytest.mark.parametrize("hill", (True, False))
def test_through_both_of_1015a_original_street_mouths(hill):
    import test_place_extras as old

    ready = old.work(old.tunnel, old.hill) if hill else old.work(lambda m: old.tunnel(m, -30, 30), size=350)
    mouths = old.pieces(ready, old.X.TunnelMouth)
    terrain = ready.place.terrain
    way, = ready.place.tunnels
    line = [(*q, 0.) for q in way.points]
    t = make(line=line, ground=lambda x, y: terrain._bilinear(terrain.base, x, y),
             tags={"width": way.width}, mouths=mouths)
    assert "dark" not in materials(t) and t.cover >= 0
    assert len(t.ends) == len(mouths) == 2
    for end, outer, mouth in zip(t.ends, t.approaches, mouths):
        assert end.level == mouth.levels[-1]
        distance = np.linalg.norm(np.mean(outer.line, axis=0)[:2]-mouth.points[-1])
        lengths = np.linspace(0, mouth.road().line().length, len(mouth.levels))
        assert outer.level == pytest.approx(np.interp(distance, lengths, mouth.levels[::-1]))
        assert np.linalg.norm(np.mean(end.line, axis=0)[:2]-mouth.points[-1]) <= 6.0001
    if not hill:
        assert t.construction == "cut and cover"


@pytest.mark.parametrize("shape", ("round", "horseshoe", "box"))
def test_twin_shells_do_not_touch_even_at_an_escape_bay(shape):
    t = make(tags={"tunnel:portal": "twin", "tunnel:shape": shape},
             line=[(0, 0, 0), (600, 0, 0)])
    left, right = [p for p in t.parts if p.material == "shell"]
    assert np.min(right.co[:, 1])-np.max(left.co[:, 1]) >= .39


def test_country_sections_and_priority():
    from fresing_render.core import tunnel_rules as R

    assert len(R.SECTIONS) >= 25 and len({p.country for p in R.SECTIONS.values()}) >= 8
    assert len({p.mouth for p in R.SECTIONS.values()}) >= 20
    for name, spec in R.SECTIONS.items():
        c = K.choose({"tunnel:section": name}, "", None)
        assert (c.width, c.height, c.shape, c.mouth) == (spec.width, spec.height, spec.shape, spec.mouth)
    assert K.choose({"lanes": "3"}, "JP", None).width == 10.5
    assert K.choose({"lanes": "3"}, "DE", None).profile_id == "de-three"
    assert K.choose({"railway": "tram", "highway": "primary"}, "NL", None).use == "road"
    assert K.choose({"railway": "subway"}, "DE", None).profile_id == "metro"
    t = make(tags={"tunnel:section": "no-95", "width": 9, "height": 5, "tunnel:portal": "stone"},
             edits={"tunnel/42": {"tags": {"width": 8}}})
    assert t.ends[0].width == 8 and t.kind == "stone" and t.profile_id == "no-95"


def test_spacings_by_use_traffic_and_length():
    from fresing_render.core import tunnel_rules as R

    def plan(length, country="", **tags):
        return R.plan(K.choose(tags, country, None), tags, length)
    assert not plan(80).exits and not plan(80).stations and not plan(80).vent
    assert not plan(500).stations and plan(501).stations
    assert not plan(1500).bays and plan(1501).bays
    assert not plan(3100, **{"traffic:per_lane": 2000}).bays
    for length in (501, 999, 1501, 3621, 20000):
        for country, spacing in [("NO", 125), ("US", 150)]:
            p = plan(length, country, **{"tunnel:portal": "twin"})
            for xs, pitch in [(p.stations, spacing), (p.hydrants, 250), (p.signs, 25),
                              (p.exits, 250 if country == "NO" else 500)]:
                assert np.max(np.diff([0, *xs, length])) <= pitch+1e-6
    assert not plan(1000, railway="rail").exits
    assert len(plan(1800, railway="rail").exits) == 1
    assert len(plan(1800, railway="rail", **{"tunnel:portal": "twin"}).exits) == 3


def test_long_and_short_equipment_and_low_point():
    short = make()
    assert not ({"hydrant", "door", "fan", "louvre", "signal"} & materials(short))
    t = make(line=[(0, 0, 2), (830, 8, 0), (3400, 0, 4)], ground=lambda x,y: 16,
             tags={"tunnel:section": "nl-immersed"})
    assert {"hydrant", "door", "louvre", "signal", "cabinet", "duct", "sump", "speaker", "lens"} <= materials(t)
    sump = next(p for p in t.parts if p.material == "sump")
    assert np.mean(sump.co[:, 0]) == pytest.approx(830, abs=.2)
    assert max(p.co[:, 2].max() for p in t.parts if p.material == "louvre") > 16
    assert t.equipment.controlled and t.equipment.bays
    twin = make(line=[(0, 0, 0), (1250, 0, 0)], tags={"tunnel:portal": "twin"})
    assert "passage" in materials(twin)
    doors = [p for p in twin.parts if p.material == "door"]
    assert len(doors) == 2 and np.allclose(np.sort(doors[0].co[:, 1]), np.sort(-doors[1].co[:, 1]))


@pytest.mark.parametrize("section,count", [("rail", 2), ("rail-double", 4), ("metro", 2), ("nl-tram", 4)])
def test_tracks_at_both_lips(section, count):
    t = make(tags={"tunnel:section": section}, line=[(0, 0, 0), (1250, 0, 0)])
    assert "railhead" in materials(t)
    rail = next(p for p in t.parts if p.material == "railhead")
    assert np.sum(rail.local[:, 0] == -6) == 2*count
    assert np.sum(rail.local[:, 0] == 1256) == 2*count
    if section != "nl-tram":
        assert "door" in materials(t) and "fan" not in materials(t)


def test_every_national_section_builds_at_all_distances():
    from fresing_render.core import tunnel_rules as R

    for name in R.SECTIONS:
        for detail in ("near", "normal", "far"):
            t = make(tags={"tunnel:section": name}, detail=detail, ground=lambda x,y: 10.)
            assert not t.reason, (name,t.reason)
            for p in t.parts:
                assert np.isfinite(p.co).all() and p.counts.sum() == len(p.loops)
                assert p.loops.min() >= 0 and p.loops.max() < len(p.co)


def test_no_step_in_lines_or_kerbs_on_both_lips():
    for shape in ("box", "horseshoe", "round"):
        t = make(tags={"tunnel:shape": shape, "lanes": "3"}, detail="near",
                 line=[(0,0,0), (45,0,1), (90,0,0)])
        for label in ("white", "kerb", "drain"):
            part = next(p for p in t.parts if p.material == label)
            for end in (0.,90.):
                lip = part.local[part.local[:,0] == end]
                _,count = np.unique(lip, axis=0, return_counts=True)
                assert len(count) >= 4 and np.min(count) >= 2


def test_adaptation_lighting_and_wall_coordinates():
    from fresing_render.core import place_details as D

    t = make(tags={"tunnel:section": "us-city"})
    assert len(t.lights) == len(t.watts) > 2
    assert max(t.watts) > min(t.watts) > max(make(tags={"highway":"cycleway"}).watts)
    tile = next(p for p in t.parts if p.material == "tile")
    wall = D.tunnel_mesh(tile, [])
    assert np.array_equal(wall.attrs["fr_tunnel_s"], tile.local[:, 0])
    assert np.array_equal(wall.attrs["fr_tunnel_z"], tile.local[:, 2])


def test_ground_strip_restores_only_land_outside_oblique_cut():
    # A two-metre grid through a portal that is not on a grid line.
    from fresing_render.core import terrain
    t = terrain.Terrain.new(100, 100, 2.)
    x,y = t.grid(t.whole())
    t.h[:] = .1*x-.08*y+8
    plan = make(line=[(-12, -6, 0), (12,6,0)])
    fills = list(T.trim_ground(t,plan.cuts))
    assert len(fills) == 2
    restored = 0
    for tri in fills:
        assert np.allclose(tri[:,:,2], .1*tri[:,:,0]-.08*tri[:,:,1]+8)
        area = np.linalg.det(tri[:,1:,:2]-tri[:,:1,:2])/2
        assert np.all(area > 0)
        restored += area.sum()
    cut = sum(abs(np.linalg.det(p[1:3]-p[0])) for p in plan.cuts)
    assert np.count_nonzero(t.channels["fr_road_openings"])*4-restored == pytest.approx(cut)


def test_explicit_section_refused_when_cover_is_too_shallow():
    t = make(tags={"tunnel:section":"jp-express"},ground=lambda x,y: 5.5)
    assert t.reason and not t.parts


def test_exit_on_widened_walk_and_signed_clearance():
    t = make(line=[(0,0,0),(2000,0,0)])
    frame = next(p.local for p in t.parts if p.material=="frame")
    middle = frame[np.abs(frame[:,0]-1000)<2,1]
    wall = K.choose({}, "", None).half+K.BAY
    assert min(middle) < wall < max(middle)
    for name in ("nl-immersed","us-city"):
        tags = {"tunnel:section": name}
        c = K.choose(tags,"",None)
        t = make(line=[(0,0,0),(1600,0,0)], tags=tags)
        for part in t.parts:
            if part.material in ("duct","lamp","housing","fan","tray","drain"):
                v = part.local
                overhead = v[(abs(v[:,1]) < c.width/2) & (v[:,2] > 3)]
                assert not len(overhead) or min(overhead[:,2]) >= c.height-1e-6


def test_mapped_cycle_passage_without_street_mouth():
    import test_nasty_maps as nasty
    from fresing_render.core import place_fit, place_details

    def draw(m):
        m.way([(-18,0),(18,0)],highway="cycleway",tunnel="yes",layer="-1",width="4.5")

    rd = place_fit.work_out(lambda: nasty.make(draw, size=240),
                            details=place_details.Options(frozenset({"tunnels"})))
    parts = rd.details.meshes
    assert any(p.kind == "tunnel" and p.finishes == "tile" for p in parts), rd.notes
    assert rd.details.lights and len(rd.details.lights) == len(rd.details.tunnel_watts)
    assert rd.place.terrain.channels["fr_road_openings"].any()
    assert not any("tunnel left open" in note for note in rd.notes)


def test_inferred_width_does_not_pick_a_foreign_rule():
    from fresing_render.core import tunnel_rules as R

    tags = {"lanes": "3"}
    c = K.choose(tags, "", None)
    assert c.width == 10.5 and R.plan(c, tags, 1200).source == R.ROAD.source
    assert R.plan(K.choose(tags, "NO", None), tags, 1200).source == R.NORWAY.source
    assert R.plan(K.choose({"tunnel:section": "no-13"}, "", None), {}, 1200).source == R.NORWAY.source


def test_fan_diameters_follow_section():
    sizes = []
    for name in ("no-55", "standard", "jp-three"):
        t = make(tags={"tunnel:section": name}, line=[(0,0,0), (600,0,0)])
        fan = next(p for p in t.parts if p.material == "fan")
        sizes.append(np.ptp(fan.local[:,2]))
    assert sizes[0] < sizes[1] < sizes[2]
