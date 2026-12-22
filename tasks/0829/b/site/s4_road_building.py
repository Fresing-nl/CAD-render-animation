"""0629 + 0630b: a building / yard put down near a road, on it, and a road drawn up to a building: does the ground as
drawn still lie under the road's ribbon? (ground minus ribbon, mm: + = the ground covers the road, - = the road floats)"""
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MR, OR = mod("maker_roads"), mod("ops_maker_roads")
def gap(sc, rid, n=2500):
    t = MT.current(sc); r = OR.road(sc, rid); ob = next(o for o in MR.ribbons(sc) if str(o[MR.TAG]) == rid)
    dg = bpy.context.evaluated_depsgraph_get(); rt = BVHTree.FromObject(ob, dg); rng = np.random.default_rng(1)
    s, o = rng.uniform(2, r.line().length - 2, n), rng.uniform(-(r.edge - .1), r.edge - .1, n)
    xy, tg, _k = r.line().at(s); P = np.stack([xy[:, 0] - tg[:, 1] * o, xy[:, 1] + tg[:, 0] * o], 1); d = []
    g = np.asarray(t.height(P[:, 0], P[:, 1]))
    for (x, y), z in zip(P, g):
        h = rt.ray_cast(Vector((x, y, 1e4)) - ob.location, Vector((0, 0, -1)))[0]
        if h is not None: d.append(z - (h.z + ob.location.z))
    d = np.array(d) * 1000; return f"ground - road: {d.min():+.0f} .. {d.max():+.0f} mm, road covered on {100*(d > 1).mean():.0f} %, floating > 5 cm on {100*(d < -50).mean():.0f} %; app's ground_through {MR.ground_through(sc, 1500)} mm"
def said(sc, rid): return {"site": MS.problems(sc), "road": OR.problems(sc, OR.road(sc, rid))}
def start():
    sc = scene(); t = hills(sc); return sc, t
for kind, off, sidewalk in (("lane", 0.0, 0), ("lane", 7.0, 0), ("street", 9.0, 0), ("lane", 9.5, 0)):
    sc, t = start(); rid = OR.draw(sc, kind, [(-60, 35), (-20, 40), (20, 38), (60, 42)])
    a = gap(sc, rid); y = float(OR.road(sc, rid).line().at(np.array([60.0]))[0][0][1])
    bid = MS.add(sc, "store", 0.0, y + off); b = MS.building(sc, bid)
    print(f"{kind}, then a store with its middle {off} m beside the road's centre (floor {b.level:+.2f}):\n   before {a}\n   after  {gap(sc, rid)}\n   said {said(sc, rid)}")
sc, t = start(); bid = MS.add(sc, "store", 0.0, 40.0, 0.0); rid = OR.draw(sc, "lane", [(-50, 30), (-20, 40), (-7.5, 40)])
print("a lane drawn up to the store's side wall:", gap(sc, rid), said(sc, rid))
b = MS.building(sc, bid); ap = [a for a in S.aprons(b)]; print("  its aprons' far edges", [tuple(round(v, 2) for v in a.far) for a in ap], "level", b.level)
sc, t = start(); rid = OR.draw(sc, "lane", [(-60, 35), (60, 42)]); MS.draw_yard(sc, [(-10, 25), (10, 25), (10, 50), (-10, 50)], "asphalt"); print("a lane, then an asphalt yard over it:", gap(sc, rid), said(sc, rid))
sc, t = start(); MS.draw_yard(sc, [(-10, 25), (10, 25), (10, 50), (-10, 50)], "asphalt"); rid = OR.draw(sc, "lane", [(-60, 35), (-9, 37)]); print("a yard, then a lane drawn to 1 m into it:", gap(sc, rid), said(sc, rid))
