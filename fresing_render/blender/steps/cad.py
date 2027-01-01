"""Back to CAD (task 0585g; number 13; task 0129): every joint and moved part back to the CAD file's place – of the
whole model or of one subassembly. Right after a Take apart of it, that step plays backwards first (task 0132,
``animation.apart_before``)."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    return "Back to CAD" if b.cad_whole or not b.target_name else f"Back to CAD: {b.target_name}"


def _joints(k, b, values: dict, f0, f1) -> None:
    for name, v in values.items():
        if abs(v - k.jstate[name]) > 1e-9:
            k.joint_move(k.s.joints[name], k.jstate[name], v, f0, f1, b.easing)


def walk(k, b, f0, f1) -> None:
    """The joints only; ``k.late`` = the share of the step they wait while a Take apart plays backwards."""
    from .. import animation
    got = animation.cad_targets(k.scene, b, k.jstate, {}, k.tree, k.uids)
    if got is not None:
        k.late = animation.REVERSE_SHARE if animation.apart_before(k.anim, b) is not None else 0.0
        _joints(k, b, got[0], f0, f1)


def bake(k, b, f0, f1) -> None:
    from .. import animation, sequence
    from .sequence import keys as seq_keys
    scene, anim, uids, ident, jstate, ostate = k.scene, k.anim, k.uids, k.ident, k.jstate, k.ostate
    block_label, seq_home = animation.block_label, k.seq_home
    got = animation.cad_targets(scene, b, jstate, ostate, k.tree, uids)
    if got is None:
        k.warnings.append(f"'{block_label(b)}': pick a subassembly (or tick Whole model)" if not b.target_uid
                          else f"'{block_label(b)}': subassembly not found")
        return
    values, objs = got
    scope = None if b.cad_whole else uids.get(b.target_uid)
    inside = _inside(uids, scope)
    apart = animation.apart_before(anim, b, inside)
    if apart is not None:
        # the Take apart right before it, backwards (task 0132); joints and other parts after it
        in_seq = {o.name for o in sequence.movers(scene, sequence.target(scene, apart, uids), k.tree).parts}
        rest = any(abs(v - jstate[n]) > 1e-9 for n, v in values.items()) or any(
            any(abs(d[r][c] - ident[r][c]) > 1e-9 for r in range(4) for c in range(4))
            for n in objs for d in [sequence.home_top(seq_home, n, ostate.get(n, ident)) if n in in_seq
                                    else ostate.get(n, ident)])
        d_rev = b.duration * (animation.REVERSE_SHARE if rest else 1.0)
        sequence.bake_step(scene, animation._Reversed(apart, b.start, d_rev), f0, seq_keys(k))
        f0 = min(animation.frame_of(anim, b.start + d_rev), f1)
    _joints(k, b, values, f0, f1)
    home = _views_home(k, scope)
    for name in dict.fromkeys(list(objs) + list(home)):
        d_from, d_to = ostate.get(name, ident), home.get(name, ident)
        if any(abs(d_from[r][c] - d_to[r][c]) > 1e-9 for r in range(4) for c in range(4)):
            k.object_move(name, d_from, d_to, f0, f1, b.easing)
        # a part an Assembly sequence took apart is home again: the Take aparts inside this step's scope
        # are undone; one round it, still open, now finds it at its CAD place (task 0162)
        stack = seq_home.get(name)
        if stack and scope is not None:
            stack[:] = [(u, ident.copy()) for u, _d in stack if not inside(u)]
        if not stack:
            seq_home.pop(name, None)


def _views_home(k, scope) -> dict:
    """{object name: its place} once the pieces of ``scope`` an exploded view moved are home and the others still stand
    where the view put them (task 1000a): a joint's holder goes back by the ways of those pieces only."""
    from .. import build, xview_places
    left = getattr(k, "xviews_left", None)
    if left is None or not left.at:
        return {}
    if scope is None:                                   # (the whole model: everything goes to its CAD place)
        left.at.clear()
        return {}
    left.drop_moved(k.place_now, k.differs)
    names = {scope.name} | {o.name for o in k.tree.descendants(scope)}
    back = {u for u in left.at if left.mdl.by_uid[u].name in names}
    out = {}
    for it in left.keep(xview_places.items(left.mdl, "", left.plan(), left.spins(), kinds=left.kinds())):
        if it.ob.name not in left.stand or not any(u in back for _v, u in it.steps):
            continue
        try:
            rinv = build.rest_basis(it.ob).inverted()
        except ValueError:
            continue
        out[it.ob.name] = left.stand[it.ob.name] = rinv @ it.at(lambda u: 0.0 if u in back else left.share(u))
    for u in back:
        del left.at[u]
    return out


def _inside(uids, scope):
    """uid -> does it lie in ``scope`` (or is it that sub-assembly)?"""
    def inside(uid):
        ob = uids.get(uid)
        while ob is not None and scope is not None:
            if ob == scope:
                return True
            ob = ob.parent
        return False
    return inside


def ways(w, b):
    """Every joint back to 0; with a Take apart played backwards first, in the last part of the step."""
    from .. import animation, logic, states
    from ..real_speed import Way
    uids = None if b.cad_whole else states.by_uid(w.scene)
    got = animation.cad_targets(w.scene, b, w.at, {}, None if b.cad_whole else logic.cached_tree(w.scene), uids)
    if got is None:
        return None
    apart = animation.apart_before(w.anim, b, None if b.cad_whole else _inside(uids, uids.get(b.target_uid)))
    return Way({n: [w.at[n], v] for n, v in got[0].items()},
               part=1.0 if apart is None else 1.0 - animation.REVERSE_SHARE)


def draw(context, box, col, scene, a, b) -> None:
    """The settings of a Back to CAD step (task 0129)."""
    from .. import animation
    from ..ui import wrap
    box.prop(b, "cad_whole", text="Whole model")
    if not b.cad_whole:
        row = box.row(align=True)
        row.label(text=b.target_name or "Nothing picked", icon="OBJECT_DATA")
        row.operator("fresing.block_target", text="Use selected", icon="EYEDROPPER")
    wrap(box, context, "Every joint goes back to its CAD value (a motor to its nearest whole turn) and moved parts "
                       "to their places, over the step's duration", icon="INFO", inset=12)
    s = context.scene.fresing
    anim = s.animations[s.animations_index] if 0 <= s.animations_index < len(s.animations) else None
    apart = animation.apart_before(anim, b) if anim is not None else None
    if apart is not None:
        wrap(box, context, f"Right after '{animation.block_label(apart)}': plays it backwards first (last part out "
                           "first in), so no part flies through another", icon="LOOP_BACK", inset=12).active = False


def add(context, a, b) -> None:
    from ._common import take_target
    b.cad_whole = True
    b.easing = "SMOOTH"
    take_target(context, b)


def picked(context, b) -> None:
    b.cad_whole = False                         # picked a subassembly: only its joints go back


def _check(scene, b) -> str:
    return "" if b.cad_whole or b.target_uid else "pick a subassembly first (or tick Whole model)"


TIME_LINE = OnTimeLine(STATE, ("motion",), covers=(("xview",), ("parts",)), check=_check,
                       name_of=lambda b: "CAD position" if b.cad_whole else "")

KINDS = (Kind("CAD", 13, "Back to CAD", "Brings every joint (of the whole model or of one subassembly) back to where the "
              "CAD file has it, and moved parts back to their places, over the step's duration: undoes a pose",
              "LOOP_BACK", motion=True, label_of=label, bake=bake, walk=walk, ways=ways, draw=draw, add=add, picked=picked,
              time_line=TIME_LINE),)
