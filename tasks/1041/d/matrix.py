"""1041d · Sweep actual split joints against the installed running gear.
Run from the root with PYTHONPATH=. and the project's Python.
"""
import sys
import math
import bpy
import numpy as np
from fresing_render.core import build_check, vehicles as V, vehicle_rig
from fresing_render.core.vehicles import kit, lines, modular, truck_frame as F, truck_rig as T

TYRES = {"TREAD", "TYRE"}
SPRINGS = {"LEAF SPRING", "SPRING ARM", "RADIUS ROD", "AIR SPRING", "SPRING BEAM",
           "SUSPENSION ARM", "STABILISER", "SPRING HANGER", "DAMPER", "DAMPER COVER"}
CHECK = {
    "AIR SPRING SEAT": {"AIR SPRING", "RADIUS ROD"},
    "AIR SPRING FOOT": {"AIR SPRING PLATE", "RADIUS ROD"},
    "STABILISER": {"AXLE HOUSING", "TRACK ROD", "SPRING ARM", "RADIUS ROD", "LEAF SPRING", "AIR SPRING"},
    "V-STAY": {"CROSS TUBE", "CROSS MEMBER", "PROPSHAFT"},
    "PROPSHAFT": {"CHASSIS RAIL", "CROSS MEMBER", "CROSS TUBE", "AXLE HOUSING", "TORQUE ROD", "TRACK ROD", "STABILISER"},
    "PROPSHAFT FORK": {"CROSS MEMBER", "CROSS TUBE", "AXLE HOUSING", "TORQUE ROD"},
    "TRACK ROD": SPRINGS,
    "DAMPER": {"LOCK HOSE", "PIPE", "LINE UNION"},
    "DAMPER COVER": {"LOCK HOSE", "PIPE", "LINE UNION"},
}
for name in TYRES:
    CHECK[name] = SPRINGS | {"MUDGUARD", "MUDGUARD STAY", "CHASSIS RAIL", "BRAKE HOSE", "SENSOR CABLE", "LOCK HOSE"}
PAIRS = {frozenset((a,b)) for a,items in CHECK.items() for b in items}
NAMES = set.union(*CHECK.values()) | CHECK.keys()


def build(lay, cache=None):
    parts, doors, nodes = [], {}, set()
    with kit.at_level("close"):
        for p in lay.pieces(True):
            if p.kind not in ("axle", "rails", "wheel", "shafts"):
                continue
            if cache is None:
                model = p.module.make(p.v.at("close", True))
            else:
                if p.key not in cache:
                    cache[p.key] = p.module.make(p.v.at("close", True))
                model = cache[p.key]
            model = modular.spun(model, p)
            nodes.update(q.node for q in model.parts)
            parts.extend(q for q in model.parts if q.name in NAMES)
            doors.update(model.doors)
    net = lines.truck(lay)
    spec, plan = T.running_gear(lay,nodes,doors)
    return spec,plan,net,[q for q in parts if q.name not in {a.shape for a in net.lines.values() if a.loop}]


def clashes(parts, net, m):
    ps = [p.moved(m[p.node][:3,:3],m[p.node][:3,3]) if p.node in m else p for p in parts]
    ps.extend(p for p in T.moving_lines(net,m) if p.name in NAMES)
    items = [build_check._Part(i,p) for i,p in enumerate(ps)]
    mins = np.array([a.lo for a in items])
    maxs = np.array([a.hi for a in items])
    for n,a in enumerate(items):
        for j in np.nonzero(((mins[:n]<a.hi)&(maxs[:n]>a.lo)).all(axis=1))[0]:
            b = items[j]
            if frozenset((a.name,b.name)) not in PAIRS:
                continue
            hits = a.tree.overlap(b.tree)
            if hits:
                yield a,b,hits


def depth(a, b, hits):
    """Shortest tested translation along a truck axis to clear this pair, in mm.

    A long triangle can cut through a tube without any of its vertices
    inside. Move the smaller mesh and query both complete surfaces again.
    """
    from mathutils.bvhtree import BVHTree
    if len(a.p.T) > len(b.p.T):
        a, b = b, a
    faces = a.p.T.tolist()
    directions = [(b.hi[i]-a.lo[i], i, 1) for i in range(3)]
    directions += [(a.hi[i]-b.lo[i], i, -1) for i in range(3)]
    best = min(directions)[0]+.0001
    for span, axis, sign in sorted(directions):
        step = np.eye(3)[axis]*sign
        def crosses(distance):
            moved = BVHTree.FromPolygons(a.p.V+distance*step, faces, all_triangles=True)
            return moved.overlap(b.tree)
        lo, hi = 0., best
        if span >= hi and crosses(hi):
            continue
        while hi-lo > .00025:
            mid = (lo+hi)*.5
            if crosses(mid):
                lo = mid
            else:
                hi = mid
        best = hi
    return round(float(best)*1000, 2)


def sweep(lay, cache=None):
    spec,plan,net,parts = build(lay, cache)
    limit = vehicle_rig.largest_steer(spec)
    result = {}
    for step,(left,right) in enumerate(((1,1),(0,0),(1,0),(0,1))):
        for direction in (-1,1):
            steer = direction*limit
            travel = [[a['travel'][left],a['travel'][right]] for a in spec['axles']]
            m = T.pose(spec,plan,T.drive(lay,step+.25,steer=steer),travel,steer)
            for a,b,hits in clashes(parts,net,m):
                pair = '/'.join(sorted((a.name,b.name)))
                d = depth(a,b,hits)
                result[pair] = max(result.get(pair,(-1,)),(d,step,direction))
    return result


if __name__ == '__main__':
    cache = {}
    for i,ax in enumerate(F.modules("axles")):
        for j,(spring,*_) in enumerate(F.SPRINGS):
            if len(sys.argv)>1 and f"{i}.{j}" not in sys.argv[1:]:
                continue
            front = F.SPRINGS_FRONT[(j+i)%len(F.SPRINGS_FRONT)][0]
            # Independent wheels cannot carry a second or driven front
            # axle. Exercise the same rear combination on steel instead.
            if front == "independent" and (len(ax.front) > 1 or ax.front_driven):
                front = "steel"
            options = dict(axles=ax.id,body="flat",springs=spring,springs_front=front,final_drive="hub" if (i+j)%2 else "single")
            if any(row[-1] for row in ax.rear):
                options["lift_axle"] = "up"
            try:
                sp = V.change(V.new("truck",design="truck_site",seed=3),**options)
            except ValueError as e:
                print(i,j,"refused",str(e),flush=True)
                continue
            key = ' '.join(sp.get(k,'-') for k in options)
            try:
                print(i,j,key,sweep(F.FRAME.layout(sp), cache),flush=True)
            except Exception as e:
                print(i,j,key,repr(e),flush=True)
