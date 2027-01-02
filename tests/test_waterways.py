"""1035g. Invented canals only, distances in metres."""

SECS = 4      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import locks, waterway_banks as banks
from fresing_render.core import world_check as wc
from fresing_render.core.waterway_things import details
from fresing_render.core.waterway_things.mesh import LOOKS


def test_pounds_and_bridge():
    plan = banks.build('canal', [(0, 0), (600, 0)], {'waterway': 'canal', 'CEMT': 'Va'},
                       level=9, fall=4, items=[dict(id='second', s=420, kind='lock', drop=1),
                                               dict(id='first', s=130, kind='lock', drop=3)])
    assert [plan.bridge(s)['level'] for s in (0, 50, 230, 330, 540, 600)] == [9, 9, 6, 6, 5, 5]
    assert plan.bridge(250)['underside'] == 6 + plan.section.height
    assert plan.bridge(500, {'maxheight:marine': '4 m'})['underside'] == 9
    assert plan.ends[-1]['level'] == 5


def meshes(plan):
    return {m.name: m for m in plan.pieces}


def validate(plan):
    assert len(meshes(plan)) == len(plan.pieces) > 0
    for m in plan.pieces:
        assert len(m.looks) == len(m.faces) > 0
        assert np.isfinite(m.vertices).all(), m.name
        assert min(map(min, m.faces)) >= 0 and max(map(max, m.faces)) < len(m.vertices)
        assert set(m.looks) <= set(LOOKS)
        abc = m.vertices[[f[:3] for f in m.faces]]
        normals = np.cross(abc[:, 1]-abc[:, 0], abc[:, 2]-abc[:, 0])
        assert (np.linalg.norm(normals, axis=1) > 1e-10).all(), m.name


@pytest.mark.parametrize('size', locks.SIZES)
def test_slider(size):
    levels = []
    for slider in range(101):
        s = locks.cycle(8., 4., slider)
        assert not s.upper or s.level == 8
        assert not s.lower or s.level == 4
        assert not s.paddle or not (s.upper or s.lower)
        assert 4 <= s.level <= 8
        levels.append(s.level)
    assert levels == sorted(levels, reverse=True)
    assert levels[50] == 6
    centres = []
    for slider in (0, 10, 25, 50, 90, 100):
        p = banks.build('a', [(0, 0), (400, 0)], {'width': 40}, level=8, detail='near',
                        items=[dict(id='gate', kind='lock', s=200, size=size, slider=slider, drop=4)])
        validate(p)
        groups = meshes(p)
        assert not p.notes
        for key, z in [('inlet', 8), ('pool', levels[slider]), ('outlet', 4)]:
            assert np.allclose(groups['gate/'+key].vertices[:, 2], z)
        centres.append([min(abs(groups['gate/'+k].vertices[:, 1])) for k in ('upper', 'lower')])
        assert p.level(200) == levels[slider]
    assert centres[0][0] > .7 and centres[0][1] < .1
    assert centres[-1][1] > .7 and centres[-1][0] < .1


@pytest.mark.parametrize('style', banks.STYLES)
def test_banks(style):
    counts = []
    for detail in ('near', 'normal', 'far'):
        p = banks.build('line', [(3, 5), (28, 5), (51, 9)], {}, detail=detail, style=style)
        validate(p)
        looks = set().union(*(set(m.looks) for m in p.pieces))
        assert {'algae', 'wet', 'water'} <= looks
        assert np.allclose(p.ends[0]['direction'], (-1, 0))
        assert np.linalg.norm(np.subtract(*p.ends[-1]['line'])) == pytest.approx(p.section.width)
        counts.append(sum(len(m.faces) for m in p.pieces))
    assert counts[0] > counts[-1] and counts == sorted(counts, reverse=True)


def test_items_change_move_delete_rebuild():
    items = [dict(kind=k, s=(i+1)*20, id=k) for i, k in enumerate(details.KINDS)]

    def made(edits):
        plan = banks.build('w', [(0, 0), (500, 0)], {}, items=items, edits=edits, detail='near')
        validate(plan)
        assert not plan.notes
        return meshes(plan)

    a = made({})
    assert a.keys() >= details.KINDS.keys()
    edits = {'pump': {'deleted': True}, 'buoy': {'s': 24}, 'light': {'move': [0, 2, 0]},
             'daymark': {'look': 'red'}, 'w/start/left': {'deleted': True}}
    b = made(edits)
    items.reverse()
    c = made(edits)
    assert 'pump' not in b and 'w/start/left' not in b
    assert np.allclose(b['buoy'].vertices-a['buoy'].vertices, [4, 0, 0])
    assert np.allclose(b['light'].vertices-a['light'].vertices, [0, 2, 0])
    assert set(b['daymark'].looks) == {'red'}
    assert b.keys() == c.keys()
    for key in b:
        np.testing.assert_array_equal(b[key].vertices, c[key].vertices)


def test_maps_and_precedence():
    assert banks.section({}, 'GB').style == 'narrow'
    assert banks.section({}, 'NL').style == 'ring'
    assert banks.section({'start_date': '1680'}, 'NL').style == 'town'
    assert banks.section({'usage': 'irrigation'}, 'FR').style == 'irrigation'
    assert banks.section({'crop': 'rice'}, 'JP').style == 'rice'
    assert banks.section({'waterway': 'ditch'}, 'NL').style == 'polder'
    tags = {'waterway': 'river', 'width': '28 ft', 'depth': '185cm', 'cemt': 'IV'}
    s = banks.section(tags, 'FR')
    assert s.width == pytest.approx(8.5344)
    assert s.depth == 1.85 and s.height == 5.25 and 'depth' not in s.guesses
    assert s.style == 'river'
    p = banks.build('x', [(0, 0), (20, 0)], tags, fall=1, edits={'x': {'width': 30, 'bank': 'sheet'}})
    assert p.level(10) == -.5
    assert p.section.bank == 'sheet' and p.section.width == 30
    assert p.bridge(10)['underside'] == 4.75
    assert not p.bridge(10, {'maxheight:marine': '2,75 m'})['guess']
    assert banks.section({'CEMT': 'VIb'}).height == 9.1
    assert not banks.build('x', [(0, 0), (20, 0)], tags, edits={'x': {'deleted': True}}).pieces


def test_rejections():
    p = banks.build('x', [(0, 0), (0, 0), (100, 0)], {'width': 'nan', 'depth': '-3'},
                    items=[dict(kind='lock', id='lock', s=45), dict(kind='light', id='lamp', s=45),
                           dict(kind='lock', id='short', s=96), dict(kind='unknown', id='bad', s=10)])
    assert len(p.notes) == 3 and 'lock' in p.states
    assert set(p.section.guesses) >= {'width', 'depth'}
    for line in ([], [(1, 2), (1, 2)], [(1, 2), (np.inf, 1)], [(1, 1), (2, 1), (1, 1)]):
        with pytest.raises(ValueError):
            banks.build('x', line, {})
    with pytest.raises(ValueError):
        locks.cycle(2., 4., 10)


def test_0863a_map_lines():
    import test_nasty_maps as nasty
    seen = set()
    for name, (draw, ground) in nasty.MAPS.items():
        data = nasty.M.read(nasty.answer(draw))
        local = nasty.geo.Local(nasty.LAT, nasty.LON)
        for th in data.of('river'):
            if th.is_area:
                continue
            xy = np.column_stack(local.xy(*th.points.T))
            p = banks.build(th.id, xy, th.tags, detail='far')
            validate(p)
            seen.add(th.what)
    assert seen >= {'river', 'stream'}


@pytest.mark.parametrize('seed', range(20))
def test_world(seed):
    """20 random lines. Place the towpath at grade. Feed real mesh feet into 1020a."""
    rng = np.random.default_rng(seed)
    width = rng.uniform(8., 31.)
    x = np.arange(0., 201., 20.)
    y = rng.uniform(-1.5, 1.5, len(x))
    items = [dict(id=str(j), kind=k, s=j*31+rng.uniform(-3., 3.), side=rng.choice([-1, 1]))
             for j, k in enumerate(('post', 'light', 'daymark', 'kilometre', 'sign'), 1)]
    p = banks.build('w', np.column_stack((x, y)), {'width': width}, style='town', level=-1.42,
                    items=items, seed=seed)
    validate(p)
    assert not p.notes
    groups = meshes(p)
    rows = []
    for item in items:
        m = groups[item['id']]
        foot = m.vertices[np.isclose(m.vertices[:, 2], m.vertices[:, 2].min())].mean(axis=0)
        rows.append(wc.Piece(m.name, 'post', tuple(foot), height=m.vertices[:, 2].max(), radius=.2))
    road_y = width/2+6
    rows.append(wc.Piece('lane', 'road', line=((0., road_y, 0.), (200., road_y, 0.)), width=4.))
    water = groups['w/start/water']
    for i, (face, look) in enumerate(zip(water.faces, water.looks)):
        if look == 'water':
            outline = tuple(map(tuple, water.vertices[list(face), :2]))
            rows.append(wc.Piece('pool'+str(i), 'water', at=(0, 0, -1.42), outline=outline))
    faults = {'street', 'water', 'overlap', 'floating', 'buried', 'coplanar'}
    assert not [f for f in wc.check(pieces=rows) if f.code in faults]
    assert any(f.code == 'overlap' for f in wc.check(pieces=rows+[wc.Piece('bad', 'post', rows[0].at)]))


def test_mapped_lock_and_spillway_do_not_cut_opposite_bank():
    water = {'waterway': 'canal', 'width': '14', 'CEMT': '1'}
    lock = dict(id='w7', s=60, tags={'lock': 'yes', 'length': '39 m', 'width': '5.2', 'lock:height': '125 cm'})
    p = banks.build('canal', [(0, 0), (60, 0), (120, 0)], water, level=8, items=[lock])
    assert p.states['w7'].low == 6.75 and p.guesses['w7'] == ('size',)
    assert p.section.cemt == 'I'
    groups = meshes(p)
    assert np.ptp(groups['w7/pool'].vertices[:, 1]) == pytest.approx(5.2)
    for side in ('inlet', 'outlet'):
        surface = groups['w7/'+side].vertices
        assert surface[:, 1].max() == 7
        assert surface[:, 1].min() > -7
    assert groups['w7/weir'].vertices[:, 1].min() <= -7
    changed = banks.build('canal', [(0, 0), (120, 0)], water, level=8, items=[lock],
                          edits={'w7': {'drop': 2., 'weir': False, 'slider': 100}})
    assert changed.level(60) == 6
    assert 'w7/weir' not in meshes(changed)
    assert np.ptp(meshes(changed)['w7/outlet'].vertices[:, 1]) == 14


def test_cross_channel_works_reserve_both_sides():
    p = banks.build('stream', [(0, 0), (100, 0)], {'waterway': 'drain'},
                    items=[dict(id='gate', s=12, tags={'waterway': 'sluice_gate'}),
                           dict(id='mark', s=12.3, kind='daymark', side=-1)])
    assert 'gate' in meshes(p) and 'mark' not in meshes(p)
    assert len(p.notes) == 1


def test_lock_stays_square_before_a_bend():
    p = banks.build('a', [(0, 0), (80, 0), (100, 8)], {}, style='narrow',
                    items=[dict(id='l', s=40, kind='lock')])
    inlet = meshes(p)['l/inlet'].vertices
    assert np.allclose(inlet[[0, 3, 4, 7], 0], 25)


def test_shallow_ditch_can_take_a_siphon():
    p = banks.build('a', [(0, 0), (12, 0)], {'waterway': 'ditch', 'width': '1.04'},
                    items=[dict(id='pipe', kind='siphon', s=6)])
    assert not p.notes
    validate(p)
    assert meshes(p)['pipe'].vertices[:, 2].min() < -p.section.depth


def test_bank_choice_and_berth_details():
    assert banks.section({'start_date': '1970'}, 'NL', 'ship').bank == 'asphalt'
    for bank in ('asphalt', 'brick', 'timber', 'concrete', 'sheet', 'gabion', 'reed', 'stone'):
        counts = []
        for setup in (1, 2, 3):
            p = banks.build('c', [(0, 0), (19, 0)], {'bank': 'reed', 'setup': str(setup)},
                            country='NL', detail='near', edits={'c': {'bank': bank}})
            assert p.section.bank == bank
            validate(p)
            groups = meshes(p)
            for part in ('ladder', 'ring', 'bollard', 'fender', 'board', 'grate'):
                assert 'c/start/left/0/'+part in groups
            counts.append(sum(len(m.faces) for m in p.pieces))
        assert len(set(counts)) == 3


def test_lock_layouts_and_motion():
    for layout in ('single', 'double', 'staircase', 'lift', 'incline'):
        for setup in (1, 2, 3):
            gate = ('guillotine', 'sector', 'rolling')[setup-1]
            for t in (0, 50, 100):
                item = dict(kind='lock', id='L', s=130, layout=layout, setup=setup, slider=t,
                            gate=gate, drop=6, ponds=setup if layout == 'single' else 0)
                p = banks.build('a', [(0, 0), (260, 0)], {'width': 18}, level=8, items=[item])
                assert not p.notes
                validate(p)
                parts = meshes(p)
                assert p.ends[-1]['level'] == 2
                assert 'L/sill' in parts
                if layout == 'single':
                    assert f'L/pond/{setup-1}' in parts
                    assert 'L/'+gate in parts
                if layout == 'double':
                    assert 'L/parallel/pool' in parts
                if layout == 'staircase':
                    assert f'L/step/{setup}/pool' in parts
                if layout in ('lift', 'incline'):
                    assert np.allclose(parts['L/pool'].vertices[:, 2], 8-.06*t)
                    assert 'L/tray' in parts


def test_civil_works_and_crossings():
    for kind in ('weir', 'siphon', 'aqueduct', 'pump', 'swing_bridge', 'lift_bridge',
                 'basin', 'marina', 'boathouse', 'culvert', 'sluice'):
        counts = []
        for setup in range(1, 4):
            def scene(t):
                p = banks.build('c', [(0, 0), (90, 0)], {'width': 14}, level=1,
                                items=[dict(id='x', s=45, kind=kind, drop=.7, setup=setup, slider=t)])
                validate(p)
                assert not p.notes
                if kind == 'weir':
                    assert p.ends[-1]['level'] == pytest.approx(.3)
                return meshes(p)['x']
            m = scene(0)
            counts.append(len(m.faces))
            if kind in ('swing_bridge', 'lift_bridge', 'sluice', 'boathouse', 'pump'):
                opened = scene(100)
                assert not np.array_equal(m.vertices, opened.vertices)
        assert len(set(counts)) == 3, kind


def test_sheet_fold_at_end_of_aqueduct_approach():
    p = banks.build('c', [(0, 0), (90, 0)], {'width': 10, 'bank':'sheet'}, detail='near',
                    items=[dict(id='site', s=45, kind='aqueduct', setup=2)])
    validate(p)
    assert 'site' in meshes(p)


def test_persistent_canal_choices_in_joined_place():
    import sys
    from pathlib import Path
    from fresing_render.core import place_details as D, place_fit
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tasks/1035/z'))
    try:
        import views
    finally:
        sys.path.pop(0)
    pl = views.square('canal', 240)
    key = next(t.id for t in pl.raw.map.things if t.what == 'canal')
    additions = [dict(id='inner', s=95, kind='marina', setup=1)]
    edits = {key: {'items': additions, 'detail': 'near'}, 'inner': {'setup': 3}}
    rd = place_fit.work_out(lambda: pl, details=D.Options(frozenset({'canals','seams'}), edits=edits))
    plan, = rd.details.canals.values()
    assert 'inner' in meshes(plan)
    assert any(p.name.endswith('/ladder') for p in plan.pieces)
    assert np.ptp(meshes(plan)['inner'].vertices[:, 1]) > 33
    assert np.isfinite(rd.details.t.base).all()


def test_gate_axes_and_class_envelopes():
    for key, beam in zip(locks.LENGTHS, (5.05, 6.6, 8.2, 9.5, 11.4, 11.4, 22.8, 22.8, 22.8, 34.2)):
        p = banks.build('canal', [(0, 0), (500, 0)], {'CEMT': key}, detail='far',
                        items=[dict(id='L', kind='lock', s=250)])
        pool = meshes(p)['L/pool'].vertices
        assert np.ptp(pool[:, 1]) > beam
        assert np.ptp(pool[pool[:, 1] > 0, 0]) == pytest.approx(locks.LENGTHS[key])
    for gate in ('rolling', 'guillotine', 'sector', 'mitre'):
        def group(t):
            p = banks.build('c', [(0, 0), (120, 0)], {}, level=3, items=[
                dict(id='L', s=60, tags={'lock':'yes', 'gate':'mitre'})],
                edits={'L': {'gate': gate, 'slider': t, 'drop': 2, 'gear': 'hydraulic'}})
            return meshes(p)
        high, mid, low = map(group, (0, 50, 100))
        for end, shut, opened in (('upper', low, high), ('lower', high, low)):
            name = 'L/'+end
            np.testing.assert_array_equal(shut[name].vertices, mid[name].vertices)
            v = opened[name].vertices
            if gate == 'guillotine':
                assert v[:, 2].min() > 3
            else:
                assert np.abs(v[:, 1]).min() > 1.8
        assert all(np.allclose(m['L/pool'].vertices[:, 2], h)
                   for m, h in zip((high, mid, low), (3, 2, 1)))


def transport(layout, slider, **kw):
    site = dict(id='L', s=100, kind='lock', length=28, width=5.3, drop=6,
                layout=layout, slider=slider, **kw)
    plan = banks.build('c', [(0, 0), (200, 0)], {'width': 14}, level=8,
                       style='narrow', items=[site])
    assert not plan.notes
    validate(plan)
    return plan, meshes(plan)


def test_weight_runs_against_the_trough():
    for layout in ('lift', 'incline'):
        high, low = [transport(layout, t)[1] for t in (0, 100)]
        assert np.allclose(low['L/tray'].vertices[:, 2]-high['L/tray'].vertices[:, 2], -6)
        delta = low['L/weights'].vertices-high['L/weights'].vertices
        assert np.allclose(delta[:, 2], 6)
        assert np.allclose(delta[:, 0], -30 if layout == 'incline' else 0)
        for key in ('guides', 'hall', 'aqueduct'):
            np.testing.assert_array_equal(low['L/'+key].vertices, high['L/'+key].vertices)


def test_dry_incline_and_level_at_both_doors():
    for t in (0, 10, 30, 42, 50, 62, 70, 90, 100):
        p, parts = transport('incline', t)
        pool = parts['L/pool'].vertices
        st = p.states['L']
        a, b = min(pool[:, 0]), max(pool[:, 0])
        assert b-a == pytest.approx(28)
        assert p.level((a+b)/2) == st.level
        assert np.allclose(pool[:, 2], st.level)
        for end, lip, z in ((a, 71, 8), (b, 129, 2)):
            assert p.level(lip) == z
            if abs(end-lip) > .001:
                with pytest.raises(ValueError):
                    p.level((lip+end)/2)
        assert p.level(0) == 8 and p.level(200) == 2


def opening(t, side):
    site = dict(id='B', s=60, kind='swing_bridge', setup=2, slider=t, side=side)
    plan = banks.build('a', [(0,0), (120,0)], {'width':12}, level=1, items=[site])
    validate(plan)
    return meshes(plan)


@pytest.mark.parametrize('side', [-1, 1])
def test_swing_supports_and_interlock(side):
    shut, stopped, released, turning, clear = [opening(t, side) for t in (0, 15, 25, 55, 100)]
    for key in ('bearing', 'rollers', 'fenders', 'approaches'):
        np.testing.assert_array_equal(shut['B/'+key].vertices, clear['B/'+key].vertices)
    np.testing.assert_array_equal(shut['B'].vertices, released['B'].vertices)
    np.testing.assert_array_equal(shut['B/wedges'].vertices, stopped['B/wedges'].vertices)
    assert not np.array_equal(shut['B/wedges'].vertices, released['B/wedges'].vertices)
    assert not np.array_equal(shut['B/arms'].vertices, stopped['B/arms'].vertices)
    np.testing.assert_array_equal(stopped['B/arms'].vertices, clear['B/arms'].vertices)
    assert min(side*clear['B'].vertices[:, 1]) > 6
    assert np.ptp(turning['B'].vertices[:, 0]) > np.ptp(shut['B'].vertices[:, 0])
    assert 'go' in shut['B/lamps'].looks and 'stop' in turning['B/lamps'].looks


def test_swing_joint_around_both_ends():
    from fresing_render.core.waterway_things import swing
    parts = opening(0, 1)
    _, pivot, heel, nose = swing.dimensions(banks.section({'width': 12}), 2)
    for name, gap in (('B', 0), ('B/approaches', .06)):
        points = parts[name].vertices[:, :2]-[60, pivot]
        radius = np.linalg.norm(points, axis=1)
        for end in (heel, nose):
            assert np.count_nonzero(np.isclose(radius, end+gap)) >= 25


def test_lock_grounds_do_not_move_with_water():
    for layout in ('single','staircase','incline','lift'):
        p, high = transport(layout, 0)
        q, low = transport(layout, 100)
        assert p.trees == q.trees and len(p.trees) > 10
        assert p.sites == q.sites
        for key in ('path','keeper','pales','slope','lamps','bank'):
            np.testing.assert_array_equal(high['L/'+key].vertices, low['L/'+key].vertices)
        assert min(high['L/path'].vertices[:,2]) < 2.5
        assert max(high['L/path'].vertices[:,2]) > 8.4


def test_staircase_levels_for_each_pool():
    for slider in (0, 15, 33, 50, 67, 82, 100):
        p, groups = transport('staircase', slider, setup=2)
        for i in range(3):
            s = locks.cycle(8-2*i, 6-2*i, min(100,max(0,3*slider-i*100)))
            key = 'L/pool' if not i else f'L/step/{i}/pool'
            assert np.allclose(groups[key].vertices[:,2],s.level)
            assert p.level(72+i*28) == s.level
        assert p.level(0) == 8 and p.level(200) == 2


def test_joined_lift_cut_and_avenue():
    import sys
    from pathlib import Path
    from fresing_render.core import place_details as D, place_fit
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tasks/1035/z'))
    try:
        import views
    finally:
        sys.path.pop(0)
    pl = views.square('canal', 240)
    key = next(t.id for t in pl.raw.map.things if t.what == 'canal')
    additions = [dict(id='L', s=100, kind='lock', length=28, width=5.3, layout='incline', drop=6)]
    options = D.Options(frozenset({'canals','green','seams'}), month=10, edits={key:{'items':additions}})
    rd = place_fit.work_out(lambda: pl, details=options)
    p, = rd.details.canals.values()
    assert p.trees and all(row['month']==10 and row in rd.details.green for row in p.trees)
    m = meshes(p)
    t = rd.details.t
    for name in ('L/pool', 'L/outlet', 'L/inlet', 'L/guides'):
        points = m[name].vertices
        x,y = points[:,:2].mean(axis=0)
        assert t.height(x,y) < points[:,2].mean()
    assert np.isfinite(t.h).all()
