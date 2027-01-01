"""1042g · Passenger vehicles. All hinge travel is expressed as a percentage."""
from .spec import Kind, Field, Option, Number

OPENINGS = {"door_fl": "Front left door", "door_fr": "Front right door",
            "door_rl": "Rear left door", "door_rr": "Rear right door",
            "bonnet": "Bonnet", "gate": "Tailgate"}
FIELDS = (Field("driving_side", "Steering wheel", (Option("left", "Left"), Option("right", "Right"))),
          *(Number(k, label, 0, 100, 1, "%", shape=False, group="Open") for k, label in OPENINGS.items()))


def pose(sp):
    return {k: sp[k] / 100 for k in OPENINGS if sp.get(k)}


KINDS = (Kind("car", "Estate", "car", (), pose=pose), Kind("pickup", "Pickup", "car", (), pose=pose))
