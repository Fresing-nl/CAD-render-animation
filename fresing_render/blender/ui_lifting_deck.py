"""8 Lifting plan > Equipment: a crane on a ship's deck (task 0858b) – what it stands on, where its boom points, the wave height
its chart is read for, its winch at sea (task 0858d), the slew range and no-go areas, its winch, an A-frame's ticks. The rows stay where they are: the slew's
line turns red, it is never added."""

from __future__ import annotations

from ..core import lifting_deck as D
from ..core import lifting_reach as LR
from ..core import units_text as ut
from . import lifting, lifting_deck as LDK, winch_sea as LS
from .ui import fold, gap, hint, split_props, wrap


def draw(layout, context, scene, c) -> None:
    try:
        rig = lifting.rig_of(c)
        o = LDK.on(scene, c)
    except (LR.ReachError, RuntimeError):
        return                                  # (its file is gone: said above)
    gap(layout)
    layout.label(text=f"Stands on: {o.name}" + (" (part of its model)" if c.in_ship else ""), icon="SNAP_FACE")
    row = layout.row()
    why = LDK.state(scene, c)
    row.alert = bool(why)
    row.label(text=f"{ut.deg(D.turn(LDK.angle(scene, c)))}: {why}" if why else LDK.words(scene, c), icon="ERROR" if why else "DRIVER_ROTATIONAL_DIFFERENCE")
    frame = getattr(rig, "frame", False)
    if frame:
        layout.prop(c, "hold")
        layout.prop(c, "tilting")
    _waves(layout, scene, c)
    if o.key != LDK.GROUND:
        _at_sea(layout, context, scene, c)
        _limits(layout, context, c)
    if not frame:
        _areas(layout, context, scene, c)
    _winch(layout, context, c)


def _waves(layout, scene, c) -> None:
    hs = LR.wave_heights(lifting.charts_of(c))
    if not hs:
        return
    split_props(layout).prop(c, "hs", text="Waves, Hs")
    row = layout.row(align=True)
    op = row.operator("fresing.lifting_setup_value", text="None", depress=c.hs <= 0.0)
    op.key, op.value = "hs", 0.0
    for v in hs[:6]:
        op = row.operator("fresing.lifting_setup_value", text=ut.dist(v), depress=abs(v - c.hs) < 1e-6)
        op.key, op.value = "hs", v
    from . import lifting_ship_rows as SHIP
    st = SHIP.stand(scene, c)                       # task 0858e: the sea of the scene, beside the chart's own
    if st is not None and not st.why:
        s = SHIP.sea(scene, st.ship)
        near = min(hs, key=lambda v: abs(v - s.hs))
        op = layout.operator("fresing.lifting_setup_value", text=f"As the sea of the scene: {ut.dist(s.hs, 1)}", icon="MOD_OCEAN")
        op.key, op.value = "hs", near if abs(near - s.hs) <= SHIP.SAME_SEA else s.hs


def _limits(layout, context, c) -> None:
    """Task 0858e: what this lift allows, for the ship's rows of the checks."""
    from . import lifting_ship_rows as SHIP
    miss = SHIP.missing_limits(c)
    body = fold(layout, "fr_lifting_sea_limits", "Limits at sea", icon="MOD_OCEAN", closed=True,
                state="not all entered" if miss else "")
    if body is None:
        return
    col = split_props(body)
    col.prop(c, "sea_allowed", text="Hook may move ±")
    col.prop(c, "sea_daf", text="Dynamic factor")
    col.prop(c, "sea_stiffness", text="Stiffness, t/m")
    hint(body, context, (f"Not entered: {', '.join(miss)} – those rows of the checks stay grey." if miss else
                         "All are entered.") + " They come from the engineer who plans the lift.")


def _at_sea(layout, context, scene, c) -> None:
    """Task 0858d: what the winch does against the ship's motion. The same rows for every mode, so that nothing moves."""
    layout.label(text="Winch at sea:")
    row = layout.row(align=True)
    for key, word, _tip, _n in LS.MODES:
        one = row.row(align=True)
        one.active = not LS.refusal(scene, c, key) or c.sea_mode == key
        one.operator("fresing.lifting_sea_mode", text="Tension" if key == "TENSION" else word,
                     depress=c.sea_mode == key).mode = key
    row = layout.row(align=True)
    row.label(text="Holds still against:")
    row.operator_menu_enum("fresing.lifting_sea_against", "deck", text=LS.against(scene, c)[1])
    text, bad = LS.line(scene, c)
    text += "" if text.endswith("…") else "."
    if bad:
        wrap(layout, context, text)
    else:
        hint(layout, context, text)


def _areas(layout, context, scene, c) -> None:
    moved = LDK.moved_ship(scene, c)
    body = fold(layout, "fr_lifting_areas", "Slew and no-go areas", icon="CON_ROTLIMIT", closed=True,
                state="check" if moved else D.short_state(LDK.slewing(c)))
    if body is None:
        return
    if moved:
        wrap(body, context, moved + ".", icon="ERROR", alert=True)
        body.operator("fresing.lifting_areas_keep", icon="CHECKMARK")
    on_ship = LDK.on(scene, c).stern_yaw is not None
    hint(body, context, "0° = to the stern, 90° = to starboard, 180° = to the bow, 270° = to port." if on_ship else
         "0° = where the boom points with the slew at 0. On a vessel 0° is to the stern.")
    body.operator("fresing.lifting_areas_propose", icon="VIEWZOOM")
    body.prop(c, "use_range", text="Slew range")
    row = body.row(align=True)
    row.active = c.use_range
    row.prop(c, "range_first", text="From")
    row.prop(c, "range_last", text="To")
    for i, a in enumerate(c.areas):
        col = body.column(align=True)
        row = col.row(align=True)
        row.prop(a, "name", text="", icon="CANCEL")
        row.operator("fresing.lifting_area_remove", text="", icon="X").index = i
        row = col.row(align=True)
        row.prop(a, "first", text="From")
        row.prop(a, "last", text="To")
    body.operator("fresing.lifting_area_add", icon="ADD")
    hint(body, context, "Nothing is blocked: the boom's line, its slider and a Move joint step turn red. Drawn at the boom's foot "
                        "with Clearance & zones > On the ground.")


def _winch(layout, context, c) -> None:
    from . import lifting_rope
    falls = lifting_rope.falls_of(lifting.item_at(lifting.path_of(c)).data)
    miss = LDK.unknown(c.winch, falls)
    body = fold(layout, "fr_lifting_winch", "Winch and leads", icon="MOD_SCREW", closed=True,
                state="not all known" if miss else "")
    if body is not None:
        winch_fields(body, context, c.winch, falls)


def winch_fields(layout, context, w, falls: int) -> None:
    """The winch's numbers, as the panel and the set-up's Winch step show them."""
    col = split_props(layout)
    col.prop(w, "speed", text="Rope speed")
    col.prop(w, "accel", text="Acceleration")
    row = layout.row(align=True)
    row.prop(w, "delay_known", text="Reaction time")
    sub = row.row(align=True)
    sub.active = w.delay_known
    sub.prop(w, "delay", text="")
    layout.label(text=f"Falls: {falls}. Modes besides Off:")
    layout.column(align=True).prop(w, "modes", expand=True)
    col = split_props(layout)
    col.prop(w, "unit_stroke", text="Passive: stroke")
    col.prop(w, "unit_period", text="Own period")
    col.prop(w, "unit_min", text="Load from, t")
    col.prop(w, "unit_max", text="Load to, t")
    col = split_props(layout)
    col.prop(w, "off_lead", text="Off-lead limit")
    col.prop(w, "side_lead", text="Side-lead limit")
    hint(layout, context, (LDK.unknown(w, falls) or "All numbers are entered") + ".")
