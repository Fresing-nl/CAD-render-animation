"""A truck with its trailers from the vehicle page in the scene (task 0884m): read as one, put down as one, changed as one.

On the page a combination is one text (``core/vehicles/combination.py``). In the project each vehicle keeps its own, without the others, and ``vehicle_combos.py`` couples them:
they stand on their wheels, the trailer's legs are up, and the truck pulls the trailer by hand or along a path. Nothing new is stored."""
from __future__ import annotations

import bpy
from mathutils import Matrix

from ..core.vehicles import combination as C, spec as SP
from . import vehicle_ahead, vehicle_sets as S, vehicles as B


def those(scene, root) -> list:
    """The truck and all that is coupled behind it, front to rear, as far as they are the app's own vehicles; [root] when it stands alone."""
    from . import vehicle_combos as VC
    mine = VC.living(scene)
    if not mine:
        return [root]
    lead = VC.lead_of(scene, root, mine)
    out = [lead, *(c.trailer for c in VC.chain(scene, lead, mine=mine))]
    return out if len(out) <= C.MOST and all(B.is_vehicle(o) and SP.design_of(B.spec(o)) is not None for o in out) else [root]


def read(scene, root) -> tuple:
    """(the whole as one spec, which of them ``root`` is, the names of all)."""
    from . import vehicle_rail as VR
    if VR.is_rail(root):
        return VR.read(scene, root)
    row = those(scene, root)
    if len(row) == 1:
        sp = B.spec(root)
        return ({**sp, "paint": {k: v for k, v in sp["paint"].items() if k != "on"}} if C.runs_on(sp) else sp), 0, [root.name]
    return C.together([B.spec(o) for o in row]), row.index(root), [o.name for o in row]


def put(scene, whole: dict, x: float, y: float, heading: float = 0.0, z: float | None = None):
    """The vehicle with all behind it on the ground, coupled, straight -> the first one's top object. ``RuntimeError`` in words when they cannot be coupled:
    then nothing is there."""
    parts = C.apart(whole)
    vehicle_ahead.ensure([sp for sp, _x in parts], parts=True)           # (coupled they stand on wheels that turn)
    ground, tops = S.ground_of(scene), []
    try:
        for sp, dx in parts:
            tops.append(_behind(scene, sp, tops[0], dx, ground) if tops else S.put(scene, sp, x, y, heading, z, ground, parts=True))
        return _couple(scene, tops)[0]
    except (RuntimeError, ValueError):
        _clear(scene, tops)
        raise


def _behind(scene, sp: dict, lead, dx: float, ground):
    """One vehicle ``dx`` metres along the lead's own axis, on the ground there."""
    M = lead.matrix_world @ Matrix.Translation((dx, 0.0, 0.0))
    p = M.translation
    return S.put(scene, sp, p.x, p.y, S.heading_of(lead), p.z, ground, parts=True)


def _couple(scene, tops: list) -> list:
    """All of them coupled, front to rear -> their top objects (one that was a single mesh is another object now)."""
    from . import vehicle_combos as VC
    bpy.context.view_layer.update()
    for i in range(len(tops) - 1):
        c = VC.couple(scene, tops[i], tops[i + 1], 0.0)
        tops[i], tops[i + 1] = c.puller, c.trailer
    return tops


def _clear(scene, tops: list) -> None:
    names = [o.name for o in tops]
    for n in reversed(names):
        o = scene.objects.get(n)
        if o is not None:
            _off(scene, o)
            B.remove(scene, o)


def _off(scene, ob) -> None:
    """Uncoupled on both sides and off its wheels: only its parts are left, to be made anew or removed."""
    from . import vehicle_combos as VC, vehicle_rig as VR
    for n in [c.name for c in VC.living(scene) if ob in (c.puller, c.trailer)]:
        VC.remove(scene, VC.get(scene, n))
    rig = VR.of_top(scene, ob)
    if rig is not None:
        VR.take_off(scene, rig)


def why_not(scene, names: list, whole: dict) -> str:
    """Why these placed vehicles cannot become the whole, in words; "" = they can. Only another paint, dirt or lamps always can."""
    from . import drive, vehicle_rail as VR
    if _rail(scene, names, whole):
        return VR.why_not(scene, names, whole)
    old = [B.spec(scene.objects[n]) for n in names]
    if _same(old, whole):
        return ""
    for it in drive.items(scene):
        if it.thing is not None and it.thing.name in names:
            return f"'{it.thing.name}' drives along a path: only paint, dirt and lamps can be changed. Take its path away first, or put a new one down"
    return ""


def _rail(scene, names: list, whole: dict) -> bool:
    """Is it a train, or does it become one (``vehicle_rail.py``)?"""
    from . import vehicle_rail as VR
    return C.TR.is_rail(whole) or any(VR.is_rail(scene.objects[n]) for n in names)


def _same(old: list, whole: dict) -> bool:
    new = [sp for sp, _x in C.apart(whole)]
    return len(old) == len(new) and all(SP.shape_key(a) == SP.shape_key(b) for a, b in zip(old, new))


def lost(scene, names: list, whole: dict) -> list:
    """What goes with it, said before it is done."""
    if _rail(scene, names, whole):
        from . import vehicle_rail
        return vehicle_rail.lost(scene, names, whole)
    new = [sp for sp, _x in C.apart(whole)]
    out = list(B.lost([(scene.objects[n], sp) for n, sp in zip(names, new)]))
    gone = names[len(new):]
    return [*out, *(f"'{n}' goes: the combination has no such trailer any more" for n in gone)]


def change(scene, names: list, whole: dict) -> tuple:
    """The placed ones (``read``'s names) become the whole; the first keeps its place -> (how many changed, words)."""
    if _rail(scene, names, whole):
        from . import vehicle_rail
        return vehicle_rail.change(scene, names, whole)
    why = why_not(scene, names, whole)
    if why:
        return 0, [why]
    roots = [scene.objects[n] for n in names]
    parts = C.apart(whole)
    if _same([B.spec(r) for r in roots], whole):
        return S.change_all(scene, list(zip(roots, [sp for sp, _x in parts])))
    vehicle_ahead.ensure([sp for sp, _x in parts], parts=True)
    # Only a different shape needs new joints. Keep the other rigs (tyres, ride,
    # steering and the user's own adjustments), even when their neighbour changes.
    from . import vehicle_combos as VC
    for i in reversed(range(len(roots))):
        root = roots[i]
        if i >= len(parts) or SP.shape_key(B.spec(root)) != SP.shape_key(parts[i][0]):
            _off(scene, root)
        else:
            for name in [c.name for c in VC.living(scene) if c.puller == root]:
                VC.remove(scene, VC.get(scene, name))
    bpy.context.view_layer.update()
    keep = min(len(names), len(parts))
    done, words = S.change_all(scene, [(r, sp) for r, (sp, _x) in zip(roots, parts) if B.spec(r) != sp])
    for n in names[keep:]:
        B.remove(scene, scene.objects[n])
    ground = S.ground_of(scene)
    lead = scene.objects[names[0]] if names[0] in scene.objects else roots[0]
    tops = [lead]
    bpy.context.view_layer.update()
    for i, (sp, dx) in enumerate(parts[1:], 1):
        if i < keep:
            tops.append(roots[i])
            tops[i].matrix_world = lead.matrix_world @ Matrix.Translation((dx, 0.0, 0.0))
        else:
            tops.append(_behind(scene, sp, lead, dx, ground))
    try:
        _couple(scene, tops)
    except (RuntimeError, ValueError) as exc:
        words = [*words, f"They stand behind each other but are not coupled: {exc}"]
    return max(done, len(parts)), words


def trial(scene, folder: str, at=(0.0, 0.0), metric=lambda name, s: None) -> str:
    """The PC check's round: put together, saved as one, put down twice, the trailer changed. ``RuntimeError`` in words when something is wrong."""
    import time

    from ..core.vehicles import own as OW, page as PG

    def must(ok, words):
        if not ok:
            raise RuntimeError(words)
    p = PG.Page(PG.sample(SP.design("truck_long_round")))
    must(p.hang(1, PG.sample(SP.design("semi_curtain_long"))), "; ".join(p.said))
    p.same_paint(True)
    p.look_at(0)
    p.set_paint(scheme="one", c1="RAL 5010")
    got = OW.load(OW.save(p.whole, folder, "Check truck and trailer", replace=True))
    must(len(C.row(got)) == 2 and C.runs_on(C.row(got)[1]), "the file does not hold both, or not their paint")
    for i, name in enumerate(("first", "again")):
        t0 = time.perf_counter()
        root = put(scene, got, at[0], at[1] - 8 * i)
        metric(name, time.perf_counter() - t0)
    row = those(scene, root)
    must(len(row) == 2, "they stand there, but are not coupled")
    p = PG.Page(*read(scene, root)[:1])
    must(p.hang(1, PG.sample(SP.design("semi_flat_long"))), "; ".join(p.said))
    _n, said = change(scene, [o.name for o in row], p.whole)
    lead = next((o for o in B.vehicles(scene) if len(those(scene, o)) == 2 and B.spec(those(scene, o)[1])["design"] == "semi_flat_long"), None)
    must(lead is not None, f"the other trailer is not behind the truck: {'; '.join(said)}")
    return f"{C.size_words(p.whole)}; coupled, saved as one, trailer changed"
