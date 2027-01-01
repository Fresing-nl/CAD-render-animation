"""The Close-up forms of the plants (task 0918). A layer's plants are points in one object; each point near the camera whose
plant has a Close-up shape (``core/plant_sets.close``) shows it instead of its Normal one. No shape yet: nothing to do –
task 0818c fills ``core/plant_ways.CLOSE``."""

from __future__ import annotations

import numpy as np

from ..core import plant_sets
from . import maker_scatter as MS
from .close_up import Source, Thing

SHARE = 1.5                       # bark and leaves are larger than a bolt's thread: shown from 1.5 x as far


def _slots(scene, lid) -> list:
    """[(plant, shape number)] in the order the layer's points number them."""
    sc = MS.live(scene)
    ly = sc.layer(lid) if sc is not None else None
    if ly is None or MS.S.KINDS[ly.kind].dense:
        return []
    mix = sc.mix_of(ly)
    return MS._slots(mix) if mix is not None else [(ly.kind, v) for v in range(MS.S.KINDS[ly.kind].variants)]


def _values(me, name: str, n: int, wide: int = 1, kind=np.float32):
    out = np.empty(n * wide, kind)
    me.attributes[name].data.foreach_get("vector" if wide > 1 else "value", out)
    return out.reshape(n, wide).astype(float) if wide > 1 else out


def _frames(at, up, yaw, wide, tall) -> np.ndarray:
    """(n, 4, 4): as "FR scatter" puts a shape on a point: z along ``up``, turned by ``yaw`` round it, scaled."""
    z = up / np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None]
    ax = np.stack([-z[:, 1], z[:, 0]], 1)                       # the shortest turn from +z to ``up`` …
    c = z[:, 2]
    k = 1.0 / np.maximum(1.0 + c, 1e-9)
    A = np.zeros((len(at), 3, 3))
    A[:, 0, 0], A[:, 0, 1] = c + ax[:, 0] ** 2 * k, ax[:, 0] * ax[:, 1] * k
    A[:, 1, 0], A[:, 1, 1] = ax[:, 0] * ax[:, 1] * k, c + ax[:, 1] ** 2 * k
    A[:, 0, 2], A[:, 1, 2], A[:, 2, 0], A[:, 2, 1], A[:, 2, 2] = z[:, 0], z[:, 1], -z[:, 0], -z[:, 1], c
    s, q = np.sin(yaw), np.cos(yaw)
    Y = np.zeros_like(A)                                        # … then round its own axis
    Y[:, 0, 0], Y[:, 0, 1], Y[:, 1, 0], Y[:, 1, 1], Y[:, 2, 2] = q, -s, s, q, 1.0
    M = np.tile(np.eye(4), (len(at), 1, 1))
    M[:, :3, :3] = (A @ Y) * np.stack([wide, np.abs(wide), tall], 1)[:, None]
    M[:, :3, 3] = at
    return M


def _things(ob, near) -> list:
    import bpy
    slots = _slots(bpy.context.scene, ob[MS.TAG])
    have = np.array([plant_sets.has_close(p) for p, _v in slots], bool)
    me = ob.data
    n = len(me.vertices)
    if not n or not have.any():
        return []
    var = np.clip(_values(me, "fr_var", n, kind=np.int32), 0, len(slots) - 1)
    some = np.flatnonzero(have[var])
    if not len(some):
        return []
    scale, tall = _values(me, "fr_scale", n).astype(float)[some], _values(me, "fr_tall", n).astype(float)[some]
    wide = scale * _values(me, "fr_wide", n)[some]
    M = _frames(_values(me, "position", n, 3)[some], _values(me, "fr_up", n, 3)[some], _values(me, "fr_yaw", n)[some], wide, scale)
    h = tall / np.maximum(scale, 1e-6)                          # its own height; about as wide as high
    box = np.stack([np.stack([-0.45 * h, -0.45 * h, 0 * h], 1), np.stack([0.45 * h, 0.45 * h, h], 1)], 1)
    out = []
    for i in np.flatnonzero(near(M, box)):
        plant, v = slots[var[some[i]]]
        out.append(Thing("plant", {"plant": plant, "shape": int(v)}, M[i], box[i], instance=True, slots=[]))
    return out


def make(recipe: dict, _have: list):
    return MS.mesh_from("close-up", plant_sets.close(recipe["plant"], recipe["shape"]))


def _choice(scene, _ob) -> str:
    return scene.fresing.close_plants


CLOSE_UP = (Source("plant", make, tag=MS.TAG, things=_things, share=SHARE, choice=_choice, modifiers=(MS.MOD,), many=True),)
