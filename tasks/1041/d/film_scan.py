"""Reproduce the two unequal wheel strokes of 1019a's six second clip."""
from math import sin, cos, tau
from matrix import T, lines, clashes, depth, NAMES
from pictures import truck, make


def scan():
    lay = truck("long_round")
    parts, doors, _ = make(lay, "long_round")
    spec, plan = T.running_gear(lay, {p.node for p in parts}, doors)
    net = lines.truck(lay)
    flex = {q.shape for q in net.lines.values() if q.loop}
    parts = [p for p in parts if p.name in NAMES and p.name not in flex and p.V[:,0].min()<-1.05]
    hits = {}
    lo, hi = spec["axles"][1]["travel"]
    for i in range(108):
        phase = i/108
        turns = T.drive(lay, 3.9*(1-cos(tau*phase))/2, gear=1.5)
        tr = [x*(hi if x>0 else -lo) for x in (sin(2*tau*phase+a) for a in (0.,.62))]
        m = T.pose(spec, plan, turns, [[0.,0.], tr])
        for a,b,pairs in clashes(parts,net,m):
            pair = "/".join(sorted((a.name,b.name)))
            d = depth(a,b,pairs)
            frames = hits.setdefault(pair,{})
            frames[i] = max(frames.get(i,(-1,)),(d,*(round(x*1000,1) for x in tr)))
    for pair,h in sorted(hits.items()):
        print(pair,len(h),max(h,key=h.get),max(h.values()))


if __name__ == "__main__":
    scan()
