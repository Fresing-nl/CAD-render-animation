"""Film length (task 0852m): one number for the whole lift. The app spreads it over the proposed steps; no crane joint goes
faster than the crane can (its Real speed where that is known, else the usual ones), so a film can be too short – then it
gets the shortest that goes, and the panel says so."""

from __future__ import annotations

import math

import bpy
from bpy.props import FloatProperty

from ..core import lifting_path as P

OLD = "The lift was proposed before Film length was there: Propose again first."


def _changed(self, context) -> None:
    from . import lifting
    retime(self.id_data)
    L = lifting.plan(self.id_data)
    if L.message.startswith(("Lift path: ", "Film length: ")):         # its seconds are the old ones
        L.message = f"Film length: {state(self.id_data)[0]}"


SCENE_PROPS = {
    "lift_film_s": FloatProperty(
        name="Film length", default=0.0, min=0.0, soft_max=300.0, step=100, precision=0, unit="TIME_ABSOLUTE",
        update=_changed,
        description="How long the film of the lift lasts, from the slack slings at the start to the end. The app makes every "
                    "step longer or shorter to fit, but never drives the crane faster than it can: too short a length "
                    "gives the shortest film that goes. 0 = the app's own length. It replaces step times you changed "
                    "yourself in 6 Animation"),
}


def _steps(anim) -> list:
    """[[blocks that run together]] of the lift, in order."""
    out: dict = {}
    for b in anim.blocks:
        out.setdefault(round(b.start, 3), []).append(b)
    return [out[t] for t in sorted(out)]


def numbers(anim) -> tuple | None:
    """(the film as proposed, the shortest that goes, as it is now), s, with the still end; None: proposed before this."""
    st = _steps(anim)
    if not st or any(b.lift_base <= 0.0 for bs in st for b in bs):
        return None
    tail = float(anim.tail)                                # (task 0962: the one film length, Propose says it too)
    return (sum(max(b.lift_base for b in bs) for bs in st) + tail, sum(max(b.lift_least for b in bs) for bs in st) + tail,
            sum(max(b.duration for b in bs) for bs in st) + tail)


def retime(scene) -> str:
    """The proposed lift's steps get the film's length; what is wrong in words ('': nothing)."""
    from . import lifting_path as LP
    a = LP.path_anim(scene)
    if not LP.is_proposed(a):
        return ""
    if numbers(a) is None:
        return OLD
    st = _steps(a)
    want = float(scene.fresing.lift_film_s)
    base = [max(b.lift_base for b in bs) for bs in st]
    least = [max(b.lift_least for b in bs) for bs in st]
    secs, _ok = P.spread(base, least, max(want - float(a.tail), 1e-3) if want > 0.0 else 0.0)
    from . import animation
    t, fps = 0.0, animation.fps_of(a)
    for bs, s in zip(st, secs):
        s = P.whole(t, math.ceil(s * 100.0 - 1e-6) / 100.0, fps)
        for b in bs:
            if abs(b.start - t) > 1e-4:
                b.start = t
            if abs(b.duration - s) > 1e-4:
                b.duration = s
        t = round(t + s, 2)
    return state(scene)[0] if state(scene)[1] else ""


def state(scene) -> tuple:
    """(what the line under Film length says, is it a warning?)."""
    from . import lifting_path as LP
    a = LP.path_anim(scene)
    want = float(scene.fresing.lift_film_s)
    if a is None:
        return "For the lift you propose next.", False
    if not LP.is_proposed(a):
        return "For a proposed lift; yours has its own times.", False
    n = numbers(a)
    if n is None:
        return ("Propose again to use it.", want > 0.0)
    own, least, now = n
    if want > 0.0 and want < least - 0.1:
        return f"Too short for the crane: {math.ceil(least - 0.05):.0f} s is the shortest.", True
    if want <= 0.0:
        return f"0 = the app's own: {now:.0f} s now.", False
    return f"{now:.0f} s now; the shortest is {math.ceil(least - 0.05):.0f} s.", False
