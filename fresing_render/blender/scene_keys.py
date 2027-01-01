"""A saved scene and a visibility set on the time line (task 0856g): what each comes down to in ordinary steps.

    scene_keys.put_scene(scene, anim, "Assembly", 4.0)       -> (ok, words)
    scene_keys.put_visibility(scene, anim, "No cover", 4.0)  -> (ok, words)      "" = everything shown

**A saved scene** arrives as its pose, exploded view, camera, what is shown, weather and what the vessel does – all at
one moment: every drop is tried first (``key_states.preview_all``), then all are written, or none. At the film's first
frame it becomes the start scene instead (``FRAnimation.start_shot``): that one holds everything. What a film has only
once – the paint scheme, the light and the background, the sea, the cuts – cannot change on the way: it is named when it
differs from the film's.

**A visibility set** is Show / Hide steps (or fades) for what differs from what is shown at that moment, as few as can
do it: a sub-assembly, then what is not like the rest of it. What is shown = the start scene (or the model as it is now)
and every Show, Hide and full Fade before it.

Nothing new is saved: ordinary steps, and an ordinary pose when the scene holds one of its own (named after the scene; one
that is the same is used again). No undo step of its own: the button's.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..core import key_states as core
from ..core.surroundings import SEA_KINDS
from ..core.words import plural
from . import animation, build, key_states as ks, logic, states

MOST = 30                    # Show / Hide steps of one click: above it the list is no longer to be read
ELSEWHERE = ("weather", "vessel_work", "props_visible", "operator_visible")
SEA = ("sea_state", "water_level", "sea_foam", "sea_moving")
PLACE = ("use_date", "day", "latitude", "north", "real_sun", "real_lat", "real_lon", "real_day", "real_month", "real_year")


def _data(text: str) -> dict:
    try:
        got = json.loads(text or "{}")
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def _start(scene, anim):
    """The film's start scene, or None: it starts as the model is now."""
    return scene.fresing.shots.get(anim.start_shot) if anim.start_shot else None


def _world(scene, anim) -> dict:
    """The surroundings the film has: its start scene's, else today's."""
    shot = _start(scene, anim)
    return (_data(shot.world) if shot is not None else {}) or _data(states.settings_json(scene.fresing, states.WORLD_KEYS))


# ---------------------------------------------------------------------------
# what is shown at a moment
# ---------------------------------------------------------------------------

@dataclass
class Seen:
    """The parts as the film shows them at one moment (names of objects)."""
    hidden: set = field(default_factory=set)       # not to be seen
    faded: set = field(default_factory=set)        # … because a Fade out took them away: only a Fade in brings them back
    was_shown: set = field(default_factory=set)    # seen at some moment before, never faded


class Model:
    """The tree of the model, walked once per click."""

    def __init__(self, scene):
        self.tree = logic.Tree(scene)
        self.uids = states.by_uid(scene)
        obs = [o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS]
        self.tops = [o for o in obs if build.logical_parent(o) is None]
        self.parts = {o.name for o in obs if o.get(build.PROP_KIND) == "part" and not o.get(build.PROP_EXCLUDED)}
        self._under: dict = {}

    def under(self, ob) -> set:
        """The parts of ``ob`` (itself too)."""
        got = self._under.get(ob.name)
        if got is None:
            got = self._under[ob.name] = {o.name for o in (ob, *self.tree.descendants(ob))} & self.parts
        return got

    def of(self, obs) -> set:
        out: set = set()
        for ob in obs:
            out |= self.under(ob)
        return out


def _flagged(scene) -> list:
    return [o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS and logic.is_hidden(o)]


def _set_of(scene, shot):
    """The visibility a saved scene holds, None = it leaves things as they are."""
    if shot.visibility == states.CURRENT:
        return shot.own_visibility
    return scene.fresing.visibility_sets.get(shot.visibility) if shot.visibility else None


def seen_at(scene, anim, t: float, model: Model) -> Seen:
    """What the film shows at ``t`` (what happens at that very frame counts)."""
    shot = _start(scene, anim)
    vis = _set_of(scene, shot) if shot is not None else None
    out = Seen(model.of(states.hidden_objects(scene, vis) if vis is not None else _flagged(scene)))
    out.was_shown = model.parts - out.hidden
    fps = animation.fps_of(anim)
    frame = core.nearest_frame(t, fps)
    todo = []
    for i, (b, s) in enumerate(zip(anim.blocks, animation.step_times_of(anim))):
        if not b.enabled or b.kind not in ("SHOW", "HIDE", "FADE_OUT", "FADE_IN"):
            continue
        at = core.frame_of(s.start + (s.duration if b.kind == "FADE_OUT" else 0.0), fps)
        if at <= frame:
            todo.append((s.start, i, b))
    for _start_s, _i, b in sorted(todo, key=lambda x: x[:2]):
        ob = model.uids.get(b.target_uid)
        if ob is None:
            continue
        parts = model.under(ob)
        if b.kind in ("SHOW", "FADE_IN"):
            out.hidden -= parts
            if b.kind == "FADE_IN":
                out.faded -= parts
            out.was_shown |= parts
        elif b.kind == "HIDE":
            out.hidden |= parts
        elif not b.fade_xray and b.fade_stop < 0.5:            # (a ghost or X-ray stays to be seen)
            out.hidden |= parts
            out.faded |= parts
    out.hidden |= out.faded
    return out


def _whole(model: Model, want: set) -> list:
    """The highest sub-assemblies and parts that hold nothing but ``want``."""
    out, todo = [], list(reversed(model.tops))
    while todo:
        ob = todo.pop()
        mine = model.under(ob)
        if not mine & want:
            continue
        if mine <= want:
            out.append(ob)
        else:
            todo.extend(reversed(model.tree.children(ob)))
    return out


def _fewest(model: Model, now: set, want: set, free: set) -> list:
    """[(object, hide)] in their order: the fewest Show / Hide steps from ``now`` hidden to ``want`` hidden. A step counts
    for all that is in a sub-assembly, a later one for a part of it changes that again. ``free``: parts it does not matter
    for."""
    order, todo = [], list(model.tops)
    while todo:
        ob = todo.pop()
        if model.under(ob):
            order.append(ob)
            todo.extend(model.tree.children(ob))
    cost: dict = {}                                    # name -> [steps needed when nothing / Show / Hide came from above]
    best: dict = {}                                    # … and what this one gets then: None / False (show) / True (hide)
    kids = {ob.name: [c for c in model.tree.children(ob) if model.under(c)] for ob in order}
    for ob in reversed(order):
        n = ob.name
        base = [sum(cost[c.name][k] for c in kids[n]) for k in range(3)]
        if n in model.parts and n not in free:
            hide = n in want
            base = [base[0] + ((n in now) != hide), base[1] + hide, base[2] + (not hide)]
        own = 1 if base[1] <= base[2] else 2
        cost[n], best[n] = [], []
        for k in range(3):
            step = 1 + base[own]
            take = step <= base[k] and base[k] > 0
            cost[n].append(step if take else base[k])
            best[n].append(own if take else 0)
    out = []
    todo = [(ob, 0) for ob in reversed(model.tops) if ob.name in cost]
    while todo:
        ob, k = todo.pop()
        own = best[ob.name][k]
        if own:
            out.append((ob, own == 2))
        todo.extend((c, own or k) for c in reversed(kids[ob.name]))
    return out


def visibility_things(scene, anim, vis, t: float, fade: bool = False) -> tuple[list, str]:
    """(the steps that make the film show ``vis`` – None: everything – at ``t``, why not ("" = it can)). [] = it is so
    already."""
    model = Model(scene)
    seen = seen_at(scene, anim, t, model)
    want = model.of(states.hidden_objects(scene, vis)) if vis is not None else set()
    back = seen.faded - want                                   # (a Show would leave them see-through)
    fades = [ks.fade(ob, out=False) for ob in _whole(model, back)]
    now, free = set(seen.hidden), set(back)
    if fade:
        # (a Fade in keeps its part hidden from the film's start on: only for what was not seen before)
        for out, those in ((False, now - want - back - seen.was_shown), (True, want - now)):
            fades += [ks.fade(ob, out=out) for ob in _whole(model, those)]
            free |= those
        plain = [(ob, hide) for hide, those in ((False, now - want), (True, want - now)) for ob in _whole(model, those - free)]
    else:
        plain = _fewest(model, now, want, free)
    things = [ks.show(ob, hide) for ob, hide in plain] + fades
    if len(things) > MOST:
        return [], (f"That takes {len(things)} Show and Hide steps: too many for one click ({MOST}). Hide whole "
                    "sub-assemblies in the visibility set")
    return things, ""


def put_visibility(scene, anim, name: str, t: float, fade: bool = False) -> tuple[bool, str]:
    vis = scene.fresing.visibility_sets.get(name) if name else None
    if name and vis is None:
        return False, f"'{name}' is not in the project any more"
    title = f"'{name}'" if name else "Everything"
    things, why = visibility_things(scene, anim, vis, t, fade)
    if why:
        return False, why
    if not things:
        return False, f"{title} is what the film shows at that moment already" if name else \
            "The film shows everything at that moment already"
    why = ks.preview_all(scene, anim, things, t)
    if why:
        return False, why
    got = ks.drop_all(scene, anim, things, t)
    if not got[-1].ok:
        return False, _half(got)
    fps = animation.fps_of(anim)
    at = _s(core.seconds_of(core.nearest_frame(t, fps), fps))
    return True, f"{title if name else 'Everything shown'} at {at} · {_steps_words(things)}"


def _steps_words(things) -> str:
    n = {}
    for x in things:
        n[x.kind] = n.get(x.kind, 0) + 1
    names = {"SHOW": "Show", "HIDE": "Hide", "FADE_IN": "Fade in", "FADE_OUT": "Fade out"}
    return " and ".join(f"{n[k]} x {names[k]}" for k in names if k in n)


def _half(got) -> str:
    return f"{got[-1].refused}. {plural(len(got) - 1, 'step')} of it went in: Ctrl+Z takes them off"


def _s(seconds: float) -> str:
    from ..core import anim_bars
    return anim_bars.short(seconds)


# ---------------------------------------------------------------------------
# a saved scene
# ---------------------------------------------------------------------------

def _same_pose(a, b) -> bool:
    def joints(p):
        return {j.joint: j.value for j in p.joints}

    def places(p):
        return {x.uid: tuple(x.matrix) for x in p.places}
    ja, jb, pa, pb = joints(a), joints(b), places(a), places(b)
    return a.joints_only == b.joints_only and ja.keys() == jb.keys() and pa.keys() == pb.keys() and \
        all(abs(ja[k] - jb[k]) < 1e-6 for k in ja) and \
        all(abs(x - y) < 1e-6 for k in pa for x, y in zip(pa[k], pb[k]))


def _own_pose(scene, shot) -> tuple[str, bool]:
    """(the name of the saved pose that is the scene's own, is it there already?)."""
    for p in scene.fresing.poses:
        if _same_pose(p, shot.own_pose):
            return p.name, True
    return states.unique_pose_name(scene, shot.name), False


def _add_pose(scene, shot, name: str) -> None:
    s = scene.fresing
    keep = s.poses_index
    places = [(q.uid, tuple(q.matrix)) for q in shot.own_pose.places]
    p = s.poses.add()
    p.name = name
    for j in shot.own_pose.joints:
        x = p.joints.add()
        x.joint, x.value = j.joint, j.value
    for uid, matrix in places:
        x = p.places.add()
        x.uid, x.matrix = uid, matrix
    p.joints_only = shot.own_pose.joints_only
    s.poses_index = keep


def _weather_state(w: dict):
    """A saved scene's Weather & time as the values of a Weather & time step."""
    from ..core import weather as wx
    start = wx.State()
    out = {k: float(w.get(k, states.WEATHER_LATER.get(k, getattr(start, k)))) for _f, k in _wx_fields()}
    if w.get("real_sun") and w.get("real_known"):
        out["hour"] = float(w.get("real_hour", out["hour"]))
    return out


def _wx_fields():
    from . import weather
    return weather.STEP_FIELDS


def _steps_of(anim, kind: str, t: float) -> tuple[object, bool]:
    """(the last step of ``kind`` that arrived by ``t``, is one on its way then?)."""
    fps = animation.fps_of(anim)
    frame, last, busy = core.nearest_frame(t, fps), None, False
    for b, s in zip(anim.blocks, animation.step_times_of(anim)):
        if not b.enabled or b.kind != kind:
            continue
        f0, f1 = core.frames_of(s.start, s.duration, fps)
        if f1 <= frame:
            if last is None or f1 >= last[0]:
                last = (f1, b)
        elif f0 < frame:
            busy = True
    return last[1] if last is not None else None, busy


def _weather(anim, now: dict, then: dict, t: float) -> tuple[object, str]:
    """(the Weather & time step it takes or None, what cannot be done in words)."""
    if not isinstance(then, dict):
        return None, ""
    last, busy = _steps_of(anim, "WEATHER", t)
    w = now.get("weather") if isinstance(now.get("weather"), dict) else {}
    if not then.get("enabled"):
        return None, "weather that is off" if w.get("enabled") or last is not None else ""
    want = _weather_state(then)
    if not busy and (last is not None or w.get("enabled")):
        have = {k: float(getattr(last, f)) for f, k in _wx_fields()} if last is not None else _weather_state(w)
        if all(abs(have[k] - want[k]) <= 1e-3 * max(1.0, abs(want[k])) for k in want):
            return None, ""
    return ks.Thing("WEATHER", {"wx_preset": "CUSTOM", **{f: want[k] for f, k in _wx_fields()}}), ""


def _vessel(anim, now: dict, then: dict, t: float):
    """The Vessel at work step it takes, or None."""
    vw = then.get("vessel_work")
    if not isinstance(vw, dict):
        return None

    def of(d):
        v, w = d.get("vessel_work") or {}, d.get("weather") or {}
        return (v.get("mode", "STILL"), float(w.get("vessel_speed", 0.0)), v.get("side", "STBD"), float(v.get("thrust", 0.6)))

    last, busy = _steps_of(anim, "VESSEL", t)
    want = of(then)
    have = (last.vw_mode, float(last.vw_speed), last.vw_side, float(last.vw_thrust)) if last is not None else of(now)

    def counts(x):
        return (x[0],) if x[0] == "STILL" else (x[0], round(x[1], 3)) if x[0] == "AHEAD" else (x[0], x[2], round(x[3], 3))
    if counts(have) == counts(want) and not busy:
        return None
    return ks.Thing("VESSEL", {"vw_mode": want[0], "vw_speed": want[1], "vw_side": want[2], "vw_thrust": want[3]})


def _looks(scene, shot) -> dict:
    """{group: (material, colour)} as a saved scene (None: today) paints the machine."""
    s = scene.fresing
    out = {g.name: (g.material, g.color) for g in s.groups}
    if shot is not None:
        scheme = shot.own_scheme if shot.scheme == states.CURRENT else s.schemes.get(shot.scheme) if shot.scheme else None
        for look in scheme.looks if scheme is not None else ():
            if look.group in out:
                out[look.group] = (look.material, look.color)
    return out


def only_once(scene, anim, shot) -> list[str]:
    """What the saved scene has otherwise than the film and what no step can change, in words."""
    from . import section
    now, then, start = _world(scene, anim), _data(shot.world), _start(scene, anim)
    backgrounds = {now.get("background"), then.get("background")}

    def other(keys) -> bool:
        return any(k in now and k in then and states._differs(now[k], then[k]) for k in keys)

    out = []
    if _looks(scene, start) != _looks(scene, shot):
        out.append("paint scheme")
    light = [k for k in then if k not in SEA and k not in ELSEWHERE and not k.startswith("sea_") and k != "ship"]
    if not backgrounds & {"SKY", *SEA_KINDS}:
        light = [k for k in light if k != "sky_weather"]
    if other(light):
        out.append("light and background")
    if backgrounds.intersection(SEA_KINDS) and other(
            [k for k in then if k in SEA or k.startswith("sea_")]):
        out.append("sea state")
    if other(["ship"]):
        out.append("ship")
    a, b = now.get("weather") or {}, then.get("weather") or {}
    if a.get("enabled") and b.get("enabled") and any(
            k in a and k in b and states._differs(a[k], b[k]) and (not k.startswith("real_") or k == "real_sun" or (
                a.get("real_sun") and b.get("real_sun"))) for k in PLACE):
        out.append("date and place")
    if other(["props_visible"]):
        out.append("props")
    cuts = section.capture(scene) if start is None else start.cuts
    if shot.cuts and _data(shot.cuts) != _data(cuts):
        out.append("cuts")
    return out


@dataclass
class Plan:
    """A saved scene as steps."""
    things: list = field(default_factory=list)
    words: list = field(default_factory=list)      # what arrives
    left: list = field(default_factory=list)       # what does not, and why
    new_pose: str = ""                             # a pose that is made for it
    refused: str = ""


def scene_plan(scene, anim, shot, t: float) -> Plan:
    """What dropping ``shot`` at ``t`` puts on the time line. Reads only."""
    from . import xviews
    s, p = scene.fresing, Plan()
    if shot.pose == states.CURRENT:
        name, there = _own_pose(scene, shot)
        p.new_pose = "" if there else name
        p.things.append(ks.pose(name))
        p.words.append(f"pose '{name}'")
    elif shot.pose:
        if shot.pose in s.poses:
            p.things.append(ks.pose(shot.pose))
            p.words.append(f"pose '{shot.pose}'")
        else:
            p.left.append(f"its pose '{shot.pose}' is gone")
    if shot.xview:
        if xviews.view_named(scene, shot.xview) is not None:
            p.things.append(ks.view(shot.xview, shot.xview_shown))
            p.words.append(f"exploded view '{shot.xview}'")
        else:
            p.left.append(f"its exploded view '{shot.xview}' is gone")
    if shot.camera is not None and shot.camera.name in scene.objects:
        p.things.append(ks.camera(shot.camera))
        p.words.append(f"camera '{shot.camera.name}'")
    else:
        p.left.append("it has no camera")
    if shot.visibility and _set_of(scene, shot) is None:
        p.left.append(f"its visibility set '{shot.visibility}' is gone")
    elif shot.visibility:
        those, why = visibility_things(scene, anim, _set_of(scene, shot), t)
        if why:
            p.refused = why
        elif those:
            p.things += those
            p.words.append("what is shown")
    now, then = _world(scene, anim), _data(shot.world)
    wx, why = _weather(anim, now, then.get("weather"), t)
    if wx is not None:
        p.things.append(wx)
        p.words.append("weather")
    vessel = _vessel(anim, now, then, t)
    if vessel is not None:
        p.things.append(vessel)
        p.words.append("what the vessel does")
    once = [*([why] if why else []), *only_once(scene, anim, shot)]
    if once:
        p.left.append(f"not on the time line: its {_list(once)} (a film has one, from its start scene)")
    return p


def _list(words: list) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _as_start(scene, anim, shot) -> tuple[bool, str]:
    """At the film's first frame: the start scene, with everything a saved scene holds."""
    was = anim.start_shot
    if was == shot.name:
        return False, f"'{shot.name}' is the start scene already"
    anim.start_shot = shot.name
    if scene.fresing.anim_baked == anim.name:
        scene[animation.STALE] = True
    text = f"The film starts from '{shot.name}'" + (f" · instead of '{was}'" if was else "")
    fps = animation.fps_of(anim)
    those = [animation.block_label(b, scene) for b, x in zip(anim.blocks, animation.step_times_of(anim))
             if b.enabled and core.frame_of(x.start + x.duration, fps) == core.FIRST]
    if those:
        text += f" · '{those[0]}' at 0 s still comes on top of it"
    return True, text


def put_scene(scene, anim, name: str, t: float) -> tuple[bool, str]:
    """All of a saved scene at ``t``, or nothing: (did it go, the words for the user)."""
    shot = scene.fresing.shots.get(name)
    if shot is None:
        return False, f"'{name}' is not in the project any more"
    fps = animation.fps_of(anim)
    frame = core.nearest_frame(max(0.0, t), fps)
    if frame == core.FIRST:
        return _as_start(scene, anim, shot)
    p = scene_plan(scene, anim, shot, t)
    if p.refused:
        return False, p.refused
    if not p.things:
        return False, f"'{name}' has nothing for the time line: " + ", ".join(p.left or ["it is as the film is"])
    if p.new_pose:                                 # (tried with the pose there; taken out again when it is refused)
        _add_pose(scene, shot, p.new_pose)
    why = ks.preview_all(scene, anim, p.things, t)
    if why:
        if p.new_pose:
            scene.fresing.poses.remove(len(scene.fresing.poses) - 1)
        return False, why
    got = ks.drop_all(scene, anim, p.things, t)
    if not got[-1].ok:
        return False, _half(got)
    text = [f"'{name}' at {_s(core.seconds_of(frame, fps))}: " + _list(p.words)]
    if p.new_pose:
        text.append(f"its own pose is now a saved pose, '{p.new_pose}'")
    text += p.left
    text += list(dict.fromkeys(x for r in got for x in r.said))
    return True, " · ".join(text)
