"""Right-click **Find in ›** (task 0658, owner 12 Dec 2026): every place the app knows a part, one click to its row.

The right-click menu (``context_menu._draw``) has one line ``Find in ›`` under the part's name; this module draws the
sub-menu and does the jump.

* **The places** (``part_rows.places_of`` + the part's row in 2 Structure) are worked out when the sub-menu is first
  drawn – not when the right-click menu opens – and kept for that right-click (Blender draws a menu many times).
  One pass over the lists' rows; never one over every part (``part_rows.PLACE_PASSES`` counts them,
  ``part_rows.GROUP_SCANS`` stays).
* **Sections** in this order, empty ones left out: Structure · Paint group · Painted faces · Joints · Other lists
  (``core/find_in.py``). At most 12 lines; past that the last is "All n places…": a window with the same sections and
  a filter box (``fresing.find_in_all``).
* **A click** (``fresing.find_in_go``) does what "Show in 2 Structure" did, for that list: the row's parent rows first
  (a cable before its contacts), the row picked through the list's own index (so task 0476b shows its parts in that
  list's look), its panel and fold opened, the side panel shown on the Fresing tab. Painted faces: the group picked in
  3 Looks, the picture showing only those faces. Joints and mechanisms through their own index (their arrow).
* A list whose panel the workspace hides: greyed, its tooltip says where it is. The **Client view**: only the lists it
  shows. The jump changes list indexes only: it is allowed in the Client view (``fr_client_view``).
"""

from __future__ import annotations

import bpy
from bpy.props import StringProperty

from .areas import set_regions
from ..core import find_in as F
from . import build

_C: dict = {"key": None, "places": [], "part": ""}     # the places of the last right-click
MADE = [0]                                              # + 1 each time the places are worked out (tests)


# ---------------------------------------------------------------------------
# the places
# ---------------------------------------------------------------------------

def _hidden(scene, key: str) -> bool:
    """The list's panel (or a panel above it) is not in this project's workspace."""
    from . import panels, workspaces
    info = F.LISTS.get(key)
    if info is None or not info.panel:
        return False
    name, seen = info.panel, set()
    while name and name not in seen:
        seen.add(name)
        if workspaces.panel_hidden(scene, name):
            return True
        name = panels.PARENT.get(name, "")
    return False


def offered(scene, client: bool) -> bool:
    """Is "Find in" on the right-click menu? Always, except in a Client view that shows none of the lists (then the
    sub-menu could only say "Not in any list"). Reads the workspace only – no part."""
    if not client:
        return True
    return any(info.panel and not _hidden(scene, key) for key, info in F.LISTS.items())


def where(key: str) -> str:
    """"4 Motion > Joints" – where the list is shown."""
    from ..core import places
    info = F.LISTS.get(key)
    if info is None:
        return ""
    if not info.panel:
        return "the Lead motions window"
    try:
        return places.where(info.panel)
    except KeyError:
        return ""


def _structure(scene, ob) -> F.Place:
    names, x = [], ob
    while x is not None and x.get(build.PROP_KIND) in build.MODEL_KINDS and len(names) < 40:
        names.append(x.get(build.PROP_NAME, x.name))
        x = build.logical_parent(x)
    return F.Place("structure", "tree", (), F.chain_text(list(reversed(names))), part=ob.name)


def places(scene, part, target=None, face: int = -1, client: bool = False) -> list:
    """Every place of ``part`` (the clicked object), in the menu's order: its row in 2 Structure (and the row of
    ``target`` – what the click picked – when that is a sub-assembly above it) and every list row that holds it. In
    the Client view only the lists it shows; elsewhere a list the workspace hides is marked ``hidden``."""
    from . import part_rows
    MADE[0] += 1
    found = []
    if target is not None and target != part:
        found.append(_structure(scene, target))
    found.append(_structure(scene, part))
    try:
        found += part_rows.places_of(scene, part, face)
    except Exception as e:  # noqa: BLE001 - a list the app cannot read leaves the rest
        print(f"Fresing: Find in could not read every list: {e}")
    out = []
    for p in F.ordered(found):
        hidden = _hidden(scene, p.key)
        if client and (hidden or not F.LISTS[p.key].panel):
            continue
        out.append(F.Place(p.section, p.key, p.path, p.label, how=p.how, faces=p.faces, sets=p.sets, part=p.part,
                           hidden=hidden, where=where(p.key)))
    return out


def current(context) -> list:
    """The places of the part the last right-click landed on, worked out once per right-click."""
    from . import context_menu as cm
    scene = context.scene
    key = (cm.OPENED[0], cm.HIT["part"], cm.HIT["target"], cm.HIT.get("face", -1), cm.HIT["client"],
           getattr(scene, "name", ""))
    if _C["key"] != key:
        part = cm.ref(0, cm.HIT["part"]) if cm.HIT["part"] else cm.ref(1, cm.HIT["target"])
        target = cm.ref(1, cm.HIT["target"]) if cm.HIT["target"] else None
        got = places(scene, part, target, cm.HIT.get("face", -1), cm.HIT["client"]) if part is not None else []
        _C.update(key=key, places=got, part=part.name if part is not None else "")
    return _C["places"]


def drop() -> None:
    _C.update(key=None, places=[], part="")


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

def _entry(layout, p: F.Place) -> None:
    row = layout.row()
    row.active = not p.hidden
    if p.key == "tree" and not p.hidden:
        row.operator("fresing.ctx_tree", text=p.text, icon="OUTLINER").part = p.part
        return
    if p.key == "tree":                              # greyed: refused with its reason (as every hidden list)
        op = row.operator("fresing.find_in_go", text=p.text, icon="OUTLINER")
        op.path = F.path_str((("tree", 0),))
        op.part = p.part
        return
    icon = {"group": "MATERIAL", "faces": "FACESEL", "joints": "CON_PIVOT"}.get(p.section, "PRESET")
    op = row.operator("fresing.find_in_go", text=p.text, icon=icon)
    op.path = F.path_str(p.path)
    op.part = p.part
    op.label = p.text
    op.sets = ",".join(str(k) for k in p.sets)


def draw_places(layout, found, limit: int = 0) -> list:
    """The sections and their lines. ``limit``: the sub-menu's cap (0 = all). Returns the lines drawn."""
    shown, more = F.cap(found, limit) if limit else (list(found), 0)
    drawn = []
    first = True
    for title, items in F.sections(shown):
        if not first:
            layout.separator()
        first = False
        layout.label(text=title)
        for p in items:
            _entry(layout, p)
            drawn.append(p.text)
    if more:
        layout.separator()
        layout.operator("fresing.find_in_all", text=F.more_text(more), icon="VIEWZOOM").part = _C["part"]
        drawn.append(F.more_text(more))
    if not found:
        row = layout.row()
        row.active = False
        row.label(text=F.EMPTY)
        drawn.append(F.EMPTY)
    return drawn


SHOWN: list = []               # the lines the sub-menu drew last (tests, the PC check)


class FRESING_MT_find_in(bpy.types.Menu):
    """Every list this part is in: its row in 2 Structure, its paint group, the groups its painted faces use, the joints
    that move it and every other list that holds it. Click a line to open that list with its row picked"""

    bl_idname = "FRESING_MT_find_in"
    bl_label = "Find in"

    def draw(self, context):
        self.layout.operator_context = "EXEC_DEFAULT"
        SHOWN[:] = draw_places(self.layout, current(context), F.LIMIT)


# ---------------------------------------------------------------------------
# the jump
# ---------------------------------------------------------------------------

_TOP = {"FRSceneSettings": lambda sc: sc.fresing, "FRWeldSettings": lambda sc: getattr(sc, "fresing_welds", None),
        "FRLifting": lambda sc: sc.fresing.lifting, "FRVessel": lambda sc: sc.fresing.vessel,
        "FRFloating": lambda sc: sc.fresing.floating, "FRSoilSettings": lambda sc: sc.fresing.soil,
        "FRCarried": lambda sc: sc.fresing.carried,
        "FRVesselWork": lambda sc: sc.fresing.vessel_work, "FRMilling": lambda sc: sc.fresing.milling,
        "FRCnc": lambda sc: sc.fresing.cnc, "FRCoolant": lambda sc: sc.fresing.coolant}


def sidebar(context) -> None:
    """The main 3D view's side panel shown, on the Fresing tab (as Show in 2 Structure does)."""
    from . import ops_setup
    _win, area, _region = ops_setup.main_view(context)
    if area is None:
        return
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


def _select_person(context, ob) -> None:
    """A person's actions list shows the active person's: make it the active one."""
    vl = context.view_layer
    if vl is None or ob is None or ob.name not in vl.objects:
        return
    for o in list(context.selected_objects):
        o.select_set(False)
    ob.select_set(True)                              # (its lock marks stay: hide_select is never touched)
    vl.objects.active = ob


def go(context, path, sets=(), part: str = "") -> tuple:
    """Pick the rows of ``path`` (((key, row), …), parents first) and show the last one's parts (``sets``: only those
    face sets of ``part`` – painted faces). Returns (ok, the words for the status line or why not)."""
    from . import joint_show, panels, part_rows, part_show, ui
    scene = context.scene
    s = scene.fresing
    if not path:
        return False, "Nothing to find"
    key = path[-1][0]
    if _hidden(scene, key):
        return False, f"In {where(key)} – not in this workspace"
    if key == "tree":
        return False, "Nothing to find"
    label = ""
    ob = bpy.data.objects.get(part) if part else None
    if part:                                         # the row must still hold the part (a row removed, moved or
        if ob is None:                               # renamed since the right-click: refused, never another row)
            return False, "That part is no longer in the project – right-click it again"
        from . import context_menu as cm
        face = cm.HIT.get("face", -1) if cm.HIT.get("part") == part else -1
        same = None
        for f in dict.fromkeys((face, -1)):           # the right-click's face (a merged object's member), or none
            now = places(scene, ob, face=f, client=cm.client(scene))
            same = next((p for p in now if p.path == tuple(path)), None)
            if same is not None:
                break
        if same is None:
            return False, "That list changed since the right-click – right-click the part again"
        label = same.label
    owner = None
    last = None
    for k, i in path:
        if k.startswith("person:"):
            person = bpy.data.objects.get(k[len("person:"):])
            if person is None:
                return False, "That person is no longer in the project"
            _select_person(context, person)
            owner = person.fresing_person
            continue
        if k == "joints":
            if not 0 <= i < len(s.joints):
                return False, "That joint is no longer there"
            s.joints_index = i                       # its update shows the joint's parts and arrow
            if joint_show._S["kind"] != "joint" or joint_show._S["name"] != s.joints[i].name:
                joint_show.show(scene, "joint", s.joints[i].name)
            continue
        if k == "mechanisms":
            if not 0 <= i < len(s.mechanisms):
                return False, "That mechanism is no longer there"
            s.mechanisms_index = i
            if joint_show._S["kind"] != "mechanism" or joint_show._S["name"] != s.mechanisms[i].name:
                joint_show.show(scene, "mechanism", s.mechanisms[i].name)
            continue
        if k == "animations":
            if not 0 <= i < len(s.animations):
                return False, "That animation is no longer there"
            if s.animations_index != i:
                s.animations_index = i
            owner = s.animations[i]
            continue
        row = part_rows.BY_KEY.get(k)
        if row is None:
            return False, "That list is not known"
        own = owner if owner is not None and owner.bl_rna.identifier == row.owner else _TOP.get(row.owner,
                                                                                                 lambda sc: None)(scene)
        if own is None:
            return False, "That list is not in this project"
        coll = getattr(own, row.coll)
        if not 0 <= i < len(coll):
            return False, "That row is no longer there"
        if getattr(own, row.index) != i:
            setattr(own, row.index, i)               # the list's own index: 0476b shows the row's parts (in the UI)
        last = (k, own, i)
        owner = coll[i]
    info = F.LISTS.get(key)
    if info is not None and info.panel:
        panels.open_to(info.panel)
        if info.fold:
            ui.fold_set(info.fold, True)
        sidebar(context)
    elif key in ("lead", "lead_rows") and not bpy.app.background:
        try:
            bpy.ops.fresing.lead_edit("INVOKE_DEFAULT")
        except RuntimeError:
            pass
    if last is not None:
        k, own, i = last
        label = part_rows.BY_KEY[k].label(getattr(own, part_rows.BY_KEY[k].coll)[i], i)
        if sets and k == "groups":                   # painted faces: only those faces of this part
            name = part or _C["part"]
            ob = bpy.data.objects.get(name) if name else None
            if ob is not None and ob.type == "MESH":
                still = part_rows._still(own, "groups_index", "groups", i, label)
                part_show.show(scene, [ob], kind="groups", label=label, source=("row:groups", label),
                               members={ob: tuple(-1 - int(n) for n in sets)}, still=still)
        else:
            src = part_show._S.get("source")
            if not (src and src[0] == "row:" + k and src[1] == label):
                part_rows.show_row(scene, k, own, i)
    return True, F.status_line(label or _name_of(scene, path), where(key))


def _name_of(scene, path) -> str:
    """The picked row's words for the status line."""
    s = scene.fresing
    k, i = path[-1]
    try:
        if k == "joints":
            return s.joints[i].name
        if k == "mechanisms":
            return s.mechanisms[i].name
    except IndexError:
        return ""
    for p in _C["places"]:
        if p.path == tuple(path):
            return p.label
    return F.LISTS[k].title if k in F.LISTS else ""


class FRESING_OT_find_in_go(bpy.types.Operator):
    """Opens this list in the side panel with the row picked and scrolled into view, and shows the row's parts in the
    3D view. Nothing in the project changes – only which row is picked"""

    bl_idname = "fresing.find_in_go"
    bl_label = "Find in"
    bl_options = {"UNDO"}          # as a click on the row itself: Ctrl+Z picks the row before again
    fr_client_view = "picks a row of a list the Client view shows; changes nothing (task 0658)"

    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    part: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    label: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    sets: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, props):
        path = F.path_text(props.path) if props is not None else ()
        if not path:
            return cls.__doc__
        key = path[-1][0]
        place = where(key)
        if context is not None and context.scene is not None and _hidden(context.scene, key):
            return f"In {place} – not in this workspace. Switch the workspace (top of the side panel) to open it"
        if props.sets:
            return (f"Picks this paint group in {place} and shows only these faces of the part in the 3D view. Nothing "
                    "in the project changes")
        return (f"Opens {place} with this row picked and scrolled into view, and shows its parts in the 3D view. "
                "Nothing in the project changes – only which row is picked")

    def execute(self, context):
        path = F.path_text(self.path)
        sets = [n for n in self.sets.split(",") if n.strip().lstrip("-").isdigit()]
        try:
            ok, text = go(context, path, sets, self.part)
        except (ReferenceError, AttributeError, IndexError) as e:
            ok, text = False, f"That row could not be picked: {e}"
        self.report({"INFO"} if ok else {"WARNING"}, text)
        return {"FINISHED"} if ok else {"CANCELLED"}


class FRESING_OT_find_in_all(bpy.types.Operator):
    """Every list this part is in, in a small window with a filter box: click a line to open that list with its row
    picked"""

    bl_idname = "fresing.find_in_all"
    bl_label = "Find in"
    fr_client_view = "lists the places of a part; changes nothing (task 0658)"
    fr_form = "window"

    part: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    filter: StringProperty(name="Filter", description="Type a few letters to keep only the lines that have them – a "
                           "list's name, a joint, a group", options={"SKIP_SAVE", "TEXTEDIT_UPDATE"})

    def invoke(self, context, event):
        from . import form_window
        if not self.part:
            self.part = _C["part"]
        return form_window.open(self, context, width=440, height=520, title="Find in", confirm=None, icon="VIEWZOOM")

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        layout = self.layout
        found = []
        ob = bpy.data.objects.get(self.part) if self.part else None
        if ob is not None:                           # worked out at every draw: the window may stay open while the
            from . import context_menu as cm         # lists change (a row renamed or removed)
            face = cm.HIT.get("face", -1) if cm.HIT.get("part") == self.part else -1
            found = places(context.scene, ob, face=face, client=cm.client(context.scene))
        ob = bpy.data.objects.get(self.part) if self.part else None
        layout.label(text=ob.get(build.PROP_NAME, ob.name) if ob is not None else "No part", icon="OBJECT_DATA")
        layout.prop(self, "filter", text="", icon="VIEWZOOM")
        keep = [p for p in found if F.matches(p, self.filter)]
        col = layout.column()
        col.operator_context = "EXEC_DEFAULT"
        if found and not keep:
            row = col.row()
            row.active = False
            row.label(text="No line has these letters")
            return
        draw_places(col, keep)


CLASSES = (FRESING_MT_find_in, FRESING_OT_find_in_go, FRESING_OT_find_in_all)


def register() -> None:
    pass


def unregister() -> None:
    drop()
