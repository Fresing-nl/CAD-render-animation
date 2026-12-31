"""Belfries, staged towers, bell walls and minarets. All heights include the final ornament."""
import math

from .church_windows import DARK, GOLD, IRON, STONE, WOOD, bay, disc
from .domes import bulb, sign
from .mesh import Mesh, outline

SIDES = ((1,0),(0,1),(-1,0),(0,-1))


def clock(m, x, z, r, full):
    m.slab(disc(x,z,r),-.12,0,DARK)
    m.ring(disc(x,z,r*1.08),disc(x,z,r),-.14,0,GOLD,out=True)
    if full:
        for i in range(12):
            a = i*math.pi/6
            m.tube([(x+s*math.cos(a),-.16,z+s*math.sin(a)) for s in (.76*r,.9*r)],.027*r,GOLD,4)
    for a,l in ((2.5,.51),(.93,.8)):
        m.tube([(x,-.16,z),(x+l*r*math.cos(a),-.16,z+l*r*math.sin(a))],.045*r,GOLD,5)


def belfry(m, w, z, top, wall, level):
    for dx,dy in SIDES:
        face = Mesh(m.tag)
        for j in range(2):
            q = Mesh(m.tag)
            bay(q,w/2,z,top,.26*w,z+.15*(top-z),.69*(top-z),"round",wall,level,"louvre")
            face.add(q,(j*w/2,0,0))
        m.add(face,((dy-dx)*w/2,-(dx+dy)*w/2,0),(dx,dy))


def tower(m, w, height, style, wall, roof, level, entry=False, head="round", symbol="cross"):
    a = w/2
    end = height*{"battlement":.91,"onion":.68,"needle":.61,"lantern":.52,"helm":.76}.get(style,.65)
    bell = end-min(end*.29,w*.96)
    m.box(-a,a,-a,a,0,bell,wall,skip="f" if entry and level else "")
    if level:
        if entry:
            q = Mesh(m.tag)
            bay(q,w,0,bell,min(2.35,w*.46),0,min(bell*.53,3.8),head,wall,level,"door")
            m.add(q,(-a,-a,0))
        for z in (bell*.55,bell):
            m.box(-a-.12,a+.12,-a-.12,a+.12,z-.17,z,STONE)
        if symbol and bell>w*1.2:
            q = Mesh(m.tag)
            clock(q,0,bell*.76,min(.23*w,.18*bell),level==2)
            m.add(q,(0,-a,0))
        belfry(m,w*.90,bell,end,wall,level)
        for s in (-1,1):
            for t in (-1,1):
                m.box(s*.86*a-.08*w,s*.86*a+.08*w,t*.86*a-.08*w,t*.86*a+.08*w,0,bell-.17,wall)
    else:
        m.box(-a*.9,a*.9,-a*.9,a*.9,bell,end,wall)
    m.box(-a,a,-a,a,end-.15,end,STONE)
    h = height-end
    if style == "battlement":
        for dx,dy in SIDES:
            q = Mesh(m.tag)
            q.box(-a,a,0,.24,end,end+.25*h,wall)
            for i in range(5):
                x = (i-2)*w*.22
                q.box(x-w*.056,x+w*.056,0,.24,end+.25*h,end+.48*h,wall)
            q.lathe([(.085*w,end),(.07*w,end+.45*h),(0,height)],STONE,(a*.89,a*.11),4,False)
            m.add(q,(dy*a,-dx*a,0),(dx,dy))
        return
    tip = height-min(.15*h,1.9) if symbol else height
    if style == "onion":
        m.lathe([(.7*a,end),(.7*a,end+h*.18)],wall,n=8,smooth=False)
        bulb(m,(0,0),end+h*.18,a*1.08,tip-end-h*.18,roof,level,True)
    else:
        start = end
        if style == "lantern":
            for j in range(2):
                r = a*(.78-.19*j)
                top = start+.175*h
                m.lathe([(r,start),(r,top-.14)],DARK,n=8,smooth=False)
                for i in range(8):
                    ang = math.tau*i/8
                    m.lathe([(.07*a,start),(.07*a,top)],wall,(r*math.cos(ang),r*math.sin(ang)),6)
                m.lathe([(r*1.15,top-.17),(r*1.15,top)],wall,n=8,smooth=False)
                start = top
            a *= .64
        if style == "broach":
            # Four corner slopes leave an octagonal seat.
            for dx,dy in SIDES:
                q = Mesh(m.tag)
                q.face([(-a,0,end),(a,0,end),(.38*a,.10*a,end+.09*h),(-.38*a,.10*a,end+.09*h)],roof)
                q.face([(a,0,end),(.9*a,.62*a,end+.09*h),(.38*a,.10*a,end+.09*h)],roof)
                m.add(q,(dy*a,-dx*a,0),(dx,dy))
            start += .09*h
        count = 4 if style=="helm" else 8
        r = a*(.90 if style=="broach" else 1)/math.cos(math.pi/count)
        m.lathe([(r,start),(0,tip)],roof,n=count,smooth=False)
        if level==2:
            for i in range(count):
                ang = math.tau*(i+.5)/count
                m.tube([(r*math.cos(ang),r*math.sin(ang),start),(0,0,tip)],.038,roof,5)
    if symbol:
        sign(m,0,0,tip,height-tip,symbol)


def bell_wall(m, w, wall, level):
    for x,z in ((-w*.23,0),(w*.23,0),(0,w*.51)):
        q = Mesh(m.tag)
        inner = outline(w*.29,w*.43,"round")
        outer = outline(w*.29,w*.43,"round",-.083*w,foot=0)
        q.ring(outer,inner,-.20,.20,wall,out=True,open_=(0,))
        for i in range(1,len(inner)):
            j=(i+1)%len(inner)
            q.face([(u,.20,v) for u,v in (outer[j],outer[i],inner[i],inner[j])],wall)
        q.box(0,w*.29,-.06,.06,w*.26,w*.29,WOOD)
        r = w*.09
        q.lathe([(r,w*.09),(.73*r,w*.13),(.55*r,w*.23),(0,w*.28)],GOLD,(w*.145,0),12 if level else 6)
        q.lathe([(r*.2,w*.059),(r*.2,w*.11)],IRON,(w*.145,0),6)
        m.add(q,(x-w*.145,0,z))
    m.box(-w*.4,w*.4,-.23,.23,w*.49,w*.52,wall)
    sign(m,0,0,w*1.01,w*.21,"cross")


def minaret(m, r, h, country, wall, roof, level):
    square = country == "moroccan"
    egypt = country == "egyptian"
    n = 4 if square else 8 if egypt else (8,12,24)[level]
    a = r*math.sqrt(2) if square else r
    m.box(-r,r,-r,r,0,.32*h,wall)
    m.lathe([(r*1.414,h*.32),(a,h*.38)],wall,n=4,smooth=False)
    end = .74 if square or egypt else .79
    m.lathe([(a,h*.32),(a,h*end)],wall,n=n,smooth=n>8)
    for t in ((end,) if square else (.54,end)):
        m.lathe([(a,h*t-.62*r),(1.34*a,h*t-.17*r),(1.34*a,h*t)],STONE,n=n,smooth=False)
        if level:
            m.lathe([(1.32*a,h*t+.43*r),(1.32*a,h*t+.50*r)],STONE,n=n)
            for i in range(2*n):
                ang = i*math.pi/n
                m.lathe([(.042*r,h*t),(.042*r,h*t+.45*r)],STONE,(1.23*r*math.cos(ang),1.23*r*math.sin(ang)),4)
    if square or egypt:
        m.lathe([(.54*a,end*h),(.54*a,h*.88)],wall,n=n,smooth=False)
        bulb(m,(0,0),h*.88,r*.64,h*.075,roof,level,egypt)
    else:
        m.lathe([(.73*r,end*h),(.73*r,.838*h)],wall,n=n)
        m.lathe([(r,.838*h),(0,h*.955)],roof,n=n)
    sign(m,0,0,h*.955,h*.045,"crescent")
