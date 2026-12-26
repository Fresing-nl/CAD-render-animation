"""Fade out and Fade in a subassembly (task 0585g; numbers 9 and 10; task 0073)."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine
from ._common import take_target, target_row


def label(b) -> str:
    target = b.target_name or "?"
    if b.kind == "FADE_OUT":
        return f"Fade {target} to X-ray" if b.fade_xray else f"Fade out {target}"
    return f"Fade in {target}"


def ends(b) -> tuple[float, float]:
    """(fade at the start, fade at the end) of a Fade step: 0 = the part as it is, 1 = gone (or fully X-ray)."""
    rest = 1.0 - min(max(float(b.fade_stop), 0.0), 100.0) / 100.0      # where the faded end lies
    return (0.0, rest) if b.kind == "FADE_OUT" else (rest, 0.0)


def bake(k, b, f0, f1) -> None:
    """Keys for a Fade step: the fade of every part of the subassembly (and its decals) eases from -> to; a
    part faded out fully is hidden from the last frame on, a part faded in shows from the first."""
    from .. import animation, build, fade
    block_label, warnings, merge = animation.block_label, k.warnings, k.merge
    fxray, fkeys, vkeys = k.fxray, k.fkeys, k.vkeys
    ob = k.uids.get(b.target_uid)
    if ob is None:
        warnings.append(f"'{block_label(b)}': subassembly not found" if b.target_uid else
                        f"'{block_label(b)}': pick a subassembly")
        return
    v0, v1 = ends(b)
    f1 = max(f1, f0 + 1)
    interp, ez = animation.EASING.get(b.easing, animation.EASING["SMOOTH"])
    xray = (bool(b.fade_xray), tuple(b.fade_color), float(b.fade_strength))
    gone = not b.fade_xray and max(v0, v1) >= 1.0 - 1e-9
    from .. import tree_maps
    maps = tree_maps.Maps()                 # task 0431: one children map per Fade block, not one walk per part
    for t in [ob] + k.tree.descendants(ob):
        if t.get(build.PROP_EXCLUDED) or t.type != "MESH":
            continue
        for o in fade.prepare(t, maps):
            if o.name in fxray and fxray[o.name][0] != xray[0]:
                warnings.append(f"'{block_label(b)}': '{o.get(build.PROP_NAME, o.name)}' fades to X-ray in one "
                                "step and to nothing in another: the last one counts")
            fxray[o.name] = xray
            start = float(o.get(fade.FADE, 0.0)) if not o.get(fade.LOOK) else 0.0
            if b.kind == "FADE_IN":
                start = v0                       # (before the step it is faded, or hidden)
            keys = fkeys.setdefault(o.name, [(1, start, "CONSTANT", "AUTO")])
            merge(keys, f0, v0, interp, ez)
            merge(keys, f1, v1, "CONSTANT")
        if not gone:
            if b.kind == "FADE_IN":
                keys = vkeys.setdefault(t.name, [(1, bool(t.hide_render), "CONSTANT", "AUTO")])
                merge(keys, f0, False, "CONSTANT")
            continue
        if b.kind == "FADE_OUT":
            keys = vkeys.setdefault(t.name, [(1, bool(t.hide_render), "CONSTANT", "AUTO")])
            merge(keys, f1, True, "CONSTANT")
        else:                                    # it was not there before: hidden until the fade starts
            keys = vkeys.setdefault(t.name, [(1, True, "CONSTANT", "AUTO")])
            merge(keys, f0, False, "CONSTANT")


def draw(context, box, col, scene, a, b) -> None:
    """The settings of a Fade out / Fade in step (task 0073)."""
    from ..ui import split_props, wrap
    target_row(box, b)
    col = split_props(box)
    col.prop(b, "fade_stop", text="Stop at" if b.kind == "FADE_OUT" else "Start at", slider=True)
    box.prop(b, "fade_xray", text="Fade to X-ray" if b.kind == "FADE_OUT" else "Fade in from X-ray")
    if b.fade_xray:
        col = split_props(box)
        col.prop(b, "fade_color", text="X-ray colour")
        col.prop(b, "fade_strength", text="Strength", slider=True)
    if b.fade_xray:
        text = "The parts turn see-through with glowing edges; the mechanism inside shows"
    elif b.fade_stop < 0.5:
        text = ("Gone at the end: hidden from then on" if b.kind == "FADE_OUT"
                else "Hidden until the step starts, then fades in")
    else:
        text = f"A {b.fade_stop:.0f} % ghost stays"
    wrap(box, context, text + ". Shows in rendered view, pictures and videos", icon="INFO", inset=12)


def add(context, a, b) -> None:
    take_target(context, b)


def _track(scene, b) -> tuple:
    return ("fade", b.target_uid) if b.target_uid else ()


def _check(scene, b) -> str:
    return "" if b.target_uid else "pick a subassembly first"


TIME_LINE = OnTimeLine(STATE, _track, fills=False, check=_check)

_HOOKS = dict(label_of=label, bake=bake, draw=draw, add=add, time_line=TIME_LINE, target=True, new_duration=1.0)
KINDS = (Kind("FADE_OUT", 9, "Fade out", "A subassembly fades away (or turns X-ray) over the step's duration, e.g. a "
              "housing that shows the mechanism inside", "MOD_OPACITY", add_label="Fade out subassembly", **_HOOKS),
         Kind("FADE_IN", 10, "Fade in", "A subassembly fades back in over the step's duration", "MATSHADERBALL",
              add_label="Fade in subassembly", **_HOOKS))
