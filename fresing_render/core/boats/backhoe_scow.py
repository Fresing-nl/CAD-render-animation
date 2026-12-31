"""0890e4 · A separate floating body. Only its moorings touch the dredger.
The sides rise vertically over a raked bottom. Each end adds half a wedge
of water. Integrate the same wedges when finding the loaded waterline.
"""
import math
from dataclasses import dataclass

import numpy as np

from . import fit as F, plain as P, ship_kit as K
from .dredge_gear import beam
from .ship_goods import Cargo

DENSITY = 1.8


@dataclass(frozen=True)
class Scow:
    p: object

    @property
    def y(self):
        return self.p.beam/2+1+6*self.p.g

    @property
    def previous(self):
        return 32*10*1.68*self.p.g**3*self.p.fill/100

    def displacement(self, t):
        g = self.p.g
        return 1.025*12*g*(50*g*t+3*t*t/3.6)

    @property
    def weight(self):
        return self.displacement(1.13*self.p.g)+DENSITY*(self.previous+self.p.landed)

    @property
    def draught(self):
        g = self.p.g
        a, b = 3/3.6, 50*g
        return 2*self.weight/(1.025*12*g)/(b+math.sqrt(b*b+4*a*self.weight/(1.025*12*g)))

    @property
    def deck(self):
        return self.p.water-self.draught+3.6*self.p.g

    @property
    def floor(self):
        return self.deck-3.1*self.p.g

    @property
    def depth(self):
        return self.previous/(320*self.p.g**2)

    @property
    def heap(self):
        # Cone of wet soil. Same polygon area and centroid as the rendered pile.
        radius = (self.p.landed*3/(.54*12*math.sin(math.pi/12)))**(1/3)
        y = float(np.clip(14.2*self.p.k, self.y-5*self.p.g+radius, self.y+5*self.p.g-radius))
        return y, radius, .54*radius

    @property
    def cargo(self):
        y, _, h = self.heap
        return (Cargo(DENSITY*self.previous,(0,self.y,self.floor+self.depth/2)),
                Cargo(DENSITY*self.p.landed,(0,y,self.floor+self.depth+h/4)))


def _lines(p, scow, out):
    edge = p.beam/2
    g = p.g
    for i,(a,b) in enumerate(((-7,-7),(-24,-24),(-13,-21),(-23.5,-12))):
        x, xx = a*g,b*g
        top = .86 if i==3 else .56
        path = []
        for u,y,s,z in ((x,edge,1,0),(xx,edge+1,-1,scow.deck)):
            # Wrap on the post inboard of the captive roller.
            out.extend(F.bitts((u,y-s*.69,z),h=top+.1,r=.126,mat="engine"))
            out.extend([P.rbox("FAIRLEAD STOOL","casing",(.47,.35,top-.12),(u,y-s*.15,z+top/2-.06)),
                        P.cyl("ROLLER","steel",(u-.24,y-s*.16,z+top-.10),(u+.24,y-s*.16,z+top-.10),.078)])
            turn = [(u+.22+.15*np.cos(t),y-s*(.69+.15*np.sin(t)),z+top-.18+.02*t) for t in np.linspace(0,math.pi,8)]
            turn.append((u,y-s*.16,z+top))
            path += turn if s>0 else turn[::-1]
        # Short straight leads on either side of the long span prevent
        # a tight reversal of the rope skin around the fairlead.
        a, b = np.array(path[8]), np.array(path[9])
        direction = (b-a)/np.linalg.norm(b-a)
        path[9:9] = [a+.24*direction, b-.24*direction]
        out.append(P.tube("BREAST" if i<2 else "SPRING","rope",path,.028,8))


def draw(p, v, out, many):
    scow = Scow(p)
    g, y, z = p.g, scow.y, scow.deck
    floor = scow.floor
    # Solid bottom, then two side walls and two end tanks. No hidden deck in the well.
    out.append(K.side("SCOW BOTTOM","belly",[(x*g,z+h*g) for x,h in ((-25,-3.6),(25,-3.6),(25.417,-3.1),(-25.417,-3.1))],y-6*g,y+6*g))
    for sign in (-1,1):
        yy = y+sign*5.5*g
        out.append(P.rbox("SCOW SIDE","topside",(32*g,g,3.1*g),(0,yy,(floor+z)/2)))
        out.append(K.side("END TANK","topside",[(sign*x*g,z+h*g) for x,h in ((16,-3.1),(25.417,-3.1),(28,0),(16,0))],y-6*g,y+6*g))
        out.append(P.rbox("COAMING","green",(32*g,.18*g,.8*g),(0,y+sign*5.09*g,z+.4*g)))
        out.append(P.rbox("END COAMING","green",(.18*g,10.52*g,.8*g),(sign*16.09*g,y,z+.4*g)))
        if v.near:
            out.append(P.rbox("RUBBING STRAKE","fender",(55*g,.12,.19),(0,y+sign*6*g,z-.23)))
            out.append(P.rbox("CAP RAIL","steel",(32*g,.31*g,.055),(0,y+sign*5.09*g,z+.8*g)))
            for x in np.linspace(-15.6,15.6,21)*g:
                out.append(beam("COAMING KNEE","green",(x,yy,z),(x,y+sign*5.17*g,z+.72*g),.085,.14))
            many += K.guard([(sign*17*g,y-4.9*g,z),(sign*17*g,y+4.9*g,z)])
            for j in range(8):
                out.append(P.rbox("BOTTOM DOOR","worn",(3.97*g,2.97*g,.06),((4*j-14)*g,y+sign*1.5*g,floor-.029)))
                out.append(P.cyl("DOOR HINGE","steel",((4*j-16)*g,y+sign*3*g,floor),((4*j-12)*g,y+sign*3*g,floor),.046))
    if scow.depth:
        out.append(P.rbox("EARLIER SPOIL","sand",(32*g,10*g,scow.depth),(0,y,floor+scow.depth/2)))
    if p.landed:
        yy,r,h = scow.heap
        out.append(F.cyl("NEW HEAP","sand",(0,yy,floor+scow.depth),(0,yy,floor+scow.depth+h),r,24,r2=.001))
    falling = p.bite*max(0., 1-p.retained/p.bite-p.landed/p.bite) if 18.5<p.scoop<21.2 else 0
    if falling:
        tip = p.point("tooth")
        yy,_,h = scow.heap
        for i in range(11):
            a = (i+.5)/11
            at = (.42*g*np.sin(2*i),tip[1]*(1-a)+yy*a,tip[2]-(tip[2]-floor-scow.depth-h)*a*a)
            out.append(P.rbox("FALLING CLAY","sand",np.full(3,(falling/11)**(1/3)),at,.08))
    out.append(P.rbox("SCOW SHELTER","upper",(4,6,2.7),(-22*g,y,z+1.35),.08))
    out.append(P.rbox("SCOW WINDOWS","glass",(3.45,5.25,1.35),(-22*g,y,z+3.375)))
    out.append(P.rbox("SCOW ROOF","upper",(4,6,.16),(-22*g,y,z+4.13)))
    if v.near:
        many += K.door((-20*g if g==1 else -22*g+2,y,z),0)
        for t in np.linspace(-2.56,2.56,6):
            out.append(P.rbox("SCOW MULLION","upper",(3.53,.1,1.37),(-22*g,y+t,z+3.38)))
        _lines(p,scow,out)
    for x in (-5,-11,-17,-23):
        zf = p.water+.18
        out.append(P.cyl("CONTACT FENDER","fender",(x*g-1.1,p.beam/2+.5,zf),(x*g+1.1,p.beam/2+.5,zf),.5,v.pick(28,16,8)))
        if v.near:
            for t in (-1,1):
                out.append(P.tube("FENDER CHAIN","steel",[(x*g+t,p.beam/2+.5,zf),(x*g+t,p.beam/2+.56,zf+.45),(x*g+t,p.beam/2,0)],.029))
