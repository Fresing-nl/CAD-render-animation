"""Bicycle parking, street bikes and kick scooters."""
from contextlib import nullcontext

from .. import garden_things as G
from .fittings import DARK, SIDES, foot, street


def stands(d,a):
    style = a["style"]
    if a.id=="cycle_stand":
        for s in SIDES:
            foot(d,s*.382,0,.126)
        if style=="hoop":
            d.tube("paint",[(-.382,0,0),(-.382,0,.574),(-.264,0,.764),(0,0,.833),
                            (.264,0,.764),(.382,0,.574),(.382,0,0)],.024,spline=4)
        else:
            d.tube("paint",[(-.382,0,0),(-.382,0,.736),(-.364,0,.803),(-.294,0,.831),
                            (.294,0,.831),(.364,0,.803),(.382,0,.736),(.382,0,0)],.024)
            if style=="bar":
                d.stick("paint",(-.382,0,.364),(.382,0,.364),.019)
        return
    for s in SIDES:
        d.stand("zinc",(1.97,.055,.05),(0,s*.199,0))
        for x in (-.94,.94):
            foot(d,x,s*.199,.103)
    for i in range(4):
        h = .60 if style=="high_low" and i%2 else .374
        for s in SIDES:
            x = (i-1.5)*.46+s*.045
            d.tube("zinc",[(x,-.199,.035),(x,-.18,.167),(x,.023,h-.02),(x,.146,h),
                           (x,.199,h-.085),(x,.199,.038)],.013,spline=2)
            d.bolt("steel",(x,-.173,.05),.007)
    if style=="rail":
        for s in SIDES:
            d.stand("paint",(.043,.043,.791),(s*.922,.199,.025))
        d.stick("paint",(-.976,.199,.812),(.976,.199,.812),.022)


def bicycle(d,a):
    # Reuse 1015c's wheel, frame and ground-contact solver including its steer angle.
    bike = G.things()["bike"]
    data = G.ask("bike",kind=a["style"],pose=a["pose"],number=a.form)
    bike.draw(d,G.base.Asked(bike,data))


def cycle_size(a):
    data = G.ask("bike",kind=a["style"],pose=a["pose"])
    w,dep,_ = data["size"]
    return {**a,"size":(w+.1,dep+.2,G.info(data).height)}


def scooter(d,a):
    lie = a["pose"]=="lie"
    style = a["style"]
    with d.laid(84,(0,.54,0)) if lie else nullcontext():
        for s in SIDES:
            d.wheel(.112,(s*.458,0,.112),w=.062,hub="paint")
            for j in SIDES:
                d.stick_square("paint",(s*.31,.044*j,.126),(s*.458,.044*j,.112),.031)
                d.bolt("zinc",(s*.458,.061*j,.112),.012,out="y" if j>0 else "-y")
        d.box("paint",(.709,.16,.069),(0,0,.121),r=.012)
        d.box("rubber",(.633,.148,.014),(0,0,.159))
        if not lie:
            d.stick("steel",(-.21,-.064,.112),(-.269,-.136,.008),.009)
        d.stick("paint",(.458,0,.112),(.292,0,1.128),.029)
        d.stick("steel",(.421,0,.32),(.413,0,.376),.039)
        d.stick("paint",(.294,-.26,1.123),(.294,.26,1.123),.015)
        for s in SIDES:
            d.stick("rubber",(.294,.147*s,1.123),(.294,.264*s,1.123),.022)
            d.stick("zinc",(.294,.142*s,1.12),(.253,.212*s,1.073),.008)
        d.tube("rubber",[(.25,-.211,1.072),(.22,-.085,.942),(.34,0,.814),(.415,0,.369)],.005,spline=3)
        if style=="electric":
            d.box(DARK,(.132,.065,.037),(.272,0,1.141),ry=12)
            d.box("glass",(.071,.058,.006),(.252,0,1.164),ry=12)
            d.stick("milk",(.334,0,1.106),(.35,0,1.106),.023)
        elif style=="seat":
            d.stick("steel",(-.241,0,.154),(-.264,0,.711),.022)
            d.soft("leather#272523",(.233,.165,.074),(-.256,0,.734),r=.034)
        if not d.far:
            d.tube("plastic",[(-.576,0,.127),(-.537,0,.209),(-.456,0,.246),(-.34,0,.175)],.042,flat=.21,spline=3)
            for i in range(14):
                d.box(DARK,(.009,.105,.004),((i-6)*.037,0,.168))


POSE = {"pose":("stand","lie")}
THINGS = (
    street("cycle_stand",stands,(.9,.14,.855),"bar hoop plain",clearance=1.86),
    street("cycle_rack",stands,(2,.52,.84),"rail high_low hoops",clearance=1.82,
           tall=lambda a:{"rail":.84,"high_low":.622,"hoops":.399}[a["style"]]),
    street("bicycle",bicycle,(1.95,.82,1.11),"town electric sport old cargo",choices=POSE,fits=cycle_size,forms=3,clearance=.8),
    street("street_scooter",scooter,(1.17,.54,1.17),"electric seat kick",choices=POSE,clearance=.62,
           fits=lambda a:{**a,"size":(1.2,1.35,.54) if a["pose"]=="lie" else (1.17,.54,1.17)}),
)
