"""Locks, staircases and moving troughs. Positive x is downstream. Both pairs point into the high pound."""
import math
from dataclasses import dataclass

from .waterway_things.quays import ring
from .waterway_things.details import bollard, house, weir

# Between gate axes, clear width in m. Reserve extra length for the upper leaves.
SIZES = {'narrow': (22., 2.3), 'barge': (40., 5.3), 'ship': (120., 12.), 'convoy': (200., 24.)}
MITRE = .32
# Between gate axes with a margin over the vessel length, see 1043/d/REF.
LENGTHS = dict(I=40., II=60., III=85., IV=92., VA=120., VB=200., VIA=120.,
               VIB=210., VIC=300., VII=310.)


def configure(item):
    layout = item.setdefault('layout', 'single')
    gate = item.setdefault('gate', 'mitre')
    gear = item.setdefault('gear', 'wind' if item['width'] < 6 else 'hydraulic')
    if (layout not in ('single', 'double', 'staircase', 'lift', 'incline')
            or gate not in ('mitre', 'guillotine', 'sector', 'rolling')
            or gear not in ('wind', 'hydraulic')):
        raise ValueError
    item['ponds'] = int(item.get('ponds', 0))
    if not 0 <= item['ponds'] <= 3:
        raise ValueError
    item['stages'] = item['setup']+1 if layout == 'staircase' else 1
    item['travel'] = item['drop']*(3+item['setup']) if layout == 'incline' else 0
    item['span'] = item['length']*item['stages']+item['travel']
    if layout in ('lift', 'incline'):
        item['gate'] = 'guillotine'
    if item['ponds']:
        item['weir'] = False
    if layout != 'single':
        item.setdefault('weir', False)
    return item['span']/2+max(4., item['width']*.65)



@dataclass(frozen=True)
class State:
    high: float
    low: float
    level: float
    upper: float
    lower: float
    paddle: float


def cycle(high, low, slider):
    """0..100 downstream. Play backwards for upstream. No open gate under head."""
    if not all(map(math.isfinite, (high, low, slider))) or low >= high or not 0 <= slider <= 100:
        raise ValueError('Give a falling lock and a position from 0 to 100.')

    def ramp(a, b):
        t = min(1., max(0., (slider-a)/(b-a)))
        return t*t*(3-2*t)

    return State(high, low, high-(high-low)*ramp(30, 70), 1-ramp(0, 20), ramp(80, 100),
                 ramp(20, 30)-ramp(70, 80))


def _pair(m, x, half, base, top, opening, detail):
    # From heel pin to meeting post. Each end sweeps upstream into its own wall.
    length = half*math.hypot(1, MITRE)
    angle = math.atan(MITRE) + opening*math.atan(1/MITRE)
    dx, dy = -math.sin(angle), math.cos(angle)
    thick = min(.32, half*.12)
    for side in (-1, 1):
        turn = math.atan2(-side*dy, dx)

        def at(t):
            return (x+dx*length*t, side*(half-dy*length*t))

        def beam(look, t, z, l, w, h):
            m.box(look, *at(t), z, l, w, h, turn)

        skin = 'wood' if half < 3 else 'steel'
        beam(skin, .5, base, length, thick, top-base)
        m.turned('iron', x, side*half, [(base, thick*.75), (top+.22, thick*.75)])
        beam('iron', .5, top-.12, length, thick+.09, .18)
        if detail == 'far':
            continue
        for t in (.05, .95):
            beam('iron', t, base, .095, thick+.06, top-base)
        for z in (base+.2, top-.65, top-1.22):
            beam('iron', .5, z, length, thick+.08, .11)
        for sign in (-1, 1):
            ux = sign*(thick/2+.025)*math.sin(turn)
            uy = -sign*(thick/2+.025)*math.cos(turn)
            a, b = at(.05), at(.95)
            m.rod('iron', (a[0]+ux, a[1]+uy, top-1.22), (b[0]+ux, b[1]+uy, top-.65), .042, 4)
        if half < 3:
            arm = max(2.35, length*.92)
            beam('iron', (length-arm)/(2*length), top+.13, length+arm, .205, .23)
            if detail == 'near':
                for t in (-.22, .14, .82):
                    m.turned('zinc', *at(t), [(top+.36, .031), (top+.378, .031)], 6)
                # Straps fasten the oak boards to the gate rails.
                for t in (.16, .43, .71):
                    beam('iron', t, top-.67, .065, thick+.017, .56)
                beam('wet', .5, top-.59, length, thick+.003, .13)
            beam('white', (.31-arm)/length, top+.125, .62, .218, .24)
        else:
            for t in (.06, .48, .91):
                beam('zinc', t, top, .054, .05, 1.03)
            beam('zinc', .485, top+1, length*.9, .06, .055)

        # Each half carries its own catwalk, so the guard turns with it.
        beam('oak' if half < 3 else 'steel', .5, top+.055, length*.97, .56, .074)
        offset = .244
        ux, uy = offset*math.sin(turn), -offset*math.cos(turn)
        for t in (.07, .5, .93):
            u, v = at(t)
            m.turned('zinc', u+ux, v+uy, [(top+.12,.024), (top+1.12,.024)], 8)
        u, v = at(.5)
        for h in (.63, 1.11):
            m.box('white', u+ux, v+uy, top+h, length*.86, .042, .046, turn)


def _gate(make, name, x, half, base, top, opening, paddle, item, detail, centre=0):
    """Use the same gate axis and footprint for a shared staircase threshold."""
    kind = item['gate']
    m = make(name)
    fine = detail == 'near'
    sill = make('sill' if name == 'upper' else name+'/sill')
    sill.box('stone', x, centre, base-.17, .78, 2*half, .26)
    if kind == 'mitre':
        _pair(m, x, half, base, top, opening, detail)
    else:
        frame = make(kind if name == 'upper' else name+'/'+kind)
        if kind == 'guillotine':
            clearance = top-base+2.8+item['setup']
            for side in (-1, 1):
                y = side*(half+.26)
                frame.box('concrete', x, y, base, .94, .52, clearance+top-base+.54, bevel=.065)
                frame.box('iron', x-.48, y, top, .064, .14, clearance+.32)
                frame.rod('steel', (x, y, top+clearance+.25), (x, y, top+clearance+.9), .22, 12)
                frame.rod('iron', (x, side*(half-.13), top+opening*clearance),
                          (x, side*(half-.13), top+clearance+.43), .034)
            frame.box('steel', x, 0, top+clearance+.32, .94, 2*half+1.2, .38, bevel=.04)
            dx, dy, dz = 0, 0, opening*clearance
        elif kind == 'rolling':
            dx, dy, dz = 0, opening*(2*half+.16), 0
            for sign in (-1, 1):
                frame.box('steel', x+sign*.28, half+.12, base, .105, 4*half+.8, .14)
            frame.box('concrete', x, 2*half+.31, top, 1.05, 2*half+.7, .39)
            for i in range(5):
                y = dy+half*(i/2-1)
                m.rod('iron', (x-.32, y, base+.16), (x+.32, y, base+.16), .17, 12)
        else:
            # Two circular sectors. Curved skin and radial arms rotate about
            # fixed trunnions. Their closed meeting line is at x, y=0.
            for side in (-1, 1):
                y = side*half
                frame.turned('steel', x, y, [(base,.17),(top+.38,.17)], 12)
                last = None
                for j in range(13):
                    t = opening*math.pi/2+j*math.pi/42
                    u, v = x-half*math.sin(t), y-side*half*math.cos(t)
                    if last:
                        a, b = last
                        m.face('steel', (a,b,base), (u,v,base), (u,v,top), (a,b,top))
                        m.rod('white', (a,b,top), (u,v,top), .055)
                    if j % 4 == 0:
                        for h in (base+.23, top-.17):
                            m.rod('iron', (x,y,h), (u,v,h), .086)
                        m.turned('iron', u, v, [(base,.042), (top,.042)])
                    last = u, v
        if kind != 'sector':
            m.box('steel', x+dx, dy, base+dz, .32, half*2, top-base)
            for j in range(5):
                m.box('iron', x, dy, base+dz+(top-base)*j/5, .43, half*2, .095)
            m.box('yellow', x, dy, top+dz, .49, half*2, .16)
        if centre:
            frame.vertices = [(u, v+centre, z) for u, v, z in frame.vertices]
    if centre:
        m.vertices = [(u, v+centre, z) for u, v, z in m.vertices]
    if detail == 'far':
        return
    # Ground paddles stay on the wall as the leaves move.
    for sign in (-1, 1):
        y = centre+sign*(half+.88)
        u = x+.74
        stroke = .53*paddle
        sill.box('steel', u, y, base+.24+stroke, .17, .52, .58)
        for offset in (-.29, .29):
            sill.box('iron', u, y+offset, base+.17, .24, .056, 1.4)
        sill.turned('zinc', u, y, [(base+.57+stroke,.036), (top+.94+stroke,.036)])
        sill.box('iron', u, y, top, .33, .38, .68, bevel=.047)
        if item['gear'] == 'wind':
            ring(sill, u, y+sign*.24, top+.6, .245, .022, 'steel')
            for j in range(4):
                t = (j/2+3*paddle)*math.pi
                v = y+sign*.24
                pt = (u+.244*math.cos(t),v,top+.6+.244*math.sin(t))
                sill.rod('iron', (u,v,top+.6), pt, .017)
                if j == 0:
                    sill.rod('wood', pt, (pt[0],v+sign*.15,pt[2]), .027)
            if fine:
                for j in range(11):
                    sill.box('steel', u-.04, y, top+.67+stroke+j*.034, .041, .063, .017)
        else:
            sill.turned('yellow', u, y, [(top+.42,.12),(top+.86,.12),(top+.9,.09)])
            sill.turned('iron', u, y, [(top+.91+stroke,.08),(top+.99+stroke,.08)])


def _tray(make, item, state, a, b, half, base, free, detail):
    travel = item['travel']
    progress = (state.high-state.level)/(state.high-state.low)
    start = a+travel*progress
    end = start+item['length']
    z = state.level
    bottom = z-(state.low-base)
    m = make('tray')
    m.box('iron', (start+end)/2, 0, bottom-.36, end-start, half*2, .36)
    track = make('guides')
    track.box('concrete', (a+b)/2, 0, base-1.42, b-a, 2*half, .31)
    for sign in (-1, 1):
        track.box('concrete', (a+b)/2, sign*(half+.64), base-1.42, b-a, 1.28, state.low+free-base+1.42)
        y = sign*(half-.13)
        m.box('steel', (start+end)/2, y, bottom, end-start, .26, z-bottom+free)
        m.box('yellow', (start+end)/2, y, z+free, end-start, .3, .11)
        if detail != 'far':
            for j in range(13):
                u = start+.12+(end-start-.24)*j/12
                m.turned('zinc', u, y, [(z+free,.027), (z+free+1,.027)], 6)
            for h in (.56, 1.):
                m.rod('zinc', (start,y,z+free+h), (end,y,z+free+h), .028)
        if travel:
            for j in range(item['setup']+1):
                u = a+item['length']*(.15+.7*j/item['setup'])
                v = sign*half*.72
                track.rod('steel', (u,v,base+item['drop']-.72),
                          (u+travel,v,base-.72), .085, 8)
                x = u+travel*progress
                m.box('yellow', x, v, bottom-.46, .74, .44, .14, bevel=.05)
                m.rod('iron', (x,v-.12,bottom-.49), (x,v+.12,bottom-.49), .19, 12)
        else:
            for j in range(2+item['setup']):
                x = a+(b-a)*(.1+.8*j/(item['setup']+1))
                v = sign*(half+.64)
                h = state.high+free+5.4
                track.box('concrete', x, v, base-1, .84, 1.24, h-base+1, bevel=.085)
                track.rod('iron', (x,y,z+free), (x,y,h), .069)
                m.box('yellow', x, y, z+free-.54, .58, .48, .64, bevel=.055)
                track.box('iron', x, v+sign*.85, base, .39, .38, h-base)
                track.box('steel', x, v+sign*.85, h-2.7-state.high+z, .72, .61, 2.56, bevel=.09)
                if detail != 'far':
                    track.rod('iron', (x,v-sign*.56,base), (x,v-sign*.56,h), .113, 8)
                    track.box('steel', x, v, h-.56, 1.21, 1.57, .61, bevel=.09)
                    track.box('yellow', x, v, h-.57, 1.23, 1.59, .09)
                if sign > 0:
                    track.box('steel', x, 0, h, 1.04, 2*half+2.6, .76, bevel=.08)
                if detail != 'far':
                    track.rod('iron', (x-.52,y,h+.38), (x+.52,y,h+.38), .36, 16)
    for x, opening in ((start, state.upper), (end, state.lower)):
        m.box('steel', x, 0, bottom+opening*(free+z-bottom+3), .16, 2*half, free+z-bottom)
    return start, end


def _ponds(make, item, state, half, base, top):
    count = item['ponds']
    x, length = item['s'], item['span']*.72
    for j in range(count):
        y = -(half+3.6+4*j)
        m = make(f'pond/{j}')
        for sign in (-1, 1):
            m.box('stone', x, y+sign*1.82, base, length+.3, .26, top-base)
            m.box('stone', x+sign*length/2, y, base, .26, 3.64, top-base)
        h = state.low+(state.high-state.level)*(j+1)/(count+1)
        m.face('water', (x-length/2,y-1.82,h), (x+length/2,y-1.82,h),
               (x+length/2,y+1.82,h), (x-length/2,y+1.82,h))
        m.rod('steel', (x+j,y,base+.24), (x+j,-half,base+.24), .21)


def draw(make, item, section, state, detail, reaches):
    """Fixed approach waters. Each gate is drawn once, even between two steps."""
    x = item['s']
    lane = item['width']/2
    double = item['layout'] == 'double'
    moving = item['layout'] in ('incline', 'lift')
    half = 2*lane+1.5 if double else lane
    a, b = x-item['span']/2, x+item['span']/2
    first, last = item['start'], item['end']
    top = state.high+section.freeboard
    base = state.low-section.depth
    fine = detail == 'near'
    bypass = item.get('weir', True)
    port = min(section.width*.18, 3.) if bypass else 0.
    bank = section.width/2
    mouth = bank-port
    wall = make('chamber')
    stages = item['stages']
    step = item['drop']/stages
    states = [cycle(state.high-j*step, state.high-(j+1)*step,
                    max(0, min(100, item['slider']*stages-j*100))) for j in range(stages)]
    mitre = MITRE*lane if item['gate'] == 'mitre' else 0.
    reaches.append((first, a, state.high, state.high))
    for j, st in enumerate(states):
        start = a+j*item['length']
        stop = start+item['length']
        cap = st.high+section.freeboard
        if moving:
            start, stop = _tray(make, item, st, a, b, lane, base, section.freeboard, detail)
            if start > a:
                reaches.append((a, start, st.high, st.high))
        else:
            wall.box('concrete', (start+stop)/2, 0, base-.34, stop-start, 2*half, .34)
        reaches.append((start, stop, st.level, st.level))
        if moving and stop < b:
            reaches.append((stop, b, st.low, st.low))
        for index, centre in enumerate((-(lane+1.5), lane+1.5) if double else (0.,)):
            prefix = 'parallel/' if index else f'step/{j}/' if j else ''
            def part(name):
                return make(prefix+name)
            for sign in (-1, 1):
                y = centre+sign*(lane+.64)
                if not moving:
                    wall.box('brick' if lane < 3 else 'concrete', (start+stop)/2, y,
                             base, stop-start, 1.28, cap-base-.14)
                    wall.box('algae', (start+stop)/2, centre+sign*lane, st.low-.1, stop-start, .016, .21)
                    n = math.ceil((stop-start)/1.2) if fine else 1
                    length = (stop-start)/n
                    for i in range(n):
                        wall.box('stone' if i % 11 == 2 else 'coping', start+(i+.5)*length,
                                 y, cap-.14, length-.006, 1.36, .14, bevel=.009)
                    for t in (.24, .5, .82):
                        bollard(wall, start+t*(stop-start), y, cap, fine)
                    if detail != 'far':
                        ladder = part('ladder'+str(sign))
                        u, v = (start+stop)/2+1.38, centre+sign*(lane-.13)
                        for i in (-.21, .21):
                            ladder.turned('zinc', u+i, v, [(base,.027),(cap+.63,.027)])
                            ladder.rod('zinc', (u+i,v,cap+.61), (u+i,y,cap+.61), .027)
                            ladder.turned('zinc', u+i, y, [(cap,.027),(cap+.61,.027)])
                        for i in range(int((cap-base)/.29)):
                            h = cap-.12-i*.29
                            ladder.rod('zinc', (u-.21,v,h), (u+.21,v,h), .018)
            if not j:
                _gate(part, 'upper', a, lane, base, cap, st.upper, 0., item, detail, centre)
            opening = st.lower if j+1 == stages else min(st.lower, states[j+1].upper)
            _gate(part, 'lower', b if moving else stop, lane, base, cap, opening,
                  st.paddle, item, detail, centre)
            pool = part('pool')
            for sign in (-1, 1):
                y = centre+sign*lane
                pool.face('water', *[(start-mitre,centre,st.level), (stop-mitre,centre,st.level),
                                     (stop,y,st.level), (start,y,st.level)][::sign])
    reaches.append((b, last, state.low, state.low))
    if double:
        wall.box('concrete', x, 0, base, b-a, .49, top-base)
        for u, v in ((first,a), (last,b)):
            nose = u+math.copysign(.48,v-u)
            wall.turned('concrete', nose, 0, [(base,.47), (top-.17,.47), (top-.12,.41)], 24)
            for h in (state.low+.12, top-.34):
                wall.turned('iron', nose, 0, [(h-.06,.5), (h+.06,.5)], 24)
            wall.loft('concrete', [[(i,-d,base), (i,d,base), (i,d,h), (i,-d,h)]
                                   for i,d,h in ((nose,.47,top-.17), (v,1.5,top))])
    if item['ponds']:
        _ponds(make, item, state, half+(5 if bypass else 0), base, top)
    # A single reach splits at the centre pier of a double lock.
    for name, u, v, h in (('inlet', first, a, state.high), ('outlet', last, b, state.low)):
        pool = make(name)
        for side in (-1, 1):
            far = side*(mouth if side < 0 else bank)
            if double:
                centre = side*(lane+1.5)
                for k, point in enumerate((1.5, half)):
                    offset = k*far
                    pool.face('water', (u,far/2,h), (v-mitre,centre,h),
                              (v,side*point,h), (u,offset,h))
            else:
                pts = [(u,0,h), (v-mitre,0,h), (v,side*half,h), (u,far,h)]
                if name == 'outlet':
                    pts = [pts[1], pts[0], pts[3], pts[2]]
                pool.face('water', *pts[::side])
    for side in (-1, 1):
        light = make('signal'+str(side))
        u = a-1.6 if side == 1 else b+1.6
        t = 1.6/(a-first)
        y = side*(half+1.01+((bank if side == 1 else mouth-.64)-half)*t)
        lower = (state.low if moving else states[-1].high)+section.freeboard
        foot = top if side == 1 else lower-t*(lower-state.low-section.freeboard)
        light_top = top if side == 1 else lower
        light.turned('iron', u, y, [(foot, .068), (light_top+1.93, .068)])
        light.box('iron', u, y, light_top+1.35, .29, .41, .83, bevel=.05)
        green = (states[0].upper if side == 1 else states[-1].lower) == 1
        for j in (0, 1):
            colour = ('go' if green else 'iron') if j == 0 else ('iron' if green else 'stop')
            light.rod(colour, (u, y, light_top+1.56+j*.38), (u-side*.2, y, light_top+1.56+j*.38), .13, 12)
        for u, v, h in ((a, first, state.high), (b, last, state.low)):
            split = side == -1 and bypass
            cap = top if u == a else (state.low if moving else states[-1].high)+section.freeboard
            sections = ((u, half, 1.28, cap), (v, mouth if split else bank, .06 if split else 1.28, h+section.freeboard))
            if split:
                wall.turned('wood', v, -mouth, [(base,.16),(h+section.freeboard+.12,.14)], 16)
                wall.turned('white', v, -mouth, [(h+section.freeboard+.12,.145),(h+section.freeboard+.21,.13)])
            wall.loft('concrete', [[(i, side*w, base), (i, side*(w+d), base),
                                    (i, side*(w+d), z), (i, side*w, z)] for i, w, d, z in sections])
    # Dry ground follows both splays. Leave a proper opening for the bypass.
    earth = make('bank')
    outer = max(section.width/2+section.path+section.run+2.06, half+8., half+3.1+4*item['ponds'])
    for sign in (-1, 1):
        spill = sign < 0 and item.get('weir', True)
        edge = half+1.28
        strips = [(edge, half+2.32), (half+5.68, outer)] if spill else [(edge, outer)]
        if sign < 0 and item['ponds']:
            inside = half+(5 if spill else 0)+1.78
            strips[-1] = (strips[-1][0], inside)
            outside = inside+4*(item['ponds']-1)+3.64
            strips.append((outside, outer))
            for u, v in ((a, x-.36*item['span']), (x+.36*item['span'], b)):
                earth.face('grass', (u,-inside,top-.013), (v,-inside,top-.013),
                           (v,-outside,top-.013), (u,-outside,top-.013))
            for j in range(1,item['ponds']):
                y = -(inside+4*j)
                earth.face('grass', (a,y,top-.013), (b,y,top-.013),
                           (b,y+.36,top-.013), (a,y+.36,top-.013))
        for inside, outside in strips:
            for j, st in enumerate(states):
                u, v = a+j*(b-a)/stages, a+(j+1)*(b-a)/stages
                h = st.high+section.freeboard-.013
                h2 = st.low+section.freeboard-.013 if moving else h
                earth.face('grass', (u,sign*inside,h), (v,sign*inside,h2),
                           (v,sign*outside,h2), (u,sign*outside,h))
                if outside == outer:
                    earth.face('stone', (u,sign*outside,h), (v,sign*outside,h2),
                               (v,sign*outside,base-1.42), (u,sign*outside,base-1.42))
                if moving and inside == edge:
                    earth.face('concrete', (u,sign*inside,h), (v,sign*inside,h2),
                               (v,sign*inside,base-1.42), (u,sign*inside,base-1.42))
                if j+1 < stages:
                    earth.face('stone', (v,sign*inside,h), (v,sign*outside,h),
                               (v,sign*outside,h-step), (v,sign*inside,h-step))
        end_top = (state.low if moving else states[-1].high)+section.freeboard
        for u, v, z in ((first, a, top), (last, b, state.low+section.freeboard)):
            cap = top if v == a else end_top
            earth.face('stone', (u,sign*outer,z-.013), (v,sign*outer,cap-.013),
                       (v,sign*outer,base-1.42), (u,sign*outer,base-1.42))
            shoulder, edge = bank+1.28, half+1.28
            if spill:
                earth.face('grass', (u, -mouth-.06, z-.013), (v, -edge, top-.013),
                           (v, -half-2.32, top-.013))
                shoulder, edge = bank+.06, half+5.68
            earth.face('grass', (u, sign*shoulder, z-.013), (v, sign*edge, cap-.013),
                       (v, sign*outer, cap-.013), (u, sign*outer, z-.013))
    # Piled waiting stage in each splay, clear of the mitre sweep.
    if detail != 'far':
        for u, v, h, tag in ((first,a,state.high,'high'), (last,b,state.low,'low')):
            jetty = make('waiting/'+tag)
            sign = 1 if bypass else (-1 if item['setup'] == 1 else 1)
            depth = min(.84, bank*.21)
            for i in range(3+item['setup']):
                t = .04+.49*i/(3+item['setup'])
                t2 = t+.49/(3+item['setup'])
                pts = [(u+(v-u)*f, sign*(bank+(half-bank)*f-d), h+.31)
                       for f, d in ((t,0),(t,depth),(t2,depth),(t2,0))]
                jetty.loft('oak', [pts, [(r,s,z+.085) for r,s,z in pts]])
                if i % 2 == 0:
                    r,s,z = pts[1]
                    jetty.turned('wood', r, s, [(base,.088), (z+.32,.076)])
                    jetty.turned('white', r, s, [(z+.32,.078), (z+.42,.075)])
    x_house = a+item['length']*.5 if not moving else a+4
    if detail != 'far':
        path = make('path')
        path.box('gravel', x_house, half+2.15, top-.023, 1.42, 1.89, .03)
        for side, u, h in ((1, a, top), (-1, b, state.low+section.freeboard)):
            sign = make('sign'+str(side))
            v = side*(half+1.64)
            sign.turned('iron', u, v, [(h-.22,.055),(top+1.44,.055)])
            sign.box('red', u, v, top+.98, .068, .72, .56)
            sign.box('white', u, v, top+1.18, .082, .6, .16)
    house(make('keeper'), x_house, half+5., top, fine)
    if item.get('weir', True):
        m = make('weir')
        y = -half-4.
        weir(m, x, y, state.high, state.low, 3., item['setup'])
        for u, v, h in ((first, a, state.high), (last, b, state.low)):
            m.face('water', (u, -bank, h), (v, y-1.5, h), (v, y+1.5, h), (u, -mouth-.06, h))
            for near, far, direction in ((-bank, y-1.5, -1), (-mouth-.06, y+1.5, 1)):
                m.loft('concrete', [[(i, q, base), (i, q+direction*d, base),
                                     (i, q+direction*d, cap), (i, q, cap)]
                                    for i, q, d, cap in ((u, near, .06, h+section.freeboard), (v, far, .18, top))])
        for u, v, h in ((a, x-2, state.high), (x+2, b, state.low)):
            m.face('water', (u, y-1.5, h), (v, y-1.5, h), (v, y+1.5, h), (u, y+1.5, h))
            for sign in (-1, 1):
                m.box('concrete', (u+v)/2, y+sign*1.68, base, v-u, .36, top-base)
