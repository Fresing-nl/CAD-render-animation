"""Lever at 0 against a little astern and full astern: which one stops the vessel in the shortest way?
Also the time and way the Space stop takes after the speed is under 0.2 m/s (vessels without DP)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "r1"))
import drive_standin as DS
from drive_vessel import VesselModel
from vessels_proto import presets as P

out = {}
for key in ("RIB", "CTV", "TUG", "MULTICAT", "PSV", "CLV", "JACKUP", "YACHT"):
    p = P.BY_KEY[key]
    m = VesselModel(p)
    row = {"preset_stop_lengths": p.stop_lengths, "decel_at_cruise_m_s2": {}}
    for go in (0.0, -0.01, -0.1, -0.5, -1.0, 0.01):
        s = m.start(0, 0, 0, m.u_cruise)
        s1 = m.step(s, DS.Controls(go=go), 1e-6)
        row["decel_at_cruise_m_s2"][str(go)] = (s.u - s1.u) / 1e-6
        t = 0
        while s.u > 0.1 and s.t < 3600:
            s = m.step(s, DS.Controls(go=go), 0.01)
        row[f"go_{go}_lengths_to_0.1_m_s"] = s.x / p.length if s.u <= 0.1 else None
        row[f"go_{go}_seconds_to_0.1_m_s"] = s.t if s.u <= 0.1 else None
    out[key] = row
    print(key, json.dumps(row))
json.dump(out, open(os.path.join(HERE, "out_r1_coast.json"), "w"), indent=1)
