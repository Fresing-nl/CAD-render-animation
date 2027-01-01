"""Exterior details fitted to the pressed skins of Linde and Kade."""
import numpy as np
from . import kit,parts


def belt(m,v,d,sign,node,key,window):
    # Split the bright strip at both shut lines so no trim stays across an open door.
    a,b=window[0],window[-1]
    x0,z0=a
    x1,z1=b
    if key=="f":
        x1=-1.533 if d.pickup else -1.60
    else:
        x0=-1.623 if d.pickup else -1.698
        x1=-2.482 if d.pickup else -2.682
    path=[(x0+(x1-x0)*t,z0+(z1-z0)*t-.023) for t in np.linspace(0,1,13)]
    p,n=parts.side_line(m.skin,path,sign*2)
    m.parts.append(kit.tube("WAIST MOULDING","gloss" if d.pickup else "chrome",p+n*.005,.008,8,node))
    if v.close:
        top=kit.rounded(window,.044,5)
        p,n=parts.side_line(m.skin,parts.resample(top,74),sign*2)
        m.parts.append(kit.tube("GLASS RUN","gloss",p+n*.004,.005,7,node,closed=True))
        if not d.pickup:
            path=[(-.667,.971),(-1.178,1.304),(-1.307,1.346),(-1.427,1.369),(-1.662,1.387)] if key=="f" else [(-1.713,1.39),(-2.10,1.399),(-2.669,1.383)]
            p,n=parts.side_line(m.skin,parts.resample(path,24,False),sign*2)
            m.parts.append(kit.tube("CANTRAIL BRIGHTWORK","chrome",p+n*.005,.007,8,node))


def quarter(m,v,sign):
    if v.close:
        arc=[(-2.723,1.38),(-3.23,1.35),(-3.294,1.335),(-3.557,1.156),(-3.569,1.137),(-3.542,1.116),(-3.407,1.085),(-2.728,1.021)]
        p,n=parts.side_line(m.skin,parts.resample(arc,46,False),sign*2)
        m.parts.append(kit.tube("QUARTER SURROUND","chrome",p+n*.005,.008,8))
        p,n=parts.side_line(m.skin,[(x,.231-.006*(x+.48)) for x in np.linspace(-2.385,-.482,25)],sign*2)
        m.parts.append(kit.tube("ROCKER BLADE","rim",p+n*.006,.008,8))


def line(m,name,path,material,r,depth=0,look=1,node="body",count=24):
    points=parts.resample(path,count,False)
    p,n=(parts.front_line if look>0 else parts.back_line)(m.skin,points)
    m.parts.append(kit.tube(name,material,p+n*depth,r,8,node))


def face(m,v,d,grille,inlet):
    s=m.skin
    truck=d.pickup
    for name, outline in (("GRILLE",grille),("INTAKE",inlet)):
        upper=name=="GRILLE"
        shape=kit.rounded(outline,.028 if upper else .017)
        cut=kit.cutter(shape,kit.FRONT,.31,1.3)
        s.cut(name,cut,"dark",lift=-.038 if v.near else 0.,lip=False,gap=0)
        s.cut(name+" SURROUND",lambda off:cut(off+(.024 if truck else .014)),
              "gloss" if truck or not upper else "chrome",depth=.041,r=.002,gap=.001)
        if not v.near:continue
        z0,z1=min(z for y,z in outline),max(z for y,z in outline)
        if upper and not truck:
            # Thin waterfall vanes with a bright leading edge and a deep black core.
            for y in np.linspace(-.355,.355,25 if v.close else 15):
                low=max(z0+.004,z0+(abs(y)-.298)*1.69)
                path=[(y,low),(y,z1-.005)]
                line(m,"GRILLE FIN",path,"gloss",.011,-.012,count=6)
                if v.close:
                    line(m,"FIN EDGE",path,"rim",.0035,-.001,count=6)
        else:
            for z in np.arange(z0+.024,z1-.008,.054 if truck else .033):
                half=np.interp(z,[z0,z1],[abs(outline[0][0]),abs(outline[2][0])])-.018
                line(m,name+" VANE",[(-half,z),(half,z)],"gloss",.014 if truck else .008,-.014,count=16)
        if v.close:
            for y in np.arange(-.28,.281,.038):
                line(m,"INTAKE MESH",[(y,z0+.006),(y,z1-.006)],"black",.004,-.026,count=4)
    if truck:
        return
    for sign in (-1,1):
        yz=[(sign*y,z) for y,z in ((.497,.366),(.784,.389),(.817,.274),(.763,.227),(.634,.238))]
        cut=kit.cutter(kit.rounded(yz,.016),kit.FRONT,.38,1.24)
        s.cut("AIR CURTAIN",cut,"gloss",gap=.002,depth=.009)
        if v.near:
            for z in (.274,.305,.336):
                line(m,"CORNER VANE",[(sign*(.626-(z-.274)),z),(sign*.776,z+.012)],"black",.009,.008,count=9)
            line(m,"BUMPER WING",[(sign*.470,.373),(sign*.778,.394),(sign*.795,.383),(sign*.827,.274)],"rim",.009,.008)
    if v.close:
        line(m,"SPLITTER",[(-.775,.222),(-.52,.213),(0,.205),(.52,.213),(.775,.222)],"gloss",.018,.007,count=49)
        line(m,"LOWER STRIP",[(-.751,.228),(-.46,.221),(0,.218),(.46,.221),(.751,.228)],"rim",.005,.023,count=49)


def tail(m,v,d):
    if not v.near:return
    # Inner blades belong to the liftgate. The outer light clusters stay on the wings.
    for sign in (-1,1):
        for z,r,mat in ((.931,.021,"lens_red"),(.908,.009,"gloss")):
            line(m,"HATCH BLADE",[(sign*.458,z),(sign*.347,z+.004),(sign*.218,z+.014)],mat,r,.011,-1,"gate",14)
        line(m,"BUMPER REFLECTOR",[(sign*.557,.431),(sign*.813,.459)],"lens_red",.014,.007,-1,count=14)
    line(m,"HATCH FILLET",[(-.468,.881),(0,.894),(.468,.881)],"rim",.008,.009,-1,"gate")
    line(m,"VALANCE FINISHER",[(-.767,.303),(0,.266),(.767,.303)],"rim",.009,.009,-1,count=43)
    p,n=m.skin.on((-5.,0,.957),(1.,0.,0.))
    m.parts.extend(q.moved(node="gate") for q in parts.fr_badge(p,n,.068,v.close))
