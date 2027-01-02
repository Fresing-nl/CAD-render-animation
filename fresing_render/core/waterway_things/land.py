"""A towpath from one pound to the next, keeper's plot and avenue in canal coordinates."""
import math
import random
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np

from . import details
from .mesh import LOOKS


class Site(NamedTuple):
    first: float
    a: float
    b: float
    last: float
    edge: float
    outer: float
    start: float
    end: float
    high: float
    low: float
    floor: float | None


def _append(m, vertices, faces, colours):
    # The road and fence drawers also pass through folded caps and frayed edges.
    # Exclude zero-area caps before they reach the indexed canal mesh.
    vertices = np.asarray(vertices)
    base = len(m.vertices)
    m.vertices.extend(vertices.tolist())
    if not len(faces):
        return
    abc = vertices[np.asarray([f[:3] for f in faces])]
    keep = np.linalg.norm(np.cross(abc[:,1]-abc[:,0], abc[:,2]-abc[:,0]), axis=1) > 1e-9
    for f, colour, ok in zip(faces, colours, keep):
        if ok:
            m.faces.append(tuple(int(i)+base for i in f))
            m.looks.append(colour if colour in LOOKS else 'gravel')


def _path(m, line, width, detail):
    from .. import ways_small
    tags = dict(highway='path', surface='gravel', width=width, cross_fall=0)
    out = ways_small.build([dict(id=m.name, line=line, tags=tags)], detail=detail)
    for part in out['pieces']:
        data = part['mesh']
        _append(m, data['verts'], data['faces'], data['materials'])


def _plot(make, x, y, h, detail):
    from .. import barrier_kinds, road_decks
    home = make('keeper')
    details.house(home, x, y, h, detail == 'near')
    home.box('gravel', x, y-2.95, h-.04, 1.36, 1.78, .074)
    if detail == 'far':
        return
    # Leave an opening aligned with the door.
    fence = make('pales')
    grid = SimpleNamespace(height=lambda u,v: u*0+h)
    no = {key:i for i,(key,*_) in enumerate(barrier_kinds.looks())}
    points = [(x+u,y+v) for u,v in ((-.86,-3.1),(-4,-3.1),(-4,3.2),(4,3.2),(4,-3.1),(.86,-3.1))]
    buf = road_decks.Mesh()
    barrier_kinds.draw(buf, no, grid, points, False, 'picket', .94, level='NORMAL')
    data = buf.arrays()
    faces = [*data['faces'], *data['tris']]
    _append(fence, data['co'], faces, ['white']*len(faces))


def _lamp(m, x, y, z):
    m.turned('iron', x, y, [(z-.12,.13),(z+.21,.13),(z+.33,.075),(z+4.18,.047)])
    m.rod('steel', (x,y,z+4.13), (x,y-.8,z+4.46), .051)
    m.box('iron', x, y-.91, z+4.38, .31, .68, .105, bevel=.068)
    m.box('white', x, y-.91, z+4.31, .27, .61, .075, bevel=.062)


def _trees(plan, name, positions, detail, month):
    from .. import green_plan
    rng = random.Random(name)
    for i, (x, y, z) in enumerate(positions):
        lod = 'FAR' if detail == 'far' else 'LIGHT'
        p = green_plan.from_key(f'green:plane:{i%4}:{lod}:trees:{month}')
        p.update(id=f'{name}/tree/{i}', place=[x,y,z], turn=rng.random()*math.tau,
                 size=[1,1,rng.uniform(6.6,10.2)])
        plan.trees.append(p)


def approach(plan, name, section, a, b, level, blocked, detail, month):
    """Continue the verge past the works. Leave room for the roads and swing."""
    if section.style in ('rice','french','venice') or b-a < 6:
        return
    rng = random.Random(f'{a}/{b}')
    positions = []
    for sign in (-1,1):
        path = section.path if sign == 1 or section.style == 'town' else 0
        edge = section.width/2+section.run+path+2.06
        for i in range(math.ceil((b-a)/7)):
            x = a+4+7*i+rng.uniform(-.7,.7)
            if x > b-3 or any(u-2 <= x <= v+2 for u,v in blocked):
                continue
            positions.append((x,sign*(edge-.7),level(x)+section.freeboard-.04))
    _trees(plan, name, positions, detail, month)


def lock(plan, make, item, state, detail, month):
    sec = plan.section
    first, last = item['start'], item['end']
    a, b = item['s']-item['span']/2, item['s']+item['span']/2
    w = item['width']/2
    if item['layout'] == 'double':
        w = 2*w+1.5
    moving = item['layout'] in ('incline','lift')
    high, low = state.high+sec.freeboard, state.low+sec.freeboard
    # The fixed earth must not change with the slider. The terrace at the
    # upper landing is long enough for the house even on a short chamber.
    edge = max(w+3.7, sec.width/2+1.3)+7 if moving else max(
        sec.width/2+sec.path+sec.run+2.06, w+8., w+3.1+4*item['ponds'])
    floor = state.low-sec.depth-2
    if item['travel']:
        floor -= .96+item['length']*item['drop']/item['travel']
    start = a if moving else a+min(10.,(b-a)*.45)
    end = b if moving else last
    def grade(x):
        return high-(high-low)*min(1.,max(0.,(x-start)/(end-start)))

    earth = make('slope')
    top = edge+5
    outer = top+10
    lane = top+1.4
    hx = a-6 if moving else first+5
    _plot(make, hx, lane+4.6, high, detail)
    # Road approach and towpath builders use the same path mesh as mapped footways.
    line = [(x,lane,grade(x)+.026) for x in (first,start,end,last)]
    path = make('path')
    _path(path, line, 1.85, detail)
    # A short cross path at each abutment meets the existing waterside
    # track. Follow the splayed wall and the changing height of the shoulder.
    for sign, x, z in ((1,first,high),(-1,last,low)):
        u = x+sign*1.52
        invert = (floor if moving else high if sign > 0 else low+item['drop']/item['stages'])
        h = z+(invert-z)*1.52/(a-first)
        y = sec.width/2+1.28
        if moving:
            path.box('stone', (u+x)/2, (edge+y)/2, h-.1, abs(u-x), edge-y, z-h+.12)
            path.face('stone', (u,edge,h-.1), (u,top,z-.03), (u,top,z+.02), (u,edge,z+.02))
            h = z
        for r,s,lo,hi in ((y,edge,h,h),(edge,top,h,grade(u)),(top,lane-.87,grade(u),grade(u))):
            if s-r > .01:
                path.face('gravel', *[(x,r,z+.025),(u,r,lo+.025),(u,s,hi+.025),(x,s,z+.025)][::sign])
    positions = []
    n = item['stages']
    stations = [first, a, *[a+(b-a)*i/n for i in range(1,n)], b, last]
    stations = sorted(set(stations+[start,end]))
    for u,v in zip(stations, stations[1:]):
        if v-u < 1e-6:
            continue
        def inside(x):
            if moving:
                return float(np.interp(x, (first,a,b,last), (high,floor,floor,low)))
            j = min(n-1,max(0,int(((u+v)/2-a)*n/(b-a))))
            h = high-j*item['drop']/n
            return h-.013 if x <= b else low-.013
        for side in (-1,1):
            for r,s,h,k,l,m in ((edge,top,inside(u),inside(v),grade(u),grade(v)),
                                (top,outer,grade(u),grade(v),grade(u),grade(v))):
                earth.face('grass', *[(u,side*r,h),(v,side*r,k),(v,side*s,m),(u,side*s,l)][::side])
            if not moving and a < v < b and any(abs(v-(a+(b-a)*j/n)) < 1e-5 for j in range(1,n)):
                earth.face('stone', (v,side*edge,inside(v)), (v,side*edge,inside(v)-item['drop']/n),
                           (v,side*top,grade(v)))
    rng = random.Random(earth.name)
    for side in (-1,1):
        for x in np.arange(first+4,last-2,6.6):
            x += rng.uniform(-.6,.6)
            if side > 0 and abs(x-hx) < 7:
                continue
            positions.append((x,side*(lane+3+rng.uniform(-.45,.65)),grade(x)-.02))
    _trees(plan, earth.name, positions, detail, month)
    if detail != 'far':
        lamps = make('lamps')
        for x in np.arange(first+2,last-1,15):
            _lamp(lamps, x, lane-1.28, grade(x))
        if moving:
            for d, x, h in ((-1,first+1.1,high),(1,last-1.1,low)):
                y = sec.width/2+.63+(w-sec.width/2)*1.1/(a-first)
                sign = make('sign'+str(d))
                sign.turned('iron', x, y, [(h,.055),(h+1.91,.055)])
                sign.box('blue', x,y,h+1,.11,.73,.77)
                sign.box('white', x,y,h+1.32,.13,.62,.12)
                sign.rod('go' if (state.upper if d<0 else state.lower)==1 else 'stop',
                         (x,y,h+1.97),(x+.18*d,y,h+1.97),.14,12)
    plan.sites.append(Site(first,a,b,last,edge,outer,start,end,high,low,floor if moving else None))


def fit(plan, along, dist, grade, weight, off, step):
    """Keep the original terrain under the lining, including the low pound and dry pit."""
    sec = plan.section
    # The centre of the old map river can be higher than the new downstream water.
    for a,b,h,k in plan.reaches:
        inside = (a <= along) & (along <= b) & (dist <= sec.width/2+step)
        grade[inside] = np.interp(along[inside], (a,b), (h,k))-sec.depth
        weight[inside] = 1.
    for first,a,b,last,edge,outer,start,end,high,low,floor in plan.sites:
        site = (first <= along) & (along <= last)
        plot = site & (dist <= outer+step)
        off[plot] = True
        weight[plot] = 1.
        grade[plot] = np.interp(along[plot], (start,end), (high,low))-.12
        cut = site & (dist <= edge+step)
        # Keep a fixed cut below the tracks, even when the tray is at the top.
        grade[cut] = low-sec.freeboard-sec.depth-.5 if floor is None else floor-.5
