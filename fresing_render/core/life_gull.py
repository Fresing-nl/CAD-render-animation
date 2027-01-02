"""Herring gulls. Airspeed sets heading, bank follows the curvature of the track."""
import numpy as np

from . import life_birds as bird
from .life import Kind, Track


def paths(w, amount, rng):
    t = w.t
    centre = np.asarray(w.centre)
    top = centre[2] + w.extent[2] * .5
    follow = w.extra.get("ship", np.zeros((w.frames, 3)))
    wind = np.array(w.wind)
    speed = np.linalg.norm(wind)
    up = -wind / speed if speed > .1 else np.array([1., 0.])
    across = np.array([-up[1], up[0]])
    for i in range(2 + amount // 5):
        phase = rng.uniform(0, np.pi * 2)
        r = rng.uniform(17., 28.) + max(w.extent[:2]) * .35
        v = rng.uniform(9., 12.)
        a = phase + t * v / r * rng.choice([-1, 1])
        h = top + rng.uniform(3., 10.) + 1.3 * np.sin(.8 * t + phase)
        xy = centre[:2] + r * np.column_stack((np.cos(a), np.sin(a)))
        poses = bird.beats(t, rng)
        if i == 0 and speed > 2.:
            # Hold station in the updraught, drifting sideways in small corrections.
            xy = centre[:2] + (w.extent[0] * .42 + 1.4 * np.sin(.7 * t + phase))[:, None] * up
            xy += (1.7 * np.cos(t * .5 + phase))[:, None] * across
            h = top + 3. + .42 * np.sin(t * 1.4)
        p = np.column_stack((xy, h)) + follow
        vel = np.gradient(p, axis=0) * w.fps if len(t) > 1 else np.zeros_like(p)
        vel[:, :2] -= wind
        yaw = np.unwrap(np.arctan2(vel[:, 1], vel[:, 0]))
        air = np.maximum(1., np.linalg.norm(vel[:, :2], axis=1))
        bank = np.arctan(np.gradient(yaw) * w.fps * air / 9.81) if len(t) > 1 else t
        rot = np.column_stack((-bank.clip(-.75, .75), -np.arctan2(vel[:, 2], air), yaw))
        yield Track(p, rot, poses, rng.uniform(.92, 1.04))


KIND = Kind("gull", "Gulls", lambda w: w.sea or w.extra.get("coast", False), paths, bird.shape, .82, 65.)
