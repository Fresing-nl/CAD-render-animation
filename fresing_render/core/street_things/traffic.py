"""Posted road information, signal heads and regional lighting."""
import math

from .fittings import BLUE, COUNTRIES, DARK, GOLD, RED, SIDES, WHITE, button, foot, hinges, letters, street

REGION = {"country": tuple(COUNTRIES)}
ARMS = dict(zip(COUNTRIES, ("short curved twin bracket swept swept pendant pole long wall wall pole curved pole outreach cobra straight").split()))


def sign(d, a):
    country, style = a["country"], a["style"]
    speed, parking = a.id == "speed", a.id == "parking"
    disc = speed and country != "US"
    w = a.w
    h = w if disc or parking else .76 if speed else .32 if a.id == "direction" else .25
    z = a.h-h/2
    for x in ([-w*.31, w*.31] if style == "twin" else [0]):
        foot(d, x, 0)
        d.stick("zinc", (x,0,0), (x,0,z+h*.38), .038)
        for dz in (-h*.29,h*.29):
            if not d.far:
                d.box("alu", (w*(.36 if style == "twin" else .68),.028,.034), (x,-.042,z+dz))
                d.box("zinc", (.104,.025,.038), (x,.041,z+dz))
                for s in SIDES:
                    d.bolt("steel", (x+s*.042,.054,z+dz), out="y")
    if disc:
        for i, (look,r) in enumerate([("alu",.325),(RED,.32),(GOLD if country=="SE" else WHITE,.26)]):
            button(d,look,0,-.055-i*.009,z,r,.01,d.n(64,32,12))
        letters(d, a["limit"], 0,-.084,z,.266,DARK)
    else:
        pale = speed or country in ("GB","IE","US") and a.id == "name"
        bg = WHITE if pale else GOLD if country in ("DE","NO","SE") and a.id == "direction" else BLUE
        ink = DARK if bg in (WHITE,GOLD) else WHITE
        for i,look in enumerate(("alu",bg,ink,bg)):
            k = (0,.008,.032,.048)[i]
            d.box(look,(w-k,.009,h-k),(0,-.06-.008*i,z),r=.003)
        if parking:
            letters(d,"P",0,-.09,z,.399)
        elif speed:
            letters(d,"SPEED",0,-.09,z+.237,.098,DARK)
            letters(d,"LIMIT",0,-.09,z+.113,.098,DARK)
            letters(d,a["limit"],0,-.09,z-.141,.27,DARK)
        elif a.id == "name":
            letters(d,"ZUNVIA" if country in ("US","GB","IE") else "VONZEL",0,-.09,z,.155,ink)
        else:
            letters(d,"VELNU",-.13,-.09,z,.161,ink)
            d.plate(ink,[(-.13,-.025),(.013,-.025),(.013,-.092),(.13,0),(.013,.092),(.013,.025),(-.13,.025)],
                    .002, (.4,-.091,z),frame="front")
    if style == "panel":
        d.box(WHITE,(min(w,.53),.035,.16),(0,-.052,z-h*.5-.126))
        letters(d,"08  18",0,-.072,z-h*.5-.126,.076,DARK)
    elif style == "band":
        for i in range(3):
            d.stick(WHITE if i%2 else RED,(0,0,.33+.17*i),(0,0,.5+.17*i),.041)


def signals(d,a):
    horizontal = a["style"] == "across" or a["country"] == "JP"
    height = .36 if horizontal else .96
    width = 1.01 if horizontal else .36
    z = a.h-height/2
    foot(d,w=.23)
    d.stick("paint",(0,0,0),(0,0,z+.11),.063)
    d.box(DARK,(width,.22,height),(0,-.15,z),r=.025)
    if a["style"] == "border":
        d.box(WHITE,(width+.1,.027,height+.1),(0,-.05,z))
    for j,c in enumerate(("red","amber","green")):
        x = (1-j)*.315 if horizontal else 0
        h = z if horizontal else z+(1-j)*.306
        lit = a["signal"] == c
        button(d,"rubber",x,-.255,h,.132,.026)
        button(d,"plastic"+(("#fe2116","#ffb108","#10de68") if lit else ("#4d1210","#422c0d","#0c3924"))[j],x,-.281,h,.103,.015,d.n(48,20,7))
        if not d.far:
            d.grid(DARK,[[(x+.119*math.cos(t*.1),y,h+.119*math.sin(t*.1)) for t in range(-3,36)]
                         for y in (-.267,-.448)],thick=.005)
            if d.close:
                for k in range(-8,9):
                    for l in range(-8,9):
                        if k*k+l*l < 80:
                            button(d, "glow" if lit else "milk", x+k*.011,-.296,h+l*.011,.003,.001,6)
            elif lit:
                for k in range(-3,4):
                    for l in range(-3,4):
                        if k*k+l*l < 13:
                            button(d, "glow", x+k*.026,-.296,h+l*.026,.005,.002,5)
    d.box(GOLD,(.164,.164,.25),(0,-.091,1.14))
    button(d,DARK,0,-.173,1.16,.045,.02)
    d.stand("paint",(.36,.26,.7),(.345,0,0))
    d.box("zinc",(.33,.016,.62),(.345,-.133,.35))
    hinges(d,.18,-.147,.35,.6)
    button(d,DARK,.46,-.145,.35,.016)
    d.tube("rubber",[(.17,0,.19),(.114,0,.157),(.05,0,.21)],.024,spline=2)


HEIGHT = {"town":5.3, "road":8., "old":3.92, "path":2.65}


def lamp(d,a):
    arm, kind = ARMS[a["country"]], a["style"]
    h = a.h
    lantern = kind in ("old","path")
    top = h-(.68 if lantern else .37)
    foot(d,w=.314)
    d.turned("paint",[(0,0),(.14,0),(.14,.075),(.113,.097),(.096,.72),(.081,.81),(.044,top), (0,top)])
    d.box("paint",(.087,.012,.422),(0,-.104,.411),r=.005)
    hinges(d,-.04,-.11,.411,.42,.005)
    d.bolt("steel",(.025,-.111,.46),out="-y")
    if lantern:
        n = 6 if kind == "old" else 10
        with d.at((0,0,top)):
            d.turned("paint",[(0,0),(.095,0),(.174,.081),(.168,.104),(0,.105)],n=n)
            d.stick("milk",(0,0,.1),(0,0,.49),.143,.211,n=n)
            for i in range(n):
                with d.at(rz=360*i/n):
                    d.stick("paint",(.147,0,.09),(.218,0,.496),.011)
            d.turned("paint",[(0,.49),(.26,.49),(.255,.516),(.035,.618),(.024,.68),(0,.68)],n=n)
            d.stick("rubber",(0,0,-.07),(.09,0,.092),.012)
        return
    length = {"long":1.8,"outreach":1.6,"swept":1.4,"cobra":1.6,"pole":.66,"short":.78}.get(arm,1.04)
    for s in (SIDES if arm=="twin" else [1]):
        curve = arm in ("curved","swept","cobra")
        pendant = arm=="pendant"
        z = h-(.05 if pendant else .22)
        pts = [(0,0,top-.31),(.26*s*length,0,z-.1),(.62*s*length,0,z),(s*length,0,z)]
        if not curve:
            pts = [(0,0,top-.085),(s*length,0,z)]
        d.tube("paint",pts,.038,spline=4 if curve else 0)
        if arm in ("bracket","wall","outreach"):
            d.stick("paint",(0,0,top-.57),(s*length*.72,0,z-.072),.022)
        x = s*length
        d.tube("rubber",[(0,-.044,top-.20),(s*.14,-.055,top-.27),(s*.26*length,0,z-.1) if curve else (s*length*.25,0,(top-.085)*.75+z*.25)],.01,spline=3)
        if pendant:
            d.stick("paint",(x,0,z),(x,0,z-.3),.02)
            d.turned("paint",[(0,z-.37),(.29,z-.37),(.28,z-.34),(.046,z-.26),(0,z-.26)],(x,0,0))
            d.ball("milk",.14,(x,0,z-.381),squash=.59)
        else:
            with d.at((x+s*.185,0,z)):
                d.soft("paint",(.63,.286,.145),r=.06)
                d.box("milk",(.398,.21,.045),(.073*s,0,-.073),r=.018)
                for j in SIDES:
                    d.bolt("steel",(.23*s,j*.089,.071))
                if d.close:
                    for j in range(9):
                        d.box("alu",(.012,.183,.026),((j*.023-.22)*s,0,.071))


def light_size(a):
    arm = ARMS[a["country"]]
    reach = {"long":1.8,"outreach":1.6,"swept":1.4,"cobra":1.6,"pole":.66,"short":.78}.get(arm,1.04)
    h = HEIGHT[a["style"]]
    return {**a,"size":(.55 if h<4 else 2*(reach+.5),.55,h)}


THINGS = (
    street("name",sign,(1.2,.19,2.6),"post twin panel",choices=REGION),
    street("speed",sign,(.65,.19,2.8),"post twin band",choices={**REGION,"limit":("30","50","80")}),
    street("parking",sign,(.6,.19,2.6),"post panel twin",choices=REGION),
    street("direction",sign,(1.25,.19,2.6),"post twin panel",choices=REGION),
    street("traffic_light",signals,(1.13,.9,3.15),"border plain across",choices={**REGION,"signal":("red","amber","green")}),
    street("lamp",lamp,(2.56,.55,5.3),"town road old path",choices=REGION,fits=light_size,
           tall=lambda a: a.h if a["style"] in ("path","old") else a.h-(.034 if a["country"]=="DK" else .145)),
)
