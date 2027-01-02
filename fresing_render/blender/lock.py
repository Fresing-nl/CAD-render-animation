"""The Client view's lock, and Blender's own tabs and menus (task 0062).

**The lock** (the owner's pick: level b – view only, Blender's own edits blocked too; no password). While the
project's workspace has ``lock`` (the built-in Client view, or an own workspace made from it):

* every ``fresing.*`` operator that changes the project is refused (``panels.install`` puts a ``poll`` on them that
  asks ``ON``; ``ALLOWED`` is the short list that still works: import, render, queue, saved scenes, camera views,
  light looks, turntable, help, updates, the workspace switcher itself);
* every object is made unclickable (``hide_select``) and locked in place (``lock_location`` / rotation / scale), the
  selection and the active object are cleared – so Blender's own G / R / S, Delete and Edit Mode act on nothing. What
  each object had before is remembered on the object (``fr_cv``) and put back, also the app's own "Locked in place";
* Delete, X, Tab and Ctrl+Shift+S are swallowed by an add-on keymap (its operator's ``poll`` is the lock, so the keys
  pass on to Blender's own the moment the lock is off – measured in the real app). Task 0227: X and Delete with any
  modifier (Shift+X deletes "globally"), and the keys are put in place again whenever the lock goes on;
* task 0227: whatever frees a part while the lock is on (a click on a part someone made clickable again, an undo, a
  script) is caught at the next scene update and by the guard: an object that can be clicked is locked again, the
  selection and the active object are cleared (``hold``). And Ctrl+Z / Ctrl+Shift+Z never take the project out of
  the Client view (``workspaces._before_undo``). Task 0449 (owner's pick P1): only Fresing > Unlock… leaves it, after
  the question "Leave the customer view?"; the Workspace list there offers no workspace without the lock;
* the Outliner areas show the Info editor instead (remembered on the screen, put back), and the File menu loses
  Save As, Save Copy, Link, Append, Import and Export – task 0449 (owner's pick P2): also New, Open, Revert and Quit
  (and their keys Ctrl+N, Ctrl+O, Ctrl+Shift+O, Ctrl+Q); Save stays and says it opens in the Client view. Task 0213: an Outliner opened any other way while the lock is
  on – the editor-type menu of an area, Shift+F9, a new window, another of Blender's workspaces (Ctrl+Page Up), an
  area maximised with Ctrl+Space – is turned back into Info by a guard that looks every ``GUARD_EVERY`` s (and at
  once when an area's editor type is picked from its menu). The Outliner is the one editor that selects parts the
  lock made unclickable, so with it gone nothing can be selected and deleted;
* an undo to a step from before the lock marked the objects (an import) marks them again (``relock``).

Switching to a workspace without the lock (Full access, or any other) undoes all of it. What still gets through:
Ctrl+Z of earlier work, File > Open, the Properties editor's own buttons, the Python console (level b of 0062 is
the owner's pick: these stay).

**Blender's keys** (task 0253, study 0222 package B): outside Full access – every workspace but Full access, the same
switch as the quiet window (``blender_ui``) – Blender's harmful keys (``BLENDER_KEYS``: delete, duplicate, join,
parent, apply, collections, add, modes, subdivision, workspace, keyframes; task 0332: F2 / Ctrl+F2 rename, Ctrl+,
Preferences; task 0388: F3 Menu Search) run ``fresing.blender_key``, which changes
nothing and says how to get them back; the right mouse opens the Fresing menu (``context_menu.py``). Their ``poll``
asks ``keys_quiet``, so in Full access those keys are Blender's at once. F12 / Ctrl+F12 are the app's Render image /
Render animation (``fresing.key_render``) in every workspace, Full access too (task 0388, the owner's choice 29 Nov:
Blender's own render is under Render > Blender there). In the Client view the swallowed keys give the lock's
message (and count in ``SWALLOWED``).

**Blender's own tabs** (Layout, Modeling, Sculpting …): hidden in every workspace except Full access by drawing the
top bar's left part without them. No Blender workspace is deleted; Full access draws the tabs again.
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, StringProperty

from .areas import set_regions

ON = [False]                 # the lock is on (asked by every fresing operator's poll: keep it a plain list)
MARK = "fr_cv"               # per object: what the lock changed (bit 0: was clickable; bits 1-9: was not locked)
NEW = 1 << 10                # … and bit 10: made while the lock was on (the app may set its own locks after us)
SCREEN_MARK = "fr_cv_areas"  # per screen: the areas (by index) whose Outliner was replaced
UNLOCK = "Fresing > Unlock…"  # task 0449 (owner's pick P1): the one way out of the Client view, with a question
MESSAGE = f"Client view: the project is locked against changes. {UNLOCK} leaves the customer view"
SAVED = "Saved – it opens in the Client view, with this pose"   # task 0449 (owner's pick P2)

# fresing operators that still work in the Client view: looking, importing, rendering – nothing that edits the model.
# Task 0585c: each one says so on its own class, ``fr_client_view = "<why it is safe>"`` (the class's own body, never
# inherited); ``collect`` builds the set from the classes at register. An operator without it is refused, as before.
ALLOWED: set = set()
REASONS: dict = {}           # idname -> why it is safe in the Client view
PROBLEMS: list = []          # one line per class whose fr_client_view is not a plain text (it is refused)
ALLOWED_PREFIXES = ("fresing.update_", "fresing.workspace_", "fresing.family_", "fresing.panel_", "fresing.next_",
                    "fresing.fold_",                            # task 0481a: the app's own fold rows
                    "fresing.make_", "fresing.usage_",
                    "fresing.settings", "fresing.presence",     # task 0271: Fresing Settings, the presence mark
                    "fresing.keys", "fresing.key_change", "fresing.key_reset", "fresing.key_sheet",   # task 0295: Keys
                    "fresing.form_",                            # task 0282 (below)
                    "fresing.measure",                          # task 0322: measuring changes nothing of the model
                    "fresing.search")                           # task 0537c: the search window (Show me refuses itself)
#                                                                 task 0282: a function window's OK / Close (OK runs
#                                                                 the function's own poll: refused stays refused)


def scene_locked(context) -> bool:
    """With the lock on in this file: is the scene this button is pressed in the locked one? (A file may hold a
    second scene in another workspace; the update handler moves the lock when the shown scene changes.)"""
    scene = getattr(context, "scene", None)
    if scene is None or getattr(scene, "fresing", None) is None:
        return True
    try:
        from . import workspaces
        return workspaces.locked(scene)
    except Exception:  # noqa: BLE001
        return True


def _fresing_operators():
    """Every Python class of a fresing operator defined so far (the add-on's, the PC check's, the app template's)."""
    seen, todo = set(), list(bpy.types.Operator.__subclasses__())
    while todo:
        cls = todo.pop()
        if cls in seen:
            continue
        seen.add(cls)
        todo.extend(cls.__subclasses__())
        if str(getattr(cls, "bl_idname", "") or "").startswith("fresing."):
            yield cls


def collect() -> set:
    """Task 0585c: build ``ALLOWED`` from the operator classes that declare ``fr_client_view`` themselves."""
    allowed_now, why, problems = set(), {}, []
    for cls in sorted(_fresing_operators(), key=lambda c: (c.bl_idname, c.__module__, c.__qualname__)):
        if "fr_client_view" not in vars(cls):
            continue
        text = vars(cls)["fr_client_view"]
        if not isinstance(text, str) or not text.strip():
            problems.append(f"{cls.bl_idname} ({cls.__module__}): fr_client_view must say why it is safe in the "
                            f"Client view, not {text!r} – it is refused")
            continue
        allowed_now.add(cls.bl_idname)
        why[cls.bl_idname] = text
    ALLOWED.clear()
    ALLOWED.update(allowed_now)
    REASONS.clear()
    REASONS.update(why)
    PROBLEMS[:] = problems
    for line in problems:
        print("Fresing Render:", line)
    return ALLOWED


def allowed(idname: str) -> bool:
    """Does this fresing operator still work while the lock is on?"""
    if idname in ALLOWED or idname.startswith(ALLOWED_PREFIXES):
        return True
    # a class registered after the last ``collect`` (the PC check's, the app template's): ask the class itself
    cat, _, name = idname.partition(".")
    cls = getattr(bpy.types, f"{cat.upper()}_OT_{name}", None)
    text = vars(cls).get("fr_client_view") if isinstance(cls, type) else None
    if isinstance(text, str) and text.strip() and getattr(cls, "bl_idname", "") == idname:
        ALLOWED.add(idname)
        REASONS[idname] = text
        return True
    return False


# ---------------------------------------------------------------------------
# the objects
# ---------------------------------------------------------------------------

_LOCKS = ("lock_location", "lock_rotation", "lock_scale")
_COUNT = [0]
_BUSY = [False]              # the lock is being put on or off: the update handler keeps out
CAUGHT = [0]                 # task 0227: objects ``hold`` had to take back (freed or selected while locked)
SWALLOWED = [0]              # task 0227: keys the lock swallowed (X, Delete, Tab, Ctrl+Shift+S): read by the tests


def _lock_object(ob, new: bool = False) -> None:
    if MARK in ob:
        return
    bits = NEW if new else 0
    if not ob.hide_select:
        bits |= 1
        ob.hide_select = True
    k = 1
    for attr in _LOCKS:
        vec = getattr(ob, attr)
        for i in range(3):
            if not vec[i]:
                bits |= 1 << k
                vec[i] = True
            k += 1
    ob[MARK] = bits


def before_client_lock(ob) -> dict:
    """The settings under the Client view lock, without unlocking the object (maker cleanup, 1006i)."""
    bits = ob.get(MARK)
    if not isinstance(bits, int):
        return {}
    values = {"hide_select": ob.hide_select and not (bits & 1)}
    bits >>= 1
    for attr in _LOCKS:
        values[attr] = tuple(value and not (bits & (1 << i)) for i, value in enumerate(getattr(ob, attr)))
        bits >>= 3
    return values


def _unlock_object(ob) -> None:
    bits = ob.get(MARK)
    if bits is None:
        return
    bits = int(bits)
    if bits & 1:
        ob.hide_select = False
    k = 1
    for attr in _LOCKS:
        vec = getattr(ob, attr)
        for i in range(3):
            if bits & (1 << k):
                vec[i] = False
            k += 1
    del ob[MARK]
    if bits & NEW:
        _as_the_app_leaves_it(ob)


def _as_the_app_leaves_it(ob) -> None:
    """An object made while the lock was on was marked the moment it appeared – before the app had given it its
    own locks (an import locks every part in place and makes removed parts unclickable a little later). So after
    the unlock a model's part is put as the app itself would leave it."""
    from . import build
    kind = ob.get(build.PROP_KIND)
    if kind not in ("assembly", "part"):
        return
    locked = bool(ob.get(build.PROP_LOCKED, True)) if kind == "assembly" else True
    if kind == "part":                                   # a part follows the nearest assembly above it
        parent = ob.parent
        while parent is not None and parent.get(build.PROP_KIND) != "assembly":
            parent = parent.parent
        if parent is not None:
            locked = bool(parent.get(build.PROP_LOCKED, True))
    ob.lock_location = (locked,) * 3
    ob.lock_rotation = (locked,) * 3
    ob.lock_scale = (True,) * 3
    if ob.get(build.PROP_EXCLUDED):
        ob.hide_select = True


def _lock_all() -> None:
    for ob in bpy.data.objects:
        _lock_object(ob)
    _COUNT[0] = len(bpy.data.objects)
    for sc in bpy.data.scenes:
        for vl in sc.view_layers:
            for ob in list(vl.objects):
                try:
                    if ob is not None and ob.select_get(view_layer=vl):
                        ob.select_set(False, view_layer=vl)
                except (RuntimeError, AttributeError):
                    pass
            try:
                vl.objects.active = None
            except (RuntimeError, AttributeError):
                pass


def _unlock_all() -> None:
    for ob in bpy.data.objects:
        _unlock_object(ob)


def relock() -> int:
    """While the lock is on: mark every object that has lost its mark (an undo to a step pushed before the lock
    marked a new object, task 0213) and clear the selection. Returns how many were marked now."""
    if not ON[0]:
        return 0
    n = 0
    for ob in bpy.data.objects:
        if MARK not in ob:
            _lock_object(ob, new=True)
            n += 1
    if n:
        _lock_all()                          # marks nothing more; clears the selection and the active object
    _COUNT[0] = len(bpy.data.objects)
    return n


def marked() -> int:
    """How many objects carry the lock's mark (0 = the lock is off in this project)."""
    return sum(1 for ob in bpy.data.objects if MARK in ob)


@persistent
def _after_change(scene=None, _depsgraph=None):
    """While the lock is on: an object made meanwhile (an import, a turntable camera) is locked too. And the lock
    follows the scene that is shown: a file may hold a second scene in another workspace."""
    try:
        from . import workspaces
        shown = bpy.context.scene
        if shown is not None and getattr(shown, "fresing", None) is not None and not _BUSY[0]:
            want = workspaces.locked(shown)
            if want != ON[0]:
                apply(shown, want)
                blender_ui(workspaces.blender_ui(shown))
    except Exception:  # noqa: BLE001 - never break an update over the lock
        pass
    if ON[0] and len(bpy.data.objects) != _COUNT[0]:
        relock()                             # also clears the selection (a new camera came selected)
    if ON[0]:
        try:
            hold()                           # task 0227: nothing clickable, nothing selected, whatever freed it
        except Exception:  # noqa: BLE001 - never break an update over the lock
            pass


def _clickable() -> list:
    """The objects that can be clicked (``hide_select`` off). One ``foreach_get`` over every object: ~0.2 ms for
    5,000 objects, so it may run at every update and in the guard."""
    obs = bpy.data.objects
    n = len(obs)
    if not n:
        return []
    flags = [False] * n
    try:
        obs.foreach_get("hide_select", flags)
    except (TypeError, RuntimeError, AttributeError):
        return [ob for ob in obs if not ob.hide_select]
    return [obs[i] for i, f in enumerate(flags) if not f]


def hold() -> int:
    """While the lock is on (task 0227): an object that can be clicked is made unclickable again (one made
    meanwhile gets its mark), and the selection and the active object are cleared – in every scene's view layers.
    However a part got free or selected (a click, an undo, a script, the Properties editor), the next scene update
    or the guard takes it back. Returns how many objects were caught."""
    if not ON[0] or _BUSY[0]:
        return 0
    return _hold()


LAST_PICK = [""]             # task 0421 (hunt 10 row 8): the part a click in the Client view picked (then taken back)


def _hold() -> int:
    n = 0
    for ob in _clickable():
        if ob.library is not None:           # a linked object cannot be changed (and is not the project's)
            continue
        if MARK in ob:                       # freed while locked: unclickable again; its mark keeps what it was
            ob.hide_select = True            # before the lock, which the unlock puts back
        else:
            _lock_object(ob, new=True)
        n += 1
    for sc in bpy.data.scenes:
        for vl in sc.view_layers:
            try:
                picked = list(vl.objects.selected)
                active = vl.objects.active
            except (RuntimeError, AttributeError):
                continue
            picked = [ob for ob in picked if ob is not None]     # a view layer read inside a load handler can hold
            clicked = active if active is not None else (picked[0] if picked else None)
            if clicked is not None and clicked.get("fr_kind") in ("part", "assembly"):
                LAST_PICK[0] = clicked.name          # task 0421: Measure's size of the part last clicked
            for ob in picked:                                  # an empty entry (finding 7 of task 0062)
                try:
                    ob.select_set(False, view_layer=vl)
                except (RuntimeError, AttributeError):
                    pass
            if active is not None:
                try:
                    vl.objects.active = None
                except (RuntimeError, AttributeError):
                    pass
            n += len(picked) + (active is not None)
    if n:
        CAUGHT[0] += n
    return n


# ---------------------------------------------------------------------------
# the Outliner, the File menu, the keys
# ---------------------------------------------------------------------------

GUARD_EVERY = 0.1                       # s: how often the guard looks for an Outliner while the lock is on
LOCKED_TYPES = ("OUTLINER",)             # editors that are never shown while the lock is on


def _swap_outliners(on: bool) -> int:
    """On: every Outliner area of every window becomes Info (its place is remembered on the screen). Off: those
    areas are Outliners again. Returns how many areas were changed."""
    wm = bpy.context.window_manager
    if wm is None or bpy.app.background:
        return 0
    n = 0
    for win in wm.windows:
        screen = win.screen
        if screen is None:
            continue
        if on:
            idx = [i for i, a in enumerate(screen.areas) if a.type in LOCKED_TYPES]
            if idx:
                for i in idx:
                    screen.areas[i].ui_type = "INFO"
                screen[SCREEN_MARK] = sorted(set(list(screen.get(SCREEN_MARK, ())) + idx))
                n += len(idx)
        elif SCREEN_MARK in screen:
            for i in screen[SCREEN_MARK]:
                if i < len(screen.areas) and screen.areas[i].type == "INFO":
                    screen.areas[i].ui_type = "OUTLINER"
                    n += 1
            del screen[SCREEN_MARK]
    return n


def _guard():
    """The timer that keeps every Outliner out while the lock is on (task 0213). Stops when the lock goes off."""
    if not ON[0]:
        _GUARD[0] = False
        return None
    try:
        if _swap_outliners(True):
            _topbar_redraw()
    except Exception:  # noqa: BLE001 - never stop the guard over one window
        pass
    try:
        hold()                               # task 0227: also when no scene update came
    except Exception:  # noqa: BLE001
        pass
    return GUARD_EVERY


_GUARD = [False]
_OWNER = object()                        # the msgbus owner of the editor-type watch


def _on_area_type():
    """An area's editor type was picked from its menu: look at once rather than at the guard's next turn."""
    if ON[0]:
        try:
            bpy.app.timers.register(_guard_once, first_interval=0.0)
        except Exception:  # noqa: BLE001
            pass


def _guard_once():
    if ON[0]:
        _swap_outliners(True)
    return None


def _start_guard() -> None:
    if bpy.app.background:
        return
    if not _GUARD[0]:
        _GUARD[0] = True
        try:
            bpy.app.timers.register(_guard, first_interval=GUARD_EVERY, persistent=True)
        except Exception:  # noqa: BLE001
            _GUARD[0] = False
    try:
        bpy.msgbus.clear_by_owner(_OWNER)
        for prop in ("ui_type", "type"):
            bpy.msgbus.subscribe_rna(key=(bpy.types.Area, prop), owner=_OWNER, args=(), notify=_on_area_type)
    except Exception:  # noqa: BLE001
        pass


def _stop_guard() -> None:
    try:
        bpy.msgbus.clear_by_owner(_OWNER)
    except Exception:  # noqa: BLE001
        pass
    if _GUARD[0] and bpy.app.timers.is_registered(_guard):
        bpy.app.timers.unregister(_guard)
    _GUARD[0] = False


def _file_menu_locked(self, context):
    """Blender's File menu without the entries that change or copy the project (Client view)."""
    layout = self.layout
    FILE_DRAWN[0] += 1
    layout.operator_context = "INVOKE_AREA"
    # task 0449 (owner's pick P2): no New, Open, Revert or Quit – the customer stays in this project
    layout.operator("fresing.save", text="Save", icon="FILE_TICK")      # task 0291: a new project's name proposed
    layout.separator()
    layout.label(text="Client view: only Save – it keeps the pose", icon="LOCKED")
    layout.operator("fresing.client_unlock", text="Unlock…", icon="UNLOCKED")


FILE_DRAWN = [0]             # task 0449: the Client view's File menu drawn (tests)
FILE_LEFT_OUT = ("TOPBAR_MT_file_new", "wm.open_mainfile", "TOPBAR_MT_file_open_recent", "wm.revert_mainfile",
                 "wm.quit_blender", "TOPBAR_MT_file_recover")


_ORIG: dict = {}


def _patch(cls, attr: str, fn) -> None:
    key = (cls.__name__, attr)
    if key not in _ORIG:
        _ORIG[key] = cls.__dict__.get(attr, getattr(cls, attr))
        setattr(cls, attr, fn)


def _unpatch(cls, attr: str) -> None:
    key = (cls.__name__, attr)
    if key in _ORIG:
        setattr(cls, attr, _ORIG.pop(key))


def _topbar_redraw() -> None:
    """The top bar is no area of the screen: a redraw is asked from a timer (never while drawing). Task 0647: the
    top bar's own area, kept by its last draw (``blender_switch.keep_area``), is tagged – the whole-window trick alone
    left the bar unchanged until the mouse moved over it."""
    if bpy.app.background:
        return

    def later():
        try:
            from . import blender_switch
            blender_switch.redraw_bar()
        except Exception:  # noqa: BLE001
            pass
        wm = bpy.context.window_manager
        for win in (wm.windows if wm else ()):
            for area in win.screen.areas:
                area.tag_redraw()
            try:
                win.screen.show_statusbar = win.screen.show_statusbar      # tags the whole window
            except (AttributeError, RuntimeError):
                pass
        return None

    try:
        bpy.app.timers.register(later, first_interval=0.05)
    except Exception:  # noqa: BLE001
        pass


def _file_menu(on: bool) -> None:
    try:
        cls = bpy.types.TOPBAR_MT_file
    except AttributeError:
        return
    if on:
        _patch(cls, "draw", _file_menu_locked)
    else:
        _unpatch(cls, "draw")


# task 0227: X and Delete with any modifier – Shift+X / Shift+Delete is Blender's "Delete globally"
_KEYS = (("Object Mode", "EMPTY", "DEL", {"any": True}), ("Object Mode", "EMPTY", "X", {"any": True}),
         ("Object Non-modal", "EMPTY", "TAB", {}), ("Outliner", "OUTLINER", "DEL", {"any": True}),
         ("Outliner", "OUTLINER", "X", {"any": True}), ("Window", "EMPTY", "S", {"ctrl": True, "shift": True}),
         # task 0421 (hunt 10 row 13): Ctrl+Space fills the window with one area (the timeline gone) – the Client
         # view's window stays as the app laid it out (T and N: ``BLENDER_KEYS`` since task 0497)
         ("Screen", "EMPTY", "SPACE", {"ctrl": True}),
         # task 0449 (B2 row 14, owner's pick P2): New, Open, Open Recent and Quit – the customer stays in the project
         ("Window", "EMPTY", "N", {"ctrl": True}), ("Window", "EMPTY", "O", {"ctrl": True}),
         ("Window", "EMPTY", "O", {"ctrl": True, "shift": True}), ("Window", "EMPTY", "Q", {"ctrl": True}))


# ---------------------------------------------------------------------------
# task 0253: Blender's keys outside Full access (study 0222 package B)
# ---------------------------------------------------------------------------

KEY_MESSAGE = "That is a Blender key – Fresing > Show all of Blender gives you Blender's keys"
KEPT = [0]                   # task 0253: Blender keys swallowed outside Full access (tests, the PC check)
LAST_KEY = [""]


def keys_quiet() -> bool:
    """Are Blender's harmful keys swallowed now? Every workspace but Full access (the quiet window's switch)."""
    return _SHOWN[0] is False


TEXT_AREAS = ("FILE_BROWSER", "TEXT_EDITOR")


def _joint_field(context) -> bool:
    """Task 0527: is the mouse over a joint's value field in 4 Motion > Joints (outside the Client view)? I there is
    the app's own key (``fresing.joint_key_here``), never Blender's: the lock lets it pass. (The lock's keys in the
    "User Interface" keymap are only I and Alt+I; Blender puts the lock's items before the app's own there.)"""
    if ON[0]:
        return False
    try:
        from . import ops_motion
        return ops_motion.hovered_joint(context) is not None
    except (ImportError, AttributeError, ReferenceError, RuntimeError):
        return False


def typing_place(context) -> bool:
    """Task 0497 (0485 row 25): is the mouse over a place where keys are for typing – a file browser's path field
    (Import STEP…), one of the app's own windows (Settings, a function window, the Set-up, output and Materials windows:
    ``ops_setup.PAGE_MARKS``) or a text editor? The key lock passes every key there (Ctrl+A, Ctrl+C / V, Home / End in
    a path field); a field that is being edited gets its keys from Blender before any keymap."""
    area = getattr(context, "area", None)
    if area is not None and area.type in TEXT_AREAS:
        return True
    window = getattr(context, "window", None)
    try:
        from . import ops_setup
        screen = window.screen if window is not None else None
        return bool(screen is not None and any(screen.get(m) for m in ops_setup.PAGE_MARKS))
    except (AttributeError, ReferenceError, ImportError):
        return False


# (keymap, space, key, modifiers, what it is in Blender) – swallowed outside Full access. A, G / R / S, Home, the
# numpad, Z, Ctrl+Z, Ctrl+S / Ctrl+O stay Blender's; H / Alt+H / Shift+H, Space, Ctrl+Space, T, N and F11 too, except
# in the Client view (``CLIENT_APP_KEYS`` and ``_KEYS``, task 0421).
SHIFT_F = ("F1", "F2", "F3", "F4", "F6", "F7", "F8", "F9", "F10", "F11", "F12")   # Shift+F5 = the 3D view: kept
BLENDER_KEYS = (
    ("Object Non-modal", "EMPTY", "TAB", {}, "Edit Mode"),
    ("Object Non-modal", "EMPTY", "TAB", {"ctrl": True}, "mode menu"),
    ("Object Mode", "EMPTY", "D", {"shift": True}, "duplicate"),
    ("Object Mode", "EMPTY", "D", {"alt": True}, "duplicate linked"),
    ("Object Mode", "EMPTY", "J", {"ctrl": True}, "join"),
    ("Object Mode", "EMPTY", "P", {"ctrl": True}, "parent"),
    ("Object Mode", "EMPTY", "P", {"alt": True}, "clear parent"),
    ("Object Mode", "EMPTY", "A", {"ctrl": True}, "apply"),
    ("Object Mode", "EMPTY", "M", {"shift": True}, "link to collection"),
    ("Object Mode", "EMPTY", "A", {"shift": True}, "add"),
    ("Object Mode", "EMPTY", "H", {"ctrl": True}, "hide collection"),
    *(("Object Mode", "EMPTY", k, {"ctrl": True}, "subdivision")
      for k in ("ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE")),
    ("Screen", "EMPTY", "PAGE_UP", {"ctrl": True}, "workspace"),
    ("Screen", "EMPTY", "PAGE_DOWN", {"ctrl": True}, "workspace"),
    ("Object Mode", "EMPTY", "I", {}, "insert keyframe"),
    ("Object Mode", "EMPTY", "I", {"alt": True}, "delete keyframe"),
    ("Object Mode", "EMPTY", "K", {}, "keyframe menu"),
    ("User Interface", "EMPTY", "I", {}, "keyframe on a setting"),
    ("User Interface", "EMPTY", "I", {"alt": True}, "keyframe on a setting"),
    # task 0332 (0328 row 7): renaming and Blender's Preferences (an extension can be switched off there) – Fresing
    # Settings has the app's own settings; Full access gives them back
    ("Window", "EMPTY", "F2", {}, "rename"),
    ("Window", "EMPTY", "F2", {"ctrl": True}, "batch rename"),
    ("Screen", "EMPTY", "COMMA", {"ctrl": True}, "Blender's Preferences"),
    # task 0388 (0380 row 4): Menu Search finds every one of Blender's menu entries – Add > Cube, Delete, Save System
    # Info – so in the Client view it added a cube to the locked project; outside Full access it is off (the quiet
    # Edit menu leaves it out too)
    ("Window", "EMPTY", "F3", {}, "Menu Search"),
    # task 0421 (hunt 10 rows 13, 20; the lead's choice 30 Nov): the main view stays the 3D view – Shift+F1 … F12 turn
    # it into another of Blender's editors (Python console, Properties, Text editor, Dope Sheet …) with no way back in
    # the app; Shift+F5 (the 3D view) stays. Ctrl+G added an empty collection to the locked project, Ctrl+L and
    # Shift+S open Blender's menus, F9 Blender's "Adjust Last Operation"
    *(("Window", "EMPTY", k, {"shift": True}, "another Blender editor") for k in SHIFT_F),
    ("Object Mode", "EMPTY", "G", {"ctrl": True}, "new collection"),
    ("Object Mode", "EMPTY", "L", {"ctrl": True}, "link / copy data"),
    ("3D View", "VIEW_3D", "S", {"shift": True}, "snap menu"),
    ("Screen", "EMPTY", "F9", {}, "Adjust Last Operation"),
    ("Outliner", "OUTLINER", "X", {"any": True}, "delete"),
    ("Outliner", "OUTLINER", "DEL", {"any": True}, "delete"),
    # task 0497 (0485 row 16): T hides the left panel (Play, the lessons) and N the side panel – letters typed while a
    # box had not opened made the panels vanish. Moved here from the Client view's list: now every workspace but Full
    ("3D View Generic", "VIEW_3D", "T", {}, "hide the left panel"),
    ("3D View Generic", "VIEW_3D", "N", {}, "hide the side panel"),
)
# F12 / Ctrl+F12 = the app's Render image / Render animation (every workspace, task 0388); the right mouse / Menu key = the Fresing menu; G / R / S
# first ask place.py whether what is selected can move (task 0307), then pass the key on to Blender's
APP_KEYS = (("Screen", "EMPTY", "F12", {}, "fresing.key_render", {"animation": False}),
            ("Screen", "EMPTY", "F12", {"ctrl": True}, "fresing.key_render", {"animation": True}),
            ("Object Mode", "EMPTY", "RIGHTMOUSE", {}, "fresing.view_menu", {}),
            ("Object Mode", "EMPTY", "APP", {}, "fresing.view_menu", {}),
            # task 0307: G / R / S say at once why something cannot move (locked in place, a built animation)
            ("Object Mode", "EMPTY", "G", {}, "fresing.move_key", {"mode": "TRANSLATE"}),
            ("Object Mode", "EMPTY", "R", {}, "fresing.move_key", {"mode": "ROTATE"}),
            ("Object Mode", "EMPTY", "S", {}, "fresing.move_key", {"mode": "RESIZE"}),
            # task 0292: Delete / X open the app's Remove window (it lists what goes; Remove or Cancel)
            ("Object Mode", "EMPTY", "X", {"any": True}, "fresing.remove_key", {}),
            ("Object Mode", "EMPTY", "DEL", {"any": True}, "fresing.remove_key", {}),
            # task 0293: Ctrl+C / Ctrl+V copy and paste a model, subassembly or parts with its joints (Copy / Paste)
            ("Object Mode", "EMPTY", "C", {"ctrl": True}, "fresing.copy_key", {}),
            ("Object Mode", "EMPTY", "V", {"ctrl": True}, "fresing.paste_key", {}),
            # task 0322: M = Measure (outside Full access, where Blender's M "move to collection" was off already);
            # Alt+M = Measure everywhere (Blender has nothing on Alt+M in Object Mode)
            ("Object Mode", "EMPTY", "M", {}, "fresing.measure_key", {}),
            ("Object Mode", "EMPTY", "M", {"alt": True}, "fresing.measure", {}),
            # task 0553b: Page Up / Page Down = one level up / down from what is picked (Fn + Up / Down on a compact
            # keyboard); Blender has nothing on them in Object Mode (Ctrl+Page Up / Down = workspaces stays)
            ("Object Mode", "EMPTY", "PAGE_UP", {}, "fresing.pick_step", {"up": True}),
            ("Object Mode", "EMPTY", "PAGE_DOWN", {}, "fresing.pick_step", {"up": False}))


# task 0421: keys that are the app's in the Client view only; elsewhere their poll is False and Blender's key runs.
# H / Shift+H / Alt+H = the right-click menu's Hide / Show only this / Show all on the part under the mouse (in the
# view only); Space while a lead motion has set the Build aside = Back to start, then play; F11 before any render in
# this session says so (Blender's opened an empty picture window)
CLIENT_APP_KEYS = (("Object Mode", "EMPTY", "H", {}, "fresing.cv_hide_key", {"mode": "HIDE"}),
                   ("Object Mode", "EMPTY", "H", {"shift": True}, "fresing.cv_hide_key", {"mode": "ONLY"}),
                   ("Object Mode", "EMPTY", "H", {"alt": True}, "fresing.cv_hide_key", {"mode": "ALL"}),
                   # task 0497 (0484 row 9): outside Full access and outside the Client view Alt+H is the app's Show all
                   # too – Blender's own Alt+H clears only the eye, not what the app's Hide took away
                   ("Object Mode", "EMPTY", "H", {"alt": True}, "fresing.show_all_key", {}),
                   ("Frames", "EMPTY", "SPACE", {}, "fresing.space_key", {}),
                   # task 0559: Esc over the side panel stops a running Time test (its poll lets every other Esc pass)
                   ("Window", "EMPTY", "ESC", {}, "fresing.time_test_esc", {}),
                   ("Screen", "EMPTY", "F11", {}, "fresing.key_last_render", {}))
RENDERED = [False]           # task 0421: a render finished in this session (F11 has a picture to show)


def key_label(key: str, mods: dict) -> str:
    """"Shift+D", "Ctrl+0" …: how a key of the list is written for people."""
    names = {"DEL": "Delete", "TAB": "Tab", "COMMA": ",", "PAGE_UP": "Page Up", "PAGE_DOWN": "Page Down", "ZERO": "0", "ONE": "1",
             "TWO": "2", "THREE": "3", "FOUR": "4", "FIVE": "5"}
    out = [m.capitalize() for m in ("ctrl", "shift", "alt") if mods.get(m)]
    return "+".join(out + [names.get(key, key)])


class FRESING_OT_client_locked(bpy.types.Operator):
    """The project is locked against changes in the Client view: this key does nothing here. Fresing > Unlock…
    leaves the customer view (it asks first)"""

    bl_idname = "fresing.client_locked"
    fr_client_view = "Fresing > Unlock… asks, then leaves the lock (task 0449)"
    bl_label = "Locked in the Client view"

    @classmethod
    def poll(cls, context):
        return ON[0] and not typing_place(context)

    def execute(self, context):
        SWALLOWED[0] += 1
        self.report({"WARNING"}, MESSAGE)
        return {"FINISHED"}


LEFT = [0]                   # task 0449: times Unlock… left the Client view (tests)


class FRESING_OT_client_unlock(bpy.types.Operator):
    """Leaves the customer view: asks first, then switches this project back to the workspace you came from (the
    default one when there is none) – the model can be changed again. Workspace > Client view locks it again. With a
    PIN set (Workspace > Client view with a PIN…) it asks for the PIN"""

    bl_idname = "fresing.client_unlock"
    fr_client_view = "Fresing > Unlock… asks, then leaves the lock (task 0449)"
    bl_label = "Unlock…"
    fr_form = "popup"     # the question "Leave the customer view?" (with a PIN field since task 0733)

    # task 0733: the PIN (kept out of the operator history: no REGISTER, SKIP_SAVE + HIDDEN) and a note for a wrong try
    pin: StringProperty(subtype="PASSWORD", maxlen=4, options={"SKIP_SAVE", "HIDDEN"})
    note: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        if not (ON[0] and scene is not None and scene_locked(context)):
            cls.poll_message_set("Only in the Client view")
            return False
        return True

    def _message(self, context) -> str:
        from . import workspaces
        scene = context.scene
        gone = " (The workspace you came from is gone.)" if workspaces.came_from_gone(scene) else ""
        return (f"The project goes back to Workspace {workspaces.came_from(scene)}: the model can be changed "
                f"again. Workspace > Client view locks it again.{gone}")

    def invoke(self, context, event):
        from . import client_pin
        self.pin = ""
        if client_pin.active():                  # task 0733: the same question, with the PIN to type
            return context.window_manager.invoke_props_dialog(
                self, width=420, title="Leave the customer view?", confirm_text="Leave it")
        return context.window_manager.invoke_confirm(
            self, event, title="Leave the customer view?", confirm_text="Leave it",
            message=self._message(context), icon="WARNING")

    def draw(self, context):
        from . import client_pin
        if not client_pin.active():
            return
        from . import workspaces
        col = self.layout.column(align=True)
        col.label(text=f"The project goes back to Workspace {workspaces.came_from(context.scene)}:")
        col.label(text="the model can be changed again. Workspace > Client view locks it again.")
        col.separator()
        client_pin.ask_in(col, self)

    def execute(self, context):
        from . import client_pin, ops_workspace, workspaces
        if client_pin.active():
            why = client_pin.verify(self.pin)
            self.pin = ""
            if why:
                self.report({"WARNING"}, why)
                client_pin.reopen_unlock(why)
                return {"CANCELLED"}
        res = ops_workspace.pick(self, context, workspaces.came_from(context.scene), leave=True)
        if "FINISHED" in res:
            LEFT[0] += 1
        return res


class FRESING_OT_blender_key(bpy.types.Operator):
    """That is one of Blender's own keys (delete, duplicate, join, parent, apply, add, modes, keyframes, rename,
    Preferences, Blender's other editors and menus): outside Full access it does nothing, so no part is lost or changed by accident. Fresing > Show all of Blender gives you
    Blender's keys"""

    bl_idname = "fresing.blender_key"
    fr_client_view = "a swallowed Blender key (task 0253)"
    bl_label = "Blender key"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return keys_quiet() and not typing_place(context) and not _joint_field(context)

    def execute(self, context):
        LAST_KEY[0] = self.key
        ob = context.active_object
        if (self.key == "Tab" and context.mode == "EDIT_CURVE" and ob is not None and ob.get("fr_person_path")
                and not ON[0]):
            # 0455 row 26 (task 0362): Tab leaves a person's Edit points, as its Done button does
            bpy.ops.fresing.person_path_edit()
            return {"FINISHED"}
        if ON[0]:                                # the Client view keeps its own, stricter message
            SWALLOWED[0] += 1
            self.report({"WARNING"}, MESSAGE)
        else:
            KEPT[0] += 1
            self.report({"INFO"}, KEY_MESSAGE)
        return {"FINISHED"}


RENDER_TEXT = {False: "Renders the picture of the active camera with the app, as the blue Render image button: at the "
                      "size and quality of 5 Scene & Render > Render, saved in the project's render folder. When it "
                      "is done, the picture's window has Open and Show in folder",
               True: "Renders the selected animation in the background, as Make's Render animation: only this job "
                     "starts – jobs already waiting in 7 Render queue stay waiting. Keep working, or close the app: "
                     "it keeps going"}


class FRESING_OT_key_render(bpy.types.Operator):
    """F12 renders the picture of the active camera with the app, as the blue Render image button; Ctrl+F12 renders
    the selected animation in the background, as Make's Render animation. In every workspace, Full access too:
    Blender's own render is under Render > Blender there"""

    bl_idname = "fresing.key_render"
    fr_try_gate = "renders the model as it stands"  # task 0777
    fr_client_view = "F12 / Ctrl+F12 = the app's render (task 0253)"
    bl_label = "Render (F12)"
    bl_options = {"INTERNAL"}

    animation: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})
    film_ok: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})        # task 0852h: the film was checked for clashes

    @classmethod
    def poll(cls, context):
        """Task 0388 (0380 row 19, the owner's choice 29 Nov): the app's render in Full access too."""
        scene = getattr(context, "scene", None)
        return scene is not None and getattr(scene, "fresing", None) is not None

    @classmethod
    def description(cls, context, props):
        return RENDER_TEXT[bool(props.animation)]

    def invoke(self, context, event):
        """Ctrl+F12 asks first when another project's queue of this session still renders (one graphics card)."""
        from . import queue
        if self.animation and not queue.is_running(context.scene):
            s = context.scene.fresing
            if len(s.animations):                            # task 0852h: clashes are seen before the render
                from . import film_check
                a = s.animations[min(s.animations_index, len(s.animations) - 1)]
                if not film_check.before(self, context, [(a.name, queue.piece_of(a))], {"animation": True}):
                    return {"CANCELLED"}
            note = queue.describe_others(context.scene)
            if note:
                return context.window_manager.invoke_confirm(self, event, title="Start a second render queue?",
                                                             message=note, confirm_text="Start anyway",
                                                             icon="WARNING")
        return self.execute(context)

    def execute(self, context):
        if not self.animation:
            res = bpy.ops.fresing.render("INVOKE_DEFAULT")
            return {"FINISHED"} if res & {"FINISHED", "RUNNING_MODAL"} else {"CANCELLED"}
        return render_animation(self, context)


class FRESING_OT_show_all_key(bpy.types.Operator):
    """Alt+H outside Full access (the Client view has its own, in the view only): the app's Show all – every part
    hidden with Hide comes back, as the right-click menu's Show all. In Full access it is Blender's Alt+H"""

    bl_idname = "fresing.show_all_key"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Show all"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        area = getattr(context, "area", None)
        return keys_quiet() and not ON[0] and (area is None or area.type == "VIEW_3D") \
            and getattr(context.scene, "fresing", None) is not None

    def execute(self, context):
        return bpy.ops.fresing.ctx_show_all("EXEC_DEFAULT")


class FRESING_OT_space_key(bpy.types.Operator):
    """Space in the Client view: while a lead motion has set the built animation aside it does Back to start (the
    animation comes back), then plays it; otherwise it only pauses a running animation – Play is the button in the left
    panel (Blender's Space ran the playhead with nothing moving, and played the timeline of a project that is not to
    be changed)"""

    bl_idname = "fresing.space_key"
    fr_client_view = "Space plays the animation (task 0421)"
    bl_label = "Back to start and play"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        return bool(ON[0] and scene is not None and getattr(scene, "fresing", None) is not None
                    and not typing_place(context))

    def execute(self, context):
        from . import animation, lead_motions
        scene = context.scene
        screen = getattr(context, "screen", None)
        if not lead_motions.set_aside(scene):
            if screen is not None and screen.is_animation_playing:     # Space still stops what plays
                bpy.ops.screen.animation_play()
            else:
                self.report({"INFO"}, "Press Play in the left panel to play the animation")
            return {"FINISHED"}
        res = bpy.ops.fresing.lead_back_to_start("EXEC_DEFAULT")
        if "FINISHED" not in res:                  # no lead motion left: put the Build back all the same
            lead_motions.rebuild(scene)
        if animation.has_keys(scene) and screen is not None and not screen.is_animation_playing:
            scene.frame_set(scene.frame_start)
            try:
                bpy.ops.screen.animation_play()
            except RuntimeError:
                pass
        return {"FINISHED"}


class FRESING_OT_key_last_render(bpy.types.Operator):
    """F11 before anything was rendered in this session (outside Full access): says so – Blender's F11 opened an empty
    picture window. After a render F11 shows the last picture, as Render > View Last Render"""

    bl_idname = "fresing.key_last_render"
    fr_client_view = "F11 shows the last render (task 0421)"
    bl_label = "View Last Render"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return keys_quiet() and not RENDERED[0]

    def execute(self, context):
        LAST_KEY[0] = "F11"
        self.report({"INFO"}, "No picture yet in this session: F12 renders one")
        return {"FINISHED"}


def _on_render_done(*_args) -> None:
    RENDERED[0] = True


def render_animation(op, context) -> set:
    """Ctrl+F12 / Render > Render Animation (task 0388, 0380 row 14): the selected animation is added to the queue and
    **only this job** starts – the jobs already waiting stay waiting (they may be a night's work the user lined up, or
    wait for a delayed start). A queue that already runs renders it in its turn."""
    from . import queue
    s = context.scene.fresing
    if not len(s.animations):
        from ..core import places
        op.report({"WARNING"}, f"No animation yet: make one in {places.where('animation')}")
        return {"CANCELLED"}
    a = s.animations[min(s.animations_index, len(s.animations) - 1)]
    before = {j.job_id for j in s.queue}
    res = bpy.ops.fresing.queue_add("EXEC_DEFAULT", kind="ANIMATION", name=a.name, start=False)
    if not res & {"FINISHED"}:
        return {"CANCELLED"}
    new = {j.job_id for j in s.queue} - before
    if queue.is_running(context.scene):
        msg = f"{a.name} added to the render queue: it renders after the jobs before it (7 Render queue)"
    else:
        try:
            qdir = queue.start(context, only=new)
        except (RuntimeError, OSError) as exc:
            op.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        others = sum(1 for j in s.queue if j.job_id not in new and j.status == "WAITING")
        msg = f"Rendering {a.name} in the background"
        if others:
            from ..core.words import plural
            msg += f". {plural(others, 'other job')} in 7 Render queue still wait{'s' if others == 1 else ''}"
    s.last_message = msg
    op.report({"INFO"}, msg)
    return {"FINISHED"}


_KEYMAPS: list = []


def own_changes() -> dict:
    """Task 0295: Fresing's own keys the user gave another key (Settings > Keys), {own id: (key, modifiers)}."""
    from ..core import keys as core_keys
    try:
        from . import prefs
        p = prefs.get()
    except Exception:  # noqa: BLE001 - while Blender starts or quits
        p = None
    return core_keys.read_changes(getattr(p, "key_changes", "") if p is not None else "")


def app_keys(changes: dict | None = None) -> list:
    """``APP_KEYS`` with the user's changes (task 0295): (keymap, space, key, modifiers, operator, its settings)."""
    from ..core import keys as core_keys
    changes = own_changes() if changes is None else changes
    out = []
    for n, sp, k, m, op, props in APP_KEYS:
        kid = core_keys.own_id(op, k, m)
        if kid in changes:
            k, m = changes[kid]
        out.append((n, sp, k, dict(m), op, props))
    return out


def _wanted() -> list:
    """Every add-on key: (keymap, space, key, modifiers, operator, its settings). A Blender key the user gave to one of
    Fresing's own keys (task 0295) is not swallowed: the user's key wins."""
    from ..core import keys as core_keys
    changes = own_changes()
    mine = [core_keys.own_key(kid, changes) for kid in changes]
    out = [(n, sp, k, m, FRESING_OT_client_locked.bl_idname, {}) for n, sp, k, m in _KEYS]
    out += [(n, sp, k, m, FRESING_OT_blender_key.bl_idname, {"key": key_label(k, m)})
            for n, sp, k, m, _what in BLENDER_KEYS
            if not any(core_keys.same((k, m), x) for x in mine) or n in ("Outliner", "User Interface")]
    out += app_keys(changes)
    out += [(n, sp, k, dict(m), op, dict(p)) for n, sp, k, m, op, p in CLIENT_APP_KEYS]
    return out


def _sig(idname, key, mods) -> tuple:
    return (idname, key, tuple(sorted(k for k, v in mods.items() if v)))


def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    wanted = _wanted()
    try:
        if len(_KEYMAPS) == len(wanted) and all(
                _kmi_sig(kmi) == _sig(w[4], w[2], w[3]) for (_km, kmi), w in zip(_KEYMAPS, wanted)):
            return
    except ReferenceError:                   # the keymap was replaced meanwhile: add the keys again
        pass
    _remove_keys()
    for name, space, key, mods, idname, props in wanted:
        km = kc.keymaps.new(name=name, space_type=space)
        # "Frames" (Space) is looked at before the other keymaps; head = before Blender's own Space there
        kmi = km.keymap_items.new(idname, key, "PRESS", head=name == "Frames", **mods)
        for k, v in props.items():
            setattr(kmi.properties, k, v)
        _KEYMAPS.append((km, kmi))


def _kmi_sig(kmi) -> tuple:
    if kmi.any:
        return (kmi.idname, kmi.type, ("any",))
    return (kmi.idname, kmi.type, tuple(sorted(m for m in ("alt", "ctrl", "shift") if getattr(kmi, m) == 1)))


def refresh_keys() -> None:
    """Task 0295: add the keys again after a change in Settings > Keys (the window's keys work at once)."""
    if not bpy.app.background:
        _remove_keys()
        _add_keys()


def _remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


# ---------------------------------------------------------------------------
# on and off
# ---------------------------------------------------------------------------

def _editors(on: bool) -> None:
    """Task 0221: Blender's right-hand column is hidden while the lock is on (its Outliner, just turned into Info, goes
    with it); off, the user's own choice comes back. From a timer: the lock also changes inside a load handler."""
    if bpy.app.background:
        return
    try:
        from . import editors
        editors.request(False if on else None)
    except Exception as exc:  # noqa: BLE001 - never stop the lock over the layout
        print("Fresing Render: Blender's editors not followed:", exc)


# ---------------------------------------------------------------------------
# task 0518 (owner's pick S6): looks tried in the Client view change only the view
# ---------------------------------------------------------------------------

LOOK_PROPS = ("background", "background_color", "lighting", "sky_weather", "hdri_path", "light_hdri_path",
              "light_rotation", "light_strength", "sun_elevation", "exposure", "exposure_auto", "floor", "floor_offset",
              "floor_use_own_color", "floor_color")        # what a light look / the background rows write
_OWN = {}                    # scene name -> the project's own look when the lock went on (never saved to the file)
_TRIED = {}                  # scene name -> the look shown, while a save puts the project's own one in the file
LOOKS_NOTE = "Looks you try here are not saved"


def _read_look(scene) -> dict:
    s = scene.fresing
    out = {k: (tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v)
           for k, v in ((k, getattr(s, k)) for k in LOOK_PROPS)}
    # task 0834f: the outdoor Look, None = never chosen (an older project: plain, and it stays not chosen)
    out["env_look"] = s.env_look if s.is_property_set("env_look") else None
    out["_camera"] = scene.camera.name if scene.camera is not None else ""
    return out


def _put_look(scene, look: dict) -> None:
    from . import props
    s = scene.fresing
    live = s.live_update
    s.live_update = False
    try:
        with props.keep_look():              # task 0834f: putting a look back is not a click on a background
            for k in LOOK_PROPS:
                if k in look and getattr(s, k) != look[k]:
                    setattr(s, k, look[k])
            if "env_look" in look:
                if look["env_look"] is None:
                    s.property_unset("env_look")
                else:
                    s.env_look = look["env_look"]
    finally:
        s.live_update = live
    cam = bpy.data.objects.get(look.get("_camera", ""))
    if cam is not None and scene.camera is not cam:
        scene.camera = cam
    from . import world
    world.apply(scene, s)


def keep_own_look(scene) -> None:
    """The lock went on: remember the project's own look (once – a repeated ``apply`` keeps the first)."""
    if scene.name not in _OWN:
        _OWN[scene.name] = _read_look(scene)


def own_look(scene):
    return _OWN.get(scene.name)


def restore_own_look(scene) -> bool:
    """The lock went off (Fresing > Unlock…): the project's own look is back. True when something changed."""
    own = _OWN.pop(scene.name, None)
    if own is None or own == _read_look(scene):
        return False
    _put_look(scene, own)
    return True


@persistent
def _before_save(*_args):
    """A save in the Client view writes the project's own look, not the one tried (``_after_save`` puts it back)."""
    _TRIED.clear()
    if not ON[0]:
        return
    try:
        for scene in bpy.data.scenes:
            own = _OWN.get(scene.name)
            if own is not None and getattr(scene, "fresing", None) is not None:
                now = _read_look(scene)
                if now != own:
                    _TRIED[scene.name] = now
                    _put_look(scene, own)
    except Exception as exc:  # noqa: BLE001 - never stop a save over a look
        print("Fresing Render: the Client view's looks not set aside for the save:", exc)


@persistent
def _after_save(*_args):
    for name, look in list(_TRIED.items()):
        scene = bpy.data.scenes.get(name)
        if scene is not None:
            try:
                _put_look(scene, look)
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render: the looks tried in the Client view not put back:", exc)
    _TRIED.clear()


@persistent
def _forget_looks(*_args):
    _OWN.clear()
    _TRIED.clear()


def _xview_hook(scene, on: bool) -> None:
    try:
        from . import xview_client
        (xview_client.lock_on if on else xview_client.lock_off)(scene)
    except Exception as exc:  # noqa: BLE001 - never stop the lock over an exploded view
        print("Fresing Render: exploded views under the lock:", exc)


def _maker_hook(scene) -> None:
    try:
        from . import maker_window
        maker_window.lock_on(scene)
    except Exception as exc:  # noqa: BLE001 - never stop the lock over the maker
        print("Fresing Render: the Surroundings maker under the lock:", exc)


_CLEAN = [None]   # task 0647: the object count at which no object carried a lock mark or a Client-view hide (None:
#                   not known). Leaving a lock that is off already then walks no object – the Blender switch calls
#                   apply at every switch (10 ms of 11.6 on the 11,228-part Stress model). Forgotten when the lock goes
#                   on, at a load and an undo; a new or removed object (an append from a locked file) changes the count.


@persistent
def _forget_clean(*_args):
    _CLEAN[0] = None


def apply(scene, on: bool) -> None:
    """Put the lock on or off for the open project. Safe to call again: only what is not locked yet is locked, and
    only what the lock changed is put back."""
    on = bool(on)
    from . import life
    life.client(scene, on)
    _BUSY[0] = True
    try:
        if on:
            ON[0] = True
            _CLEAN[0] = None                 # task 0647: marks and Client-view hides from now on
            keep_own_look(scene)             # task 0518: looks tried here are never saved
            _lock_all()
            _hold()                          # task 0227: an object that kept the mark but lost hide_select
            LAST_PICK[0] = ""                # what was selected before the lock is no click in the Client view
            if not bpy.app.background:
                _add_keys()                  # task 0227: the keys, also when the add-on keymap was not there at start
            _xview_hook(scene, True)         # task 0480g: the Exploded views window closes, its fields refuse
            _maker_hook(scene)               # task 0700: the Surroundings maker closes, its fields refuse
        else:
            ON[0] = False
            try:                             # task 0733: the Client view's PIN goes with the Client view
                from . import client_pin
                client_pin.clear()
            except Exception as exc:  # noqa: BLE001 - never stop the unlock over it
                print("Fresing Render: the Client view's PIN not cleared:", exc)
            for sc in list(bpy.data.scenes):   # task 0518: leaving the Client view puts the project's own look back
                if sc.name in _OWN and getattr(sc, "fresing", None) is not None:
                    try:
                        restore_own_look(sc)
                    except Exception as exc:  # noqa: BLE001
                        print("Fresing Render: the project's own look not put back:", exc)
            count = len(bpy.data.objects)     # Blender counts its list in C: ~0.2 ms at 11,000 objects
            clean = _CLEAN[0] is not None and _CLEAN[0] == count
            if not clean and marked():        # task 0647: a walk over every object only when marks may be there
                _unlock_all()
            _xview_hook(scene, False)        # task 0480g: the model stands as before the Client view's sliders
            try:                             # task 0253: what the Client view's right-click menu hid in the view
                if not clean:
                    from . import context_menu
                    context_menu.unhide_client()
            except Exception as exc:  # noqa: BLE001 - never stop the lock over the view
                print("Fresing Render: parts hidden in the Client view not shown again:", exc)
            else:
                _CLEAN[0] = count
        _swap_outliners(on)
        _editors(on)
        _file_menu(on)
        if on:
            _start_guard()
        else:
            _stop_guard()
    finally:
        _BUSY[0] = False
    _topbar_redraw()


# ---------------------------------------------------------------------------
# Blender's own workspace tabs, toolbar
# ---------------------------------------------------------------------------

def _draw_left_no_tabs(self, context):
    """Blender's top bar, left part, without the workspace tabs (the app has its own word "Workspace")."""
    layout = self.layout
    bpy.types.TOPBAR_MT_editor_menus.draw_collapsible(context, layout)
    screen = context.screen
    if screen is not None and screen.show_fullscreen:
        layout.separator(type="LINE")
        layout.operator("screen.back_to_previous", icon="SCREEN_BACK", text="Back to Previous")


_SHOWN = [None]              # Blender's tabs: True shown, False hidden, None not decided yet


def tabs_hidden() -> bool:
    return _SHOWN[0] is False


def blender_ui(on: bool, toolbar: bool = False) -> None:
    """``on`` (Full access): Blender's workspace tabs are drawn again. Off: the top bar is drawn without them, and
    (task 0241, ``quiet.py``) the 3D view header, the top bar's right part, the splash and File > New are quiet.
    ``toolbar``: also show Blender's toolbar in the 3D views (when the user switches to Full access; a project that
    opens starts with it folded in every workspace)."""
    on = bool(on)
    try:
        cls = bpy.types.TOPBAR_HT_upper_bar
    except AttributeError:
        return
    if on:
        _unpatch(cls, "draw_left")
    else:
        _patch(cls, "draw_left", _draw_left_no_tabs)
    changed = _SHOWN[0] is not on
    _SHOWN[0] = on
    wm = bpy.context.window_manager
    if not bpy.app.background and wm is not None:
        for win in wm.windows:
            for area in win.screen.areas:
                if area.type != "VIEW_3D":
                    continue
                space = area.spaces.active
                if not space.show_region_toolbar and (toolbar or changed):
                    set_regions(area, show_region_toolbar=True)      # task 0260: the region holds the left panel in every workspace
    if changed:
        _topbar_redraw()
    try:                                     # task 0241: the quiet window (3D view header, top bar, splash, File > New)
        from . import quiet
        quiet.apply(not on, toolbar=toolbar)
    except Exception as exc:  # noqa: BLE001 - never break the workspace switch over the drawing
        print("Fresing Render: quiet window not switched:", exc)
    if not bpy.app.background:               # task 0253: Blender's keys (their poll asks ``keys_quiet``) and the
        try:                                 # right-click menu
            _add_keys()
            from . import context_menu
            context_menu.apply(not on)
        except Exception as exc:  # noqa: BLE001 - never break the workspace switch over the keys
            print("Fresing Render: keys / right-click menu not switched:", exc)


CLASSES = (FRESING_OT_client_locked, FRESING_OT_client_unlock, FRESING_OT_blender_key, FRESING_OT_key_render, FRESING_OT_show_all_key, FRESING_OT_space_key,
           FRESING_OT_key_last_render)


def register() -> None:
    collect()                        # task 0585c: again, now that every class of the add-on is registered
    if _after_change not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_after_change)
    if _on_render_done not in bpy.app.handlers.render_complete:
        bpy.app.handlers.render_complete.append(_on_render_done)
    for lst, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save),
                    (bpy.app.handlers.load_pre, _forget_looks), (bpy.app.handlers.load_pre, _forget_clean),
                    (bpy.app.handlers.undo_post, _forget_clean), (bpy.app.handlers.redo_post, _forget_clean)):
        if fn not in lst:
            lst.append(fn)
    if not bpy.app.background:
        _add_keys()


def unregister() -> None:
    for lst, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save),
                    (bpy.app.handlers.load_pre, _forget_looks), (bpy.app.handlers.load_pre, _forget_clean),
                    (bpy.app.handlers.undo_post, _forget_clean), (bpy.app.handlers.redo_post, _forget_clean)):
        while fn in lst:
            lst.remove(fn)
    while _after_change in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_after_change)
    while _on_render_done in bpy.app.handlers.render_complete:
        bpy.app.handlers.render_complete.remove(_on_render_done)
    _remove_keys()
    ON[0] = False
    _stop_guard()
    try:                                   # the extension is switched off in a locked project: the parts are free
        if marked():                       # again (the project's workspace still says Client view: it locks again
            _unlock_all()                  # when the extension is back on)
        _swap_outliners(False)
    except Exception:  # noqa: BLE001
        pass
    for cls_name, attr in list(_ORIG):
        cls = getattr(bpy.types, cls_name, None)
        if cls is not None:
            _unpatch(cls, attr)
    _SHOWN[0] = None
