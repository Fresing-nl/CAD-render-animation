"""One frame, 1 fps, standing in a current, `ahead`: core/wake on short and odd tracks from vessel_track."""
from _here import say
import numpy as np
from fresing_render.core import vessel_kinds as vk, wake, vessel_motion as vm, sea as S
from fresing_render.core.vessel_track import Point, sail
k = vk.KINDS[4]; hull = wake.Hull(length=k.lwl, hb=k.bwl / 2); rows = S.sines(S.Spec(hs=2, tp=8))
trip = sail([Point(0, 0, speed=5.0), Point(900, 0), Point(1300, 400, stop=30.0)], vk.ship(k), current=(0.0, 1.0), begins="sailing")
for tag, T in (("one frame", np.array([12.0])), ("two frames", np.array([12.0, 12.04])), ("1 fps", np.arange(0, trip.seconds)), ("last 20 s, standing", np.arange(trip.seconds - 20, trip.seconds, .04))):
    try:
        tr, rd = vm.ride_trip(rows, trip, T, vm.response(k.length, k.beam, k.roll_setting, 1.0)); p = wake.passages(wake.track(tr.t, tr.x, tr.y, tr.psi, tr.u, tr.v, current=(0.0, 1.0)), hull)
        sx, sy = tr.place(-k.lwl / 2 - 30.0); f = wake.fields(p, sx[-1:], sy[-1:], float(T[-1]), hull)
        say(tag, p.kind, "u v through water", round(float(tr.u[-1]), 2), round(float(tr.v[-1]), 2), "foam 30 m behind her", f["foam"].round(3), "ride", round(float(rd.heave[-1]), 2))
    except Exception as e: say(tag, "!!", type(e).__name__, e)
