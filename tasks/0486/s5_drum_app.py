"""The test drum in the app: Grooves, odd inputs; status text, drawn path checks, window stop per change."""
from h import *
from fresing_render.blender import spool, paths, joints
from fresing_render.core import spool as S
import chk
sc = fresh("test_spool.step")
made = spool.set_up_test_model(sc)
sp = spool.find(sc, "Drum")
cab = paths.find(sc, sp.cable)

def report(tag, t=None):
    sp = spool.find(sc, "Drum")
    try:
        path = spool.path_of(sc, sp)
        c = chk.check(S, path)
        pts, L = spool.polyline_of(sc, sp)
        # drawn polyline vs path: distance of drawn points to the path at the same L
        ph, a, r, k = S.at(path, L)
        P = np.asarray(S.xyz(ph, a, r), float)
        dev = float(np.abs(np.linalg.norm(np.asarray(pts) - P, axis=1)).max()) if len(L) else -1
        extra = dict(gap=round(c["gap_min_d"], 3), corner=round(c["corner_excess_deg"], 1), r_below=round(c.get("r_below_r1", 0), 4),
                     overrun=round(c.get("flange_overrun", 0), 4), drawn_dev_mm=round(dev*1000, 3), lc=path.layer_count, total=round(path.total, 1))
    except Exception as e:
        extra = dict(err=f"{type(e).__name__}: {e}"[:200])
    print(f"{tag:38s} {('%.2fs' % t) if t is not None else '':6s} status='{spool.status(sc, sp)[0]}' problem='{sp.problem}' {extra}", flush=True)

def setp(tag, **kw):
    sp = spool.find(sc, "Drum")
    t = time.perf_counter()
    try:
        for k, v in kw.items():
            setattr(sp, k, v)
        upd()
    except Exception as e:
        print(tag, "RAISED", type(e).__name__, str(e)[:200]); return
    report(tag, time.perf_counter() - t)

report("as set up")
print("d", cab.diameter, "r1", sp.r1, "a_lo/hi", sp.a_lo, sp.a_hi, "pitch", sp.pitch, "crossover", sp.crossover, "fleet_limit", sp.fleet_limit)
setp("LEBUS", groove="LEBUS")
setp("LEBUS wound 200", wound=200.0)
setp("SPIRAL wound 200", groove="SPIRAL")
setp("wound 0", wound=0.0)
setp("wound capacity+50", wound=260.0)
setp("wound 50 again", wound=50.0)
setp("pitch 0.5 d (thicker than groove)", pitch=0.010)
setp("pitch 0.9 d", pitch=0.018)
setp("pitch 0.45 m (> drum width)", pitch=0.45)
setp("pitch 0.2 m (2 turns/layer)", pitch=0.2)
setp("pitch back 0", pitch=0.0)
setp("r1 tiny 1 mm", r1=0.001)
setp("r1 0.16 back", r1=0.1603)
setp("LEBUS crossover 0.05 rad", groove="LEBUS", crossover=0.05)
setp("LEBUS crossover 1.5 rad", crossover=1.5)
setp("LEBUS crossover default", crossover=0.6108652)
setp("fleet_limit -1° (negative)", fleet_limit=-0.0175)
setp("other_side on", other_side=True)
setp("other_side off, SPIRAL", other_side=False, groove="SPIRAL")
# cable thicker than the groove: change the cable's diameter
for dd in (0.03, 0.1, 0.3):
    t = time.perf_counter(); cab = paths.find(sc, sp.cable)
    try:
        cab.diameter = dd; upd()
    except Exception as e:
        print("diameter", dd, "RAISED", e); continue
    report(f"cable Ø {dd*1000:.0f} mm", time.perf_counter() - t)
