"""Trailers behind a plan: at 24 / 25 / 60 fps, `behind` against `Follower` with odd tick lengths, and a stretch driven again
(state_at -> Recorder -> redrive) with a semi-trailer / drawbar trailer: how far it jumps from frame to frame at the seam."""
from _here import say
import json, math
import numpy as np
from fresing_render.core import drive as D, drive_fit as F, drive_plan as P, drive_models as M, drive_car as C, drive_trailer as TR
from fresing_render.core.drive_controls import Controls
for kind, name, tn in (("truck", "Tractor unit", ["Semi-trailer"]), ("truck", "Truck, two axles", None), ("car", "Van", None)):
    m = M.make(kind, name)
    sets = [tn] if tn else [[t] for t in TR.TRAILERS if t != "Semi-trailer"]
    d = D.drawn(kind, np.array([(0, 0), (20, 0), (40, 8), (55, 25), (60, 50)], float), name)
    back = D.Piece(points=np.array([(60, 50), (57.7, 38), (52, 22)], float), reverse=True)
    A = P.plan(d, m, 25.0)
    d2 = D.Drive(d.kind, d.preset, d.pieces + [D.Piece(points=np.array([(A.x[-1], A.y[-1]), (A.x[-1] - 6 * math.cos(A.heading[-1]), A.y[-1] - 6 * math.sin(A.heading[-1]))]), reverse=True)])
    for ts in sets:
        tr = [TR.TRAILERS[q] for q in ts]
        try:
            pl = {f: P.plan(d2, m, float(f)) for f in (24, 25, 60)}; be = {f: TR.behind(m, pl[f], tr) for f in pl}
            q = [np.hypot(np.interp(pl[24].t, pl[60].t, be[60].tracks[-1].x) - be[24].tracks[-1].x, np.interp(pl[24].t, pl[60].t, be[60].tracks[-1].y) - be[24].tracks[-1].y).max()]
            st = P.plan(d2, m, 25.0); state, ctl = F.state_at(d2, m, 0, 2.0, st)
            rec = D.Recorder(m, state); t = 0
            while t < 4: rec.tick(Controls(go=.4, steer=.35 if t < 2 else -.35), .02); t += .02
            e, info = F.redrive(d2, m, 0, 2.0, rec.array()); e = D.from_data(json.loads(json.dumps(D.to_data(e))))
            T2 = P.plan(e, m, 25.0); b = TR.behind(m, T2, tr); last = b.tracks[-1]
            lead = np.hypot(np.diff(T2.x), np.diff(T2.y)); mv = np.hypot(np.diff(last.x), np.diff(last.y))
            hit = np.hypot(*(np.array([T2.x, T2.y])[:, :1] * 0)) if 0 else 0
            say(f"{name} + {ts}: 24/60 fps {q[0]:.3f} m; driven again: {info.get('why')}; leader's largest step {lead.max():.3f} m a frame, trailer's {mv.max():.3f}, turn {math.degrees(np.abs(np.diff(last.heading)).max()):.2f} deg; largest angle {np.degrees(np.abs(b.angles).max()):.1f}; notes {b.notes[:1]}")
        except Exception as ex: say(name, ts, "!!", type(ex).__name__, ex)
