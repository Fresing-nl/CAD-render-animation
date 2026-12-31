"""Parts of the library written as one STEP file, as a program of its own (task 0859i): a walkway takes 10 s and more, the app
stays free and Cancel is a kill. Blender's Python, no bpy.

    python part_step_run.py <folder>

``<folder>/job.json`` = {"name", "parts": [{"kind", "s", "name", "at": 4 x 4 mm or null, "poses": {key: 4 x 4}}]}; writes
``<folder>/out.step`` (a plain name: OpenCascade cannot open a path with accents on Windows) and says how far it is as JSON
lines: {"share", "text"} … {"done": {"bodies", "parts"}} or {"error": words}."""
from __future__ import annotations

import importlib
import json
import os
import sys

OUT = "out.step"


def write(job: dict, path: str, say=lambda share, text="": None) -> int:
    """All parts of the job into one STEP file (mm). One part that is not moved is the file's top; else they hang in one
    assembly, each at its place. Returns the count of bodies."""
    app = __package__.rsplit(".", 1)[0]                                  # (whatever Blender called the installed app)
    core = importlib.import_module(app + ".core.parts")
    step = importlib.import_module(app + ".core.parts.step")
    G = importlib.import_module(app + ".demo_model.geom")
    rows, made, nodes = job["parts"], {}, []
    for i, r in enumerate(rows):
        say(0.9 * i / len(rows), r["name"])
        key = json.dumps([r["kind"], r["s"], r["name"], r.get("poses") or {}], sort_keys=True)
        if key not in made:                                              # (the same part twice: one shape, two places)
            made[key] = step.assembly(core.get(r["kind"]), r["s"], r["name"], r.get("poses"))
        nodes.append((made[key], r.get("at")))
    say(0.9, "Writing the file")
    if len(nodes) == 1 and nodes[0][1] is None:
        top = nodes[0][0]
    else:
        top = G.Asm(job["name"])
        for node, at in nodes:
            top.add(node, at)
    G.write_step(top, path)
    return G.count_parts(top)


def main(argv: list) -> int:
    def tell(d):
        sys.stdout.write(json.dumps(d) + "\n")
        sys.stdout.flush()
    try:
        os.chdir(argv[0])
        with open("job.json", encoding="utf-8") as f:
            job = json.load(f)
        n = write(job, OUT, lambda share, text="": tell({"share": round(share, 3), "text": text}))
        tell({"done": {"bodies": n, "parts": len(job["parts"])}})
        return 0
    except MemoryError:
        tell({"error": "the computer's memory is full: write fewer parts at once"})
        return 2
    except Exception as e:  # noqa: BLE001 - told to the user in words, the rest to the log
        import traceback
        traceback.print_exc()
        tell({"error": f"{type(e).__name__}: {e}"})
        return 1


if __name__ == "__main__":
    _app = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path[0] = os.path.dirname(_app)                                  # (not core/ itself: its files are no top modules)
    sys.exit(importlib.import_module(os.path.basename(_app) + ".core.part_step_run").main(sys.argv[1:]))
