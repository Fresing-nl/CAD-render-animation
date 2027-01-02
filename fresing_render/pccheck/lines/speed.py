"""1054a. Full and Stress share a windowed run in a separate copy of the app."""
from pathlib import Path

from ..checks import F, line
from ..core import Skipped


def command(exe, answer):
    script = Path(__file__).resolve().parents[1] / "speed_child.py"
    return [exe, "-p", "0", "0", "3840", "2160", "--app-template", "fresing_render",
            "--python", str(script), "--", str(answer)]


@line("app.speed", "Record what is slow in a 4K window", "next", (F,), order=2085,
      what="Turn, zoom, open five panels and hover on the test machine and a one square kilometre place")
def speed_check(ctx):
    from .. import stress
    exe = stress.orbit_program()
    if not exe:
        raise Skipped("No Blender program with a window")
    folder = Path(ctx.work) / "speed"
    folder.mkdir(exist_ok=True)
    answer = str(folder / "result.json")
    result = stress.run_orbit_child(command(exe, answer), answer, str(folder / "window.log"), timeout=240)
    if "error" in result:
        raise RuntimeError(result["error"])
    for model in ("machine", "place"):
        row = result[model]
        if min(row["turn"], row["zoom"]) <= 0 or row["panels"] != 5 or row["hover"] <= 0:
            raise RuntimeError("The speed check missed part of the view or the panels")
        for key, unit in (("turn", "pictures/s"), ("zoom", "pictures/s"), ("five panels", "ms"),
                          ("hover", "ms"), ("longest wait", "ms"), ("pictures", ""), ("view triangles", "")):
            ctx.metric(model + " " + key, row[key], unit)
    return (f"{result['width']} x {result['height']}. Turning, pictures a second: "
            f"machine {result['machine']['turn']}, place {result['place']['turn']}")
