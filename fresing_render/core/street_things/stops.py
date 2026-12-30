"""Seats, passenger shelters, stop furniture and announcement cases."""

from .fittings import BLUE, COUNTRIES, DARK, GOLD, RED, SIDES, WHITE, button, foot, hinges, letters, street


def bench(d, a):
    style = a["style"]
    back = style not in ("block", "sleeper")
    timber = "wood#b48150" if style != "slim" else "wood#876144"
    if style == "block":
        d.stand("concrete", (1.55, .46, .32))
        d.box("stone", (1.8, .57, .13), (0, 0, .385), r=.018)
        return
    slats = {"slim": 10, "sleeper": 3, "cast": 6}.get(style, 5)
    thick = .085 if style == "sleeper" else .038
    for s in SIDES:
        x = s*.666
        if style in ("slab", "sleeper"):
            d.stand("concrete", (.18, .49, .45-thick), (x, -.03, 0), r=.012)
        else:
            for j in SIDES:
                foot(d, x, j*.19-.032, .105)
                d.stick_square("paint", (x, j*.19-.032, .01), (x, j*(.07 if style == "cast" else .17)-.03, .39), .055)
            d.box("paint", (.065, .51, .05), (x, -.03, .39))
        if back:
            d.stick_square("paint", (x, .174, .36), (x, .264, .86), (.044, .052))
        if style in ("cast", "arms"):
            d.tube("paint", [(x, -.21, .4), (x, -.23, .6), (x, -.19, .665), (x, .22, .665)], .022, spline=3)
            if style == "cast":
                d.tube("paint", [(x, -.17, .45), (x, .025, .57), (x, .055, .524), (x, .023, .51)], .014, spline=3)
    for i in range(slats):
        y = -.28 + (i+.5)*.49/slats
        d.box(timber, (1.8, .49/slats-.009, thick), (0, y, .45-thick/2), r=.005)
        for s in SIDES:
            d.bolt("steel", (s*.666, y, .45))
    if back:
        count = 6 if style in ("cast", "slim") else 3
        with d.at((0, .16, .465), rx=-10):
            for i in range(count):
                z = (i+.5)*.41/count
                d.box(timber, (1.8, .035, .41/count-.012), (0, 0, z))
                for s in SIDES:
                    d.bolt("steel", (s*.666, -.018, z), out="-y")


def flag(d, style, country, tram):
    disc = country in ("DE", "IE", "JP") or style == "disc"
    tall = country == "IT" or style == "blade"
    face = GOLD if country in ("DE", "DK") else RED if tram else BLUE
    h = .60 if tall and not disc else .4
    z = 2.7-h/2
    d.stick("zinc", (0, 0, 0), (0, 0, z+.10), .038)
    foot(d)
    if disc:
        button(d, face, 0, -.024, z, .2, .042, d.n(64, 32, 10))
    else:
        d.box(face, (.4, .046, h), (0, -.054, z), r=.014)
    letters(d, "H" if country == "DE" else "T7" if tram else "B4", 0, -.079, z, .17, DARK if face == GOLD else WHITE)
    if not d.far:
        for dz in (-.11, .11):
            d.box("alu", (.27, .034, .032), (0, -.016, z+dz))
            d.bolt("steel", (0, .038, z+dz), out="y")


def case(d, style):
    d.box("paint", (.42, .065, .6))
    if d.far:
        return
    d.box(WHITE, (.369, .004, .54), (0, -.034, 0))
    d.box(BLUE, (.35, .003, .061), (0, -.037, .226))
    letters(d, "ZUNVA", 0, -.04, .225, .044)
    if style == "map":
        for i in range(3):
            x = -.14+i*.085
            d.tube((RED, BLUE, GOLD)[i], [(x, -.04, -.23), (x, -.04, .05-i*.08), (x+.095, -.04, .14-i*.08), (x+.095, -.04, .18)], .005)
            for z in (-.19, -.13):
                button(d, DARK, x, -.045, z, .011, .002)
    else:
        for i in range(d.n(19, 10)):
            z = .15-i*d.n(.021, .04)
            for x in (-.09, .09):
                d.box(BLUE if i%6 == 0 else DARK, (.14-i%3*.009, .002, .005), (x, -.038, z), r=0)
                if d.close:
                    for j in range(5):
                        d.box(WHITE, (.006, .001, .006), (x-.047+j*.021, -.0395, z))
        if style == "hood":
            d.box("zinc", (.45, .13, .02), (0, -.03, .30), rx=6)
    d.box("glass", (.372, .005, .55), (0, -.052, 0))
    hinges(d, -.205, -.034, 0, .55, .007)
    button(d, "steel", .199, -.034, 0, .009)


def litter(d, style):
    for x in (-.12, .12):
        foot(d, x, 0, .1)
        d.stand("paint", (.035, .045, .31), (x, 0, 0))
    if style == "square":
        d.stand("paint", (.36, .32, .62), (0, 0, .15))
        d.box(DARK, (.34, .30, .01), (0, 0, .77))
        d.box("paint", (.4, .38, .04), (0, 0, .96))
    else:
        d.turned("paint", [(0,.14),(.155,.14),(.18,.73),(.19,.75),(.19,.77),(.164,.77),(.15,.55),(0,.55)])
        d.stick("rubber", (0, 0, .62), (0, 0, .71), .16)
        d.turned("paint", [(0,.92),(.192,.92),(.198,.94),(.17,.966),(0,.98)])
        if style == "cage" and not d.far:
            for i in range(18):
                with d.at(rz=i*20):
                    d.box("wood#936338", (.046, .022, .58), (0, -.179, .44), rx=2)
    for s in SIDES:
        d.stand("paint", (.025, .056, .22), (s*.176, 0, .74))
        d.bolt("steel", (s*.176, -.029, .85), out="-y")
    hinges(d, 0, .173, .64, .30)


def passenger(d, a):
    style, country = a["style"], a["country"]
    if a.id == "timetable":
        foot(d)
        d.stick("zinc", (0, 0, 0), (0, 0, 1.65), .035)
        with d.at((0, -.066, 1.49)):
            case(d, style)
    elif a.id == "stop_bin":
        litter(d, style)
    elif a.id == "stop_flag":
        flag(d, style, country, a["line"] == "tram")
    else:
        tram = a["line"] == "tram"
        frame = "wood#987453" if country == "NO" else "paint"
        for x in (-1.68, -.56, .56, 1.68):
            foot(d, x, .66)
            d.stand(frame, (.06, .08, 2.32), (x, .66, 0))
            d.box(frame, (.056, 1.51, .07), (x, 0, 2.29))
            d.stick_square(frame, (x,.66,1.9), (x,.12,2.29), .045)
        for x in (-1.12, 0, 1.12):
            d.box("milk" if country == "PL" else "glass", (1.07, .01, 2.08), (x,.66,1.2))
            for z in (.16, 1.27, 2.22):
                d.box(WHITE if z == 1.27 else frame, (1.08,.025,.034), (x,.66,z))
        if style != "open":
            foot(d, -1.68, -.56)
            d.stand(frame, (.06,.06,2.32), (-1.68,-.56,0))
            d.box("glass", (.01,1.19,2.06), (-1.68,.05,1.21))
            for z in (.17,1.27,2.24):
                d.box(frame, (.033,1.22,.04), (-1.68,.05,z))
        rise = .18 if style == "arch" else .01
        roof = [(y, 2.32 + rise*(1-(y/.8)**2)) for y in [i*.1 for i in range(-8,9)]]
        for x in (-1.77,1.77):
            d.tube(frame, [(x,y,z) for y,z in roof], .032)
        d.grid(frame if country == "AU" or style == "open" else "milk", [[(x,y,z) for y,z in roof] for x in (-1.78,1.78)], thick=.024)
        for y in (-.777,.777):
            d.box(frame, (3.6,.045,.105), (0,y,2.31))
        if tram:
            d.box(RED, (3.56,.014,.067), (0,-.8,2.31))
        with d.at((1.57,-.61,0)):
            flag(d, "panel", country, tram)
        with d.at((-.3,.29,0)):
            bench(d, {"style":"slim" if tram else "slats"})
        with d.at((1.08,.584,1.46)):
            case(d, "map" if tram else "times")
        with d.at((1.18,.18,0)):
            litter(d, "round")


def display(d, a):
    board = a.id == "board"
    w, h = a.w, 1.08 if board else 1.76
    z = a.h-h/2-.055
    for x in ([-w*.38,w*.38] if a["style"] != "pillar" else [0]):
        foot(d, x, 0)
        d.stand("paint", (.11,.075,z), (x,0,0))
    d.box("paint", (w,.112,h), (0,0,z))
    d.box("board" if board else BLUE, (w-.073,.008,h-.082), (0,-.057,z))
    hinges(d, -w*.49, -.06,z,h)
    if a["style"] == "roof":
        d.box("zinc", (w,.24,.036), (0,0,a.h-.033), rx=8)
    if d.far:
        return
    if board:
        for i in range(8):
            with d.at(((i%4-1.5)*.327,-.064-.002*i,z+(.193 if i<4 else -.19)),ry=(i*17)%13-6):
                d.box((WHITE,GOLD,RED)[i%3], (.245+.017*(i%4),.002,.36+.025*(i%3)))
                letters(d, ("ZIM","VEE","KOF")[i%3],0,-.002, .104,.071,DARK)
                button(d, BLUE, 0,-.004,.155,.009)
                for j in range(3+i%4):
                    d.box(DARK,(.198-.013*((j*i+3)%7),.002,.007),(0,-.003,.018-j*.026),r=0)
    else:
        button(d,GOLD,.085,-.062,z+.10,.398,.005,d.n(64,32))
        for i in range(5):
            d.box(RED,(.88,.006,.051),(.01,-.072,z-.25+i*.082),ry=-17)
        letters(d, "VONZI",0,-.071,z+.61,.197)
        letters(d, "7  08",0,-.071,z-.593,.106)
    # One optical surface avoids total internal reflection on the back of a thin pane.
    d.grid("glass", [[(s*(w/2-.031),-.092,z+t*(h/2-.034)) for t in SIDES] for s in SIDES])
    for s in SIDES:
        d.box("alu",(.029,.05,h),(s*(w/2-.015),-.073,z))
        d.bolt("steel",(s*(w/2-.015),-.098,z),out="-y")


REGION = {"country": tuple(COUNTRIES)}
LINE = {**REGION, "line": ("bus","tram")}
THINGS = (
    street("street_bench", bench, (1.8,.66,.89), "slats cast arms slim slab sleeper block", clearance=.9,
           tall=lambda a: .45 if a["style"] in ("sleeper","block") else .89),
    street("shelter", passenger, (3.6,1.64,2.7), "arch flat open", clearance=1.5, group="large", choices=LINE),
    street("stop_flag", passenger, (.4,.18,2.7), "panel disc blade", clearance=.6, choices=LINE),
    street("timetable", passenger, (.45,.34,1.8), "times map hood", clearance=.85, choices=REGION),
    street("stop_bin", passenger, (.4,.4,.98), "round square cage", clearance=.6, choices=REGION),
    street("poster", display, (1.2,.24,2.2), "roof pillar twin", clearance=.9),
    street("board", display, (1.5,.24,2.06), "twin pillar roof", clearance=.9),
)
