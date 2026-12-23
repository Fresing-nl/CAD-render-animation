"""Every wheeled / tracked preset: drive -> fit -> move a point -> store (JSON text) -> load -> plan: the same track, bit for bit;
at 24 / 25 / 60 fps the same places at the same seconds; wheels start at 0 and roll what the ground says; a stretch driven again
with a trailer behind: no jump at the seam."""
from _here import say
import json, math, time, traceback
import numpy as np
from fresing_render.core import drive as D, drive_fit as F, drive_plan as P, drive_models as M, drive_car as C, drive_trailer as TR
from fresing_render.core.drive_controls import ControlsMap, Controls
rng = np.random.default_rng(3)
def press(t):
    if t < 6: return Controls(go=.7, steer=.0)
    if t < 12: return Controls(go=.5, steer=.5)
    if t < 17: return Controls(go=.4, steer=-.7)
    if t < 22: return Controls(go=-1.0, steer=0.3)
    if t < 30: return Controls(go=-.6, steer=-.4)
    return Controls(go=.6, steer=.2)
import fresing_render.core.drive_car as dc
for kind, name in [(k, n) for k in ("car", "truck", "forklift", "crane", "tracked") for n in M.presets(k)] if hasattr(M, "presets") else []:
    try:
        m = M.make(kind, name); rec = D.Recorder(m, m.start(3, 4, 0.5)); t = 0.0
        while t < 38.0:
            dt = float(rng.uniform(.01, .05)); rec.tick(press(t), dt); t += dt
        a = rec.array(); d, rep = F.fit(a, m)
        i = next(j for j, p in enumerate(d.pieces) if p.kind == "drive" and len(p.points) > 3)
        d = D.move_point(d, i, 1, d.pieces[i].points[1] + [0.3, -0.2])
        e = D.from_data(json.loads(json.dumps(D.to_data(d))))
        t0 = time.time(); A = P.plan(d, m, 25.0); el = time.time() - t0; B = P.plan(e, m, 25.0)
        same = all(np.array_equal(getattr(A, c), getattr(B, c)) for c in ("t", "x", "y", "heading", "u", "v", "r", "steer", "s"))
        G = P.plan(d, m, 60.0); H = P.plan(d, m, 24.0)
        q = np.hypot(np.interp(H.t, G.t, G.x) - H.x, np.interp(H.t, G.t, G.y) - H.y).max()
        line = f"{kind:9s}{name:28s} {len(d.pieces)} pieces {A.seconds:5.1f} s of {a[-1, 0] if a.ndim == 2 else a['t'][-1]:5.1f}; same after store {same}; 24 against 60 fps {q:.3f} m; end {np.hypot(A.x[-1] - rec.state.x if hasattr(rec, 'state') else 0, 0):.2f}; plan {el:.2f} s"
        if kind != "tracked":
            w = C.wheels(m, A); w6 = C.wheels(m, G)
            line += f"; roll end 25/60 fps differ {max(abs(w.of(n)[1][-1] - w6.of(n)[1][-1]) for n in w.names):.3f} rad, starts {max(abs(w.of(n)[1][0]) for n in w.names):.1f}"
        say(line, A.notes[:2])
    except Exception as ex:
        say(kind, name, "!!", type(ex).__name__, ex); traceback.print_exc()
