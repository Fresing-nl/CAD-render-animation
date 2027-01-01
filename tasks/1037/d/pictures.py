"""Run from the root with the project's Python, giving an output directory, pass and optional shot names.
survey = five old views per truck (use with the base commit). details = Close-up.
second and final = Full. The two cutaways omit parts of the real model, using its own coordinates.
"""
from pathlib import Path
import sys

import bpy  # noqa: F401

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import truck_special_sheet as sheet  # noqa: E402

BODIES = dict(zip("elrtc", "engine ladder rescue tank command".split()))


def survey():
    from fresing_render.core.vehicles import truck_frame
    for k, body in BODIES.items():
        text = f"fire_{body}" + (" back=open" if k in "et" else " pose=legs" if k == "l" else "")
        lay = truck_frame.FRAME.layout(sheet.spec(text)[0])
        size = lay.size()
        z = 1.65 - lay.frame_z
        front, rear = lay.body_front - size.front, lay.body_front - size.rear
        mid = lay.bed / 2
        for name, camera in (
            ("rear", (rear + 1.50, 0, z, rear, 0, z, 10)),
            ("left", (mid, 2.77, z, mid, 1, z, 9)),
            ("right", (mid, -2.77, z, mid, -1, z, 9)),
            ("front", (front - 1.50, 0, z, front, 0, z, 9)),
            ("roof", (mid, .04, size.height - lay.frame_z + 1.50, mid, 0, 2, 10)),
        ):
            yield f"{k}_{name}", text, camera


def details():
    yield "drive", "fire_tank back=open bumper=yes", (6.36, -9.20, 2.8, 1.65, 0, .94, 43)
    yield "shaft", "fire_tank back=open bumper=yes", (4.65, 5.90, -.45, 2.67, 0, .36, 35)
    yield "centre", "fire_ladder pose=work raised=54 turned=0 out=55", (2.31, -2.40, 2.8, 4.13, 0, .95, 44)
    yield "whole", "fire_engine back=open", (10.35, 10.1, 4.06, 1.66, 0, .88, 42)
    yield "reach", "fire_ladder pose=work raised=50 turned=90 out=65 bend=40", (25, 16, 8, 3.3, 5, 7.6, 24)
    yield "pump", "fire_tank back=open", (7.12, .10, .83, 5.18, 0, .81, 19)
    yield "couplings", "fire_engine trolleys=none back=open", (6.62, .55, .56, 5.13, .015, .36, 34)
    yield "legs", "fire_ladder pose=legs", (3.99, 4.65, .38, 2.45, 1.77, -.41, 37)
    yield "pivot", "fire_ladder pose=work raised=54 turned=-24 out=55", (2.1, -3.2, 2.6, 4.25, -.1, 1.12, 38)
    yield "cart", "fire_engine", (7.25, 1.40, .65, 5.68, .10, .09, 30)
    yield "side", "fire_engine", (5.8, 4.40, 1.12, 3.25, 1.15, .66, 32)
    yield "ladder", "fire_engine monitor_up=18", (6.17, 1.77, 2.49, 4.80, .73, 2.16, 48)
    yield "mast", "fire_rescue mast=up", (-.85, 1.3, 6.86, .64, 0, 6.94, 44)
    yield "wiring", "fire_rescue mast=up", (2.12, -1.32, 7.24, .64, 0, 6.94, 44)
    yield "boxes", "fire_rescue lids=open mast=up", (5.98, 1.5, 3.9, 3.09, .12, 2.43, 35)
    yield "entry", "fire_command door=open awning=1.8", (2.62, -5.23, 1, 1.10, -1.60, .62, 22)
    yield "monitor", "fire_tank monitor_turn=25 monitor_up=12", (-.25, 1.75, 3.17, 1.25, .02, 2.49, 39)
    yield "beacons", "fire_tank", (-4.2, 1.52, 2.59, -1.51, 0, 1.96, 38)


def cutaway(title):
    from fresing_render.core.vehicles import truck_frame as frame

    def make(spec, level):
        pieces = frame.FRAME.layout(spec).pieces()
        m = frame.joined([p for p in pieces if p.kind == "body"], [], level, False, frame.BUDGET)
        if title == "shaft":
            m.parts = [p for p in m.parts if p.name.startswith(("PUMP PTO", "PUMP SHAFT", "PUMP FLANGE", "PUMP CASING", "PUMP PIPE",
                       "PTO INPUT", "CARDAN", "SHAFT", "TANK SUCTION", "SUCTION VALVE", "DELIVERY TEE", "PUMP VALVE"))]
            m.parts += frame.joined([p for p in pieces if p.kind == "gearbox"], [], level, False, frame.BUDGET).parts
            return m
        keep = {
            "drive": ("PUMP PTO", "PUMP SHAFT", "PUMP FLANGE", "PUMP CASING", "PUMP PIPE", "PUMP VALVE", "PTO INPUT",
                      "CARDAN", "SHAFT", "TANK S", "WATER CELL", "DELIVERY", "BUMPER MAIN", "MONITOR", "SUCTION VALVE",
                      "CANNON", "COUPLING", "SWIVEL", "NOZZLE", "HANDWHEEL"),
            "centre": ("TURNTABLE RING", "OIL SWIVEL", "SLIP RING", "ROTARY", "CONTROL CABLE", "FIXED SUPPLY", "HOSE BUNDLE",
                       "TURRET BLOCK", "CYLINDER", "LIFT ", "RAM ", "GLAND", "ROD EYE"),
        }[title]
        roof = frame.FRAME.layout(spec).frame_z + 1.0
        m.parts = [p for p in m.parts if p.name.startswith(keep)
                   and (not p.name.startswith("COUPLING") or p.V[:, 2].mean() < roof)]
        return m

    return make


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    from fresing_render.core.vehicles import truck_frame as frame

    sheet.keep()
    complete = frame.make
    original = sys.argv[2] == "survey"
    for title, spec, view in survey() if original else details():
        if sys.argv[3:] and title not in sys.argv[3:]:
            continue
        camera = "@cam=" + ",".join(map(str, view))
        width, samples = (720, 3) if original else (1040, 6) if sys.argv[2] == "final" else (830, 4)
        level = "full" if sys.argv[2] in ("second", "final") else "close"
        if title in ("drive", "centre", "shaft"):
            frame.make = cutaway(title)
        try:
            sheet.picture(spec + f" level={level} !colour " + camera, str(folder / (title + ".jpg")), width, samples)
        finally:
            frame.make = complete
