"""Equipment in station coordinates. Closed exit doors represent the boundary
of the visible bore. All roadside dimensions below are visual estimates.
"""
import math

import numpy as np

from .rail_work_mesh import tube


def tracks(d, s, z):
    c = d.c
    if not (c.tram or c.use == "rail"):
        return
    gauge = 1.676 if c.profile_id in ("rail", "rail-double") else 1.435
    if c.width / c.lanes < gauge + .35:
        raise ValueError("The track does not fit the tunnel width.")
    for i in range(c.lanes):
        middle = c.width*((i+.5)/c.lanes-.5)
        for side in (-1, 1):
            y = middle + side*gauge/2
            d.strip(s, y, z+.012 if c.tram else z+.18, .074, "railhead")
            if c.tram:
                d.strip(s, y-side*.06, z+.009, .04, "drain")
            else:
                d.grid(np.stack([np.column_stack((s, np.full_like(s, y+dy), z+h))
                                 for dy, h in ((-.08, .045), (0, .07), (0, .179))], 1), "railweb")
        if not c.tram and d.near:
            a = np.arange(s.min()+.3, s.max(), .65)
            d.box(a, middle, np.interp(a, s, z)+.028, .22, gauge+.78, .056, "sleeper", .012)
        if s.min() == 0 and s.max() == d.length and c.profile_id != "metro":
            high = c.height-.46
            d.strip(s, middle, high, .028, "cable")
            d.box(np.arange(2, d.length, 20), middle, high+.22, .06, .08, .48, "steel")


def _digits(d, values, xs, y, z, size, material="symbol", across=False, direction=-1):
    """Raised seven-segment numerals on side signs or the approach board."""
    strokes = ("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
    centres = []
    for value, x, y in zip(values, xs, np.broadcast_to(y, (len(xs),))):
        label = str(int(round(value)))
        for i, digit in enumerate(label):
            for letter in strokes[int(digit)]:
                u, v, horizontal = ((0, 1, 1), (.5, .5, 0), (.5, -.5, 0), (0, -1, 1),
                                    (-.5, -.5, 0), (-.5, .5, 0), (0, 0, 1))[ord(letter)-97]
                shift = (u+(2.0 if across else 1.5)*(i-(len(label)-1)/2))*size
                centres.append((x, y+direction*shift, z+v*size, horizontal) if across else
                               (x+shift*np.sign(y), y, z+v*size, horizontal))
    if not centres:
        return
    a, b, h, horizontal = np.array(centres).T
    for k in (0, 1):
        m = horizontal == k
        width, height = (size, size*.19) if k else (size*.19, size)
        d.box(a[m], b[m], h[m], .006 if across else width, width if across else .006, height, material)


def _escape(d, side):
    c, plan = d.c, d.out.equipment
    rail = c.use == "rail"
    # A flat lined reveal sits tangent to the circular wall at mid height.
    width = 1.54 if rail else 1.35
    for x in plan.exits:
        wall = d.wall(x,side,1.45)
        y = side*(min(d.wall(x,side,.15), d.wall(x,side,2.4))-.03)
        depth = max(.26, wall-abs(y)+.14)
        d.box(x, y+side*depth/2, 1.37, width+.48, depth, 2.45, "frame", .045)
        d.box(x, y-.028*side, 1.255, width, .055, 2.2, "door", .025)
        d.box(x, y-.092*side, 1.12, width*.84, .074, .08, "steel", .015)
        d.box(x, y-.046*side, 2.81, .94, .15, .41, "exit", .025)
        d.box(x, y-.13*side, 2.81, .05, .01, .28, "symbol")
        for sg in (-1, 1):
            d.boxes([[x+sg*.06, y-.13*side, 2.74]], [.075*sg, 0, .065],
                    [0, .008, 0], [.014*sg, 0, -.018], "symbol")
        if d.near:
            d.box(x, y-.061*side, 1.88, .33, .035, .45, "lens", .017)
            d.box(x+.5*width, y-.06*side, [.41, 1.32, 2.11], .07, .08, .22, "steel", .01)
            d.box(x, side*(c.width/2+.43+d.widening(x,side)), .154, width+.5, .69, .008, "tread")
        if d.offset < 0:
            # One enclosed transverse link, behind the two closed doors.
            extent = abs(d.offset)-abs(y)
            for sg in (-1, 1):
                d.box(x+sg*.91, -d.offset, 1.36, .22, 2*extent, 2.5, "passage")
            d.box(x, -d.offset, [.04, 2.61], 2.04, 2*extent, .22, "passage")
    if not plan.signs:
        return
    ends = np.array([0., *plan.exits, d.length])
    xs = np.asarray(plan.signs)
    right = np.searchsorted(ends, xs)
    y = side*(d.wall(xs,side,1.45)-.088)
    d.box(xs, y, 1.46, 1.94, .12, .36, "exit", .016)
    if d.near:
        d.box(xs, y-.067*side, 1.46, .012, .008, .29, "symbol")
    for sg in (-1, 1):
        face = y-.067*side
        d.box(xs+sg*.76, face, 1.46, .22, .008, .034, "symbol")
        for k in (-1, 1):
            d.boxes(np.column_stack((xs+sg*.83, np.full_like(xs, face), np.full_like(xs, 1.46+k*.04))),
                    [.055*sg, 0, -.045*k], [0, .006, 0], [.012*sg, 0, .014*k], "symbol")
        if d.near:
            dist = ends[right]-xs if sg > 0 else xs-ends[right-1]
            _digits(d, dist, xs+sg*.31, face, 1.46, .093)


def services(d):
    c, plan = d.c, d.out.equipment
    side = -1 if d.offset > 0 else 1
    _escape(d, side)
    wall = -side*c.side(1.22)
    if plan.stations:
        x = np.asarray(plan.stations)
        d.box(x, wall+side*.11, 1.3, .81, .29, 1.42, "cabinet", .035)
        d.box(x, wall+side*.26, 1.33, .66, .036, 1.15, "fire", .012)
        d.box(x, wall+side*.285, 1.52, .48, .025, .32, "symbol")
        d.box(x+.26, wall+side*.305, 1.14, .04, .06, .24, "steel")
        if d.near:
            for a,b in ((.28,.064),(.064,.27)):
                d.box(x, wall+side*.31, 1.52, a, .015, b, "fire")
            d.box(x, wall+side*.298, .96, .41, .02, .14, "lens")
        # A separate wet riser beside the emergency cabinet.
        for x in plan.hydrants:
            x += .86 if x < d.length/2 else -.86
            y = -side*(min(c.side(.2), c.side(.96))-.20)
            d.bars([[x, y, .15]], [[x, y, .98]], tube(.079, 12), [1, 0, 0], "hydrant")
            d.bars([[x, y, .72]], [[x, y+.17*side, .72]], tube(.066, 12), [0, 0, 1], "steel")
            d.bars([[x, y, .96]], [[x, y, 1.01]], tube(.135, 16), [1, 0, 0], "fire")
    if plan.controlled or (plan.stations and d.length > 1000):
        for x in np.arange(10., d.length, 120. if plan.controlled else 220.):
            y = -side*(c.side(3.42)-.21)
            d.box(x, y, 3.46, .46, .24, .24, "camera", .042)
            d.box(x, y-side*.13, 3.54, .12, .4, .08, "steel")
            d.bars([[x-.24, y, 3.46]], [[x-.18, y, 3.46]], tube(.083, 16), [0, 0, 1], "lens")
            d.box(x+.6, y-side*.12, 3.46, .08, .36, .08, "steel")
            a = np.linspace(0, math.tau, 17)
            d.grid(np.stack([np.column_stack((np.full_like(a, x+u), y+r*np.cos(a), 3.45+r*np.sin(a)))
                             for u, r in ((.58,.055),(.81,.106),(.94,.19),(.95,.17),(.61,.04))]), "speaker")
    if d.length > 500:
        # Keep a continuous walk on the exit side, stopping the rail at doors.
        stations = d.lining_stations
        for a,b in zip([0., *[x+1.16 for x in plan.exits]], [*[x-1.16 for x in plan.exits], d.length]):
            s = np.r_[a, stations[(stations>a) & (stations<b)], b]
            y = side*(d.wall(s,side,1.04)-.092)
            q = np.column_stack((s, np.full_like(s, y), np.full_like(s, 1.04)))
            d.bars(q[:-1], q[1:], tube(.034), [0,0,1], "handrail")
            posts = np.arange(a+.2,b,2.4 if d.near else 5)
            d.box(posts, np.interp(posts,s,y)+.05*side, 1.02, .041, .154, .054, "steel")
    low = np.argmin(d.r.p[:, 2])
    if 0 < low < len(d.r.p)-1:
        x, y = d.r.s[low], -side*(c.width/2+.4)
        d.box(x, y, -.44, 1.16, .6, .88, "sump")
        d.box(x, y, .155, 1.15, .58, .01, "drain")
        d.box(np.arange(x-.53,x+.54,.056), y, .165, .023, .56, .01, "steel")


def ventilation(d, ground):
    plan, c = d.out.equipment, d.c
    if not plan.vent:
        return
    if plan.vent == "duct":
        z = c.crown+(.09 if d.recess else 0.)
        # Flat boxes have the plenum in the roof, with flush slot diffusers.
        drop = min(.65, max(.035, z-c.height-.03))
        d.strip(d.s, 0, z-drop, min(2.8, c.half), "duct")
        for sg in (-1, 1):
            d.grid(np.stack([np.column_stack((d.s, np.full_like(d.s, sg*min(1.4,c.half/2)),
                                             np.full_like(d.s, h))) for h in (z-drop,z)], 1), "tray")
        d.box(np.arange(3,d.length,8), 0, z-drop-.01, .34, min(2.4,c.half), .022, "drain")
    if d.length <= 1000 or d.offset > 0:
        return
    x, y = d.length/2, -d.offset
    p = d.r.xyz([[x, 0, 0]])[0]
    level = float(np.asarray(ground(p[:1], p[1:2])).ravel()[0])-p[2]
    if level <= c.crown:
        return
    size = 1.9 if plan.controlled else 1.35
    d.box(x, y, (level+c.crown)/2, 2*size, 2*size, level-c.crown, "shaft")
    d.box(x, y, level-.3, 5*size, 4*size, 1., "concrete", .05)
    d.box(x, y, level+2.32, 4*size, 3*size, 4.5, "brick" if c.finish=="tile" else "panels", .08)
    for side in (-1,1):
        a = y+side*(1.5*size+.02)
        d.box(x, a, level+2.57, 3.4*size, .1, 2.9, "tray")
        d.box(x, a+.1*side, np.arange(level+1.26,level+4,.18), 3.35*size, .22, .085, "louvre", .02)
        d.box(x+side*size*2, y, level+1.32, .15, 1.18, 2.3, "steel")
    d.box(x, y, level+4.62, 4*size+.44, 3*size+.44, .23, "coping", .035)


def controls(d, a, z, sg):
    """Raised boom and open lanes. Both faces look towards arriving traffic."""
    c = d.c
    x = a[0]+sg*4.85
    base = np.interp(4.85, abs(a-a[0]), z)
    w = c.half-.21
    if d.length < 45 or d.far or w < .7:
        return
    pole = -sg*w
    height = base+2.55
    d.bars([[x,pole,base+.14]], [[x,pole,height]], tube(.052), [1,0,0], "steel")
    for dist,r,mat in ((.04,.47,"rim"),(.077,.39,"white")):
        d.bars([[x+sg*dist,pole,height]], [[x+sg*(dist+.035),pole,height]],
               tube(r, 40), [0,0,1], mat)
    # The clearance in metres with one decimal place.
    face = x+sg*.12
    clearance = min(c.height,c.crown-1.22) if d.out.equipment.vent == "jet" else c.height
    _digits(d, [math.floor(clearance*10)], [face], pole, height, .154, "ink", across=True, direction=sg)
    d.box(face, pole+sg*.011, height-.13, .009, .059, .053, "ink")
    for k in (-1,1):
        d.plate([[face,pole-.09,height+k*.32],[face,pole+.09,height+k*.32],
                 [face,pole,height+k*.207]], [1,0,0], .01, "ink")
    if not d.out.equipment.signals:
        return
    high = base+c.height+.78
    d.box(x, [-w,w], (high+base)/2, .18, .18, high-base, "steel", .025)
    d.box(x, 0, high, .28, 2*w+.2, .22, "steel", .025)
    for i in range(c.lanes):
        y = c.width*((i+.5)/c.lanes-.5)
        d.box(x+sg*.19, y, high, .27, .87, .87, "housing", .055)
        d.box(x+sg*.34, y, high, .03, .088, .59, "signal")
        for k in (-1, 1):
            d.boxes([[x+sg*.34,y+.116*k,high-.143]], [.015,0,0],
                    [0,.14*k,.13],[0,-.035*k,.038], "signal")
    x += sg*.58
    d.box(x, -pole, base+.74, .55, .38, 1.24, "cabinet", .045)
    d.box(x, -pole, base+2.48, .13, .13, 3.4, "white", .015)
    d.box(x, -pole, base+np.arange(1.48,4.2,.56), .14, .14, .26, "rim")
