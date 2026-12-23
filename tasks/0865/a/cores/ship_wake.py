"""Every kind sails one trip (turn, stop, astern, current) -> vessel_track -> ride -> wake. Reference: her stern in the
SCENE at frame i, carried off by the current since then, must read d = 0, T = t_i, U = |through water| in the wake's map."""
from _here import say
import math, time, traceback
import numpy as np
from fresing_render.core import vessel_kinds as vk, vessel_motion as vm, wake, sea, sea_types as ST
from fresing_render.core.vessel_track import KNOT, Point, sail
spec = ST.type_spec(list(ST.TYPES)[0]); rows = sea.sines(spec)
for cur in ((0.0, 0.0), (0.4, -0.7)):
    for k in vk.KINDS:
        L = max(k.length, 20.0); v = k.cruise * KNOT * 0.7
        ship = vk.ship(k)
        pts = [Point(0, 0, speed=v), Point(12 * L, 0), Point(20 * L, 8 * L, speed=v), Point(20 * L, 16 * L, stop=20.0),
               Point(20 * L, 12 * L, speed=min(v, 1.5), astern=True)]
        try:
            t0 = time.time()
            trip = sail(pts, ship, current=cur, begins="sailing")
            T = np.arange(0.0, trip.seconds, 1 / 25.0)
            resp = vm.response(k.length, k.beam, min(max(k.roll_setting, 0.5), 60), 1.0)
            tr, rd = vm.ride_trip(rows, trip, T, resp)
            hull = wake.Hull(length=k.lwl, hb=k.bwl / 2)
            w = wake.track(tr.t, tr.x, tr.y, tr.psi, tr.u, tr.v, current=cur)
            p = wake.passages(w, hull)
            now = T[-1]
            i = np.arange(0, len(T), 250)
            i = i[(np.hypot(tr.u, tr.v)[i] > 1.0) & (now - T[i] > 30)]
            sx, sy = tr.place(-k.lwl / 2)
            ox, oy = p.shift_at(T[i]); X, Y = sx[i] + ox, sy[i] + oy          # the water's frame
            r = p.read(X, Y); r1 = p.read(X, Y, "first") if len(p.layers) > 1 else r
            near = (np.abs(r1.T - T[i]) < np.abs(r.T - T[i])) & (np.abs(r1.d) < p.reach)   # (a place with one passage says "nowhere" in the other layer)
            d = np.where(near, r1.d, r.d); TT = np.where(near, r1.T, r.T); U = np.where(near, r1.U, r.U)
            sp = np.hypot(*tr.through_water(-k.lwl / 2))[i]
            say(f"{k.key:8s} cur {cur} {trip.seconds:6.0f} s {p.kind:8s} layers {len(p.layers)} d max {np.abs(d).max():5.2f} m  T err "
                f"{np.abs(TT - T[i]).max():6.2f} s at t={T[i][np.argmax(np.abs(TT - T[i]))]:.0f}  U err {np.abs(U - np.hypot(tr.u, tr.v)[i]).max():.2f}  roll {math.degrees(np.abs(rd.roll).max()):5.1f} "
                f"pitch {math.degrees(np.abs(rd.pitch).max()):4.1f} heave {np.abs(rd.heave).max():.2f}  {time.time() - t0:.1f} s")
        except Exception as e:
            say(k.key, cur, "!!", type(e).__name__, e)
