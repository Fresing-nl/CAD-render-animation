"""Plain parts for the tests of a van's slots (from task 0903a; 0903c took them off the shelf when the real ones came).

    pytestmark = pytest.mark.usefixtures("plain_vans")        # after ``from plain_van_parts import plain_vans``
"""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

from fresing_render.core.vehicles import van_frame as VF                                   # noqa: E402
from fresing_render.core.vehicles.chassis._kit import Bench                                # noqa: E402
from fresing_render.core.vehicles.kit import rbox                                          # noqa: E402
from fresing_render.core.vehicles.slots import Part, box, on_surface, panel                # noqa: E402
from fresing_render.core.vehicles.truck_frame import Mount                                 # noqa: E402

FRONT = ("outline", "bow", "lean")
WHITE, RED, AMBER = "lens_white", "lens_red", "lens_amber"


def simple(slot, look, name, mat, out=0.0, thick=.03, extra=None):
    """``make`` of a plate over the whole outline, with ``extra(v, b)`` on it."""
    def make(v):
        b = Bench(v)
        b.add(panel(v, look, name, mat, out=out, thick=thick))
        if extra:
            extra(v, b)
        return b.done()
    return make


def lamps(row, look="front", size=.055, name="HEAD LAMP"):
    """``row`` = (lamp, kind, share across -1 … 1, share up, material) on the surface."""
    def extra(v, b):
        (a0, a1), (b0, b1) = box(v)
        for lamp, kind, p, q, mat in row:
            w, h = min(size * 2, (a1 - a0) * .4), min(size * 2, (b1 - b0) * .4)
            at = on_surface(v, look, (a0 + a1) / 2 + p * (a1 - a0) / 2, (b0 + b1) / 2 + q * (b1 - b0) / 2, .012)
            b.lamp(name, lamp, kind, (.02, w, h), tuple(at.tolist()), (1.0 if look == "front" else -1.0, 0, 0), .004, mat, function="left" if kind == "indicator" else "")
    return extra


LOW = (("dipped.L", "dipped", -.3, -.5, WHITE), ("main.L", "main", -.7, -.5, WHITE), ("position.L", "front_position", .7, .45, WHITE), ("turn_front.L", "indicator", .6, -.3, AMBER))      # a lamp that is high outside only
TAIL = (("tail.L", "tail", 0, .75, RED), ("stop.L", "stop", 0, .35, RED), ("turn_rear.L", "indicator", 0, -.1, AMBER), ("reverse.L", "reversing", 0, -.6, WHITE))


def plate(up=0.0):
    def extra(v, b):
        at = on_surface(v, "front", 0.0, up, .012)
        b.add(rbox("NUMBER PLATE", "plate_white", (.01, .52, .11), tuple(at.tolist()), 0))
    return extra


def camera(v):
    b = Bench(v)
    b.add(rbox("CAMERA ARM", "gloss", (.08, .22, .04), (0, .10, .10), .012), rbox("CAMERA", "gloss", (.10, .06, .07), (0, .21, .09), .02))
    b.lamp("MIRROR INDICATOR", "turn_mirror.L", "indicator", (.006, .10, .018), (.044, .10, .10), (1, 0, 0), .002, "reflex_amber", function="left")
    return b.done()


def rear_step(v):
    b = Bench(v)
    b.add(panel(v, "rear", "REAR BUMPER", "steel", thick=.04), rbox("REAR STEP", "steel", (.22, 1.2, .03), (-.11, 0, 0), .004))
    b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.02, .12, .04), (-.012, 0, .06), (-1, 0, 0), .003, RED)
    for s, n in ((1, "L"), (-1, "R")):
        b.lamp("REAR REFLECTOR", f"reflex.{n}", "reflector_red", (.012, .12, .035), (-.012, s * .62, .06), (-1, 0, 0), .003, RED)
    return b.done()


def holder(v):
    b = Bench(v)
    b.add(rbox("NUMBER PLATE HOLDER", "black", (.02, .54, .13), (-.012, 0, 0), .004), rbox("NUMBER PLATE", "plate_white", (.008, .52, .11), (-.026, 0, 0), 0))
    b.lamp("PLATE LAMP", "plate", "plate", (.03, .10, .015), (-.03, 0, .072), (-1, 0, 0), .002, WHITE)
    return b.done()


def _handle(v):
    b = Bench(v)
    b.add(rbox("DOOR HANDLE", "steel", (.16, .03, .03), (0, .03, 0), .008))
    return b.done()


STEEL = dict(slot="bumper", asks=(*FRONT, "slot_wide", "holes"), weight=0)
VANS = (
    Part("plain_steel", "Plain steel bumper", simple("bumper", "front", "FRONT BUMPER", "steel", thick=.05, extra=plate()), **STEEL, mass=.03, ahead=lambda v: .04, mounts=lambda v: {"bumper": Mount((.02, 0, 0), (1.0, 0, 0), .8, .22)}),
    Part("plain_blind", "Plain bumper without fog lamps", simple("bumper", "front", "FRONT BUMPER", "black", thick=.05, extra=plate()), **STEEL, openings={"foglamps": None}),
    Part("plain_lamps", "Plain lamps", simple("headlamps", "front", "HEAD LAMP PLATE", "black", extra=lamps(LOW, size=.03)), slot="headlamps", asks=FRONT, weight=0),
    Part("plain_grille", "Plain grille", simple("grille", "front", "GRILLE", "steel"), slot="grille", asks=FRONT, weight=0),
    Part("plain_fog", "Plain fog lamps", simple("foglamps", "front", "FOG LAMP PLATE", "black", extra=lamps((("fog.L", "front_fog", 0, 0, WHITE),), name="FOG LAMP")), slot="foglamps", asks=FRONT, weight=0),
    Part("plain_camera", "Plain cameras", camera, slot="mirrors", weight=0),
    Part("plain_step", "Plain side step", simple("steps", "side", "SIDE STEP", "steel", out=.08, thick=.08), slot="steps", asks=FRONT, beside=lambda v: .07, weight=0),
    Part("plain_arches", "Plain wide wheel arch edges", simple("arches", "side", "ARCH TRIM", "black", out=.03, thick=.04), slot="arches", asks=FRONT, beside=lambda v: .02, weight=0),
    Part("plain_strips", "Plain side strips", simple("strips", "side", "RUB STRIP", "steel", out=.02, thick=.02), slot="strips", asks=FRONT, weight=0),
    Part("plain_rail", "Plain rail cover", simple("railcover", "side", "DOOR RAIL", "body", out=.02, thick=.02), slot="railcover", asks=FRONT, weight=0),
    Part("plain_handles", "Plain door handles", lambda v: _handle(v), slot="handles", weight=0),
    Part("plain_rear_step", "Plain rear bumper with a step", rear_step, slot="rearbumper", asks=FRONT, takes=("step", "low", "tow"), ahead=lambda v: .20, weight=0, mass=.03),
    Part("plain_tail", "Plain rear lamps", simple("taillamps", "rear", "TAIL LAMP PLATE", "black", extra=lamps(TAIL, "rear", .03, "TAIL LAMP")), slot="taillamps", asks=FRONT, weight=0),
    Part("plain_holder", "Plain number plate holder", holder, slot="plateholder", weight=0),
)


@pytest.fixture(scope="module")
def plain_vans():
    """They stand on the shelf while a file's tests run."""
    for p in VANS:
        VF.add(p)
    yield
    for p in VANS:
        VF.drop("part", p.id)
