"""Own kinds at the edges the checker allows -> saved -> loaded -> Ship -> a trip -> ride -> wake. And the nine at 0.3x .. 4x (vk.scaled)."""
from _here import say
import dataclasses as dc, math, os, tempfile, time
import numpy as np
from fresing_render.core import vessel_kinds as vk, vessel_motion as vm, wake, sea as S
from fresing_render.core.vessel_track import KNOT, Point, sail
rows = S.sines(S.Spec(hs=2.0, tp=8.0))
def trip(k, tag):
    bad = vk.problems(k)
    if bad: return say(f"{tag}: refused: {bad[:2]}")
    f = tempfile.mkdtemp()
    try:
        path = vk.save(f, k); path = path if isinstance(path, str) else os.path.join(f, os.listdir(f)[0]); g, notes = vk.load(path)
        diff = [a.name for a in dc.fields(k) if getattr(k, a.name) != getattr(g, a.name)]
        ship = vk.ship(g); L = k.length; v = min(k.cruise, k.top) * KNOT * .8; t0 = time.time()
        tp = sail([Point(0, 0, speed=v), Point(10 * L, 0), Point(14 * L, 5 * L, stop=10.0), Point(14 * L, 12 * L, speed=v)], ship, current=(0.3, 0.2))
        T = np.arange(0, tp.seconds, .2 if tp.seconds > 2000 else .04); tr, rd = vm.ride_trip(rows, tp, T, vm.response(k.length, k.beam, k.roll_setting, 1.0))
        w = wake.track(tr.t, tr.x, tr.y, tr.psi, tr.u, tr.v, current=(0.3, 0.2)); p = wake.passages(w, wake.Hull(length=k.lwl, hb=k.bwl / 2))
        ok = all(np.isfinite(a).all() for a in (tr.x, tr.psi, rd.roll, rd.pitch, rd.heave))
        say(f"{tag}: L {k.length:.1f} v {v:.1f} trip {tp.seconds:.0f} s, finite {ok}, roll {math.degrees(np.abs(rd.roll).max()):.1f}, step {np.hypot(np.diff(tr.x), np.diff(tr.y)).max() / (T[1] - T[0]):.1f} m/s, {p.kind}, lost fields {diff}, {len(notes)} notes, {time.time() - t0:.1f} s")
    except Exception as e: say(f"{tag}: !! {type(e).__name__}: {e}")
for k in vk.KINDS:
    trip(k, k.key)
    for s in (0.3, 4.0):
        try: q = vk.scaled(k, length=k.length * s)
        except Exception as e: say(k.key, s, "scaled !!", type(e).__name__, e); continue
        q = q[0] if isinstance(q, tuple) else q
        trip(q, f"{k.key} x{s}")
