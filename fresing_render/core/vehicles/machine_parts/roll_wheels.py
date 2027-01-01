"""The hard wheels of warehouse trucks (task 0891c): a polyurethane tyre on a cast hub, driven, carrying, or a small roller."""
from __future__ import annotations

from ..machine_frame import Shape
from ._lift import around, circle, drawn, few, revolve, slab, SIDE, tube, turned             # noqa: F401


@drawn("wheel")
def poly(m, v):
    """The left wheel, its outer side +y: a smooth hard tyre, a dished hub, a bearing's cap; a driven one has its ring of nuts."""
    r, w = v.tyre_r, v.tyre_w
    n = 72 if m.close else 36 if m.near else 11
    t = min(.030, r * .16)
    b = w / 2
    c = min(.012, w * .12)
    m.add(turned("TYRE", "polyurethane" if v.tyre == "poly" else "poly_black", [(r - t, -b + .002), (r - c, -b), (r - c * .3, -b + c * .5), (r, -b + c * 1.4), (r, b - c * 1.4), (r - c * .3, b - c * .5), (r - c, b), (r - t, b - .002)], n))
    face = b - .012
    q = r - t
    if v.driven:
        m.add(turned("RIM", "castiron", [(0, face - .030), (r * .42, face - .030), (r * .48, face - .012), (q - .012, face - .006), (q, face), (q + .001, b - .004), (q + .001, -b + .004), (0, -b + .004)], n, 25))
        if m.near:
            m.add(turned("HUB", "castiron", [(0, face + .004), (r * .17, face + .004), (r * .20, face - .004), (r * .21, face - .032), (0, face - .032)], 30))
            m.add(*around([p.moved(t=(r * .32, face - .031, 0)) for p in (revolve("WHEEL NUT", "zinc", [(0, .014), (.0095, .014), (.011, .011), (.011, 0)], 6, "y", 20),)], 7))
    else:
        m.add(turned("RIM", "castiron", [(0, face - .016), (r * .30, face - .016), (r * .38, face - .026), (q - .020, face - .020), (q - .006, face), (q + .001, face), (q + .001, -face), (0, -face)], n, 25))
        if m.near:
            m.add(turned("HUB CAP", "zinc", [(0, face - .004), (r * .13, face - .004), (r * .17, face - .010), (r * .17, face - .018), (0, face - .018)], 26), few([tube("GREASE NIPPLE", "brass", [(0, face - .005, 0), (0, face + .003, 0)], .004, 6)]))


MODULE = Shape("poly_wheel", "Hard wheel", poly, asks=("tyre_r", "tyre_w", "tyre", "driven"))
