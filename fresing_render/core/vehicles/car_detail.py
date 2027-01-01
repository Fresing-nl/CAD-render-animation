"""Interior fittings. Full reuses the adjustable cab modules in their driving positions."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from . import kit, parts, modular
from .cab_inside import instruments, pedals, plain_seat, plain_wheel, screen, seats


def cabin(v):
    truck, hand = v.pickup, v.hand
    h = .497 if truck else .273
    rise = .289 if truck else 0
    rear = -2.556 if truck else -2.414
    wheel = (-1.038,hand*.402,.864+rise)
    m = kit.Model([])
    out = m.parts

    def box(name, mat, at, size, r=.01):
        out.append(kit.rbox(name,mat,size,at,r,2))

    # From the toe board to the rear seat crossmember.
    box("FLOOR", "interior", ((rear-.435)/2,0,h-.021),(-rear-.435,1.637,.042))
    box("BULKHEAD", "dark", (-.439,0,h+.278),(.053,1.582,.564))
    box("FASCIA", "interior", (-.628,0,.732+rise),(.365,1.574,.268),.069)
    box("DASH TOP", "black", (-.65,0,.852+rise),(.385,1.569,.077),.033)
    box("BRIGHT STRIP", "rim", (-.814,0,.763+rise),(.009,1.436,.012),.004)
    box("CONSOLE", "black", (-1.186,0,h+.167),(.784,.215,.334),.043)
    box("ARMREST", "seat", (-1.413,0,h+.37),(.337,.212,.077),.034)
    box("GEAR SELECTOR", "grey", (-1.045,0,h+.387),(.088,.063,.12),.026)
    for sign in (-1,1):
        box("SILL", "chassis", (-1.47,sign*.804,h-.021),(1.99,.105,.086),.021)
        box("MAT", "dark", (-.849,sign*.40,h+.006),(.72,.486,.012),.005)
        box("VENT BEZEL", "black", (-.812,sign*.66,.797+rise),(.023,.126,.055))
        if v.close:
            for dz in (-.014,0,.014):
                box("VENT SLAT", "grey", (-.825,sign*.66,.797+rise+dz),(.008,.11,.004),.001)
    if not truck:
        box("LOAD DECK","interior",(-3.157,0,.587),(1.424,1.116,.076))
        for sign in (-1,1):
            box("BOOT TRIM","seat",(-3.166,sign*.68,.812),(1.404,.26,.142),.049)
        box("REAR CROSS MEMBER","black",(-3.852,0,.561),(.17,1.485,.087))
    else:
        box("BACK WALL","interior",(-2.586,0,.885),(.063,1.62,.766))

    def fit(model, at, steering=False):
        for p in model.parts:
            node = "steer" if steering and p.node not in ("body",) else "body"
            # A higher bow clears the low carriage. The pedal spring has
            # tangential tails to avoid a fold at the start of the first turn.
            if p.name in ("TRACK RELEASE","RELEASE GRIP"):
                p = p.moved(t=(0,0,.025))
            if p.name.endswith("RETURN SPRING"):
                y = .037 if p.name.startswith("BRAKE") else -.047
                coil = [(.074+.008*np.cos(t),y+.003+.007*t/(6*np.pi),.032+.008*np.sin(t))
                        for t in np.linspace(0,6*np.pi,73)]
                p = kit.tube(p.name,p.mat,[(.082,y+.003,.007),*coil,(.082,y+.01,.048)],.00075,6)
            out.append(p.moved(t=at,node=node))
        m.lamps.extend(replace(l,at=tuple(np.add(l.at,at))) for l in model.lamps)

    if v.full:
        # The narrow runner assembly fits between sill and tunnel. The three
        # centre pads of a crew bench stand on a shorter two-foot bridge.
        for passenger in (False,True):
            key = "comfort_seat" + ("_passenger" if passenger else "") + "_narrow"
            mod = next(x for x in seats.MODULES if x.id == key)
            values = modular.Values(mod, dict(hand=hand,hip_high=.372 if truck else .333,
                                    back=.407,low_back=.39,foot=.206,armrest="no",web="web",cover="sand"),"full")
            fit(mod.make(values),(-1.429,hand*(-.402 if passenger else .402),h))
        bench = next(x for x in seats.MODULES if x.id=="plain_seat_crew")
        values = modular.Values(bench,dict(hip_high=.352,tunnel_half=.123,web="web",cover="graphite"),"full")
        for p in bench.make(values).parts:
            if p.name.startswith("PLACE "):
                idx = int(p.name.split()[1])
                if idx < 4:
                    out.append(p.moved(t=(rear,.237,h),node="body"))
            else:
                q = p.moved(t=(rear,0,h))
                if np.ptp(q.V[:,1]) > 1.5:
                    q.V[:,1] -= np.sign(q.V[:,1])*.237
                out.append(q)
        controls = SimpleNamespace(lean=-18, hand=hand, dash=(.233,.024,0), wide=.228,
                                   power="on", finish="grey", accent="grey")
        steer = plain_wheel.make(controls,"comfort")
        fit(steer,wheel,True)
        m.steer = wheel,steer.steer[1]
        fit(screen.make(controls,"comfort"),(-.812,0,.881+rise))
        fit(instruments.make(controls,"comfort"),(-.818,wheel[1],.916+rise))
        fit(pedals.make(controls,"comfort"),(-.681,wheel[1],h+.012))
    else:
        for x, ys in ((-1.339,(-.402,.402)),(rear+.26,(-.474,0,.474))):
            for y in ys:
                for size, base, lean in [((.482,.437,.149),(x+.034,y,h+.217),-.1),
                                         ((.135,.423,.614),(x-.162,y,h+.541),-.18),
                                         ((.117,.232,.157),(x-.213,y,h+.913),-.13)]:
                    out.append(plain_seat.pad("SEAT",size,base,lean,level=int(v.close)))
        fit(kit.Model(parts.steering(.185,v.close)),wheel,True)
        m.steer = wheel,(-1.,0.,0.)
        box("MEDIA SCREEN","gloss",(-.831,0,.877+rise),(.038,.286,.147))
    m.made = v.full
    return m
