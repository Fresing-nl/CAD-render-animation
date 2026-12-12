"""Task 0621d: close shots of the openings' looks – ``look_sheet.py`` (0621a) with the cameras of this piece and the
sectional door as the app hangs it (0622a's moving door: panels as ``core/workshop_doors`` makes them, with their
lower edges ``fr_s0`` on the points – the looks' ribs count from them), so the pictures show what the owner sees.

    ~/venv/bin/python tasks/0621/openings_sheet.py --out /tmp/os --sets hall --cams roller_in,sectional_out --res 960
    ~/venv/bin/python tasks/0621/openings_sheet.py --out /tmp/os --time --sets hall --cams corner,in,in_shop

Every option of ``look_sheet.py``; the extra cameras: ``roller_in`` (a roller door close from inside), ``roller_out``,
``sectional_out``, ``sectional_in``, ``door_out`` (a steel door), ``window_out``, ``column`` (a column's foot and its
plate). Pictures of test workshops only.
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import look_sheet as LS  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.blender import maker_looks as ML  # noqa: E402

LS.CAMS.update({   # name: (location, target, lens, exposure)
    "roller_in": ((5.0, 8.2, 1.6), (0.0, 11.6, 2.0), 24.0, 1.6),
    "roller_out": ((6.0, -4.2, 1.6), (9.0, 0.0, 2.0), 26.0, 0.0),
    "sectional_out": ((30.2, -4.6, 1.6), (33.0, 0.0, 2.0), 26.0, 0.0),
    "sectional_in": ((35.5, 5.5, 1.6), (33.0, 0.0, 2.3), 24.0, 1.6),
    "door_out": ((19.0, -3.0, 1.6), (20.5, 0.0, 1.1), 30.0, 0.0),
    "window_out": ((44.0, 1.0, 1.6), (40.0, 4.5, 1.8), 28.0, 0.0),
    "column": ((9.0, 3.6, 1.4), (6.5, 0.4, 0.9), 30.0, 1.6),
})

_build = LS.build


def _moving_sectionals(ws: W.Workshop, weather: str, plain: bool) -> None:
    col = bpy.context.scene.collection
    for o in ws.openings:
        if o.kind != "sectional":
            continue
        old = bpy.data.objects.get(f"opening {o.id} leaf")
        if old is not None:
            bpy.data.objects.remove(old)
        spec = W.opening_spec(ws, o.id)
        m = D.model(spec, D.door_of(o))
        empties = {e.key: e.at for e in m.empties}
        F = Matrix(D.frame(spec))
        for piece in m.pieces:
            part = piece.part
            mats = [ML.material(WL.resolve(k, c), weather, plain) for k, c in zip(part.K, part.M)]
            ob = LS.mesh_object(f"door {o.id} {piece.key}", part, mats, col)
            for name, values in piece.attrs.items():
                a = ob.data.attributes.new(name, "FLOAT", "POINT")
                a.data.foreach_set("value", np.asarray(values, np.float32))
            ob.matrix_world = F @ Matrix.Translation(empties.get(piece.on, (0.0, 0.0, 0.0)))


def build(which: dict, plain: bool, gate: bool, weather: str) -> dict:
    info = _build(which, plain, gate, weather)
    _moving_sectionals(LS.workshop(which, weather), weather, plain)
    return info


LS.build = build

if __name__ == "__main__":
    LS.main()
