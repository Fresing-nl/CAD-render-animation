"""0890e4 · A walking pontoon and a separate, unpowered receiving hopper."""

from dataclasses import replace

from ..backhoe import SIZES, Pontoon
from ..ship_frame import SHELF, ShipFrame, Type, joined, start
from ..ship_space import Layout

DESIGN = start(
    Type(
        "backhoe_dredger",
        "Backhoe dredger",
        "offshore",
        (35.87, 72, 48),
        SIZES,
        usual={
            "hull": "walking_pontoon",
            "ends": [["backhoe", {}]],
            "house": "none",
            "deck": "none",
            "drive": "none",
            "load": "none",
            "funnel": "none",
            "stands": [],
            "top": [],
            "cranes": [],
            "hull_scoop": 12,
        },
        slim=(2.6, 4.2),
        flat=(4, 14),
        free=0.18,
        vessel="BARGE",
        knots=5,
        scheme="BLACK_BLUE",
        about="A backhoe on three legs loads a barge alongside. The rear leg walks the pontoon to its next cut.",
    )
)


# At rest the bed carries the difference between the displacement at the
# floating and working marks, plus whatever is currently in the bucket.
# Keep the general frame's water figures for the scene, but do not report
# release of the preload as ballast being pumped aboard during a step.
class WalkingLayout(Layout):
    def facts(self, **more):
        # Resolve the backhoe's own shelf fact. The cutter alone supplies
        # the eight dimensions of a ladder slot in the shared "cuts" fact.
        return {**super().facts(**more), "@": (SHELF, self)}

    def weigh(self):
        if not isinstance(self.form, Pontoon):
            return super().weigh()
        self.draught = self.form.draught
        super().weigh()
        self.reaction = self.form.support + 1.8 * self.form.plan.retained
        ballast_height = self.form.ballast * min(self.depth, 1.9 * self.draught)
        kg = (self.kg * self.weight + self.reaction * ballast_height) / (self.weight + self.reaction)
        self.gm += self.kg - kg
        self.kg = kg

    def figures(self):
        result = super().figures()
        if isinstance(self.form, Pontoon):
            mass = self.weight + self.reaction
            result.update(
                weight=round(mass, 1),
                ballast=round(mass - self.laden, 1),
                water_support=round(self.weight, 1),
                leg_support=round(self.reaction, 1),
                carries=round(mass - self.light, 1),
            )
        return result


class WalkingFrame(ShipFrame):
    def work_out(self, sp):
        return WalkingLayout(sp)


_frame = WalkingFrame()
DESIGN = replace(
    DESIGN,
    frame=_frame,
    floats=lambda sp: _frame.layout(sp).floats(),
    size=lambda sp: _frame.layout(sp).size(),
    make=lambda sp, level="near": joined(_frame.layout(sp), level),
)
