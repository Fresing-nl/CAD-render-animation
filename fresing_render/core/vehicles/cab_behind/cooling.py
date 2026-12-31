"""A separate cooler cassette behind the removable grille."""
import numpy as np

from ._front import Assembly, finish, groups


def make(v, grade):
    a = Assembly()
    x = v.carrier
    w = min(.41, min(abs(min(y for y, z in v.outline)), max(y for y, z in v.outline)) - .066)
    h = min(.238, v.high - .032)
    mid = .018 + h/2
    metal = finish(v, grade)
    a.box("COOLER REAR DUCT", "dark", (x+.002, 0, mid), (.004, 2*w, h))
    for y in np.arange(-w+.008, w, .008):
        a.box("COOLING FIN", "alu", (x+.009, y, mid), (.010, .001, h-.018), 0)
    for z in np.arange(.032, h+.01, .016):
        a.box("FLAT COOLANT TUBE", "steel", (x+.015, 0, z), (.002, 2*w, .004), 0)
    for side in (-1, 1):
        y = side*(w+.014)
        a.box("COOLER HEADER", metal, (x+.011, y, mid), (.022, .028, h), .005)
        # Short elbows from opposite headers to the two bulkhead unions.
        # The flexible runs below the cab start on the other side of these.
        z, b = mid + side*.044, side*(w+.050)
        word = "COOLER INLET" if side > 0 else "COOLER OUTLET"
        a.boss(word, "brass", (x+.022, y, z), .012, .008)
        a.boss(word+" UNION", "steel", (x, b, z), .014, .022, 12)
        a.boss(word+" CLAMP", "zinc", (x+.022, b, z), .011, .005)
        a.line(word+" ELBOW", "hose", [(x+.026, y, z), (x+.026, side*(w+.025), z),
                                       (x+.026, side*(w+.045), z), (x+.022, b, z)], .006)
        a.box("AIR BAFFLE", "rubber", (x+.009, side*(w+.032), mid), (.018, .008, h))
        for z in (.034, h+.002):
            a.box("COOLER MOUNT", metal, (x+.010, side*(w+.045), z), (.020, .018, .030))
            a.bolt((x+.020, side*(w+.045), z))
        z = mid + side*(h/2-.005)
        a.box("FOAM EDGE", "rubber", (x+.015, 0, z), (.022, w*2, .010))
    for y in np.arange(-w+.012, w, (.032, .023, .018)[grade]):
        a.box("STONE SCREEN UPRIGHT", "black", (x+.020, y, mid), (.003, .003, h-.010), 0)
    for z in np.arange(.03, h+.01, .015):
        a.box("STONE SCREEN WIRE", "steel" if grade == 2 else "black", (x+.022, 0, z), (.001, w*2, .002), 0)
    return a.model()


MODULES = groups("behind_grille", make, ("outline", "carrier"))
