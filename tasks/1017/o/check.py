"""1017o. Compare the same eight installations on two revisions with the project's bpy Python.

Run with PYTHONPATH set to the checkout to measure. Save stdout from the starting
revision, then pass that JSON file to this script on the task revision. The comparison
is by finding kind, ordered part names and multiplicity. It doesn't suppress old rows.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy  # noqa: F401
from fresing_render.core import build_check
from fresing_render.core.vehicles import kit, spec, truck_frame


CASES = (
    ("long_round", {"cab": "high"}),
    ("site", {}),
    ("electric", {}),
    ("old_bonnet", {}),
    ("old_bonnet", {"bonnet": "short"}),
    ("town", {"cab": "crew", "drive": "right"}),
    ("long_square", {"cab": "high", "drive": "right"}),
    ("electric", {"cab": "low_entry", "drive": "right"}),
)


def measure(kind, options):
    sp = spec.new("truck", design="truck_"+kind, seed=3, quality="full")
    for field, value in options.items():
        sp = spec.change(sp, **{field: value})
    sp = spec.change(sp, cab_set="show")
    model = truck_frame.make(sp, "full", True)
    triangles = kit.triangles(model.parts)
    rows = build_check.check(model, "full")
    assert triangles <= 1_500_000
    return {"triangles": triangles, "rows": Counter(f"{q.kind} {q.names}" for q in rows)}


if __name__ == "__main__":
    before = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) == 2 else None
    now = {}
    failed = False
    for kind, options in CASES:
        case = " ".join((kind, *options.values()))
        now[case] = result = measure(kind, options)
        print(case, result["triangles"], sum(result["rows"].values()), file=sys.stderr)
        if before is not None:
            extra = result["rows"] - Counter(before[case]["rows"])
            if extra:
                failed = True
                print(case, extra, file=sys.stderr)
    print(json.dumps(now, indent=2))
    sys.exit(int(failed))
