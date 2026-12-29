"""Closed rings (task 0857f): parts that hold each other in a ring – a rod between two moving parts, a pin, a slot – while
the user moves only the joints that are his.

The machine stays a tree of ordinary joints. ``scene.fresing.loops`` lists what the tree does not know: the **ties** ("these
two stay together here"): a rod with ball ends (``FRCylinder`` of one part, 0857a), a ball, a pin, a slot. The app decides
which joints it works out (``core/loop_choice.py``) and marks them on their motion empty (``MARK``: a rename, a model update
or a copy never loses it); ``core/loops.py`` (0857d) solves them.

    live     ``_on_depsgraph``: a joint moved -> the ring is closed again; out of reach -> back to the last good place
    Build    ``bake_keys``: the user's joints' curves -> ordinary keys on the joints worked out; nothing runs while playing
    poses, lead motions, steps: only the user's joints (``is_worked`` says which are not)

Nothing here is worked out while a project has no ring. What a project stores: the ties and the marks; where the ring stands
is simply its joints' values. Hand-over note: ``tasks/0857/LOOPS-APP.md``."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import ball_ends as B
from ..core import loop_choice as C
from ..core import loops as L
from ..core.words import plural
from . import ball_pick, build, joints, linkages, logic, own_chain

MARK = "fr_loop"                   # on a joint's motion empty
WORKED, MINE, WAS = 1, 2, 3        # the app works it out · the user keeps it · worked out before its ring broke
GONE = "The part it holds was deleted"
_PLANS: dict = {}                  # scene key -> Plan
_STATE = {"busy": False, "moved": False}


class Ring:
    """One ring made ready: its solver, and the joints it is about (names; nothing of Blender is kept)."""

    def __init__(self, names, ties, lp):
        self.joints, self.ties, self.lp = list(names), list(ties), lp
        self.status = ""

    @property
    def given(self):
        return self.lp.given

    @property
    def free(self):
        return self.lp.free


class Plan:
    def __init__(self):
        self.rings: list = []
        self.sig = None
        self.quick = None            # None: something may have come, gone or got another parent: read it all again
        self.count = 0
        self.names: list = []
        self.problem = ""
        self.hint = ""               # said, but the ring closes all the same

    def ring_of(self, joint: str):
        return next((r for r in self.rings if joint in r.joints), None)


# ---------------------------------------------------------------------------
# reading
# ---------------------------------------------------------------------------

def active(scene) -> bool:
    """Has this project a ring at all? (One look: everything else asks this first.)"""
    return len(scene.fresing.loops) > 0


def find(scene, name: str):
    return scene.fresing.loops.get(name)


def mark(j) -> int:
    return int(j.motion.get(MARK, 0)) if j is not None and j.motion is not None else 0


def is_worked(j) -> bool:
    """Does a ring work this joint out? (Then no pose, step, lead motion or slider sets it.)"""
    return mark(j) == WORKED


def why_not(scene, j) -> str:
    """Why this joint cannot be moved by hand ("" = it can): the words for a step, a row or a button."""
    if not is_worked(j):
        return ""
    r = plan(scene).ring_of(j.name)
    mine = [n for n in r.lp._used] if r is not None else []
    return f"'{j.name}' is worked out by its closed ring" + (f": move {_or(mine)} instead" if mine else "")


def movers(scene, j) -> list:
    """The joints that move the ring ``j`` is worked out by (the user's own ones); [] for any other joint."""
    if not is_worked(j):
        return []
    r = plan(scene).ring_of(j.name)
    return [scene.fresing.joints[n] for n in r.lp._used] if r is not None else []


def _or(names) -> str:
    names = [f"'{n}'" for n in names]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]


def problem(scene, t) -> str:
    """'' when the tie is whole, else why not."""
    if t.kind == "ROD":
        c = rod_of(scene, t)
        if c is None:
            return f"the rod '{t.rod}' is not there any more"
        return ""
    return GONE if t.a is None or t.b is None else ""


def rod_of(scene, t):
    """The rod (a cylinder of one part) of a ROD tie: by name (it is built again when its ends or the model change)."""
    from . import cylinders
    c = scene.fresing.cylinders.get(t.rod)
    return c if c is not None and c.one_part and cylinders.is_valid(c) else None


def tie_name(t) -> str:
    return t.rod if t.kind == "ROD" else t.name


def words(scene, t) -> str:
    """What this row holds together, in one sentence."""
    if problem(scene, t):
        return problem(scene, t)
    a, b = (label(o) for o, _p in ends(scene, t))
    if t.kind == "ROD":
        return f"The rod '{t.rod}' keeps '{a}' and '{b}' its own length apart"
    size = f" of {B.mm(2 * t.size)}" if t.size else ""
    return {"SLOT": f"'{a}' slides in its slot in '{b}'", "PIN": f"A pin{size} keeps '{a}' and '{b}' together",
            "BALL": f"A ball{size} keeps '{a}' and '{b}' together"}[t.kind]


def ends(scene, t) -> tuple:
    """((part, its point in that part's own coordinates), (part, …)) of a tie; a part is None when it is gone."""
    if t.kind == "ROD":
        c = rod_of(scene, t)
        if c is None:
            return (None, None), (None, None)
        return tuple((e.parent, (e.matrix_parent_inverse @ e.matrix_basis).translation.copy()) for e in (c.frame, c.pin))
    return (t.a, Vector(t.point)), (t.b, None)


def carriers(ob) -> tuple:
    """(the joints' motion empties that carry ``ob``, from the base outwards; "" or why this part cannot be in a ring)."""
    out, x, seen = [], ob, set()
    while x is not None and x.name not in seen:
        seen.add(x.name)
        kind = x.get(build.PROP_KIND)
        if kind == "joint":
            out.append(x)
        elif kind in build.CYLINDER_KINDS:
            return (), (f"'{label(ob)}' moves with the cylinder or rod '{x.get('fr_cylinder', '')}': pick the part that its "
                        "end sits in")
        elif kind in build.LINKAGE_KINDS:
            return (), (f"'{label(ob)}' is part of the mechanism '{x.get(linkages.PROP, '')}', which closes its own ring: "
                        "pick another part")
        x = build.above(x)
    return tuple(reversed(out)), ""


def label(ob) -> str:
    return ob.get(build.PROP_NAME, ob.name) if ob is not None else "?"


class Rest:
    """Where objects are in the CAD pose, worked out from their own numbers: no pose is set, nothing is updated."""

    def __init__(self):
        self.kept: dict = {}

    def of(self, ob) -> Matrix:
        if ob is None:
            return Matrix.Identity(4)
        got = self.kept.get(ob.name)
        if got is not None:
            return got
        held = build.held_on(ob) if ob.parent is None else None
        kind = ob.get(build.PROP_KIND)
        if held is not None:                                  # a model fixed to a part of a machine
            M = self.of(held) @ (logic.world(held).inverted() @ logic.world(ob))
        elif kind == "joint":                                 # at 0 its motion stands on its frame
            M = self.of(ob.parent) @ ob.matrix_parent_inverse
        elif kind in build.MODEL_KINDS and not ob.get(build.PROP_ROOT):
            M = self.of(ob.parent) @ ob.matrix_parent_inverse @ build.rest_basis(ob)
        else:
            M = self.of(ob.parent) @ ob.matrix_parent_inverse @ ob.matrix_basis
        self.kept[ob.name] = M
        return M


def _read(scene) -> tuple:
    """(the ties as ``loop_choice.Tied``, {joint: core Joint}, [(tie's name, why it is left out)])."""
    by_motion = {j.motion: j for j in scene.fresing.joints if joints.is_valid(j)}
    rest, js, out, bad = Rest(), {}, [], []
    taken = {j.name for j in scene.fresing.joints}
    for t in scene.fresing.loops:
        name = tie_name(t)
        why = problem(scene, t)
        if why:
            bad.append((name, why))
            continue
        (a, pa), (b, pb) = ends(scene, t)
        (ma, wa), (mb, wb) = carriers(a), carriers(b)
        if wa or wb or any(m not in by_motion for m in (*ma, *mb)):
            bad.append((name, wa or wb or "a joint that carries it is broken"))
            continue
        chains = []
        for ms in (ma, mb):
            names = []
            for m in ms:
                j = by_motion[m]
                if j.name not in js:
                    W = rest.of(j.frame)
                    lo, hi = joints.limits(j) if j.use_limits and not joints.is_motor(j) else (-math.inf, math.inf)
                    if not lo <= 0.0 <= hi:                    # (the ring starts from the drawing: ``Plan.hint`` says it)
                        lo, hi = -math.inf, math.inf
                    js[j.name] = L.Joint(j.name, "turn" if j.kind == "ROTATE" else "slide", names[-1] if names else "",
                                         tuple(W.translation), tuple((W.to_3x3() @ Vector((0, 0, 1))).normalized()),
                                         lo=lo, hi=hi)
                names.append(j.name)
            chains.append(tuple(names))
        while name in taken:                                  # (the solver wants every name once)
            name += " "
        taken.add(name)
        p = tuple(rest.of(a) @ pa)
        on = [c[-1] if c else "" for c in chains]
        d = tuple((rest.of(b).to_3x3() @ Vector(t.along)).normalized()) if t.kind in ("PIN", "SLOT") else None
        if t.kind == "ROD":
            tie = L.Rod(name, on[0], p, on[1], tuple(rest.of(b) @ pb))
        elif t.kind == "SLOT":
            tie = L.OnPlane(name, on[0], p, on[1], d)
        else:
            tie = L.Ball(name, on[0], p, on[1])
        k = C.Tied(tie, *chains)
        if t.kind in ("PIN", "BALL"):
            k.tie = C.held(tie, [js[n] for n in k.between], d)
        out.append(k)
    return out, js, bad


# ---------------------------------------------------------------------------
# which joints are worked out
# ---------------------------------------------------------------------------

def _wanted(scene, names, first: str = "", last: str = "") -> list:
    """The joints of a ring, the one the user most wants to keep first."""
    s = scene.fresing
    used = {b.joint for a in s.animations for b in a.blocks if b.kind in ("JOINT", "MOTOR")}
    used |= {r.joint for m in s.lead_motions for r in m.rows if r.joint}
    pushed = set()
    from . import cylinders
    for c in s.cylinders:
        if c.mode == "DRIVE" and cylinders.is_valid(c):
            top = cylinders._mover_above(c.pin.parent)
            pushed |= {j.name for j in s.joints if j.motion == top}
    pushed |= {j.name for j in s.joints if linkages.drives(scene, j) is not None} if len(s.mechanisms) else set()
    leads = {n for j in s.joints if j.follows for n in (j.follows, j.follows2) if n}

    def rank(n):
        j = s.joints[n]
        m = mark(j)
        return (0 if n == first else 99 if n == last else 1 if m == MINE else 20 if m in (WORKED, WAS) else
                2 if joints.is_motor(j) else 3 if n in pushed else 4 if n in used else 5 if n in leads else 6)
    listed = {j.name: i for i, j in enumerate(s.joints)}
    return sorted(names, key=lambda n: (rank(n), listed.get(n, 0)))


def _must(scene, names) -> dict:
    """The joints of a ring that cannot be worked out: they follow another joint ({name: that one, in words}), or one of the ring
    follows them ("")."""
    s, out = scene.fresing, {}
    for n in names:
        todo, seen = [s.joints[n]], set()
        while todo:
            x = todo.pop(0)
            if not x.follows or x.name in seen:
                continue
            seen.add(x.name)
            out[x.name] = joints.leader_words(x)
            for y in joints.leaders(scene, x):              # (two of them: task 0857b)
                out.setdefault(y.name, "")
                todo.append(y)
    return out


def _decide(scene, ties, js, first="", last="", keep=True) -> list:
    """[(the ring's joints, its ``Tied``, the names worked out or None, why not)]. ``keep``: the marks as they are, when they
    still fit."""
    out = []
    for ix in C.rings(ties):
        mine = [ties[i] for i in ix]
        names = C.chain(mine)
        ring = [_on(js[n], names, js) for n in names]
        mine = [_grounded(t, names) for t in mine]
        must = _must(scene, names)
        free = [n for n in names if mark(scene.fresing.joints[n]) == WORKED]
        if keep and free and not set(must) & set(free):
            try:
                C.loops_of(ring, mine, free)
                out.append((ring, mine, free, ""))
                continue
            except L.SetupError:
                pass
        try:
            out.append((ring, mine, C.choose(ring, mine, _wanted(scene, names, first, last), must), ""))
        except L.SetupError as exc:
            out.append((ring, mine, None, str(exc)))
    return _no_circles(scene, out)


def _no_circles(scene, decided) -> list:
    """A joint that drives a ring may not follow what that ring works out, also not by way of another ring."""
    js = scene.fresing.joints
    owner = {n: i for i, (_r, _t, free, _w) in enumerate(decided) for n in free or ()}
    leads: dict = {}                                       # ring -> [(its joint, the joint that moves it, that one's ring)]
    for i, (ring, _t, free, _w) in enumerate(decided):
        for j in ring if free is not None else ():
            if j.name in free or not js[j.name].follows:
                continue
            for top in joints.tops(scene, js[j.name]):
                if top.name in owner:
                    leads.setdefault(i, []).append((j.name, top.name, owner[top.name]))

    def reaches(i, goal, seen):
        return any(k == goal or (k not in seen and reaches(k, goal, seen | {k})) for _n, _t, k in leads.get(i, ()))
    out = []
    for i, (ring, ties, free, why) in enumerate(decided):
        hit = next(((n, top) for n, top, k in leads.get(i, ()) if k == i or reaches(k, i, {k})), None)
        if hit is not None:
            free, why = None, (f"'{hit[0]}' follows '{hit[1]}', which moves with this ring itself: that goes round in a circle. "
                               f"Let '{hit[0]}' move by itself, or follow a joint outside the ring")
        out.append((ring, ties, free, why))
    return out


def _on(j, names, js):
    """The joint on the nearest one below it that is in its ring ("" = what carries the ring)."""
    from dataclasses import replace
    x = j.on
    while x and x not in names:
        x = js[x].on
    return replace(j, on=x)


def _grounded(t, names):
    """A tie whose end sits on something that carries the whole ring: that is its base."""
    from dataclasses import replace
    a, b = (tuple(n for n in c if n in names) for c in (t.a, t.b))
    return C.Tied(replace(t.tie, a=a[-1] if a else "", b=b[-1] if b else ""), a, b)


def _set_marks(scene, decided) -> None:
    """A ring that does not close leaves all its joints to the user; what was worked out is remembered (``WAS``)."""
    ringed = {j.name: free is not None for ring, _t, free, _w in decided for j in ring}
    worked = {n for _r, _t, free, _w in decided for n in free or ()}
    for j in scene.fresing.joints:
        if j.motion is None:
            continue
        m = mark(j)
        want = (WORKED if j.name in worked else MINE if m == MINE and j.name in ringed else
                WAS if m in (WORKED, WAS) and ringed.get(j.name) is False else 0)
        if want != m:
            if want:
                j.motion[MARK] = want
            else:
                del j.motion[MARK]


def _key(scene):
    return (scene.session_uid, scene.name)


def _quick(scene, names) -> tuple | None:
    """What a change of the ring's own joints shows in: read at every update."""
    js, out = scene.fresing.joints, []
    names, k = list(names), 0
    while k < len(names):                                   # (and the joints outside the ring that move it)
        j = js.get(names[k])
        k += 1
        if j is not None and j.follows:
            names += [n for n in dict.fromkeys((j.follows, j.follows2)) if n and n not in names]
    for n in names:
        j = js.get(n)
        if j is None or j.frame is None or j.motion is None:
            return None
        f = j.frame
        out.append((n, j.kind, j.follows, j.follows2, j.use_limits, j.rot_min, j.rot_max, j.slide_min, j.slide_max,
                    j.motion.get(MARK, 0), f.parent.name if f.parent is not None else "", tuple(f.matrix_basis.translation),
                    tuple(f.matrix_basis.to_quaternion())))
    return tuple(out)


def plan(scene, fresh: bool = False) -> Plan:
    """The project's rings, made ready (``_plan``). A panel that draws may not write: it gets the plan as it was last made."""
    try:
        return _plan(scene, fresh)
    except AttributeError as exc:
        if "not allowed" not in str(exc):
            raise
        return _PLANS.get(_key(scene)) or Plan()


def _plan(scene, fresh: bool = False) -> Plan:
    """The project's rings, made ready. Kept until a joint, a tie or what carries them changes. A ring that cannot be closed
    any more leaves every joint to the user and says why (``Plan.problem``)."""
    key = _key(scene)
    kept = _PLANS.get(key)
    if not active(scene):
        if kept is not None:
            _PLANS.pop(key)
        return Plan()
    if kept is not None and not fresh and kept.quick is not None and kept.count == len(scene.fresing.loops) \
            and kept.quick == _quick(scene, kept.names):
        return kept
    ties, js, bad = _read(scene)
    names = list(js)

    def signature():
        return (_ties_key(ties), tuple(sorted((n, repr(j)) for n, j in js.items())), tuple(bad), _quick(scene, names))
    if kept is not None and not fresh and kept.sig == signature():
        kept.quick, kept.count = _quick(scene, names), len(scene.fresing.loops)
        return kept
    got, was = Plan(), kept
    decided = _decide(scene, ties, js)
    _set_marks(scene, decided)
    got.rings = _in_order(scene, [
        Ring([j.name for j in ring], [t.tie.name.strip() for t in mine], C.loops_of(ring, mine, free))
        for ring, mine, free, _why in decided if free is not None])
    said = [f"'{n}': {w}" for n, w in bad] + [why for *_r, why in decided if why]
    got.problem = "; ".join(said)
    out = [j.name for r in got.rings for j in (scene.fresing.joints[n] for n in r.lp.free)
           if j.use_limits and not joints.is_motor(j) and not joints.limits(j)[0] <= 0.0 <= joints.limits(j)[1]]
    if out:
        got.hint = (f"The limits of {L._list(out)} leave out the place as drawn, so the closed ring does not keep to them: set "
                    "limits with 0 in between")
    got.names, got.count = names, len(scene.fresing.loops)
    got.sig, got.quick = signature(), _quick(scene, names)
    for r in got.rings:                                     # the same ring as before stands where it stood
        old = next((x for x in was.rings if x.free == r.free and x.given == r.given), None) if was is not None else None
        if old is not None:
            try:
                r.lp.put(old.lp.values())
            except (L.Unreachable, L.SetupError):
                pass
    _PLANS[key] = got
    _say(scene, "; ".join(x for x in (got.problem, got.hint) if x))
    return got


def _in_order(scene, found) -> list:
    """A ring whose joint follows one that another ring works out comes after that ring."""
    js, out, left = scene.fresing.joints, [], list(found)
    while left:
        free = {n for r in left for n in r.free}
        ready = [r for r in left if not any(
            js[n].follows and any(t.name in free for t in joints.tops(scene, js[n])) for n in r.given)] or left[:1]
        out += ready
        left = [r for r in left if r not in ready]
    return out


def _ties_key(ties) -> tuple:
    return tuple((repr(t.tie), t.a, t.b) for t in ties)


def _say(scene, text: str) -> None:
    if scene.fresing.loops_note != text:
        scene.fresing.loops_note = text


def forget() -> None:
    _PLANS.clear()


# ---------------------------------------------------------------------------
# live
# ---------------------------------------------------------------------------

def refresh(scene, r, jump: bool = False) -> str:
    """Close the ring for the values its joints have now. Out of reach: the user's joints go back to the last good place and
    the reason is given back. ``jump`` (a pose, a saved scene): the way from the drawing is tried as well."""
    js, lp = scene.fresing.joints, r.lp
    now = {n: joints.get_value(js[n]) for n in r.joints}
    at = lp.values()
    if now == at:
        return r.status
    if any(abs(now[n] - at[n]) > 1e-9 for n in lp.free):          # undo, a project opened, a pose: does it close as it is?
        try:
            at = lp.put(now)
        except (L.Unreachable, L.SetupError):
            pass
    want = {n: now[n] for n in lp.given}
    status = ""
    try:
        at = lp.solve(want)
    except (L.Unreachable, L.SetupError) as exc:
        status = str(exc)
        at = lp.values()
        if jump:
            here = lp.values()
            try:
                lp.reset()
                at = lp.solve(want)
                status = ""
            except (L.Unreachable, L.SetupError):
                lp.put(here)
                at = lp.values()
        if status:
            _back(scene, r, now, at)
            at = lp.values()
    for n in lp.free:
        if abs(now[n] - at[n]) > 1e-12:
            joints.set_value(js[n], at[n], use_limits=False)
            _STATE["moved"] = True
    r.status = status
    return status


def _moved_by(scene, j):
    """(the names of the joints that move ``j``, its value as a function of theirs {name: value}): a ratio, a curve, two
    joints or a stop (task 0857b). ([], None) when its chain is broken."""
    v = joints.value_of(scene, j) if joints.has_more(scene, j) else None
    if v is not None:
        return list(v.tops()), lambda at: float(v(at))
    top, m = joints.chain_map(scene, j)
    if top is None:
        return [], None
    return [top.name], lambda at: float(m(at[top.name]))


def _back(scene, r, now, at) -> None:
    """The user's joints at the last good place; one that follows others is taken there by the joints it follows."""
    js = scene.fresing.joints
    off = []
    for n in r.lp.given:
        j = js[n]
        if not j.follows:
            if now[n] != at[n]:
                joints.set_value(j, at[n], use_limits=False)
            continue
        names, fn = _moved_by(scene, j)
        if any(not is_worked(js[t]) for t in names) and abs(now[n] - at[n]) > 1e-12:
            off.append((n, names, fn))
    for n, names, fn in off:                              # the leaders' values where their follower stood last: halved in between
        here = {t: joints.get_value(js[t]) for t in names}
        good = {t: here[t] if is_worked(js[t]) else getattr(r, "tops", {}).get(t, 0.0) for t in names}
        way = lambda x: {t: good[t] + x * (here[t] - good[t]) for t in names}     # noqa: E731
        f = lambda x: fn(way(x)) - at[n]                  # noqa: E731
        lo, hi = 0.0, 1.0
        if f(lo) * f(hi) < 0:
            for _ in range(60):
                mid = (lo + hi) / 2.0
                lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
        elif abs(f(hi)) < abs(f(lo)):
            lo = hi
        for t, v in way(lo).items():
            if not is_worked(js[t]):
                joints.set_value(js[t], v, use_limits=False)
    if off:                                              # stand exactly where the followers now are
        try:
            r.lp.solve({n: joints.get_value(js[n]) for n in r.lp.given})
        except (L.Unreachable, L.SetupError):
            pass


def _keyed(scene, r) -> bool:
    """Does a built animation move this ring? Then its keys do it."""
    js = scene.fresing.joints
    for n in r.lp.free:
        ad = js[n].motion.animation_data
        if ad is not None and ad.action is not None:
            return True
    return False


def _cut(scene, r) -> str:
    """Limits set after the Build cut the keys of the user's joints (Blender does that at once): the ring comes apart there."""
    from . import animation
    for n in r.lp.given:
        j = scene.fresing.joints[n]
        ad = j.motion.animation_data
        if not j.use_limits or joints.is_motor(j) or ad is None or ad.action is None:
            continue
        fc = animation._channelbag(j.motion, "OBJECT").fcurves.find(f'["{joints.VALUE}"]', index=0)
        if fc is None or not len(fc.keyframe_points):
            continue
        co = np.empty(2 * len(fc.keyframe_points), np.float32)
        fc.keyframe_points.foreach_get("co", co)
        lo, hi = joints.limits(j)
        if co[1::2].min() < lo - 1e-5 or co[1::2].max() > hi + 1e-5:
            return (f"The built animation takes '{n}' past its limits: the closed ring of {L._list(r.ties)} comes apart there. "
                    "Build the animation again")
    return ""


def limits_changed(scene) -> None:
    """A joint got other limits: what a ring works out keeps its whole range (its keys would be cut), a ring that a built
    animation moves says when it does not fit any more."""
    if active(scene):
        plan(scene)
        _show_range(scene)
        if any(_keyed(scene, r) for r in plan(scene).rings):
            refresh_all(scene, jump=False)


def refresh_all(scene, jump: bool = True) -> str:
    """Every ring closed for the values its joints have (poses, lead motions, a script: also with no 3D view). Returns what
    is out of reach, in words."""
    if not active(scene) or linkages._STATE["cad"]:
        return ""
    p = plan(scene)
    said = [x for x in (p.problem, p.hint) if x]
    js = scene.fresing.joints
    for r in p.rings:
        if _keyed(scene, r):
            s = _cut(scene, r)
            if s:
                said.append(s)
            continue
        s = refresh(scene, r, jump)
        if s:
            said.append(s)
        r.tops = {}
        for n in r.lp.given:
            if js[n].follows:
                for top in joints.tops(scene, js[n]):
                    r.tops[top.name] = joints.get_value(top)
    text = "; ".join(said)
    _say(scene, text)
    return text


@persistent
def _on_depsgraph(scene, depsgraph=None):
    if _STATE["busy"] or scene is None or not hasattr(scene, "fresing"):
        return
    try:
        if not len(scene.fresing.loops) or linkages._STATE["cad"]:
            return
    except (AttributeError, ReferenceError):
        return
    from . import live_made
    if live_made.undoing():
        return
    _STATE["busy"], _STATE["moved"] = True, False
    try:
        if depsgraph is not None and depsgraph.id_type_updated("SCENE"):
            for p in _PLANS.values():
                p.quick = None                             # objects came, went or got another parent
        refresh_all(scene, jump=False)
        if _STATE["moved"]:
            linkages._redraw_views()
    except Exception as exc:                               # never break the app's update loop
        print("Fresing Render: closed ring update failed:", exc)
    finally:
        _STATE["busy"] = False


@persistent
def _forget(_dummy=None, _more=None):
    forget()


HANDLERS = (("depsgraph_update_post", _on_depsgraph), ("load_post", _forget), ("undo_post", _forget), ("redo_post", _forget))


def register():
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister():
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    forget()


# ---------------------------------------------------------------------------
# making and changing a ring
# ---------------------------------------------------------------------------

NEAR = 1e-3                        # m: two clicked ends further apart than this as drawn are not the same place


def unique_name(scene, base: str) -> str:
    s = scene.fresing
    taken = {t.name for t in s.loops} | {j.name for j in s.joints}
    if base not in taken:
        return base
    n = 2
    while f"{base} {n}" in taken:
        n += 1
    return f"{base} {n}"


def click_end(ob, polygon: int, loc, normal) -> dict:
    """What a click on a part says about a place where two parts stay together: its kind (BALL, PIN or FLAT), the point and
    the direction (a pin's axis, a face's normal) in the part's own coordinates, its radius (m) and words."""
    e = ball_pick.at(ob, polygon, loc)
    inv = logic.world(ob).inverted()
    turn = inv.to_3x3()
    if e.words == "a flat face":
        return dict(ob=ob, kind="FLAT", point=inv @ Vector(loc), along=(turn @ Vector(normal)).normalized(), size=0.0,
                    words="a flat face")
    if e.kind == "PIN":
        me = ob.data
        k = ball_pick._round_face(me, polygon)
        a = np.asarray(me["fr_axes"], float).reshape(-1, 7)[int(me["fr_axis_faces"][3 * k + 2])]
        return dict(ob=ob, kind="PIN", point=inv @ e.point, along=Vector(a[3:6]).normalized(), size=e.radius,
                    words=f"a pin or hole Ø{e.radius * 2000:.0f} mm")
    return dict(ob=ob, kind="BALL", point=inv @ e.point, along=None, size=e.radius, words=f"a ball Ø{e.radius * 2000:.0f} mm")


def meet(a: dict, b: dict) -> dict:
    """The tie two clicks make: {kind, a, b, point (in a), along (in b), seat (in b), size, words}. RuntimeError in words when
    they cannot be one place."""
    if a["ob"] == b["ob"]:
        raise RuntimeError("Both clicks are on the same part: click the other part of the ring")
    if a["kind"] == "FLAT" or (b["kind"] == "BALL" and a["kind"] == "PIN"):       # the ball, or what slides, comes first
        a, b = b, a
    if a["kind"] == "FLAT":
        raise RuntimeError("Both clicks are on flat faces: click a ball, a pin or a hole on one of the two parts")
    rest = Rest()
    A, W = rest.of(a["ob"]), rest.of(b["ob"])
    p, q = A @ a["point"], W @ b["point"]
    d = (W.to_3x3() @ b["along"]).normalized() if b["along"] is not None else None
    out = dict(a=a["ob"], b=b["ob"], point=a["point"], seat=b["point"], size=a["size"], along=b["along"] or Vector((0, 0, 1)))
    if b["kind"] == "FLAT":
        if a["kind"] == "PIN" and abs((A.to_3x3() @ a["along"]).normalized().dot(d)) > 0.02:
            raise RuntimeError("That face is not a side of its slot: the pin has to lie along it. Click the face the pin slides on")
        return dict(out, kind="SLOT")
    off = (p - q).length if b["kind"] == "BALL" else (p - q - d * (p - q).dot(d)).length
    if b["kind"] == "PIN" and a["kind"] == "PIN" and abs((A.to_3x3() @ a["along"]).normalized().dot(d)) < 0.9999:
        raise RuntimeError("The two pins or holes are not parallel as drawn: they cannot be one pin")
    if off > NEAR:
        raise RuntimeError(f"These two are {B.mm(off)} apart as drawn: a ring closes where its parts meet in the CAD file. "
                           "Click the pin and the hole, or the ball and the socket, that belong together")
    return dict(out, kind="PIN" if a["kind"] == "PIN" else "BALL")


def add(scene, tie: dict, name: str = ""):
    """Two parts stay together (``meet``). Returns (the row, a message). RuntimeError in the solver's words: nothing is
    added then."""
    base = name or f"{label(tie['a'])} – {label(tie['b'])}"

    def fill(t):
        t.kind, t.a, t.b = tie["kind"], tie["a"], tie["b"]
        t.point, t.along, t.seat, t.size = tie["point"], tie["along"], tie["seat"], tie["size"]
    return _add(scene, base, fill)


def add_rod(scene, c):
    """The rod ``c`` (one part, a ball at both ends) keeps the two parts it sits in its own length apart."""
    if not c.one_part:
        raise RuntimeError(f"'{c.name}' is a cylinder: its length changes. Only a rod of one part keeps two parts apart")
    if any(t.rod == c.name for t in scene.fresing.loops):
        raise RuntimeError(f"'{c.name}' is in the ring already")

    def fill(t):
        t.kind, t.rod = "ROD", c.name
    return _add(scene, c.name, fill)


def free_rods(scene) -> list:
    """The rods of one part that no ring uses yet."""
    from . import cylinders
    used = {t.rod for t in scene.fresing.loops}
    return [c for c in scene.fresing.cylinders if c.one_part and c.name not in used and cylinders.is_valid(c)]


def _unbuilt(scene) -> None:
    """A change of a ring takes a built animation off, as every change of a joint does: its keys are the old ring's."""
    from . import animation
    if animation.has_keys(scene):
        animation.clear_keys(scene)


def _add(scene, base: str, fill):
    s = scene.fresing
    before = plan(scene).problem
    marks, note, kept = _marks(scene), s.loops_note, _PLANS.get(_key(scene))
    was = {j.name for j in s.joints if is_worked(j)}
    t = s.loops.add()
    t["name"] = t["_old_name"] = unique_name(scene, base)
    name = t.name
    fill(t)
    why = plan(scene, fresh=True).problem
    if why and why != before:
        s.loops.remove(len(s.loops) - 1)
        _put_marks(scene, marks)                            # (refused: everything as it was, also what is said)
        _PLANS.pop(_key(scene), None)
        if kept is not None:
            _PLANS[_key(scene)] = kept
        _say(scene, note)
        raise RuntimeError(why)
    _unbuilt(scene)
    s.loops_index = len(s.loops) - 1
    _show_range(scene)
    said = refresh_all(scene)
    now = [j.name for j in s.joints if is_worked(j) and j.name not in was]
    text = f"The app now works out {L._list(now)}" if now else "The ring is closed"
    return find(scene, name), text + (f". {said}" if said else "")


def _marks(scene) -> dict:
    return {j.name: mark(j) for j in scene.fresing.joints if mark(j)}


def _put_marks(scene, marks: dict) -> None:
    for j in scene.fresing.joints:
        if j.motion is None:
            continue
        if j.name in marks:
            j.motion[MARK] = marks[j.name]
        elif MARK in j.motion:
            del j.motion[MARK]


def _show_range(scene) -> None:
    """Blender cuts a keyed value to the property's own range: a joint that is worked out may go as far as its ring takes it
    (a ring that turns with a rotor), like one that follows another."""
    for j in scene.fresing.joints:
        if is_worked(j):
            far = joints.FOLLOW_RANGE[0 if j.kind == "ROTATE" else 1]
            j.motion.id_properties_ui(joints.VALUE).update(min=-far, max=far)
        elif j.motion is not None and not j.follows:
            now = j.motion.id_properties_ui(joints.VALUE).as_dict()
            if now.get("max") == joints.FOLLOW_RANGE[0 if j.kind == "ROTATE" else 1]:
                joints.apply_limits(j, joints._model_size(scene), clamp=False)


def remove(scene, index: int) -> str:
    """These two are not held together any more; every joint stands where it is."""
    s = scene.fresing
    if not 0 <= index < len(s.loops):
        return ""
    _unbuilt(scene)
    name = tie_name(s.loops[index])
    s.loops.remove(index)
    s.loops_index = max(0, min(s.loops_index, len(s.loops) - 1))
    _settle_marks(scene)
    refresh_all(scene)                                      # (what was too much before may close now)
    return f"'{name}' does not hold the ring any more" + (": every joint is yours again" if not len(s.loops) else "")


def _settle_marks(scene) -> None:
    if active(scene):
        plan(scene, fresh=True)
    else:
        _PLANS.pop(_key(scene), None)
        _put_marks(scene, {})
        _say(scene, "")
    _show_range(scene)


def keep(scene, name: str, mine: bool) -> str:
    """The user wants to move this joint himself (``mine``), or leaves it to the app; another joint takes its turn. Returns a
    message; RuntimeError when the ring cannot do that."""
    s = scene.fresing
    r = plan(scene).ring_of(name)
    if r is None:
        raise RuntimeError(f"'{name}' is in no closed ring")
    if (name in r.given) == mine:
        if mine:
            s.joints[name].motion[MARK] = MINE
        return ""
    ties, js, _bad = _read(scene)
    decided = _decide(scene, ties, js, first=name if mine else "", last="" if mine else name, keep=False)
    ring, _t, free, why = next(d for d in decided if name in {j.name for j in d[0]})
    if free is None:
        raise RuntimeError(why)
    if (name in free) == mine:
        if mine:
            raise RuntimeError(f"'{name}' has to be worked out: nothing else could keep {L._list(r.ties)} closed")
        raise RuntimeError(f"'{name}' has to stay yours: with it worked out as well, nothing would say where the ring stands"
                           if not joints.driver_of(scene, s.joints[name]) or not s.joints[name].follows else
                           f"'{name}' follows {joints.leader_words(s.joints[name])}: the ring cannot work it out")
    _unbuilt(scene)
    old = set(r.free)
    for n in free:
        s.joints[n].motion[MARK] = WORKED
    for n in {j.name for j in ring} - set(free):
        m = s.joints[n].motion
        if n == name:
            m[MARK] = MINE
        elif mark(s.joints[n]) in (WORKED, WAS):
            del m[MARK]
    plan(scene, fresh=True)
    _show_range(scene)
    refresh_all(scene)
    swapped = (set(free) - old) if mine else (old - set(free))
    text = f"You move '{name}'" if mine else f"The app works out '{name}'"
    if swapped:
        text += f"; {L._list(sorted(swapped))} " + ("is worked out instead" if mine else "is yours now")
    return text


def rows(scene) -> list:
    """[(joint's name, worked out?)] of every ring, in the joints' own order, for the panel."""
    p = plan(scene)
    return [(j.name, is_worked(j)) for j in scene.fresing.joints if any(j.name in r.joints for r in p.rings)]


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def bake_keys(scene, jkeys: dict, f_end: int, start: dict | None = None, anim=None) -> list:
    """The keys of the joints that are worked out, from the curves Build just wrote on the user's joints: on every whole
    frame, and between two where a tie would open by more than 0.2 mm. ``start``: {joint: its value when the film starts};
    ``anim``: its Go to pose steps are compared with what the ring reaches. Changes ``jkeys``; returns warnings."""
    if not active(scene):
        return []
    from . import animation
    warnings, js = [], scene.fresing.joints
    p = plan(scene, fresh=True)
    if p.problem:
        warnings.append(f"A closed ring does not close: {p.problem}")
    _show_range(scene)
    path = f'["{joints.VALUE}"]'

    def curve(j):
        ad = j.motion.animation_data
        return animation._channelbag(j.motion, "OBJECT").fcurves.find(path, index=0) if ad and ad.action else None
    for r in p.rings:
        moved = [n for n in r.free if n in jkeys]
        for n in moved:                                    # a pose or an older step moved it: the ring says where it is
            del jkeys[n]
            fc = curve(js[n])
            if fc is not None:
                animation._channelbag(js[n].motion, "OBJECT").fcurves.remove(fc)
        given, alive = {}, False
        for n in r.lp.given:
            names, fn = _moved_by(scene, js[n])
            fcs = {t: curve(js[t]) for t in names if t in jkeys}
            still = {t: joints.get_value(js[t]) for t in names}
            if not any(fc is not None for fc in fcs.values()):
                v = fn(still) if names else joints.get_value(js[n])
                given[n] = lambda _f, v=v: v
            else:
                given[n] = lambda f, fn=fn, fcs=fcs, still=still: fn(
                    {**still, **{t: fc.evaluate(f) for t, fc in fcs.items() if fc is not None}})
                alive = alive or n in r.lp._used
        if not alive:
            continue
        try:
            at = {n: (start or {}).get(n, joints.get_value(js[n])) for n in r.lp.given + r.lp.free}
            got = C.track(r.lp, given, max(2, f_end), start=at)
        except L.SetupError as exc:
            warnings.append(f"The closed ring of {L._list(r.ties)} stays where it is: {exc}")
            continue
        if got.stops:
            f, exc = got.stops[0]
            warnings.append(f"A closed ring cannot follow everywhere (frame {f:g}: {exc}). What it works out waits at the last "
                            f"place it can reach while your own joints go on, so its parts stand up to {B.mm(got.apart)} apart")
        elif got.open > C.OPEN:
            warnings.append(f"The closed ring of {L._list(r.ties)} turns so fast that it opens {B.mm(got.open)} between two "
                            "frames (only motion blur shows it)")
        for n, vals in got.rows.items():
            jkeys[n] = [(f, v, "LINEAR", "AUTO") for f, v in C.thin(got.times, vals)]
            animation._write(animation._channelbag(js[n].motion, "OBJECT"), path, 0, jkeys[n])
        if anim is not None:
            warnings += _poses_missed(scene, anim, r, given, got)
    return warnings


def _poses_missed(scene, anim, r, given, got) -> list:
    """A Go to pose step whose ring stands the other way round there than when the pose was saved: a ring cannot change that
    on the way."""
    from . import animation, states
    out = []
    for b in anim.blocks:
        pose = scene.fresing.poses.get(b.pose) if b.enabled and b.kind == "POSE" else None
        if pose is None:
            continue
        want, _d = states.pose_targets(scene, pose)
        f = animation.frame_of(anim, b.start + b.duration)
        k = min(range(len(got.times)), key=lambda i: abs(got.times[i] - f))
        if any(n not in want for n in r.lp.free) or any(abs(given[n](f) - want.get(n, given[n](f))) > 1e-3 for n in r.lp.given):
            continue
        n = max(r.lp.free, key=lambda n: abs(got.rows[n][k] - want[n]))
        if abs(got.rows[n][k] - want[n]) > 1e-2:
            j = scene.fresing.joints[n]
            out.append(f"'{animation.block_label(b)}': the closed ring of {L._list(r.ties)} comes there put together the other way "
                       f"round than in the pose ('{n}' at {_shown(j, got.rows[n][k])}, not {_shown(j, want[n])}): start the "
                       "animation from a pose that is put together the same way")
    return out


def _shown(j, v) -> str:
    from ..core import units
    return units.show(v, "angle", mdec=1) if j.kind == "ROTATE" else units.show(v, "size", mdec=1)


def corners(scene) -> set:
    """The moments between two frames at which a built ring has keys: a fast one turns too far in a frame for its parts'
    places to be guessed from the frames alone (the clash check reads them there too)."""
    from . import animation
    out: set = set()
    if not active(scene):
        return out
    for j in scene.fresing.joints:
        ad = j.motion.animation_data if is_worked(j) else None
        if ad is None or ad.action is None:
            continue
        for fc in animation._channelbag(j.motion, "OBJECT").fcurves:
            co = np.empty(2 * len(fc.keyframe_points), np.float32)
            fc.keyframe_points.foreach_get("co", co)
            t = co[0::2].astype(float)
            out |= {round(float(x), 6) for x in t[np.abs(t - np.round(t)) > 1e-3]}
    return out


# ---------------------------------------------------------------------------
# a model update, a copy: the ties as plain data
# ---------------------------------------------------------------------------

def _root_of(ob):
    return joints._root(ob) if ob is not None else None


def touches(scene, t, root) -> bool:
    return root is None or any(_root_of(o) is root for o, _p in ends(scene, t) if o is not None)


def to_spec(scene, t, root=None) -> dict:
    """A tie as plain data (parts by their stable id, ``joints.spec_key``; joints and rods by name)."""
    sp = {"name": t.name, "kind": t.kind, "rod": t.rod, "a": joints.spec_key(t.a, root), "b": joints.spec_key(t.b, root),
          "point": list(t.point), "along": list(t.along), "seat": list(t.seat), "size": t.size}
    if t.kind != "ROD" and t.a is not None and t.b is not None:
        sp["on"] = [f is not None for f in (_feature(t.a, t.point, t.size, t.kind), _seat(t))]
    return sp


def specs_of(scene, root=None, only=None) -> dict:
    """{"ties": […], "marks": {joint: mark}} of the rings (``only``: the names of the ties)."""
    ts = [t for t in scene.fresing.loops if (only is None or t.name in only) and touches(scene, t, root)]
    return {"ties": [to_spec(scene, t, root) for t in ts], "marks": _marks(scene)}


def for_copy(scene, names, rods, left) -> list:
    """The names of the ties that go along with a copy: both parts of it are in there (``names``; ``rods``: the cylinders and
    rods copied). What stays behind is said in ``left``."""
    out = []
    for t in scene.fresing.loops:
        obs = [o for o, _p in ends(scene, t) if o is not None]
        inside = sum(o.name in names for o in obs)
        if inside == 2 and (t.kind != "ROD" or t.rod in rods):
            out.append(t.name)
        elif inside:
            left.append(f"Closed ring: '{tie_name(t)}' joins a part outside the copy: not copied")
    return out


def copy_to(scene, sp: dict, uids: dict, by_uid, names_j: dict, names_c: dict) -> list:
    """The ties of a copy on its own parts (``uids``: original's id -> copy's). Returns notes."""
    ts = [dict(t, a=uids.get(t["a"]), b=uids.get(t["b"])) for t in sp["ties"]]
    marks = {n: m for n, m in sp["marks"].items() if n in names_j}
    return rebuild_from_specs(scene, {"ties": ts, "marks": marks}, by_uid, joint_names=names_j, rod_names=names_c, rename=True)


def before_model_update(scene, root=None) -> dict:
    """The ties that hold a part of the model under ``root`` come off; their data is returned to put them back."""
    if not active(scene):
        return {}
    sp = specs_of(scene, root)
    gone = {t["name"] for t in sp["ties"]}
    for i in reversed(range(len(scene.fresing.loops))):
        if scene.fresing.loops[i].name in gone:
            scene.fresing.loops.remove(i)
    _put_marks(scene, {})
    _PLANS.pop(_key(scene), None)
    return sp


def rebuild_from_specs(scene, sp: dict, by_uid: dict, new_revision: bool = False, joint_names: dict | None = None,
                       rod_names: dict | None = None, rename: bool = False) -> list:
    """The ties again, after the joints and the cylinders. ``joint_names`` / ``rod_names``: what they are called now (a
    copy). Returns notes; ``new_revision``: a ball, pin or slot may be drawn at another place, which is said in mm."""
    if not sp or not (sp.get("ties") or active(scene)):
        return []
    s, notes = scene.fresing, []
    for d in sp["ties"]:
        name = d["name"]
        if d["kind"] == "ROD":
            rod = (rod_names or {}).get(d["rod"], d["rod"])
            if s.cylinders.get(rod) is None:
                notes.append(f"'{d['rod']}' does not hold its closed ring any more: the rod is no longer in the model")
                continue
            t = s.loops.add()
            t.kind, t.rod = "ROD", rod
            t["name"] = t["_old_name"] = unique_name(scene, rod if rename else name)
            continue
        a, b = (by_uid.get(d[k]) if d[k] else None for k in "ab")
        if a is None or b is None:
            notes.append(f"'{name}' does not hold its closed ring any more: a part it joins is no longer in the model")
            continue
        t = s.loops.add()
        t["name"] = t["_old_name"] = unique_name(scene, f"{label(a)} – {label(b)}" if rename else name)
        t.kind, t.a, t.b = d["kind"], a, b
        t.point, t.along, t.seat, t.size = d["point"], d["along"], d["seat"], d["size"]
        if new_revision:
            _again(t, d.get("on") or (False, False), notes)
    names = joint_names or {}
    marks = _marks(scene)
    marks.update({names.get(n, n): m for n, m in sp["marks"].items() if s.joints.get(names.get(n, n)) is not None})
    _put_marks(scene, marks)
    _settle_marks(scene)
    if active(scene):
        said = refresh_all(scene)
        if said and not rename:
            notes.append(f"Closed ring: {said}")
    return notes


def _feature(ob, point, size: float, kind: str, reach: float = 2e-4):
    """The ball (kind BALL) or the pin / hole of ``ob`` nearest to ``point`` (its own coordinates), at most ``reach`` away and of
    about the same size: the point it is at now, or None."""
    p, best, near = Vector(point), None, reach
    rest = Rest()
    up = rest.of(ob).inverted()
    for part in ball_pick.parts_of([ob]):
        M = up @ rest.of(part)
        if kind == "BALL":
            for e in ball_pick.of_part(part, M):
                q = Vector(tuple(e.centre))
                if (q - p).length <= near and abs(e.radius - size) <= 0.25 * max(size, 1e-6):
                    best, near = q, (q - p).length
            continue
        axes = np.asarray(part.data.get("fr_axes", ()), float).reshape(-1, 7)
        k = ball_pick._scale(M)
        for f in ball_pick._faces(part.data):
            a = axes[int(part.data["fr_axis_faces"][3 * f.index + 2])]
            t = (f.points - a[:3]) @ a[3:6]
            r = float(np.linalg.norm(f.points[0] - a[:3] - t[0] * a[3:6])) * k
            if abs(r - size) > 0.25 * max(size, 1e-6):
                continue
            o, d = M @ Vector(a[:3]), (M.to_3x3() @ Vector(a[3:6])).normalized()
            along = max(float(t.min()) * k, min(float(t.max()) * k, (p - o).dot(d)))
            q = o + d * along
            off = (p - q).length
            if off <= near:
                best, near = q, off
    return best


def _seat(t):
    """Where the other part has its side of the tie now, near where it was clicked: a socket, a hole, or for a slot the point
    of the nearest flat face with the same direction. None: nothing there."""
    if t.kind != "SLOT":
        return _feature(t.b, t.seat, t.size, "BALL" if t.kind == "BALL" else "PIN") or \
            _feature(t.b, t.seat, t.size, "PIN")
    return _face_at(t, 2e-4)


def _face_at(t, reach: float):
    rest = Rest()
    up, n, p = rest.of(t.b).inverted(), np.array(Vector(t.along).normalized()), np.array(t.seat)
    best, near = None, reach
    for part in ball_pick.parts_of([t.b]):
        me, M = part.data, np.array(up @ rest.of(part))
        co = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", co)
        lv = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", lv)
        if len(lv) != 3 * len(me.polygons):
            continue
        tri = (co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3])[lv].reshape(-1, 3, 3)
        w = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        size = np.linalg.norm(w, axis=1)
        ok = (size > 0) & (w @ n > 0.9999 * size)
        off = (tri[:, 0] - p) @ n
        flat = p + off[:, None] * n
        # inside the triangle, seen along the face's own direction
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ok &= np.einsum("ij,j->i", np.cross(tri[:, b] - tri[:, a], flat - tri[:, a]), n) >= -1e-6 * np.sqrt(size)
        for i in np.nonzero(ok & (np.abs(off) <= near))[0]:
            if abs(off[i]) <= near:
                best, near = Vector(tuple(flat[i])), abs(float(off[i]))
    return best


def _again(t, on, notes: list) -> None:
    """A new revision: the ball, pin or slot where it is drawn now; what moved, or is gone, is said."""
    word = {"BALL": "ball", "PIN": "pin", "SLOT": "roller"}[t.kind]
    if on[0]:
        far = max(20 * t.size, 0.05)
        q = _feature(t.a, t.point, t.size, "BALL" if t.kind == "BALL" else "PIN", far)
        if q is None and t.kind != "BALL":
            q = _feature(t.a, t.point, t.size, "BALL", far)
        if q is None:
            notes.append(f"'{t.name}': its {word} is not found on '{label(t.a)}' in the new revision: it stays at the old "
                         "place. Check it, or remove it and click it again (4 Motion > Closed rings)")
        elif (q - Vector(t.point)).length > 1e-5:
            notes.append(f"'{t.name}': its {word} on '{label(t.a)}' moved {B.mm((q - Vector(t.point)).length)} in the new "
                         "revision: the ring uses the new place")
            t.point = q
    if on[1]:
        if t.kind == "SLOT":
            q = _face_at(t, max(20 * t.size, 0.05))
        else:
            far = max(20 * t.size, 0.05)
            q = _feature(t.b, t.seat, t.size, "BALL" if t.kind == "BALL" else "PIN", far) or \
                _feature(t.b, t.seat, t.size, "PIN", far)
        what = {"BALL": "socket", "PIN": "hole", "SLOT": "slot"}[t.kind]
        if q is None:
            notes.append(f"'{t.name}': its {what} is not found on '{label(t.b)}' in the new revision. Check it, or remove it and "
                         "click it again (4 Motion > Closed rings)")
        elif (q - Vector(t.seat)).length > 1e-5:
            off = (q - Vector(t.seat)).length
            t.seat = q
            notes.append(f"'{t.name}': its {what} in '{label(t.b)}' moved {B.mm(off)} in the new revision")
    if t.kind != "SLOT" and on[0] and on[1]:
        rest = Rest()
        p, q = rest.of(t.a) @ Vector(t.point), rest.of(t.b) @ Vector(t.seat)
        gap = p - q
        if t.kind == "PIN":
            d = (rest.of(t.b).to_3x3() @ Vector(t.along)).normalized()
            gap -= d * gap.dot(d)
        if gap.length > B.SAME:
            notes.append(f"'{t.name}': its {word} is {B.mm(gap.length)} beside its {what} in the new revision: the ring keeps "
                         "them that far apart. Check the model")
