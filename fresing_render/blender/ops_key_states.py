"""Put things on the time line with plain buttons (task 0856b, study 0601 route e): what "Add to the animation" lists,
and the one operator behind every row of it.

``groups(scene)`` is the ONE list: the left panel (``ui_add_list.py``), **Add ▾** in the time line's header and **Add
here ▸** in its right-click menu all draw it. A row is a ``Row``: ``kind`` / ``name`` / ``more`` say what it is
(``thing_of`` makes the ``key_states.Thing`` when it is clicked, so a value is the one of that moment).

A click = ``fresing.key_add``: ``key_states.drop`` at the playhead (``at`` < 0) or at ``at`` seconds, the animation made
when there is none, the film built (up to ``ops_anim_bars.BIG`` objects; above it, it is marked out of date). One
click = one undo step. What came of it is in ``SAID`` for the row that was clicked: session memory, nothing is saved.
The hand-over note for 0856d and g: tasks/0856/LIST-API.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import bpy
from bpy.props import FloatProperty, StringProperty

from . import anim_bars, animation, key_states

SHORT = 10                   # rows a group shows; more than that: a search field
PLAYHEAD = -1.0              # ``at``: at the playhead


# ---------------------------------------------------------------------------
# what there is to add
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Row:
    """One thing that can be put on the time line. ``side``: a second button on the same row (its text, its ``more``)."""
    kind: str                       # HOME / POSE / CAMERA / VIEW / LEAD / WEATHER / JOINT
    name: str
    text: str
    icon: str
    more: str = ""
    side: tuple = ()
    inset: bool = False             # belongs to the row above it (a lead motion's stop)

    @property
    def key(self) -> tuple:
        return self.kind, self.name, self.more


@dataclass(frozen=True)
class Group:
    key: str
    title: str
    icon: str
    rows: list = field(default_factory=list)
    empty: str = ""                 # how to get the first one (grey), when there is none
    closed: bool = False


def _cameras(scene) -> list:
    from .steps import camera
    return [Row("CAMERA", c.name, c.name, "VIEW_CAMERA") for c in camera._cameras(scene)]


def _leads(scene) -> list:
    out = []
    for lm in scene.fresing.lead_motions:
        if not lm.in_menu:                             # only a part of others: not in the Lead motions menu either
            continue
        out.append(Row("LEAD", lm.name, lm.name, "PLAY", "whole", ("Back", "back")))
        out.extend(Row("LEAD", lm.name, st.name, "KEYFRAME", f"stop:{st.name}", inset=True) for st in lm.stops)
    return out


def _views(scene) -> list:
    from . import xviews
    return [Row("VIEW", v.name, v.name, "FULLSCREEN_EXIT", "100", ("Together", "0")) for v in xviews.views(scene)]


def value_text(j) -> str:
    from ..core import units
    from . import joints
    v = joints.get_value(j)
    return units.show(v, "angle", mdec=1) if j.kind == "ROTATE" else units.show(v, "size", mdec=1)


def part_joints(scene, ob) -> list:
    """The joints that move this part, the nearest first: its own, then the ones that one rides on. A joint that follows
    another, or a cable's speed, is not a place to go to: left out."""
    from . import joints, paths
    out, seen = [], set()
    while ob is not None and ob.name not in seen:
        seen.add(ob.name)
        j = joints.joint_of_object(scene, ob)
        if j is not None and not j.follows and j.name not in {x.name for x in out} and not paths.is_cable_joint(scene, j):
            out.append(j)
        ob = ob.parent
    return out


def _joints(scene, ob) -> list:
    return [Row("JOINT", j.name, f"{j.name} at {value_text(j)}", "CON_ROTLIKE" if j.kind == "ROTATE" else "CON_LOCLIKE")
            for j in part_joints(scene, ob)]


def _weathers() -> list:
    from ..core import weather
    return [Row("WEATHER", k, weather.PRESETS[k][0], "OUTLINER_DATA_LIGHTPROBE") for k in weather.PRESET_ORDER]


def groups(scene, ob=None) -> list:
    """Everything that can be added, in the order it is listed. ``ob``: the selected part."""
    from ..core.places import where
    from . import workspaces
    s = scene.fresing
    poses = [Row("POSE", p.name, p.name, "ARMATURE_DATA") for p in s.poses]
    out = [Group("pose", "Poses", "ARMATURE_DATA", [Row("HOME", "", "As in the CAD file", "HOME"), *poses],
                 "" if poses else f"No pose yet: move the machine, then + in {where('FRESING_PT_poses')}"),
           Group("camera", "Cameras", "VIEW_CAMERA", _cameras(scene), f"No camera yet: {where('FRESING_PT_camera')}"),
           Group("view", "Exploded views", "FULLSCREEN_EXIT", _views(scene),
                 "No exploded view yet: Fresing > Exploded views… on the top bar"),
           Group("lead", "Lead motions", "CON_ACTION", _leads(scene),
                 "No lead motion yet: Lead motions > Make one… on the top bar"),
           Group("joint", "Selected part", "RESTRICT_SELECT_OFF", _joints(scene, ob),
                 "Click a part that a joint moves: its joints stand here, each where it is now"),
           Group("weather", "Weather", "OUTLINER_DATA_LIGHTPROBE", _weathers(), closed=True)]
    hide = {"view": "poses.explode", "lead": "motion.lead_motions", "weather": "scene.weather"}
    out = [g if g.key == "pose" or not g.rows else replace(g, empty="") for g in out]
    return [g for g in out if g.key not in hide or workspaces.shows(scene, hide[g.key])
            or (g.key != "weather" and g.rows)]


def found(rows: list, text: str) -> tuple[list, int]:
    """(the rows to show, how many more there are) for what was typed in the search field: every word somewhere in
    the row; a stop shows with its lead motion's name too."""
    words = text.casefold().split()
    hits = [r for r in rows if all(w in f"{r.text} {r.name}".casefold() for w in words)]
    return hits[:SHORT], max(0, len(hits) - SHORT)


def thing_of(scene, kind: str, name: str, more: str = ""):
    """The ``key_states.Thing`` of a row, or None when it is gone (removed since the list was drawn)."""
    s = scene.fresing
    ks = key_states
    if kind == "HOME":
        return ks.home()
    if kind == "POSE":
        return ks.pose(name) if name in s.poses else None
    if kind == "CAMERA":
        cam = scene.objects.get(name)
        return ks.camera(cam) if cam is not None and cam.type == "CAMERA" else None
    if kind == "VIEW":
        from . import xviews
        return ks.view(name, float(more or 100.0)) if xviews.view_named(scene, name) is not None else None
    if kind == "LEAD":
        lm = s.lead_motions.get(name)
        if lm is None:
            return None
        if more.startswith("stop:"):
            st = lm.stops.get(more[5:])
            return ks.lead_to(name, st.at, st.name) if st is not None else None
        return ks.lead_whole(scene, name, back=more == "back")
    if kind == "WEATHER":
        return ks.Thing("WEATHER", {"wx_preset": name})
    if kind == "JOINT":
        from . import joints
        j = s.joints.get(name)
        return ks.joint(scene, name, joints.get_value(j)) if j is not None else None
    return None


# ---------------------------------------------------------------------------
# when, and what came of it
# ---------------------------------------------------------------------------

def playhead(scene, a=None) -> float:
    """The playhead in seconds of the animation (frame 1 = 0 s)."""
    a = a or animation.active(scene)
    fps = animation.fps_of(a) if a is not None else 25            # (a new animation's)
    return max(0.0, (scene.frame_current_final - 1.0) / fps)


SAID: dict = {}              # the last click: row (key), scene, frame, ok, text, at


def forget(*_args) -> None:
    SAID.clear()


def said(scene) -> dict:
    """What came of the last click – until the playhead goes somewhere else: then the words are about another moment."""
    return SAID if (SAID.get("scene"), SAID.get("frame")) == (scene.name, scene.frame_current) else {}


def _words(scene, a, got) -> str:
    bar = next((b for b in anim_bars.state_bars(scene, a) if b.index == got.index), None)
    from ..core import anim_bars as core
    text = core.key_words(bar.label, bar.role, got.start, got.end, bar.instant) if bar is not None else "Added"
    if got.replaced:
        text += " · in place of what was there"
    return " · ".join([text, *got.said])


def build_after(scene, a) -> str:
    """The film follows a click at once, as after a drag of a bar – also the first time –, up to ``BIG`` objects."""
    from . import ops_anim_bars
    if scene.fresing.anim_baked == a.name:
        return ops_anim_bars.rebuild(scene, a)                    # (its own keys that would move: it asks)
    if animation.object_count(scene) > ops_anim_bars.BIG or animation.hand_moves(scene, a):
        return " · Build & play to see it"
    animation.bake(scene, a)
    return " · built"


def add(scene, kind: str, name: str, more: str = "", at: float = PLAYHEAD) -> tuple[bool, str]:
    """Put a row's thing on the time line: (did it go, the words for the user). No undo step of its own."""
    s, key = scene.fresing, (kind, name, more)
    a = animation.active(scene)
    t = playhead(scene, a) if at < 0 else at
    thing = thing_of(scene, kind, name, more)
    new = False
    if thing is None:
        ok, text = False, f"'{name}' is not in the project any more"
    else:
        if a is None:
            a, new = _new_animation(scene), True
        got = key_states.drop(scene, a, thing, t)
        ok, text = got.ok, got.refused
        if ok:
            t = got.end if got.role == "STATE" else got.start
            text = _words(scene, a, got)
            frame = scene.frame_current
            with animation.growing():                             # (the time line never zooms in after a click)
                text += build_after(scene, a)
            if frame != scene.frame_current:                      # the playhead stays where the user put it
                scene.frame_set(frame)
        elif new:
            s.animations.remove(len(s.animations) - 1)            # nothing went in: no empty animation is left behind
    SAID.clear()
    SAID.update(row=key, scene=scene.name, frame=scene.frame_current, ok=ok, text=text, at=t)
    return ok, text


def _new_animation(scene):
    """As the + in 6 Animation makes one."""
    s = scene.fresing
    name = animation.unique_name(scene)
    a = s.animations.add()
    a.name = name
    if s.active_shot and s.active_shot in s.shots:
        a.start_shot = s.active_shot
    s.animations_index = len(s.animations) - 1
    return a


class FRESING_OT_key_add(bpy.types.Operator):
    """Puts this on the time line at the playhead"""

    bl_idname = "fresing.key_add"
    bl_label = "Add to the animation"
    bl_options = {"REGISTER", "UNDO"}

    kind: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    name: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    more: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    at: FloatProperty(default=PLAYHEAD, options={"HIDDEN", "SKIP_SAVE"},
                      description="The moment in seconds; below 0: at the playhead")

    @classmethod
    def description(cls, context, p):
        when = "at the playhead" if p.at < 0 else "there"
        what = {
            "HOME": "The whole machine stands as in the CAD file",
            "POSE": f"The machine stands in the pose '{p.name}'",
            "CAMERA": f"The film looks through the camera '{p.name}'",
            "VIEW": f"The exploded view '{p.name}' is {'together again' if p.more == '0' else 'apart'}",
            "JOINT": f"The joint '{p.name}' stands where it is now",
            "WEATHER": "The film has this weather",
        }.get(p.kind)
        if p.kind == "LEAD" and not p.more.startswith("stop:"):
            return (f"Plays the whole lead motion '{p.name}'{' backwards' if p.more == 'back' else ''} from the moment "
                    f"{when} on the time line")
        if p.kind == "LEAD":
            what = f"'{p.name}' has arrived at its stop '{p.more[5:]}'"
        if what is None:
            return cls.__doc__
        return (f"{what} at the moment {when} on the time line; the move to it starts where the one before it ended. "
                "On a key that is there already: takes its place. Ctrl+Z takes it off again")

    def execute(self, context):
        ok, text = add(context.scene, self.kind, self.name, self.more, self.at)
        if ok:
            context.scene.fresing.last_message = text
        self.report({"INFO"} if ok else {"WARNING"}, text)
        anim_bars.redraw_timelines()
        return {"FINISHED"} if ok else {"CANCELLED"}


# ---------------------------------------------------------------------------
# the place of a right click on the time line
# ---------------------------------------------------------------------------

PLACE = {"t": None}


def time_at(region, scene, x: float) -> float:
    """The moment under the mouse, landed as a dragged key does: half seconds, ends of bars, the playhead."""
    from ..core import anim_bars as core
    a = animation.active(scene)
    fps = animation.fps_of(a) if a is not None else 25
    view = anim_bars.View(region, fps)
    ends = core.ends_of(anim_bars.cached_bars(scene, a)) if a is not None and len(a.blocks) else []
    t = core.snap_key(view.seconds_of_x(x), ends, playhead(scene, a), fps, view.px_per_s, anim_bars.scale())
    return max(0.0, t) if math.isfinite(t) else 0.0


class FRESING_OT_key_place(bpy.types.Operator):
    """Remembers the moment under the mouse for Add here, then lets the click go on to the time line's own menu"""

    bl_idname = "fresing.key_place"
    bl_label = "Add here"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return anim_bars.is_timeline(context.area)

    def invoke(self, context, event):
        region = context.region
        PLACE["t"] = None
        if region is not None and region.type == "WINDOW":
            PLACE["t"] = time_at(region, context.scene, event.mouse_region_x)
        return {"PASS_THROUGH"}


CLASSES = (FRESING_OT_key_add, FRESING_OT_key_place)
_KEYMAPS: list = []
_HANDLERS = ("undo_post", "redo_post", "load_post")


@bpy.app.handlers.persistent
def _gone(*_args) -> None:
    forget()


def register() -> None:
    for name in _HANDLERS:
        those = getattr(bpy.app.handlers, name)
        if _gone not in those:
            those.append(_gone)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Dopesheet", space_type="DOPESHEET_EDITOR")
    for key in ("RIGHTMOUSE", "APP"):
        _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_key_place.bl_idname, key, "PRESS", head=True)))


def unregister() -> None:
    for name in _HANDLERS:
        those = getattr(bpy.app.handlers, name)
        if _gone in those:
            those.remove(_gone)
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
    forget()
