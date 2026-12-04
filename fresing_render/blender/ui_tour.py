"""The Learning hub's stops panel (task 0059): shown only in a Learning hub project, on the left panel.

Task 0521 (T4): Go and Next (for a tester also OK / Problem / Note…) in one fixed box at the top, then Find stop no.,
the stops in four folds (Look, Motion, Machining, Pictures and videos), and under them what the picked stop shows;
for a tester at the end Copy results and the automatic run.
"""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import tour, ui
from .ui_left import LeftPanel


def _since() -> str:
    try:
        from . import welcome
        return welcome.since_for_marks()
    except Exception:  # noqa: BLE001
        return ""


def stop_mark(st, since: str) -> str:
    """"New" / "Changed" for a stop seen by a user who ran ``since`` before this update (task 0199), else ''."""
    from .. import __version__
    from ..core import start
    return {"new": "New", "changed": "Changed"}.get(start.mark(st.since, st.changed, since, __version__), "")


# task 0281: one chapter open at a time. ``open`` = the chapter the user opened or closed by hand (None: follow the
# picked stop's chapter); ``seen`` = the picked stop's chapter at the last draw, so a pick or Go into another chapter
# opens that one and closes the rest.
CHAPTER = {"open": None, "seen": None}


def open_chapter(current_group: str) -> str:
    """The one chapter shown open ('' = none)."""
    if CHAPTER["seen"] != current_group:
        CHAPTER["seen"] = current_group
        CHAPTER["open"] = None
    return current_group if CHAPTER["open"] is None else CHAPTER["open"]


def _state_icon(state: str) -> str:
    return {tour.OK_STATE: "CHECKMARK", tour.PROBLEM: "ERROR"}.get(state, "LAYER_USED")


class FRESING_PT_tour(LeftPanel, bpy.types.Panel):
    bl_label = "Learning hub stops"
    bl_order = 0

    @classmethod
    def poll(cls, context):
        from . import lock               # task 0497 (0485 row 6): no learning panel in the Client view
        return tour.is_tour(context.scene) and not (lock.ON[0] and lock.scene_locked(context))

    def draw_header(self, context):
        self.layout.label(icon="VIEW_CAMERA")

    def draw_header_preset(self, context):
        from . import ops_tour
        if not ops_tour.test_mode():              # a learner has no marks to count (task 0447)
            return
        folder, version = tour.tour_of_file(context.scene)
        rows = tour.load_results(folder, version)["stops"] if folder else {}
        done = sum(1 for s in tour.STOPS if rows.get(s.id, {}).get("state"))
        bad = sum(1 for s in tour.STOPS if rows.get(s.id, {}).get("state") == tour.PROBLEM)
        ui.header_status(self.layout, f"{bad} problem" if bad else f"{done} of {len(tour.STOPS)}", alert=bool(bad))

    def draw(self, context):
        layout = self.layout
        folder, version = tour.tour_of_file(context.scene)
        if not folder:
            ui.wrap(layout, context, "Save this project first.", icon="INFO")
            return
        data = tour.load_results(folder, version)
        rows = data["stops"]
        current = tour.find(data.get("current", "")) or tour.STOPS[0]
        from . import ops_tour
        testing = ops_tour.test_mode()            # task 0447: the tester's words only for a tester
        if testing:
            ui.wrap(layout, context, f"Learning hub {version}: pick a stop, press Go, look, then OK or Problem.")
        else:
            ui.wrap(layout, context, "Learning hub: pick a stop and press Go to see it on a sample model, then Next "
                                     "for the one after it.")
        since = _since()
        made = tour.made_sets(folder, version)
        if len(made) < len(tour.SETS):            # task 0199: only the new and changed lesson models are made
            ui.wrap(layout, context, f"Only {plural(len(made), 'lesson model project')} of {len(tour.SETS)} are made "
                                     "(the new and changed ones). The other stops need the whole Learning hub.",
                    icon="INFO")
            layout.operator("fresing.tour_make", text="Make the whole Learning hub", icon="FILE_REFRESH").test = testing
        if since:
            from ..core import start
            from .. import __version__
            sets = [ts for ts in tour.SETS.values() if start.mark(ts.added, ts.changed, since, __version__)]
            if sets:
                ui.wrap(layout, context, f"New or changed since {since}: " + ", ".join(ts.title for ts in sets) + ".",
                        icon="ADD")
        st = current
        state = rows.get(st.id, {}).get("state", "")
        note = rows.get(st.id, {}).get("note", "")
        # task 0521 (T4, B8 row 12): Go, OK / Problem / Note… and Next stay in ONE place above the list, whatever the
        # stop's text – the text is under the list
        controls(layout, context, st, state, note, testing)
        find = layout.row(align=True)
        wm = context.window_manager
        if hasattr(wm, ops_tour.FIND):
            find.prop(wm, ops_tour.FIND, text="Find stop no.")
        start_group = current.group
        if not data.get("current"):           # task 0276: nothing picked yet – the chapter of the user's work first
            from . import first_setup
            suggested = first_setup.suggested_chapter()
            if suggested in tour.GROUPS:
                start_group = suggested
                ui.hint(layout, context, f"Suggested for your work: {tour.GROUP_TITLES[suggested]}.")
        for group in tour.GROUPS:
            stops = [s for s in tour.STOPS if s.group == group]
            n_ok = sum(1 for s in stops if rows.get(s.id, {}).get("state"))
            is_open = open_chapter(start_group) == group
            head = layout.row(align=True)
            head.alignment = "LEFT"
            head.operator("fresing.tour_chapter", emboss=False, text=f"{tour.GROUP_TITLES[group]}  ({n_ok}/{len(stops)})",
                          icon="DISCLOSURE_TRI_DOWN" if is_open else "DISCLOSURE_TRI_RIGHT").group = group
            if not is_open:
                continue
            col = layout.column(align=True)
            for s in stops:
                row = col.row(align=True)
                row.alignment = "LEFT"
                m = stop_mark(s, since) if since else ""
                op = row.operator("fresing.tour_pick", text=f"{s.number}. {s.title}" + (f"  – {m}" if m else ""),
                                  icon=_state_icon(rows.get(s.id, {}).get("state", "")), emboss=s is current,
                                  depress=s is current)
                op.stop = s.id
        box = layout.box()
        ui.wrap(box, context, f"{st.number}. {st.title}", icon=_state_icon(state))
        m = stop_mark(st, since) if since else ""
        if m:
            ui.wrap(box, context, f"New in {st.since}" if m == "New" else f"Changed in {st.changed}", inset=12)
        if st.set not in made:
            ui.wrap(box, context, "Its project is not made yet: Make the whole Learning hub (above).", inset=12)
        if st.live:
            ui.wrap(box, context, "Go turns Live preview on: the look shows rendered.", inset=12)
        ui.wrap(box, context, st.see, inset=12)
        if st.where:
            ui.wrap(box, context, f"Where: {st.where}", inset=12)
        if testing and note:
            ui.wrap(box, context, f"Note: {note}", inset=12)

        if not testing:
            return
        done = sum(1 for s in tour.STOPS if rows.get(s.id, {}).get("state"))
        layout.separator()
        ui.wrap(layout, context, f"{plural(done, 'stop')} of {len(tour.STOPS)} marked.")
        ui.big_row(layout, ui.MEDIUM).operator("fresing.tour_copy", icon="COPYDOWN")
        body = ui.fold(layout, "fresing_tour_more", "More", icon="DOWNARROW_HLT")
        if body is not None:
            body.operator("fresing.tour_run", icon="PLAY")
            body.operator("fresing.tour_folder", icon="FILE_FOLDER")
            body.operator("fresing.tour_make", text="Make the Learning hub again…", icon="FILE_REFRESH").test = True


def controls(layout, context, st, state: str, note: str, testing: bool) -> None:
    """Task 0521 (T4): the stop's buttons, always in the same place: Go and Next in one row; for a tester OK, Problem
    and Note… in the row under it. Their rows never move with the stop's text or the list."""
    box = layout.box()
    row = box.row(align=True)
    sub = row.row(align=True)
    sub.scale_y = 1.3
    # only the numbers: a long title squeezed Next out of a narrow left panel; the title is in the box under the list
    sub.operator("fresing.tour_go", text=f"Go: {st.number}", icon="PLAY", depress=True).stop = st.id
    #     (blue, as ui.primary: the panel's one main button)
    nxt = next((s for s in tour.STOPS if s.number == st.number + 1), None)
    nx = row.row(align=True)
    nx.scale_y = 1.3
    nx.enabled = nxt is not None
    op = nx.operator("fresing.tour_go", text=f"Next: {nxt.number if nxt is not None else '–'}", icon="FORWARD")
    op.stop = nxt.id if nxt is not None else st.id
    if not testing:
        return
    row = box.row(align=True)
    op = row.operator("fresing.tour_mark", text="OK", icon="CHECKMARK", depress=state == tour.OK_STATE)
    op.stop, op.state = st.id, tour.OK_STATE
    op = row.operator("fresing.tour_mark", text="Problem", icon="ERROR", depress=state == tour.PROBLEM)
    op.stop, op.state = st.id, tour.PROBLEM
    row.operator("fresing.tour_note", text="Note…" if not note else "Change note…", icon="TEXT").stop = st.id


class FRESING_OT_tour_chapter(bpy.types.Operator):
    """Opens this chapter of the Learning hub stops and closes the other one, or closes it again"""

    bl_idname = "fresing.tour_chapter"
    bl_label = "Open or close a chapter"
    bl_options = {"INTERNAL"}

    group: bpy.props.StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        shown = CHAPTER["open"] if CHAPTER["open"] is not None else CHAPTER["seen"]
        CHAPTER["open"] = "" if shown == self.group else self.group
        from . import panels
        panels.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_PT_tour, FRESING_OT_tour_chapter)
