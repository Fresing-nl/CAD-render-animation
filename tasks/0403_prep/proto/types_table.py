"""Prep 0403 – the vessel on every ocean type with the prototype's rule (``core.vessel_motion.spec_motion`` on the prep
branch): peaks over 10 minutes, 124 x 28 m and 64 x 16 m, waves from the bow / bow quarter / beam.
Run on branch prep/0403-sea-s3: ~/venv/bin/python tasks/0403_prep/proto/types_table.py → results/types_table.json"""
import json, os, sys, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from fresing_render.core import sea as S, sea_types as T, vessel_motion as V  # noqa: E402

out = {}
print(f"{'type':22s}  Hs   | 124 m: head r/p/h      bow r/p/h        beam r/p/h     | 64 m bow r/p/h   | zeta beam")
for tid in T.ORDER:
    row = {"hs": round(S.hs_total(T.type_spec(tid)), 2)}
    cells = []
    for name, deg in (("head", 0.0), ("bow", 45.0), ("beam", 90.0)):
        v = T.type_values(tid); v["from_deg"] = deg
        sp = T.spec_of(v)
        t = time.perf_counter()
        m, z = V.spec_motion(S.sines(sp), 124.0, 28.0)
        row[f"ms_{name}"] = round((time.perf_counter() - t) * 1000, 1)
        p = V.measure(m, 600, 0.05)
        row[name] = {k: round(p[k], 2) for k in p}
        row[f"zeta_{name}"] = round(z, 3)
        cells.append(f"{p['roll']:5.1f} {p['pitch']:4.2f} {p['heave']:4.2f}")
        if name == "bow":
            m64, _ = V.spec_motion(S.sines(sp), 64.0, 16.0)
            p64 = V.measure(m64, 600, 0.05)
            row["bow_64"] = {k: round(p64[k], 2) for k in p64}
    out[tid] = row
    print(f"{T.TYPES[tid].title[:22]:22s} {row['hs']:5.2f} | " + " | ".join(cells)
          + f" | {row['bow_64']['roll']:4.1f} {row['bow_64']['pitch']:4.2f} {row['bow_64']['heave']:4.2f} | {row['zeta_beam']}")
with open(os.path.join(os.path.dirname(__file__), "..", "results", "types_table.json"), "w") as f:
    json.dump({"machine": "4-core web machine (no graphics card), plain Python + NumPy", "rule": "spec_motion, "
               f"gains {V.SPEC_GAINS}, roll growth {V.ROLL_GROWTH}", "types": out}, f, indent=1)
