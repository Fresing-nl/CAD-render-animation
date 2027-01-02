"""Bank pivot swing bridge. The ends and fixed lips are concentric about the bearing."""
import math


def dimensions(section, setup):
    half = .5+.85*setup
    pivot = section.width/2+section.run+half+.54
    return half, pivot, half+1.6, 2*pivot


def _race(m, x, y, z, radius):
    # Annular plate. Keep the centre open for the kingpin.
    m.loft('iron', [[(x+r*math.cos(i*math.tau/48), y+r*math.sin(i*math.tau/48), z+h)
                     for r,h in ((radius-.14,0), (radius-.14,.065), (radius+.14,.065), (radius+.14,0))]
                    for i in range(49)])


def draw(make, item, section, z, detail):
    half, offset, heel, nose = dimensions(section, item['setup'])
    side, x, t = item['side'], item['s'], item['slider']
    pivot = side*offset
    top = z+section.freeboard
    floor = top+.89
    road = floor+.42
    r = min(1.34, half-.27)
    bearing, wheels = make('bearing'), make('rollers')
    bearing.turned('concrete', x, pivot, [(z-section.depth,r+.58),(top+.32,r+.35),(floor-.34,r+.35)], 40)
    bearing.turned('iron', x, pivot, [(floor-.34,.38),(floor-.21,.42),(floor-.16,.24),(floor,.24)], 24)
    _race(bearing, x, pivot, floor-.34, r)
    _race(bearing, x, pivot, floor-.065, r)
    for i in range(16):
        co, si = math.cos(i*math.pi/8), math.sin(i*math.pi/8)
        def point(d):
            return x+d*co, pivot+d*si, floor-.17
        wheels.rod('steel', point(r-.125), point(r+.125), .105, 12)
        wheels.rod('zinc', point(r-.19), point(r+.19), .035)
        if detail == 'near':
            u,v,_ = point(r+.24)
            bearing.turned('iron', u, v, [(floor-.34,.04),(floor-.3,.04)], 6)

    def phase(start, end):
        f = max(0, min(1, (t-start)/(end-start)))
        return f*f*(3-2*f)

    deck = make('')
    curb = make('approaches')
    wedges, arms, signals = make('wedges'), make('arms'), make('lamps')
    # Sweep sections across the width, with matching circular abutments.
    cuts = [half*(i/12-1) for i in range(25)]
    def arc(radius, u):
        return math.sqrt(radius*radius-u*u)
    def slab(m, look, low, high, ends):
        rings = []
        for u in cuts:
            a,b = sorted(pivot-side*d for d in ends(u))
            rings.append([(x+u,a,low), (x+u,b,low), (x+u,b,high), (x+u,a,high)])
        m.loft(look, rings)
    for look, low, high in (('steel', floor,road-.09), ('oak' if item['setup']==1 else 'asphalt',road-.09,road)):
        slab(deck, look, low, high, lambda u: (-arc(heel,u), arc(nose,u)))
    for end, radius in ((-1, heel), (1, nose)):
        d = -side*end
        y = pivot+d*(radius+1.72)
        def approach(u):
            return end*arc(radius+.06,u), end*(radius+3.1)
        slab(curb, 'concrete', top-.14, floor-.34, approach)
        slab(curb, 'stone', floor-.34, road-.09, lambda u: (end*arc(radius+.8,u), end*(radius+3.1)))
        slab(curb, 'asphalt', road-.09, road, approach)
        # Approach returns to road grade. The upright edge carries the fixed arm.
        curb.loft('asphalt', [[(x+u,pivot+d*v,k) for u,k in
                              ((-half,top-.05),(half,top-.05),(half,h),(-half,h))]
                             for v,h in ((radius+3.1,road), (radius+16,top+.035))][::-d])
        for sign in (-1, 1):
            guard = x+sign*(half-.085)
            for i in range(10):
                yy = pivot+d*(radius+.18+1.6*i)
                h = road-max(0.,1.6*i+.18-3.1)*(road-top-.035)/12.9
                curb.box('steel', guard, yy, h, .075, .075, 1.1)
                if i:
                    for dz in (.58,1.1):
                        curb.rod('white', (guard,old_y,old_h+dz), (guard,yy,h+dz), .034)
                old_y, old_h = yy, h
            u = sign*half*.71
            lip = pivot+d*arc(radius,u)
            curb.box('concrete', x+u, lip, top, .55, 1.1, floor-top-.34)
            # Withdraw the tapered shoe into a recess below the approach.
            release = phase(15,25)
            wedges.loft('rust', [[(x+u+q,lip+d*(v+.59*release),floor+h)
                                   for v,h in ((-.43,-.34),(.04,-.34),(.04,0),(-.43,-.055))]
                                  for q in (-.18,.18)][::d])
        hinge = x+d*(half-.19)
        curb.box('white', hinge, y, road, .28, .36, 1.04, bevel=.04)
        curb.box('red', hinge, y, road+.8, .31, .38, .32, bevel=.04)
        tilt = (1-phase(0,15))*math.radians(84)
        def tip(i):
            length = (2*half-.38)*i/11
            return hinge-d*math.cos(tilt)*length, y, road+1+math.sin(tilt)*length
        for i in range(11):
            arms.rod('white' if i%2 else 'red', tip(i), tip(i+1), .073, 8)
        pole = x-d*(half-.16)
        signals.turned('iron', pole, y, [(road,.09),(road+2.8,.064)])
        signals.box('iron', pole, y, road+1.87, .39, .24, .93, bevel=.05)
        for i, colour in enumerate(('go','stop')):
            h = road+2.1+i*.46
            signals.rod(colour if bool(t) == bool(i) else 'steel',
                        (pole,y,h), (pole,y+d*.15,h), .148, 16)

    for sign in (-1, 1):
        u = half-.115
        a, b = pivot+side*(arc(heel,u)-.15), pivot-side*(arc(nose,u)-.15)
        v = x+sign*u
        deck.box('zinc', v, (a+b)/2, road, .17, abs(b-a), .105)
        deck.box('white', v, (a+b)/2, road+1.14, .09, abs(b-a), .078)
        deck.box('steel', v, (a+b)/2, road+.62, .05, abs(b-a), .05)
        n = math.ceil(abs(b-a)/1.52)
        for i in range(n+1):
            y = a+(b-a)*i/n
            deck.box('steel', v, y, road+.105, .062, .08, 1.04)
            if detail != 'far':
                deck.box('blue', v, y, floor-.04, .18, .13, .39)
                deck.box('white', v-sign*.23, y, road, .08, .54, .006)
        if detail != 'far':
            for j in range(1, n):
                deck.box('blue', v, a+(b-a)*(j-.5)/n, floor-.04, .16, abs(b-a)/n, .085)
    # The complete deck including guards turns about one fixed vertical axis.
    angle = math.pi*.5*phase(25,100)
    c, s = math.cos(angle), math.sin(angle)
    deck.vertices = [(x+c*(u-x)-s*(v-pivot), pivot+s*(u-x)+c*(v-pivot), h)
                     for u,v,h in deck.vertices]
    fenders = make('fenders')
    for sign in (-1, 1):
        v = sign*(section.width/2-.37)
        for direction in (-1, 1):
            u = x+direction*(half+2.5)
            for delta in (-1.68,0,1.68):
                fenders.turned('wood', u+delta, v, [(z-section.depth,.16),(top+.34,.135)])
                fenders.turned('white', u+delta, v, [(top+.34,.14),(top+.51,.13)])
            for h in (.18,.72):
                fenders.box('wood', u, v-sign*.17, z+h*section.freeboard, 4.12, .17, .18, bevel=.05)
