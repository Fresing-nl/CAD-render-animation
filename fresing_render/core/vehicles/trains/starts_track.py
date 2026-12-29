"""The vehicles of the train that builds track, and the train (task 0907c). Invented, mixed from several real ones: ``tasks/0907/REF-looks.md``."""
from __future__ import annotations

from .. import words
from ..train_frame import Field, Option, Start, Unit
from ._works import KIND_WORDS

LAYER = {"body": "track_layer", "length": 27.3, "rear": "layer_tail"}
FEEDER = {"body": "track_feeder", "length": 15.4, "pivots": 10.6, "shift": .4, "front": "layer_seat"}
FLAT = {"body": "track_flat", "length": 17.4, "pivots": 12.0}


def start(i, label, usual, tare, about=""):
    return Start(i, label, kind="rail_wagon", usual=usual, tare=tare, about=about, weight=0, colour="RAL 1021", bend=150)


def train(v):
    """The machine, the wagon it rests on, the one the gantry stands on, then the sleepers."""
    k = {} if v.kind == "concrete" else {"kind": v.kind}
    body = {"body_kind": v.kind} if k else {}
    layer = {**body, **({"below": [["lay_unit", {"kind": v.kind}], ["lifted_bogie", {}]]} if k else {})}
    first = {"roof": [["track_gantry", {"holds": v.gantry, **k}]] if v.gantry != "no" else []}
    stacks = {"loads": [["sleepers", {"kind": v.kind}]] * 2} if k else {}
    rows = [("track_layer", layer, "905 9711 014"), ("track_feeder", body, "905 9712 014"), ("track_gantry", first, "905 4556 141"), *(("track_sleepers", stacks, f"905 4556 {142 + n}") for n in range(int(v.wagons)))]
    return tuple((i, {**own, "number": words._checked(n + "-0")}, False) for i, own, n in rows)          # invented numbers, each vehicle its own


MODULES = (
    start("track_layer", "Machine that lays track", LAYER, 72.0, "stands on a crawler in front, rests on the wagon behind it"),
    start("track_feeder", "Track laying: engine and clip wagon", FEEDER, 36.0, "carries the end of the laying machine; clips are pressed on under it"),
    start("track_gantry", "Track laying: rail wagon with gantry", {**FLAT, "body_frames": "no", "body_rails": "end", "body_power": "yes", "roof": ("track_gantry",)}, 38.0),
    start("track_sleepers", "Track laying: sleeper wagon", {**FLAT, "loads": ("sleepers", "sleepers")}, 21.0, "144 sleepers: 86 m of track"),
    Unit("track_train", "Train that builds track", kind="rail_wagon", cars=train, weight=.05, about="lays sleepers and rails in one go; 0 to 4 wagons of sleepers",
         fields=(Field("wagons", "Sleeper wagons", tuple(Option(str(k), str(k)) for k in (2, 1, 3, 4))), Field("kind", "Sleepers", tuple(Option(i, t) for i, t in KIND_WORDS)),
                 Field("gantry", "Gantry", (Option("layer", "With a layer of sleepers"), Option("none", "Empty"), Option("no", "None"))))),
)
