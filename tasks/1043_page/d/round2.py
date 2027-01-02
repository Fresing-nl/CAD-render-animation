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
    incline = kind in ('slope', 'running', 'inclined')
    layout = 'incline' if incline else 'lift'
    site = dict(kind='lock', id='L', s=100, layout=layout, length=28, width=5.3,
                setup=2, slider=t, drop=6 if incline else 11)
    eye, aim, lens = (137,-55,12), (100,0,-1), 39
    if kind == 'entry':
        eye, aim, lens = (63,-1,1.8), (86,0,2.8), 32
    if kind == 'weight':
        eye, aim, lens = (96,-15,2.4), (96,-5,2.5), 33
    if incline:
        eye, aim, lens = (131,-65,22), (100,0,-3), 35
    if kind == 'running':
        eye, aim, lens = (120,-12,-7.2), (109,0,-8), 34
    if swing:
        site = dict(kind='swing_bridge', id='B', s=100, setup=2, slider=t)
        eye, aim, lens = (79,-22,13), (103,0,1.3), 34
        if kind == 'swingarm':
            eye, aim, lens = (99,-17,3.05), (100,-5,2.4), 35
        if kind == 'swingring':
            eye, aim, lens = (97.1,8.2,1.14), (100,9.74,1.17), 32
    if kind in ('avenue','keeper','quay','pound'):
        site.update(layout='single', drop=1.8, length=42)
        eye, aim, lens = (135,-56,48), (100,5,0), 39
        if kind == 'keeper':
            eye, aim, lens = (96,12.4,2.15), (84,19.5,2), 32
        if kind == 'quay':
            eye, aim, lens = (23,3.8,1.55), (31,6.6,.64), 31
        if kind == 'pound':
            eye, aim, lens = (132,-9,6.5), (109,0,-.7), 36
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
        _,a,b,_,edge,outer,start_x,end_x,hi,lo,_ = plan.sites[0]
        for u,v,h,k in ((first,start_x,hi,hi),(start_x,end_x,hi,lo),(end_x,last,lo,lo)):
            if v > u:
                land.face('grass', *[(u,sign*outer,h),(v,sign*outer,k),
                                     (v,sign*330,k-.4),(u,sign*330,h-.4)][::sign])
    if swing:
        for u in (-80,280):
            land.box('grass', u, 0, -1.56, 160, 650, 2)
    pieces = plan.pieces+[land]
    made = time.perf_counter()
    weather = 'grey' if kind in ('swingring','entry') else 'morning' if kind in ('keeper','running') else 'noon'
    draw(name, pieces, eye, aim, weather, lens, plan.trees)
    print(name, sum(len(m.faces) for m in pieces), 'faces, make', round(made-start, 3),
          's, picture', round(time.perf_counter()-made, 3), 's, peak',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB,', (OUT/(name+'.jpg')).stat().st_size, 'bytes')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    for view in sys.argv[1:] or ('vertical', 'entry-0', 'weight', 'inclined', 'running', 'avenue',
                              'keeper', 'quay', 'swing-0', 'swing-60', 'swing-100', 'swingring-100',
                              'swingarm-25', 'pound-0', 'pound-50', 'pound-100'):
        example(view)
    fresing_render.unregister()
