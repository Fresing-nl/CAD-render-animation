"""Does one part of a machine stand in another? (task 0891a; for its tests.) Real solids, not boxes: every part of every piece is made a solid and
cut with those it should stay clear of. What is meant to touch is left out: a pin in its eye, a chain on its wheel, what is welded."""
import numpy as np

import bpy                                                       # noqa: F401  (mathutils)
import manifold3d as m3

from fresing_render.core.vehicles import machine_frame as F, modular as M

DEEP = .012                                                      # metres two parts may share before it counts
GROUP = {"body": "body", "weight": "body", "drive": "body", "cab": "cab", "wheel": "wheel", "tyre": "wheel", "axle": "axle", "arm": "arm", "ram": "arm", "line": "line", "tool": "tool", "leg": "leg", "thing": "thing"}
CLEAR = {frozenset(p.split("-")) for p in ("arm-body arm-cab arm-wheel arm-thing arm-leg tool-body tool-cab tool-wheel tool-leg wheel-body wheel-cab wheel-leg leg-body leg-cab thing-body thing-cab tool-arm "
                                           "arm-axle wheel-axle cab-body line-cab line-body line-arm line-tool line-leg line-wheel").split()}
HOLDS = ("GANTRY", "EAR", "FOOT", "TOWER", "STICK", "BOOM", "ROCKER", "LINK", "LIFT ARM", "FRONT FRAME", "PIN", "POST", "STABIL")


def solid(p):
    """A part as a solid; an empty one when its skin is not closed (a pane, a tyre's thin skirt)."""
    u, i = np.unique(p.V.round(5), axis=0, return_inverse=True)
    T = i.reshape(-1)[p.T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    if len(T) < 4 or (np.unique(e, axis=0, return_counts=True)[1] % 2).any():
        return m3.Manifold()
    used, T = np.unique(T, return_inverse=True)
    return m3.Manifold(m3.Mesh(np.array(u[used], np.float32), np.array(T.reshape(-1, 3), np.uint32)))


def meant(a: str, b: str, groups: set) -> bool:
    """A pin in what holds it, a rope on its wheel."""
    if "ROPE" in (a, b) and "HOOD" not in (a, b):
        return True
    pin = any("PIN" in n or "EYE" in n for n in (a, b))
    return pin and not groups & {"cab", "wheel"} and any(w in n for n in (a, b) for w in HOLDS)


def hits(lay, level="near") -> list:
    """[("MAST RAIL / HOOD", metres deep), …]"""
    P = []
    for pc in lay.pieces():
        for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts:
            if p.mat not in ("clear", "glass"):
                P.append((GROUP[pc.kind], pc.node, p, p.V.min(0), p.V.max(0)))
    lo, hi, S, out = np.array([x[3] for x in P]), np.array([x[4] for x in P]), {}, []
    for i, a in enumerate(P):
        for j in np.nonzero(((np.minimum(hi[i], hi[i + 1:]) - np.maximum(lo[i], lo[i + 1:])) > DEEP).all(1))[0] + i + 1:
            b, two = P[j], {a[0], P[j][0]}
            if frozenset(two) not in CLEAR or (a[1] == b[1] and two != {"tool", "arm"}) or meant(a[2].name, b[2].name, two):
                continue
            for k in (i, j):
                if k not in S:
                    S[k] = solid(P[k][2])
            c = S[i] ^ S[j]
            if c.volume() > 2e-6:
                box = np.array(c.bounding_box())
                deep = min((box[3:] - box[:3]).min(), 3 * c.volume() / c.surface_area())
                if deep > DEEP:
                    out.append((f"{a[2].name} / {b[2].name}", round(float(deep), 3)))
    return out


def anyone(rng, designs=None, sizes=.25, pose=.7):
    """A random machine at a random pose: choices, now and then a size of its own, most numbers of the pose. ``rng`` = ``random.Random``."""
    from fresing_render.core import vehicles as V
    d = rng.choice(designs or F.designs())
    sp = F.FRAME.random(V.new(d.kind, design=d.id), rng.randrange(1 << 30), lambda name: None)
    for f in F.fields(sp):
        if f.sort == "number" and not f.id.startswith("to_") and F.FRAME.field(sp, f.id) is not None and rng.random() < sizes:
            try:
                sp = V.change(sp, **{f.id: round(round(rng.uniform(f.lo, f.hi) / f.step) * f.step, 4)})
            except ValueError as e:
                assert sentence(str(e)), e
    for q in F.FRAME.layout(sp).rig.moves:
        if rng.random() < pose:
            sp = {**sp, "to_" + q.id: q.on_step(rng.uniform(q.lo, q.hi))}
    return sp


def sentence(text: str) -> bool:
    return len(text) > 15 and text[0].isupper() and " " in text and not any(w in text for w in ("{", "None", "nan", "Error", "'to_", "_"))
