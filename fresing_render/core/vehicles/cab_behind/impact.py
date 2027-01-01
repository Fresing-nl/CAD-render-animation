"""A boxed crossmember on two irons, separate low guard and tow eyes."""
import numpy as np

from .. import kit
from ._front import Assembly, finish, groups


def shoes(v):
    """Rear fastening faces, including the short channel's two cleats."""
    if v.high < .24:
        return ((-.132, .312, v.high/2),)
    z = min(.224, v.high*.29)
    inset = .216 if v.intake_low < z+.04 else .168
    x = float(np.interp(.425, *zip(*v.front))) - inset
    return ((x-.106, .425, z),)


def make(v, grade):
    a = Assembly()
    metal = finish(v, grade)
    if v.high < .24:
        # A steel channel is itself the guard. Fit a web into its middle,
        # between the existing two towing irons.
        z = v.high/2
        a.box("CHANNEL DOUBLER", metal, (-.098, 0, z), (.012, .64, .102))
        for sign in (-1, 1):
            a.box("CHANNEL CLEAT", "chassis", (-.118, sign*.312, z), (.028, .046, .111))
            for dz in (-.033, .033):
                a.bolt((-.092, sign*.304, z+dz))
        for i in range(-grade-1, grade+2):
            a.box("CHANNEL RIB", "steel", (-.119, i*.076, z), (.030, .006, .093))
        return a.model()
    w = min(.80, v.wide/2-.18)
    z = min(.224, v.high*.29)
    guard = .077
    # The pressed face follows the bumper bow, inset from the cover and plate.
    ys, offsets = zip(*v.front)
    line = np.linspace(-w, w, 17)
    inset = .216 if v.intake_low < z+.04 else .168
    depth = np.interp(line, ys, offsets) - inset
    path = [(x, y, z) for x, y in zip(depth, line)]
    section = [(-.042, -.04), (.029, -.04), (.042, -.027), (.042, .027), (.029, .04), (-.042, .04)]
    a.parts.append(kit.bar("IMPACT BEAM", metal, path, section, (1., 0., 0.)))
    if not v.skid:
        a.box("UNDERRUN MEMBER", "chassis", (-.236, 0, guard), (.067, w*2, .120), .006)
    for side in (-1, 1):
        y = side*.425
        x = float(np.interp(y, ys, offsets)) - inset
        a.box("RAIL SHOE", "chassis", (x-.074, y, z), (.064, .105, .092), .006)
        a.box("END PLATE", "steel", (x-.052, y, z), (.018, .183, .134))
        if not v.skid:
            a.box("GUARD HANGER", metal, (-.257, y, (z+guard)/2), (.026, .075, z-guard+.018))
            a.box("GUARD TOP CLEAT", "steel", ((x-.074-.257)/2, y, z), (abs(x-.074+.257)+.023, .079, .032))
        for d in (-1, 1):
            a.box("BEAM GUSSET", "steel", (x-.083, y+d*.057, z), (.044, .009, .073))
            for up in (-1, 1):
                a.bolt((x-.043, y+d*.076, z+up*.052))
            if not v.skid:
                a.bolt((-.2025, y+d*.022, guard))
        a.boss("TOW SOCKET", "castiron", (x+.042, y, z), .035, .026)
        a.boss("RECOVERY SHANK", "steel", (x-.101, y, z), .018, .15)
        eye = kit.revolve("RECOVERY EYE", "zinc", [(.017, 0), (.030, 0), (.030, .015), (.017, .015)],
                          24, "x", closed=True)
        a.parts.append(eye.moved(t=(x+.068, y, z)))
        for j in range(2+grade):
            b = side*(.56+.07*j)
            front = float(np.interp(b, ys, offsets)) - inset + .042
            a.box("IMPACT PAD", "rubber", (front+.011, b, z), (.024, .058, .047), .005)
        if not v.skid:
            a.box("GUARD END CAP", metal, (-.236, side*(w+.004), guard), (.068, .008, .121))
    return a.model()


MODULES = groups("behind_bumper", make, ("front", "skid", "intake_low"))
