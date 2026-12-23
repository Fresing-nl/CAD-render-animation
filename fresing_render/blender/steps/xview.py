"""Explode to view (task 0585g; number 16; task 0480f): an exploded view played from % to %."""

from __future__ import annotations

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
    block_label, ease, EASING = animation.block_label, animation.ease, animation.EASING
    from ...core import xview_play
    from ...core import xviews as XV
    from .. import xviews
    view = xviews.views(scene).get(b.xview) if b.xview else None
    if view is None:
        warnings.append(f"'{block_label(b)}': " + (xview_play.gone_words(b.xview) + "; this step moves nothing"
                                                   if b.xview else "pick an exploded view"))
        return
    t = time.perf_counter()
    a, z = xview_play.shares(b.xview_from, b.xview_to)
    by_uid = xviews.model(scene).by_uid
    interp, ez = EASING.get(b.easing, EASING["SMOOTH"])
    n = 0
    wins: dict = {}
    spins: dict = {}
    for uid, (off, _why) in xviews.plan_of(scene, view, wins, spins).items():
        ob = by_uid.get(uid)
        if ob is None or ob.get(build.PROP_ROOT) or not xview_play.moves(off):
            continue
        try:
            rinv = build.rest_basis(ob).inverted()
        except ValueError:
            continue
        w = wins.get(uid)
        sp = spins.get(uid)
        d0 = rinv @ xviews.placed(ob, off, XV.share_at(w, a), sp)
        d1 = rinv @ xviews.placed(ob, off, XV.share_at(w, z), sp)
        fa, fb = f0, max(f1, f0 + 1)
        if w is not None and abs(z - a) > 1e-9:         # its part of the slider: the frames of that part
            lo, hi = max(w[0], min(a, z)), min(w[1], max(a, z))
            if hi > lo:
                ta, tb = sorted(((lo - a) / (z - a), (hi - a) / (z - a)))
                fa = f0 + int(round(ta * (fb - f0)))
                fb = max(fa + 1, f0 + int(round(tb * (fb - f0))))
        now = place_now(ob)
        keys = okeys.get(ob.name) or okeys.setdefault(ob.name, [(1, now, "CONSTANT", "AUTO")])
        if differs(now, d0, 1e-7):
            jumps.setdefault(f0, set()).add(ob.name)        # (a cut, not a motion: the clash check)
        if fa > f0:
            _merge(keys, f0, d0, "CONSTANT")
        if sp is not None:                              # task 0480j: it turns out – keyed along its turn
            from ...core import unscrew
            sa, sz = XV.share_at(w, a), XV.share_at(w, z)
            # task 0697 (0667 anim #17): its own count of keys – ``n`` counts the pieces (XVIEW_STATS, the PC check)
            nk = min(animation.XVIEW_TURN_KEYS, max(fb - fa, int(math.ceil(sp[2].turns * unscrew.STEPS_PER_TURN))))
            for i in range(nk):
                e = ease(b.easing if b.easing in EASING else "SMOOTH", i / nk)
                d = rinv @ xviews.placed(ob, off, sa + (sz - sa) * e, sp)
                _merge(keys, fa + (fb - fa) * i / nk if i else fa, d, "LINEAR", "AUTO")
        else:
            _merge(keys, fa, d0, interp, ez)
        _merge(keys, fb, d1, "CONSTANT")
        ostate[ob.name] = d1
        n += 1
    animation.XVIEW_STATS.update(pieces=n, seconds=time.perf_counter() - t)
    if not n:
        warnings.append(f"'{block_label(b)}': the view '{view.name}' moves no piece – press Explode in its "
                        "window")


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
              time_line=TIME_LINE),)
