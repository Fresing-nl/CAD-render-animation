"""One lane of a counterbalanced lift or longitudinal incline. Local metres, x downhill."""
import math

from .details import bollard


def _rail(m, a, b, y, z, detail):
    if detail == 'far':
        return
    n = math.ceil((b-a)/2)
    for i in range(n+1):
        m.box('zinc', a+(b-a)*i/n, y, z, .055, .055, 1.06)
    for h in (.53, 1.06):
        m.box('yellow' if h > 1 else 'zinc', (a+b)/2, y, z+h-.025, b-a, .05, .05)


def _hall(m, x, length, radius, z, detail):
    """Enclosed machinery floor with a continuous strip of windows."""
    m.box('steel', x, 0, z, length, 2*radius, 3.2, bevel=.15)
    m.box('zinc', x, 0, z+3.2, length+.4, 2*radius+.4, .18)
    for sign in (-1, 1):
        for end in (False, True):
            span = 2*radius if end else length
            def panel(look, u, h, width, depth, height):
                if end:
                    m.box(look, x+sign*length/2, u, z+h, depth, width, height)
                else:
                    m.box(look, x+u, sign*radius, z+h, width, depth, height)
            panel('glass', 0, .86, span-.6, .05, 1.48)
            panel('white', 0, .76, span-.42, .14, .1)
            if detail != 'far':
                n = math.ceil(span/1.55)
                for i in range(n+1):
                    panel('zinc', (span-.6)*(i/n-.5), .84, .07, .1, 1.55)
    for u in (-.26, .26):
        m.box('steel', x+length*u, 0, z+3.38, length*.21, radius, .54, bevel=.11)


def _doors(make, name, dock, lip, sign, half, level, water, depth, free, clearance, opening, detail):
    """A fixed stop gate and a second leaf carried by the caisson."""
    sill = make('sill' if sign < 0 else 'lower/sill')
    sill.box('stone', dock+sign*.4, 0, level-depth-.36, .8, 2*half, .36)
    stroke = depth+clearance+.2
    for fixed, x, z in ((True, dock+sign*.22, level), (False, lip-sign*.17, water)):
        gate = make(name if fixed else 'tray/'+name)
        frame = make(name+'/portal' if fixed else 'tray/'+name+'/portal')
        bottom = z-depth
        head = z+free+stroke+.48
        h = bottom+opening*stroke
        gate.box('steel', x, 0, h, .16, 2*half, depth+free)
        for k in range(math.ceil(depth+free)+1):
            gate.box('rust', x, 0, h+(depth+free-.1)*k/math.ceil(depth+free), .22, 2*half, .1)
        for d in (-1, 1):
            y = d*(half+.18)
            frame.box('concrete' if fixed else 'blue', x, y, bottom, .32, .36, head-bottom)
            frame.rod('iron', (x, d*(half-.1), h+depth+free), (x, d*(half-.1), head), .034)
            frame.rod('zinc', (x-.15, y, head), (x+.15, y, head), .23, 12)
        frame.box('steel', x, 0, head-.17, .32, 2*half+.8, .38)
        if detail == 'near':
            for j in range(1, math.ceil(2*half)):
                gate.box('iron', x, half*(2*j/math.ceil(2*half)-1), h, .2, .07, depth+free)


def _vertical(make, site, state, a, b, w, base, rim, roof, detail):
    track, weights, cables = make('guides'), make('weights'), make('ropes')
    shoes = make('shoes')
    travel = state.high-state.level
    pitch = (b-a-4)/(site['setup']+1)
    _hall(make('hall'), (a+b)/2, b-a-1, w+3.55, roof+1.3, detail)
    track.box('concrete', (a+b)/2, 0, base-1.6, b-a, 2*w+7, .45)
    for i in range(site['setup']+2):
        x = a+2+i*pitch
        track.box('steel', x, 0, roof+1, 1.38, 2*w+6.6, .3)
        for sign in (-1, 1):
            # Two cheeks carry the axle. Leave the slot between them open.
            for d in (-1, 1):
                u = x+d*.58
                track.box('concrete', u, sign*(w+1.97), base-1.15, .32, 1.78, roof-base+2.15, bevel=.06)
                track.box('iron', u, sign*(w+1.065), base-1, .14, .08, roof-base+1)
                shoes.box('yellow', u, sign*(w+.98), rim-.64, .22, .14, .59)
            if i and detail != 'far':
                y = sign*(w+2.89)
                for xx in (x-pitch+.58, x-.58):
                    for height in (base, roof):
                        track.box('steel', xx, y, height-.33, .54, .12, .66, bevel=.04)
                        for dz in (-.22,.22):
                            track.rod('zinc', (xx,y,height+dz), (xx,y+sign*.12,height+dz), .046)
                for h, k in ((base, roof), (roof, base)):
                    track.rod('rust', (x-pitch+.58, y, h), (x-.58, y, k), .086)
            # Weight rises by precisely the distance paid out on the trough side.
            top = roof-1.24-site['drop']+travel
            weights.box('iron', x, sign*(w+2.52), top-1.45, .8, .74, 1.45, bevel=.06)
            for k in range(5):
                weights.box('steel', x, sign*(w+2.52), top-1.4+k*.28, .81, .77, .23)
            axis = sign*(w+1.62)
            track.rod('steel', (x-.8, axis, roof), (x+.8, axis, roof), .18, 12)
            for dx in ((-.23, 0, .23) if detail != 'far' else (0,)):
                u = x+dx
                track.rod('rust', (u-.082, axis, roof), (u+.082, axis, roof), .87, 24)
                cables.rod('iron', (u, axis-sign*.9, rim), (u, axis-sign*.9, roof), .034)
                cables.rod('iron', (u, axis+sign*.9, top), (u, axis+sign*.9, roof), .034)
                if detail == 'near':
                    for k in range(12):
                        def point(j):
                            return u, axis+.9*math.cos(j*math.pi/12), roof+.9*math.sin(j*math.pi/12)
                        cables.rod('iron', point(k), point(k+1), .034)


def _inclined(make, site, state, a, b, start, w, depth, roof, detail):
    track, bogies = make('guides'), make('bogies')
    cables, weights = make('ropes'), make('weights')
    grade = site['drop']/site['travel']
    def rail(x):
        return state.high-depth-1.08-(x-a)*grade
    _hall(make('hall'), a, 5.4, w+3.45, roof, detail)
    # Continuous rail line. The tapered underframe keeps all axles on it.
    track.loft('concrete', [[(u, y, rail(u)+z) for y,z in
                             ((-w-1,-1.7), (w+1,-1.7), (w+1,-1.36), (-w-1,-1.36))]
                            for u in (a, b)])
    for j in range(math.ceil((b-a)/8)):
        x = a+(j+.5)*(b-a)/math.ceil((b-a)/8)
        track.box('concrete', x, 0, rail(b)-1.96, .65, 2*w+1.6, rail(x)-rail(b)+.26, bevel=.1)
    length = site['length']
    cx = a+site['travel']-(start-a)+length/2
    weights.box('steel', cx, 0, rail(cx)-1.12, 1.6, w*.8, .51)
    for sign in (-1, 1):
        y = sign*(w+1.85)
        track.box('concrete', a, y, rail(a)-1.7, 1.7, 1.42, roof-rail(a)+1.7, bevel=.13)
        track.box('concrete', a, y, roof-.59, 5.4, 1.5, .59)
        track.rod('steel', (a, sign*(w+.69), state.high-depth-.6),
                  (a, y, state.high-depth-.6), .46, 16)
        for k in range(2):
            v = sign*(w+.78+.12*k)
            cables.rod('iron', (a, v, rail(a)+.94), (start+.62, v, rail(start+.62)+.94), .04)
            cables.rod('iron', (a, v, rail(a)+.02), (cx, v, rail(cx)+.02), .04)
        weights.box('iron', cx, sign*(w+.88)/2, rail(cx)-1.32, .26, w+.88, .21)
        weights.box('iron', cx, sign*(w+.84), rail(cx)-1.32, .22, .24, 1.38)
        bogies.box('rust', start+.62, sign*(w+.5), rail(start+.62)+.85, .3, .92, .4)
        track.loft('concrete', [[(u,sign*(w+.25+d),rail(u)+z) for d,z in
                                ((-.13,-1.36),(.13,-1.36),(.13,-.52),(-.13,-.52))]
                               for u in (a,b)][::sign])
        track.loft('concrete', [[(u,sign*(w*f+d),rail(u)+z) for f,d,z in
                                ((.5,-.14,-.65),(1,.4,-.65),(1,.4,-.52),(.5,-.14,-.52))]
                               for u in (a,b)][::sign])
        for frac in (.55, .87):
            v = sign*w*frac
            track.loft('stone', [[(u,v+d,rail(u)+z) for d,z in
                                  ((-.12,-.52),(.12,-.52),(.12,-.15),(-.12,-.15))]
                                 for u in (a,b)])
            track.rod('rust', (a,v,rail(a)-.08), (b,v,rail(b)-.08), .08, 8)
            prev = None
            count = max(site['setup']+1, math.ceil(length/5))
            for j in range(count):
                x = start+.72+(length-1.44)*j/(count-1)
                h = rail(x)+.24*math.hypot(1, grade)
                top = state.level-depth-.31
                # A continuous web ties the axle pedestals together, with
                # a triangular plate where each diagonal meets the post.
                if prev:
                    bogies.loft('blue', [[(u,v+d,k+dz) for d,dz in
                                          ((-.095,.08),(.095,.08),(.095,.39),(-.095,.39))]
                                         for u,_,k in (prev,(x,v,h))])
                    bogies.loft('steel', [[(x,v+d,h+.1), (x-.52,v+d,h+.21), (x,v+d,h+.55)]
                                          for d in (sign*.09,sign*.15)][::sign])
                bogies.rod('iron', (x,v-.105,h), (x,v+.105,h), .24, 16)
                bogies.rod('steel', (x,v-sign*.14,h), (x,v-sign*.105,h), .29, 16)
                bogies.rod('zinc', (x,v-sign*.17,h), (x,v+sign*.17,h), .096, 12)
                bogies.box('blue', x, v, h, .26, .13, top-h)
                if detail != 'far':
                    bogies.box('rust', x, v+sign*.19, h-.09, .42, .075, .19, bevel=.025)
                    bogies.rod('zinc', (x,v+sign*.22,h), (x,v+sign*.25,h), .07, 8)
                if prev:
                    bogies.rod('steel', prev, (x,v,h), .12, 8)
                    bogies.rod('blue', (prev[0],v,top-.12), (x,v,top-.12), .17, 8)
                    bogies.rod('rust', prev, (x,v,top), .095)
                prev = (x,v,h)


def draw(make, site, section, state, detail, reaches):
    a, b = site['s']-site['span']/2, site['s']+site['span']/2
    first, last = site['start'], site['end']
    w, free, depth = site['width']/2, section.freeboard, section.depth
    z = state.level
    start = a+site['travel']*((state.high-z)/site['drop'])
    stop = start+site['length']
    mid, rim, bottom = (start+stop)/2, z+free, z-depth
    # Only the trough is wet between the fixed gates.
    reaches.extend(((first, a, state.high, state.high), (start, stop, z, z), (b, last, state.low, state.low)))
    make('pool').face('water', (start,-w,z), (stop,-w,z), (stop,w,z), (start,w,z))
    tray = make('tray')
    tray.box('iron', mid, 0, bottom-.36, stop-start, 2*w+1.9, .36)
    for sign in (-1, 1):
        y = sign*(w+.13)
        tray.box('steel', mid, y, bottom, stop-start, .26, depth+free)
        tray.box('rust', mid, sign*(w+.5), rim-.14, stop-start, 1, .14)
        _rail(tray, start+.42, stop-.42, sign*(w+.93), rim, detail)
        n = math.ceil((stop-start)/1.8)
        for j in range(n):
            x = start+(j+.5)*(stop-start)/n
            tray.box('blue', x, sign*(w+.49), bottom, .14, .59, depth+free-.14)
    clearance = max(section.height, 3.)
    roof = state.high+free+depth+clearance+1.64
    if site['travel']:
        _inclined(make, site, state, a, b, start, w, depth, roof, detail)
    else:
        _vertical(make, site, state, a, b, w, state.low-depth, rim, roof, detail)
    bridge = make('aqueduct')
    earth = make('bank')
    for sign, u, v, lip, h, opening in ((-1, a, first, start, state.high, state.upper),
                                        (1, b, last, stop, state.low, state.lower)):
        name = 'upper' if sign < 0 else 'lower'
        _doors(make, name, u, lip, sign, w, h, z, depth, free, clearance, opening, detail)
        bank = section.width/2
        make('inlet' if sign < 0 else 'outlet').face('water', *[
            (u,-w,h), (v,-bank,h), (v,bank,h), (u,w,h)][::sign])
        bridge.loft('concrete', [[(x,y,k) for y,k in ((-r-1.3,h-depth-.56),(r+1.3,h-depth-.56),
                                                       (r+1.3,h-depth),(-r-1.3,h-depth))]
                                 for x,r in ((u,w),(v,bank))][::sign])
        for d in (-1, 1):
            bridge.loft('concrete', [[(x,d*(r+dy),h+dz) for dy,dz in
                                      ((0,-depth), (1.3,-depth), (1.3,free), (0,free))]
                                     for x,r in ((u,w),(v,bank))][::sign*d])
            if detail != 'far':
                for i in range(11):
                    t = i/10
                    x, y = u+t*(v-u), d*(w+t*(bank-w)+1.18)
                    bridge.box('steel', x, y, h+free, .08, .08, 1.06)
                    if i:
                        bridge.rod('rust', prev, (x,y,h+free+1.06), .065)
                    prev = (x,y,h+free+1.06)
                    if i in (3, 7):
                        bollard(bridge, x, y-d*.66, h+free, detail == 'near')
        for j in range(1, 5):
            t = (j-.5)/4
            x, r = u+t*(v-u), w+t*(bank-w)
            bridge.box('stone', x, 0, state.low-depth-2, .82, 2*r+1.2, h-state.low+1.44, bevel=.1)
    # Lower the surrounding grass along the bridge, leaving the span exposed.
    edge = max(w+3.7, bank+1.3)
    outer = edge+7
    floor = state.low-depth-2
    if site['travel']:
        floor -= .96+site['length']*site['drop']/site['travel']
        for u, v, h in ((first,a,state.high), (b,last,state.low)):
            bridge.box('concrete', (u+v)/2, 0, floor-.05, v-u, 2*w+1.6, state.low-depth-1.95-floor)
    for d in (-1, 1):
        for u, v, r, s, h, k in ((first,a,bank+1.3,edge,state.high+free,floor),
                                 (a,b,edge,edge,floor,floor), (b,last,edge,bank+1.3,floor,state.low+free)):
            earth.face('grass', *[(u,d*r,h), (v,d*s,k), (v,d*outer,k), (u,d*outer,h)][::d])
            earth.face('stone', (u,d*r,h), (v,d*s,k), (v,d*s,floor-1), (u,d*r,floor-1))
    earth.box('grass', (first+last)/2, 0, floor-.38, last-first, 2*edge, .36)
