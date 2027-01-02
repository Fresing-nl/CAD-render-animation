"""Operators for cables from the ground into the ground (task 0870b; 4 Motion > Cables and paths > From / into the ground).

* **Cable from the ground…** (``fresing.ground_cable``): click the wheel or quadrant the cable comes up over first, then any
  others to the back, Enter, then the top of the guide it goes down through and the guide's foot.
* **Next cable…** (the same with ``next``): one click on the next wheel or quadrant; its other wheels are found beside those of the
  first cable. When they are not, the pick goes on: click them too, then Enter.

The work is in ``paths_ground.add`` / ``add_next``; a refusal leaves nothing behind. Kind and thickness come from the panel."""

from __future__ import annotations

import json
import math
import re

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import units_text as ut
from ..core.words import plural
from . import paths, paths_ground
from .ops_drawn import _Picker, _name, _say


def chosen_lay(scene):
    """The lay the panel shows and Next cable adds to: the chosen cable's, else the last one."""
    lay = paths_ground.lay_of(scene, paths.active(scene))
    n = len(paths_ground.lays(scene))
    return lay if lay is not None or not n else paths_ground.lays(scene)[n - 1]


def said(scene, item) -> str:
    lay = paths_ground.lay_of(scene, item)
    return (f"Cable '{paths.label(item)}', Ø {ut.mm(item.diameter)}: over {plural(len(paths._wheels(item)), 'wheel')} and down "
            f"'{_name(lay.guide)}' ({plural(len(paths_ground.cables_of(scene, lay)), 'cable')} in it)")


class FRESING_OT_ground_cable(_Picker, bpy.types.Operator):
    """Lays a cable that lies on the ground before the machine, runs over it and goes into the ground behind it. Click the wheel
    or quadrant it comes up over first, then any others to the back and press Enter; then click the top of the guide it goes
    down through, and the guide's foot, where it comes out"""

    bl_idname = "fresing.ground_cable"
    bl_label = "Cable from the ground"

    bundle: BoolProperty(name="Several cables", options={"SKIP_SAVE"},
                         description="Click one wheel per cable in order, press Enter, then click the guide's top and foot")

    next: BoolProperty(name="Through the same guide", default=False, options={"SKIP_SAVE"},
                       description="Another cable down the guide that is there already: only its wheel is clicked")

    @classmethod
    def description(cls, context, properties):
        if properties.bundle:
            return ("Click one wheel per cable in order, press Enter, then click the guide's top and foot. "
                    "Type or paste the diameters in mm and kinds in the same order")
        if properties.next:
            return ("Lays another cable through the same guide: click the wheel or quadrant beside the first cable's. Its other "
                    "wheels are found by themselves. Set its kind and thickness above first")
        return " ".join(cls.__doc__.split())

    def invoke(self, context, event):
        self._wheels = 0                        # how many of the clicks are wheels; 0: still clicking them
        if self.next and chosen_lay(context.scene) is None:
            _say(context, self, "Lay the first cable first", "WARNING")
            return {"CANCELLED"}
        return self._begin(context, self._next_prompt(context))

    def _next_prompt(self, context) -> str:
        n = len(getattr(self, "_clicks", []))
        if self._wheels:
            return ("Click the top of the guide: where the cables go in" if n == self._wheels else
                    "Click the foot of the guide: where the cables come out, near the ground")
        if self.bundle:
            return "Click the first wheel of each cable in order, then press Enter" if not n else (
                f"{plural(n, 'wheel')} picked. Click the next cable's wheel or press Enter for the guide")
        if self.next and not n:
            return "Click the wheel or quadrant the next cable comes up over"
        if not n:
            return "Click the wheel or quadrant the cable comes up over first"
        return f"{plural(n, 'wheel')} clicked: click the next one towards the back, or press Enter"

    def _take_back(self) -> None:
        if self._wheels and len(self._clicks) == self._wheels:
            self._wheels = 0                    # (back to the wheels; the last wheel stays)
        else:
            super()._take_back()

    def _click(self, context, ob, index, loc, normal):
        if not self._wheels:
            try:
                paths_ground.wheel_at(context.scene, ob, loc, float(context.scene.fresing.ground_thickness))
            except paths.PathError as exc:
                self._status(context, f"{exc} {self._next_prompt(context)}", alert=True)
                return {"RUNNING_MODAL"}
        elif len(self._clicks) > self._wheels and self._clicks[self._wheels][0] != ob.name:
            top = context.scene.objects.get(self._clicks[self._wheels][0])
            self._status(context, f"Click the foot on '{_name(top)}' too, the part you clicked at its top", alert=True)
            return {"RUNNING_MODAL"}
        self._clicks.append((ob.name, index, loc, normal))
        if self.next and len(self._clicks) == 1:
            return self._next_one(context)
        if self._wheels and len(self._clicks) == self._wheels + 2:
            return self._finish(context)
        self._status(context, f"'{_name(ob)}' taken. " + self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def _next_one(self, context):
        """The next cable from one click; the pick goes on when its other wheels are not found."""
        scene = context.scene
        lay = chosen_lay(scene)
        have = next(iter(paths_ground._usable(scene, lay)), None) if lay is not None else None
        if have is not None and len(paths._wheels(have)) > 1:
            ob = scene.objects.get(self._clicks[0][0])
            _p, missing = paths_ground.twins(scene, have, ob, self._clicks[0][2], float(scene.fresing.ground_thickness))
            if missing:
                self._status(context, f"No wheel found beside '{missing}': click this cable's next wheel towards the back, then "
                             "press Enter")
                return {"RUNNING_MODAL"}
        return self._finish(context)

    def _enter(self, context):
        if self._wheels or not self._clicks:
            self._status(context, "Not yet: " + self._next_prompt(context)[0].lower() + self._next_prompt(context)[1:])
            return {"RUNNING_MODAL"}
        if self.next:
            return self._finish(context)
        self._wheels = len(self._clicks)
        self._status(context, self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def _make(self, context):
        scene = context.scene
        s = scene.fresing
        spots = []
        for name, _poly, loc, _normal in self._clicks:
            ob = scene.objects.get(name)
            if ob is None:
                raise paths.PathError("A part you clicked is gone: start again.")
            spots.append((ob, loc))
        if self.bundle:
            picks = json.dumps([(ob.name, tuple(loc)) for ob, loc in spots])
            bpy.ops.fresing.ground_bundle("INVOKE_DEFAULT", picks=picks)
            return {"CANCELLED"}                         # the whole list has one undo step of its own
        if self.next:
            item, notes = paths_ground.add_next(scene, chosen_lay(scene), spots, float(s.ground_thickness), s.ground_kind)
        else:
            (guide, top), (_g, foot) = spots[-2:]
            item, notes = paths_ground.add(scene, spots[:-2], guide, top, foot, float(s.ground_thickness), s.ground_kind)
        s.cables_index = paths.index_of(scene, item)
        for note in notes:
            self.report({"WARNING"}, note)
        _say(context, self, said(scene, item))
        return {"FINISHED"}


def bundle_sizes(text, count):
    """One diameter in millimetres and kind per clicked wheel, in click order."""
    rows = re.split(r"[;\r\n]+", text.strip())
    if not 1 <= count <= paths_ground.L.MOST:
        raise paths.PathError(f"Pick between 1 and {paths_ground.L.MOST} wheels for one guide.")
    if len(rows) != count:
        raise paths.PathError(f"You picked {plural(count, 'wheel')}. Give one size and kind for each, in order.")
    sizes = []
    for i, row in enumerate(rows, 1):
        m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(?:mm)?\s+([a-z]+)(?:\s+cable)?\s*", row, re.I)
        mm = float(m[1].replace(",", ".")) if m else 0
        if not math.isfinite(mm) or mm < 1 or m[2].lower() not in ("land", "power", "data"):
            raise paths.PathError(f"Cable {i} needs a diameter of at least 1 mm and a kind. Type 100 Power or 60 Data.")
        sizes.append((mm / 1000, "DATA" if m[2].lower() == "data" else "LAND"))
    return sizes


class FRESING_OT_ground_bundle(bpy.types.Operator):
    """Lays the list over the clicked wheels through one guide. Undo removes the whole list together"""
    bl_idname = "fresing.ground_bundle"
    bl_label = "Lay the cables"
    bl_options = {"UNDO", "INTERNAL"}
    fr_form = "popup"                 # one field after the picks in the view: the sizes as one pasted list (task 1044c)

    picks: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The wheels in order and the guide's top and foot")
    sizes: StringProperty(name="Cables", options={"SKIP_SAVE"},
                          description="Diameter in mm and Power or Data for each wheel, separated by semicolons")

    def invoke(self, context, event):
        s = context.scene.fresing
        kind = "Power" if s.ground_kind == "LAND" else "Data"
        self.sizes = "; ".join([f"{s.ground_thickness * 1000:g} {kind}"] * (len(json.loads(self.picks)) - 2))
        return context.window_manager.invoke_props_dialog(self, width=490, confirm_text="Lay the cables")

    def draw(self, context):
        self.layout.label(text="In wheel order, type or paste the diameter in mm and kind")
        self.layout.label(text="For example 100 Power; 120 Power; 60 Data")
        self.layout.prop(self, "sizes", text="")

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        before, active = len(s.cables), s.cables_index
        try:
            picked = json.loads(self.picks)
            sizes = bundle_sizes(self.sizes, len(picked) - 2)
            spots = [(scene.objects.get(name), point) for name, point in picked]
            (guide, top), (base, foot) = spots[-2:]
            if any(ob is None for ob, _ in spots) or base != guide:
                raise paths.PathError("A pick is missing. Pick the wheels, then the top and foot of one guide.")
            for i, (pick, (diameter, kind)) in enumerate(zip(spots, sizes)):
                if not i:
                    item, notes = paths_ground.add(scene, [pick], guide, top, foot, diameter, kind)
                    name = item.ground
                else:
                    item, notes = paths_ground.add_next(scene, paths_ground.get(scene, name), [pick], diameter, kind)
            s.cables_index = before
        except (ValueError, paths.PathError, RuntimeError) as exc:
            while len(s.cables) > before:
                paths.remove(scene, len(s.cables) - 1)
            s.cables_index = active
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        for note in notes:
            self.report({"WARNING"}, note)
        self.report({"INFO"}, f"{plural(len(sizes), 'cable')} through '{name}' in wheel order")
        return {"FINISHED"}


class FRESING_OT_ground_order(bpy.types.Operator):
    """Moves the chosen cable one place in the guide. From then on the order is yours: a new cable joins at the end"""

    bl_idname = "fresing.ground_order"
    bl_label = "Move in the guide"
    bl_options = {"REGISTER", "UNDO"}

    way: EnumProperty(name="Way", default="UP", options={"SKIP_SAVE"}, items=[("UP", "Up", ""), ("DOWN", "Down", "")],
                      description="One place up or down in the list")

    @classmethod
    def poll(cls, context):
        lay = chosen_lay(context.scene) if getattr(context.scene, "fresing", None) else None
        return lay is not None and len(lay.order) > 1

    def execute(self, context):
        lay = chosen_lay(context.scene)
        return {"FINISHED"} if paths_ground.move_in_order(context.scene, lay, lay.order_index, self.way == "UP") else {"CANCELLED"}


CLASSES = (FRESING_OT_ground_cable, FRESING_OT_ground_bundle, FRESING_OT_ground_order)
