"""Learn as you go in the app (task 0208): what the question, the list and the quiet suggestion need from Blender.

``core/learning.py`` holds the rules and the part of 0181's usage file they live in. Here: the guide and the test tour
for a function, the function behind a right-clicked button, the suggestion of this session, the lines the list says once.
Nothing here reaches the network by itself: the guide is a file of the install; only when that is missing the guide's page
on GitHub is opened in the user's own browser.
"""

from __future__ import annotations

import os

import bpy

from ..core import functions as F
from ..core import learning as core
from . import usage

from ..core.repo import PAGES_URL  # noqa: E402  (task 0384)
GUIDE_URL = f"{PAGES_URL}guide/"         # task 0537b: the built guide on the landing page (the source is many files)
_PEND = {"fid": ""}                      # a function to point at once its test-tour stop is set up


def state() -> dict:
    return core.part(usage.state())


def save() -> None:
    usage.changed()
    usage.save()


# ---------------------------------------------------------------------------
# the guide and the test tour
# ---------------------------------------------------------------------------

def open_guide(anchor: str) -> str:
    """Open the user guide at a section: the copy in the install when there is one, else the guide's page on GitHub
    (in the user's browser). Returns "file", "web" or "" (nothing to open)."""
    if not anchor:
        return ""
    from . import welcome
    if os.path.isfile(welcome.guide_file()):
        from . import files
        files.open_path(welcome.guide_link_file(anchor))
        return "file"
    try:
        bpy.ops.wm.url_open(url=f"{GUIDE_URL}#{anchor}")
    except Exception:  # noqa: BLE001
        return ""
    return "web"


EDUCATION = "education"                  # the built-in workspace Education & training (core/workspaces.BUILTIN)


def keep_education(scene, lesson: bool = False) -> bool:
    """Task 0521 (P5): a learning project (a Learning hub set, a lesson's set) is made in All functions; a user whose
    own workspace is Education & training keeps it there too – the workspace a teacher picked is what the learner sees.
    Never for the tester's Learning hub (OK / Problem: every function) or a project of the user's own. ``lesson``: the
    new project of Show me / Build it yourself (not a hub file). True when it switched now."""
    from ..core import workspaces as W
    from . import ops_tour, tour, workspaces
    if scene is None or not (lesson or tour.is_tour(scene)) or (not lesson and ops_tour.test_mode()):
        return False
    want = W.builtin(EDUCATION).name
    if workspaces.default_name() != want or workspaces.name_of(scene) == want:
        return False
    workspaces.switch(scene, want)
    return True


def tour_state(scene) -> str:
    """"here" (a test tour project is open), "ready" (a tour of this version is made) or "none"."""
    from . import tour
    if tour.is_tour(scene):
        return "here"
    from . import ops_tour
    try:
        if tour.ready_path(tour.default_folder(), ops_tour._version()):
            return "ready"
    except Exception:  # noqa: BLE001
        pass
    return "none"


def show_in_tour(context, fid: str) -> str:
    """Show a function in the test tour: Go at the first of its stops, the button pointed at. Returns a sentence when it
    could not ("" = it works)."""
    from . import ops_tour, tour
    f = F.FUNCTIONS.get(fid)
    opts = core.options(fid)
    if f is None or not opts["tour"] or tour.find(opts["tour"]) is None:
        return opts["why_no_tour"] or "The Learning hub has no stop for this function"
    mode = tour_state(context.scene)
    if mode == "none":
        return "Make the Learning hub first: Fresing > Open the Learning hub"
    _PEND["fid"] = fid
    if mode == "here":
        _go(opts["tour"])
        after_go()
        return ""
    path = tour.ready_path(tour.default_folder(), ops_tour._version())
    ops_tour._PENDING["stop"] = opts["tour"]
    bpy.ops.wm.open_mainfile(filepath=path)
    return ""


def _go(stop: str) -> None:
    bpy.ops.fresing.tour_go("EXEC_DEFAULT", True, stop=stop)


def after_go() -> None:
    """The stop is set up: point at the function's button (the lesson highlight)."""
    fid, _PEND["fid"] = _PEND["fid"], ""
    if fid in F.FUNCTIONS:
        try:
            from . import highlight
            highlight.point_function(fid, open_panels=True)
        except Exception as exc:  # noqa: BLE001 - the stop is shown; only the pointer failed
            print("Fresing Render (learning): no pointer:", exc)


# ---------------------------------------------------------------------------
# the question, the right-click, the suggestion
# ---------------------------------------------------------------------------

def question(panel: str) -> dict:
    """What the declutter question offers for a panel: {"fid", "line", "guide", "tour", "why_no_tour", "can_hide"}."""
    s = usage.state()
    fid = core.target_of_panel(panel) if state()["teach"] else ""
    out = {"fid": fid, "line": core.one_line(fid) if fid else "", "can_hide": bool(s["declutter"]["on"])}
    out.update(core.options(fid) if fid else {"guide": "", "tour": "", "why_no_tour": ""})
    return out


def function_of_button(op_idname: str = "", prop: str = "") -> str:
    """The function a right-clicked button belongs to ('' = none)."""
    from ..core import usage as ucore
    if op_idname:
        fid = ucore.function_for(op_idname)
        if fid:
            return fid
    if prop:
        for f in F.FUNCTIONS.values():
            if f.prop == prop:
                return f.id
    return ""


def idname_of(class_name: str) -> str:
    """'FRESING_OT_sort_parts' -> 'fresing.sort_parts'."""
    head, sep, tail = class_name.partition("_OT_")
    return f"{head.lower()}.{tail}" if sep else ""


def suggestion(scene) -> str:
    """The quiet "next to learn" of this session ('' = none)."""
    if scene is None or getattr(scene, "fresing", None) is None or not usage.counting():
        return ""
    from . import workspaces
    shown = workspaces._state(scene)[1]
    if shown is None:
        return ""
    hidden = workspaces._state(scene)[0]
    return core.choose_next(usage.state(), set(shown), set(workspaces.used_functions(scene)), set(hidden))


def forget() -> None:
    _PEND["fid"] = ""


# ---------------------------------------------------------------------------
# Fresing projects: the pack's own learning projects (task 0363)
# ---------------------------------------------------------------------------

def pack_projects() -> list:
    """The pack's learning projects for the Learn window ("Fresing projects"): its usable ``project`` rows that are no
    tour set or lesson. Empty without the pack, with the pack switched off (Settings > Assets) and when the pack is
    broken – the section is then not drawn at all. Answers from memory (the registry is read once)."""
    try:
        from ..core import assets_registry as areg
        from ..core import assets_small
        from . import assets
        if not assets.use_pack():
            return []
        reg = assets.registry()
        return assets_small.learning_projects(reg.items("project"), areg.code_ids().get("project", ()))
    except Exception:  # noqa: BLE001 - the Learn window always draws
        return []


def project_copy(asset) -> str:
    """Make the COPY of a pack learning project that is opened (the pack's file is never opened or changed): its bytes
    are checked against the pack's list, then written as a NEW file in ``Documents\\Fresing Render\\Learning projects``
    (task 0420: a folder the user can find; a second copy gets "(2)" – a copy saved there is never written over).
    Returns the path, or "" when the file cannot be made (a plain line goes to the console)."""
    try:
        from ..core import assets_small
        from . import assets
        pack = assets.registry().pack
        if pack is None:
            return ""
        data = assets._read_checked(pack, asset.file)
        from . import locations
        folder = os.path.join(locations.documents(), "Fresing Render", "Learning projects")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, assets_small.numbered_name(assets_small.copy_name(asset), os.listdir(folder)))
        with open(path, "wb") as f:
            f.write(data)
        return path
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (learning): the pack's project could not be copied –", exc)
        return ""
