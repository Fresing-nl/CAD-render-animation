"""Side panel: 6 Animation > Clash check (task 0065). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import clash as core
from . import clash
from .ui import (BIG, MEDIUM, _has_model, _Panel, big, fold, gap, header_status, hint, list_rows, missing, split_props,
                 steps, wrap)


_ICON = {"CLASH": "ERROR", "NEAR": "INFO", "MODEL": "MOD_BOOLEAN"}


class _Rows:
    """A list of the check's rows: the clashes and near misses, or (``model``) the overlaps in the model itself (task
    0378). A mixin: subclassing a registered Blender class breaks it (CLAUDE.md section 8)."""
    model = False

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        if item.kind == "MODEL" and item.pairs > 1 and not data.model_every:     # task 0425: a group of pairs
            row.label(text=f"{core.group_name(item.label_a)} × {core.group_name(item.label_b)}: {item.pairs} pairs",
                      icon=_ICON["MODEL"])
        else:
            row.label(text=f"{item.label_a} × {item.label_b}", icon=_ICON.get(item.kind, "ERROR"))
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if item.kind == "MODEL":
            sub.label(text=core.mm(item.depth))
            return
        frames = str(item.frame_from) if item.frame_to <= item.frame_from else f"{item.frame_from}–{item.frame_to}"
        sub.label(text=f"{frames} · {core.mm(item.depth)}")

    def filter_items(self, context, data, propname):
        rows = getattr(data, propname)
        kinds = [0] * len(rows)
        rows.foreach_get("kind", kinds)
        model = 2                                       # the enum's third item: MODEL
        heads = [1] * len(rows)
        if self.model and not data.model_every:         # task 0425: one row per group of pairs
            rows.foreach_get("pairs", heads)
        flt = [self.bitflag_filter_item if (k == model) == self.model and h else 0 for k, h in zip(kinds, heads)]
        return flt, []


def _same_group(x, r) -> bool:
    """Two model rows of the same pair of part names (task 0425)."""
    return ({core.group_name(x.label_a), core.group_name(x.label_b)}
            == {core.group_name(r.label_a), core.group_name(r.label_b)})


class FRESING_UL_clashes(_Rows, bpy.types.UIList):
    """The clashes and near misses."""
    model = False


class FRESING_UL_clash_model(_Rows, bpy.types.UIList):
    """Task 0378: the overlaps in the model itself (parts that stand still against each other)."""
    model = True


class FRESING_PT_clash(_Panel, bpy.types.Panel):
    bl_label = "Clash check"
    bl_parent_id = "FRESING_PT_animation"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_model(context)

    def draw_header(self, context):
        self.layout.label(icon="MOD_PHYSICS")

    def draw_header_preset(self, context):
        rt = clash.runtime(context.scene)
        if rt.get("running"):
            header_status(self.layout, f"{rt.get('progress', 0.0) * 100:.0f}%")
            return
        st = clash.state(context.scene)                 # short: the title and the state share one row
        if st["clashes"]:
            header_status(self.layout, core.plural(st["clashes"], "clash"), alert=True)
        elif st["checked"]:
            header_status(self.layout, core.plural(st["near"], "near miss") if st["near"] else "no clashes",
                          limit=16)
        else:
            header_status(self.layout, "not checked")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        c = clash.settings(scene)
        st = clash.state(scene)
        rt = clash.runtime(scene)
        steps(layout, context, ["Build the animation: Build & play (top left)",
                                "Check for clashes: parts that run into each other are listed",
                                "Click a row: the view goes there and shows both parts red"],
              key="fr_how_clash", used=bool(st["built"] or c.checked))
        gap(layout)
        if not st["built"] and not rt.get("running"):   # nothing to check yet: one line and the button that gets it
            op = missing(layout, context, "No built animation to check yet.", op="fresing.anim_build",
                         op_text="Build & play", op_icon="PLAY")
            op.play = True
            return

        # -- what counts
        col = split_props(layout)
        col.prop(c, "depth", text="Clash depth")
        layout.prop(c, "use_near", text="Warn about near misses")
        if c.use_near:
            col = split_props(layout)
            col.prop(c, "near_distance", text="Closer than")
        layout.prop(c, "check_hoses", text="Check hoses")
        layout.prop(c, "model_overlaps", text="Overlaps in the model itself")

        # -- the check
        gap(layout)
        if rt.get("running"):
            row = layout.row(align=True)
            row.scale_y = MEDIUM
            row.label(text=f"Checking … {rt.get('progress', 0.0) * 100:.0f}%", icon="SORTTIME")
            row.operator("fresing.clash_cancel", text="Cancel", icon="CANCEL")
            return
        from . import animation                    # task 0422 (0456 row 4): a step changed since the Build
        big(layout, "fresing.clash_check", "Check as built before your change" if animation.is_stale(scene)
            else "Check for clashes", "VIEWZOOM", BIG)

        from . import pattern                      # task 0798: light copies have no parts of their own to check
        note = pattern.left_out_line(scene, "the check") if pattern.has_light(scene) else ""
        if note:
            hint(layout, context, note)

        # -- the result
        if st["stale"]:
            wrap(layout, context, "Not checked since the last Build: check again", icon="INFO")
            return
        if not st["checked"]:
            return
        gap(layout)
        what = f"'{c.anim}': "
        if st["clashes"]:
            what += f"{core.plural(st['clashes'], 'clash')}, click one to see it"
        elif st["near"]:
            what += f"no clashes, {core.plural(st['near'], 'near miss')}"
        else:
            what += "no clashes"
        wrap(layout, context, f"{what} (checked in {c.seconds:.1f} s)",
             icon="ERROR" if st["clashes"] else "CHECKMARK", alert=bool(st["clashes"]))
        if not c.rows:
            return
        n_model = sum(1 for r in c.rows if r.kind == "MODEL")
        n_groups = sum(1 for r in c.rows if r.kind == "MODEL" and r.pairs)
        n_motion = len(c.rows) - n_model
        if n_motion:
            gap(layout)
            layout.template_list("FRESING_UL_clashes", "", c, "rows", c, "rows_index",
                                 rows=list_rows(n_motion, 3, 8))
        if n_motion < st["clashes"] + st["near"]:
            layout.label(text=f"The first {n_motion} are listed (deepest first)")
        if n_model or st["model"]:
            # task 0378: parts that stand still against each other, drawn into each other – a fold that hides them
            gap(layout)
            body = fold(layout, "fresing_clash_model", "In the model itself", state=str(st["model"]))
            if body is not None:
                wrap(body, context, "Parts that never move against each other but are drawn into each other in "
                                    "the CAD model: not a motion clash", icon="INFO")
                body.prop(c, "model_every", text="Every pair")
                body.template_list("FRESING_UL_clash_model", "", c, "rows", c, "rows_index",
                                   rows=list_rows(n_model if c.model_every else n_groups, 3, 8))
                if n_model < st["model"]:
                    body.label(text=f"The first {n_model} are listed (deepest first)")
        if 0 <= c.rows_index < len(c.rows):
            r = c.rows[c.rows_index]
            box = layout.box()
            wrap(box, context, f"{r.label_a} × {r.label_b}", icon=_ICON.get(r.kind, "ERROR"))
            frames = (f"frame {r.frame_from}" if r.frame_to <= r.frame_from
                      else f"frames {r.frame_from}–{r.frame_to}")
            at = f"{r.deep:.0f}" if abs(r.deep - round(r.deep)) < 1e-6 else f"{r.deep:.2f}"
            if r.kind == "MODEL" and r.pairs > 1 and not c.model_every:
                same = [x.depth for x in c.rows if x.kind == "MODEL" and _same_group(x, r)]
                wrap(box, context, f"{r.pairs} pairs of these parts are drawn into each other in the model itself, "
                                   f"{core.mm(min(same))}–{core.mm(max(same))}. Shown: the deepest pair", inset=12)
            elif r.kind == "MODEL":
                wrap(box, context, f"Drawn {core.mm(r.depth)} into each other in the model itself (they stand still "
                                   f"against each other)", inset=12)
            elif r.kind == "NEAR":
                wrap(box, context, f"Closer than {core.mm(c.near_distance)} in {frames}: {core.mm(r.depth)} apart "
                                   f"at frame {at}", inset=12)
            else:
                wrap(box, context, f"Into each other in {frames}, deepest {core.mm(r.depth)} at frame {at}",
                     inset=12)
            row = box.row(align=True)
            row.operator("fresing.clash_show", text="Show again", icon="ZOOM_SELECTED").index = c.rows_index
            row.operator("fresing.clash_red_off", text="No red", icon="HIDE_ON")
        gap(layout)
        body = fold(layout, "fresing_clash_more", "More")
        if body is not None:
            body.operator("fresing.clash_clear", text="Clear the result", icon="TRASH")


CLASSES = (FRESING_UL_clashes, FRESING_UL_clash_model, FRESING_PT_clash)
