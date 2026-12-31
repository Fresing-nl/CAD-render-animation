"""0890e4 · A walking carriage and opposed hydraulic climbing locks."""
import numpy as np

from . import fit as F, plain as P, ship_kit as K
from .dredge_gear import beam


def _frame(out, name, x, y, z, outer, inner, h, mat="casing"):
    for s in (-1,1):
        a = (outer+inner)*s/2
        out.extend([P.rbox(name,mat,(outer-inner,2*outer,h),(x+a,y,z)),
                    P.rbox(name,mat,(2*inner,outer-inner,h),(x,y+a,z))])


def _walk(p, v, out, many):
    x, g, a, b = p.carrier, p.g, p.rail, p.rail+p.travel
    for s in (-1,1):
        y = s*1.28*g
        out += [P.slab("TRACK","casing",a-2*g,b+2*g,y-.2*g,y+.2*g,0,.4),
                P.slab("SKID","steel",a-2*g,b+2*g,y-.25*g,y+.25*g,.4,.45)]
        for t in (-1,1):
            out.append(P.rbox("SLIDE STOP","yellow",(.3*g,.56*g,.36),((a if t<0 else b)+t*1.82*g,y,.63)))
            out.append(P.rbox("SHOE","bronze",(.43*g,.59*g,.1),(x+t*1.18*g,y,.50)))
            if v.near:
                xx = x+t*1.18*g
                out.append(P.cyl("SIDE ROLLER","steel",(xx,y+s*.36*g,.27),(xx,y+s*.36*g,.56),.11*g))
        if v.near:
            z = .35 if x == a or x == b else .45
            out.append(P.cyl("RAIL DOG", "signal",(x,y,z),(x,y,.75),.06))
    _frame(out,"CARRIER",x,0,.8,1.58*g,.8*g,.5)
    y = 2.15*g
    anchor = b+4.5*g
    out.extend([P.rbox("SLIDE STOOL","casing",(.52*g,.52*g,.95),(anchor,y,.475)),
                P.rbox("SLIDE LUG","casing",(.5*g,.84*g,.26),(x,1.93*g,.85)),
                P.cyl("WALK BARREL","workgear",(anchor,y,.95),(anchor-4*g,y,.95),.175*g),
                P.cyl("WALK ROD","chrome",(anchor-4*g,y,.95),(x,y,.95),.105*g)])
    if v.near:
        for xx in (anchor,x):
            out.append(P.cyl("SLIDE PIN","steel",(xx,y,.72),(xx,y,1.18),.09*g))
        # Two straight runs share the payout, a rolling half circle connects them.
        y = -2.04*g
        fold = a-1.08*g+(x-a)/2
        chain = [(b,y,.17)]+[(fold-.5*np.sin(t),y,.67-.5*np.cos(t)) for t in np.linspace(0,np.pi,13)]+[(x,y,1.17)]
        for yy in (-.11,0,.11):
            out.append(P.tube("FOLDING FEED","rubber",[(xx,y+yy,z) for xx,y,z in chain],.055,8))
        for xx,z in ((x,1.17),(b,.17)):
            out.append(P.rbox("CARRIER MANIFOLD","steel",(.28,.46,.31),(xx,y,z)))
        out.append(P.rbox("FEED TRAY","casing",(5*g,.52,.085),(a+.95*g,y,.07)))
        many += K.guard([(b+2.35*g,-2.62*g,0),(a-2.42*g,-2.62*g,0),(a-2.42*g,2.64*g,0),(b+2.35*g,2.64*g,0)])


def grip(p, rear):
    """Lower collar travels with the pole. Upper dogs engage only at indexed stops."""
    t = p.step
    if not p.walking:
        return 1.75, True
    release, up, lower, down = (250,270,310,330) if rear else (60,120,210,250)
    dz = p.legs[2 if rear else 0][2] - p.bed + .5
    # Lower lock takes the preload too. Return unloaded on the fixed lock.
    if t<60 or t>=330:
        return 1.50+p.ease_down, t in (0,360)
    if release<=t<=down:
        return .75+dz, up<=t<=lower
    return .75, True


def draw(p, v, out, many, lamps):
    _walk(p,v,out,many)
    g = p.g
    for index,(x,y,z) in enumerate(p.legs):
        rear = index==2
        foot = 1.0 if rear else 0
        head = z+p.pole
        r = .6*g
        out.append(beam("SPUD POINT","worn",(x,y,z),(x,y,z+1.2*g),.35*g,.35*g,w1=2*r,h1=2*r))
        out.append(P.rbox("SPUD","workpipe",(2*r,2*r,p.pole-1.2*g),(x,y,(z+1.2*g+head)/2)))
        out.append(P.rbox("CROWN","upper",(2*r,2*r,.36),(x,y,head+.18)))
        _frame(out,"GUIDE BASE",x,y,foot+.15,1.61*g,.80*g,.30)
        lower, locked = grip(p,rear)
        for h,title in ((3.5,"UPPER LOCK"),(lower,"CLIMBING LOCK")):
            _frame(out,title,x,y,foot+h,1.08*g,.8*g,.35)
        for s in (-1,1):
            for t in (-1,1):
                out.append(beam("GUIDE KNEE","casing",(x+s*1.4*g,y+t*1.4*g,foot+.28),
                                (x+s*.94*g,y+t*.94*g,foot+3.68),.35*g,.35*g,w1=.17*g,h1=.17*g))
            yy = y+s*1.19*g
            out.extend([P.cyl("JACK BARREL","workgear",(x,yy,foot+3.5),(x,yy,foot+2.17),.17*g),
                        P.cyl("JACK ROD","chrome",(x,yy,foot+2.17),(x,yy,foot+lower),.105*g)])
            for h in (lower,3.5):
                out.append(P.cyl("JACK PIN","steel",(x,y+s*.9*g,foot+h),(x,y+s*1.39*g,foot+h),.095*g))
            if not v.near:
                continue
            for h,engaged in ((lower,not locked),(3.5,locked)):
                ht = foot+h
                out.extend([P.cyl("LOCK CAN","yellow",(x+s*1.08*g,y,ht),(x+s*1.57*g,y,ht),.116*g),
                            P.cyl("DOG","steel",(x+s*(.54 if engaged else .78)*g,y,ht),(x+s*1.08*g,y,ht),.06),
                            P.rbox("LOCK SWITCH","lit_green" if engaged else "red",(.12,.12,.064),(x+s*1.35*g,y,ht+.15*g))])
                for i,j in ((s,0),(0,s)):
                    out.append(P.rbox("GUIDE PAD","bronze",((.18 if i else .45)*g,(.45 if i else .18)*g,.3),(x+i*.71*g,y+j*.71*g,ht)))
            out.append(P.tube("JACK LINE","rubber",[(x,yy,foot+3.29),(x+.42*g,yy,foot+3.26),(x+.42*g,yy,foot+2.41),(x,yy,foot+2.37)],.037,8,spline=3))
            out.append(P.rbox("RUB STRIP","steel",(.09,.014,p.pole-2),(x+.34*g,y+s*r,(head+z)/2+.53)))
            out.append(P.cyl("CROWN EYE","steel",(x+s*.31*g-.05,y,head+.46),(x+s*.31*g+.05,y,head+.46),.17*g))
            for h in np.arange(z+2,head-.35,1):
                out.append(P.rbox("METRE BAND","white",(.56*g,.015,.07),(x,y+s*(r+.003),h)))
                if v.close:
                    out.extend(F.letters(str(round(h-z)),.28,lambda a,b: ((x-s*a,y+s*(r+.012),h+.27+b),(0,s,0)),mat="white",name="SCALE"))
                    for tick in range(1,10):
                        out.append(P.rbox("DECIMETRE","white",(.22*g,.015,.024),(x-.14*g,y+s*r,h+tick*.1)))
            if v.close:
                out.append(P.rbox("PIN STRIP","steel",(.012,.22,p.pole-3),(x+s*r,y,z+p.pole/2)))
                for h in np.arange(z+1.5,head-1.49,.25):
                    out.append(P.cyl("PIN BORE","dark",(x+s*r,y,h),(x+s*(r+.009),y,h),.065,10))
        if not rear and v.near:
            inside = -np.sign(y)
            yy = y+inside*1.87*g
            out.append(P.rbox("SERVICE WALK","grating",(3.65*g,.68,.09),(x,yy,3.09)))
            many += K.guard([(x-1.82*g,yy+.31*inside,3.14),(x+1.82*g,yy+.31*inside,3.14)])
            out.extend(F.ladder((x-1.9*g,yy,0),(x-1.9*g,yy,3.14)))
            for sign in (-1,1):
                out.append(beam("WALK BRACKET","casing",(x+sign*g,y+inside*1.04*g,2.23),(x+sign*g,yy,3.07),.13,.14))
                at = (x+sign*.4*g,yy,4.35)
                lamps.append(F.flood(out,"guide%d_%d"%(index,sign),at,(1,0,-.55)))
                out.append(P.cyl("FLOOD POST","steel",(at[0],yy,3.12),at,.04))
