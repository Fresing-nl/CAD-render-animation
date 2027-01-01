"""Measure both sides of each camera example on the emitted cross sections."""
import sys
import numpy as np

sys.argv.append(".")
import views


def measure(lines):
    span, turn = 0., 0.
    for line in lines:
        delta = np.diff(line,axis=0)
        length = np.linalg.norm(delta,axis=1)
        assert np.all(length > 0)
        d = delta/length[:,None]
        angle = np.degrees(np.arccos(np.clip((d[1:]*d[:-1]).sum(1),-1,1)))
        span, turn = max(span,max(length)), max(turn,max(angle))
    return f"{span:.3f} m · {turn:.1f}°"


for name in views.PATHS:
    p, *_ = views.path_data(name)
    m = p["mesh"]
    # End the bed where the first unmasked details start. Two saturated
    # stations on each bank and all intermediate shoulder samples.
    n = {"steps":7, "boardwalk":7, "cobblestone":7, "kerb":7, "track":15}.get(name,13)
    end = np.flatnonzero(m["margin"])[-1]+1
    rows = np.array(m["verts"][:end]).reshape(-1,n,3)
    print(f"| {name} | {measure(rows[:,[2,-3]].transpose(1,0,2))} | {measure(rows[:,[0,-1]].transpose(1,0,2))} |")
for name in views.ROADS:
    plan, _ = views.road_data(name)
    edge, toe = [], []
    for sign, side in plan.sides.items():
        z = plan.z+side.edge*(sign*plan.bank-plan.crown)
        xy = plan.xy+sign*plan.normal*side.edge[:,None]
        edge.append(np.column_stack((xy,z)))
        toe.append(side.toe)
    print(f"| {name} | {measure(edge)} | {measure(toe)} |")
