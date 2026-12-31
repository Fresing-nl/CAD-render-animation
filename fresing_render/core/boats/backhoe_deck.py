"""0890e4 · House, survey desk, stores and services of the working pontoon."""
import math
import numpy as np

from . import fit as F, plain as P, ship_kit as K, steel_house as S


def _house(p, v, out, many, lamps):
    x = -.58*p.length
    w = min(4.5,p.beam*.28)
    h = 2.6 if p.length>=42 else 0
    if h:
        wall = S.Walls([(x-2.7,-w),(x+2.7,-w),(x+2.7,w),(x-2.7,w)],0,h,r=.26)
        wall.door(1,w,0)
        for i in (0,2):
            for d in (1,2.7,4.4):
                wall.window(i,d,1.56,.62,.75)
        out.extend(wall.parts())
        many.extend(wall.many)
        out.append(P.rbox("LANDING","upper",(6.3,2*w+.8,.14),(x,0,h-.065)))
        many += K.guard([(x+3.1,-w-.32,h),(x+3.1,w+.32,h),(x-3.1,w+.32,h),(x-3.1,-w-.32,h)])
        out.extend(K.stair((x+3.24,-w-.96,0),(x-.56,-w-.96,h),.82))
        out.append(P.rbox("STAIR LANDING","grating",(1.6,1.38,.13),(x-1.36,-w-.69,h-.06)))
        many += K.guard([(x-.56,-w-1.35,h),(x-2.1,-w-1.35,h),(x-2.1,-w-.32,h)])
    b = w*.74
    room = S.Walls([(x-2.2,-b),(x+2.2,-b),(x+2.2,b),(x-2.2,b)],h,h+2.58,r=.14,back=1.48)
    room.door(0,.91,h)
    n = 6 if b>3 else 4
    for i in (1,3):
        for d in np.linspace(.59,2*b-.59,n):
            room.window(i,d,h+1.49,(2*b-.42)/n-.115,1.33,.065)
    for i in (0,2):
        for d in ((2.24,3.54) if i==0 else (.86,2.2,3.54)):
            room.window(i,d,h+1.49,1.10,1.33,.065)
    out.extend(room.parts())
    many.extend(room.many)
    z = h+2.58
    out.extend([P.rbox("VISOR","upper",(5.06,2*b+.66,.17),(x,0,z+.065),.08),
                P.cyl("MAST","upper",(x-1,0,z),(x-1,0,z+4.5),.107,14,r2=.061)])
    if v.near:
        out.append(P.cyl("MAST STOOL","upper",(x-1,0,z),(x-1,0,z+.72),.34,r2=.14))
        for dz in (2.,3.45):
            out.append(P.cyl("YARD","upper",(x-1,-1.25,z+dz),(x-1,1.25,z+dz),.057))
            for s in (-1,1):
                out.extend(F.whip((x-1,s*1.12,z+dz),1.25))
        out.extend(F.dome((x+.86,0,z+.15),.3))
        out.extend(F.helm(x+1.44,0,h+.075,w=2*b-1.2,seats=(-.82,.82)))
        lamps.append(S.rooms_lit(out,(x,0,h+2.25)))
        for s in (-1,1):
            lamps.append(F.nav(out,"side"+str(s),"side_red" if s>0 else "side_green",(x+1,s*b,z+.28),board=True))
            for i in (-1,1):
                at = (x+i*2.35,s*(b+.16),z+.34)
                out.append(P.cyl("WORK BRACKET","steel",(at[0],at[1],z+.14),at,.04))
                lamps.append(F.flood(out,"house%d_%d"%(s,i),at,(i,s*.65,-.7)))
        lamps.append(F.nav(out,"mast","masthead",(x-1,0,z+4.62)))
        for i in range(2):
            out.extend(F.raft((x-1.6+1.85*i,w+.86,0),l=1.6,r=.37))
        out.extend(F.lifebuoy((x+2.28,b-.5,h+.53),(1,0,0),.34))
        out.extend(F.lifebuoy((x-2.28,b-.5,h+.53),(-1,0,0),.34))
        for s in (-1,1):
            out.extend(S.cabinet((x+2.77,s*1.32,.82),(.2,.62,.78)))
    else:
        out.append(P.rbox("WINDOW BAND","glass",(4.45,2*b+.04,1.22),(x,0,h+1.5)))
    if v.close:
        out.append(P.rbox("SURVEY","console",(.125,.82,.55),(x+1.48,0,h+1.47)))
        out.append(P.rbox("SURVEY GLASS","screen",(.01,.75,.44),(x+1.41,0,h+1.47)))
        out.append(P.rbox("GRADE","lit_green",(.01,.7,.018),(x+1.40,0,h+1.37)))
        out.append(P.rbox("TIP","lit_amber",(.012,.053,.054),(x+1.4,.15,h+1.41)))
        for i in range(3):
            y = .62+i*.19
            out.append(P.cyl("GAUGE","white",(x+1.4,y,h+1.22),(x+1.45,y,h+1.22),.067))
            for dz in (1.32,1.39):
                out.append(P.rbox("PIN LIGHT","lit_green",(.05,.04,.04),(x+1.42,y,h+dz)))


def _below(p,v,out):
    d = v.depth
    z = .15-d
    # Full depth webs stop short of the through wells.
    for f in (.25,.51,.65,.90):
        x = p.stern*f
        if all(not a-.1<x<b+.1 for a,b,_,_ in p.wells):
            out.append(P.rbox("BULKHEAD","lining",(.018,p.beam-.12,d-.08),(x,0,-d/2)))
    for y in (-2.4,-.92,.92,2.4):
        out.append(P.rbox("RING GIRDER","lining",(14*p.g,.06,.88),(-5*p.g,y,-.47)))
        out.append(P.rbox("GIRDER CAP","steel",(14*p.g,.35,.04),(-5*p.g,y,-.92)))
    for x in np.arange(p.stern+1,p.bow-1,2):
        if all(not a-.08<x<b+.08 for a,b,_,_ in p.wells):
            out.append(P.rbox("FLOOR FRAME","lining",(.06,p.beam-.1,.4),(x,0,.24-d)))
    for s in (-1,1):
        for x in (p.rail,p.rail+4.8*p.g):
            out.append(P.rbox("TRIM CELL","grating",(4.6*p.g,1.6,d-.68),(x,s*(p.beam/2-1),-d/2)))
        for i in range(2):
            out.append(P.rbox("DAY TANK","lining",(2.4,1.5,1.6),(-.39*p.length+3*i,s*(p.beam/2-1.2),z+1)))
        x = -.375*p.length
        y = s*1.5
        out.append(P.rbox("ENGINE BED","steel",(3.65,1.38,.25),(x,y,z+.13)))
        out.append(P.rbox("GENSET","grating",(2.32,1.3,1.46),(x-.64,y,z+1)))
        out.append(P.cyl("ALTERNATOR","steel",(x+.55,y,z+1),(x+1.76,y,z+1),.6))
        out.append(P.tube("EXHAUST","steel",[(x,y,z+1.6),(x,s*3,z+1.6),(x,s*3,.86)],.113))
        out.append(P.cyl("PUMP MOTOR","box",(x-3,s*.53,z+.52),(x-4.4,s*.53,z+.52),.28))
    out.append(P.rbox("OIL SKID","steel",(1.8,1,.41),(x-3.7,0,z+.21)))
    out.append(P.rbox("SWITCHBOARD","lining",(.45,2,1.8),(x+2.65,0,z+1)))
    out.append(P.tube("COOLING MAIN","bronze",[(x+2,-p.beam/2,z+.5),(x+2,0,z+.5),(x+2,p.beam/2,z+.5)],.06))


def draw(p,v,out,many,lamps):
    _house(p,v,out,many,lamps)
    w = p.beam/2
    g = p.g
    if v.close:
        _below(p,v,out)
    if p.beam>13:
        out.extend(F.container((p.stern+5,-w+1.92,0),6,mat="box_blue"))
        if v.near:
            parts,_,_ = F.crane((p.stern+5,w-2.38,0),1.18,mat="upper")
            for part in parts:
                part.node="body"
            out.extend(parts)
            # Hose terminals seated on the tapered upper face of the stores boom.
            for f in (.05,.95):
                a = math.radians(68)
                r = 1.18
                u = 2.35*f
                out.append(P.rbox("HOSE BLOCK","steel",(.135,.19,.15),
                                  (p.stern+5-r*(u*math.cos(a)-.132*math.sin(a)), w-2.38,
                                   .62+r*(1.05+u*math.sin(a)+.132*math.cos(a)))))
    for s in (-1,1):
        x = -.375*p.length
        y = s*1.5
        out.append(P.rbox("LIFT PANEL","laydeck",(4,1.8,.12),(x,y,.06)))
        out.append(P.rbox("VENT TRUNK","upper",(.9,.7,1.36),(x,3*s,.68),.07))
        out.append(P.tube("EXHAUST ELBOW","engine",[(x,s*3,1.32),(x,s*3,1.97),(x-.38,s*3,2.23)],.12,12))
        if v.near:
            out.extend(F.louvre((x+.46,3*s,.84),.5,.71))
            for xx in (x-1.7,x+1.7):
                for yy in (y-.64,y+.64):
                    out.append(P.rbox("PANEL DOG","steel",(.2,.08,.05),(xx,yy,.14)))
            for xx in np.linspace(p.stern+1.8,p.stern+9*g,4):
                out.extend(F.vent((xx,s*(w-.58),0),h=.71,r=.065))
            out.extend(F.ladder((p.stern-.1,s*1.66,p.water-.9),(p.stern-.1,s*1.66,.48)))
            out.extend(F.lifebuoy((p.stern-.09,s*2.8,.72),(-1,0,0),.36))
            many += K.guard([(p.stern+.16,s*2.15,0),(p.stern+.16,s*(w-1.12),0)])
            many += K.guard([(p.stern+1.22,s*(w-.16),0),(-26*g,s*(w-.16),0)])
            if s<0 or p.walking:
                many += K.guard([(-26*g,s*(w-.16),0),(p.front[0]-2*g,s*(w-.16),0)])
    if not v.near:
        return
    for x in (-13*g,-23.5*g):
        out.extend(F.winch((x,w-1.85,0),k=1.12))
    out.extend(F.hatch((-.29*p.length,-2.38,0),.9,1,"upper"))
    for x in np.linspace(p.stern+2,p.front[0]-2*g,10):
        out.extend(F.tyre((x,-w,p.water+.11),(0,-1,0),.59,.32))
        for t in (-1,1):
            out.append(P.tube("TYRE LASHING","rope",[(x+.26*t,-w-.18,p.water+.5),(x+.36*t,-w,0),(x+.36*t,-w+.14,.12)],.02))
    for s in (-1,1):
        y = s*3.35*p.k
        out.append(P.rbox("GUTTER","engine",(4.8*p.k,.22,.038),(-.32*p.k,y,.02)))
        for i in range(9):
            out.append(P.rbox("GRATE","steel",(.024,.27,.02),((1.62+.05*i)*p.k,y,.05)))
        if v.name:
            out.extend(F.letters(v.name[:15],.32,lambda a,b: ((-.18*p.length-a*s,s*(w+.025),.56*p.water+b),(0,s,0))))
