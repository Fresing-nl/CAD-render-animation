"""What is in a film but is no step (task 0856g): labels shown during one step, picture cards, the title and the end card,
the music – switched on and put at a moment by the list "Add to the animation", drawn on the time line under the steps
(States) and dragged there.

    bars(scene, anim, steps)          them as ``core/anim_bars.Bar``s (``index`` from ``EXTRA`` down, ``what_is`` says which)
    put_label / put_card / put_title / put_end / put_music (scene, anim, …)   -> (ok, words)
    take_off(scene, anim, index)      X on the time line: switched off (a label: shown all the time again)
    ExtraDrag                         one drag of one of them, driven as ``ops_anim_bars.KeyDrag``

Nothing new is saved: a card's Starts at and Seconds, the cards' seconds, the music's Starts at and a label's Only during
step are the settings of 6 Animation and 5 Scene & Render > Labels. Times here are seconds of the ANIMATION: the title
card lies before 0 s, the end card after the end, and the music's own start – counted from the start of the video, its title
card included – is moved by the title's length. Cards and music are only in MP4 videos; so is that shift.
"""

from __future__ import annotations

import os
import time

from ..core import anim_bars as core
from ..core import brand
from ..core import key_states as KS
from . import anim_bars, animation, build, ops_anim_bars

LABEL, CARD, TITLE, ENDCARD, MUSIC = "LABEL", "CARD", "TITLE", "ENDCARD", "MUSIC"
SHORTEST = {CARD: 0.2, TITLE: 0.5, ENDCARD: 0.5}
FRESH_S = 0.5
_KEPT = {"key": None, "at": 0.0, "bars": None, "what": None}
_LENGTHS: dict = {}                # (file, its size, its date) -> s


def _mp4(anim) -> bool:
    return anim.video == "MP4"


def lead_in(anim) -> float:
    """How long the video runs before the animation starts (its title card), s."""
    if not _mp4(anim) or not anim.fin_title_on:
        return 0.0
    fps = animation.fps_of(anim)
    return brand.seconds_to_frames(anim.fin_title_seconds, fps) / fps


def music_length(anim) -> float:
    """How long the sound file is (s), 0 = not known: read once per file."""
    from . import video
    path = video.music_path(anim)
    if not path:
        return 0.0
    try:
        st = os.stat(path)
    except OSError:
        return 0.0
    key = (path, st.st_size, st.st_mtime)
    if key not in _LENGTHS:
        try:
            import aud
            sound = aud.Sound(path)
            _LENGTHS[key] = max(0.0, sound.length / sound.specs[0])
        except Exception:  # noqa: BLE001 - a file the sound library cannot measure: it plays to the end of the film
            _LENGTHS[key] = 0.0
    return _LENGTHS[key]


def _music_span(anim, end: float) -> tuple[float, float]:
    """The end of the video and the full track length, before the time line clips the bar."""
    return end + (anim.fin_end_seconds if anim.fin_end_on else 0.0), music_length(anim)


def _music_duration(start: float, last: float, length: float) -> float:
    return max(0.0, min(last - start, length) if length else last - start)


def _text(callout) -> str:
    return " ".join(callout.text.replace("\\n", " ").split()) or "Label"


def _step_of(anim, callout):
    """The row of the step a label is tied to, or None (``callouts.window_for``'s rule)."""
    name = callout.step.strip()
    return next((i for i, b in enumerate(anim.blocks) if b.enabled and b.name.strip() == name), None) if name else None


def bars(scene, anim, steps: list) -> list:
    """Everything of ``anim`` that is no step, in the order of its rows. ``steps``: the steps' bars."""
    s = scene.fresing
    key = (anim.as_pointer(), id(steps), len(steps), anim.video, anim.fin_title_on, anim.fin_title_seconds, anim.fin_end_on,
           anim.fin_end_seconds, anim.tail, anim.music_on, anim.music_start, anim.music_file,
           tuple((c.enabled, c.name, c.start, c.duration) for c in anim.cards),
           tuple((c.enabled, c.text, c.step) for c in s.callouts) if s.callouts_on else ())
    now = time.monotonic()
    if _KEPT["key"] != key or now - _KEPT["at"] > FRESH_S:
        _KEPT.update(zip(("bars", "what"), _bars(scene, anim, steps)), key=key, at=now)
    return _KEPT["bars"]


def _bars(scene, anim, steps: list) -> tuple[list, list]:
    from . import video
    s, out, what = scene.fresing, [], []

    def add(kind: str, label: str, start: float, length: float, which: int = 0, grips: tuple = ()) -> None:
        out.append(core.Bar(index=core.EXTRA - len(out), start=start, duration=max(0.0, length), label=label, kind=kind,
                            grips=grips))
        what.append((kind, which))

    end = animation.length_seconds(anim)
    if _mp4(anim):
        if anim.fin_title_on:
            add(TITLE, "Title card", -anim.fin_title_seconds, anim.fin_title_seconds, grips=(core.START,))
        for i, c in enumerate(anim.cards):
            if c.enabled:
                add(CARD, video.card_name(c), c.start, c.duration, i, (core.END,))
        if anim.fin_end_on:
            add(ENDCARD, "End card", end, anim.fin_end_seconds, grips=(core.END,))
    if s.callouts_on:
        times = {b.index: b for b in steps}
        for i, c in enumerate(s.callouts):
            row = _step_of(anim, c) if c.enabled and c.step else None
            if row in times:
                b = times[row]
                add(LABEL, _text(c), b.start, max(b.end - b.start, 0.5), i)
    if _mp4(anim) and anim.music_on and video.music_path(anim):
        start = anim.music_start - lead_in(anim)
        duration = _music_duration(start, *_music_span(anim, end))
        if duration:
            add(MUSIC, "Music", start, duration)
    return out, what


def what_is(scene, anim, index: int) -> tuple | None:
    """(kind, which one) of the bar with this ``index``, as last drawn."""
    n = core.EXTRA - index
    return _KEPT["what"][n] if _KEPT["what"] is not None and 0 <= n < len(_KEPT["what"]) else None


def _at(t: float) -> str:
    return core.short(t) if t > -0.005 else f"{core.short(-t)} before the film"


def words(anim, bar) -> str:
    """The hover line."""
    if bar.kind == LABEL:
        return f"Label “{bar.label}” · {core.short(bar.start)} – {core.short(bar.end)}, during one step"
    if bar.kind == TITLE:
        return f"Title card · {core.short(bar.duration)} before the film"
    if bar.kind == ENDCARD:
        return f"End card · {core.short(bar.duration)} after the film"
    if bar.kind == MUSIC:
        return f"Music from {_at(bar.start)}"
    return f"{bar.label} · {core.short(bar.start)} – {core.short(bar.end)} · {core.short(bar.duration)}"


HOW = {LABEL: "drag it to another step", CARD: "drag it in time, its right end for how long", MUSIC: "drag it to where it starts",
       TITLE: "drag its left end for how long", ENDCARD: "drag its right end for how long"}


def how(kind: str) -> str:
    return f"{HOW[kind]}; X {'shows it all the time again' if kind == LABEL else 'switches it off'}"


# ---------------------------------------------------------------------------
# putting them there
# ---------------------------------------------------------------------------

def _only_mp4(anim) -> str:
    from ..core.places import where
    return "" if _mp4(anim) else f" · only in MP4 videos: Save as in {where('FRESING_PT_animation')}"


def _moment(anim, t: float) -> float:
    fps = animation.fps_of(anim)
    return KS.seconds_of(KS.nearest_frame(max(0.0, t), fps), fps)


def put_card(scene, anim, which: int, t: float) -> tuple[bool, str]:
    from . import video
    if not 0 <= which < len(anim.cards):
        return False, "That picture is not in the animation any more"
    c = anim.cards[which]
    if not video._cards_of_one(c):
        return False, f"'{video.card_name(c)}' cannot be read: pick its picture again"
    c.start, c.enabled = _moment(anim, t), True
    anim.cards_index = which
    return True, f"{video.card_name(c)} from {core.short(c.start)} · {core.short(c.duration)}{_only_mp4(anim)}"


def put_title(scene, anim, on: bool = True) -> tuple[bool, str]:
    anim.fin_title_on = on
    return True, (f"Title card on: {core.short(anim.fin_title_seconds)} before the film{_only_mp4(anim)}" if on else
                  "Title card off")


def put_end(scene, anim, on: bool = True) -> tuple[bool, str]:
    anim.fin_end_on = on
    return True, (f"End card on: {core.short(anim.fin_end_seconds)} after the film{_only_mp4(anim)}" if on else "End card off")


def put_music(scene, anim, t: float, on: bool = True) -> tuple[bool, str]:
    from . import video
    if not on:
        anim.music_on = False
        return True, "Music off"
    if not video.music_path(anim):
        return False, "The sound file cannot be read: pick it again"
    anim.music_on = True
    anim.music_start = _moment(anim, t) + lead_in(anim)
    return True, f"Music from {core.short(_moment(anim, t))}{_only_mp4(anim)}"


def step_at(anim, t: float, prefer: int = -1) -> int | None:
    """The step that is at work at ``t``: ``prefer`` when it is, else the one that began last (of two the shorter)."""
    those = []
    for i, (b, x) in enumerate(zip(anim.blocks, animation.step_times_of(anim))):
        end = x.start + (0.0 if animation.is_instant(b) else x.duration)
        if b.enabled and x.start - 1e-4 <= t <= max(end, x.start + 0.5) + 1e-4:
            those.append((i != prefer, animation.is_instant(b), t >= end - 1e-4, -x.start, x.duration, i))
    return min(those)[-1] if those else None


def _named(scene, anim, row: int) -> tuple[str, str]:
    """(the step's Label, why it cannot have a label of its own). A step without a Label gets one: a label finds its
    step by it."""
    b = anim.blocks[row]
    name = b.name.strip()
    if name:
        first = next(i for i, x in enumerate(anim.blocks) if x.enabled and x.name.strip() == name)
        return (name, "") if first == row else \
            ("", f"Two steps have the Label “{name}”: give this one another first (Label in the step's box)")
    names = {x.name.strip() for x in anim.blocks}
    base = anim_bars.state_name(b, animation.block_label(b, scene))
    n, name = 2, base
    while name in names:
        n, name = n + 1, f"{base} {n}"
    b.name = name
    return name, ""


def put_label(scene, anim, which: int, t: float, always: bool = False, row: int | None = None) -> tuple[bool, str]:
    """A label only during the step at ``t`` (``row``: that one); ``always``: shown all the time again."""
    s = scene.fresing
    if not 0 <= which < len(s.callouts):
        return False, "That label is not in the project any more"
    c = s.callouts[which]
    text = f"“{_text(c)}”"
    if always:
        c.step = ""
        return True, f"{text} shows all the time"
    row = step_at(anim, t, anim.blocks_index) if row is None else row
    if row is None:
        return False, f"No step is at work at {core.short(_moment(anim, t))}: a label shows during one step. Put a pose or a " \
                      "camera there first"
    had = anim.blocks[row].name.strip()
    name, why = _named(scene, anim, row)
    if why:
        return False, why
    c.step, c.enabled, s.callouts_on = name, True, True
    said = f"{text} shows only during “{name}”"
    if not had and anim.fin_captions:
        said += " · that step has a Label now: it is a caption too"
    return True, said


def take_off(scene, anim, index: int) -> tuple[bool, str]:
    got = what_is(scene, anim, index)
    if got is None:
        return False, "That is gone"
    kind, which = got
    if kind == LABEL:
        return put_label(scene, anim, which, 0.0, always=True)
    if kind == TITLE:
        return put_title(scene, anim, False)
    if kind == ENDCARD:
        return put_end(scene, anim, False)
    if kind == MUSIC:
        return put_music(scene, anim, 0.0, False)
    if not 0 <= which < len(anim.cards):
        return False, "That is gone"
    anim.cards[which].enabled = False
    return True, f"{_KEPT['bars'][core.EXTRA - index].label} is off: On in the list of Pictures brings it back"


# ---------------------------------------------------------------------------
# a drag
# ---------------------------------------------------------------------------

class ExtraDrag(ops_anim_bars.KeyDrag):
    """One press on a bar that is no step until its release. Nothing is written before ``finish``."""

    def __init__(self, scene, a, placed, part: str, pressed: float, px_per_s: float, scale: float = 1.0, steps=None,
                 rows: dict | None = None):
        self.scene, self.anim, self.index, self.part = scene, a.name, placed.bar.index, part
        self.pressed, self.px_per_s, self.scale, self.fps = pressed, px_per_s or 1.0, scale, int(a.fps)
        self.bars, self.rows, self.bar = steps, rows, placed.bar
        self.extras = list(bars(scene, a, steps))
        self.kind, self.which = what_is(scene, a, self.index)
        if self.kind == MUSIC:
            self.music = _music_span(a, animation.length_seconds(a))
        self.sign = self._sign(a)
        self.moved, self.copy = False, False
        self.ghost = self.result = self.scrub = None
        self.at = self.want = self.bar.end if part == core.END else self.bar.start
        self.row = None                                    # a label: the step it is held over
        self.problem = ""
        if part == core.BODY and self.kind in (TITLE, ENDCARD):
            self.problem = f"{words(a, self.bar)}: {HOW[self.kind]}"

    def _sign(self, a) -> tuple:
        s = self.scene.fresing
        return (anim_bars._key(a)[1:], len(a.cards), len(s.callouts), a.fin_title_on, a.fin_title_seconds, a.fin_end_on,
                a.fin_end_seconds, a.music_on, a.music_start, tuple((c.start, c.duration, c.enabled) for c in a.cards))

    @property
    def animation(self):
        a = self.scene.fresing.animations.get(self.anim)
        return a if a is not None and self._sign(a) == self.sign else None

    def to(self, seconds: float, free: bool = False, copy: bool = False) -> None:
        if self.problem or (not self.moved and abs(seconds - self.pressed) * self.px_per_s < 3 * self.scale):
            return
        a = self.animation
        if a is None:
            return
        self.moved = True
        if self.kind == LABEL:
            self._over(a, seconds)
            return
        b, want = self.bar, self.at + seconds - self.pressed
        off = lead_in(a) if self.kind == MUSIC else 0.0
        ends = core.ends_of([*self.bars, *(x for x in self.extras if x.index != self.index)])
        head = (self.scene.frame_current - 1) / self.fps
        if self.kind == TITLE:                             # (its length grows to the left)
            want = -max(SHORTEST[TITLE], core.snap_key(-want, [], None, self.fps, self.px_per_s, self.scale, free))
            start, length = want, -want
        else:
            want = core.snap_key(want + off, [t + off for t in ends], head + off, self.fps, self.px_per_s, self.scale,
                                 free) - off
            start, length = b.start, b.duration
            if self.part == core.END:
                length = max(SHORTEST[self.kind], want - b.start)
                want = b.start + length
            else:
                start = want
                if self.kind == MUSIC:
                    length = _music_duration(start, *self.music)
        self.want = want
        now = core.replace(b, start=start, duration=length)
        self._show(now, want, words(a, now))

    def _over(self, a, seconds: float) -> None:
        self.row = step_at(a, max(0.0, seconds), -1)
        b = next((x for x in self.bars if x.index == self.row), None)
        if b is None:
            self.want = max(0.0, seconds)
            self._show(self.bar, self.want, "No step is at work there: a label shows during one step", False)
            return
        self.want = b.start
        self._show(core.replace(self.bar, start=b.start, duration=max(b.end - b.start, 0.5)), b.start,
                   f"“{self.bar.label}” only during {b.label}")

    def _show(self, now, at: float, text: str, ok: bool = True) -> None:
        self.ghost = anim_bars.Ghost(self.bars, self.index, at, text, ok, self.rows)
        self.ghost.extras = [now if x.index == self.index else x for x in self.extras
                             if x.index != self.index or now.duration > 0]
        self.now = now

    def said(self) -> str:
        return self.problem or (self.ghost.words if self.ghost is not None else "")

    def finish(self, build: bool = True) -> tuple[str, bool]:
        """Released: (the message, whether anything to undo changed). The built animation stays good: its keys do not
        depend on any of these."""
        if self.problem or not self.moved:
            return self.problem, False
        a = self.animation
        if a is None:
            return ops_anim_bars.GONE, False
        if self.kind == LABEL:
            if self.row is None:
                return self.said(), False
            if self.row == _step_of(a, self.scene.fresing.callouts[self.which]):
                return "", False
            ok, text = put_label(self.scene, a, self.which, 0.0, row=self.row)
            return text, ok
        n = self.now
        if abs(n.start - self.bar.start) < 1e-4 and abs(n.duration - self.bar.duration) < 1e-4:
            return "", False
        if self.kind == CARD:
            c = a.cards[self.which]
            c.start, c.duration = n.start, n.duration
            a.cards_index = self.which
        elif self.kind == TITLE:
            a.fin_title_seconds = n.duration
        elif self.kind == ENDCARD:
            a.fin_end_seconds = n.duration
        else:
            a.music_start = max(0.0, n.start + lead_in(a))
        return words(a, n), True

    def cancel(self) -> None:
        self.ghost = None


def label_text(scene, i: int) -> str:
    """A label's words for the list: two that say the same are told apart by their part."""
    c = scene.fresing.callouts[i]
    text = _text(c)
    if sum(_text(x) == text for x in scene.fresing.callouts) > 1 and c.part is not None:
        text += f" ({c.part.get(build.PROP_NAME, c.part.name)})"
    return text
