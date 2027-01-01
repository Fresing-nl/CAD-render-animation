"""Run from the root with the project's Python, giving an output directory and 'survey' or 'details'."""
from pathlib import Path
import sys

import bpy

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


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    sheet.keep()
    for title, spec, view in survey():
        sheet.picture(spec + " level=close !colour @cam=" + ",".join(map(str, view)), str(folder / (title + ".jpg")), 720, 3)
