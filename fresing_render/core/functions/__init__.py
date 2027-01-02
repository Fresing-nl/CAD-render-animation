"""One list of the app's functions (task 0124; format from study 0123).

Every function the owner can see is ONE entry here. The others read it instead of keeping their own lists:

* the side panel sets of task 0062 (``family``, ``panel``, ``fold``: 0062 sorts the panels by them),
* the lessons (``panel`` / ``fold`` / ``button`` / ``prop`` + ``text``: where a lesson points; ``lesson``: the step
  that teaches it – empty until the lessons task),
* the user guide (``guide``: the anchor ``<a id="...">`` in the guide's files, docs/guide/),
* the test tour (``tour``: the stop ids) and the PC check (``pccheck``: Full line ids),
* the website (``site/media/media.json`` names function ids per picture: ``"functions": ["joints.rotate"]`` →
  "How it's done" links to the guide, written by ``tools/build_site.py``).

A new function adds its entry here and a guide anchor; ``problems()`` (run by the precheck, ``read_repo`` gives it what
it checks against) says in plain words what is not linked. No Blender here: the precheck and the website build read it
with plain Python.
"""

from __future__ import annotations

import ast
import glob
import os
import re
from dataclasses import dataclass

# 0062's function families: the panel sets a project can show ("show only what this project needs").
FAMILIES = {
    "import": "Import & structure",
    "looks": "Looks",
    "motion": "Motion",
    "machines": "Machine motion (cylinders, mechanisms, way covers, hoses, tracks)",
    "cnc": "CNC machine",
    "milling": "Milling",
    "offshore": "Cables, drums & sea",
    "scene": "Scene & render",
    "animation": "Animation",
    "video": "Video finishing (brand kit, labels, pictures, music)",
    "queue": "Render queue",
    "web": "Web 3D model",
    "house": "Houses",
    "lifting": "Lifting plans",
    "help": "Help, updates and checks",
    "panel": "The side panel itself (workspaces, sections, Make)",
}

# 0062's workspaces: a workspace shows a function when the function's ``workspaces`` names its key – or, when that
# is empty, when its family's row here does. "all" (All functions) and "full" (Full access) show everything and are
# never written down. A workspace a later lane adds (the Lifting lane: "lifting") puts its key on its own functions
# and, where it wants whole families, here.
WORKSPACE_KEYS = ("essentials", "all", "cnc", "offshore", "product", "client", "education", "lifting", "sales", "quick",
                  "animator", "reviewer", "welding", "builder", "video", "houses", "full")
EVERYTHING = ("all", "full")
_WORK = ("cnc", "offshore", "product", "education")
FAMILY_WORKSPACES = {
    "import": _WORK + ("client", "lifting"),
    "looks": _WORK + ("lifting",),
    "motion": _WORK,
    "machines": _WORK,
    "cnc": ("cnc", "education"),
    "milling": ("cnc", "education"),
    "offshore": ("offshore", "education"),
    "scene": _WORK + ("client", "lifting"),
    "animation": _WORK + ("lifting",),
    "video": _WORK,
    "queue": _WORK + ("client", "lifting"),
    "web": ("cnc", "offshore", "product", "lifting"),
    "house": (),
    "lifting": ("lifting",),                 # task 0201: only its own workspace (and All functions, Full access)
    "help": _WORK + ("client", "lifting"),
    "panel": _WORK + ("client", "lifting"),
}
# Task 0294: **Essentials** and the **task workspaces** (Sales, Quick render, Animator, Reviewer; task 0321: Welding,
# Machine builder, Video producer, Houses) are lists of
# functions, not of families: each shows exactly the functions named here (plus any function whose own
# ``workspaces=`` names the key – a function built later adds itself there). Their rows in FAMILY_WORKSPACES stay empty.
# What every one of them keeps: the side panel itself, learning, help, settings and Blender's safety (keys, backups).
# Task 0585d2: the lists are no longer written out here (every task appended to them: merge conflicts). Each entry says
# in its own file which of them it is in: ``common=True`` = in every one of them (_COMMON), ``task_ws=("sales", …)`` =
# in these. ``TASK_WORKSPACES`` and ``_COMMON`` are worked out from the entries once they are all read (the ids in the
# order of the list). The kinds of work, in this order:
#   essentials = a first good picture and a simple motion
#   sales      = a finished project -> outputs; the model's structure is not shown (task 0321, owner 24 Nov: Sales may
#                MOVE the joints to pose the machine for a client – adding or changing joints stays hidden)
#   quick      = import a STEP, sort + looks, surroundings, light, one picture or a turntable
#   animator   = motion and the video;  reviewer = look at a finished model
#   welding    = welds on a model and pictures of them (task 0321, owner 24 Nov 11:44)
#   builder    = making a machine move – import, structure, place, joints, cylinders, mechanisms, way covers, hoses, tracks
#   video      = the video from a model that already moves;  houses = a house from House Planner shown in its place
TASK_KEYS = ("essentials", "sales", "quick", "animator", "reviewer", "welding", "builder", "video", "houses")
TASK_WORKSPACES: dict = {}
_COMMON: tuple = ()
# task 0333: functions that the Client view never shows although their family does (the model's structure stays)
# task 0449 (B2 row 3): no Learning hub, test tour or demo either – each opens another project; the customer stays in
# the customer's project
NO_CLIENT = ("import.", "learn.", "help.tour", "help.demo", "help.start_here", "help.windows",
             "make.parts_list",      # task 0711: the full list with masses is not for a customer at the PC
             "scene.ship",           # task 0837b: the ship is chosen by the maker of the project (blender/ship.draw)
             "scene.shots",          # task 0784: it makes cameras; the customer looks through the ones there are
             "panel.client_pin",     # task 0733: the row that LOCKS the Client view is not offered inside it
             "panel.ai_level")       # task 0781: the Client view says the level in words, it does not change it
# Families the side panel always shows (no tick): without them there is nothing to work on.
ALWAYS = ("import", "looks", "scene", "help", "panel")

# Places outside the side panel (a function reached from a menu).
MENUS = {
    "TOPBAR_MT_help": "Help menu",
    "TOPBAR_MT_fresing_tools": "Help > Something is wrong",
    "TOPBAR_MT_fresing_show": "Fresing > Show",
    "TOPBAR_HT_upper_bar_left": "Top bar > Surroundings",
    "TOPBAR_MT_fresing": "Fresing menu (top bar)",
    "TOPBAR_MT_fresing_mark": "Fr mark (top bar, far left)",
    "TOPBAR_MT_file": "File menu",                  # task 0291: Save / Save As
    "TOPBAR_MT_file_import": "File > Import",
    "VIEW3D_HT_header": "3D view header",
    "TOPBAR_PT_fresing_lead": "Lead motions (top bar)",
    "TOPBAR_PT_fresing_measure": "Measure (top bar)",
    "TOPBAR_HT_upper_bar": "Top bar (right end)",   # task 0647: the Blender switch
}

# Guide sections that are only reading (no function of their own): no entry needs to name them.
READING = {
    "review-film-fix",    # task 1041e: checking a fix across Film and Changes (part of motion.film_notes)
    "leave-on-stands", "support-weights",  # 0889d: setting down a carried model and reading the estimates beside its supports
    "layout", "start", "install", "navigate", "first-render", "scene", "tips", "inventor-export", "faster-renders",
    "troubleshooting", "self-test", "updates-not-arriving", "renders-folder", "panel-gone", "import-problems",
    "render-problems", "lifting-equipment", "lifting", "usage", "remove",
    "cutaway",            # task 0220: the old anchor of the Slice section (old links still land)
    "lifting-at-sea",     # task 0833d: what the lift's path check does with the ship's motion (reading)
    "web3d-colours",      # task 0369: why the page's colours are the renders' (reading, no function of its own)
    "many-buildings",      # task 0820c: buildings nobody stands in are one object (reading, part of scene.maker_buildings)
    "real-place-credits",  # task 0863c: the line the app writes into pictures of a real place by itself (reading)
    "real-place-things",  # task 1031b: street things and land in detail (two settings of Make, part of the real place)
    "real-place-details",  # 1041f: how the detail choices affect the next Make
    "real-place-netherlands",  # task 0863f: what a place in the Netherlands has more (reading, part of the real place)
    "vessel-on-type", "vessel-work-current",   # task 0403: how the vessel / its wake follow an ocean type (reading)
    "learn-basics", "learn-workspaces", "learn-samples",   # task 0304: the Learn window's chapters (each lesson's
                          # functions have their own sections)
    "chain-cad-links",    # task 0376: what the panel says of a chain of CAD links (reading, part of flex.chain_types)
    "cable-cad-rope",     # task 0376: a CAD rope's measured Ø and the bend warning (reading, part of paths.cable_kinds)
    "make-a-library",     # task 0506: how a company makes a library by address (reading, part of settings.libraries)
    "print-window", "print-gap", "print-week", "print-joints", "print-pieces", "print-base",   # task 0871: parts of import.print_model
    "train-load", "train-doors", "train-pantograph",   # 1041b: uses of the same Add train job button (motion.train_work)
    "setup-assets",       # task 0507: the set-up file's "assets" block (reading, part of settings.locations)
    "setup-units",        # task 0536c: the set-up file's "units" block (reading, part of settings.locations)
    "sea-horizon",        # task 0405: the sea follows the camera, the curved horizon (reading: nothing to set)
    "own-gear-use",       # task 0607: own gear used in a plan (reading, part of lifting.own_gear)
    "learn-lay",          # task 0535: the Lay vessel sample's lesson (reading; its functions have their own sections)
    "learn-winch", "learn-film",   # task 0766: the Winch and A short film lessons (reading, as learn-lay)
    "learn-parts",           # task 0859j: the Parts you can resize lesson (reading, as learn-lay)
    "parts-kinds", "parts-holes", "parts-drive",   # task 0859j: all kinds, bolts in holes, a motor (structure.parts)
    "learn-drums", "learn-tensioner", "learn-into-sea", "learn-ship-at-sea",   # task 0771: the Cable lay lessons
    "learn-second-end", "learn-lay-film",                                        # task 0772
    # task 0537d: the "How do I …" chapter – every answer links to the reference sections (reading, no function of its own)
    "how-do-i", "how-sales", "how-picture-for-quote", "how-customer-colour", "how-customer-logo",
    "how-turntable-for-client", "how-web-page-for-customer", "how-brochure-picture", "how-email-clip",
    "how-every-colour-overnight", "how-draft-watermark", "how-lock-for-customer", "how-engineers",
    "how-move-a-part", "how-hydraulic-cylinder", "how-scissor-lift", "how-exploded-view", "how-clash-check",
    "how-lifting-plan", "how-new-revision", "how-see-inside", "how-measure", "how-hide-parts", "how-hose",
    "how-animators", "how-first-animation", "how-product-video", "how-labels", "how-camera-move",
    "how-fade-cover", "how-take-apart-video", "how-title-card-music", "how-weather-change",
    "how-render-overnight", "how-quick-look", "how-render-a-piece",
}


@dataclass(frozen=True)
class Function:
    id: str                  # "joints.rotate": area.name, never changes (the website and lessons keep it)
    title: str               # what the owner calls it
    family: str              # one key of FAMILIES
    panel: str               # the side panel's class name (FRESING_PT_…), or a menu of MENUS
    fold: str = ""           # the fold (ui.fold idname) inside that panel, "" = the panel body
    button: str = ""         # the operator a lesson points at ...
    text: str = ""           # ... and its button text when that operator is drawn more than once
    prop: str = ""           # or the setting (property name as the panel draws it)
    guide: str = ""          # the guide's anchor (docs/guide/)
    tour: tuple = ()         # test-tour stop ids that show it
    pccheck: tuple = ()      # PC-check (Full) line ids that test it
    lesson: str = ""         # "crane:2" = lesson crane, its step 2 (the lessons task fills these in)
    since: str = ""          # the version it came in (task 0199: What's new lists it; the precheck wants it)
    changed: str = ""        # the version that last improved it in a way the owner sees ("improved" in What's new)
    workspaces: tuple = ()   # the workspaces that show it; () = its family's row of FAMILY_WORKSPACES
    # task 0181: what one use replaces by hand, for "time saved" (always shown as an estimate, with this basis):
    # ("use" | "part", seconds per use or per part, "what you would do by hand")
    manual_estimate: tuple = ()
    # task 0236: a function a user meets first – What's new lists these before the newest ones
    headline: bool = False
    # task 0236: a short label (at most SHORT_MAX characters) for the favourites bar, where room is tight
    short: str = ""
    # task 0585d2: where it stands in the list (10, 20, 30 … – a free number between its neighbours; the entries live in
    # one file per family, this keeps the order the side panel shows them in)
    order: int = 0
    # task 0585d2: the id lists of the task workspaces as fields (see TASK_KEYS): in every one of them / in these
    common: bool = False
    task_ws: tuple = ()
    def shown_in(self, key: str) -> bool:
        """Does the built-in workspace ``key`` show this function?"""
        if key in EVERYTHING:
            return True
        if key in TASK_WORKSPACES:                  # task 0294: a list of functions, not of families
            return self.id in TASK_WORKSPACES[key] or key in self.workspaces
        if key == "client" and not self.workspaces and self.id.startswith(NO_CLIENT):
            return False                                # task 0333: the Client view imports nothing
        return key in (self.workspaces or FAMILY_WORKSPACES.get(self.family, ()))


SHORT_MAX = 16
TITLE_LONG = 60     # task 0727: a longer title needs a short= (What's new and the favourites bar cut it)
FUNCTIONS: dict[str, Function] = {}


def fn(**kw) -> Function:
    f = Function(**kw)
    if f.id in FUNCTIONS:
        DUPLICATES.append(f.id)
    FUNCTIONS[f.id] = f
    return f


DUPLICATES: list = []


def _load_families() -> None:
    """Task 0585d2: read ``core/functions/<family>.py`` (every file next to this one, by name), put the entries in the
    order of their ``order=`` and work out the id lists of the task workspaces from their fields."""
    import importlib
    folder = os.path.dirname(os.path.abspath(__file__))
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py") and name != "__init__.py":
            importlib.import_module(f"{__name__}.{name[:-3]}")
    ordered = sorted(FUNCTIONS.values(), key=lambda f: f.order)
    FUNCTIONS.clear()
    FUNCTIONS.update((f.id, f) for f in ordered)
    global _COMMON
    _COMMON = tuple(f.id for f in ordered if f.common)
    TASK_WORKSPACES.clear()
    for key in TASK_KEYS:
        TASK_WORKSPACES[key] = _COMMON + tuple(f.id for f in ordered if key in f.task_ws and not f.common)


_load_families()
# ---------------------------------------------------------------------------
# keeping the lists in step (the precheck runs this; no Blender)
# ---------------------------------------------------------------------------

ID = re.compile(r"[a-z0-9_]+\.[a-z0-9_]+\Z")
VERSION = re.compile(r"\d+\.\d+\.\d+\Z|next\Z")      # task 0584c: "next" on a branch, the land step writes the number


def guide_anchors(text: str) -> list:
    """The anchors of the guide (docs/guide/ joined; ``<a id="..."></a>``), in order (a duplicate shows twice)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)        # the notes for the chats are not the guide
    return re.findall(r'<a id="([^"]+)"></a>', text)


def problems(functions=None, *, anchors=None, stops=None, lines=None, panels=None, folds=None, operators=None,
             props=None, texts=None, lessons=None, lesson_steps=None, duplicates=None) -> list:
    """Plain sentences, one per thing out of step; [] = all fine.

    anchors: the guide's anchors; stops: the tour's stop ids; lines: the PC check's Full line ids; panels: the side
    panels' class names; folds: the fold ids; operators: the operator ids; props: the property names the panels draw;
    texts: the source the button texts must appear in; lessons: {"crane": number of steps}; lesson_steps: {"crane":
    [the function id each step teaches]} (task 0230). An argument left None is not checked (``read_repo`` gives them
    all)."""
    funcs = FUNCTIONS if functions is None else functions
    items = list(funcs.values()) if isinstance(funcs, dict) else list(funcs)
    out = []
    seen = set()
    known = {f.id for f in items}
    for key, ids in TASK_WORKSPACES.items() if functions is None else ():   # task 0294: only real functions
        for fid in ids:
            if fid not in known:
                out.append(f"workspace '{key}': '{fid}' is not a function id (TASK_WORKSPACES in "
                           "fresing_render/core/functions.py)")
    for d in (DUPLICATES if duplicates is None else duplicates):
        out.append(f"{d}: two entries have this id in fresing_render/core/functions.py (ids must be unique)")
    for f in items:
        if f.id in seen:
            out.append(f"{f.id}: two entries have this id in fresing_render/core/functions.py (ids must be unique)")
        seen.add(f.id)
        if not ID.match(f.id):
            out.append(f"{f.id}: an id is area.name in small letters (like joints.rotate)")
        if f.family not in FAMILIES:
            out.append(f"{f.id}: family '{f.family}' is not one of {', '.join(FAMILIES)}")
        if not f.title:
            out.append(f"{f.id}: give it a title (the owner's word for it)")
        for key in f.workspaces:
            if key not in WORKSPACE_KEYS:
                out.append(f"{f.id}: workspace '{key}' is not one of {', '.join(WORKSPACE_KEYS)} (a misspelt key "
                           "hides the function in that workspace)")
        if not f.since:
            out.append(f"{f.id}: no since= version: write since=\"<the version it comes in>\" in its entry in "
                       "fresing_render/core/functions.py (What's new lists it after an update, task 0199)")
        elif not VERSION.match(f.since):
            out.append(f"{f.id}: since '{f.since}' is not a version like 0.2.47")
        if f.changed and not VERSION.match(f.changed):
            out.append(f"{f.id}: changed '{f.changed}' is not a version like 0.2.47")
        if len(f.short) > SHORT_MAX:
            out.append(f"{f.id}: short '{f.short}' is longer than {SHORT_MAX} characters (the favourites bar cuts it)")
        if len(f.title) > TITLE_LONG and not f.short:
            out.append(f"{f.id}: the title is {len(f.title)} characters (over {TITLE_LONG}): give it a short= label of "
                       f"at most {SHORT_MAX} characters in plain words (the favourites bar and What's new use it)")
        if f.headline and not f.since:
            out.append(f"{f.id}: headline=True needs a since= version")
        est = f.manual_estimate
        if est and not (len(est) == 3 and est[0] in ("use", "part") and isinstance(est[1], (int, float))
                        and est[1] > 0 and isinstance(est[2], str) and est[2]):
            out.append(f"{f.id}: manual_estimate is (\"use\" or \"part\", seconds > 0, \"what you would do by hand\")")
        if not (f.button or f.prop):
            out.append(f"{f.id}: no button or setting for a lesson to point at (button= or prop=)")
        if panels is not None and f.panel not in panels and f.panel not in MENUS:
            out.append(f"{f.id}: unknown panel '{f.panel}' (a FRESING_PT_… class in blender/ui*.py, or "
                       f"{' / '.join(MENUS)})")
        if folds is not None and f.fold and f.fold not in folds:
            out.append(f"{f.id}: unknown fold '{f.fold}' (the idname of a fold(...) in blender/ui*.py)")
        if operators is not None and f.button and f.button not in operators:
            out.append(f"{f.id}: unknown button '{f.button}' (no operator has this bl_idname)")
        if props is not None and f.prop and f.prop not in props:
            out.append(f"{f.id}: unknown setting '{f.prop}' (no panel draws a property of this name)")
        if texts is not None and f.text and f'"{f.text}"' not in texts:
            out.append(f"{f.id}: the button text '{f.text}' is not in the app's code (copy it from the panel)")
        if anchors is not None:
            if not f.guide:
                out.append(f"{f.id}: no guide anchor (guide=; add <a id=\"…\"></a> above its section in "
                           "its file in docs/guide/)")
            elif f.guide not in anchors:
                out.append(f"{f.id}: the guide has no anchor '{f.guide}' (add <a id=\"{f.guide}\"></a> above its "
                           "section in its file in docs/guide/)")
        if stops is not None:
            out += [f"{f.id}: no tour stop '{t}'" for t in f.tour if t not in stops]
        if lines is not None:
            out += [f"{f.id}: no PC-check Full line '{p}'" for p in f.pccheck if p not in lines]
        if lessons is not None and f.lesson:
            name, _, k = f.lesson.partition(":")
            if name not in lessons or not k.isdigit() or not 1 <= int(k) <= lessons[name]:
                out.append(f"{f.id}: lesson step '{f.lesson}' does not exist")
            elif lesson_steps is not None and name in lesson_steps and lesson_steps[name][int(k) - 1] != f.id:
                out.append(f"{f.id}: lesson step '{f.lesson}' teaches '{lesson_steps[name][int(k) - 1]}', not this "
                           "function: link the step that teaches it (lesson=\"<lesson>:<step>\")")
    by_order = {}
    for f in items:                                   # task 0727: every order= once (the list's order must be clear)
        by_order.setdefault(f.order, []).append(f.id)
    for o, ids in sorted(by_order.items()):
        if len(ids) > 1:
            out.append(f"order={o:g} is used by {', '.join(ids)}: give each entry its own number between its "
                       "neighbours in its family's file (fresing_render/core/functions/)")
    if lesson_steps is not None:
        ids = {f.id for f in items}
        for name, fids in lesson_steps.items():
            for k, fid in enumerate(fids, 1):
                if fid not in ids:
                    out.append(f"lesson '{name}' step {k}: the function '{fid}' is not in "
                               "fresing_render/core/functions.py")
    if stops is not None:
        named = {t for f in items for t in f.tour}
        out += [f"tour stop '{s}' is named by no entry: add it to the tour=() of its function in "
                "fresing_render/core/functions.py" for s in stops if s not in named]
    if lines is not None:
        named = {p for f in items for p in f.pccheck}
        out += [f"PC-check line '{p}' is named by no entry: add it to the pccheck=() of its function in "
                "fresing_render/core/functions.py" for p in lines if p not in named]
    if anchors is not None:
        anchors = list(anchors)
        for a in sorted({a for a in anchors if anchors.count(a) > 1}):
            out.append(f"the guide has the anchor '{a}' twice (docs/guide/): give one another id")
        named = {f.guide for f in items}
        out += [f"guide section '{a}' is named by no entry: add one in fresing_render/core/functions.py (or add it "
                "to READING there if it is only reading)" for a in dict.fromkeys(anchors)
                if a not in named and a not in READING]
    return out


def guide_link(fid: str, base: str = "guide/") -> str:
    """The website's link for a function id in media.json (``functions: [...]``)."""
    return f"{base}#{FUNCTIONS[fid].guide}"


# ---------------------------------------------------------------------------
# what the list is checked against, read from the repository (no Blender)
# ---------------------------------------------------------------------------

def _src(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _strings(node) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def read_repo(root: str) -> dict:
    """Everything ``problems`` checks against, read from a checkout: the keyword arguments of ``problems``."""
    pkg = os.path.join(root, "fresing_render")
    from .. import guide_source                       # task 0537b: one file per chapter in docs/guide/
    out = {"anchors": guide_anchors(guide_source.text(root))}
    from .. import tour_files                          # task 0585d3: tour.py + one file per set in tour_sets/
    out["stops"] = [i for i, _s in tour_files.stops(os.path.join(pkg, "blender"))]
    from .. import pccheck_files                      # task 0585d1: checks.py + one file per area in pccheck/lines/
    lines = [r["id"] for r in pccheck_files.declared(pccheck_files.sources(os.path.join(pkg, "pccheck")))
             if "F" in r["modes"]]
    out["lines"] = lines
    panels, folds, operators, props, texts = set(), set(), set(), set(), []
    for path in sorted(glob.glob(os.path.join(pkg, "**", "*.py"), recursive=True)):
        src = _src(path)
        texts.append(src)
        tree = ast.parse(src)
        ui = (os.path.basename(path).startswith("ui")
              or os.path.basename(os.path.dirname(path)) == "steps")   # task 0585g: a step kind draws its own box
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if ui and node.name.startswith("FRESING_PT_"):
                    panels.add(node.name)
                for s in node.body:
                    if (isinstance(s, ast.Assign) and len(s.targets) == 1
                            and getattr(s.targets[0], "id", "") == "bl_idname"):
                        v = _strings(s.value)
                        if v and v.startswith("fresing."):
                            operators.add(v)
            elif ui and isinstance(node, ast.Call):
                name = getattr(node.func, "id", "") or getattr(node.func, "attr", "")
                if name == "fold" and len(node.args) >= 2 and _strings(node.args[1]):
                    folds.add(_strings(node.args[1]))
                elif name in ("prop", "prop_search") and len(node.args) >= 2 and _strings(node.args[1]):
                    props.add(_strings(node.args[1]))
                elif name == "prop" and len(node.args) >= 3 and _strings(node.args[2]):
                    props.add(_strings(node.args[2]))       # units_fields.prop(layout, owner, "key"), task 0536d
    out.update(panels=panels, folds=folds, operators=operators, props=props, texts="\n".join(texts))
    out["lesson_steps"] = read_lessons(os.path.join(pkg, "blender", "lessons"))
    out["lessons"] = {k: len(v) for k, v in out["lesson_steps"].items()}
    return out


def read_lessons(folder: str) -> dict:
    """The lessons in ``blender/lessons/*.py`` without Blender: {lesson id: [the function id of each step]} – read
    from ``Lesson("<id>", …, [Step("<function id>", …), …])`` (task 0230)."""
    out = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.py"))):
        for node in ast.walk(ast.parse(_src(path))):
            if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Lesson" and node.args
                    and _strings(node.args[0])):
                continue
            steps = next((a for a in node.args if isinstance(a, ast.List)), None)
            for k in node.keywords:
                if k.arg == "steps" and isinstance(k.value, ast.List):
                    steps = k.value
            fids = []
            for st in (steps.elts if steps is not None else []):
                if isinstance(st, ast.Call) and getattr(st.func, "id", "") == "Step" and st.args:
                    fids.append(_strings(st.args[0]) or "?")
            out[_strings(node.args[0])] = fids
    return out
