"""Mirrors of vans (task 0903c), sized to the type's own: painted caps, long arms to see past a wide body, cameras."""
from __future__ import annotations

import numpy as np

from .. import van_kit as K
from ..chassis._kit import Bench
from ..kit import Part as Shape, bar, rbox, tube
from ..parts import lamp_over, tagged
from ..slots import Part
from ..van_kit import grown, less, m3, soft_box, through


def housing(v, b, x, y, z, part, cap="black", low="black", sill="gloss"):
    """One tall housing: a cap above, a smaller half below, the indicator in the band between, two glasses behind. ``x`` = (rear edge, nose), ``part`` = where the band is."""
    van = K.Van(v)
    (y0, y1), (z0, z1), g = y, z, .018
    van.near, van.close = v.near, v.close
    b.add(van.mirror_shell("MIRROR", sill, (x[0] + .003, x[1] - .008), (y0 + .003, y1 - .004), (z0 + .008, z1 - .006), .30)[0])
    for a0, a1, r, mat in ((part + g, z1, (.010, .012, .060, .030), cap), (z0, part - g, (.030, .050, .012, .010), low)):
        b.add(van.mirror_shell("MIRROR CAP" if mat == "body" else "MIRROR", mat, x, (y0 - .001, y1 + .001), (a0, a1), .30, r)[0])
    from mathutils.bvhtree import BVHTree
    s = van.mirror_shell("MIRROR", "black", (x[0] + .004, x[1] - .004), (y0, y1), (z0, z1), .30)[0]
    tree = BVHTree.FromPolygons(s.V.tolist(), s.T.tolist())
    w = y1 - y0
    hits = [h for h in (tree.ray_cast((1.0, q, part), (-1, 0, 0)) for q in np.linspace(y0 + .38 * w, y1 - .06 * w, 9 if v.near else 3)) if h[0] is not None]
    way = [np.array(h[1]) * (1 if h[1].x > 0 else -1) for h in hits]
    band = tagged(bar("MIRROR INDICATOR", "lens_white", [np.array(h[0]) + (0 if v.near else .010) * n for h, n in zip(hits, way)],
                      [(-.010, -.0095), (.001, -.0095), (.0025, -.006), (.0025, .006), (.001, .0095), (-.010, .0095)], way), "turn_mirror.L", "face")
    b.add(band)
    b.lamps.append(lamp_over("turn_mirror.L", "indicator", [band], (1, 0, 0), function="left"))
    rim = van.mirror_shell("MIRROR", "black", x, (y0 + .001, y1 - .001), (z0, z1), .30)[1]
    o, order = rim[:, 1:], np.argsort(rim[:, 1])
    split = part - .032
    for a0, a1 in ((split + .007, z1 - .012), (z0 + .011, split - .007)):
        q = less(grown(o, -.011), [(-2, -2), (2, -2), (2, a0), (-2, a0)], [(-2, a1), (2, a1), (2, 3), (-2, 3)], r=.012)
        b.add(*van.glass_in(np.concatenate([np.interp(q[:, 0], o[order, 0], rim[order, 0])[:, None], q], 1), .004, .004))
    lean = np.polyfit(o[:, 0], rim[:, 0], 1)
    t = np.asarray(m3.triangulate([o]), int)
    V = np.stack([np.polyval(lean, o[:, 0]) + .006, o[:, 0], o[:, 1]], 1)
    n = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    b.add(Shape("MIRROR", "black", V, t if n[:, 0].sum() < 0 else t[:, ::-1], np.tile([-1.0, 0, 0], (len(V), 1))))


FLAT = [(-.034, -.010), (-.028, -.015), (.028, -.015), (.034, -.010), (.034, .010), (.028, .015), (-.028, .015), (-.034, .010)]


def scale(v):
    return min(1.0, v.slot_high / .36)


def painted(v):
    b, q = Bench(v), scale(v)
    housing(v, b, (-.112 * q, .070 * q), (.046, .046 + .208 * q), (-.168 * q, .148 * q), -.0465 * q, cap="body")
    foot(v, b, q, [[-.008 * q, .042, -.038 * q], [-.024 * q, .092, -.036 * q]])
    return b.done()


def foot(v, b, q, on):
    b.add(bar("MIRROR ARM", "black", through([[.048 * q, -.02, -.046 * q], [.042 * q, .022, -.046 * q], *on], .02 if v.near else .05), [(x * q, y * q) for x, y in FLAT], np.array([0, 0, 1.0])),
          rbox("MIRROR FOOT", "black", (.128 * q, .034, .150 * q), (.046 * q, .004, -.046 * q), .014, 2 if v.near else 1))


def long(v):
    """On two tubes, the housing a hand further out and taller: for a body wider than the cab."""
    b, q = Bench(v), scale(v)
    out = .150 * q
    housing(v, b, (-.112 * q, .060 * q), (.046 + out, .046 + out + .200 * q), (-.172 * q, .172 * q), -.055 * q)
    for z in (-.105 * q, .070 * q):
        b.rail("MIRROR ARM", "black", through([[.044 * q, .010, z * .62 - .02 * q], [.036 * q, .055, z * .85], [-.012 * q, .10 * q + .03, z], [-.030 * q, .10 + out, z]], .02 if v.near else .20), .0125 * q, 12)
    b.add(rbox("MIRROR FOOT", "black", (.115 * q, .034, .235 * q), (.044 * q, .004, -.030 * q), .014, 2 if v.near else 1),
          rbox("MIRROR ARM", "black", (.034 * q, .026 * q, .22 * q), (-.030 * q, .058 + out, -.018 * q), .008, 1))
    return b.done()


def camera(v):
    """A wing no wider than a hand, the lens in its rear edge; the picture is on a screen in the cab."""
    b, q = Bench(v), scale(v)
    z = -.030 * q
    fin = [(-.052, -.010), (-.046, -.017), (.004, -.022), (.040, -.014), (.050, 0), (.040, .013), (.004, .018), (-.046, .013), (-.052, .006)]
    P = through([[.040 * q, -.012, z - .012], [.036 * q, .050, z], [.016 * q, .13 * q + .03, z + .010], [-.006 * q, .215 * q + .02, z + .014]], .02 if v.near else .08)
    b.add(bar("MIRROR ARM", "gloss", P, [(a * q, c * q) for a, c in fin], np.array([0, 0, 1.0])),
          rbox("MIRROR FOOT", "black", (.150 * q, .030, .105 * q), (.030 * q, .003, z - .010), .013, 2 if v.near else 1))
    e = P[-1]
    b.add(soft_box("MIRROR", "gloss", (.128 * q, .070 * q, .066 * q), tuple(e + [-.004, .012 * q, -.002]), v.near, r=.022 * q))
    g = tagged(bar("MIRROR INDICATOR", "reflex_amber", through([P[len(P) // 2] + [.050 * q, 0, .001], P[-1] + [.052 * q, -.006, 0]], .03), [(-.006, -.006), (.002, -.005), (.002, .005), (-.006, .006)], np.array([1.0, 0, 0])), "turn_mirror.L", "face")
    b.add(g)
    b.lamps.append(lamp_over("turn_mirror.L", "indicator", [g], (1, 0, 0), function="left"))
    if v.near:
        from ..kit import revolve
        for y, r in ((-.010, .013), (.022, .008)):
            b.add(revolve("MIRROR LENS", "glass", [(0, .004), (r * .6, .003), (r, 0), (r + .003, .002), (r + .004, -.006)], 24 if v.close else 12, "x", 40).moved([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], e + [-.066 * q, .012 * q + y * q, -.002]))
    return b.done()


KIT = dict(slot="mirrors", fits=("van",), asks=("slot_high",))
MODULES = (
    Part("mirrors_painted", "Short arms, painted caps", painted, **KIT, weight=4),
    Part("mirrors_long", "Long arms", long, **KIT, weight=3),
    Part("mirrors_camera", "Cameras", camera, **KIT, weight=.7, ages=("new",)),
)
del tube
