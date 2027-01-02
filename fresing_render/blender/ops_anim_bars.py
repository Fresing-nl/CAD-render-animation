"""Drag, stretch and scrub the step bars on the time line (task 0480d, study 0480 picks D + E); drag, copy and remove
the keys of States (task 0856c, study 0601).

A press on a bar in the time line (``fresing.anim_bar_drag``, first in Blender's "Dopesheet" keymap) selects that step
in 6 Animation and then, while the mouse is held:
- on the bar: moves the step (whole frames; Shift: its start or end jumps to another step's start or end),
- on its right end: changes its length,
- on the small handle at its left end: scrubs the frame inside that step only (``anim_bars.Scrub``).
A press anywhere else – or on a key diamond of a selected object – goes to Blender as before. Esc / right mouse puts
the step back. A move or a new length is one Ctrl+Z; a built animation is built again at once (0422's key remap
carries the user's own keys along), unless that would move keys set with I (Build asks first then) or the model is
very big (Build & play by hand).

``Drag`` holds the logic without the mouse (the tests drive it); ``fresing.anim_bar_hover`` (in the "Window" keymap,
every mouse move, passes it on) keeps the bar under the mouse for the hover line.

**States** (``KeyDrag``): dragging a key moves the state in time – the move after it starts there, it stops at its
neighbours (``key_states.move``); Ctrl = the same state again (``key_states.drop``: on a key it takes that key's place);
the left end of a move and the right end of what plays change how long it is. It lands on half seconds, the ends of bars
and the playhead; Shift = free. **Nothing is written before the release**, a ghost shows what it would do. X / Delete
takes the step under the mouse off and closes the chain (both ways of drawing).

**Every drag, by study 0601's five rules:** the mouse is never held (no GRAB_CURSOR, no BLOCKING); the handler lives in
the window of the press; the release, Esc, the right button and a second press (the release was lost) all end it, the
second press goes on to whatever it was for; the release is passed on; an undo or another project meanwhile ends it
without a write (``LIVE``). Near the time line's side it scrolls.
"""

from __future__ import annotations

import bpy

from ..core import anim_bars as core
from ..core import key_states as KS
from . import anim_bars

BIG = 20000            # objects: above this a drop does not build again by itself (0480c's stand-in limit)
KEY_PX = 5.0           # px: a press this near a key diamond of a selected object goes to Blender (select the key)
KEY_ROW = 16.0         # px under the frame numbers: where the time line draws the selected objects' key diamonds
KEY_OBJECTS = 64       # selected objects looked at for key diamonds (never a walk over the whole model)


def _anim(scene, name):
    return scene.fresing.animations.get(name)


def _mark(b) -> tuple:
    """What a step is told by while it is dragged (a row number alone is another step after one above it went)."""
    return b.kind, b.name, b.start, b.duration, b.start_rule, b.length_rule, b.enabled


class Drag:
    """One press on a bar until its release: ``to`` (mouse moved), ``finish``, ``cancel``. Works on the step's list
    row; the step is looked up again at every move (a collection item held across a change may go stale)."""

    def __init__(self, scene, a, index: int, part: str, px_per_s: float, scale: float = 1.0, bars=None):
        self.scene, self.anim, self.index, self.part = scene, a.name, index, part
        self.px_per_s, self.scale = px_per_s or 1.0, scale
        b = a.blocks[index]
        self.was = (b.start, b.duration, b.start_rule, b.length_rule, a.blocks_index)
        from . import animation
        self.was_stale = bool(scene.get(animation.STALE))       # Esc puts back "changed since Build" as it was too
        self.fps = int(a.fps)
        bars = anim_bars.bars_of(scene, a) if bars is None else bars
        self.targets = core.targets_of(bars, index)
        self.moved = False
        self.problem = ""
        self.scrub = None
        a.blocks_index = index                    # a press on a bar selects its step in 6 Animation
        self.mark, self.rows = _mark(b), len(a.blocks)
        if part == core.END:
            if b.kind in core.FIXED_LENGTH:
                self.problem = core.FIXED_LENGTH[b.kind]
            elif _instant(b):
                self.problem = f"'{_label(scene, b)}' {core.NO_LENGTH}"
        elif part == core.SCRUB:
            self.scrub = anim_bars.Scrub(scene, a, index)

    @property
    def block(self):
        """The step that is held, also when a step above it went or came meanwhile (from another window); None when it
        cannot be told any more: then nothing is written, never another step."""
        a = _anim(self.scene, self.anim)
        if a is None:
            return None
        if len(a.blocks) == self.rows and self.index < self.rows and _mark(a.blocks[self.index]) == self.mark:
            return a.blocks[self.index]
        those = [i for i, b in enumerate(a.blocks) if _mark(b) == self.mark]
        if len(those) != 1:
            return None
        self.index, self.rows = those[0], len(a.blocks)
        return a.blocks[self.index]

    def to(self, dx_px: float, shift: bool = False, frame: float | None = None) -> None:
        """The mouse is ``dx_px`` right of where it was pressed (``frame``: the frame under it, for a scrub)."""
        b = self.block
        if b is None or self.problem:
            return
        if not self.moved and abs(dx_px) < 3 * self.scale:
            return
        self.moved = True
        start, duration, start_rule, length_rule, _sel = self.was
        delta = dx_px / self.px_per_s
        if self.part == core.SCRUB:
            if self.scrub is not None and frame is not None:
                self.scrub.request(round(frame))
            return
        if self.part == core.BODY:
            new = core.moved(start, delta, self.fps, self.targets, shift, self.px_per_s, self.scale,
                             0.0 if _instant(b) else duration)
            if b.start_rule != "AT":
                b.start_rule = "AT"                # a dragged step starts at a time from now on (said on release)
            if abs(b.start - new) > 1e-9:
                b.start = new
        else:
            new = core.stretched(start, duration, delta, self.fps, self.targets, shift, self.px_per_s, self.scale)
            if b.length_rule != "OWN":
                b.length_rule = "OWN"
            if abs(b.duration - new) > 1e-9:
                b.duration = new
        self.mark = _mark(b)

    def said(self) -> str:
        """What the step is now, for the hover line while dragging and the message row after."""
        b = self.block
        if b is None:
            return ""
        if self.problem:
            return self.problem
        name = _label(self.scene, b)
        start, duration, start_rule, length_rule, _sel = self.was
        if self.part == core.SCRUB:
            return f"{name} · frame {self.scene.frame_current}" + ("" if self.scrub is None or
                                                                   self.scrub.mode == "motion"
                                                                   else " · Build & play to see only its motion")
        if self.part == core.BODY:
            text = f"'{name}' starts at {core.seconds_text(b.start)}"
            if start_rule != "AT" and self.moved:
                text += " (it started " + {"AFTER": "after the one above", "WITH": "with the one above"}.get(
                    start_rule, "from the state before") + ")"
            return text
        text = f"'{name}' lasts {core.seconds_text(b.duration)}"
        if length_rule != "OWN" and self.moved:
            text += " (it lasted " + {"WHOLE": "to the end", "SAME": "as the one above"}.get(
                length_rule, "as long as the real machine needs") + ")"
        return text

    def finish(self, build: bool = True) -> tuple[str, bool]:
        """Released: (the message, whether anything to undo changed)."""
        if self.part == core.SCRUB:
            if self.scrub is not None:
                self.scrub.end(keep=True)
            return self.said(), False
        if self.block is None:
            return GONE, False
        if self.problem:
            return self.problem, True
        if not self.moved:
            return "", True                       # a click: the step is selected
        text = self.said()
        a = _anim(self.scene, self.anim)
        if build and a is not None:
            text += rebuild(self.scene, a)
        return text, True

    def cancel(self) -> None:
        """Esc: the step and the frame as they were."""
        if self.scrub is not None:
            self.scrub.end(keep=False)
        b = self.block
        if b is None:
            return
        start, duration, start_rule, length_rule, sel = self.was
        if (b.start_rule, b.length_rule) != (start_rule, length_rule):
            b.start_rule, b.length_rule = start_rule, length_rule
        if abs(b.start - start) > 1e-9:
            b.start = start
        if abs(b.duration - duration) > 1e-9:
            b.duration = duration
        self.mark = _mark(b)
        a = _anim(self.scene, self.anim)
        if a is not None and len(a.blocks) > sel:
            a.blocks_index = sel
        from . import animation
        if not self.was_stale and animation.STALE in self.scene:
            del self.scene[animation.STALE]                     # the steps are as Build left them again


# ---------------------------------------------------------------------------
# States (task 0856c)
# ---------------------------------------------------------------------------

NOT_COPIED = {"rna_type", "kind", "enabled", "start", "duration", "start_typed", "duration_typed", "start_rule",
              "length_rule", "seq_id", "seq_preview", "path_obj"}
TICK_S = 0.03                                      # s between two steps of the scrolling near the side


def thing_of(b):
    """The state or play of a step as a ``key_states.Thing``: the same again somewhere else."""
    from . import key_states, steps
    settings = {}
    for p in b.bl_rna.properties:
        if p.identifier in NOT_COPIED or p.is_readonly or p.type == "COLLECTION":
            continue
        v = getattr(b, p.identifier)
        if getattr(p, "is_array", False):
            v = tuple(v)
            if v == tuple(p.default_array):
                continue
        elif p.type == "POINTER":
            if v is None:
                continue
        elif v == p.default:
            continue
        settings[p.identifier] = v
    k = steps.get(b.kind)
    line = k.time_line
    fill = line.role_of(b.id_data, b) == steps.STATE and line.fills
    own = k.length == steps.LASTS and not fill
    return key_states.Thing(b.kind, settings, float(b.duration) if own and not k.is_instant(b) else None)


def _resize(scene, a, index: int, part: str, t: float, write: bool):
    """The move into a state starts at ``t`` (``part`` START), or what plays lasts to ``t`` (END): written like every
    edit of ``key_states`` – once, with the rules that must give way. Returns its ``Result``."""
    from . import key_states as ks
    r, why = ks._known(scene, a, index)
    if r is None:
        return ks.Result(False, why)
    me, frame = r.spans[index], KS.nearest_frame(max(0.0, t), r.fps)
    plan = (core.start_plan if part == core.START else core.end_plan)(r.spans.values(), index, frame)
    if part == core.START and not me.f0 < me.f1:
        return ks.Result(False, "It arrives the moment it starts: drag its key later first")
    dur = KS.seconds_of(plan.f1, r.fps) - r.times[index][0] if plan.f1 != me.f1 else r.times[index][1]
    edit = ks._Edit(r, plan, me, round(dur, 4))
    out = ks.Result(True, "", edit.rows.index(index), me.role, me.track, *ks._bar(edit, index), False,
                    edit.changed(index), edit.said)
    if write and (plan.spans or (plan.f0, plan.f1) != (me.f0, me.f1)):
        out.index = edit.write(index)
    return out


class KeyDrag:
    """One press on a step as States until its release: ``to`` (the moment under the mouse), ``finish``, ``cancel``.
    Nothing is written before ``finish``; ``ghost`` is what the time line shows meanwhile."""

    def __init__(self, scene, a, index: int, part: str, pressed: float, px_per_s: float, scale: float = 1.0, bars=None,
                 rows: dict | None = None):
        self.scene, self.anim, self.index, self.part = scene, a.name, index, part
        self.pressed, self.px_per_s, self.scale, self.fps = pressed, px_per_s or 1.0, scale, int(a.fps)
        self.bars = anim_bars.state_bars(scene, a) if bars is None else bars
        self.rows = rows
        self.bar = next(b for b in self.bars if b.index == index)
        self.sign = anim_bars._key(a)[1:]                 # the steps as they were pressed (an undo in between …)
        self.moved, self.copy = False, False
        self.at = self.want = {core.START: self.bar.start, core.END: self.bar.end}.get(
            part, self.bar.end if self.bar.is_key else self.bar.start)
        self.ghost = self.result = self.scrub = self._thing = None
        self.problem = self._why(a)
        if part == core.SCRUB:
            self.scrub = anim_bars.Scrub(scene, a, index)

    def _why(self, a) -> str:
        """Why this part of it cannot be dragged ("" = it can)."""
        b = a.blocks[self.index]
        if self.part == core.SCRUB:
            return ""
        if self.part == core.END and (self.bar.fixed or b.kind in core.FIXED_LENGTH):
            return core.FIXED_LENGTH.get(b.kind, f"'{self.bar.label}' lasts as long as what it plays")
        if self.part in (core.START, core.END):
            return "" if self.bar.role else cannot(self.scene, a, self.index)
        return cannot(self.scene, a, self.index)

    @property
    def animation(self):
        """The animation, or None when it or its steps are not what was pressed any more."""
        a = _anim(self.scene, self.anim)
        return a if a is not None and self.index < len(a.blocks) and anim_bars._key(a)[1:] == self.sign else None

    def to(self, seconds: float, free: bool = False, copy: bool = False) -> None:
        """The mouse is over ``seconds``. ``free`` (Shift): on whole frames only; ``copy`` (Ctrl): the same again."""
        from . import key_states as ks
        copy = copy and self.part in (core.KEY, core.BODY)
        if (self.problem and not copy) or self.part == core.SCRUB:
            return
        if not self.moved and abs(seconds - self.pressed) * self.px_per_s < 3 * self.scale:
            return
        a = self.animation
        if a is None:
            return
        self.moved = True
        ends = core.ends_of(self.bars, None if copy else self.index)
        want = core.snap_key(self.at + seconds - self.pressed, ends, (self.scene.frame_current - 1) / self.fps,
                             self.fps, self.px_per_s, self.scale, free)
        if self.ghost is not None and (want, copy) == (self.want, self.copy):
            return
        self.want, self.copy = want, copy
        if self.copy:
            self._show_copy(a, ks)
            return
        if self.part in (core.START, core.END):
            self.result = _resize(self.scene, a, self.index, self.part, want, False)
        else:
            self.result = ks.preview_move(self.scene, a, self.index, want)
        self.ghost = anim_bars.ghost_step(self.bars, self.result, self.index, want, self.rows)
        if self.part == core.START and self.result.ok:
            self.ghost.at = self.result.start

    def _show_copy(self, a, ks) -> None:
        if self.home:
            self.result = None
            self.ghost = anim_bars.Ghost(self.bars, self.index, self.want, f"{self.bar.label} again: drag it to where "
                                         "it should be", True, self.rows)
            return
        if len(a.blocks[self.index].path_points):
            self.result = ks.Result(False, "A flown path has points of its own: copy it with Duplicate beside the steps")
        else:
            if self._thing is None:                      # (a program's length is read once, at the start)
                self._thing = ks.sized(self.scene, a, thing_of(a.blocks[self.index]))
            self.result = ks.preview(self.scene, a, self._thing, self.want)
        self.ghost = anim_bars.ghost_new(self.scene, a, self._thing, self.result, self.want, self.rows, self.bars)

    @property
    def home(self) -> bool:
        """The copy is held where the step itself is."""
        return abs(self.want - self.at) * self.fps < 0.5

    def said(self) -> str:
        if self.problem and not self.copy:
            return self.problem
        if self.part == core.SCRUB:
            return f"{self.bar.label} · frame {self.scene.frame_current}" + \
                ("" if self.scrub is None or self.scrub.mode == "motion" else " · Build & play to see only its motion")
        return self.ghost.words if self.ghost is not None else ""

    def finish(self, build: bool = True) -> tuple[str, bool]:
        """Released: (the message, whether anything to undo changed)."""
        from . import key_states as ks
        if self.part == core.SCRUB:
            if self.scrub is not None:
                self.scrub.end(keep=True)
            return self.said(), False
        a = self.animation
        if a is None:
            return GONE, False
        if not self.moved or (self.copy and self.home):       # a click, or put back: the step is selected
            changed = a.blocks_index != self.index
            if changed:
                a.blocks_index = self.index
            return self.problem if not self.copy else "", changed
        if self.result is None or not self.result.ok:
            return self.said(), False
        words = self.ghost.words
        if not self.copy and self._stays():                    # back where it was, or stopped at once: no undo step
            changed = a.blocks_index != self.index
            if changed:
                a.blocks_index = self.index
            return " · ".join(self.result.said[1:]), changed
        if self.copy:
            got = ks.drop(self.scene, a, self._thing, self.want)
        elif self.part in (core.START, core.END):
            got = _resize(self.scene, a, self.index, self.part, self.want, True)
        else:
            got = ks.move(self.scene, a, self.index, self.want)
        if not got.ok:                                         # (a program that is longer there than it was here)
            return got.refused, False
        if a.blocks_index != got.index:
            a.blocks_index = got.index
        self.result = got
        text = " · ".join([words, *got.said[1:]])
        if build and (got.changed or self.copy or (got.start, got.end) != (self.bar.start, self.bar.end)):
            text += rebuild(self.scene, a)
        return text, True

    def _stays(self) -> bool:
        """The release would leave every step where it is."""
        r, half = self.result, 0.5 / self.fps
        return not r.changed and abs(r.start - self.bar.start) < half and abs(r.end - self.bar.end) < half

    def cancel(self) -> None:
        """Esc: nothing was written; the scrubbed frame goes back."""
        if self.scrub is not None:
            self.scrub.end(keep=False)
        self.ghost = self.result = None


GONE = "The steps changed meanwhile: nothing was moved"


def cannot(scene, a, index: int) -> str:
    """Why step ``index`` cannot be dragged ("" = it can), in words."""
    from . import key_states as ks
    if not 0 <= index < len(a.blocks):
        return "That step is gone"
    k = ks.steps.get(a.blocks[index].kind)
    if k is None or k.time_line is None:
        return ks._silent_words(k, a.blocks[index].kind)
    t = ks.animation.step_times_of(a)[index]
    state = k.time_line.role_of(scene, a.blocks[index]) == ks.steps.STATE
    got = ks.preview_move(scene, a, index, t.start + t.duration if state else t.start)
    return "" if got.ok else got.refused


def rule_words(b) -> str:
    """What a drag does to a step that follows another one, for the hover line."""
    from . import animation
    by_start, by_length = animation.follows_rules(b)
    what = {"AFTER": "starts after the one above", "WITH": "starts with the one above"}.get(b.start_rule, "") \
        if by_start else ""
    if by_length:
        what += (" and " if what else "") + ("lasts to the end" if b.length_rule == "WHOLE" else "lasts as the one above")
    return f"{what}: dragged, it gets a time of its own" if what else ""


def remove_step(scene, a, index: int, build: bool = True):
    """A step off the time line, the chain closed: (what is said, whether it went)."""
    from . import key_states as ks
    name = next((b.label for b in anim_bars.state_bars(scene, a) if b.index == index), "")
    got = ks.remove(scene, a, index)
    if not got.ok:
        return got.refused, False
    text = f"'{name}' is off the time line"
    if got.changed:
        row, (start, _end) = min(got.changed.items(), key=lambda x: x[1])
        if row < len(a.blocks):
            text += f" · '{_label(scene, a.blocks[row])}' starts at {core.short(start)}"
    text = " · ".join([text, *got.said])
    return text + (rebuild(scene, a) if build else ""), True


def _instant(b) -> bool:
    from . import animation
    return animation.is_instant(b)


def _label(scene, b) -> str:
    from . import animation
    return animation.block_label(b, scene)


def rebuild(scene, a) -> str:
    """After a drop: a built animation is built again at once (the keys follow the bars). Returns what to add to the
    message ("" when it was not built)."""
    from . import animation
    if scene.fresing.anim_baked != a.name:
        return ""
    if animation.hand_moves(scene, a):
        return " · Build & play to carry your own keys along (it asks first)"
    if animation.object_count(scene) > BIG:
        return " · Build & play to see it"
    if not len(a.blocks):                                  # the last step went: nothing left to play
        animation.clear_keys(scene)
        return " · nothing is left to play: the machine is back as it was"
    f = scene.frame_current
    animation.bake(scene, a)
    scene.frame_set(min(max(f, scene.frame_start), scene.frame_end))
    from . import video                                    # task 0851b: the film's one length, cards included
    return f" · built again ({video.film_length(a)[0]:.1f} s)"


def key_under(context, region, x: float, y: float) -> bool:
    """A key diamond of a selected object under a press in the time line's key row (Blender selects it)."""
    from . import animation
    s = anim_bars.scale()
    if y < region.height - (core.TOP + KEY_ROW) * s:
        return False
    view = region.view2d
    for ob in list(getattr(context, "selected_objects", None) or [])[:KEY_OBJECTS]:
        ad = ob.animation_data
        if ad is None or ad.action is None:
            continue
        try:
            bag = animation._bag(ob)
        except Exception:  # noqa: BLE001 - an action without a slot for it
            continue
        if bag is None:
            continue
        for fc in bag.fcurves:
            for k in fc.keyframe_points:
                kx, _ = view.view_to_region(k.co[0], 0, clip=False)
                if abs(kx - x) <= KEY_PX * s:
                    return True
    return False


def _can(context) -> bool:
    sc = context.scene
    if not anim_bars.is_timeline(context.area) or not anim_bars.is_on(sc):
        return False
    a = anim_bars.anim_of(sc)
    return a is not None and len(a.blocks) > 0


LIVE = [0]             # the drag that is going on; another number since the press = an undo or another project ended it


class FRESING_OT_anim_bar_drag(bpy.types.Operator):
    """Drag a step on the time line. Moves: its bar moves it, the right end changes how long it lasts, Shift jumps to
    another step's start or end. States: drag a key in time and the moves round it follow; it lands on half seconds,
    Shift = free; Ctrl + drag puts the same state there again. The small handle at the left plays only that step. Esc
    puts it back; Ctrl+Z undoes it"""

    bl_idname = "fresing.anim_bar_drag"
    bl_label = "Move a step on the time line"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can(context)

    def invoke(self, context, event):
        region = context.region
        if region is None or region.type != "WINDOW":
            return {"PASS_THROUGH"}
        states = anim_bars.is_states(context.scene)
        if event.ctrl and not states:                      # (Moves: Ctrl + click is Blender's, as before)
            return {"PASS_THROUGH"}
        x, y = event.mouse_region_x, event.mouse_region_y
        h = anim_bars.hit_at(region, context.scene, x, y)
        if h is None:
            return {"PASS_THROUGH"}
        a, placed, part, lay, view, bars = h
        ours = part in (core.START, core.END) or part == core.KEY and abs(placed.key - x) <= core.KEY_HIT * lay.scale
        if part != core.SCRUB and not (states and ours) and key_under(context, region, x, y):
            return {"PASS_THROUGH"}                        # (as States a moving part's keys lie under ours: ours first)
        if ACTIVE[0] is not None:                          # another window's drag that lost its release
            finish_scrub(ACTIVE[0].scene)
            if ACTIVE[0] is not None:
                _put_back(ACTIVE[0])
        self.x0, self.pressed, self.timer = x, view.seconds_of_x(x), None
        self.fps = int(a.fps)
        self.area, self.states = context.area.as_pointer(), states
        if placed.bar.index <= core.EXTRA:                 # task 0856g: a label, a card, the music
            from . import film_extras
            self.drag = film_extras.ExtraDrag(context.scene, a, placed, part, self.pressed, view.px_per_s, lay.scale, bars,
                                              anim_bars.rows_now(region, context.scene, a))
        elif states:
            self.drag = KeyDrag(context.scene, a, placed.bar.index, part, self.pressed, view.px_per_s, lay.scale, bars,
                                anim_bars.rows_now(region, context.scene, a))
        else:
            self.drag = Drag(context.scene, a, placed.bar.index, part, view.px_per_s, lay.scale, bars)
        LIVE[0] += 1
        self.live = LIVE[0]
        ACTIVE[0] = self.drag
        anim_bars.STATE.update(busy=placed.bar.index, part=part, area=self.area, mouse=(x, y), frame=None, said="",
                               ghost=None, why="")
        if part == core.SCRUB:
            self._to(context, event)
        if self.drag.problem:
            anim_bars.STATE["said"] = self.drag.problem
        context.window_manager.modal_handler_add(self)
        context.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def _to(self, context, event) -> None:
        """The mouse is where ``event`` has it (a scrolled time line: another moment under the same pixel)."""
        x = event.mouse_region_x
        view = anim_bars.View(context.region, self.fps)
        t = view.seconds_of_x(x)
        st = anim_bars.STATE
        st["mouse"] = (x, event.mouse_region_y)
        if self.drag.part == core.SCRUB:
            f = view.frame_of_x(x)
            if isinstance(self.drag, KeyDrag):
                if self.drag.scrub is not None:
                    self.drag.scrub.request(round(f))
            else:
                self.drag.moved = True
                self.drag.to(x - self.x0, frame=f)
            st["frame"] = context.scene.frame_current
            st["said"] = self.drag.said()
        elif isinstance(self.drag, KeyDrag):
            self.drag.to(t, free=event.shift, copy=event.ctrl)
            st["ghost"] = self.drag.ghost
        else:
            self.drag.to((t - self.pressed) * view.px_per_s, shift=event.shift)
            if self.drag.moved:
                st["said"] = self.drag.said()

    def modal(self, context, event):
        """One event of the drag; whatever goes wrong in it, the drag is over then and nothing of it stays."""
        try:
            return self._modal(context, event)
        except ReferenceError:                             # its scene was removed meanwhile
            self._clear(context)
            return {"CANCELLED", "PASS_THROUGH"}
        except Exception:
            self._clear(context)
            raise

    def _modal(self, context, event):
        area, region = context.area, context.region
        if self.live != LIVE[0]:                           # an undo, another project, a drag in another window: it is over
            self._clear(context)
            return {"CANCELLED", "PASS_THROUGH"}
        if not anim_bars.is_on(context.scene) or anim_bars.is_states(context.scene) != self.states:
            self._cancel(context)                          # switched off, or drawn the other way, meanwhile
            return {"CANCELLED", "PASS_THROUGH"}
        if area is None or region is None or area.as_pointer() != self.area or not anim_bars.is_timeline(area):
            self._cancel(context)
            return {"CANCELLED", "PASS_THROUGH"}
        if event.type == "MOUSEMOVE" or (event.type == "TIMER" and self.timer is not None) or \
                event.type in {"LEFT_CTRL", "RIGHT_CTRL", "LEFT_SHIFT", "RIGHT_SHIFT"}:
            self._scroll(context, event)
            self._to(context, event)
            area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            if self.drag.part != core.SCRUB:
                self._to(context, event)
            return self._end(context)
        if event.type == "LEFTMOUSE" and event.value == "PRESS":       # the release was lost: this press is another one
            self._cancel(context)
            return {"CANCELLED", "PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._cancel(context)
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _scroll(self, context, event) -> None:
        """Near the time line's side the frames move on under the mouse, as long as it is held there."""
        px = core.scroll_px(event.mouse_region_x, context.region.width, self.x0, anim_bars.scale())
        if self.drag.part == core.SCRUB or (self.drag.problem and not event.ctrl) or not px or (
                px < 0 and anim_bars.View(context.region, self.fps).seconds_of_x(0.0) <= -0.5):
            self._no_timer(context)
            return
        if self.timer is None:
            self.timer = context.window_manager.event_timer_add(TICK_S, window=context.window)
        elif event.type == "TIMER":
            bpy.ops.view2d.pan("EXEC_REGION_WIN", deltax=int(round(px)), deltay=0)

    def _no_timer(self, context) -> None:
        if self.timer is not None:
            try:
                context.window_manager.event_timer_remove(self.timer)
            except (ReferenceError, RuntimeError, ValueError):       # its window is gone
                pass
            self.timer = None

    def _end(self, context):
        text, changed = self.drag.finish()
        if text:
            context.scene.fresing.last_message = text
            if self.drag.problem or not changed and self.drag.part != core.SCRUB:
                self.report({"WARNING"}, text)
        self._clear(context)
        return {"FINISHED", "PASS_THROUGH"} if changed else {"CANCELLED", "PASS_THROUGH"}

    def _cancel(self, context) -> None:
        self.drag.cancel()
        self._clear(context)

    def cancel(self, context) -> None:
        """Blender ends it itself (its window closes)."""
        if self.live == LIVE[0]:
            self._cancel(context)

    def _clear(self, context) -> None:
        self._no_timer(context)
        if self.live != LIVE[0] and ACTIVE[0] is not None:     # what is held now is another window's
            return
        if ACTIVE[0] is not None and ACTIVE[0].scrub is not None:
            ACTIVE[0].scrub._unmute()                      # also when a modal event raised an exception
        ACTIVE[0] = None
        anim_bars.STATE.update(busy=None, part=None, frame=None, said="", ghost=None, hover=None, why="")
        anim_bars.redraw_timelines()
        for ar in context.screen.areas if context.screen is not None else ():
            if ar.type == "VIEW_3D":
                ar.tag_redraw()


class FRESING_OT_anim_bar_remove(bpy.types.Operator):
    """Takes the step under the mouse off the time line (X or Delete); the next move on its track starts where this one
    started. A card or the music is switched off, a label shows all the time again. Ctrl+Z brings it back"""

    bl_idname = "fresing.anim_bar_remove"
    bl_label = "Take a step off the time line"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    index: bpy.props.IntProperty(name="Step", default=-1, options={"HIDDEN", "SKIP_SAVE"},
                                 description="The step's row in the list of 6 Animation")

    @classmethod
    def poll(cls, context):
        return _can(context)

    def invoke(self, context, event):
        region = context.region
        h = anim_bars.hit_at(region, context.scene, event.mouse_region_x, event.mouse_region_y) \
            if region is not None and region.type == "WINDOW" else None
        if h is None:
            return {"PASS_THROUGH"}                        # not over a step: Blender's own X (its keys)
        self.index = h[1].bar.index
        return self.execute(context)

    def execute(self, context):
        scene = context.scene
        a = anim_bars.anim_of(scene)
        if self.index <= core.EXTRA:                       # task 0856g: a label, a card, the music
            from . import film_extras
            gone, text = film_extras.take_off(scene, a, self.index)
        elif not 0 <= self.index < len(a.blocks):
            return {"CANCELLED"}
        else:
            text, gone = remove_step(scene, a, self.index)
        scene.fresing.last_message = text
        self.report({"INFO"} if gone else {"WARNING"}, text)
        anim_bars.STATE.update(hover=None, part=None, why="")
        anim_bars.redraw_timelines()
        return {"FINISHED"} if gone else {"CANCELLED"}


class FRESING_OT_anim_bar_hover(bpy.types.Operator):
    """Shows a step's name, start and length while the mouse is over its bar on the time line"""

    bl_idname = "fresing.anim_bar_hover"
    bl_label = "Step bar under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        st = anim_bars.STATE
        return st["busy"] is None and (st["hover"] is not None or anim_bars.is_timeline(context.area))

    def invoke(self, context, event):
        st = anim_bars.STATE
        area, region = context.area, context.region
        new = None
        if (anim_bars.is_timeline(area) and region is not None and region.type == "WINDOW"
                and _can(context)):
            x, y = event.mouse_x - region.x, event.mouse_y - region.y
            h = anim_bars.hit_at(region, context.scene, x, y)
            if h is not None:
                new = (h[1].bar.index, h[2])
                st["mouse"] = (x, y)
                if h[3].states and (st["hover"], st["part"]) != new:
                    st["why"] = _hover_why(context.scene, h[0], *new)
        old = (st["hover"], st["part"]) if st["hover"] is not None else None
        here = area.as_pointer() if area is not None else 0
        if new is None and old is None:
            return {"PASS_THROUGH"}
        win = context.window
        if new != old or (new is not None and st["area"] != here):
            if new is None:
                st.update(hover=None, part=None, why="")
                if win is not None:
                    win.cursor_set("DEFAULT")
            else:
                st.update(hover=new[0], part=new[1], area=here)
                if win is not None:
                    win.cursor_set({core.BODY: "HAND", core.KEY: "HAND", core.END: "MOVE_X", core.START: "MOVE_X",
                                    core.SCRUB: "SCROLL_X"}[new[1]])
            anim_bars.redraw_timelines()
        elif new is not None and area is not None:
            area.tag_redraw()                                 # the hover line follows the mouse
        return {"PASS_THROUGH"}


def _hover_why(scene, a, index: int, part: str) -> str:
    """Beside a step's name while the mouse is over it: why it cannot be dragged, else what a drag does to its rules."""
    if index <= core.EXTRA:
        from . import film_extras
        got = film_extras.what_is(scene, a, index)
        return film_extras.how(got[0]) if got is not None else ""
    if part == core.SCRUB:
        return ""
    b = a.blocks[index]
    if part == core.END and b.kind in core.FIXED_LENGTH:
        return core.FIXED_LENGTH[b.kind]
    return cannot(scene, a, index) or rule_words(b)


ACTIVE = [None]        # the ``Drag`` / ``KeyDrag`` that is going on


def finish_scrub(scene) -> None:
    """Another window takes over or locks this project. Finish while its scene is still editable."""
    d = ACTIVE[0]
    if d is not None and d.scrub is not None and d.scene == scene:
        _ended()
        d.scrub.end()


@bpy.app.handlers.persistent
def _before(*_args) -> None:
    """Just before an undo, a redo or another project (from another window): what the drag changed for a moment goes
    back, so that the project in memory is its last undo step again (Blender's undo counts on that)."""
    if ACTIVE[0] is not None:
        _put_back(ACTIVE[0])


def _put_back(d) -> None:
    """The drag ``d`` is over without its release: what it changed for a moment goes back."""
    ACTIVE[0] = None
    try:
        if d.scrub is not None:
            d.scrub._unmute()
        elif isinstance(d, Drag):
            d.cancel()
    except (ReferenceError, AttributeError):               # (it is gone already)
        pass


@bpy.app.handlers.persistent
def _ended(*_args) -> None:
    """An undo, a redo or another project: a drag that is going on is over, nothing of it is written."""
    LIVE[0] += 1
    ACTIVE[0] = None
    anim_bars.forget()


CLASSES = (FRESING_OT_anim_bar_drag, FRESING_OT_anim_bar_remove, FRESING_OT_anim_bar_hover)
_KEYMAPS: list = []
_HANDLERS = (*((n, _before) for n in ("undo_pre", "redo_pre", "load_pre")),
             *((n, _ended) for n in ("undo_post", "redo_post", "load_post")))


def register() -> None:
    """The press on a bar and X / Delete first in "Dopesheet" and "Markers" (before Blender's own); the hover in
    "Window"."""
    for name, fn in _HANDLERS:
        those = getattr(bpy.app.handlers, name)
        if fn not in those:
            those.append(fn)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    # A built film has a marker per step, and Blender asks "Markers" first in the lower ~40 px of the time line, where the
    # second row lies: ours stand there too, and pass on what is not over a step.
    for name, space in (("Dopesheet", "DOPESHEET_EDITOR"), ("Markers", "EMPTY")):
        km = kc.keymaps.new(name=name, space_type=space)
        for ctrl, shift in ((False, False), (True, False), (False, True), (True, True)):
            _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_anim_bar_drag.bl_idname, "LEFTMOUSE", "PRESS",
                                                     ctrl=ctrl, shift=shift, head=True)))
        for key in ("X", "DEL"):
            _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_anim_bar_remove.bl_idname, key, "PRESS", head=True)))
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_anim_bar_hover.bl_idname, "MOUSEMOVE", "ANY")))


def unregister() -> None:
    for name, fn in _HANDLERS:
        those = getattr(bpy.app.handlers, name)
        if fn in those:
            those.remove(fn)
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
