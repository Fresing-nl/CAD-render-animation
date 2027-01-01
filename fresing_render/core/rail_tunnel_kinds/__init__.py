"""The ways a railway tunnel begins, one file each (task 0904i): ``MOUTH`` = its row (``rail_work_row.Mouth``) and ``build(m, e)`` = its shape on the end ``e``
(``rail_tunnel_shapes.End``). It may have ``ground(s, e, d, y, H, out)`` = the ground of its front, metres ``d`` before the hill's face. A new one = a file, its name in
``ORDER``."""

from __future__ import annotations

import importlib

ORDER = ("wings", "stone", "brick", "rock", "hood", "cover", "gallery", "ramp")


def load() -> dict:
    return {i: importlib.import_module(f"{__name__}.{i}") for i in ORDER}
