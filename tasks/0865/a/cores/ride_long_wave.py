"""vessel_motion.ride along a 0839a track in ONE very long wave: a hull that small must lie flat on the water. Independent sum:
the slope of the wave at her middle at the moment -> roll / pitch as TRACK-API's rig says: hull bow at -x, Rz(psi-pi) Ry(pitch) Rx(roll)."""
from _here import say
import math
import numpy as np
from fresing_render.core import vessel_motion as vm, vessel_kinds as vk, sea as S
from fresing_render.core.vessel_track import Point, sail
k = vk.KINDS[1]; lam = 600.0; kk = 2 * math.pi / lam; a = 1.0; w = math.sqrt(9.81 * kk)
for th in (0.0, 1.0, 2.5, 4.0):
    dx, dy = math.cos(th), math.sin(th); row = [(a, dx, dy, kk, 0.4)]
    trip = sail([Point(0, 0, speed=4.0), Point(400, 0), Point(400, 400), Point(0, 500, speed=4.0)], vk.ship(k), begins="sailing", ends="sailing")
    T = np.arange(0, trip.seconds, .1); r = vm.ride_trip(row, trip, T, vm.response(k.length, k.beam, k.roll_setting, 1.0)); tr, rd = r
    ph = kk * (dx * tr.x + dy * tr.y) + 0.4 - w * T
    h, sx, sy = a * np.sin(ph), a * kk * dx * np.cos(ph), a * kk * dy * np.cos(ph)
    def up(i):
        q, p, z = rd.roll[i], rd.pitch[i], tr.psi[i] - math.pi
        Rx = np.array([[1, 0, 0], [0, math.cos(q), -math.sin(q)], [0, math.sin(q), math.cos(q)]])
        Ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
        Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
        return (Rz @ Ry @ Rx)[:, 2]
    I = range(200, len(T), 37); U = np.array([up(i) for i in I]); N = np.column_stack([-sx, -sy, np.ones(len(sx))])[list(I)]
    say(f"wave to {math.degrees(th):4.0f} deg: heave off {np.abs(rd.heave - h).max():.3f} of {a}; deck's lean against the water's: off {np.abs(U[:, :2] - N[:, :2]).max():.4f} of {np.abs(N[:, :2]).max():.4f}, correlation x {np.corrcoef(U[:,0],N[:,0])[0,1]:.3f} y {np.corrcoef(U[:,1],N[:,1])[0,1]:.3f}")
