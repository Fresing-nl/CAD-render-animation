"""**Real place…** on the Outdoor tab (task 0863c): a page of its own in the Surroundings maker, opened from step 1.

Top to bottom: **1 Where** (link or coordinates, Paste, the size and one line with what it takes), **2 Get the map** (what goes
where, until the user said yes; then one button, or the reason why not; From files…), **3 Check** (the check picture; the square
is dragged in the view), **4 Make** (the crossings' country, Make, the bar with Cancel, what a new Make would replace),
**5 The machine** (level or with the slope, then a click), **6 The far land** (task 0863d: its two ticks, the button for a place that
stands already), and the folds "What is not there" and "Credits".

The page stays still: every state sits on a row that is always drawn. Long texts wrap.
"""

from __future__ import annotations

from ..core import place_picture, place_store
from . import make_place as MP
from . import ops_real_place as OP
from . import place_far as PL
from . import place_fetch as F
from . import units_fields as UF


def _box_title(col, number, title, state=""):
    from .ui_maker import _box_title as bt
    bt(col, number, title, state)


def is_open(scene) -> bool:
    st = OP.S.get(scene.session_uid)
    return bool(st and st["open"])


def draw_line(col, context) -> None:
    """The one line in step 1 Ground area."""
    made = MP.stands(context.scene)
    col.operator("fresing.place_page", text="Real place…" + (" (made)" if made else ""), icon="WORLD_DATA")


def draw(layout, context) -> None:
    from . import ui, ui_extras, ui_world_ai, world_ai
    scene = context.scene
    mk, st = scene.fresing.maker, OP.state(scene)
    if st.get("improving") and world_ai.available(scene):
        ui_world_ai.draw_page(layout, context, not (F.busy() or MP.busy() or PL.busy()))
        return
    row = layout.row()
    row.enabled = not MP.busy()
    row.operator("fresing.place_page", text="Back to the Outdoor steps", icon="BACK").on = False
    fetching, making = F.busy(), MP.busy() or PL.busy()
    still = not fetching and not making
    sq = why = None
    try:
        sq = OP.square(scene)
    except place_store.PlaceStoreError as ex:
        why = str(ex)
    _where(layout.box().column(), context, ui, mk, st, sq, why, still)
    got = OP.kept(scene) if sq is not None else None
    same = got is not None and got.square == sq
    if st.get("map_view"):
        ui.hint(layout, context, "Draw in the view. Get the map continues here. Close keeps the previous choice.")
        return
    _get(layout.box().column(), context, ui, st, sq, got, same, fetching, making)
    _check(layout.box().column(), context, ui, st, got, same, still)
    _make(layout.box().column(), context, ui, mk, st, got, same, making, fetching)
    _machine(layout.box().column(), context, ui, mk, still)
    _far(layout.box().column(), context, ui, mk, st, sq, got, same, still)
    ui_world_ai.draw(layout, context, still)
    ui_extras.draw(layout, context, still)                 # task 1015a
    _notes(layout, context, ui, st, got)


def _where(col, context, ui, mk, st, sq, why, still) -> None:
    from ..core import geo
    ll = OP.at(context.scene)
    _box_title(col, "1", "Where", geo.in_words(*ll) if ll else "no place yet")
    col.enabled = still
    if F.map_access()[2]:
        ui.hint(col, context, "Map off. Paste a link or type coordinates below.")
    elif st.get("map_view"):
        ui.hint(col, context, "Use the map in the view, or enter a link or coordinates here.")
    else:
        col.operator("fresing.place_map", icon="WORLD_DATA")
    row = col.row(align=True)
    row.prop(mk, "place_text", text="", placeholder="Map link or 53.5373 N 9.918 E")
    row.operator("fresing.place_paste", text="", icon="PASTEDOWN")
    if st["choices"]:
        ui.wrap(col, context, st["message"], icon="QUESTION")
        for i, c in enumerate(st["choices"]):
            col.operator("fresing.place_choose", text=geo.in_words(*c[:2])).index = i
    elif st["message"] and not ll:
        ui.wrap(col, context, st["message"], icon="ERROR")
    else:
        ui.hint(col, context, "Paste a map link or type latitude and longitude, for example 58.15 N 8 E.")
    row = col.row(align=True)
    if mk.place_shape:
        from ..core.place_shape import from_json
        try:
            s = from_json(mk.place_shape)
            kind = "Circle" if s.kind == "CIRCLE" else f"{len(s.points)} corners"
            ui.hint(col, context, f"{kind} · {s.area_m2()/10000:.2f} ha. Open the map to edit. Fetch size below.")
        except ValueError as ex:
            ui.wrap(col, context, str(ex), icon="ERROR")
    else:
        UF.prop(row, mk, "place_width")
        UF.prop(row, mk, "place_depth")
    if sq is None:
        ui.hint(col, context, why if ll else "Then: how large the square round it is.")
        return
    e = place_store.expect(sq, OP.wants(context.scene, sq))
    ui.wrap(col, context, e.words, icon="ERROR" if e.level == "warning" else "NONE")


def _progress(col, words: str, share: float) -> None:
    col.progress(factor=min(max(float(share), 0.0), 1.0), type="BAR", text=words)
    col.operator("fresing.place_cancel", icon="CANCEL")


def _get(col, context, ui, st, sq, got, same, fetching, making) -> None:
    want = OP.wants(context.scene, sq) if sq is not None else ()
    missing = tuple(k for k in got.missing(want) if k not in place_store.FAR) if same else ()     # (the far land has its own button)
    state = "fetching" if fetching else "partly there" if missing else "there" if same else "another square" if got is not None else "not yet"
    _box_title(col, "2", "Get the map", state)
    j = F.job()
    if fetching:
        _progress(col, j.words, j.share)
        return
    if j is not None and j.square is None:  # the shared downloader last ran for the weather
        j = None
    col.enabled = not making
    if sq is None:
        ui.hint(col, context, "First pick the place.")
        return
    q = F.question(sq, want)
    if place_store.has_photo(sq, F.policy()):
        col.prop(context.scene.fresing.maker, "place_air")
    if same and (not missing or q["off"]):
        ui.hint(col, context, ("The map, the measured shore and the land cover of this square are kept beside your project." if got.coast
                                is not None else "The map, heights and land cover of this square are kept beside your project.")
                if got.heights is not None or got.coast is not None
                else "The map of this square is kept beside your project. Heights were not found: the ground is level.")
        row = col.row(align=True)
        sub = row.row(align=True)
        sub.enabled = not q["off"] and not q["ask"]
        sub.operator("fresing.place_get", text="Get it again", icon="FILE_REFRESH").again = True
        row.operator("fresing.place_files", icon="FILE_FOLDER")
        _error(col, context, ui, st, j)
        return
    if q["off"]:
        ui.wrap(col, context, q["off"], icon="INFO")
        if not F._online():
            from . import online
            online.draw(col, context)
        col.operator("fresing.place_files", icon="FILE_FOLDER")
        _error(col, context, ui, st, j)
        return
    if q["ask"]:
        ui.wrap(col, context, "To make this place, allow these separate requests.")
        for r in q["rows"]:
            b = col.box().column(align=True)
            ui.wrap(b, context, r["title"], icon="URL")
            ui.hint(b, context, f"Sends {r['sends']} to {r['to']}. Gets {r['why']}.")
        if place_store.COAST[0] in want:
            ui.hint(col, context, "The two for the Dutch shore are asked only when the map shows the sea in this square.")
        ui.hint(col, context, str(q["never"]))
        ui.primary(col, "fresing.place_get", "Yes, fetch it", "IMPORT").agree = True
    else:
        if missing:
            ui.hint(col, context, "Not there yet: " + ", ".join(r["title"].split(": ")[-1] for r in place_store.table(None, missing)) + ".")
        ui.primary(col, "fresing.place_get", "Get what is missing" if got is not None else "Get the map", "IMPORT")
    col.operator("fresing.place_files", icon="FILE_FOLDER")
    _error(col, context, ui, st, j)


def _error(col, context, ui, st, j) -> None:
    """The last fetch's fault, or a refusal."""
    text = st["error"] or (j.error if j is not None and j.state in ("failed", "cancelled") and j.scene_uid
                           == context.scene.session_uid else "")
    if text:
        ui.wrap(col, context, text, icon="ERROR", alert=True)
        if j is not None and j.state == "failed" and getattr(j, "ask_metres", False):
            col.operator("fresing.place_metres", icon="CHECKMARK")
    elif j is not None and j.state == "done" and j.note:
        ui.hint(col, context, j.note)


def _check(col, context, ui, st, got, same, still) -> None:
    _box_title(col, "3", "Is this the spot?", "")
    if got is None:
        ui.hint(col, context, "The map shows here before anything is made.")
        return
    on = OP.shown(context.scene)
    row = col.row()
    row.enabled = still
    row.operator("fresing.place_picture", text="Drawing the map…" if st["drawing"] else "Back to 3D" if on else "Show the map",
                 icon="WORLD", depress=on)
    pic = st["pic"]
    if pic is None:
        return
    ui.wrap(col, context, pic.words())
    if on:
        row = col.row(align=True)
        for name, colour in place_picture.LEGEND:
            from .ui_maker_outdoor import swatch
            row.label(text="", **swatch(colour))
            row.label(text=name)
        ui.hint(col, context, "The coloured line is your area. Drag to move it. Open the map to edit it."
                if same and context.scene.fresing.maker.place_shape else
                "Drag the square to move it, a corner or a side to size it." if same else
                "The square was moved: press Get what is missing above.")


def _question(col, context, ui, rows):
    ui.wrap(col, context, _and(rows).capitalize() + " would go.", icon="ERROR", alert=True)
    col.operator("fresing.place_show_changes", icon="VIEWZOOM")
    row = col.row(align=True)
    row.operator("fresing.place_make", text="Put it down anyway", icon="CHECKMARK").sure = True
    row.operator("fresing.place_keep", icon="CANCEL")


def _make(col, context, ui, mk, st, got, same, making, fetching) -> None:
    scene = context.scene
    made = MP.made(scene) if MP.stands(scene) else {}
    _box_title(col, "4", "Make", "being made" if making else "made" if made else "")
    if making and MP.busy():
        j = MP.job()
        if j.waiting and j.scene_uid == scene.session_uid:
            _question(col, context, ui, j.waiting)
            return
        _progress(col, f"{j.words} · {j.seconds:.0f} s", j.share)           # (a big square stays long at one step: it lives)
        ui.hint(col, context, "You can go on in the main window meanwhile." if not j.putting else
                "Nearly there: the pieces are put down. Saving now would stop it.")
        return
    col.enabled = not fetching
    col.prop(mk, "place_country")
    col.prop(mk, "place_gardens")
    col.prop(mk, "place_street")
    col.prop(mk, "place_land")
    if same:
        from ..core import place_details
        keys = place_details.available(got)
        grid = col.grid_flow(columns=2, even_columns=True, align=True)
        for key in place_details.PARTS:
            if key in keys:
                grid.prop(mk, "place_detail_"+key)
        if {"green", "mountains", "waters"} & keys:
            col.prop(mk, "place_month", slider=True)
    if same and got.coast is not None:
        row = col.row(align=True)
        row.prop(mk, "place_water", expand=True)
        if mk.place_water == "OWN":
            UF.prop(col, mk, "place_level")
        ui.hint(col, context, OP.tide_words(got.square))
    if st["sure"]:
        _question(col, context, ui, st["sure"])
        return
    row = col.row()
    row.enabled = same
    ui.primary(row, "fresing.place_make", "Make it again" if made else "Make this place", "WORLD")
    j = MP.job()
    if j is not None and j.scene_uid == scene.session_uid and j.state in ("failed", "stopped") and j.error:
        ui.wrap(col, context, j.error, icon="ERROR", alert=True)
    elif made:
        ui.wrap(col, context, made.get("words", ""), icon="CHECKMARK")
        ui.hint(col, context, "Every piece can be changed: Back, then steps 2 to 8.")
    elif not same:
        ui.hint(col, context, "First get the map of this square.")
    elif st.get("pic") is not None:
        ui.hint(col, context, st["pic"].making(OP.square(scene).km2))


def _and(rows) -> str:
    return rows[0] if len(rows) == 1 else ", ".join(rows[:-1]) + " and " + rows[-1]


def _machine(col, context, ui, mk, still) -> None:
    scene = context.scene
    _box_title(col, "5", "The machine", "")
    if not MP.stands(scene):
        ui.hint(col, context, "When the place is made: click where the machine goes.")
        return
    col.enabled = still
    col.row(align=True).prop(mk, "place_stand", expand=True)
    running = OP.FRESING_OT_place_put.RUNNING["op"] is not None
    row = col.row()
    row.enabled = bool(OP.machines(scene))
    row.operator("fresing.place_put", text="Click on the ground · Esc ends" if running else "Click where the machine goes",
                 icon="RESTRICT_SELECT_OFF", depress=running)
    if not row.enabled:
        ui.hint(col, context, "There is no machine in this project yet.")


def _far(col, context, ui, mk, st, sq, got, same, still) -> None:
    """Task 0863d: what lies behind the square."""
    scene = context.scene
    there = PL.stands(scene)
    _box_title(col, "6", "The far land", "being made" if PL.busy() else "made" if there else "")
    if PL.busy():
        j = PL.job()
        _progress(col, j.words, j.share)
        return
    col.enabled = still
    row = col.row(align=True)
    row.prop(mk, "place_far")
    sub = row.row(align=True)
    sub.enabled = mk.place_far
    sub.prop(mk, "place_photo")
    j = PL.job()
    if text := st["far_error"] or (j.error if j is not None and j.state == "failed" and j.scene_uid == scene.session_uid else ""):
        ui.wrap(col, context, text, icon="ERROR", alert=True)
    if not mk.place_far or not MP.stands(scene) or not same:
        ui.hint(col, context, "It is made with the place." if mk.place_far else "The ground ends at the square.")
        return
    made = PL.about(scene)
    photo = bool(made.get("asked", made.get("photo")))
    q = F.question(sq, OP.far_wants(scene, sq))
    if not OP.far_there(scene, sq):
        if q["off"]:
            ui.wrap(col, context, q["off"], icon="INFO")
            return
        if q["ask"]:
            for r in (r for r in q["rows"] if r["key"] != "map"):
                b = col.box().column(align=True)
                ui.wrap(b, context, r["title"], icon="URL")
                ui.hint(b, context, f"Sends {r['sends']} to {r['to']}. Gets {r['why']}.")
            ui.hint(col, context, OP.far_size(scene, sq))
            ui.primary(col, "fresing.place_far", "Yes, fetch it", "IMPORT").agree = True
            return
        ui.hint(col, context, OP.far_size(scene, sq))
        ui.primary(col, "fresing.place_far", "Get the photo" if there else "Get the far land", "IMPORT")
        return
    if there and photo == mk.place_photo:
        col.operator("fresing.place_far", text="Make it again", icon="FILE_REFRESH")
        ui.hint(col, context, "It follows the square's edge by itself.")
        for text in made.get("notes") or ():
            ui.wrap(col, context, text[:1].upper() + text[1:], icon="INFO")
    else:
        ui.primary(col, "fresing.place_far", "Make it with the photo" if there and mk.place_photo else "Make the far land", "WORLD")


def _notes(layout, context, ui, st, got) -> None:
    scene = context.scene
    if MP.stands(scene):
        notes = MP.made(scene).get("notes") or []
        body = ui.fold(layout, "fr_place_notes", "What is not there, and what is a guess", icon="INFO", state=str(len(notes)))
        if body is not None:
            for n in notes or ["Nothing: everything the map has was made."]:
                ui.hint(body, context, n[0].upper() + n[1:] + ("" if n.endswith((".", "!", "?")) else "."))
    if got is not None:
        body = ui.fold(layout, "fr_place_credits", "Credits", icon="TEXT")
        if body is not None:
            ui.hint(body, context, "Whoever shows this place must name its makers. The app writes this in pictures, films and the "
                                   "3D page by itself:")
            for line in OP.credit_lines(scene):
                ui.wrap(body, context, line)
