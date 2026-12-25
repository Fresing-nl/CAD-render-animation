"""Fill and Empty a part that carries material (task 0898b; numbers 23 and 24). Build writes nothing on the parts: the plan of all
these steps goes on the scene as one text (``carried.PLAN``), read when the material is worked out for the film."""

from __future__ import annotations

import json

from . import PLAY, Kind, OnTimeLine


def _row(scene, b):
    from .. import carried
    return carried.by_uid(scene, b.carry_uid) if b.carry_uid else None


def _name(b) -> str:
    from .. import soil
    it = _row(b.id_data, b)
    return soil.shown_name(it.part) if it is not None and it.part is not None else "a part that is gone"


def label(b) -> str:
    from ..carried_settings import NAME_OF
    if b.kind == "FILL":
        return f"Fill {_name(b)} with {NAME_OF[b.carry_kind].lower()}"
    return f"Empty {_name(b)}"


def bake(k, b, f0, f1) -> None:
    from .. import animation
    it = _row(k.scene, b)
    if it is None or it.part is None:
        k.warnings.append(f"'{animation.block_label(b)}': pick a part that carries material")


def after(scene, anim, blocks, warnings) -> None:
    """Once per Build and kind: its steps join the plan."""
    from .. import animation, carried
    got = []
    for b in blocks:
        if _row(scene, b) is not None:
            f0 = animation.frame_of(anim, b.start)
            f1 = max(animation.frame_of(anim, b.start + b.duration), f0 + 1)
            got.append({"uid": b.carry_uid, "do": b.kind, "f0": int(f0), "f1": int(f1), "kind": b.carry_kind,
                        "much": round(float(b.carry_much), 3), "way": b.carry_way})
    if got:
        scene[carried.PLAN] = json.dumps(json.loads(scene.get(carried.PLAN, "[]")) + got, separators=(",", ":"))


def cleared(scene) -> None:
    from .. import carried
    if carried.PLAN in scene:
        del scene[carried.PLAN]


def draw(context, box, col, scene, a, b) -> None:
    from .. import carried
    from ..ui import hint, split_props
    s = carried.settings(scene)
    if s is None or not len(s.parts):
        from ...core import places
        hint(box, context, f"First tick a part in {places.where('carried')}")
        return
    col = split_props(box)
    col.prop(b, "carry_part")
    if b.kind == "FILL":
        col.prop(b, "carry_kind")
    col.prop(b, "carry_much", slider=False)
    it = _row(scene, b)
    if b.kind == "FILL":
        col.prop(b, "carry_way")
    if it is not None and it.what == "DRUM" and b.kind == "EMPTY":
        hint(box, context, "It sinks away in the drum. To pour, let the drum's joint turn: a Move joint or Run motor step")
    elif it is not None and it.what == "TANK" and b.kind == "FILL" and b.carry_way == "ABOVE":
        hint(box, context, "A tank is closed: it rises in it")


def add(context, a, b) -> None:
    from .. import carried
    s = carried.settings(context.scene)
    if s is None or not len(s.parts):
        return
    it = s.parts[min(max(s.parts_index, 0), len(s.parts) - 1)]
    b["carry_uid"] = it.uid
    b["carry_kind"] = b.bl_rna.properties["carry_kind"].enum_items[it.kind].value


def _track(scene, b) -> tuple:
    return ("carry", b.carry_uid) if b.carry_uid else ()


def _check(scene, b) -> str:
    return "" if _row(scene, b) is not None else "tick a part in Carries material first"


_HOOKS = dict(label_of=label, bake=bake, draw=draw, add=add, after=after, cleared=cleared, time_line=OnTimeLine(PLAY, _track, check=_check), new_duration=3.0)
KINDS = (Kind("FILL", 23, "Fill", "Material comes into a bed, bucket, hopper, drum or tank: it falls in from above or rises in it",
              "TRIA_DOWN_BAR", add_label="Fill with material", **_HOOKS),
         Kind("EMPTY", 24, "Empty", "What lies in a bed, bucket, hopper, drum or tank goes out of it: through its opening, or it sinks away",
              "TRIA_UP_BAR", add_label="Empty of material", **_HOOKS))
