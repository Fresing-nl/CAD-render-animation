"""Drives put together in the scene (task 0859f): a motor on a gearbox, a sprocket on its shaft, the chain run by the app's
own tracks, a hydraulic cylinder made the app's own cylinder. For a panel or a tool (0859b); each call is one change of the
project, to be made inside an operator with an undo step; refusals are a ``parts.PartError`` with a sentence for the user.

``put(scene, root, on)``   the part ``root`` goes on the shaft (or into the bore) of ``on`` – another library part, or a part of a
                           machine with the shaft that was clicked (``Shaft``) – and turns with it from then on.
``run(scene, root)``       a chain or a toothed belt runs with its first wheel (``tracks.add``); ``stop`` takes that off again.
``cylinder(scene, root)``  a hydraulic cylinder between two parts of a machine becomes a ``blender/cylinders.py`` one.
``change(scene, root, s)`` other settings, also for one that runs or is such a cylinder (``parts.change`` alone does for all others).

Nothing of this is stored but what the app's joints, tracks and cylinders store: what sits on what is the hold of ``parts.attach``,
what turns with what the joints' own "follows".
"""
from __future__ import annotations

import math
from typing import NamedTuple

import bpy
from mathutils import Matrix, Vector

from . import build, joints, parts
from .parts import MM, PartError
from ..core.parts import get, say
from ..core.parts.drives import Port, other_bore

FREE = 1e6                                                               # a bore a shaft may stick out of at the back


class Shaft(NamedTuple):
    """A shaft or a bore of a machine's part, as clicked (world, metres): the middle of its shoulder (of the bore's mouth), the way
    out of the machine (into the bore), its diameter, how long it is."""
    point: tuple
    along: tuple
    dia: float
    length: float
    gives: bool = True


# ---- shaft ends and bores ---------------------------------------------------------------------------------------------

def ports(root) -> list:
    """The shaft ends and bores of a library part (its own mm). A kind that names none has one for each wheel of its that turns."""
    return ports_of(parts.kind_of(root), parts.settings(root))


def ports_of(kind, s) -> list:
    if hasattr(kind, "ports"):
        return kind.ports(s)
    out = []
    for i, j in enumerate(kind.joints(s)):
        dia = s.get("bore", s.get(f"bore{i + 1}"))
        if j.type != "ROTATE" or not dia:
            continue
        a = Vector(j.along)
        w = FREE if "w" not in s else float(s["w"])
        mid = kind.id == "wheel"                                         # its middle at the origin, a gear's lower face
        n = "bore" if "bore" in s else f"bore {i + 1}"
        lo = Vector(j.at) - a * (w / 2 if mid else 0.0)
        up = tuple(a.orthogonal().normalized()) if abs(a.x) > 1e-6 else (1.0, 0.0, 0.0)
        out += [Port(n, j.name, tuple(lo), tuple(a), dia, up, False, w), Port(n + " back", j.name, tuple(lo + a * w), tuple(-a), dia, up, False, w)]
    return out


def frame(p) -> Matrix:
    """A port's frame in its part (m): z along it, x to the key."""
    z = Vector(p.along).normalized()
    x = Vector(p.up)
    x = (x - z * x.dot(z)).normalized()
    return Matrix.LocRotScale(Vector(p.at) * MM, Matrix((x, z.cross(x), z)).transposed(), None)


def _still(root) -> Matrix:
    """Where a part is, its own joints left out."""
    from . import logic
    return logic.world(root)


def _taken(scene, new, root, p) -> str:
    """The name of the library part (not ``new``) that sits on this shaft end or in this bore already, or ""."""
    M = _still(root) @ frame(p)
    at, z = M.translation, M.col[2].xyz
    for r in parts.roots(scene):
        if r in (root, new) or parts.host(r) != root and parts.host(root) != r:
            continue
        for q in ports(r):
            N = _still(r) @ frame(q)
            if q.gives == p.gives or N.col[2].xyz.dot(z) < 0.9999:
                continue
            d = N.translation - at
            if (d - z * d.dot(z)).length < 1e-4 and abs(d.dot(z)) < min(p.length, q.length, 2000) * MM:
                return parts._name(r)
    return ""


def _choose(scene, root, on, port, on_port) -> tuple:
    """(the port of ``root``, the port of ``on``) that go together; the asked ones, else the first free pair."""
    def of(r, name):
        ps = ports(r)
        if name:
            ps = [p for p in ps if p.name == name]
            if not ps:
                raise PartError(f"'{parts._name(r)}' has no {name}: {', '.join(p.name for p in ports(r)) or 'nothing turns on it'}")
        if not ps:
            raise PartError(f"A {parts.kind_of(r).label.lower()} has no shaft and no bore")
        return ps
    mine, theirs = of(root, port), of(on, on_port)
    # its way out first: a gearbox drives with its slow shaft, a coupling with the end that is free
    theirs = sorted(theirs, key=lambda p: (bool(_taken(scene, root, on, p)), p.name.startswith("input")))
    for q in theirs:
        for p in mine:
            if p.gives != q.gives:
                return p, q
    return mine[0], theirs[0]


# ---- one on the other's shaft -----------------------------------------------------------------------------------------

def put(scene, root, on, port: str = "", on_port: str = "", shaft: Shaft | None = None, between: bool = True,
        angle: float = 0.0) -> str:
    """Put ``root`` on ``on``: shaft in bore, key on key, held by it and turned by it. ``on``: a library part (its root or
    a part of it), or a part of a machine together with ``shaft``. ``port`` / ``on_port``: names of ``ports`` ("" = the first
    that fit). Two shafts get a coupling ``between`` them. ``angle``: the new part turned that many degrees round the shaft, its
    key still on the other's (where a chain's second shaft goes). The bore takes the shaft's size. Returns what there is to say."""
    host = parts.root_of(on)
    if host is not None and shaft is None:
        if host == root:
            raise PartError("It cannot go on its own shaft")
        p, q = _choose(scene, root, host, port, on_port)
        _no_circle(scene, root, host, _joint_at(scene, host, q.joint))
        if p.gives and q.gives and between:
            return _with_coupling(scene, root, host, p, q, angle)
        if p.gives == q.gives:
            raise PartError("Both are shafts: put a coupling between them" if p.gives else "Both have a bore: put a shaft in one of them first")
        full = _taken(scene, root, host, q)
        fits = _fitted(scene, root, host, p, q)
        p, q = _port(root, p.name), _port(host, q.name)
        note, p, q = _same_size(scene, root, host, p, q)
        note = say(f"'{full}' sits there already" if full else "", fits, note)
        at, holds = _still(host) @ frame(q), host
        length = q.length
    else:
        if shaft is None:
            raise PartError("Click the shaft or the hole it goes on")
        p = _choose_for(root, port, shaft.gives)
        holds = _carrier(scene, on)
        _no_circle(scene, root, holds, joints.joint_of_object(scene, on))
        note, p, _q = _same_size(scene, root, None, p, Port("shaft", "", (0, 0, 0), (0, 0, 1), shaft.dia / MM, (1, 0, 0), shaft.gives, shaft.length / MM))
        at, length = parts.frame_on(shaft.point, shaft.along), shaft.length / MM
    at = at @ Matrix.Translation((0, 0, _off(p, length) * MM))
    turned = math.radians(angle)
    _place(scene, root, at @ Matrix.Rotation(turned, 4, "Z") @ frame(p).inverted(), holds)
    return say(note, _together(scene, root, p, on if host is None else host, None if host is None else q, turned))


def _off(p, length) -> float:
    """How far (mm, along the shaft or bore of ``length`` it goes on) port ``p`` lies from it: a shaft longer than the bore is deep goes in up
    to its end."""
    bore, end = (length, p.length) if p.gives else (p.length, length)
    off = max(0.0, end - bore) if bore < FREE else 0.0
    return -off if p.gives else off


def _no_circle(scene, root, holds, lead) -> None:
    """Said before anything is touched: it cannot sit on, or turn with, what sits on it or turns with it."""
    p = holds
    while p is not None:
        if p == root:
            raise PartError(f"'{holds.get(build.PROP_NAME, holds.name)}' sits on '{parts._name(root)}' already: the two cannot hold each other")
        p = build.above(p)
    mine, seen = {j.name for j in map(lambda k: parts._joint(scene, parts.objects(root), k), parts.kind_of(root).joints(parts.settings(root))) if j}, set()
    while lead is not None and lead.name not in seen:
        if lead.name in mine:
            raise PartError(f"'{holds.get(build.PROP_NAME, holds.name) if holds is not None else lead.name}' turns with '{parts._name(root)}' already: "
                            "the two cannot turn each other")
        seen.add(lead.name)
        lead = joints.find(scene, lead.follows) if lead.follows else None


def _choose_for(root, port, gives):
    ps = [p for p in ports(root) if (not port or p.name == port) and p.gives != gives]
    if not ps:
        raise PartError(f"A {parts.kind_of(root).label.lower()} does not go on a shaft" if gives else f"A {parts.kind_of(root).label.lower()} has no shaft for a hole")
    return ps[0]


def _carrier(scene, ob):
    """What carries a turning part of a machine (it does not turn itself)."""
    j = joints.joint_of_object(scene, ob)
    if j is None:
        return ob
    up = j.frame.parent
    while up is not None and up.get(build.PROP_KIND) not in build.MODEL_KINDS:
        up = up.parent
    return up


def _port(root, name):
    return next(p for p in ports(root) if p.name == name)


def _fitted(scene, root, host, p, q, both=True) -> str:
    """What two kinds know of each other: a gearbox takes the flange of the motor, the motor gets one (``Kind.mate``)."""
    notes = []
    for r, mine, other in ((root, p, host), (host, q, root))[:2 if both else 1]:
        kind = parts.kind_of(r)
        if hasattr(kind, "mate"):
            want = kind.mate(parts.settings(r), mine, parts.kind_of(other).id, parts.settings(other), r == root)
            if want:
                notes.append(change(scene, r, want))
    return say(*notes)


def _same_size(scene, root, host, p, q) -> tuple:
    """The bore gets the shaft's size – a plain shaft put into one the bore's –, the new part before the one that stands there:
    (a note, the two ports as they are then)."""
    if abs(p.dia - q.dia) < 5e-3:
        return "", p, q
    kinds = [(root, p, q)] * (root is not None) + [(host, q, p)] * (host is not None)
    note = ""
    for r, mine, other in kinds:
        kind, s = parts.kind_of(r), parts.settings(r)
        said = ""
        if kind.id == "shaft" and r == root:
            want = {"d": other.dia}
        elif not mine.gives and r == root and hasattr(kind, "bored"):
            t = kind.bored(s, 1 if "2" in mine.name else 0, other.dia)
            want, said = t.s, t.note
        else:
            want = {} if mine.gives else other_bore(s, mine, other.dia)
        if not mine.gives and not want and kind.id not in ("motor", "gearbox_line"):
            want = kind.fit(s, other.dia).s
        if not want:
            continue
        note = say(said, change(scene, r, want))
        got = _port(r, mine.name)
        if r == root:
            p = got
        else:
            q = got
        if abs(p.dia - q.dia) < 5e-3:
            return note, p, q
    a, b = (p, q) if p.gives else (q, p)
    return say(note, f"The shaft is Ø {a.dia:g} mm, the bore Ø {b.dia:g} mm"), p, q


def _place(scene, root, world: Matrix, holds) -> None:
    parts.let_go(scene, root)
    root.matrix_basis = parts._motion_now(holds).inverted() @ parts._placed(world)
    build.set_mat(root, build.PROP_REST_BASIS, root.matrix_basis)
    bpy.context.view_layer.update()
    if holds is not None:
        parts.attach(scene, root, holds)


# ---- what sits on a part goes along with its sizes --------------------------------------------------------------------

class Seat(NamedTuple):
    """How ``root`` sits on ``host`` (None: on a machine's part): port ``p`` of its on port ``q``, ``far`` mm off where ``put`` puts it, turned
    ``angle`` radians; ``alike``: the shaft filled the bore."""
    root: object
    host: object
    p: str
    q: str
    far: float
    angle: float
    alike: bool


def _seat(root, host):
    """The seat of one library part on another, or None."""
    best = None
    for q in ports(host):
        N = _still(host) @ frame(q)
        for p in ports(root):
            if p.gives == q.gives:
                continue
            rel = N.inverted() @ _still(root) @ frame(p)
            z, d = rel.col[2].xyz, rel.translation / MM
            if z.z < 1 - 1e-6 or Vector((d.x, d.y)).length > 0.1:
                continue
            far = d.z - _off(p, q.length)
            if best is None or abs(far) < abs(best.far):
                best = Seat(root, host, p.name, q.name, far, math.atan2(rel[1][0], rel[0][0]), abs(p.dia - q.dia) < 5e-3)
    return best


def _seats(scene, root) -> list:
    """Its own seat first, then of all that sit on it."""
    host = parts.host(root)
    out = [_seat(root, parts.root_of(host))] if host is not None and parts.is_part(host) else []
    out += [_seat(r, root) for r in parts.roots(scene) if parts.host(r) == root]
    return [x for x in out if x is not None]


def _seat_again(scene, x: Seat, new) -> str:
    """After ``new`` got other sizes: the one that sits on it takes them over as far as it can, and sits as it sat."""
    note = ""
    if x.host == new:
        note = _fitted(scene, x.root, x.host, _port(x.root, x.p), _port(x.host, x.q), both=False)        # (a gearbox's flange)
    p, q = _port(x.root, x.p), _port(x.host, x.q)
    if x.alike and abs(p.dia - q.dia) > 5e-3:
        more, p, q = _same_size(scene, x.root if x.host == new else None, None, p, q)
        note = say(note, more)
    at = _still(x.host) @ frame(q) @ Matrix.Translation((0, 0, (x.far + _off(p, q.length)) * MM)) @ Matrix.Rotation(x.angle, 4, "Z") @ frame(p).inverted()
    if (at.translation - _still(x.root).translation).length > 1e-7 or at.to_quaternion().rotation_difference(_still(x.root).to_quaternion()).angle > 1e-6:
        _place(scene, x.root, at, x.host)
    return note


def _on_machine(scene, root):
    """The port of ``root`` that sits on a machine's shaft: the one on the axis it turns with, of two the one nearest to what
    turns there. None = on none."""
    if parts.host(root) is None or parts.is_part(parts.host(root)):
        return None
    found = []
    for p in ports(root):
        j, first = _joint_at(scene, root, p.joint), None
        while j is not None and j.follows:
            first, j = j, joints.find(scene, j.follows)
            if j is not None and parts.root_of(j.motion) != root:
                o, d = joints.axis_world(j)
                M = _still(root) @ frame(p)
                off = M.translation - o
                if first is not None and abs(d.dot(M.col[2].xyz)) > 1 - 1e-6 and (off - d * off.dot(d)).length < 1e-4:
                    lo, hi = build.world_bounds([x for m in joints.members(j) for x in ([m] if m.type == "MESH" else m.children_recursive) if x.type == "MESH"] or
                                                joints.members(j))
                    found.append(((M.translation - Vector(((lo + hi) / 2).tolist())).length, p))
                break
    return min(found, key=lambda f: f[0])[1] if found else None


def _resized(scene, root, s) -> str:
    """``parts.change``, and everything that sits on it, or that it sits on, stays together."""
    seats, held = _seats(scene, root), _on_machine(scene, root)
    was = _still(root) @ frame(held) if held is not None else None
    note = parts.change(scene, root, s)
    if held is not None:
        at = was @ frame(_port(root, held.name)).inverted()
        if (at.translation - _still(root).translation).length > 1e-7:
            _place(scene, root, at, parts.host(root))
    return say(note, *(_seat_again(scene, x, root) for x in seats))


def _with_coupling(scene, root, host, p, q, angle) -> str:
    kind = get("coupling")
    s = kind.fit(kind.settle(kind.start).s, max(p.dia, q.dia)).s
    c = parts.make(scene, "coupling", {**s, "bore1": q.dia, "bore2": p.dia})
    try:
        a = put(scene, c, host, "bore 1", q.name)
        b = put(scene, root, c, p.name, "bore 2", angle=angle)
    except PartError:
        remove(scene, c)
        raise
    return say("A coupling joins the two shafts", a, b)


def remove(scene, root) -> None:
    """Take a part away, its joints, track or cylinder first; what sits on it stays, free."""
    stop(scene, root)
    c = cylinder_of(scene, root)
    if c is not None:
        from . import cylinders
        cylinders.remove(scene, c)
    for r in parts.roots(scene):
        if parts.host(r) == root:                                        # what sat on it stays where it is
            parts.let_go(scene, r)
    if parts.can_turn(root):
        parts.turn(scene, root, False)
    col, obs = root.users_collection[0], [*parts.objects(root).values(), root]
    meshes = [o.data for o in obs if o.type == "MESH"]
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    if not col.objects and not col.children:
        bpy.data.collections.remove(col)


# ---- turning together -------------------------------------------------------------------------------------------------

def _joint_at(scene, root, name):
    """The app's joint of a library part's joint ``name``."""
    kind, s = parts.kind_of(root), parts.settings(root)
    j = next((j for j in kind.joints(s) if j.name == name), None)
    return None if j is None else parts._joint(scene, parts.objects(root), j)


def _together(scene, root, p, on, q, turned=0.0) -> str:
    """The joint at ``root``'s port follows the one at the other's, through what is inside ``root``: put on by its slow shaft, a
    gearbox's fast shaft turns that much faster."""
    if not p.joint:
        return ""
    if q is not None:
        if not q.joint:
            return ""
        if not parts.turns(scene, on):
            parts.turn(scene, on)
        lead = _joint_at(scene, on, q.joint)
    else:
        lead = joints.joint_of_object(scene, on)
    if lead is None:
        return ""                                                        # on something that does not turn
    lead_name = lead.name
    if not parts.turns(scene, root):
        parts.turn(scene, root)
    here = {j.name: j for j in parts.kind_of(root).joints(parts.settings(root))}
    r, first = 1.0, here[p.joint]
    while first.follows:
        r *= first.ratio
        first = here[first.follows]
    mine, at = _joint_at(scene, root, first.name), _joint_at(scene, root, p.joint)
    if mine is None or at is None or abs(r) < 1e-12:
        return ""
    mine_name = mine.name
    lead = joints.find(scene, lead_name)
    sign = 1.0 if joints.axis_world(at)[1].dot(joints.axis_world(lead)[1]) > 0 else -1.0
    note = f"It turns with '{lead_name}' now, no longer with '{mine.follows}'" if mine.follows and mine.follows != lead_name else ""
    way = 1.0 if joints.axis_world(at)[1].dot(_still(root).to_3x3() @ Vector(p.along)) > 0 else -1.0
    try:
        joints.set_follows(scene, mine, lead_name, ratio=sign / r, offset_value=-way * turned / r)
    except RuntimeError as e:
        raise PartError(str(e)) from None
    _again(scene)
    return note


def _again(scene) -> None:
    """The tracks' speed written again: what their wheels follow has changed."""
    from . import tracks
    for item in scene.fresing.tracks:
        tracks.changed(scene, item)


# ---- a chain that runs ------------------------------------------------------------------------------------------------

def can_run(root) -> bool:
    return hasattr(parts.kind_of(root), "loop")


def _most_teeth(p) -> int:
    """From how many teeth on the app's tracks never see that a chain of this pitch (mm) bends round a wheel: they take three pins within
    ``core/tracks.STRAIGHT`` for a straight run. From half of it on it depends on where the pins lie."""
    from ..core import tracks
    return math.floor(math.pi / math.asin(tracks.STRAIGHT / MM / p))


def _too_smooth(kind, s) -> str:
    what = "chain" if kind.id == "chain" else "belt"
    return (f"A wheel with this many teeth is too smooth for the app to see that a {what} of {kind.pitch(s):g} mm pitch bends round it: the {what} "
            "stands still")


def track_of(scene, root):
    """The track a chain or belt runs in, or None."""
    from . import tracks
    mine = set(parts.objects(root).values())
    return next((t for t in scene.fresing.tracks if any(w.part in mine for w in t.wheels)), None)


def run(scene, root) -> str:
    """The chain runs with its first wheel: its links become parts of their own and go round by the app's tracks. V-belts look
    the same wherever they are: their pulleys turn, no more."""
    from . import tracks
    kind = parts.kind_of(root)
    if not can_run(root):
        raise PartError(f"A {kind.label.lower()} has nothing that runs round")
    alone = not parts.turns(scene, root)
    if "apart" in parts.settings(root) and max(parts.settings(root)[k] for k in ("z1", "z2")) > _most_teeth(kind.pitch(parts.settings(root))):
        raise PartError(_too_smooth(kind, parts.settings(root)))
    if alone:
        parts.turn(scene, root)
    if "apart" not in parts.settings(root):
        return "The pulleys turn; a V-belt looks the same wherever it runs, so it is drawn standing still"
    if track_of(scene, root) is not None:
        return ""
    whole = not parts.settings(root)["apart"]
    note = parts.change(scene, root, {"apart": True})
    have = parts.objects(root)
    chain = next(k.split("/")[0] for k in have if k in ("Chain", "Belt"))
    links = sorted((k for k in have if k.startswith(chain + "/")), key=lambda k: int(k.rsplit(" ", 1)[1]))
    for k in links:
        have[k][build.PROP_NAME] = "Link" if chain == "Chain" else "Belt tooth"        # (a chain's links are found by their name)
    wheels = [next(o for k, o in have.items() if k.startswith(f"{kind.wheel} {i}/")) for i in (1, 2)]
    lead = _joint_at(scene, root, f"{kind.wheel.lower()} 1")
    if lead is None:
        raise PartError(f"{kind.wheel} 1 has no joint of its own any more: Make it turn first")
    name = lead.name
    try:
        tracks.add(scene, wheels, have[links[0]], joint=name, name=parts._name(root), grip=False)
    except tracks.TrackError as e:
        if whole:                                                        # as it was
            parts.change(scene, root, {"apart": False})
        if alone:
            parts.turn(scene, root, False)
        raise PartError(_too_smooth(kind, parts.settings(root)) if "only touches" in str(e) else str(e)) from None
    return note


def stop(scene, root) -> None:
    """The chain stands still again; its wheels keep their joints."""
    from . import tracks
    t = track_of(scene, root)
    if t is not None:
        key = tracks.key_of(t)
        tracks.remove(scene, next(i for i, x in enumerate(scene.fresing.tracks) if tracks.key_of(x) == key))


# ---- a cylinder of the app --------------------------------------------------------------------------------------------

def cylinder_of(scene, root):
    """The app's cylinder this hydraulic cylinder has become, or None."""
    from . import cylinders
    ob = parts.objects(root).get("Barrel")
    return cylinders.cylinder_of_object(scene, ob) if ob is not None else None


def cylinder(scene, root, foot_on, rod_on) -> str:
    """Between ``foot_on`` and ``rod_on`` (parts of a machine): from here on the barrel stays on the one's pin, the rod on the
    other's, wherever they go. It is where it was drawn (``Kind.drawn`` lays it between two clicked pins)."""
    kind, s = parts.kind_of(root), parts.settings(root)
    pins = kind.pins(s) if hasattr(kind, "pins") else ()
    if not pins:
        raise PartError("One on a flange stands still: give it pins or balls at its ends" if hasattr(kind, "pins") else f"A {kind.label.lower()} is no cylinder")
    if cylinder_of(scene, root) is not None:
        raise PartError("It is one of the app's cylinders already")
    return _hang(scene, root, foot_on, rod_on, _in_carriers(root, foot_on, rod_on))


def _in_carriers(root, foot_on, rod_on) -> tuple:
    """The two pins as the drawing has them now (z along each), in the parts they sit in."""
    M = _still(root)
    (a, u), (b, v) = parts.kind_of(root).pins(parts.settings(root))
    return tuple(joints._local_axis(ob, M @ (Vector(p) * MM), (M.to_3x3() @ Vector(d)).normalized()) for p, d, ob in ((a, u, foot_on), (b, v, rod_on)))


def _hang(scene, root, foot_on, rod_on, pins) -> str:
    """The app builds a cylinder with the machine as its file has it: so it is drawn between its pins as they are **there**, whatever
    pose the machine is in now."""
    from . import cylinders, own_chain
    kind, s = parts.kind_of(root), parts.settings(root)
    own_chain.ensure_bases(scene)
    with own_chain.cad_pose(scene, own_chain.parts_below([foot_on, rod_on])):
        a, b = (joints._world_axis(ob, m) for ob, m in zip((foot_on, rod_on), pins))
    way = b.translation - a.translation
    far = way.length / MM
    new = kind.settle(dict(s, out=s["out"] + far - kind.reach(s))).s
    if abs(kind.reach(new) - far) > 0.01:
        lo, hi = kind.reach(dict(s, out=0)), kind.reach(dict(s, out=s["stroke"]))
        raise PartError(f"With the machine at rest its pins are {far:.0f} mm apart; this cylinder reaches {lo:.0f} to {hi:.0f} mm. Take another stroke")
    had = parts.turns(scene, root)
    if had:
        parts.turn(scene, root, False)
    before = _still(root).copy(), parts.host(root), s
    if new != s:
        parts.change(scene, root, {"out": new["out"]})
    z = way.normalized()
    x = a.col[2].xyz
    x = (x - z * x.dot(z)).normalized()
    _place(scene, root, Matrix.LocRotScale(a.translation, Matrix((x, z.cross(x), z)).transposed(), None), None)
    have = parts.objects(root)
    try:
        c, notes = cylinders.create_local(scene, [have["Barrel"]], [have["Rod"]], (pins[0], foot_on), (pins[1], rod_on), name=parts._name(root),
                                          barrel_carrier=foot_on, rod_carrier=rod_on, ends="BALLS" if s["ends"] == "balls" else "PINS")
    except RuntimeError as e:
        parts.change(scene, root, before[2])                             # as it was
        _place(scene, root, before[0], before[1])
        if had:
            parts.turn(scene, root)
        raise PartError(str(e)) from None
    c["closed_length"] = kind.reach(dict(new, out=0)) * MM               # it knows its own travel: nothing to measure
    c["full_stroke"], c["measured"] = s["stroke"] * MM, True
    bpy.context.view_layer.update()
    return say(*notes)


# ---- other settings ---------------------------------------------------------------------------------------------------

def change(scene, root, s: dict) -> str:
    """``parts.change`` for any part: one that runs is taken off its track and put on again, an app's cylinder keeps the length
    between its pins, and what sits on the part, or what it sits on, stays together with it."""
    t = track_of(scene, root)
    if t is not None and s.get("apart") is False:                        # drawn whole again: it cannot run
        stop(scene, root)
        return say("It stands still now", _resized(scene, root, s))
    if t is not None:
        stop(scene, root)
        try:
            note = _resized(scene, root, {**s, "apart": True})
        except Exception:
            run(scene, root)
            raise
        try:
            return say(note, run(scene, root))
        except PartError as e:                                           # (it cannot run with these: it stands still)
            return say(note, str(e), parts.change(scene, root, {"apart": False}))
    c = cylinder_of(scene, root)
    if c is None:
        return _resized(scene, root, s)
    from . import cylinders, own_chain
    kind, was = parts.kind_of(root), parts.settings(root)
    foot, rod = c.frame.parent, c.pin.parent
    if s.get("ends", was["ends"]) == "flange":
        raise PartError("It sits between two pins: a flange has none")
    new = kind.settle({**was, **parts._known(kind, s)}).s
    new = kind.settle(dict(new, out=new["out"] + kind.reach(was) - kind.reach(new))).s
    if abs(kind.reach(new) - kind.reach(was)) > 0.01:
        raise PartError(f"With these sizes it does not reach from pin to pin: {kind.reach(was):.0f} mm, it does {kind.reach(dict(new, out=0)):.0f} to "
                        f"{kind.reach(dict(new, out=new['stroke'])):.0f} mm")
    cylinders.remove(scene, c)                                           # (its parts stand where they stand at rest)
    note = parts.change(scene, root, new)
    with own_chain.cad_pose(scene, own_chain.parts_below([foot, rod])):
        pins = _in_carriers(root, foot, rod)
    return say(note, _hang(scene, root, foot, rod, pins))
