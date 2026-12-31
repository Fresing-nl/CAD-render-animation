"""1018x – count the choices on the actual buildings, before and after a file."""
import json

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_gen as G
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST
from fresing_render.core import building_twins as T


def test_separate_gardens_and_doors_on_a_shared_row():
    bs = R.row(4, 'row', 'nl_thirties', count=12)
    assert len(bs) == 12
    for a, b in zip(bs, bs[1:]):
        assert a.plot['fence'] != b.plot['fence']
        assert ST.piece(a, 'D')['over'] != ST.piece(b, 'D')['over']
        assert ST.piece(a, 'W') == ST.piece(b, 'W')
        assert a.parts[0].roof.pitch == b.parts[0].roof.pitch


def _copies(number=1000, kind='shop', n=2):
    out = []
    for i in range(n):
        b = G.make(kind, number, 'nl_thirties')
        b.at = [8.*i, 0.]
        b.plot.update(front=4.5, fence='none')
        out.append(b)
    return out


def _data(b):
    return json.dumps(B.to_data(b), sort_keys=True)


def test_open_boundary_both_sides_corner_and_fixed_context():
    import math

    for d, angle in [(29.999, 180), (30, 180), (30.001, 180), (20, 90)]:
        a, b = _copies()
        width = math.dist(*b.parts[0].outline[:2])
        b.at = [width, d] if angle == 180 else [width/2, d-width/2]
        b.turn = angle
        b.level = 50
        b.looks['wall'] = 'brick red'
        b.name = 'Changed'
        assert T.describe(a) == T.describe(b)
        found = T.plan([a, b], fixed=[a, b])
        assert bool(found) == (d < 30)
        if found:
            assert len(found) == 1 and found[0].family == 'front'
            assert found[0].metres == pytest.approx(d)
            assert 'fixed' in found[0].reason
        old = _data(b)
        assert not T.plan([b, a], fixed=[b])
        assert _data(b) == old
        assert (T.describe(a) != T.describe(b)) == (d < 30)


def test_occupied_terraces_reach_the_drawn_front_and_survive_a_file():
    from fresing_render.core import building_draw as D

    bs = _copies(n=6)
    assert len({str(T.describe(b)) for b in bs}) == 1
    issues = T.plan(bs, runs=[bs])
    assert not any(i.family == 'terrace' for i in issues)
    seen = []
    for b in bs:
        saved = B.from_data(json.loads(_data(b)))
        assert T.describe(saved) == T.describe(b)
        d = D.draw(saved, 'close')
        terraces = [p for p in d.puts if p.key[0] == 'life/terrace']
        assert len(terraces) == 1 and terraces[0].key[3] % 5
        seen.append(d.slots[terraces[0].tag // 64])
        assert saved.plot == {'front': 4.5, 'fence': 'none'}
        assert G.whole(saved) == G.whole(b)
    assert seen == seen[:2]*3 and seen[0] != seen[1]


def test_neighbour_past_radius_and_layer_only_exception():

    a, b = _copies()
    b.at = [55, 0]
    issues = T.plan([a, b], runs=[[a, b]], groups=[(['terrace'], [a, b])])
    assert any(i.family == 'terrace' and i.intentional and i.metres == 55 for i in issues)
    assert not any(i.family in ('front', 'entrance') for i in issues)
    assert ST.piece(a, 'D')['over'] != ST.piece(b, 'D')['over']
    assert T.describe(a)['main', 0]['terrace'] == T.describe(b)['main', 0]['terrace']


def test_shared_row_is_not_the_next_row():

    bs = R.row(4, 'row', 'nl_thirties', count=2, plan=False)
    extra = B.from_data(json.loads(_data(bs[-1])))
    extra.made['design'] += 1
    extra.at[0] += 7
    bs.append(extra)
    issues = T.plan(bs, runs=[bs])
    assert {i.intentional for i in issues if i.family == 'roof'} == {False, True}
    assert [i for i in issues if i.intentional and i.family in ('entrance', 'fence')] == []


def test_a_fixed_point_at_the_far_end_and_an_exhausted_list():

    a, b, c = R.row(4, 'row', 'nl_thirties', count=3, plan=False)
    c = G.change(c, 'plot/fence', 'hedge')
    c = G.change(c, 'openings/D/over', 'porch')
    a = G.change(a, 'plot/fence', 'low wall')
    before = _data(c)
    found = T.plan([c, b, a], runs=[[a, b, c]], fixed=[c])
    assert _data(c) == before
    assert a.plot['fence'] == 'low wall'
    assert ST.piece(b, 'D')['over'] != 'porch'
    assert sum(i.family == 'fence' and not i.intentional for i in found) == 1
    assert all(i.here != i.other and i.reason for i in found)
    assert G.again(c).edits == c.edits


def test_a_seam_is_independent_of_tiles_and_submission_order():
    def planned(reverse):
        street1 = R.street([(-90, 0), (0, 0)], 8, kinds='row', styles='nl_thirties', sides=(1,), plan=False)
        street2 = R.street([(0, 0), (90, 0)], 9, kinds='row', styles='nl_thirties', sides=(1,), plan=False)
        shops = _copies(n=4)
        for b in shops:
            b.at[1] = -7
            b.turn = 180
        roads = [street1, street2]
        tiles = [shops[:2], shops[2:]]
        runs = [street1.runs[0][-1:] + street2.runs[0][:1], shops]
        if reverse:
            roads.reverse()
            tiles = [shops[::-1]]
            runs = [r[::-1] for r in runs[::-1]]
        notes = R.plan_area(roads, tiles, runs=runs)
        return [_data(b) for b in street1.buildings + street2.buildings + shops], notes
    assert planned(False) == planned(True)


def test_storey_keys_and_no_seed_or_paint_as_a_substitute():

    a, b = _copies(kind='row')
    b.openings['W'].w += .001
    b.looks['door'] = 'paint blue'
    assert T.describe(a) == T.describe(b)
    for ch in b.parts[0].walls[0].rows[1]:
        if ch in b.openings and b.openings[ch].kind == 'window':
            b = G.change(b, 'openings/'+ch+'/bars', 4)
    assert T.describe(a)['main', 0]['window 1'] != T.describe(b)['main', 0]['window 1']


def test_two_sides_and_closed_block():

    road = [(0, 0), (120, 0), (120, 70)]
    a, b = [R.street(road, 3, styles='it_old_town', kinds='row', sides=s) for s in [(1, -1), (-1, 1)]]
    assert len(a.runs) == 2 and a.repeats == b.repeats
    assert list(map(_data, a.buildings)) == list(map(_data, b.buildings))
    notes = []
    bs = R.block([(0, 0), (80, 0), (80, 55), (0, 55)], 9, style='it_old_town', repeats=notes)
    assert len(T.describe(bs[0])) >= 2
    assert notes
    assert {(i.here, i.other, i.family) for i in notes} == {
        (i.here, i.other, i.family) for i in T.plan(bs, runs=[bs+bs[:1]], audit=True)}


def test_settling_keeps_choices_and_an_old_file_stays_untouched():
    a, b = _copies()
    old = _data(a)
    T.plan([a, b], runs=[[a, b]], fixed=[a])
    assert _data(a) == old and b.made['shop_end']
    assert _data(B.from_data(json.loads(old))) == old
    assert T.describe(G.again(b, B.number_of(b))) == T.describe(b)
    width = b.parts[0].outline[1][0]
    beside = G.beside(b, [[(width, 0), (width+6, 0), (width+6, 9), (width, 9)]])
    assert beside.parts[0].walls[0].rows == b.parts[0].walls[0].rows
    assert ST.piece(beside, 'D') == ST.piece(b, 'D')


def test_shared_prototypes_never_escape_as_linked_houses():
    for style in ('nl_thirties', 'plain'):
        bs = R.row(4, 'row', style, count=8, plan=False)
        assert len({id(b.openings['D']) for b in bs}) == 8
        assert [B.number_of(b) for b in bs] == [R.own_number(4, i) for i in range(8)]
        assert all(G.whole(b) == G.whole(bs[i % 2]) for i, b in enumerate(bs))


def test_an_area_with_no_houses_and_bad_group_input():
    assert R.plan_area() == []
    a, b = _copies()
    with pytest.raises(B.BuildingError):
        T.plan([a], runs=[[a, b]])
    with pytest.raises(B.BuildingError):
        T.plan([a], groups=[(['paint'], [a])])


def test_a_fixed_half_keeps_its_shared_windows_on_the_other_half():
    a, b = R.row(4, 'row', 'nl_thirties', count=2, plan=False)
    c = B.from_data(json.loads(_data(b)))
    c.at[0] += 7
    c.made['design'] += 1
    old = _data(a), _data(c)
    issues = T.plan([c, b, a], runs=[[a, b, c]], fixed=[a, c])
    assert (_data(a), _data(c)) == old
    assert ST.piece(a, 'W') == ST.piece(b, 'W')
    assert any(i.family.startswith('window') and not i.intentional for i in issues)


def test_a_round_arch_already_has_the_top_light():
    a, b = _copies(kind='row')
    a = G.change(G.change(a, 'openings/D/head', 'round'), 'openings/D/over', 'none')
    b = G.change(G.change(b, 'openings/D/head', 'round'), 'openings/D/over', 'fanlight')
    assert T.describe(a) == T.describe(b)


def test_surveyed_plots_across_a_square_boundary_keep_their_edges():
    outline = [(0, 0), (7, 0), (7, 10), (0, 9)]
    a, b = [G.make('row', 5, 'nl_thirties', outline=outline, fronts=[0]) for _ in range(2)]
    a.at = [-7, 0]
    assert T.describe(a) == T.describe(b)
    fixed, ground = _data(a), G.whole(b)
    notes = R.plan_area(tiles=[[b], [a]], runs=[[a, b]], fixed=[a])
    assert _data(a) == fixed and G.whole(b) == ground
    assert T.describe(a) != T.describe(b)
    assert all(n.family not in ('front', 'entrance') for n in notes)
    assert any(n.family == 'roof' and n.metres == 7 for n in notes)
