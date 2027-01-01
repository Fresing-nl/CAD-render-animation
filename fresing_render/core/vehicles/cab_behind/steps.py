"""1017c2. The frame-side support stays when the step and the cab come off."""
from ..kit import Model, rbox, tube, plate, SIDE, rect
from .fittings import families, fastener, materials


def toes(v):
    top = max(z for x, z in v.outline) - .042
    back = -max(d for z, d, t in v.treads) - .014
    half = v.deep / 2 - (.099 if v.open_steps else .052)
    if v.open_steps:
        back = -v.wide + .061

    return tuple((x, back-.052, top-.014) for x in (-half, half))


def make(v):
    style, metal, bright = materials(v)
    parts = []
    half, toe, height = toes(v)[1]
    back, top = toe+.052, height+.014

    def box(name, mat, at, size, r=.002):
        parts.append(rbox(name, mat, size, at, r, 1))

    for x in (-half, half):
        # The cleats turn in behind the recess. The lower return stiffens the bearer.
        box("HANGER SEAT", "chassis", (x, back - .027, top - .011), (.041, .045, .008))
        box("HANGER TOE", "steel", (x, back - .047, top - .014), (.041, .010, .025))
        fastener(parts, "FRAME", (x, back - .052, top - .014), (0, -1, 0))
        box("STEP HANGER", metal, (x, back, (top + .012) / 2), (.033, .018, top - .012))
        for s in (-1, 1):
            box("HANGER FOLD", bright, (x + .015 * s, back - .014, (top + .012) / 2), (.003, .012, top - .012))
        for z in (.023, top - .011):
            fastener(parts, "HANGER", (x, back - .009, z), (0, -1, 0))
        for z, depth, thickness in v.treads:
            foot = z - thickness
            if v.open_steps:
                box("BOARD ANGLE", "zinc", (x, back + .032, foot - .005), (.038, .074, .008))
            # The shallowest wells have only 2 mm below the tread. Carry these by their side, at the rear edge.
            h = min(.019, foot - .006)
            if h >= .006:
                end = -.037
                box("STEP BEARER", metal, (x, (end + back) / 2, foot - h / 2), (.028, end - back, h))
                box("BEARER WEB", "steel", (x, back + .017, foot + .007), (.026, .024, .016))
                for y in (-.060, -.174):
                    fastener(parts, "TREAD", (x, y, foot - h), (0, 0, -1))
            else:
                box("TREAD CLEAT", metal, (x, back + .014, foot + .010), (.032, .022, .017))
            box("TREAD TAB", bright, (x, back + .022, z - .012), (.033, .028, .016))
    box("RISER TIE", metal, (0, back, top - .010), (2 * half, .012, .018))
    if not v.open_steps:
        # Supply from the inboard connector to the rear of the existing recess lens.
        z = top - .008
        box("STEP CONNECTOR", "case_black", (-half, back - .020, z), (.030, .022, .026))
        box("LAMP BACK", "black", (0, -.098, top + .009), (.081, .044, .017))
        box("STEP LIGHT", "lens_white", (0, -.092, top - .003), (.051, .027, .008))
        box("LAMP LIP", bright, (0, -.076, top + .006), (.081, .004, .011))
        # Folded shelf behind the lens, joined to the hanger at both corners.
        for x in (-.033, .033):
            box("LAMP BRACKET", metal, (x, (back - .094) / 2, top - .002), (.014, -.094 - back, .006))
            fastener(parts, "LAMP", (x, -.107, top - .005), (0, 0, -1))
        box("LAMP TERMINAL", "case_black", (0, -.122, top + .006), (.028, .014, .014))
        parts.append(tube("STEP LIGHT WIRE", "hose", [(-half, back - .022, z), (-half * .65, back - .030, z - .005),
                                                      (-.015, back - .025, z - .022),
                                                      (0, back + .025, z - .012), (0, -.145, z - .010),
                                                      (0, -.126, top + .006)], .003, 9, spline=4))
        box("STEP CABLE CLIP", "case_yellow", (0, back + .012, z - .010), (.016, .034, .014))
    if style != "work" and 2 * half > .14:
        o = rect(-half + .014, .014, half - .014, top - .019, .009, 3)
        # Taper the louvres so successive holes have no coincident lines.
        cuts = [rect(-half + .033 + i * .002, .029 + i * .039, half - .033 - i * .002, .048 + i * .039, .008, 4)
                for i in range(int((top - .058) / .039))]
        parts.append(plate("STEP SPLASH GUARD", "rubber" if style == "comfort" else bright, o, SIDE,
                           back - .006, back - .002, holes=cuts))
        for i in range(len(cuts)):
            box("LOUVRE LIP", bright, (0, back - .009, .048 + i * .039), (2 * (half - .041 - i * .002), .008, .003))
    if style == "show":
        box("BRIGHT RISER EDGE", "chrome", (0, back - .008, top - .010), (2 * half, .004, .011))
    return Model(parts)


MODULES = families("behind_steps", make, ("outline", "treads", "open_steps"))
