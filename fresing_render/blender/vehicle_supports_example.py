"""Two carried loads and how they are measured (task 0889d), shared by the test tour, the PC check, the guide's pictures and the tests. All with the buttons' own functions."""

from __future__ import annotations

import numpy as np
from mathutils import Matrix, Vector

from . import transporter_ways as W, vehicle_supports as SU


def section(scene, y: float = 0.0):
    """A made-up ship section on stools, tied down; it stands. Returns the supports' empty."""
    return SU.carry(scene, SU.add_load(scene, "ship_section", (0.0, y, 0.0)), higher=.7, tonnes=0.0)


def by_hand(scene, y: float = 0.0):
    """A made-up separator the user has changed: a beam moved with its stools, one made longer, a stack of timber added, the saddle a steel cradle. Returns the supports' empty."""
    top = SU.carry(scene, SU.add_load(scene, "separator", (0.0, y, 0.0)), tonnes=0.0)
    of = lambda kind: [o for _t, o, q in SU.listed(top) if q["kind"] == kind]      # noqa: E731
    pull = SU.Pull(scene, top, of("cross")[:1])
    pull.to(-1.4, 0.0)
    pull.done()
    SU.set_one(scene, top, of("cross")[-1:], long=5.6)
    for ob in of("saddle"):
        SU.set_one(scene, top, [ob], kind="cradle", colour="yellow")
    SU.set_one(scene, top, SU.add_piece(scene, top, "stool", SU.kept(top)["cog"][0] - 1.0, 0.0), body="blocks", wide=1.1, long=1.1)
    return top


def left_behind(scene, y: float = 0.0):
    """A transformer is taken 25 m ahead and left on stands. Returns (the animation, the supports' empty)."""
    top = SU.carry(scene, SU.add_load(scene, "transformer", (0.0, y, 0.0)), style="beams", tonnes=0.0)
    return away(scene, top, 25.0, True), top


def away(scene, top, far: float, leave: bool = False):
    """The steps: ``far`` metres ahead, then (``leave``) set down on stands and out from under it."""
    from . import animation
    it = SU.item_of(scene, top)
    if len(scene.fresing.animations) == 0 or leave:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    x, y, _z, h, _high = W.last(scene, it)
    W.go(scene, it, [W.line((x, y), (x + far * np.cos(h), y + far * np.sin(h)))])
    if leave:
        SU.stands(scene, top)
        W.down(scene, it)
    return animation.active(scene)


def measure(scene, top) -> dict:
    """gap = the most any stool ends under the load (m, by a ray up from its timber), pieces, lines, tonnes on a line, what is wrong."""
    from . import ground_drag as GD
    import bpy
    bpy.context.view_layer.update()
    solids = [GD._Solid(o, M, bvh=GD._bvh(o.data)) for o, M, _a, _b, ev in GD._shapes(scene, GD.members(scene, [SU.load_of(scene, top)]).values()) if not ev]
    worst = 0.0
    for ob, p in SU.pieces_of(top):
        if p.kind != "stool":
            continue
        far = p.size["d"] * .33
        best = np.inf
        for dx in (-far, 0, far):
            for dy in (-far, 0, far):
                at = ob.matrix_world @ Vector((dx, p.size["lean"] + dy, p.size["high"] + p.size["sx"] * dx + p.size["sy"] * dy - .05))
                for s in solids:
                    hit, loc, _n, _i = s.cast(s.mi @ at, (s.mi.to_3x3() @ Vector((0, 0, 1))).normalized())
                    if hit:
                        best = min(best, abs((s.mw @ loc - at).z - .05))
        worst = max(worst, best)
    text = SU.kept(top)
    return {"gap": worst, "pieces": len(SU.pieces_of(top)), "lines": len(SU.ties_of(top)), "tonnes": text["line"], "said": text["said"]}


def loose(scene, top, until: int | None = None, every: int = 25) -> float:
    """The most the load moves on its supports in the film (m)."""
    root, first, worst = SU.load_of(scene, top), None, 0.0
    for f in range(1, (until or scene.frame_end) + 1, every):
        scene.frame_set(f)
        R = np.array(root.matrix_world.inverted() @ top.matrix_world)
        first = R if first is None else first
        worst = max(worst, float(np.abs(R - first).max()))
    return worst


def view(look, at) -> Matrix:
    m = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = Vector(at)
    return m


