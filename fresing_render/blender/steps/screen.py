"""The Screen step (task 0579d; number 17, on 0585g's registry).

A Screen step tells ONE screen (``FRScreen``, task 0579b) what to do from the step's start until that screen's next
step: Play from m:ss · Pause · Go on · Show a picture · Standby · Off. It has a start and no length (``instant``).

Keys: a screen's keys are its own two curves (0579b): ``image_user.frame_offset`` on its material's node tree and
``fr_screen_state`` on each of its objects. Build does not key them step by step: after the steps' loop it writes every
screen's keys ONCE from its whole plan – the screen's start (its row) + every Screen step of the built animation that
names it (``core.screens.plan_keys``). Stop (``clear_keys``) writes them again from the start alone. The plan always
asks ``screens.plan_of``, so the Screens window's picture, a picture made outside the animation and the keys agree.

A step's time goes to the plan as the FRAME Build puts it on (``animation.frame_of``: Python's ``round``), never as
seconds: the core's own ``frame_of`` rounds halves up, and 2,329 of 30,005 typed starts (0.00 – 60.00 s at 24 – 60
fps) would otherwise switch the screen one frame after the step's marker.

The registry's hooks it uses: ``label_of``, ``draw``, ``add`` and the three of task 0579d – ``after`` (Build: every
screen's keys from its whole plan), ``cleared`` (Stop: the start alone), ``retimed`` (steps moved, removed or switched
while built).
Nothing that runs at a redraw passes over the file's screens (``screens.all_screens`` is 227 ms at 100,000 objects):
the label's names come from a kept map (``forget`` drops it on rename, undo, redo, load).
"""

from __future__ import annotations

from . import MARK, Kind, OnTimeLine



class _Core:
    """``core/screens.py``, loaded at its first use: a kind file imports only the registry at its top (0585g)."""

    def __getattr__(self, name):
        from ...core import screens
        return getattr(screens, name)


core = _Core()

WORDS = {"PLAY": "play from", "PAUSE": "pause", "GO_ON": "go on", "PICTURE": "picture", "STANDBY": "standby",
         "OFF": "off"}


# =============================================================================
# which screen
# =============================================================================

def _screens(scene=None):
    """(part, screen) of every screen of the scene – the Screens panel's own list, read from the whole file only when
    the screens or the file's objects changed (a pass over the file is 39 ms at 25k objects, 179 ms at 100k)."""
    import bpy
    from .. import ui_screens
    sc = scene if scene is not None else bpy.context.scene
    return ui_screens.rows(sc) if sc is not None else []


_GEN = [0]                                     # raised by ``forget`` (a screen renamed, an undo, a file opened)
_MAP: dict = {"stamp": None, "at": {}, "names": {}}


def forget(*_args) -> None:
    """The kept map of screens is out of date (FRScreen.name's update, undo / redo, load_post)."""
    _GEN[0] += 1


def _stamp(sc) -> tuple:
    # (never len(bpy.data.objects): 2.6 ms at 100k objects; bpy.data.objects.get(name): 9.7 ms – measured)
    import bpy
    return (sc.fresing_screen.count, _GEN[0], len(bpy.data.meshes))


def _refresh(sc) -> None:
    import bpy
    at, names = {}, {}
    for _p, it in _screens(sc):
        owner = it.id_data
        coll = owner.fresing_screens
        at[it.key] = ("M" if isinstance(owner, bpy.types.Mesh) else "O", owner.name,
                      next(k for k, x in enumerate(coll) if x.key == it.key))
        names[it.key] = it.name
    _MAP.update(stamp=_stamp(sc), at=at, names=names)


def name_of(key: str, scene=None) -> str:
    """The screen's name for a step's label – from the kept map, no lookup in the file ("" when gone)."""
    import bpy
    sc = scene if scene is not None else bpy.context.scene
    if sc is None or not key:
        return ""
    if _MAP["stamp"] != _stamp(sc):
        _refresh(sc)
    return _MAP["names"].get(key, "")


def _item(key: str, scene=None):
    """The FRScreen with this key (owner + index from the kept map, checked on use)."""
    import bpy
    sc = scene if scene is not None else bpy.context.scene
    if sc is None or not key:
        return None
    for rnd in (0, 1):
        if rnd or _MAP["stamp"] != _stamp(sc):
            _refresh(sc)
        got = _MAP["at"].get(key)
        if got is not None:
            kind, owner, i = got
            idb = bpy.data.meshes.get(owner) if kind == "M" else bpy.data.objects.get(owner)
            items = idb.fresing_screens if idb is not None else ()
            if i < len(items) and items[i].key == key:
                return items[i]
        elif not rnd:
            return None                         # (not there with a fresh stamp: gone – no second pass)
    return None


def screen_of(b):
    """(None, FRScreen) the step names, or (None, None) (the part is not needed by the step)."""
    it = _item(b.scr_key, b.id_data) if b.scr_key else None
    return None, it


def pick_items() -> list:
    items = [("NONE", "Pick a screen", "No screen picked yet", "BLANK1", 0)]
    items += [(it.key, it.name, f"The screen '{it.name}'", "FILE_MOVIE", i + 1) for i, (_p, it) in enumerate(_screens())]
    return items


def pick_get(b) -> int:
    for i, (_p, it) in enumerate(_screens()):
        if it.key == b.scr_key:
            return i + 1
    return 0


def pick_set(b, value: int) -> None:
    got = _screens()
    b.scr_key = got[value - 1][1].key if 0 < value <= len(got) else ""


# =============================================================================
# the registry's functions
# =============================================================================

def label(b, scene=None) -> str:
    name = name_of(b.scr_key, b.id_data) or "Screen ?"
    words = WORDS.get(b.scr_do, b.scr_do.lower())
    if b.scr_do == "PLAY":
        words += f" {core.mmss(b.scr_at)}" + (f" × {b.scr_speed:g}" if abs(b.scr_speed - 1.0) > 1e-6 else "")
    return f"{name}: {words}"


def init(scene, anim, b, at: float | None = None, key: str = "") -> None:
    """A new Screen step: the screen picked in the Screens window (else the first), and what it does by what it shows at
    the step's start in the built animation: playing → Pause, paused → Go on, else Play from 0:00."""
    b.duration = 0.0
    if at is not None:
        b.start_rule, b.start = "AT", round(max(0.0, at), 2)
    got = _screens()
    it = next((x for _p, x in got if x.key == key), None) or (got[0][1] if got else None)
    if it is None:
        return
    from .. import animation, screens
    b.scr_key = ""                                   # (the plan is read without this step)
    b.scr_do, b.scr_at = "PLAY", 0.0
    if scene is not None and scene.fresing.anim_baked == anim.name:
        plan = screens.plan_of(scene, it, anim)
        state, playing = playing_at(plan, animation.frame_of(anim, b.start))
        if state == core.VIDEO:
            b.scr_do = "PAUSE" if playing else "GO_ON"
    b.scr_key = it.key


def playing_at(plan: core.Plan, f: int) -> tuple[int, bool]:
    """(state, the video runs) at film frame f – the last step at or before it decides (a step on f counts)."""
    state, playing = core.OFF, False
    for e in sorted(plan.events, key=lambda e: core.frame_of(e.at, plan.film_fps)):
        if plan.first_frame + core.frame_of(e.at, plan.film_fps) > f:
            break
        if e.what in (core.PLAY, core.GO_ON):
            state, playing = core.VIDEO, True
        elif e.what == core.PAUSE:
            playing = False
        else:
            state, playing = {core.TURN_OFF: core.OFF, core.GO_STANDBY: core.STANDBY,
                              core.SHOW_PICTURE: core.PICTURE}[e.what], False
    return state, playing

def draw(box, context, scene, anim, b) -> None:
    from .. import screens, ui
    col = ui.split_props(box)
    col.prop(b, "scr_pick", text="Screen", icon="FILE_MOVIE")
    _part, it = screen_of(b)
    col.prop(b, "scr_do", text="Does")
    if b.scr_do == "PLAY":
        col.prop(b, "scr_at", text="From")
        col.prop(b, "scr_speed", text="Speed")
    # always one line here (the panel stays still): what it means, or the problem
    note, bad = problem(b)
    if not note:
        note = {"PLAY": "Plays until the screen's next step", "PAUSE": "Holds the frame until the next step",
                "GO_ON": "Plays on from where it stopped", "PICTURE": "Shows the screen's still picture",
                "STANDBY": "Shows the standby picture", "OFF": "Dark glass until the next step"}[b.scr_do]
    ui.wrap(box, context, note, icon="ERROR" if bad else "INFO", alert=bad, inset=12)
    if it is not None:
        box.operator("fresing.screens_window", text="Screens…", icon="WINDOW")


def problem(b) -> tuple[str, bool]:
    """(the line under the step, is it a problem) – also Build's warning."""
    from .. import screens
    _part, it = screen_of(b)
    if it is None:
        return ("Pick a screen" if not b.scr_key else "Its screen is gone"), True
    info = screens.movie_info(it)
    if b.scr_do in ("PLAY", "GO_ON") and info is None:
        return f"'{it.name}' has no video yet: it shows its standby picture", True
    if b.scr_do == "PICTURE" and it.picture is None:
        return f"'{it.name}' has no still picture yet: it shows its standby picture", True
    if b.scr_do == "PLAY" and info is not None and info[0] > 0 and b.scr_at * info[0] >= info[1]:
        end = core.mmss(info[1] / info[0])
        return (f"The video is only {end} long: it {'starts again' if it.loop else 'stays on its last frame'}",
                False)
    return "", False


def events(scene, anim, it) -> list:
    """The plan's events of every Screen step of ``anim`` that names screen ``it`` (time = the frame Build uses)."""
    from .. import animation, screens
    if anim is None:
        return []
    film_fps, first, _n = screens._film(scene)
    info = screens.movie_info(it)
    out = []
    for b in anim.blocks:
        if not b.enabled or b.kind != "SCREEN" or b.scr_key != it.key:
            continue
        what = b.scr_do                       # scr_do's ids are core.screens' actions (PLAY … OFF)
        if what in (core.PLAY, core.GO_ON) and info is None:
            what = core.GO_STANDBY
        elif what == core.SHOW_PICTURE and it.picture is None:
            what = core.GO_STANDBY
        # on the frame of Build's marker, counted from the scene's first frame at its frame rate: a first frame or a
        # frame rate changed after Build keeps the screen on the marker, as every other key (independent tester)
        at = (animation.frame_of(anim, b.start) - first) / film_fps
        out.append(core.Event(at, what, float(b.scr_at) if what == core.PLAY else None, float(b.scr_speed)))
    return out


def built_anim(scene):
    name = scene.fresing.anim_baked if scene is not None else ""
    return scene.fresing.animations.get(name) if name else None


def bake_all(scene, anim, blocks, warnings: list) -> None:
    """Once per Build, after the steps' loop and the markers: every screen's keys from its whole plan."""
    from .. import screens
    screens.go_on_all()                        # task 0579f: a pause never outlives a Build
    for b in blocks:
        note, bad = problem(b)
        if note:
            warnings.append(f"'{label(b, scene)}': {note}")
    n = 0
    for _part, it in _screens():
        screens.write_keys(it, scene, anim=anim)
        n += 1
    if n:
        scene[screens.KEYS_STAMP] = screens._stamp(scene)


def after_clear(scene) -> None:
    """Stop: every screen back to its start alone (its row)."""
    from .. import screens
    screens.go_on_all()                        # task 0579f: a pause never outlives a Stop
    if not any(True for _ in _screens()):
        return
    for _part, it in _screens():
        screens.write_keys(it, scene, anim=None, built=False)


def changed(scene, b) -> None:
    """A Screen step's setting changed: when its animation is the built one, the screens' keys follow at once."""
    if scene is None or b.kind != "SCREEN":
        return
    from .. import animation, screens
    a = animation.anim_of_block(scene, b)
    if a is None or scene.fresing.anim_baked != a.name:
        return
    for _part, it in _screens():
        screens.write_keys(it, scene, anim=a)


def retimed(scene, a) -> None:
    """The registry's ``retimed``: the steps of ``a`` moved, were removed or switched – its screens follow when built."""
    if scene is None or a is None or scene.fresing.anim_baked != a.name:
        return
    from .. import screens
    for _part, it in _screens(scene):
        screens.write_keys(it, scene, anim=a)


# =============================================================================
# the Screens window's "when"
# =============================================================================

def steps_of(scene, anim, key: str) -> list:
    """(index, step) of every Screen step of ``anim`` naming screen ``key``, by start."""
    if anim is None:
        return []
    got = [(i, b) for i, b in enumerate(anim.blocks) if b.kind == "SCREEN" and b.scr_key == key]
    return sorted(got, key=lambda x: (x[1].start, x[0]))


def elsewhere(scene, anim, key: str) -> int:
    """How many Screen steps of OTHER animations name this screen."""
    return sum(1 for a in scene.fresing.animations if a != anim for b in a.blocks
               if b.kind == "SCREEN" and b.scr_key == key)


def _find(scene, anim_name: str, index: int):
    a = scene.fresing.animations.get(anim_name)
    if a is None or not 0 <= index < len(a.blocks):
        return None, None
    return a, a.blocks[index]




# ---------------------------------------------------------------------------------------------- the registry's hooks
def _draw(context, box, col, scene, a, b) -> None:
    draw(box, context, scene, a, b)


def _add(context, a, b) -> None:
    init(context.scene, a, b)


def _check(scene, b) -> str:
    return "" if b.scr_key else "pick a screen first"


TIME_LINE = OnTimeLine(MARK, check=_check)

KINDS = (Kind("SCREEN", 17, "Screen", "Plays, pauses or switches a screen on the model (5 Scene & Render > Screens): "
              "play from a time in its video, pause, go on, show a picture, standby or off. It lasts until the "
              "screen's next step", "FILE_MOVIE", instant_always=True, new_duration=0.0,
              label_of=label, draw=_draw, add=_add, after=bake_all, cleared=after_clear, retimed=retimed,
              time_line=TIME_LINE),)
