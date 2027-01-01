"""Changes to a real place. Review owns the cards. The map only holds screen positions and a local comparison."""
import bpy
from bpy.props import StringProperty

from ..core import helper_tools as H, world_edits as WE
from . import make_place as MP, review_proposals as P, world_ai as WA

VIEW = {"handler": None, "spots": {}, "hover": "", "pair": None, "card": ""}


def draw(layout, context, still):
    from . import ai_level, ui
    scene = context.scene
    if not WA.available(scene):
        return
    d = MP.made(scene)["world"]
    box = layout.box().column()
    box.enabled = still
    box.label(text="Improve the place", icon="WORLD_DATA")
    box.operator("fresing.ai_level", text=H.AI_LEVEL_WORDS[ai_level.of_project()], icon="LOCKED")
    box.prop(scene.fresing, "world_hide_model")
    box.prop(scene.fresing, "world_stop_doubt")
    ui.wrap(box, context, WA.LIMITS.words(), inset=16)
    box.operator("fresing.world_file", icon="FILE_FOLDER")
    box.operator("fresing.world_example", icon="LIGHT")
    ui.hint(box, context, "Review > Changes > Proposed shows the cards. Point to a card or a number in the view to find its partner.")
    active = {r["run"] for r in d["layer"]["rows"] if not r.get("off") and r.get("by", "ai") == "ai"}
    for key, info in reversed(list(d["layer"]["runs"].items())):
        if key in active:
            ui.wrap(box, context, info["ask"], inset=16)
            box.operator("fresing.world_back", icon="LOOP_BACK").run = key
    for line in [*d["aside"], *d["waits"].values()]:
        ui.wrap(box, context, line, inset=16)


class _Read:
    bl_options = {"INTERNAL"}

    def execute(self, context):
        try:
            cards, aside = self.read(context.scene)
        except (H.Refused, ValueError, OSError, P.No) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if cards:
            bpy.ops.fresing.review_changes()
            P.open_card(context.scene, cards[0])
        said = f"{len(cards)} in Review > Changes > Proposed"
        if aside:
            said += f", {len(aside)} set aside. {aside[0][1]}"
        self.report({"INFO"}, said)
        return {"FINISHED"}


class FRESING_OT_world_file(_Read, bpy.types.Operator):
    """Opens a .frworld list for this square in Review. Each change waits for you, even without an AI link"""
    bl_idname = "fresing.world_file"
    bl_label = "Open .frworld…"
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"}, description="The list of changes to this place")
    filter_glob: StringProperty(default="*.frworld", options={"HIDDEN"}, description="Show lists for a real place")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def read(self, scene):
        return WA.open_file(scene, self.filepath)


class FRESING_OT_world_example(_Read, bpy.types.Operator):
    """Proposes a different brick colour on one house in Review. The example stays on this PC and waits for Accept or Skip"""
    bl_idname = "fresing.world_example"
    bl_label = "Try one house"

    def read(self, scene):
        return WA.example(scene)


class FRESING_OT_world_back(bpy.types.Operator):
    """Takes back all accepted changes of this request together. Other runs and changes made by hand stay"""
    bl_idname = "fresing.world_back"
    bl_label = "Take back this run"
    bl_options = {"INTERNAL"}
    run: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The request that made these changes")

    def execute(self, context):
        try:
            WA.take_back(context.scene, self.run)
        except (P.No, ValueError, H.Refused) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_world_skip(bpy.types.Operator):
    """Skips every card still waiting in this request. Anything accepted stays"""
    bl_idname = "fresing.world_skip"
    bl_label = "Skip all"
    bl_options = {"INTERNAL"}
    run: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The request whose remaining cards to skip")

    def execute(self, context):
        try:
            for card in P.waiting(self.run):
                P.skip(context.scene, card["id"])
        except P.No as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_world_compare(bpy.types.Operator):
    """Shows the first marked piece before and after the proposal in solid colours. Click again to close. Nothing is applied"""
    bl_idname = "fresing.world_compare"
    bl_label = "Before and after"
    bl_options = {"INTERNAL"}
    card: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The proposed change to compare")

    def execute(self, context):
        card = P.S["cards"].get(self.card)
        if VIEW["card"] == self.card:
            clear()
        elif card and card.get("world") and card["state"] == P.WAITING:
            try:
                pair = WA.compare(context.scene, card)
            except (P.No, ValueError, H.Refused) as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            VIEW.update(card=self.card, pair=pair, textures=[])
        P._redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_world_file, FRESING_OT_world_example, FRESING_OT_world_back,
           FRESING_OT_world_skip, FRESING_OT_world_compare)


def highlight(cid):
    if VIEW["hover"] != cid:
        VIEW["hover"] = cid
        P._redraw()


def hit(context, event):
    if not context.region or context.region.type != "WINDOW" or VIEW.get("region") != context.region.as_pointer():
        return ""
    x, y = event.mouse_region_x, event.mouse_region_y
    return next((cid for (a, b), cid in VIEW["spots"].items() if abs(a-x) < 12 and abs(b-y) < 12), "")


def clear(*_):
    VIEW.update(spots={}, hover="", card="", pair=None, textures=[])


def _draw():
    if not P.S["cards"]:
        if VIEW["spots"] or VIEW["card"]:
            clear()
        return
    import blf
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    from . import maker_terrain, ui_review
    ctx = bpy.context
    region = ctx.region
    if ctx.area != ui_review.view_of(ctx)[1] or not ctx.region_data:
        return
    VIEW.update(spots={}, region=region.as_pointer())
    cards = [c for c in P.waiting() if "world" in c and c["scene"] == ctx.scene.session_uid]
    if not cards:
        clear()
        return
    t = maker_terrain.current(ctx.scene)
    if t is None:
        return
    colours = ui_review._colours()
    scale = ui_review._scale()
    left, right, top = ui_review.free(ctx.area, region)
    blf.enable(0, blf.SHADOW)
    blf.shadow(0, 5, *colours["box"].bg)
    blf.shadow_offset(0, 1, -1)

    def label(x, y, text, over=False):
        blf.size(0, int((17 if over else 14)*scale))
        blf.position(0, x, y, 0)
        blf.color(0, *colours["look" if over else "text"])
        blf.draw(0, text)

    try:
        for c in cards:
            over = c["id"] == (VIEW["hover"] or P.S["open"])
            for name, x, y in c["marks"]:
                pos = Vector((x, y, t.height(x, y) + 1))
                xy = location_3d_to_region_2d(region, ctx.region_data, pos)
                if xy is None or not (0 < xy.x < region.width and 0 < xy.y < region.height):
                    continue
                a, b = round(xy.x), round(xy.y)
                while (a, b) in VIEW["spots"] and VIEW["spots"][a, b] != c["id"]:
                    b += 22
                VIEW["spots"][a, b] = c["id"]
                label(a-8, b-6, "● " + str(c["step"]), over)
                if over:
                    text = c["title"][:60]
                    width = ui_review.text_w(text, int(17*scale))
                    label(max(left+8, min(a, right-width-8)), b+16, text, True)
        if VIEW["pair"] is not None:
            if not any(c["id"] == VIEW["card"] for c in cards):
                clear()
                return
            _pair(left, right, top, label)
    finally:
        blf.disable(0, blf.SHADOW)


def _pair(left, right, top, label):
    import numpy as np
    from gpu_extras.presets import draw_texture_2d
    from types import SimpleNamespace
    from . import ops_real_place
    if not VIEW["textures"]:
        for rgb in VIEW["pair"]:
            rgba = np.pad(rgb, ((0, 0), (0, 0), (0, 1)), constant_values=255)
            VIEW["textures"].append(ops_real_place._texture(SimpleNamespace(pixels=rgba)))
    w = min(256, int(right-left-32)//2, int(top)//2)
    if w > 0:
        for i, texture in enumerate(VIEW["textures"]):
            x = int(left+right)//2 - w - 4 + i*(w+8)
            draw_texture_2d(texture, (x, 32), w, w)
            label(x, 12, ("Before", "After")[i])


def register():
    if not bpy.app.background and VIEW["handler"] is None:
        VIEW["handler"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")


def unregister():
    if VIEW["handler"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(VIEW["handler"], "WINDOW")
        VIEW["handler"] = None
    clear()
