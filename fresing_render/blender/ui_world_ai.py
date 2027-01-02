"""Changes to a real place. Review owns the cards. The map only holds screen positions and a local comparison."""
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import helper_tools as H, world_edits as WE
from ..core.words import plural
from . import make_place as MP, review_proposals as P, world_ai as WA, world_handoff as hand

VIEW = {"handler": None, "spots": {}, "hover": "", "pair": None, "card": ""}


def draw(layout, context, still):
    if WA.available(context.scene):
        row = layout.row()
        row.enabled = still
        row.operator("fresing.check_street", icon="HOME")
        row.operator("fresing.check_street", text="", icon="IMAGE_DATA").with_picture = True
        row = layout.row()
        row.enabled = still
        row.operator("fresing.world_page", icon="WORLD_DATA")


def draw_page(layout, context, still):
    from . import ai_level, helper_link, ui
    from .ui_maker import _box_title
    scene = context.scene
    world = MP.made(scene)["world"]
    st = hand.page(scene, world)
    layout.operator("fresing.world_page", text="Back to Real place", icon="BACK").back = True
    layout.label(text="Improve with AI", icon="WORLD_DATA")
    col = layout.column()
    col.enabled = still
    box = col.box().column()
    _box_title(box, "1", "What should it be?")
    ui.wrap(box, context, st["wish"], inset=16)
    row = box.row(align=True)
    row.operator("fresing.world_wish", icon="GREASEPENCIL")
    row.operator("fresing.world_wish", text=hand.DEFAULT).reset = True

    box = col.box().column()
    _box_title(box, "2", "What may leave this PC?")
    level = ai_level.of_project()
    box.operator("fresing.ai_level", text=H.AI_LEVEL_WORDS[level], icon="LOCKED")
    box.prop(scene.fresing, "world_hide_model")
    if level == H.NO_AI:
        share = "Nothing leaves. Local examples and lists still work."
    else:
        share = "Wish, preferences, map centre, piece names, positions, dimensions and finishes."
        if level == H.PICTURES:
            share += " Seven small pictures" + (" without your model." if scene.fresing.world_hide_model else " including your model.")
        if helper_link.is_open():
            share += " The link also allows project text such as part names."
        share += " Your AI app may send data to its provider."
    ui.wrap(box, context, share, inset=16)
    status, error = helper_link.state_line()
    if not helper_link.is_open() and not error:
        status = "Link off. Go to Settings > General > AI apps."
    ui.hint(box, context, status)
    link = box.column()
    link.enabled = level != H.NO_AI and helper_link.is_open()
    link.operator("fresing.world_link", icon="COPYDOWN")
    box.prop(scene.fresing, "world_stop_doubt")
    ui.hint(box, context, "Link · " + WA.LIMITS.words())
    send = box.column()
    send.enabled = level != H.NO_AI
    ui.primary(send, "fresing.world_copy", "Copy for your AI…", "FILE_FOLDER")
    ui.hint(box, context, "Give the new folder to your AI. Ask for up to 40 changes. Copy its JSON answer or save it as .frworld.")
    if st["folder"]:
        ui.wrap(box, context, st["folder"], inset=16)

    box = col.box().column()
    _box_title(box, "3", "Proposals")
    row = box.row(align=True)
    row.operator("fresing.world_paste", icon="PASTEDOWN")
    row.operator("fresing.world_file", icon="FILE_FOLDER")
    box.operator("fresing.world_example", icon="LIGHT")
    box.operator("fresing.world_plot", icon="HOME")
    if st["message"]:
        ui.wrap(box, context, st["message"], inset=16)
    groups = {}
    for card in P.waiting():
        if card.get("world") == world["id"]:
            groups.setdefault(card["run"], []).append(card)
    for run, cards in reversed(list(groups.items())):
        _cards(box.box().column(), context, run, cards, st)

    box = col.box().column()
    _box_title(box, "4", "Look again or take back")
    row = box.row()
    row.enabled = level != H.NO_AI
    row.operator("fresing.world_copy", text="Look again…", icon="FILE_REFRESH")
    if st["more"] or st["never"]:
        ui.wrap(box, context, "This visit · " + plural(len(st["more"]), "example") + ", " +
                plural(len(st["never"]), "piece") + " left alone", inset=16)
        box.operator("fresing.world_feedback", text="Clear my preferences").action = "RESET"
    active = {r["run"] for r in world["layer"]["rows"] if not r.get("off") and r.get("by", "ai") == "ai"}
    for key, info in reversed(list(world["layer"]["runs"].items())):
        if key in active:
            ui.wrap(box, context, info["ask"], inset=16)
            box.operator("fresing.world_back", icon="LOOP_BACK").run = key
    for line in [*world["aside"], *world["waits"].values()]:
        ui.wrap(box, context, line, inset=16)


def _cards(box, context, run, cards, st):
    from . import ui
    ui.wrap(box, context, P.S["runs"][run]["ask"], inset=30)
    # One expanded card keeps the actions within reach even for a long street.
    index = next((i for i, c in enumerate(cards) if c["id"] == st.get("selected")), 0)
    card = cards[index]
    cid = card["id"]
    row = box.row(align=True)
    for i, icon in ((index-1, "TRIA_LEFT"), (index+1, "TRIA_RIGHT")):
        if i > index:
            row.label(text=f'{index+1} / {len(cards)} · ' + plural(card["cost"], "change"))
        row.operator("fresing.world_select", text="", icon=icon).card = cards[i % len(cards)]["id"]
    for rec in card["records"]:
        ui.wrap(box, context, rec["p"]["title"], inset=30)
        if rec["before"]:
            ui.hint(box, context, "Before · " + str(rec["before"]))
    ui.wrap(box, context, card["records"][0]["p"]["why"], inset=30)
    if card["doubt"]:
        ui.hint(box, context, card["doubt"])
    box.operator("fresing.world_compare", icon="IMAGE_DATA", depress=VIEW["card"] == cid).card = cid
    if "withdraw" not in card:
        row = box.row(align=True)
        for action, text in (("MORE", "More like this"), ("NEVER", "Never here")):
            op = row.operator("fresing.world_feedback", text=text)
            op.card, op.action = cid, action
    row = box.row(align=True)
    row.operator("fresing.proposal_accept", text="Replace map value" if card["measured"] else "Accept",
                 icon="CHECKMARK").card = cid
    row.operator("fresing.proposal_skip", icon="X").card = cid
    if len(card["streets"]) == 1 and (street := next(iter(card["streets"]))):
        n = sum(c["streets"] == {street} and not c["measured"] for c in cards)
        if n > 1:
            op = box.operator("fresing.world_batch", text=f"Accept this street ({n})")
            op.run, op.street = run, street
    row = box.row(align=True)
    row.operator("fresing.world_batch").run = run
    row.operator("fresing.world_skip", icon="X").run = run
    if any(c["measured"] for c in cards):
        ui.hint(box, context, "Map values wait for your separate yes.")


class FRESING_OT_world_page(bpy.types.Operator):
    """Opens the wish, project permission and cards for this made place. Back returns to the map settings"""
    bl_idname = "fresing.world_page"
    bl_label = "Improve with AI…"
    bl_options = {"INTERNAL"}
    back: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Return to Real place")

    def execute(self, context):
        from . import maker_window, ops_real_place
        if not self.back:
            ops_real_place.hide_picture(context.scene)
        ops_real_place.state(context.scene)["improving"] = not self.back
        clear()
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_world_wish(bpy.types.Operator):
    """Writes what your AI should improve. Leave it empty for Make it look real"""
    bl_idname = "fresing.world_wish"
    bl_label = "Write a wish"
    bl_options = {"INTERNAL"}
    fr_form = "popup"  # one short wish
    wish: StringProperty(name="Wish", maxlen=300, options={"SKIP_SAVE"},
                         description="What to change in the place. Goes into the next request")
    reset: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Use Make it look real")

    def invoke(self, context, event):
        if self.reset:
            return self.execute(context)
        self.wish = hand.page(context.scene, MP.made(context.scene)["world"])["wish"]
        return context.window_manager.invoke_props_dialog(self, width=420)

    def execute(self, context):
        st = hand.page(context.scene, MP.made(context.scene)["world"])
        st["wish"] = hand.DEFAULT if self.reset else WE.text(self.wish) or hand.DEFAULT
        return {"FINISHED"}


class FRESING_OT_world_link(bpy.types.Operator):
    """Copies the wish for you to paste into your linked AI app. Ask there, then judge the cards here"""
    bl_idname = "fresing.world_link"
    bl_label = "Copy wish for linked app"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        from . import helper_link
        try:
            hand.check(context.scene)
            if not helper_link.is_open():
                raise H.Refused("Turn on the link in Settings > General > AI apps.")
            st = hand.page(context.scene, MP.made(context.scene)["world"])
            context.window_manager.clipboard = hand.wish(st) + "\nUse world_summary and the world tools. " \
                "Get two views before changing heights or roofs. Propose changes on cards."
        except H.Refused as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Paste this wish into your connected AI app.")
        return {"FINISHED"}


class FRESING_OT_world_copy(bpy.types.Operator):
    """Creates a new folder for your AI at this project's level. Nothing is sent. Look again includes accepted changes"""
    bl_idname = "fresing.world_copy"
    bl_label = "Copy for your AI…"
    bl_options = {"INTERNAL"}
    directory: StringProperty(subtype="DIR_PATH", options={"SKIP_SAVE"}, description="Where to put the new folder")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        try:
            folder = hand.copy_for_ai(context.scene, bpy.path.abspath(self.directory))
        except (H.Refused, OSError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Give {folder.name} to your AI app.")
        return {"FINISHED"}


class FRESING_OT_world_select(bpy.types.Operator):
    """Shows another waiting card in this request. Nothing is accepted"""
    bl_idname = "fresing.world_select"
    bl_label = "Show card"
    bl_options = {"INTERNAL"}
    card: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which proposal to show")

    def execute(self, context):
        hand.page(context.scene, MP.made(context.scene)["world"])["selected"] = self.card
        clear()
        P._redraw()
        return {"FINISHED"}


class FRESING_OT_world_feedback(bpy.types.Operator):
    """Guides later rounds on this place for this visit. Clear my preferences starts again"""
    bl_idname = "fresing.world_feedback"
    bl_label = "Guide the next round"
    bl_options = {"INTERNAL"}
    card: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which proposal to use")
    action: EnumProperty(items=(("MORE", "More like this", "Include the choice as an example next time"),
                                ("NEVER", "Never here", "Skip this card and protect its pieces during this visit"),
                                ("RESET", "Clear", "Forget examples and protected pieces")), options={"SKIP_SAVE"},
                         description="How to guide this visit's next request")

    @classmethod
    def description(cls, context, properties):
        return {"MORE": "Adds the choice to the next request as an example. The proposal still waits",
                "NEVER": "Skips proposals for these pieces and protects them for this visit",
                "RESET": "Forgets the examples and protected pieces. Skipped cards stay skipped"}[properties.action]

    def execute(self, context):
        try:
            hand.feedback(context.scene, self.card, self.action)
        except P.No as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_world_batch(bpy.types.Operator):
    """Accepts the waiting cards for this place in this request or street. Map values wait for a separate yes"""
    bl_idname = "fresing.world_batch"
    bl_label = "Accept all"
    bl_options = {"INTERNAL"}
    run: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which request to accept")
    street: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Limit acceptance to this street")

    def execute(self, context):
        world = MP.made(context.scene).get("world")
        if not world or not self.run:
            return {"CANCELLED"}
        said = P.accept_all(context.scene, self.run, street=self.street, world=world["id"])
        hand.page(context.scene, MP.made(context.scene)["world"])["message"] = said
        self.report({"INFO"}, said)
        return {"FINISHED"}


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
        elif not cards:
            said = "No new changes. Another round with the same wish may add nothing."
        hand.page(context.scene, MP.made(context.scene)["world"])["message"] = said
        self.report({"INFO"}, said)
        return {"FINISHED"}


class FRESING_OT_world_paste(_Read, bpy.types.Operator):
    """Reads the copied JSON answer as a list of changes. Each valid change waits for you on a card"""
    bl_idname = "fresing.world_paste"
    bl_label = "Paste answer"

    def read(self, scene):
        return hand.paste(scene, bpy.context.window_manager.clipboard)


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


_FIELDS = (*WE.world_plots.FIELDS, "ground", "plants", "height", "gone")
_LABELS = {"setback": "Move house", "parked": "Parked cars", "plants": "Tree kind", "height": "Tree height",
           "gone": "Remove tree", "volume": "Extension or garage", "boundary": "Fence or hedge", "ground": "Area material"}
_OPTIONS = {f: [(v, label.capitalize(), "") for v, label in WE.choices(f)] for f in _FIELDS}


def _pieces(op, context, text):
    book = WE.Book.from_text(MP.made(context.scene)["world"]["book"])
    kinds = WE.FIELDS[op.field].kinds if op.field == "ground" else (
        ("building",) if op.field in WE.world_plots.FIELDS else ("tree",))
    for p in book:
        if p.kind in kinds:
            label = f"{p.words}  ({p.at[0]:g}, {p.at[1]:g}) m"
            if text.lower() in (p.name+" "+label).lower():
                yield p.name, label


class FRESING_OT_world_plot(bpy.types.Operator):
    """Changes one building plot, named tree or area here on this PC. Make keeps your choice above AI proposals"""
    bl_idname = "fresing.world_plot"
    bl_label = "Change by hand…"
    bl_options = {"INTERNAL", "UNDO"}
    fr_form = "popup"  # one local choice for one named piece

    field: EnumProperty(name="Change", items=[(f, _LABELS.get(f, f.capitalize()), "") for f in _FIELDS],
                        description="Choose one part to change. Its other settings stay")
    piece: StringProperty(name="Piece", search=_pieces, maxlen=96, options={"SKIP_SAVE"},
                          description="Search the map names by name or position in metres east and north of the centre")
    value: EnumProperty(name="Use", items=lambda self, context: _OPTIONS[self.field],
                        description="What to put on the chosen piece. Left and right face the house from the street")
    metres: FloatProperty(name="Metres", min=-5, max=5, default=1,
                          description="Distance from the original position. Positive is back from the street, negative is forward")
    height: FloatProperty(name="Height in metres", min=.3, max=40, default=6,
                          description="Height of this tree alone. Nearby trees keep their heights")
    parked: IntProperty(name="Cars", min=0, max=6, default=1,
                        description="Number to park on this plot. Zero clears these spaces")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=410)

    def draw(self, context):
        col = self.layout.column()
        col.prop(self, "field")
        col.prop(self, "piece")
        if self.field != "gone":
            col.prop(self, {"setback": "metres", "height": "height", "parked": "parked"}.get(self.field, "value"))
        col.label(text=plural(max(1, self.parked) if self.field == "parked" else 1, "change") + " · Undo with Ctrl+Z")

    def execute(self, context):
        try:
            value = {"setback": self.metres, "height": self.height, "parked": self.parked, "gone": True}
            WA.by_hand(context.scene, self.piece, self.field, value[self.field] if self.field in value else self.value)
        except (P.No, ValueError, H.Refused) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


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
            world = MP.made(context.scene).get("world")
            if not world or not self.run:
                return {"CANCELLED"}
            for card in P.waiting(self.run):
                if card.get("world") == world["id"]:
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


CLASSES = (FRESING_OT_world_plot, FRESING_OT_world_page, FRESING_OT_world_wish, FRESING_OT_world_copy, FRESING_OT_world_link,
           FRESING_OT_world_paste, FRESING_OT_world_feedback, FRESING_OT_world_select, FRESING_OT_world_batch,
           FRESING_OT_world_file, FRESING_OT_world_example, FRESING_OT_world_back,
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
    from . import maker_terrain, maker_window, ops_real_place, ui_review
    ctx = bpy.context
    region = ctx.region
    state = ops_real_place.S.get(ctx.scene.session_uid, {})
    maker = maker_window.window() if state.get("open") and state.get("improving") else None
    area = maker_window.area_of(maker) if maker else ui_review.view_of(ctx)[1]
    if not ctx.region_data or ctx.area != area:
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
            selected = state.get("improve", {}).get("selected") if maker else ""
            over = c["id"] == (VIEW["hover"] or selected or P.S["open"])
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
