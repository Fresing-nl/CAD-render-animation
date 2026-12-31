"""Drums, fitted metal skins, finials and roofs borne on timber brackets."""
import math

from .church_windows import DARK, GOLD, IRON, STONE, WOOD, pane
from .looks import choice
from .mesh import Mesh


def sign(m, x, y, z, h, kind):
    r = h*.035
    metal = IRON if kind == "cross" else GOLD
    m.lathe([(r*2,z), (r,z+.18*h), (r,z+(.62 if kind=="crescent" else 1)*h)],metal,(x,y),6)
    if kind == "crescent":
        path = [(x+h*.24*math.cos(a),y,z+h*(.76+.24*math.sin(a))) for a in
                (math.radians(42+276*i/16) for i in range(17))]
        m.tube(path,[max(.002,h*.056*math.sin(math.pi*i/16)) for i in range(17)],GOLD,6)
    elif kind == "vane":
        m.box(x-.45*h,x+.5*h,y-r,y+r,z+.6*h,z+.65*h,GOLD)
        q = Mesh(m.tag)
        q.slab([(-.48*h,.45*h),(-.21*h,.6*h),(-.48*h,.8*h)],-r,r,GOLD,back=True)
        q.slab([(.29*h,.47*h),(.64*h,.62*h),(.29*h,.77*h)],-r,r,GOLD,back=True)
        m.add(q,(x,y,z))
    elif kind == "cross":
        m.box(x-.29*h,x+.29*h,y-r,y+r,z+.62*h,z+.7*h,metal)


def bulb(m, at, z, r, h, roof, level, onion=False):
    if onion:
        profile = [(.68,0),(.71,.09),(.9,.19),(1,.34),(.98,.44),(.87,.56),(.52,.71),(.19,.85),(.08,1)]
    else:
        profile = [(math.cos(a),math.sin(a)) for a in (i*math.pi/16 for i in range(9))]
    rows = [(r*s,z+h*t) for s,t in profile]
    n = (8,12,32)[level]
    m.lathe(rows if level else rows[::2],roof,at,n)
    if level == 2:
        for i in range(12):
            a = math.tau*i/12
            m.tube([(at[0]+s*math.cos(a),at[1]+s*math.sin(a),b) for s,b in rows],
                   min(.052,r*.018),roof,5)


def dome(m, at, z, r, h, wall, roof, level, family):
    onion = family == "russian"
    neck = r*(.67 if onion else .96)
    spring = z+h*(.49 if onion else .36)
    drum = 8 if family == "greek" else 12
    m.lathe([(neck,z),(neck,spring)],wall,at,drum,False)
    if level:
        m.lathe([(neck,spring-.19),(neck*1.07,spring-.1),(neck*1.07,spring)],STONE,at,drum,False)
        for i in range(drum):
            a = math.tau*i/drum
            u,v = math.cos(a),math.sin(a)
            q = Mesh(m.tag)
            w = neck*.19
            pane(q,[(-w,h*.07),(w,h*.07),(w,(spring-z)*.69),(0,(spring-z)*.85),(-w,(spring-z)*.69)],-.01,i)
            if level == 2:
                for x in (-w,w):
                    q.box(x-.035,x+.035,-.065,0,h*.07,(spring-z)*.71,STONE)
            dist = neck*math.cos(math.pi/drum)
            m.add(q,(at[0]+u*dist,at[1]+v*dist,z),(-v,u))
    t = .09*h
    bulb(m,at,spring,r,z+h-spring-t,GOLD if onion else roof,level,onion)
    sign(m,*at,z+h-t,t,"cross" if family in ("greek","russian") else "crescent")


def swept(m, x, y, z, w, d, h, roof, level):
    """Eaves curl upwards in both directions. Each ring lands on the bracket line below."""
    n = (2,4,10)[level]
    def ring(scale, rise, lift):
        a,b = w*scale/2,d*scale/2
        corners = [(-a,-b),(a,-b),(a,b),(-a,b)]
        for p,q in zip(corners,corners[1:]+corners[:1]):
            for j in range(n):
                t = j/n
                yield (x+p[0]*(1-t)+q[0]*t,y+p[1]*(1-t)+q[1]*t,z+h*(rise+lift*(2*t-1)**4))
    old = list(ring(.70,-.06,0))
    for scale,rise,lift in [(1,-.02,.16),(1,.05,.16),(.72,.22,.05),(.39,.66,.01),(.22,1,0)]:
        new = list(ring(scale,rise,lift))
        for i in range(4*n):
            m.face([old[i-1],old[i],new[i],new[i-1]],WOOD if rise <= 0 else roof)
        old = new
    m.face(old,roof)
    m.box(x-w*.13,x+w*.13,y-.12,y+.12,z+h,z+h+.19,roof)
    if level:
        for s in (-1,1):
            for i in range(-2,3):
                a = x+w*i*.16
                b = y+s*d*.32
                m.box(a-.18,a+.18,b-.24,b+.24,z-.55,z,WOOD)
                if level==2:
                    m.box(a-.33,a+.33,b-.36,b+.36,z-.39,z-.23,choice("beam","timber red"))
                    m.box(a-.44,a+.44,b-.44,b+.44,z-.23,z-.12,STONE)
