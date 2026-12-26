"""Sweep the drum maths (core/spool, what the app draws) over the brief's ranges: helix / Lebus, 1-8 layers,
rope 20-300 mm. Pure, no Blender."""
import sys, os, math, time, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from fresing_render.core import spool as S
import chk
rows = []
for groove in ("SPIRAL", "LEBUS"):
    for d in (0.020, 0.064, 0.150, 0.300):
        for turns_per_layer in (4, 12):
            for layers in (1, 3, 8):
                r1 = max(8 * d, 0.16)
                pitch = 1.06 * d
                width = turns_per_layer * pitch + d
                sp = S.Spool("DRUM", d, r1=r1, a_lo=-width / 2, a_hi=width / 2, pitch=pitch, groove=groove, layers=layers)
                t = time.time()
                try:
                    path = S.wind(sp)
                except Exception as e:
                    rows.append(dict(groove=groove, d=d, tpl=turns_per_layer, layers=layers, err=str(e)[:120])); continue
                tw = time.time() - t
                c = chk.check(S, path)
                c.update(groove=groove, d=d, tpl=turns_per_layer, layers=layers, total=round(path.total, 2),
                         lc=path.layer_count, wind_s=round(tw, 3))
                rows.append(c)
                print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items()}), flush=True)
json.dump(rows, open("s2_core_sweep.json", "w"), indent=0)
