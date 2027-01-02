"""Opt-in scene dressing. Keep the seed and exclusions across rebuilds and reopening."""
import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ..core.life import kinds
from . import compat, life, workspaces

SCENE_PROPS = {
    "life_on": BoolProperty(name="Life", description="Include background animals when you build the film"),
    "life_amount": IntProperty(name="How much", default=35, min=1, max=100,
                               description="Try more or fewer animals. Click Add life again to see the result"),
    "life_seed": IntProperty(name="Start number", default=1, min=0,
                             description="Choose other places and movements. Use the same number to repeat them"),
    "life_omit": StringProperty(name="Left out", description="Kinds you unticked. Add life leaves them out"),
    "life_kinds": StringProperty(name="In the scene", description="Kinds with room in the last build"),
    "life_picture": BoolProperty(name="Life in picture", description="Leave a picture with animals off the lifting plan"),
}


class FRESING_OT_life(bpy.types.Operator):
    """Put animals where there is room. Build checks the film again. Leave fish out of survey work. Viewers may think they were seen there"""
    bl_idname = "fresing.life"
    bl_label = "Add life"
    bl_options = {"UNDO", "INTERNAL"}

    remove: BoolProperty(name="Remove", description="Take the animals out and leave your choices for next time")
    kind: StringProperty(name="Kind", description="Include this kind or leave it out the next time you add life")

    @classmethod
    def description(cls, context, props):
        if props.kind:
            from ..core.life_fish import MarineKind
            if isinstance(kinds().get(props.kind), MarineKind):
                return ("Tick to include this kind at sea. Click Add life to apply. "
                        "Leave life off for surveys. Viewers may take it for a real sighting")
            return "Tick to include this kind where it fits. Click Add life to apply the list"
        if props.remove:
            return "Take animals out of the picture and film. Keep the list for next time"
        return cls.__doc__

    def execute(self, context):
        scene = context.scene
        if compat.blocked(scene) or workspaces.locked(scene):
            return {"CANCELLED"}
        s = scene.fresing
        if self.kind:
            if self.kind not in kinds():
                return {"CANCELLED"}
            s.life_omit = " ".join(sorted(set(s.life_omit.split()) ^ {self.kind}))
        elif self.remove:
            life.remove(scene)
            s.life_on = False
            s.life_kinds = ""
        else:
            count = life.rebuild(scene)
            s.life_on = True
            if not count:
                self.report({"INFO"}, "No clear paths here. Try an outdoor background or tick another kind")
        return {"FINISHED"}


CLASSES = (FRESING_OT_life,)
