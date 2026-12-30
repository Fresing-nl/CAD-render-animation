"""Air conditioning on a train's roof (task 0905d1): a flat housing with rounded shoulders on a frame, two fans under grilles, louvres along its sides, covers with their locks. x = 0 its front
end, z = 0 the roof it stands on; as long as there is room."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, circle, revolve, rounded, tube
from ..train_frame import Thing
from ..trains_plain.things import LONG, SEATED
from ._look import LIMITS, Look, drawn

HIGH, HALF = .35, .98


@drawn
def air(v):
    s, L, h, w = Look(v, LIMITS["thing"], 1), v.long, HIGH, min(HALF, v.wide / 2 - .42)                      # a tram's stands in the trough of its roof
    if not v.near:
        s.put(M.slab("ROOF UNIT", "roofgrey", [(-w, -.10), (w, -.10), (w, h * .62), (w - .22, h), (-w + .22, h), (-w, h * .62)], FRONT, -L, 0, 0))
        s.box("ROOF FAN", "dark", (-L * .72, -L * .28), (-.30, .30), (h, h + .03), 0, 0)
        s.boxes.append(((L, 2 * w, h + .03), (-L / 2, 0, (h + .03) / 2)))
        return s.ready()
    n = v.pick(5, 3, 1)
    out = [(-w, .02), (w, .02), (w, h * .60), (w - .22, h - .012), (0, h), (-w + .22, h - .012), (-w, h * .60)]
    o = rounded(out, [.01, .01, .07, .10, 1.5, .10, .07], n)
    e = .035
    s.put(M.slab("ROOF UNIT", "roofgrey", o, FRONT, -L + e, -e, .012), M.slab("ROOF UNIT", "roofgrey", M.grown(o, -.022), FRONT, -L + .004, -.004, .010))
    s.box("ROOF UNIT FRAME", "chassis", (-L + .02, -.02), (-w + .06, w - .06), (-.14, .03), .004, 0)
    # ---- fans under round grilles
    k = max(1, min(4, int(L / 1.25)))
    for x in -L / 2 + (np.arange(k) - (k - 1) / 2) * min(1.0, L / k):
        R = .30
        s.put(revolve("FAN WELL", "dark", [(0, h - .002), (R, h - .004)], v.pick(32, 16, 8), "z").moved(t=(x, 0, 0)), M._revolved("FAN RING", "roofgrey", [(R - .01, -(h - .02)), (R - .01, -(h + .022)), (R + .025, -(h + .018)), (R + .032, -(h - .02))], v.pick(36, 18, 8), 30).moved(np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]), (x, 0, 0)))
        for r in np.linspace(R * .22, R * .92, v.pick(6, 3, 1)):
            s.put(tube("FAN GRILLE", "blackpaint", [(x + r * np.cos(t), r * np.sin(t), h + .016) for t in np.linspace(0, 2 * np.pi, v.pick(25, 13, 7))[:-1]], .0045, v.pick(5, 4, 3), closed=True))
        for t in (0, np.pi / 2):
            s.put(tube("FAN GRILLE", "blackpaint", [(x - R * np.cos(t), -R * np.sin(t), h + .018), (x + R * np.cos(t), R * np.sin(t), h + .018)], .006, v.pick(6, 4, 3)))
    # ---- louvres in the sides, between them covers with two locks
    m = max(2, round(L / .85))
    pitch = (L - .16) / m
    for i in range(m):
        x = -.08 - (i + .5) * pitch
        a = pitch / 2 - .05
        if i % 2 == 0:
            s.both(M.slab("UNIT LOUVRE", "dark", [(x - a, .05), (x + a, .05), (x + a, h * .52), (x - a, h * .52)], SIDE, w, w + .002, 0))
            for z in np.linspace(.065, h * .50, v.pick(6, 4, 1)):
                s.both(M.slab("UNIT LOUVRE", "roofgrey", [(w, z + .012), (w + .012, z - .010), (w + .014, z - .007), (w + .002, z + .015)], FRONT, x - a, x + a, 0))
        else:
            s.both(M.slab("UNIT COVER", "roofgrey", M.rect(x - a, .05, x + a, h * .52, .015, 2), SIDE, w, w + .006, v.pick(.002, 0, 0), seg=1))
            s.close(*[revolve("UNIT LOCK", "zinc", [(0, .012), (.010, .011), (.014, .006), (.014, 0)], 10, "y").moved(t=(x + b, w, h * .44)) for b in (-a * .7, a * .7)], both=True)
    for x in (-.25, -L + .25):
        for y in (.62, -.62):
            s.put(tube("LIFTING EYE", "roofgrey", [(x - .03, y, h - .03), (x - .03, y, h + .02), (x, y, h + .045), (x + .03, y, h + .02), (x + .03, y, h - .03)], .008, v.pick(8, 4, 3), spline=v.pick(3, 1, 1)))
    if v.close:
        for x in np.linspace(-L, 0, max(2, round(L / 1.1)) + 1)[1:-1]:
            s.put(M.slab("UNIT SEAM", "dark", M.grown(o, .0012), FRONT, x - .002, x + .002, 0))
    s.boxes.append(((L, 2 * w, h + .03), (-L / 2, 0, (h + .03) / 2)))
    return s.ready()


MODULES = (Thing("air", "Air conditioning", air, version=4, asks=("wide",), weight=5, kinds=SEATED, room=lambda v: v.long, grow="long", likes=3.0, fields=(LONG,), high=lambda v: HIGH, most=6, mass=.5),)
