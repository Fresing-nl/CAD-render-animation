"""The right-click menu in the 3D view (task 0253, study 0222 package B).

Outside Full access (every workspace but Full access, the same switch as the quiet window: ``lock.blender_ui``) a
right-click in the 3D view does not open Blender's object menu (Delete, Duplicate, Join, Parent …) but a short
**Fresing** menu:

* on a part: the part becomes the selected one, as a left click would make it (in the pick mode "Subassembly" its
  subassembly), then **Find in ›** (task 0658, ``find_in.py``: every list the part is in – its row in 2 Structure
  first –, a click jumps to that row), **Zoom to it**, **Hide**, **Show only this**, **Show all** (when something
  is hidden or shown only), **Add a label here** (pointing at the clicked spot) and **Add joint here…** (the Motion
  panel's Add joint with this part: the axis pick starts);
* on empty space: **Zoom to all**, **Show all**;
* in the **Client view** only the viewing entries – and its Hide / Show only / Show all only hide in the view (as
  Blender's H does): nothing in the project, its renders or its built animation changes, and leaving the Client view
  shows those parts again.

How: an add-on key (right mouse and the Menu key in "Object Mode", ``lock._add_keys``) runs ``fresing.view_menu``,
whose ``poll`` is the quiet window, so in Full access Blender's own key opens Blender's menu. It picks the part under
the mouse (``HIT``) and opens Blender's ``VIEW3D_MT_object_context_menu`` – whose own draw is swapped for ours by
``quiet.swap``, so items other add-ons appended stay. In another mode than Object Mode (Full access only) Blender's
own draw. A Blender user who chose right-click select keeps Blender's (``poll``).
"""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatVectorProperty, StringProperty
from mathutils import Vector

from .areas import set_regions
from . import build, logic

MENU = "VIEW3D_MT_object_context_menu"
HIT = {"part": "", "target": "", "point": (0.0, 0.0, 0.0), "hidden": False, "client": False, "road": None,
       "face": -1,            # task 0658: the polygon under the click (a merged object's member for Find in)
       "copy": "",            # task 0798: a light copy of a pattern under the click
       "prop": "",            # task 0840b: a prop for scale under the click
       "ray": None}           # task 0553c: (area pointer, mouse in the region, ray origin, direction) of the right-click
DRAWN = [0]                  # the Fresing menu drawn (tests, the PC check)
REFS: list = [None, None]    # the part and target of the last right-click (task 0658; read through ``ref``)
OPENED = [0]                 # fresing.view_menu ran (tests)
CV_HIDE = "fr_cv_hide"       # per object: hidden in the view by the Client view's menu (not in the project)
ON = [False]                 # Blender's menu drawing is swapped for ours

# what the menu shows (tests, the guide, the PC check)
ON_PART = ("Find in", "Zoom to it",
           "Pick from list…",                                    # task 0553c
           "Hide",            # task 0658: Find in › (Show in 2 Structure is its first line)
           "Show only this", "Show all",
           "Fly around this", "Push in to this", "Follow this",  # tasks 0854c, 0854e: a ready-made camera move
           "Add a label here",
           "Add joint here…", "Weld to another part…",           # task 0319
           "Unlock so it can move",                              # "Lock in place" once unlocked (task 0307)
           "Move / turn…",                                        # task 0292
           "Drag over the ground",                                # task 0797 ("Drag 'NAME' over the ground": its machine)
           "Copy", "Paste here",                                  # task 0293 (Paste here once something was copied)
           "Use this set-up on…",                                 # task 0769 (on a sub-assembly or part, not a model)
           "Pattern…",                                            # task 0798
           "Let it float",                                        # task 0840b ("Take it out of the water" once it floats)
           "Sprays water…",                                       # task 0898c
           "Remove…")                                             # task 0292
ON_PROP = ("Let it float", "Drag over the ground", "Zoom to all", "Show all", "Paste")       # task 0840b
ON_EMPTY = ("Zoom to all", "Show all", "Paste")
CLIENT_DROPS = ("Fly around this", "Push in to this", "Follow this", "Add a label here", "Add joint here…", "Weld to another part…", "Unlock so it can move", "Move / turn…",
                "Drag over the ground", "Remove…", "Copy", "Paste here", "Paste", "Use this set-up on…", "Pattern…",
                "Let it float", "Sprays water…")


def _quiet() -> bool:
    from . import lock
    return lock.tabs_hidden()


def client(scene) -> bool:
    if scene is None or getattr(scene, "fresing", None) is None:
        return False
    from . import workspaces
    return workspaces.locked(scene)


def _model(ob):
    """The model object (part or assembly) for a hit: a sticker or other child counts as the part under it."""
    while ob is not None and ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
        ob = ob.parent
    return ob


def _subtree(scene, ob) -> list:
    return [ob] + logic.descendants(ob, logic.cached_tree(scene))


def anything_hidden(scene) -> bool:
    """Is there something Show all would bring back?"""
    if client(scene):
        return any(CV_HIDE in o for o in scene.objects) or bool(stray_hidden(scene))
    if scene.fresing.isolated:
        return True
    return any(o.get("fr_hidden") and not o.get(build.PROP_EXCLUDED) for o in scene.objects
               if o.get(build.PROP_KIND) in build.MODEL_KINDS)


def target_of(scene, ob):
    """What a left click on ``ob`` selects: the app's one pick rule (``logic.pick_target``, task 0553a) – the part or
    the sub-assembly at the user's level of its chain."""
    return logic.pick_target(scene, ob) or ob


def select(context, target, active) -> None:
    """Select ``target`` (and what is under it) as a left click does; ``active`` becomes the active object."""
    from . import handlers
    from . import tree as tree_mod
    scene = context.scene
    for o in list(context.selected_objects):
        o.select_set(False)
    for o in _subtree(scene, target):
        if o.visible_get() and not o.hide_select:
            try:
                o.select_set(True)
            except RuntimeError:
                pass
    if active is not None and active.visible_get() and not active.hide_select:
        handlers.ignore_next(active)           # keep exactly this selection (the handler would make the same)
        context.view_layer.objects.active = active
    tree_mod.follow_view(scene, target)


def ref(i: int, name: str):
    """The object of the last right-click (0: the part, 1: the target) when it still is the one named ``name``; else
    the lookup by name. Never kept past the next right-click."""
    ob = REFS[i] if 0 <= i < len(REFS) else None
    if ob is not None:
        try:
            if ob.name == name:
                return ob
        except ReferenceError:
            REFS[i] = None
    return bpy.data.objects.get(name) if name else None


def pick(context, hit) -> None:
    """Remember what a right-click landed on (``hit`` = (object, polygon, location, normal) or None) and select it
    outside the Client view."""
    scene = context.scene
    ob = _model(hit[0]) if hit else None
    is_client = client(scene)
    HIT.update(part="", target="", point=(0.0, 0.0, 0.0), client=is_client, face=-1, ray=None, copy="", prop="", road=None)
    REFS[:] = [None, None]
    if hit and not is_client and hit[0].get("fr_pattern"):       # task 0798: a pattern's light copy
        from . import ops_pattern
        HIT["copy"] = hit[0].name
        ops_pattern._select_only(context, hit[0])
    if ob is not None:
        target = target_of(scene, ob)
        REFS[:] = [ob, target]           # task 0658: Find in takes them as they are (a name lookup costs ~8 ms at 100k)
        HIT.update(part=ob.name, target=target.name, point=tuple(hit[2]),
                   face=int(hit[1]) if ob is hit[0] and hit[1] is not None else -1)
        if not is_client:
            select(context, target, ob)
        else:
            from . import lock
            lock.LAST_PICK[0] = ob.name      # task 0421: Measure's size follows the last click there too
    elif hit and not is_client and not HIT["copy"]:              # task 0840b: a prop for scale, selected as a left click does
        from . import ground_drag
        prop = ground_drag._top_prop(hit[0])
        if prop is not None:
            HIT.update(prop=prop.name, point=tuple(hit[2]))
            for o in list(context.selected_objects):
                o.select_set(False)
            if prop.visible_get() and not prop.hide_select:
                prop.select_set(True)
                context.view_layer.objects.active = prop
        else:
            from . import ops_drive_road                         # task 0847d: a road, with what drives still selected
            HIT["road"] = ops_drive_road.road_under(scene, hit)
    HIT["hidden"] = anything_hidden(scene)


def remember_ray(context, event) -> None:
    """Task 0553c: where the right-click was, so "Pick from list…" opens the list there (None: not on a part)."""
    HIT["ray"] = None
    if event is None:
        return
    from . import hover
    try:
        ray = hover._region_ray(context, event)
    except (AttributeError, ReferenceError):
        ray = None
    if ray is not None:
        region = ray[0]
        HIT["ray"] = (context.area.as_pointer(), (event.mouse_x - region.x, event.mouse_y - region.y),
                      tuple(ray[1]), tuple(ray[2]))


# ---------------------------------------------------------------------------
# the menu
# ---------------------------------------------------------------------------

def _shows(scene, fid: str) -> bool:
    """Task 0333: an entry is drawn only when the project's workspace shows its function."""
    from . import workspaces
    return workspaces.shows(scene, fid)


def _draw_copy(layout, context, name: str) -> bool:
    """Task 0798: the entries on a pattern's light copy (it has no parts: no part entries)."""
    from . import pattern, ui_pattern
    p, c = pattern.of_copy(context.scene, bpy.data.objects.get(name))
    if c is None:
        return False
    layout.label(text=f"Light copy of {pattern.name_of(p.source)}", icon="OUTLINER_OB_EMPTY")
    layout.separator()
    ui_pattern.draw_copy(layout, context, p, c)
    layout.separator()
    layout.operator_context = "INVOKE_DEFAULT"
    layout.operator("fresing.pattern", text="Change the pattern…", icon="MOD_ARRAY").key = p.key
    return True


def _draw(self, context):
    """The Fresing menu in place of Blender's own object menu (outside Full access, Object Mode)."""
    if context.mode != "OBJECT" or not _quiet():
        from . import quiet
        orig = quiet.blender_draw(getattr(bpy.types, MENU))
        if orig is not None:
            return orig(self, context)
        return None
    DRAWN[0] += 1
    layout = self.layout
    layout.operator_context = "EXEC_DEFAULT"
    ob = ref(1, HIT["target"]) if HIT["target"] else None       # (task 0658: no name lookup per draw)
    if HIT.get("copy") and _draw_copy(layout, context, HIT["copy"]):
        return None
    if ob is None:
        prop = bpy.data.objects.get(HIT["prop"]) if HIT["prop"] else None
        if prop is not None:                     # task 0840b
            layout.label(text=prop.name, icon="OBJECT_DATA")
            layout.separator()
            _draw_float(layout, context, prop)
            if _shows(context.scene, "structure.place"):
                layout.operator_context = "INVOKE_DEFAULT"
                layout.operator("fresing.ground_drag", text=drag_text(context), icon="VIEW_PAN")
                layout.operator_context = "EXEC_DEFAULT"
            layout.separator()
        if HIT["road"] is not None and _shows(context.scene, "motion.drive_road"):      # task 0847d
            layout.operator_context = "INVOKE_DEFAULT"
            op = layout.operator("fresing.drive_road", text="Drive along this road…", icon="AUTO")
            op.here, op.at = True, HIT["road"]
            layout.operator_context = "EXEC_DEFAULT"
            layout.operator("fresing.road_bump", text="Speed bump here", icon="SPHERECURVE").at = HIT["road"]
            layout.separator()
        layout.operator("fresing.ctx_zoom", text="Zoom to all", icon="VIEWZOOM").part = ""
        layout.operator("fresing.ctx_show_all", text="Show all", icon="HIDE_OFF")
        from . import ops_copy                   # task 0293: a copy beside the original
        if not HIT["client"] and ops_copy.can_paste(context.scene):
            layout.separator()
            layout.operator("fresing.paste", text="Paste", icon="PASTEDOWN")
        return None
    layout.label(text=ob.get(build.PROP_NAME, ob.name), icon="OBJECT_DATA")
    from . import find_in
    if find_in.offered(context.scene, HIT["client"]):       # task 0658 (Show in 2 Structure is its first line)
        layout.menu("FRESING_MT_find_in", text="Find in", icon="VIEWZOOM")
    layout.separator()
    layout.operator("fresing.ctx_zoom", text="Zoom to it", icon="ZOOM_SELECTED").part = ob.name
    layout.operator_context = "INVOKE_DEFAULT"         # task 0553c (owner Q4): the way in without Alt+click
    layout.operator("fresing.pick_from_list", text="Pick from list…", icon="OUTLINER").here = True
    layout.operator_context = "EXEC_DEFAULT"
    sc = context.scene
    layout.separator()
    layout.operator("fresing.ctx_hide", text="Hide", icon="HIDE_ON").part = ob.name
    layout.operator("fresing.ctx_only", text="Show only this", icon="SOLO_ON").part = ob.name
    if HIT["hidden"]:
        layout.operator("fresing.ctx_show_all", text="Show all", icon="HIDE_OFF")
    if HIT["client"]:
        return None
    layout.separator()
    if _shows(sc, "animation.camera_moves"):                 # task 0854c: a camera step at the playhead
        for move, text, icon in (("ORBIT", "Fly around this", "ORIENTATION_GIMBAL"),
                                 ("PUSH_IN", "Push in to this", "ZOOM_IN"),
                                 ("FOLLOW", "Follow this", "CON_FOLLOWTRACK")):
            op = layout.operator("fresing.camera_move_add", text=text, icon=icon)
            op.move, op.part = move, ob.name
        layout.separator()
    if _shows(sc, "animation.labels"):
        op = layout.operator("fresing.ctx_label", text="Add a label here", icon="FONT_DATA")
        op.part, op.point = HIT["part"], HIT["point"]
    layout.operator_context = "INVOKE_DEFAULT"
    if _shows(sc, "joints.rotate"):
        layout.operator("fresing.ctx_joint", text="Add joint here…", icon="CON_PIVOT").part = ob.name
    if _shows(sc, "looks.welds"):
        op = layout.operator("fresing.ctx_weld", text="Weld to another part…", icon="MOD_BEVEL")   # task 0319
        op.part, op.point = HIT["part"] or ob.name, HIT["point"]
    from . import place                          # task 0307: G / R move it once it is unlocked
    layout.operator_context = "EXEC_DEFAULT"
    if _shows(sc, "structure.move"):
        text = place.menu_text(ob)
        layout.operator("fresing.ctx_unlock", text=text, icon="UNLOCKED" if text.startswith("Unlock") else "LOCKED"
                        ).part = ob.name
    layout.operator_context = "INVOKE_DEFAULT"     # task 0292: Place in a window of its own, Remove… (lists what goes)
    if _shows(sc, "structure.place"):
        layout.operator("fresing.place_window", text="Move / turn…", icon="OBJECT_ORIGIN")
        layout.operator("fresing.ground_drag", text=drag_text(context), icon="VIEW_PAN")     # task 0797
    layout.operator_context = "EXEC_DEFAULT"     # task 0293: Copy, Paste here (where the right-click was)
    from . import ops_copy
    if _shows(sc, "structure.copy"):
        layout.operator("fresing.copy", text="Copy", icon="COPYDOWN")
        if ops_copy.can_paste(context.scene):
            op = layout.operator("fresing.paste", text="Paste here", icon="PASTEDOWN")
            op.here, op.point = True, HIT["point"]
    layout.operator_context = "INVOKE_DEFAULT"
    if _shows(sc, "structure.use_setup_on") and build.logical_parent(ob) is not None:     # task 0769
        layout.operator("fresing.use_setup_on", text="Use this set-up on…", icon="LINKED").source = ob.name
    if _shows(sc, "structure.pattern"):          # task 0798: copies in a row, grid, circle or line; one of them
        layout.operator("fresing.pattern", text="Pattern…", icon="MOD_ARRAY").source = ob.name
        from . import pattern, ui_pattern
        p, c = pattern.of_copy(sc, ob)
        if c is not None:
            ui_pattern.draw_copy(layout, context, p, c)
    if _shows(sc, "structure.split_bodies"):     # task 0760: a part of several bodies, and the way back
        from . import bodies
        part = ref(1, HIT["part"]) if HIT["part"] else ob
        if bodies.body_count(part):
            layout.operator("fresing.split_bodies", text="Split into its bodies…", icon="MOD_EXPLODE").part = part.name
        elif bodies.split_parent(part) is not None or bodies.is_split(ob):
            layout.operator("fresing.one_part_again", text="One part again…", icon="MESH_CUBE").part = (
                part.name if bodies.split_parent(part) is not None else ob.name)
    _draw_float(layout, context, ob)             # task 0840b
    _draw_jet(layout, context, ref(1, HIT["part"]) if HIT["part"] else ob)       # task 0898c
    if _shows(sc, "structure.remove"):
        layout.separator()
        layout.operator("fresing.remove", text="Remove…", icon="TRASH")
    return None


def _draw_float(layout, context, ob) -> None:
    """Task 0840b: Let it float, or out of the water again."""
    from . import floaters
    if not _shows(context.scene, "offshore.float"):
        return
    layout.operator_context = "EXEC_DEFAULT"
    if floaters.item_of(context.scene, ob) is not None:
        layout.operator("fresing.float_remove", text="Take it out of the water", icon="MOD_OCEAN").selected = True
    else:
        layout.operator("fresing.float_add", text="Let it float", icon="MOD_OCEAN")


def _draw_jet(layout, context, ob) -> None:
    """Task 0898c: water out of the part that was right-clicked, where it was clicked."""
    if not _shows(context.scene, "scene.jets"):
        return
    layout.operator_context = "INVOKE_DEFAULT"
    op = layout.operator("fresing.jet_add", text="Sprays water…", icon="MOD_FLUIDSIM")
    op.here, op.part = True, ob.name


def drag_text(context) -> str:
    """"Drag over the ground" – with the machine's name when the part right-clicked is locked and its whole machine goes."""
    from . import ground_drag
    objs, offered, _why = ground_drag.what_moves(context)
    if not (offered and objs):
        return "Drag over the ground"
    name = ground_drag.name_of(objs[0])
    return f"Drag '{name if len(name) <= 28 else name[:27] + '…'}' over the ground"


TITLE = "Fresing"             # task 0388 (0380 row 30): the menu's title – Blender's own says "Object"


def open_menu(context) -> None:
    """Open the menu with the app's title: Blender's ``wm.call_menu`` titles it with the menu class's label ("Object"),
    which a registered class cannot change. The draw list is drawn as Blender would – the Fresing menu (swapped in
    for Blender's own entry) and the items other add-ons appended."""
    cls = getattr(bpy.types, MENU, None)
    if cls is None or context.window_manager is None or bpy.app.background:
        return
    from . import quiet
    funcs = list(quiet.draw_funcs(cls))

    def draw(menu, ctx):
        for fn in funcs:
            try:
                fn(menu, ctx)
            except Exception as exc:  # noqa: BLE001 - another add-on's item must not empty the menu
                print("Fresing Render: a right-click menu item not drawn:", exc)
    context.window_manager.popup_menu(draw, title=TITLE, icon="NONE")


def apply(quiet_on: bool) -> None:
    """Swap Blender's own object-menu drawing for the Fresing menu (``quiet_on``) or put it back."""
    if bpy.app.background:
        return
    cls = getattr(bpy.types, MENU, None)
    if cls is None:
        return
    from . import quiet
    if quiet_on:
        ON[0] = quiet.swap(cls, _draw)
    else:
        quiet.unswap(cls)
        ON[0] = False


def unhide_client(scene=None) -> int:
    """Show again what the Client view's menu hid in the view (the Client view is left). Returns how many."""
    obs = [o for o in (scene.objects if scene is not None else bpy.data.objects) if CV_HIDE in o]
    for o in obs:
        del o[CV_HIDE]
    logic.set_eyes(obs, False)
    return len(obs)


def _hide_client(objs) -> None:
    """Hide in the view only, marked so that Show all and leaving the Client view show them again."""
    hide = [o for o in objs if not o.hide_get()]
    logic.set_eyes(hide, True)
    for o in hide:
        o[CV_HIDE] = True


def stray_hidden(scene) -> list:
    """Task 0421 (hunt 10 row 3): model parts hidden in the view only, not by the project – Blender's own H / Shift+H
    hid them (before 0421 in the Client view too, and a project saved so opened empty). The project's own hides
    (Hide, Show only, Clean-up) hide in the render too, so a part shown in the render but hidden in the view is one of
    these. Helper objects (joint and cylinder empties) are no model parts: they are never shown."""
    out = []
    for o in scene.objects:
        if o.get(build.PROP_KIND) not in build.MODEL_KINDS or o.get(build.PROP_EXCLUDED) or o.hide_render:
            continue
        try:
            if o.hide_get():
                out.append(o)
        except RuntimeError:
            pass
    return out


def show_all_client(scene) -> int:
    """The Client view's Show all: what its menu and its H keys hid, and what Blender's own hide left hidden."""
    n = unhide_client(scene)
    return n + logic.set_eyes(stray_hidden(scene), False)


# ---------------------------------------------------------------------------
# the operators
# ---------------------------------------------------------------------------

def _view(context):
    """(area, region, region_3d) of the 3D view the menu was opened in (else the first one)."""
    areas = [context.area] if context.area is not None and context.area.type == "VIEW_3D" else []
    screen = context.screen
    areas += [a for a in (screen.areas if screen is not None else ()) if a.type == "VIEW_3D"]
    for area in areas:
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
        if region is not None and region.data is not None:
            return area, region, region.data
    return None, None, None


def frame(context, objs) -> bool:
    """Zoom the 3D view onto these objects (their boxes). Works where they cannot be selected (the Client view)."""
    area, _region, rv3d = _view(context)
    if rv3d is None:
        return False
    pts = []
    for o in objs:
        if o.type == "MESH" and o.visible_get():
            m = o.matrix_world
            pts += [m @ Vector(c) for c in o.bound_box]
    if not pts:
        return False
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    radius = max((hi - lo).length / 2, 0.005)
    if rv3d.view_perspective == "CAMERA":
        rv3d.view_perspective = "PERSP"
    lens = getattr(area.spaces.active, "lens", 50.0) or 50.0
    half = math.atan(36.0 / (2 * lens))                    # half the view's angle (a 36 mm frame)
    rv3d.view_location = (lo + hi) / 2
    rv3d.view_distance = radius / math.sin(half) * 1.05
    area.tag_redraw()
    return True


def _model_objects(scene) -> list:
    return [o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS]


class _OnPart:
    part: StringProperty(name="Part", options={"SKIP_SAVE", "HIDDEN"})

    def _ob(self, context):
        ob = bpy.data.objects.get(self.part) if self.part else None
        if ob is None or ob.name not in context.scene.objects:
            self.report({"WARNING"}, "Right-click a part in the 3D view first")
            return None
        return ob


class FRESING_OT_view_menu(bpy.types.Operator):
    """Right-click in the 3D view: makes the part under the mouse the selected one and opens a short Fresing menu – zoom
    to it, find it in the app's lists (Find in), hide it, show only it, put a label on it or add a joint. On empty space: Zoom to all
    and Show all. Fresing > Show > Show all of Blender gives you Blender's own right-click menu"""

    bl_idname = "fresing.view_menu"
    fr_client_view = "the right-click menu's viewing entries (task 0253)"
    bl_label = "Fresing menu"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        if not _quiet() or context.area is None or context.area.type != "VIEW_3D" or context.mode != "OBJECT":
            return False
        scene = context.scene
        if scene is None or getattr(scene, "fresing", None) is None:
            return False
        from .maker_roads_view import point_under
        from . import drive_view
        if point_under(context) or drive_view.under(context):    # task 0629c / 0846c: a road's point, a path has its own
            return False
        try:                                    # a Blender user who chose right-click select keeps Blender's
            kc = context.window_manager.keyconfigs.active
            if kc.preferences is not None and getattr(kc.preferences, "select_mouse", "LEFT") == "RIGHT":
                return False
        except AttributeError:
            pass
        return True

    def invoke(self, context, event):
        from .ops_motion import _raycast, over_panel
        OPENED[0] += 1
        hit = None if over_panel(context, event) else _raycast(context, event, copies=True)
        pick(context, hit)
        remember_ray(context, event if hit is not None else None)
        open_menu(context)
        return {"FINISHED"}

    def execute(self, context):             # scripts and tests: the menu on what was picked last
        open_menu(context)
        return {"FINISHED"}


class FRESING_OT_ctx_zoom(_OnPart, bpy.types.Operator):
    """Zooms the 3D view onto this part (or, on empty space, onto the whole model). The camera does not move: it only
    changes how you look at the model"""

    bl_idname = "fresing.ctx_zoom"
    fr_client_view = "the right-click menu's viewing entries (task 0253)"
    bl_label = "Zoom to it"

    @classmethod
    def description(cls, context, props):
        if props is not None and not props.part:
            return "Zooms the 3D view out to the whole model. The camera does not move: it only changes how you look at it"
        return "Zooms the 3D view onto this part. The camera does not move: it only changes how you look at the model"

    def execute(self, context):
        if not self.part:
            area, region, rv3d = _view(context)
            if region is None:
                return {"CANCELLED"}
            # task 0712: the app's Show the whole model (the model only), not Blender's Frame All, which takes the
            # sea, the hall and the props for scale too (the crane became a speck)
            with context.temp_override(area=area, region=region):
                return bpy.ops.fresing.view_whole()
        ob = self._ob(context)
        if ob is None or not frame(context, _subtree(context.scene, ob)):
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_ctx_tree(_OnPart, bpy.types.Operator):
    """Shows this part in 2 Structure: its row is opened, picked and scrolled into view in the side panel"""

    bl_idname = "fresing.ctx_tree"
    fr_client_view = "the right-click menu's viewing entries (task 0253)"
    bl_label = "Show in 2 Structure"

    def execute(self, context):
        from . import panels
        from . import tree as tree_mod
        ob = self._ob(context)
        if ob is None:
            return {"CANCELLED"}
        scene = context.scene
        row = tree_mod.row_of(scene, ob)
        if row is None:
            tree_mod.rebuild(scene)
            row = tree_mod.row_of(scene, ob)
        if row is None:
            self.report({"WARNING"}, "This part has no row in 2 Structure")
            return {"CANCELLED"}
        tree_mod.reveal(scene.fresing, row)
        tree_mod._set_index_quietly(scene.fresing, row)
        panels.open_to("FRESING_PT_structure")
        area, _region, _rv3d = _view(context)
        if area is not None:
            sp = area.spaces.active
            if not sp.show_region_ui:
                set_regions(area, show_region_ui=True)
            for r in area.regions:
                if r.type == "UI":
                    try:
                        if r.active_panel_category != "Fresing":
                            r.active_panel_category = "Fresing"
                    except (AttributeError, TypeError):
                        pass
                    r.tag_redraw()
        self.report({"INFO"}, f"{ob.get(build.PROP_NAME, ob.name)}: picked in 2 Structure")
        return {"FINISHED"}


def _take_build_off(op, context) -> None:
    from .ops_main import _take_build_off as off
    off(op, context)


class FRESING_OT_ctx_hide(_OnPart, bpy.types.Operator):
    """Hides this part (also in renders), as Hide selected does; Show all brings it back. After Build it takes the built
    animation off: Build again. In the Client view it only hides it in the view"""

    bl_idname = "fresing.ctx_hide"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    fr_client_view = "in the Client view they hide in the view only (task 0253)"
    bl_label = "Hide"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        ob = self._ob(context)
        if ob is None:
            return {"CANCELLED"}
        scene = context.scene
        if client(scene):
            _hide_client(_subtree(scene, ob))
            return {"FINISHED"}
        _take_build_off(self, context)
        logic.set_hidden(ob, True, logic.Tree(scene))
        scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_ctx_only(_OnPart, bpy.types.Operator):
    """Shows only this part (or subassembly), as Show only selected does; Show all brings everything back. After Build
    it takes the built animation off: Build again. In the Client view it only hides the rest in the view"""

    bl_idname = "fresing.ctx_only"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    fr_client_view = "in the Client view they hide in the view only (task 0253)"
    bl_label = "Show only this"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from . import tree as tree_mod
        ob = self._ob(context)
        if ob is None:
            return {"CANCELLED"}
        scene = context.scene
        keep = _subtree(scene, ob)
        if client(scene):
            names = {o.name for o in keep}
            p = build.logical_parent(ob)
            while p is not None:
                names.add(p.name)
                p = build.logical_parent(p)
            _hide_client([o for o in _model_objects(scene) if o.name not in names])
            return {"FINISHED"}
        _take_build_off(self, context)
        tree_mod.show_only(scene, keep, ob.get(build.PROP_NAME, ob.name))
        return {"FINISHED"}


class FRESING_OT_ctx_show_all(bpy.types.Operator):
    """Shows every hidden part again and ends Show only (parts removed with Clean-up stay hidden). After Build it takes
    the built animation off: Build again. In the Client view it shows what this menu hid"""

    bl_idname = "fresing.ctx_show_all"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    fr_client_view = "in the Client view they hide in the view only (task 0253)"
    bl_label = "Show all"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from .tree import ISO_HIDDEN
        scene = context.scene
        if client(scene):
            show_all_client(scene)
            return {"FINISHED"}
        _take_build_off(self, context)
        logic.show_every(scene)                  # as 2 Structure's Show all (ops_main.FRESING_OT_show_all)
        for ob in scene.objects:
            if ISO_HIDDEN in ob:
                del ob[ISO_HIDDEN]
        scene.fresing.isolated = ""
        scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_ctx_label(_OnPart, bpy.types.Operator):
    """Adds a label pointing at the spot you right-clicked on this part. Type its words in 6 Animation > Labels, which
    opens"""

    bl_idname = "fresing.ctx_label"
    bl_label = "Add a label here"
    bl_options = {"REGISTER", "UNDO"}

    point: FloatVectorProperty(size=3, subtype="XYZ", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.fresing.model_count > 0

    def execute(self, context):
        from . import callouts, panels
        ob = self._ob(context)
        if ob is None:
            return {"CANCELLED"}
        point = Vector(self.point) if any(self.point) else ob.matrix_world.translation
        callouts.add(context.scene, ob, point, "Label")
        context.scene.fresing.last_message = f"Label added on '{ob.name}'"
        panels.open_to("FRESING_PT_labels")
        self.report({"INFO"}, "Label added: type its words in 6 Animation > Labels")
        return {"FINISHED"}


class FRESING_OT_ctx_joint(_OnPart, bpy.types.Operator):
    """Adds a joint that moves this part (or its subassembly): it is selected and Add joint starts – then click its
    pivot on the model (a hole or shaft, or a flat face). Esc cancels"""

    bl_idname = "fresing.ctx_joint"
    bl_label = "Add joint here…"

    def invoke(self, context, event):
        ob = self._ob(context)
        if ob is None:
            return {"CANCELLED"}
        select(context, ob, ob)
        bpy.ops.fresing.joint_add("INVOKE_DEFAULT")
        return {"FINISHED"}

    def execute(self, context):
        return self.invoke(context, None)


class FRESING_OT_cv_hide_key(bpy.types.Operator):
    """H, Shift+H and Alt+H in the Client view: H hides the part under the mouse, Shift+H shows only it, Alt+H shows
    everything again – in the view only, as the right-click menu's Hide, Show only this and Show all. The project
    stays as it is: leaving the Client view shows those parts again. Outside the Client view the keys are Blender's"""

    bl_idname = "fresing.cv_hide_key"
    fr_client_view = "H keys hide in the view only (task 0421)"
    bl_label = "Hide in the view"
    bl_options = {"INTERNAL"}

    mode: EnumProperty(items=[("HIDE", "Hide", ""), ("ONLY", "Show only this", ""), ("ALL", "Show all", "")],
                       default="HIDE", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        from . import lock
        return bool(lock.ON[0] and context.area is not None and context.area.type == "VIEW_3D"
                    and client(context.scene))

    def invoke(self, context, event):
        if self.mode == "ALL":
            return self.execute(context)
        from .ops_motion import _raycast, over_panel
        hit = None if over_panel(context, event) else _raycast(context, event)
        pick(context, hit)
        if not HIT["target"]:
            self.report({"INFO"}, "Point at a part with the mouse, then press "
                        + ("H" if self.mode == "HIDE" else "Shift+H"))
            return {"CANCELLED"}
        return self.execute(context)

    def execute(self, context):
        if self.mode == "ALL":
            n = show_all_client(context.scene)
            self.report({"INFO"}, "Everything is shown again" if n else "Nothing is hidden")
            return {"FINISHED"}
        op = bpy.ops.fresing.ctx_hide if self.mode == "HIDE" else bpy.ops.fresing.ctx_only
        op("EXEC_DEFAULT", part=HIT["target"])
        self.report({"INFO"}, "Hidden in the view only: Alt+H or right-click > Show all brings it back"
                    if self.mode == "HIDE" else "The rest is hidden in the view only: Alt+H shows everything again")
        return {"FINISHED"}


CLASSES = (FRESING_OT_cv_hide_key, FRESING_OT_view_menu, FRESING_OT_ctx_zoom, FRESING_OT_ctx_tree, FRESING_OT_ctx_hide, FRESING_OT_ctx_only,
           FRESING_OT_ctx_show_all, FRESING_OT_ctx_label, FRESING_OT_ctx_joint)


def register() -> None:
    pass


def unregister() -> None:
    cls = getattr(bpy.types, MENU, None)
    if cls is not None:
        from . import quiet
        quiet.unswap(cls)
    ON[0] = False
