"""1017f. Look at the actual meshes, including mounts, on both hands of the cab."""
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, truck_frame as F


def sizes():
    for cab in F.modules("cab"):
        sp = V.new("truck", design="truck_" + cab.id)
        for size in V.field_of(sp, "cab").ids():
            yield V.change(sp, cab=size)


def drawing(piece):
    return modular.placed(modular.model_of(piece, "close", True, F.BUDGET), piece)


def test_lamp_rail_clears_the_opening():
    for sp in sizes():
        lay = F.FRAME.layout(V.change(sp, roof=["light_bar"]))
        x, length, width = lay.room.blocks[0].vent
        bar = next(p for p in lay.pieces() if p.module.id == "light_bar")
        model = drawing(bar)
        for part in model.parts:
            lo, hi = part.V.min(0), part.V.max(0)
            assert lo[0] > x + length/2 + .03 or lo[1] > width/2 + .03 or hi[1] < -width/2 - .03, (sp["design"], sp["cab"], part.name)
        assert {"ROOF SEAL", "SHOE BOLT", "CABLE GLAND", "LAMP LEAD"} <= {p.name for p in model.parts}
