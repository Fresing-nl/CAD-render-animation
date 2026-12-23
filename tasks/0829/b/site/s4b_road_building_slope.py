"""As s4, on a real slope: stores beside a lane that nothing is said about."""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("s4_road_building.py").read().split("for kind, off, sidewalk")[0])
for x in (-45, -30, 30, 45):
    for side in (8.5, 10.0):
        sc = scene(); t = hills(sc, 160., 6.); rid = OR.draw(sc, "lane", [(x, -60), (x + 3, 0), (x, 60)])
        a = gap(sc, rid, 1200); p = OR.road(sc, rid).line().at(np.array([75.0]))[0][0]; bid = MS.add(sc, "store", float(p[0]) + side, float(p[1]))
        print(f"x {x}, store's wall {side-6.15:.1f} m from the lane's middle (lane 3.5 m wide): {gap(sc, rid, 1200)} | said {said(sc, rid)}", flush=True)
