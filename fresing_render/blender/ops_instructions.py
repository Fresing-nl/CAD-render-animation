"""Make > Assembly instructions (PDF)… (task 0534): the form (a function window) and Make = a render-queue job.

The steps are worked out here, in the app (the take-apart may need its helpers), and handed to the queue's job as plain
data (``core.instructions.to_data``); the job renders a picture per step in the background and writes the PDF
(``blender/instructions.run``). The project keeps only the form's choices (``scene.fresing.instructions``).
"""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty

from ..core import instructions as I
from . import form_window, instructions

_ITEMS: dict = {"views": [], "cameras": []}     # Blender needs the dynamic items' strings kept
_SUM: dict = {}                                   # (view key) -> (steps, pieces, words) – the form's line
_MEET: dict = {}                                  # the same key -> the pairs that go through each other, in words


def _view_items(self, context):
    scene = getattr(context, "scene", None)
    vs = instructions.views(scene) if scene is not None and hasattr(scene, "fresing") else []
    items = [(v.name, v.name, "A Realistic take-apart: its order, played backwards, gives the steps", i)
             for i, v in enumerate(vs)]
    if not items:
        items = [("", "No Realistic take-apart", instructions.no_order_words(None), 0)]
    _ITEMS["views"] = items
    return items


def _camera_items(self, context):
    scene = getattr(context, "scene", None)
    items = [("", "The scene's camera", "Every picture looks from the scene's camera's direction", 0)]
    if scene is not None:
        for i, ob in enumerate(sorted((o for o in scene.objects if o.type == "CAMERA"
                                       and not o.get("fr_instructions")), key=lambda o: o.name.casefold())):
            items.append((ob.name, ob.name, "Every picture looks from this camera's direction", i + 1))
    _ITEMS["cameras"] = items
    return items


def summary(scene, view_name: str) -> tuple:
    """(steps, pieces, words) of a view for the form's line – kept per view and structure; (0, 0, why) when it gives no
    steps."""
    from . import freeways, xviews
    view = scene.fresing.exploded_views.get(view_name) if view_name else None
    if view is None or view.kind != "REALISTIC":
        return 0, 0, instructions.no_order_words(view)
    key = _key(scene, view)
    got = _SUM.get(key)
    if got is not None:
        return got
    if not freeways.ready(scene, view) and freeways.big(scene, view):
        return 0, 0, "The steps are worked out when you press Make"
    try:
        steps, rd = instructions.steps_of(scene, view)
        got = (len(steps), len(rd.by), I.summary(steps))
        meets(scene, view, steps)
    except (ValueError, RuntimeError) as exc:
        got = (0, 0, str(exc))
    _SUM.clear()
    _SUM[key] = got
    return got


def _key(scene, view) -> tuple:
    from . import xview_touch, xviews
    return (xviews.model(scene).sig(), xviews._view_key(view), xview_touch.pose_key(scene))


def meets(scene, view, steps) -> str:
    """The pairs that go through each other when the steps are played, each with its step ("" = none; task 1000a)."""
    from . import freeways, xview_touch
    key = _key(scene, view)
    if key in _MEET:
        return _MEET[key]
    piece = freeways._C["meta"].piece_of
    at = {uid: st.number for st in steps for uid in list(st.uids) + list(st.fasteners)}
    done: dict = {}
    for m in xview_touch.of_view(scene, view):         # (the one fitted last is the one that goes through)
        done.setdefault((m.a, m.b), max(at.get(piece.get(u), 1) for u in m.uids))
    said = [f"{a} and {b} (step {k})" for (a, b), k in list(done.items())[:xview_touch.NAMES]]
    more = len(done) - len(said)
    _MEET.clear()
    _MEET[key] = ("Goes through each other: " + ", ".join(said) + (f" and {more} more" if more > 0 else "")) if said else ""
    return _MEET[key]


def time_words(scene, quality: str, per_page: int, pictures: int) -> str:
    from ..core import estimate as E
    from . import estimate
    if not estimate.active() or pictures <= 0:
        return ""
    try:
        secs = estimate.instructions_seconds(scene, quality, pictures, instructions.picture_size(per_page, quality))
    except Exception:  # noqa: BLE001 - a line, never a failure
        secs = None
    return E.words(secs)


class FRESING_OT_instructions(bpy.types.Operator):
    """Makes assembly instructions for the customer: a PDF with the whole assembly and its parts list on page 1, then
    a page per step – what is fitted, the step's new parts just off their place with lines to where they go, item
    numbers – and the pictures as PNG files. The steps are a Realistic take-apart played backwards. It renders in
    7 Render queue"""

    bl_idname = "fresing.instructions"
    fr_client_view = "assembly instructions only read the project, like the parts list (task 0534, owner's pick Q6)"
    fr_form = "window"
    bl_label = "Assembly instructions (PDF)…"
    bl_options = {"REGISTER"}

    view: EnumProperty(name="Exploded view", items=_view_items,
                       description="The Realistic take-apart whose order, played backwards, gives the steps. Change "
                                   "the order in Fresing > Exploded views…")
    camera: EnumProperty(name="Camera", items=_camera_items,
                         description="The direction every picture looks from; each picture is framed on what it shows")
    quality: EnumProperty(name="Quality", default="draft",
                          items=[("draft", "Draft", "Quick pictures, half size"),
                                 ("preview", "Preview", "Better pictures, full size"),
                                 ("final", "Final", "The best pictures; takes longest")],
                          description="How good the pictures are: Draft is quick, Final takes longest")
    paper: EnumProperty(name="Paper", default="A4", items=[("A4", "A4", "A4 landscape"), ("A3", "A3", "A3 landscape")],
                        description="The paper size of the PDF (landscape)")
    per_page: EnumProperty(name="Steps per page", default="1",
                           items=[("1", "1", "One step a page: big pictures"), ("2", "2", "Two steps a page: a "
                                                                                         "shorter PDF")],
                           description="One step a page (big pictures) or two (a shorter PDF)")
    balloons: BoolProperty(name="Item numbers on the pictures", default=True,
                           description="Draws the parts list's item numbers in circles beside the new parts of each "
                                       "step, with a line to the part")

    @classmethod
    def poll(cls, context):
        scene = context.scene
        from . import surroundings_first as SF       # task 0746: made of the machine (not the doors / cranes)
        if scene is None or not hasattr(scene, "fresing") or SF.machine_count(scene) <= 0:
            cls.poll_message_set("Import a model first")
            return False
        return True

    def invoke(self, context, event):
        ins = context.scene.fresing.instructions
        names = [it[0] for it in _view_items(self, context)]
        from . import xviews
        act = xviews.active_view(context.scene)
        pick = ins.view if ins.view in names else (act.name if act is not None and act.name in names else names[0])
        if pick:
            self.view = pick
        if ins.camera and ins.camera in [it[0] for it in _camera_items(self, context)]:
            self.camera = ins.camera
        self.quality, self.paper = ins.quality, ins.paper
        self.per_page = "2" if ins.per_page == 2 else "1"
        self.balloons = ins.balloons
        return form_window.open(self, context, width=460, height=430, title="Assembly instructions (PDF)",
                                confirm="Make")

    def draw(self, context):
        from .ui import gap, hint
        layout = self.layout
        layout.prop(self, "view")
        n, pieces, words = summary(context.scene, self.view)
        if not n:
            hint(layout, context, words)
        layout.prop(self, "camera")
        gap(layout)
        layout.prop(self, "quality")
        row = layout.row()
        row.prop(self, "paper")
        row.prop(self, "per_page")
        layout.prop(self, "balloons")
        gap(layout)
        if n:
            t = time_words(context.scene, self.quality, int(self.per_page), n + 1)
            layout.label(text=words + (f" · {t}" if t else ""), icon="DOCUMENT")
        else:
            layout.label(text=" ")                  # the window stays still
        bad = next(iter(_MEET.values()), "") if n else ""      # task 1000a: named before the PDF is made
        layout.label(text=bad or " ", icon="ERROR" if bad else "BLANK1")

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        view = scene.fresing.exploded_views.get(self.view) if self.view else None
        try:
            steps, rd = instructions.steps_of(scene, view)
        except (ValueError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        bad = meets(scene, view, steps)
        ins = s.instructions
        for k, v in (("view", view.name), ("camera", self.camera), ("quality", self.quality), ("paper", self.paper),
                     ("per_page", int(self.per_page)), ("balloons", bool(self.balloons))):
            if getattr(ins, k) != v:
                setattr(ins, k, v)
        data = {"view": view.name, "camera": self.camera, "quality": self.quality, "paper": self.paper,
                "per_page": int(self.per_page), "balloons": bool(self.balloons), "pictures": len(steps) + 1,
                "steps": I.to_data(steps)}
        from . import queue
        job_id = queue.add_job(scene, "INSTRUCTIONS", quality=self.quality, extra=data).job_id
        for j in s.queue:
            if j.job_id == job_id:
                queue.relabel(j)
        msg = f"Assembly instructions in 7 Render queue: {I.summary(steps)}"
        if queue.is_running(scene):
            msg += ". They start when you press Start queue (another render is running)"
        else:
            try:
                queue.start(context, only={job_id} if queue.delay_pending() else None)
            except (RuntimeError, OSError) as exc:
                for i in reversed(range(len(s.queue))):
                    if s.queue[i].job_id == job_id:
                        s.queue.remove(i)
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
        s.last_message = msg + (f". {bad}" if bad else "")
        self.report({"WARNING"} if bad else {"INFO"}, s.last_message)
        return {"FINISHED"}


CLASSES = (FRESING_OT_instructions,)
