"""Kade · crew pickup. Separate front body and bed mounted to common frame rails."""
from .. import car_skin as skin, kit, parts
from ..car_frame import Dimensions, design
from ..spec import Size

D = Dimensions(Size(-4.485, .865, 1.910, 1.886), 3.27, (1.62,1.62), .394,.262,.476, True)
CAB = [(-2.690,1.778,1.231,.938,.809),(-2.661,1.858,1.230,.950,.812),
       (-2.463,1.875,1.222,.951,.810),(-1.85,1.890,1.207,.950,.817),
       (-1.24,1.875,1.194,.953,.814),(-1.02,1.797,1.182,.953,.819),
       (-.548,1.359,1.166,.958,.847),(-.406,1.243,1.157,.960,.855),
       (-.283,1.224,1.147,.961,.857),(.186,1.198,1.123,.962,.851),
       (.644,1.145,1.071,.960,.837),(.824,1.106,1.042,.939,.829),(.869,1.053,.998,.907,.811)]
BOX = [(-4.394,1.410,1.345,.916,.833),(-4.352,1.410,1.345,.956,.851),
       (-4.037,1.410,1.345,.956,.860),(-3.270,1.410,1.345,.957,.860),
       (-2.818,1.410,1.345,.954,.860),(-2.724,1.410,1.345,.921,.847)]
OPENINGS = [
    ([(-.548,.481),(-.548,1.270),(-1.146,1.792),(-1.61,1.804),(-1.559,.481)],
     [(-.712,1.264),(-1.159,1.744),(-1.532,1.757),(-1.487,1.262)],-.556,(-1.404,1.093)),
    ([(-1.555,.481),(-1.602,1.811),(-2.486,1.817),(-2.549,1.201),(-2.549,.481)],
     [(-1.657,1.27),(-1.692,1.755),(-2.401,1.746),(-2.406,1.287)],-1.566,(-2.357,1.102))]


def bed(m,v):
    s = skin.loft(v,D,BOX)
    box = kit.Model([], skin=s)
    skin.arches(box,v,D,(-D.wheelbase,))
    s.cut("OPEN BED",kit.cutter(kit.rect(-4.313,-.786,-2.760,.786,.024),kit.TOP,1.33,1.6),"",keep=False)
    skin.lamps(box,v,-1,[(.712,.845),(.892,.846),(.894,1.311),(.711,1.292)],(.812,1.108))
    # Vertical blades are mounted to the box, independent of the gate.
    for sign in (-1,1):
        yz = [(sign*.816,z) for z in (.892,1.040,1.223,1.263)]
        box.parts.append(parts.light_bar(s,"VERTICAL BLADE",yz,.026,.023,"lens_red",-1))
    s.cut("TAILGATE",kit.cutter(kit.rect(-.698,.862,.698,1.55,.028),kit.FRONT,-4.55,-4.290),"body",node="gate",depth=.029)
    s.rest("BOX SKIN","body")
    m.doors["gate"] = kit.Door((-4.393,0,.877),"y",90.)
    m.parts.extend(s.parts+box.parts)
    m.lamps.extend(box.lamps)
    m.boxes.append(((1.65,1.88,.97),(-3.553,0,.884)))
    out = m.parts
    out.append(kit.rbox("LOAD FLOOR","black",(1.546,1.603,.044),(-3.535,0,.854),.009))
    out.append(kit.rbox("HEADBOARD","black",(.044,1.604,.525),(-2.757,0,1.125),.012))
    out.append(kit.rbox("GATE LINER","black",(.044,1.375,.466),(-4.338,0,1.161),.012,node="gate"))
    out.append(kit.rbox("TAILGATE RELEASE","black",(.041,.372,.099),(-4.393,0,1.269),.016,node="gate"))
    out.append(kit.rbox("STEP BUMPER","black",(.250,1.856,.185),(-4.36,0,.656),.051,3))
    out.extend(parts.number_plate((-4.486,0,.653),(-1,0,0)))
    for sign in (-1,1):
        out.append(kit.rbox("BED WALL","black",(1.54,.038,.49),(-3.538,sign*.803,1.125),.009))
        out.append(kit.rbox("BED CAP","black",(1.592,.120,.036),(-3.553,sign*.837,1.40),.016))
        out.append(kit.rbox("TUB","black",(.852,.19,.124),(-3.27,sign*.707,.925),.060,4))
        if v.near:
            for x in (-2.88,-4.17):
                out.append(kit.tube("LASHING EYE","steel",[(x-.042,sign*.785,.982),(x-.03,sign*.739,.967),
                                                          (x+.03,sign*.739,.967),(x+.042,sign*.785,.982)],.008))
            for z in (.959,1.064,1.169,1.274):
                out.append(kit.rbox("LINER RIB","dark",(1.480,.022,.037),(-3.528,sign*.784,z),.01))
    if v.near:
        for i in range(-8,9):
            out.append(kit.rbox("BED RIB","chassis",(1.514,.039,.014),(-3.53,i*.073,.882),.006))
            out.append(kit.rbox("GATE RIB","chassis",(.014,.039,.4),(-4.314,i*.073,1.147),.006,node="gate"))


def make(v):
    s = skin.loft(v,D,CAB)
    m = kit.Model([], skin=s)
    skin.arches(m,v,D,(0.,))
    skin.glass(s,"WINDSCREEN",kit.rounded([(-.418,0),(-.523,.806),(-1.079,.686),(-1.148,0),(-1.079,-.686),(-.523,-.806)],.091),kit.TOP,(1.18,2))
    skin.glass(s,"BACK WINDOW",kit.rect(-.706,1.308,.706,1.765,.075),kit.FRONT,(-2.86,-2.38))
    skin.doors(m,v,D,OPENINGS)
    skin.lamps(m,v,1,[(.473,.827),(.788,.827),(.852,1.005),(.465,1.033)],(.639,.936))
    skin.nose(m,v,D,[(-.405,.649),(.405,.649),(.448,1.026),(-.448,1.026)],
              [(-.394,.434),(.394,.434),(.458,.535),(-.458,.535)],
              [(-.397,-.776),(.59,-.701),(.810,-.350),(.810,.350),(.59,.701),(-.397,.776)],(-.293,0,1.160))
    s.cut("FRONT BUMPER",kit.cutter(kit.rect(.35,0,1.2,.614),kit.SIDE,-1.2,1.2),"black")
    s.rest("CAB SKIN","body")
    m.parts += s.parts
    bed(m,v)
    for sign in (-1,1):
        m.parts.append(kit.rbox("RUNNING BOARD","black",(2.088,.18,.071),(-1.599,sign*.938,.353),.033,3))
        for x in (-.81,-2.30):
            m.parts.append(kit.rbox("STEP BRACKET","chassis",(.084,.476,.066),(x,sign*.702,.316),.012))
    skin.fittings(m,v,D)
    return m


DESIGN = design("pickup_crew", "Kade · Crew pickup", D, make, "#AC4E29")
