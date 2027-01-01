"""1020h. Invented map, actual projection and far land. No files or network."""

SECS = 5      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import geo, mapdata as M, place_far as L, place_store


class Plain(L.Invented):
    def __init__(self, cover=L.TOWN):
        super().__init__()
        self.square = place_store.Square.of(52, 5, 1000)
        self.map = M.MapData()
        self.cover = cover

    def height(self, x, y):
        return np.full_like(x, 24., dtype=float)

    def kind(self, x, y):
        return np.full_like(x, self.cover, dtype=np.uint8)

    def add(self, kind, what, points, **tags):
        ll = np.column_stack(geo.Local(52, 5).ll(*np.array(points).T))
        area = kind in M.AREAS
        self.map.things.append(M.Thing(str(len(self.map.things)), kind, what, tags, None if area else ll,
                                      rings=[ll] if area else []))


def edge():
    j, i = L.around(201, 201)
    return L.Border((-500., -500., 500., 500.), np.column_stack([i, j]) * 5. - 500.,
                    np.zeros(len(i)), np.full((len(i), 3), 0.1))


def test_crossings_in_both_directions():
    s = Plain()
    s.add('road', 'primary', [(-900, 0), (0, 0), (510, 0), (520, 80)], width='9 m')
    s.add('road', 'service', [(0, 0), (499, 0)])
    s.add('rail', 'rail', [(80, 0), (80, 800)])
    s.add('river', 'ditch', [(20, 0), (20, 800)], width='4')
    s.add('trees', 'tree_row', [(10, 0), (10, 800)])
    s.add('land', 'farmland', [(100, 300), (100, 800), (200, 800), (200, 300)])
    records = L.crossings(s, edge())
    assert len({r.id for r in records}) == 7
    assert {r.kind for r in records} == {'road', 'rail', 'trees', 'water', 'field'}
    east, = [r for r in records if r.kind == 'road' and r.line[0][0] > 0]
    assert east.width == 9 and east.z == 0
    assert np.allclose(east.line, [(500, 0), (510, 0), (520, 80)], atol=1e-4)
    assert np.allclose(east.end, (520, 80))
    assert next(r for r in records if r.kind == 'water').wet == (-2, 2)
    assert L.crossings(s, edge()) == records


def small(monkeypatch):
    make = L.picture
    monkeypatch.setattr(L, "picture", lambda s, r, p, z: make(s, r, p, z, 512, 256))


def test_keep_corridor_and_real_footprint(monkeypatch):
    small(monkeypatch)
    s = Plain()
    s.add('road', 'primary', [(0, 0), (0, 1600)], width='10')
    s.add('building', 'house', [(32, 498), (42, 498), (42, 513), (39, 514), (32, 513)], height='11')
    land = L.work_out(s, edge())
    assert land.triangles <= L.TRIANGLES
    mapped, = [f for f in land.features if f.confidence == 'map']
    assert mapped.id == '1' and mapped.kind == 'house'
    houses = [f for f in land.features if f.kind == 'house']
    assert len(houses) > 200 and all(abs(f.x) >= 13 for f in houses if 500 < f.y < 1600)
    assert any('guess' in n for n in land.notes)
    assert len(land.crossings) == 1
    assert np.count_nonzero(land.picture[..., 3]) > 50
    assert np.allclose(land.town.z.max(), 65)
    again = L.work_out(s, edge(), month=10)
    assert again.features == land.features and np.array_equal(land.picture, again.picture)


def test_port_and_polder(monkeypatch):
    small(monkeypatch)
    s = Plain()
    s.add('land', 'port', [(-1500, 400), (1500, 400), (1500, 1900), (-1500, 1900)])
    s.add('water', 'basin', [(-900, 400), (-90, 400), (-90, 900), (-900, 900)])
    port = L.work_out(s, edge(), sea=-2)
    kinds = {f.kind for f in port.features}
    assert {'ship', 'crane', 'hall', 'tank', 'pylon', 'wire', 'mast'} <= kinds
    assert not any(f.kind == 'house' and 500 < f.y < 1900 and abs(f.x) < 1500 for f in port.features)
    polder = L.work_out(Plain(L.CROPS), edge())
    assert {f.kind for f in polder.features} == {'turbine'}
    assert polder.triangles < port.triangles <= L.TRIANGLES


def test_unknown_end_and_bank_width():
    s = Plain()
    s.add('water', 'canal', [(-17, 430), (17, 430), (17, 750), (-17, 750)])
    s.add('road', 'primary', [(0, 0), (850, 0)])
    s.map.incomplete = True
    b = edge()
    b.water = np.full(len(b.z), np.nan)
    b.water[abs(b.xy[:, 0]) < 17] = 2.
    water, road = L.crossings(s, b)
    assert water.kind == 'water' and water.width == pytest.approx(34) and water.z == 2.
    assert np.allclose(water.line, [(0, 500), (0, 750)], atol=1e-4)
    assert road.end is None
    b.crossings = ()
    assert not L.crossings(s, b)


def test_avenue_keeps_phase_and_clears_the_wood(monkeypatch):
    small(monkeypatch)
    b = edge()
    b.crossings = (L.Crossing("lane", "road", ((0, 500), (0, 1200)), 12, 0., "asphalt"),
                   L.Crossing("row", "trees", ((17, 500), (17, 820)), 8, 0., "trees", spacing=17, phase=3))
    land = L.work_out(Plain(L.TREES), b)
    assert [f.y for f in land.features if f.kind == "tree"] == list(range(503, 820, 17))
    assert land.crossings == b.crossings
    assert land.woods and land.trees and land.triangles <= L.TRIANGLES
    # Every side needs the height channel that cuts out the crown, even
    # where individual trees stand in front of it.
    wood = land.woods
    assert np.all(wood.colour[wood.face[wood.flat]] > .5 * L.WALL)
    for m in (land.woods, land.trees):
        x, y = m.xy.T
        assert not ((abs(x) < 6) & (y >= 500) & (y <= 1200)).any()
    assert sum(f.triangles for f in land.features) == land.town.triangles


def test_known_road_cuts_through_a_large_footprint(monkeypatch):
    small(monkeypatch)
    s = Plain(L.GRASS)
    s.add("building", "warehouse", [(-50, 555), (50, 555), (50, 611), (-50, 611)])
    s.add("road", "primary", [(0, 0), (0, 800)])
    land = L.work_out(s, edge())
    assert land.town is None and not land.features


def test_clear_day_has_one_height_and_sun_term():
    import bpy
    from fresing_render.blender import outdoor_looks as looks
    from fresing_render.core import weather
    for eevee in (False, True):
        group = looks._far_haze_group(eevee)
        attrs = {n.attribute_name for n in group.nodes if n.type == 'ATTRIBUTE'}
        assert {weather.prop(k) for k in ('sun_az', 'sun_el', 'sun')} <= attrs
        assert looks.FAR_AWAY in attrs
        assert {n.aov_name for n in group.nodes if n.type == 'OUTPUT_AOV'} == {looks.FAR_PLACE, looks.FAR_COVER}
        assert sum(n.bl_idname == "ShaderNodeBsdfRayPortal" for n in group.nodes) == int(not eevee)
        assert not any(n.type == 'TEX_COORD' for n in group.nodes)
        assert group.name in bpy.data.node_groups


def test_parcel_follows_its_own_colour_and_stops_at_its_bank():
    from fresing_render.core import place_far_town as town
    s, b = Plain(L.CROPS), edge()
    b.colour[b.xy[:, 0] > 0] = (.05, .18, .04)
    s.add('land', 'farmland', [(50, 450), (250, 450), (250, 780), (50, 780)])
    s.add('water', 'pond', [(120, 650), (175, 650), (175, 700), (120, 700)])
    plan = town.District(s, b)
    rays = L.Rays(b.rect)
    pic = np.zeros((256, 512, 4), dtype=np.uint8)
    plan.paint(pic, rays)
    x, y, _ = rays.at(*np.meshgrid((np.arange(512)+.5)/512, (np.arange(256)+.5)/256))
    inside = (x > 75) & (x < 225) & (y > 535) & (y < 610)
    assert inside.any() and (pic[inside, 1] > pic[inside, 0]).all()
    pond = (x > 125) & (x < 170) & (y > 660) & (y < 690)
    assert pond.any() and (pic[pond, 3] == 255).all()
    assert not pic[y > 820].any()


def test_straight_line_leaves_twice_and_marks_survive_bends():
    s = Plain()
    s.add('road', 'primary', [(0, 0), (600, 0), (600, 100), (0, 100), (-650, 100)])
    records = L.crossings(s, edge())
    assert len(records) == 3 and len(set(r.id for r in records)) == 3
    assert np.allclose(records[0].line, records[1].line[::-1], atol=1e-4)
    assert records[0].phase == pytest.approx(4, abs=.0001)
    assert records[2].phase == pytest.approx(0, abs=.0001) or records[2].phase == pytest.approx(12, abs=.0001)


def test_damp_tint_stops_but_the_water_does_not(monkeypatch):
    from fresing_render.core import ground_looks
    x, y = np.array([4., 4.]), np.array([610., 930.])
    d = y - 500
    s = Plain(L.GRASS)
    def sample(damp):
        monkeypatch.setattr(ground_looks, 'vary', lambda x, y: np.tile([0., damp, .5, 0.], (len(x), 1)))
        return L._colours(s, x, y, d, False)
    dry, _ = sample(0.)
    damp, _ = sample(1.)
    assert (damp[0] < dry[0]).all() and np.array_equal(damp[1], dry[1])
    s.cover = L.WATER
    assert np.array_equal(sample(0.)[0], sample(1.)[0]) and sample(1.)[1].all()


def test_marked_bank_and_road_from_the_joint_take_precedence():
    from dataclasses import replace
    from fresing_render.core import place_far_town as town
    s, b = Plain(), edge()
    s.add('water', 'canal', [(-17, 430), (17, 430), (17, 750), (-17, 750)])
    s.add('road', 'primary', [(50, 0), (50, 850)])
    s.map.incomplete = True
    bank, road = L.crossings(s, b)
    assert bank.end is None
    b.crossings = (replace(bank, line=((0., 500.), (-90., 680.))), replace(road, line=((50., 500.), (150., 850.))))
    plan = town.District(s, b)
    assert plan.blocked(np.array([-90., 150., 50.]), np.array([680., 850., 850.])).tolist() == [True, True, False]


def test_picture_size_and_landmarks_drive_the_four_bands(monkeypatch):
    from fresing_render.core.place_far_town import District
    s, b = Plain(), edge()
    district = District(s, b)
    x = np.linspace(-470, 470, 301)
    y = np.full_like(x, 1250.)
    assert (district.pixels(x, y, 65.) > district.pixels(x, y, 2.) * 30).all()
    assert np.ptp(district.pixels(x, y, 10.)) > 3.
    road = Plain()
    road.add('road', 'primary', [(0, 0), (0, 1600)])
    assert District(road, b).pixels(x, y, 10.)[150] > district.pixels(x, y, 10.)[150]
    small(monkeypatch)
    land = L.work_out(s, b)
    houses = [f for f in land.features if f.kind == 'house']
    assert {f.level for f in houses} == {0, 1, 2, 3}
    assert max(f.triangles for f in houses if f.level == 3) < min(f.triangles for f in houses if f.level == 0)
    assert land.triangles <= L.TRIANGLES


def test_field_margin_clumps_stop_at_a_mapped_field(monkeypatch):
    small(monkeypatch)
    s = Plain(L.CROPS)
    s.add('land', 'farmland', [(-1000, 0), (1000, 0), (1000, 1050), (-1000, 1050)])
    land = L.work_out(s, edge())
    assert land.trees and land.trees.triangles <= 3000
    assert (land.trees.xy[::18, 1] < 500.).all()
    assert land.triangles <= L.TRIANGLES
    town = L.work_out(Plain(), edge())
    assert all(f.triangles >= 36 for f in town.features if f.kind == "spire")
