"""3 Looks > How worn, how dirty (task 0921a): from brand new to old, for the picked thing, its group or the whole scene.

The panel shows what counts for the thing it is about (``target``) and whose choice that is; a slider that is moved makes the
choice there. Nothing of the panel is stored but which of the three it is about: the sliders read and write the choice where it
lives (``condition.py``), so a drag is live and one Ctrl+Z takes it back."""

from __future__ import annotations

from typing import NamedTuple

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from ..core import condition as CO
from . import build, condition


class Target(NamedTuple):
    kind: str = ""                               # "ob", "set", "load", "scene"; "" = nothing to be about
    name: str = ""                               # as the panel says it
    holder: object = None                        # the object, the group's id, the load
    more: tuple = ()                             # the other picked things that change along


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def picked(context) -> list:
    """The picked parts, sub-assemblies and machines, the active one first."""
    act = context.view_layer.objects.active if context.view_layer is not None else None
    obs = [ob for ob in (getattr(context, "selected_objects", None) or ()) if ob != act]
    if act is not None and (act.select_get() or not obs):
        obs.insert(0, act)
    return [ob for ob in obs if ob.get(build.PROP_KIND) in ("part", "assembly") or ob.get(build.PROP_ROOT)
            or condition.is_workshop(ob)]


def machine(context):
    """The machine of the picked thing, else the only one there is."""
    from . import ops_condition
    return ops_condition.machine_of(context)


def around(context) -> list:
    """What the picked thing belongs to, the nearest first: [(key, name)] – the user's own groups, sub-assemblies, its machine."""
    from . import ops_condition
    scene = context.scene
    sets = condition.sets_of(scene)
    obs = picked(context)
    ob = obs[0] if obs else machine(context)
    out, first = [], bool(obs)
    while ob is not None:
        k = ob.get(CO.IN_SET)
        if k in sets:
            out.append((f"set:{k}", sets[k]["name"]))
        if ob.get(build.PROP_ROOT):
            out.append((f"ob:{ob.name}", ops_condition.name_of(scene, ob)))
        elif ob.get(build.PROP_KIND) == "assembly" and not first:
            out.append((f"ob:{ob.name}", _name(ob)))
        first = False
        ob = build.logical_parent(ob)
    return out


def others(context) -> list:
    """What can be a group without being picked: the user's own groups and the lifting gear of each load."""
    from . import lifting
    scene = context.scene
    near = {k for k, _n in around(context)}
    out = [(f"set:{k}", v["name"]) for k, v in condition.sets_of(scene).items() if f"set:{k}" not in near]
    return out + [(f"load:{ld.name}", f"Lifting gear of {ld.name}") for ld in lifting.plan(scene).loads]


def _of_key(context, key: str) -> Target:
    scene = context.scene
    kind, _, k = key.partition(":")
    if kind == "set":
        sets = condition.sets_of(scene)
        return Target("set", sets[k]["name"], k) if k in sets else Target()
    if kind == "load":
        from . import lifting
        ld = lifting.plan(scene).loads.get(k)
        return Target("load", f"Lifting gear of {ld.name}", ld) if ld is not None else Target()
    ob = scene.objects.get(k)
    if ob is None:
        return Target()
    from . import ops_condition
    return Target("ob", ops_condition.name_of(scene, ob) if ob.get(build.PROP_ROOT) else _name(ob), ob)


def target(context) -> Target:
    """What the panel is about now."""
    s = context.scene.fresing
    if s.wear_for == "SCENE":
        return Target("scene", "Everything in the project", None)
    if s.wear_for == "THING":
        obs = picked(context)
        if not obs:
            return Target()
        n = len(obs) - 1
        return Target("ob", _name(obs[0]) + (f" and {n} more" if n else ""), obs[0], tuple(obs[1:]))
    key = s.wear_group
    near = [k for k, _n in around(context)]
    if key and (key in near or not key.startswith("ob:")):
        t = _of_key(context, key)
        if t.kind:
            return t
    # the user's own group first, else the whole machine
    key = next((k for k in near if k.startswith("set:")), near[-1] if near else "")
    return _of_key(context, key) if key else Target()


def now(scene, t: Target) -> tuple:
    """(the choice that counts for it, whose it is in words, does it have one of its own?)"""
    who = condition.Chosen(scene)
    if t.kind == "scene":
        return who.scene or CO.NEW, "" if who.scene is not None else "nothing chosen for the scene", who.scene is not None
    if t.kind == "set":
        c = who.sets.get(t.holder)
        if c is not None:
            return c, "", True
        obs = condition.members(scene, t.holder)
        got = who.of(obs[0]) if obs else (CO.NEW, "start", None)
        return got[0], _whose(scene, got), False
    if t.kind == "load":
        got = who.load(t.holder)
        return got[0], "" if got[1] == "thing" else _whose(scene, got), got[1] == "thing"
    if t.kind == "ob":
        got = who.of(t.holder)
        own = got[1] == "thing" and got[2] == t.holder
        return got[0], "" if own else _whose(scene, got), own
    return CO.NEW, "", False


def _whose(scene, got) -> str:
    _c, whose, who = got
    if whose == "scene":
        return "follows the scene"
    if whose == "group":
        return f"follows the group {condition.sets_of(scene)[who]['name']}"
    if whose == "thing":
        from . import ops_condition
        return f"follows {ops_condition.name_of(scene, who) if who.get(build.PROP_ROOT) else _name(who)}"
    return "as it came, nothing chosen"


def put(scene, t: Target, what) -> None:
    """The choice (None = none of its own) for what the panel is about."""
    if t.kind == "scene":
        condition.set_scene(scene, what)
    elif t.kind == "set":
        condition.set_group(scene, t.holder, what)
    elif t.kind == "load":
        condition.set_gear(scene, t.holder, what)
    elif t.kind == "ob":
        for ob in (t.holder, *t.more):
            condition.set_choice(scene, ob, what)


# ---------------------------------------------------------------------------------------------------------------------
# the sliders

# Only during the synchronous layout.prop calls. Never reuse a choice on
# the next draw, in a setter, or in a different scene.
_DRAW = []


def _choice() -> CO.Choice:
    context = bpy.context
    if _DRAW and _DRAW[-1][0] == context.scene:
        return _DRAW[-1][1]
    return now(context.scene, target(context))[0]


def _change(fn) -> None:
    context = bpy.context
    t = target(context)
    if t.kind:
        put(context.scene, t, fn(now(context.scene, t)[0]))


def _slider(k: str) -> dict:
    i = CO.SLIDERS.index(k)
    what, tip = CO.SLIDER_LABELS[k], CO.SLIDER_TIPS[k]
    return {
        f"wear_{k}": FloatProperty(
            name=what, subtype="PERCENTAGE", min=0.0, max=100.0, precision=0, options={"SKIP_SAVE"},
            description=f"How much of it: {tip}. The 3D view follows while you drag; what cannot have it stays clean",
            get=lambda _s: 100.0 * _choice().v[i],
            set=lambda _s, v: _change(lambda c: c.but(k, value=v / 100.0, on=True))),
        f"wear_{k}_on": BoolProperty(
            name=what, options={"SKIP_SAVE"},
            description=f"Untick for none of it: {tip}. The slider keeps its place for when you tick it again",
            get=lambda _s: _choice().on[i], set=lambda _s, v: _change(lambda c: c.but(k, on=v))),
    }


def _get_name(_s) -> str:
    t = target(bpy.context)
    return t.name if t.kind == "set" else ""


def _set_name(_s, v) -> None:
    t = target(bpy.context)
    if t.kind == "set":
        condition.rename_set(bpy.context.scene, t.holder, v)


SCENE_PROPS = {
    "wear_for": EnumProperty(
        name="For", default="GROUP",
        items=[("THING", "Picked", "The parts you picked, and nothing else"),
               ("GROUP", "Group", "The whole machine, a sub-assembly, a group you made, or the lifting gear of a load"),
               ("SCENE", "Scene", "Everything in the project that has no choice of its own")],
        description="What the sliders below are for. The nearest choice wins: a part's own, then its group's, then the scene's"),
    "wear_group": StringProperty(name="Group", default="", description="The group the sliders are about; empty = your own group, "
                                 "else the machine"),
    "wear_show": BoolProperty(
        name="Show wear and dirt", options={"SKIP_SAVE"},
        description="Untick to see everything brand new, in the view and in pictures. Every choice stays for when you tick it again",
        get=lambda s: condition.shown(s.id_data), set=lambda s, v: condition.show(s.id_data, v)),
    "wear_differ": FloatProperty(
        name="Differences", subtype="PERCENTAGE", min=0.0, max=100.0, precision=0, options={"SKIP_SAVE"},
        description="How much things of one kind differ from each other: 0 = all alike; more = one has hardly any rust, the next a lot",
        get=lambda _s: 100.0 * _choice().differ, set=lambda _s, v: _change(lambda c: c._replace(differ=v / 100.0))),
    "wear_group_name": StringProperty(
        name="Name", options={"SKIP_SAVE"}, description="The name of this group: type another one and press Enter",
        get=_get_name, set=_set_name),
}
for _k in CO.SLIDERS:
    SCENE_PROPS.update(_slider(_k))


# ---------------------------------------------------------------------------------------------------------------------
# buttons

class FRESING_OT_wear_back(bpy.types.Operator):
    """Takes this choice away: it follows its group again, or the scene"""

    bl_idname = "fresing.wear_back"
    bl_label = "Follow again"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        t = target(context)
        return bool(t.kind) and now(context.scene, t)[2]

    def execute(self, context):
        t = target(context)
        if not t.kind:
            return {"CANCELLED"}
        put(context.scene, t, None)
        self.report({"INFO"}, f"{t.name}: {now(context.scene, t)[1] or 'brand new'}")
        return {"FINISHED"}


class FRESING_OT_wear_all_alike(bpy.types.Operator):
    """Takes away the choices of single parts and sub-assemblies in it, so that all of it follows this one"""

    bl_idname = "fresing.wear_all_alike"
    bl_label = "Everything in it follows"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return bool(target(context).kind)

    def execute(self, context):
        t = target(context)
        n = condition.clear_inside(context.scene, t.kind, t.holder)
        from ..core.words import plural
        self.report({"INFO"}, f"{t.name}: {plural(n, 'own choice')} taken away" if n else f"{t.name}: nothing in it had a choice of its own")
        return {"FINISHED"}


class FRESING_OT_wear_group_pick(bpy.types.Operator):
    """Makes the sliders about this group"""

    bl_idname = "fresing.wear_group_pick"
    bl_label = "Group"
    bl_options = {"UNDO", "INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        s = context.scene.fresing
        s.wear_for, s.wear_group = "GROUP", self.key
        return {"FINISHED"}


class FRESING_OT_wear_group_make(bpy.types.Operator):
    """Makes a group of the picked parts, sub-assemblies or machines, so that one choice is for all of them. Then type its name
    and move the sliders. A thing is in one group at a time"""

    bl_idname = "fresing.wear_group_make"
    bl_label = "Make a group of the picked"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return bool(picked(context))

    def execute(self, context):
        obs = picked(context)
        if not obs:
            return {"CANCELLED"}
        k = condition.make_set(context.scene, obs)
        s = context.scene.fresing
        s.wear_for, s.wear_group = "GROUP", f"set:{k}"
        from ..core.words import plural
        self.report({"INFO"}, f"{condition.sets_of(context.scene)[k]['name']}: {plural(len(obs), 'thing')}. Type its name, then move the sliders")
        return {"FINISHED"}


class FRESING_OT_wear_group_drop(bpy.types.Operator):
    """Takes this group apart: its things stay and follow their machine or the scene again"""

    bl_idname = "fresing.wear_group_drop"
    bl_label = "Take the group apart"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return target(context).kind == "set"

    def execute(self, context):
        t = target(context)
        if t.kind != "set":
            return {"CANCELLED"}
        condition.drop_set(context.scene, t.holder)
        context.scene.fresing.wear_group = ""
        return {"FINISHED"}


class FRESING_MT_wear_group(bpy.types.Menu):
    bl_label = "Which group"

    def draw(self, context):
        near, far = around(context), others(context)
        for rows in (near, far):
            for key, name in rows:
                icon = "OUTLINER_COLLECTION" if key.startswith("set:") else "HOOK" if key.startswith("load:") else "OBJECT_DATA"
                self.layout.operator("fresing.wear_group_pick", text=name, icon=icon).key = key
            if rows is near and near and far:
                self.layout.separator()
        if not near and not far:
            self.layout.label(text="Click a part of a machine first")


# ---------------------------------------------------------------------------------------------------------------------
# the panel

from .ui import _Panel, gap, header_status, hint  # noqa: E402


def ready_buttons(layout, choice, where: str) -> None:
    """The ready ones, two in a row; the one that counts is pressed."""
    grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    k_now = choice.ready() if choice is not None else ""
    for k in CO.LEVELS:
        op = grid.operator("fresing.condition", text=CO.LABELS[k], depress=k == k_now)
        op.level, op.machine = k, where


class FRESING_PT_wear(_Panel, bpy.types.Panel):
    bl_label = "How worn, how dirty"
    bl_parent_id = "FRESING_PT_looks"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="BRUSH_DATA")

    def draw_header_preset(self, context):
        if not condition.shown(context.scene):
            header_status(self.layout, "not shown")
            return
        t = target(context)
        header_status(self.layout, now(context.scene, t)[0].words() if t.kind else "")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        s = scene.fresing
        layout.prop(s, "wear_show")
        gap(layout)
        col = layout.column(align=True)
        col.row(align=True).prop(s, "wear_for", expand=True)
        t = target(context)
        c, whose, own = now(scene, t)
        row = col.row(align=True)
        if s.wear_for == "GROUP":
            row.menu("FRESING_MT_wear_group", text=t.name or "Click a part first", icon="OUTLINER_COLLECTION")
        else:
            row.label(text=t.name or "Click a part first", icon="WORLD" if t.kind == "scene" else "OBJECT_DATA")
        row = col.row(align=True)                           # always there: whose choice it is, and the way back
        row.label(text=(whose or "Its own choice")[:1].upper() + (whose or "Its own choice")[1:] if t.kind else " ")
        row.operator("fresing.wear_back", text="", icon="LOOP_BACK")
        gap(layout)
        body = layout.column()
        body.enabled = bool(t.kind)
        ready_buttons(body, c if t.kind else None, "PANEL")
        gap(body)
        col = body.column(align=True)
        _DRAW.append((scene, c))
        try:
            for k in CO.SLIDERS:
                row = col.row(align=True)
                row.prop(s, f"wear_{k}_on", text="")
                sub = row.row(align=True)
                sub.active = c.on[CO.SLIDERS.index(k)]
                sub.prop(s, f"wear_{k}", slider=True)
            gap(body)
            body.prop(s, "wear_differ", slider=True)
        finally:
            _DRAW.pop()
        gap(layout)
        col = layout.column(align=True)
        col.operator("fresing.wear_all_alike", icon="LINKED")
        col.operator("fresing.wear_group_make", icon="ADD")
        if t.kind == "set":
            row = col.row(align=True)
            row.prop(s, "wear_group_name", text="")
            row.operator("fresing.wear_group_drop", text="", icon="X")
        gap(layout)
        hint(layout, context, "Chipped edges show in rendered pictures, not in the Material preview")


CLASSES = (FRESING_OT_wear_back, FRESING_OT_wear_all_alike, FRESING_OT_wear_group_pick, FRESING_OT_wear_group_make,
           FRESING_OT_wear_group_drop, FRESING_MT_wear_group, FRESING_PT_wear)
