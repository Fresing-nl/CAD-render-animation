"""The doors' button (task 0622c): **Open the doors** – makes the lead motion "Open the doors" or refreshes it
(``maker_doors_motion.open_doors``). One undo step. The page (0622b / 0622d) draws it by its id,
``fresing.maker_open_doors``. Not in the Client view (it changes the project): no ``fr_client_view``.
"""

from __future__ import annotations

import bpy

from ..core import words
from . import maker_doors, maker_doors_motion, maker_far


class FRESING_OT_maker_open_doors(bpy.types.Operator):
    """Makes one lead motion, "Open the doors", that opens every door of the workshop one after the other – drag its
    slider in the Lead motions menu, or add it to an animation. Press again after adding or changing doors: the same
    lead motion is made up to date. On a site of many buildings: the doors of the picked building, and of those with a
    machine in them"""

    bl_idname = "fresing.maker_open_doors"
    bl_label = "Open the doors"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        sc = context.scene
        if sc is None or not (maker_doors.doors(sc) or maker_far.joined(sc)):
            cls.poll_message_set("The workshop has no doors that open yet")
            return False
        return True

    def execute(self, context):
        maker_far.open_up(context.scene)            # task 0820c: the picked building's doors, drawn until now, are hung
        if not maker_doors.doors(context.scene):
            self.report({"INFO"}, "Pick the building whose doors shall open, then press this again")
            return {"CANCELLED"}
        try:
            lm, made = maker_doors_motion.open_doors(context.scene)
        except ValueError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        n = words.plural(len(lm.rows), "door")
        self.report({"INFO"}, f"Lead motion \"{lm.name}\" {'made' if made else 'made up to date'}: {n}")
        return {"FINISHED"}


CLASSES = (FRESING_OT_maker_open_doors,)
