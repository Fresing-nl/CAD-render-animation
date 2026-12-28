"""The test beach with waves on it (task 0842c): ``maker_coast``'s beach with a strip of gravel and rocks beside the sand, a
North Sea and the waves worked out. Shared by the test tour, the PC check, the tests and the guide's picture."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import coast as C
from . import maker_coast, maker_terrain as MT

BEACH = {"dunes": "LOW", "along": 200.0, "bars": 1, "seed": 3, "sea": 150.0, "land": 50.0, "slope": 12.0, "tide": "TYPED", "level": 0.3}
SAND, GRAVEL, ROCK = -12.0, 12.0, 34.0          # along the coast from the machine, m: where each ground is looked at
TYPE = "NORTH_SEA"


def paint(scene) -> None:
    """Gravel and rocks beside the sand, from the dry beach into the water: brush dabs, as the user's."""
    c, t = maker_coast.current(scene), MT.current(scene)
    kinds = [s.kind for s in t.slots]
    x, y = c.place("WATER_LINE")
    rng = np.random.default_rng(5)
    for at, kind, r in ((GRAVEL, "gravel", 9.0), (ROCK, "rock", 13.0)):
        for v in np.arange(-24.0, 33.0, 4.0):
            t.paint_dab(kinds.index(kind), x + at, y + v, r, amount=1.0)
    for _ in range(90):                                     # the rocks stand out of the sand
        u, v, r = rng.uniform(-10.0, 12.0), rng.uniform(-22.0, 30.0), rng.uniform(1.0, 3.2)
        t.dab("raise", x + ROCK + u, y + v, float(r), float(rng.uniform(0.12, 0.42)))
    MT.update(scene)


def set_up(scene) -> None:
    from . import build, sea_settings, shore_maps, world
    s = scene.fresing
    s.env_detail, s.sea_cutaway = "DETAILED", False
    maker_coast.make(scene, C.Coast(**BEACH))
    if build.model_roots(scene):
        maker_coast.put_machine(scene, "DRY")
    s.sea_moving = s.sea_foam = True
    sea_settings.apply_type(scene, TYPE)
    world.apply(scene, s)
    paint(scene)
    bpy.context.view_layer.update()
    shore_maps.sync(scene)


def camera(scene, name: str = "Beach", low: bool = False):
    """Along the water's edge: the sand in front, then the gravel, then the rocks. ``low``: close over the wet sand."""
    from mathutils import Matrix, Vector

    from . import cameras
    c = maker_coast.current(scene)
    x, y = c.place("WATER_LINE")
    z = c.world()
    at, look = ((x + SAND - 8.0, y - 7.0, z + 2.4), (x + SAND + 5.0, y - 2.0, z)) if low else (
        (x + SAND - 14.0, y - 21.0, z + 8.0), (x + GRAVEL + 3.0, y - 1.0, z))
    cam = cameras.add_camera(scene, "FRONT", 30.0, name)
    cam.data.dof.use_dof = False
    cam.matrix_world = Matrix.LocRotScale(Vector(at), (Vector(look) - Vector(at)).to_track_quat("-Z", "Y"), None)
    return cam


def _carried(scene) -> np.ndarray:
    """What the terrain's tiles carry, on its grid."""
    from . import shore_sand
    t = MT.current(scene)
    out, have = np.zeros((*t.shape, 4), np.float32), MT._tile_map(MT.collection(scene))
    for tid in t.tile_ids():
        at = have[tid].data.attributes.get(shore_sand.ATTR) if tid in have else None
        if at is not None:
            a = np.zeros(len(at.data) * 4, np.float32)
            at.data.foreach_get("color", a)
            w = t.tile_window(*tid)
            out[w] = a.reshape(out[w].shape)
    return out


def check(scene) -> str:
    """What must be true of the wet beach, in words; raises with a plain reason. (The waves are worked out when missing.)"""
    from ..core import surf as U
    from ..core import wet_sand as WS
    from . import shore, shore_maps, shore_sand
    shore_maps.sync(scene)
    info, c, t = shore.INFO.get(scene.name), maker_coast.current(scene), MT.current(scene)
    if info is None:
        raise RuntimeError("no waves were worked out for the beach")
    v = _carried(scene)
    if not v[..., 3].any():
        raise RuntimeError("the ground does not know where the waves were")
    X, Y = t.grid(t.whole())
    F, om = U.Arrays(info["atlas"]), info["atlas"].omega
    x, y = c.place("WATER_LINE")
    kinds, said = [s.kind for s in t.slots], []
    for at, kind in ((SAND, "sand"), (GRAVEL, "gravel"), (ROCK, "rock")):
        k, i = WS.of(kind), int(np.argmin(np.abs(X[0] - (x + at))))
        up = np.flatnonzero((Y[:, i] > y - 90.0) & (Y[:, i] < y + 30.0))
        if t.shares[kinds.index(kind)][up, i][np.abs(Y[up, i] - y) < 12.0].mean() < 0.8:
            raise RuntimeError(f"there is no {kind} where it was painted")
        four = [v[up, i, n] for n in range(4)]
        damp, film, _s = zip(*[WS.wet(F, four, X[up, i] - info["at"][0], Y[up, i] - info["at"][1], q, om, k.drain, k.tops)
                              for q in np.arange(0.0, 24.0, 0.5)])
        damp, film = np.array(damp), np.array(film)
        h = t.h[up, i] - c.world()
        wet, dry = damp.min(0) > 0.9, (damp.max(0) < 0.05) & (h > 0.0)
        if not wet.any() or not dry.any():
            raise RuntimeError(f"the {kind} is not wet below and dry above")
        shines = float((film[:, (h > -0.1) & wet]).mean())
        said.append(f"{kind} wet up to {h[wet].max():.2f} m over the sea ({100 * shines:.0f} % shining)")
    if not any(len(n.nodes) for n in shore_sand._have()):
        raise RuntimeError("the ground's material does not ask for the wet beach")
    ob = maker_coast.beyond_object(scene)
    if ob is None or ob.data.attributes.get(shore_sand.ATTR) is None:
        raise RuntimeError("the coast beyond the ground stays dry")
    return "; ".join(said)
