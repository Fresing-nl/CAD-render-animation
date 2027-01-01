"""Sections are swept through every bend. Individual members are drawn only on the closer tiles."""
import math
import random

from . import quays


def _reeds(m, x, y, z, rng, count, h=1.):
    for _ in range(count):
        u, v = x+rng.uniform(-.27, .27), y+rng.uniform(-.16, .16)
        a, b = rng.uniform(-.26, .26), rng.uniform(-.25, .25)
        high = h*rng.uniform(.45, 1.24)
        m.face(rng.choice(('reed', 'leaf', 'lemon')), (u-.024, v, z), (u+.024, v+.032, z),
               (u+a*.24+.014, v+b*.24, z+high*.65), (u+a, v+b, z+high),
               (u+a*.24-.014, v+b*.24, z+high*.65))


def plane_tree(m, x, y, z, rng, fine):
    """Forked pollard with overlapping irregular leaf clusters."""
    m.turned('bark', x, y, [(z, .48), (z+.41, .31), (z+2.6, .24), (z+3., .29)], 9)
    for j in range(6):
        theta = j*2.4
        dx, dy = math.cos(theta), math.sin(theta)
        a, b, h = x+dx*1.52, y+dy*1.52, z+rng.uniform(4.3, 5.9)
        m.rod('bark', (x, y, z+2.65), (a, b, h), .155, 7, .058)
        for k in range(5 if fine else 1):
            u, v = a+rng.uniform(-1., 1.), b+rng.uniform(-1., 1.)
            t = h+rng.uniform(-.24, 1.65)
            r = rng.uniform(.87, 1.54) if fine else 2.25
            rings = []
            for level, scale in ((-1, .2), (-.46, .78), (0, 1.), (.66, .75), (1., .22)):
                ring = []
                for i in range(9):
                    radius = r*scale*rng.uniform(.67, 1.35)
                    ring.append((u+radius*math.cos(i*math.tau/9), v+radius*math.sin(i*math.tau/9),
                                 t+level*r+r*rng.uniform(-.16, .16)))
                rings.append(ring)
            if not fine:
                m.loft(rng.choice(('leaf', 'lemon', 'leaf')), rings)
                continue
            # Cards grow outwards from small twigs. Break the silhouette with
            # leaves in different planes, leaving light between the branches.
            m.rod('bark', (a, b, h), (u, v, t), .052, 6, .015)
            for _ in range(10):
                ua, va, ta = (q+rng.uniform(-.72, .72)*r for q in (u, v, t))
                m.rod('bark', (u, v, t), (ua, va, ta), .019, 4, .005)
                for _ in range(15):
                    px, py, pz = (q+rng.uniform(-.49, .49)*r for q in (ua, va, ta))
                    angle = rng.uniform(0, math.tau)
                    dx, dy = .24*math.cos(angle), .24*math.sin(angle)
                    m.face(rng.choice(('leaf', 'leaf', 'lemon')), (px-dx, py-dy, pz-.08),
                           (px+dy, py-dx, pz+.08), (px+dx, py+dy, pz+.15), (px-dy, py+dx, pz-.09))


def _members(m, section, side, a, b, level, rng, fine):
    w, rise, run = section.width/2, section.freeboard, section.run
    lining = section.bank
    pitch = {'sheet': .65, 'timber': 1.8, 'willow': 1.2, 'gabion': 2., 'brick': 1.1,
             'stone': .5, 'concrete': 3., 'crumble': .66}.get(lining, .85)
    if not fine and lining not in ('sheet', 'timber', 'willow', 'gabion', 'crumble', 'reed'):
        return
    if not fine and lining == 'reed':
        # Leave clumps in the middle distance. Use individual blades close up.
        count = round((b-a)/8.)
        for j in range(count):
            x = a+(j+rng.uniform(.25, .75))*(b-a)/count
            _reeds(m, x, side*(w+.12), level(x)-.04, rng, 4)
        return
    n = max(1, round((b-a)/pitch))
    step = (b-a)/n
    for j in range(n):
        x = a+(j+.5)*step
        z = level(x)
        top, y = z+rise, side*w
        if lining == 'sheet':
            # A U sheet with folded flanges and a darker return at the joint.
            outline = [(-.5, 0), (-.33, 0), (-.21, -.18), (.21, -.18), (.33, 0), (.5, 0)]
            for (p, u), (q, v) in zip(outline, outline[1:]):
                def edge(s, t, h):
                    station = min(b, max(a, x+s*step))
                    return station, y+side*(t-.008), level(station)+h
                tide = .13+.07*quays.wave(x, side)
                paint = 'rust' if u != v and rng.random() < .18*section.setup else 'steel'
                for lo, hi, look in ((-.36, tide, 'wet'), (tide, rise-.11, paint)):
                    if hi > lo:
                        m.face(look, edge(p, u, lo), edge(q, v, lo), edge(q, v, hi), edge(p, u, hi))
            if fine:
                m.box('coping', x, y+side*.11, top-.114, step*.988, .71, .14, bevel=.008)
                m.rod('iron', (x, y-side*.17, top-.29), (x, y-side*.212, top-.29), .055, 8)
        elif lining in ('timber', 'willow'):
            m.turned('wood', x, y-side*.06, [(z-.35, .074), (top+.045, .066)], 7)
            if fine:
                for k in range(max(1, int(rise/.1))):
                    if lining == 'timber':
                        m.box('oak' if k % 3 else 'wood', x, y, z+k*.1, step*.994, .065, .093)
                    else:
                        m.rod('oak', (x-step/2, y, z+k*.09), (x, y-side*.14, z+k*.09), .026, 5)
                        m.rod('wood', (x, y-side*.14, z+k*.09), (x+step/2, y, z+k*.09), .026, 5)
        elif lining in ('stone', 'gabion', 'crumble'):
            for k in range(4 if fine else 1):
                t = (k+.5)/4 if fine else .45
                size = rng.uniform(.69, 1.08)
                u = x+rng.uniform(-.08, .08)
                v = y+side*(run*t-.036)
                m.box('mud' if lining == 'crumble' else rng.choice(('stone', 'stone', 'concrete')),
                      u, v, z+rise*t-.21, step*size*(.32 if lining == 'gabion' else .94),
                      .28+run*.28, .27*size, rng.uniform(-.23, .23), .083)
            if lining == 'gabion':
                for t in ((0, .5, 1.) if j == 0 else (.5, 1.)):
                    m.turned('steel', x+(t-.5)*step, y-side*.19, [(z, .017), (top, .017)], 4)
                if fine:
                    for col in range(1, 12):
                        u = x+step*(col/12-.5)
                        m.turned('steel', u, y-side*.19, [(z, .006), (top, .006)], 4)
                    for col in range(7):
                        for row in range(5):
                            u = x+step*((col+.5)/7-.5)
                            m.box(rng.choice(('stone','concrete','coping')), u, y-side*.07,
                                  z+row*rise/5, step/7*.99, .21, rise*.22,
                                  rng.uniform(-.17,.17), .06)
                for k in range(7):
                    m.box('steel', x, y-side*.19, z+k*rise/7, step, .012, .012)
        elif lining in ('brick', 'concrete'):
            m.box(rng.choice(('coping',)*6+('stone',)), x, side*(w+run+.17), top-.133,
                  step-.008 if step > .02 else step, .46, .14+rng.uniform(0,.006), bevel=.012)
        if (lining in ('reed', 'willow', 'crumble') or (lining == 'stone' and j % 4 == 1)) and rng.random() < .8:
            _reeds(m, x, y+side*.12, z-.04, rng, rng.randint(8, 39) if fine else 5)


def reach(make, section, a, b, level, bends, seed, detail, blocked):
    rng = random.Random(seed)
    fine = detail == 'near'
    w, run, free = section.width/2, section.run, section.freeboard
    water = make('water')
    cuts = [a, *(s for s in bends if a < s < b), b]
    banks = {side: make('left' if side == 1 else 'right') for side in (-1, 1)}
    lining = section.bank
    for start, end in zip(cuts, cuts[1:]):
        if end-start < 1e-6:
            continue
        # Keep the map knots. Subdivide only the continuous skin, never the
        # spacing of piles, trees or fittings. Both bands share each boundary.
        count = max(1, math.ceil((end-start)/(.22 if fine else 3.))) if detail != 'far' else 1
        axis = [start+(end-start)*i/count for i in range(count)]+[end]
        for u, v in zip(axis, axis[1:]):
            for d, h, look in ((w, 0, 'water'), (.72*w, -section.depth, 'mud')):
                water.face(look, (u, -d, level(u)+h), (v, -d, level(v)+h),
                           (v, d, level(v)+h), (u, d, level(u)+h))
        for side, m in banks.items():
            def at(x, d, h):
                wave = quays.wave(x, side) if detail != 'far' else 0
                taper = min(1., (x-a)*1.5, (b-x)*1.5)
                if h in (free*.13, free*.27):
                    h += wave*free*.086*taper
                    d += wave*run*.086*taper
                elif run and d in (0., run) and h >= -.09:
                    d += wave*.085*min(1., run)*taper
                elif h == free and d > run and lining in ('reed','stone','crumble','willow','asphalt'):
                    d += wave*.093*taper
                return (x, side*(w+d), level(x)+h)

            def band(look, d, z, dd, zz):
                for u, v in zip(axis, axis[1:]):
                    pts = (at(u,d,z), at(v,d,z), at(v,dd,zz), at(u,dd,zz))
                    finish = look
                    if look == 'algae' and u > a and quays.wave(.45*u, side) < -.12:
                        finish = 'wet'
                    m.face(finish, *pts[::side])

            look = {'timber': 'wood', 'sheet': 'steel', 'willow': 'wood', 'gabion': 'stone',
                    'crumble': 'mud', 'reed': 'grass'}.get(lining, lining)
            band('mud', -.28*w, -section.depth, 0, -.09)
            band('wet', 0, -.09, run*.13, free*.13)
            band('algae', run*.13, free*.13, run*.27, free*.27)
            band(look, run*.27, free*.27, run, free)
            shoulder = run+.46
            if lining == 'sheet':
                band('concrete', -.24, free-.12, -.24, free+.015)
                band('coping', -.24, free+.015, shoulder, free)
            else:
                band('coping' if not run else 'grass', run, free, shoulder, free)
            path = section.path if side == 1 or section.style in ('town', 'venice', 'french') else 0
            if path:
                band('gravel' if run or section.style == 'narrow' else 'stone',
                     shoulder, free, shoulder+path, free)
            band('grass' if section.style not in ('town', 'venice', 'ship', 'drain') else 'concrete',
                 shoulder+path, free, shoulder+path+1.6, free)
            if detail != 'far':
                _members(m, section, side, start, end, level, rng, fine)
            if section.style != 'rice':
                band('mud', shoulder+path+1.6, free, shoulder+path+1.6, free-.3)
            if section.style == 'rice':
                for k in range(3):
                    d, z = shoulder+1.6+4*k, free+.39*k
                    band('mud', d, z, d+.48, z+.47)
                    band('grass', d+.48, z+.47, d+.78, z+.47)
                    band('mud', d+.78, z+.47, d+.92, z+.39)
                    band('water', d+.92, z+.39, d+4, z+.39)
                    if fine:
                        for i in range(round((end-start)*2)):
                            x = start+i*.5
                            for row in range(6):
                                _reeds(m, x, side*(w+d+1.24+row*.43), level(x)+z+.38, rng, 4, .39)
    for side in (-1, 1):
        quays.fittings(make, section, side, a, b, level, detail, blocked)
        for x in range(math.ceil(a+4), math.floor(b-3), 9 if section.style == 'french' else 24):
            if any(u-2 <= x <= v+2 for u, v in blocked):
                continue
            if section.style == 'french':
                tree = make(f'plane/{side}/{x}')
                plane_tree(tree, x, side*(w+run+section.path+1.1), level(x)+free, rng, fine)
            if section.style == 'venice':
                steps = make(f'steps/{side}/{x}')
                count = math.ceil(free/.16)+1
                for i in range(count):
                    steps.box('coping' if i < count-2 else 'algae', x, side*(w-(i+.5)*.31),
                              level(x)-.48, 2.7, .31, .48+free-(i+1)*free/(count-1), bevel=.02)
