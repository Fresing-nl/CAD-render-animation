"""Lessons: Show me and Build it yourself on the sample projects (task 0230; design and prototype: study 0123).

A **lesson** is an ordered list of **steps** on one learning set of the test tour (``tour.SETS``). A step names the
function it teaches (``core/functions.py``: where the lesson points), a short text and a "More" text, the parts that
glow and the parts selected first, and three calls:

* ``do(scene)`` – what the button does (the button's own operator, or for a click on the model the function the click
  ends in). The test tour's set build runs the same steps (``run``): View, Show me and Build it yourself cannot drift.
* ``done(scene)`` – a check on the scene: false on the plain import, true however the step was done (the button, the
  list's +, a copy …). **Where the lesson is** = the first step whose ``done`` is false, so undo, Back, saving half-way
  and opening the project again all land right; ``scene["fr_lesson"]`` keeps only which lesson.
* ``show(scene, t)`` (optional) – a short move after Show me did the step (a new joint swings out and back once).

The two modes:

* **Show me** – the app points at the button and the parts (``highlight.py``: look C / D, section 5 / 4, part 3 / 1,
  the colour of Preferences > Lesson highlight), waits until the target has been on screen for ``SHOW_DELAY`` s, does the
  step itself, then waits for **Next** – or, with **Play on** (remembered in the preferences), goes on by itself after
  ``PLAY_PAUSE`` s.
* **Build it yourself** – the app points and checks ``done`` on a timer (only while a lesson runs); done → the card
  turns to "Done" for ``DONE_PAUSE`` s, then the next step. **Do it for me** runs ``do``; **Back** is undo.

A text card sits beside the parts in the 3D view (``place_card``: right of them, else left, above, below – never on them
and never under the side panel), with "More" for the longer text. Nothing of this module runs without a lesson: no draw
handler, no app handler, no timer (``handlers_left``).
"""

from __future__ import annotations

import textwrap
import time
from dataclasses import dataclass, field
from typing import Callable

import bpy

from ..core.words import plural
from bpy.app.handlers import persistent

from ..core import functions

SHOW_DELAY = 1.6            # Show me: seconds the target is seen on screen before the app does the step
SHOW_LATEST = 4.5           # ... or after this long when it never came into view (a menu, a hidden side panel)
SHOW_SECONDS = 1.5          # Show me: the length of a step's short move (``show``)
PLAY_PAUSE = 3.0            # Play on: seconds the done step stays before the next one
DONE_PAUSE = 1.4            # Build it yourself: seconds "Done" stays before the next step
TICK = 0.1                  # seconds between two looks of the timer while a lesson runs
PANEL = "FRESING_PT_lesson"
KEY = "fr_lesson"           # scene property: the id of the lesson this project follows
KEY_MODE = "fr_lesson_mode"
KEY_STEP = "fr_lesson_step"  # ... and the step it was at (where it goes on after a reopen)
MODES = {"SHOW": "Show me", "BUILD": "Build it yourself"}

_S: dict = {"lesson": None, "mode": "SHOW", "step": 0, "phase": "", "t_phase": 0.0, "seen_at": None, "more": False,
            "shown": False, "scrolls": 0, "timer": False, "handles": [], "note": "", "history": [], "drawn": False,
            "card": None, "failed": "", "hold": False, "from_step": None, "why": "", "told": "", "framed": None,
            "part_names": [], "stats": {"card": [0, 0.0], "tick": [0, 0.0], "check": [0, 0.0]}}


# ---------------------------------------------------------------------------
# lessons and steps
# ---------------------------------------------------------------------------

METRIC_NOTE = ("This lesson is in metric, like every Learning hub project; your own units come back when you leave "
               "it.")                                   # task 0536j: ONE text for every step that types a number with a unit


@dataclass
class Step:
    function: str                                  # core/functions.py id: what the step teaches, where it points
    title: str                                     # a few words ("The boom turns: a rotate joint")
    say: str                                       # the short text: one or two lines
    more: str = ""                                 # the text behind "More"
    parts: tuple = ()                              # part names (fr_name) that glow
    select: object = ()                            # part names selected before the button, or fn(scene) -> objects
    do: Callable | None = None                     # do(scene): Show me, Do it for me and the tour's set build
    done: Callable | None = None                   # done(scene) -> bool: false on the plain import, true however done
    show: Callable | None = None                   # show(scene, t 0 … 1): a short move after Show me did it
    point: dict = field(default_factory=dict)      # where to point when it is not the function's own button:
                                                   # highlight.point() keywords (panel, button, text, prop, fold)
    why: Callable | None = None                    # why(scene) -> str: why it is not done yet ("the boom goes down
                                                   # with a plus angle: Flip …"), '' when there is nothing to say
    nudge: Callable | None = None                  # nudge(scene): what the lesson adds to the user's own work while
                                                   # the step waits (task 0446: the way covers once the axes are
                                                   # there, the finished part hidden once the workpiece is set);
                                                   # changes nothing when there is nothing to add
    ready: Callable | None = None                  # ready(scene): sets the side panel up for the step when it is
                                                   # pointed at (the block's group picked in the list, task 0446)
    told: Callable | None = None                   # told(scene) -> str: a line on the card once it is done ("A
                                                   # Draft picture of the cut is in the render queue")
    play: bool = False                             # Show me / Do it for me play the animation after it (task 0446)
    view: bool = True                              # False: View's recipe leaves it out (the mill's queued picture:
                                                   # only when the user does the step, task 0446)
    read: bool = False                             # task 0304: a step to look and read (a panel, what a workspace
                                                   # shows): Build it yourself offers "Got it" instead of Do it for me;
                                                   # its do / done are a mark in the project (``read_step``)


@dataclass
class Lesson:
    id: str                                        # the learning set's id (tour.SETS)
    title: str
    teaches: str                                   # one line: what it teaches (the Learn window)
    steps: list = field(default_factory=list)
    set: str = ""                                  # task 0304: the learning set it starts on (tour.SETS; '' = its id) –
                                                   # several lessons can share one sample model
    chapter: str = ""                              # task 0304: the Learn window's chapter: "" (the sample projects),
                                                   # BASICS or WORKSPACES
    arrange: Callable | None = None                # task 0766: arrange(scene) after the plain import of a set of
                                                   # several models (the davit beside the winch); the set's build too

    def index_of(self, fid: str) -> int:
        """The first step that teaches the function ``fid`` (0-based), -1 when none does."""
        return next((i for i, st in enumerate(self.steps) if st.function == fid), -1)


LESSONS: dict[str, Lesson] = {}
BASICS = "Basics"             # task 0304: the Learn window's first chapter – how the app works
WORKSPACES = "Workspaces"     # ... and one short lesson per workspace
CHAPTERS = (BASICS, "", WORKSPACES)


def set_of(lesson_id: str) -> str:
    """The learning set (tour.SETS) a lesson starts on: its own ``set``, else its id (a set's own lesson)."""
    les = LESSONS.get(lesson_id)
    return (les.set or les.id) if les is not None else lesson_id


def in_chapter(chapter: str) -> list:
    """The lessons of one chapter of the Learn window, in the order they were written."""
    return [les for les in LESSONS.values() if les.chapter == chapter]


def lesson(les: Lesson) -> Lesson:
    LESSONS[les.id] = les
    return les


def of_function(fid: str) -> tuple:
    """(lesson, step index) of the function list's ``lesson="crane:3"`` link, or (None, -1)."""
    f = functions.FUNCTIONS.get(fid)
    if f is None or not f.lesson:
        return None, -1
    name, _, k = f.lesson.partition(":")
    les = LESSONS.get(name)
    if les is None or not k.isdigit() or not 1 <= int(k) <= len(les.steps):
        return None, -1
    return les, int(k) - 1


def is_done(scene, st: Step) -> bool:
    try:
        return bool(st.done and st.done(scene))
    except Exception:  # noqa: BLE001 - a check that cannot run (a part the update removed) counts as not done
        return False


def first_not_done(scene, les: Lesson) -> int:
    """Where the lesson is, read from the scene: undo, Back and a saved half-way project all land right."""
    for i, st in enumerate(les.steps):
        if not is_done(scene, st):
            return i
    return len(les.steps)


def place(scene, les: Lesson, k: int) -> int:
    """Where the lesson is, coming from step ``k`` (where it was): back while the step before it is not done any more
    (undo, Back), then on past every step that is done (the user was quicker). A setting of an earlier step changed
    later (another light look, chips off) does not send the lesson back – only undoing everything in between does
    (the independent tester's finding 4)."""
    k = max(0, min(int(k), len(les.steps)))
    while k > 0 and not is_done(scene, les.steps[k - 1]):
        k -= 1
    while k < len(les.steps) and is_done(scene, les.steps[k]):
        k += 1
    return k


# ---------------------------------------------------------------------------
# task 0304: marks – steps that are done by looking (a read step, a view moved)
# ---------------------------------------------------------------------------

MARKS = "fr_lesson_marks"   # scene property: the marks of the steps done by looking ("basics_view.turn;…"); undo takes
#                            them away with the scene, so Back and a reopened project land right


def marks(scene) -> list:
    return [m for m in str(scene.get(MARKS, "")).split(";") if m]


def mark(scene, key: str) -> None:
    have = marks(scene)
    if key not in have:
        scene[MARKS] = ";".join(have + [key])


def marked(scene, key: str) -> bool:
    return key in marks(scene)


def read_step(key: str) -> dict:
    """A step to look and read (task 0304): ``Step(…, **read_step("ws_cnc.look"))``. Show me, Got it and the tour's
    recipe mark it read; it counts as done once marked."""
    return {"read": True, "do": lambda scene: mark(scene, key), "done": lambda scene: marked(scene, key)}


def seen(key: str, live: Callable) -> Callable:
    """A ``done`` that holds once ``live(scene)`` was true while the lesson looked (task 0304: the user was in a
    workspace, a view was turned): the mark keeps it done when ``live`` is false again later (switched back)."""
    def done(scene) -> bool:
        if marked(scene, key):
            return True
        try:
            now = bool(live(scene))
        except Exception:  # noqa: BLE001 - a check that cannot run counts as not yet
            now = False
        if now:
            mark(scene, key)
        return now
    return done


def main_view():
    """(area, region, RegionView3D) of the main 3D view (the largest), or None (background, tests)."""
    wm = getattr(bpy.context, "window_manager", None)
    best = None
    for win in (wm.windows if wm is not None else ()):
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is None:
                continue
            if best is None or area.width * area.height > best[1].width * best[1].height:
                best = (win, area, region)
    if best is None:
        return None
    win, area, region = best
    return win, area, region, area.spaces.active.region_3d


def view_now():
    """The main 3D view as plain numbers: (turn quaternion, centre, distance, perspective), or None."""
    v = main_view()
    if v is None:
        return None
    rv3d = v[3]
    return (rv3d.view_rotation.copy(), rv3d.view_location.copy(), float(rv3d.view_distance), rv3d.view_perspective)


AXIS_VIEWS = ("FRONT", "BACK", "LEFT", "RIGHT", "TOP", "BOTTOM")


def view_changed(kind: str, ref, now, centre=None) -> bool:
    """Has the view moved this way since ``ref`` (task 0304: the move checked by the view's change, not by a key)?
    turn: turned 20° or more; pan: its centre moved a tenth of its distance (turned less than 20°); zoom: 25 % nearer
    or farther; axis: now looks straight along an axis (Front, Right, Top …) and did not before; frame: its centre is
    on ``centre`` (the selection's middle) and was not before."""
    if ref is None or now is None:
        return False
    (q0, c0, d0, _p0), (q1, c1, d1, _p1) = ref, now
    turned = q0.rotation_difference(q1).angle
    if kind == "turn":
        return turned > 0.35
    if kind == "pan":
        return turned < 0.35 and (c1 - c0).length > 0.1 * max(d0, 1e-6)
    if kind == "zoom":
        return d0 > 1e-6 and abs(d1 / d0 - 1.0) > 0.25
    if kind == "axis":
        return _on_axis(q1) and not _on_axis(q0)
    if kind == "frame":
        if centre is None:
            return False
        near = 0.05 * max(d1, 1e-6)
        return (c1 - centre).length < near and (c0 - centre).length >= near
    raise ValueError(kind)


def _on_axis(q) -> bool:
    from mathutils import Vector
    look = q @ Vector((0.0, 0.0, -1.0))
    return max(abs(look.x), abs(look.y), abs(look.z)) > 0.9995


def selection_centre(scene):
    """The middle of what is selected (its shown meshes' box), or None."""
    obs = [o for o in scene.objects if o.select_get()]
    meshes = []
    for o in obs:
        meshes += [o] if o.type == "MESH" else [c for c in o.children_recursive if c.type == "MESH"]
    b = bounds(meshes) if meshes else None
    return None if b is None else b[0]


_VIEW_REF: dict = {}          # key -> the view when the step was first looked at (not saved: a new look after a reopen)


def view_ref(key: str):
    """``ready``: remember the view as it is when the step is pointed at."""
    def ready(scene):
        _VIEW_REF[key] = view_now()
    return ready


def view_moved(key: str, kind: str) -> Callable:
    """A ``done`` for a view move (task 0304): marked, or the main 3D view moved ``kind`` (``view_changed``) since the
    step was pointed at. Without a 3D view (background, the tour's recipe) only the mark counts."""
    def live(scene):
        now = view_now()
        if now is None:
            return False
        if _VIEW_REF.get(key) is None:
            _VIEW_REF[key] = now
            return False
        centre = selection_centre(scene) if kind == "frame" else None
        return view_changed(kind, _VIEW_REF[key], now, centre)
    return seen(key, live)


def move_view(key: str, how: Callable | None) -> Callable:
    """A view step's ``do``: ``how(context-override kwargs)`` moves the main 3D view the way the step teaches (Show me
    shows it), then the step is marked done."""
    def do(scene):
        v = main_view()
        if v is not None and how is not None:
            win, area, region, _rv3d = v
            try:
                with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
                    how()
            except Exception as e:  # noqa: BLE001 - the mark below still lets the lesson go on
                _S["note"] = f"view: {e}"
        mark(scene, key)
    return do


def import_model(set_id: str):
    """Step 1's ``do``: Import STEP… of the learning set's model (Draft), when the project has none – undone past the
    import, the lesson imports it again instead of getting stuck."""
    def do(scene):
        from . import tour
        model = next(m for m in tour.SETS[set_id].models if m.lower().endswith((".step", ".stp")))
        res = bpy.ops.fresing.import_step(filepath=model, quality="draft")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Import STEP returned {res}")
    return do


def locked(scene) -> bool:
    """The Client view's lock is on in this project: the lesson pauses (it would edit a locked project)."""
    try:
        from . import workspaces
        return bool(workspaces.locked(scene))
    except Exception:  # noqa: BLE001
        return False


def _select(scene, st: Step) -> None:
    from . import build
    if not st.select:
        return
    if callable(st.select):
        obs = [o for o in st.select(scene) if o is not None]
    else:                                       # one object per name: the first copy (as the tour's _ob)
        obs = []
        for name in st.select:
            hits = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == name),
                          key=lambda o: str(o.get(build.PROP_UID, o.name)))
            if hits:
                obs.append(hits[0])
    vl = bpy.context.view_layer
    for o in list(vl.objects.selected):
        o.select_set(False)
    for o in obs:
        try:
            o.select_set(True)
        except RuntimeError:                    # hidden / not in the view layer
            pass
    if obs:
        vl.objects.active = obs[0]


def _context(scene) -> dict:
    """What the buttons a step presses read from the context, given outright: inside an operator that opened a new
    project (Make test tour in the app) Blender's context has no active object (Explode failed on GitHub)."""
    vl = getattr(bpy.context, "view_layer", None) or scene.view_layers[0]
    act = vl.objects.active
    return {"scene": scene, "view_layer": vl, "active_object": act, "object": act,
            "selected_objects": [o for o in vl.objects if o.select_get(view_layer=vl)]}


def do(scene, st: Step) -> None:
    """One step's ``do``, with its parts selected first (what the button acts on)."""
    if st.do is None:
        return
    _select(scene, st)
    from . import usage
    usage._DEPTH[0] += 1                        # the app's own clicks are not the user's use (My usage)
    try:
        with bpy.context.temp_override(**_context(scene)):
            st.do(scene)
    finally:
        usage._DEPTH[0] -= 1
    try:
        bpy.context.view_layer.update()
    except Exception:  # noqa: BLE001
        pass


def nudge(scene, st: Step) -> None:
    """The step's ``nudge``: what the lesson adds to the user's own work (nothing when there is nothing to add)."""
    if st.nudge is None:
        return
    from . import usage
    usage._DEPTH[0] += 1
    try:
        with bpy.context.temp_override(**_context(scene)):
            st.nudge(scene)
    finally:
        usage._DEPTH[0] -= 1


def run(scene, lesson_id: str, until: int | None = None, all_steps: bool = False) -> int:
    """View's recipe (the test tour's set build): every step not yet done, in order, then its ``done`` must be true.
    ``until``: stop before that step (0-based). ``all_steps``: also the steps View leaves out (``view=False``: Show
    me's way to a later step). Returns the number of steps done here."""
    les = LESSONS[lesson_id]
    n = 0
    for i, st in enumerate(les.steps[:until] if until is not None else les.steps):
        if not st.view and not all_steps:
            continue
        if is_done(scene, st):
            continue
        if st.do is None:
            raise RuntimeError(f"lesson '{les.id}' step {i + 1} '{st.title}' is not done and has nothing to do it")
        do(scene, st)
        n += 1
        if not is_done(scene, st):
            raise RuntimeError(f"lesson '{les.id}' step {i + 1} '{st.title}': done() is still false after do()")
    return n


# ---------------------------------------------------------------------------
# the running lesson
# ---------------------------------------------------------------------------

def current() -> Lesson | None:
    return LESSONS.get(_S["lesson"]) if _S["lesson"] else None


def step() -> Step | None:
    les = current()
    if les is None or _S["step"] >= len(les.steps):
        return None
    return les.steps[_S["step"]]


def state() -> dict:
    """What the lesson shows now (tests, the PC check): lesson, mode, step (0-based), phase, note."""
    return {k: _S[k] for k in ("lesson", "mode", "step", "phase", "note", "failed")}


def running() -> bool:
    return _S["lesson"] is not None


def play_on() -> bool:
    try:
        from . import prefs
        p = prefs.get()
        return bool(p and p.lesson_play_on)
    except Exception:  # noqa: BLE001
        return False


def _set_phase(phase: str) -> None:
    if phase == "done":
        _S["why"] = ""
        st = step()
        if st is not None and st.told is not None and not _S["told"]:
            try:
                _S["told"] = st.told(bpy.context.scene) or ""
            except Exception:  # noqa: BLE001
                pass
    _S["phase"], _S["t_phase"] = phase, time.time()
    _S["seen_at"] = None
    _S["history"].append((_S["t_phase"], _S["mode"], _S["step"], phase))
    del _S["history"][:-200]


def _point(scene) -> None:
    """Point at the current step: select what it acts on, the button and the parts glow (highlight.py)."""
    from . import highlight
    st = step()
    _note_jobs(scene)                                   # what the step before added to the queue
    _S["jobs_before"] = _own_ids(scene) if st is not None and st.function.startswith("queue.") else None
    _S["more"] = False
    _S["scrolls"] = 0
    _S["shown"] = False
    _S["failed"] = ""
    _S["hold"] = False
    _S["why"] = _S["told"] = ""
    _S["repointed"] = None
    _S["part_names"] = part_names(scene, st.parts) if st is not None and st.parts else []
    try:
        scene[KEY_STEP] = _S["step"]
    except Exception:  # noqa: BLE001 - a scene that cannot be written (a restricted context)
        pass
    if st is None:
        highlight.clear()
        _set_phase("end")
        _redraw()
        return
    try:
        _select(scene, st)
    except Exception as e:  # noqa: BLE001 - a part an update removed: the card says so
        _S["note"] = f"select: {e}"
    if st.ready is not None:
        try:
            st.ready(scene)
        except Exception as e:  # noqa: BLE001
            _S["note"] = f"ready: {e}"
    if st.parts:
        frame(scene, st)                                # the step's parts fill the view, beside the card (0446)
    try:
        highlight.keep_clear((PANEL,))
        if st.point:
            highlight.point(parts=st.parts, open_panels=True, **st.point)
        else:
            highlight.point_function(st.function, parts=st.parts, open_panels=True)
    except Exception as e:  # noqa: BLE001 - the lesson goes on without the pointer
        _S["note"] = f"point: {e}"
    _set_phase("point" if _S["mode"] == "SHOW" else "wait")
    _redraw()


def start(scene, lesson_id: str, mode: str = "SHOW", at: int | None = None) -> None:
    """Start (or go on with) a lesson in this project. ``at``: start at that step (0-based) – the steps before it are
    done first (Show me's way), so a function of the learning list opens its lesson at its own step."""
    les = LESSONS[lesson_id]
    if mode not in MODES:
        raise ValueError(f"mode {mode!r}: one of {', '.join(MODES)}")
    _note_jobs(scene)                                   # (a lesson started over a running one)
    _S["jobs_before"] = None
    if at is not None and at > 0:
        had = _own_ids(scene)
        run(scene, lesson_id, until=at, all_steps=True)
        _note_jobs(scene, had)
    _S.update(lesson=lesson_id, mode=mode, note="", history=[], failed="", from_step=None, why="", told="",
              framed=None, started=time.time(), finished=False)
    if at is not None:
        _S["step"] = place(scene, les, at)
    elif scene.get(KEY) == lesson_id and KEY_STEP in scene:     # going on in a project that followed it
        _S["step"] = place(scene, les, scene[KEY_STEP])
    else:
        _S["step"] = first_not_done(scene, les)
    scene[KEY] = lesson_id
    scene[KEY_MODE] = mode
    _add_handlers()
    _point(scene)
    st = step()
    if st is None or not st.parts:                      # (a step with parts was framed on them by _point)
        frame(scene)                                    # the lesson's model fills the view, beside the card


def stop(forget: bool = False) -> None:
    """End the lesson; the project stays as it is. ``forget``: the project no longer offers to go on with it."""
    from . import highlight
    if forget:
        try:
            for k in (KEY, KEY_MODE, KEY_STEP):
                if k in bpy.context.scene:
                    del bpy.context.scene[k]
        except Exception:  # noqa: BLE001
            pass
    was = _S["lesson"] is not None
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        _note_jobs(scene)
        _take_jobs_out(scene)
    _S.update(lesson=None, phase="", card=None, failed="", note="", hold=False, jobs_before=None,
              job_ids=None)
    _remove_handlers()
    if was:
        try:
            highlight.clear()
        except Exception:  # noqa: BLE001
            pass
    try:
        _redraw()
    except Exception:  # noqa: BLE001 - no window
        pass


def set_mode(mode: str) -> None:
    """Show me <-> Build it yourself on the same project. From Show me the lesson goes on at the first step not done;
    the Lesson panel says which and offers Start again yourself (task 0446, B1 row 9)."""
    if mode in MODES and running():
        if mode == "BUILD" and _S["mode"] == "SHOW" and _S["step"] > 1:
            _S["from_step"] = _S["step"]
        elif mode == "SHOW":
            _S["from_step"] = None
        _S["mode"] = mode
        try:
            bpy.context.scene[KEY_MODE] = mode
        except Exception:  # noqa: BLE001
            pass
        if _S["phase"] in ("point", "wait"):
            _set_phase("point" if mode == "SHOW" else "wait")
        _redraw()


class Refused(Exception):
    """A step's ``do`` that cannot run now, with the reason in plain words for the card (no error name)."""


def _rendering() -> bool:
    try:
        from . import ops_main                          # its job dict only: reading it starts and changes nothing
        return bool(bpy.app.is_job_running("RENDER") or ops_main._JOB)
    except Exception:  # noqa: BLE001
        return False


def do_step(scene) -> bool:
    """Show me / Do it for me: the step's own call, one undo step. False (and a note on the card) when it failed."""
    st = step()
    if st is None:
        return False
    if locked(scene):
        _S["failed"] = "the Client view is on: pick another workspace (or Full access) to go on"
        _redraw()
        return False
    stop_playing()                                      # a step after Build & play: the animation stops first
    try:
        do(scene, st)                                   # (an explode under a playing animation was never seen)
    except Refused as e:                                # a plain reason (task 0766: a render queue still running)
        _S["failed"] = str(e)
        _redraw()
        return False
    except Exception as e:  # noqa: BLE001 - the card says what went wrong, the lesson stays on this step
        _S["failed"] = f"{type(e).__name__}: {e}"
        _redraw()
        return False
    try:
        bpy.ops.ed.undo_push(message=f"Lesson: {st.title}")
    except RuntimeError:
        pass
    if not is_done(scene, st) and _rendering():
        _S["hold"] = True                               # task 0766 (helper A): no "did not work" while it renders –
        _S["told"] = "Rendering… the step counts once the picture is saved"   # the tick sees it done
        _redraw()
        return True
    if not is_done(scene, st):
        _S["failed"] = "The step was done, but the project does not show it yet"
        _redraw()
        return False
    if st.play and not play(scene):
        _S["told"] = "Press Build & play (top left) to play it"
    _set_phase("done")
    _redraw()
    return True


def next_step(scene) -> None:
    """On to the step the scene says is next (normally the one after this)."""
    les = current()
    if les is None:
        return
    st = step()
    if st is not None and st.show and _S["shown"] is False and _S["phase"] == "done":
        _finish_show(scene, st)
    _S["step"] = place(scene, les, _S["step"])
    if _S["step"] >= len(les.steps) and not _S.get("finished"):
        _S["finished"] = True
        practice_finished(les.id, _S["mode"], time.time() - _S.get("started", time.time()))
    _point(scene)


def practice_dir() -> str | None:
    """Where the practice path's ticks are kept (task 0766): the settings folder; None in a background Blender (tests,
    the PC check, the queue) unless FRESING_PRACTICE_DIR names a folder."""
    import os
    own = os.environ.get("FRESING_PRACTICE_DIR")
    if own:
        return own
    if bpy.app.background:
        return None
    return bpy.utils.user_resource("CONFIG")


def practice_finished(lesson_id: str, mode: str, seconds: float) -> None:
    """A lesson reached its end: note it for the practice path (Build it yourself gives its tick)."""
    import datetime
    from ..core import practice
    folder = practice_dir()
    if folder is None:
        return
    try:
        state = practice.finished(practice.read(folder), lesson_id, mode, seconds,
                                  datetime.date.today().isoformat())
        practice.write(folder, state)
    except OSError as e:
        _S["note"] = f"practice path: {e}"


def back() -> None:
    """Back: undo the last step (the undo handler moves the lesson back)."""
    try:
        bpy.ops.ed.undo()
    except RuntimeError as e:
        _S["note"] = f"undo: {e}"


def advance(scene) -> bool:
    """One whole step without the timer (tests, the PC check, a background Blender): Show me does it and goes to the
    next; Build it yourself does it for you and goes on. False when the step failed or the lesson is at its end."""
    if step() is None:
        return False
    if not is_done(scene, step()) and not do_step(scene):
        return False
    if _S["phase"] != "done":
        _set_phase("done")
    next_step(scene)
    return True


def _finish_show(scene, st: Step) -> None:
    try:
        st.show(scene, 1.0)
    except Exception as e:  # noqa: BLE001
        _S["note"] = f"show: {e}"
    _S["shown"] = True


def _seen() -> bool:
    """Is the target on screen (the button, or the header of its folded section)? A step without a place in the
    side panel (a menu) counts as seen."""
    from . import highlight
    st = step()
    f = functions.FUNCTIONS.get(st.function) if st else None
    if st is not None and not st.point and (f is None or not f.panel.startswith("FRESING_PT_")):
        return True
    seen = highlight.found()
    return bool(seen.get("button") or seen.get("header"))


# A hint that names a button beside the step's own (task 0766: helper B found "click Flip" while the frame stayed on
# Add slide joint, with Flip inside a closed fold): the frame moves to that button while the hint stands.
WHY_POINTS = (
    ("click Flip", {"panel": "FRESING_PT_joints", "button": "fresing.joint_flip", "fold": "fr_joint_setup"}),
    ("the eyedropper beside Axis", {"panel": "FRESING_PT_joints", "button": "fresing.joint_pick_axis",
                                    "fold": "fr_joint_setup"}),
    ("set Background", {"panel": "FRESING_PT_scene", "prop": "background"}),
    ("Now click Side", {"panel": "FRESING_PT_camera", "button": "fresing.camera_add", "text": "Side"}),
)


def why_of(st, scene) -> str:
    """Why the step is not done yet, without "Not yet:" – the card and the panel say that themselves (task 0852f: it
    stood there twice)."""
    try:
        return (st.why(scene) or "").removeprefix("Not yet: ")
    except Exception:  # noqa: BLE001
        return ""


def why_target(why: str) -> dict | None:
    """The button a step's hint names (``WHY_POINTS``), or None."""
    for words, target in WHY_POINTS:
        if words in (why or ""):
            return target
    return None


def _repoint(scene, st, why: str) -> None:
    """Point at the button the hint names, or back at the step's own target once the hint is gone."""
    from . import highlight
    target = why_target(why)
    if target == _S.get("repointed"):
        return
    _S["repointed"] = target
    try:
        if target is not None:
            highlight.point(parts=st.parts, open_panels=True, **target)
        elif st.point:
            highlight.point(parts=st.parts, open_panels=True, **st.point)
        else:
            highlight.point_function(st.function, parts=st.parts, open_panels=True)
    except Exception as e:  # noqa: BLE001 - the lesson goes on without the pointer
        _S["note"] = f"point: {e}"


def tick(scene=None, now: float | None = None) -> None:
    """The lesson's look at the world, ``TICK`` s apart while it runs: Show me's timing, Build it yourself's check,
    the scrolling to the target. (Tests call it with ``now``.)"""
    t0 = time.perf_counter()
    scene = scene or bpy.context.scene
    now = time.time() if now is None else now
    st = step()
    ph = _S["phase"]
    if st is None:
        return
    if locked(scene):                                   # the Client view: the lesson waits (finding 3)
        _S["note"] = "paused: the Client view is on"
        return
    if ph == "point":
        if is_done(scene, st):                          # the user was quicker: never done twice (finding 2)
            _set_phase("done")
            _redraw()
            return
        if _S["seen_at"] is None and _seen():
            _S["seen_at"] = now
        age = now - _S["t_phase"]
        if not _S["failed"] and not _S["hold"] and ((_S["seen_at"] is not None and now - _S["seen_at"] >= SHOW_DELAY)
                                                    or age >= SHOW_LATEST):
            do_step(scene)
    elif ph == "wait":
        c0 = time.perf_counter()
        try:
            nudge(scene, st)
        except Exception as e:  # noqa: BLE001
            _S["note"] = f"nudge: {e}"
        ok = is_done(scene, st)
        if not ok and st.why is not None:
            why = why_of(st, scene)
            if why != _S["why"]:
                _S["why"] = why
                _repoint(scene, st, why)
                _redraw()
        c = _S["stats"]["check"]
        c[0] += 1
        c[1] += time.perf_counter() - c0
        if ok:
            _set_phase("done")
            _redraw()
    elif ph == "done":
        age = now - _S["t_phase"]
        if _S["mode"] == "SHOW" and st.show and not _S["shown"]:
            if age < SHOW_SECONDS:
                try:
                    st.show(scene, age / SHOW_SECONDS)
                except Exception as e:  # noqa: BLE001
                    _S["note"] = f"show: {e}"
                    _S["shown"] = True
            else:
                _finish_show(scene, st)
        if (_S["mode"] == "BUILD" and age >= DONE_PAUSE) or (_S["mode"] == "SHOW" and play_on()
                                                              and age >= PLAY_PAUSE + (SHOW_SECONDS if st.show else 0)):
            next_step(scene)
    if ph in ("point", "wait") and _S["drawn"]:
        _S["drawn"] = False
        _scroll_to_target()
    s = _S["stats"]["tick"]
    s[0] += 1
    s[1] += time.perf_counter() - t0


def _timer():
    if not running():
        _S["timer"] = False
        return None
    try:
        tick()
    except Exception as e:  # noqa: BLE001 - a lesson must never stop the app
        _S["note"] = f"tick: {e}"
    return TICK


# ---------------------------------------------------------------------------
# the side panel follows the target
# ---------------------------------------------------------------------------

def _side_panels():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            sb = next((r for r in area.regions if r.type == "UI" and r.width > 1), None)
            if sb is not None:
                yield win, area, sb


def _scroll_to_target() -> None:
    """Neither the button nor its section's header on screen: scroll the side panel – first to the top, then about
    60 % of its height per redraw (a whole page jumped over the camera buttons, study 0123). On screen but at an edge:
    a little, to bring it in."""
    from . import highlight
    seen = highlight.found()
    if not seen.get("region"):
        return
    h = seen["region"][3]
    box = seen.get("button")
    try:
        for win, area, sb in _side_panels():
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=sb):
                head = seen.get("header")
                if box is not None:
                    y0, y1 = box[1], box[3]
                    if y1 > h - 40:
                        bpy.ops.view2d.scroll_up()
                    elif y0 < 40:
                        bpy.ops.view2d.scroll_down()
                elif head is not None and head[1] < 0.5 * h and _S["scrolls"] < 30:
                    for _ in range(8):                  # its section's title low down, the button under it: up with it
                        bpy.ops.view2d.scroll_down()
                    _S["scrolls"] += 1
                elif head is None and _S["scrolls"] < 30:
                    if _S["scrolls"] == 0:
                        for _ in range(20):
                            bpy.ops.view2d.scroll_up(page=True)
                    else:
                        y0 = sb.view2d.region_to_view(0, 0)[1]
                        for _ in range(60):
                            bpy.ops.view2d.scroll_down()
                            if y0 - sb.view2d.region_to_view(0, 0)[1] >= 0.6 * sb.height:
                                break
                    _S["scrolls"] += 1
            break                                   # the first 3D view's side panel
    except Exception as e:  # noqa: BLE001
        _S["note"] = f"scroll: {e}"


# ---------------------------------------------------------------------------
# the text card in the 3D view
# ---------------------------------------------------------------------------

def card_lines(st: Step, more: bool, phase: str, mode: str, k: int, n: int, failed: str = "",
               width: int = 46, why: str = "", told: str = "", came: str = "") -> list:
    """The card's lines: (text, kind) with kind title / text / more / hint / problem. ``why``: why the step is not
    done yet (Build it yourself); ``told``: what the step left behind (a Draft picture in the queue)."""
    head = ("Done: " if phase == "done" else "") + st.title
    lines = [(f"{head}   ({k} of {n})", "title")]
    lines += [(t, "text") for t in textwrap.wrap(st.say, width)]
    if more and st.more:
        lines += [(t, "more") for t in textwrap.wrap(st.more, width)]
    if failed:
        lines += [(t, "problem") for t in textwrap.wrap("Did not work: " + failed, width)]
    if why and phase != "done":
        lines += [(t, "problem") for t in textwrap.wrap("Not yet: " + why, width)]
    if told and phase == "done":
        lines += [(t, "text") for t in textwrap.wrap(told, width)]
    if came:
        lines += [(t, "hint") for t in textwrap.wrap(came, width)]
    if phase == "done":
        hint = ("Well done – the next step follows" if mode == "BUILD" else
                "Next follows by itself (Play on)" if play_on() else "Next in the Lesson panel")
    elif mode == "SHOW" and _S["hold"]:
        hint = "Taken back: Next shows it again"
    elif mode == "SHOW":
        hint = "Watch: the app does this step"
    elif st.read:                                       # task 0304: a step to look at and read
        hint = "Look where it glows, then Got it (Lesson panel)"
    else:
        hint = "Do it where it glows – or Do it for me"
    lines.append(("More in the Lesson panel  ·  " + hint if st.more and not more else hint, "hint"))
    return lines


def came_from() -> str:
    """Build it yourself after Show me (task 0446, B1 row 9): where it goes on, said while it stands there."""
    k = _S["from_step"]
    les = current()
    if les is None or k is None or _S["mode"] != "BUILD" or _S["step"] != k or k >= len(les.steps):
        return ""
    return (f"Goes on from step {k + 1} – {les.steps[k].title}: Show me did the steps before it. "
            "Start again yourself (Lesson panel) to do them all")


def restart(scene) -> None:
    """Start again yourself: a new project with the plain import, Build it yourself from the first step (the steps
    Show me did are not in it)."""
    les = current()
    lesson_id = les.id if les is not None else scene.get(KEY, "")
    if lesson_id not in LESSONS:
        return
    open_lesson(lesson_id, "BUILD")


def place_card(box, size, region_size, gap=40):
    """Where the card goes: right of the part's box on screen, else left, else above, else below – never on it.

    box: (x0, y0, x1, y1) of the part on screen; size: (w, h); region_size: the free part of the view (w, h).
    Returns (x, y) of the card's lower left corner."""
    x0, y0, x1, y1 = box
    w, h = size
    rw, rh = region_size
    cy = min(max((y0 + y1) / 2 - h / 2, 10), rh - h - 10)
    if x1 + gap + w <= rw - 10:
        return x1 + gap, cy
    if x0 - gap - w >= 10:
        return x0 - gap - w, cy
    cx = min(max((x0 + x1) / 2 - w / 2, 10), rw - w - 10)
    if y1 + gap + h <= rh - 10:
        return cx, y1 + gap
    return cx, max(10, y0 - gap - h)


def _screen_box(region, rv3d, obs):
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    xs, ys = [], []
    for ob in obs:
        for c in ob.bound_box:
            p = location_3d_to_region_2d(region, rv3d, ob.matrix_world @ Vector(c))
            if p is not None:
                xs.append(p.x)
                ys.append(p.y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def free_width(area, region) -> int:
    """The view's width that the side panel does not cover (with region overlap it is drawn over the view)."""
    w = region.width
    for r in area.regions:
        if r.type == "UI" and r.width > 1 and r.x + r.width >= region.x + region.width - 2:
            w = min(w, r.x - region.x)
    return max(200, w)


def part_names(scene, names) -> list:
    """The mesh objects a step's parts stand for, by object name: each part (its first copy, as ``_select``) and, for a
    subassembly (an empty: "BOOM.ASM"), every mesh under it. Worked out once per step (``_point``); the card's draw
    only looks the names up (task 0446: the card knew only meshes named so – a subassembly had no box)."""
    from . import build, tree_maps
    first: dict = {}
    for o in scene.objects:
        n = o.get(build.PROP_NAME)
        if n in names:
            key = str(o.get(build.PROP_UID, o.name))
            if n not in first or key < first[n][0]:
                first[n] = (key, o)
    maps = tree_maps.Maps()
    out, todo = [], [first[n][1] for n in names if n in first]
    while todo:
        o = todo.pop()
        if o.type == "MESH":
            out.append(o.name)
        todo.extend(maps.children(o))
    return list(dict.fromkeys(out))


def _part_objects(names) -> list:
    get = bpy.data.objects.get
    out = []
    for n in names:
        o = get(n)
        try:
            if o is not None and o.visible_get():
                out.append(o)
        except ReferenceError:
            pass
    return out


def bounds(obs) -> tuple | None:
    """(centre, radius) of the objects' boxes in the world, or None."""
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2, max(1e-3, (hi - lo).length / 2)


FRAME_SHARE = 0.48          # the parts take this share of the free view's width (the card goes beside them) …
FRAME_HEIGHT = 0.78         # … and at most this share of its height
FRAME_LEFT = 0.05           # their left edge this far in from the view's left edge


def frame_numbers(centre, radius, view_size, free: float, proj, right):
    """Where the view looks and how far away it stands so the parts (a ball ``centre``, ``radius``) fill the left part
    of the free view and the card fits on their right. ``view_size`` = the 3D view's (w, h) in px, ``free`` = its
    width the side panel leaves, ``proj`` = (p00, p11) of the view's perspective (``window_matrix``), ``right`` = the
    view's right direction in the world. Returns (view location, view distance)."""
    w, h = view_size
    p00, p11 = proj
    # half the world width seen at distance D is D / p00 (the whole view); the ball must take FRAME_SHARE of `free`
    d = max(p00 * radius * w / (FRAME_SHARE * free), p11 * radius / FRAME_HEIGHT, 1.5 * radius)
    half_w = d / p00
    want_px = FRAME_LEFT * free + 0.5 * FRAME_SHARE * free         # the ball's centre on screen, px from the left
    shift = (w / 2 - want_px) * (2 * half_w / w)                   # the view's centre goes right of the ball
    return centre + right.normalized() * shift, d


def frame(scene, st: Step | None = None) -> bool:
    """The main 3D view frames the step's parts (or the lesson's whole model) on the left of the free view, so the card
    stands beside them (task 0446: B1 row 4, pilot 6, B3 row 5 – the model was a speck under the card). Nothing
    happens without a window (background, tests) or in a camera / orthographic view. True when it framed."""
    if bpy.app.background:
        return False
    names = _S["part_names"] if st is not None and st.parts else part_names(scene, _model_names(scene))
    obs = _part_objects(names)
    b = bounds(obs)
    if b is None:
        return False
    try:
        from mathutils import Vector
        for win, area, _sb in _side_panels():
            region = next(r for r in area.regions if r.type == "WINDOW")
            rv3d = area.spaces.active.region_3d
            if rv3d.view_perspective != "PERSP" or region.width < 50:
                return False
            wm = rv3d.window_matrix
            loc, dist = frame_numbers(b[0], b[1], (region.width, region.height), free_width(area, region),
                                      (wm[0][0], wm[1][1]), rv3d.view_rotation @ Vector((1, 0, 0)))
            rv3d.view_location = loc
            rv3d.view_distance = dist
            area.tag_redraw()
            _S["framed"] = (tuple(loc), dist)
            return True
    except Exception as e:  # noqa: BLE001 - a nicety: the lesson goes on unframed
        _S["note"] = f"frame: {e}"
    return False


def _model_names(scene) -> list:
    from . import build
    return [r.get(build.PROP_NAME) for r in build.model_roots(scene) if r.get(build.PROP_NAME)]


def play(scene) -> bool:
    """Play the built animation from its start in the main 3D view (Show me's Build & play, task 0446: the time line
    stood at frame 1 – the lesson's call had no window). False when it cannot (background, no window)."""
    if bpy.app.background:
        return False
    try:
        for win, area, _sb in _side_panels():
            scr = win.screen
            if scr.is_animation_playing:
                return True
            region = next(r for r in area.regions if r.type == "WINDOW")
            scene.frame_set(scene.frame_start)
            with bpy.context.temp_override(window=win, screen=scr, area=area, region=region):
                return bpy.ops.screen.animation_play() == {"FINISHED"}
    except Exception as e:  # noqa: BLE001
        _S["note"] = f"play: {e}"
    return False


def stop_playing() -> None:
    """Stop a playing animation (before the next step's own call: an explode under a playing animation was never seen,
    pilot row 5)."""
    if bpy.app.background:
        return
    try:
        for win in bpy.context.window_manager.windows:
            if win.screen.is_animation_playing:
                with bpy.context.temp_override(window=win, screen=win.screen):
                    bpy.ops.screen.animation_cancel(restore_frame=False)
    except Exception as e:  # noqa: BLE001
        _S["note"] = f"stop playing: {e}"


def _draw_card() -> None:
    st = step()
    if st is None:
        return
    t0 = time.perf_counter()
    try:
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader

        from . import highlight
        region, rv3d = bpy.context.region, bpy.context.region_data
        scale = bpy.context.preferences.system.ui_scale or 1.0
        les = current()
        lines = card_lines(st, _S["more"], _S["phase"], _S["mode"], _S["step"] + 1, len(les.steps), _S["failed"],
                           why=_S["why"], told=_S["told"], came=came_from())
        font = 0
        sizes = {"title": 15, "text": 13, "more": 12, "hint": 11, "problem": 12}
        lh = {k: v * 1.45 * scale for k, v in sizes.items()}
        wmax = 0
        for text, kind in lines:
            blf.size(font, sizes[kind] * scale)
            wmax = max(wmax, blf.dimensions(font, text)[0])
        pad = 10 * scale
        w, h = wmax + 2 * pad, sum(lh[k] for _t, k in lines) + 2 * pad
        obs = _part_objects(_S["part_names"]) if st.parts else []
        box = _screen_box(region, rv3d, obs) if obs else None
        fw = free_width(bpy.context.area, region)
        if box is None:                              # no part: the card sits in the free view's upper left corner
            x, y = 20 * scale, region.height - h - 60 * scale
        else:
            x, y = place_card(box, (w, h), (fw, region.height))
        _S["card"] = (x, y, w, h, box)
        flat = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        col = (0.35, 0.85, 0.4) if _S["phase"] == "done" else highlight.colour()
        dark = (0.07, 0.08, 0.09, 0.9)
        if box is not None:                          # the line from the card to the part
            right, left = x > box[2], x + w < box[0]
            bx = box[2] if right else (box[0] if left else (box[0] + box[2]) / 2)
            by = (box[1] + box[3]) / 2 if (right or left) else (box[3] if y > box[3] else box[1])
            ax = x if right else (x + w if left else x + w / 2)
            ay = y + h / 2 if (right or left) else (y if y > box[3] else y + h)
            line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            vp = gpu.state.viewport_get()
            line.uniform_float("viewportSize", (vp[2], vp[3]))
            for width, c in ((4.0, dark), (2.0, (*col, 1.0))):
                line.uniform_float("lineWidth", width)
                line.uniform_float("color", c)
                batch_for_shader(line, "LINES", {"pos": [(ax, ay), (bx, by)]}).draw(line)
        quad = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        flat.uniform_float("color", dark)
        batch_for_shader(flat, "TRI_FAN", {"pos": quad}).draw(flat)
        flat.uniform_float("color", (*col, 1.0))
        batch_for_shader(flat, "TRI_FAN", {"pos": [(x, y), (x + 4 * scale, y), (x + 4 * scale, y + h),
                                                   (x, y + h)]}).draw(flat)
        ty = y + h - pad
        colours = {"title": (*col, 1.0), "text": (0.95, 0.95, 0.95, 1.0), "more": (0.82, 0.86, 0.92, 1.0),
                   "hint": (0.62, 0.62, 0.62, 1.0), "problem": (1.0, 0.45, 0.4, 1.0)}
        for text, kind in lines:
            blf.size(font, sizes[kind] * scale)
            ty -= lh[kind]
            blf.color(font, *colours[kind])
            blf.position(font, x + pad, ty + 0.3 * lh[kind], 0)
            blf.draw(font, text)
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001 - drawing must never break the view
        _S["note"] = f"card: {e}"
    c = _S["stats"]["card"]
    c[0] += 1
    c[1] += time.perf_counter() - t0


def _side_drawn() -> None:
    """The side panel was drawn (after highlight's own handler read it): the timer may scroll now."""
    _S["drawn"] = True


def stats(reset: bool = False) -> dict:
    """Milliseconds per call: {"card": (n, ms), "tick": (…), "check": (…)} – the card's draw, the timer's look, Build
    it yourself's check."""
    out = {k: (n, 1000.0 * s / n if n else 0.0) for k, (n, s) in _S["stats"].items()}
    if reset:
        _S["stats"] = {"card": [0, 0.0], "tick": [0, 0.0], "check": [0, 0.0]}
    return out


def _redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in (wm.windows if wm else ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


# ---------------------------------------------------------------------------
# handlers: only while a lesson runs
# ---------------------------------------------------------------------------

@persistent
def _after_undo(_dummy=None):
    les = current()
    if les is not None:
        try:
            bpy.context.view_layer.update()             # the places undo put back (a check reads world places)
        except Exception:  # noqa: BLE001
            pass
        _S["step"] = place(bpy.context.scene, les, _S["step"])
        _point(bpy.context.scene)
        _S["hold"] = _S["mode"] == "SHOW"               # Show me after Ctrl+Z / Back: it waits for Next (finding 7)


@persistent
def _before_load(_dummy=None):
    """Another project opens: the lesson ends (the project keeps ``fr_lesson``: its Lesson panel offers to go on).
    The handler takes itself off a moment later (not while Blender walks its list)."""
    scene = getattr(bpy.context, "scene", None)         # the project being left
    if scene is not None:
        _note_jobs(scene)
        _take_jobs_out(scene)
    _S["jobs_before"] = _S["job_ids"] = None
    _S.update(lesson=None, phase="", card=None)
    for h, region in _S["handles"]:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, region)
        except Exception:  # noqa: BLE001
            pass
    _S["handles"] = []
    bpy.app.timers.register(_remove_handlers, first_interval=0.0, persistent=True)


def _app_handlers() -> tuple:
    h = bpy.app.handlers
    return (h.undo_post, _after_undo), (h.redo_post, _after_undo), (h.load_pre, _before_load)


def _add_handlers() -> None:
    if not _S["handles"]:
        sv = bpy.types.SpaceView3D
        _S["handles"] = [(sv.draw_handler_add(_draw_card, (), "WINDOW", "POST_PIXEL"), "WINDOW"),
                         (sv.draw_handler_add(_side_drawn, (), "UI", "POST_PIXEL"), "UI")]
    for lst, fn in _app_handlers():
        if fn not in lst:
            lst.append(fn)
    if not bpy.app.timers.is_registered(_timer):
        bpy.app.timers.register(_timer, first_interval=TICK)
    _S["timer"] = True


def _remove_handlers():
    for h, region in _S["handles"]:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, region)
        except Exception:  # noqa: BLE001
            pass
    _S["handles"] = []
    for lst, fn in _app_handlers():
        if fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_timer):
        bpy.app.timers.unregister(_timer)
    _S["timer"] = False
    return None


def handlers_left() -> list:
    """What of this module is still hooked into Blender (empty without a lesson): the tests' check."""
    out = [f"draw handler {r}" for _h, r in _S["handles"]]
    out += [f"app handler {fn.__name__}" for lst, fn in _app_handlers() if fn in lst]
    out += ["timer"] if bpy.app.timers.is_registered(_timer) else []
    return out


# ---------------------------------------------------------------------------
# a new project for a lesson
# ---------------------------------------------------------------------------

def lessons_folder() -> str:
    import os

    from . import tour
    return os.path.join(tour.documents_dir(), "Fresing Render", "Lessons")


def own_jobs(scene) -> list:
    """The render-queue jobs of this project (task 0766): the queue is the PC's one list, so a picture an earlier
    lesson queued in another project must not count as this lesson's step."""
    from . import queue
    return [j for j in scene.fresing.queue if queue.is_own(scene, j)]


# task 0851b (0830c row 21): the queue is the PC's one list, so the jobs a lesson's queue steps add would render with
# the user's own film. A lesson that is ended or left takes them out again; his other jobs are never touched.
KEY_JOBS = "fr_lesson_jobs"      # scene property: the ids of the jobs this project's lesson added, ";" between


def _own_ids(scene) -> set:
    return {j.job_id for j in own_jobs(scene)}


def _note_jobs(scene, before=None) -> None:
    """Remember the jobs added since ``before`` (default: since the queue step was pointed at)."""
    before = _S.get("jobs_before") if before is None else before
    if before is None:
        return
    try:
        new = _own_ids(scene) - before
        if new:
            ids = new | set(str(scene.get(KEY_JOBS, "")).split(";")) - {""}
            scene[KEY_JOBS] = ";".join(sorted(ids))
            _S["job_ids"] = ids
    except Exception:  # noqa: BLE001 - a scene that cannot be read or written: nothing is taken out later
        pass


def jobs_at_exit() -> set:
    """The running lesson's jobs when the app closes (task 0852g; no bpy: ``queue.lesson_jobs_out``)."""
    from . import queue
    before = _S.get("jobs_before")
    return set(_S.get("job_ids") or ()) | (set() if before is None else set(queue._ADDED) - before)


def _take_jobs_out(scene) -> int:
    """The lesson's jobs that have not rendered leave the queue (one that renders, or is done, stays)."""
    from . import queue
    try:
        ids = set(str(scene.get(KEY_JOBS, "")).split(";")) - {""}
        if not ids:
            return 0
        queue.pull(scene, force=True)
        ids = {j.job_id for j in own_jobs(scene) if j.job_id in ids and j.status in ("WAITING", "STOPPED", "FAILED")}
        if ids:
            queue.remove_jobs(scene, ids)
            scene.fresing.last_message = (f"The lesson's {plural(len(ids), 'waiting render')} left the queue "
                                          "(your own stay)")
        del scene[KEY_JOBS]
        return len(ids)
    except Exception as e:  # noqa: BLE001 - a busy queue file: the lesson still ends
        print(f"Fresing Render: the lesson's renders stay in the queue: {e}")
        return 0


def new_project(lesson_id: str):
    """A new project with the learning set's plain import (its model, its environment): where Show me and Build it
    yourself start. Returns the scene."""
    import os

    from . import tour
    ts = tour.SETS[set_of(lesson_id)]
    stop()
    scene = tour._fresh(ts.models, os.path.join(lessons_folder(), "Renders"), ts.quality)
    les = LESSONS.get(lesson_id)
    if les is not None and les.arrange is not None:
        les.arrange(scene)
    if les is None or les.chapter != WORKSPACES:      # (a workspace lesson starts from All functions on purpose)
        from . import learning
        learning.keep_education(scene, lesson=True)     # task 0521 (P5): a teacher's Education stays Education
    return scene


_PENDING: dict = {}


def open_lesson(lesson_id: str, mode: str, at: int | None = None) -> None:
    """Learn window / learning list: a new project with the plain import, then the lesson (at step ``at``). In the app
    the lesson starts once the window has settled after the new project (Blender's column is closed from a timer, and
    a 3D view's setting set before that crashes Blender 5.2.3)."""
    new_project(lesson_id)
    wm = getattr(bpy.context, "window_manager", None)
    if bpy.app.background or wm is None or not len(wm.windows):
        start(bpy.context.scene, lesson_id, mode, at=at)
        return
    _PENDING.update(lesson=lesson_id, mode=mode, at=at, waits=0)
    if not bpy.app.timers.is_registered(_start_when_settled):
        bpy.app.timers.register(_start_when_settled, first_interval=0.1)


def _start_when_settled():
    from . import editors
    if not _PENDING:
        return None
    if editors.busy() and _PENDING["waits"] < 200:
        _PENDING["waits"] += 1
        return 0.05
    p = dict(_PENDING)
    _PENDING.clear()
    try:
        start(bpy.context.scene, p["lesson"], p["mode"], at=p["at"])
        show_view()
    except Exception as e:  # noqa: BLE001 - said in the status bar; the project stays
        _S["note"] = f"start: {e}"
        try:
            bpy.context.scene.fresing.last_message = f"The lesson could not start: {e}"
        except Exception:  # noqa: BLE001
            pass
    return None


def pending() -> bool:
    """A lesson waits for the window to settle before it starts (tests)."""
    return bool(_PENDING)


def show_view() -> None:
    """The 3D view frames the step's parts or the model, beside the card (task 0446; was View all: the card stood on
    the model)."""
    les = current()
    scene = bpy.context.scene
    if les is not None and frame(scene, step()):
        return
    for win, area, _sb in list(_side_panels()) or []:
        try:
            region = next(r for r in area.regions if r.type == "WINDOW")
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
                bpy.ops.view3d.view_all(center=False)
        except Exception:  # noqa: BLE001 - a nicety
            pass


def register():
    from . import lessons  # noqa: F401 - the lessons register themselves


def unregister():
    stop()
    _remove_handlers()


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: Show me's Play on (lesson_play_on): its preference (drawn on Settings > Lessons, highlight.py).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import BoolProperty  # noqa: E402

PREFS = {
    "lesson_play_on": BoolProperty(
        name="Play on", default=False,
        description="Show me goes on to the next step by itself after a short pause, instead of waiting for Next. "
                    "Remembered for your next lessons"),
}
