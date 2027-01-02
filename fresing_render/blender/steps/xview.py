"""Explode to view (task 0585g; number 16; task 0480f): an exploded view played from % to %."""

from __future__ import annotations

import contextlib

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    from ...core import xview_play
    return xview_play.step_label(b.xview, b.xview_from, b.xview_to)


def bake(k, b, f0, f1) -> None:
    """Keys of an Explode to view step (task 0480f): each piece of the view from its place at From % to its place
    at To %, as Go to pose writes a move (``rest @ delta``); a piece the view does not move gets no key. A piece
    that stands elsewhere when the step starts goes to its From place at once (said to the clash check). A piece
    with its own part of the slider (task 0480i: a realistic take-apart's rounds, a row's From / To) moves only
    in the frames of that part. A screw or nut that turns out along its thread (task 0480j) gets a key every frame
    of its part – more where it turns fast (``unscrew.STEPS_PER_TURN`` per turn) – each at its eased place."""
    import math
    import time

    from .. import animation, build
    scene, warnings, okeys, ostate, jumps = k.scene, k.warnings, k.okeys, k.ostate, k.jumps
    place_now, differs, _merge = k.place_now, k.differs, k.merge
    block_label = animation.block_label
    from ...core import unscrew, xview_play
    from ...core import xviews as XV
    from .. import xview_places, xview_touch, xviews

    def natural(ob):
        """What a joint's holder, or a part that goes along with its sub-assembly, has at Build without the view."""
        return ob.matrix_basis.copy()
    view = xviews.views(scene).get(b.xview) if b.xview else None
    if view is None:
        warnings.append(f"'{block_label(b)}': " + (xview_play.gone_words(b.xview) + "; this step moves nothing"
                                                   if b.xview else "pick an exploded view"))
        return
    t = time.perf_counter()
    a, z = xview_play.shares(b.xview_from, b.xview_to)
    fps = animation.fps_of(k.anim)
    interp, ez = animation.keys_of_easing(b, fps)
    n = 0
    wins: dict = {}
    spins: dict = {}
    mdl = xviews.model(scene)
    plan = xviews.plan_of(scene, view, wins, spins)
    left = k.xviews_left = getattr(k, "xviews_left", None) or xview_places.Left(mdl)
    left.drop_moved(place_now, differs)
    stays = left.plan(without=plan)                    # (what an earlier view moved and this one does not: it stays there)
    with _as_it_stands(k, mdl):
        its = left.keep(xview_places.items(mdl, view.kind, {**stays, **plan}, {**left.spins(), **spins}, natural,
                                           kinds={u: x for u, x in left.kinds().items() if u in stays}))
    its = [it for it in its if not it.ob.get(build.PROP_ROOT) and xview_places.moves(it)
           and any(u not in stays for _v, u in it.steps)]
    frames = _frames([wins.get(u) for it in its for _v, u in it.steps if u not in stays], a, z, f0, max(f1, f0 + 1))

    def share_of(uid, at) -> float:
        return left.share(uid) if uid in stays else XV.share_at(wins.get(uid), at)
    film = None
    if view.kind == "REALISTIC" and its:
        film = xview_touch.Film(view, block_label(b), {it.ob.name: [(d.copy(), u) for d, u in it.steps if u not in stays]
                                                       for it in its}, wins, frames, a, z, f0, max(f1, f0 + 1),
                                animation.ease_of(b), bool(k.jkeys or okeys))
    for it in its:
        ob = it.ob
        try:
            rinv = build.rest_basis(ob).inverted()
        except ValueError:
            continue

        def delta(share, it=it, rinv=rinv):
            return rinv @ it.at(share)
        d0 = delta(lambda uid: share_of(uid, a))
        d1 = delta(lambda uid: share_of(uid, z))
        parts = list(dict.fromkeys(frames[wins.get(u)] for v, u in it.steps
                                   if v.length > xview_places.TINY and u not in stays))
        if not parts:
            continue
        now = place_now(ob)
        keys = okeys.get(ob.name) or okeys.setdefault(ob.name, [(1, now, "CONSTANT", "AUTO")])
        if differs(now, d0, 1e-7):
            jumps.setdefault(f0, set()).add(ob.name)        # (a cut, not a motion: the clash check)
        fa, fb = min(p[0] for p in parts), max(p[1] for p in parts)
        if fa > f0:
            _merge(keys, f0, d0, "CONSTANT")
        if it.spin is None and len(parts) == 1:
            _merge(keys, fa, d0, interp, ez)
        else:
            # a key every frame, each at its eased place: a fastener that turns out along its thread (task 0480j), a
            # part with moves in more than one part of the slider (task 1000a: its own and its sub-assembly's)
            # – and on every whole frame: between two keys of a turn the part leaves its axis by as much as its own origin
            # lies beside it (task 1000a: a nut swung 12 mm through its rod in the pictures)
            m = 1
            if it.spin is not None:
                m = max(1, min(int(animation.XVIEW_TURN_KEYS / max(fb - fa, 1.0)),
                               int(math.ceil(it.spin[2].turns * unscrew.STEPS_PER_TURN / max(fb - fa, 1.0)))))
            go = {p: animation.ease_of(b, (p[1] - p[0]) / fps) for p in parts}

            def share(uid, f):
                if uid in stays:
                    return left.share(uid)
                w = wins.get(uid)
                ga, gb = frames[w]
                sa, sz = XV.share_at(w, a), XV.share_at(w, z)
                return sa + (sz - sa) * (go[ga, gb](min(1.0, max(0.0, (f - ga) / (gb - ga)))) if (ga, gb) in go else 1.0)
            at = sorted({i / m for i in range(int(math.ceil(fa * m)), int(math.ceil(fb * m)))}
                        | {f for p in parts for f in p if f < fb})
            for f in at:
                _merge(keys, f, delta(lambda uid, f=f: share(uid, f)), "LINEAR", "AUTO")
        _merge(keys, fb, d1, "CONSTANT")
        ostate[ob.name] = left.stand[ob.name] = d1
        n += it.piece
    left.played(its)
    for uid, (off, why) in plan.items():
        left.at[uid] = (off, why, spins.get(uid), view.kind, XV.share_at(wins.get(uid), z))
    if film is not None:                               # task 1000a: tested along the way as it is played
        if film.posed:
            _FILMS.append(film)
        else:
            warnings += film.words(scene)
        also = _together(k, b)
        if also:
            warnings.append(f"'{block_label(b)}': '{block_label(also[0])}' moves joints at the same time – the pieces go "
                            "along and are not tested against each other then")
    animation.XVIEW_STATS.update(pieces=n, seconds=time.perf_counter() - t)
    if not n:
        warnings.append(f"'{block_label(b)}': the view '{view.name}' moves no piece – press Explode in its "
                        "window")


@contextlib.contextmanager
def _as_it_stands(k, mdl):
    """The joints for a moment as the steps before this one leave them: a sub-assembly on a raised boom leaves along the
    boom as it stands then, as the Exploded views window shows it (task 1000a) – not as it stands at Build."""
    import bpy

    from .. import joints
    was = {}
    if mdl.carried():
        for j in k.s.joints:
            if not j.follows and j.name in k.jstate and abs(joints.get_value(j) - k.jstate[j.name]) > 1e-9:
                was[j.name] = joints.get_value(j)
                joints.set_value(j, k.jstate[j.name], use_limits=False)
    if mdl.carried():                          # (the view put back a moment ago: its places are not worked out yet)
        bpy.context.view_layer.update()
    try:
        yield
    finally:
        for name, v in was.items():
            joints.set_value(k.s.joints[name], v, use_limits=False)
        if was:
            bpy.context.view_layer.update()


def _together(k, b) -> list:
    """The other steps that move joints while this one plays: the pieces go with them, untested."""
    from .. import animation
    from . import get
    end = b.start + b.duration
    return [o for o in k.anim.blocks if o.enabled and o.kind != b.kind and getattr(get(o.kind), "ways", None) is not None
            and o.start < end - 1e-6 and o.start + o.duration > b.start + 1e-6 and not animation.is_instant(o)]


_FILMS: list = []           # the steps whose pieces are tested once the film is there (task 1000a)


def prepare(scene, anim, b, warnings) -> None:
    _FILMS.clear()                              # (a Build that stopped half-way left its films)


def after(scene, anim, blocks, warnings) -> None:
    films, _FILMS[:] = list(_FILMS), []
    for film in films:
        warnings += film.words(scene)


def _frames(windows, a: float, z: float, f0, f1) -> dict:
    """{window: (first, last frame)} of the pieces' parts of the slider, played from share ``a`` to ``z`` in the frames
    ``f0`` … ``f1``. On whole frames – unless a part is then shorter than a frame (many rounds in a short step): all of
    them where they fall, as rounds pushed onto the same frame would leave at the same time (task 1000a)."""
    out = {}
    for w in set(windows):
        ta, tb = 0.0, 1.0
        if w is not None and abs(z - a) > 1e-9:         # its part of the slider: the frames of that part
            lo, hi = max(w[0], min(a, z)), min(w[1], max(a, z))
            if hi > lo:
                ta, tb = sorted(((lo - a) / (z - a), (hi - a) / (z - a)))
        out[w] = (f0 + ta * (f1 - f0), f0 + tb * (f1 - f0))
    whole = {w: (int(round(p)), int(round(q))) for w, (p, q) in out.items()}
    return whole if all(q > p for p, q in whole.values()) else out


def draw(context, box, col, scene, a, b) -> None:
    """The settings of an Explode to view step (task 0480f): the view, From % → To %, and what it moves – always the
    same rows (the panel stays still)."""
    from ...core import xview_play
    from ..ui import split_props, wrap
    s = context.scene.fresing
    col = split_props(box)
    col.prop_search(b, "xview", s, "exploded_views", text="View", icon="FULLSCREEN_ENTER")
    row = col.row(align=True)
    row.prop(b, "xview_from", text="From", slider=True)
    row.prop(b, "xview_to", text="To", slider=True)
    view = s.exploded_views.get(b.xview) if b.xview else None
    if view is not None:
        text, icon, alert = (f"Moves the pieces of '{view.name}' (0 % = the CAD places, 100 % = the view); Back to "
                             "CAD brings them back"), "INFO", False
    elif b.xview:
        text, icon, alert = xview_play.gone_words(b.xview)[:1].upper() + xview_play.gone_words(b.xview)[1:], \
            "ERROR", True
    elif len(s.exploded_views):
        text, icon, alert = "Pick one of your exploded views", "ERROR", False
    else:
        text, icon, alert = "No exploded view yet: make one in Fresing > Exploded views…", "ERROR", False
    wrap(box, context, text, icon=icon, alert=alert, inset=12)


def add(context, a, b) -> None:
    from .. import xviews
    v = xviews.active_view(context.scene)
    if v is not None:
        b.xview = v.name
        # The + menu appends after the previous enabled step. Keep a second
        # move of this view continuous, without changing Duplicate or old films.
        previous = next((o for o in reversed(a.blocks) if o != b and o.enabled), None)
        if previous is not None and previous.kind == "XVIEW" and previous.xview == v.name:
            b.xview_from = previous.xview_to
            b.xview_to = 0.0 if previous.xview_to == 100.0 else 100.0


def _track(scene, b) -> tuple:
    return ("xview", b.xview) if b.xview else ()


def _check(scene, b) -> str:
    if not b.xview:
        return "pick an exploded view first"
    return "" if scene.fresing.exploded_views.get(b.xview) is not None else f"there is no exploded view '{b.xview}'"


def _link(scene, b, above, write: bool) -> bool:
    """From % = where the view stands: To % of its last step, 0 % when the parts were put back since (or at the
    start)."""
    now = 0.0
    for o in above:
        if o.kind == "XVIEW":
            now = float(o.xview_to)
        elif o.kind == "CAD" and not o.cad_whole:
            continue                                # (one subassembly: nobody says which pieces it brought home)
        else:
            now = 0.0
    if write and abs(b.xview_from - now) > 1e-6:
        b.xview_from = now
    return abs(b.xview_from - now) < 1e-3


def _name(b) -> str:
    return f"{b.xview} {b.xview_to:.0f} %" if b.xview else ""


TIME_LINE = OnTimeLine(STATE, _track, check=_check, link=_link, name_of=_name)

KINDS = (Kind("XVIEW", 16, "Explode to view", "Plays an exploded view: its pieces move from their places at From % to "
              "their places at To % (0 % = where the CAD file has them, 100 % = the exploded view). Back to CAD brings "
              "them back", "FULLSCREEN_ENTER", motion=True, label_of=label, bake=bake, draw=draw, add=add,
              prepare=prepare, after=after, time_line=TIME_LINE),)
