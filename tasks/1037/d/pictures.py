"""Run from the root with the project's Python, giving an output directory and 'survey' or 'details'."""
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
    yield "pump", "fire_tank back=open", (7.02, .10, .87, 5.18, 0, .86, 21)
    yield "couplings", "fire_engine trolleys=none back=open", (6.55, .55, .56, 5.13, .015, .40, 35)
    yield "legs", "fire_ladder pose=legs", (3.99, 4.65, .38, 2.45, 1.77, -.41, 37)
    yield "pivot", "fire_ladder pose=work raised=54 turned=-24 out=55", (2.1, -3.2, 2.6, 4.25, -.1, 1.12, 38)
    yield "cart", "fire_engine", (7.25, 1.40, .65, 5.68, .10, .09, 30)
    yield "side", "fire_engine", (5.8, 4.40, 1.12, 3.25, 1.15, .66, 32)
    yield "ladder", "fire_engine monitor_up=18", (6.98, 2.23, 3.10, 3.88, .53, 2.14, 42)
    yield "mast", "fire_rescue mast=up", (-.85, 1.3, 6.86, .64, 0, 6.94, 44)
    yield "boxes", "fire_rescue lids=open mast=up", (5.98, 1.5, 3.9, 3.09, .12, 2.43, 35)
    yield "entry", "fire_command door=open awning=1.8", (2.62, -5.23, 1, 1.10, -1.60, .75, 25)
    yield "monitor", "fire_tank monitor_turn=25 monitor_up=12", (-.25, 1.75, 3.17, 1.25, .02, 2.49, 39)
    yield "beacons", "fire_tank", (-4.2, 1.52, 2.59, -1.51, 0, 1.96, 38)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    sheet.keep()
    original = sys.argv[2] == "survey"
    for title, spec, view in survey() if original else details():
        if sys.argv[3:] and title not in sys.argv[3:]:
            continue
        camera = "@cam=" + ",".join(map(str, view))
        width, samples = (720, 3) if original else (1152, 10) if sys.argv[2] == "final" else (830, 4)
        sheet.picture(spec + " level=close !colour " + camera, str(folder / (title + ".jpg")), width, samples)
