"""Background life. Plan once in world metres. Keep or discard entire paths, never individual frames."""
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from typing import Callable
from zlib import crc32

import numpy as np


@dataclass
class Kind:
    id: str
    label: str
    fits: Callable
    paths: Callable
    shape: Callable
    radius: float
    near: float
    camera_min: float = 4.


@dataclass
class Track:
    xyz: np.ndarray
    rot: np.ndarray
    pose: np.ndarray
    scale: float = 1.
    support: int | None = None


@dataclass
class Box:
    lo: np.ndarray
    hi: np.ndarray
    subject: bool = False


@dataclass
class World:
    frames: int
    fps: float
    wind: tuple = (0., 0.)
    sea: bool = False
    water: Callable = lambda x, y, t: 0.
    centre: tuple = (0., 0., 0.)
    extent: tuple = (8., 8., 3.)
    eye: np.ndarray | None = None
    target: np.ndarray | None = None
    boxes: list = field(default_factory=list)
    perches: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)

    @property
    def t(self):
        return np.arange(self.frames) / self.fps


@dataclass
class Batch:
    kind: Kind
    far: bool
    tracks: list = field(default_factory=list)


@lru_cache(None)
def kinds():
    result = {}
    for path in sorted(Path(__file__).parent.glob("life_*.py")):
        kind = getattr(import_module("." + path.stem, __package__), "KIND", None)
        if kind is not None:
            if kind.id in result:
                raise ValueError(f"Duplicate life kind {kind.id}")
            result[kind.id] = kind
    return result


def distance(a):
    return np.linalg.norm(a, axis=-1)


def _between(a, b, point, radius):
    segment = b - a
    u = np.sum((point - a) * segment, axis=-1) / np.maximum(1e-10, np.sum(segment ** 2, axis=-1))
    return np.any(distance(point - a - np.clip(u, 0, 1)[..., None] * segment) < radius)


def _in_front(eye, pos, lo, hi, r):
    # Slab intersection with the ray beyond the animal. Widen it by the
    # apparent radius at the farthest corner, so a wing also clears the part.
    ray = pos - eye
    far = distance(np.maximum(abs(lo - eye), abs(hi - eye)))
    d = distance(ray)
    if np.all(d > far + r):
        return False
    pad = (r * far / np.maximum(d - r, .01))[..., None]
    inv = 1. / np.where(abs(ray) < 1e-10, 1e-10, ray)
    a, b = (lo - pad - eye) * inv, (hi + pad - eye) * inv
    return np.any(np.maximum(1., np.minimum(a, b).max(-1)) <= np.maximum(a, b).min(-1))


def clear(w, track, radius, camera_min=4.):
    p = track.xyz
    if w.eye is not None:
        if np.any(distance(p - w.eye) < max(camera_min, radius * 3)):
            return False
        if w.target is not None and _between(w.eye, w.target, p, radius + .5):
            return False
    if any(not test(track, radius) for test in w.extra.get("clearance", ())):
        return False
    low = np.minimum(p[1:], p[:-1]) - radius
    high = np.maximum(p[1:], p[:-1]) + radius
    for i, box in enumerate(w.boxes):
        lo, hi = np.asarray(box.lo), np.asarray(box.hi)
        if i == track.support and np.all(p[:, 2] >= hi[..., 2] - .001):
            if box.subject and w.eye is not None:
                # The support may touch the feet. Its silhouette must still
                # be clear when the bird leaves or the camera looks up.
                exposed = (p[:, 2] > hi[..., 2] + radius) | (w.eye[..., 2] < hi[..., 2])
                if np.any(exposed):
                    eyes = np.broadcast_to(w.eye, p.shape)[exposed]
                    if _in_front(eyes, p[exposed], np.broadcast_to(lo, p.shape)[exposed],
                                 np.broadcast_to(hi, p.shape)[exposed], radius):
                        return False
            continue
        if box.subject and w.eye is not None and _in_front(w.eye, p, lo, hi, radius):
            return False
        # Compare swept bounds across every adjacent pair, including fast loads.
        if len(p) == 1:
            if np.all((p + radius >= lo) & (p - radius <= hi)):
                return False
        else:
            if lo.ndim == 2:
                lo, hi = np.minimum(lo[:-1], lo[1:]), np.maximum(hi[:-1], hi[1:])
            if np.any(np.all((high >= lo) & (low <= hi), axis=1)):
                return False
    return True


def plan(world, amount, seed, omitted=()):
    batches, occupied = {}, []
    for key, kind in kinds().items():
        if key in omitted or not kind.fits(world):
            continue
        rng = np.random.default_rng([seed, crc32(key.encode())])
        for track in kind.paths(world, amount, rng):
            r = kind.radius * track.scale
            if not clear(world, track, r, kind.camera_min):
                continue
            if any(np.any(distance(track.xyz - other) < r + s) for other, s in occupied):
                continue
            occupied.append((track.xyz, r))
            far = world.eye is not None and distance(track.xyz - world.eye).min() > kind.near
            batches.setdefault((key, far), Batch(kind, far)).tracks.append(track)
    return list(batches.values())
