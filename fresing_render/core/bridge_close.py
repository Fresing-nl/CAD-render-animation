"""Fittings in metres on the parent member's mesh (1043g). See tasks/1043/g/REF.md."""
import numpy as np

from . import bridge_members as B
from .bridge_members import X, Y, Z, tube


def bases(m, feet, old, large=False):
    """The pedestal is let into the paving. Studs either side of the weld."""
    feet = np.asarray(feet)
    a, b = (.165, .16) if large else (.115, .085)
    m.boxes(feet + .011 * Z, X * a, Y * b, Z * .015, "steel" if old else "zinc")
    heads = np.vstack([feet + i * X * (a - .028) + j * Y * (b - .028)
                       for i in (-1, 1) for j in (-1, 1)]) + Z * .026
    if old:
        B.rivets(m, heads, Z, .022, "steel")
    else:
        m.bolts(heads, Z, .016, .018, "dark")


def posts(w, m, feet, high, sg, mat):
    """Plates, handrail couplers and reflectors. Long spans use cast-in posts."""
    p = w.p
    if p.L < 500:
        bases(m, feet, p.year < 1955)
    elif p.L <= 1100:
        m.boxes(feet + .014 * Z, X * .09, Y * .072, Z * .019, mat)
    if p.L < 1000:
        q = feet[1:-1:4] + Z * (high + .009)
        m.bars(q - .105 * X, q + .105 * X, tube(.048, 10), Z, mat, smooth=True)
    if p.year >= 1955:
        q = feet[1::8] + Z * .81 - Y * sg * .033
        m.boxes(q, X * .03, Y * .018, Z * .057, "sign" if p.country in ("US", "CA", "JP") else "red")


def services(w, m, strip, slab, a, b, r, k, z, drains):
    """A covered tray on the outer face, grates piped through the kerb to scuppers.
    Only fixed spans. Keep the low points within the depth of the edge structure."""
    d = w.p.deck
    if w.p.spec.moves or w.p.kind == "viaduct":
        return
    y = d.half
    long = w.p.L > 1000
    if not long:
        strip(w, m, a, b, slab(y - .02, y + .14, -k - .415, -k - .30), "zinc", z=z)
        strip(w, m, a, b, slab(y + .135, y + .15, -k - .337, -k - .31), "dark", z=z)
        u = np.arange(a + 1, b, 3.6)
        P = np.stack([u, np.full(len(u), y + .06), (z or w.z)(u) - k - .36], 1)
        m.boxes(P, .021 * X, .10 * Y, .077 * Z, "steel")
    q = drains
    # Outlets face down, clear of the fascia. The last ring is the dark bore.
    for sg in (-1, 1):
        C = np.stack([q, np.full(len(q), sg * (y + .18)), (z or w.z)(q) - k - .16], 1)
        v = Y * sg
        m.bars(C - v * (y + .35 - r), C + v * .06, tube(.075, 8), Z, "zinc", smooth=True)
        m.bars(C + Z * .055, C - Z * .36, tube(.075, 8), X, "zinc", smooth=True)
        if not long:
            m.bars(C - Z * .27, C - Z * .32, tube(.092, 10), X, "steel")
            m.bars(C - Z * .35, C - Z * .364, tube(.061, 10), X, "dark")
            m.boxes(C - Z * .29 - v * .13, X * .04, Y * .11, Z * .018, "steel")


def splice(m, centres, normal, old, half=.32):
    """A double row either side of a butt, seal welds down the edges."""
    C = np.asarray(centres)
    m.boxes(C + normal * .009, X * .16, Y * .012, Z * half, "paint", .006)
    at = C + normal * .021
    rows = np.linspace(-half + .06, half - .06, max(2, round(2 * half / .12)))
    heads = (at[:, None] + rows[None, :, None] * Z).reshape(-1, 3)
    heads = np.vstack([heads + X * h for h in (-.105, .105)])
    if old:
        B.rivets(m, heads, normal, .024, "paint")
    else:
        m.bolts(heads, normal, .022, .021, "zinc")
        weld = np.vstack([at - X * .161, at + X * .161]) - normal * .015
        m.bars(weld - Z * half, weld + Z * half, tube(.009, 6), X, "steel", smooth=True)


def tower_door(m, sill, up, normal, width=.43):
    """Steel door, weather seal, hinges, return handle and folded drip cap."""
    c = sill + up * 1.03
    side = B.unit(np.cross(up, normal))
    m.boxes([c], side * (width + .06), normal * .062, up * 1.06, "dark", .012)
    m.boxes([c + normal * .06], side * width, normal * .022, up, "steel", .009)
    m.boxes([c + up * 1.09 + normal * .10], side * (width + .11), normal * .14, up * .024, "zinc")
    m.boxes([c - side * width + normal * .09 + up * h for h in (-.79, 0, .79)],
            side * .024, normal * .024, up * .078, "zinc")
    handle = c + side * (width - .09) + normal * .08
    m.bars([handle, handle + normal * .065], [handle + normal * .07, handle + normal * .065 - side * .17],
           tube(.014, 8), up, "zinc", smooth=True)
