"""0834a after 0820b/0834d: is every hall that W.check calls clear also clear by the door room and the crane room, when it was
saved, turned, mirrored and merged? Independent: the plan boxes (placed_room x taken_in) sampled as points, not the app's rule."""
from common import *
import random
from fresing_render.core import workshop as W, workshop_presets as P, workshop_runway as R, workshop_doors as DO, workshop_sets as WS
from fresing_render.core import bg_workshop as BC
def inside(poly, x, y):
    s = [ (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a, b in zip(poly, poly[1:]+poly[:1])]
    return all(v > 1e-6 for v in s) or all(v < -1e-6 for v in s)
def flat(p):
    return [tuple(q) for q in p]
def meets(A, B):
    (pa, a0, a1), (pb, b0, b1) = A, B
    if min(a1, b1) - max(a0, b0) < 0.01: return False
    g = np.linspace(0.02, 0.98, 12)
    def pts(q): o, u, v = np.array(q[0]), np.array(q[1])-np.array(q[0]), np.array(q[3])-np.array(q[0]); return [tuple(o+a*u+b*v) for a in g for b in g]
    return any(inside(flat(pb), *x) for x in pts(pa)) or any(inside(flat(pa), *x) for x in pts(pb))
rnd = random.Random(5); n = said = wrong = cranes = 0; bad = []
for k in range(12):
    size = rnd.choice(list(BC.RULES)); a = rnd.uniform(1, 9); b = rnd.uniform(1, 5); h = rnd.uniform(1, 5)
    A = BC.plan((-a, -b, 0), (a, b, h), {"size": size, "floor_gap": 0.0, "weather": "used"}).ws
    B = BC.plan((-b, -a, 0), (b, a, h), {"size": rnd.choice(list(BC.RULES)), "floor_gap": 0.0, "weather": "used"}).ws
    WS.apply(B, rnd.choice([s.id for s in WS.SETS]), k)
    m = P.placed(B, to=P.beside(A, B), about=(0., 0.), turn=rnd.choice([0, 90, 180, 270])) if k % 2 else P.placed(B, to=(rnd.uniform(-60, 60), 60.), about=(0., 0.), turn=rnd.uniform(0, 360))
    for ws in (A, m, P.merge(A, m, tag="b")[0]):
        n += 1
        probs = R.check(ws)
        if probs: said += 1; continue
        doors = [b for _o, _s, bs in R._Doors(ws).all() for b in bs]
        for p in R.plan(ws):
            cranes += 1
            for what, pa, a0, a1 in R.placed_room(p):
                for d in doors:
                    if d[0] == "way" and what not in ("beam", "bracket", "stand") or d[0] == "hole": continue      # (a passing bridge or hook over the way is by design)
                    if meets((pa, a0, a1), (d[-3], d[-2], d[-1])): wrong += 1; bad.append((k, what, [tuple(round(float(v),2) for v in q) for q in pa], round(a0,2), round(a1,2), d[0], [tuple(round(float(v),2) for v in q) for q in d[-3]], round(d[-2],2), round(d[-1],2)))
print("halls", n, "cranes checked", cranes, "with a sentence", said, "called clear but a crane part in a door:", wrong, *bad[:4])
