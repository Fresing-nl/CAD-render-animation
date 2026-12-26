"""Task 0775 – M0 test link (a THROW-AWAY test, never app code). Lets an AI app on this PC (Claude Desktop) look at
the open Fresing Render project and ask for ONE kind of change, shown as a card you Accept or Skip.

How it is started: "Start Fresing Render with the M0 test link.bat" starts the installed Fresing Render with
``--python m0_link.py``; nothing is installed into the app and nothing stays after it is closed.

The link is OFF until you switch it on: Fresing menu > "M0 test link: off – switch on". While it is on, the app
listens on 127.0.0.1 only (a port the system picks) and writes ONE small file:

    <link folder>/<pid>.json   {"pid", "port", "code", "project", "active", "version"}

Windows: <link folder> = %APPDATA%\\Fresing Render\\m0_link ; elsewhere ~/.config/fresing_render/m0_link
(FRESING_M0_LINK_DIR overrides it). The bridge an AI app starts reads it and sends the one-time code first; once
used, a new code is written. A connection that starts like a web request is closed at once.

Messages (one JSON object per line, both ways) – the protocol of study 0750's prototype (``app_link.py``), plus
``detach``: the bridge stopped waiting for a card (its AI app has a time limit); the card stays, its result is kept
for the reading tool ``card_state``.

Tools: list_parts, list_joints, describe_project, card_state (reading) · set_joint_limit (a card: nothing changes
before Accept).
"""
from __future__ import annotations

bl_info = {"name": "Fresing Render M0 test link (task 0775)", "author": "Fresing", "version": (0, 0, 1),
           "blender": (5, 2, 0), "category": "System", "description": "Throw-away test: AI app link"}

import json
import math
import os
import platform
import secrets
import select
import socket
import sys
import time

import bpy

KIT = "M0 kit 1"
READ, STEP = "read", "step"
HTTP_START = (b"GET ", b"POST", b"PUT ", b"HEAD", b"OPTI", b"DELE", b"PATC", b"CONN", b"TRAC")
MAX_LINE = 1 << 20
HELLO_WITHIN_S = 5.0


def link_dir():
    if os.environ.get("FRESING_M0_LINK_DIR"):
        return os.environ["FRESING_M0_LINK_DIR"]
    if sys.platform == "win32":
        return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Fresing Render", "m0_link")
    return os.path.join(os.path.expanduser("~"), ".config", "fresing_render", "m0_link")


# ---- the app (found among the loaded modules: the extension's package name depends on how it was installed) ------
def app_module(sub):
    for name, mod in list(sys.modules.items()):
        if name.endswith("fresing_render." + sub) and mod is not None:
            return mod
    return None


def app_version():
    for name, mod in list(sys.modules.items()):
        if name.endswith("fresing_render") and hasattr(mod, "__version__"):
            return mod.__version__
    return "?"


def scene():
    sc = getattr(bpy.context, "scene", None)
    if sc is None and bpy.context.window_manager.windows:
        sc = bpy.context.window_manager.windows[0].scene
    return sc


def client_view_locked():
    ws = app_module("blender.workspaces")
    try:
        return bool(ws and ws.locked(scene()))
    except Exception:
        return False


def _joints():
    fr = getattr(scene(), "fresing", None)
    return list(fr.joints) if fr is not None else []


def _turns(j):
    return j.kind == "ROTATE"


def _show(j, v):
    """A joint value as the user reads it: degrees or mm."""
    return round(math.degrees(v), 2) if _turns(j) else round(v * 1000.0, 1)


def _unit(j):
    return "°" if _turns(j) else " mm"


def _limits_text(j):
    if not j.use_limits:
        return "no limits"
    lo, hi = (j.rot_min, j.rot_max) if _turns(j) else (j.slide_min, j.slide_max)
    return f"{_show(j, lo)} … {_show(j, hi)}{_unit(j)}"


def _parts():
    return [o for o in scene().objects if o.type == "MESH" and not o.name.startswith("FR ")]


# ---- the tools ---------------------------------------------------------------------------------------------------
def t_describe_project(args):
    sc = scene()
    js = _joints()
    cams = [o.name for o in sc.objects if o.type == "CAMERA"]
    roots = [o.name for o in sc.objects if o.parent is None and o.type == "EMPTY" and o.get("fr_model_root")]
    return {"project": os.path.basename(bpy.data.filepath) or "(not saved yet)", "unsaved_changes": bpy.data.is_dirty,
            "parts": len(_parts()), "models": roots, "joints": len(js), "cameras": cams,
            "client_view_lock": client_view_locked(), "app_version": app_version()}


def t_list_parts(args):
    want = str(args.get("contains") or "").lower()
    limit = max(1, min(int(args.get("limit") or 50), 500))
    parts = [o for o in _parts() if want in o.name.lower()]
    rows = [{"name": o.name, "shown": not o.hide_get() if hasattr(o, "hide_get") else True,
             "in": o.parent.name if o.parent else ""} for o in sorted(parts, key=lambda o: o.name)[:limit]]
    return {"total": len(parts), "listed": len(rows), "parts": rows}


def t_list_joints(args):
    jn = app_module("blender.joints")
    rows = []
    for j in _joints():
        v = jn.get_value(j) if jn else 0.0
        rows.append({"name": j.name, "kind": "turns" if _turns(j) else "slides", "value": f"{_show(j, v)}{_unit(j)}",
                     "limits": _limits_text(j), "moving_parts": len(j.members), "follows": j.follows or ""})
    if not rows:
        return {"joints": [], "note": "This project has no joints yet (open the crane with Fresing > Learn… > "
                                      "the crane's View to get one with joints)."}
    return {"joints": rows}


def _joint_named(name):
    for j in _joints():
        if j.name == name:
            return j
    for j in _joints():
        if j.name.lower() == str(name).lower():
            return j
    return None


def check_set_joint_limit(args):
    """Checked BEFORE a card is put up: a card the user would accept for nothing is worse than an error."""
    j = _joint_named(args.get("joint", ""))
    if j is None:
        return f"No joint '{args.get('joint')}'. The joints are: " + ", ".join(x.name for x in _joints())
    try:
        lo, hi = float(args["lower"]), float(args["upper"])
    except (KeyError, TypeError, ValueError):
        return "Give 'lower' and 'upper' as numbers (degrees for a turning joint, mm for a sliding one)."
    if not lo < hi:
        return f"'lower' ({lo}) must be below 'upper' ({hi})."
    return ""


def card_title(args):
    j = _joint_named(args.get("joint", ""))
    u = _unit(j) if j else ""
    now = _limits_text(j) if j else "?"
    return f"Limits of joint '{args.get('joint')}': {args.get('lower')} … {args.get('upper')}{u}  (now {now})"


def t_set_joint_limit(args):
    j = _joint_named(args["joint"])
    if j is None:
        return {"error": f"The joint '{args['joint']}' is gone."}
    before = _limits_text(j)
    lo, hi = float(args["lower"]), float(args["upper"])
    if _turns(j):
        j.rot_min, j.rot_max = math.radians(lo), math.radians(hi)
    else:
        j.slide_min, j.slide_max = lo / 1000.0, hi / 1000.0
    j.use_limits = True
    try:
        bpy.ops.ed.undo_push(message=f"M0: limits of {j.name}")
    except Exception:
        pass
    return {"joint": j.name, "before": before, "after": _limits_text(j)}


TOOLS = [
    {"name": "describe_project", "kind": READ, "run": t_describe_project,
     "description": "What is open in Fresing Render: the project's file name, how many parts and joints, the "
                    "cameras, and whether the Client view's lock is on.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "list_parts", "kind": READ, "run": t_list_parts,
     "description": "The parts of the open project by name (sorted), with the sub-assembly each is in. 'contains' "
                    "filters by a piece of the name; 'limit' caps the list (default 50).",
     "input_schema": {"type": "object", "properties": {"contains": {"type": "string"},
                                                       "limit": {"type": "integer", "minimum": 1}}}},
    {"name": "list_joints", "kind": READ, "run": t_list_joints,
     "description": "The joints (the parts that can move): name, whether it turns or slides, its value now, its "
                    "limits, how many parts it moves and which joint it follows.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "card_state", "kind": READ, "run": None,
     "description": "Whether the user has answered a card yet (use the card id a changing tool gave you when it "
                    "said 'waiting for the user').",
     "input_schema": {"type": "object", "properties": {"card": {"type": "string"}}, "required": ["card"]}},
    {"name": "set_joint_limit", "kind": STEP, "run": t_set_joint_limit, "check": check_set_joint_limit,
     "description": "Sets a joint's limits (the joint cannot move past them) and switches them on. Degrees for a "
                    "turning joint, mm for a sliding one. The user sees it as a card in Fresing Render and "
                    "nothing changes until they click Accept.",
     "input_schema": {"type": "object", "properties": {"joint": {"type": "string"}, "lower": {"type": "number"},
                                                       "upper": {"type": "number"}},
                      "required": ["joint", "lower", "upper"]}},
]
BY_NAME = {t["name"]: t for t in TOOLS}
INSTRUCTIONS = ("You are connected to Fresing Render (renders and animations of machines) on the user's PC. Read the "
                "project with the reading tools. A change is shown to the user as a card in Fresing Render; nothing "
                "changes until they click Accept. A skipped card means: do not try the same step again.")


# ---- the link (0750's app_link.Link, cut down, plus detach / card_state and a log for the self-test) ---------------
class Card:
    def __init__(self, cid, conn_id, call_id, tool, args, title, client):
        self.id, self.conn_id, self.call_id = cid, conn_id, call_id
        self.tool, self.args, self.title, self.client = tool, args, title, client
        self.made = time.time()
        self.detached = False


class Link:
    def __init__(self, folder):
        self.folder = folder
        self.cards: dict[str, Card] = {}
        self.done: dict[str, dict] = {}         # card id -> what happened (for card_state)
        self.conns: dict[int, dict] = {}
        self.log: list[str] = []
        self.clients: set[str] = set()
        self.counts = {"connections": 0, "refused": 0, "calls": 0, "cards": 0, "accepted": 0, "skipped": 0}
        self.active = time.time()
        self.srv = None
        self.port = 0
        self.code = ""
        self.t0 = time.time()

    def note(self, text):
        self.log.append(f"{time.time() - self.t0:8.1f}s {text}")
        del self.log[:-200]

    def start(self):
        os.makedirs(self.folder, exist_ok=True)
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(4)
        self.srv.setblocking(False)
        self.port = self.srv.getsockname()[1]
        self._new_code()
        self.note(f"link on: 127.0.0.1:{self.port}, file {self._file()}")
        return self

    def _file(self):
        return os.path.join(self.folder, f"{os.getpid()}.json")

    def _new_code(self):
        self.code = secrets.token_hex(16)
        self._write()

    def _write(self):
        tmp = self._file() + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"pid": os.getpid(), "port": self.port, "code": self.code,
                       "project": os.path.basename(bpy.data.filepath) or "(not saved)", "active": self.active,
                       "version": app_version()}, f)
        for i in range(20):                     # Windows: a scanner may hold the old file a moment (CLAUDE.md §8)
            try:
                os.replace(tmp, self._file())
                return
            except PermissionError:
                time.sleep(0.05)
        self.note("could not replace the link file (held by another program)")

    def stop(self):
        for c in list(self.conns.values()):
            c["sock"].close()
        self.conns.clear()
        for cid in list(self.cards):
            self.cards.pop(cid)
        if self.srv:
            self.srv.close()
            self.srv = None
        try:
            os.remove(self._file())
        except OSError:
            pass
        self.note("link off")

    # ---- the cards ----
    def accept(self, cid):
        card = self.cards.pop(cid, None)
        if not card:
            return False
        waited = time.time() - card.made
        try:
            res = BY_NAME[card.tool]["run"](card.args)
            err = bool(isinstance(res, dict) and res.get("error"))
        except Exception as e:
            res, err = {"error": f"{type(e).__name__}: {e}"}, True
        if isinstance(res, dict) and not err:
            res = dict(res, card="The user accepted this step; it is done.")
        self.counts["accepted"] += 1
        self.note(f"card accepted after {waited:.1f} s: {card.title}")
        self.done[cid] = {"state": "accepted", "result": res, "error": err}
        if not card.detached:
            self._reply(card.conn_id, {"id": card.call_id, "result": res, "error": err})
        return True

    def skip(self, cid, why="The user skipped this step. Nothing changed."):
        card = self.cards.pop(cid, None)
        if not card:
            return False
        self.counts["skipped"] += 1
        self.note(f"card skipped after {time.time() - card.made:.1f} s: {card.title}")
        self.done[cid] = {"state": "skipped", "result": {"skipped": why}, "error": True}
        if not card.detached:
            self._reply(card.conn_id, {"id": card.call_id, "result": {"skipped": why}, "error": True})
        return True

    # ---- one poll (a timer, 20 times a second while the link is on) ----
    def poll(self, timeout=0.0):
        if self.srv is None:
            return
        socks = [self.srv] + [c["sock"] for c in self.conns.values()]
        r, _, _ = select.select(socks, [], [], timeout)
        for s in r:
            if s is self.srv:
                try:
                    sock, addr = self.srv.accept()
                except OSError:
                    continue
                if addr[0] != "127.0.0.1":
                    sock.close()
                    continue
                sock.setblocking(False)
                self.conns[id(sock)] = {"sock": sock, "buf": b"", "ok": False, "since": time.time()}
            else:
                self._read(self.conns.get(id(s)))
        now = time.time()
        for k, c in list(self.conns.items()):
            if not c["ok"] and now - c["since"] > HELLO_WITHIN_S:
                self.counts["refused"] += 1
                self.note("a connection sent no code in 5 s: closed")
                self._drop(k)

    def _drop(self, k):
        c = self.conns.pop(k, None)
        if c:
            c["sock"].close()
            for cid in [cid for cid, card in self.cards.items() if card.conn_id == k and not card.detached]:
                self.cards.pop(cid)
                self.note(f"the AI app went away: card {cid} taken down, nothing changed")

    def _read(self, c):
        if c is None:
            return
        k = id(c["sock"])
        try:
            data = c["sock"].recv(65536)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            self._drop(k)
            return
        c["buf"] += data
        if not c["ok"] and c["buf"][:4] in HTTP_START:
            self.counts["refused"] += 1
            self.note("a web request was refused")
            self._drop(k)
            return
        if len(c["buf"]) > MAX_LINE:
            self._drop(k)
            return
        while b"\n" in c["buf"]:
            line, c["buf"] = c["buf"].split(b"\n", 1)
            try:
                msg = json.loads(line.decode("utf-8"))
            except ValueError:
                self._drop(k)
                return
            if not c["ok"]:
                if isinstance(msg, dict) and secrets.compare_digest(str(msg.get("hello", "")), self.code):
                    c["ok"] = True
                    c["client"] = str(msg.get("client", "unknown"))[:80]
                    self.clients.add(c["client"])
                    self.counts["connections"] += 1
                    self.note(f"connected: {c['client']}")
                    self._new_code()
                    self._reply(k, {"ok": True, "project": os.path.basename(bpy.data.filepath),
                                    "locked": client_view_locked()})
                    continue
                self.counts["refused"] += 1
                self.note("a wrong code was refused")
                self._drop(k)
                return
            self._handle(k, msg)

    def _reply(self, k, obj):
        c = self.conns.get(k)
        if not c:
            return
        c["sock"].setblocking(True)
        try:
            c["sock"].sendall((json.dumps(obj, default=str) + "\n").encode("utf-8"))
        except OSError:
            self._drop(k)
            return
        c["sock"].setblocking(False)

    def tool_list(self):
        lock = client_view_locked()
        return [{"name": t["name"], "description": t["description"], "input_schema": t["input_schema"],
                 "read_only": t["kind"] == READ} for t in TOOLS if not (lock and t["kind"] != READ)]

    def _handle(self, k, msg):
        mid = msg.get("id")
        if "cancel" in msg:
            for cid in [cid for cid, card in self.cards.items()
                        if card.conn_id == k and card.call_id == msg["cancel"]]:
                self.cards.pop(cid)
                self.note(f"the AI app cancelled: card {cid} taken down")
            return
        if "detach" in msg:
            for card in self.cards.values():
                if card.conn_id == k and card.call_id == msg["detach"]:
                    card.detached = True
                    self.note(f"the bridge stopped waiting for card {card.id} (it stays up)")
            return
        if msg.get("tools"):
            self._reply(k, {"id": mid, "instructions": INSTRUCTIONS, "tools": self.tool_list(),
                            "locked": client_view_locked()})
            return
        name, args = str(msg.get("call", "")), msg.get("args") or {}
        t = BY_NAME.get(name)
        self.counts["calls"] += 1
        t0 = time.time()
        if t is None:
            self._reply(k, {"id": mid, "result": {"error": f"No tool '{name}'."}, "error": True})
            return
        if name == "card_state":
            cid = str(args.get("card", ""))
            if cid in self.cards:
                res = {"card": cid, "state": "waiting for the user", "title": self.cards[cid].title}
            elif cid in self.done:
                res = dict(self.done[cid], card=cid)
            else:
                res = {"error": f"No card '{cid}'."}
            self._reply(k, {"id": mid, "result": res, "error": bool(res.get("error"))})
            return
        if t["kind"] == READ:
            try:
                res = t["run"](args)
            except Exception as e:
                res = {"error": f"{type(e).__name__}: {e}"}
            self.note(f"{name} answered in {1000 * (time.time() - t0):.0f} ms")
            self._reply(k, {"id": mid, "result": res, "error": bool(isinstance(res, dict) and res.get("error"))})
            return
        if client_view_locked():
            self._reply(k, {"id": mid, "result": {"error": "The Client view's lock is on: I can only look, not "
                                                            "change the project."}, "error": True})
            return
        problem = t["check"](args)
        if problem:
            self.note(f"{name} refused before a card: {problem}")
            self._reply(k, {"id": mid, "result": {"error": problem}, "error": True})
            return
        cid = secrets.token_hex(4)
        title = card_title(args)
        self.cards[cid] = Card(cid, k, mid, name, args, title, self.conns.get(k, {}).get("client", "unknown"))
        self.counts["cards"] += 1
        self.note(f"card {cid} up: {title}")
        self._reply(k, {"id": mid, "card": cid, "title": title})
        show_card_soon()


LINK: dict = {"link": None, "shown": set()}


def link():
    return LINK["link"]


def _tick():
    lk = link()
    if lk is None:
        return None
    try:
        lk.poll(0.0)
    except Exception as e:                      # never let the timer die silently: say it in the report
        lk.note(f"poll failed: {type(e).__name__}: {e}")
    return 0.05


def switch(on: bool):
    if on and link() is None:
        LINK["link"] = Link(link_dir()).start()
        if not bpy.app.timers.is_registered(_tick):
            bpy.app.timers.register(_tick, first_interval=0.05, persistent=True)
    elif not on and link() is not None:
        LINK["link"].stop()
        LINK["report_after_off"] = LINK["link"]
        LINK["link"] = None


# ---- the card window ---------------------------------------------------------------------------------------------
def _first_card():
    lk = link()
    if lk is None or not lk.cards:
        return None
    return min(lk.cards.values(), key=lambda c: c.made)


def show_card_soon():
    if bpy.app.background:
        return
    bpy.app.timers.register(_show_card, first_interval=0.1)


def _show_card():
    card = _first_card()
    if card is None or card.id in LINK["shown"]:
        return None
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next((r for r in area.regions if r.type == "WINDOW"), None)
                try:
                    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
                        bpy.ops.m0.card("INVOKE_DEFAULT")
                    LINK["shown"].add(card.id)
                except Exception as e:
                    link().note(f"the card window did not open: {e}")
                return None
    return 1.0                                  # no 3D view yet (a project opening): try again


class M0_OT_card(bpy.types.Operator):
    """The AI app asks for a change: Accept makes it, Skip changes nothing"""
    bl_idname = "m0.card"
    bl_label = "M0 test link – the AI app asks"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        card = _first_card()
        if card is None:
            return {"CANCELLED"}
        self.card_id = card.id
        return context.window_manager.invoke_props_dialog(self, width=520, title="M0 test link – the AI app asks",
                                                          confirm_text="Accept")

    def draw(self, context):
        card = _first_card()
        col = self.layout.column()
        if card is None:
            col.label(text="This card was taken down.")
            return
        col.label(text=f"{card.client} asks:")
        col.label(text=card.title)
        col.label(text="Nothing changes until you click Accept.", icon="INFO")
        col.operator("m0.card_skip", text="Skip (change nothing)", icon="X").card = card.id

    def execute(self, context):
        lk = link()
        if lk and getattr(self, "card_id", None) in lk.cards:
            lk.accept(self.card_id)
        return {"FINISHED"}

    def cancel(self, context):
        LINK["shown"].discard(getattr(self, "card_id", ""))   # closed without an answer: it stays in the menu


class M0_OT_card_skip(bpy.types.Operator):
    """Changes nothing and tells the AI app you skipped it"""
    bl_idname = "m0.card_skip"
    bl_label = "Skip"
    bl_options = {"INTERNAL"}
    card: bpy.props.StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        lk = link()
        if lk:
            lk.skip(self.card or (_first_card().id if _first_card() else ""))
        return {"FINISHED"}


class M0_OT_card_accept(bpy.types.Operator):
    """Makes the change the AI app asked for"""
    bl_idname = "m0.card_accept"
    bl_label = "Accept"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        card = _first_card()
        if card:
            link().accept(card.id)
        return {"FINISHED"}


class M0_OT_switch(bpy.types.Operator):
    """Switches the M0 test link on or off (while it is on, an AI app on this PC can read this project and ask for
    changes, which you Accept or Skip)"""
    bl_idname = "m0.switch"
    bl_label = "M0 test link"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        try:
            switch(link() is None)
        except OSError as e:
            self.report({"ERROR"}, f"The M0 link could not start: {e}")
            return {"CANCELLED"}
        self.report({"INFO"}, "M0 test link " + ("on" if link() else "off"))
        return {"FINISHED"}


def report_text():
    lk = link() or LINK.get("report_after_off")
    lines = [f"M0 REPORT ({KIT}) {time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"app {app_version()} · Blender {bpy.app.version_string} · {platform.platform()} · Python "
             f"{platform.python_version()}",
             f"link folder: {link_dir()}  (exists: {os.path.isdir(link_dir())})",
             f"link: {'on' if link() else 'off'}" + (f" · port {lk.port}" if lk else ""),
             f"project: {os.path.basename(bpy.data.filepath) or '(not saved)'} · joints {len(_joints())} · "
             f"Client view lock {client_view_locked()}"]
    if lk:
        lines.append("counts: " + ", ".join(f"{k} {v}" for k, v in lk.counts.items()))
        lines.append("AI apps seen: " + (", ".join(sorted(lk.clients)) or "none"))
        lines.append("-- app log --")
        lines += lk.log[-60:]
    blog = os.path.join(link_dir(), "bridge-log.txt")
    if os.path.isfile(blog):
        with open(blog, encoding="utf-8", errors="replace") as f:
            tail = f.read().splitlines()[-60:]
        lines.append("-- bridge log (last 60 lines) --")
        lines += tail
    else:
        lines.append("-- no bridge log: the AI app never started the bridge --")
    lines.append("END M0 REPORT")
    return "\n".join(lines)


class M0_OT_report(bpy.types.Operator):
    """Copies the M0 test's report (what happened, with times) so you can paste it into the chat"""
    bl_idname = "m0.report"
    bl_label = "M0: copy the report"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        text = report_text()
        context.window_manager.clipboard = text
        try:
            with open(os.path.join(link_dir(), "m0-report.txt"), "w", encoding="utf-8") as f:
                f.write(text)
        except OSError:
            pass
        self.report({"INFO"}, "M0 report copied – paste it into the chat (Ctrl+V)")
        return {"FINISHED"}


def draw_menu(self, context):
    lay = self.layout
    lay.separator()
    lay.operator_context = "EXEC_DEFAULT"
    on = link() is not None
    lay.operator("m0.switch", text="M0 test link: ON – switch off" if on else "M0 test link: off – switch on",
                 icon="LINKED" if on else "UNLINKED")
    card = _first_card()
    if card is not None:
        lay.operator_context = "INVOKE_DEFAULT"
        lay.operator("m0.card", text="M0 card waiting: " + card.title[:60], icon="QUESTION")
        lay.operator_context = "EXEC_DEFAULT"
        lay.operator("m0.card_accept", text="    Accept", icon="CHECKMARK")
        lay.operator("m0.card_skip", text="    Skip", icon="X")
    lay.operator("m0.report", text="M0: copy the report", icon="COPYDOWN")


class TOPBAR_MT_m0(bpy.types.Menu):
    bl_label = "M0"
    bl_idname = "TOPBAR_MT_m0"

    def draw(self, context):
        draw_menu(self, context)


def _draw_own_menu(self, context):
    self.layout.menu("TOPBAR_MT_m0")


CLASSES = (M0_OT_card, M0_OT_card_skip, M0_OT_card_accept, M0_OT_switch, M0_OT_report, TOPBAR_MT_m0)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    fr = getattr(bpy.types, "TOPBAR_MT_fresing", None)
    if fr is not None:
        fr.append(draw_menu)
    bpy.types.TOPBAR_MT_editor_menus.append(_draw_own_menu)   # also its own "M0" menu, in case the other is hidden


def unregister():
    switch(False)
    fr = getattr(bpy.types, "TOPBAR_MT_fresing", None)
    if fr is not None:
        fr.remove(draw_menu)
    bpy.types.TOPBAR_MT_editor_menus.remove(_draw_own_menu)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    import types
    _me = types.ModuleType("m0_link")      # started with --python: reachable as a module for a test driver
    _me.__dict__.update(globals())
    sys.modules.setdefault("m0_link", _me)
    register()
    import atexit
    atexit.register(lambda: link() and link().stop())
    if os.environ.get("FRESING_M0_ON") == "1":
        switch(True)
