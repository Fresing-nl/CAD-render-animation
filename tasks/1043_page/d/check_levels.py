"""Measure the generated pools at each whole setting. Run with PYTHONPATH=. from the root."""
from time import perf_counter

import numpy as np

from fresing_render.core import waterway_banks as wb


def check(layout, setup):
    stages = setup+1 if layout == 'staircase' else 1
    pools = dry = 0
    for t in range(101):
        site = dict(id='L', s=100, kind='lock', length=28, width=5.3, drop=6,
                    setup=setup, layout=layout, slider=t)
        plan = wb.build('reach', [(0, 0), (200, 0)], {'width': 14, 'bank': 'brick'},
                        level=8, items=[site], style='narrow', detail='far')
        assert not plan.notes, plan.notes
        parts = {m.name: m.vertices for m in plan.pieces}
        assert plan.level(0) == 8 and plan.level(200) == 2
        assert np.allclose(parts['L/inlet'][:, 2], 8) and np.allclose(parts['L/outlet'][:, 2], 2)
        for i in range(stages):
            # Each stage drains between 30 and 70 percent of its own turn.
            u = max(0, min(1, (t*stages-100*i-30)/40))
            z = 8-6*(i+3*u*u-2*u*u*u)/stages
            keys = ['L/pool' if i == 0 else f'L/step/{i}/pool']
            if layout == 'double':
                keys.append('L/parallel/pool')
            for key in keys:
                pool = parts[key]
                assert np.allclose(pool[:, 2], z, atol=1e-6, rtol=0), (layout, setup, t, i, z, pool)
                assert abs(plan.level(pool[:, 0].mean())-z) < 1e-6
                pools += 1
                if layout != 'incline':
                    continue
                run = 6*(3+setup)
                upper = 100-(28+run)/2
                assert abs(pool[:, 0].min()-(upper+run*(8-z)/6)) < 1e-5
                for a, b in [(upper, pool[:, 0].min()), (pool[:, 0].max(), 200-upper)]:
                    if b-a > 1e-6:
                        try:
                            plan.level((a+b)/2)
                        except ValueError:
                            dry += 1
                        else:
                            raise AssertionError((setup, a, b, t))
    return pools, dry


if __name__ == '__main__':
    start = perf_counter()
    for kind in ('single', 'double', 'staircase', 'lift', 'incline'):
        counts = [check(kind, setup) for setup in (1, 2, 3)]
        print(kind, np.sum(counts, axis=0), 'pool and dry checks')
    print(round(perf_counter()-start, 2), 'seconds')
