"""Count physical warnings, separating the local fit of paved surfaces from solid-object checks."""
from collections import Counter
import json

import numpy as np

from fresing_render.core import green_plan, world_check as wc


def inspect(rd, stem):
    t = rd.place.terrain
    pieces = []
    for p in rd.details.green:
        x, y, z = p["place"]
        kind = "tree" if p["role"] in green_plan.TREES else "bush"
        pieces.append(wc.Piece(p["id"], kind, (x, y, z), p["size"][2]))
    for p in rd.things:
        kind = p.shape[0]
        if kind not in ("paint", "line", "bay", "mark"):
            pieces.append(wc.Piece("loose/" + p.id, kind, p.at, p.high or 1.))
    check = wc._Check(rd, pieces, None)
    check.standing()
    check.collisions()
    check.entrances()
    check.streets()
    counts = Counter()
    rows = []
    for f in check.found:
        kinds = [check.by_name[key].kind for key in [f.piece, f.other] if key in check.by_name]
        counts[f.code + "/" + "+".join(sorted(kinds))] += 1
        rows.append([f.code, f.piece, f.other, f.point])
    seams = []
    for mesh in rd.details.meshes:
        if mesh.kind in ("way", "drive"):
            v = np.asarray(mesh.vertices)
            gap = v[:, 2] - t.height(*v[:, :2].T)
            seams.append([mesh.kind, mesh.name, float(gap.min()), float(gap.max())])
    result = dict(solids=len(check.solids.items), counts=counts, rows=rows, seams=seams,
                  details=Counter(m.kind for m in rd.details.meshes), notes=rd.notes)
    stem.with_suffix(".audit").write_text(json.dumps(result, indent=1, default=str))
    print("CHECK", counts, flush=True)
