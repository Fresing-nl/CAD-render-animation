"""Recycling banks, carts put out for collection and open road skips."""
from .. import garden_things as G
from ..garden_things.mess import BINS
from .fittings import COUNTRIES, DARK, SIDES, WHITE, button, hinges, letters, street


def bank(d,a):
    style, waste = a["style"],a["waste"]
    sunken = a.id=="underground_bin"
    w,depth = (.77,.78) if sunken else (1.45,1.14)
    base = .054 if sunken else .079
    z = a.h-.24
    if sunken:
        d.stand("zinc",(1.5,1.5,base),r=.007)
        for i in SIDES:
            for j in SIDES:
                d.bolt("steel",(.662*i,.662*j,base),.014)
        d.turned("steel",[(.055,-.015),(.079,-.015),(.079,.015),(.055,.015)],
                 (0,0,z+.171),axis="y",closed=True)
        d.stand("steel",(.09,.053,.137),(0,0,z))
    else:
        for i in SIDES:
            d.stand("steel",(w-.09,.093,.092),(0,.414*i,0))
    y = -depth/2
    d.stand("paint",(w,depth,z-.36-base),(0,0,base),r=.022)
    if style=="round":
        d.soft("paint",(w,depth,.58),(0,0,z-.209),r=.22)
    elif style=="slope":
        d.plate("paint",[(y,z-.368),(-y,z-.368),(-y,z+.048),(y+.251,z+.048)],w,frame="side",bevel=.012)
    else:
        d.box("paint",(w,depth,.431),(0,0,z-.155))
        d.box("zinc",(w+.03,depth+.045,.036),(0,0,z+.069))
    d.box("paint",(w*.81,.027,z-.51),(0,y-.012,z*.5-.109))
    hinges(d,-w*.407,y-.025,z*.5-.109,z-.51)
    button(d,"chrome",w*.33,y-.028,.42,.019)
    if not sunken:
        for x in (-.193,.193):
            d.stick("zinc",(x,0,z+.033),(x,0,z+.214),.022)
        d.stick("zinc",(-.21,0,z+.214),(.21,0,z+.214),.023)
    with d.at((0,y+.101 if style=="slope" else y,z-.167),rx=-31 if style=="slope" else 0):
        d.box("paint",(w*.865,.08,.374),(0,.016,0))
        if waste=="glass":
            for s in SIDES:
                x = s*w*.207
                button(d,"rubber",x,-.024,0,.126,.023)
                button(d,"plastic#13181b",x,-.048,0,.09,.003)
                if d.close:
                    for i in range(12):
                        with d.at((x,-.053,0),ry=i*30):
                            d.box("rubber",(.018,.004,.046),(0,0,.091))
        elif waste=="paper":
            d.box("rubber",(w*.69,.019,.113),(0,-.033,0))
            d.box("alu",(w*.72,.124,.019),(0,-.064,.07),rx=11)
        else:
            d.box(DARK,(w*.73,.019,.304),(0,-.03,0))
            d.box("paint",(w*.7,.044,.23),(0,-.081,-.046),rx=24)
            d.stick("zinc",(-w*.283,-.142,.022),(w*.283,-.142,.022),.017)
            for s in SIDES:
                d.bolt("steel",(w*.332*s,-.057,-.122),.013,out="-y")
    d.box(WHITE,(.488,.006,.136),(0,y-.03,z-.556))
    letters(d,waste.upper(),0,y-.035,z-.556,.066,DARK)


def cart_type(a):
    if a["style"]!="local":
        return a["style"]
    return {"JP":"cage","PT":"communal","IT":"communal","ES":"communal","US":"cart"}.get(a["country"],"wheelie")


def cart_size(a):
    return {**a,"size":{"cage":(1.52,.83,1.19),"communal":(1.49,1.09,1.38),"cart":(.67,.87,1.15),
                       "wheelie":(.60,.84,1.08),"small":(.49,.69,1.08)}[cart_type(a)]}


def cart_country(a):
    code = "uk" if a["country"]=="GB" else a["country"].lower()
    return code if code in BINS else "nl"


def cart(d,a):
    kind = cart_type(a)
    if kind=="cage":
        d.stand("zinc",(1.49,.806,.065))
        for s in SIDES:
            for t in SIDES:
                d.stand("zinc",(.036,.036,1.15),(.72*s,.39*t,0))
            d.net("net",(-.72,.39*s,.045),(1.44,0,0),(0,0,1.09))
            d.net("net",(.72*s,-.39,.045),(0,.78,0),(0,0,1.09))
        d.box("zinc",(1.5,.82,.055),(0,0,1.144))
        d.box("paint",(.482,.04,.32),(0,-.39,.914))
        d.box("rubber",(.396,.02,.168),(0,-.41,.92))
        if not d.far:
            for i in range(11):
                d.soft("plastic#929ca2",(.39,.33,.31),((i%3-1)*.39,(i%2-.5)*.316,.206+i//5*.184),r=.118)
        return
    data = G.ask("wheelie_bin",kind={"communal":"four","small":"small"}.get(kind,"big"),
                 country=cart_country(a),waste=a["waste"])
    thing = G.things()["wheelie_bin"]
    thing.draw(d,G.base.Asked(thing,data))
    if kind=="cart":
        d.stick("zinc",(-.281,-.343,.497),(.281,-.343,.497),.016)
        for s in SIDES:
            d.stand("plastic",(.046,.088,.683),(s*.232,-.319,.268))
        d.box("plastic",(.552,.614,.065),(0,-.016,1.076),r=.016)


def skip(d,a):
    h,w,depth = a.h,a.w,1.75
    ramp = a["style"]=="drop"
    top = .74 if ramp else h
    x = w/2
    profile = [(-x+.61,.113),(x-.67,.113),(x,top),(x-.551,h),(-x,h)]
    if not ramp:
        profile.pop(3)
    for s in SIDES:
        y = depth/2*s
        d.plate("paint",profile,.012,(0,y,0),"front",bevel=.003)
        for p,q in zip(profile,profile[1:]+profile[:1]):
            d.stick_square("paint",(p[0],y,p[1]),(q[0],y,q[1]),.072)
        d.stand("paint",(w-1.28,.151,.117),(0,s*.61,0))
        for i in range(-2,3):
            d.stand("paint",(.064,.062,.76*h),(i*(w-1.6)/4,y+s*.031,.172))
        for t in SIDES:
            xx = t*(x-.714)
            d.box("paint",(.19,.035,.194),(xx,y+s*.018,h*.682))
            d.stick("steel",(xx,y,h*.682),(xx,y+s*.136,h*.682),.039)
            d.stick("steel",(xx,y+s*.125,h*.682),(xx,y+s*.151,h*.682),.066)
            if not d.far:
                for i in range(4):
                    d.box(WHITE if i%2 else "paint#c82b22",(.067,.008,.23),
                          (t*(x-.659-i*.065),y+s*.01,h-.208),ry=14)
    d.box("paint",(w-1.28,depth,.012),(-.03,0,.115))
    for p,q in ((profile[1],profile[2]),(profile[-1],profile[0])):
        d.grid("paint",[[(xx,yy,zz) for xx,zz in (p,q)] for yy in (-.875,.875)],thick=.009)
        xx,zz = p if p[1]>q[1] else q
        d.box("paint",(.079,depth,.072),(xx,0,zz))
    if ramp:
        d.stick("steel",(x-.66,-.943,.155),(x-.66,.943,.155),.046)
    if a["load"]=="rubble":
        d.heap("stone",w-.96,1.67,.43,(0,0,.415),rough=.3)
        d.box("soil",(w-1.24,1.71,.343),(0,0,.289))
        if not d.far:
            for i in range(18):
                d.box("brick",(.26,.119,.084),(a.rnd.uniform(-.72,.72),a.rnd.uniform(-.489,.489),.696),
                      rz=a.rnd.uniform(-77,77),ry=a.rnd.uniform(-31,31))


WASTE = {"waste":("glass","paper","clothes")}
THINGS = (
    street("recycling",bank,(1.5,1.47,1.81),"cap round slope","green blue yellow",1.24,choices=WASTE),
    street("underground_bin",bank,(1.5,1.5,1.34),"slope cap round","anthracite grey",.93,choices=WASTE),
    street("collection_bin",cart,(.6,.84,1.08),"local small communal cage cart",clearance=1.44,fits=cart_size,
           choices={"country":tuple(COUNTRIES),"waste":("rest","paper","green","plastic")},
           colours=lambda a:(BINS[cart_country(a)][a["waste"]][1],)),
    street("street_skip",skip,(3.5,2.06,1.5),"open drop mini","yellow orange blue",2.5,group="large",
           choices={"load":("rubble","empty")},fits=lambda a:{**a,"size":(2.7,2.06,1.01) if a["style"]=="mini" else (3.5,2.06,1.5)}),
)
