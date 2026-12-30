"""Portable road works equipment."""


from ..garden_things.base import disc, oblong
from .fittings import DARK, GOLD, RED, SIDES, WHITE, button, hinges, street


def barrier(d,a):
    style = a["style"]
    for s in SIDES:
        x = .83*s
        d.stand("rubber",(.18,.50,.078),(x,0,0),r=.012)
        for t in (SIDES if style=="fold" else [0]):
            d.stick_square("paint",(x,.183*t,.068),(x,0,.98),(.062,.065))
        d.bolt("steel",(x,-.039,.944),.014,out="-y")
    for z in ([.842,.32] if style!="mesh" else [.842,.146]):
        d.box(WHITE,(1.98,.049,.189),(0,-.063,z))
        for i in range(-4,5):
            d.plate(RED,[(-.07,-.091),(.033,-.091),(.07,.091),(-.033,.091)],.002,(i*.216,-.089,z),"front")
        for s in SIDES:
            d.bolt("steel",(s*.83,-.091,z),out="-y")
    if style=="mesh":
        d.net("net#df651f",(-.83,0,.23),(1.66,0,0),(0,0,.53))
    elif style=="picket":
        for i in range(-5,6):
            d.box("plastic",(.065,.033,.433),(i*.14,0,.576))


def cone(d,a):
    h = a.h
    r = h*.20
    d.stand("rubber",(r*2.7,r*2.7,.044),r=.016)
    d.turned("plastic",[(r*1.1,.041),(r*1.1,.061),(r,.073),(.041,h-.012),(.036,h),(.026,h),(.024,h-.097)])
    for i in ([.33,.68] if a["style"]!="short" else [.48]):
        def radius(z):
            return r+(.041-r)*(z-.073)/(h-.085)+.002
        lo,hi = h*(i-.076),h*(i+.076)
        d.turned(WHITE,[(radius(lo),lo),(radius(hi),hi)],n=d.n(48,20,7))
    if d.close:
        for i in SIDES:
            for j in SIDES:
                d.bolt("rubber",(i*r,j*r,.045),.011)


def beacon(d,a):
    d.stand("rubber",(.212,.182,.046))
    d.stand("plastic",(.16,.131,.207),(0,0,.03),r=.012)
    d.box(DARK,(.161,.134,.016),(0,0,.179))
    if a["style"]=="dome":
        d.turned("plastic#ff7209",[(.092,.228),(.096,.242),(.083,.381),(.057,.402),(0,.414)])
    else:
        button(d,DARK,0,.052,.319,.11,.104)
        for s in (SIDES if a["style"]=="double" else [-1]):
            with d.at(rz=0 if s==-1 else 180):
                button(d,"plastic#fe880c",0,-.052,.319,.098,.025,32)
                if not d.far:
                    for i in range(1,7):
                        r = .014*i
                        d.turned("plastic#ffad18",[(r,-.077),(r+.002,-.081),(r+.004,-.077)],(0,0,.319),axis="y")
    for s in SIDES:
        d.bolt("steel",(s*.052,-.066,.104),out="-y")


def road_plate(d,a):
    holes = [disc(.028,x,y,n=d.n(24,8)) for x in (-1.09,1.09) for y in (-.48,.48)]
    d.plate("steel",oblong(2.4,1.2),.02,(0,0,.01),holes=holes,bevel=.002)
    if a["style"]=="grip":
        for i in range(-12,13):
            d.box("rubber",(.024,1.12,.004),(i*.084,0,.022),r=.001 if d.close else 0)
    if a["style"]=="ramp":
        for s in SIDES:
            d.plate("rubber",[(0,0),(.09*s,0),(0,.021)],2.4,(0,.6*s,0),"side")
    if d.close:
        for s in SIDES:
            for j in range(21):
                d.box(GOLD,(.061,.032,.001),((j-10)*.11,.57*s,.0206),rz=12)


def bag(d,a):
    width,depth,h = a.w,a.d,a.h
    d.soft("cloth",(.82*width,depth,h-.02),(-width*.075,0,h*.5),r=h*.31,puff=.01)
    d.tube("cloth",[(x*width,y*depth,h*.47) for x,y in ((-.45,-.35),(-.42,-.49),(.24,-.49),(.32,-.34),
             (.32,.34),(.24,.49),(-.42,.49),(-.47,.36))],.005,closed=True)
    mid = h*.54
    d.turned("cloth",[(.063,.21*width),(.081,.29*width),(.024,.394*width),(.062,.486*width),(.051,.49*width),(.02,.4*width)],
             (0,0,mid),axis="x",n=d.n(23,11,5))
    d.stick("canvas#6a5036",(.378*width,0,mid),(.41*width,0,mid),.031)
    if not d.far:
        d.tube("canvas#6a5036",[(width*.4,-.023,mid),(width*.39,-.06,mid-.011),(width*.46,-.08,.005),
                                (width*.52,-.122,.004)],.003,spline=2)
        for i in range(-2,3):
            d.tube("cloth",[(.25*width,.026*i,mid+.055),(.32*width,.019*i,mid+.062),(.385*width,.006*i,mid+.022)],.004)


def hut(d,a):
    for x in (-1.49,1.49):
        for y in (-.994,.994):
            d.stand("concrete",(.2,.2,.125),(x,y,0))
            d.stand("paint",(.107,.105,2.38),(x,y,.11))
    for z in (.17,2.469):
        d.box("paint",(3.17,2.17,.142),(0,0,z))
    for s in SIDES:
        d.box("paint#d5d9d4",(.061,2.04,2.19),(s*1.471,0,1.32))
        if not d.far:
            for j in range(17):
                d.box("paint#c0c6c3",(.024,.042,2.18),(s*1.508,(j-8)*.111,1.32))
    d.box("paint#d5d9d4",(2.94,.054,2.17),(0,.99,1.32))
    # Front wall around the light and entrance.
    d.box(WHITE,(1.85,.064,.827),(-.525,-.992,.64))
    d.box(WHITE,(1.85,.064,.657),(-.525,-.992,2.079))
    for x in (-1.29,.24):
        d.box(WHITE,(.325,.064,.715),(x,-.992,1.406))
    d.box("glass",(1.185,.018,.7),(-.525,-.983,1.404))
    for s in SIDES:
        d.box("zinc",(.048,.098,.742),(-.525+s*.60,-.992,1.408))
        d.box("zinc",(1.223,.092,.047),(-.525,-.992,1.406+s*.349))
    if a["style"]=="shutter":
        for j in range(18):
            d.box("alu",(1.17,.042,.039),(-.525,-1.056,1.077+j*.039))
    else:
        d.box("zinc",(.041,.085,.697),(-.52,-.992,1.41))
    if a["style"]=="awning":
        d.box("paint",(1.586,.61,.038),(-.512,-1.272,1.931),rx=10)
        for x in (-1.18,.16):
            d.stick("steel",(x,-1.019,1.46),(x,-1.548,1.89),.018)
    d.box(WHITE,(1.053,.066,2.174),(.92,-.993,1.32))
    d.box("paint",(.917,.04,2.031),(.93,-1.039,1.248))
    hinges(d,1.382,-1.056,1.246,2,.017)
    d.stick("chrome",(.55,-1.09,1.207),(.723,-1.09,1.207),.013)
    button(d,"steel",.55,-1.042,1.207,.024,.056)
    d.stand("zinc",(.98,.33,.111),(.914,-1.21,0))


THINGS = (
    street("barrier",barrier,(2,.5,.98),"picket fold mesh","orange red"),
    street("cone",cone,(.405,.405,.75),"tall short motorway","orange",group="small",
           fits=lambda a:{**a,"size":{"short":(.27,.27,.5),"tall":(.405,.405,.75),"motorway":(.54,.54,1.)}[a["style"]]}),
    street("work_lamp",beacon,(.22,.19,.43),"double dome single","yellow orange",group="small"),
    street("road_plate",road_plate,(2.4,1.39,.024),"grip ramp plain",group="small"),
    street("sandbag",bag,(.6,.36,.15),"long broad plump","beige sand sage",group="small",
           fits=lambda a:{**a,"size":{"long":(.6,.36,.15),"broad":(.55,.41,.162),"plump":(.49,.31,.215)}[a["style"]]}),
    street("site_hut",hut,(3.2,3.17,2.54),"awning shutter plain","blue red sage",1.17,group="large",
           door=lambda a:(.93,-1.058,.917)),
)
