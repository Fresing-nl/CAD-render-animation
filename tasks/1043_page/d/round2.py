"""Public examples. Run with the same bpy environment as render.py."""
import sys
import random
import numpy as np
import time
import resource

import bpy
from render import draw, fresing_render, mesh, wb, OUT
from fresing_render.core import green_plan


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
        eye, aim, lens = (96,-17.5,1.7), (96,-5,1), 32
    if incline:
        eye, aim, lens = (131,-65,33), (100,0,-3), 35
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
            eye, aim, lens = (91,13.4,2.05), (80,21.5,2.1), 32
        if kind == 'quay':
            eye, aim, lens = (26,4.3,.96), (31,6.98,.49), 33
        if kind == 'pound':
            eye, aim, lens = (131,4.4,6.4), (115,0,-.7), 37
    z = 0
    start = time.perf_counter()
    plan = wb.build('reach', [(0,0),(200,0)], {'width':14,'bank':'brick'},
                    level=z, items=[site], style='narrow', detail='near')
    assert not plan.notes
    # Surrounding field continues the two outer edges of the generated site.
    land = mesh.Mesh('Outside')
    first, last = plan.reaches[0][1], plan.reaches[-1][0]
    # A distant wood beyond the plot, on the same grade as the two fields.
    trees = list(plan.trees)
    rng = random.Random(56)
    def field(x):
        if swing:
            return .44
        site_grade = plan.sites[0]
        return np.interp(x, (site_grade.start,site_grade.end), (site_grade.high,site_grade.low))
    for sign in (-1, 1):
        for i in range(108):
            x = rng.uniform(-60,260)
            y = sign*rng.uniform(48,85)
            row = green_plan.from_key(f'green:beech:{i%3}:FAR:trees:6')
            row.update(place=[x,y,field(x)-.19], size=[1,1,rng.uniform(8,19)], turn=rng.random()*6)
            trees.append(row)
        for i in range(36):
            x = (225 if sign > 0 else -25)+rng.uniform(-7,7)
            y = rng.uniform(-54,54)
            row = green_plan.from_key(f'green:oak:{i%3}:FAR:trees:6')
            row.update(place=[x,y,field(x)-.13], size=[1,1,rng.uniform(10,21)], turn=rng.random()*6)
            trees.append(row)
        for a,b,h,k in (plan.reaches if swing else (plan.reaches[0], plan.reaches[-1])):
            edge = 7+2.06+(1.6 if sign > 0 else 0)
            land.box('grass', (a+b)/2, sign*(edge+160), h-1.56, b-a, 320, 2)
        if swing:
            continue
        _,a,b,_,edge,outer,start_x,end_x,hi,lo,_ = plan.sites[0]
        for u,v,h,k in ((first,start_x,hi,hi),(start_x,end_x,hi,lo),(end_x,last,lo,lo)):
            if v > u:
                land.face('grass', *[(u,sign*outer,h),(v,sign*outer,k),
                                     (v,sign*330,k-.4),(u,sign*330,h-.4)][::sign])
    for u in (-80,280):
        land.box('grass', u, 0, field(u)-2.02, 160, 650, 2)
    if swing:
        # The task ends at the ramp toes. Continue the sample road to the wood.
        from fresing_render.core.waterway_things.swing import dimensions
        half, offset, heel, nose = dimensions(plan.section, site['setup'])
        for side, toe in ((-1, nose-offset+16), (1, offset+heel+16)):
            land.box('asphalt', 100, side*(toe+12), .425, 2*half, 24, .07)
    pieces = plan.pieces+[land]
    made = time.perf_counter()
    weather = 'grey' if kind in ('swingring','entry') else 'morning' if kind in ('keeper','running') else 'noon'
    draw(name, pieces, eye, aim, weather, lens, trees)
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
