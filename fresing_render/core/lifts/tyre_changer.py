"""Tyre changer: for cars a turntable with four jaws, a swing arm with its mounting head, a bead breaker and pedals; for trucks a chuck on an arm over a carriage."""
from __future__ import annotations

import math

from . import Choice, Kind, Lift
from . import _kit as K

SIZES = {"car": {"label": "cars, rims to 26 in", "load": 80, "truck": False}, "truck": {"label": "trucks, rims to 27 in", "load": 1200, "truck": True}}


class TyreChanger(Lift):
    def setup(self):
        t = self.n["truck"]
        self.low, self.high = (1.00, 1.00) if not t else (.62, 1.05)

    def nodes(self, h):
        return {"chuck": K.at(0, 0, h - self.low)}

    def shapes(self, b):
        (self._truck if self.n["truck"] else self._car)(b)

    def _car(self, b):
        b.box("CABINET", "paint", -.30, .42, -.34, .34, .06, .80, .02)
        b.box("CABINET FOOT", "dark", -.32, .44, -.36, .36, 0, .06, .006)
        b.box("CABINET TOP", "dark", -.31, .43, -.35, .35, .80, .825, .006)
        # turntable: a square plate with four jaws in its slots
        b.rod("TABLE SHAFT", "dark", (.05, 0, .82), (.05, 0, .955), .085)
        o = K.rounded([(.05 + .30 * math.cos(math.radians(a)), .30 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)], [.09] * 4, 5)
        b.plate("TURNTABLE", "steel_worn", o, K.TOP, .955, .980, .003)
        for k in range(4):
            def jaw():
                b.box("JAW", "steel_worn", .165, .235, -.038, .038, .980, 1.004, .004)
                b.box("JAW", "dark", .205, .240, -.030, .030, 1.004, 1.052, .005)
                if b.near:
                    b.box("JAW SLOT", "black", .07, .245, -.014, .014, .9802, .981, 0)
            b.turned(K.at(.05, 0, 0, K.rz(math.radians(45 + 90 * k))), jaw)
        # the column behind with its tilting arm
        b.box("COLUMN", "paint", -.52, -.36, -.09, .09, .10, 1.72, .012)
        b.box("COLUMN FOOT", "paint", -.52, -.28, -.10, .10, .06, .60, .01)
        b.box("ARM", "paint", -.40, .02, -.045, .045, 1.62, 1.72, .008)
        b.rod("HEAD BAR", "chrome", (-.10, 0, 1.12), (-.10, 0, 1.96), .021)
        if b.near:
            b.box("BAR CLAMP", "dark", -.155, -.045, -.06, .06, 1.60, 1.74, .008)
            b.rod("LOCK HANDLE", "black", (-.10, -.06, 1.67), (-.10, -.14, 1.67), .018)
            b.plate("MOUNT HEAD", "steel_worn", K.rounded([(-.13, 1.06), (-.05, 1.05), (.02, 1.085), (-.02, 1.115), (-.08, 1.13), (-.13, 1.13)], [.01, .02, .012, .02, .01, .01], 4), K.SIDE, -.028, .028, .006)
        # the bead breaker on the right side: arm, blade, cylinder, rubber plate
        y = -.36
        b.box("BREAKER PAD", "rubber", -.06, .28, y - .018, y + .002, .22, .56, .006)
        b.tube("BREAKER ARM", "paint", K.rounded_line([(-.34, y - .02, .40), (-.34, y - .42, .40), (.10, y - .42, .40)], .10), .024)
        if b.near:
            b.plate("BREAKER BLADE", "steel_worn", K.rounded([(.02, .24), (.20, .24), (.22, .40), (.20, .56), (.02, .56), (0, .40)], [.05] * 6, 3), K.SIDE, y - .385, y - .375, .003)
            b.rod("BREAKER HANDLE", "black", (.10, y - .42, .40), (.10, y - .42, .62), .015)
            for k in range(4):                                                                                          # pedals
                b.box("PEDAL", "zinc", .44, .54, -.24 + k * .14, -.18 + k * .14, .09, .102, .003)
                b.box("PEDAL RUBBER", "rubber", .48, .54, -.24 + k * .14, -.18 + k * .14, .102, .110, .002)
            b.rod("AIR FILTER", "glass", (-.42, .13, .80), (-.42, .13, .92), .026)
            b.rod("AIR GAUGE", "label", (-.42, .165, .98), (-.42, .185, .98), .032)
            b.box("GREASE POT", "yellow", .30, .40, .345, .44, .60, .70, .01)
            b.box("LEVER HOLDER", "dark", -.20, -.12, .342, .38, .55, .60, .003)
            b.rod("TYRE LEVER", "chrome", (-.16, .362, .45), (-.16, .362, .98), .009)
            b.tube("AIR HOSE", "cable", [(-.42, .13, .80), (-.45, .20, .60), (-.44, .16, .30), (-.36, .10, .12)], .007, spline=5)
        if self.sp["helper"] == "yes":                                                                                    # the arm that presses stiff tyres
            b.box("HELPER COLUMN", "grey", -.50, -.40, .20, .30, .10, 1.86, .008)
            b.box("COLUMN TIE", "grey", -.52, -.38, .05, .25, .30, .42, .005)
            b.box("HELPER ARM", "grey", -.45, .10, .22, .28, 1.40, 1.47, .006)
            b.rod("HELPER BAR", "chrome", (.08, .25, 1.12), (.08, .25, 1.46), .014)
            b.turn("HELPER CONE", "plastic", [(0, 1.06), (.055, 1.06), (.055, 1.08), (.02, 1.13), (0, 1.13)], (.08, .25, 0))

    def _truck(self, b):
        lo = self.low
        b.box("BASE", "paint", -.85, .85, -.62, -.18, .02, .30, .012)
        b.box("BASE BEAM", "paint", -.75, -.52, -.62, .95, .02, .14, .008)
        b.box("BASE BEAM", "paint", .35, .58, -.62, .95, .02, .14, .008)
        b.box("GEAR BOX", "paint", -.55, .05, -.58, -.20, .30, .74, .02)
        with b.on("chuck"):
            b.box("CHUCK ARM", "paint", -.42, -.08, -.30, .16, lo - .14, lo + .14, .015)
            b.rod("CHUCK", "dark", (-.25, .16, lo), (-.25, .26, lo), .13)
            for k in range(4):
                b.turned(K.at(-.25, 0, lo, K.ry(math.radians(45 + 90 * k))), lambda: (b.box("CHUCK ARM", "steel_worn", .08, .25, .17, .24, -.032, .032, .006),
                                                                                       b.box("CLAW", "dark", .205, .25, .20, .36, -.026, .026, .006)))
        b.box("CARRIAGE", "paint", .20, .62, .22, .52, .14, .24, .008)                                                    # the tool carriage
        b.box("TOOL POST", "paint", .34, .46, .30, .42, .24, 1.02, .008)
        b.box("TOOL ARM", "paint", .10, .44, .32, .40, .92, 1.00, .008)
        b.turn("BREAKER DISC", "steel_worn", [(0, -.012), (.10, -.012), (.115, 0), (.10, .012), (0, .012)], (.10, .33, .94), (.35, 1, 0))
        if b.near:
            b.plate("TOOL HOOK", "steel_worn", [(.06, .86), (.14, .86), (.14, .90), (.02, .90), (-.02, .80), (.02, .80)], K.SIDE, .37, .39, .003)
            b.box("WHEEL RAMP", "steel_worn", -.60, .30, .60, .90, .14, .155, .003)
            b.rod("CONTROL POST", "dark", (.72, .60, 0), (.72, .60, .95), .022)
            b.box("CONTROL BOX", "light_grey", .60, .84, .52, .68, .95, 1.07, .012)
            for x in (.66, .78):
                b.rod("CONTROL STICK", "black", (x, .60, 1.07), (x, .60, 1.17), .010)
            b.tube("CONTROL CABLE", "cable", [(.72, .57, .06), (.74, .30, .015), (.80, .0, .02), (.76, -.2, .05)], .010, spline=5)
            b.rod("MOTOR", "grey", (.10, -.40, .40), (.42, -.40, .40), .085)
            b.stripes(-.80, .80, -.62, -.56, .3004, .07)


KIND = Kind("tyre_changer", "Tyre changer", "beside", SIZES, TyreChanger, "car", (Choice("helper", "Second arm for stiff tyres", (("yes", "Yes"), ("no", "No"))),), (), (), "RAL 3020")
