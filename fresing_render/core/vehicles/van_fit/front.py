"""At a van's front (task 0887f): tubes and guards, driving lamps, flashing lamps in the grille, the orange plate. Drawn from the middle of the bumper
(x = 0 its nose, z = 0 0.55 m above the road) or of the grille."""
from __future__ import annotations

from ..van_frame import Field, Option, Thing
from ._fit import FINISH, METAL, Fit, flasher, lamp, letters, nose

R48 = "With these a van has more than four main beams or too much light: on the road they stay off (UN R48 6.1)"


def lamps(name, *o):
    return Field("lamps", "Lamps on it", tuple(Option(i, l, w) for i, l, w in o))


NONE, TWO, FOUR = ("none", "None", 4), ("two", "Two", 3), ("four", "Four", 1)
SURE = Field("shape", "Lamps", (Option("round", "Round", 3), Option("led", "LED", 2)))


def shine(b, ys, x, z, foot, shape, r=.085):
    for k, y in enumerate(ys):
        side = "L" if y > 0 else "R"
        name = f"spot_{1 if abs(y) < .3 else 2}.{side}"
        if shape == "led":
            lamp(b, name, "main", (x, y, z), .150, .085, cells=(6, 3) if b.close else (0, 0), foot=foot, mat="white_lamp" if b.near else "reflector", stem="DRIVING LAMP")
        else:
            lamp(b, name, "main", (x, y, z), 2 * r, 2 * r, mat="white_lamp" if b.near else "reflector", round_=True, foot=foot, stem="DRIVING LAMP")


def arms(b, mat, y, x, z, to=-.16):
    """What holds it: a plate that goes back under the bumper."""
    for s in (1, -1):
        b.box("BAR ARM", mat if mat != "stainless" else "black", (x - to, .008, .070), ((x + to) / 2, s * y, z), .002)


def low(v):
    b, m = Fit(v), METAL[v.finish]
    x, z = .050, -.255
    P = [(-.17, .80, z + .05), (-.10, .785, z + .02), (-.02, .72, z), (x - .012, .58, z), (x, .38, z), (x, 0, z)]
    b.pipe("LOW BAR", m, P + [(a, -c, e) for a, c, e in P[-2::-1]], .030, 18, 5, lod=0)
    arms(b, m, .42, x, z - .004, -.18)
    if v.lamps == "two":
        shine(b, (.30, -.30), x + .010, z + .135, .030, v.shape, .072)
    return b.done()


def middle(v):
    """A hoop before the grille on two feet, a tube across, lamps on it. The number plate stays free between tube and slotted plate."""
    b, m = Fit(v), METAL[v.finish]
    x, z0, z1 = .075, -.250, .390
    P = [(-.13, .43, z0), (x - .03, .43, z0 + .005), (x, .43, z0 + .06), (x + .005, .43, z0 + .30), (x - .005, .425, z1 - .12), (x - .015, .385, z1 - .030), (x - .018, .30, z1), (x - .018, 0, z1)]
    b.pipe("BULL BAR", m, P + [(a, -c, e) for a, c, e in P[-2::-1]], .030, 18, 4, lod=0)
    b.pipe("BULL BAR", m, [(x + .004, .43, .100), (x + .004, -.43, .100)], .021, 14, lod=0)
    b.pipe("BULL BAR", m, [(x - .01, .43, -.185), (x - .01, -.43, -.185)], .021, 14)
    b.box("BAR PLATE", m, (.005, .50, .11), (x + .004, 0, -.130), .002, lod=1)
    if b.close:
        for k in range(-3, 4):
            b.box("BAR PLATE", "dark", (.006, .038, .066), (x + .0045, .064 * k, -.130), .0)
        for s in (1, -1):
            for q in (.100, -.185):
                b.can("BAR COLLAR", m, .036, .030, (x - .001, s * .43, q - .015), 16)
    arms(b, m, .40, x - .03, z0, -.20)
    n = {"none": (), "two": (.215, -.215), "four": (.305, .105, -.105, -.305)}[v.lamps]
    r = .090 if v.lamps == "two" else .078
    shine(b, n, x + .040, .100 + .021 + r + .028, .020, v.shape, r)
    return b.done()


def guard(v):
    """The whole front: a plated bumper with a winch in it, hoops round the lamps, a skid plate."""
    b, m = Fit(v), METAL[v.finish]
    x = .115
    # the plated bumper, folded in five
    from ..kit import bar
    P = [(-.36, .985, -.05), (-.10, .955, -.05), (x - .03, .72, -.05), (x, .46, -.05), (x, -.46, -.05), (x - .03, -.72, -.05), (-.10, -.955, -.05), (-.36, -.985, -.05)]
    U = [(0, 1, 0), (.35, .9, 0), (.8, .5, 0), (1, .05, 0), (1, -.05, 0), (.8, -.5, 0), (.35, -.9, 0), (0, -1, 0)]
    b.add(bar("GUARD", m, P, [(.0, -.125), (.012, -.125), (.030, -.075), (.030, .085), (.010, .115), (-.10, .115), (-.10, .105), (0, .105)] if v.near else [(0, -.125), (.030, -.075), (.010, .115)], U, angle=25))
    b.box("SKID PLATE", "alu", (.20, .80, .006), (x - .11, 0, -.235), .002)
    if v.near:
        b.add(*[p.moved(t=(x - .012, 0, -.20)) for p in [_skid(m)]])
    # the winch behind its opening: rollers, a rope, a hook
    b.box("WINCH OPENING", "dark", (.006, .30, .085), (x + .030, 0, -.045), 0)
    for s in (1, -1):
        b.can("WINCH ROLLER", "steel", .013, .085, (x + .045, s * .105, -.0875), 14, lod=2)
        b.box("TOW EYE", "bin_red", (.070, .016, .060), (x + .055, s * .36, -.10), .006, 2)
        if b.close:
            b.can("TOW EYE", "dark", .015, .018, (x + .065, s * .36 - .009, -.10), 14, "y")
    b.pipe("WINCH ROLLER", "steel", [(x + .046, .10, .005), (x + .046, -.10, .005)], .012, 12, lod=2)
    b.pipe("WINCH ROLLER", "steel", [(x + .046, .10, -.095), (x + .046, -.10, -.095)], .012, 12, lod=2)
    b.pipe("WINCH HOOK", "bin_red", [(x + .050, .0, -.045), (x + .085, .0, -.055), (x + .100, .0, -.085), (x + .080, .0, -.105), (x + .062, 0, -.090)], .009, 8, 3, lod=2)
    # hoops
    P = [(x - .015, .47, .06), (x + .010, .47, .22), (x - .010, .45, .40), (x - .030, .37, .455), (x - .030, 0, .460)]
    b.pipe("GUARD HOOP", m, P + [(a, -c, e) for a, c, e in P[-2::-1]], .027, 16, 4, lod=0)
    b.pipe("GUARD HOOP", m, [(x + .010, .47, .235), (x + .010, -.47, .235)], .020, 12)
    for s in (1, -1):
        b.pipe("GUARD HOOP", m, [(x - .03, s * .47, .385), (x - .06, s * .62, .375), (x - .16, s * .79, .340), (x - .26, s * .90, .26), (x - .285, s * .92, .16), (x - .270, s * .915, .06)], .021, 14, 4, lod=1)
        b.pipe("GUARD HOOP", m, [(x + .005, s * .235, .235), (x - .028, s * .235, .455)], .015, 10, lod=2)
        b.box("GUARD ARM", "black", (.34, .012, .14), (x - .27, s * .50, -.06), .002)
    n = {"none": (), "two": (.21, -.21), "four": (.335, .115, -.115, -.335)}[v.lamps]
    r = .090 if v.lamps == "two" else .080
    shine(b, n, x + .060, .078 + r + .018, .018, v.shape, r)
    return b.done()


def _skid(m):
    from ..kit import plate, FRONT
    out = [(-.42, .02), (.42, .02), (.34, -.055), (-.34, -.055)]
    return plate("SKID PLATE", "alu", out, FRONT, -.004, .004, holes=[[(s * .20 - .09, -.03), (s * .20 + .09, -.03), (s * .20 + .09, -.005), (s * .20 - .09, -.005)] for s in (1, -1)])


def spots(v):
    """Two flat LED lamps in front of the grille's bars."""
    b = Fit(v)
    for s, q in ((.20, "L"), (-.20, "R")):
        lamp(b, f"grille.{q}", "main", (.060, s, 0), .290, .038, cells=(12, 1) if b.close else (4, 1), foot=0, mat="white_lamp" if v.near else "reflector", stem="GRILLE LAMP")
        b.box("LAMP BRACKET", "black", (.055, .020, .012), (.015, s, -.005), 0)
    return b.done()


def flash(v):
    b = Fit(v)
    for s, q in ((.33, "L"), (-.33, "R")):
        flasher(b, f"flash_front.{q}", (.050, s, .045), 0, .125, .030)
        b.box("FLASHER FOOT", "black", (.060, .040, .010), (.010, s, .025), 0)
    return b.done()


def orange(v):
    """The orange plate of a load of dangerous goods."""
    b, y = Fit(v), -.36
    x = -nose(.36) + .020
    b.box("WARNING PLATE", "black", (.004, .310, .130), (x, y, .015), .002, lod=0)
    b.box("WARNING PLATE", "orange_plate", (.002, .296, .116), (x + .0025, y, .015), 0, lod=0)
    for s in (1, -1):
        b.can("BOLT", "steel", .007, .004, (x + .003, y + s * .125, .015), 8, "x", lod=2)
    return b.done()


def _road(v):
    return R48 if v.lamps in ("two", "four") else ""


MODULES = (
    Thing("bar_low", "Low tube under the bumper", low, weight=2, where="front", mount="bumper", slots=("bar",), room=lambda v: .10, fields=(FINISH, lamps("low", NONE, TWO), SURE), mass=.012, road=_road),
    Thing("bar", "Tube before the grille", middle, weight=2, where="front", mount="bumper", slots=("bar", "over"), room=lambda v: .16, fields=(FINISH, lamps("bar", TWO, NONE, FOUR), SURE), mass=.022, road=_road),
    Thing("guard", "Full guard with winch", guard, weight=.8, where="front", mount="bumper", slots=("bar", "over"), room=lambda v: .22, fields=(Field("finish", "Finish", (Option("black", "Black", 4), Option("body", "Body colour", 1), Option("polished", "Polished", .5))),
          lamps("guard", TWO, NONE, FOUR), SURE), mass=.085, needs=(("four", "The full guard is made for a van with four-wheel drive"),), road=_road),
    Thing("spots", "Driving lamps in the grille", spots, weight=1, where="front", mount="grille", slots=("spots", "over"), room=lambda v: .02, mass=.003, road=lambda v: R48),
    Thing("flash_front", "Flashing lamps in the grille", flash, weight=1, where="front", mount="grille", slots=("flash",), room=lambda v: .01, mass=.001,
          road=lambda v: "On the road only the indicators and the hazard lamps may flash (UN R48 5.9); these are for work"),
    Thing("orange_front", "Orange plate, dangerous goods", orange, weight=.4, where="front", mount="bumper", slots=("plate",), room=lambda v: .01, mass=.001),
)
