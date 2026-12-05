"""Task 0504: two slings choked round the spool from the spreader's hooks – one sling shorter than the other, or one
hook higher: which sling takes the load, and how far the spool tilts. Run from the repo root."""
import sys
import numpy as np
sys.path.insert(0, "tasks/0504")
import models as M, rig as R  # noqa: E402

V, T, info = M.spool()
for lb, dz in ((3.0, 0.0), (2.95, 0.0), (2.9, 0.0), (2.8, 0.0), (3.0, 0.1), (3.0, 0.3)):
    ends = []
    for nm, (x, y), L, h in (("A", (-1.7, 0.0), 3.0, 3.0), ("B", (2.5, 0.617), lb, 3.0 + dz)):
        top = np.array([x, y, h])
        ends.append(R.End(nm, V, T, np.array([x, y, 0.503]), "choke", R.round_sling(4.0, L), top=top))
    res = R.solve(ends, info["mass"], info["cog"], np.array([0.4, 0.8, 5.5]))
    taut = [lg.taut for lg in res.hang.legs]
    print(f"sling B {lb:.2f} m, its hook +{dz:.1f} m: tilt {res.hang.tilts[0]:5.1f}°  A {res.ratings[0][2]:4.0f} kg  "
          f"B {res.ratings[1][2]:4.0f} kg  taut {taut}  rounds {res.rounds}  {res.hang.notes}")

# three slings choked round a 6 m pipe from one hook, the middle one equal or shorter: which carry?
V, T, info = M.pipe(length=6.0)
for dl in (0.0, -0.1, -0.2, -0.3, -0.4):
    ends = [R.End(nm, V, T, np.array([x, 0.0, 0.61]), "choke", R.round_sling(3.0, 6.0 + (dl if nm == "B" else 0.0)))
            for nm, x in (("A", -1.5), ("B", 0.0), ("C", 1.5))]
    res = R.solve(ends, info["mass"], info["cog"], np.array([0.0, 0.0, 5.0]))
    print(f"three chokes on a 6 m pipe, the middle sling {dl * 1000:+.0f} mm: "
          + "  ".join(f"{r[0]} {r[2]:5.0f} kg" for r in res.ratings)
          + f"  betas {[round(lg.angle) for lg in res.hang.legs]}  taut {[lg.taut for lg in res.hang.legs]}  {res.hang.notes} {res.hang.problems}")
