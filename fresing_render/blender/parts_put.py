"""Where a library part goes (task 0859b): what the mouse points at -> a ``Spot`` (its settings, its place, what it is fixed to), and
``place`` = the part made there. No window: the tool on the mouse (``ops_parts``), the tour, the PC check and the tests use the same.

* on a round face the part takes its size: a wheel on a clicked shaft sits with its middle where the mouse is, catches at the
  shaft's end and turns with it; a bolt goes into a clicked hole, as long as the hole wants;
* on another library part's shaft end or bore it goes on that (``parts_drives.put``);
* else on the clicked face, its z out of it – or on the floor or ground;
* ``line`` = through clicked points.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import build, hover, parts, parts_drives as D
from ..core import part_hand as H
from ..core.parts import get, num, say
from ..core.parts.drives import Port

NEAR_PORT = 1.5                           # x its diameter: a click this near a library part's shaft end means that one


@dataclass
class Spot:
    """Where it would go now."""
    how: str                              # "face", "shaft", "hole", "part" (another library part's), "floor", "line"
    s: dict                               # its settings there
    frame: Matrix                         # its place (world, m)
    on: str = ""                          # the object it is fixed to
    shaft: D.Shaft | None = None          # the shaft or bore of a machine it goes on
    port: str = ""
    on_port: str = ""
    turn: float = 0.0                     # degrees, for ``put``
    note: str = ""
    words: str = ""                       # what the mouse is over
    points: list = field(default_factory=list)


def _seat(kind, s: dict, gives: bool, dia: float) -> tuple:
    """(its port that goes on a shaft (``gives``) or in a bore of ``dia`` mm, its settings with that size, what there is to
    say) – (None, s, "") when it has none."""
    p = next((p for p in D.ports_of(kind, s) if p.gives != gives), None)
    if p is None:
        return None, s, ""
    t = kind.bored(s, 0, dia) if hasattr(kind, "bored") and not p.gives else kind.fit(s, dia) if not p.gives or kind.id == "shaft" else None
    if t is None:
        return p, s, ""
    p = next((q for q in D.ports_of(kind, t.s) if q.name == p.name), p)
    return p, t.s, t.note


def _on_axis(at: Matrix, p: Port, length: float, turn: float) -> Matrix:
    """As ``parts_drives.put`` places it: ``at`` = the shoulder of the shaft (the mouth of the bore), ``length`` mm of it."""
    return at @ Matrix.Translation((0, 0, D._off(p, length) * parts.MM)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ D.frame(p).inverted()


def _round(ob, face: int, origin, along) -> tuple:
    """(from, to, diameter) of a round face along its axis from the clicked point, metres."""
    fill, _edges = hover.face_shape(ob.data, face)
    M = np.array(ob.matrix_world, float)
    lo, hi, dia = H.round_face(fill @ M[:3, :3].T + M[:3, 3], origin, along)
    return lo, hi, float(f"{dia:.4g}") if dia else 0.0                   # (a mesh's points are 32 bits: 66.0001 is 66)


def shaft_end(ob, h):
    """A click on the flat end of a shaft or pin: the ``hover.look`` a click on its round side would give, or None. The flat face must be
    that shaft's whole end (a disk) – the side of a plate with a round corner is none."""
    if h.kind != "flat" or h.face < 0 or ob is None or ob.type != "MESH" or "fr_axis_faces" not in ob.data:
        return None
    from ..core import axis_radii
    me, M = ob.data, np.array(ob.matrix_world, float)
    P = (hover.face_shape(me, h.face)[0] @ M[:3, :3].T + M[:3, 3]).reshape(-1, 3, 3)
    a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    if not a.sum() > 0:
        return None
    c, r, n = (P.mean(1) * a[:, None]).sum(0) / a.sum(), math.sqrt(a.sum() / math.pi), np.array(h.direction)
    if np.linalg.norm(P.reshape(-1, 3) - c, axis=1).max() > 1.1 * r:     # no disk
        return None
    faces, axes, own = me["fr_axis_faces"], me["fr_axes"], axis_radii.of_mesh(me)
    size = float(np.cbrt(abs(np.linalg.det(M[:3, :3]))))
    starts = hover._mesh(me)[1]
    best = None
    for k in range(0, len(faces), 3):
        x = axes[faces[k + 2] * 7: faces[k + 2] * 7 + 7]
        o, d = M[:3, :3] @ np.array(x[:3]) + M[:3, 3], M[:3, :3] @ np.array(x[3:6])
        d /= np.linalg.norm(d)
        R = abs(axis_radii.radius_of(axes, own, k // 3, faces[k + 2])) * size
        if abs(d @ n) < 0.9999 or np.linalg.norm(np.cross(c - o, d)) > 0.02 * r or not 0.98 * r < R < 1.35 * r:
            continue
        face = int(np.searchsorted(starts, faces[k], side="right") - 1)
        lo, hi, _dia = _round(ob, face, Vector(c), Vector(d))
        gap = min(abs(lo), abs(hi))                                      # (a chamfer or a rounding lies between them)
        if gap < 0.6 * r and (best is None or gap < best[0]):
            best = gap, hover.Hover(part=h.part, face=face, origin=Vector(c), direction=Vector(d), kind="shaft", diameter=R * 2000)
    return None if best is None else best[1]


def _mouth(ob, at: Vector, out: Vector, r: float) -> float:
    """How far (m) the face round a hole lies above its round face's end: the height of its chamfer."""
    M = ob.matrix_world
    back = M.inverted_safe()
    x = out.orthogonal().normalized()
    best = 0.0
    for k in range(6):
        side = Matrix.Rotation(k * math.pi / 3, 3, out) @ x
        o = at + side * r * 1.35 + out * r * 1.5
        ok, loc, _n, _i = ob.ray_cast(back @ o, (back.to_3x3() @ -out).normalized())
        if ok:
            h = (M @ loc - at).dot(out)
            if 1e-5 < h < r * 0.8:
                best = max(best, h)
    return best


def _library(host, kind, s: dict, loc: Vector, axis, turn: float):
    """The spot on another library part's shaft end or bore near the click, or None."""
    W = D._still(host)
    best = None
    for q in D.ports(host):
        Q = W @ D.frame(q)
        z, o = Q.col[2].xyz, Q.translation
        L = min(q.length, 500.0) * parts.MM
        t = min(max((loc - o).dot(z), 0.0), L)
        far = (loc - o - z * t).length
        same = axis is not None and abs(axis[1].dot(z)) > 0.9999 and ((axis[0] - o) - z * (axis[0] - o).dot(z)).length < 1e-4
        if (same or far < NEAR_PORT * q.dia * parts.MM) and (best is None or far < best[0]):
            best = far, q, Q
    if best is None:
        return None
    _far, q, Q = best
    p, now, note = _seat(kind, s, q.gives, q.dia)
    if p is None:
        if not q.gives or not any(x.gives for x in D.ports_of(kind, s)):
            return None
        p, now = next(x for x in D.ports_of(kind, s) if x.gives), s     # two shafts: a coupling comes between them
        note = "A coupling goes between the two shafts"
        frame = Q @ Matrix.Translation((0, 0, 2 * q.length * parts.MM)) @ Matrix.Rotation(math.pi, 4, "X") @ D.frame(p).inverted()
    else:
        frame = _on_axis(Q, p, q.length, turn)
    name = host.get(build.PROP_NAME, host.name)
    return Spot("part", now, frame, host.name, port=p.name, on_port=q.name, turn=turn, note=note, words=f"on '{name}'")


def under(scene, dg, o, d, kind_id: str, s: dict, turn: float = 0.0, *, chosen=()) -> Spot | None:
    """Where the part goes when the mouse's ray is (``o``, ``d``); None = the mouse points at nothing it can stand on."""
    kind = get(kind_id)
    o, d = Vector(o), Vector(d).normalized()
    ob, i, loc, normal = hover.cast(scene, dg, o, d)
    Z = Matrix.Rotation(math.radians(turn), 4, "Z")
    if i < 0:
        hit, loc, normal, _i, _ob, _m = hover.ray(scene, dg, o, d)
        if not hit:
            from . import machine_floor
            p = machine_floor.on_ray(scene, o, d)
            if p is None or (Vector(p) - o).dot(d) <= 0:
                return None
            loc, normal = Vector(p), Vector((0, 0, 1))
        n = Vector(normal)
        if n.dot(d) > 0:
            n = -n
        if n.z > 0.5:                                                    # on a floor or a slope it stands upright
            n = Vector((0, 0, 1))
        return Spot("floor", s, parts.frame_on(loc, n) @ Z, words="on the floor" if n.z > 0.5 else "on the wall")
    loc, normal = Vector(loc), Vector(normal).normalized()
    if normal.dot(d) > 0:
        normal = -normal
    h = hover.look(scene, dg, o, d)
    if h.kind == "flat" and any(not p.gives for p in D.ports_of(kind, s)):     # something with a bore on the end of a shaft
        h = shaft_end(ob, h) or h
    name = ob.get(build.PROP_NAME, ob.name)
    is_round = h.kind in ("hole", "shaft") and h.part == ob.name and h.face >= 0 and "round" in kind.places
    host = parts.root_of(ob)
    if host is not None:
        got = _library(host, kind, s, loc, (h.origin, h.direction) if h.kind in ("hole", "shaft") else None, turn)
        if got is not None:
            return got
    refused = ""
    if kind_id == "bolt_set" and h.kind == "hole" and h.part == ob.name and h.face >= 0:
        got = _every_hole(kind, s, dg, ob, h, d, name, chosen)
        if isinstance(got, Spot):
            return got
        refused = got
    if is_round:
        got = _on_round(kind, s, dg, ob, h, d, turn, name)
        if isinstance(got, Spot):
            return got
        refused = got
    return Spot("face", s, parts.frame_on(loc, normal) @ Z, ob.name, note=refused, words=f"on {name}")


def _bore(me, face: int):
    """Axes and clicked row, with the clicked face's own radius even on a shared axis."""
    from ..core import axis_radii
    if "fr_axis_faces" not in me:
        return None, -1
    faces, starts = me["fr_axis_faces"], hover._mesh(me)[1]
    for k in range(0, len(faces), 3):
        if int(np.searchsorted(starts, faces[k], side="right") - 1) == face:
            row = int(faces[k + 2])
            rows = np.array(me["fr_axes"], float).reshape(-1, 7)
            rows[row, 6] = axis_radii.radius_of(me["fr_axes"], axis_radii.of_mesh(me), k // 3, row)
            return rows, row
    return None, -1


def _hole_width(linear, row):
    """Narrow diameter of the transformed bore, measured perpendicular to its transformed axis."""
    from ..core.parts.shapes import along
    frame = linear @ along((0, 0, 0), row[3:6])[:3, :3]
    axis = frame[:, 2]
    if not axis.any():
        return 0.0
    across = frame[:, :2]
    # Under shear even the transformed radii can run partly along the bore.
    across = across - np.outer(axis, axis @ across) / (axis @ axis)
    return 2 * abs(row[6]) * np.linalg.svd(across, compute_uv=False)[-1]


def _every_hole(kind, s: dict, dg, ob, h, d, name, chosen):
    """A bolt set clicked in one hole of a pattern takes all of them (task 0859j, ``FASTENERS-API.md``): a ``Spot``, or a
    text = why not (it goes on the face then, with the size typed)."""
    from ..core.parts import fasteners as F
    rows, row = _bore(ob.data, h.face)
    if rows is None:
        return ""
    M = np.array(ob.matrix_world, float)
    along = Vector(h.direction).normalized()
    lo, hi, dia = _round(ob, h.face, h.origin, along)
    dia = _hole_width(M[:3, :3], rows[row])
    toward = along if along.dot(d) < 0 else -along                       # out of the hole, to the eye
    at = Vector(h.origin) + along * (hi if along.dot(d) < 0 else lo)
    up = _mouth(ob, at, toward, dia / 2)
    face = at + toward * up
    holes = []
    for i in F.same_holes(rows, row):
        o = M[:3, :3] @ rows[i, :3] + M[:3, 3]
        holes.append((*(o / parts.MM), _hole_width(M[:3, :3], rows[i]) / parts.MM))
    bottom = at - toward * (hi - lo)
    hit, back, *_rest = hover.ray(bpy.context.scene, dg, bottom + toward * min(2e-3, 0.1 * (hi - lo)), -toward)
    start = kind.settle({}).s
    more = {key: s[key] for key in ("head", "nuts", "d") if key in chosen or s[key] != start[key]}
    if hit and (Vector(back) - bottom).length <= dia and "nuts" not in more:
        more["nuts"] = "tapped"                                           # no room behind the hole for a nut
    try:
        t, frame = F.for_holes(tuple(np.array(face) / parts.MM), tuple(toward), holes, (hi - lo + up) / parts.MM, **more)
    except ValueError as exc:
        return str(exc)
    return Spot("hole", t.s, parts.to_m(frame), ob.name, note=t.note, words=f"in the {t.s['n']} holes of {name}")


def _on_round(kind, s, dg, ob, h, d, turn, name):
    """The spot on a clicked shaft or in a clicked hole; a text = why not there (it goes on the face then)."""
    along = Vector(h.direction).normalized()
    lo, hi, dia = _round(ob, h.face, h.origin, along)
    if h.kind == "hole":
        rows, row = _bore(ob.data, h.face)
        if rows is not None:
            dia = _hole_width(np.array(ob.matrix_world)[:3, :3], rows[row])
    mm = dia / parts.MM
    if h.kind == "shaft":
        if hasattr(kind, "grip"):                                        # a bolt goes in holes
            return ""
        p, now, note = _seat(kind, s, True, mm)
        if p is not None:
            w = 0.0 if p.length >= D.FREE else p.length * parts.MM
            way, end = H.on_shaft(lo, hi, w)
            z = along * way
            at = Vector(h.origin) - z * (-lo if way > 0 else hi)
            shaft = D.Shaft(tuple(at), tuple(z), dia, end, True)
            return Spot("shaft", now, _on_axis(parts.frame_on(at, z), p, end / parts.MM, turn), ob.name, shaft, p.name, turn=turn, note=note,
                        words=f"on the shaft Ø {num(round(mm, 1))} of {name}")
        if D.ports_of(kind, s):
            return f"A {kind.label.lower()} goes into a hole"
        z = along if hi <= -lo else -along                               # (a pipe on a round end)
        at = Vector(h.origin) + along * (hi if hi <= -lo else lo)
        t = kind.fit(s, mm)
        return Spot("shaft", t.s, parts.frame_on(at, z) @ Matrix.Rotation(math.radians(turn), 4, "Z"), ob.name, note=t.note,
                    words=f"at the end of the shaft Ø {num(round(mm, 1))} of {name}")
    z = along if along.dot(d) < 0 else -along                            # out of the hole, to the eye
    at = Vector(h.origin) + along * (hi if along.dot(d) < 0 else lo)
    words = f"in the hole Ø {num(round(mm, 1))} of {name}"
    if D.ports_of(kind, s):
        p, now, note = _seat(kind, s, False, mm)
        if p is None:
            return f"A {kind.label.lower()} goes on a shaft"
        shaft = D.Shaft(tuple(at), tuple(-z), dia, hi - lo, False)
        return Spot("hole", now, _on_axis(parts.frame_on(at, -z), p, (hi - lo) / parts.MM, turn), ob.name, shaft, p.name, turn=turn, note=note, words=words)
    t = kind.fit(s, mm)
    up = _mouth(ob, at, z, dia / 2)
    bottom = at - z * (hi - lo)
    hit, back, *_rest = hover.ray(bpy.context.scene, dg, bottom + z * min(2e-3, 0.1 * (hi - lo)), -z)
    now, more = H.through(kind, t.s, (hi - lo + up) / parts.MM, not hit or (Vector(back) - bottom).length > dia)
    return Spot("hole", now, parts.frame_on(at + z * up, z) @ Matrix.Rotation(math.radians(turn), 4, "Z"), ob.name, note=say(t.note, more), words=words)


def line(kind_id: str, s: dict, points, on: str = "", turn: float = 0.0) -> Spot:
    """Through world points (m)."""
    kind = get(kind_id)
    t, frame = kind.drawn(s, [tuple(float(c) / parts.MM for c in p) for p in points])
    L = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    return Spot("line", t.s, parts.to_m(frame) @ Matrix.Rotation(math.radians(turn), 4, "Z"), on, note=t.note, words=f"{num(round(L / parts.MM))} mm" + (f" in {len(points) - 1} pieces" if len(points) > 3 else ""),
                points=[tuple(p) for p in points])


def place(scene, kind_id: str, spot: Spot, name: str = "", groups: dict | None = None) -> tuple:
    """The part made at its spot, fixed to what it stands on and turned by what turns there. Returns (its root, what there is to
    say). One change of the project: the caller's undo step. ``name``, ``groups``: an own part's (``parts.make``)."""
    on = bpy.data.objects.get(spot.on) if spot.on else None
    seat = on is not None and (spot.shaft is not None or bool(spot.on_port))
    root = parts.make(scene, kind_id, spot.s, at=spot.frame, on=None if seat else on, name=name, groups=groups)
    note = spot.note
    if seat:
        try:
            note = say(note, D.put(scene, root, on, spot.port, spot.on_port, spot.shaft, angle=spot.turn))
        except parts.PartError as exc:                                   # it stays where it was shown, fixed to it
            note = say(note, str(exc))
            if parts.host(root) is None:
                parts.attach(scene, root, on)
    return root, note
