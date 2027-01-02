"""Measure the six invented places. Keep every 1020a finding with its original names."""
from collections import Counter
import json
from pathlib import Path
import sys

import views
from fresing_render.core import bridge_build, bridge_place, place_fit, place_details, world_check


def inspect(name):
    ready = place_fit.work_out(lambda: views.square(name,240),details=place_details.Options())
    d = ready.details
    pieces = []
    for plan in d.bridges:
        pieces.extend(bridge_place.pieces(bridge_build.build(plan,"normal")))
    for p in d.green:
        x,y,z = p["place"]
        width, _, h = p["size"]
        kind = "tree" if p["role"] in ("trees","old_tree","young","dead","avenue","maple") else "bush"
        pieces.append(world_check.Piece(p["id"], kind, (x,y,z), h, width/2, turn=p["turn"], model=f"{p['plant']}/{p['variant']}"))
    result = world_check.inspect(ready,pieces=pieces,seed=17)
    rows = [dict(code=f.code, piece=f.piece, other=f.other, point=[round(float(v),3) for v in f.point],
                 what=f.what) for f in result.findings]
    print(name,len(pieces),len(result.samples),Counter(r["code"] for r in rows),ready.seconds,flush=True)
    return rows


if __name__ == "__main__":
    for name in sys.argv[2:]:
        Path(sys.argv[1],name+".json").write_text(json.dumps(inspect(name),indent=1)+"\n")
