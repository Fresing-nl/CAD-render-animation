"""Static estimates for the examples in the 1037d pictures. Run with the project's Python."""
import sys
from pathlib import Path

import bpy  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import truck_special_sheet as sheet  # noqa: E402
from fresing_render.core.vehicles.bodies import fire_ladder  # noqa: E402
from fresing_render.core.vehicles.truck_frame import FRAME  # noqa: E402

# Mass in tonnes at metres behind axle 1. Water and foam at 1 kg/l. See REF.md.
# Two seats over axle 1, seven in the crew module. Other appliances carry three.
EXAMPLES = {
    "engine": (2.12, [(2, 0), (7, 1.55)], .50),
    "ladder": (0, [(3, 0)], .75),
    "rescue": (0, [(3, 0)], 2.20),
    "tank": (4.50, [(3, 0)], .20),
    "tank water=w5": (5.50, [(3, 0)], .20),
    "tank length=6.9 axles=6x4 water=w6": (6.50, [(3, 0)], .20),
    "command": (0, [(3, 0)], 1.20),
}


def reactions(text):
    liquid, seats, kit = EXAMPLES[text]
    lay = FRAME.layout(sheet.spec("fire_" + text)[0])
    # Remove the app's automatic, partly front-weighted payload. Keep the
    # actual dry reaction including cab, body, crane and chassis accessories.
    centre = -lay.body_front + lay.bed / 2
    span = -sum(x for x, *_ in lay.xs[1:]) / (len(lay.xs) - 1)
    dry = lay.on_front - .6 * lay.load * max(0, span - centre) / span
    first = (1.78 if text == "engine" else .50) + .04
    tank = -lay.body_front + (first + lay.bed - .90) / 2
    loads = [(liquid, tank), (kit, centre), *((n * .1, x) for n, x in seats)]
    front = dry + sum(m * (1 - x / span) for m, x in loads)
    total = lay.empty + sum(m for m, x in loads)
    return span, lay.empty, dry, tank if liquid else 0, front, total - front, total, lay.most


def projections():
    """Find the last 5% extension on the three-person side-on example at each angle."""
    for angle in range(0, 76, 15):
        for out in range(100, -1, -5):
            spec = f"fire_ladder pose=work turned=90 raised={angle} out={out}"
            try:
                lay = FRAME.layout(sheet.spec(spec)[0])
            except ValueError as exc:
                if "reach" not in str(exc):
                    raise
                continue
            g = fire_ladder.shape(lay.body_values())
            radius, floor = fire_ladder.cage_position(g)
            yield angle, out, radius, floor + lay.frame_z
            break


if __name__ == "__main__":
    for truck in EXAMPLES:
        print(truck, *(f"{value:.2f}" for value in reactions(truck)))
    for angle, out, radius, floor in projections():
        print(f"{angle}° {out}% {radius:.2f} {floor:.2f}")
