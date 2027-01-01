"""Crossings and side basins in local canal coordinates, metres. See 1043/d/REF."""
import math

from . import details

# Half lengths, increasing with the number of spans, berths or bays.
CUTS = {'aqueduct': 12., 'basin': 11., 'marina': 14., 'boathouse': 6., 'weir': 2.}
CROSSINGS = {'lift_bridge': 4., 'swing_bridge': 4., 'culvert': 4.}


def reserve(kind, setup, section):
    if kind == 'swing_bridge':
        return section.width+section.run*2+4
    if kind in CUTS:
        return 2. if kind == 'weir' else CUTS[kind]+setup*2
    return CROSSINGS[kind]+setup


def _rail(m, start, end, y, z, bays):
    for i in range(bays+1):
        u = start+(end-start)*i/bays
        m.turned('steel', u, y, [(z,.033), (z+1.04,.033)], 6)
    for h in (.48, 1.03):
        m.rod('steel', (start,y,z+h), (end,y,z+h), .03)


def _aqueduct(m, x, a, b, w, top, base, n, detail):
    # Trough, transverse diaphragms, bearings, pier caps and shafts.
    m.box('steel', x, 0, base-.44, b-a, 2*w+2, .44)
    for sign in (-1, 1):
        y = sign*(w+.52)
        m.box('steel', x, y, base, b-a, 1.04, top-base)
        m.box('coping', x, y, top, b-a, 1.2, .16)
        if detail != 'far':
            _rail(m, a, b, y+sign*.47, top+.16, (n+1)*5)
            for i in range((n+1)*6):
                m.box('iron', a+(i+.5)*(b-a)/((n+1)*6), y+sign*.58, base-.3,
                      .12, .19, top-base+.3)
    for j in range(n+2):
        u = a+(b-a)*j/(n+1)
        m.box('concrete', u, 0, base-1.42, 1.46, 2*w+2.35, .76, bevel=.14)
        for sign in (-1, 1):
            v = sign*w*.76
            m.box('iron', u, v, base-.66, .72, .94, .22)
            m.turned('stone', u, v, [(base-9,.91), (base-1.91,.73), (base-1.42,.97)], 12)


def pocket(kind, n, t):
    """Distance beyond the old bank. Shared with the terrain cut."""
    depth = 5+2*n if kind == 'boathouse' else 7+4*n
    if kind == 'basin':
        return depth*math.sin(math.pi*t)**2*(1+.28*(n-2)*math.sin(math.tau*t))
    f = min(1., min(t,1-t)*5.5)
    return depth*f*f*(3-2*f)


def cut(m, item, sec, z, detail):
    """Replace the entire strip here so a new mouth cannot have a bank across it."""
    kind, x, a, b = (item[k] for k in ('kind', 's', 'start', 'end'))
    n, side = item['setup'], item['side']
    top, base, w = z+sec.freeboard, z-sec.depth, sec.width/2
    if kind == 'weir':
        details.weir(m, x, 0, z, z-item['drop'], 2*w, n)
        return
    m.face('water', (a,-w,z), (b,-w,z), (b,w,z), (a,w,z))
    if kind == 'aqueduct':
        _aqueduct(m, x, a, b, w, top, base, n, detail)
        return
    m.box('concrete', x, -side*(w+.6), base, b-a, 1.2, top-base)
    m.box('coping', x, -side*(w+.6), top, b-a, 1.25, .085)
    # Bell mouth with a horizontal bed and vertical revetment.
    depth = 5+2*n if kind == 'boathouse' else 7+4*n
    prev = None
    steps = 120+24*n if detail == "near" else 36+12*n
    for j in range(steps+1):
        t = j/steps
        u = a+(b-a)*t
        d = pocket(kind, n, t)
        v = side*(w+d)
        if prev:
            r,s = prev
            points = [(r,side*w,z), (u,side*w,z), (u,v,z), (r,s,z)]
            if j == 1:
                points.pop()
            elif j == steps:
                points.pop(2)
            m.face('water', *points[::side])
            m.face('stone', (r,s,base), (u,v,base), (u,v,top), (r,s,top))
            m.face('coping', (r,s,top), (u,v,top), (u,v+side*.36,top), (r,s+side*.36,top))
            m.face('grass', (r,s+side*.36,top), (u,v+side*.36,top),
                   (u,side*(w+depth+2),top), (r,side*(w+depth+2),top))
            if detail != 'far' and j % (steps//6) == steps//12:
                details.bollard(m, u, v+side*.38, top, detail == 'near')
        prev = (u,v)
    if kind == 'basin':
        return
    if kind == 'marina':
        m.box('oak', x, side*(w+depth-.56), z+.29, (b-a)*.64, 1.2, .21)
        for j in range(n+3):
            u = x+(b-a)*.6*(j/(n+2)-.5)
            m.box('wood', u, side*(w+.58*depth), z+.32, .91, depth*.69, .18, bevel=.11)
            for d in (.26, .85):
                m.turned('steel', u, side*(w+d*depth), [(base,.1), (z+.82,.1)])
                m.turned('white', u, side*(w+d*depth), [(z+.82,.11), (z+.96,.1)])
        return
    # Open wet slips, sliding shutters winding up to a common lintel.
    span = 3.8
    for j in range(n):
        u = x+(j-(n-1)/2)*span
        y = side*(w+depth*.55)
        rise = 3.1*item['slider']/100
        for sign in (-1, 1):
            v = u+sign*span/2
            m.box('wood', v, y, base, .12, depth*.88, z+3.45-base)
            m.loft('tile', [[(u,t,z+4.42),(v,t,z+3.38),(v,t,z+3.52),(u,t,z+4.56)]
                            for t in (y-depth*.47, y+depth*.47)])
        m.box('wood', u, side*(w+depth*.99), base, span, .15, z+3.45-base)
        for k in range(12):
            h = z+.16+k*.27
            if h+rise < z+3.34:
                m.box('green', u, side*(w+.09*depth), h+rise, span-.12, .1, .251)
        m.rod('steel', (u-span/2,side*(w+.09*depth),z+3.31),
              (u+span/2,side*(w+.09*depth),z+3.31), .135+.09*item['slider']/100, 12)


def crossing(m, item, sec, z, detail):
    kind, x, n = item['kind'], item['s'], item['setup']
    open_fraction = item['slider']/100
    top = z+sec.freeboard
    if kind == 'culvert':
        # The canal passes below the road in parallel concrete cells.
        w = sec.width/2
        for i in range(n+1):
            v = w*(2*i/n-1)
            m.box('concrete', x, v, z-sec.depth, 6+n, .35, sec.depth+sec.freeboard+.14, bevel=.1)
        m.box('stone', x, 0, top+.14, 6+n, 2*w+2, .31)
        m.box('asphalt', x, 0, top+.45, 5+n, 2*w+3, .11)
        for sign in (-1, 1):
            m.box('concrete', x+sign*(2.5+n/2), 0, top+.45, .34, 2*w+2, .46)
        return
    half = sec.width/2+sec.run+.74
    width = 1.7*n+1
    deck = top+.86
    pivot = item['side']*half
    if kind == 'swing_bridge':
        m.turned('concrete', x, pivot, [(top-.52,1.04), (deck-.36,.91)], 16)
        m.turned('iron', x, pivot, [(deck-.36,.82), (deck-.24,.82)], 24)
        angle = math.pi*.5*open_fraction
        dz = 0.
    else:
        angle = 0.
        dz = (sec.height+1)*open_fraction
        for side in (-1, 1):
            for sign in (-1, 1):
                u, v = x+sign*(width/2+.24), side*half
                h = deck+sec.height+3
                m.box('steel', u, v, top, .38, .68, h-top, bevel=.04)
                m.rod('iron', (u-.28,v,h), (u+.28,v,h), .31, 16)
                m.rod('iron', (u-sign*.29,v,deck+dz), (u-sign*.29,v,h), .026)
                m.box('concrete', u, v+side*.59, h-dz-1.78, .54, .44, 1.5)
            m.box('steel', x, side*half, h-.44, width+.81, .6, .39)
    start = len(m.vertices)
    m.box('iron', x, 0, deck-.24, width, half*2, .24)
    m.box('asphalt' if n > 1 else 'oak', x, 0, deck, width, half*2, .1)
    for sign in (-1, 1):
        u = x+sign*(width/2-.06)
        m.box('white', u, 0, deck+1.15, .068, half*2, .06)
        for i in range(4*n+3):
            v = half*(2*i/(4*n+2)-1)
            m.turned('steel', u, v, [(deck+.1,.036),(deck+1.17,.036)])
        if detail != 'far':
            for j in range(4*n+2):
                v = half*(2*j/(4*n+2)-1)
                m.rod('steel', (u,v,deck+.1), (u,v+half/(2*n+1),deck+1.17), .026)
    c, s = math.cos(angle), math.sin(angle)
    m.vertices[start:] = [(x+c*(u-x)-s*(v-pivot), pivot+s*(u-x)+c*(v-pivot), h+dz)
                          for u,v,h in m.vertices[start:]]
    for sign in (-1, 1):
        m.box('concrete', x, sign*(half+.64), top-.41, width, 1.26, 1.37)
