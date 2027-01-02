"""The review of the motions, as it is seen (task 0779): the left panel's **Review** (the Motions list) and the card bar
drawn over the 3D view. What they show comes from ``review_marks`` (worked out in a timer, never here); where the pieces
of the card lie from ``core/review_bar.layout``, so a press (``ops_review``) and the drawing always agree.
"""

from __future__ import annotations

import bpy

from ..core import review_bar as B
from ..core import review_checks as C
from ..core import ui_colours as U
from ..core.words import plural
from . import review_marks as M
from . import review_proposals as P
from . import ui, ui_review_changes, ui_review_film
from .ui_left import LeftPanel

ICONS = {C.FINE: "CHECKMARK", C.LOOK: "INFO", C.PROBLEM: "ERROR"}
KIND_ICONS = {"joint": "CON_PIVOT", "coupling": "LINKED", "cylinder": "MESH_CYLINDER", "mechanism": "CON_ARMATURE",
              "lead": "CON_ACTION", "step": "SEQUENCE"}


# ------------------------------------------------------------------------------------------------ the left panel

class FRESING_UL_review(bpy.types.UIList):
    """The motions of the project from the base outwards. Click one: its parts light up, its card opens over the view"""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        r = M.find(item.key)
        row = layout.row(align=True)
        if r is None:
            row.label(text=item.name)
            return
        split = row.row(align=True)
        if r["depth"]:
            split.separator(factor=min(r["depth"], 5) * 1.2)
        split.label(text=r["name"], icon=KIND_ICONS.get(r["kind"], "DOT"))
        if M.locked(context.scene):
            return
        side = row.row(align=True)
        side.alignment = "RIGHT"
        words = M.state_words(r)
        if words:
            side.label(text=words)
        if r["level"] != C.FINE:
            bad = side.row(align=True)
            bad.alert = r["level"] == C.PROBLEM
            bad.label(text="", icon=ICONS[r["level"]])


class FRESING_PT_review(LeftPanel, bpy.types.Panel):
    bl_label = "Review"
    bl_order = 0
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        s = getattr(context.scene, "fresing", None)
        return s is not None and bool(len(s.joints) or len(s.lead_motions) or len(s.cylinders) or len(s.mechanisms)
                                      or P.S["cards"] or bpy.data.filepath or len(s.animations)
                                      or ui_review_film.notes.scene_key(context.scene))

    def draw_header(self, context):
        self.layout.label(icon="CHECKMARK")

    def draw_header_preset(self, context):
        if M.locked(context.scene) or M.S["rows"] is None or M.S["scene"] != context.scene.name:
            return
        done, n = M.tally()
        wait = sum(c["scene"] == context.scene.session_uid for c in P.waiting())
        ui.header_status(self.layout, f"{wait} proposed" if wait else f"{done} of {n} ✓")

    def draw(self, context):
        layout, scene, wm = self.layout, context.scene, context.window_manager
        if ui_review_film.tab(layout, context) or ui_review_changes.draw(layout, context):
            return
        M.want(scene)
        S = M.S
        lock = M.locked(scene)
        if S["rows"] is None or S["scene"] != scene.name:
            layout.label(text="Reading the motions…")
            return
        if S["refused"]:
            ui.wrap(layout, context, S["refused"], icon="ERROR", alert=True)
            return
        if not lock:
            layout.row(align=True).prop(wm, "fresing_review_filter", expand=True)
        n = len(wm.fresing_review_rows)
        layout.template_list("FRESING_UL_review", "", wm, "fresing_review_rows", wm, "fresing_review_index",
                             rows=8, maxrows=8)
        r = M.current()
        if not lock:
            self._work(layout, context)
        box = layout.box()                      # under the buttons: a longer line never moves them
        if r is not None:
            ui.wrap(box, context, M.line(r), inset=16)
        elif not n:
            ui.wrap(box, context, "Every motion is checked" if M.flt() == "OPEN" else "No check says anything",
                    inset=16)
        else:
            ui.wrap(box, context, S["said"] or "Click a motion: its parts light up and its card opens over the model",
                    inset=16)
        if lock:
            return
        if r is not None and len(r["checks"]) > 0:
            body = ui.fold(layout, "fr_review_says", "What the checks say", closed=True,
                           state=plural(sum(1 for c in r["checks"] if c["level"] != C.FINE), "remark"))
            if body is not None:
                for c in r["checks"]:
                    ui.wrap(body, context, c["says"], icon=ICONS[c["level"]])
        ui.steps(layout, context, HOW, key="fr_how_review", used=M.tally()[0] > 0)

    def _work(self, layout, context) -> None:
        """Check all / its progress: as many rows either way, so the panel stays still."""
        S = M.S
        job = S["job"]
        if job is not None:
            row = layout.row()
            row.scale_y = ui.MEDIUM
            row.progress(factor=job.progress, text=S["words"] or "Checking…")
            layout.operator("fresing.review_check_stop", text="Stop", icon="X")
            ui.hint(layout, context, "Stop works after the motion being checked: up to 7 seconds on a big model")
            return
        row = layout.row()
        row.enabled = not S["card"] or not S["card"]["try"]
        ui.big(row, "fresing.review_check", text=f"Check all {plural(len(S['rows']), 'motion')}",
               icon="VIEWZOOM").only = ""
        layout.operator("fresing.review_next_open", text="Go to the next unchecked", icon="FORWARD")
        if S.get("no_store") and S["choices"]:                  # whose notes are these: asked until it is answered
            box = layout.box()
            ui.wrap(box, context, S["no_store"], icon="ERROR")
            for action, words in S["choices"]:
                box.operator("fresing.review_notes", text=words).action = action
            return
        ui.hint(layout, context, S["no_store"] if S.get("no_store") else
                "Checked marks lie beside the project, in its review folder")


MOST_ROWS = 12                    # cards of one request shown in the list; the card bar walks through the rest


def draw_proposed(layout, context, waiting) -> None:
    """What a helper proposed, a request at a time (task 0780): its cards with Accept and Skip, and Accept all."""
    from . import ui_world_ai as world
    if not waiting:
        return
    wait = sum(map(len, waiting.values()))
    body = ui.fold(layout, "fr_review_proposed", "Proposed", closed=False,
                   state=f"{wait} waiting" if wait else "none waiting")
    if body is None:
        return
    for rid in reversed(waiting):
        run, mine = P.S["runs"][rid], waiting[rid]
        box = body.box()
        ui.wrap(box, context, f"by {P.by(run['helper'])}: “{run['ask']}”", inset=16)
        col = box.column(align=True)
        shown = mine[:MOST_ROWS]
        if len(mine) > MOST_ROWS:
            over = next((c for c in mine if c["id"] == world.VIEW["hover"]), None)
            if over and over not in shown:
                shown[-1] = over
        for c in shown:
            row = col.split(factor=0.74, align=True)       # the two buttons keep their place beside a long title
            go = row.row(align=True)
            go.alignment = "LEFT"
            level = C.worst(c["checks"])
            icon = {P.WAITING: ICONS[level] if level != C.FINE else "RADIOBUT_OFF", P.DONE: "CHECKMARK"}.get(c["state"], "X")
            marked = "world" in c and c["state"] == P.WAITING
            prefix = f'{c["step"]} · ' if marked else ""
            go.operator("fresing.proposal_open", text=prefix + P.plain_axis(c["title"]), icon=icon,
                        emboss=marked and world.VIEW["hover"] == c["id"],
                        depress=c["id"] in (P.S["open"], world.VIEW["hover"])).card = c["id"]
            side = row.row(align=True)
            side.enabled = c["state"] == P.WAITING
            side.operator("fresing.proposal_accept", text="", icon="CHECKMARK").card = c["id"]
            side.operator("fresing.proposal_skip", text="", icon="X").card = c["id"]
            if "film_fix" in c:
                from . import ui_review_ai
                ui_review_ai.compare(col, context, c)
            if marked:
                col.operator("fresing.world_compare", icon="IMAGE_DATA", depress=world.VIEW["card"] == c["id"]).card = c["id"]
                if any(r["p"]["title"].startswith("Waits") for r in c["records"]):
                    ui.wrap(col, context, c["doubt"], inset=16)
        if len(shown) < len(mine):
            ui.hint(box, context, f"{len(mine) - len(shown)} more: open a card and go on with ›")
        row = box.row()
        row.enabled = len(mine) > 1
        row.operator("fresing.proposal_accept_all", text=f"Accept all {len(mine)}" if len(mine) > 1 else "Accept all",
                     icon="CHECKMARK").run = run["id"]
        if mine and "world" in mine[0]:
            row.enabled = True
            row.operator("fresing.world_skip", icon="X").run = run["id"]
    ui.wrap(body, context, P.S["said"] or P.S["folder"] or "Click a card: its parts light up and it opens over the model",
            inset=16)


HOW = ["Click the first motion. The list goes from the base outwards: a wrong first axis shows before what rides on it.",
       "Press Test move on the card: the model goes through the motion and back.",
       "Something wrong? Click a value on the card, type another one, press Enter. Nothing counts until Apply.",
       "Right? Press Checked – next. A mark falls off by itself when the motion changes.",
       "At the end, Check all motions, then Check for clashes in 6 Animation: it looks at the whole film."]


# ------------------------------------------------------------------------------------------------ the card's colours

BG = (0.12, 0.12, 0.13, 0.97)
EDGE = (0.36, 0.36, 0.40, 1.0)
TEXT = (0.93, 0.93, 0.93, 1.0)
GREY = (0.66, 0.66, 0.68, 1.0)
BTN = (0.30, 0.30, 0.33, 1.0)
BTN_HOVER = (0.40, 0.40, 0.45, 1.0)
GREEN, GREEN_LIGHT = (0.45, 0.80, 0.50, 1.0), (0.08, 0.42, 0.16, 1.0)
HANDLE = [None]
DRAWN = {"n": 0, "error": ""}          # how often the card was drawn (tests), the last fault


def _colours() -> dict:
    """Every colour of the card on the theme in use, asked once per draw."""
    from ..core import colours as K
    from . import place_popups, ui_colours
    dark = U.Box(BG, EDGE, TEXT, GREY, BTN, BTN_HOVER)
    main, main_hover = place_popups.main_colours()
    try:
        p = ui_colours.palette()
        b = p.box(dark, BG[3])
        fine = U.pick(p.ground, GREEN, GREEN_LIGHT)
        look, problem = ((*K.floats(p.meaning[n]), 1.0) for n in ("warning amber", "error red"))
    except Exception:  # noqa: BLE001 - no theme: today's values
        b, fine = dark, GREEN
        look, problem = ((*K.floats(K.MEANING[n]), 1.0) for n in ("warning amber", "error red"))
    return {"box": b, "main": main, "main_hover": main_hover, "text": b.text, "grey": b.grey, "fine": fine,
            "look": look, "try": look, "problem": problem}


# ------------------------------------------------------------------------------------------------ where it is

def _scale() -> float:
    try:
        return bpy.context.preferences.system.ui_scale or 1.0
    except AttributeError:
        return 1.0


def text_w(text: str, size: float) -> float:
    import blf
    blf.size(0, size)
    return blf.dimensions(0, text)[0]


def free(area, region) -> tuple:
    """(left, right, top) in region pixels: what the panels, an overlapping header and the view's text leave."""
    from . import place_popups
    left, top = place_popups.top_clear(area, region)
    right = float(region.width)
    for r in area.regions:
        if r.type in ("TOOLS", "UI") and r.width > 1 and r.alignment == "RIGHT" \
                and region.x < r.x < region.x + region.width:
            right = min(right, r.x - region.x)
    return left, right, top


def _picture(region, rv3d):
    """The motion's parts on the screen, everywhere they go: (x0, y0, x1, y1) or None."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    pts = [location_3d_to_region_2d(region, rv3d, p) for p in M.S["points"]]
    pts = [p for p in pts if p is not None]
    if not pts or rv3d is None:
        return None
    return min(p.x for p in pts), min(p.y for p in pts), max(p.x for p in pts), max(p.y for p in pts)


def placed(area, region, rv3d, scene) -> tuple:
    """(the card's layout, x, y) in this view, or (None, 0, 0)."""
    mine = P.model() if not M.S["on"] and not M.locked(scene) else None
    if mine is not None:
        mine["hint"] = B.hint_of(M.S["hover"])
    card = mine or M.model(scene)
    if card is None:
        return None, 0.0, 0.0
    s = _scale()
    left, right, top = free(area, region)
    w = min(B.width_of(right - left, s), max(120.0, right - left - 4))
    lay = B.layout(card, w, s, text_w) if mine is None else B.proposal_layout(card, w, s, text_w)
    x = left + (right - left - w) / 2
    low, high = B.MARGIN * s, top - lay["h"] - B.MARGIN * s
    if high <= low:
        side = "low"
    else:
        side = B.side(_picture(region, rv3d), (x, low, x + w, low + lay["h"]), (x, high, x + w, high + lay["h"]),
                      M.S["side"])
    M.S["side"] = side
    return lay, x, (low if side == "low" else high)


def shows() -> bool:
    """A card is over the view: a motion's, or a helper's proposal."""
    return M.S["on"] or bool(P.S["open"])


def view_of(context=None) -> tuple:
    """(window, area, region) of the view the card is in: the main 3D view."""
    from . import ops_setup
    return ops_setup.main_view(context)


def at(context, area, region, x: float, y: float) -> tuple:
    """(the piece of the card under region pixels x, y or None, x on the card) – None in any other view."""
    if not shows() or area is None or region is None or region.type != "WINDOW" or area.type != "VIEW_3D":
        return None, 0.0
    _win, main, _reg = view_of(context)
    if main is None or main != area:
        return None, 0.0
    lay, cx, cy = placed(area, region, area.spaces.active.region_3d, context.scene)
    if lay is None:
        return None, 0.0
    return B.hit(lay, x - cx, y - cy), x - cx


def point(id: str, along: float = 0.5) -> tuple | None:
    """Window pixels of a piece of the card (tests press there)."""
    _win, area, region = view_of()
    if area is None:
        return None
    lay, cx, cy = placed(area, region, area.spaces.active.region_3d, bpy.context.scene)
    it = next((i for i in lay["items"] if i["id"] == id), None) if lay is not None else None
    if it is None:
        return None
    return int(region.x + cx + it["x"] + it["w"] * along), int(region.y + cy + it["y"] + it["h"] / 2)


# ------------------------------------------------------------------------------------------------ drawing

def handler(on: bool) -> None:
    if on and HANDLE[0] is None and not bpy.app.background:
        HANDLE[0] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
    elif not on and HANDLE[0] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(HANDLE[0], "WINDOW")
        except (ValueError, RuntimeError):
            pass
        HANDLE[0] = None


def _draw() -> None:
    try:
        context = bpy.context
        area, region = context.area, context.region
        _win, main, _reg = view_of(context)
        if not shows() or area is None or main != area:
            return
        lay, x, y = placed(area, region, context.region_data, context.scene)
        if lay is None:
            return
        paint(lay, x, y, M.S["hover"])
        DRAWN["n"] += 1
    except Exception as exc:  # noqa: BLE001 - drawing must never break the view
        if DRAWN["error"] != str(exc):
            DRAWN["error"] = str(exc)
            print("Fresing Render (review card):", exc)


def paint(lay: dict, x0: float, y0: float, hover: str = "") -> None:
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    c = _colours()
    b = c["box"]
    s = _scale()
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    flat.bind()

    def rect(x, y, w, h, col, grow=0.0):
        x, y, w, h = x0 + x - grow, y0 + y - grow, w + 2 * grow, h + 2 * grow
        flat.uniform_float("color", col)
        batch_for_shader(flat, "TRI_FAN", {"pos": [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]}).draw(flat)

    rect(0, 0, lay["w"], lay["h"], b.edge, grow=1.0)
    rect(0, 0, lay["w"], lay["h"], b.bg)
    texts = []
    for it in lay["items"]:
        k = it["kind"]
        x, y, w, h = it["x"], it["y"], it["w"], it["h"]
        over = hover and hover == it["id"] and not it["off"]
        tone = c["grey"] if it["off"] else c[it["tone"]]
        if k == "button":
            if it["main"] and not it["off"]:
                rect(x, y, w, h, c["main_hover"] if over else c["main"])
                tone = TEXT
            elif not it["off"]:
                if it["on"]:
                    rect(x, y, w, h, c["main"], grow=1.5 * s)
                rect(x, y, w, h, b.btn_hover if over else b.btn)
            else:
                rect(x, y, w, h, b.edge)
                rect(x + 1, y + 1, w - 2, h - 2, b.bg)
            texts.append((it, x + (w - text_w(it["text"], it["size"])) / 2, tone))
        elif k == "box":
            rect(x, y, w, h, c["main"] if it["on"] else b.edge)
            rect(x + 1.5 * s, y + 1.5 * s, w - 3 * s, h - 3 * s, b.bg)
            texts.append((it, x + 8 * s, tone))
        elif k == "slider":
            mid = y + h / 2
            rect(x, mid - 2 * s, w, 4 * s, b.btn)
            if not it["off"]:
                rect(x, mid - 2 * s, w * it["at"], 4 * s, c["main"])
                rect(x + w * it["at"] - 4 * s, mid - 8 * s, 8 * s, 16 * s, c["main_hover"] if over else c["main"])
        elif k == "dot":
            r = 4 * s
            rect(x + 1 * s, y + h / 2 - r, 2 * r, 2 * r, c[it["tone"]])
        else:
            texts.append((it, x, tone))
    for it, x, tone in texts:
        blf.size(0, it["size"])
        blf.color(0, *tone)
        blf.position(0, x0 + x, y0 + it["y"] + it["h"] / 2 - it["size"] * 0.36, 0)
        blf.draw(0, it["text"])
    gpu.state.blend_set("NONE")


CLASSES = (FRESING_UL_review, FRESING_PT_review)
