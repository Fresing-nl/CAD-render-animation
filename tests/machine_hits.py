"""Does one part of a machine stand in another? (task 0891a; for its tests.) Real solids, not boxes: every part of every piece is made a solid and
cut with those it should stay clear of. What is meant to touch is left out: a pin in its eye, a chain on its wheel, what is welded."""
import numpy as np

import bpy                                                       # noqa: F401  (mathutils)
import manifold3d as m3

from fresing_render.core.vehicles import machine_frame as F, modular as M
from fresing_render.core.vehicles.kit import Model, revolve, solid as solid_

DEEP = .012                                                      # metres two parts may share before it counts
GROUP = {"body": "body", "weight": "body", "drive": "body", "cab": "cab", "wheel": "wheel", "tyre": "wheel", "axle": "axle", "arm": "arm", "ram": "arm", "line": "line", "tool": "tool", "leg": "leg", "thing": "thing"}
CLEAR = {frozenset(p.split("-")) for p in ("arm-body arm-cab arm-wheel arm-thing arm-leg tool-body tool-cab tool-wheel tool-leg wheel-body wheel-cab wheel-leg leg-body leg-cab thing-body thing-cab tool-arm "
                                           "arm-axle arm-arm wheel-axle wheel-thing cab-body line-cab line-body line-arm line-tool line-leg line-wheel").split()}
HOLDS = ("GANTRY", "EAR", "FOOT", "TOWER", "STICK", "BOOM", "ROCKER", "LINK", "LIFT ARM", "FRONT FRAME", "PIN", "POST", "STABIL", "AXLE", "CROSS TUBE")


def solid(p):
    """A part as a solid; an empty one when its skin is not closed (a pane, a tyre's thin skirt)."""
    u, i = np.unique(p.V.round(5), axis=0, return_inverse=True)
    T = i.reshape(-1)[p.T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    T = closed(T)
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    if len(T) < 4 or (np.unique(e, axis=0, return_counts=True)[1] % 2).any():
        return m3.Manifold()
    used, T = np.unique(T, return_inverse=True)
    return m3.Manifold(m3.Mesh(np.array(u[used], np.float32), np.array(T.reshape(-1, 3), np.uint32)))


def closed(T, most=9):
    """A triangle of no size at all that was left out of a large casting is put back: a hole of up to ``most`` edges."""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    have = set(map(tuple, E.tolist()))
    after = {b: a for a, b in have if (b, a) not in have}               # round the hole the other way
    if not 0 < len(after) <= 4 * most:
        return T
    more = []
    while after:
        a, b = after.popitem()
        ring = [a]
        while b != ring[0] and b in after:
            ring.append(b)
            b = after.pop(b)
        if b != ring[0] or not 3 <= len(ring) <= most:
            return T
        more += [(ring[0], ring[k], ring[k + 1]) for k in range(1, len(ring) - 1)]
    return np.concatenate([T, np.array(more)])


def meant(a: str, b: str, groups: set) -> bool:
    """A pin in what holds it, a rope on its wheel, a rocker on its tube."""
    if {a, b} == {"ROCKER", "CROSS TUBE"}:
        return True
    if "LIFT CLAMP" in (a, b) and any(n.startswith("CYLINDER") for n in (a, b)):       # the clamp round a lifting cylinder
        return True
    if "ROPE" in (a, b) and "HOOD" not in (a, b):
        return True
    pin = any("PIN" in n or "EYE" in n for n in (a, b))
    return pin and not groups & {"cab", "wheel"} and any(w in n for n in (a, b) for w in HOLDS)


def tyre(v):
    """A wheel's tyre as a solid ring (the drawn one is an open skin)."""
    r, w = v.tyre_r * .99, v.tyre_w * .98
    c = v.tyre_r * .06
    return Model([revolve("TYRE", "rubber", [(r * .58, -w / 2), (r - c, -w / 2), (r, -w / 2 + c), (r, w / 2 - c), (r - c, w / 2), (r * .58, w / 2)], 40, closed=True)])


def hits(lay, level="near", nodes=False) -> list:
    """[("MAST RAIL / HOOD", metres deep), …]"""
    P = []
    for pc in lay.pieces():
        if pc.kind in ("wheel", "tyre"):
            p = M.placed(tyre(pc.v), pc).parts[0]
            P.append(("wheel", pc.node, p, p.V.min(0), p.V.max(0)))
            continue
        for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts:
            if p.mat not in ("clear", "glass"):
                P.append((GROUP[pc.kind], pc.node, p, p.V.min(0), p.V.max(0)))
    ends = {part: (c.a[0], c.b[0]) for c in lay.rig.rams for part in (c.part(k) for k in range(-1, 7))}

    def one_cylinder(a, b) -> bool:
        """Two tubes of one cylinder, or its eye and what it is pinned to."""
        ea, eb = ends.get(a[1]), ends.get(b[1])
        return ea is not None and ends.get(b[1]) == ea and a[1].split("_rod")[0].rstrip("_234567") == b[1].split("_rod")[0].rstrip("_234567") or \
            ea is not None and "EYE" in a[2].name and b[1] in ea or eb is not None and "EYE" in b[2].name and a[1] in eb
    lo, hi, S, out = np.array([x[3] for x in P]), np.array([x[4] for x in P]), {}, []
    for i, a in enumerate(P):
        for j in np.nonzero(((np.minimum(hi[i], hi[i + 1:]) - np.maximum(lo[i], lo[i + 1:])) > DEEP).all(1))[0] + i + 1:
            b, two = P[j], {a[0], P[j][0]}
            if frozenset(two) not in CLEAR or (a[1] == b[1] and two != {"tool", "arm"}) or meant(a[2].name, b[2].name, two) or one_cylinder(a, b):
                continue
            for k in (i, j):
                if k not in S:
                    S[k] = solid(P[k][2])
            c = S[i] ^ S[j]
            if c.volume() > 2e-6:
                box = np.array(c.bounding_box())
                deep = min((box[3:] - box[:3]).min(), 3 * c.volume() / c.surface_area())
                if deep > DEEP:
                    out.append((f"{a[2].name} / {b[2].name}" + (f" ({a[1]}, {b[1]})" if nodes else ""), round(float(deep), 3)))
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


def loose(lay, gap=.0125) -> list:
    """[("MIRROR ARM / CAB POST", metres between them), …]: what hangs in the air. Whole pieces are looked at: do they touch the machine through others?"""
    P = []
    for pc in lay.pieces():
        if pc.kind == "line" and not pc.node.endswith("rope"):
            continue
        if pc.kind in ("wheel", "tyre"):                               # its tyre and the disc that holds it
            v = pc.v
            d = .4 * v.tyre_w - (.05 if v.tyre_r < .5 else .10) if pc.kind == "wheel" else 0.0
            parts = M.placed(Model([solid_("TYRE", "rubber", solid(tyre(v).parts[0]) + solid(revolve("RIM", "rim", [(0, d - .03), (v.tyre_r * .6, d - .03), (v.tyre_r * .6, d), (0, d)], 40, closed=True)))]), pc).parts
        else:
            parts = [p for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts if p.mat not in ("clear", "glass")]
        got = [(p.name, s) for p, s in ((p, solid(p)) for p in parts) if s.num_tri()]
        if pc.kind == "cab" and got:                                   # a driver's place counts as one
            got = [("DRIVER'S PLACE", m3.Manifold.batch_boolean([s for _n, s in got], m3.OpType.Add))]
        P += [(a, s, np.array(s.bounding_box())) for a, s in got]
    n, B, of, pairs = len(P), np.array([b for _n, _s, b in P]), list(range(len(P))), []

    def root(i):
        while of[i] != i:
            i = of[i]
        return i
    for i in range(n):
        near = np.nonzero((np.maximum(B[i + 1:, :3], B[i, :3]) - np.minimum(B[i + 1:, 3:], B[i, 3:])).max(1) < .30)[0] + i + 1
        for j in near:
            if root(i) != root(j):
                d = P[i][1].min_gap(P[j][1], .30)
                if d <= gap:
                    of[root(j)] = root(i)
                else:
                    pairs.append((d, i, j))
    main, out = max(range(n), key=lambda i: P[i][1].volume()), {}
    for d, i, j in sorted(pairs):                                     # the way each loose part would hang on, the shortest first
        if root(i) != root(j):
            of[root(j)] = root(i)
            out.setdefault(f"{P[i][0]} / {P[j][0]}", round(float(d), 3))
    main = root(main)
    out.update({P[i][0] + " / nothing": .30 for i in range(n) if root(i) != main})
    return list(out.items())


FITTING = ("RAIL FOOT", "RAIL", "RAILING", "LADDER", "STEP", "STEP BRACKET", "STEP HANGER", "GRAB RAIL")      # what a man stands on and holds on to
FAST = ("SCREW", "BOLT", "NUT", "WASHER", "WELD", "BEAD", "PIN", "SEAM", "RIVET", "STICKER", "LABEL", "MIRROR ARM")      # what fastens it, or is clamped round it, is meant to be in it


def fittings(lay, level="close", gap=.002, deep=.005) -> list:
    """Task 0908b round 3: every rail, rail foot, step and bracket touches what holds it, and goes through nothing: [("RAIL FOOT / nothing", metres of air or of
    depth, (x, y, z)), …]. A foot or a bracket needs something that is no fitting under it; a rail and a step may stand on theirs."""
    out, by = [], {}
    for pc in lay.pieces():
        if pc.kind not in ("wheel", "tyre", "line"):
            by.setdefault(pc.node, []).extend(p for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts if p.mat not in ("clear", "glass"))
    for ps in by.values():
        if not any(p.name in FITTING for p in ps):
            continue
        S, B = {}, np.array([[*p.V.min(0), *p.V.max(0)] for p in ps])

        def of(j):
            if j not in S:
                S[j] = solid(ps[j])
            return S[j]
        for i, p in enumerate(ps):
            if p.name not in FITTING or not of(i).num_tri():
                continue
            foot, held, at = "FOOT" in p.name or "BRACKET" in p.name or "HANGER" in p.name, .30, tuple(((B[i, :3] + B[i, 3:]) / 2).round(2).tolist())
            for j in np.nonzero((np.maximum(B[:, :3], B[i, :3]) - np.minimum(B[:, 3:], B[i, 3:])).max(1) < .05)[0]:
                q = ps[j]
                if j == i or any(w in q.name for w in FAST) or not of(j).num_tri():
                    continue
                if not (foot and q.name in FITTING):
                    held = min(held, S[i].min_gap(S[j], .05))
                if q.name in FITTING:
                    continue
                c = S[i] ^ S[j]
                if c.volume() > 1e-7:
                    b = np.array(c.bounding_box())
                    d = min((b[3:] - b[:3]).min(), 3 * c.volume() / c.surface_area())
                    if d > deep:
                        out.append((f"{p.name} / {q.name}", round(float(d), 4), at))
            if held > gap:
                out.append((p.name + " / nothing", round(float(held), 4), at))
    return out
