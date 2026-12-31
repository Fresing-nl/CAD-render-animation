"""1018v1/v2, run from root with PYTHONPATH=. python count.py collect > rows.json, then python count.py rows.json."""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from fresing_render.core import building, building_draw as D, building_gen as G, building_rows as R, building_looks as L
from fresing_render.core.building_pieces import STEP, WHAT


def walks():
    styles = ('nl_thirties', 'gb_thirties', 'it_old_town', 'plain')
    for s, k in zip((*styles, 'plain', 'it_old_town'), ('row', 'semi', 'row', 'row', 'shop', 'shop')):
        street = R.street([(0, 0), (3000, 0)], 1018, {k: 1}, {s: 1}, width=9, sides=(1,))
        assert len(street.buildings) >= 200
        yield s+' '+k, street.buildings[:200]
    mixed = []
    for i in range(200):
        b = G.make('row row shop shop row shop flats row shop row'.split()[i%10], 1000+i, styles[i//10%4])
        if i%10 in (3, 5):
            b.plot.update(front=4.5, fence='none')
        mixed.append(b)
    yield 'mixed', mixed


def collect(b):
    draw = D.draw(b, 'close')
    m = draw.mesh
    mask = (m.tag == draw.slots.index('main/0')*STEP + WHAT['wall'])
    words = sorted({m.looks[i][1].split()[0] for i in np.unique(m.look[mask])})
    return dict(number=float(np.float32(draw.number)), looks={k: v.split()[0] for k, v in b.looks.items() if v},
                wall=words, own=m.triangles(), shared=max((p.pack.triangles() for p in draw.puts), default=0))


if __name__ == '__main__' and sys.argv[1] == 'collect':
    with ProcessPoolExecutor(2) as pool:
        for name, houses in walks():
            for row in pool.map(collect, houses):
                print(json.dumps([name, row]), flush=True)


def finishes(row):
    # The physical face is separate from the bed and its own material.
    wall = row['looks']['wall']
    lid = {'half_timber': 'render_smooth', 'stone_rubble': 'sill_stone', 'stone_ashlar': 'sill_stone'}.get(wall, wall)
    return (wall, L.finish(lid, row['number'])) if lid in row['wall'] else None


def repeats(name, houses, rows):
    x = 0.
    positions = []
    for b in houses:
        positions.append(x if name == 'mixed' else b.at[0])
        x += math.dist(*building.outline(b)[0][:2])
    if name == 'mixed':
        print('mixed total', round(positions[40], 2), round(x, 2))
    # This is a repeat of the construction. Separately check the shader's
    # actual single-precision input, including its large noise offset.
    current = [finishes(r) for r in rows]
    shifts = np.float32([r['number'] for r in rows]) * np.float32(1310.7)
    for i, pos in enumerate(positions):
        assert not any(shifts[i] == shifts[j] and pos-positions[j] <= 20 for j in range(i))
    for phase, keys in [('before', [r['looks']['wall'] for r in rows]), ('after', current)]:
        previous = {}
        first, adjacent, within = None, 0, 0
        for i, key in enumerate(keys):
            if key in previous:
                j = previous[key]
                gap = positions[i]-positions[j]
                if first is None:
                    first = round(positions[i], 2), round(gap, 2)
                adjacent += i == j + 1
                within += gap <= 30
            previous[key] = i
        print(phase, 'first (start, gap)', first, 'adjacent, within 30 m', adjacent, within)


def tally(rows):
    # v2 counts the specified family. For the close count require its drawing
    # on main/0 as well. Half-timber has plaster infill behind the beams.
    # A stone facing uses individual plain blocks over a continuous bed.
    assigned = {r['looks']['wall'] for r in rows}
    new = {kind for row in rows if (kind := finishes(row)) is not None}
    old = {wall for wall, finish in new}
    return (len(assigned), len(old), len(new)), sorted(new)


def report(path):
    data = {}
    with open(path) as src:
        for line in src:
            name, row = json.loads(line)
            data.setdefault(name, []).append(row)
    for name, rows in data.items():
        print(name, len(rows), 'assigned, emitted, finished', tally(rows[:40])[0], tally(rows),
              'max own/shared', max(r['own'] for r in rows), max(r['shared'] for r in rows))
    for key in ('wall', 'base', 'trim', 'roof', 'flat', 'frame', 'door', 'shutter', 'gutter', 'rail',
                'chimney', 'gable', 'ground'):
        if 'mixed' in data:
            def column(size):
                choices = [r['looks'][key] for r in data['mixed'][:size] if key in r['looks']]
                return len(set(choices)), len(choices)
            print(key, column(40), column(200))
    assert len(data) == 7 and all(len(rows) == 200 for rows in data.values())
    for name, houses in walks():
        rows = data[name]
        repeats(name, houses, rows)
        assert all(r['own'] <= 400000 and r['shared'] <= 40000 for r in rows)
        for size in (40, 200):
            (assigned, old, new), _ = tally(rows[:size])
            assert new >= 2*old and old == assigned


if __name__ == '__main__' and sys.argv[1] != 'collect':
    report(sys.argv[1])
