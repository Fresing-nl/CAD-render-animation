"""The Lifting gear window's buttons (task 0546): open / close it, a card, Load a saved set, Save to my library, Use
once, Put on the load, Take off, Remove a point, Stop using the set. The window itself: ``gear_window.py``."""
from __future__ import annotations

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty

from ..core import gear_layout as GL
from ..core import gear_points as GP
from ..core import lifting_gear_list as GLL
from ..core import lifting_library as LL
from ..core import lifting_set as LS
from ..core import places
from ..core import units_text as UT
from . import gear_nodes as GN
from . import gear_window as GW
from . import lifting, locations

KIND = "lifting"                   # the Locations kind the sets are saved in (the lifting equipment folders)

# the cards: (template, title, picture kind, picture node)
CARDS = (("1 leg", "1 leg", "group", {"legs": 1}), ("2 legs", "2 legs", "group", {"legs": 2}),
         ("4 legs", "4 legs", "group", {"legs": 4}), ("spreader", "Spreader + 4", "spreader", None),
         ("hoist", "Hoist + 2 legs", "hoist", None), ("frame on 2 legs", "Frame on 2 legs", "spreader", None),
         ("round part", "Sling round a part", LS.ROUND_PART, None),            # task 0604d: slings round a part
         ("2 round part", "2 slings round a part", LS.ROUND_PART, None),
         (LS.BEAM_ROUND, "Beam + 2 slings round a part", "spreader", None),   # task 0655b: from a spreader's padeyes
         (LS.PADEYE_ROUND, "Padeye + sling round a part", LS.ROUND_PART, None))   # task 0656b: both kinds in one set
ROUND_CARDS = {"round part": 1, "2 round part": 2, LS.BEAM_ROUND: 2}   # card -> how many slings round a part
# (the card with a lift point too, LS.PADEYE_ROUND, is not in ROUND_CARDS: its words ask for the hole and the part)


def card_graph(card: str):
    """The set a card starts from: a template of ``lifting_set`` – the round-part cards are ``round_part_set`` (1 or 2
    round slings choked round the part; the part and spot are clicked on the load)."""
    if card == LS.PADEYE_ROUND:                           # task 0656b
        g = LS.padeye_round_set()
    elif card == LS.BEAM_ROUND:                           # task 0655b: SB-10, two web slings 1 t x 2 m choked, pads
        g = LS.beam_round_part_set()
    elif card in ROUND_CARDS:
        g = LS.round_part_set(ROUND_CARDS[card])
    else:
        g = LS.template(card)
    from . import sling_tables                            # task 0657b: its slings from the company's table in use
    sling_tables.stamp_new(g)
    return g


def card_picture(card: str) -> tuple:
    """(kind, node) of a card's picture: a group of legs, or the card's own spreader / hoist."""
    for name, _title, kind, node in CARDS:
        if name == card:
            if node is not None:
                return kind, node
            g = card_graph(name)
            if kind == LS.ROUND_PART and kind not in LS.KINDS:       # the canvas has no picture of it yet (0604b)
                return "group", {"legs": ROUND_CARDS[name]}
            n = next((x for x in g.nodes if x.get("kind") == kind), None)
            return kind, dict(n) if n is not None else {}
    return "group", {"legs": 4}


def _ld(context):
    return GW.the_load(context.scene)


def _poll_load(cls, context) -> bool:
    if context.scene is None or not hasattr(context.scene, "fresing"):
        return False
    if _ld(context) is None:
        cls.poll_message_set(f"Make a load first: {places.where('lifting_load')}")
        return False
    return True


def _poll_edit(cls, context) -> bool:
    if not _poll_load(cls, context):
        return False
    if GN.lock_on():
        cls.poll_message_set(GN.CLIENT)
        return False
    return True


def own_sets(force: bool = False) -> list:
    """The saved sets to load: the user's rigging sets and sling sets (Mine / Department / Company), no cranes."""
    out = []
    for it in lifting.library(force):
        k = it.data.get("kind")
        if it.problems:
            continue
        if k == "rigging_set" or (k == "sling"):
            out.append(it)
    return sorted(out, key=lambda it: (it.builtin, it.data.get("kind") != "rigging_set", str(it.data.get("name", ""))))


def badge(it) -> str:
    if it.builtin:
        return "Built-in"
    try:
        return locations.badge_of(it.path, KIND) or "Mine"
    except Exception:  # noqa: BLE001
        return "Mine"


_ITEMS: list = []


def _set_items(self, context):
    _ITEMS.clear()
    for i, it in enumerate(own_sets()):
        name = str(it.data.get("name", "")) or "(no name)"
        what = "a saved set" if it.data.get("kind") == "rigging_set" else "a sling set"
        _ITEMS.append((it.path or f"#{i}", f"{name} ({badge(it)})", f"Starts from {what}: {name}"))
    if not _ITEMS:
        _ITEMS.append(("NONE", "No saved sets yet", "Save a set with Save to my library…"))
    return _ITEMS


def _start(context, g, words: str, name: str = ""):
    if name:
        GLL.named(g, name)                      # task 0547: the printed plan names the set (a card's or a saved set's name)
    ld = _ld(context)
    if ld.rig_state != "NONE":
        from . import lifting_rig as RG
        RG.remove(context.scene, ld)
    old = GW.clear_points(ld)
    t = GN.canvas_tree(make=False)
    if t is None or GN.load_of(t) != ld:
        GN.canvas(None, ld)                       # the canvas shows this load (also with no window: tests, the tour)
    GN.set_graph(ld, g, "card")
    if old:
        words += f" (the load's {old} earlier lift point{'s' if old != 1 else ''} went: Ctrl+Z brings them back)"
    GN.select_node(None)
    GN.say(words)
    win = GW.window()
    if win is not None:
        cv = GW.parts(win)["canvas"]
        if cv is not None:
            bpy.app.timers.register(lambda: (GN.home(cv), None)[1], first_interval=0.1)
    GW.redraw()


class FRESING_OT_gear_window(bpy.types.Operator):
    """Opens the Lifting gear window for the load: cards on top to start from, the set as nodes on the left (drag gear
    from the strip onto a node), the load on the right – hover a hole or a padeye's eye and click it to make it a
    lifting point. Put on the load draws the gear and checks it; Hang on the hook then hangs the load on this set"""
    bl_idname = "fresing.gear_window"
    fr_client_view = "the Lifting gear window opens look-only (task 0546)"
    bl_label = "Lifting gear…"
    bl_options = set()

    @classmethod
    def poll(cls, context):
        return _poll_load(cls, context)

    def execute(self, context):
        ld = lifting.active_load(context.scene)
        why = GW.open_window(context, ld)
        if why:
            self.report({"INFO"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_gear_window_close(bpy.types.Operator):
    """Closes the Lifting gear window. The set stays on the load; the window opens again where it was"""
    bl_idname = "fresing.gear_window_close"
    fr_client_view = "the Lifting gear window opens look-only (task 0546)"
    bl_label = "Close"
    bl_options = set()

    def execute(self, context):
        if GW.window_of(context) is not None:
            bpy.app.timers.register(lambda: (GW.close(), None)[1], first_interval=0.01)
        else:
            GW.close()
        return {"FINISHED"}


class FRESING_OT_gear_card(bpy.types.Operator):
    """Starts the set from this card (it replaces the set on the canvas – Ctrl+Z brings the old one back). Then click
    a node and a piece in the gear strip to add to it, and click the holes on the load"""
    bl_idname = "fresing.gear_card"
    bl_label = "Start from a card"
    bl_options = {"REGISTER", "UNDO"}

    card: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        title = next((t for n, t, _k, _p in CARDS if n == properties.card), properties.card)
        return f"Starts the set from the card '{title}' (it replaces the set on the canvas – Ctrl+Z brings the old " \
               "one back). Then add gear from the strip and click the holes on the load"

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        try:
            g = card_graph(self.card)
        except (KeyError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        title = next((t for n, t, _k, _p in CARDS if n == self.card), self.card)
        n = len(GP.numbered(g))
        if self.card == LS.PADEYE_ROUND:
            words = f"'{title}': now click the padeye's hole on the load, then the part the sling goes round"
        elif self.card in ROUND_CARDS:
            words = (f"'{title}': now click the part on the load, on the right – one click for each sling "
                     "(select the sling's end first)")
        else:
            words = f"'{title}': now click the {n} hole{'s' if n != 1 else ''} on the load, on the right"
        _start(context, g, name=title, words=words)
        return {"FINISHED"}


class FRESING_OT_gear_load_set(bpy.types.Operator):
    """Starts from a rigging set or sling set saved in your library (Mine, Department or Company)
    (it replaces the set on the canvas – Ctrl+Z brings the old one back)"""
    bl_idname = "fresing.gear_load_set"
    bl_label = "Load a saved set"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "item"

    item: EnumProperty(name="Set", items=_set_items, description="The saved set to start from")

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        it = next((x for x in own_sets() if x.path == self.item), None)
        if it is None:
            self.report({"WARNING"}, "That set is not there any more")
            return {"CANCELLED"}
        try:
            g = LL.graph_of(it)
        except (LL.LibraryError, ValueError, TypeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        _start(context, g, name=str(it.data.get("name", "")), words=f"'{it.data.get('name', '')}' loaded: click the holes on the load, on the right")
        return {"FINISHED"}


class FRESING_OT_gear_save(bpy.types.Operator):
    """Saves this set in your library (Mine, Department or Company – your Lifting equipment folders in Fresing
    Settings > Locations), so every project can start from it with Load a saved set"""
    bl_idname = "fresing.gear_save"
    fr_form = "window"
    bl_label = "Save to my library…"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The set's name, for example \"2-leg chain 10 mm with 4.75 t bows\"")
    where: EnumProperty(name="Save in", items=locations.where_items(KIND),
                        description="The folder it goes into: your own folders first, then the company's or "
                                    "department's folders you may write to (Fresing Settings > Locations)")

    @classmethod
    def poll(cls, context):
        if not _poll_edit(cls, context):
            return False
        if not GW.has_set(_ld(context)):
            cls.poll_message_set("Start a set from a card first")
            return False
        return True

    def invoke(self, context, event):
        ld = _ld(context)
        self.name = f"{ld.name} set" if ld is not None else "My set"
        from . import form_window
        return form_window.open(self, context, width=460, height=260, title="Save to my library", confirm="Save",
                                icon="FILE_TICK")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        if len(locations.save_choices(KIND)) > 1:
            layout.prop(self, "where")
        else:
            path = locations.save_folder(KIND, make=False)
            layout.label(text=("It goes into: " + path) if path else locations.no_folder_text(KIND),
                         icon="FILE_FOLDER" if path else "ERROR")

    def execute(self, context):
        ld = _ld(context)
        root = locations.where_value(self.where) or locations.save_folder(KIND)
        if not root:
            self.report({"ERROR"}, locations.no_folder_text(KIND))
            return {"CANCELLED"}
        name = self.name.strip() or "My set"
        try:
            w = LL.write_set(GN.graph(ld), name, root)
        except (LL.LibraryError, ValueError, OSError) as exc:
            self.report({"ERROR"}, " ".join(str(exc).split()))
            return {"CANCELLED"}
        try:
            locations.made(root)
        except Exception:  # noqa: BLE001
            pass
        lifting.library(force=True)
        path = getattr(w, "path", "") or root
        GN.say(f"Saved '{name}' in your library")
        self.report({"INFO"}, f"Saved '{name}': {path}")
        return {"FINISHED"}


class FRESING_OT_gear_use_once(bpy.types.Operator):
    """Uses this set for this load only: it is kept in the project (not in your library) and 8 Lifting plan > Rigging hangs
    the load on it. Closes the window"""
    bl_idname = "fresing.gear_use_once"
    bl_label = "Use once"
    bl_options = set()

    @classmethod
    def poll(cls, context):
        if not _poll_edit(cls, context):
            return False
        if not GW.has_set(_ld(context)):
            cls.poll_message_set("Start a set from a card first")
            return False
        return True

    def execute(self, context):
        ld = _ld(context)
        self.report({"INFO"}, f"{ld.name}: Rigging uses this set (kept in this project)")
        if GW.window_of(context) is not None:
            bpy.app.timers.register(lambda: (GW.close(), None)[1], first_interval=0.01)
        return {"FINISHED"}


class FRESING_OT_gear_put_on(bpy.types.Operator):
    """Puts the set on the load: each end on its picked hole, the shackles turned to their legs, the legs' lengths
    worked out so the load hangs level, and the gear drawn on the load. What does not fit is said in amber or red
    under the canvas. Hang on the hook (8 Lifting plan > Rigging) then hangs the load on it"""
    bl_idname = "fresing.gear_put_on"
    bl_label = "Put on the load"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _poll_edit(cls, context):
            return False
        if not GW.has_set(_ld(context)):
            cls.poll_message_set("Start a set from a card first")
            return False
        return True

    def execute(self, context):
        ld = _ld(context)
        try:
            placed = GW.put_on(context, ld)
        except ValueError as exc:
            GW.say(str(exc), True)
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        st = GW.state_of(ld)
        words = {"ok": "all fits", "warn": "see the amber lines", "bad": "see the red lines"}[st or "ok"]
        rated = f"rating {UT.t(placed.rating.rating / 1000, 2)}" if placed.rating.rating else "not rated"
        GW.say(f"On the load: tilt {placed.tilt:.1f}°, {rated} – {words}", st == "bad")
        self.report({"INFO"}, f"{ld.name}: the set is on the load ({words})")
        GW.redraw()
        return {"FINISHED"}


class FRESING_OT_gear_take_off(bpy.types.Operator):
    """Takes the drawn gear off the load (and off the hook, if it hangs there). The set and its points stay"""
    bl_idname = "fresing.gear_take_off"
    bl_label = "Take off"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _poll_edit(cls, context):
            return False
        ld = _ld(context)
        if not (len(ld.rig_objects) or ld.rig_state != "NONE" or ld.get(GW.PUT)):
            cls.poll_message_set("The set is not on the load")
            return False
        return True

    def execute(self, context):
        GW.take_off(context.scene, _ld(context))
        GW.say("Taken off: the set and its points stay")
        GW.redraw()
        return {"FINISHED"}


class FRESING_OT_gear_point_remove(bpy.types.Operator):
    """Removes this lifting point from the load (the lift point stays in the set: click a hole to give it a new one)"""
    bl_idname = "fresing.gear_point_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        ld = _ld(context)
        n = GW.number_of(ld, self.node)
        if not GW.remove_point(ld, self.node):
            self.report({"WARNING"}, "That point is not on the load")
            return {"CANCELLED"}
        GN.solve(GN.graph(ld), ld)
        GW.say(f"Point {n} removed: click a hole to give it a new one")
        GW.redraw()
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------------
# the settings of a "Round a part" end (task 0604d): the choices are keys of the end's node in the set's text (the truth),
# written through ONE function, one undo step per button; the spot itself is ``lifting_wrap``'s stored end

END_CHOICES = {"hitch": ("choke", "basket", "across"), "wraps": ("1", "2")}   # across: a basket on two padeyes (0655e)
TURN_STEP = 15.0                                     # the ‹ 15° › buttons
END_WORDS = {"hitch": "hitch", "wraps": "wraps", "turn": "turn of the plane", "choke_at": "choke point",
             "pads": "pads on the edges"}


def _norm_turn(v: float) -> float:
    """A turn in degrees in (-180, 180], to a tenth (a typed 375 is 15)."""
    v = (float(v) + 180.0) % 360.0 - 180.0
    return 180.0 if v == -180.0 else round(v, 1)


def end_value(key: str, value):
    """What a button's text ``value`` means for the end's ``key`` (a number of degrees, a choice, yes / no); a
    ``choke_at`` of '' is "towards the hook" (the key goes: ``None``). Raises ValueError in words."""
    if key not in END_WORDS:
        raise ValueError(f"A round-part end has no setting '{key}'.")
    v = str(value).strip()
    if key in END_CHOICES:
        if v not in END_CHOICES[key]:
            raise ValueError(f"The {END_WORDS[key]} is {' or '.join(END_CHOICES[key][:2])}, not '{v}'.")
        return int(v) if key == "wraps" else v
    if key == "pads":
        if v.lower() not in ("1", "0", "true", "false", "yes", "no"):
            raise ValueError("Pads on the edges is yes or no.")
        return v.lower() in ("1", "true", "yes")
    if key == "choke_at" and v == "":
        return None
    try:
        num = float(v.replace(",", "."))
    except ValueError:
        raise ValueError(f"The {END_WORDS[key]} is a number of degrees, not '{v}'.") from None
    if num != num or abs(num) == float("inf"):
        raise ValueError(f"The {END_WORDS[key]} is a number of degrees.")
    return _norm_turn(num)


def set_end(ld, nid: str, key: str, value) -> str:
    """Write one choice of the "Round a part" end ``nid`` into the load's set (``value`` as a button's text); a Put on
    that was made is dropped by the set's change (Put on the load draws the wraps again). Returns the words for the
    window ('' when nothing changed). Raises ValueError in words. The caller's undo step is the operator's own."""
    g = GN.graph(ld)
    n = g.node(nid)
    if n is None or n.get("kind") != LS.ROUND_PART:
        raise ValueError("That is not a sling round a part: select its end on the canvas first.")
    new = end_value(key, value)
    if key == "hitch":
        return _set_hitch(ld, g, n, new)
    if new is None:
        if key not in n:
            return ""
        del n[key]
    elif key in n and n[key] == new and type(n[key]) is type(new):
        return ""
    else:
        n[key] = new
    g.touch()
    GN.set_graph(ld, g, "end")
    shown = {"wraps": {1: "once", 2: "twice"}.get(new), "turn": f"{new}°",
             "choke_at": "towards the hook" if new is None else f"{new}°", "pads": "on" if new else "off"}[key]
    who = g.title(nid)
    return f"{who[:1].upper() + who[1:]}: {END_WORDS[key]} {shown} – Put on the load to see it"


def _set_hitch(ld, g, n: dict, new: str) -> str:
    """``set_end`` for the hitch: choke, basket – or a basket across two padeyes of the spreader above it (task 0655e),
    which gives the sling a second way up; choosing one of the others takes that way off again."""
    from . import lifting_rig as RG
    nid = n["id"]
    was = "across" if LS.across(g, nid) else n.get("hitch", "")
    if was == new:
        return ""
    who = g.title(nid)
    who = who[:1].upper() + who[1:]
    if new == "across":
        GL.put_across(g, nid, RG.lookup())
        said = "a basket across two padeyes, one end of the sling on each"
    else:
        GL.take_across(g, nid)
        n["hitch"] = new
        said = f"hitch {new}" + (", on one padeye again" if was == "across" else "")
    g.touch()
    GN.set_graph(ld, g, "end")
    return f"{who}: {said} – Put on the load to see it"


class FRESING_OT_gear_end_set(bpy.types.Operator):
    """Changes one setting of this sling round a part – how it goes round (choke or basket), once or twice, the turn of
    its plane, where the choke is put, the pads on the edges. Put on the load again to see it (Ctrl+Z takes the change
    back)"""
    bl_idname = "fresing.gear_end_set"
    bl_label = "Sling settings"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        k, v = properties.key, properties.value
        if k == "hitch":
            if v == "across":
                return ("The sling goes under the part like a cradle, one end up to each of two bottom padeyes of the "
                        "spreader (a basket across two padeyes). Needs a spreader above the sling with a free padeye")
            return ("The sling goes round the part and through its own loop and pulls tight (a choke, the natural way)"
                    if v == "choke" else
                    "The sling hangs under the part like a cradle, both ends up on the hook (a basket)")
        if k == "wraps":
            return ("The sling goes once round the part" if v == "1" else
                    "The sling goes twice round the part (a double wrap)")
        if k == "turn":
            return ("Turns the sling's plane back to square to the part" if v in ("0", "0.0")
                    else f"Turns the sling's plane to {v}° from square to the part")
        if k == "choke_at":
            return ("The choke lies where the sling's weight pulls it – towards the hook" if v == ""
                    else f"Puts the choke {v}° round the part from its first side, where you want it")
        if k == "pads":
            return ("Puts a pad on every sharp edge the sling goes over, so it is not cut" if v in ("1", "true")
                    else "Takes the pads off the sling's edges")
        return "Changes one setting of this sling round a part"

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        try:
            words = set_end(_ld(context), self.node, self.key, self.value)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            GW.say(str(exc), bad=True)
            return {"CANCELLED"}
        if words:
            GW.say(words)
        GW.redraw()
        return {"FINISHED"}


class FRESING_OT_gear_end_balance(bpy.types.Operator):
    """Moves this sling along its part so the load hangs level: the sling's spot goes to where the part balances under
    the hook (the other slings stay). Put on the load again to see it (Ctrl+Z takes it back)"""
    bl_idname = "fresing.gear_end_balance"
    bl_label = "Over the balance point"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        from . import lifting_wrap as LW
        ld = _ld(context)
        if LW.point_of(ld, self.node) is None:
            GW.say("Pick the spot of this sling on the part first (click the part on the right).", bad=True)
            self.report({"WARNING"}, GW.W["msg"])
            return {"CANCELLED"}
        try:
            left = LW.balance(context.scene, ld, self.node)
        except ValueError as exc:
            GW.say(str(exc), bad=True)
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        GW._drop_put(ld)                                  # the drawn wraps are the old spot's
        GW.say(f"The sling moved over the balance point: the load hangs {left:.2f}° off level – "
               "Put on the load to see it")
        GW.redraw()
        return {"FINISHED"}


class FRESING_OT_gear_end_repick(bpy.types.Operator):
    """Forgets where this sling goes round the part, so you can click the part again (the other settings stay).
    Ctrl+Z brings the old spot back"""
    bl_idname = "fresing.gear_end_repick"
    bl_label = "Pick the spot again"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        from . import lifting_wrap as LW
        ld = _ld(context)
        g = GN.graph(ld)
        n = g.node(self.node)
        if n is None or n.get("kind") != LS.ROUND_PART:
            self.report({"WARNING"}, "That is not a sling round a part")
            return {"CANCELLED"}
        LW.forget_end(ld, self.node)
        GW._drop_put(ld)
        GW.W["lit"] = self.node
        who = g.title(self.node)
        GW.say(f"{who[:1].upper() + who[1:]}: now click the part on the load, on the right")
        GW.redraw()
        return {"FINISHED"}


class FRESING_OT_gear_stop(bpy.types.Operator):
    """Stops using the Lifting gear set on this load: Rigging goes back to the sling set, shackles and spreader picked
    in the panel. The points picked in the window stay as plain lift points"""
    bl_idname = "fresing.gear_stop"
    bl_label = "Stop using the set"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _poll_edit(cls, context):
            return False
        if not GW.has_set(_ld(context)):
            cls.poll_message_set("This load has no Lifting gear set")
            return False
        return True

    def execute(self, context):
        ld = _ld(context)
        GW.take_off(context.scene, ld)
        GN.set_graph(ld, LS.Graph(), "stop")
        if GN.KEY in ld.keys():
            del ld[GN.KEY]
        for p in ld.points:
            p.node = ""
        lifting._READ.clear()
        GW.redraw()
        self.report({"INFO"}, f"{ld.name}: Rigging uses the panel's sling set again")
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------------
# a round or web sling's size and length from the sling table in use (task 0657b): written into the sling's node in the
# set's text (``sling_tables.stamp_node``), one undo step per pick

def _num_or_none(text: str):
    t = str(text or "").strip().replace(",", ".")
    return float(t) if t else None


def _sling_say(context, words: str, bad: bool = False) -> None:
    GW.say(words, bad)
    GW.redraw()


class FRESING_OT_gear_leg_set(bpy.types.Operator):
    """Gives this sling, chain or wire rope the size picked from your sling table – its working load limit with the table's
    colour, width and thickness, or its diameter and grade – or the length picked. Put on the load again to see it (Ctrl+Z takes it back)"""
    bl_idname = "fresing.gear_leg_set"
    bl_label = "Sling size"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    wll: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    length: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    diameter: StringProperty(options={"SKIP_SAVE", "HIDDEN"})        # task 0657e: a chain's or a wire rope's size, mm …
    grade: StringProperty(options={"SKIP_SAVE", "HIDDEN"})           # … and a chain's grade

    @classmethod
    def description(cls, context, properties):
        if properties.diameter:
            what = f"grade {properties.grade} chain" if properties.grade else "wire rope"
            return (f"Makes this leg the {_num_or_none(properties.diameter):g} mm {what} of the list, with its working load "
                    "limit; it is drawn in that size. Ctrl+Z takes it back")
        if properties.wll:
            return (f"Gives this sling the {_num_or_none(properties.wll):g} t row of your sling table: its colour, width and thickness "
                    "come with it. Ctrl+Z takes it back")
        if properties.length:
            return f"Makes this sling {_num_or_none(properties.length):g} m long. Ctrl+Z takes it back"
        return "Gives this sling a size or a length from your sling table"

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        from . import sling_tables as ST
        try:
            words = ST.stamp_node(_ld(context), self.node or (GN.selected() or ""), wll=_num_or_none(self.wll),
                                  length=_num_or_none(self.length), grade=int(self.grade) if self.grade else None,
                                  diameter=_num_or_none(self.diameter))
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            _sling_say(context, str(exc), True)
            return {"CANCELLED"}
        if not words:
            return {"CANCELLED"}
        _sling_say(context, words)
        return {"FINISHED"}


class FRESING_OT_gear_leg_length(bpy.types.Operator):
    """Type a length for this sling – also one your sling table does not keep (the window then says it is not in your
    list). Ctrl+Z takes it back"""
    bl_idname = "fresing.gear_leg_length"
    fr_form = "popup"                 # task 0657b: one number typed for the selected sling's length (owner's Q3)
    bl_label = "Type a length"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    length: FloatProperty(name="Length (m)", min=0.2, max=100.0, default=2.0, precision=2, step=10,
                          description="The sling's length in metres, from eye to eye (0.2 – 100 m)")

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def invoke(self, context, event):
        from . import sling_tables as ST
        n = GN.graph(_ld(context)).node(self.node or (GN.selected() or "")) or {}
        self.length = ST.length_of(n) or 2.0
        return context.window_manager.invoke_props_dialog(self, width=260)

    def execute(self, context):
        from . import sling_tables as ST
        try:
            words = ST.stamp_node(_ld(context), self.node or (GN.selected() or ""), length=round(self.length, 3))
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            _sling_say(context, str(exc), True)
            return {"CANCELLED"}
        if words:
            _sling_say(context, words)
        return {"FINISHED"}


class FRESING_OT_gear_unit_numbers(bpy.types.Operator):
    """Type this passive heave unit's own numbers: its loads, lengths, mass and its own period (or the gas it is
    worked out from). Ctrl+Z takes it back"""
    bl_idname = "fresing.gear_unit_numbers"
    fr_form = "popup"                 # task 0858g: a few numbers of the selected unit, like the sling's length
    bl_label = "Heave unit numbers"
    bl_options = {"REGISTER", "UNDO"}

    node: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    load_min: FloatProperty(name="Smallest load (t)", min=0.0, max=10000.0, default=10.0,
                            description="The lightest load the unit is made for (t; 0 = not said)")
    wll: FloatProperty(name="Largest load (t)", min=0.1, max=10000.0, default=30.0,
                       description="The heaviest load the unit is made for (t) – its working load limit")
    mass: FloatProperty(name="Own mass (kg)", min=0.0, max=1.0e6, default=2600.0, precision=0,
                        description="What the unit itself weighs (kg)")
    length_in: FloatProperty(name="Length, rod in (m)", min=0.2, max=100.0, default=3.8,
                             description="From eye to eye with the rod all the way in (m)")
    length_out: FloatProperty(name="Length, rod out (m)", min=0.3, max=100.0, default=5.8,
                              description="From eye to eye with the rod all the way out (m); the difference is the stroke")
    period: FloatProperty(name="Own period (s)", min=0.0, max=1000.0, default=0.0,
                          description="The unit's own period, with its gas charged for the load (s; 0 = work it out from the gas)")
    gas_volume: FloatProperty(name="Gas volume (litres)", min=0.0, max=1.0e6, default=700.0, precision=0,
                              description="The gas the piston squeezes (litres; 0 = not known)")
    piston: FloatProperty(name="Piston Ø (mm)", min=0.0, max=5000.0, default=220.0, precision=0,
                          description="The piston's diameter (mm; 0 = not known)")
    charged: FloatProperty(name="Gas charged for (t)", min=0.0, max=10000.0, default=0.0,
                           description="The load the gas is charged for (t; 0 = for the load it carries)")

    KEYS = ("load_min", "wll", "mass", "length_in", "length_out", "period", "gas_volume", "piston", "charged")

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def _node(self, context):
        g = GN.graph(_ld(context))
        n = g.node(self.node or (GN.selected() or ""))
        return (g, n) if n is not None and n.get("kind") == LS.HEAVE_UNIT else (g, None)

    def invoke(self, context, event):
        _g, n = self._node(context)
        if n is None:
            self.report({"WARNING"}, "Select a passive heave unit on the canvas first.")
            return {"CANCELLED"}
        from . import lifting_rig
        look = lifting_rig.lookup(context.scene)
        data = (look(n["ref"]) if n.get("ref") else None) or {}
        have = {**(LS._item_numbers(data) if data else {}), **n}
        for k in self.KEYS:
            setattr(self, k, float(have.get(k) or 0.0))
        self.node = n["id"]
        return context.window_manager.invoke_props_dialog(self, width=300)

    def execute(self, context):
        from ..core import gear_swell as SW
        g, n = self._node(context)
        if n is None:
            self.report({"WARNING"}, "Select a passive heave unit on the canvas first.")
            return {"CANCELLED"}
        new = {"id": n["id"], "kind": n["kind"],
               **{k: round(float(getattr(self, k)), 4) for k in self.KEYS if getattr(self, k) > 0}}
        for k in ("pos", "name", "group"):
            if k in n:
                new[k] = n[k]
        probs = SW.unit_of(new).problems
        if probs:
            words = f"Not changed: {probs[0]}."
            self.report({"WARNING"}, words)
            _sling_say(context, words, True)
            return {"CANCELLED"}
        n.clear()
        n.update(new)
        g.touch()
        GN.set_graph(_ld(context), g, "unit")
        _sling_say(context, "Heave unit: your own numbers")
        return {"FINISHED"}


class FRESING_OT_gear_slings_use_newer(bpy.types.Operator):
    """Gives every sling of this set that came from this sling table the newest version's colour and size (each keeps
    its working load limit and length). Ctrl+Z takes it back"""
    bl_idname = "fresing.gear_slings_use_newer"
    bl_label = "Use the new one"
    bl_options = {"REGISTER", "UNDO"}

    table: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll_edit(cls, context)

    def execute(self, context):
        from . import sling_tables as ST
        try:
            words = ST.use_newer(_ld(context), self.table)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            _sling_say(context, str(exc), True)
            return {"CANCELLED"}
        if not words:
            return {"CANCELLED"}
        _sling_say(context, words)
        self.report({"INFO"}, words)
        return {"FINISHED"}


class FRESING_MT_gear_sling_size(bpy.types.Menu):
    """The sizes of your sling table for the selected sling, chain or wire rope"""
    bl_idname = "FRESING_MT_gear_sling_size"
    bl_label = "Size"

    def draw(self, context):
        from . import sling_tables as ST
        from ..core import sling_standard as SS
        ld = _ld(context)
        nid = GN.selected() or ""
        n = GN.graph(ld).node(nid) if ld is not None and nid else None
        if n is None or n.get("kind") not in LS.LEGS:
            self.layout.label(text="Select a sling, a chain leg or a wire rope leg first")
            return
        kind = SS.table_kind(n["kind"])
        std = ST.table_for(kind)
        rows = SS.choices(kind, std)
        if not rows:
            self.layout.label(text=f"{std.name} has no {SS.title(kind).lower()}s")
        have = std.row_like(kind, n) if kind in SS.STEEL else std.row(kind, float(n.get("wll", 0) or 0))
        for row, text in rows:
            op = self.layout.operator("fresing.gear_leg_set", text=text, icon="CHECKMARK" if have is row else "BLANK1")
            op.node = nid                          # repr: every figure – "9.61616" is not the table's 9.616158
            if kind in SS.STEEL:
                op.diameter, op.grade = repr(row.diameter), str(row.grade or "")
            else:
                op.wll = repr(row.wll)
        self.layout.separator()                    # task 0657d: the company's own table is made from here too
        self.layout.operator("fresing.sling_tables", text="Sling colours and sizes…", icon="PREFERENCES")


class FRESING_MT_gear_sling_length(bpy.types.Menu):
    """The lengths your sling table keeps for the selected sling, chain or wire rope"""
    bl_idname = "FRESING_MT_gear_sling_length"
    bl_label = "Length"

    def draw(self, context):
        from . import sling_tables as ST
        from ..core import sling_standard as SS
        ld = _ld(context)
        nid = GN.selected() or ""
        n = GN.graph(ld).node(nid) if ld is not None and nid else None
        if n is None or n.get("kind") not in LS.LEGS:
            self.layout.label(text="Select a sling, a chain leg or a wire rope leg first")
            return
        have = ST.length_of(n)
        for x in ST.table_for(n["kind"]).lengths.get(SS.table_kind(n["kind"])) or ():
            op = self.layout.operator("fresing.gear_leg_set", text=f"{x:g} m",
                                      icon="CHECKMARK" if abs(have - x) < 1e-6 else "BLANK1")
            op.node, op.length = nid, repr(x)
        self.layout.separator()
        self.layout.operator("fresing.gear_leg_length", text="Type a length…").node = nid


CLASSES = (FRESING_OT_gear_unit_numbers, FRESING_OT_gear_window, FRESING_OT_gear_window_close, FRESING_OT_gear_card, FRESING_OT_gear_load_set,
           FRESING_OT_gear_save, FRESING_OT_gear_use_once, FRESING_OT_gear_put_on, FRESING_OT_gear_take_off,
           FRESING_OT_gear_point_remove, FRESING_OT_gear_stop, FRESING_OT_gear_end_set,
           FRESING_OT_gear_end_balance, FRESING_OT_gear_end_repick, FRESING_OT_gear_leg_set,
           FRESING_OT_gear_leg_length, FRESING_OT_gear_slings_use_newer, FRESING_MT_gear_sling_size,
           FRESING_MT_gear_sling_length)
