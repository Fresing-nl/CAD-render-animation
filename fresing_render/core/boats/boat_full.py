"""Full detail for machinery access and the bridge. All coordinates in metres.
The watertight envelope used for hydrostatics stays separate from the cutaway.
"""
import math
from dataclasses import dataclass

import numpy as np

from ..vehicles import kit, modular
from . import boat_kit as K, fit as F, shared as S
from .boat_kit import box, cyl
from .model import Move


@dataclass(frozen=True)
class Access:
    node: str
    x: float
    y: float
    deck: float
    length: float
    width: float
    rise: float
    depth: float

    def opening(self):
        return S.box((self.x - self.length/2, self.x + self.length/2),
                     (self.y - self.width/2, self.y + self.width/2),
                     (self.deck - self.depth + .01, self.deck + .15))

    def build(self, parts, moves):
        # Frame and seal are four-sided rings. The hinge pin stays on the coaming.
        x, y, z = self.x, self.y, self.deck
        l, w, h = self.length, self.width, self.rise
        a, b = l/2, w/2
        pivot = (x-a-.105, y, z+h+.04)
        moves[self.node] = Move(pivot, (0, -1, 0), lo=0, hi=102, title="Engine hatch")
        for sign in (-1, 1):
            for name, mat, bottom, height, t in (
                    ("ENGINE COAMING", "walls", z-.015, h+.015, .034),
                    ("HATCH GASKET", "rubber", z+h, .014, .03)):
                parts += [box(name, mat, (l+2*t, t, height), (x, y+sign*(b+t/2), bottom+height/2), .003),
                          box(name, mat, (t, w, height), (x+sign*(a+t/2), y, bottom+height/2), .003)]
            # The folded skirt lies outside the seal. The inner skin closes the stiffeners.
            parts += [box("LID RETURN", "gear", (l+.106, .012, .044), (x, y+sign*(b+.047), z+h+.036), .003, self.node),
                      box("LID RETURN", "gear", (.012, w+.082, .044), (x+sign*(a+.047), y, z+h+.036), .003, self.node)]
            u = y+sign*.31*w
            px, _, pz = pivot
            parts += [cyl("HATCH PIN", "steel", (px, u-.096, pz), (px, u+.096, pz), .012),
                      kit.revolve("HINGE KNUCKLE", "gear", [(.013, -.04), (.023, -.04), (.023, .04), (.013, .04)], 24, "y", 35, closed=True).moved(t=(px, u, pz), node=self.node),
                      box("LID STRAP", "steel", (.18, .07, .012), (px+.07, u, pz+.026), .002, self.node)]
            for d in (-.067, .067):
                parts.append(box("HINGE FOOT", "gear", (.105, .033, .022), (px+.041, u+d, pz-.09), .002))
                parts.append(box("HINGE EAR", "gear", (.05, .033, .115), (px, u+d, pz-.034), .006))
            # Positive stop at the open angle, with a sector stay turning on the same pin.
            t = np.linspace(-1.89, .04, 22)
            v = y+sign*(b+.105)
            parts += [kit.tube("HATCH STAY", "steel", [(px+.14*math.cos(q), v, pz+.14*math.sin(q)) for q in t], .011, 10, self.node),
                      box("STAY BRACKET", "gear", (.054, .079, .032), (px+.14, v-sign*.032, pz+.018), .004, self.node),
                      box("STAY GUIDE", "gear", (.075, .027, .11), (px+.14, v+sign*.032, pz-.072), .004),
                      box("STAY STOP", "gear", (.030, .145, .018), (px+.176, v-sign*.021, pz-.153), .003)]
            d = x+a-.048
            parts += [cyl("DOG SPINDLE", "steel", (d, u, z+h-.032), (d, u, z+h+.105), .013, node=self.node),
                      box("DOG HANDLE", "black", (.105, .023, .026), (d-.034, u, z+h+.095), .006, self.node),
                      box("DOG CAM", "steel", (.04, .07, .018), (d, u, z+h-.025), .005, self.node)]
        parts += [box("HATCH OUTER SHEET", "gear", (l+.106, w+.106, .012), (x, y, z+h+.064), .004, self.node),
                  box("HATCH LINER", "walls", (l+.082, w+.082, .012), (x, y, z+h+.020), .003, self.node)]
        for dy in (-.23*w, 0, .23*w):
            parts.append(box("HATCH RIB", "walls", (l-.09, .029, .042), (x, y+dy, z+h-.006), .004, self.node))
        for sign in (-1, 1):
            u = y+sign*.19
            parts.append(cyl("LADDER STILE", "steel", (x-a+.07, u, z-self.depth), (x-a+.07, u, z+h-.05), .022))
        for down in np.arange(.15, self.depth, .27):
            parts.append(cyl("LADDER RUNG", "alu", (x-a+.07, y-.19, z-down), (x-a+.07, y+.19, z-down), .017))


def diesel(parts, at, size, side, facing=1):
    """Twin banks on a common crankcase. Gearbox aft, header and heat exchanger forward."""
    out = []
    def block(name, mat, dims, centre, r=.012):
        out.append(box(name, mat, dims, centre, r))
    def round_bar(name, mat, a, b, r):
        out.append(cyl(name, mat, a, b, r, 14))
    for s in (-1, 1):
        block("ENGINE GIRDER", "walls", (2.76, .12, .16), (.99, s*.405, .08))
        for x in (.12, .96, 1.83):
            block("ISOLATOR", "rubber", (.19, .145, .09), (x, s*.405, .205))
            block("ENGINE FOOT", "steel", (.19, .26, .05), (x, s*.35, .275))
            for dx in (-.06, .06):
                round_bar("FOUNDATION BOLT", "steel", (x+dx, s*.43, .29), (x+dx, s*.43, .325), .016)
        block("CYLINDER BANK", "engine", (1.84, .34, .43), (1.05, s*.24, .81), .045)
        round_bar("FUEL RAIL", "steel", (.15, s*.41, .96), (1.96, s*.41, .96), .029)
        for i in range(6):
            x = .30+i*.30
            block("HEAD GASKET", "rubber", (.292, .34, .02), (x, s*.24, 1.03))
            block("ROCKER COVER", "alu", (.28, .34, .118), (x, s*.24, 1.092), .023)
            for dx in (-.095, .095):
                round_bar("COVER SCREW", "steel", (x+dx, s*.32, 1.145), (x+dx, s*.32, 1.166), .012)
            out.append(kit.tube("INJECTOR LINE", "steel", [(x, s*.41, .96), (x, s*.45, 1.12),
                                 (x, s*.36, 1.18), (x, s*.24, 1.18), (x, s*.24, 1.145)], .009, 8))
        for x in (.43, .64, .85):
            round_bar("FILTER HEAD", "steel", (x, s*.32, .8), (x, s*.533, .8), .048)
            round_bar("OIL FILTER", "white", (x, s*.50, .55), (x, s*.50, .81), .079)
        round_bar("EXHAUST MANIFOLD", "steel", (.16, s*.12, 1.18), (1.98, s*.12, 1.18), .071)
        round_bar("TURBO HOUSING", "alu", (1.86, s*.08, 1.21), (1.86, s*.39, 1.21), .158)
        round_bar("INTAKE", "black", (1.86, s*.38, 1.21), (1.86, s*.49, 1.21), .108)
        out.append(kit.tube("COOLANT RETURN", "rubber", [(.2, s*.405, .87), (.2, s*.48, .87), (2.10, s*.48, .87), (2.1, s*.35, .87)], .034, 12))
        for x in (.23, 1.2, 2.03):
            round_bar("HOSE BAND", "steel", (x-.012, s*.48, .87), (x+.012, s*.48, .87), .039)
    block("CRANKCASE", "engine", (1.96, .64, .46), (1.04, 0, .49), .057)
    block("REDUCTION GEAR", "gear", (.49, .62, .68), (-.16, 0, .56), .07)
    round_bar("OUTPUT COUPLING", "steel", (-.53, 0, .43), (-.39, 0, .43), .17)
    block("HEAT EXCHANGER", "gear", (.33, .85, .66), (2.11, 0, .725), .032)
    for i in range(19):
        block("COOLER FIN", "alu", (.037, .017, .51), (2.28, -.36+i*.04, .72), .002)
    block("HEADER TANK", "white", (.33, .68, .21), (2.11, 0, 1.143))
    round_bar("FILL CAP", "red", (2.11, .16*side, 1.23), (2.11, .16*side, 1.292), .056)
    for s in (-1, 1):
        for x in (.32, .92, 1.52):
            round_bar("EXHAUST BRANCH", "steel", (x, s*.12, 1.18), (x, s*.12, .98), .042)
    round_bar("PUMP", "gear", (.03, -.35, .59), (.03, -.51, .59), .124)
    out.append(kit.tube("PUMP RETURN", "rubber", [(.03, -.49, .59), (.03, -.58, .62), (.12, -.58, .87), (.2, -.48, .87)], .034, 12))
    R = np.diag([facing, facing, 1])
    for p in out:
        if p.name in ("ROCKER COVER", "REDUCTION GEAR", "CRANKCASE", "CYLINDER BANK"):
            p.mat = "box_green"
        p.V *= size
        parts.append(p.moved(R, at))
    return np.array(at)+np.array([-.53*facing, 0, .43])*size


def foundation(parts, x, y, z, l, w):
    """Through-deck web frames under a doubling plate, bolted at the corners."""
    parts.append(box("DECK DOUBLER", "steel", (l, w, .024), (x, y, z), .005))
    for sign in (-1, 1):
        parts.append(box("FRAME WEB", "walls", (l+.16, .025, .24), (x, y+sign*w*.35, z-.12), .003))
        for end in (-1, 1):
            a = (x+end*(l/2-.055), y+sign*(w/2-.05))
            parts.append(cyl("DECK STUD", "steel", (*a, z-.025), (*a, z+.04), .024, 6))


def anchor_bed(parts, x, y, z, k):
    """Short alternating links over a chain pipe into the locker."""
    parts.extend(F.anchor((x+.48*k, y, z+.01), k=k))
    def well(r, w, low, high):
        return S.box((x-r*k, x+r*k), (y-w*k, y+w*k), (z+low*k, z+high*k))
    outside = well(.32, .295, -.58, -.028)
    shell = outside - well(.307, .282, -.567, 0)
    pipe = kit.m3.Manifold.cylinder(.16*k, .088*k, circular_segments=32).translate((x+.065*k, y, z-.12*k))
    bore = kit.m3.Manifold.cylinder(.18*k, .073*k, circular_segments=32).translate((x+.065*k, y, z-.13*k))
    parts += [kit.part("CHAIN LOCKER", "walls", *K.arrays(shell), 30),
              kit.part("CHAIN PIPE", "steel", *K.arrays(pipe-bore), 30)]
    angle = np.linspace(0, 2*math.pi, 16, endpoint=False)
    # A horizontal eye through the first upright link, welded to the shank.
    eye = [(x+(.113+.064*math.cos(t))*k, y+.018*k*math.sin(t), z+.078*k) for t in angle]
    parts.append(kit.tube("ANCHOR EYE", "steel", eye, .008*k, 8, closed=True))
    for i in range(7):
        a = np.array([x+.065*k, y, z+.078*k-.068*k*i])
        u = np.array([0, 0, .056*k])
        v = np.array([.032*k, 0, 0]) if i % 2 else np.array([0, .032*k, 0])
        parts.append(kit.tube("ANCHOR CHAIN", "steel", [a+u*math.cos(t)+v*math.sin(t) for t in angle], .009*k, 8, closed=True))
    return outside + pipe


def pockets(g, solid):
    # Room for a nozzle at any azimuth. Its widest point sweeps a circle round the kingpin.
    for sign in (-1, 1):
        radius = .40*g.T
        x, y = g.X(3.05)+.55*radius, sign*g.Y(2.47)
        tool = kit.m3.Manifold.cylinder(.83*g.T, 1.78*radius, 1.50*radius, 64)
        solid -= tool.translate((x, y, -1.5*g.T))
    return solid


def tug_hold(g, solid, parts, moves):
    x, z = g.X(5.20), g.main
    hatch = Access("engine_hatch", x, 0, z, 1.08, 1.52, .22, 2.20)
    floor = z-hatch.depth
    room = S.box((x-.92, x+4.18), (-2.72, 2.72), (floor, z-.035))
    hatch.build(parts, moves)
    parts += [box("ENGINE ROOM GRATING", "grating", (4.38, 1.30, .036), (x+1.79, 0, floor+.018), .004)]
    for s in (-1, 1):
        y = s*1.50
        drive = diesel(parts, (x+.50, y, floor), 1.26, s)
        end = (g.X(3.05)+.22*g.T, s*g.Y(2.47), drive[2])
        parts += [cyl("CARDAN SHAFT", "steel", drive, end, .095),
                  cyl("AZIMUTH INPUT", "gear", end, (*end[:2], -g.T*.40), .23),
                  box("FUEL TANK", "steel", (1.84, .40, 1.18), (x+2.10, s*2.50, floor+.59), .04)]
        for t in (.26, .85, 1.44, 2.03, 2.62, 3.21, 3.80):
            parts.append(box("DECK BEAM", "walls", (.06, 1.79, .14), (x+t, s*1.80, z-.104), .004))
        for t in (1.80, 2.42):
            parts.append(cyl("FUEL FEED", "steel", (x+t, s*2.36, floor+.59), (x+t, s*1.83, floor+.59), .021))
        solid -= anchor_bed(parts, g.X(20), 1.28*s, g.fore, 1.25)
    for s in (-1, 1):
        foundation(parts, g.X(20.6), s*.62, g.fore, .42, .42)
    foundation(parts, g.X(7.35), 0, z, .77, .77)
    foundation(parts, g.X(17.79), 0, g.fore, 1.07, 2.23)
    foundation(parts, g.front-1.05, -.10, g.fore, 1.68, 3.36)
    for t in (.85, 2.38):
        parts += [box("WORK LIGHT", "warm", (.68, .105, .055), (x+t, 0, z-.066), .018)]
    return solid - (room + hatch.opening())


def crew_hold(b, shown, parts, moves):
    from .ship_parts.boat_crew_foredeck import AFT, FORE
    x = b.X(2.55)
    for s, suffix in ((1, "p"), (-1, "s")):
        y = s*b.Y(3.55)
        hatch = Access("engine_hatch_"+suffix, x, y, AFT, .98, .92, .16, 1.98)
        floor = AFT-hatch.depth
        hatch.build(parts, moves)
        room = S.box((x-.75, x+4.95), (y-.88, y+.88), (floor, AFT-.035))
        shown -= room + hatch.opening()
        coupling = diesel(parts, (x+2.63, y, floor), 1.08, s, facing=-1)
        # Reverse reduction box and return shaft in each narrow hull.
        exit_x = b.X(1.92)+5.08
        parts += [cyl("INPUT SHAFT", "steel", coupling, (exit_x, y, coupling[2]), .065),
                  box("V DRIVE", "gear", (.36, .51, .85), (exit_x, y, -.34), .035),
                  cyl("STERN GLAND", "steel", (exit_x, y, -.61), (exit_x, y, -.98), .108)]
        for t in (.69, 1.34, 1.99, 2.64, 3.29, 3.94, 4.59):
            parts.append(box("DECK BEAM", "walls", (.06, 1.76, .12), (x+t, y, AFT-.092), .004))
        parts.append(box("DAY TANK", "steel", (.70, .44, 1.03), (x+3.62, y+s*.61, floor+.515), .045))
        parts.append(cyl("FUEL FEED", "steel", (x+3.33, y+s*.43, floor+.6), (x+2.39, y+s*.43, floor+.6), .021))
        foundation(parts, b.X(1.35), s*(b.side(1.35, AFT)-.42), AFT, .97, .44)
    for u in (23.55, 24.13):
        parts += [box("TRANSFER BEAM", "walls", (.18, 8.00, .30), (b.X(u), 0, FORE-.16), .012)]
        for s in (-1, 1):
            parts.append(box("BOW KNEE", "steel", (1.10, .064, .50), (b.X(u), s*3.55, FORE-.26), .009))
    shown -= anchor_bed(parts, b.X(20.3), b.Y(2.05), FORE, .92)
    return shown


def pilot_seat(at, side):
    """The cab's suspension, adjusters, stitched seat and headrest at the bridge floor."""
    from ..vehicles.cab_inside import seats
    m = next(p for p in seats.MODULES if p.id == "comfort_seat")
    v = modular.values(m, {"armrest": "yes"}, dict(hand=side, hip_high=.565, back=.40, low_back=.39, foot=.21))
    remap = dict(hide_black="black", chassis="steel", bezel="black", belt_web="rubber",
                 grey="alu", trim="steel", bellows="rubber", red_hose="red", seat_blue="seat")
    result = []
    for p in m.make(v.at("full", False)).parts:
        p = p.moved(t=np.add(at, (-.14, 0, 0)), node="body")
        if p.name in ("TRACK RELEASE", "RELEASE GRIP"):
            # Keep the lever clear of the lower carriage in this fixed marine installation.
            p = p.moved(t=(.044, 0, 0))
        p.mat = remap.get(p.mat, p.mat)
        result.append(p)
    return result


def instruments(parts, x, y, z, width, count, h, d):
    """Radar range rings, heading line and returns on the actual sloping screens."""
    a = math.atan2(h*.32, d*.12)
    centre = np.array([x-d*.36, y, z+h*1.06])
    vertical = np.array([math.cos(a), 0., math.sin(a)])
    normal = np.array([-math.sin(a), 0., math.cos(a)])
    across = np.array([0., 1., 0.])
    for i in range(count):
        c = centre + across*width*((i+.5)/count-.5) + .019*normal
        for r in (.045, .088):
            parts.append(kit.tube("RADAR RANGE", "green", [c+r*(math.cos(t)*vertical+math.sin(t)*across)
                         for t in np.linspace(0, 2*math.pi, 40, endpoint=False)], .0013, 5, closed=True))
        parts.append(cyl("HEADING LINE", "white", c, c+.098*vertical+.021*across, .0017, 6))
        for j in range(8):
            p = c + .08*math.sin(i+3*j)*vertical + .092*math.cos(i+5*j)*across
            parts.append(cyl("RADAR TARGET", "signal", p, p+.008*across, .0027, 6))
