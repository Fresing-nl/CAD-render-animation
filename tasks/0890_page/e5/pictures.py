"""Rebuild the production ship review pictures with the actual ship renderer. Optional shot names as arguments."""
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "tasks/0890/e5"


def camera(at, aim, lens, look="day"):
    return dict(at=at, aim=aim, lens=lens, look=look)


def detail(aim, direction, lens=24, look="day"):
    """Stand three metres from the fitting. Coordinates relative to the weather deck."""
    point = [*aim[:2], aim[2] + 9.406]
    eye = [a + 3 * d / math.hypot(*direction) for a, d in zip(point, direction)]
    return camera(eye, point, lens, look)


def render(cams, width=940, samples=6, **choices):
    if len(sys.argv) > 1:
        cams = {k: v for k, v in cams.items() if k in sys.argv[1:]}
    if not cams:
        return
    subprocess.run([sys.executable, str(ROOT / "tools/ship_pictures.py"), "--design", "production_ship",
                    "--set", json.dumps(dict(name="", port="", **choices)), "--level", "close",
                    "--cam", json.dumps(cams), "--out", str(OUT), "--width", str(width), "--samples", str(samples),
                    "--quality", "84", "--dirt", ".62", "--exposure", "-.24"], check=True)


if __name__ == "__main__":
    render(dict(profile=camera([0, -530, 20], [0, 0, 45], 60),
                bow=camera([260, 196, 146], [18, 0, 33], 40),
                stern=camera([-259, -191, 81], [-23, 0, 35], 39),
                grey=camera([-191, -92, 63], [-106, 0, 23], 42, "grey"),
                dusk=camera([-280, 226, 62], [-15, 0, 35], 39, "dusk")), 1090, 7)
    render(dict(walk=camera([-73, 0, 15.056], [24, 0, 16], 23),
                bridge=camera([-94.5, 1, 30.05], [-90, 0, 30.1], 21),
                aerial=camera([34, 86, 81], [6, 0, 17], 41),
                wheel=detail([44, 12, 6.92], [-.35, -1, .6]),
                saddle=detail([18.239, 10.4, 4.93], [-.7, -1, .27]),
                manway=detail([23, 14.5, 7.14], [.36, 1, .08]),
                pump=detail([25.3, 8.07, 4.84], [-.34, -1, .45]),
                fan=detail([25.23, -14.86, 17.27], [.15, -.5, 1]),
                swivel=detail([79, 1.8, 24.5], [.5, 1, .18]),
                pulley=detail([.70, 23.6, 31.34], [.45, 1, .35], 19),
                coupling=detail([-132, -15.825, 10.15], [-.86, -.6, .22]),
                hub=detail([-125.5, -17.69, 5.65], [-.6, -1, .32], 19),
                night=detail([44, 12, 6.92], [-.35, -1, .6], 21, "dusk"),
                evening=camera([-45, 28, 15.056], [19, 18, 19], 24, "dusk"),
                escape=detail([-104.95, -23, 12.5], [-1, -.2, .4], 18),
                gallery=detail([-101, -16.7, 10], [1, -.65, .25], 21)), 800, 6)
    render(dict(compact=camera([-198, 180, 51], [-14, 0, 31], 38)), length=215,
           stands=[["oil_cells", {"fill": 0}], "offload", "refuge", "process", "flare"])
    render(dict(spread=camera([285, 277, 109], [18, 0, 34], 40),
                porch=camera([42, 66, 26], [13, 27, 13], 38)), length=322,
           stands=[["oil_cells", {"fill": 100}], "offload", "refuge", ["process", {"lift": "work"}], "flare"])
