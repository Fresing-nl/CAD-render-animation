"""Side panel: 8 Lifting plan (task 0201) – Equipment, Load, Rigging (task 0232), Hook & capacity. Same layout rules as ui.py.

Nothing is worked out while drawing: the readout comes from ``lifting.readout`` (cached on a cheap key), the library
from ``lifting.library`` (read once until Refresh)."""

from __future__ import annotations

import os

import bpy
import numpy as np

from . import units_fields as UF
from ..core import lifting as core
from ..core import lifting_gear as GEAR
from ..core import lifting_zones as Z
from ..core import units_text as ut
from ..core.words import plural
from . import lifting
from .ui import BIG, _Panel, big, fold, gap, header_status, hint, missing, primary, split_props, steps, wrap

STATUS_ICON = {core.OK: "STRIP_COLOR_04", core.AMBER: "STRIP_COLOR_02", core.RED: "STRIP_COLOR_01",
               core.NOT_CHECKED: "STRIP_COLOR_09"}
_PREVIEWS = {"coll": None}


def _t(kg: float) -> str:
    t = core.tonnes(kg)
    return ut.t(t, 2 if t < 100 else 1)


def _m3(cubic_metres: float) -> str:
    """A volume written "… m³" (a load's volume): m³ on the Metric standard, else the user's Volume unit."""
    return ut._like(cubic_metres, "volume", 3, metric="m3")


def cog_line(cog) -> str:
    """The CoG's place, written "x … y … z … m" (Distances, 3 decimals on the Metric standard)."""
    return f"x {ut.number(cog[0], 'distance', 3)}  y {ut.number(cog[1], 'distance', 3)}  z {ut.m(cog[2], 3)}"


def readout_lines(ro, kept: bool = False) -> list:
    """The readout box's two lines: radius + hook height, then the boom (+ jib or knuckle)."""
    if getattr(ro, "tilt", None):                            # task 0858b: an A-frame
        return [f"Hook {ut.m(abs(ro.radius), 2)} {'outside' if ro.radius >= 0 else 'inside'} the hinges · height "
                f"{ut.m(ro.height, 2)}", f"Frame tilted to {ut.deg(ro.boom_angle, 1)} (0° = upright)"]
    line = f"Boom {ut.m(ro.boom, 2)}{' (kept)' if kept else ''} at {ut.deg(ro.boom_angle, 1)}"
    if ro.jib:
        line += f" · jib {ut.dist(ro.jib)} at {ut.deg(ro.second_angle, 1)} to the boom"
    elif ro.second_angle is not None:
        line += f" · knuckle {ut.deg(ro.second_angle, 1)}"
    return [f"Radius {ut.m(ro.radius, 2)} · hook height {ut.m(ro.height, 2)}", line]


def picture_key(path: str) -> str:
    """The cache key of a picture: its path with its change time and size (task 0349: keyed on the path alone, a
    crane made again with Replace showed its old picture until Blender was restarted)."""
    try:
        st = os.stat(path)
    except OSError:
        return ""
    return f"{path}|{st.st_mtime_ns}|{st.st_size}"


def _icon_of(path: str) -> int:
    """The item's picture as an icon (loaded once per version of the file)."""
    if not path or not os.path.isfile(path):
        return 0
    if _PREVIEWS["coll"] is None:
        import bpy.utils.previews
        _PREVIEWS["coll"] = bpy.utils.previews.new()
    coll = _PREVIEWS["coll"]
    key = picture_key(path)
    if key not in coll:
        try:
            coll.load(key, path, "IMAGE", force_reload=True)
        except Exception:  # noqa: BLE001
            return 0
    return coll[key].icon_id


def gear_label(g) -> str:
    """The gear's button text; a sling's WLL is per leg (0483 B7 row 8: on a tag it reads as the set's)."""
    text = GEAR.label(g)
    if g.kind == "sling" and g.wll and text.endswith(" t"):
        head, _sp, t = text.rpartition(" ")
        head, _sp2, num = head.rpartition(" ")
        return f"{head}, {num} t per leg"
    return text


def _ok(context) -> bool:
    return lifting.understood()


def sample_words(names=None) -> str:
    """The SAMPLE line; ``names``: the cranes it is about (0483 B7 row 7: it stayed with the user's own crane)."""
    if not names:
        return core.SAMPLE_MARK
    lead = "The " + " and the ".join(names) + (" in this plan is a SAMPLE" if len(names) == 1 else
                                                " in this plan are SAMPLES")
    rest = core.SAMPLE_MARK.split("–", 1)[1].strip() if "–" in core.SAMPLE_MARK else core.SAMPLE_MARK
    return f"{lead} – {rest}"


def _sample_line(layout, context, names=None):
    wrap(layout, context, sample_words(names), icon="ERROR", alert=True)


SAID_LINES = 3


def said(layout, context, where: str, lines: int = SAID_LINES) -> None:
    """Task 0490 (0483 B7 rows 2–3): the message of the button just above, on ``lines`` rows that are always drawn –
    the panel stays still when a message comes or goes. A longer message ends with "…" (the status bar has it whole)."""
    import textwrap

    from .ui import _chars_per_line
    scene = context.scene
    text = lifting.said(scene, where)
    warn = bool(text) and lifting.said_warns(scene)
    n = _chars_per_line(context, 22)
    ws = textwrap.wrap(text, n) if text else []
    if len(ws) > lines:
        ws = ws[:lines]
        ws[-1] = ws[-1][:max(1, n - 1)].rstrip() + "…"
    col = layout.column(align=True)
    col.alert = warn
    col.active = warn                              # a plain message grey, a refusal red
    for i in range(lines):
        icon = ("ERROR" if warn else "INFO") if i == 0 and ws else "BLANK1"
        col.label(text=ws[i] if i < len(ws) else "", icon=icon)


class FRESING_PT_lifting(_Panel, bpy.types.Panel):
    bl_label = "8  Lifting plan"
    bl_order = 7
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="CON_ARMATURE")

    def draw_header_preset(self, context):
        L = context.scene.fresing.lifting
        if L.cranes or L.loads:
            header_status(self.layout, f"{plural(len(L.cranes), 'crane')} · {plural(len(L.loads), 'load')}", limit=20)

    def draw(self, context):
        layout = self.layout
        L = context.scene.fresing.lifting
        if not _ok(context):
            wrap(layout, context, core.PLANNING_AID, icon="INFO")
            gap(layout)
            primary(layout, "fresing.lifting_understand", "Start the Lifting plan…", "CHECKBOX_HLT")
            return
        wrap(layout, context, core.PLANNING_AID, icon="INFO")
        samples = [c.name for c in L.cranes if c.builtin or _is_sample(c)]
        if samples:
            _sample_line(layout, context, samples)
        gap(layout)
        steps(layout, context, ["Equipment: pick a crane, Place… and click where it stands; pick its pose and set-up",
                                "Load: select the parts to lift (or a box), check the mass and the CoG marker",
                                "Hook & capacity: Above the load – the hook goes over the load, high enough for the "
                                "slings; Hook to here moves it anywhere and shows the crane use at that radius",
                                "Rigging: the lift points, the sling set and shackles; Hang on the hook – the load hangs "
                                "under the hook with each leg's force"],
              key="fr_how_lifting", used=bool(L.cranes))
        gap(layout)
        if L.cranes:
            primary(layout, "fresing.lifting_hook_here", "Hook to here", "TRACKER").where = "main"
        else:
            primary(layout, "fresing.lifting_place", "Place a crane…", "IMPORT")
        if context.scene.fresing.model_count:
            layout.operator("fresing.crane_from_hook", icon="EYEDROPPER")
            layout.operator("fresing.crane_fold", icon="CON_ROTLIKE")
            layout.operator("fresing.crane_carry", icon="EMPTY_ARROWS")
        said(layout, context, "main", lines=2)


def _is_sample(crane) -> bool:
    try:
        return lifting.item_at(crane.item_path).sample
    except Exception:  # noqa: BLE001
        return False


class FRESING_PT_lifting_equipment(_Panel, bpy.types.Panel):
    bl_label = "Equipment"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="OUTLINER_OB_ARMATURE")

    def draw_header_preset(self, context):
        c = lifting.active_crane(context.scene)
        header_status(self.layout, c.name if c else "none placed")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        L = scene.fresing.lifting
        if L.cranes:
            col = layout.column(align=True)
            for i, c in enumerate(L.cranes):
                row = col.row(align=True)
                op = row.operator("fresing.lifting_select", text=c.name + ("  (SAMPLE)" if c.builtin else ""),
                                  icon="OUTLINER_OB_ARMATURE", depress=i == L.crane_index)
                op.index = i
            c = lifting.active_crane(scene)
            if c is not None:
                _draw_crane(layout, context, scene, c)
            elif lifting.picked_crane(scene) is not None:          # its model was deleted (0209 row 4)
                wrap(layout, context, f"The model of {lifting.picked_crane(scene).name} is gone: Remove takes its "
                     "joints, poses and cables out too.", icon="ERROR", alert=True)
                layout.operator("fresing.lifting_remove", text="Remove", icon="TRASH")
            gap(layout, line=True)
        body = fold(layout, "fr_lifting_library", "Add a crane from the library", icon="ADD", closed=bool(L.cranes))
        if body is not None:
            _draw_library(body, context, L)
        from . import ui_lifting_make
        ui_lifting_make.draw_in_equipment(layout, context)     # task 0204: Make a crane…
        from . import lifting_foundation
        lifting_foundation.panel(layout, context)
        _draw_own_gear(layout, context, L)                     # task 0606: Make lifting gear…, kept gear, Edit…


def _draw_own_gear(layout, context, L):
    """Task 0606: Make lifting gear… and the gear kept in this project (Use once), each with Edit… and Remove."""
    layout.operator("fresing.own_gear_open", icon="ADD")
    if not len(L.own_gear):
        return
    layout.label(text="Own lifting gear in this project")
    col = layout.column(align=True)
    for g in L.own_gear:
        row = col.row(align=True)
        row.label(text=g.name, icon="OUTLINER_OB_ARMATURE")
        row.operator("fresing.own_gear_edit", text="Edit…").name = g.name
        row.operator("fresing.own_gear_remove", text="", icon="X").name = g.name
        from . import lifting_rig as RG
        newer = RG.newer_words(g)                              # task 0607: never by itself – one button
        if newer:
            r2 = col.row(align=True)
            r2.label(text=newer.split(" – ")[0], icon="INFO")
            r2.operator("fresing.own_gear_use_newer", text="Use the new one").name = g.name


def _draw_crane(layout, context, scene, c):
    changed = lifting.file_changed(c)
    if changed:
        wrap(layout, context, changed, icon="ERROR", alert=True)
    gap(layout)
    poses = lifting.pose_names(c)
    if poses:
        layout.label(text="Pose")
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for p in poses:
            grid.operator("fresing.lifting_pose", text=p, depress=p == c.pose).pose = p
    vals = lifting.LR.setup_values(lifting.charts_of(c))
    if vals:
        gap(layout)
        layout.label(text="Set-up the chart is picked for")
        if "counterweight" in vals:
            col = split_props(layout)
            col.prop(c, "counterweight", text="Counterweight (t)")
            row = layout.row(align=True)
            for v in vals["counterweight"]:
                t = core.tonnes(v)
                op = row.operator("fresing.lifting_setup_value", text=ut.t(t),
                                  depress=abs(t - c.counterweight) < 1e-6)
                op.key, op.value = "counterweight", t
        if "outriggers" in vals:
            layout.prop(c, "spread_from_pose", text="Outrigger spread from the pose")
            if not c.spread_from_pose:
                col = split_props(layout)
                col.prop(c, "outriggers", text="Spread (m)")
            row = layout.row(align=True)
            for v in vals["outriggers"]:
                op = row.operator("fresing.lifting_setup_value", text=ut.dist(v),
                                  depress=not c.spread_from_pose and abs(v - c.outriggers) < 1e-6)
                op.key, op.value = "outriggers", v
            if c.spread_from_pose:
                sp = lifting.setup(scene, c).get("outriggers")
                if sp is not None:
                    hint(layout, context, f"The pose gives {ut.m(sp, 2)}.")
    from . import ui_lifting_deck                    # task 0858b: what it stands on, waves, no-go areas, the winch
    ui_lifting_deck.draw(layout, context, scene, c)
    gap(layout)
    from . import lifting_rope
    from . import lifting_hook_choice as HC
    old = lifting.old_rope(c)
    if HC.fixed_block(c) is not None and not old:                  # task 0833e: a loader crane's two hooks
        layout.label(text=HC.words(c), icon="PINNED")
        layout.row(align=True).prop(c, "hook_choice", expand=True)
    if lifting_rope.is_reeved(c):
        n = lifting_rope.ropes_of(lifting.item_at(lifting.path_of(c)).data) if not old else 1
        layout.label(text=f"Hoist rope: {plural(c.falls, 'fall')}{' on two ropes' if n > 1 else ''}, reeved",
                     icon="CON_FOLLOWPATH")
        if old:
            wrap(layout, context, old + ".", icon="INFO")
    else:
        hint(layout, context, "The hoist rope is one piece: Reeve the rope runs it in its falls.")
        layout.operator("fresing.lifting_reeve", text="Reeve the rope", icon="CON_FOLLOWPATH")
    gap(layout)
    _draw_swing(layout, context, scene, c)
    gap(layout)
    from . import vehicle_presets                    # task 0847b
    if vehicle_presets.road_layout(c) is not None:
        col = layout.column(align=True)
        col.operator("fresing.crane_road", icon="AUTO")
        col.operator("fresing.crane_arrive", icon="ANIM")          # task 0847f
        gap(layout)
    from . import ops_condition                      # tasks 0807b, 0921a: how worn it is
    if not c.in_ship:                                 # (a crane of the ship's own model wears with her: 3 Looks)
        ops_condition.draw_crane(layout, c)
    gap(layout)
    row = layout.row(align=True)
    sub = row.row(align=True)
    sub.active = not c.in_ship
    sub.operator("fresing.lifting_move", text="Move…", icon="ORIENTATION_GLOBAL")
    row.operator("fresing.lifting_remove", text="Remove", icon="TRASH")
    said(layout, context, "equip", lines=2)


# task 0803b: what stands under the row Load swings
HANGS = "The film shows the load hanging straight. Calm or Lively lets it swing when the crane starts, stops or slews."
PINNED = "In the film this load hangs straight, whatever is picked here: it hangs on the fixed hook, without a rope."
TOGETHER = "In the film this load hangs straight, whatever is picked here: more than one crane holds it."


def _draw_swing(layout, context, scene, c):
    """Load swings: None, Calm, Lively. The words under it take the same number of lines for every choice, so that the rows
    below stay where they are."""
    import textwrap

    from . import swing
    from ..core import lifting_sheet
    from .ui import _chars_per_line
    j = swing.crane_hoist(scene, c)
    shared = swing.shared(scene, c)
    layout.label(text="Load swings")
    row = layout.row(align=True)
    pinned = swing.fixed(c)
    row.active = j is not None and not shared and not pinned
    row.prop(c, "load_swing", expand=True)
    n = _chars_per_line(context, 0)
    texts = [textwrap.wrap(x, n) for x in (HANGS, TOGETHER, PINNED, lifting_sheet.SWINGS)]
    now = texts[1 if shared else 2 if pinned else 3 if swing.swings(scene, c) else 0]
    col = layout.column(align=True)
    col.active = False
    for i in range(max(len(x) for x in texts)):
        col.label(text=now[i] if i < len(now) else "")


def _draw_library(layout, context, L):
    items = lifting.library()
    picked = None
    for title, group in lifting.by_kind(items):
        layout.label(text=title)
        col = layout.column(align=True)
        for it in group:
            path = it.path or it.folder
            row = col.row(align=True)
            row.alert = not it.ok
            text = it.name + ("" if it.ok else "  – " + it.problems[0])
            row.operator("fresing.lifting_pick", text=text, depress=path == L.pick,
                         icon="OUTLINER_OB_ARMATURE" if it.ok else "ERROR").path = path
            if path == L.pick:
                picked = it
    row = layout.row(align=True)
    row.operator("fresing.lifting_library", text="Refresh", icon="FILE_REFRESH")
    row.operator_menu_enum("fresing.crane_setup", "kind", text="Set up a crane…", icon="PREFERENCES")  # task 0203
    if not lifting.user_folder():
        hint(layout, context, "Your own equipment: switch on or add a Lifting equipment folder in Fresing Settings > "
                              "Locations.")
    if picked is not None:
        gap(layout)
        icon = _icon_of(picked.picture or "")
        if icon:
            layout.template_icon(icon_value=icon, scale=6.0)
        if picked.sample:
            wrap(layout, context, core.SAMPLE_PAGE_MARK, icon="ERROR", alert=True)
        if picked.kind == "a_frame":
            from ..core.lifting_library import FRAME_CHART
            hint(layout, context, FRAME_CHART)
        elif not picked.builtin:                      # task 0533 (user tests L1): the chart of your own crane
            col = layout.column(align=True)
            col.operator("fresing.lifting_chart_template", text="Save an empty chart (CSV for Excel)…",
                         icon="EXPORT").item = picked.path or ""
            col.operator("fresing.lifting_chart_csv", text="Enter your chart…", icon="SPREADSHEET").item = \
                picked.path or ""
        from . import own_gear
        if not picked.builtin and own_gear.is_own(picked.data):     # task 0606: made with Make lifting gear
            layout.operator("fresing.own_gear_edit", text=f"Edit {picked.name}…", icon="GREASEPENCIL").path = \
                picked.path or ""
        big(layout, "fresing.lifting_place", f"Place {picked.name}…", icon="IMPORT")
        hint(layout, context, "Click where it stands (ground, deck or any surface); the mouse wheel turns it; Esc "
                              "cancels.")


class FRESING_PT_lifting_load(_Panel, bpy.types.Panel):
    bl_label = "Load"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="PACKAGE")

    def draw_header_preset(self, context):
        ld = lifting.active_load(context.scene)
        if ld is not None:
            header_status(self.layout, _t(lifting.load_mass(context.scene, ld)[0]))
        else:
            header_status(self.layout, "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        L = scene.fresing.lifting
        row = layout.row(align=True)
        row.scale_y = 1.3
        row.operator("fresing.lifting_load_selected", text="Use selected parts", icon="RESTRICT_SELECT_OFF")
        row.operator("fresing.lifting_box", text="Box…", icon="MESH_CUBE")
        if not L.loads:
            hint(layout, context, "Select the parts to lift in the 3D view or the Structure list, then Use selected "
                                  "parts. Or add a box of a size and mass you type.")
            return
        if len(L.loads) > 1:
            col = layout.column(align=True)
            for i, ld in enumerate(L.loads):
                col.operator("fresing.lifting_load_select", text=ld.name, icon="PACKAGE",
                             depress=i == L.load_index).index = i
        ld = lifting.active_load(scene)
        if ld is None:
            return
        gap(layout)
        n = len(lifting.load_parts(ld))
        layout.label(text=f"{ld.name}: " + ("a box" if ld.kind == "BOX" else plural(n, "part")), icon="PACKAGE")
        if ld.kind == "PARTS" and n == 0:             # task 0337 (0328 row 24): never used, never a green readout
            wrap(layout, context, lifting.NO_PARTS.format(name=ld.name), icon="ERROR", alert=True)
        col = split_props(layout)
        if ld.kind == "PARTS":
            col.prop(ld, "mass_mode", text="Mass")
        if ld.kind == "BOX" or ld.mass_mode == "ENTERED":
            UF.prop(col, ld, "mass_t", text="Mass")
            col.prop(ld, "source", text="Source")
        else:
            col.label(text=f"{_t(ld.volume_mass)}  (estimate)")
        if ld.kind == "PARTS":
            body = fold(layout, "fr_lifting_volume", f"Volume {_m3(ld.volume)} x density = {_t(ld.volume_mass)}",
                        icon="MOD_PHYSICS", closed=True)
            if body is not None:
                c2 = split_props(body)
                for d in ld.densities:
                    c2.prop(d, "density", text=d.name)
                if ld.open_parts:
                    wrap(body, context, f"Not closed solids, their box was used: {ld.open_parts}", icon="ERROR")
        col = split_props(layout)
        col.prop(ld, "contingency", text="Contingency")
        _draw_gross(layout, context, scene, ld)
        gap(layout)
        cog = lifting.cog_world(ld)
        by_hand = lifting.cog_by_hand(ld)
        if cog is not None:
            col = layout.column(align=True)
            from . import lifting_rig as RG
            cog = (RG.to_still(ld) @ np.append(cog, 1.0))[:3]           # task 0803b: of the load as it hangs still
            col.label(text="CoG " + ("set by hand" if by_hand else "computed"), icon="PIVOT_MEDIAN")
            col.label(text=cog_line(cog), icon="BLANK1")
        row = layout.row(align=True)
        row.operator("fresing.lifting_cog_move", text="Move", icon="ORIENTATION_GLOBAL")
        row.operator("fresing.lifting_cog_back", text="Back to computed", icon="LOOP_BACK")
        gap(layout)
        row = layout.row(align=True)
        row.operator("fresing.lifting_load_refresh", text="Work out again", icon="FILE_REFRESH")
        row.operator("fresing.lifting_load_remove", text="Remove", icon="TRASH")
        under = resting_parts(ld)                      # task 0691 (0664 row 9): at the bottom – the panel stays still
        if under:
            gap(layout)
            wrap(layout, context, f"{plural(len(under), 'part')} the load rests on {'are' if len(under) != 1 else 'is'} "
                                  f"counted ({rest_names(under)}): leave {'them' if len(under) != 1 else 'it'} out?",
                 icon="INFO")
            op = layout.operator("fresing.lifting_load_leave_out", text="Leave them out" if len(under) != 1 else
                                 "Leave it out", icon="REMOVE")
            op.names = "\n".join(o.name for o in under)


_RESTING: dict = {}                     # load name -> (key, [object names]) – worked out once per load state


def resting_parts(ld) -> list:
    """Task 0691 (0664 row 9): the parts of a load of parts that it only rests on (saddles under a pipe, in the same CAD
    assembly) – ``core/lifting_load.resting_on`` on the parts' boxes in the world; kept until the load changes."""
    if ld.kind != "PARTS":
        return []
    import numpy as np
    from ..core import lifting_load as LL
    from . import logic
    parts = lifting.load_parts(ld)
    key = (len(parts), round(float(ld.volume), 9), round(float(ld.volume_mass), 6), ld.rig_state,
           tuple(o.name for o in parts))
    hit = _RESTING.get(ld.name)
    if hit is None or hit[0] != key:
        items = []
        for ob in parts:
            M = np.array(logic.world(ob))
            c = np.array([list(v) for v in ob.bound_box], float)
            w = (M @ np.c_[c, np.ones(len(c))].T).T[:, :3]
            items.append((ob.name, w.min(axis=0), w.max(axis=0)))
        try:
            hit = (key, LL.resting_on(items) if ld.rig_state == "NONE" else [])
        except Exception:  # noqa: BLE001 – no line rather than a broken panel
            hit = (key, [])
        _RESTING[ld.name] = hit
    return [o for o in (bpy.data.objects.get(n) for n in hit[1]) if o is not None]


def rest_names(objs) -> str:
    """"SADDLE ×2": the parts' own names, counted."""
    from ..core import lifting_load as LL
    from . import build
    return LL.counted(str(o.get(build.PROP_NAME, o.name)) for o in objs)


def _draw_gross(layout, context, scene, ld):
    m, src = lifting.load_mass(scene, ld)
    c = lifting.active_crane(scene)
    hb = lifting.hook_block_kg(c) if c is not None else 0.0
    ro = lifting.readout(scene, c, ld) if c is not None else None
    includes = bool(getattr(getattr(ro, "chart", None), "includes_hook_block", False))
    g = lifting.LD.gross(m, ld.contingency, hb, includes)
    box = layout.box()
    col = box.column(align=True)
    col.label(text=f"Load {_t(m)} x {ld.contingency:.2f} = {_t(g.factored)}")
    estimate = (ld.kind == "PARTS" and ld.mass_mode != "ENTERED") or ld.source == "ESTIMATE"
    if estimate and float(ld.contingency) <= 1.0 + 1e-6:     # task 0490 (0483 B7 row 20): on a row always there
        row = col.row()
        row.alert = True
        row.label(text="   An estimate: a contingency of 1.1–1.3 is usual")
    else:
        col.label(text=f"   ({src})")
    from . import lifting_rig
    rg = lifting_rig.rigging_mass(ld)
    col.label(text=f"Rigging {_t(rg)}" + ("" if ld.points or lifting_rig.has_wraps(ld) else " (no rigging yet)"))
    if c is not None:
        col.label(text=f"Hook block {_t(g.hook_block)}" + (" (in the chart)" if includes else ""))
    if isinstance(ro, str):
        col.label(text=ro, icon="INFO")
    elif ro is not None and ro.gross is None:
        col.label(text=ro.words, icon="INFO")
    else:
        if c is not None:
            mass = lifting.load_at(scene, c, ld)
            if mass.suspended.gear:
                col.label(text=f"Cable {_t(mass.suspended.cable)} and gear {_t(mass.suspended.gear)} (estimate)")
            if m and not mass.load_kg:
                col.label(text="The load is standing.")
        total = ro.gross if ro is not None else g.total + rg
        col.label(text=f"Gross load {_t(total)}", icon="FORCE_FORCE")


class FRESING_PT_lifting_rigging(_Panel, bpy.types.Panel):
    bl_label = "Rigging"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="LINKED")

    def draw_header_preset(self, context):
        ld = lifting.active_load(context.scene)
        if ld is None:
            header_status(self.layout, "no load")
        elif ld.rig_state == "HUNG":
            header_status(self.layout, "on the hook")
        elif ld.rig_state == "DOWN":
            header_status(self.layout, "set down")
        else:
            from . import lifting_rig as RG
            n = len(RG.wrap_ends(ld))                   # task 0604e: slings round a part instead of lift points
            header_status(self.layout, plural(n, "sling") if n and not ld.points else    # ('2 slings': 14 letters)
                          plural(RG.supports(ld), "support") if n else plural(len(ld.points), "lift point"))

    def draw(self, context):
        from . import lifting_rig as RG
        layout = self.layout
        scene = context.scene
        ld = lifting.active_load(scene)
        if ld is None:
            missing(layout, context, "No load yet: make one under Load first.")
            return
        steps(layout, context, ["Lift points: Find lift points (padeyes, lugs, corner castings by name) or Add lift "
                                "point and click them on the load",
                                "Gear: a sling set, the shackles, a spreader if wanted (Hang picks the smallest chain "
                                "sling and shackle that carry it when none is picked)",
                                "Hang on the hook: the load hangs under the active crane's hook; the legs' angles and "
                                "forces are checked (C2–C4)"],
              key="fr_how_lifting_rigging", used=bool(ld.points))
        gap(layout)
        layout.label(text=f"{ld.name}: lift points", icon="EMPTY_SINGLE_ARROW")
        row = layout.row(align=True)
        row.operator("fresing.lifting_points_find", text="Find lift points", icon="VIEWZOOM")
        row.operator("fresing.lifting_point_add", text="Add lift point", icon="ADD")
        if ld.points:
            col = layout.column(align=True)
            for i, p in enumerate(ld.points):
                part = p.obj.get("fr_name", p.obj.name) if p.obj is not None else "(part gone)"
                if ld.kind == "BOX" and p.obj is not None and p.obj == ld.box:
                    part = ld.name
                row = col.row(align=True)          # task 0852o: the X beside the point's name, not its leg
                row.label(text=f"{p.name}: {part}", icon="DOT")
                row.operator("fresing.lifting_point_remove", text="", icon="X").index = i
                UF.prop(col, p, "length", text="Leg")
            hint(layout, context, "Leg 0 = the sling set's leg length.")
        wr = RG.wrap_rows(scene, ld)                    # task 0604e: a row per sling round a part
        if wr:
            col = layout.column(align=True)
            for text in wr:
                col.label(text=text, icon="MOD_CURVE")
        gap(layout)
        layout.label(text="Gear", icon="LINKED")
        big(layout, "fresing.gear_window", "Lifting gear…", icon="NODETREE")    # task 0546: the Lifting gear window
        gset = RG.set_of(ld)
        if gset is not None:                       # task 0546: a set of the Lifting gear window replaces the three
            from ..core import gear_points as GP
            row = layout.row(align=True)
            n = len(GP.numbered(gset))
            nw = len(RG.wrap_ends(ld))
            what = plural(nw, "sling") + " round a part" if nw and not n else plural(n, "lift point")
            if nw and n:                           # task 0656a: both in one set
                what += " + " + plural(nw, "sling")
            row.label(text=f"Set of the Lifting gear window · {what}", icon="NODETREE")
            row.operator("fresing.gear_stop", text="", icon="X")
            if nw and n and nw + n >= 3 and RG.spreader_of(ld) is None:
                split_props(layout).prop(ld, "leg_mode", text="3 / 4 legs")
        else:
            for op, title, path, empty in (("fresing.lifting_sling", "Sling", ld.sling, "picked when hung"),
                                           ("fresing.lifting_shackle", "Shackles", ld.shackle, "picked when hung"),
                                           ("fresing.lifting_spreader", "Spreader", ld.spreader, "none")):
                g = RG.gear(path, scene)
                split = layout.split(factor=0.3, align=True)
                split.label(text=title)
                split.operator_menu_enum(op, "item", text=gear_label(g) if g is not None else empty)
            own = RG.own_of(ld, scene) if ld.spreader else None
            if own is not None and own["item"].positions:      # task 0607: the position the plain Spreader row uses
                it = own["item"]
                i = own["position"]
                pname = it.positions[i].name if 0 <= i < len(it.positions) else str(i + 1)
                hint(layout, context, f"Position in use: '{pname}' – change it with Edit… under Equipment.")
            col = split_props(layout)
            UF.prop(col, ld, "leg_length", text="Leg length")
            if ld.spreader:
                UF.prop(col, ld, "top_length", text="Top legs")
            if len(ld.points) in (3, 4) and not ld.spreader:
                col.prop(ld, "leg_mode", text="3 / 4 legs")
            col.prop(ld, "gear_detail", text="Detail")          # task 0918
        hint(layout, context, f"Rigging {_t(RG.rigging_mass(ld))} (slings, shackles, spreader): added to the gross "
                              "load.")
        from . import ops_condition                      # task 0921a
        ops_condition.draw_gear(layout, ld)
        gap(layout)
        if lifting.active_crane(scene) is None:
            missing(layout, context, "No crane yet: place one under Equipment.")
        else:
            big(layout, "fresing.lifting_hang", "Hang on the hook" if ld.rig_state != "HUNG" else
                "Hang on the hook again", icon="TRIA_DOWN_BAR")
        row = layout.row(align=True)
        row.operator("fresing.lifting_set_down", text="Set down", icon="TRIA_DOWN")
        row.operator("fresing.lifting_rig_remove", text="Remove", icon="TRASH")
        gap(layout)                                # task 0611: two or three cranes on one load
        layout.operator("fresing.multi_window", text="Multi-crane lift…", icon="CON_TRACKTO").load = ld.name
        said(layout, context, "rig")
        _draw_hang(layout, context, scene, ld)


def _draw_hang(layout, context, scene, ld):
    from . import lifting_rig as RG
    r = RG.result(ld)
    if r is None or ld.rig_state == "NONE":
        return
    gap(layout)
    reason = RG.changed_reason(scene, ld)
    if reason:
        wrap(layout, context, reason.capitalize() + " – Hang on the hook again.", icon="ERROR", alert=True)
        return
    box = layout.box()
    col = box.column(align=True)
    from . import lifting_path as LP
    gnd = LP.ground_row(scene, ld)                 # task 0490: on the row that is always there
    row = col.row(align=True)
    row.alert = gnd is not None
    row.label(text=("On the hook" if ld.rig_state == "HUNG" else "Set down") + f" · tilt {ut.deg(r['tilt'], 1)}"
              + (f" · {gnd.value}" if gnd is not None else ""), icon="ERROR" if gnd is not None else "NONE")
    for words in RG.hook_lines(r):                 # task 0813: what the legs hang in on the hook
        col.label(text=words)
    for lg in r["legs"]:
        row = col.row(align=True)
        word = f"{lg['name']}: {_t(lg['force'] / core.G)} at {ut.deg(lg['angle'], 0)}" if lg["taut"] else \
            f"{lg['name']}: slack"
        if lg["at_hook"] and abs(lg["planned"] - lg["force"]) > 1.0:
            word += f" (plan {_t(lg['planned'] / core.G)})"
        row.label(text=word)
        if ld.rig_state == "HUNG":
            row.operator("fresing.lifting_leg_go", text="", icon="VIEWZOOM").leg = lg.get("sling", lg["name"])
    if ld.rig_state == "HUNG":                     # task 0852m
        col.operator("fresing.lifting_level", icon="MOD_OFFSET")
    for p in r["problems"]:
        wrap(layout, context, p, icon="ERROR", alert=True)
    if r.get("off_level"):                         # task 0656a: allowed, said with the length that would level it
        wrap(layout, context, r["off_level"], icon=STATUS_ICON[core.AMBER])
    for n in r["notes"]:
        wrap(layout, context, n, icon="INFO")
    gap(layout)
    for chk in r["checks"]:
        rows = chk["parts"] or [chk]
        if chk["title"] == RG.WHOLE_SET:           # (one line: its worst piece; the window and the sheet list them all)
            worst = max(rows, key=lambda x: (core._RANK.get(x["status"], 1), x.get("use") or 0.0))
            rows = [dict(worst, title=f"{RG.WHOLE_SET}, {worst['title']}")]
        for x in rows:
            row = layout.row()
            row.alert = x["status"] == core.RED
            use = f" {x['use'] * 100:.0f} %" if x.get("use") is not None else ""
            row.label(text=f"{chk['check']} {x['title']}:{use}", icon=STATUS_ICON[x["status"]])
            if x["status"] == core.NOT_CHECKED:
                wrap(layout, context, x["message"], icon=STATUS_ICON[core.NOT_CHECKED])
            if x.get("side"):                           # task 0833b: "pulled 42° sideways: carries 70 %"
                row = layout.row()
                row.alert = x["status"] == core.RED
                row.label(text=x["side"][:1].upper() + x["side"][1:], icon="BLANK1")
    hint(layout, context, f"Limits: amber from {core.DEFAULT_LIMITS.rigging * 100:.0f} % of a WLL, red above 100 %. "
                          "Within the entered gear and limits only.")


class FRESING_PT_lifting_hook(_Panel, bpy.types.Panel):
    bl_label = "Hook & capacity"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="TRACKER")

    def draw_header_preset(self, context):
        c = lifting.active_crane(context.scene)
        if c is None:
            header_status(self.layout, "no crane")
            return
        ro = lifting.readout(context.scene, c, lifting.active_load(context.scene))
        if isinstance(ro, str):
            header_status(self.layout, "–")
        elif ro.gross is None:
            header_status(self.layout, "not checked", alert=ro.status == core.RED)
        elif ro.use is not None:
            header_status(self.layout, f"{ro.use * 100:.0f} %", icon=STATUS_ICON[ro.status],
                          alert=ro.status == core.RED)
        else:
            header_status(self.layout, "no chart", alert=ro.status == core.RED)     # no chart at all: grey (0203)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        c = lifting.active_crane(scene)
        if c is None:
            wrap(layout, context, "No crane yet: place one under Equipment.", icon="INFO")
            return
        ld = lifting.active_load(scene)
        col = split_props(layout)                     # task 0533 (user tests L2): the boom length of this plan
        if lifting.boom_choices(c):
            col.prop(c, "boom_pick", text="Boom length")
        else:
            col.label(text="Boom length: the model's boom (it does not telescope)")
        row = layout.row(align=True)
        row.scale_y = 1.3
        row.operator("fresing.lifting_hook_here", text="Hook to here", icon="TRACKER")
        row.operator("fresing.lifting_hook_above", text="Above the load", icon="TRIA_UP_BAR")
        if ld is not None:
            col = split_props(layout)
            UF.prop(col, ld, "clearance", text="Clearance")
        said(layout, context, "hook")
        ro = lifting.readout(scene, c, ld)
        gap(layout)
        if isinstance(ro, str):
            wrap(layout, context, ro, icon="ERROR", alert=True)
            return
        box = layout.box()
        col = box.column(align=True)
        col.label(text=f"{c.name}")
        for line in readout_lines(ro, bool(lifting.boom_kept(c))):
            col.label(text=line)
        gap(layout)
        if ro.chart is not None or (ro.tilt and ro.chart_note and ro.capacity is not None):
            wrap(layout, context, ro.chart_note, icon="INFO")
        if ro.gross is None:
            wrap(layout, context, ro.words, icon=STATUS_ICON[ro.status], alert=ro.status == core.RED)
        elif ro.capacity is not None:
            col = layout.column(align=True)
            col.label(text=f"Chart row {ut.dist(ro.row)} (next longer radius)" if not ro.tilt else
                      f"Load row {ut.angle(ro.row)} tilt")
            col.label(text=f"Capacity {_t(ro.capacity)} · gross load {_t(ro.gross)}")
            row = layout.row()
            row.scale_y = 1.4
            row.alert = ro.status == core.RED
            row.label(text=f"Crane use {ro.use * 100:.0f} % – {ro.words}", icon=STATUS_ICON[ro.status])
        else:
            red = ro.status == core.RED                     # task 0203: no chart at all = "Not checked", grey
            row = layout.row()
            row.alert = red
            row.label(text=f"Gross load {_t(ro.gross)}: {ro.words}", icon=STATUS_ICON.get(ro.status, "INFO"))
            wrap(layout, context, ro.reason, icon="ERROR" if red else "INFO", alert=red)
        from . import lifting_hook_choice as HC
        lp = lifting.line_pull(scene, c, ro.gross)
        why = lp.details.get("why")
        if ro.gross is None:
            wrap(layout, context, "Line pull not checked – " + why, icon=STATUS_ICON[lp.status])
        else:
            row = layout.row()
            row.alert = lp.status == core.RED
            row.label(text=("Line pull: not checked" + (" (fixed hook)" if HC.in_use(c) else " (old rope)")) if why else
                      f"Line pull {_t(lp.value)} ({plural(int(lp.inputs['falls']), 'fall')})"
                      + (f": {lp.use * 100:.0f} %" if lp.use is not None else ""),
                      icon=STATUS_ICON[lp.status])
        if ro.sample:
            _sample_line(layout, context, [c.name])
        hint(layout, context, f"Limits: amber from {core.DEFAULT_LIMITS.crane * 100:.0f} % of the chart, red above "
                              "100 %. Within the entered chart and limits only.")


# ---------------------------------------------------------------------------------------------------------------------
# task 0348: the lift path and the checks along it

def _short(t: float | None) -> str:
    return "–" if t is None else f"{t:.0f}"


class FRESING_PT_lifting_path(_Panel, bpy.types.Panel):
    bl_label = "Lift path & checks"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="IPO_EASE_IN_OUT")

    def draw_header_preset(self, context):
        from . import lifting_path as LP
        from . import lifting_zones
        with lifting_zones.live_look():
            rs = LP.rows(context.scene)
        if not rs:
            header_status(self.layout, "not checked")
            return
        w = core.worst_status(r.status for r in rs)
        header_status(self.layout, LP.P.headline(rs, short=True), icon=STATUS_ICON[w], alert=w == core.RED)

    def draw(self, context):
        from . import lifting_path as LP
        layout = self.layout
        scene = context.scene
        L = scene.fresing.lifting
        c = lifting.active_crane(scene)
        if c is None:
            missing(layout, context, "No crane yet: place one under Equipment.")
            return
        ld = lifting.active_load(scene)
        steps(layout, context, ["Pick: the load where it hangs now (Rigging > Hang on the hook). The film starts with it "
                                "on the ground, its slings slack",
                                "Set-down point: click where the load goes – the app proposes the steps (take the load, "
                                "hoist clear, slew, luff / telescope, travel, lower, set down) as an animation you can "
                                "change in 6 Animation; or use one of your own animations",
                                "Check along the path: every check at the keys and between them, each with its worst "
                                "moment; Go there shows it"],
              key="fr_how_lifting_path", used=bool(L.path_anim))
        gap(layout)
        if ld is not None:
            hung = ld.rig_state == "HUNG" and ld.hung_on == c.name
            from . import lifting_level as LV
            row = layout.row(align=True)
            tilt = LV.tilt_of(ld)
            row.label(text=f"Pick: {ld.name} – " + ((f"hangs {ut.deg(tilt, 1)} off level" if tilt > LV.SAID else "on the hook")
                                                     if hung else "not hung: the hook alone"), icon="PACKAGE")
            layout.operator("fresing.lifting_level", icon="MOD_OFFSET").where = "path"
        col = split_props(layout)
        UF.prop(col, L, "path_clearance", text="Hoist clear")
        from . import lifting_film as LF
        col.prop(scene.fresing, "lift_film_s", text="Film length")
        words, short = LF.state(scene)
        row = col.row()
        row.alert = short
        row.label(text=words, icon="ERROR" if short else "BLANK1")
        big(layout, "fresing.lifting_set_down_point", "Set-down point…", icon="TRIA_DOWN_BAR")
        row = layout.row(align=True)
        row.operator("fresing.lifting_path_propose", text="Propose again", icon="FILE_REFRESH")
        row.operator_menu_enum("fresing.lifting_path_use", "anim", text="Use an animation", icon="SEQUENCE")
        said(layout, context, "path")
        a = LP.path_anim(scene)
        if a is not None:
            word = "proposed steps" if LP.is_proposed(a) else "your own animation"
            hint(layout, context, f"Path: '{a.name}' ({word}) – change its steps in 6 Animation.")
        else:
            hint(layout, context, "No path yet.")
        gap(layout)
        layout.label(text="Ground under the mats or tracks", icon="WORLD")
        col = split_props(layout)
        col.prop(L, "allowable_kpa", text="Allowable (kPa)")
        col.prop(L, "mat_size", text="Mat (m)")
        gap(layout)
        if LP.RUN["on"]:                                    # task 0858e: in the button's own place
            row = layout.row(align=True)
            row.scale_y = BIG
            row.label(text=f"The ship's motion … {LP.RUN['progress'] * 100:.0f} %", icon="SORTTIME")
            row.operator("fresing.lifting_path_cancel", icon="CANCEL")
        else:
            big(layout, "fresing.lifting_path_check", "Check along the path", icon="VIEWZOOM")
        r = LP.result(scene)
        from . import lifting_zones
        with lifting_zones.live_look():
            reason = LP.stale_reason(scene)
        stale = bool(reason)
        rows = LP.rows(scene, reason)
        if r is None:
            state = "Not checked yet."
        elif stale:
            state = ("Check again – the hook and load need room on the crane." if reason == LP.OLDER_RULES_WORDS
                     else "Check again – " + reason.split(" – ")[0] + ".")
        else:
            words = LP.P.headline(rows)
            state = f"Checked: {r['evaluations']} moments." if words.startswith("worst: ") else f"{words[0].upper()}{words[1:]}."
        row = layout.row()
        row.alert = stale
        row.label(text=state, icon="ERROR" if stale else "INFO")
        if r is not None:
            _draw_rows(layout, context, rows, go=True, stale=stale)
        if LP.SEA.on(scene):                                # task 0833d
            from . import lifting_ship_rows as SHIP
            wrap(layout, context, SHIP.said(scene, c), icon="INFO")
        else:
            from . import lifting_ship_rows as SHIP
        text = SHIP.line(scene, c)                          # task 0858e
        if text:
            hint(layout, context, text)
        gap(layout)
        live = LP.live_rows(scene)
        body = fold(layout, "fr_lifting_live", "Now (the pose shown)", icon="TIME", closed=True,
                    state=LP.P.headline(live, short=True).removeprefix("worst: ") if isinstance(live, list) else "–")
        if body is not None:
            if isinstance(live, str):
                wrap(body, context, live, icon="ERROR", alert=True)
            else:
                _draw_rows(body, context, live, go=False)
        gap(layout)
        layout.prop(L, "data_box", text="Lift data box in the finished video")
        hint(layout, context, "Limits: crane amber from 75 %, rigging and ground from 90 %, red above 100 %. Within "
                              "the entered chart, gear, ground and limits only.")


class FRESING_PT_lifting_zones(_Panel, bpy.types.Panel):
    bl_label = "Clearance & zones"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="MOD_LENGTH")

    def draw_header_preset(self, context):
        from . import lifting_path as LP
        live = LP.live_rows(context.scene) if lifting.active_crane(context.scene) is not None else None
        row = next((r for r in live if r.id == "CLR"), None) if isinstance(live, list) else None
        if row is None or row.status == core.NOT_CHECKED:
            header_status(self.layout, "not checked")
            return
        header_status(self.layout, row.value.replace("more than ", "> "), icon=STATUS_ICON[row.status],
                      alert=row.status == core.RED)

    def draw(self, context):
        from . import lifting_path as LP
        from . import lifting_zones as LZ
        layout = self.layout
        scene = context.scene
        L = scene.fresing.lifting
        if lifting.active_crane(scene) is None:
            missing(layout, context, "No crane yet: place one under Equipment.")
            return
        steps(layout, context, ["Clearance needed: how far the boom, the load and the rigging stay from power "
                                "lines, other machines and structures – each kind its own distance, checked now and "
                                "along the path",
                                "On the ground: the reach rings, the exclusion zone and the outrigger mats or tracks "
                                "coloured by the ground pressure",
                                "Outlines: the crane and the obstacles near it seen from above, as the plan view draws "
                                "them"],
              key="fr_how_lifting_zones", used=bool(L.path_result))
        gap(layout)
        layout.label(text="Clearance needed", icon="MOD_LENGTH")      # task 0533 (user tests L4): three kinds
        col = split_props(layout)
        UF.prop(col, L, "clearance_m", text="Power lines")
        UF.prop(col, L, "clear_machine_m", text="Machines")
        UF.prop(col, L, "clear_structure_m", text="Structures")
        hint(layout, context, Z.voltage_line())
        counts = LZ.kind_counts(scene, lifting.active_crane(scene), lifting.active_load(scene))
        hint(layout, context, "Near the lift: " + ", ".join(plural(counts[k], Z.KIND_WORDS[k]) for k in Z.KINDS)
             + ". A part's kind: by its name, another crane is a machine – or mark it:")
        row = layout.row(align=True)
        for k, t, _d in (("power", "Power line", ""), ("machine", "Machine", ""), ("structure", "Structure", ""),
                         ("AUTO", "By name", "")):
            row.operator("fresing.lifting_clear_kind", text=t).kind = k
        live = LP.live_rows(scene)
        row = next((r for r in live if r.id == "CLR"), None) if isinstance(live, list) else None
        if row is not None:
            wrap(layout, context, row.words, icon=STATUS_ICON[row.status], alert=row.status == core.RED)
        gap(layout)
        layout.label(text="On the ground", icon="MESH_GRID")
        row = layout.row()                             # task 0660: the header's button turns the drawing on and off
        row.operator("fresing.lifting_ground", text="Shown in the 3D view" if L.show_ground else
                     "Off – show it in the 3D view", icon="MESH_GRID", depress=L.show_ground)
        hint(layout, context, "The same button sits in the 3D view's header. The ticks say what it draws.")
        col = layout.column(align=True)
        col.active = bool(L.show_ground)
        col.prop(L, "show_reach")
        col.prop(L, "show_zone")
        col.prop(L, "show_footprint")
        col.prop(L, "show_outlines")
        col.prop(L, "show_sectors")
        col = split_props(layout)
        UF.prop(col, L, "zone_margin", text="Zone margin")
        d = LZ.live_view(scene) if L.show_ground else None
        if d is not None:
            hint(layout, context, (d.get("reach") or {}).get("words", ""))
            pads = d.get("patches") or []
            if pads:
                worst = max(pads, key=lambda p: (P_RANK[p["status"]], p["pressure"] or 0.0))
                words = (f"Ground now: {worst['name']} {ut.kpa(core.kPa(worst['pressure']), 0)}"
                         if worst["pressure"] is not None else "Ground now: outside the base")
                wrap(layout, context, words + (f" ({worst['use'] * 100:.0f} % of the allowable)"
                                               if worst.get("use") is not None else " – enter the allowable pressure "
                                               "under Lift path & checks"),
                     icon=STATUS_ICON[worst["status"]], alert=worst["status"] == core.RED)
        hint(layout, context, "The plan to print and the DXF drawings: Plan and drawings, below.")


class FRESING_PT_lifting_plan(_Panel, bpy.types.Panel):
    """Task 0412: the printed lift plan (PDF) and the 2D drawings (DXF)."""
    bl_label = "Plan and drawings"
    bl_parent_id = "FRESING_PT_lifting"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def draw_header(self, context):
        self.layout.label(icon="DOCUMENTS")

    def draw_header_preset(self, context):
        from .ops_lifting_plan import LAST
        if lifting.active_crane(context.scene) is None:
            header_status(self.layout, "no crane")
        elif LAST["pdf"] or LAST["dxf"]:
            header_status(self.layout, " + ".join(x for x, k in (("PDF", "pdf"), ("DXF", "dxf")) if LAST[k]),
                          icon="CHECKMARK")
        else:
            header_status(self.layout, "not written")

    def draw(self, context):
        from . import lifting_path as LP
        from .ops_lifting_plan import LAST
        layout = self.layout
        scene = context.scene
        L = scene.fresing.lifting
        crane = lifting.active_crane(scene)
        if crane is None:
            missing(layout, context, "No crane yet: place one under Equipment.")
            return
        steps(layout, context, ["Check along the path first (Lift path & checks): then every step gets its own page "
                                "and drawings – else the pose shown",
                                "Plan sheet (PDF): the lift's data, the checks, the steps, and for each step a plan "
                                "view and a side view to scale, measured, with a title block to sign",
                                "Drawings (DXF): the same views as DXF files for Inventor, AutoCAD or LibreCAD, in mm",
                                "Render image (Make) first to put a 3D picture on the plan's first page"],
              key="fr_how_lifting_plan", used=bool(LAST["pdf"] or LAST["dxf"]))
        gap(layout)
        r = LP.result(scene)
        a = LP.path_anim(scene)
        from . import lifting_multi_plan as MPL
        multi = MPL.lift_of(scene)
        if multi is not None:                         # task 0612: the load is in a multi-crane lift
            wrap(layout, context, f"Multi-crane lift “{multi.name}”: one sheet per crane + the combined sheet, and "
                                  "the drawings at each event.", icon="INFO")
        elif r is not None and not LP.stale(scene) and a is not None and scene.fresing.anim_baked == a.name:
            wrap(layout, context, f"Steps: the pick and each step of '{a.name}', one page each.", icon="INFO")
        else:
            wrap(layout, context, "Steps: the pose shown only – Check along the path for one page per step.",
                 icon="INFO")
        row = layout.row(align=True)
        row.prop(L, "sheet_paper", expand=True)
        body = fold(layout, "fr_lifting_signoff", "Sign-off on the sheet", icon="GREASEPENCIL",
                    closed=not (L.prepared_by or L.checked_by or L.approval_by))
        if body is not None:                          # task 0533 (user tests L5): three boxes on page 1
            for k, title in (("prepared", "Prepared by"), ("checked", "Checked by"), ("approval", "Approved by")):
                col = body.column(align=True)
                col.prop(L, f"{k}_by", text=title)
                r = col.row(align=True)
                r.prop(L, f"{k}_on", text="Date")
                r.operator("fresing.lifting_signoff_today", text="Today").role = k
            hint(body, context, "Empty boxes stay on the sheet to fill in by hand. The app signs nothing: each box "
                                "is a person's signature.")
        gap(layout)
        big(layout, "fresing.lifting_plan_sheet", "Plan sheet (PDF)…", icon="DOCUMENTS")
        big(layout, "fresing.lifting_plan_dxf", "Drawings (DXF)…", icon="FILE_BLANK")
        said(layout, context, "plan", lines=2)
        s = scene.fresing
        pic = getattr(s, "last_render", "")
        hint(layout, context, f"3D picture: {os.path.basename(pic)} (the last Render image)." if pic and
             os.path.exists(pic) else "3D picture: none yet – Render image (Make) puts one on page 1.")
        if LAST["pdf"] and os.path.exists(LAST["pdf"]):
            row = layout.row(align=True)
            row.operator("fresing.open_file", text="Open the PDF", icon="FILE").path = LAST["pdf"]
            row.operator("fresing.show_in_folder", text="Show in folder", icon="FILE_FOLDER").path = LAST["pdf"]
        if LAST["dxf"] and os.path.isdir(LAST["dxf"]):
            layout.operator("fresing.show_in_folder", text="Show the DXF folder",
                            icon="FILE_FOLDER").path = LAST["dxf"]


P_RANK = {core.OK: 0, core.NOT_CHECKED: 1, core.AMBER: 2, core.RED: 3}


def _draw_rows(layout, context, rows, go: bool, stale: bool = False):
    from . import lifting_path as LP
    col = layout.column(align=True)
    for r in rows:
        if r.id == "ROOM":
            wrap(col, context, r.words, icon=STATUS_ICON[r.status], alert=r.status == core.RED and not stale)
            if go and r.t is not None:
                col.operator("fresing.lifting_path_go", text="Show it", icon="VIEWZOOM").check = r.id
            continue
        row = col.row(align=True)
        row.alert = r.status == core.RED and not stale
        sp = row.split(factor=0.55, align=True)
        sp.label(text=r.title, icon=STATUS_ICON[r.status])
        sp2 = sp.split(factor=0.5, align=True)
        if r.id == "CLR" and r.status != core.NOT_CHECKED:
            sp2.label(text=r.value.replace("more than ", "> "))              # a distance reads better than a %
        else:
            sp2.label(text=f"{r.use * 100:.0f} %" if r.use is not None else (r.value if r.status != core.NOT_CHECKED
                                                                              else "grey"))
        if go:
            sub = sp2.row(align=True)
            sub.enabled = not stale
            sub.label(text=f"f {_short(r.t)}")
            op = sub.operator("fresing.lifting_path_go", text="", icon="VIEWZOOM")
            op.check = r.id
    body = fold(layout, "fr_lifting_words" if go else "fr_lifting_words_now", "In words", icon="TEXT", closed=True)
    if body is not None:
        for r in rows:
            if r.id == "ROOM":  # already in words above
                continue
            wrap(body, context, r.words, icon=STATUS_ICON[r.status], alert=r.status == core.RED and not stale)
            if r.value or r.limit:
                hint(body, context, f"Worst value {r.value or '–'} · limit {r.limit or '–'}"
                     + (f" · frame {r.t:.1f}" if r.t is not None else ""), inset=1)
        if any(LP.P.RANK[r.status] == 1 for r in rows):
            hint(body, context, "Grey: not checked – the reason is in its line.")


CLASSES = (FRESING_PT_lifting, FRESING_PT_lifting_equipment, FRESING_PT_lifting_load, FRESING_PT_lifting_rigging,
           FRESING_PT_lifting_hook, FRESING_PT_lifting_path, FRESING_PT_lifting_zones, FRESING_PT_lifting_plan)


def unregister_previews():
    if _PREVIEWS["coll"] is not None:
        import bpy.utils.previews
        bpy.utils.previews.remove(_PREVIEWS["coll"])
        _PREVIEWS["coll"] = None
