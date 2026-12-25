"""What a truck says (task 0883f; no Blender): name board, "Wide load" boards, red and white marker boards, orange plates, corner flags, mud
flaps. Sizes: an orange plate is 400 x 300 mm with a 15 mm black border (ADR 5.3.2.2.1); a marker board 423 x 423 mm, stripes of 100 mm at 45°.
Letters are straight bars and arcs of the app's own (``_kit.letters``), no font."""
from __future__ import annotations

import numpy as np

from ..kit import FRONT, join, plate, rbox, rounded, tube
from ..truck_frame import Field, Option, Thing
from . import _kit as K
from ._kit import BUILD, DUTY, LONG, OLD, SLOW, TOWN, Bench, S, back
from .lights import BOARD
from .roof import flag

NAMES = {"fresing": "FRESING", "nordwind": "NORDWIND", "goldstern": "GOLDSTERN", "langstrecke": "LANGSTRECKE"}
NAME = Field("text", "Text", (Option("fresing", "FRESING", 3), Option("nordwind", "NORDWIND", 1), Option("goldstern", "GOLDSTERN", 1), Option("langstrecke", "LANGSTRECKE", 1)))
WIDE = {"wide": ("WIDE LOAD",), "convoi": ("CONVOI", "EXCEPTIONNEL"), "schwer": ("SCHWERTRANSPORT",)}
WORDS = Field("text", "Text", (Option("wide", "Wide load", 3), Option("convoi", "Convoi exceptionnel", 2), Option("schwer", "Schwertransport", 2)))
CARRIED = "The board is for the days with a wide or long load: without one it is folded or covered"


def fit(text, w, h):
    """The letters' height at which ``text`` is at most ``w`` wide and ``h`` high."""
    return min(h, h * w / K.text_width(text, h))


def turned(parts):
    """The same looking back."""
    return [p.moved(np.diag([-1.0, -1.0, 1.0])) for p in parts]


def stripes(name, mat, w, h, x, thick=.0012, step=.10, lean=1):
    """Slanting stripes at 45 degrees on a board ``w`` x ``h`` in the plane x, clipped at its edge."""
    out = []
    for k in range(-int((w + h) / step) - 1, int((w + h) / step) + 2, 2):
        a, e = k * step * 1.4142, (k + 1) * step * 1.4142
        q = [(-w / 2, a), (w / 2, a + w), (w / 2, e + w), (-w / 2, e)]     # y, z: rising to the left
        for side, keep in ((-h / 2, 1), (h / 2, -1)):                  # cut off under and over the board
            r = []
            for i in range(len(q)):
                (y0, z0), (y1, z1) = q[i - 1], q[i]
                in0, in1 = (z0 - side) * keep >= 0, (z1 - side) * keep >= 0
                if in0 != in1:
                    t = (side - z0) / (z1 - z0)
                    r.append((y0 + t * (y1 - y0), side))
                if in1:
                    r.append((y1, z1))
            q = r
            if len(q) < 3:
                break
        if len(q) >= 3 and max(p[1] for p in q) - min(p[1] for p in q) > .004:
            q = [(lean * y, z) for y, z in q]
            out.append(plate(name, mat, q if lean > 0 else q[::-1], FRONT, x, x + thick))
    return [join(out)] if out else []


def sign(b, W, H, rows, mat, ink, x=0.0, z=0.0, name="SIGN", border=0.0, lit="", depth=.012, level=None):
    """A board W x H whose face looks forward at ``x``: a panel with a folded rim (or a lit box), a border, rows of letters."""
    v = b.v
    out = []
    o = rounded([(-W / 2, z - H / 2), (W / 2, z - H / 2), (W / 2, z + H / 2), (-W / 2, z + H / 2)], min(.02, H * .12), v.pick(4, 1, 1))
    if lit:
        out += [plate(name + " BOX", "black", o, FRONT, x - depth, x - .006, .004 if v.close else 0)]
        i = rounded([(-W / 2 + .012, z - H / 2 + .012), (W / 2 - .012, z - H / 2 + .012), (W / 2 - .012, z + H / 2 - .012), (-W / 2 + .012, z + H / 2 - .012)], min(.014, H * .1), v.pick(4, 1, 1))
        out.append(K.tagged(plate(name + " FACE", mat, i, FRONT, x - .010, x, .002 if v.close else 0), lit, "face"))
        if v.near:                                                     # the frame that holds the face
            out.append(plate(name + " FRAME", "alu", o, FRONT, x - .006, x + .002, .0015 if v.close else 0, holes=[i]))
    else:
        out.append(plate(name, mat, o, FRONT, x - depth, x, min(.002, depth * .2) if v.close else 0))
        if border and v.near:
            i = rounded([(-W / 2 + border, z - H / 2 + border), (W / 2 - border, z - H / 2 + border), (W / 2 - border, z + H / 2 - border), (-W / 2 + border, z + H / 2 - border)], .006, v.pick(3, 1, 1))
            out.append(plate(name + " BORDER", ink, o, FRONT, x - .001, x + .0012, holes=[i]))
    if v.near and rows:
        n = len(rows)
        h = min(fit(t, W - .10, (H - .05) / n * (.84 if n == 1 else .70)) for t in rows)
        for k, t in enumerate(rows):
            out += K.letters(name + " LETTERS", ink, t, h, (x + .0002, 0, z + ((n - 1) / 2 - k) * h * 1.32), near=v.close)
    return out


# --------------------------------------------------------------------------------------------- on the roof and at the front
def name_board(v):
    """The driver's name board over the windscreen: a lit box, or a plain panel, on two feet."""
    b = Bench(v)
    W, H = min(1.55, 2 * v.half - .30), .235
    lit = v.light == "lit"
    z = .055 + H / 2
    if v.light == "letters":                                           # bright letters of their own on a rail
        t = NAMES[v.text]
        h = fit(t, W, .17)
        b.rail("NAME RAIL", "stainless", [(0, -W / 2 - .03, .045), (0, W / 2 + .03, .045)], .011, 10)
        if v.near:
            b.add(*[p for p in K.letters("NAME LETTERS", "stainless", t, h, (-.012, 0, .056 + h / 2), .024, .23, near=v.close)])
    else:
        b.add(*sign(b, W, H, (NAMES[v.text],), "lens_white" if lit else "body", "dark" if lit else "plate_white", .03, z, "NAME BOARD", lit="name_board" if lit else "", depth=.085 if lit else .010))
        if not lit and v.near:                                         # folded back at the top and the foot, so it stands stiff
            b.add(*[rbox("NAME BOARD FOLD", "body", (.035, W - .03, .003), (.010, 0, z + s * (H / 2 - .004)), 0, 0) for s in (1, -1)])
    if lit:
        b.lamps.append(K.Lamp("name_board", "front_position", (.034, 0.0, z), (1.0, 0, 0), W - .03, H - .03, round=False))
    if v.near:
        for y in (-W * .36, W * .36):
            f = back(v.bend, abs(y)) - .012
            b.add(rbox("NAME BOARD FOOT", "black", (.075, .040, .008), (.0, y, f + .008), .002, v.pick(1, 0, 0)), rbox("NAME BOARD FOOT", "black", (.006, .036, .10), (-.052 if lit else .014, y, f + .055), .001, v.pick(1, 0, 0)),
                  tube("NAME BOARD STAY", "stainless", [(-.17, y, back(v.bend, abs(y)) - .005), (-.05 if lit else .012, y, z + .02)], .006, v.pick(10, 4, 3)))
            if v.close:
                b.add(S.bolts("NAME BOARD BOLT", "steel", [(q, y, f + .012) for q in (-.020, .024)], (0, 0, 1), .010, .006))
        if v.close and lit:
            b.add(S.hose("NAME BOARD WIRE", "rubber", [(-.05, .12, z - .06), (-.075, .13, .04), (-.09, .13, back(v.bend, .13) - .01)], .0045, 6, 4))
    return b.done()


def wide_board(where):
    def make(v):
        """The board that announces a wide load: yellow with black letters and a red edge, on brackets."""
        b = Bench(v)
        rows = WIDE[v.text]
        W, H = (1.40, .33) if where != "front" else (1.30, .32)
        if v.text == "convoi":
            H += .07
        z = .06 + H / 2 if where == "roof" else (0.0 if where == "front" else -.02)
        x = {"roof": .02, "front": .055, "rear": .05}[where]
        P = sign(b, W, H, rows, "yellow_hose", "dark", x, z, "WIDE LOAD BOARD", depth=.012)
        if v.near:
            o = [(-W / 2, z - H / 2), (W / 2, z - H / 2), (W / 2, z + H / 2), (-W / 2, z + H / 2)]
            i = [(-W / 2 + .022, z - H / 2 + .022), (W / 2 - .022, z - H / 2 + .022), (W / 2 - .022, z + H / 2 - .022), (-W / 2 + .022, z + H / 2 - .022)]
            P.append(plate("WIDE LOAD BOARD EDGE", "lens_red", rounded(o, .02, 3), FRONT, x - .001, x + .0013, holes=[rounded(i, .012, 3)]))
            for y in (-W * .33, W * .33):
                if where == "roof":
                    f = back(v.bend, abs(y)) - .012
                    P += [rbox("BOARD FOOT", "black", (.07, .05, .008), (0, y, f + .008), .002, v.pick(1, 0, 0)), rbox("BOARD POST", "alu", (.022, .040, H * .9), (x - .023, y, .045 + H * .45), .002, v.pick(1, 0, 0)), tube("BOARD STAY", "alu", [(-.24, y, back(v.bend, abs(y)) - .005), (x - .03, y, z + H * .3)], .009, v.pick(10, 4, 3))]
                else:
                    P += [rbox("BOARD POST", "alu", (.022, .040, H + .03), (x - .023, y, z), .002, v.pick(1, 0, 0)), rbox("BOARD ARM", "black", (.05 + x, .036, .030), ((x - .05) / 2 - .02, y, z + H * .22), .002, v.pick(1, 0, 0))]
                if v.close:
                    P.append(S.bolts("BOARD BOLT", "stainless", [(x + .001, y, z + q * H * .36) for q in (-1, 1)], (1, 0, 0), .012, .005))
        b.add(*(turned(P) if where == "rear" else P))
        return b.done()
    return make


def marker_boards(v):
    """Red and white boards at both sides of the front, each folding away on a hinged arm."""
    b = Bench(v)
    a = .423
    y0 = min(v.half, 1.10) - .22
    P = [plate("MARKER BOARD", "plate_white", rounded([(-a / 2, -a / 2), (a / 2, -a / 2), (a / 2, a / 2), (-a / 2, a / 2)], .012, v.pick(3, 1, 1)), FRONT, -.012, 0, .002 if v.close else 0)]
    if v.near:
        P += stripes("MARKER STRIPE", "lens_red", a - .004, a - .004, -.0002)
        P += [rbox("MARKER BOARD RAIL", "alu", (.020, a * .94, .030), (-.022, 0, z), .002, v.pick(1, 0, 0)) for z in (-.11, .11)]
        P += [tube("MARKER BOARD HINGE", "steel", [(-.045, -a / 2 + .04, -.15), (-.045, -a / 2 + .04, .15)], .011, v.pick(12, 5, 3)), rbox("MARKER BOARD ARM", "steel", (.13, .045, .036), (-.11, -a / 2 + .04, -.10), .003, v.pick(1, 0, 0)), rbox("MARKER BOARD ARM", "steel", (.13, .045, .036), (-.11, -a / 2 + .04, .10), .003, v.pick(1, 0, 0))]
    else:
        P += stripes("MARKER STRIPE", "lens_red", a - .004, a - .004, 0, step=.14)
    if v.close:
        P += [S.bolts("MARKER BOARD BOLT", "stainless", [(.001, y, z) for y in (-.15, .15) for z in (-.11, .11)], (1, 0, 0), .011, .004)]
    x = .10 + back(v.bend, y0) * .4
    b.pair([p.moved(t=(x, y0, 0)) for p in P])
    return b.done()


def orange(where):
    def make(v):
        """The orange plate of dangerous goods in its folding holder: plain, or with the numbers of what is in the tank."""
        b = Bench(v)
        rows = {"plain": (), "petrol": ("33", "1203"), "diesel": ("30", "1202")}[v.number]
        W, H = .40, .30
        P = sign(b, W, H, (), "orange_plate", "dark", .0, 0, "ORANGE PLATE", border=.015, depth=.0025)
        if v.near and rows:
            P.append(rbox("ORANGE PLATE LINE", "dark", (.0012, W - .02, .012), (.0006, 0, 0), 0, 0))
            for t, z in zip(rows, (.071, -.071)):
                P += K.letters("ORANGE PLATE NUMBER", "dark", t, .100, (.0002, 0, z), .0012, stroke=.15, near=v.close)
        if v.near:
            P += [rbox("PLATE HOLDER", "steel", (.004, W + .012, .034), (-.006, 0, z), 0, 0) for z in (-.135, .135)] + [rbox("PLATE HOLDER EDGE", "steel", (.010, W + .012, .003), (-.001, 0, z), 0, 0) for z in (-.1525, .1525)]
            P += [tube("PLATE HINGE", "steel", [(-.010, -W / 2, 0), (-.010, W / 2, 0)], .005, v.pick(10, 4, 3)), rbox("PLATE BRACKET", "black", (.055, .05, .05), (-.036, -.12, 0), .004, v.pick(1, 0, 0)), rbox("PLATE BRACKET", "black", (.055, .05, .05), (-.036, .12, 0), .004, v.pick(1, 0, 0))]
        if v.close:
            P += [S.bolts("PLATE BOLT", "stainless", [(-.004, y, z) for y in (-.19, .19) for z in (-.135, .135)], (1, 0, 0), .008, .004), rbox("PLATE LATCH", "stainless", (.006, .018, .040), (.002, W / 2 - .012, .150), .002, 1)]
        if where == "front":
            x, y = .068 + back(v.bend, .30), -.38
            b.add(*[p.moved(t=(x, y, 0)) for p in P])
        else:
            y, z = -.36, .04
            Q = [p.moved(t=(.07, 0, 0)) for p in P]
            b.add(*[p.moved(t=(0, y, z)) for p in turned(Q)])
            if v.near:
                b.add(rbox("PLATE ARM", "chassis", (.05, .30, .05), (-.01, y + .20, z - .10), .004, v.pick(1, 0, 0)))
        return b.done()
    return make


def corner_flags(v):
    """Two red flags at the bumper's corners, for a wide load."""
    b = Bench(v)
    y = v.half - .05
    x = back(v.bend, y - .15) + .09
    st = {"red": ("lens_red",), "orange": ("orange_plate",)}[v.colour]
    for s in (1, -1):
        if v.near:
            b.add(rbox("FLAG HOLDER", "steel", (.09, .040, .006), (x - .035, s * y, -.10), .001, v.pick(1, 0, 0)), S.turned("FLAG SOCKET", "steel", [(0, -.06), (.015, -.06), (.015, .05), (.009, .05), (0, .049)], (x, s * y, -.09), (x, s * y, 1), v.pick(14, 6, 4)))
        k = len(b.out)
        flag(b, 0.0, 0.0, 0.0, st, .30, .30, .5 * s, .60)
        b.out[k:] = [p.moved(K.rz(90 * s), (x, s * y, -.06)) for p in b.out[k:]]      # spread before the corner, to be seen from the front
    return b.done()


# --------------------------------------------------------------------------------------------- along the truck and at the rear
def mud_flaps(v):
    """Wide flaps behind the last wheels on a spring-steel holder: plain, with a bright weight at the foot, a stripe or a print."""
    b = Bench(v)
    x = min(v.axles_x) - v.tyre_r - .155
    z1, z0, w = -.055, .20 - v.frame_z, .60
    yc, zc, H = .90, (z1 + z0) / 2, z1 - z0
    P = [rbox("MUD FLAP", "rubber", (.008, w, H), (x, 0, zc), .002, v.pick(1, 0, 0))]
    if v.near:
        P += [rbox("MUD FLAP CLAMP", "stainless", (.005, w, .045), (x - .0065, 0, z1 - .026), .001, v.pick(1, 0, 0)), rbox("MUD FLAP CLAMP", "steel", (.005, w, .045), (x + .0065, 0, z1 - .026), .001, v.pick(1, 0, 0))]
        if v.print == "weight":
            P.append(plate("MUD FLAP WEIGHT", "stainless", rounded([(-w / 2 + .01, z0 + .008), (w / 2 - .01, z0 + .008), (w / 2 - .01, z0 + .115), (-w / 2 + .01, z0 + .115)], .012, v.pick(4, 1, 1)), FRONT, x - .0085, x - .004, .001 if v.close else 0))
        if v.print == "stripe":
            P += [rbox("MUD FLAP STRIPE", m, (.001, w - .03, .045), (x - .0044, 0, z0 + .06 + k * .055), 0, 0) for k, m in enumerate(("lens_red", "plate_white", "lens_red"))]
        if v.print == "name":
            t = "FRESING"
            P += [p.moved(np.diag([-1.0, -1.0, 1.0])).moved(t=(x - .0044, 0, z0 + .20)) for p in K.letters("MUD FLAP PRINT", "plate_white", t, fit(t, w - .08, .13), thick=.0008, near=v.close)]
            P.append(rbox("MUD FLAP PRINT", "lens_red", (.001, w - .08, .010), (x - .0044, 0, z0 + .105), 0, 0))
    if v.close:
        P.append(S.bolts("MUD FLAP BOLT", "steel", [(x - .009, y, z1 - .026) for y in np.linspace(-w / 2 + .05, w / 2 - .05, 5)], (-1, 0, 0), .013, .007))
        P += [rbox("MUD FLAP RIB", "rubber", (.004, .010, H * .42), (x - .0055, y, z1 - .06 - H * .21), .001, 0) for y in np.arange(-w / 2 + .05, w / 2 - .02, .05)]
    b.add(*[p.moved(t=(0, s * yc, 0)) for s in (1, -1) for p in P])      # not mirrored: the print reads the same on both
    if v.near:                                                         # its arm from the frame
        b.pair([tube("MUD FLAP ARM", "chassis", [(x + .025, .40, z1 - .012), (x + .025, 1.17, z1 - .012)], .017, v.pick(14, 5, 4)), rbox("MUD FLAP ARM PLATE", "chassis", (.10, .010, .10), (x + .025, .405, z1 - .012), .003, v.pick(1, 0, 0))])
    return b.done()


def warning_plates(v):
    """The long red and yellow plates of a heavy truck at the rear (UN R70), one a side."""
    b = Bench(v)
    W, H = .565, .132
    P = [rbox("HEAVY PLATE", "yellow_hose", (.0025, W, H), (0, 0, 0), .0008, v.pick(1, 0, 0))]
    if v.near:
        P += stripes("HEAVY PLATE STRIPE", "lens_red", W - .006, H - .006, .0012, .0008, .100)
        P += [rbox("HEAVY PLATE RAIL", "steel", (.018, W * .9, .030), (-.011, 0, 0), .002, v.pick(1, 0, 0)), rbox("HEAVY PLATE ARM", "chassis", (.09, .04, .03), (-.05, -.20, 0), .002, v.pick(1, 0, 0))]
    if v.close:
        P.append(S.bolts("HEAVY PLATE RIVET", "alu", [(.0012, y, z) for y in (-.265, 0, .265) for z in (-.045, .045)], (1, 0, 0), .006, .002))
    z = -.10
    Q = [p.moved(t=(.05, .83, z)) for p in P]
    b.pair([p.moved(np.diag([-1.0, 1.0, 1.0])) for p in Q])             # they look back
    return b.done()


ORANGE = Field("number", "Numbers", (Option("plain", "Plain", 3), Option("petrol", "33 / 1203, petrol", 2), Option("diesel", "30 / 1202, diesel", 2)))
FUEL = ("fuel",)
MODULES = (
    Thing("name_board", "Name board", name_board, weight=1.5, where="roof", mount="roof_front", asks=("half", "bend"), fields=(NAME, Field("light", "Board", (Option("lit", "Lit", 4), Option("plain", "Plain", 2), Option("letters", "Bright letters", 2)))), high=lambda v: .31,
          area=lambda v: ((-.80, .80, -.10, .09),), show=lambda v: BOARD if v.light == "lit" else "", types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "steel")),
    Thing("wide_roof", "“Wide load” board on the roof", wide_board("roof"), weight=.6, where="roof", mount="roof_front", asks=("bend",), fields=(WORDS,), gives=("marks",), high=lambda v: .48 if v.text == "convoi" else .40, area=lambda v: ((-.72, .72, -.12, .08),), show=CARRIED, types=(*LONG, "site"), uses=("heavy", "wind_parts", "cable")),
    Thing("wide_front", "“Wide load” board at the front", wide_board("front"), weight=.6, where="front", mount="grille", fields=(WORDS,), gives=("marks",), room=lambda v: .07, area=lambda v: ((-.67, .67, -.21, .21),), show=CARRIED, types=(*LONG, "site"), uses=("heavy", "wind_parts", "cable")),
    Thing("boards_front", "Marker boards", marker_boards, version=2, weight=.6, where="front", mount="grille", gives=("marks",), asks=("half", "bend"), area=lambda v: ((-v.half, -v.half + .44, -.22, .22), (v.half - .44, v.half, -.22, .22)), room=lambda v: .11, show=CARRIED, types=(*LONG, "site"), uses=SLOW),
    Thing("orange_front", "Orange plate at the front", orange("front"), weight=.6, where="front", mount="bumper", asks=("bend",), fields=(ORANGE,), room=lambda v: .08, area=lambda v: ((-.59, -.17, -.17, .17),), types=(*LONG, *TOWN, "site"), uses=FUEL),
    Thing("corner_flags", "Flags on the bumper's corners", corner_flags, weight=.4, where="front", mount="front", asks=("half", "bend"), fields=(Field("colour", "Colour", (Option("red", "Red", 2), Option("orange", "Orange", 1))),), layer=1, area=lambda v: ((-v.half, -v.half + .40, -.16, .56), (v.half - .40, v.half, -.16, .56)), show=CARRIED, types=(*LONG, "site"), uses=SLOW),
    Thing("mud_flaps", "Wide mud flaps", mud_flaps, weight=1.5, where="along", asks=("axles_x", "tyre_r", "frame_z"), fields=(Field("print", "Print", (Option("plain", "Plain", 4), Option("weight", "Bright weight", 2), Option("stripe", "Red and white stripes", 1), Option("name", "Name", 2))),), slots=("flaps",), types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "steel")),
    Thing("orange_rear", "Orange plate at the rear", orange("rear"), weight=.6, where="rear", fields=(ORANGE,), slots=("orange", "boards"), room=lambda v: .08, types=(*LONG, *TOWN, "site"), uses=FUEL),
    Thing("heavy_plates", "Red and yellow plates", warning_plates, weight=1.5, where="rear", slots=("plates",), room=lambda v: .06, types=(), uses=(*BUILD, *DUTY)),
    Thing("wide_rear", "“Wide load” board at the rear", wide_board("rear"), weight=.6, where="rear", fields=(WORDS,), slots=("boards",), gives=("marks",), room=lambda v: .06, show=CARRIED, types=(*LONG, "site"), uses=("heavy", "wind_parts", "cable")),
)
