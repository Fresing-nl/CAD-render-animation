"""Couplings as plain shapes (task 0905a). Heights and sizes: ``tasks/0905/REF-trains.md``, "Couplings"."""
from __future__ import annotations

from ..train_frame import End
from ..trains._kit import Bench

ALL = ("rail_loco", "rail_wagon", "rail_coach", "rail_metro", "rail_tram")
MAIN = ("rail_loco", "rail_wagon", "rail_coach")


def buffers(head, hook=True, auto=False):
    def make(v):
        s, z, reach = Bench(v), v.end_z, v.reach
        s.box("BUFFER HEAD", "castiron", (-.035, 0), (.875 - head / 2, .875 + head / 2), (z - .17, z + .17), .03, both=True)
        for y in (.875, -.875):
            s.drum("BUFFER", "chassis", [(0, -.36 if v.near else -reach), (.07, -.36 if v.near else -reach), (.07, -.03), (0, -.03)], (0, y, z), n=(28, 16, 6))
            if v.near:
                s.drum("BUFFER SLEEVE", "chassis", [(0, -reach), (.11, -reach), (.10, -.3), (0, -.3)], (0, y, z), n=(28, 16, 6))
        s.box("END BEAM", "chassis", (-reach, -reach + .03), (-1.25, 1.25), (z - .24, z + .2), .005, 1)
        if hook:
            s.box("DRAW HOOK", "steel", (-reach, -.30), (-.03, .03), (z - .05, z + .05), .01, 1)
            if v.near:
                s.rail("SCREW COUPLING", "steel", [(-.33, 0, z), (-.31, 0, z - .2), (-.33, 0, z - .42)], .025, 8)
        if auto:
            s.box("COUPLER HEAD", "steel", (-.34, -.03), (-.17, .17), (z - .2, z + .12), .03)
        return s.ready()
    return make


def head(w, h, mat="steel", cover=False):
    """A coupler that meets the other in the middle: bar and head."""
    def make(v):
        s, z, reach = Bench(v), v.end_z, v.reach
        s.box("COUPLER BAR", "chassis", (-reach, -.2), (-.07, .07), (z - .07, z + .07), .02)
        s.box("COUPLER HEAD", mat, (-.24, 0), (-w / 2, w / 2), (z - h / 2, z + h / 2), .03)
        if v.near and not cover:
            s.box("COUPLER CONE", "castiron", (-.02, .06), (.06, .14), (z - .04, z + .04), .03)
        return s.ready()
    return make


def bar(v):
    s, z = Bench(v), v.end_z
    s.box("FIXED BAR", "chassis", (-v.reach, 0), (-.06, .06), (z - .06, z + .06), .02)
    # The draw pocket hangs from the end cross beam.
    s.box("DRAW POCKET", "chassis", (-v.reach - .085, -v.reach + .025), (-.11, .11),
          (min(z - .075, v.floor - .16), max(z + .075, v.floor - .08)), .008, 1)
    return s.ready()


A = dict(asks=("end_z", "reach"), close=False)
BAR = dict(asks=("end_z", "reach", "floor"), close=False)
MODULES = (
    End("screw", "Buffers and screw coupling", buffers(.45), weight=9, kinds=MAIN, joins=("screw",), heads=.45, mass=.55, **A),
    End("screw_wide", "Buffers with wide heads and screw coupling", buffers(.65), weight=2, kinds=MAIN, joins=("screw",), heads=.65, mass=.65, **A),
    End("shunting", "Buffers and a shunting coupler", buffers(.55, auto=True), weight=.5, kinds=("rail_loco",), joins=("screw",), heads=.55, mass=.9, **A),
    End("auto", "Automatic coupler, type 10", head(.42, .38), weight=3, kinds=("rail_loco", "rail_coach"), joins=("type10",), height=(1.02, 1.04, 1.025), apart=.02, reach=.45, mass=.5, **A),
    End("both", "Buffers and an automatic coupler", buffers(.55, hook=False, auto=True), weight=.3, kinds=MAIN, joins=("screw", "type10"), height=(.94, 1.065, 1.03), heads=.55, mass=1.0, **A),
    End("metro", "Metro coupler", head(.34, .30), weight=3, kinds=("rail_metro",), joins=("metro",), height=(.6, .9, .75), apart=.03, reach=.35, mass=.3, **A),
    End("tram", "Tram coupler behind a flap", None, weight=3, kinds=("rail_tram",), joins=("tram",), height=(.45, .6, .5), apart=.03, reach=.05, mass=.1),
    End("knuckle", "American knuckle coupler", head(.36, .34, "castiron"), weight=1, kinds=MAIN, joins=("knuckle",), height=(.80, .876, .838), apart=.08, reach=.55, mass=.6, **A),
    End("sa3", "Russian automatic coupler", head(.40, .36, "castiron"), weight=.3, kinds=MAIN, joins=("sa3",), height=(.98, 1.08, 1.05), apart=.1, reach=.5, mass=.6, **A),
    End("link", "Link and pin, field railway", bar, weight=.1, kinds=("rail_loco", "rail_wagon"), joins=("link",), height=(.25, .45, .35), apart=.1, reach=.15, mass=.02, **BAR),
    # ---- inside a unit
    End("bar", "Fixed bar to the next one", bar, weight=1, kinds=ALL, joins=("bar",), height=(.4, 1.1, .8), apart=1.0, reach=.35, mass=.15, **BAR),
    End("shared", "On a bogie shared with the next one", None, weight=1, kinds=("rail_wagon", "rail_coach", "rail_metro", "rail_tram"), joins=("joint",), height=(.3, 1.2, .8), apart=1.0, reach=.35, support="shared"),
    End("rests", "Rests on the next one", None, weight=1, kinds=("rail_wagon", "rail_coach", "rail_metro", "rail_tram"), joins=("joint",), height=(.3, 1.2, .8), apart=1.0, reach=.35, support="rests"),
    End("carries", "Carries the next one's end", None, weight=1, kinds=("rail_wagon", "rail_coach", "rail_metro", "rail_tram"), joins=("joint",), height=(.3, 1.2, .8), apart=1.0, reach=.35, support="carries"),
    End("hangs", "Arms that rest in the middle of the next one", None, weight=.1, kinds=("rail_wagon",), joins=("arm",), height=(.3, 3.0, 1.75), apart=2.0, reach=0.0, support="rests", deep=7.95),
    End("holds", "Holds the arms of the next one in its middle", None, weight=.1, kinds=("rail_wagon",), joins=("arm",), height=(.3, 3.0, 1.75), apart=2.0, reach=0.0, support="carries", deep=7.95),
)
