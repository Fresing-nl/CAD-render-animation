"""Equipment at the kerb. Controls and access doors face the clear strip."""
import math

from .fittings import BLUE, DARK, GOLD, RED, SIDES, WHITE, button, foot, hinges, letters, street


def keypad(d, y, z):
    if d.far:
        return
    d.box(DARK,(.194,.024,.153),(0,y,z))
    d.box("glass",(.174,.008,.115),(0,y-.016,z+.006))
    letters(d,"2 40",0,y-.014,z,.041,"plastic#abe4b4")
    button(d,"plastic#abe4b4",-.019,y-.014,z-.015,.003,.001)
    for j in range(3):
        for i in range(-1,2):
            d.box("alu" if i!=1 else "plastic#548456",(.029,.012,.021),(i*.038,y,z-.11-j*.03))
    d.box("rubber",(.113,.012,.013),(0,y,z-.223))


def meter(d,a):
    style = a["style"]
    short = a.id == "parking_meter"
    z = a.h-.26 if short else 1.31
    foot(d,w=.2 if short else .34)
    if short:
        d.stick("zinc",(0,0,0),(0,0,z),.038)
        d.box("paint",(.272,.174,.385),(0,0,z-.071),r=.032)
        if style == "dial":
            button(d,"paint",0,.088,z+.118,.142,.178,32)
            button(d,DARK,0,-.091,z+.118,.116,.012,32)
            for i in range(-6,7):
                t = i*.22
                d.box(WHITE,(.006,.002,.022),(.096*math.sin(t),-.105,z+.118+.096*math.cos(t)),ry=math.degrees(t))
            d.stick_square(RED,(0,-.109,z+.118),(.04,-.109,z+.179),.006)
            button(d,"glass",0,-.11,z+.118,.115,.004,32)
            d.box("rubber",(.085,.01,.012),(0,-.09,z-.042))
        else:
            d.box("paint",(.27,.18,.16),(0,0,z+.174),rx=6 if style=="tilt" else 0)
            keypad(d,-.092,z+.123)
        button(d,"steel",0,-.089,z-.18,.065,.016)
        button(d,"rubber",0,-.106,z-.18,.011)
        hinges(d,-.13,-.084,z-.095,.22,.006)
        return
    d.stand("paint",(.402,.312,1.64),r=.022)
    d.stand("steel",(.421,.33,.111))
    d.box(BLUE,(.41,.331,.24),(0,0,1.535))
    letters(d,"P",0,-.168,1.524,.18)
    d.box("alu",(.327,.015,.59),(0,-.16,1.102))
    keypad(d,-.17,z-.037)
    d.box(DARK,(.235,.036,.078),(0,-.176,.929))
    d.box("alu",(.243,.079,.014),(0,-.196,.884))
    hinges(d,-.191,-.16,.437,.6)
    d.box("paint",(.366,.016,.602),(0,-.161,.443))
    button(d,"chrome",.132,-.173,.467,.018)
    if style == "solar":
        d.box(DARK,(.446,.444,.045),(0,0,1.7),rx=9)
        for i in range(8):
            d.box("alu",(.004,.431,.004),(.05*i-.18,-.004,1.723),rx=9)
        d.stand("zinc",(.16,.15,.07),(0,0,1.64))
    elif style == "hood":
        d.box("paint",(.443,.414,.048),(0,-.025,1.67),rx=6)
    else:
        d.box("milk",(.412,.33,.042),(0,0,1.674))


def cabinet(d,a):
    w, dep, h = a.w,a.d,a.h
    y = -dep/2+.033
    d.stand("concrete",(w-.05,dep-.046,.117))
    d.stand("paint",(w-.037,dep-.078,h-.163),(0,0,.112))
    if a["style"] == "ridge":
        for s in SIDES:
            d.box("paint",(w,dep*.51,.029),(0,s*dep*.25,h-.052),rx=-s*17)
    else:
        d.box("paint",(w,dep,.045),(0,0,h-.024))
    count = {"single":1, "double":2,"ridge":3}[a["style"]]
    pitch = (w-.074)/count
    for i in range(count):
        x = (i-(count-1)*.5)*pitch
        d.box("paint",(pitch-.009,.024,h-.216),(x,y,h/2+.034))
        hinges(d,x-pitch*.5+.013,y-.009,h/2,h-.2,.009)
        if d.far:
            continue
        button(d,"steel",x+pitch*.5-.046,y-.012,.58,.019)
        d.box(DARK,(.005,.004,.015),(x+pitch*.5-.046,y-.023,.58))
        for j in range(6):
            d.box(DARK,(pitch*.65,.006,.009),(x,y-.012,.211+j*.023))
            d.box("paint",(pitch*.68,.017,.007),(x,y-.019,.22+j*.023),rx=16)
        if a.id == "electric_cabinet":
            d.plate(GOLD,[(-.064,-.041),(.064,-.041),(0,.065)],.003,(x,y-.014,.803),"front")
            d.plate(DARK,[(-.001,.031),(-.019,-.008),(0,-.008),(-.008,-.034),(.019,.007),(.003,.007),(.013,.031)],
                    .002,(x,y-.017,.803),"front")
        else:
            d.box(WHITE,(.13,.003,.055),(x,y-.014,.76))
            letters(d,"7F",x,y-.017,.76,.038,DARK)


def postbox(d,a):
    pillar = a["style"]=="pillar"
    if pillar:
        d.turned("paint",[(0,0),(.264,0),(.264,.12),(.219,.145),(.219,1.15),(.27,1.163),(.27,1.2),(.18,1.25),(0,1.255)])
        y = -.223
    else:
        y = -.218
        for x in (-.185,.185):
            foot(d,x,0,.12)
            d.stand("paint",(.061,.32,.5),(x,0,0))
        d.box("paint",(.51,.43,.78),(0,0,.776),r=.02)
        if a["style"]=="arch":
            button(d,"paint",0,.215,1.014,.253,.43,40)
        else:
            d.box("paint",(.536,.458,.087),(0,0,1.194),rx=5)
    d.box("paint",(.353,.066,.148),(0,y+.016,1.035))
    d.box("rubber",(.307,.013,.067),(0,y-.021,1.031))
    d.box("paint",(.353,.116,.024),(0,y-.044,1.103),rx=13)
    d.box("paint",(.302,.091,.408),(0,y+.021,.698))
    hinges(d,-.14,y-.023,.698,.408)
    button(d,"zinc",.111,y-.026,.67,.018)
    d.box(WHITE,(.182,.005,.129),(0,y-.028,.785))
    letters(d,"17 00",0,y-.032,.79,.036,DARK)


def hydrant(d,a):
    tall = a["style"] == "fluted"
    d.turned("paint",[(0,0),(.146,0),(.146,.041),(.093,.056),(.093,.427),(.121,.452),(.121,.475),
                      (.105,.483),(.105,.78),(.136,.791),(.136,.823),(.108,.873),(.039,.893),(0,.893)])
    d.stick("steel",(0,0,.88),(0,0,.949),.042,n=5)
    for i in range(10):
        with d.at(rz=36*i):
            d.bolt("steel",(.119,0,.042),.012)
            d.bolt("zinc",(.12,0,.827),.009)
            if tall:
                d.stick("paint",(.092,0,.071),(.092,0,.437),.009)
    for angle in ((-90,0,90) if a["style"]=="triple" else (-90,90)):
        with d.at(rz=angle):
            button(d,"paint",0,-.05,.633,.067,.135)
            button(d,"alu",0,-.18,.633,.083,.045)
            button(d,"paint",0,-.225,.633,.068,.018,12)
            button(d,"steel",0,-.24,.633,.027,.029,5)
            if not d.far:
                # Continuous retaining wire between the outlet and its cap.
                d.tube("steel", [(0,-.107-.134*i/24,.577-.178*math.sin(math.pi*i/24))
                                 for i in range(25)],.003)
                for y in (-.107,-.241):
                    d.stick("zinc",(0,y,.567),(0,y,.59),.007)


def charger(d,a):
    twin = a["style"]=="twin"
    foot(d,w=.31)
    d.stand("paint",(.325,.245,1.406),r=.039)
    d.box("milk",(.33,.249,.048),(0,0,1.424))
    d.box(DARK,(.29,.032,.537),(0,-.126,1.103),r=.012)
    keypad(d,-.148,1.254)
    if a["style"]=="visor":
        d.box("paint",(.39,.363,.042),(0,-.04,1.43))
    for side in (SIDES if twin else [1]):
        with d.at(rz=side*90):
            button(d,"rubber",0,-.154,1.24,.064,.05)
            d.stick("plastic#31363b",(0,-.19,1.24),(0,-.304,1.119),.035)
            d.stick("rubber",(0,-.295,1.136),(0,-.298,1.041),.022)
            d.tube("rubber",[(0,-.298,1.052),(.039,-.319,.77),(.05,-.319,.308),(.01,-.297,.14),
                             (-.079,-.235,.173),(-.083,-.22,.545),(-.08,-.216,.792),(-.08,-.16,.858)],.013,spline=4)
            button(d,"steel",-.08,-.16,.858,.022,.033)


THINGS = (
    street("parking_meter",meter,(.29,.23,1.47),"dial card tilt",clearance=.72),
    street("pay_post",meter,(.46,.51,1.7),"hood solar beacon",clearance=1.1),
    street("electric_cabinet",cabinet,(1.05,.36,1.22),"double ridge single","light_grey sage grey",1.1),
    street("phone_cabinet",cabinet,(.78,.32,1.04),"single double ridge","sage grey",.84),
    street("letter_box",postbox,(.55,.65,1.26),"arch pillar cap","red yellow navy",.87),
    street("hydrant",hydrant,(.55,.55,.95),"triple fluted double","red yellow dark_green",1.1),
    street("charge_post",charger,(.7,.45,1.45),"single twin visor","white teal navy",1.2),
)
