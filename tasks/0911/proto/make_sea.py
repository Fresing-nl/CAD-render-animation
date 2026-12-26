"""Round 2: the app's ocean types as numbers for the game, and heights the app works out, to compare.   make_sea.py <out>   (any worktree with core/sea.py)"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.expanduser("~/w/boats"))
from fresing_render.core import sea as S, sea_types as ST, web3d_sea as W
out = {}
rng = np.random.default_rng(4)
for t in ("HARBOUR", "NORTH_SEA", "ATLANTIC", "STORM"):
    sp = ST.type_spec(t)
    b = W.block(sp, 1500.0)
    out[t] = {"title": ST.TYPES[t].title if hasattr(ST.TYPES[t], "title") else t, "hs": round(float(S.hs_total(sp)), 2), "wind": float(S.spec_bft(sp)), **{k: b[k] for k in ("rows", "lam", "caps", "deep", "scatter", "sigma", "ripples")}}
    x, y, m = rng.uniform(-300, 300, 40), rng.uniform(-300, 300, 40), rng.uniform(0, 600, 40)
    d = S.drawn(sp)
    out[t]["check"] = np.stack([x, y, m, d.height(x, y, m)], 1).round(6).tolist()
json.dump(out, open(os.path.join(sys.argv[1], "sea.json"), "w"), default=float)
print({k: (v["title"], v["hs"], v["wind"], len(v["rows"]), v["lam"]) for k, v in out.items()})
