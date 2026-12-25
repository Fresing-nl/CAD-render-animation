"""A loader crane as a plain shape, folded, in five sizes (task 0883a; 0883j makes the real ones). x = 0 its front, z = 0 the frame.

Room along the frame, own weight and folded width of Palfinger's loader cranes, read from the maker's product pages on 25 Dec 2026
(palfinger.com, "PK …"): PK 6500 0.57 m 708 kg · PK 10000 0.70 m 1031 kg · PK 18500 0.88 m 2117 kg · PK 32080 0.97 m 3130 kg ·
PK 720 TEC 1.64 m 6440 kg; folded 2.3 to 2.55 m wide."""
from __future__ import annotations

from ..chassis._kit import Bench
from ..kit import rbox
from ..truck_frame import Crane, Field, Option

#           label                     metre-tonnes, room, tonnes, height above the frame, axles
SIZES = {"xs": ("Very small, 6 tm", .57, .71, 1.75, 2), "s": ("Small, 10 tm", .70, 1.03, 2.0, 2), "m": ("Medium, 18 tm", .88, 2.12, 2.25, 2),
         "l": ("Large, 32 tm", .97, 3.13, 2.45, 3), "xl": ("Very large, 70 tm", 1.64, 6.44, 2.65, 4)}


def make(v):
    b = Bench(v)
    _l, room, _t, high, _a = SIZES[v.size]
    k, x = room / .88, -room / 2
    b.block("CRANE BASE", "chassis", (room * .8, 1.0, .35), (x, 0, .18), .02, 1)
    b.block("CRANE COLUMN", "body", (.36 * min(k, 1.5), .40, high * .75), (x, .55, .3 + high * .37), .04)
    for q, s in ((-.18, .30), (.10, .26)):
        b.block("CRANE ARM", "body", (s * min(k, 1.4), 1.9, .30), (x + q * k, -.02, high - .30 + q * .5), .03, 2, far=q < 0)
    b.pair([rbox("CRANE LEG BEAM", "chassis", (.22, .75, .20), (x, .85, .05), .015, 1), rbox("CRANE LEG", "steel", (.15, .15, .95), (x, 1.14, .15), .02, 1),
            rbox("CRANE LEG FOOT", "chassis", (.26, .22, .05), (x, 1.14, -.33), .01, 1)])
    b.boxes.append(((room * .6, 1.0, high * .8), (x, .3, high * .4)))
    return b.done()


MODULE = Crane("loader", "Loader crane", make, weight=1, fields=(Field("size", "Size", tuple(Option(i, s[0], w) for (i, s), w in zip(SIZES.items(), (2, 4, 5, 3, 1)))),),
               room=lambda v: SIZES[v.size][1], mass=lambda v: SIZES[v.size][2], high=lambda v: SIZES[v.size][3], axles=lambda v: SIZES[v.size][4],
               needs=(("-closed", "A loader crane needs an open bed"),))
