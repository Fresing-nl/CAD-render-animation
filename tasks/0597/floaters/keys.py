"""Keys a 60 s Build leaves (study 0597, piece F): 100 floaters (containers, pallets, people, buoys) on the North Sea
type, keyed per frame at 30 fps (location + rotation, as the app keys at Build), each channel thinned to 1 mm / 0.1°
(greedy: a key only where straight lines between kept keys would miss a frame by more). Then their size in a saved
Blender project: keys_blend.py (Blender 5.2.3 as a module) writes the same keys into 100 objects and saves.
Writes results/keys.json.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
import cost  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

N = 100
SECONDS = 60.0


def main():
    b, s = cost.bodies(N)
    spec = T.type_spec("NORTH_SEA")
    w = F.Water(S.drawn(spec), "body", wind=(S.bft_to_ms(spec.wind_bft), 0.0))
    s = F.start_state(b, s.pos[:, :2], yaw=F.euler_of(s.R)[2], water=w)
    P, R, _ = F.run(b, s, w, SECONDS)
    eul = np.unwrap(np.stack(F.euler_of(R), -1), axis=0)           # (frames, N, 3) rad
    frames = P.shape[0]
    kept = np.zeros((N, 6), int)
    keys = {}
    for i in range(N):
        for c in range(3):
            kl = F.thin(P[:, i, c], 0.001)
            kr = F.thin(eul[:, i, c], np.radians(0.1))
            kept[i, c], kept[i, 3 + c] = len(kl), len(kr)
            keys[f"{i}_l{c}"] = np.column_stack([np.array(kl) + 1, P[kl, i, c]])
            keys[f"{i}_r{c}"] = np.column_stack([np.array(kr) + 1, eul[kr, i, c]])
    loose = np.zeros((N, 6), int)
    for i in range(N):
        for c in range(3):
            loose[i, c] = len(F.thin(P[:, i, c], 0.005))
            loose[i, 3 + c] = len(F.thin(eul[:, i, c], np.radians(0.5)))
    np.savez(os.path.join(HERE, "results", "keys_100.npz"), **keys)
    per = kept.sum(1)
    kinds = ["container empty", "container 10 t", "pallet", "person", "buoy"]
    by_kind = {k: float(per[np.arange(N) % 5 == j].mean()) for j, k in enumerate(kinds)}
    res = {"floaters": N, "seconds": SECONDS, "fps": 30, "frames": frames,
           "keys_per_floater_unthinned": 6 * frames, "keys_per_floater_mean": float(per.mean()),
           "keys_per_floater_max": int(per.max()), "keys_per_floater_by_kind": by_kind,
           "share_kept": float(per.mean() / (6 * frames)),
           "tolerance": "1 mm location, 0.1 degree rotation (each channel on its own)",
           "looser_5mm_0.5deg_keys_per_floater_mean": float(loose.sum(1).mean())}
    blend = subprocess.run([sys.executable, os.path.join(HERE, "keys_blend.py"),
                            os.path.join(HERE, "results", "keys_100.npz"), str(N)],
                           capture_output=True, text=True)
    print(blend.stdout[-2000:], blend.stderr[-2000:])
    line = [ln for ln in blend.stdout.splitlines() if ln.startswith("{")]
    if line:
        res["blend"] = json.loads(line[-1])
    os.remove(os.path.join(HERE, "results", "keys_100.npz"))
    json.dump(res, open(os.path.join(HERE, "results", "keys.json"), "w"), indent=1)
    print(res)


if __name__ == "__main__":
    main()
