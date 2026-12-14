"""0667 cranes (0612): the multi-crane sheets' printed numbers for case A (hand_cases.py: 20 t beam, 12 m, balance
point 2 m off centre, two CC-300, tandem limit 75 %) in metric and in imperial – texts read back from the PDFs.
  ~/venv/bin/python tasks/0667/cranes/proofs/sheet_numbers.py"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import lifting_multi_sheet as S  # noqa: E402
from fresing_render.core import lifting_sheet as LS  # noqa: E402
from fresing_render.core import units as U  # noqa: E402
import hand_cases as H  # noqa: E402


def lift_a():
    load = MM.Load("Beam", 20000.0, (2.0, 0.0, 0.0),
                   supports=[MM.Support((-6.0, 0.0, -0.5), "end 1"), MM.Support((6.0, 0.0, -0.5), "end 2")])
    c1 = H.crane("C1", "CC-300", (-6.0, -12.0))
    c2 = H.crane("C2", "CC-300", (6.0, -12.0))
    holds = [MM.Hold("C1", (-6.0, 0.0, 1.0), 5.0, "lug 1"), MM.Hold("C2", (6.0, 0.0, 1.0), 5.0, "lug 2")]
    lift = MM.Lift("A", load, [c1, c2], holds, plumb_limit=2.0, plumb_by="Hand", apart_m=3.0, apart_by="Hand")
    MM.propose(lift, MM.tandem_poses(lift, lift_by=2.0, travel=(0.0, 3.0)))
    return lift


for name, ch in (("metric", U.METRIC_CHOICE), ("imperial", U.IMPERIAL_CHOICE)):
    with U.using(ch):
        lift = lift_a()
        d = S.gather(lift, LS.Info(title="Lift plan", units=ch))
        doc = S.crane_pdf(d, "C2")
        txt = S.texts(doc, 0)
        comb = S.texts(S.combined_pdf(d), 0)
    keep = [t for t in txt if any(w in t for w in ("share", "Share", " t", "lb", "%", "°", " m", "ft"))][:40]
    print(f"== {name}: crane sheet C2")
    for t in keep:
        print("   ", t)
    print(f"== {name}: combined (first 30 texts with numbers)")
    for t in [t for t in comb if any(ch_ in t for ch_ in "0123456789")][:30]:
        print("   ", t)
