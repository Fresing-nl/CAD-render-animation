"""Assembly sequence (task 0585g; number 11; task 0100): a subassembly taken apart part by part, or put together. Its
length follows from the parts (``sequence.prepare`` before the loop)."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine
from ._common import take_target, target_row


def label(b) -> str:
    from .. import sequence
    return sequence.label(b)


def keys(k):
    """The Build's state as the sequence's ``Keys`` (also for a Take apart played backwards by Back to CAD)."""
    from .. import sequence
    return sequence.Keys(k.anim, k.jstate, k.ostate, k.okeys, k.vkeys, k.fkeys, k.fxray, k.seq_home, k.merge,
                         k.warnings, k.uids, k.tree, k.jumps)


def bake(k, b, f0, f1) -> None:
    from .. import sequence
    sequence.bake_step(k.scene, b, f0, keys(k))


def draw(context, box, col, scene, a, b) -> None:
    """The settings of an Assembly sequence step (task 0100)."""
    from ...core.words import plural
    from ..ui import gap, split_props, where, wrap
    target_row(box, b)
    row = box.row(align=True)
    row.prop_enum(b, "seq_mode", "APART")
    row.prop_enum(b, "seq_mode", "TOGETHER")
    col = split_props(box)
    col.prop(b, "seq_order", text="Order")
    col.prop(b, "seq_direction", text="Direction")
    if b.seq_direction == "AXIS":
        col.row(align=True).prop(b, "seq_axis", expand=True)
    col.prop(b, "seq_by_size", text="Distance by size")
    if not b.seq_by_size:
        col.prop(b, "seq_distance", text="Distance")
    col.prop(b, "seq_part_time", text="Per part (s)")
    col.prop(b, "seq_overlap", text="Overlap", slider=True)
    col.prop(b, "seq_end", text="At the end")
    col.prop_search(b, "seq_view", context.scene.fresing, "exploded_views", text="Ends in",       # task 0480f (S1)
                    icon="FULLSCREEN_ENTER")
    box.prop(b, "seq_trails", text="Trail lines (one per part)")
    n = b.seq_count
    if b.target_uid:
        text = f"{plural(n, 'part')} {'move' if n != 1 else 'moves'} · {b.duration:.1f} s"
        if b.seq_order == "OUTSIDE_IN" and b.seq_fasteners:
            text += f" · {plural(b.seq_fasteners, 'fastener')} first"
        wrap(box, context, text, icon="INFO", inset=12)
        if b.seq_left_out:
            wrap(box, context, f"{plural(b.seq_left_out, 'hose or chain link', 'hoses or chain links')} left out: "
                               "they follow the parts they hang on", icon="INFO", inset=12)
        if b.seq_hidden:
            wrap(box, context, f"{plural(b.seq_hidden, 'hidden part')} left out: "
                               f"{'it stays' if b.seq_hidden == 1 else 'they stay'} hidden ({where('structure')})",
                 icon="INFO", inset=12)
        if b.seq_riders:
            wrap(box, context, f"{plural(b.seq_riders, 'part rides', 'parts ride')} on another part (a joint "
                               f"carries {'it' if b.seq_riders == 1 else 'them'}) and "
                               f"{'leaves' if b.seq_riders == 1 else 'leave'} before it", icon="INFO", inset=12)
    gap(box, size=0.5)
    sub = box.row(align=True)
    sub.prop(b, "seq_preview", text="Preview", slider=True)
    if b.seq_preview > 0.0:
        wrap(box, context, "Preview only: back to 0 % (or Build & play) puts the parts back", icon="INFO", inset=12)
    elif context.scene.fresing.anim_baked:
        wrap(box, context, "Moving the preview takes the built animation off (Build & play again after)",
             icon="INFO", inset=12)


def add(context, a, b) -> None:
    import uuid

    from .. import sequence
    take_target(context, b)
    b.seq_id = uuid.uuid4().hex[:12]
    b.easing = "SMOOTH"
    sequence.count(context.scene, b)       # its length follows from the parts


def duplicate(context, a, src, nb) -> None:
    import uuid
    nb.seq_id = uuid.uuid4().hex[:12]       # its own trail lines (task 0100)
    nb.seq_preview = 0.0


def picked(context, b) -> None:
    from .. import sequence
    sequence.end_preview(context.scene)
    sequence.count(context.scene, b)


def _track(scene, b) -> tuple:
    return ("parts", b.target_uid) if b.target_uid else ()


def _check(scene, b) -> str:
    return "" if b.target_uid else "pick a subassembly first"


def _read(scene, b, before) -> None:
    from .. import sequence
    sequence.count(scene, b)


TIME_LINE = OnTimeLine(PLAY, _track, check=_check, read=_read)

KINDS = (Kind("SEQUENCE", 11, "Assembly sequence", "Takes a subassembly apart part by part (or puts it together): the "
              "parts fly out one after another, fasteners first", "MOD_EXPLODE", add_label="Assembly sequence",
              motion=True, target=True, length="PARTS", label_of=label, bake=bake, draw=draw, add=add,
              time_line=TIME_LINE,
              duplicate=duplicate, picked=picked),)
