"""T: how well the time-domain motion meets the encounter closed form, and what it costs (core 1).
~/venv/bin/python tasks/0597/travel/check_closed_form.py -> results/closed_form.json"""
import json, math, os
import numpy as np
from common import rows, psi_of, timed, RESULTS, MACHINE, HEADINGS, TYPES
import track as TR, travel, vm0403 as V

def travel_run_zeta(R, tr):
    i = {}
    travel.motion(R, tr, 124.0, 28.0, zeta="run", info=i)
    return i["zeta"]


out = {"machine": MACHINE, "fps": 25, "seconds": 300, "cases": []}
for tid in TYPES:
    R = rows(tid)
    for kn in (0.0, 6.0, 12.0, 20.0):
        for name, beta in HEADINGS:
            tr = TR.straight(kn * TR.KNOT, psi_of(beta), 300.0, 25.0, x0=40.0, y0=-25.0)
            info = {}
            h, r, p = travel.motion(R, tr, 124.0, 28.0, info=info)
            vx, vy = tr.velocity()
            cf = travel.closed_form(R, tr.x[0], tr.y[0], tr.psi[0], (vx[0], vy[0]), 124, 28, zeta=info["zeta"]).sample(tr.t)
            err = {c: float(np.max(np.abs(a - cf[c])) / np.max(np.abs(cf[c]))) for c, a in (("heave", h), ("roll", r), ("pitch", p))}
            m0, z0 = V.spec_motion(travel.hull_rows(R, tr.x[0], tr.y[0], tr.psi[0], (vx[0], vy[0])), 124, 28)
            out["cases"].append({"type": tid, "knots": kn, "heading": name, "max_error_share_of_peak": err,
                                 "zeta_sea": round(float(info["zeta"]), 4), "zeta_run": round(float(travel_run_zeta(R, tr)), 4), "zeta_closed_form_terms": round(z0, 4),
                                 "overtaken_rows": int(sum(1 for rr in travel.hull_rows(R, 0, 0, tr.psi[0], (vx[0], vy[0])) if rr[5] < 0))})
worst = {c: max(x["max_error_share_of_peak"][c] for x in out["cases"]) for c in ("heave", "roll", "pitch")}
out["worst_error_share_of_peak"] = worst
out["zeta_sea_vs_terms_worst_rel"] = max(abs(x["zeta_sea"] / x["zeta_closed_form_terms"] - 1) for x in out["cases"])
out["zeta_run_vs_terms_worst_rel"] = max(abs(x["zeta_run"] / x["zeta_closed_form_terms"] - 1) for x in out["cases"])
# cost of one Build of the motion (core 1, median of 5)
R = rows("NORTH_SEA")
cost = {}
for secs in (60.0, 600.0):
    tr = TR.turn(10 * TR.KNOT, math.pi, math.pi / 2, math.radians(3.0), 10.0, secs - 40.0)
    tr = TR.Track(*(getattr(tr, f)[: int(secs * 25) + 1] for f in ("t", "x", "y", "psi", "u", "v", "r")))
    cost[f"{int(secs)}s_25fps_sea_zeta_s"] = round(timed(lambda: travel.motion(R, tr, 124, 28)), 3)
    cost[f"{int(secs)}s_25fps_excitation_only_s"] = round(timed(lambda: travel.excitation(R, tr, 124, 28)), 3)
    cost[f"{int(secs)}s_25fps_sliding_zeta_s"] = round(timed(lambda: travel.motion(R, tr, 124, 28, zeta="sliding"), 3), 3)
out["build_cost_one_vessel_python"] = cost
json.dump(out, open(os.path.join(RESULTS, "closed_form.json"), "w"), indent=1)
print(json.dumps({"worst": worst, "zeta_sea": out["zeta_sea_vs_terms_worst_rel"], "zeta_run": out["zeta_run_vs_terms_worst_rel"], "cost": cost}, indent=1))
