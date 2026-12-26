"""Show and Hide a subassembly (task 0585g; numbers 3 and 4): instant steps."""

from __future__ import annotations

from . import MARK, Kind, OnTimeLine
from ._common import take_target, target_row


def label(b) -> str:
    return f"{'Show' if b.kind == 'SHOW' else 'Hide'} {b.target_name or '?'}"


def bake(k, b, f0, f1) -> None:
    from .. import animation, build
    ob = k.uids.get(b.target_uid)
    if ob is None:
        k.warnings.append(f"'{animation.block_label(b)}': subassembly not found")
        return
    hidden = b.kind == "HIDE"
    for t in [ob] + k.tree.descendants(ob):
        if t.get(build.PROP_EXCLUDED):
            continue
        keys = k.vkeys.setdefault(t.name, [(1, bool(t.hide_render), "CONSTANT", "AUTO")])
        k.merge(keys, f0, hidden, "CONSTANT")


def draw(context, box, col, scene, a, b) -> None:
    target_row(box, b)


def add(context, a, b) -> None:
    take_target(context, b)


def _check(scene, b) -> str:
    return "" if b.target_uid else "pick a subassembly first"


TIME_LINE = OnTimeLine(MARK, check=_check)

_HOOKS = dict(label_of=label, bake=bake, draw=draw, add=add,
              time_line=TIME_LINE, target=True, instant_always=True, new_duration=0.0)
KINDS = (Kind("SHOW", 3, "Show", "A subassembly appears", "HIDE_OFF", add_label="Show subassembly", **_HOOKS),
         Kind("HIDE", 4, "Hide", "A subassembly disappears", "HIDE_ON", add_label="Hide subassembly", **_HOOKS))
