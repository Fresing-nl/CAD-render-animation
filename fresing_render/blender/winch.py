"""What turns with a winch drum (task 0845b).

A cable drawn from a winch starts on the part that was clicked – often the wire wound on the drum, a part of its own that
covers the barrel. Before, only that part got the joint: the wire turned, drum and flanges stood still. ``look`` finds the
whole turning unit by the shared axis, from the shapes as they lie (no sub-assembly is asked for):

* round parts on the axis that lie over the drum's length: wire, barrel, shaft; a flange against either end;
* what sits inside the drum's own outline and is carried by it: flange bolts, wedges, a rope clamp;
* never what is named a frame, motor, gearbox or bearing, nor what reaches outside the drum's outline without being round;
* ``unsure``: a round part beside the drum on the same shaft (a brake disc, a coupling – or a motor nobody named), a
  flange that is not round. The app takes its guess and asks (``ops_winch.py``: "What turns with the drum?").

``take`` gives them ONE rotate joint: the drum's own when it has one (the wire goes onto it), else the clicked part's,
else members for a new one. ``Undo`` puts every joint back when what follows fails."""

from __future__ import annotations

import math
import re

import numpy as np

from ..core import paths as P
from . import build, flex, joints, tree_maps

STILL = re.compile(r"FRAME|MOTOR|GEAR ?BOX|REDUCER|BEARING|HOUSING|BRACKET|PEDESTAL|PLUMMER|PILLOW|STATOR|GUARD|COVER|"
                   r"FUNDATION|FOUNDATION|LAGER|KAST|HUIS|STEUN|GEH[AÄ]?E?USE|GETRIEBE|RAHMEN|ST[AÄ]E?NDER|BOCK\b|ABDECK")
DRUM = re.compile(r"DRUM|BARREL|TROMMEL|TROMLE|REEL|HASPEL|FLANGE|FLENS|FLANSCH")
WIRE = ("KABEL", "SEIL", "DRAAD", "DRAHT", "TOUW")     # beside spool.COIL_WORDS
GAP = 0.02                      # a flange lies against the drum's end: within this share of the drum's length (or 3 mm)
SMALL = 0.3                     # a round part beside the drum smaller than this share of its radius: not asked about
HUGE = 400000                   # triangles: a hull, a deck – no part of a drum


def name_of(ob) -> str:
    return str(ob.get(build.PROP_NAME, ob.name) or ob.name)


def names_text(obs, most: int = 4) -> str:
    """'WINCH DRUM', 'DRUM FLANGE' (2) and 3 more."""
    count: dict = {}
    for ob in obs:
        count[name_of(ob)] = count.get(name_of(ob), 0) + 1
    words = [f"'{n}'" + (f" ({k})" if k > 1 else "") for n, k in count.items()]
    if len(words) > most:
        words = words[:most - 1] + [f"{len(words) - most + 1} more"]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1] if words else ""


class Shape:
    """A part as the drum's axis sees it: z along it, rho from it."""

    def __init__(self, ob, m, origin, axis):
        self.ob = ob
        self.name = name_of(ob).upper()
        v, self.tris = flex._mesh_arrays(ob.data)
        self.v = v @ m[:3, :3].T + m[:3, 3]
        rel = self.v - origin
        self.z = rel @ axis
        side = rel - np.outer(self.z, axis)
        self.rho = np.linalg.norm(side, axis=1)
        self.lo, self.hi, self.r = float(self.z.min()), float(self.z.max()), float(self.rho.max())
        u, w = P._square(axis)
        x, y = side @ u, side @ w
        self.centred = max(abs(x.max() + x.min()), abs(y.max() + y.min())) <= 0.2 * self.r
        self._round = None
        self._at = (origin, axis)

    @property
    def round(self) -> bool:
        if self._round is None:
            self._round = bool(self.centred and P.is_round(self.v, *self._at, self.tris))
        return self._round

    @property
    def length(self) -> float:
        return self.hi - self.lo

    def over(self, lo: float, hi: float) -> float:
        """How much of the shorter of the two lies beside the other (0 … 1)."""
        return max(0.0, min(self.hi, hi) - max(self.lo, lo)) / max(min(self.length, hi - lo), 1e-9)


class Found:
    """``turns`` (parts), ``unsure`` [(part, the app's guess)], ``still`` (near, never turned), ``barrel`` (None: no drum
    was found under the wire), ``wire`` (the wound wire that is a part of its own, or None)."""

    def __init__(self):
        self.turns, self.unsure, self.still = [], [], []
        self.barrel = self.wire = None

    def guess(self) -> list:
        return self.turns + [ob for ob, yes in self.unsure if yes]


def _own_flanges(s: Shape) -> bool:
    """The part is a drum by its shape: at both ends it stands out over its middle."""
    n = s.z - 0.5 * (s.lo + s.hi)
    body = np.abs(s.z[s.rho > 0.9 * s.r] - 0.5 * (s.lo + s.hi)) if s.r > 0.0 else np.zeros(0)
    if not len(body):
        return False
    half = float(body.max())
    low, high = (n < -0.5 * half) & (s.rho > 0.9 * s.r), (n > 0.5 * half) & (s.rho > 0.9 * s.r)
    if not (low.any() and high.any()) or half <= 0.0:
        return False
    mid = 0.5 * (s.lo + s.hi)
    tri = s.v[s.tris].mean(axis=1) if len(s.tris) else np.zeros((0, 3))     # (a plain cylinder has corners at its ends only)
    if not len(tri):
        return False
    origin, axis = s._at
    rel = tri - origin
    z = rel @ axis
    r = np.linalg.norm(rel - np.outer(z, axis), axis=1)
    inner = np.abs(z - mid) < 0.5 * half
    return bool(inner.any() and float(r[inner].max()) < 0.9 * s.r)


def wire_word(name: str) -> bool:
    """Does the name mean a wire or coil? The last word counts: "DRUM WIRE" and "WIRE ON DRUM" do, "ROPE DRUM" and
    "KABELTROMMEL" do not."""
    from . import spool
    n = re.split(r"\s(?:ON|OP|AUF|OF|FOR|VOOR|IN)\s", name.upper().replace("_", " "))[0]
    wire = max(n.rfind(w) for w in spool.COIL_WORDS + WIRE)
    return wire >= 0 and wire > max((m.start() for m in DRUM.finditer(n)), default=-1)


def is_wire(s: Shape) -> bool:
    """A wound wire or coil: named so and without flanges of its own."""
    return wire_word(s.name) and not _own_flanges(s)


def named_wire(ob) -> bool:
    return wire_word(name_of(ob))


def _body(core: list) -> tuple:
    """(radius, from, to) of the drum's body: its length without the thin shaft ends."""
    r = max(s.r for s in core)
    z = np.concatenate([s.z[s.rho >= 0.5 * r] for s in core])
    return r, float(z.min()), float(z.max())


def _candidates(scene, place) -> tuple:
    """Every part that may belong to a drum, with its box in the world: (objects, lowest, highest corners)."""
    skip = {it.part.name for it in scene.fresing.cables if it.part is not None}
    skip |= {ob.name for ob in flex.flex_parts(scene) if ob is not None}
    obs = [ob for ob in build.iter_parts(scene) if ob.name not in skip and not ob.get("fr_drawn") and ob.data is not None
           and len(ob.data.vertices)]
    if not obs:
        return [], np.zeros((0, 3)), np.zeros((0, 3))
    world = np.stack([place(ob) for ob in obs])
    box = np.array([[tuple(c) for c in ob.bound_box] for ob in obs], dtype=float).reshape(-1, 8, 3)
    corners = np.einsum("kij,kcj->kci", world[:, :3, :3], box) + world[:, None, :3, 3]
    return obs, corners.min(axis=1), corners.max(axis=1)


def look(scene, part, origin, axis, place=None) -> Found:
    """What turns with the drum ``part`` belongs to (the wire on it, its barrel or its body), about the axis through
    ``origin`` along ``axis`` (world). ``place(ob)``: a part's 4 x 4 place (default: where it stands now)."""
    from . import spool
    from .logic import world as now
    place = place or (lambda ob: np.asarray(now(ob), dtype=float))
    origin = np.asarray(origin, dtype=float)
    axis = np.asarray(axis, dtype=float)
    axis = axis / max(float(np.linalg.norm(axis)), 1e-12)
    out = Found()
    out.turns = [part]
    if part.type != "MESH" or part.data is None or not len(part.data.vertices):
        return out
    obs, lo, hi = _candidates(scene, place)
    shapes: dict = {}

    def shape(ob) -> Shape:
        if ob.name not in shapes:
            shapes[ob.name] = Shape(ob, place(ob), origin, axis)
        return shapes[ob.name]

    def near(core: list, margin: float) -> list | None:
        a = np.min([s.v.min(axis=0) for s in core], axis=0) - margin
        b = np.max([s.v.max(axis=0) for s in core], axis=0) + margin
        got = [obs[k] for k in np.nonzero(((lo <= b) & (hi >= a)).all(axis=1))[0]]
        got = [ob for ob in got if ob is not part and len(ob.data.polygons) <= HUGE]
        return [shape(ob) for ob in got] if len(got) <= spool.ROUND_CHECK_MOST else None

    first = shape(part)
    if first.length < first.r or first.r < 0.02:    # (a flange, a thin shaft clicked: looked at from its drum)
        beside = near([first], max(0.003, 0.1 * first.length)) or []
        beside = [s for s in beside if s.length * s.r > first.length * first.r and not STILL.search(s.name) and s.round]
        drum = max(beside, key=lambda s: s.length * s.r, default=None)
        if drum is not None and drum.length >= drum.r and drum.ob is not part:
            again = look(scene, drum.ob, origin, axis, place)
            if part in again.guess():
                if part not in again.turns:         # (clicked: it is the drum's, nothing to ask)
                    again.turns.append(part)
                    again.unsure = [(ob, yes) for ob, yes in again.unsure if ob is not part]
                return again
    core = [first]
    ends = None
    for _round in range(2):                     # (twice: a barrel or flange found shows the drum's true length)
        r, z0, z1 = _body(core)
        tol = max(0.003, GAP * (z1 - z0))
        cand = near(core, tol)
        if cand is None:                        # a crowd: the clicked part alone, as before
            return out
        have = {s.ob.name for s in core}
        cand = [s for s in cand if s.ob.name not in have and not STILL.search(s.name)]
        along = [s for s in cand if s.over(z0, z1) >= 0.499 and s.round]
        core += along
        if ends is None:
            r, z0, z1 = _body(core)
            inner = min((s.r for s in core if s.over(z0, z1) > 0.8 and s.r > 0.3 * r), default=r)
            have = {s.ob.name for s in core}
            for end in (z0, z1):                # a flange lies against the end and stands out over barrel or wire
                core += [s for s in cand if s.ob.name not in have and s.r > 1.02 * inner and s.length < 0.5 * (z1 - z0)
                         and s.lo - tol <= end <= s.hi + tol and s.round]
                have = {s.ob.name for s in core}
            ends = True
    r, z0, z1 = _body(core)
    have = {s.ob.name for s in core}
    tol = max(0.003, GAP * (z1 - z0))
    far_lo, far_hi = min(s.lo for s in core) - tol, max(s.hi for s in core) + tol
    flanged = [any(s.r >= 0.9 * r and s.lo - tol <= e <= s.hi + tol for s in core) for e in (z0, z1)]
    clicked = shape(part)
    wire = clicked if is_wire(clicked) else next((s for s in core if is_wire(s)), None)
    bare = [s for s in core if not is_wire(s)]
    for s in near(core, tol) or []:
        if s.ob.name in have:
            continue
        if STILL.search(s.name):
            out.still.append(s.ob)
        elif s.round:                           # beside the drum on its axis: a brake disc, a coupling, a second drum …
            if s.lo > far_hi or s.hi < far_lo:
                continue
            if s.r < SMALL * r:
                core.append(s)                  # (a washer, a nut, a shaft end: its turning is not seen)
            else:                               # (flat: a disc on the shaft; long: a motor, a second drum)
                out.unsure.append((s.ob, s.length <= s.r))
        elif s.r <= 1.02 * r and max(0.0, min(s.hi, z1) - max(s.lo, z0)) >= 0.5 * s.length:
            core.append(s)                      # inside the drum's outline: a flange bolt, a wedge, a clamp
        elif s.centred and s.length < 0.5 * (z1 - z0) and \
                any(not f and s.lo - tol <= e <= s.hi + tol for f, e in zip(flanged, (z0, z1))) and s.r <= 3.0 * r:
            out.unsure.append((s.ob, True))     # a flange that is not round (a square plate, one with lugs)
        else:
            out.still.append(s.ob)
    others = [w for w in (shape(ob) for ob, _yes in out.unsure) if is_wire(w)]
    if others:                                  # (a second drum on the shaft, with its own wire: its flanges are its own)
        out.unsure = [(ob, yes and not any(shape(ob).lo - tol <= w.hi and shape(ob).hi + tol >= w.lo for w in others))
                      for ob, yes in out.unsure]
    out.turns = [s.ob for s in core]
    barrels = [s for s in bare if s.r > 0.2 * r and s.over(z0, z1) > 0.8 and s.length >= 0.4 * (z1 - z0)]
    if barrels:
        out.barrel = max(barrels, key=lambda s: s.length * s.r).ob
    out.wire = wire.ob if wire is not None else None
    return out


# ---------------------------------------------------------------------------
# the joint
# ---------------------------------------------------------------------------

def heads(parts: list) -> list:
    """The parts as a joint's members: a sub-assembly all of whose parts are in ``parts`` stands for them."""
    maps, inside = tree_maps.Maps(reads=True), {}
    want = {ob.name for ob in parts}

    def whole(asm) -> bool:
        if asm.name not in inside:
            got = [o for o in maps.children_recursive(asm) if o.get(build.PROP_KIND) == "part" and not o.get("fr_drawn")]
            inside[asm.name] = bool(got) and all(o.name in want and build.logical_parent(o) is not None for o in got)
        return inside[asm.name]

    out = []
    for ob in parts:
        top, p = ob, build.logical_parent(ob)
        while p is not None and p.get(build.PROP_KIND) == "assembly" and not p.get(build.PROP_ROOT) and whole(p):
            top, p = p, build.logical_parent(p)
        if top not in out:
            out.append(top)
    return out


def free_like(scene, part, parts: list) -> list:
    """Those of ``parts`` that move as ``part`` does now (by the same joint, or by none): one joint can take them all."""
    mine = joints.joint_of_object(scene, part)
    keep = []
    for ob in parts:
        j = joints.joint_of_object(scene, ob)
        if (j.name if j is not None else "") == (mine.name if mine is not None else ""):
            keep.append(ob)
    return keep if part in keep else [part]


class Undo:
    """What ``take`` changed: (joint, parts put on it), and where a part came from. ``back`` puts it all back."""

    def __init__(self):
        self.moved = []                         # [(joint now, part, joint before or "")]

    def back(self, scene) -> None:
        for now, ob, was in reversed(self.moved):
            j, old = joints.find(scene, now), joints.find(scene, was) if was else None
            if old is not None:
                joints.add_members(scene, old, [ob])
            elif j is not None:
                joints.remove_members(scene, j, [ob])
        self.moved = []


def _put_on(scene, name: str, parts: list, undo: Undo) -> list:
    """``parts`` onto the joint ``name`` (those another joint does not move already). Returns the ones it took."""
    j = joints.find(scene, name)
    have = {ob.name for ob in joints.members(j)}
    todo = [ob for ob in heads(parts) if ob.name not in have and not joints._moved_by(ob, j.motion)]
    if not todo:
        return []
    was = {ob.name: (joints.joint_of_object(scene, ob).name if joints.joint_of_object(scene, ob) is not None else "")
           for ob in todo}
    joints.add_members(scene, j, todo)
    undo.moved += [(name, ob, was[ob.name]) for ob in todo]
    return todo


def take(scene, part, found: Found, turning, mine: str = "") -> tuple:
    """One joint for the drum. ``turning(ob)`` = the name of the rotate joint that turns a part about the drum's axis
    ("" = none); ``mine``: the cable (its own joints may give way). Returns (joint name or "" = a new one is needed,
    members for a new one, the cable's own joint that gave way or "", ``Undo``, notes)."""
    from . import paths
    undo, notes = Undo(), []
    own, base = turning(part), turning(found.barrel) if found.barrel is not None else ""

    def apps(name: str) -> bool:
        j = joints.find(scene, name)
        return bool(mine) and j is not None and j.motion is not None and j.motion.get(paths.TAG) == mine

    if own and base and own != base:
        if not apps(own):
            if not apps(base):
                notes.append(f"'{name_of(part)}' turns with joint '{own}' and '{name_of(found.barrel)}' with '{base}': left "
                             "as they are. For one drum, put both in one joint (4 Motion > Joints)")
                return own, [], "", undo, notes
            own, base = base, own               # (the clicked part's joint is the user's: it is kept)
            _put_on(scene, base, [found.barrel], undo)
            return base, [], own, undo, notes
        _put_on(scene, base, [part], undo)
        return base, [], own, undo, notes
    if base and not apps(base):                 # the drum has its joint: it keeps it, what is loose goes on it
        free = [ob for ob in found.turns if joints.joint_of_object(scene, ob) is None]
        got = _put_on(scene, base, free, undo)
        if got:
            notes.append(f"{names_text(got)} {'turns' if len(got) == 1 else 'turn'} with the drum's joint '{base}' now")
        return base, [], "", undo, notes
    own = own or base
    if own:
        if found.barrel is not None:            # only the wire turned: drum and flanges join it
            free = [ob for ob in found.guess() if joints.joint_of_object(scene, ob) is None]
            got = _put_on(scene, own, free, undo)
            if got:
                notes.append(f"{names_text(got)} {'turns' if len(got) == 1 else 'turn'} with joint '{own}' too now")
        return own, [], "", undo, notes
    return "", heads(free_like(scene, part, found.guess())), "", undo, notes


def turns_with(scene, j) -> list:
    """Every part the joint's members bring along."""
    maps = tree_maps.Maps(reads=True)
    out = {}
    for m in joints.members(j):
        for o in [m] + maps.children_recursive(m):
            if o.get(build.PROP_KIND) == "part" and not o.get("fr_drawn"):
                out[o.name] = o
    return list(out.values())


# ---------------------------------------------------------------------------
# a project from before task 0845b
# ---------------------------------------------------------------------------

TOLD = "fr_winch_told"          # on the scene: 1 = said once that a winch of this project turns in part only


def _in_part(scene, item) -> bool:
    """The app made this drawn cable's drum turn in part only: the wire without the drum, or each with its own joint."""
    from . import paths, spool
    if not item.drawn or not item.enabled:
        return False
    sp = spool.of_cable(scene, item)
    if sp is not None:
        if sp.kind != "DRUM" or not sp.made_joint or not flex._alive(scene, sp.part):
            return False
        part, name = sp.part, sp.joint
    else:
        first = item.contacts[0] if len(item.contacts) else None
        if first is None or not first.made_joint or not first.full or not flex._alive(scene, first.part):
            return False
        part, name = first.part, first.joint
    j = joints.find(scene, name)
    if j is None or j.frame is None:
        return False
    memo: dict = {}
    m = paths._cad(j.frame, memo)
    if abs(float(m[2, 2])) > paths.CAROUSEL_UP:
        return False
    found = look(scene, part, m[:3, 3], m[:3, 2], lambda ob: paths._cad(ob, memo))
    turning = {ob.name for ob in turns_with(scene, j)}
    lost = [ob for ob in (found.barrel, found.wire) if ob is not None and ob.name not in turning and ob != item.part]
    # (one the user gave a joint of its own is the user's)
    return any(joints.joint_of_object(scene, ob) is None or
               joints.joint_of_object(scene, ob).motion.get(paths.TAG) == item.name for ob in lost)


def say_old(scene) -> bool:
    """A project just opened with a built animation: says once that a winch in it was made to turn in part only, and what
    to do."""
    from . import animation, compat
    if scene.get(TOLD) or compat.blocked() or not scene.fresing.anim_baked:
        return False
    for item in scene.fresing.cables:
        if not _in_part(scene, item):
            continue
        from . import spool
        sp = spool.of_cable(scene, item)
        off = f"take '{spool.label(sp)}' off the list, " if sp is not None else ""
        text = (f"The winch of cable '{item.name}' was made with an earlier version and does not turn as one: in 4 Motion > "
                f"Drums and carousels {off}press Add drum and click the drum, then Build & play")
        scene[TOLD] = 1
        scene[animation.STALE] = True
        scene.fresing.last_message = text
        print("Fresing Render:", text)
        return True
    return False


# ---------------------------------------------------------------------------
# the question
# ---------------------------------------------------------------------------

def question(scene, joint: str, everything: bool = False) -> list:
    """What the app is not sure of about the drum that turns with ``joint``: [(name, objects, it turns now)] – parts of
    one name together. Empty: nothing to ask. ``everything``: also what it is sure of (all but the barrel): what turns
    and what stands still near the drum."""
    j = joints.find(scene, joint)
    if j is None or j.frame is None:
        return []
    m = np.asarray(j.frame.matrix_world, dtype=float)
    now = turns_with(scene, j)
    if not now:
        return []
    names = {ob.name for ob in now}

    def size(ob) -> float:
        d = ob.dimensions
        return float(d.x * d.y * d.z)
    solid = [ob for ob in now if not named_wire(ob)] or now
    barrel = max(solid, key=size)
    found = look(scene, barrel, m[:3, 3], m[:3, 2])
    asked = [ob for ob, _yes in found.unsure]
    if everything:
        rest = list({ob.name: ob for ob in found.turns + now + found.still}.values())
        asked += [ob for ob in rest if ob not in asked and ob != barrel and ob != found.barrel]
    groups: dict = {}
    for ob in asked:
        groups.setdefault((name_of(ob), ob.name in names), []).append(ob)
    return [(n, obs, on) for (n, on), obs in groups.items()]


def set_turning(scene, joint: str, on: list, off: list) -> None:
    """The user's answer: the parts ``on`` turn with the drum's joint, ``off`` do not. Raises RuntimeError in words."""
    j = joints.find(scene, joint)
    if j is None:
        raise RuntimeError(f"The joint '{joint}' is gone")
    now = {ob.name for ob in turns_with(scene, j)}
    add = [ob for ob in on if ob.name not in now]
    drop = {ob.name for ob in off if ob.name in now}
    if add:
        joints.add_members(scene, j, heads(add))
        j = joints.find(scene, joint)
    if not drop:
        return
    keep = [ob for ob in turns_with(scene, j) if ob.name not in drop]
    if not keep:
        raise RuntimeError("Something of the drum must turn")
    old = joints.members(j)
    new = heads(keep)
    gone = [ob for ob in old if ob not in new]
    if gone:
        joints.remove_members(scene, j, gone)
        j = joints.find(scene, joint)
    more = [ob for ob in new if ob not in old]
    if more:
        joints.add_members(scene, j, more)


def turn_angle(ob, axis) -> float:
    """How far ``ob`` stands turned about ``axis`` (world) from its CAD place's basis, rad – for tests and checks."""
    a = np.asarray(axis, dtype=float)
    m = np.asarray(ob.matrix_world, dtype=float)[:3, :3]
    m = m / np.cbrt(abs(np.linalg.det(m)))
    skew = np.array((m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]))
    return math.atan2(float(skew @ a), float(np.trace(m)) - 1.0)
