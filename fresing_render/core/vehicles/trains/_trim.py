"""The same upholstery through the glass and from a seat (1045)."""
from dataclasses import replace

from ..looks.saloon import TRIMS
from ..train_frame import Field, Option

TRIM = Field("trim", "Inside colours", (Option("usual", "As built"), *(Option(i, t[0]) for i, t in TRIMS.items())))


def finish(model, key):
    if key not in TRIMS:
        return model
    roles = {"rail_seat": "cloth", "rail_first": "cloth", "rail_floor": "floor", "rail_wall": "wall"}
    model.parts = [replace(p, mat=f"room_{roles[p.mat]}_{key}") if p.mat in roles else
                   replace(p, mat=f"room_post_{key}") if p.name.startswith(("GRAB POST", "SPLIT POST", "GRAB RAIL")) else p
                   for p in model.parts]
    model.lamps = [replace(q, colour=TRIMS[key][-1]) if q.kind == "inside" else q for q in model.lamps]
    return model
