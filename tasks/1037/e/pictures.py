"""From the repository root, ~/venv/bin/python tasks/1037/e/pictures.py <folder> [shot ...]."""

import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root), str(root / "tools"), str(root / "tasks" / "0893")]
import cab_sheet as C  # noqa: E402
import shots_d as D  # noqa: E402

race = dict(body="race_team", body_open="set", body_length=9.0, body_cargo="cars")
shots = {}


def view(key, choices, eye, target, lens=27):
    shots[key] = (choices, eye, target, lens, dict(colour=D.RED, cab=False, shape=0.70))


view("rack", race, (8.28, -0.60, 1.15), (7.12, -0.86, 0.64), 29)
view("workshop", race, (8.61, -0.08, 1.49), (5.15, 0.12, 1.02), 18)
view("bench", race, (5.68, -0.23, 1.65), (4.96, 0.94, 1.02), 24)
view("jack", race, (8.58, 0.08, 0.92), (8.02, -0.89, 0.42), 26)
view("straps", dict(body="car_box", body_open="rear", body_cargo="cars", body_hold="straps"), (5.36, 1.13, 0.50), (4.44, 0.78, 0.51), 29)
view("parcels", dict(body="parcel", body_open="all", body_cargo="parcels", body_length=6.0), (5.89, -0.38, 1.46), (5.05, 0.86, 1.13), 28)
view("hooks", dict(body="reefer", body_open="rear", body_meat="yes", body_length=7.2), (7.16, -0.24, 2.26), (6.12, 0.05, 2.46), 28)
view("horses", dict(body="horse_box", body_open="all", body_length=7.0), (7.48, 0.78, 1.66), (5.65, -0.39, 1.12), 22)
view(
    "trolleys", dict(body="catering", body_open="rear", body_cargo="trolleys", body_length=6.0), (6.26, -0.28, 1.09), (5.25, 0.48, 0.92), 21
)
view("rail", dict(body="box", body_open="rear", body_rails="two", body_length=6.0), (5.13, 0.53, 1.81), (5.67, 1.18, 1.61), 46)
view("crates", dict(body="beverage", body_open="all", body_cargo="crates"), (3.88, 2.75, 1.44), (3.02, 1.18, 0.96), 28)
view("pallets", dict(body="curtain", body_open="all", body_cargo="pallets"), (4.12, 2.70, 1.17), (3.44, 1.04, 0.91), 27)


view("gas", dict(body="food_truck", body_open="all", body_gas="yes"), (0.78, 0.13, 1.08), (0.47, 1.01, 0.60), 29)
view("lift", dict(body="race_team", body_open="set", body_length=9.0), (8.44, -0.06, 1.59), (10.46, -0.08, 0.24), 22)
view("vice", race, (7.02, -0.24, 1.58), (7.34, 0.94, 1.28), 31)
view("bars", dict(body="box", body_open="rear", body_cargo="cages", body_length=6.0), (6.48, 0.14, 1.30), (5.24, 0.57, 1.12), 26)


shots["rail"][4]["brighter"] = 0.10
shots["horses"][4]["brighter"] = 0.63
shots["crates"][4]["brighter"] = 0.76


def softbox(cam, at, to, lens):
    """One soft light over the photographer, to see inside a closed roof."""
    import bpy
    from mathutils import Vector

    aim(cam, at, to, lens)
    cam.data.clip_start = 0.016
    light = bpy.data.lights.new("Softbox", "AREA")
    light.shape, light.size, light.energy = "DISK", 0.76, 25
    if abs(at[1]) > 2.7:
        light.size, light.energy = 2.2, 14
    if lens == 46:
        light.energy = 5
    obj = bpy.data.objects.new("Softbox", light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(at) + Vector((0, 0.04, 0.20))
    obj.rotation_euler = (Vector(to) - obj.location).to_track_quat("-Z", "Y").to_euler()


if __name__ == "__main__":
    aim, C.aim = C.aim, softbox
    D.shoot(
        {k: shots[k] for k in sys.argv[2:] or shots},
        str(Path(sys.argv[1]).resolve()),
        wide=int(os.getenv("WIDTH", "1152")),
        samples=int(os.getenv("SAMPLES", "16")),
    )
