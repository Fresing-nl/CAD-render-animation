"""Public examples. Run with the same bpy environment as render.py."""
import sys
import time
import resource

import bpy
from render import draw, fresing_render, mesh, wb, OUT


def example(name):
    kind, _, setting = name.partition('-')
    t = int(setting or 50)
    swing = kind.startswith('swing')
    incline = kind in ('slope', 'running')
    layout = 'incline' if incline else 'lift'
    site = dict(kind='lock', id='L', s=100, layout=layout, length=28, width=5.3,
                setup=2, slider=t, drop=6 if incline else 11)
    eye, aim, lens = (134,-45,9), (99,0,0), 41
    if kind == 'entry':
        eye, aim, lens = (63,-1,1.8), (86,0,2.8), 32
    if kind == 'weight':
        eye, aim, lens = (92,-12,4), (96,-4,2), 36
    if incline:
        eye, aim, lens = (138,-53,18), (100,0,1.3), 34
    if kind == 'running':
        eye, aim, lens = (121,-12,-4), (108,0,-5), 36
    if swing:
        site = dict(kind='swing_bridge', id='B', s=100, setup=2, slider=t)
        eye, aim, lens = (79,-22,13), (103,0,1.3), 34
        if kind == 'swingarm':
            eye, aim, lens = (99,-17,3.05), (100,-5,2.4), 35
        if kind == 'swingring':
            eye, aim, lens = (96,7.92,1.14), (100,9.72,1.17), 35
    z = 0
    start = time.perf_counter()
    plan = wb.build('reach', [(0,0),(200,0)], {'width':14,'bank':'brick'},
                    level=z, items=[site], style='narrow', detail='near')
    assert not plan.notes
    # Surrounding field continues the two outer edges of the generated site.
    land = mesh.Mesh('Outside')
    first, last = plan.reaches[0][1], plan.reaches[-1][0]
    for sign in (-1, 1):
        for a,b,h,k in (plan.reaches if swing else (plan.reaches[0], plan.reaches[-1])):
            edge = 7+2.06+(1.6 if sign > 0 else 0)
            land.box('grass', (a+b)/2, sign*(edge+160), h-1.56, b-a, 320, 2)
        if swing:
            continue
        for u,v in ((-80,0),(280,-site['drop'])):
            land.box('grass', u, 0, v-1.56, 160, 650, 2)
        m = next(p for p in plan.pieces if p.name == 'L/bank')
        for f, look in zip(m.faces, m.looks):
            if look != 'grass' or len(f) != 4:
                continue
            p,q = sorted(m.vertices[list(f)], key=lambda pt: sign*pt[1])[-2:]
            if min(p[1]*sign,q[1]*sign) < 14:
                continue
            land.face('grass', p, q, (q[0],sign*300,q[2]), (p[0],sign*300,p[2]))
    if swing:
        for u in (-80,280):
            land.box('grass', u, 0, -1.56, 160, 650, 2)
    pieces = plan.pieces+[land]
    made = time.perf_counter()
    draw(name, pieces, eye, aim, 'noon', lens)
    print(name, sum(len(m.faces) for m in pieces), 'faces, make', round(made-start, 3),
          's, picture', round(time.perf_counter()-made, 3), 's, peak',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB,', (OUT/(name+'.jpg')).stat().st_size, 'bytes')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    for view in sys.argv[1:] or ('counter', 'entry-0', 'weight', 'slope', 'running'):
        example(view)
    fresing_render.unregister()
