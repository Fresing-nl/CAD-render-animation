"""Test tour set "parts": the parts library (task 0859b) – its build and its stops.

The test crane with one of each first kind put on it (``parts_example.set_up_test``, shared with the PC check's structure.parts)."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, MOTION, _check, _shot, stop, tour_set


@tour_set("parts", "Parts you can resize", "test_crane_a.step", added="0.2.669", changed="0.2.701", order=616)
def build_parts(b: Build):
    """Task 0859b: a beam, a bolt in a hole, a wheel on the turning pin, a pipe with a bend and gears."""
    from .. import parts_example
    parts_example.set_up_test(b.scene)
    parts_example.test_camera(b.scene, "Tour parts")
    _shot(b, "@parts_library")
    _shot(b, "@parts_own")


def _check_parts(scene):
    from .. import parts, parts_example
    bad = parts_example.faults(scene)
    _check(not bad, "; ".join(bad))
    return f"{len(parts.roots(scene))} parts, the wheel turns with the pin"


stop("parts_library", MOTION, "parts", "Parts you can resize",
     "Five parts of the library on and beside the crane: a beam on its base, a bolt in the corner hole of the yellow foot, a wheel on the "
     "boom's pin, a pipe with a bend and a pair of gears on the floor. Try it: click the beam and type HEB 220 x 900 in its box, or pull "
     "its green arrow; Add a part… puts another one on your mouse.",
     where=places.where("FRESING_PT_parts") + " > Add a part…", since="0.2.669", models=ALL, check=_check_parts, order=988)


def _check_own(scene):
    from .. import parts_example
    return parts_example.keep_and_write(scene)


stop("parts_own", MOTION, "parts", "Keep a part, save it as STEP",
     "The same five parts. Try it: click the beam, press Keep this part… and give it a name: it then stands in Add a part… under My own, "
     "in every project. Save as STEP… writes it as a solid for Inventor or Fusion; Esc stops the writing.",
     where=places.where("FRESING_PT_parts") + " > Keep this part…", since="0.2.701", models=ALL, check=_check_own, order=988.5)
