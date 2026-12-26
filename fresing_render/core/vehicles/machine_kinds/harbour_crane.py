"""Mobile harbour cranes (task 0891e): see ``machine_parts/port_harbour.py``. Sizes from makers' sheets of cranes for 42, 124 and 154 t, read on 26 Dec 2026:
reach, boom's pin, driver's eyes, tower's top, carriage, square of the feet, pads, number of wheel sets. What the sheets do not say is measured in their drawings.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Plan
from ..machine_parts import port_harbour as P


def n(wheelbase, width, top, slots, sets, pin, eye, boom, nigh, far, foot, padw, core, spine, ring, ringr, end, k, ky, kz, r=.43, w=.27):
    """``slots`` = places for wheel sets along one side, ``sets`` = how many there are in all; ``k, ky, kz`` = how large the upper part is against the 124 t one."""
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": w, "slots": slots, "sets": sets, "pin": pin, "eye": eye, "boom": boom, "nigh": nigh, "far": far, "foot": foot, "padl": 5.5, "padw": padw,
            "core": core, "spine": spine, "ring": ring, "ringr": ringr, "end": end, "k": k, "ky": ky, "kz": kz, "fall": round(P.FALL * k ** .5, 4), "gap": round(.085 * k ** .5, 4)}


SIZES = (Klass("42", "42 t, reach 30 m", 42.0, n(10.6, 5.4, 19.6, 6, 10, 10.1, 15.2, 30.0, 8.0, 30.0, 9.0, .80, 3.0, 1.25, 3.70, 1.05, 2.75, .66, .80, .74), 2),
         Klass("124", "124 t, reach 48 m", 124.0, n(18.0, 6.0, 32.8, 10, 16, 17.8, 24.0, 48.0, 11.0, 48.0, 12.5, 1.80, 4.2, 2.0, 4.10, 1.35, 3.10, 1.0, 1.0, 1.0), 5),
         Klass("154", "154 t, reach 54 m", 154.0, n(18.7, 6.5, 35.9, 10, 20, 17.8, 24.3, 54.0, 11.0, 54.0, 13.5, 1.80, 4.4, 2.1, 4.15, 1.42, 3.15, 1.03, 1.06, 1.02), 2))


def plan(g) -> Plan:
    ring = (-g.wheelbase / 2, 0.0, g.ring)
    look, k = P.LOOKS.get(g.arm, P.TUBE), g.k
    X = lambda x: ring[0] + x * k                                    # noqa: E731
    deck = g.ring + 4.0 * g.kz
    floor = g.eye - P.CAB_FLOOR
    seat = (X(look.cab[0]), look.cab[1] * g.ky)
    end = g.wheelbase / 2 + 1.0
    return Plan(X(-6.78), ring[0] + end, 1.4, floor, deck, seat, (1.85, 1.72), (X(look.pin), 0.0, g.pin), 2.6 * g.ky, 0.0, ring=ring, look=g.arm,
                solids=((ring[0] - end, ring[0] + end, g.width / 2, 0.0, g.ring, False), (X(-6.78), X(3.7), 3.3 * g.ky, g.ring, deck, True), (X(-1.0), X(2.2), .9 * k, deck, g.top, True),
                        (seat[0] - 1.0, seat[0] + .95, abs(seat[1]) + .9, floor, floor + 2.4, True)))


ABOUT = ("A crane on rubber tyres that loads and unloads ships at any quay: it drives beside the ship, puts four feet down and turns. A picture for scenes and films – it has no load "
         "chart, and nothing here says what it may lift.")
MODULE = Machine("harbour_crane", "Mobile harbour crane", None, kind=("harbour_crane", "Mobile harbour crane"), sizes=SIZES, plan=plan, gives=("turns",), steers=("all",), tyres=("air",), offered=False, colour="RAL 1003", about=ABOUT,
                 has={"body": ("port_mhc",), "weight": ("port_mhc_weight",), "drive": ("port_mhc_diesel",), "run": ("port_mhc_sets",), "place": ("port_mhc_cab", "port_mhc_cab_box"), "arm": ("port_mhc_boom", "port_mhc_boom_box"), "coupler": ("",), "tool": ("port_hook",), "legs": ("port_mhc_feet",)},
                 usual={"size": "124", "things": ()},
                 starts={"harbour_124t": ("Mobile harbour crane, 124 t", {}), "harbour_42t": ("Mobile harbour crane, 42 t", {"size": "42"}),
                         "harbour_box": ("Mobile harbour crane, box tower", {"arm": "port_mhc_boom_box", "place": "port_mhc_cab_box"})})
