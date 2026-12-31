"""A removable engine cover. The gasket and cap run back to the bulkhead."""

from ..cab_room import loft
from ..kit import Model, rbox, tube
from ._trim import finishes, screw


def make(v, style):
    w, h = v.wide / 2, v.high
    front = v.deep - 0.008
    if w > .40:
        return raised(v, style, w, h, front)
    shoulder = h - 0.013
    section = [
        (-w, 0),
        (0.024 - w, 0),
        (0.024 - w, shoulder - 0.045),
        (0.044 - w, shoulder - 0.023),
        (w - 0.044, shoulder - 0.023),
        (w - 0.024, shoulder - 0.045),
        (w - 0.024, 0),
        (w, 0),
        (w, shoulder - 0.027),
        (w - 0.008, shoulder - 0.009),
        (w - 0.028, shoulder),
        (0.028 - w, shoulder),
        (0.008 - w, shoulder - 0.009),
        (-w, shoulder - 0.027),
    ]
    mat = {"work": "interior", "comfort": "seat", "show": "vinyl"}[style]
    out = [
        loft("ENGINE COVER", mat, [[(x, y, z) for y, z in section] for x in (0.012, front)]),
        rbox("COVER GASKET", "seal", (front - 0.026, v.wide - 0.07, 0.004), (0.006 + front / 2, 0, h - 0.011), 0.001, 1),
        rbox("SERVICE CAP", mat, (front - 0.034, v.wide - 0.078, 0.009), (0.006 + front / 2, 0, h - 0.0045), 0.004, 2),
    ]
    for sign in (-1, 1):
        y = sign * (w - 0.056)
        for x in (0.055, front - 0.045, v.heel_x - 0.08):
            out += screw("CAP FASTENER", x, y, h)
        out.append(
            tube("COVER PIPING", v.accent, [(0.028, sign * (w - 0.02), h - 0.016), (front - 0.018, sign * (w - 0.02), h - 0.016)], 0.003, 8)
        )
        for k in range(3 if style == "work" else 1):
            out.append(
                rbox(
                    "COVER INLAY", v.accent, (front - 0.08, 0.003, 0.012), (0.006 + front / 2, sign * (w - 0.0003), 0.054 + k * 0.024), 0.001, 1
                )
            )
    return Model(out)


def raised(v, style, width, height, front):
    """Broad lower shoulders for the hoses, then a narrow service lid between the seats."""
    half = .265 if width < .48 else .306
    rows = []
    if v.transition:
        rows.extend(((.012, .37, .19), (v.transition, .37, .19)))
    rows.extend(((v.transition + .022, width, height), (front, width, height)))
    rings, lids, seals = [], [], []
    for x, w, h in rows:
        z = min(.206, h - .038)
        side = [(w, 0), (w, z-.012), (w-.012, z), (half+.012, z), (half, z+.012),
                (half, h-.017), (half-.006, h-.011)]
        under = [(w-.012, 0), (w-.012, z-.021), (w-.021, z-.012), (half-.012, z-.012),
                 (half-.012, h-.023)]
        def mirror(path):
            return [(-y, z) for y, z in reversed(path)] + path
        rings.append([(x, y, a) for y, a in mirror(under[::-1]) + mirror(side[::-1])[::-1]])
        for into, low, high in ((lids, h-.009, h), (seals, h-.011, h-.009)):
            into.append([(x, y, a) for y, a in mirror([(half-.009, low), (half-.009, high)])])
    mat = {"work": "interior", "comfort": "seat", "show": "vinyl"}[style]
    out = [loft("ENGINE COVER", mat, rings), loft("SERVICE CAP", mat, lids), loft("COVER GASKET", "seal", seals)]
    for sign in (-1, 1):
        for x in (.055, front-.045, v.heel_x-.08):
            out += screw("CAP FASTENER", x, sign*(half-.026), .19 if x < v.transition else height)
        out.append(tube("COVER PIPING", v.accent, [(x, sign*(half-.006), h-.010) for x, _, h in rows], .003, 8))
    return Model(out)


MODULES = finishes("tunnel", make, ("ribbed cover", "cloth cover", "wrapped cover"), ("heel_x", "transition"), ("grey", "wood", "brass"))
