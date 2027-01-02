"""Operators for structure, looks (groups, rules, schemes) and rendering."""

from __future__ import annotations

import os
import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ExportHelper, ImportHelper

from ..core import render_time
from ..core import rules as R
from ..core.template import GroupLook, Scheme, Template
from ..core.view_colours import OLDER
from ..core.words import plural, verb
from . import build, cameras, last_picture, logic, render, ui_header, world
from ..core import units_text as ut

# =============================================================================
# Structure
# =============================================================================


def _active_tree_obj(context):
    s = context.scene.fresing
    if 0 <= s.tree_index < len(s.tree):
        return s.tree[s.tree_index].obj
    return None


class FRESING_OT_tree_refresh(bpy.types.Operator):
    """Build the list again from the model (when it no longer matches what is in the view)"""

    bl_idname = "fresing.tree_refresh"
    bl_label = "Refresh"

    def execute(self, context):
        logic.rebuild_tree(context.scene)
        return {"FINISHED"}


class FRESING_OT_select_subassembly(bpy.types.Operator):
    """Select a subassembly with all its parts"""

    bl_idname = "fresing.select_subassembly"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Select subassembly"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})
    extend: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})

    def execute(self, context):
        ob = bpy.data.objects.get(self.name) if self.name else _active_tree_obj(context)
        if ob is None:
            return {"CANCELLED"}
        if not self.extend:
            for o in context.selected_objects:
                o.select_set(False)
        for d in [ob] + logic.descendants(ob, logic.Tree(context.scene)):
            if d.visible_get() and not d.hide_select:
                d.select_set(True)
        try:
            ob.select_set(True)
        except RuntimeError:
            pass
        context.view_layer.objects.active = ob
        return {"FINISHED"}


class FRESING_OT_toggle_lock(bpy.types.Operator):
    """Locked: it moves only with the subassembly it is in. Unlocked: G moves it and R turns it on its own (the
    right-click menu's Unlock so it can move does the same). Click to switch"""

    bl_idname = "fresing.toggle_lock"
    bl_label = "Lock / unlock subassembly"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        ob = bpy.data.objects.get(self.name)
        if ob is None:
            return {"CANCELLED"}
        logic.set_locked(ob, not ob.get(build.PROP_LOCKED, True))
        return {"FINISHED"}


def _take_build_off(self, context) -> None:
    """Showing or hiding parts after Build (task 0162): the built keys would still show or hide them as they were,
    so the built animation is taken off first (as other changes after Build do); the owner builds again."""
    from . import animation
    if animation.has_keys(context.scene):
        animation.clear_keys(context.scene)
        msg = "The built animation was taken off (it still showed the parts as before): Build again"
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)


class FRESING_OT_toggle_hide(bpy.types.Operator):
    """Show or hide a subassembly (also in renders). After Build it takes the built animation off: Build again"""

    bl_idname = "fresing.toggle_hide"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Show / hide"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        ob = bpy.data.objects.get(self.name)
        if ob is None:
            return {"CANCELLED"}
        hide = not logic.is_hidden(ob)
        _take_build_off(self, context)
        logic.set_hidden(ob, hide)
        context.scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_hide_selected(bpy.types.Operator):
    """Hide the selected parts (also in renders). Use Show all to bring them back. After Build it takes the built
    animation off: Build again"""

    bl_idname = "fresing.hide_selected"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Hide selected"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sel = list(context.selected_objects)
        _take_build_off(self, context)
        tree = logic.cached_tree(context.scene)          # task 0875b: a click just before has it already
        logic.set_hidden_many([ob for ob in sel if ob.get(build.PROP_KIND) in build.MODEL_KINDS], True, tree)
        context.scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_show_all(bpy.types.Operator):
    """Show every hidden part again (parts removed with Clean-up stay hidden). After Build it takes the built
    animation off: Build again"""

    bl_idname = "fresing.show_all"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Show all"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        _take_build_off(self, context)
        from .tree import ISO_HIDDEN
        logic.show_every(context.scene)
        for ob in context.scene.objects:
            if ISO_HIDDEN in ob:
                del ob[ISO_HIDDEN]
        context.scene.fresing.isolated = ""
        context.scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_exclude_selected(bpy.types.Operator):
    """Removes the selected parts from the view and from every render (inside parts, hidden screws). They
    stay in the project: Restore all brings them back"""

    bl_idname = "fresing.exclude_selected"
    bl_label = "Remove for good"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        n = logic.exclude([ob for ob in context.selected_objects if ob.get(build.PROP_KIND) in build.MODEL_KINDS], True)
        self.report({"INFO"}, f"Removed {plural(n, 'part')} (Restore all brings {verb(n, 'it', 'them')} back)")
        context.scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_restore_excluded(bpy.types.Operator):
    """Brings back every part removed with Remove selected"""

    bl_idname = "fresing.restore_excluded"
    bl_label = "Restore removed parts"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        n = logic.restore_excluded(context.scene)
        from . import lifting_hook_choice
        lifting_hook_choice.show_all(context.scene)              # a loader crane's hook that is not in use stays away
        self.report({"INFO"}, f"Restored {plural(n, 'part')}")
        context.scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_select_small(bpy.types.Operator):
    """Selects every part smaller than Max size, so you can check them. Then press Remove selected"""

    bl_idname = "fresing.select_small"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Select small parts"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        for o in context.selected_objects:
            o.select_set(False)
        objs = logic.small_parts(context.scene, s.small_part_mm)
        for ob in objs:
            if ob.visible_get():
                ob.select_set(True)
        self.report({"INFO"}, f"{plural(len(objs), 'part')} smaller than {ut.mm(s.small_part_mm / 1000.0, 1, trim=True)}")
        return {"FINISHED"}


# =============================================================================
# Looks: groups, rules, schemes, templates
# =============================================================================


class FRESING_OT_apply_rules(bpy.types.Operator):
    """Sorts every part into a material group with the rules of the project's rule set. Parts you put in a
    group by hand stay there"""

    bl_idname = "fresing.apply_rules"
    bl_label = "Sort parts"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        res = logic.apply_rules(context.scene)
        msg = f"{plural(res['parts'], 'part')} in {plural(res['groups'], 'group')}, {res['unmatched']} unsorted"
        if res.get("kept_own"):                      # task 0526
            msg += f", {plural(res['kept_own'], 'part')} kept their own material"
        sort_note(context.scene, msg)
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_let_group_set(bpy.types.Operator):
    """Gives up the material you made yourself in Blender on the selected parts: they get their group's look, and Sort
    parts sets them like any other part"""

    bl_idname = "fresing.let_group_set"
    bl_label = "Let Sort parts set it"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from . import materials
        objs = list(context.selected_objects)
        if context.active_object is not None and context.active_object not in objs:
            objs.append(context.active_object)
        s = context.scene.fresing
        mats = {}
        n = 0
        for ob in objs:
            if ob.get(build.PROP_KIND) != "part" or materials.own_material_of(ob) is None:
                continue
            g = s.groups.get(ob.get(build.PROP_GROUP, ""))
            if g is None:
                continue
            mat = mats.get(g.name) or mats.setdefault(g.name, materials.group_material(g))
            n += materials.let_group_set(ob, mat)
        if not n:
            self.report({"INFO"}, "No selected part has a material of its own")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{plural(n, 'part')} now {verb(n, 'follows', 'follow')} the group's look")
        return {"FINISHED"}


class FRESING_OT_group_add(bpy.types.Operator):
    """Add a new, empty material group. Then give it a name and a material, and put parts in it
    (Put selected in, or Find & sort parts)"""

    bl_idname = "fresing.group_add"
    fr_form = "window"
    bl_label = "New group"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", default="New group")

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=340, height=150, title="New group", confirm="Add",
                                icon="ADD")

    def execute(self, context):
        s = context.scene.fresing
        name = self.name.strip() or "New group"
        base, i = name, 2
        while s.groups.get(name):
            name = f"{base} {i}"
            i += 1
        logic.ensure_group(s, name)
        s.groups_index = len(s.groups) - 1
        return {"FINISHED"}


class FRESING_OT_group_remove(bpy.types.Operator):
    """Remove the material group; its parts are sorted again by the rules"""

    bl_idname = "fresing.group_remove"
    bl_label = "Remove group"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if not (0 <= s.groups_index < len(s.groups)):
            return {"CANCELLED"}
        name = s.groups[s.groups_index].name
        for ob in build.iter_parts(context.scene):
            if ob.get("fr_group_manual") == name:
                del ob["fr_group_manual"]
        from . import faces
        faces.forget_group(name)
        s.groups.remove(s.groups_index)
        s.groups_index = max(0, s.groups_index - 1)
        logic.apply_rules(context.scene)
        if s.groups.get(name) is not None:
            self.report({"WARNING"}, f"'{name}' came back: a sorting rule still puts parts in it. "
                                     "Switch that rule off or change its group")
        return {"FINISHED"}


class FRESING_OT_group_select(bpy.types.Operator):
    """Selects every part of this group in the view, so you see where they are"""

    bl_idname = "fresing.group_select"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Select parts"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if not (0 <= s.groups_index < len(s.groups)):
            return {"CANCELLED"}
        for o in context.selected_objects:
            o.select_set(False)
        objs = logic.parts_in_group(context.scene, s.groups[s.groups_index].name)
        last = None
        for ob in objs:
            if ob.visible_get():
                ob.select_set(True)
                last = ob
        if last:
            from . import handlers
            handlers.ignore_next(last)          # keep exactly the group selected
            context.view_layer.objects.active = last
        self.report({"INFO"}, plural(len(objs), "part"))
        return {"FINISHED"}


def _selected_group_parts(context):
    """Walk each selected branch once, even when the selection includes its children."""
    tree = logic.Tree(context.scene)
    seen = set()
    for ob in context.selected_objects:
        stack = [ob]
        while stack:
            part = stack.pop()
            if part in seen:
                continue
            seen.add(part)
            if part.get(build.PROP_KIND) == "part" and part.type == "MESH":
                yield part
            stack.extend(tree.children(part))


class FRESING_OT_group_assign(bpy.types.Operator):
    """Puts the parts selected in the view in this group, whatever the rules say. Back to the rules undoes
    that"""

    bl_idname = "fresing.group_assign"
    bl_label = "Assign selected"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if not (0 <= s.groups_index < len(s.groups)):
            return {"CANCELLED"}
        group = s.groups[s.groups_index].name
        n = 0
        for part in _selected_group_parts(context):
            part["fr_group_manual"] = group
            n += 1
        logic.apply_rules(context.scene)
        self.report({"INFO"}, f"{plural(n, 'part')} put in {group}")
        return {"FINISHED"}


class FRESING_OT_group_unassign(bpy.types.Operator):
    """The rules decide again for the parts selected in the view (undoes Put selected in and Move selected
    to group)"""

    bl_idname = "fresing.group_unassign"
    bl_label = "Back to rules"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        n = 0
        for part in _selected_group_parts(context):
            if "fr_group_manual" in part:
                del part["fr_group_manual"]
                n += 1
        logic.apply_rules(context.scene)
        self.report({"INFO"}, f"{plural(n, 'part')} {verb(n, 'follows', 'follow')} the rules again")
        return {"FINISHED"}


class FRESING_OT_rule_add(bpy.types.Operator):
    """Adds a sorting rule at the top of the list, for the group selected in Material groups"""

    bl_idname = "fresing.rule_add"
    bl_label = "Add rule"
    bl_options = {"REGISTER", "UNDO"}

    from_selection: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if not properties.from_selection:
            return ("Adds a rule at the top of the list (so it wins) that puts parts in the group selected in "
                    "Material groups. Set what it looks for below, then press Sort parts into groups")
        ob = getattr(context, "active_object", None)
        name = ob.get(build.PROP_NAME, ob.name) if ob is not None and ob.get(build.PROP_KIND) == "part" else ""
        what = f"'Part name contains {name}'" if name else "'Part name contains <the name of the part you clicked>'"
        return (f"Adds the rule {what} at the top of the list, for the group selected in Material groups. "
                "Change it below, then press Sort parts into groups")

    def execute(self, context):
        s = context.scene.fresing
        r = s.rules.add()
        r.field, r.op = "name", "contains"
        group = s.groups[s.groups_index].name if 0 <= s.groups_index < len(s.groups) else "New group"
        r.target = group
        ob = context.active_object
        if self.from_selection and ob is not None and ob.get(build.PROP_KIND) == "part":
            r.value = ob.get(build.PROP_NAME, ob.name)
        # new rules go to the top so they win over the defaults
        s.rules.move(len(s.rules) - 1, 0)
        s.rules_index = 0
        return {"FINISHED"}


class FRESING_OT_rule_remove(bpy.types.Operator):
    """Removes the selected sorting rule. Press 'Sort parts into groups' to sort again without it"""

    bl_idname = "fresing.rule_remove"
    bl_label = "Remove rule"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.rules_index < len(s.rules):
            s.rules.remove(s.rules_index)
            s.rules_index = max(0, s.rules_index - 1)
        return {"FINISHED"}


class FRESING_OT_rule_move(bpy.types.Operator):
    """Moves the selected rule up or down. Rules are checked from the top: the first rule that fits
    a part decides its group"""

    bl_idname = "fresing.rule_move"
    bl_label = "Move rule"
    bl_options = {"REGISTER", "UNDO"}

    direction: EnumProperty(items=[("UP", "Up", ""), ("DOWN", "Down", "")])

    @classmethod
    def description(cls, context, properties):
        if properties.direction == "UP":
            return ("Moves the selected rule one place up: it is checked earlier, so it wins over the rules "
                    "below it. Press Sort parts into groups to see the result")
        return ("Moves the selected rule one place down: it is checked later, so the rules above it win. "
                "Press Sort parts into groups to see the result")

    def execute(self, context):
        s = context.scene.fresing
        i = s.rules_index
        j = i - 1 if self.direction == "UP" else i + 1
        if 0 <= i < len(s.rules) and 0 <= j < len(s.rules):
            s.rules.move(i, j)
            s.rules_index = j
        return {"FINISHED"}


class FRESING_OT_rules_reset(bpy.types.Operator):
    """Replaces all rules with those of the built-in Standard rule set. The project's rule set then shows
    'changed': save it, or pick the rule set again at the top of 3 Looks to go back"""

    bl_idname = "fresing.rules_reset"
    bl_label = "Reset rules to defaults"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        logic.load_rules_into_scene(context.scene.fresing, R.default_rules())
        logic.apply_rules(context.scene)
        return {"FINISHED"}


class FRESING_OT_scheme_save(bpy.types.Operator):
    """Save the current materials of all groups as a paint scheme"""

    bl_idname = "fresing.scheme_save"
    fr_form = "window"
    bl_label = "Save paint scheme"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", default="Standard")

    def invoke(self, context, event):
        s = context.scene.fresing
        if 0 <= s.schemes_index < len(s.schemes):
            self.name = s.schemes[s.schemes_index].name
        from . import form_window
        return form_window.open(self, context, width=340, height=150, title="Save paint scheme", confirm="Save",
                                icon="COLOR")

    def execute(self, context):
        s = context.scene.fresing
        logic.save_scheme(s, self.name.strip() or "Scheme")
        s.schemes_index = list(s.schemes.keys()).index(self.name.strip() or "Scheme")
        return {"FINISHED"}


class FRESING_OT_scheme_apply(bpy.types.Operator):
    """Switch all groups to this paint scheme"""

    bl_idname = "fresing.scheme_apply"
    bl_label = "Use scheme"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        s = context.scene.fresing
        name = self.name or (s.schemes[s.schemes_index].name if 0 <= s.schemes_index < len(s.schemes) else "")
        n = logic.apply_scheme(context.scene, name)
        self.report({"INFO"}, f"Scheme '{name}' applied to {plural(n, 'group')}")
        return {"FINISHED"}


class FRESING_OT_scheme_remove(bpy.types.Operator):
    """Removes the selected paint scheme. The groups keep the materials they have now"""

    bl_idname = "fresing.scheme_remove"
    bl_label = "Remove scheme"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.schemes_index < len(s.schemes):
            s.schemes.remove(s.schemes_index)
            s.schemes_index = max(0, s.schemes_index - 1)
        return {"FINISHED"}


def _plain(value):
    """Blender property value -> JSON-friendly value (colours become lists)."""
    if isinstance(value, (str, bool, int, float)):
        return value
    try:
        return [float(v) for v in value]
    except TypeError:
        return value


def _template_from_scene(scene) -> Template:
    s = scene.fresing
    from . import rule_sets
    t = Template(name=os.path.splitext(os.path.basename(bpy.data.filepath))[0] or "Template")
    t.rules = logic.rules_from_scene(s)
    rule_sets.ensure(scene)
    t.rule_set = rule_sets.current(s).to_dict()        # the rule set it uses, as it is in this project
    base = rule_sets.saved(s)
    t.rule_set_base = base.to_dict() if base is not None else None
    current = Scheme("Current", {g.name: GroupLook(g.material, g.color) for g in s.groups})
    t.schemes = [current] + [Scheme(sc.name, {lk.group: GroupLook(lk.material, lk.color) for lk in sc.looks})
                             for sc in s.schemes]
    from ..core import underwater as under
    from . import states
    t.background = {k: _plain(getattr(s, k)) for k in (
        "background", "background_color", "lighting", "light_rotation", "light_strength", "sun_elevation",
        "exposure", "floor", "floor_use_own_color", "floor_color",
        "env_detail", "env_floor", "sea_state", "sea_foam", "sea_moving", "water_level", "photo_ground", "photo_height",
        "sea_under_look", *(u.prop for u in under.SLIDERS),
        "sky_weather") + (("env_look",) if s.is_property_set("env_look") else ())
        + (("exposure_auto",) if s.exposure_auto != OLDER else ())
        + (("env_things",) if s.is_property_set("env_things") else ())
        + (("water_edge",) if s.is_property_set("water_edge") else ())
        + (("env_workshop_size",) if s.is_property_set("env_workshop_size") else ())
        + (states.STAND_KEYS if s.background == "SHOWROOM" else ())}
    from . import ship
    if ship.shown(s) and ship.data_of(s):        # task 0837b: her paint and set-up, when not today's
        t.background["ship"] = ship.data_of(s)
    t.background.update(states.sea_data(s))      # task 0866d: the same list as a saved scene
    t.output = {k: getattr(s, k) for k in ("out_format", "out_resolution", "out_orientation", "out_dpi",
                                          "out_use_bleed", "out_bleed_mm", "out_file_type", "quality")}
    from . import decals
    t.decals = decals.to_template(scene)
    if s.ws_name:                                # task 0062: which functions the side panel shows
        t.workspace = {"name": s.ws_name, "data": s.ws_data, "ticks": s.ws_ticks}
    t.materials = [{"key": pm.name, "title": pm.title, "data": pm.data}       # task 0273: the short list
                   for pm in s.project_materials if pm.listed]
    return t


def apply_template(scene, t: Template) -> None:
    """Load a template into the project. Its rule set comes from the library when the library has
    it, otherwise from the template's own copy; templates made before rule sets load their rules and
    group looks as before (as a rule set "From template '<name>'")."""
    from ..core.rule_sets import RuleSet
    from . import rule_sets
    s = scene.fresing
    if t.rule_set:
        try:
            work = RuleSet.from_dict(t.rule_set)
            base = RuleSet.from_dict(t.rule_set_base) if t.rule_set_base else work
        except ValueError:
            work = base = None
        if work is not None:
            lib = rule_sets.find(work.name)
            if lib is not None and not lib.same_content(base):
                rule_sets.switch(scene, lib)        # the library moved on since the template was saved
                if not work.same_content(base):
                    s.last_message = (f"Rule set '{lib.name}' is newer in the library than in the template: "
                                      "the template's own changes to it were not used")
            else:                                   # the template's copy, with its changes shown as such
                rule_sets.switch(scene, work, saved=lib or base)
    else:
        s.rule_set = ""
        logic.load_rules_into_scene(s, t.rules)
    for sch in t.schemes:
        if sch.name == "Current":
            if t.rule_set:
                continue                       # the rule set gives the group looks
            for gname, look in sch.looks.items():
                g = logic.ensure_group(s, gname)
                g.material, g.color = look.material, look.color
            continue
        target = s.schemes.get(sch.name) or s.schemes.add()
        target.name = sch.name
        target.looks.clear()
        for gname, look in sch.looks.items():
            lk = target.looks.add()
            lk.group, lk.material, lk.color = gname, look.material, look.color
    from . import props, states
    live = s.live_update
    s.live_update = False
    keep, props.KEEP_LOOK[0] = props.KEEP_LOOK[0], True
    level, props.QUIET_LEVEL[0] = props.QUIET_LEVEL[0], True
    if t.background.get("background") in states.OUTDOOR and "env_look" not in t.background:
        s.env_look = "PLAIN"                 # a template made before the real grounds, ship and quay (task 0638)
    if "exposure" in t.background and "exposure_auto" not in t.background and s.exposure_auto != OLDER:
        s.exposure_auto = OLDER              # a template from an older project (task 0855a): as it was seen there
    if t.background.get("background") in ("SEA", "DECK", "QUAY") and "water_edge" not in t.background:
        s.water_edge = False                 # a template from before the wet edges (task 0864a)
    if t.background and "sky_weather" not in t.background:
        s.sky_weather = "SUN"                # a template made before the weather existed: a sunny sky
    if t.background.get("ship"):                 # task 0837b
        from . import ship
        ship.from_saved(scene, t.background["ship"])
    for k, v in t.background.items():
        if k == "ship":
            continue
        if k == "sea":                           # task 0866d
            states.put_sea_group(s, v)
            continue
        try:
            setattr(s, k, v)
        except (AttributeError, TypeError, ValueError):
            pass
    for k, v in t.output.items():
        try:
            setattr(s, k, v)
        except (AttributeError, TypeError, ValueError):
            pass
    s.live_update = live
    props.KEEP_LOOK[0] = keep
    props.QUIET_LEVEL[0] = level
    if not t.rule_set:
        rule_sets.adopt(scene, f"From template '{t.name}'")
    logic.apply_rules(scene)
    from . import rebake
    with rebake.gathered():
        world.apply(scene, s)
        states.water_follows(scene)
    if states.before_the_sea(t.background):
        s.last_message = f"Template '{t.name}' was saved before the sea was kept: save it again to keep the sea too"
    if t.decals:                                 # logos and stickers on parts of the same name (task 0024)
        from . import decals
        placed, notes = decals.from_template(scene, t.decals)
        if notes:
            s.last_message = notes[0] + (f" (and {len(notes) - 1} more)" if len(notes) > 1 else "")
    if t.materials:                              # task 0273: the template's short list (own materials with their file)
        from . import material_picker
        material_picker.from_template(scene, t.materials)
    if t.workspace and t.workspace.get("name"):  # task 0062: the template's workspace and ticks – and whatever
        from ..core import workspaces as W       # this project uses stays shown
        from . import workspaces
        name, data = str(t.workspace["name"]), str(t.workspace.get("data") or "")
        if data or W.find(name, workspaces.library()) is not None:
            s.ws_name, s.ws_data = name, data
            s.ws_ticks = W.ticks_json(W.parse_ticks(str(t.workspace.get("ticks") or "")))
            if not workspaces.current(scene).lock:
                workspaces.show_used(scene)
            workspaces.apply(scene)


class FRESING_OT_template_export(bpy.types.Operator, ExportHelper):
    """Saves the rule set this project uses, paint schemes, background and output settings, and the logos and
    stickers on parts, as a template (.json) for the next project"""

    bl_idname = "fresing.template_export"
    fr_try_gate = "writes the model out to a file"  # task 0777
    bl_label = "Save template"
    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        try:
            _template_from_scene(context.scene).save(self.filepath)
        except OSError as exc:
            self.report({"ERROR"}, f"Could not save the template: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Template saved: {self.filepath}")
        return {"FINISHED"}


class FRESING_OT_template_import(bpy.types.Operator, ImportHelper):
    """Loads a template: its rule set (from the library, or the template's own copy), paint schemes,
    background and output settings. Parts you put in a group by hand stay there"""

    bl_idname = "fresing.template_import"
    bl_label = "Load template"
    bl_options = {"REGISTER", "UNDO"}
    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        try:
            t = Template.load(self.filepath)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, f"Could not load template: {exc}")
            return {"CANCELLED"}
        apply_template(context.scene, t)
        self.report({"INFO"}, f"Template loaded: {t.name}")
        return {"FINISHED"}


class FRESING_OT_template_from_library(bpy.types.Operator):
    """Load a template from your template folders (Company, Department, Mine – Fresing Settings > Locations)"""

    bl_idname = "fresing.template_from_library"
    bl_label = "Template from library"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "path"

    def _items(self, context):
        def scan():
            from . import locations
            found = [(p, f"{name}  ·  {loc.badge}", p) for _k, name, p, loc in locations.items("templates", (".json",))]
            return found or [("NONE", "No templates in your template folders", "")]
        _DYNAMIC_ITEMS["templates"] = _cached_scan("templates", scan)
        return _DYNAMIC_ITEMS["templates"]

    path: EnumProperty(items=_items)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        if self.path == "NONE":
            self.report({"WARNING"}, "No templates found: put .json templates in a Templates folder of Fresing "
                                     "Settings > Locations")
            return {"CANCELLED"}
        try:
            t = Template.load(self.path)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, f"Could not load template: {exc}")
            return {"CANCELLED"}
        apply_template(context.scene, t)
        self.report({"INFO"}, f"Template loaded: {t.name}")
        return {"FINISHED"}


# Enum items must stay alive in Python while Blender shows them: keep them in module globals.
from ..core import ral as _ral  # noqa: E402

RAL_ITEMS = [(c, f"RAL {c} {n}", h) for c, n, h in _ral.RAL_CLASSIC]
_DYNAMIC_ITEMS: dict[str, list] = {}
_LIBRARY_SCAN: dict[str, tuple] = {}


def _cached_scan(key: str, scan, max_age: float = 15.0) -> list:
    """Scan a (network) folder at most every few seconds while a menu is open."""
    import time
    now = time.time()
    hit = _LIBRARY_SCAN.get(key)
    if hit and now - hit[0] < max_age:
        return hit[1]
    result = scan()
    _LIBRARY_SCAN[key] = (now, result)
    return result


class FRESING_OT_pick_ral(bpy.types.Operator):
    """Pick a RAL colour for the selected group from the list. All its parts change at once"""

    bl_idname = "fresing.pick_ral"
    bl_label = "RAL colour"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "code"

    code: EnumProperty(items=RAL_ITEMS)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.groups_index < len(s.groups):
            s.groups[s.groups_index].color = f"RAL {self.code}"
        return {"FINISHED"}


# =============================================================================
# Background, cameras, render
# =============================================================================


def assets_note() -> str:
    from . import assets
    return assets.note()


def _library_hdris():
    """(file, label) of every 360° photo in the Backgrounds folders (Company, Department, Mine; task 0272)."""
    from . import locations
    return [(p, f"{name}  ·  {loc.badge}") for _k, name, p, loc in
            locations.items("backgrounds", (".exr", ".hdr"), walk=True)]


_PHOTO_ICONS: dict = {"coll": None}


def _photo_icon(path: str) -> int:
    """A pack photo's 256 px picker picture as the list's icon (task 0361; loaded once per file)."""
    if not path or not os.path.isfile(path):
        return 0
    try:
        if _PHOTO_ICONS["coll"] is None:
            import bpy.utils.previews
            _PHOTO_ICONS["coll"] = bpy.utils.previews.new()
        coll = _PHOTO_ICONS["coll"]
        if path not in coll:
            coll.load(path, path, "IMAGE")
        return coll[path].icon_id
    except Exception:  # noqa: BLE001 - no picture: the row has no icon
        return 0


def hdri_items() -> list:
    """The photo list's rows: the pack's 360° photos first (level "Fresing", task 0361 – only with the pack and the
    switch on), then the Backgrounds folders. (value, label, tooltip, icon id)."""
    rows = [(value, label, "A 360° photo of the Fresing assets pack. It is kept inside the project", _photo_icon(pic))
            for value, label, pic in world.pack_photos()]
    rows += [(p, label, p, 0) for p, label in _library_hdris()]
    return rows


class FRESING_OT_pick_hdri(bpy.types.Operator):
    """Lists the 360° photos in your Backgrounds folders, and the Fresing assets pack's photos first (marked
    "Fresing"): type to search, click one to use it. The folders are set in Fresing Settings > Locations"""

    bl_idname = "fresing.pick_hdri"
    fr_client_view = "the light and background are the Client view's own looks"
    bl_label = "360° photo from library"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "path"

    def _items(self, context):
        def scan():
            found = [(v, label, tip, icon, i) for i, (v, label, tip, icon) in enumerate(hdri_items())]
            return found or [("NONE", "No 360° photos in your Backgrounds folders (Fresing Settings > Locations)", "")]
        _DYNAMIC_ITEMS["hdri"] = _cached_scan("hdri", scan)
        return _DYNAMIC_ITEMS["hdri"]

    path: EnumProperty(items=_items)
    target: EnumProperty(items=[("BACKGROUND", "Background", ""), ("LIGHT", "Light", "")],
                         default="BACKGROUND", options={"SKIP_SAVE"})

    @classmethod
    def unregister(cls):
        if _PHOTO_ICONS["coll"] is not None:
            import bpy.utils.previews
            bpy.utils.previews.remove(_PHOTO_ICONS["coll"])
            _PHOTO_ICONS["coll"] = None

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        if self.path == "NONE":
            self.report({"WARNING"}, "No 360° photos found: put .exr / .hdr files in a Backgrounds folder of "
                                     "Fresing Settings > Locations")
            return {"CANCELLED"}
        s = context.scene.fresing
        code_id = world.photo_id(self.path)
        if code_id and not world.photo_brought(code_id, context.scene):     # brought before the setting uses it
            self.report({"WARNING"}, "This Fresing photo could not be brought into the project: "
                                     + (assets_note() or "the Fresing assets pack was not found"))
            return {"CANCELLED"}
        if self.target == "LIGHT":
            s.light_hdri_path = self.path
        else:
            s.hdri_path = self.path
        return {"FINISHED"}


class FRESING_OT_world_apply(bpy.types.Operator):
    """Builds the background, light, floor and surroundings again from the settings above"""

    bl_idname = "fresing.world_apply"
    bl_label = "Update background"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        world.apply(context.scene, context.scene.fresing)
        return {"FINISHED"}


class FRESING_OT_camera_add(bpy.types.Operator):
    """Adds a camera that frames the whole machine from the side you pick (or where you look now).
    It becomes the active camera: Render image uses it"""

    bl_idname = "fresing.camera_add"
    fr_client_view = "camera views and saved scenes are the Client view's own (the new camera is locked like the rest, task 0213)"
    bl_label = "Add camera"
    bl_options = {"REGISTER", "UNDO"}

    view: EnumProperty(name="View", items=[(k, v[0], cameras.VIEW_TIPS.get(k, "")) for k, v in cameras.VIEWS.items()]
                       + [("VIEW", "Where I look now", "A camera exactly where you are looking now in the view")],
                       default="ISO")
    lens: IntProperty(name="Lens (mm)", default=50, min=10, max=300)

    @classmethod
    def description(cls, context, properties):
        view = getattr(properties, "view", "")
        if view == "VIEW":
            return ("Adds a camera exactly where you are looking now: turn and zoom the view until it looks "
                    "right, then click. It becomes the active camera")
        tip = cameras.VIEW_TIPS.get(view)
        if not tip:
            return cls.__doc__
        return (f"Adds a camera: {tip[0].lower() + tip[1:]}. It frames the whole machine or the selection "
                "(Whole model or Selection above) and becomes the active camera")

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        render.apply_output(scene, s)
        if self.view == "VIEW":
            ob = cameras.add_from_view(context)           # task 0767: "Camera 3 – Crane"
            if ob is None:
                self.report({"ERROR"}, "No 3D view found")
                return {"CANCELLED"}
            ob[cameras.PROP_BLUR] = "NONE"
            cameras._see_far_enough(scene)
        else:
            pts, on_selection = cameras.frame_points(scene, s.view_frame)
            if s.view_frame == "SELECTION" and not on_selection:
                self.report({"INFO"}, "Nothing selected: the camera frames the whole machine")
            label = cameras.VIEWS.get(self.view, cameras.VIEWS["ISO"])[0]
            ob = cameras.add_camera(scene, self.view, float(self.lens),
                                    name=f"{label} (selection)" if on_selection else None, points=pts,
                                    margin=cameras.SPACE.get(s.view_space, 1.06))
        scene.camera = ob
        from . import ops_render_view
        # task 0851a: the main view, as "Where I look now" reads (not for a script without a window of its own, as
        # the test tour's build: its view stays as it is)
        rv3d = ops_render_view.the_view(context)[2] if context.screen else None
        if rv3d is not None:                     # look through it straight away
            rv3d.view_perspective = "CAMERA"
        return {"FINISHED"}


class FRESING_OT_camera_activate(bpy.types.Operator):
    """Makes this the active camera and looks through it in the view. Render image uses it"""

    bl_idname = "fresing.camera_activate"
    fr_client_view = "looks through a camera view / a saved scene"
    bl_label = "Use camera"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        ob = bpy.data.objects.get(self.name)
        if ob is None:
            return {"CANCELLED"}
        context.scene.camera = ob
        from . import animation
        animation.camera_picked(context.scene, ob)      # task 0852b: the film uses the camera he picks
        area = next((a for a in context.screen.areas if a.type == "VIEW_3D"), None) if context.screen else None
        if area is not None:
            area.spaces.active.region_3d.view_perspective = "CAMERA"
        return {"FINISHED"}


class FRESING_OT_camera_fit(bpy.types.Operator):
    """Moves the active camera closer or further so the machine (or the selection: Whole model or
    Selection above) just fills the picture, with the Space around set above. It keeps looking from
    the same side"""

    bl_idname = "fresing.camera_fit"
    bl_label = "Fit model in frame"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        cam = scene.camera
        if cam is None:
            return {"CANCELLED"}
        render.apply_output(scene, s)
        pts, on_selection = cameras.frame_points(scene, s.view_frame)
        if s.view_frame == "SELECTION" and not on_selection:
            self.report({"INFO"}, "Nothing selected: fitted the whole machine")
        cameras.fit(cam, scene, margin=cameras.SPACE.get(s.view_space, 1.06), points=pts)
        return {"FINISHED"}


class FRESING_OT_camera_remove(bpy.types.Operator):
    """Removes this camera. Saved scenes that used it then have no camera (Ctrl+Z brings it back)"""

    bl_idname = "fresing.camera_remove"
    bl_label = "Remove camera"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        ob = bpy.data.objects.get(self.name)
        if ob is not None:
            cameras.remove_camera(ob)
        return {"FINISHED"}


class FRESING_OT_camera_dof(bpy.types.Operator):
    """Switches background blur of the active camera between None and A little (Background blur
    above has all three choices)"""

    bl_idname = "fresing.camera_dof"
    bl_label = "Background blur"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        cam = context.scene.camera
        if cam is None or cam.type != "CAMERA":
            return {"CANCELLED"}
        cameras.set_blur(cam, context.scene, "NONE" if cameras.blur_level(cam) != "NONE" else "LITTLE")
        return {"FINISHED"}


class FRESING_OT_preview(bpy.types.Operator):
    """Shows the real render in the 3D view, updated as you change things (on or off).
    Use it to judge light and materials; it is slower to work in"""

    bl_idname = "fresing.preview"
    fr_client_view = "renders a picture or a video – changes nothing in the model"
    bl_label = "Live preview"
    bl_options = {"UNDO"}             # task 0722: world.apply may make the world (a datablock)

    def execute(self, context):
        scene = context.scene
        area = next((a for a in context.screen.areas if a.type == "VIEW_3D"), None) if context.screen else None
        if area is None:
            return {"CANCELLED"}
        space = area.spaces.active
        on = space.shading.type != "RENDERED"
        ui_header.apply_preview(scene, space, on)
        ui_header.remember_preview(on)
        return {"FINISHED"}


# Task 0444: the app's render keeps no modal handler. Blender's Esc over the picture and the ✕ beside "Rendering…" stop
# a render through Blender's own break check; a Fresing modal operator on the render window sat in front of
# RENDER_OT_render (0439 row 1). The app waits with a timer (``_poll``) and Blender's render handlers instead.
_RENDER_STATE: dict = {}      # what the render handlers saw: done / cancelled / the last stats line / the highest sample
_JOB: dict = {}               # the still that renders now: its scene, files, device, start time, what to do after


def _on_render_complete(scene, *args):
    _RENDER_STATE["done"] = True        # only a flag (this runs on the render's thread): saving happens on the main one
    _RENDER_STATE.setdefault("t_end", time.time())


def _on_render_cancel(scene, *args):
    _RENDER_STATE["cancelled"] = True
    _RENDER_STATE.setdefault("t_end", time.time())


def _on_render_stats(*args):
    """Blender's line of the render's state ("Remaining: 01:58:59.28 | Mem: 366M | Sample 2/2048"): kept for the time
    left and to tell a stopped render ("… | Cancelled") from a finished one. Runs on the render's thread: only kept."""
    text = next((a for a in args if isinstance(a, str)), "")
    if text:
        _RENDER_STATE["stats"] = text
        st = render_time.read(text)
        if st.sample >= 1:                               # the speed: time and sample of the first and the last sample
            now = time.time()
            _RENDER_STATE.setdefault("first", (now, st.sample))
            _RENDER_STATE["last"] = (now, st.sample)


_HANDLERS = (("render_complete", _on_render_complete), ("render_cancel", _on_render_cancel),
             ("render_stats", _on_render_stats))


def _remove_render_handlers():
    for name, h in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while h in lst:
            lst.remove(h)


def _add_render_handlers():
    _remove_render_handlers()
    for name, h in _HANDLERS:
        getattr(bpy.app.handlers, name).append(h)


def running() -> bool:
    """True while one of the app's stills renders (Render image, Render this view, Make > Picture)."""
    return bool(_JOB) and (_JOB.get("ui", False) or bpy.app.timers.is_registered(_poll))


LATE = 3.0                   # seconds after a render's end without its save: the next mouse move or key does it


def tend() -> None:
    """Called where the app draws the render's words (task 0822): a render still waits, but its timer is gone – start
    the timer again (nothing is saved while drawing)."""
    if _JOB.get("ui") and not bpy.app.timers.is_registered(_poll):
        last_picture.log("the timer that saves the picture was gone: started again")
        bpy.app.timers.register(_poll, first_interval=0.0)


def look_after() -> bool:
    """Called at the user's mouse moves, clicks and keys (``ops_settings.FRESING_OT_presence``): the save does not hang
    on a timer alone. True when it saved a picture now (task 0822)."""
    if not _JOB.get("ui") or time.time() - _RENDER_STATE.get("t_end", float("inf")) < LATE \
            or bpy.app.is_job_running("RENDER"):
        return False
    last_picture.log(f"no timer came within {LATE:.0f} s after the render: saving now")
    if bpy.app.timers.is_registered(_poll):
        bpy.app.timers.unregister(_poll)
    _JOB["said"] = True
    _poll()
    from . import quiet
    quiet._render_info_tick()                            # Blender's text over the picture waits for a timer too
    return True


def time_left_words() -> str:
    """"about 6 min left" while a still renders (the status bar shows it beside Blender's "Rendering… n %"), else ''."""
    if not running():
        return ""
    return render_time.left_words(render_time.read(_RENDER_STATE.get("stats", "")).remaining)


_BARS: dict = {}      # window -> its status bar's area, kept by its last draw while a render runs (no screen lists it)


def _redraw(bar: bool = False) -> None:
    """``bar``: the status bar too (no area of the screen) – its "Esc … stops it" stayed there after the render."""
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
            area = _BARS.get(win.as_pointer()) if bar and win.screen.show_statusbar else None
            if area is not None and area.type == "STATUSBAR":
                area.tag_redraw()
    except (AttributeError, ReferenceError):
        pass


def _status_time(self, context):
    """Appended to the status bar: the time left of the app's still, next to Blender's own "Rendering… n % ✕"."""
    if not running():
        return
    if context.area is not None and context.window is not None:
        _BARS[context.window.as_pointer()] = context.area
    tend()
    words = time_left_words()
    self.layout.label(text=(words[0].upper() + words[1:] + " – " if words else "") + "Esc over the picture, or ✕, stops it", icon="TIME")


@persistent
def _on_load_pre(*_args):
    """Another project is opened while a still renders: Blender stops the render; nothing is saved into the new one."""
    if _JOB:
        if bpy.app.timers.is_registered(_poll):
            bpy.app.timers.unregister(_poll)
        _end_job()


def _poll():
    """The timer that waits for the app's still (task 0444: instead of a modal handler)."""
    if (_RENDER_STATE.get("done") and not _JOB.get("said") and _JOB and not bpy.app.is_job_running("RENDER")):
        _JOB["said"] = True                              # task 0822: the window first says "Saving the picture…" – a
        _redraw()                                        # big picture takes seconds to write
        return 0.1
    try:
        return _poll_step()
    except Exception as exc:  # noqa: BLE001 - a timer that raises is gone for good: end the job and say why
        import traceback
        traceback.print_exc()
        scene = _job_scene()
        if scene is not None:
            _not_saved(scene, last_picture.reason(exc))
        _end_job()
        return None


def _job_scene():
    """The scene that renders: by its session number (it may have been renamed meanwhile), else by name."""
    n = _JOB.get("uid")
    return next((sc for sc in bpy.data.scenes if n is not None and sc.session_uid == n),
                bpy.data.scenes.get(_JOB.get("scene", "")))


def _not_saved(scene, why: str, state: str = "unsaved") -> None:
    """The picture is in memory and in no file: say so everywhere, keep what Save picture… needs."""
    text = "Stopped – nothing saved" if state == "stopped" else f"Not saved: {why}"
    scene.fresing.last_render = ""                       # the picture window must not name the earlier file as saved
    render_note(scene, text)
    last_picture.ended(scene, state, text, why=why, recipe=_JOB.get("recipe"), final=_JOB.get("final", ""),
                       held=last_picture.count(scene) > _JOB.get("count", 0))
    last_picture.log(text + f" ({_JOB.get('final', '')})")


def _end_job() -> None:
    after = _JOB.get("after")
    from . import round_edges
    round_edges.off()                                    # task 0855b: only in the picture, never in the project
    _remove_render_handlers()
    _JOB.clear()
    from . import close_up
    close_up.drop()                                      # task 0918: the forms made for this picture
    if after is not None:
        try:
            after()
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: tidying after the render failed:", exc)
    _redraw(bar=True)
    _BARS.clear()


def _poll_step():
    scene = _job_scene()
    if scene is None:                                    # another project was opened meanwhile, or the scene deleted
        if _JOB:
            last_picture.log(f"the scene is gone: not saved ({_JOB.get('final', '')})")
        _end_job()
        return None
    ended = _RENDER_STATE.get("done") or _RENDER_STATE.get("cancelled")
    job = bpy.app.is_job_running("RENDER")
    if not ended:
        if not job:
            _JOB["idle"] = _JOB.get("idle", 0) + 1       # no render job and no end: it never started (or was refused)
            if _JOB["idle"] < 20:
                return 0.5
        else:
            _JOB["idle"] = 0
            st = render_time.read(_RENDER_STATE["stats"]) if _RENDER_STATE.get("stats") else None
            text = render_time.running_words(_JOB.get("device", ""), st)
            if st is not None and st.samples and scene.get("fr_render_note") != text:
                render_note(scene, text)                 # written once sampling runs (the scene was read by then)
                _redraw()
            return 0.5
    elif job:
        return 0.5                                       # ended, but Blender still finishes its job (the denoiser …)
    s = scene.fresing
    st = render_time.read(_RENDER_STATE.get("stats", ""))
    rcp = _JOB.get("recipe")
    if rcp is None:                                      # (tests hand a job over without one)
        rcp = _JOB["recipe"] = render.recipe(scene, s)
    try:
        render.add_finishing(scene, rcp)                 # logo and labels while the render's camera is still there
    except Exception as exc:  # noqa: BLE001 - the picture itself still counts
        last_picture.log(f"no logo, labels or watermark on it: {exc!r}")
    all_done = st.finished or (st.samples and st.sample >= st.samples)
    if not ended and all_done and not st.cancelled:
        last_picture.log("Blender did not tell that the render was done; its last line says so: saved")
    elif not ended:
        scene.render.film_transparent = s.background == "TRANSPARENT"
        _not_saved(scene, "the render ended before it was done" if st.samples else "the render did not start")
        _end_job()
        return None
    if _RENDER_STATE.get("cancelled") or st.cancelled:
        # Esc ends with render_cancel, the ✕ in the status bar with render_complete and a "Cancelled" line: both are
        # a stop – the half picture is not saved as if it were done
        scene.render.film_transparent = s.background == "TRANSPARENT"
        _not_saved(scene, "stopped", "stopped")
        _end_job()
        return None
    t0 = time.time()
    try:
        final, refused = render.save_picture(scene, rcp, _JOB["final"])
    except Exception as exc:  # noqa: BLE001
        _not_saved(scene, last_picture.reason(exc))
        _end_job()
        return None
    scene.render.film_transparent = s.background == "TRANSPARENT"      # (on for the exact background colour)
    w, h = _JOB.get("size", (0, 0))
    render.remember_speed(_JOB.get("device", ""), render_time.speed_of(
        _JOB.get("t0", 0.0), _RENDER_STATE.get("first"), _RENDER_STATE.get("last"), w, h))
    note = render.saved_note(final)
    if refused:                                          # task 0822: its own folder did not take it
        note = (f"Saved to Pictures{os.sep}Fresing Render: {os.path.basename(final)} – "
                f"\"{os.path.basename(os.path.dirname(_JOB['final']))}\" did not take it ({refused})")
    s.last_render = final
    from . import locations
    also, _failed = locations.also_words(scene, [final])  # task 0272: "Also save a copy to"
    if also:
        note += f" ({also})" if _failed else " (and a copy to " + locations.also_name() + ")"
    render_note(scene, note)
    last_picture.ended(scene, "saved", note, path=final)
    last_picture.log(f"saved in {time.time() - t0:.1f} s, "
                     f"{time.time() - _RENDER_STATE.get('t_end', t0):.1f} s after the render: {final}")
    _fit_render_view(bpy.context)
    _end_job()
    return None


def render_note(scene, text: str) -> None:
    """The render's own message (task 0334): shown beside Render image, not under 1 Import."""
    scene["fr_render_note"] = text


def sort_note(scene, text: str) -> None:
    """Sort's own message (task 0334): shown under its own button."""
    scene["fr_sort_note"] = text


def _fit_render_view(context) -> None:
    """Show the whole finished picture fitted in Blender's image editor (task 0334), not its middle at 1:1."""
    try:
        for win in context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "IMAGE_EDITOR":
                    region = next((r for r in area.regions if r.type == "WINDOW"), None)
                    if region is None:
                        continue
                    with context.temp_override(window=win, area=area, region=region):
                        bpy.ops.image.view_all(fit_view=True)
    except Exception:                                    # a cosmetic step must never fail a render
        pass


class RenderStill:
    """Render image's work (task 0308: shared with Render this view, ``ops_render_view.py``): renders the active camera
    at the Picture's settings, saves it, shows it. Task 0444: starts Blender's render and returns; a timer (``_poll``)
    saves the picture when it is done – no modal handler, so Esc and the ✕ stop it as in Blender."""

    quality: EnumProperty(items=[("draft", "Draft", ""), ("preview", "Preview", ""), ("final", "Final", ""),
                                 ("best", "Best", ""), ("SETTING", "From settings", "")], default="SETTING")

    # task 0513 (V3): True once its time was said (the question's Start): it is not measured again
    checked: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})

    _handed_over = False         # True once the timer took the render over (the operator itself has returned)

    def _file(self, scene, s):
        """The file to save to (None: ``render.output_path``'s name). Render this view (task 0308) names its own."""
        return None

    def _after(self, scene):
        """What to do when the render ended (saved or stopped): None, or a function. Render this view puts the scene's
        camera back."""
        return None

    def _start_line(self, scene, s, quality) -> str:
        """Task 0467 (B4 row 8): the status-bar line before the render starts – which Picture settings it uses."""
        from ..core import view_render
        return view_render.picture_line(render.saved_size(s, quality), quality)

    def _prepare(self, scene, s, quality):
        final, target, device = render.prepare_still(scene, s, quality)
        name = self._file(scene, s)
        if name:
            final = name
            target = final + ".tmp.png" if render.needs_composite(s) else final
        return final, target, device

    def execute(self, context):
        context.scene.fresing.rendered_once = True       # task 0062: the What's next card is done
        scene = context.scene
        s = scene.fresing
        self._handed_over = False
        if scene.camera is None:
            if not bpy.app.background and not scene.fresing.model_count:
                return bpy.ops.fresing.render_view("EXEC_DEFAULT")
            self.report({"WARNING"}, "Add a camera in 5 Scene & Render or use Render this view")
            return {"CANCELLED"}
        quality = s.quality if self.quality == "SETTING" else self.quality
        from . import estimate
        took = estimate.said(self.bl_idname)             # task 0513: "about 14 min on this PC" ('' when quick)
        self.report({"INFO"}, self._start_line(scene, s, quality) + (f" – {took}" if took else ""))
        if bpy.app.background or context.window is None:  # no UI / scripted
            info = render.render_still(scene, s, quality, filepath=self._file(scene, s))
            s.last_render = info["path"]
            self.report({"INFO"}, f"Saved {info['path']} ({info['seconds']} s, {info['device']})")
            return {"FINISHED"}
        if bpy.app.is_job_running("RENDER") or running():
            self.report({"WARNING"}, "A render is already running – Esc over the picture or ✕ beside "
                                     "\"Rendering…\" stops it")
            return {"CANCELLED"}
        final, target, device = self._prepare(scene, s, quality)
        _RENDER_STATE.clear()
        _add_render_handlers()
        r = scene.render
        _JOB.clear()
        _JOB.update(scene=scene.name, uid=scene.session_uid, ui=True, count=last_picture.count(scene), recipe=render.recipe(scene, s), final=final, target=target, device=device, t0=time.time(),
                    size=(r.resolution_x * r.resolution_percentage // 100,
                          r.resolution_y * r.resolution_percentage // 100))
        render_note(scene, render_time.running_words(device, None))
        try:
            res = bpy.ops.render.render("INVOKE_DEFAULT")
        except RuntimeError as exc:
            _end_job()
            render_note(scene, f"The render did not start: {exc}")
            last_picture.say(scene, scene["fr_render_note"])
            self.report({"ERROR"}, scene["fr_render_note"])
            return {"CANCELLED"}
        if "CANCELLED" in res:
            _end_job()
            scene.render.film_transparent = s.background == "TRANSPARENT"
            render_note(scene, "The render did not start")
            last_picture.say(scene, scene["fr_render_note"])
            return {"CANCELLED"}
        _JOB["after"] = self._after(scene)
        self._handed_over = True
        if not bpy.app.timers.is_registered(_poll):
            bpy.app.timers.register(_poll, first_interval=0.5)
        return {"FINISHED"}


class FRESING_OT_render(RenderStill, bpy.types.Operator):
    """Renders the picture of the active camera at the size and quality above and saves it. Esc over the picture, or
    the ✕ beside "Rendering…" at the bottom, stops it (nothing is saved then). Open it or show it in its folder in the
    box that appears below"""

    bl_idname = "fresing.render"
    fr_try_gate = "renders the model as it stands"  # task 0777
    fr_client_view = "renders a picture or a video – changes nothing in the model"
    bl_label = "Render image"

    def invoke(self, context, event):
        from . import estimate                           # task 0513 (V3): about N min on this PC; over ~10 min it asks
        if not estimate.before(self, context, estimate.Make("PICTURE", self.bl_idname, {"quality": self.quality})):
            return {"CANCELLED"}
        return self.execute(context)

    @classmethod
    def register(cls):
        # task 0444: the time left next to Blender's "Rendering… n % ✕" (kept when quiet.py redraws the status bar)
        if _status_time not in getattr(bpy.types.STATUSBAR_HT_header.draw, "_draw_funcs", ()):
            bpy.types.STATUSBAR_HT_header.append(_status_time)
        if _on_load_pre not in bpy.app.handlers.load_pre:
            bpy.app.handlers.load_pre.append(_on_load_pre)

    @classmethod
    def unregister(cls):
        try:
            bpy.types.STATUSBAR_HT_header.remove(_status_time)
        except (ValueError, AttributeError):
            pass
        while _on_load_pre in bpy.app.handlers.load_pre:
            bpy.app.handlers.load_pre.remove(_on_load_pre)
        if bpy.app.timers.is_registered(_poll):
            bpy.app.timers.unregister(_poll)
        _remove_render_handlers()
        _JOB.clear()


class FRESING_OT_open_folder(bpy.types.Operator):
    """Opens the folder of the last picture or video of this project, with the file selected. Nothing saved yet: the
    folder where the first one will be"""

    bl_idname = "fresing.open_folder"
    fr_client_view = "opens a file or a folder – changes nothing"
    bl_label = "Open render folder"

    def execute(self, context):
        from . import files
        path, line = last_picture.folder_to_show(context.scene)
        if not path:
            self.report({"WARNING"}, line)
            return {"CANCELLED"}
        msg = files.show_in_folder(path) if os.path.isfile(path) else files.open_path(path)
        if msg or line:
            self.report({"WARNING" if msg else "INFO"}, msg or line)
        return {"FINISHED"}


CLASSES = (
    FRESING_OT_tree_refresh, FRESING_OT_select_subassembly, FRESING_OT_toggle_lock, FRESING_OT_toggle_hide,
    FRESING_OT_hide_selected, FRESING_OT_show_all, FRESING_OT_exclude_selected, FRESING_OT_restore_excluded,
    FRESING_OT_select_small,
    FRESING_OT_apply_rules, FRESING_OT_let_group_set, FRESING_OT_group_add, FRESING_OT_group_remove, FRESING_OT_group_select,
    FRESING_OT_group_assign, FRESING_OT_group_unassign, FRESING_OT_rule_add, FRESING_OT_rule_remove,
    FRESING_OT_rule_move, FRESING_OT_rules_reset, FRESING_OT_scheme_save, FRESING_OT_scheme_apply,
    FRESING_OT_scheme_remove, FRESING_OT_template_export, FRESING_OT_template_import,
    FRESING_OT_template_from_library, FRESING_OT_pick_ral,
    FRESING_OT_pick_hdri, FRESING_OT_world_apply, FRESING_OT_camera_add, FRESING_OT_camera_activate, FRESING_OT_camera_fit,
    FRESING_OT_camera_remove, FRESING_OT_camera_dof, FRESING_OT_preview, FRESING_OT_render,
    FRESING_OT_open_folder,
)
