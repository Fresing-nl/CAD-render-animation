"""Task 0722: the undo rule as a test.

A button that changes the project has its own undo step. Blender's undo takes the project in memory to be exactly its
last undo step: a button without one that adds or removes datablocks, bakes or clears keys leaves the next Ctrl+Z a
project that no longer matches its step – the crashes C2, C4, C5 and C6 of the crash hunt 0670 were all such a button.

This test reads the code (no Blender for the rule itself): every ``fresing.*`` operator class, whether it has ``UNDO``
(its own ``bl_options`` or a base class's, as Blender registers it), and whether anything it calls inside the package
– functions, methods, ``bpy.ops.fresing.*`` called from it (a nested call pushes no step of its own), timers it starts –
can reach a change of the project's data. Each such operator without ``UNDO`` must push its own step (``undo_push`` /
``ops_panels.undo_step``), keep Ctrl+Z away while it runs (``longjob.swallow_undo``), or have a line in ``EXCEPTIONS``
below with the reason in words. A line in ``EXCEPTIONS`` whose operator is gone, has ``UNDO`` now or no longer reaches a
change fails too, so the table stays true.

    ~/venv/bin/python tests/test_undo_rule.py            # the operators that break the rule, with the path that changes data
    ~/venv/bin/python tests/test_undo_rule.py --all      # every fresing operator: undo, push, reaches a change
"""
from __future__ import annotations

import ast
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "fresing_render")

# ── What counts as a change of the project's data ──────────────────────────────────────────────────────────────────
# Text patterns on one call's source (the call's function part, so an argument's text never matches).
SINK_CALLS = [
    (re.compile(r"^bpy\.data\.\w+\.(new|remove|load|batch_remove)$"), "adds / removes a datablock"),
    (re.compile(r"\.libraries\.(load|remove)$"), "loads a library"),
    (re.compile(r"\.(objects|children)\.(link|unlink)$"), "links / unlinks objects"),
    (re.compile(r"\.(modifiers|constraints|materials|vertex_groups|attributes|shape_keys|key_blocks)\.(new|remove|append|pop|clear)$"),
     "changes an object's modifiers / constraints / materials"),
    (re.compile(r"\.(keyframe_insert|keyframe_delete|driver_add|driver_remove|animation_data_create|animation_data_clear|"
                r"shape_key_add|shape_key_remove|to_mesh_clear|user_remap)$"), "keys / drivers / shape keys"),
    (re.compile(r"\.(fcurves|keyframe_points|strips|tracks|sequences|strips_all|markers)\.(new|remove|insert|add|clear)$"),
     "keys / strips / markers"),
    (re.compile(r"^bpy\.ops\.(object|mesh|curve|collection|anim|nla|sequencer|node|outliner|import_scene|import_mesh|"
                r"import_curve|material|texture|world|scene|image|ptcache|rigidbody|constraint)\.\w+$"),
     "a Blender operator that changes data"),
    (re.compile(r"^bpy\.ops\.wm\.(append|link|lib_relocate|lib_reload|usd_import|obj_import|stl_import|ply_import|"
                r"alembic_import|collada_import)$"), "appends / links from a file"),
]
# Blender operators that only look, select or switch a mode: no datablock comes or goes.
NOT_DATA_OPS = re.compile(r"^bpy\.ops\.\w+\.(\w*view\w*|\w*select\w*|mode_set|show_\w+|hide_view\w*|zoom\w*)$")

# ``bpy.ops.ed.undo_push`` and its helper: an operator that pushes its own step; ``swallow_undo``: a long job that keeps
# Ctrl+Z from Blender while it runs (and has UNDO or a push for what it leaves).
PUSH = re.compile(r"undo_push|undo_step\(|_made_live\(")

# A call with one of these set to False only looks a thing up (``canvas_tree(make=False)``): not followed.
READ_ONLY_ARGS = {"make", "create", "ensure"}

# Calls never followed: generic helpers that only read, draw or write files, which would otherwise pull half the
# package in (a whitelist of names read as "module.function").
NOT_FOLLOWED = {
    "blender.ui.where", "core.places.where", "blender.prefs.get",
}
# A step kind's hook called through the registry: the reader cannot see which file it is in, so it follows the function of
# that name in every file of blender/steps/ (task 0835f: a program step's walk reads its file into the project's texts).
STEP_HOOKS = {"blender.film_walk.kind.walk": "walk"}
HOOK = "step hook: "

# ── Exceptions: operators without UNDO that reach a change, and why that is right ─────────────────────────────────────
# Each reason in words a reader understands. A line whose operator is gone, has UNDO now or no longer reaches a change
# fails ``test_every_exception_is_still_needed``.
EXCEPTIONS: dict[str, str] = {
    "extra_pick": "It only remembers which piece of a place was clicked, in this session; the ground is read for the look under the "
                  "mouse and stands already (task 1015a)",
    "add_drag": "Letting go presses the row's own button at that moment (fresing.key_add, called with its undo step): one "
                "step, as a click; the drag itself writes nothing (task 0856d)",
    "close_ask": "Its answers save, close or open a project; for Test drive… a new project is made: Blender's undo starts anew there, "
                 "and the test drive pushes its own first step (task 0916a)",
    "close_go": "The question's buttons: see close_ask (task 0916a)",
    "world_file": "Reads the standing place and adds waiting Review cards. Falls.choices looks up its collection with make=False. "
                  "Only accepting a card changes the place, with its own step (1021b)",
    "world_example": "Same as world_file, with an example made in memory (1021b)",
    "world_paste": "Reads the same list as world_file from clipboard bytes. Only Review cards are added (1021d)",
    "world_batch": "As proposal_accept_all, each accepted card pushes its own step in world_ai.accept (1021d)",
    "world_compare": "Reads the standing place, as extra_pick does. Its proposed meshes and pictures are arrays in memory. "
                     "Opening and closing the comparison leave the project and undo stack alone (1021b)",
    "place_make": "starts the job of make_place.py; ops_real_place._made pushes the one step when the place stands, and a "
                  "stopped job leaves nothing (task 0863c)",
    "place_far": "starts the job of place_far.py, which pushes the one step when the far land stands; a stopped job leaves nothing "
                 "(task 0863d)",
    "copy": "It writes a file outside the project. With a value being tried, the old value stands in the project while "
            "the file is written and the try stands again before it ends: nothing is changed (task 0835h)",
    "close_up_view": "It shows what a picture's preparation makes: gone before every save and undo (close_up._HANDLERS), nothing "
                     "of the project itself is changed (task 0918)",
    "copy_key": "It presses Copy: see there (task 0835h)",
    "queue_again": "Retry with waiting jobs calls queue_start for its film checks. Only the queue row changes here (1000h)",
    "queue_start": "It looks at the waiting films first and hands over to fresing.film_check, which has its own step; "
                   "the button is pressed again after it, at the top (task 0852h)",
    "queue_start_later": "It hands the waiting films over to fresing.film_check, as queue_start (task 0852h)",
    "queue_start_now": "It hands the waiting films over to fresing.film_check, as queue_start (task 0852h)",
    "review_notes": "It settles which folder beside the project holds the review notes; of the project only the folder's "
                    "id is stamped, and an undo keeps that on purpose (review_things._after_undo, task 0835h)",
    "proposal_accept_all": "accepts the cards one by one: each card pushes its own step (review_proposals.accept), so "
                           "Ctrl+Z takes them back one by one (task 0780)",
    "moving_water_work": "It stops the working-out of the moving water or lets it go on: the water is worked out from the "
                         "choices, never saved and put back by itself after an undo; no choice is changed (task 0862b)",
    "presence":
        "Task 0822: saves a finished picture whose timer did not come; the scene that puts the logo on it is made and "
        "removed before it ends, nothing of the model changes",
    "save_picture":
        "It writes a rendered picture to a file; the scene that puts the logo on it is removed before it ends",
    "ws_environment_save":
        "It writes a file into the asset library; the copies it makes in the project are removed before it ends",
    "blender_all":
        "A view switch: the Client view's world look is put back, no project work; task 0647 chose no undo step here",
    "blender_switch":
        "A view switch: the Client view's world look is put back, no project work; task 0647 chose no undo step here",
    "blendkit_open":
        "A view switch: the Client view's world look is put back, no project work; task 0647 chose no undo step here "
        "(it switches to all of Blender first)",
    "client_unlock":
        "Open – task 0733 owns lock.py's unlock: leaving the Client view puts the user's own world look back",
    "ctx_joint":
        "Open – task 0553c owns context_menu.py: its Add joint calls joint_add nested, so no step of its own",
    "find_joints_look":
        "Only reads the model and draws arrows: a model that stands moved is put in its CAD pose for the reading and "
        "back; a built animation is never taken off, the places are worked out instead (task 0754)",
    "form_key":
        "press_ok runs the window's own operator at the top with undo on: that operator pushes its own step",
    "form_ok":
        "press_ok runs the window's own operator at the top with undo on: that operator pushes its own step",
    "from_project_read":
        "Reads another project's list: a text and its library are made for a moment and removed again in the same call: the project is left as its last undo step says",
    "gear_window":
        "The canvas node group is derived: it is made again from the set's text after any undo (task 0545)",
    "hub_mode":
        "Opens a new project (read_homefile, from a timer): Blender starts a new undo history for it",
    "key_render":
        "Open – task 0733 owns lock.py: F12 in the Client view queues a render, whose view camera is made nested",
    "lay_fix":
        "Changes only the Lay line window's own list (never saved, not in undo); the check it asks only reads a cable's "
        "shapes (paths._shapes without create) (task 0532e)",
    "learn_lesson":
        "Opens a new project (read_homefile, from a timer): Blender starts a new undo history for it",
    "learn_start":
        "Opens a new project (read_homefile, from a timer): Blender starts a new undo history for it",
    "lesson_restart":
        "Opens the lesson's project anew (read_homefile): Blender starts a new undo history for it",
    "pattern_leave_out":
        "A click picker of the Pattern window (task 0798): only the window's own values change, nothing of the project",
    "pattern_line":
        "A click picker of the Pattern window (task 0798): only the window's own values change, nothing of the project",
    "pattern_line_from":
        "Only the Pattern window's own values change (task 0798); reading the roads may refresh the derived terrain tiles",
    "library_add_own":
        "Reads the picked file's kinds: its link is made for a moment and removed again in the same call: the project is left as its last undo step says",
    "library_add_own_kind":
        "Reads the picked file's kinds: its link is made for a moment and removed again in the same call: the project is left as its last undo step says",
    "library_add_texture":
        "Writes the texture's material file: the material and its pictures are made for a moment and removed again in the same call: the project is left as its last undo step says",
    "library_add_texture_size":
        "Writes the texture's material file: the material and its pictures are made for a moment and removed again in the same call: the project is left as its last undo step says",
    "lifting_plan_dxf":
        "Writes the DXF drawings: a thing round the lift with modifiers is read from Blender's own temporary shape, which never is in the project and is freed in the same call: the project is left as its last undo step says",
    "lifting_plan_sheet":
        "Writes the PDF sheet: its pictures are made for a moment and removed again in the same call: the project is left as its last undo step says",
    "print_model":
        "Writes files for a 3D printer: the logo's picture is read for a moment and removed again in the same call: the project is left as its last undo step says",
    "render":
        "Renders the picture: the scene made for the finished picture is made for a moment and removed again in the same call: the project is left as its last undo step says",
    "render_view":
        "Renders this view: the temporary camera is made for a moment and removed again in the same call: the project is left as its last undo step says",
    "review_move":
        "A test move: a program step's file is read into the project's texts only when it is not there yet, as the panels do; the pose is put back in the same call",
    "review_press":
        "A press on the review's card: Test move (see review_move); its other buttons run as buttons of their own, with their own step",
    "save_copy":
        "Saves a copy for another PC: travel_check.apply and restore unlink and link back the same objects in the same call: nothing is left changed",
    "travel_ask":
        "Asks, then saves a copy for another PC: travel_check.apply and restore unlink and link back the same objects in the same call: nothing is left changed",
    "web3d_export":
        "Exports the web 3D model: travel_check.apply and restore unlink and link back the same objects in the same call: nothing is left changed",
}
EXCEPTIONS["interchange_fits"] = "It only looks what fits and opens the list; its rows (interchange_put) have the undo step. The path " \
    "found is the ground read again after an undo or an opened file, which every page of the maker does (task 0629f)"
EXCEPTIONS.update(dict.fromkeys(
    ("place_files", "place_get", "place_metres", "map_region"),
    "Task 0863f: starts the fetch; when it is done ops_real_place._fetched lays the photo that was missing on the place that stands and pushes "
    "the one step right after it"))
EXCEPTIONS.update(dict.fromkeys(
    ("veh_back", "veh_lock", "veh_lock_group", "veh_logo_file", "veh_over", "veh_own_bring", "veh_own_copy", "veh_own_delete", "veh_own_rename",
     "veh_alike", "veh_cars", "veh_couple", "veh_hang", "veh_hold", "veh_one_paint", "veh_row", "veh_turn", "veh_uncouple", "veh_take_off", "veh_paint", "veh_pick", "veh_put", "veh_quality", "veh_random", "veh_save", "veh_set", "veh_show", "veh_wish", "veh_word"),
    "Task 0883m: the vehicle page changes no project; for its pictures the letters and the brand kit's logo are read for a moment and removed again in the same "
    "call: the project is left as its last undo step says"))


# ── The reader ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _modname(path: str) -> str:
    rel = os.path.relpath(path, PKG)[:-3].replace(os.sep, ".")
    return rel[:-9] if rel.endswith(".__init__") else ("" if rel == "__init__" else rel)


def _dotted(node) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    if isinstance(node, ast.Call):
        inner = _dotted(node.func)
        if inner:
            parts.append(inner + "()")
            return ".".join(reversed(parts))
    return ""


def _statements(tree):
    """Every statement of a tree, without going into expressions (ten times quicker than ``ast.walk``)."""
    todo = [tree]
    while todo:
        node = todo.pop()
        yield node
        for field in ("body", "orelse", "finalbody", "handlers", "cases"):
            sub = getattr(node, field, None)
            if isinstance(sub, list):
                todo.extend(sub)


def _ops_getattr(m, node) -> bool:
    """``getattr(bpy.ops…, name)`` (any depth of getattr)."""
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr" and \
        bool(node.args) and "bpy.ops" in _src(m, node.args[0])


def _src(m, node) -> str:
    return "\n".join(m.lines[node.lineno - 1: node.end_lineno])


class Module:
    """One file of the package; read at once, parsed the first time something asks for its code."""

    def __init__(self, name: str, path: str):
        self.name, self.path = name, path
        self.text = open(path, encoding="utf-8").read()
        self.bpy = "bpy" in self.text          # a module without bpy (core/) cannot change Blender's data
        self._parsed = False

    def __getattr__(self, attr):
        if attr in ("tree", "lines", "owner", "funcs", "classes", "imports", "assigns") and not self._parsed:
            self._parse()
            return getattr(self, attr)
        raise AttributeError(attr)

    def _parse(self):
        self._parsed = True
        self.tree = ast.parse(self.text)
        self.lines = self.text.splitlines()
        self.owner: dict[int, ast.ClassDef] = {}
        self.funcs: dict[str, ast.AST] = {}
        self.classes: dict[str, ast.ClassDef] = {}
        self.imports: dict[str, str] = {}      # local name -> "module" or "module:attr"
        self.assigns: dict[str, ast.AST] = {}  # module-level NAME = value
        for st in self.tree.body:
            self._top(st)
        for node in _statements(self.tree):    # imports inside functions count too
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self._import(node)

    def _top(self, st):
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self.funcs[st.name] = st
        elif isinstance(st, ast.ClassDef):
            self.classes[st.name] = st
            for f in st.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.owner[id(f)] = st
        elif isinstance(st, ast.Assign):
            for t in st.targets:
                if isinstance(t, ast.Name):
                    self.assigns[t.id] = st.value
        elif isinstance(st, (ast.If, ast.Try)):
            for sub in getattr(st, "body", []) + getattr(st, "orelse", []) + getattr(st, "finalbody", []):
                self._top(sub)
            for h in getattr(st, "handlers", []):
                for sub in h.body:
                    self._top(sub)

    def _resolve(self, level: int, module: str | None) -> str:
        if level == 0:
            mod = module or ""
            return mod[len("fresing_render."):] if mod.startswith("fresing_render.") else ("" if mod == "fresing_render" else "?" + mod)
        base = self.name.split(".") if self.name else []
        is_pkg = self.path.endswith("__init__.py")
        if not is_pkg:
            base = base[:-1]
        base = base[: len(base) - (level - 1)] if level > 1 else base
        return ".".join([p for p in base + ([module] if module else []) if p])

    def _import(self, node):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.startswith("fresing_render"):
                    self.imports[a.asname or a.name.split(".")[0]] = a.name[len("fresing_render."):] if a.asname else ""
            return
        base = self._resolve(node.level, node.module)
        if base.startswith("?"):
            return
        for a in node.names:
            self.imports[a.asname or a.name] = (base + ":" + a.name) if base or a.name else base


class Code:
    """The whole package, read once."""

    def __init__(self, root: str = PKG):
        self.mods: dict[str, Module] = {}
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if not d.startswith((".", "__pycache__")) and d not in ("data", "web", "licenses")]
            for fn in fns:
                if fn.endswith(".py"):
                    path = os.path.join(dp, fn)
                    m = Module(_modname(path), path)
                    self.mods[m.name] = m
        self.ops: dict[str, tuple[Module, ast.ClassDef]] = {}
        for m in self.mods.values():
            if "bl_idname" not in m.text or "fresing." not in m.text:
                continue
            for node in _statements(m.tree):
                if isinstance(node, ast.ClassDef):
                    idn = (self._class_attr(m, node, "bl_idname") or (None, None))[1]
                    if isinstance(idn, ast.Constant) and isinstance(idn.value, str) and idn.value.startswith("fresing."):
                        self.ops[idn.value[len("fresing."):]] = (m, node)
        self._memo: dict = {}

    # names → definitions
    def lookup(self, m: Module, name: str):
        """(module, node) of a name as seen in module ``m``: a function, class or module; None when outside."""
        if name in m.funcs:
            return m, m.funcs[name]
        if name in m.classes:
            return m, m.classes[name]
        imp = m.imports.get(name)
        if imp is None:
            if name in m.assigns and isinstance(m.assigns[name], (ast.Name, ast.Attribute)):
                d = _dotted(m.assigns[name])
                if d and d != name:
                    return self.lookup_dotted(m, d)
            return None
        if ":" in imp:
            mod, attr = imp.split(":", 1)
            sub = f"{mod}.{attr}" if mod else attr
            if sub in self.mods:
                return self.mods[sub], None
            tm = self.mods.get(mod)
            if tm is None or tm is m and attr == name and name not in m.funcs:
                return None
            return self.lookup(tm, attr) if tm is not m else None
        return (self.mods[imp], None) if imp in self.mods else None

    def lookup_dotted(self, m: Module, dotted: str):
        parts = dotted.split(".")
        got = self.lookup(m, parts[0])
        for p in parts[1:]:
            if got is None:
                return None
            gm, node = got
            if node is None:                     # a module
                sub = f"{gm.name}.{p}" if gm.name else p
                got = (self.mods[sub], None) if sub in self.mods else self.lookup(gm, p)
            elif isinstance(node, ast.ClassDef):
                meth = self.method(gm, node, p)
                got = meth
            else:
                return None
        return got

    def _class_attr(self, m, cls, attr, seen=()):
        for st in cls.body:
            if isinstance(st, ast.Assign) and any(isinstance(t, ast.Name) and t.id == attr for t in st.targets):
                return m, st.value
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name) and st.target.id == attr and st.value:
                return m, st.value
        for b in cls.bases:
            d = _dotted(b)
            if not d or d in seen or d.startswith("bpy."):
                continue
            got = self.lookup_dotted(m, d)
            if got and isinstance(got[1], ast.ClassDef):
                v = self._class_attr(got[0], got[1], attr, seen + (d,))
                if v is not None:
                    return v
        return None

    def method(self, m, cls, name, seen=()):
        for st in cls.body:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)) and st.name == name:
                return m, st
        for b in cls.bases:
            d = _dotted(b)
            if not d or d in seen or d.startswith("bpy."):
                continue
            got = self.lookup_dotted(m, d)
            if got and isinstance(got[1], ast.ClassDef):
                r = self.method(got[0], got[1], name, seen + (d,))
                if r:
                    return r
        return None

    def options(self, opid: str) -> str:
        m, cls = self.ops[opid]
        got = self._class_attr(m, cls, "bl_options")
        if got is None:
            return ""
        m, v = got
        txt = _src(m, v)
        if isinstance(v, ast.Name):                 # a constant of the module
            src = m.assigns.get(v.id)
            txt = _src(m, src) if src is not None else txt
        return txt

    def is_modal(self, opid: str) -> bool:
        m, cls = self.ops[opid]
        return self.method(m, cls, "modal") is not None

    def has_undo(self, opid: str) -> bool:
        return "UNDO" in self.options(opid).replace("UNDO_GROUPED", "UNDO")

    def pushes(self, opid: str) -> bool:
        """The class pushes its own undo step or swallows undo: in its body, or in a function of the package its
        methods call directly (``ops_panels.undo_step``, a module's ``_push``)."""
        m, cls = self.ops[opid]
        if PUSH.search(_src(m, cls)):
            return True
        for node in ast.walk(cls):
            if isinstance(node, ast.Call):
                d = _dotted(node.func)
                got = self.method(m, cls, d.split(".")[1]) if d.startswith("self.") and d.count(".") == 1 else \
                    (self.lookup_dotted(m, d) if d else None)
                if got and isinstance(got[1], (ast.FunctionDef, ast.AsyncFunctionDef)) and PUSH.search(_src(*got)):
                    if not (got[1].name in ("execute", "invoke", "modal")):
                        return True
        return False

    # what a function reaches
    def _body(self, m, fn):
        """The nodes of ``fn`` that run when it runs: not the bodies of functions and lambdas made inside it (those are
        handed on – timers, jobs – unless called right there), nor the branch of ``if bpy.app.background`` (no undo
        history in a background Blender). Returns (nodes, nested defs called right there, nested defs handed on)."""
        nodes, inner = [], []
        todo = list(ast.iter_child_nodes(fn)) if not isinstance(fn, ast.Lambda) else [fn.body]
        while todo:
            node = todo.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                inner.append(node)
                continue
            if isinstance(node, ast.If):
                test = _src(m, node.test)
                if "bpy.app.background" in test and "not bpy.app.background" not in test and \
                        "background" not in test.replace("bpy.app.background", ""):
                    todo.extend(node.orelse)
                    todo.append(node.test)
                    continue
            nodes.append(node)
            todo.extend(ast.iter_child_nodes(node))
        called = {n.func.id for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        direct = [d for d in inner if not isinstance(d, ast.Lambda) and d.name in called]
        later = [d for d in inner if d not in direct]
        return nodes, direct, later

    def _sinks_and_calls(self, m: Module, fn, cls, top=False):
        """(sinks, calls): calls are (kind, what, top) – kind "op" / "call" / "def"; ``top`` = run later from a timer or
        a job, outside this operator (an operator called there is a button press of its own)."""
        sinks, calls = [], []
        nodes, direct, later = self._body(m, fn)
        dyn_names = set()                               # fn = getattr(bpy.ops…, name) … fn(…)
        for node in nodes:
            if isinstance(node, ast.Assign) and _ops_getattr(m, node.value):
                dyn_names.update(t.id for t in node.targets if isinstance(t, ast.Name))
        for node in nodes:
            if not isinstance(node, ast.Call):
                continue
            if m.bpy and not top and (_ops_getattr(m, node.func) or
                          (isinstance(node.func, ast.Name) and node.func.id in dyn_names)):
                sinks.append("getattr(bpy.ops…)() – runs an operator chosen at run time (nested: no step of its own)")
            if any(k.arg in READ_ONLY_ARGS and isinstance(k.value, ast.Constant) and k.value.value is False
                   for k in node.keywords):
                continue                                # canvas_tree(make=False): a look-up, nothing is made
            d = _dotted(node.func)
            if not d:
                continue
            for pat, why in SINK_CALLS:
                if m.bpy and pat.search(d) and not NOT_DATA_OPS.search(d):
                    sinks.append(f"{d}() – {why}")
                    break
            if d.startswith("bpy.ops.fresing."):
                calls.append(("op", d[len("bpy.ops.fresing."):], False))
            elif d not in {x.name for x in direct}:
                calls.append(("call", d, False))
            for a in list(node.args) + [k.value for k in node.keywords]:   # callbacks handed on (timers, jobs)
                ad = _dotted(a) if isinstance(a, (ast.Name, ast.Attribute)) else ""
                if ad and ad not in {x.name for x in direct + later if not isinstance(x, ast.Lambda)}:
                    calls.append(("call", ad, True))
        for d in direct:
            calls.append(("def", d, False))
        for d in later:
            calls.append(("def", d, True))
        return sinks, calls

    def reach(self, m: Module, fn, cls=None, depth=0, stack=None, top=False):
        """The first path from ``fn`` to a change of data, as a list of steps; [] when none. ``top``: ``fn`` runs on its
        own (a timer, a job): an operator it calls with UNDO pushes its own step there."""
        key = (m.name, id(fn), top)
        if key in self._memo:
            return self._memo[key]
        stack = stack if stack is not None else set()
        if key in stack or depth > 40:
            return []
        stack.add(key)
        self._memo[key] = []                          # cycles: no change found through this one (yet)
        sinks, calls = self._sinks_and_calls(m, fn, cls, top)
        label = f"{m.name}.{getattr(fn, 'name', 'lambda')}" + (" (later, from a timer / job)" if top else "")
        res = [label, sinks[0]] if sinks else []
        for _kind, what, later in list(calls):
            hook = STEP_HOOKS.get(f"{m.name}.{what}") if isinstance(what, str) else None
            if hook:
                calls = list(calls) + [("name", f"{HOOK}{n}.{hook}", later) for n, sm in sorted(self.mods.items())
                                       if n.startswith("blender.steps.") and hook in sm.funcs]
        for kind, what, later in ([] if sinks else calls):
            run_top = top or later
            r, step = [], None
            if kind == "op":
                if what not in self.ops or (run_top and self.has_undo(what)) or \
                        (self.is_modal(what) and (self.has_undo(what) or self.pushes(what))):
                    continue                    # its own step: pressed from a timer, or a modal that runs on and
                                                # pushes its step when it ends
                r = self.reach_op(what, depth + 1, stack, top=run_top)
                step = f"bpy.ops.fresing.{what}" + ("" if run_top else " (nested: no step of its own)")
            elif kind == "def":
                r = self.reach(m, what, cls, depth + 1, stack, top=run_top)
            elif what.startswith(HOOK):
                hm, fname = what[len(HOOK):].rsplit(".", 1)
                r = self.reach(self.mods[hm], self.mods[hm].funcs[fname], None, depth + 1, stack, top=run_top)
            elif what.startswith(("self.", "cls.")):
                parts = what.split(".")
                got = self.method(m, cls, parts[1]) if cls is not None and len(parts) == 2 else None
                if got:
                    r = self.reach(got[0], got[1], cls, depth + 1, stack, top=run_top)
            elif f"{m.name}.{what}" not in NOT_FOLLOWED:
                got = self.lookup_dotted(m, what)
                if got and got[0].bpy and f"{got[0].name}.{getattr(got[1], 'name', '')}" not in NOT_FOLLOWED:
                    gm, node = got
                    if isinstance(node, ast.ClassDef):       # an object made: its __init__
                        init = self.method(gm, node, "__init__")
                        if init:
                            r = self.reach(init[0], init[1], node, depth + 1, stack, top=run_top)
                    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        r = self.reach(gm, node, self._owner(gm, node), depth + 1, stack, top=run_top)
            if r:
                res = [label] + ([step] if step else []) + r
                break
        stack.discard(key)
        self._memo[key] = res
        return res

    def _owner(self, m, fn):
        return m.owner.get(id(fn))

    def reach_op(self, opid, depth=0, stack=None, top=False):
        m, cls = self.ops[opid]
        for name in ("execute", "invoke", "modal"):
            got = self.method(m, cls, name)
            if got:
                r = self.reach(got[0], got[1], cls, depth, stack, top=top)
                if r:
                    return r
        return []


_CODE = None


def code() -> Code:
    global _CODE
    if _CODE is None:
        _CODE = Code()
    return _CODE


def breaking():
    """{op id: path} of every operator without UNDO and without a push of its own that reaches a change of data."""
    c = code()
    out = {}
    for opid in sorted(c.ops):
        if c.has_undo(opid) or c.pushes(opid):
            continue
        path = c.reach_op(opid)
        if path:
            out[opid] = path
    return out


# ── The tests ───────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_reader_sees_every_operator_and_reads_inherited_undo():
    c = code()
    assert len(c.ops) > 800, len(c.ops)
    assert c.has_undo("cnc_rotary_check"), "UNDO comes from its base class _CncOp"


def test_every_button_that_changes_the_project_has_an_undo_step():
    bad = {k: v for k, v in breaking().items() if k not in EXCEPTIONS}
    lines = [f"fresing.{k}: " + " → ".join(v) for k, v in sorted(bad.items())]
    assert not bad, ("These buttons change the project without an undo step of their own. Give the class "
                     "bl_options = {'REGISTER', 'UNDO'} (or push a step / swallow undo), or add a line to EXCEPTIONS "
                     "in tests/test_undo_rule.py with the reason in words:\n  " + "\n  ".join(lines))


def test_every_exception_is_still_needed():
    c = code()
    br = breaking()
    stale = []
    for opid, why in EXCEPTIONS.items():
        if len(why.split()) < 6:
            stale.append(f"{opid}: the reason is too short to tell a reader why")
        if opid not in c.ops:
            stale.append(f"{opid}: no such operator any more")
        elif c.has_undo(opid):
            stale.append(f"{opid}: has UNDO now")
        elif opid not in br:
            stale.append(f"{opid}: no longer reaches a change of data (or pushes its own step)")
    assert not stale, "Take these lines out of EXCEPTIONS:\n  " + "\n  ".join(stale)


def main(argv):
    c = code()
    if "--all" in argv:
        for opid in sorted(c.ops):
            path = c.reach_op(opid)
            print(f"{opid}\tundo={int(c.has_undo(opid))}\tpush={int(c.pushes(opid))}\t{' → '.join(path)}")
        return
    br = breaking()
    for k, v in sorted(br.items()):
        mark = "EXC " if k in EXCEPTIONS else "    "
        print(f"{mark}fresing.{k}: " + " → ".join(v))
    print(f"{len(c.ops)} operators, {sum(1 for o in c.ops if not c.has_undo(o))} without UNDO, {len(br)} reach a change "
          f"without a step ({sum(1 for k in br if k in EXCEPTIONS)} in EXCEPTIONS)", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
