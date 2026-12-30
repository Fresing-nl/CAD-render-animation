"""Street edge protection and ironwork. The drain frame sits on the road surface."""
import math

from ..garden_things.base import disc, oblong
from .fittings import COUNTRIES, DARK, SIDES, WHITE, foot, street


def bollard(d,a):
    style = a["style"]
    foot(d,w=.196)
    if style in ("oak","square","hinged"):
        wood = style == "oak"
        d.stand("wood#907455" if wood else "paint",(.137,.137,.88),r=.007)
        d.box("zinc",(.146,.146,.026),(0,0,.891))
        if style == "hinged":
            for s in SIDES:
                d.stand("steel",(.018,.15,.167),(.077*s,0,0))
            d.stick("zinc",(-.096,0,.115),(.096,0,.115),.027)
        d.box(WHITE,(.14,.14,.06),(0,0,.71))
        if wood:
            d.box("paint#ce3126",(.09,.009,.045),(0,-.071,.71))
        return
    r = .105 if style == "stone" else .069
    prof = [(0,0),(r+.018,0),(r+.018,.057),(r,.074)]
    if style in ("cast","ball"):
        prof.extend([(.091,.165),(.089,.243),(.099,.256),(.068,.281),(.056,.673),(.081,.69),(.081,.711),(.059,.72)])
    elif style == "flex":
        for i in range(5):
            prof.extend([(.07,.105+i*.037),(.08,.121+i*.037)])
    prof.extend([(r,.784),(r+.006,.802)])
    if style=="ball":
        d.ball("paint",.091,(0,0,.814))
    else:
        prof.extend([(r,.883),(r-.018,.90)])
    prof.append((0,prof[-1][1]))
    d.turned("stone" if style=="stone" else "paint",prof)
    if style != "stone":
        for z in ([.50,.64,.76] if style=="flex" else [.755]):
            d.stick(WHITE,(0,0,z-.03),(0,0,z+.03),r+.004,n=d.n(48,20,7))
    if style == "socket":
        d.turned("zinc",[(.102,.015),(.102,.115),(.07,.121),(.07,.015)],closed=True)
        d.bolt("steel",(0,-.102,.087),.018,out="-y")


def rail(d,a):
    for x in (-1.38,0,1.38):
        foot(d,x,.069,.17)
        d.stand("zinc",(.102,.078,.742),(x,.069,0))
        for z in (.47,.716):
            d.box("zinc",(.077,.116,.051),(x,-.018,z))
            d.bolt("steel",(x,-.122,z),.016,out="-y")
    if a["style"]=="crash":
        profile = [(0,.421),(-.035,.436),(-.047,.481),(.012,.566),(.012,.608),(-.047,.697),(-.038,.751),(0,.766)]
        for s in SIDES:
            d.grid("zinc",[[(x,y-.074+.004*s,z) for y,z in profile] for x in (s*1.5,-s*.067)],thick=.004)
        for z in (.48,.70):
            d.bolt("steel",(.04,-.129,z),.014,out="-y")
    else:
        for z in (.224,.736):
            d.stick("paint",(-1.5,-.05,z),(1.5,-.05,z),.037)
        if a["style"]=="pickets":
            for i in range(23):
                d.stand("paint",(.019,.019,.505),((i-11)*.119,-.05,.226))


def ring(d,r,z,bar,n):
    pts = [(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for i in range(n)]
    d.tube("paint",pts,bar,closed=True,n=d.n(10,6,3))


def tree(d,a):
    grate = a.id=="tree_grate"
    square = a["style"]=="square"
    n = 4 if square else 6 if a["style"]=="hex" else d.n(48,24,8)
    radius = .60 if grate else .43
    if square:
        radius *= 2**.5
    with d.at(rz=45 if square else 0):
        if grate:
            d.turned("paint",[(radius-.044,0),(radius,0),(radius,.029),(radius-.044,.029)],n=n,closed=True)
            d.turned("paint",[(.225,0),(.253,0),(.253,.029),(.225,.029)],closed=True)
            for r in (.335,.476):
                ring(d,r,.016,.011,d.n(48,24,8))
            count = d.n(80,48,12)
            for j in range(count):
                t = 2*math.pi*j/count
                reach = radius*math.cos(math.pi/n)/math.cos(t%(2*math.pi/n)-math.pi/n)
                with d.at(rz=360*j/count):
                    d.box("paint",(reach-.26,.021,.022),((reach+.23)/2,0,.016))
                    if j%4==0:
                        d.bolt("steel",(reach-.022,0,.029))
            return
        for z in (.108,.79,1.557):
            ring(d,radius,z,.021,n)
        count = n if n<=6 else 12
        for i in range(count):
            with d.at(rz=360*i/count):
                if i%max(1,count//4)==0:
                    foot(d,radius,0,.091)
                d.stick("paint",(radius,0,.009),(radius,0,1.59),.014)
                d.ball("paint",.019,(radius,0,1.589))
                if n<=6:
                    for part in (.25,.5,.75):
                        x = radius*(1-part+part*math.cos(2*math.pi/n))
                        y = radius*part*math.sin(2*math.pi/n)
                        d.stick("paint",(x,y,.11),(x,y,1.55),.009)


def iron(d,a):
    w,dep = a.w,a.d
    style = a["style"]
    if a.id=="manhole":
        if style=="square":
            d.plate("paint",oblong(w,w),.018,(0,0,.009),holes=[disc(.298,n=32)])
        else:
            d.turned("paint",[(.296,0),(.325,0),(.325,.02),(.296,.02)],closed=True)
        d.stick(DARK,(0,0,.002),(0,0,.018),.292,n=d.n(64,32,12))
        if style=="rings":
            for r in (.09,.13,.17,.21,.25):
                ring(d,r,.019,.005,d.n(56,24,8))
        elif not d.far:
            for i in range(-5,6):
                for j in range(-5,6):
                    if i*i+j*j<=30:
                        d.box("steel",(.035,.008,.005),(i*.048,j*.048,.02),ry=0,rz=45 if (i+j)%2 else -45,r=.001 if d.close else 0)
        for s in SIDES:
            d.box("rubber",(.026,.052,.006),(s*.261,0,.021))
        return
    d.stand("rubber",(w-.03,dep-.03,.004))
    for s in SIDES:
        d.stand("paint",(w,.027,.024),(0,s*(dep-.027)/2,0))
        d.stand("paint",(.027,dep-.054,.024),(s*(w-.027)/2,0,0))
        d.bolt("steel",(s*(w/2-.014),.066,.024))
        if a.id=="gully":
            d.stick("steel",(s*.13-.033,dep/2-.026,.023),(s*.13+.033,dep/2-.026,.023),.012)
    with d.at(rz=90 if style=="cross" else 0):
        if style=="cross":
            w,dep = dep,w
        count = round((w-.054)/.044)
        for i in range(count):
            d.box("paint",(.024,dep-.043,.018),((i-(count-1)/2)*(w-.054)/count,0,.015))
        if style=="grid":
            for i in range(5):
                d.box("paint",(w-.045,.017,.018),(0,(i-2)*(dep-.07)/5,.014))


def kerb(d,a):
    country = a["country"]
    look = {"BE":"stone#75808a","PT":"stone#beaf8e","NL":"concrete","GB":"concrete","PL":"concrete",
            "US":"concrete","AU":"concrete","JP":"concrete","default":"concrete"}.get(country,"stone")
    low = {"flush":.011,"lip":.038,"ramp":.024}[a["style"]]
    for i in range(4):
        left = .15 if i==0 else low
        right = .15 if i==3 else low
        profile = [(-.298,0),(.298,0),(.298,right),(-.298,left)]
        d.plate(look,profile,.15,(i*.6-.9,0,0),"front",bevel=.004)
        if country in ("AU","US"):
            d.grid(look,[[(x,-.074-.09*t,h*(1-.83*t*t)) for t in (0,.25,.5,.75,1)]
                         for x,h in ((i*.6-1.198,left),(i*.6-.602,right))],thick=.003)
        if country=="JP":
            d.box(look,(.598,.115,.012),(i*.6-.9,-.13,.006))


THINGS = (
    street("bollard",bollard,(.25,.25,.9),"cast ball square oak hinged socket flex stone","anthracite red white"),
    street("guard_rail",rail,(3,.34,.77),"crash tubes pickets"),
    street("guard",tree,(1.08,1.08,1.61),"round square hex"),
    street("tree_grate",tree,(1.21,1.21,.03),"square round hex"),
    street("drain",iron,(.5,.3,.025),"bars cross grid",group="small"),
    street("gully",iron,(.5,.5,.035),"grid bars cross",group="small"),
    street("manhole",iron,(.65,.65,.025),"diamond rings square"),
    street("lowered_kerb",kerb,(2.4,.375,.15),"ramp lip flush",clearance=1.2,choices={"country":tuple(COUNTRIES)},group="small"),
)
