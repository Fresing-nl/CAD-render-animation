"""Side panel: 4 Motion > Cables and paths (task 0078). Same layout rules as ui.py."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import units_fields as UF
from ..core import offshore_units as U
from ..core import units_text as ut
from ..core.words import plural
from . import joints, ops_drawn, ops_paths, paths, second_end, ui_paths_ground
from .ops_flex import _name
from .ui import (BIG, MEDIUM, _has_model, _Panel, big, fold, gap, header_status, hint, list_rows, split_props,
                 steps, where, wrap)

ICON = "CURVE_PATH"
KIND_ICONS = {"SHEAVE": "MESH_TORUS", "ROLLER": "MESH_CYLINDER", "CHUTE": "SPHERECURVE", "BEND": "MOD_CURVE",
              "GRIP": "AUTOMERGE_ON"}
KIND_SAYS = {"SHEAVE": "Sheave: the cable bends round it and turns it",
             "ROLLER": "Roller: the cable turns it, but does not bend round it",
             "CHUTE": "Chute: the cable bends round it and slides over it",
             "BEND": "Bend: the cable bends here as it was drawn, no part carries it",
             "GRIP": "Grip: a tensioner whose pads hold the cable straight between its two tracks"}
PASS_ICONS = {"over": "TRIA_UP", "under": "TRIA_DOWN", "beside": "TRIA_RIGHT", "round": "FILE_REFRESH", "": "BLANK1"}
PASS_SAYS = {"over": "the cable runs over it", "under": "the cable runs under it",
             "beside": "the cable runs past its side", "round": "the cable goes more than half round it"}
ALERT = ("WARN", "ERROR")
LEVEL_ICONS = {"OK": "CHECKMARK", "WARN": "ERROR", "ERROR": "ERROR", "OFF": "INFO"}
NAME_SHARE = 0.5                          # of a row of "What it touches": the name; the numbers have the rest
TOP = 0.95                                # the cable passes a wheel's top when it comes within 18° of straight above
GAP_NOTE = "the CAD cable is drawn"      # a contact's note that begins so is no fault: said without the red

# runtime only: names and numbers, nothing of Blender is kept
_FOUND = {"key": None, "n": 0}
_PASSES: dict = {}


def forget() -> None:
    _FOUND.update(key=None, n=0)
    _PASSES.clear()


# ---------------------------------------------------------------------------
# words and numbers the panel shows
# ---------------------------------------------------------------------------

def short_status(scene, item) -> tuple[str, bool]:
    """(a word or two for the list row, show it as a warning); ('', False) when all is well."""
    text, level = paths.status(scene, item)
    if level == "OFF":
        return "off", False
    if level == "ERROR":
        return "no path", True
    if level == "WARN":
        for start, word in (("does not reach its load", "check end"), ("bends tighter", "tight bend"), ("no longer touches", "lifted off"),
                            ("goes ", "check side"), ("cannot go round", "no path"), ("has no path", "no path"),
                            ("its speed joint", "no speed"), ("cannot be kept tight", "not tight"),
                            ("is not kept tight", "not tight")):
            if text.startswith(start):
                return word, True
        return "check", True
    return "", False


def counts(scene) -> tuple[str, bool]:
    """('2 cables' | '1 warning' | '–', something needs a look) for the panel header. Kept this short because the
    title is long: "1 cable, 1 warning" ran into it at the default width."""
    its = list(paths.items(scene))
    if not its:
        return "–", False
    bad = sum(1 for it in its if paths.status(scene, it)[1] in ALERT)
    return (plural(bad, "warning"), True) if bad else (plural(len(its), "cable"), False)


def found_count(scene) -> int:
    """Keep the count until the model, CAD names, groups, exclusions or assigned parts change."""
    from . import flex, logic, panel_cache, tree
    s = scene.fresing
    # Membership can change without adding/removing a cable or a hose. A group can be renamed
    # without sorting. The tree is rebuilt on CAD name changes, including in-place model updates.
    key = (panel_cache.state_key(scene), tree._REVISION[0], logic.SORT_GEN[0], logic.EXCLUDE_GEN[0],
           tuple(g.name for g in s.groups),
           tuple(ob.session_uid for ob in paths.cable_parts(scene)),
           tuple(ob.session_uid for ob in flex.flex_parts(scene)))
    if _FOUND["key"] != key:
        _FOUND.update(key=key, n=len(paths.candidates(scene)))
    return _FOUND["n"]


def diameter_text(item, c, word: bool = False) -> str:
    """'Ø 500': twice the distance from the contact's axis to the cable's middle, in the user's Sizes unit (task
    0536f: the number only – the list's column is narrow; ``word`` adds the unit)."""
    return f"Ø {ut.mm(2.0 * paths.radius_of(item, c), 0, word=word)}"


def wrap_text(c) -> str:
    """'192°' for something the cable bends round, '–' for a roller it only runs over."""
    return ut.deg(math.degrees(c.wrap), 0) if c.kind in paths.SHAPING else "–"


def ratio_text(scene, item, c) -> str:
    """'0.229° per mm': how far the contact's joint turns per mm of cable ('' when it does not turn)."""
    if c.kind not in paths.TURNING or not c.joint:
        return ""
    ratio = abs(float(c.ratio)) or abs(paths.ratio_of(scene, item, c))
    return f"{ratio:.3f}° per mm" if ratio else ""


def _where(shape: np.ndarray, centre: np.ndarray, axis: np.ndarray, radius: float) -> str:
    """Where a path (n, 3) lies on a wheel, seen with Z up: 'over', 'under', 'beside', 'round' (it passes both the
    top and the bottom) or '' when it cannot be told."""
    if len(shape) < 2:
        return ""
    a, seg = shape[:-1], shape[1:] - shape[:-1]
    t = np.clip(((centre - a) * seg).sum(axis=1) / np.maximum((seg * seg).sum(axis=1), 1e-18), 0.0, 1.0)
    rel = a + seg * t[:, None] - centre                         # each piece of the path: its point nearest the centre
    rel -= np.outer(rel @ axis, axis)
    dist = np.linalg.norm(rel, axis=1)
    near = (dist <= dist.min() + 0.001 + 0.02 * radius) & (dist > 1e-9)
    if not near.any():
        return ""
    ups = rel[near][:, 2] / dist[near]                          # 1: straight above the axis, -1: straight below
    top, bottom = bool(ups.max() > TOP), bool(ups.min() < -TOP)
    if top and bottom:
        return "round"
    if top or bottom:                                           # the cable passes its top (or its bottom) …
        return "over" if top else "under"
    u = rel[near].sum(axis=0)                                   # … else: the middle of where it lies on it
    up = float(u[2]) / (float(np.linalg.norm(u)) or 1.0)
    return "over" if up > 0.5 else "under" if up < -0.5 else "beside"


def pass_word(scene, item, index: int) -> str:
    """Where the cable lies on its contact ``index`` in the pose shown ('over', 'under', 'beside', 'round' or '').
    Worked out from the drawn path, one contact at a time (a list draws only the rows it shows), and kept until
    the path changes."""
    if not 0 <= index < len(item.contacts):
        return ""
    key = (scene.name, paths.index_of(scene, item))
    stamp = (scene.frame_current, round(float(item.length), 7), len(item.contacts), bool(item.enabled))
    hit = _PASSES.get(key)
    if hit is None or hit[0] != stamp:
        if len(_PASSES) > 50:
            _PASSES.clear()
        shape = np.asarray(paths.shape_now(scene, item), dtype=float) if item.enabled else np.zeros((0, 3))
        hit = _PASSES[key] = (stamp, shape, {})
    word = hit[2].get(index)
    if word is None:
        c = item.contacts[index]
        word = ""
        if c.carrier is not None:
            m = np.array(c.carrier.matrix_world, dtype=float)
            axis = m[:3, :3] @ np.array(c.axis, dtype=float)
            word = _where(hit[1], m[:3, :3] @ np.array(c.centre, dtype=float) + m[:3, 3],
                          axis / (np.linalg.norm(axis) or 1.0), paths.radius_of(item, c))
        hit[2][index] = word
    return word


def passes(scene, item) -> list[str]:
    """``pass_word`` for every contact of the cable."""
    return [pass_word(scene, item, i) for i in range(len(item.contacts))]


def end_text(item, end: str) -> tuple[str, bool]:
    """('Start on: WINCH DRUM' | 'End: free, stays with CHUTE' | …, the end has no part)."""
    key = end.lower()
    word = "Start" if key == "a" else "End"
    part = getattr(item, key + "_part")
    wheels = [c for c in item.contacts if c.kind in paths.SHAPING]
    near = wheels[0 if key == "a" else -1].name if wheels else ""
    if item.a_kind == "GROUND":                 # (task 0870b)
        return ("Start: lies on the ground before the machine" if key == "a" else "End: goes into the ground"), False
    if key == "b" and item.b_kind == "SEA":
        return f"End: into the sea from {near}" if near else "End: into the sea", False
    if getattr(item, key + "_kind") == "WHEEL" and near:
        return f"{word}: lies on {near}", False
    if getattr(item, key + "_free_end"):
        on = paths.last_touched(item.contacts, key == "a")
        return f"{word}: free" + (f", stays with {on.name}" if on is not None else ""), False
    if part is None:
        return f"{word}: no part", True
    return f"{word} on: {_name(part)}", False


# ---------------------------------------------------------------------------
# the lists
# ---------------------------------------------------------------------------

class FRESING_UL_cable_riders(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        row.prop(item, "name", text="", emboss=False)
        row.label(text=ut.m(item.length, 1))


class FRESING_UL_cables(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        text, alert = short_status(context.scene, item)
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        row.prop(item, "name", text="", emboss=False, icon=ICON)
        sub = row.row(align=True)                # the name gets the room: only a problem (or "off") is spelled out
        sub.alignment = "RIGHT"
        sub.alert = alert
        if alert:
            sub.label(text=text, icon="ERROR")
        elif text:
            sub.label(text=text)
        else:
            sub.label(text="", icon="CHECKMARK")


class FRESING_UL_cable_contacts(bpy.types.UIList):
    """One line per thing the cable touches: kind, name, Ø at the cable's middle, wrap, over / under, turns."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        split = layout.split(factor=NAME_SHARE, align=True)      # the name keeps its share of the row
        split.label(text=item.name, icon=KIND_ICONS.get(item.kind, "DOT"))
        row = split.row(align=True)
        for text, width in ((diameter_text(data, item), 2.4), (wrap_text(item), 1.6)):
            sub = row.row(align=True)
            sub.ui_units_x = width
            sub.alignment = "RIGHT"
            sub.label(text=text)
        sub = row.row(align=True)
        sub.ui_units_x = 1.8
        sub.label(text="", icon=PASS_ICONS[pass_word(context.scene, data, index)])
        if item.kind in paths.TURNING and item.joint:
            sub.prop(item, "turns", text="")
        else:
            sub.label(text="", icon="BLANK1")


# ---------------------------------------------------------------------------
# the panel
# ---------------------------------------------------------------------------

def _add_buttons(layout, scene, first: bool) -> None:
    """Add cable (bigger while the list is empty: then it is the panel's one action) and, when parts are named
    like a cable, Add all. Grey: the section's one blue button is Build & play."""
    big(layout, "fresing.cable_add", "Add cable", "ADD", BIG if first else MEDIUM)
    big(layout, "fresing.cable_draw", "Draw cable route", "GREASEPENCIL")    # task 0240: no cable in the CAD model
    big(layout, "fresing.lay_window", "Lay line…", "FORCE_VORTEX")          # task 0532e: the stations in a list
    n = found_count(scene)
    if n:
        layout.operator("fresing.cable_add_all", text=f"Add all {n} found by name", icon="VIEWZOOM")


def _speed_from(layout, scene) -> None:
    """The choice Add cable acts on (task 0079): an existing slide joint as the new cable's speed. Drawn right above
    the buttons (the real-app test marks the place of Add cable at the start of ``_add_buttons``)."""
    split_props(layout).prop_search(scene.fresing, "cable_speed", scene.fresing, "joints", text="Speed from")


def let_go_text(frame: int, what: str) -> str:
    """'It stays where it was from frame 231 on': a contact or end let go (task 0082)."""
    return f"{what} stays where it was from frame {frame} on"


def _let_go_row(layout, context, cb, which: str, what: str) -> None:
    """A contact or end let go: from when, and the button that holds it again (task 0082)."""
    frame = paths.let_go_frame(cb, which)
    if frame < 0:
        return
    row = layout.row(align=True)
    wrap(row.column(), context, let_go_text(frame, what), icon="UNLINKED", inset=40)
    op = row.operator("fresing.cable_let_go", text="", icon="LINKED")
    op.which, op.hold = which.upper() if which in ("a", "b") else "", True


def _end_row(layout, context, cb, end: str) -> None:
    """'End on: <part>' with the pipette that fixes the end to a clicked part, for an end on a part the small
    button that makes it a free end again, and the one that lets it go (task 0082)."""
    text, alert = end_text(cb, end)
    row = layout.row(align=True)
    wrap(row.column(), context, text, inset=12 if cb.a_kind == "GROUND" else 88, alert=alert)
    if end == "B" and cb.b_kind == "SEA" or cb.a_kind == "GROUND":       # (set in the folds Into the sea, … the ground)
        return
    op = row.operator("fresing.cable_end", text="", icon="EYEDROPPER")
    op.end, op.free = end, False
    key = end.lower()
    if getattr(cb, key + "_kind") == "FIXED" and not getattr(cb, key + "_free_end"):
        op = row.operator("fresing.cable_end", text="", icon="X")
        op.end, op.free = end, True
    on_drum = end == "A" and cb.a_kind == "SPOOL" and second_end.holder_index(cb) < 0     # (task 0532g)
    if not on_drum and paths.let_go_frame(cb, key) < 0:
        op = row.operator("fresing.cable_let_go", text="", icon="UNLINKED")
        op.which, op.hold = end, False
    _let_go_row(layout, context, cb, key, "The start" if end == "A" else "The end")


def _second_end_row(layout, context, cb) -> None:
    """Task 0532g: a cable off a drum or carousel into the sea: after how many metres its second end comes off."""
    typed = cb.a_off_at >= 0.0
    if second_end.metres_wound(context.scene, cb) <= 0.0 or not (typed or cb.b_kind == "SEA"):
        return
    row = layout.split(factor=0.66, align=True)             # (the words whole at the default panel width)
    row.label(text="The end comes off after" if typed else "Second end: stays on board")
    row = row.row(align=True)
    op = row.operator("fresing.cable_end_off", text=ut.m(cb.a_off_at, 1) if typed else "Set…")
    op.stays = False
    if typed:
        row.operator("fresing.cable_end_off", text="", icon="X").stays = True


def _hold_rows(box, context, cb, index: int) -> None:
    """Task 0532g, in the chosen wheel's box: hold the second end on it; once it does, from where, how far the vessel
    has gone on since, and the tick for that (the same rows in every pose: the panel stays still)."""
    if cb.a_off_at < 0.0 or cb.a_kind != "SPOOL":
        return
    if second_end.holder_index(cb) != index:
        wheels = paths._wheel_indices(cb)
        if wheels and wheels[-1] == index:
            box.operator("fresing.cable_hold_end", text="Hold the end here", icon="PINNED").release = False
        return
    scene = context.scene
    row = box.row(align=True)
    row.label(text=f"Holds the end from {ut.m(cb.contacts[index].holds_at, 1)}", icon="PINNED")
    row.operator("fresing.cable_hold_end", text="", icon="X").release = True
    on = ut.m(second_end.ahead(scene, cb), 1) if second_end.state(scene, cb) == "HELD" else "–"
    box.label(text=f"Vessel goes on: {on}")
    why = second_end.idle_tick(scene, cb)
    row = box.row()
    if why:                                     # (greyed, the reason on its own row: the panel stays still)
        sub = row.row()
        sub.enabled = False
        sub.prop(cb, "lower_ahead", text="Goes on by itself")
        row.label(text=why, icon="INFO")
    else:
        row.prop(cb, "lower_ahead")


def grip_lines(scene, cb, ct) -> dict:
    """The words of a GRIP row (plain data, tested): its tracks, which one closes, the pads' gap now, the tension."""
    from . import grips
    keys = grips.track_keys(ct)
    names = []
    for k in keys:
        tr = grips._track(scene, k)
        names.append(tr.name if tr is not None else "(gone)")
    if len(keys) == 2 and ct.closes in keys:
        closes = names[keys.index(ct.closes)]
    else:
        closes = "both"
    gap = float(ct.gap_cad) - float(cb.diameter)
    pads = (f"Pads closed {ut.mm(gap, 0)} on the Ø {ut.mm(float(cb.diameter), 0)} cable"
            if ct.gap_cad > 0.0 else "Pads: gap not read from the CAD")
    held = ""
    why = "Tension: only for a cable into the sea"
    for name, a, b, h in grips.tensions(scene, cb):
        if name == ct.name:
            held = (f"Holds {ut.like(h * 1000.0, 'force', 1)}: {ut.like(a * 1000.0, 'force', 1)} on the carousel "
                    f"side, {ut.like(b * 1000.0, 'force', 1)} on the sea side")
    if not ct.grips and cb.b_kind == "SEA":
        why = "Tension: this grip does not grip the cable"
    return {"tracks": " and ".join(names) if names else "no tracks", "closes": closes, "pads": pads,
            "tension": held or why, "has_tension": bool(held), "both": closes == "both"}


def _grip_details(box, context, cb, ct) -> None:
    """A GRIP's lines: always the same rows (the panel stays still)."""
    d = grip_lines(context.scene, cb, ct)
    col = box.column(align=True)
    col.label(text=f"Tracks: {d['tracks']}")
    col.label(text=d["pads"])
    row = box.row(align=True)
    row.label(text=f"Closes: {d['closes']}")
    row.operator("fresing.cable_grip_closes", text="Switch side", icon="ARROW_LEFTRIGHT")
    box.prop(ct, "grips", text="Grips the cable")
    sub = box.row()
    sub.enabled = d["has_tension"]
    sub.label(text=d["tension"], icon="BLANK1")
    UF.prop(box, cb, "back_tension", text="Back tension")


def _contact_details(layout, context, cb, index: int) -> None:
    """The chosen contact, under the list: what it is, its numbers, its note."""
    scene = context.scene
    ct = cb.contacts[index]
    box = layout.box()
    box.label(text=ct.name, icon=KIND_ICONS.get(ct.kind, "DOT"))
    where = PASS_SAYS.get(pass_word(scene, cb, index), "")
    wrap(box, context, KIND_SAYS.get(ct.kind, ct.kind) + (f"; {where}" if where else ""), inset=12)
    if ct.kind == "GRIP":
        _grip_details(box, context, cb, ct)
        if ct.note:
            wrap(box, context, ct.note[:1].upper() + ct.note[1:], icon="INFO", inset=12)
        return
    col = box.column(align=True)
    col.label(text=f"{diameter_text(cb, ct, word=True)} at the cable's middle")
    if ct.kind in paths.SHAPING:
        later = paths.reaches_later(ct) and ct.wrap < 1e-6
        col.label(text=f"Wrap {wrap_text(ct)}" + (" – the cable does not reach it here" if later else ""))
    ratio = ratio_text(scene, cb, ct)
    if ct.kind in paths.TURNING and ct.joint:
        col.label(text=f"Turns {ratio}" if ratio and ct.turns else "Stands still")
        wrap(col, context, f"Its joint: {ct.joint}", inset=12)
        box.prop(ct, "turns", text="Turns with the cable")
    elif ct.kind in paths.TURNING:
        col.label(text="Has no joint: it does not turn")
    else:
        col.label(text="Does not turn")
        if ct.kind == "CHUTE" and cb.a_kind != "GROUND":                 # (task 0851e: taken for a chute, but it is a wheel)
            box.operator("fresing.cable_contact_turns", text="It is a sheave: it turns", icon="FILE_REFRESH")
    if ct.kind in paths.LATER_KINDS and cb.a_kind != "GROUND":           # (task 0762: a wheel the cable reaches only later)
        on = paths.reaches_later(ct)
        box.operator("fresing.cable_contact_later", text="Only when the cable reaches it",
                     icon="CHECKBOX_HLT" if on else "CHECKBOX_DEHLT", emboss=False)
    if ct.kind == "SHEAVE" and cb.a_kind != "GROUND":                    # (task 0125: a sheave head that turns to its wire)
        split_props(box).prop_search(ct, "swivel", scene.fresing, "joints", text="Swivel")
    if ct.note:
        gap = ct.note.startswith(GAP_NOTE) or (ct.note.startswith(paths.SHARED) and "ONE groove" not in ct.note)
        wrap(box, context, ct.note[:1].upper() + ct.note[1:], icon="INFO" if gap else "ERROR", inset=12,
             alert=not gap)
    if ct.kind in paths.SHAPING and cb.a_kind != "GROUND":
        _hold_rows(box, context, cb, index)     # (task 0532g)
        if ct.let_go_frame >= 0:                # (task 0082)
            _let_go_row(box, context, cb, str(index), "It")
        else:
            op = box.operator("fresing.cable_let_go", text="Let go here", icon="UNLINKED")
            op.which, op.hold = "", False


SEA_KINDS = {1: "lifts its end off the seabed", 2: "piles up on the seabed", 3: "is too short"}


def bend_lines(b: dict) -> list:
    """[(text, low)] of the sea cable's two bend radii and its MBR (task 0531, owner's pick O1): the tightest chute /
    sheave, the touch-down, the smallest bend it is checked against (said when it is the 10 x Ø default)."""
    from ..core.catenary import MBR_DIAMETERS
    wheel = (f"Bend at '{b['wheel']}': R {U.show('bend', b['wheel_r'])}" if b.get("wheel") else "Bend at the chute: –")
    tdp = (f"Bend at the touch-down: R {U.show('bend', b['tdp_r'])}" if b.get("tdp_r") is not None
           else "Bend at the touch-down: –")
    mbr = f"Smallest bend (MBR) {U.show('bend', b['mbr'])}"
    if b.get("default") and b.get("rope"):      # (task 0768: a wire rope is judged by D/d)
        from ..core import flex_kinds as K
        mbr = (f"Smallest bend {U.show('bend', b['mbr'])} = sheave D/d {K.ROPE_SHEAVE_RATIO:.0f} (a wire rope; "
               f"{K.ROPE_DRUM_RATIO:.0f} on its drum): type the data sheet's")
    elif b.get("default"):
        mbr += f" = {MBR_DIAMETERS:.0f} × Ø, from the diameter: type the data sheet's"
    return [(wheel, bool(b.get("wheel_low"))), (tdp, bool(b.get("tdp_low"))), (mbr, False)]


def _bend_box(body, context, cb, b: dict) -> None:
    """The bend radii (always three lines: the panel stays still); a line under the MBR is red with a warning icon."""
    box = body.box().column(align=True)
    for k, (text, low) in enumerate(bend_lines(b)):
        wrap(box, context, text + ("  – under the MBR" if low else ""), inset=24, alert=low,
             icon="ERROR" if low else ("MOD_CURVE" if k == 0 else "BLANK1"))



def mbr_row(col, cb, text: str) -> None:
    """The cable's smallest bend field; task 0693 (0667 choice 3): 0 means 10 x Ø on deck and in the sea alike, said
    by a quiet "(default)" on the field's own row (the panel stays still)."""
    from . import paths_sea
    row = col.row(align=True)
    UF.prop(row, cb, "mbr", text=text)
    if paths_sea.mbr_default(cb):
        sub = row.row(align=True)
        sub.active = False
        sub.label(text=mbr_default_text(cb))


def mbr_default_text(cb) -> str:
    """The quiet words beside Min. bend 0: '(default)', or a wire rope's '(D/d 20, drum 18)' (task 0768)."""
    from . import paths_sea
    from ..core import flex_kinds as K
    if paths_sea.wire_rope(cb):
        return f"(D/d {K.ROPE_SHEAVE_RATIO:.0f}, drum {K.ROPE_DRUM_RATIO:.0f})"
    return "(default)"

def _tightest_at(label: str) -> str:
    """"at SHEAVE 1", but "in the guide" and "at the top of the guide" as they are (task 0870b)."""
    return label if label.startswith(("at ", "in ", "on ")) else f"at {label}"


def along_view(scene, cb) -> dict:
    """What the fold "Along the cable" shows (task 0532d), as plain data so a test can read it: {"first": (text, low),
    "rows": [(label, bend text, pull text, low)], "pulls": whether the pull column is there, "state": header text}.
    The same rows at every frame of a cable: a station without a number says "–" (the panel stays still)."""
    from . import lay_stations
    info = lay_stations.along_info(cb)
    t = info.get("tightest")
    from ..core import lay_line as _L
    low_now = bool(t) and t.get("r") is not None and bool(_L.under(float(t["r"]),
                                                                   float(t.get("limit") or info.get("mbr") or 0.0)))
    if t and t.get("r") is not None:
        first = (f"Tightest bend: R {U.show('bend', t['r'])} {_tightest_at(t['label'])}"
                 + (f", frame {t['frame']}" if t.get("frame") is not None else ""), low_now)
    else:
        first = ("Tightest bend: – (Build & play to find it)", False)
    row = lay_stations.now(scene, cb)
    pulls = cb.b_kind == "SEA"
    rows = []
    for r in (row["stations"] if row else []):
        bend = U.show("bend", r["r"]) if r["r"] is not None else "–"
        pull = U.show("tension", r["pull"]) if r["pull"] is not None else "–"
        if r["held"] is not None:
            pull += f" (holds {U.show('tension', r['held'])})"
        rows.append((r["label"], bend, pull, bool(r["low"])))
    n = len(info.get("low") or [])
    return {"first": first, "rows": rows, "pulls": pulls, "stations": row["stations"] if row else [],
            "state": along_state(cb)}


def along_state(cb) -> str:
    """The fold's grey header text: how many places are under the MBR ('' when none or not known yet)."""
    from . import lay_stations
    n = len(lay_stations.along_info(cb).get("low") or [])
    return f"{n} under the MBR" if n else ""


def _along_fold(layout, context, cb) -> None:
    """The fold "Along the cable": the tightest bend with its eye and Go to frame, then a row for every place the
    cable bends or is held – bend radius, and the pull when it goes into the sea."""
    from . import cable_mark
    scene = context.scene
    cable_mark.ensure()
    body = fold(layout, "fr_cables_along", "Along the cable", "CURVE_PATH", state=along_state(cb))
    if not body:
        return
    v = along_view(scene, cb)               # (the stations are read only while the fold is open)
    cable_mark.note(cb, v["stations"])
    text, low = v["first"]
    row = body.row(align=True)
    row.prop(cb, "show_tightest", text="", icon="HIDE_OFF" if cb.show_tightest else "HIDE_ON")
    row.operator("fresing.cable_tightest_frame", text="Go to frame", icon="TIME")
    wrap(body, context, text, icon="ERROR" if low else "MOD_CURVE", alert=low)
    col = body.column(align=True)
    for label, bend, pull, red in v["rows"]:
        r = col.row(align=True)
        r.alert = red
        r.label(text=label)
        r.label(text=bend)
        if v["pulls"]:
            r.label(text=pull)
    hint(body, context, "Pulls without friction; the tensioners share the drop evenly." if v["pulls"]
         else "Bends as drawn along the cable; a bend in red is tighter than its smallest bend (MBR).")


def _sea_fold(layout, context, cb) -> None:
    """The fold "Into the sea": the sea end's settings and numbers, then the things fitted on the cable."""
    from . import paths_riders, paths_sea
    scene = context.scene
    sea = cb.b_kind == "SEA"
    body = fold(layout, "fr_cables_sea", "Into the sea" + (" (on)" if sea else ""), "MOD_OCEAN")
    if not body:
        return
    if not sea:
        wrap(body, context, "The cable hangs from its last contact (horn, chute or sheave) down to the seabed and "
             "lies on the seabed behind it", icon="INFO")
        big(body, "fresing.cable_sea_add", "Into the sea", "MOD_OCEAN")
    else:
        from . import sea_settings
        hint(body, context, f"Sea: {sea_settings.state_line(scene)}")      # task 0531: Hs and Tp beside the name
        col = split_props(body)
        col.prop(cb, "sea_mode", text="Touch-down")
        if cb.sea_mode == "TENSION":
            col.prop(cb, "sea_tension", text="Tension (kN)")
            col.prop(cb, "sea_weight", text="Weight (kg/m)")
        else:
            UF.prop(col, cb, "sea_layback", text="Layback")
        UF.prop(col, cb, "sea_depth", text="Water depth")
        UF.prop(col, cb, "sea_laid", text="On seabed")
        col.prop(cb, "sea_speed", text="Vessel speed")
        col.prop(cb, "sea_settle", text="Settles in")       # (task 0125: what is let go sinks onto the seabed)
        mbr_row(col, cb, "Min. bend")
        n = paths_sea.numbers(scene, cb)
        if n:
            if n.get("left"):                   # (task 0082: information, not a problem)
                when = f" at frame {n['left_frame']}" if n.get("left_frame") is not None else ""
                wrap(body, context, f"Hangs from '{n['hang_off']}': it left '{n['left']}'{when}", icon="INFO")
            box = body.box().column(align=True)
            lines = [f"Layback {U.show('layback', n['layback'])}, leaves at {ut.deg(n['angle'], 0)} down",
                     ("Tension at the seabed – kN, at the top – kN" if n["top"] is None or n["bottom"] is None else
                      f"Tension at the seabed {U.show('tension', n['bottom'])}, at the top {U.show('tension', n['top'])}"),
                     f"Hanging {U.show('length', n['hanging'])}, on the seabed {U.show('length', n['laid'])}"]
            if cb.sea_weight <= 0.0:
                lines.append(f"Weight in water {U.show('weight', n['weight'], 0)} (from the Ø)")
            if cb.sea_depth <= 0.0:
                lines.append(f"Water depth {U.show('depth', n['depth'])} (from the sea)")
            if n.get("current"):                # task 0403: the ocean type's current (Custom has none)
                lines.append(n["current"])
            for k, line in enumerate(lines):
                wrap(box, context, line, icon="MOD_OCEAN" if k == 0 else "BLANK1", inset=24)
            _bend_box(body, context, cb, paths_sea.bends(scene, cb, n))
            if n.get("kind", 0) in SEA_KINDS and (n["kind"] != 3 or paths_sea.stretched(n)):
                wrap(body, context, f"The cable {SEA_KINDS[n['kind']]}", icon="ERROR", alert=True)
        gap(body, size=0.5)
        row = body.row(align=True)
        row.operator("fresing.cable_sea_reset", text="Touch-down here", icon="ANCHOR_BOTTOM")
        row.operator("fresing.cable_sea_remove", text="", icon="X")
    # things on the cable
    gap(body, line=True)
    n = len(cb.riders)
    body.label(text=f"Things on the cable ({n})" if n else "Things on the cable", icon="LINKED")
    if n:
        row = body.row()
        row.template_list("FRESING_UL_cable_riders", "", cb, "riders", cb, "riders_index", rows=list_rows(n, 2, 5))
        row.column(align=True).operator("fresing.cable_rider_remove", text="", icon="REMOVE")
    body.operator("fresing.cable_rider_add", text="Put selected on the cable", icon="ADD")
    if 0 <= cb.riders_index < n:
        rd = cb.riders[cb.riders_index]
        col = split_props(body)
        col.prop(rd, "where", text="Place")
        UF.prop(col, rd, "at", text="Place on it")
        body.prop(rd, "flip", text="Turned round")
        wrap(body, context, paths_riders.describe(scene, cb, rd), icon="INFO")


class FRESING_PT_cables(_Panel, bpy.types.Panel):
    bl_label = "Cables and paths"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_model(context)

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        text, alert = counts(context.scene)
        if alert:                               # ("1 warning" with its icon was cut off beside the title:
            n = len(context.scene.fresing.cables)     # how many need a look, red, as Hoses and drag chains says it)
            text = f"{text.split(' ')[0]} of {n}"
        header_status(self.layout, "none" if text == "–" else text, alert=alert, limit=11)

    def draw(self, context):
        FRESING_PT_cables._body(self, context)  # (``self`` may be the frame's stand-in: its layout is the frame's)
        refused = ops_drawn.notice(context.scene)
        if refused:                             # task 0715: the whole refusal, at the bottom (the panel stays still)
            gap(self.layout)
            wrap(self.layout, context, "Draw cable route – " + refused, icon="ERROR", alert=True)
            on, fix = ops_drawn.way_out(context.scene)
            if fix is not None:                 # task 0851e: one click puts it right
                self.layout.operator("fresing.cable_draw_other_side", text=f"Other side of {fix['name']}", icon="ARROW_LEFTRIGHT")
            elif on:
                self.layout.operator("fresing.lay_window", text="Find stations…", icon="VIEWZOOM")

    def _body(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        from . import rebake                    # the re-bake after a sea change runs (task 0160)
        if rebake.running(scene):
            box = layout.box()
            box.label(text=f"Working the cables out again for the new sea: {100.0 * rebake.progress():.0f} %",
                      icon="TIME")
            box.operator("fresing.rebake_cancel", text="Cancel", icon="CANCEL")
            gap(layout)
        steps(layout, context, ["No cable in the CAD model? Press 'Draw cable route': click where it starts, "
                                "each sheave, roller or chute in order, then where it ends (Enter: a free end)",
                                "A cable in the CAD model: click it in the 3D view",
                                "Press 'Add cable': the app reads what it runs over and makes all of that "
                                "turn with it",
                                "Cables a driving machine lays into the ground: open the fold From / into the ground",
                              f"Give it a speed: in {where('animation')} add the step 'Run motor', speed in "
                                "m/min, then press Build & play"],
              key="fr_how_cables", used=bool(len(s.cables)))
        gap(layout)
        if not len(s.cables):
            _speed_from(layout, scene)
            _add_buttons(layout, scene, first=True)
            gap(layout)
            ui_paths_ground.ground_fold(layout, context, None)
            return

        # -- the list
        row = layout.row()
        row.template_list("FRESING_UL_cables", "", s, "cables", s, "cables_index", rows=list_rows(len(s.cables), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.cable_remove", text="", icon="REMOVE")
        col.operator("fresing.cable_select", text="", icon="RESTRICT_SELECT_OFF")
        gap(layout)
        _speed_from(layout, scene)
        _add_buttons(layout, scene, first=False)

        # -- the chosen one
        cb = paths.active(scene)
        if cb is None:
            return
        ground = cb.a_kind == "GROUND"          # (task 0870b: its machine gives it its speed, no sea, no loose ends)
        gap(layout)
        wrap(layout, context, paths.label(cb), icon=ICON)
        text, level = paths.status(scene, cb)
        if level == "OFF":
            wrap(layout, context, "Off: it shows as in the CAD file and nothing turns with it. Tick it in the list "
                 "to switch it on.", icon="INFO")
        elif level in ALERT:
            wrap(layout, context, f"Cable {text}" if level == "WARN" and not text.startswith("its ")
                 else f"Cable: {text}", icon="ERROR", alert=True)
        else:
            wrap(layout, context, text[:1].upper() + text[1:], icon=LEVEL_ICONS[level])

        # -- its speed
        if cb.joint and joints.find(scene, cb.joint) is not None and not ground:
            gap(layout)
            wrap(layout, context, f"Cable speed: joint '{cb.joint}'", icon="FORCE_VORTEX")
            layout.prop(cb, "keep_tight", text="Winch keeps it tight")
            skipped = paths.tight_skipped(scene, cb)
            if skipped:                         # (task 0082)
                wrap(layout, context, f"Not kept tight: {skipped}", icon="ERROR", alert=True)
            if cb.keep_tight and not skipped:
                wrap(layout, context, f"The winch pays out {ut.m(paths.tight_payout(scene, cb), 2)} now: as much as the "
                     "moving sheaves need", icon="BLANK1")
            else:
                wrap(layout, context, f"Animate it in {where('animation')} with the step Run motor: speed in m/min",
                     icon="BLANK1")
                layout.operator("fresing.cable_motor_step", text="Add a Run motor step", icon="ADD")

        # -- its kind, colour and size (task 0243), its look
        gap(layout)
        from .ui_flex import draw_kind
        draw_kind(layout, context, cb)
        gap(layout, size=0.5)
        col = split_props(layout)
        col.prop(cb, "look", text="Look")
        if cb.look == "POWER":
            col.prop(cb, "pitch", text="Stripe distance")
            col.prop(cb, "angle", text="Stripe angle")
            col.prop(cb, "stripe", text="Stripe width")
        elif cb.look == "ROPE":
            col.prop(cb, "pitch", text="Lay length")
        elif cb.look == "SERVED":                  # (task 0158)
            col.prop(cb, "band_style", text="Marker lines")
            col.prop(cb, "pitch", text="Pitch (one turn)" if cb.band_style == "SPIRAL" else "Ring distance")
            if cb.band_style == "SPIRAL":
                col.prop(cb, "band_hand", text="Hand")
            col.prop(cb, "band_count", text="Lines")
            col.prop(cb, "band_width", text="Band width")
            if cb.band_count == "PAIR":
                col.prop(cb, "band_gap", text="Band gap")
            col.prop(cb, "band_color", text="Band colour")
            col.prop(cb, "band_wear", text="Paint wear")
            body = fold(layout, "fr_cables_yarn", "Yarn", "TEXTURE")
            if body:
                col = split_props(body)
                col.prop(cb, "yarn_pitch", text="Yarn pitch")
                col.prop(cb, "yarn_angle", text="Lay angle")
                col.prop(cb, "yarn_color", text="Yarn colour")
                col.prop(cb, "wear", text="Wear")
        if ground:
            pass
        elif cb.drawn:                          # task 0240: drawn by clicking – the CAD part it may replace
            from .ui_flex import _replaces_rows
            _replaces_rows(layout, context, cb, "CABLE")
        else:
            layout.operator("fresing.cable_read", text="From CAD cable again", icon="FILE_REFRESH")

        # -- what it touches
        gap(layout)
        n = len(cb.contacts)
        layout.label(text=f"What it touches ({n})" if n else "What it touches", icon="LINKED")
        # (the list has the whole width – its rows hold a name and four columns – so its buttons sit under it)
        layout.template_list("FRESING_UL_cable_contacts", "", cb, "contacts", cb, "contacts_index",
                             rows=list_rows(n, 3, 8))
        row = layout.row(align=True)
        row.operator("fresing.cable_contact_add", text="Add", icon="ADD")
        row.operator("fresing.cable_contact_remove", text="Remove", icon="REMOVE")
        row.operator("fresing.cable_contact_flip", text="Flip side")
        row.operator("fresing.cable_contact_up", text="", icon="TRIA_UP")           # (task 0851e: the order it runs in)
        row.operator("fresing.cable_contact_down", text="", icon="TRIA_DOWN")
        if cb.a_off_at >= 0.0 and cb.a_kind == "SPOOL":     # (task 0532g: the quadrant)
            layout.operator("fresing.cable_wheel_later", text="Add a wheel it reaches later", icon="ADD")
        _item, index = ops_paths.chosen_contact(context)
        if index >= 0:
            _contact_details(layout, context, cb, index)
        gap(layout)
        _end_row(layout, context, cb, "A")
        _second_end_row(layout, context, cb)
        _end_row(layout, context, cb, "B")

        # -- into the sea, things on the cable (task 0081); from the ground, into the ground (task 0870b)
        gap(layout)
        if not ground:
            _sea_fold(layout, context, cb)
        ui_paths_ground.ground_fold(layout, context, cb)
        gap(layout)
        _along_fold(layout, context, cb)

        # -- rarely changed
        body = fold(layout, "fr_cables_more", "More", "PREFERENCES")
        if body:
            col = split_props(body)                 # (labels of up to 15 letters fit beside their field)
            col.prop(cb, "diameter", text="Diameter")
            mbr_row(col, cb, "Min. bend (MBR)")     # task 0551h: the one field
            if cb.a_free_end:
                UF.prop(col, cb, "a_free", text="Free at start")
            if cb.b_free_end and cb.b_kind != "SEA":
                UF.prop(col, cb, "b_free", text="Free at end")
            if ground:
                return
            col = body.column(align=True)
            col.prop(cb, "reverse", text="Runs the other way")
            col.prop(cb, "still", text="Stays as drawn")


PANELS = (FRESING_PT_cables,)
CLASSES = (FRESING_UL_cables, FRESING_UL_cable_contacts, FRESING_UL_cable_riders) + PANELS
