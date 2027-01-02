"""Set up a vehicle: the five pages of the Set-up window, and 4 Motion > Vehicles on their wheels (task 0847a). Same layout
rules as ui.py. The buttons: ops_vehicle_rig.py; the work: vehicle_rig.py."""

from __future__ import annotations

import bpy

from ..core import units_text as ut
from ..core import vehicle_rig as V
from ..core.words import plural
from . import joints, ui, units_fields, vehicle_presets as VP, vehicle_rig as VR
from .ui import BIG, _has_project, _Panel, big, gap, header_status, list_rows, steps, where, wrap

ICON = "AUTO"
KIND = "VEHICLE"
OFF_MAX = 6                 # round parts that are no wheel: this many rows, then "+N more"
SEP = ";"
_KEPT: dict = {}            # what a page needs of the model, per state of the project (a page draws at every mouse move)


def _kept(scene, rig, what: str, make):
    key = (rig.uid, what)
    state = (hash(rig.data), hash(rig.made), rig.top.name if rig.top is not None else "", len(scene.fresing.joints),
             len(bpy.data.objects))
    hit = _KEPT.get(key)
    if hit is None or hit[0] != state:
        if len(_KEPT) > 60:
            _KEPT.clear()
        hit = _KEPT[key] = (state, make())
    return hit[1]


def _by(scene, rig) -> dict:
    """{part id: its name} of the vehicle."""
    return _kept(scene, rig, "names", lambda: {VR._uid(o): VR._name(o) for o in VR.parts_below(rig.top, scene)}
                 if rig.top is not None else {})


def _words(scene, rig, keys: list) -> str:
    """"Front L Tyre + 1 part"."""
    by = _by(scene, rig)
    if not keys:
        return "–"
    first = by.get(keys[0], "(gone)")
    return first if len(keys) == 1 else f"{first} + {plural(len(keys) - 1, 'part')}"


def _show(row, keys: list) -> None:
    row.operator("fresing.vehicle_show", text="", icon="RESTRICT_SELECT_OFF").parts = SEP.join(keys)


SHORT = {"damper_low": "Damper, lower part", "damper_high": "Damper, upper part", "steering_wheel": "Steer. wheel",
         "rack": "Rack"}            # (the Set-up window is narrow: no cut-off words)


def _need_body(layout, context):
    rig = VR.active(context.scene)
    if rig is None:
        wrap(layout, context, "Pick the vehicle first: step 1", icon="INFO")
        return None
    if rig.top is None:
        wrap(layout, context, "The vehicle's own sub-assembly is no longer in the model: pick it again in step 1",
             icon="ERROR", alert=True)
        return None
    return rig


# ---------------------------------------------------------------------------------------------------------------------
# the pages
# ---------------------------------------------------------------------------------------------------------------------

def _body_done(context) -> str:
    rig = VR.active(context.scene)
    return f"{rig.name}: {VR.look_like(rig)}" if rig is not None and rig.top is not None else ""


def _body(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    wrap(layout, context, "Click any part of the vehicle in the main window, then press Use clicked. Its wheels are "
                          "looked for at once.", icon="INFO")
    big(layout, "fresing.vehicle_body", "Use clicked", "RESTRICT_SELECT_OFF")
    rig = VR.active(scene)
    if rig is None:
        return
    if rig.top is None:
        _need_body(layout, context)
        return
    done_line(layout, context, _body_done(context))
    layout.prop(rig, "name", text="Name")
    n = len(_by(scene, rig))
    ui.hint(layout, context, f"The vehicle is '{VR._name(rig.top)}' with {plural(n, 'part')}. Everything in it drives along.")
    row = layout.row(align=True)
    row.operator("fresing.vehicle_level", text="One level up", icon="TRIA_UP").up = True
    row.operator("fresing.vehicle_level", text="One level down", icon="TRIA_DOWN").up = False


def _wheels_done(context) -> str:
    rig = VR.active(context.scene)
    if rig is None or not any(V.sides_of(a) for a in VR.draft(rig)["axles"]):
        return ""
    return VR.look_like(rig)


def _wheel_place(sp: dict) -> dict:
    """{a wheel's first part: "Front left"}."""
    return {d["wheel"]["parts"][0]: V.wheel_words(sp, i, s) for i, s, d in V.stations(sp) if d["wheel"]["parts"]}


def _wheels(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    rig = _need_body(layout, context)
    if rig is None:
        return
    sp = VR.draft(rig)
    place = _wheel_place(sp)
    wrap(layout, context, "Ticked = a wheel. Untick what is no wheel; a wheel that is missing: click its parts in the main "
                          "window, then press Add clicked.", icon="INFO")
    rows = list(enumerate(sp.get("round") or []))
    on = [(k, w) for k, w in rows if w["on"]]
    off = [(k, w) for k, w in rows if not w["on"]]
    col = layout.column(align=True)
    for k, w in on + off[:OFF_MAX]:
        row = col.row(align=True)
        row.operator("fresing.vehicle_tick", text="", icon="CHECKBOX_HLT" if w["on"] else "CHECKBOX_DEHLT").index = k
        size = f"Ø {ut.mm(2 * w['r'])}" + (", twin" if w.get("twin") else "")
        if w["on"]:
            split = row.split(factor=0.5, align=True)
            split.label(text=place.get(w["parts"][0], ""), translate=False)
            split.label(text=size, translate=False)
        else:
            row.label(text=f"{_words(scene, rig, w['parts'])} – {w['why'] or size}", translate=False)
        _show(row, w["parts"])
    if len(off) > OFF_MAX:
        ui.hint(layout, context, f"+{len(off) - OFF_MAX} more round parts that do not stand like wheels")
    if not rows:
        ui.hint(layout, context, "No round parts that stand on the ground were found.")
    big(layout, "fresing.vehicle_wheel", "Add clicked as a wheel", "ADD")
    text = _wheels_done(context)
    if text:
        done_line(layout, context, text)
        layout.operator("fresing.vehicle_turn", text="The front is at the other end", icon="ARROW_LEFTRIGHT")


def _use_row(layout, scene, rig, title: str, keys: list, role: str, axle: int = 0, side: str = "", need: bool = False,
             narrow: bool = False):
    """One place in the vehicle: its name with a tick when the model has it (red when it is needed and missing), Use
    clicked, show, clear."""
    row = layout.row(align=True)
    split = row if narrow else row.split(factor=0.56, align=True)      # (narrow: in a fold – the pipette alone)
    sub = split.row(align=True)
    sub.alert = need and not keys
    sub.label(text=SHORT.get(role, title), icon="CHECKMARK" if keys else "ERROR" if need else "BLANK1")
    op = split.operator("fresing.vehicle_use", text="" if narrow else "Use clicked", icon="EYEDROPPER" if narrow else "NONE")
    op.role, op.axle, op.side = role, axle, side
    tail = row.row(align=True)
    tail.enabled = bool(keys)
    _show(tail, keys)
    op = tail.operator("fresing.vehicle_use", text="", icon="X")
    op.role, op.axle, op.side, op.clear = role, axle, side, True


def _steering_done(context) -> str:
    rig = VR.active(context.scene)
    if rig is None:
        return ""
    sp = VR.draft(rig)
    st = V.steered(sp)
    return f"Steers: {', '.join(V.axle_name(sp, i).lower() for i in st)}" if st else ""


def _steering(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    rig = _need_body(layout, context)
    if rig is None:
        return
    sp = VR.draft(rig)
    wrap(layout, context, "Tick the axles that steer. Each of their wheels gets its own angle, so it does not slide in a curve.",
         icon="INFO")
    col = layout.column(align=True)
    for i, a in enumerate(rig.axles):
        if i < len(sp["axles"]):
            col.prop(a, "steered", text=f"{V.axle_name(sp, i)} axle steers")
    st = V.steered(sp)
    col = layout.column()
    col.enabled = bool(st)
    col.prop(rig, "most", text="Largest angle")
    row = layout.row()
    row.enabled = VP.all_steer(sp)
    row.prop(rig, "crab", text="Crab angle")
    gap(layout)
    sw = sp.get("steering_wheel") or {}
    _use_row(layout, scene, rig, "Steering wheel", sw.get("parts") or [], "steering_wheel")
    row = layout.row()
    row.enabled = bool(sw)
    row.prop(rig, "ratio", text="Steering ratio")
    _use_row(layout, scene, rig, "Steering rack", (sp.get("rack") or {}).get("parts") or [], "rack")
    text = _steering_done(context)
    if text:
        done_line(layout, context, text)
    else:
        ui.hint(layout, context, "No axle steers: the vehicle drives straight on, as a trailer behind its tractor does.")


def _fits(sp: dict, i: int) -> str:
    """Why this axle's suspension does not fit ('' = it does)."""
    return next((n.text for n in V.check(sp) if n.bad and n.axle == i), "")


def _suspension_done(context) -> str:
    rig = VR.active(context.scene)
    if rig is None:
        return ""
    sp = VR.draft(rig)
    if not sp["axles"] or any(_fits(sp, i) for i in range(len(sp["axles"]))):
        return ""
    return ", ".join(f"{V.axle_name(sp, i)}: {V.WORDS[a.get('suspension', V.NONE)].lower()}"
                     for i, a in enumerate(sp["axles"]))


def _suspension(layout, context):
    scene = context.scene
    rig = _need_body(layout, context)
    if rig is None:
        return
    sp = VR.draft(rig)
    wrap(layout, context, "How the wheels go up and down. The app looked at the arms in your model; pick another kind, or "
                          "'Up and down', when it is wrong.", icon="INFO")
    from .ui_setup import tick
    bad = _kept(scene, rig, "fits", lambda: [_fits(sp, i) for i in range(len(sp["axles"]))])
    for i, item in enumerate(rig.axles):
        if i >= len(sp["axles"]):
            break
        a = sp["axles"][i]
        kind = a.get("suspension", V.NONE)
        if not V.sides_of(a):
            continue
        box = layout.box()
        row = box.row(align=True)
        split = row.split(factor=0.34, align=True)
        split.label(text=f"{V.axle_name(sp, i)} axle")
        split.prop(item, "suspension", text="")
        mark = row.row(align=True)
        if bad[i]:
            mark.alert = True
            mark.label(text="", icon="ERROR")
        elif tick():
            mark.label(text="", icon_value=tick())
        else:
            mark.label(text="", icon="CHECKMARK")
        if bad[i]:
            wrap(box, context, bad[i], alert=True)
        if kind == V.NONE:
            continue
        col = box.column(align=True)
        units_fields.prop(col, item, "up", "Up")
        units_fields.prop(col, item, "down", "Down")
        body = ui.fold(box, f"fr_vehicle_axle_{i}", "Its parts", closed=not bad[i],
                       state=plural(len(V._all_parts(a["sides"][V.sides_of(a)[0]])), "part") + " per side")
        if body is None:
            continue
        ui.hint(body, context, "Click a part in the main window, then press the pipette of its line (Use clicked).", 4)
        if kind == V.RIGID:
            _use_row(body, scene, rig, "Axle", (a.get("beam") or {}).get("parts") or [], "beam", i, need=True, narrow=True)
            _use_row(body, scene, rig, "Track rod", (a.get("beam") or {}).get("track_rod") or [], "track_rod", i, narrow=True)
        roles = [("knuckle", "Upright", False)] + [(r, w.capitalize(), need) for r, w, need in V.ROLES[kind]]
        have = {r for r, _w, _n in roles}
        roles += [(r, w.capitalize(), False) for r, w in V.MORE_ROLES if r not in have]
        for s in V.sides_of(a):
            body.label(text=V.wheel_words(sp, i, s))
            for r, words, need in roles:
                _use_row(body, scene, rig, words, a["sides"][s].get(r) or [], r, i, s, need, narrow=True)
    ui.hint(layout, context, "Springs ride along; they do not get shorter yet.")


def _try_done(context) -> str:
    rig = VR.active(context.scene)
    if rig is None or not VR.is_made(rig) or VR.is_stale(rig):
        return ""
    return f"{rig.name} is set up"


def draw_try(layout, context, rig) -> None:
    """Try it: Forward, Steer, one slider per wheel. Always the same rows; greyed with the reason above them."""
    scene = context.scene
    why = VR.why_not(scene, rig)
    head = layout.row()
    head.alert = bool(why) and VR.is_stale(rig)
    if why:
        head.label(text=why, icon="INFO")
    else:
        split = head.split(factor=0.72)
        split.label(text="Try it", icon="PLAY")
        split.label(text="moved by")
    sp = VR.spec(rig)
    js = VR.joints_of(scene, rig) if VR.is_made(rig) else {}
    col = layout.column(align=True)
    col.enabled = not why
    units_fields.prop(col, rig, "forward", "Forward")
    top = js.get("steer")
    if top is not None:
        _value(col, top, "Steer")
    if js.get("crab") is not None:
        _value(col, js["crab"], "Crab")
    for k, words in (("cab.hatch", "Front hatch"), ("cab.tilt", "Cab tilted")):
        if k in js:
            _value(col, js[k], words)
    ups = [(V.key(i, s, "travel"), V.wheel_words(sp, i, s)) for i, s, _d in V.stations(sp)]
    ups = [(k, w) for k, w in ups if k in js]
    if ups:
        col.separator(factor=0.5)
        for k, words in ups:
            _value(col, js[k], f"{words} up")
    row = layout.row()
    row.enabled = not why
    row.operator("fresing.vehicle_start", icon="LOOP_BACK")


def _value(layout, j, label: str) -> None:
    from .ui_motion import _value_row
    split = layout.split(factor=0.74, align=True)
    _value_row(split, j, label)
    sub = split.row(align=True)
    sub.active = False
    sub.label(text=VR.moved_by(j.id_data, j) or "–", translate=False)


def _check(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    rig = _need_body(layout, context)
    if rig is None:
        return
    notes = _kept(scene, rig, "notes", lambda: VR.notes(scene, rig))
    bad = [n for n in notes if n.bad]
    for n in bad:
        wrap(layout, context, n.text, icon="ERROR", alert=True)
    for n in notes:
        if not n.bad:
            wrap(layout, context, n.text, icon="INFO")
    if not bad:
        done_line(layout, context, f"{VR.look_like(rig)}: everything fits")
    col = layout.column()
    col.enabled = not bad
    big(col, "fresing.vehicle_make", "Set it up again" if VR.is_made(rig) else "Set it up", ICON)
    if VR.is_made(rig):
        gap(layout)
        draw_try(layout.box(), context, rig)
        ui.hint(layout, context, f"Its joints are in {where('joints')}: poses, lead motions and animation steps move them "
                                 "like any joint.")


SETUPS = {KIND: ("Set up a vehicle", [("The vehicle", _body), ("Wheels", _wheels), ("Steering", _steering),
                                     ("Suspension", _suspension), ("Check and try", _check)])}
CHECKS = {KIND: [_body_done, _wheels_done, _steering_done, _suspension_done, _try_done]}
KIND_ICONS = {KIND: ICON}


# ---------------------------------------------------------------------------------------------------------------------
# 4 Motion > Vehicles on their wheels
# ---------------------------------------------------------------------------------------------------------------------

class FRESING_UL_vehicles(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon=ICON)
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if item.top is None or VR.is_stale(item):
            sub.alert = True
            sub.label(text="check", icon="ERROR")
        elif not VR.is_made(item):
            sub.label(text="not set up")
        else:
            sub.label(text="", icon="CHECKMARK")


class FRESING_PT_vehicles(_Panel, bpy.types.Panel):
    bl_label = "Vehicles on their wheels"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        its = VR.rigs(context.scene)
        bad = sum(1 for r in its if r.top is None or VR.is_stale(r))
        header_status(self.layout, f"{bad} of {len(its)}" if bad else str(len(its)) if len(its) else "none", alert=bool(bad),
                      limit=11)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        steps(layout, context, ["Press 'Set up a vehicle…' and click a part of the car, truck or trailer: its wheels, "
                                "steering and suspension are found",
                                "Look at the five steps, then press Set it up",
                                "Drive it here by hand, or use its joints in poses, lead motions and in "
                                f"{where('animation')}"],
              key="fr_how_vehicles", used=bool(len(s.vehicle_rigs)))
        gap(layout)
        if not len(s.vehicle_rigs):
            big(layout, "fresing.vehicle_setup", "Set up a vehicle…", ICON, BIG).new = True
            layout.menu("FRESING_MT_vehicle_presets", text="Use a preset", icon="PRESET")
            return
        row = layout.row()
        row.template_list("FRESING_UL_vehicles", "", s, "vehicle_rigs", s, "vehicle_rigs_index",
                          rows=list_rows(len(s.vehicle_rigs), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.vehicle_setup", text="", icon="ADD").new = True
        col.operator("fresing.vehicle_remove", text="", icon="REMOVE")
        col.operator("fresing.vehicle_show", text="", icon="RESTRICT_SELECT_OFF")
        rig = VR.active(scene)
        big(layout, "fresing.vehicle_setup", "Change its set-up…" if rig is not None else "Set up a vehicle…", ICON)
        row = layout.row(align=True)
        row.menu("FRESING_MT_vehicle_presets", text="Use a preset", icon="PRESET")
        row.operator("fresing.vehicle_preset_save", text="Save as preset…", icon="FILE_TICK")
        if rig is None:
            return
        gap(layout)
        draw_steering(layout, rig)
        draw_try(layout, context, rig)
        gap(layout)
        draw_ride(layout, context, rig)


def draw_steering(layout, rig) -> None:
    """On the road / on site (task 0847b): only for a vehicle that has both, an all-terrain crane."""
    now = VP.mode_of(VR.spec(rig)) if VR.is_made(rig) else ""
    if not now:
        return
    layout.label(text="Steering")
    row = layout.row(align=True)
    for mode, words in VP.MODES.items():
        row.operator("fresing.vehicle_steering", text=words, depress=mode == now).mode = mode
    gap(layout)


class FRESING_MT_vehicle_presets(bpy.types.Menu):
    """The vehicle presets: the app's own, and those of your Vehicles folders (Mine, Department, Company)"""
    bl_label = "Vehicle presets"
    bl_idname = "FRESING_MT_vehicle_presets"

    def draw(self, context):
        layout = self.layout
        layout.operator_context = "INVOKE_DEFAULT"
        for name, path, where_from in VP.presets():
            layout.operator("fresing.vehicle_preset_use", text=f"{name}  ·  {where_from}").path = path


def draw_ride(layout, context, rig) -> None:
    """How it feels on a drive (task 0847c): always the same rows, greyed until the vehicle is set up."""
    from . import vehicle_ride
    made = VR.is_made(rig)
    split = layout.row().split(factor=0.5)
    split.label(text="On a drive", icon="FORCE_HARMONIC")
    right = split.row()
    right.alignment = "RIGHT"
    right.active = False
    right.label(text=vehicle_ride.words(rig) if made else "after Set it up")
    col = layout.column(align=True)
    col.enabled = made
    col.prop(rig, "ride_load", slider=True)
    col.prop(rig, "ride_firm", slider=True)
    col.prop(rig, "ride_lean", slider=True)
    draw_cab(layout, rig, made)
    draw_tyres(layout, rig, made)
    col = layout.column(align=True)
    col.enabled = made
    row = col.row(align=True)
    row.prop(rig, "speed_top", text="Top km/h")
    row.prop(rig, "speed_back", text="Back km/h")
    row = col.row(align=True)
    row.prop(rig, "speed_acc", text="Speeds up")
    row.prop(rig, "speed_dec", text="Brakes")
    ui.hint(layout, context, f"Give it a path in {where('drive')}: at Build & play its wheels follow the ground and its body "
                             "swings on its springs.")


def draw_cab(layout, rig, made: bool) -> None:
    """Task 0886: only a truck whose cab stands on springs of its own has these rows."""
    from . import vehicle_cab
    if not vehicle_cab.has(rig):
        return
    col = layout.column(align=True)
    col.enabled = made
    col.prop(rig, "ride_cab_firm", slider=True)
    col.prop(rig, "ride_idle", slider=True)
    if VR.spec(rig)["cab"].get("tilt"):
        row = col.row(align=True)
        row.operator("fresing.vehicle_cab_tilt", text="Tilt the cab", icon="ADD").up = True
        row.operator("fresing.vehicle_cab_tilt", text="Put it back", icon="ADD").up = False


def draw_tyres(layout, rig, made: bool) -> None:
    """Task 0847e: round, or how much air is in them."""
    from ..core import vehicle_tyres as T
    from . import vehicle_tyres
    now = vehicle_tyres.get(rig)
    split = layout.row().split(factor=0.2)
    split.label(text="Tyres")
    row = split.row(align=True)
    row.enabled = made
    for air, title in T.TITLES.items():
        row.operator("fresing.vehicle_tyres", text=title, depress=air == now).air = air


CLASSES = (FRESING_UL_vehicles, FRESING_MT_vehicle_presets, FRESING_PT_vehicles)
