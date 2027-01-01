"""Driveline and suspension below the passenger cell. Metres, x towards the nose."""
import math

import numpy as np

from . import kit


def lock(wheelbase, track, diameter, tyre):
    """Inner and outer Ackermann steer from the outside tyre's kerb circle."""
    outer = math.sqrt(((diameter-tyre)/2)**2-wheelbase**2)
    return tuple(math.degrees(math.atan2(wheelbase, y)) for y in (outer-track, outer))


def loads(d, cargo):
    """Static reactions (kg) and lateral tip threshold (g) on level ground.
    The added load is centred laterally. See REF.md for assumed centres.
    """
    mass, front, cg, station, height = ((2124,1091,.765,3.54,1.098) if d.pickup
                                        else (1575,945,.54,2.38,.798))
    rear = mass-front + cargo*station/d.wheelbase
    total = mass+cargo
    return total-rear, rear, min(d.tracks)*.5*total/(mass*cg+cargo*height)


def running(v):
    truck = v.pickup
    z = .394 if truck else .334
    wheelbase = v.wheelbase
    rail = .434 if truck else .285
    top = 1.035 if truck else .745
    out = []

    def block(name, mat, at, size, r=.012):
        out.append(kit.rbox(name,mat,size,at,r,2))

    def pipe(name, mat, path, r, segments=12):
        out.append(kit.tube(name, mat, path, r, segments))

    def clipped(name, mat, path, r):
        pipe(name,mat,path,r)
        for i in range(1,len(path)-1):
            t = np.subtract(path[i+1],path[i-1])
            t *= .008/np.linalg.norm(t)
            pipe(name+" CLIP","steel",[path[i]-t,path[i]+t],r+.003)

    # A boxed ladder with a kick over the live axle, or the estate's
    # subframes and sill channels. Pick-up body mounts bridge the air gap.
    for sign in (-1,1):
        y = sign*.375
        if truck:
            path = [(.69,y,.465),(-.39,y,.44),(-.65,y,.335),(-2.41,y,.335),
                    (-2.96,y,.644),(-3.59,y,.644),(-4.04,y,.43),(-4.355,y,.43)]
            out.append(kit.bar("FRAME RAIL","chassis",path,kit.rect(-.052,-.083,.052,.083,.01),up=(0,0,1)))
            for x,h in [(-2.89,.622),(-3.31,.662),(-3.805,.567),(-4.172,.442)]:
                block("BED MOUNT","chassis",(x,y,(h+.832)/2),(.079,.093,.832-h))
        else:
            block("FLOOR CHANNEL","chassis",(-1.45,sign*.59,.186),(1.98,.092,.073))
        for x in (0,-wheelbase):
            rear = x != 0
            hub = (x,sign*(.81 if truck else .783),z)
            pipe("STUB AXLE","castiron",[(x,y,z),hub],.039)
            block("CALIPER","castiron",(x-.134,hub[1]+sign*.009,z),(.078,.08,.159),.023)
            for dx in (-.166,.166):
                pipe("WISHBONE","chassis",[(x+dx,y,z-.058),(x,sign*.689,z-.069)],.022)
            coil_x = x+(.094 if rear else -.062)
            if truck and rear:
                for layer in range(4):
                    a = np.linspace(-.658+layer*.085,.658-layer*.085,15)
                    path = [(x+t,sign*.466,z-.069-.011*layer+.198*t*t) for t in a]
                    out.append(kit.bar("LEAF SPRING","castiron",path,kit.rect(-.033,-.005,.033,.005,.002),up=(0,0,1)))
                for t in (-.658,.658):
                    block("SPRING HANGER","chassis",(x+t,sign*.426,.427),(.071,.151,.117))
                block("AXLE SADDLE","steel",(x,sign*.466,z-.061),(.13,.085,.089))
            else:
                h = .387 if truck else .285
                foot = np.array([coil_x,sign*.552,z-.04])
                path = [foot+[.071*math.cos(t),.071*math.sin(t),h*t/(12*math.pi)] for t in np.linspace(0,12*math.pi,109)]
                pipe("COIL SPRING","castiron",path,.009,7)
                for dz in (0,h):
                    pipe("SPRING SEAT","chassis",[foot+[0,0,dz-.009],foot+[0,0,dz+.009]],.084,24)
                block("STRUT TOWER","body",(coil_x,sign*.505,z+h),(.221,.253,.086),.036)
            pipe("DAMPER","chassis",[(coil_x,sign*.552,z-.062),(coil_x,sign*.552,z+.118)],.029)
            upper = z + (.250 if rear and truck else h-.04)
            pipe("PISTON ROD","chrome",[(coil_x,sign*.552,z+.053),(coil_x,sign*.552,upper)],.017)
            if truck and rear:
                block("DAMPER BRACKET","chassis",(coil_x,sign*.476,upper),(.083,.218,.048))
        pipe("TIE ROD","steel",[(-.166,sign*.334,z),(-.136,sign*.679,z)],.013)
        pipe("KNUCKLE","castiron",[(-.136,sign*.679,z),(0,sign*.666,z-.044)],.023)
        block("ENGINE MOUNT","chassis",(.078,sign*.334,z+.03),(.198,.19,.156))
        block("COOLER BRACKET","chassis",(.562,sign*.344,z+.021),(.136,.102,.164))
    for x in (.46,-.306,-wheelbase+.225,-wheelbase-.242):
        block("CROSSMEMBER","chassis",(x,0,.62 if truck and x < -1 else z-.035),(.105,.826,.091))
    pipe("STEERING RACK","castiron",[(-.166,-.334,z),(-.166,.334,z)],.045)
    pipe("STEERING COLUMN","steel",[(-.166,.297*v.hand,z),(-.413,.371*v.hand,z+.153),
                                    (-.779,.402*v.hand,.711 if not truck else 1.00)],.018)
    block("ENGINE","castiron",(.035,0,(z+top)/2),(.618,.573,top-z),.041)
    block("SUMP","castiron",(.064,0,z-.063),(.412,.389,.15),.041)
    block("CAM COVER","black",(.035,0,top),(.499,.416,.092),.038)
    for i in range(4):
        block("COIL PACK","grey",(.186-i*.103,0,top+.051),(.059,.217,.024))
    pipe("FILLER CAP","yellow_hose",[(.184,-.138,top+.025),(.184,-.138,top+.061)],.032,22)
    if truck:
        block("GEARBOX","castiron",(-.539,0,.443),(.557,.31,.248),.053)
        pipe("PROPELLER SHAFT","steel",[(-.798,0,.409),(-wheelbase+.091,0,z)],.041,24)
        block("DIFFERENTIAL","castiron",(-wheelbase,0,z),(.306,.26,.293),.112)
        pipe("LIVE AXLE","chassis",[(-wheelbase,-.761,z),(-wheelbase,.761,z)],.07)
    else:
        block("TRANSAXLE","castiron",(-.033,-.327,z+.124),(.408,.183,.327),.047)
        pipe("DRIVE SHAFT","steel",[(0,-.728,z),(0,.728,z)],.027)
    # Cooling, intake, battery, brake reservoir and their supported runs.
    block("RADIATOR","castiron",(.566,0,top-.182),(.062,.771,.394))
    for i in range(-13,14):
        block("COOLER FIN","steel",(.598,i*.026,top-.182),(.009,.004,.358),.001)
    for y in (-.191,.191):
        pipe("FAN MOTOR","black",[(.49,y,top-.178),(.537,y,top-.178)],.051)
        out.append(kit.revolve("IMPELLER HUB","black",[(0,-.013),(.052,-.013),(.052,.025),(0,.025)],24,"x").moved(t=(.468,y,top-.178)))
        for a in np.arange(7)*math.tau/7:
            centre = np.array([.468,y,top-.178])
            blade = kit.plate("FAN BLADE","chassis",[(.046,-.016),(.049,.016),(.147,.049),(.155,-.008)],kit.FRONT,-.008,.008,.003)
            c, s = math.cos(a), math.sin(a)
            out.append(blade.moved(((1,0,0),(0,c,-s),(0,s,c)),centre))
    for sign in (-1,1):
        h = top-(.043 if sign>0 else .312)
        clipped("COOLANT HOSE","rubber",[(.554,.347*sign,h),(.426,.359*sign,h+.027),(.253,.323*sign,h+.039),(.185,.262*sign,h)],.021)
    block("AIR BOX","black",(.294,.498,top-.034),(.222,.278,.154),.022)
    clipped("INTAKE PIPE","rubber",[(.206,.49,top-.015),(.058,.383,top+.028),(-.126,.348,top+.027),(-.126,.142,top+.021)],.044)
    block("BATTERY","black",(.283,-.528,top-.058),(.215,.294,.164))
    for sign,mat in ((1,"red_hose"),(-1,"black")):
        y = -.527+sign*.087
        block("TERMINAL",mat,(.302,y,top+.024),(.038,.038,.024))
        clipped("BATTERY CABLE",mat,[(.302,y,top+.024),(.189,y,top+.027),(.132,-.37,top+.037),(.09,-.26,top-.045)],.007)
    tank_x = -2.104 if truck else -2.036
    block("FUEL TANK","castiron",(tank_x,.205,rail-.102),(.632,.339,.086),.033)
    for x in (tank_x-.196,tank_x+.196):
        block("TANK STRAP","steel",(x,.205,rail-.146),(.035,.353,.014),.005)
    clipped("FUEL PIPE","black",[(tank_x+.303,.21,rail-.103),(-1.55,.29,rail-.109),(-.472,.29,rail-.109),(-.213,.21,z+.053)],.006)
    tail = -4.46 if truck else -3.917
    clipped("EXHAUST","steel",[(-.184,-.203,z+.054),(-.406,-.22,rail-.123),(-1.448,-.216,rail-.123),
                               (-wheelbase+.51,-.22,rail-.123),(-wheelbase,-.237,z+.171),(tail+.412,-.248,rail-.105),
                               (tail,-.327,rail-.111)],.03)
    block("SILENCER","steel",(tail+.552,-.246,rail-.063),(.454,.238,.137),.051)
    return kit.Model(out)
