"""Extendable flat bed: 13.6 m pushed together, 21.6 m pulled out on its box beam (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import headboard, lashing
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size
from .semi_flat_step import deck

FRONT, SPLIT, REAR, FLOOR, OUT = 1.60, 4.55, 12.0, 1.27, 8.0
AX = (7.35, 8.66, 9.97)


def pulled(sp):
    return OUT if sp["length"] == "out" else 0.0


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    e = pulled(sp)
    first, rear, ax = AX[0] + e, REAR + e, tuple(a + e for a in AX)
    s = Semi(first, level == "near", "body")
    t = FLOOR - .040
    # the front part: its deck and the outer box beam
    s.side_plate("MAIN BEAM", "body", [(-FRONT + .05, t), (SPLIT, t), (SPLIT, .66), (2.95, .66), (1.75, 1.165), (-FRONT + .05, 1.165)], (-.24, .24), both=False, bevel=.006)
    s.box("BEAM MOUTH", "body", (SPLIT - .12, SPLIT + .02), (-.29, .29), (.62, t - .012), .010)
    s.bearers(-1.2, SPLIT - .25, t - .008, 2.40, .6, .10)
    deck(s, -FRONT, SPLIT, FLOOR)
    # the inner beam and the rear part that rolls on it
    if e:
        s.box("INNER BEAM", "body", (SPLIT - .5, SPLIT + e + .3), (-.195, .195), (.72, t - .07), .010)
        n = 8 if s.near else 0
        for k in range(n):                                                                         # the holes for its locking pins
            d = SPLIT + e * (k + .5) / n
            s.box("PIN HOLE", "dark", (d - .04, d + .04), (.194, .197), (.92, 1.00), .001, 0, both=True)
        for z, m in ((.70, "red_hose"), (.68, "yellow_hose"), (.69, "black")):                     # coiled hoses along the beam
            s.tube("BEAM HOSE", m, [(SPLIT, .23 + (z - .68) * 2, z + .02), (SPLIT + e, .23 + (z - .68) * 2, z + .02)], .012, 6)
    a = SPLIT + e
    s.side_plate("REAR BEAM", "body", [(a, t), (rear - .1, t), (rear - .1, 1.0), (rear - 1.0, .74), (a, .64)], (-.27, .27), both=False, bevel=.006)
    s.bearers(a + .25, rear - .2, t - .008, 2.40, .6, .10)
    deck(s, a, rear, FLOOR)
    s.king_pin(1.15, -FRONT + .15, 1.0)
    s.axles(ax, SINGLE, "alu", hang=1.05, steered=(2,))
    s.guards(ax, SINGLE, "wide", top=1.10, gap=.055)
    s.legs(2.55, 1.06, up=sp["legs"] == "up")
    s.side_guard(3.05, SPLIT - .05)
    s.side_guard(a + .05, ax[0] - .72)
    s.tool_box(rear - 1.25, rear - .35, z=(.52, 1.0))
    headboard(s, FRONT, FLOOR, 1.0, planks=4, post="body")
    lashing(s, -FRONT, SPLIT, FLOOR, 1.272, .95)
    lashing(s, a, rear, FLOOR, 1.272, .95)
    s.markers((-1.1, 1.5, 4.2, a + .3, a + 2.4, a + 4.9, rear - .2), FLOOR - .08, 1.281, (.10, .014, .034))
    for k, d in enumerate((7.0, 9.9) if e else ()):                                                # two more on arms from the inner beam
        s.tube("MARKER ARM", "black", [(d, -.9, .80), (d, .9, .80)], .012, 6)
        s.lamp("SIDE MARKER", f"side_{8 + k}.L", "side_marker", (.10, .014, .05), (d, .905, .80), (0, 1, 0), .005, "reflex_amber", both=True)
    s.front_lamps(-FRONT - .035, FLOOR + .06, 1.12)
    s.head(-FRONT - .03, FLOOR + .30)
    s.rear(rear, .60, "strip")
    s.rubber_arms(rear - .05, 1.02)
    boxes = [(-FRONT, SPLIT, 1.275, FLOOR - .16, FLOOR), (a, rear, 1.275, FLOOR - .16, FLOOR), (2.6, a, .24, .68, FLOOR - .16), (a, rear - 1, .27, .68, FLOOR - .16), (-FRONT - .03, -FRONT + .04, 1.24, FLOOR, FLOOR + 1), (rear - .1, rear, 1.21, .53, .67)]
    return s.done(boxes)


def size(sp):
    e = pulled(sp)
    return _size(AX[0] + e, FRONT + .04, REAR + e, 2.55, FLOOR + 1.02, special=bool(e))


def _hitch(sp):
    return "fifth_wheel", (AX[0] + pulled(sp), 0.0, 1.15)


DESIGN = Design("semi_long_flat", "Extendable flat bed", "semi_long", size, make, weight=2, colour="RAL 5005", hitch=_hitch,
                about="A flat bed of 13.6 m that pulls out to 21.6 m: long beams, pipes, frames. The last axle steers.")
