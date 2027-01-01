"""Navigation furniture and civil works. x downstream, y to the left, dimensions in metres."""
import math

KINDS = {
    # Half length of the space to reserve along the water.
    'buoy': .7, 'post': .4, 'daymark': .5, 'light': .6, 'sign': .6, 'kilometre': .4,
    'groyne': 2., 'training_wall': 6., 'dolphin': 1., 'landing': 4., 'berth': 7.,
    'ramp': 3., 'weir': 2., 'sluice': 1., 'pump': 4., 'siphon': 2., 'flood_gate': 1.,
}


def bollard(m, x, y, z, fine=True):
    m.box('iron', x, y, z, .39, .36, .05, bevel=.05)
    m.turned('iron', x, y, [(z+.05, .13), (z+.1, .10), (z+.31, .092), (z+.32, .14)])
    m.turned('white', x, y, [(z+.32, .14), (z+.37, .14), (z+.39, .115)])
    if fine:
        for i in (-.14, .14):
            for j in (-.13, .13):
                m.turned('zinc', x+i, y+j, [(z+.05, .019), (z+.071, .019)], 6)


def house(m, x, y, z, fine, pump=False):
    m.box('stone', x, y, z-.38, 6.2, 4.2, .64, bevel=.06)
    m.box('brick', x, y, z+.26, 6, 4, 2.82)
    m.loft('brick', [[(i, y-2, z+3.08), (i, y+2, z+3.08), (i, y, z+4.54)] for i in (x-3, x+3)])
    for side in (-1, 1):
        m.loft('tile', [[(i, y, z+4.5), (i, y+side*2.35, z+2.8),
                          (i, y+side*2.35, z+2.95), (i, y, z+4.65)] for i in (x-3.3, x+3.3)])
        yy = y+side*2.03
        m.box('green', x, yy, z+.26, 1.08, .08, 2.15)
        m.box('stone', x, y+side*2.2, z, 1.34, .41, .26)
        for u in (-1.9, 1.9):
            m.box('white', x+u, yy, z+1, 1.22, .09, 1.42)
            m.box('glass', x+u, yy+side*.05, z+1.08, 1.07, .035, 1.26)
            if fine:
                m.box('white', x+u, yy+side*.08, z+1, .05, .04, 1.42)
                m.box('white', x+u, yy+side*.08, z+1.76, 1.16, .04, .05)
                m.box('coping', x+u, yy, z+.94, 1.33, .3, .075)
    m.box('brick', x+2.2, y+.6, z+3.94, .55, .52, 1.31)
    m.box('coping', x+2.2, y+.6, z+5.25, .65, .61, .1)
    if pump:
        for h in range(6):
            m.box('steel', x-3, y, z+1+h*.17, .24, 2, .12)


def weir(m, x, y, hi, lo, width, bays=2):
    """Side spillway with a curved nappe and two retaining cheeks."""
    for side in (-1, 1):
        m.box('concrete', x, y+side*(width/2+.18), lo-.6, 4, .36, hi-lo+1.1)
    m.box('stone', x, y, lo-.6, 4, width, .35)
    m.box('concrete', x-.7, y, lo-.25, .6, width, hi-lo+.18)
    # Footbridge on braced columns above a divided ogee crest.
    m.box('oak', x-.7, y, hi+.36, 1., width+.74, .14)
    for side in (-1, 1):
        u = x-.7+.42*side
        m.rod('steel', (u,y-width/2,hi+1.46), (u,y+width/2,hi+1.46), .043)
        for j in range(bays+1):
            v = y+width*(j/bays-.5)
            m.box('steel', u, v, lo-.24, .12, .12, hi-lo+1.71)
            if j < bays:
                m.rod('steel', (u,v,hi-.22), (u,v+width/bays,hi+.36), .047)
    profile = [(-2, hi)]+[(-.5+1.5*i/12, hi-(hi-lo)*(i/12)**2) for i in range(13)]
    for (a, za), (b, zb) in zip(profile, profile[1:]):
        m.face('foam' if a >= .75 else 'water', (x+a,y-width/2,za), (x+b,y-width/2,zb),
               (x+b,y+width/2,zb), (x+a,y+width/2,za))
    for j in range(24):
        v = y+width*(j/24-.5)
        vv = v+width/24
        edge = 1.51+.16*math.sin(1.7*j)
        end = 1.51+.16*math.sin(1.7*(j+1))
        m.face('foam', (x+1,v,lo), (x+edge,v,lo+.026), (x+end,vv,lo+.026), (x+1,vv,lo))
        m.face('water', (x+edge,v,lo+.026), (x+2,v,lo), (x+2,vv,lo), (x+end,vv,lo+.026))


def draw(m, item, section, z, detail):
    kind, x = item['kind'], item['s']
    side = -1 if item.get('side', 1) < 0 else 1
    w, top = section.width/2, z+section.freeboard
    bank = side*(w+section.run)
    base = z-section.depth
    fine = detail == 'near'
    colour = item.get('colour', 'green' if side > 0 else 'red')
    if colour not in ('green', 'red', 'yellow', 'white'):
        colour = 'red'
    n = item.get('setup', 2)
    progress = item.get('slider', 50)/100
    if kind == 'buoy':
        y = side*(w-.58)
        m.turned(colour, x, y, [(z-.26, .22), (z+.07, .42), (z+.18, .42), (z+.26, .25),
                                (z+.29, .095), (z+.99, .072)], 24 if fine else 12)
        m.turned('white', x, y, [(z+.48, .094), (z+.68, .087)])
        m.turned(colour, x, y, [(z+.99, .2), (z+1.34, .014 if colour == 'green' else .2)])
        if fine:
            from .quays import ring
            ring(m, x, y, z+1.39, .061, .012)
            m.turned('iron', x, y, [(z+.26,.16),(z+.295,.16)], 12)
    elif kind in ('post', 'light', 'daymark', 'sign', 'kilometre'):
        y = bank+side*.32
        if kind == 'kilometre':
            m.box('coping', x, y, top, .33, .36, .89, bevel=.046)
            m.box('iron', x, y, top+.66, .34, .37, .045)
            # Cast numerals, read from upstream. Each segment has a shallow relief.
            digits = str(max(0, min(9999, int(item.get('km', x//1000)))))
            segments = ('abcdef', 'bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg', 'abc', 'abcdefg', 'abcdfg')
            for i, digit in enumerate(digits):
                centre = y+((len(digits)-1)*.5-i)*.077
                for stroke in segments[int(digit)]:
                    if stroke in 'adg':
                        h = {'a': .58, 'd': .4, 'g': .49}[stroke]
                        m.box('iron', x-.166, centre, top+h, .014, .062, .013)
                    else:
                        h = .497 if stroke in 'bf' else .407
                        m.box('iron', x-.166, centre+(-.028 if stroke in 'bc' else .028),
                              top+h, .014, .012, .086)
            return
        m.turned('wood' if kind == 'post' else 'zinc', x, y, [(top, .09), (top+2.4, .065)])
        if kind == 'light':
            m.turned('iron', x, y, [(top+2.3, .19), (top+2.44, .19)])
            m.turned('stop' if colour == 'red' else 'go', x, y, [(top+2.44, .13), (top+2.69, .13)])
            m.turned('iron', x, y, [(top+2.69, .19), (top+2.81, .02)])
        elif kind == 'daymark':
            m.loft(colour, [[(i, y-.42, top+1.7), (i, y+.42, top+1.7), (i, y, top+2.51)]
                            for i in (x-.12, x-.08)])
        elif kind == 'sign':
            m.box('red', x-.11, y, top+1.4, .06, 1, 1, bevel=.013)
            m.box('white', x-.15, y, top+1.49, .03, .82, .82)
            m.box('iron', x-.18, y, top+1.81, .04, .6, .16)
        else:
            m.turned('white', x, y, [(top+1.9, .084), (top+2.45, .076)])
    elif kind in ('dolphin', 'landing', 'berth'):
        reach = min(2., w*.65)
        if kind == 'dolphin':
            y = side*(w-.72)
            for dx, dy in ((-.32, -.3), (.32, -.3), (0, .34)):
                m.rod('wood', (x+dx*1.6, y+dy*1.6, base), (x+dx, y+dy, z+1.6), .19)
            for dz in (.88, 1.08):
                m.turned('iron', x, y, [(z+dz, .59), (z+dz+.1, .59)])
            return
        length = 13.6 if kind == 'berth' else 7.6
        span = reach+section.run
        y = bank-side*span/2
        for offset in (-.41, .41):
            yy = y+side*span*offset
            m.box('wood', x, yy, top-.22, length, .14, .15)
            for u in (-.45, 0, .45):
                m.turned('wood', x+length*u, yy, [(base, .12), (top-.22, .12)])
        count = round(length/.17) if fine else 1
        for i in range(count):
            m.box('oak', x+length*((i+.5)/count-.5), y, top-.07, length/count*.97, span, .07)
        for u in (-.4, .4):
            bollard(m, x+length*u, y-side*span*.26, top, fine)
        if kind == 'berth':
            m.box('white', x, y, top, .52, .43, .95, bevel=.04)
            m.box('blue', x, y, top+.67, .54, .45, .14)
    elif kind in ('ramp', 'groyne', 'training_wall'):
        if kind == 'training_wall':
            m.box('stone', x, side*w*.71, base, 12, .58, z+.38-base, bevel=.23)
        else:
            a, b = bank, side*w*.45
            high, low = (top, z-.48) if kind == 'ramp' else (top, z+.11)
            half = 2.96 if kind == 'ramp' else .8
            m.loft('concrete' if kind == 'ramp' else 'stone',
                   [[(x+i, a, base), (x+i, b, base), (x+i, b, low), (x+i, a, high)] for i in (-half, half)])
            if fine and kind == 'ramp':
                for i in range(1, 15):
                    t = i/15
                    m.box('steel', x, a+(b-a)*t, high+(low-high)*t, 5.8, .036, .022)
    elif kind in ('sluice', 'flood_gate'):
        span = 2*w/n
        travel = (top-base+.54)*progress
        height = top+top-base+1.35
        for i in range(n+1):
            m.box('concrete', x, i*span-w, base, 1.7, min(.38,span*.24), height-base, bevel=.05)
        m.box('zinc', x, 0, height, .79, 2*w+.8, .26)
        for i in range(n):
            y = (i+.5)*span-w
            m.turned('iron', x, y, [(top+.5+travel,.052), (height+.48+travel,.052)])
            m.box('steel', x, y, base+travel, .19, span, top+.53-base)
            for k in range(4):
                m.box('iron', x-.14, y, z+k*.22+travel, .12, span, .075)
    else:
        if kind == 'pump':
            house(m, x, bank+side*3.1, top, fine, True)
        for i in range(n):
            u = (i-(n-1)/2)*.94
            y1, y2 = bank+side*1.3, side*max(w-.52, w*.32)
            if kind == 'siphon':
                # Down each bank, beneath the bed and up again.
                path = [(y1, top+.32), (bank, top+.32), (y2, base-.5),
                        (-y2, base-.5), (-bank, top+.32), (-y1, top+.32)]
            else:
                path = [(y1, top+.68), (y2, top+.68), (y2, z+.32)]
                m.turned('steel', x+u, y2, [(z+.32,.24), (z+.41,.24)], 16)
                if progress:
                    m.turned('water', x+u, y2, [(z,.15*progress), (z+.33,.185*progress)], 12)
                    m.turned('foam', x+u, y2, [(z-.02,.34*progress),(z+.027,.31*progress)], 12)
            for a, b in zip(path, path[1:]):
                m.rod('steel', (x+u, *a), (x+u, *b), .21, 12)
                m.turned('iron', x+u, a[0], [(a[1]-.14, .26), (a[1]+.14, .26)])
