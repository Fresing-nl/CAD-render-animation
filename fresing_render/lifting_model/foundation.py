"""0858h · Sample fabricated foundation equipment. Local +Z along the pile, +Y outboard.

Each moving group has a parent, rest translation, and tables of local translation or
rotation. The app maps these to one lead motion. The picture maker uses the same groups.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ..core import lifting_foundation as F
from ..core.vehicles import kit as K

PAINT = "Ochre"
EDGE = "Primer"
DARK = "Frame"
PIN = "Turned steel"
TYRE = "Rubber"
WHITE = "Ivory"
HULL = "Shell"


def turn(a):
    c, s = math.cos(a), math.sin(a)
    return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))


@dataclass
class Group:
    parent: str = ""
    at: tuple = (0., 0., 0.)
    yaw: float = 0.
    drive: dict = field(default_factory=dict)  # x y z translations or X Y Z rotations
    parts: list = field(default_factory=list)

    def box(self, at, size, mat=PAINT, bevel=.008):
        self.parts.append(K.rbox("Plate", mat, size, at, bevel, seg=1))

    def rod(self, a, b, r, mat=PIN, n=16):
        self.parts.append(K.tube("Shaft", mat, [a, b], r, n=n))

    def band(self, radius, inside, lo, hi, mat, at=(0, 0, 0), axis="z"):
        self.parts.append(K.revolve("Ring", mat, [(inside, lo), (radius, lo), (radius, hi),
                                                  (inside, hi)], axis=axis, closed=True).moved(t=at))

    def bolts(self, r, z, size, count=12):
        bolt = K.tube("Bolt", PIN, [(r, 0, z), (r, 0, z+size)], size, n=6)
        self.parts.extend(bolt.moved(turn(i*math.tau/count)) for i in range(count))

    def sector(self, r, R, a, b, z, h, mat, offset=(0, 0, 0)):
        angles = np.linspace(a, b, 1+max(4, int((b-a)*24)))
        outline = [(rad*math.cos(t), rad*math.sin(t)) for rad, ts in ((R, angles), (r, angles[::-1])) for t in ts]
        self.parts.append(K.plate("Curved web", mat, outline, K.TOP, z, z+h).moved(t=offset))


def _load(g, p):
    z, r, t = p.length, p.top/2, p.wall
    profile = [(p.diameter/2, 0), (r, z)]
    if p.flange:
        profile += [(p.throat, z), (p.throat, z-p.flange), (p.radius(z-p.flange)-t, z-p.flange)]
    profile.append((p.diameter/2-t, 0))
    if not p.flange:
        profile.insert(2, (r-t, z))
    g.parts.append(K.revolve("Rolled shell", HULL, profile, axis="z", closed=True))
    for k in range(1, math.ceil(z/3.5)):
        s = z*k/math.ceil(z/3.5)
        g.band(p.radius(s)+.006, p.radius(s)-.004, s-.014, s+.014, DARK)
    if p.flange:
        g.band(r+.005, r-t, z-.04, z, PIN)
    for k in (0, 1):
        a = z-(.38+.06*k)*r
        g.band(p.radius(a)+.008, p.radius(a)-.002, a, a+.03*r, WHITE)


def _tp(g, p):
    r = p.top/2
    for z in np.arange(2.5, 5.4*r, 2.5):
        g.band(r+.007, r-.004, z-.012, z+.012, EDGE)
    for m in F.transition(p):
        a, b = np.array(m.a), np.array(m.b)
        mat = PIN if m.name in ("Ladder", "Rung", "Flange") else DARK if m.name in ("Platform", "Toe board") else PAINT
        if m.a[:2] == m.b[:2] == (0, 0):
            g.band(m.radius, m.radius-m.wall, a[2], b[2], mat)
        else:
            g.rod(a, b, m.radius, mat)


def _eye(g, z, d, base=None):
    r = .083*d
    bottom = z-1.6*r if base is None else base
    shape = [(-r, bottom), (r, bottom)] + [(r*math.cos(a), z+r*math.sin(a))
                                              for a in np.linspace(0, math.pi, 33)]
    g.parts.append(K.plate("Padeye", PAINT, shape, K.SIDE, -.036*d, .036*d,
                           holes=[K.circle(0, z, .044*d)]))
    g.band(.061*d, .041*d, -.044*d, .044*d, PIN, (0, 0, z), "y")


def _head(groups, move):
    p, e = move.pile, move.gear.eye
    d = p.top
    h = groups["Head"] = Group("Load", (0, 0, p.length))
    h.band(.53*d, .35*d, 0, .043*d, DARK)
    h.band(.525*d, .36*d, .043*d, .056*d, PAINT)
    h.bolts(.49*d, .056*d, .012*d, 24)
    h.band(.24*d, .17*d, .05*d, e, PAINT)
    h.band(.26*d, .14*d, e-.026*d, e+.01*d, DARK)
    h.rod((0, -.62*d, e), (0, .62*d, e), .058*d)
    bail = groups["Bail"] = Group("Head", (0, 0, e), drive={"Y": lambda x: -move.pose(x)[3]})
    for side in (-1, 1):
        y = side*.56*d
        h.box((0, .34*d*side, (e+.05*d)/2), (.14*d, .32*d, e-.05*d))
        h.band(.093*d, .059*d, -.042*d, .042*d, DARK, (0, .45*side*d, e), "y")
        outline = [(v*d*side, z*d) for v, z in ((.475, -.02), (.55, -.08), (.641, -.02), (.635, .14),
                                                   (.145, .59), (0, .59), (0, .5), (.45, .09))]
        bail.parts.append(K.plate("Bail cheek", PAINT, outline, K.FRONT, -.047*d, .047*d))
        bail.band(.092*d, .06*d, -.05*d, .05*d, EDGE, (0, y, 0), "y")
        bail.rod((0, y, 0), (0, side*.654*d, 0), .043*d, PIN)
        bail.rod((0, side*.654*d, 0), (0, side*.67*d, 0), .024*d, DARK, 6)
    for s in (-1, 1):
        # Capped edges on the bail. A reinforcing strip breaks up the wide web.
        for x in (-.047, .047):
            for y, z in ((.574, .055), (.04, .58)):
                bail.rod((x*d,s*y*d,z*d),(x*1.35*d,s*y*d,z*d),.026*d,DARK,8)
            bail.rod((x*d, s*.574*d, .055*d), (x*d, s*.04*d, .58*d), .012*d, EDGE)
            for u in (.12,.22,.79,.89):
                y, z = (s*(.55-.468*u)*d, (.095+.444*u)*d)
                bail.rod((x*d, y, z), (1.43*x*d, y, z), .013*d, PIN, 6)
    _eye(bail, .66*d, d)
    internal = move.gear.kind == "internal"
    bottom = -p.flange - (.41 if internal else .08)*d
    h.band(.23*d, .15*d, bottom, .05*d, DARK)
    h.band(.251*d, .14*d, bottom, bottom+.025*d, PIN)
    for i in range(8):
        a = i*math.tau/8
        rib = groups[f"Rib {i}"] = Group("Head", yaw=a)
        rib.parts.append(K.plate("Web", PAINT, [(.17*d, .05*d), (.45*d, .05*d),
                                                (.45*d, .09*d), (.2*d, e)], K.SIDE, -.013*d, .013*d))
        z = bottom+.044*d
        rib.rod((.19*d, 0, z), (.31*d, 0, z), .038*d, EDGE)
        rib.parts.append(K.tube("Hose", TYRE, [(.2*d, .04*d, z), (.26*d, .06*d, z-.045*d),
                                              (.3*d, .04*d, z)], .006*d, spline=4))
        stroke = (.5*d-p.wall-p.throat)+.025*d
        jaw = groups[f"Shoe {i}"] = Group("Head", yaw=a, drive={
            "x": lambda x, a=a: -stroke*math.cos(a)*(1-F.ramp(x, 0, 5)),
            "y": lambda x, a=a: -stroke*math.sin(a)*(1-F.ramp(x, 0, 5))})
        jaw.rod((.28*d, 0, z), (.43*d-p.wall, 0, z), .024*d)
        if internal:
            for j in range(6):
                top = bottom+(.07+.05*j)*d
                rad = p.radius(p.length+top)-p.wall
                jaw.sector(rad-.071*d, rad, -.28, .28, top-.054*d, .049*d, PIN if j%2 else DARK)
        else:
            jaw.box((p.throat, 0, -p.flange-.036*d), (.102*d, .145*d, .072*d), PIN)


def _cradle(groups, move):
    d = move.pile.diameter
    bed = groups["Hinge base"] = Group()
    seat = groups["Saddle"] = Group(at=(0, 0, .72*d), drive={"Y": lambda x: move.pose(x)[3]})
    seat.band(.55*d, .36*d, -.09*d, 0, DARK)
    seat.band(.54*d, .45*d, -.015*d, 0, TYRE)
    # Back half of the shoe is underneath the horizontal pipe (local +X).
    for x in (-.3, .3):
        bed.box((x*d, 0, .058*d), (.115*d, 1.29*d, .112*d), DARK)
        bed.box((x*d, 0, .119*d), (.145*d, 1.13*d, .018*d))
    for i in (-1, 1):
        y = i*.64*d
        bed.box((0, y, .035*d), (.94*d, .19*d, .07*d), DARK)
        for x in (-.38, -.28, .28, .38):
            bed.rod((x*d, y, .06*d), (x*d, y, .1*d), .032*d, PIN, 6)
        bed.parts.append(K.plate("Bearing stand", PAINT, [(u*d, z*d) for u, z in
                     ((-.32, .07), (.32, .07), (.108, .71), (0, .804), (-.108, .71))], K.SIDE, y-.044*d, y+.044*d,
                             holes=[K.circle(0, .72*d, .082*d)]))
        for s in (-1, 1):
            bed.box((s*.106*d, y+i*.058*d, .33*d), (.018*d, .051*d, .536*d), EDGE)
            bed.box((0, y+i*.06*d, .316*d), (.018*d, .064*d, .51*d))
            bed.rod((s*.323*d, y, .085*d), (s*.112*d, y, .714*d), .022*d, DARK)
        bed.band(.134*d, .078*d, -.086*d, .086*d, DARK, (0, y, .72*d), "y")
        seat.rod((0, i*.46*d, 0), (0, i*.75*d, 0), .074*d)
        seat.rod((0, i*.75*d, 0), (0, i*.766*d, 0), .053*d, EDGE, 6)
        seat.sector(.503*d, .55*d, i*.57-.46, i*.57+.46, -.05*d, .34*d, PAINT)
        seat.sector(.5*d, .506*d, i*.57-.46, i*.57+.46, .015*d, .24*d, TYRE)
        for angle in (.18, .49, .85):
            web = K.plate("Gusset", PAINT, [(.54*d,-.045*d), (.638*d,-.045*d), (.565*d,.27*d),
                          (.54*d,.27*d)], K.SIDE, -.009*d, .009*d)
            seat.parts.append(web.moved(turn(i*angle)))
        for z in (.03, .22):
            seat.sector(.55*d, .594*d, i*.57-.46, i*.57+.46, z*d, .027*d, DARK)


def _ring(groups, move):
    d, reach = move.pile.diameter, move.reach
    ring = groups["Ring"] = Group(at=(0, reach, 0))
    for i in (-1, 1):
        ring.box((i*.35*d, -1.08*d, .034*d), (.22*d, .31*d, .068*d), DARK)
        ring.box((i*.35*d, -.83*d, .16*d), (.15*d, .6*d, .2*d), DARK)
        for h in (.06, .26):
            ring.box((i*.35*d, -.83*d, h*d), (.21*d, .6*d, .025*d))
        ring.rod((i*.695*d, 0, .06*d), (i*.695*d, 0, .28*d), .054*d, PIN)
    for i, (start, end, sign) in enumerate(((math.pi, math.tau, 0), (0, math.pi/2, 1), (math.pi/2, math.pi, -1))):
        pivot = .695*d*sign
        arm = groups[f"Gate {i}"] = Group("Ring", (pivot, 0, 0),
                  drive={"Z": lambda x, s=sign: -s*1.36*(1-F.ramp(x, 68, 75))})
        for r, R, z, h, mat in ((.64,.75,.095,.13,DARK), (.615,.78,.08,.019,PAINT), (.615,.78,.22,.022,PAINT)):
            arm.sector(r*d, R*d, start+.012, end-.012, z*d, h*d, mat, (-pivot, 0, 0))
        if sign:
            arm.box((-pivot+sign*.044*d, .693*d, .254*d), (.083*d, .126*d, .038*d), EDGE)
            arm.rod((-pivot+sign*.04*d, .695*d, .25*d), (-pivot+sign*.04*d, .695*d, .294*d), .021*d, PIN, 6)
        for a in np.linspace(start+.097, end-.097, 8 if not sign else 4):
            stiff = groups[f"Web {i} {a:.3f}"] = Group(f"Gate {i}", (-pivot, 0, 0), a)
            stiff.box((.758*d, 0, .16*d), (.04*d, .014*d, .125*d))
            stiff.rod((.686*d, 0, .24*d), (.686*d, 0, .256*d), .018*d, PIN, 6)
        for a in np.arange(start+math.pi/8, end, math.pi/4):
            name = f"Roller {i} {a:.3f}"

            def travel(x):
                # Follow the wall as the taper passes the rollers.
                height = max(0., .16*d-move.pose(x)[2])
                return .068*d*(1-F.ramp(x, 75, 82)) - .5*move.pile.taper*height/move.pile.length

            cart = groups[name] = Group(f"Gate {i}", yaw=a, drive={
                "x": lambda x, a=a, pv=pivot: math.cos(a)*travel(x)-pv,
                "y": lambda x, a=a: math.sin(a)*travel(x)})
            cart.box((.646*d, 0, .16*d), (.09*d, .15*d, .102*d), EDGE)
            cart.rod((.56*d, -.107*d, .16*d), (.56*d, .107*d, .16*d), .022*d)
            for s in (-1, 1):
                cart.box((.602*d, s*.083*d, .16*d), (.136*d, .023*d, .068*d), DARK)
            wheel = groups["Tyre "+name] = Group(name, (.56*d, 0, .16*d),
                           drive={"Y": lambda x: min(0., move.pose(x)[2]-.16*d)/(.06*d)})
            wheel.band(.06*d, .023*d, -.068*d, .068*d, TYRE, axis="y")
            wheel.band(.042*d, .022*d, -.072*d, .072*d, PIN, axis="y")
            pad = groups["Guide "+name] = Group(name, (.586*d, 0, .241*d),
                                                 drive={"Y": lambda x: .57-.31*F.ramp(x, 75, 81)})
            cart.box((.617*d, 0, .218*d), (.081*d, .09*d, .052*d), DARK)
            cart.rod((.586*d, -.077*d, .241*d), (.586*d, .077*d, .241*d), .015*d)
            for y in (-.044, .044):
                for z in (.038, .118):
                    pad.rod((-.036*d, y*d, z*d), (-.013*d, y*d, z*d), .009*d, PIN, 6)
            pad.box((0, 0, .073*d), (.027*d, .136*d, .15*d))
            # Counterbored through the contact pad, heads below the rubbing face.
            pad.parts.append(K.plate("Pad", TYRE, [(-.061*d, .003*d), (.061*d, .003*d),
                             (.061*d, .149*d), (-.061*d, .149*d)], K.FRONT, -.047*d, -.013*d,
                             holes=[K.circle(y*d, z*d, .012*d, n=16) for y in (-.044,.044) for z in (.038,.118)]))


def _yoke(groups, move):
    d, e = move.pile.top, move.gear.eye
    yoke = groups["Yoke"] = Group("Load", (0, 0, 2.7*d))
    for s in (-1, 1):
        yoke.box((0, s*.12*d, .095*d), (1.05*d, .065*d, .15*d), DARK)
        for z in (.025, .17):
            yoke.box((0, s*.12*d, z*d), (1.08*d, .102*d, .02*d))
        for t in (-1, 1):
            yoke.box((s*.44*d, t*.12*d, 0), (.135*d, .17*d, .035*d), PIN)
            yoke.rod((s*.38*d, t*.12*d, -.25*d), (s*.38*d, t*.12*d, .194*d), .024*d, PIN)
            yoke.box((s*.407*d, t*.12*d, -max(.025*d, move.pile.flange)-.023*d), (.11*d, .07*d, .046*d), DARK)
    for s in (-1, 1):
        yoke.box((s*.46*d, 0, .127*d), (.058*d, .255*d, .134*d), PAINT)
        yoke.rod((s*.49*d, 0, .158*d), (s*.517*d, 0, .158*d), .037*d, EDGE, 6)
        for x in (-.34, -.22, -.10, .1, .22, .34):
            yoke.box((x*d, s*.151*d, .096*d), (.016*d, .034*d, .137*d), PAINT)
            yoke.rod((x*d,s*.125*d,.18*d),(x*d,s*.125*d,.193*d),.014*d,PIN,6)
    slide = move.slide
    shoe = groups["Slide"] = Group("Yoke", drive={"x": lambda x: -.2*d+(.2*d+slide)*F.ramp(x, 0, 12)})
    shoe.box((0, 0, .184*d), (.24*d, .38*d, .04*d), EDGE)
    shoe.box((0, 0, .203*d), (.14*d, .17*d, .063*d))
    for s in (-1, 1):
        shoe.box((0, s*.18*d, .167*d), (.23*d, .019*d, .083*d), EDGE)
        shoe.box((0, s*.165*d, .129*d), (.22*d, .048*d, .014*d), PIN)
        shoe.rod((0, s*.16*d, .162*d), (0, s*.205*d, .162*d), .025*d, PIN)
        shoe.rod((0, s*.205*d, .162*d), (0, s*.217*d, .162*d), .016*d, DARK,6)
    _eye(shoe, e, d, base=.204*d)
    yoke.rod((-.5*d, 0, .158*d), (.5*d, 0, .158*d), .029*d, PIN)


def build(move):
    load = Group(drive={k: lambda x, i=i: move.pose(x)[i] for i, k in enumerate("xyzY")})
    groups = {"Load": load}
    if move.tp:
        _tp(load, move.pile)
        _yoke(groups, move)
    else:
        _load(load, move.pile)
        _head(groups, move)
        _cradle(groups, move)
        _ring(groups, move)
    return groups


def crosshead(groups, move):
    """Tandem bearing points at ±0.6 D. Its own mass is included in the sample head."""
    d, slide = move.pile.top, move.slide
    bar = groups["Equaliser"] = Group(drive={
        k: lambda x, i=i: move.hook(x, slide)[i] for i, k in enumerate("xyz")})
    bar.box((0, 0, .17*d), (.1*d, 1.36*d, .14*d), DARK)
    bar.rod((0, -.085*d, 0), (0, .085*d, 0), .035*d)
    for s in (-1, 1):
        bar.box((0, s*.061*d, .08*d), (.105*d, .026*d, .225*d))
        lug = groups[f"Equaliser eye {s}"] = Group("Equaliser", (0, s*.6*d, 0))
        _eye(lug, .34*d, d)
