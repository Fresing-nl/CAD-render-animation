"""Cables from the ground, into the ground, in the app (task 0870b): cables that lie on the ground before a machine, run over its
wheels or quadrants and go down one guide into the slot behind it. Setting them up by clicks: ``ops_paths_ground.py``.

At sea the ship stands still and the seabed moves; on land the cables lie still in the world and the machine drives along under
them. The numbers are ``core/land_lay.py`` (it looks right; it is no calculation of forces), ``core/ground_cable.py`` packs them
for the drawing, and this module is what lies between them and the project:

* **What is stored.** A cable is an ordinary cable of ``paths.py`` (``FRCable``: drawn by the app, its wheels as contacts, a speed
  joint of its own, looks, kinds, sizes) whose both ends are ``GROUND``; ``FRCable.ground`` names its ``FRGroundLay`` – the guide and
  how the cables lie before, in and behind it. Cables that share a guide are always worked out together (``_work``).
* **Where the machine is** comes from what its guide and its wheels ride on (``mover``: a drive, a joint, else the model itself);
  how high the ground was from ``ground_drag.Ground`` – terrain (also under water: the way may run from a beach into the sea),
  floors, roads, other models –, never from what rides on the machine.
* **Build** (``bake``, from ``paths._bake_steps``) reads the places in the cables' one pass through the frames, keeps them on the
  lay (a setting changed afterwards needs no second pass), draws every frame and keys each cable's joint, so that its wheels
  turn with it. **Live** the cables follow where the machine stands (``live``; in the window once it rests when that takes long).
* **The drawing** (``_build_tree``) is the twin of ``ground_cable.Pack.index`` – change both. No Python while playing or rendering."""

from __future__ import annotations

import json
import math
import re
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import ground_cable as G
from ..core import land_lay as L
from ..core import paths as P
from ..core import units_text as ut
from . import build, flex, idprops, joints, paths

KIND = "GROUND"
TREE = "FR cable ground"
N_ATTR = "fr_n"                         # on the shapes mesh's points: the direction the tube's pattern starts from
HITS = "fr_ground_hits"                 # on a cable: where each of its wheels was clicked, in the wheel part's own numbers (JSON)
PLACES, PLACES_OF, PLACES_FIRST = "fr_places", "fr_places_of", "fr_places_first"     # on a lay: what the last Build read (derived)
BENDS = {"LAND": 15.0, "DATA": 20.0}    # x its diameter: the smallest bend a new cable starts with (core/flex_kinds.py)
BEND_SLACK = 0.015                      # a bend drawn at its limit measures this much tighter between its points
SLOW = 0.04                             # s: a live update that takes longer waits until the machine rests
REST = 0.2                              # s: … this long
DRAWN_IN = re.compile(r"(Cable .*): up to ([\d.]+) m (?:drawn in|given back)")
OLD_GROUND = "lies on the ground as it was at the last Build: press Build & play again"
ENDS: list = []                         # [fn(scene, lay, pictures) -> (picture the cables run out at or None, m behind or None)]: task 0879b
BOTTOM: list = []                       # [fn(scene, lay, depth (F,)) -> how deep the cables lie, or None]: task 0879b, a slot deeper than the guide's foot
SOIL = "fr_soil"                        # the tag of what the live ground draws
GROUND_WAS = "fr_places_ground"         # on a lay: x, y, height of the terrain along the way at the last Build (derived)
GROUND_KEPT = 3.0                       # s: the ground read while something is dragged is used again this long
_STATE = {"last": {}, "packs": {}, "took": 0.0, "due": 0.0, "ground": {}, "solves": 0, "lines": {}}


# ------------------------------------------------------------------------------------------------- which cables

def is_ground(item) -> bool:
    return item is not None and item.a_kind == KIND


def lays(scene):
    return scene.fresing.ground_lays


def get(scene, name: str):
    i = lays(scene).find(name) if name else -1
    return lays(scene)[i] if i >= 0 else None


def lay_of(scene, item):
    return get(scene, item.ground) if is_ground(item) else None


def cables_of(scene, lay) -> list:
    return [it for it in scene.fresing.cables if is_ground(it) and it.ground == lay.name]


def _usable(scene, lay) -> list:
    return [it for it in cables_of(scene, lay) if paths._usable(scene, it)]


def broken(scene, item) -> str:
    """What is missing ('' = nothing): ``paths.broken`` for a cable into the ground."""
    lay = lay_of(scene, item)
    if lay is None:
        return "its guide is gone: lay the cable again"
    if not paths._alive(scene, item.part):
        return "its drawn part is gone: take it out of the list and lay it again"
    if not paths._alive(scene, lay.guide):
        return "the guide it goes down through is gone: lay the cable again"
    for c in item.contacts:
        if c.kind in ("SHEAVE", "CHUTE") and not paths._alive(scene, c.part):
            return f"its wheel '{c.name}' is gone: take the cable out of the list and lay it again"
        if not paths._alive(scene, c.carrier):
            return f"what '{c.name}' sat on is gone: lay the cable again"
    if not len(paths._wheels(item)):
        return "it runs over no wheel: add one"
    if lay.mover and mover(scene, lay) is None:
        return f"'{lay.mover}', which moves the machine, is gone: pick another under From / into the ground"
    return ""


# ------------------------------------------------------------------------------------------------- the machine

def _joints_above(scene, ob) -> list:
    """The joints that carry the object, the nearest first."""
    by = {j.motion.name: j for j in scene.fresing.joints if j.motion is not None}
    out, p, n = [], build.above(ob), 0
    while p is not None and n < 400:
        if p.name in by:
            out.append(by[p.name])
        p, n = build.above(p), n + 1
    return out


def _top(ob):
    n = 0
    while n < 400:
        up = build.above(ob)
        if up is None:
            break
        ob, n = up, n + 1
    return ob


def mover(scene, lay):
    """The object whose place is the machine's, or None when what the user picked is gone. Not picked: the drive its guide goes
    along with, else the outermost joint that carries the guide and a wheel, else the model itself."""
    from . import drive
    if lay.mover:
        d = drive.get(scene, lay.mover)
        if d is not None:
            return drive.thing_of(scene, d)
        j = joints.find(scene, lay.mover)
        return j.motion if j is not None else None
    if not paths._alive(scene, lay.guide):
        return None
    d = drive.drive_of(scene, lay.guide)
    ob = drive.thing_of(scene, d) if d is not None else None
    if ob is not None:
        return ob
    mine = _joints_above(scene, lay.guide)
    wheels = next((paths._wheels(it) for it in cables_of(scene, lay) if len(it.contacts)), [])
    if wheels and paths._alive(scene, wheels[0].carrier):
        theirs = {j.name for j in _joints_above(scene, wheels[0].carrier)}
        mine = [j for j in mine if j.name in theirs]
    return mine[-1].motion if mine else _top(lay.guide)


def mover_names(scene, lay) -> list:
    """What can be picked under "Machine moves by"."""
    if scene is None:
        return []
    from . import drive
    out = [d.name for d in drive.items(scene)]
    if paths._alive(scene, lay.guide):
        out += [j.name for j in _joints_above(scene, lay.guide)]
    return list(dict.fromkeys(out))


def mover_words(scene, lay) -> str:
    """What moves the machine now, in words (for the panel)."""
    from . import drive
    ob = mover(scene, lay)
    if ob is None:
        return "–"
    d = next((d for d in drive.items(scene) if d.thing == ob), None)
    if d is not None:
        return f"drive '{d.name}'"
    j = next((j for j in scene.fresing.joints if j.motion == ob), None)
    return f"joint '{j.name}'" if j is not None else f"'{paths._part_name(ob)}' itself: nothing drives it yet"


def _rigid(m) -> np.ndarray:
    """(F, 4, 4) places without their scale."""
    m = np.array(m, dtype=float).reshape(-1, 4, 4)
    r = m[:, :3, :3]
    x = P._unit(r[:, :, 0])
    y = r[:, :, 1] - (r[:, :, 1] * x).sum(1, keepdims=True) * x
    y = P._unit(y)
    z = np.cross(x, y)
    m[:, :3, :3] = np.stack([x, y, z], axis=2)              # (a mirrored model: its third axis the other way – all is read
    m[:, 3] = (0.0, 0.0, 0.0, 1.0)                          # in the machine's numbers, so any right-handed frame will do)
    return m


def _upright(M, wheels, forward) -> np.ndarray:
    """The machine's places in a frame that stands upright, as the core reads them: the mover's own when it does (its z up); else
    one on the first wheels – a slide joint's frame has its z along the way it goes, a model drawn with Y up lies on its side.
    ``wheels`` as in ``forward_of``, ``forward`` (world) at the first picture."""
    if M[0, 2, 2] > 0.9:
        return M
    left = np.cross((0.0, 0.0, 1.0), forward)
    y = np.zeros(3)
    for _c, axis in wheels:
        y += np.asarray(axis) * (1.0 if float(axis @ left) >= 0.0 else -1.0)
    y = P._unit(y)
    x = P._unit(forward - (forward @ y) * y)
    U = np.eye(4)
    U[:3, 0], U[:3, 1], U[:3, 2], U[:3, 3] = x, y, np.cross(x, y), M[0, :3, 3]
    return M @ (np.linalg.inv(M[0]) @ U)


def forward_of(wheels, mouth) -> np.ndarray:
    """The level way the machine drives (world): square to its first wheels' axes, from the guide's foot to the wheels.
    ``wheels`` = [(centre, axis)] of each cable's first wheel."""
    c = np.mean([w[0] for w in wheels], axis=0)
    a = np.zeros(3)
    for _c, axis in wheels:
        a += np.asarray(axis) * (1.0 if float(a @ axis) >= 0.0 else -1.0)
    to = c - np.asarray(mouth, float)
    to[2] = 0.0
    f = np.array([a[1], -a[0], 0.0])
    if np.linalg.norm(f) < 0.2 * max(np.linalg.norm(a), 1e-9):
        raise L.LayError("The first wheel's axis stands upright: the cable must come up over a wheel that lies.")
    f /= np.linalg.norm(f)
    if abs(float(f @ to)) < 0.02:
        raise L.LayError("The first wheel stands right over the guide's foot: the cables need a wheel before it.")
    return f if float(f @ to) > 0.0 else -f


def _objects(scene, lay, its) -> dict:
    """Everything whose place makes these cables: name -> object."""
    m = mover(scene, lay)
    out = {o.name: o for o in (m, lay.guide) if o is not None}
    for it in its:
        out.update((c.carrier.name, c.carrier) for c in paths._wheels(it))
    return out


def _at(m, p) -> np.ndarray:
    """(F, 3): the point p in the places m (F, 4, 4)."""
    return m[:, :3, :3] @ np.asarray(p, float) + m[:, :3, 3]


# ------------------------------------------------------------------------------------------------- the ground

def _soil_level(scene) -> float | None:
    """How high the live ground's bed lies (None: there is none, or it lies on a terrain, which keeps its own heights): the floor
    under a bed has a hole, so the bed says where the ground was before anything dug in it (task 0861b)."""
    try:
        from . import soil
    except ImportError:                                     # (an app without live ground)
        return None
    if not soil.wanted(scene):
        return None
    kind = soil.ground_kind(scene)
    if kind == "SEABED":
        from . import surroundings
        return float(surroundings.seabed_z(scene))
    return None if kind == "TERRAIN" else float(soil.settings(scene).level)


def ground_of(scene, lay, its, entry, keep: bool = False, out=None):
    """The heights of the ground as a function of world x, y (arrays), looked at from the top of the guide (``entry`` (F, 3)): what
    lies higher is no ground. Nothing that rides on the machine counts, no other drive's thing, no drawn cable, and none of the objects
    named in ``out`` (task 0870d: a rack, a crane)."""
    from . import drive
    from . import ground_drag as GD
    from ..core import track_ride as T
    got = _STATE["ground"].get(lay.name)
    if keep and got is not None and time.monotonic() - got[0] < GROUND_KEPT and got[1] == scene.name:
        return got[2]
    m = mover(scene, lay)
    skip = set(GD.members(scene, [o for o in (m, lay.guide) if o is not None]))
    skip |= drive.moving(scene) | {it.part.name for it in scene.fresing.cables if it.part is not None}
    skip |= {c.part.name for it in its for c in it.contacts if c.part is not None}
    skip |= set(out or ())
    skip |= {o.name for o in scene.objects if SOIL in o}      # the dug soil: the cables lie on the ground as it was
    level = _soil_level(scene)
    ground = GD.Ground(scene, skip)
    e = np.asarray(entry, float)
    e = e[np.unique(np.linspace(0, len(e) - 1, 400).astype(int))]

    def cast(xy, _z):
        near = np.empty(len(xy), int)
        for a in range(0, len(xy), 4096):
            d = xy[a:a + 4096, None, :] - e[None, :, :2]
            near[a:a + 4096] = np.argmin((d * d).sum(axis=2), axis=1)
        return ground.under(xy, e[near, 2])[0]
    raster = T.Raster(cast, storey=1e9)

    def read(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        xy = np.stack([x.ravel(), y.ravel()], axis=1)
        z = raster(xy[:, None, :], np.zeros(len(xy)))[:, 0].reshape(x.shape)
        return z if level is None else np.fmax(z, level)
    if out is None:
        _STATE["ground"][lay.name] = (time.monotonic(), scene.name, read)
    return read


# ------------------------------------------------------------------------------------------------- working it out

def seats_of(scene, its):
    """Read the clicks on today's wheel meshes. Centres follow the carrier, radii are metres in the world.
    Keep the original numbers when the difference is only Blender's rounding."""
    seats = {}
    for it in its:
        hits = hits_of(it)
        for k, c in enumerate(paths._wheels(it)):
            try:
                m = paths._world(c.part)
                scale = paths._scale(m)
                linear = m[:3, :3] / scale
                if not np.allclose(linear.T @ linear, np.eye(3), atol=1e-5):
                    raise ValueError("the wheel is stretched")
                hit = m[:3, :3] @ np.asarray(hits[k], float) + m[:3, 3]
                d = wheel_at(scene, c.part, hit, float(it.diameter))
                carrier = paths._world(c.carrier)
                axis = P._unit(carrier[:3, :3] @ np.array(c.axis))
                if abs(axis @ d["axis"]) < 0.99999 or not math.isfinite(d["radius"]):
                    raise ValueError("the wheel axis changed")
                centre = np.linalg.solve(carrier[:3, :3], d["centre"] - carrier[:3, 3])
            except (paths.PathError, ValueError, IndexError, TypeError, KeyError, np.linalg.LinAlgError) as exc:
                raise L.LayError(f"Cannot read the groove of '{c.name}' for '{paths.label(it)}'. "
                                 "Check the wheel's scale and click its groove again.") from exc
            radius = paths.radius_of(it, c)
            if abs(radius - d["radius"]) > 1e-5:
                radius = float(d["radius"])
            if np.linalg.norm(carrier[:3, :3] @ (centre - np.array(c.centre))) < 1e-5:
                centre = np.array(c.centre)
            seats[c.as_pointer()] = centre, radius
    return seats


def _solve(scene, lay, its, mats: dict, keep_ground: bool = False, *, behind=None, seats=None):
    """The cables for these places (name -> (F, 4, 4)): a ``land_lay.Lay``. Raises ``LayError``, a sentence for the user."""
    from . import paths_sea
    if seats is None:
        seats = seats_of(scene, its)
    g = mats[lay.guide.name]
    entry, mouth = _at(g, lay.entry), _at(g, lay.mouth)
    first = []
    for it in its:
        c = paths._wheels(it)[0]
        w = mats[c.carrier.name][0]
        first.append((w[:3, :3] @ seats[c.as_pointer()][0] + w[:3, 3], P._unit(w[:3, :3] @ np.asarray(c.axis, float))))
    go = forward_of(first, mouth[0])
    M = _upright(_rigid(mats[mover(scene, lay).name]), first, go)
    R, t = M[:, :3, :3], M[:, :3, 3]

    def own(p, direction=False):
        """World (F, 3) in the machine's numbers; one row when it never changes there."""
        q = np.einsum("fji,fj->fi", R, p if direction else p - t)
        return q[0] if float(np.abs(q - q[0]).max()) < 1e-6 else q

    cables = []
    for it in its:
        ws, rims = [], []
        for c in paths._wheels(it):
            w = mats[c.carrier.name]
            axis = P._unit(w[:, :3, :3] @ np.asarray(c.axis, float))
            centre, radius = seats[c.as_pointer()]
            if len(w) > 1 and not np.allclose(np.linalg.norm(w[:, :3, :3], axis=1), np.linalg.norm(w[0, :3, :3], axis=0), rtol=1e-5):
                raise L.LayError(f"The scale of '{c.name}' changes during the film. Keep it still and click its groove again.")
            ws.append(P.Wheel(own(_at(w, centre)), own(axis, True), radius, int(c.side)))
            rims.append(paths._ratio_radius(it, c, radius))
        cables.append(L.Cable(float(it.diameter), ws, name=f"Cable '{paths.label(it)}'", ahead=float(lay.ahead) or None,
                              pickup=float(lay.pickup) or None, bend=paths_sea.min_bend(it), rims=rims))
    f = R[0].T @ go
    ground = ground_of(scene, lay, its, entry, keep_ground)
    if lay.depth_from == "TYPED":
        depth = np.full(len(M), float(lay.depth))
    else:                                                   # (a foot over the ground: they lie on the ground)
        depth = np.maximum(ground(mouth[:, 0], mouth[:, 1]) - mouth[:, 2], 0.0)
        depth = next((d for d in (fn(scene, lay, depth) for fn in BOTTOM) if d is not None), depth)
    own_g = _rigid(g)[0, :3, :3]
    line = guide_line(scene, lay, its, own_g.T @ go, own_g.T @ R[0][:, 2])
    line = np.einsum("fij,kj->fki", g[:, :3, :3], line) + g[:, None, :3, 3]
    line = np.einsum("fji,fkj->fki", R, line - t[:, None])
    guide = L.Guide(own(mouth), float(lay.width), own(entry), float(lay.radius) or None, arrange=lay.arrange.lower(), order=_order(lay, its),
                    gap=float(lay.gap), line=line)
    _STATE["solves"] += 1
    out, run_behind = next((q for q in (fn(scene, lay, len(M)) for fn in ENDS) if q != (None, None)), (None, None))
    if behind is None:
        behind = float(lay.behind) if run_behind is None else run_behind
    try:
        if out is not None:                                 # each cable ends where it lies at that picture: how long is it then?
            for c in cables:
                c.ahead = None
            long = L.lay(M, cables, guide, ground, depth, forward=f, behind=behind, draw_from=lay.draw_from.lower(), runs_out=out)
            for c, q in zip(cables, long.cables):
                c.ahead = max(float(q.lies[out] - q.lies[0] - q.middle_s[0, -1]), 0.1)
        laid = L.lay(M, cables, guide, ground, depth, forward=f, behind=behind, draw_from=lay.draw_from.lower(), runs_out=out)
    except L.LayError as exc:
        raise L.LayError(_plain(str(exc), its)) from None
    laid.notes[:] = [_plain(n, its) for n in laid.notes]
    return laid


def _plain(text: str, its) -> str:
    """The solver's "contact 2" said as the part it is, for the cable the sentence names."""
    it = next((i for i in its if text.startswith(f"Cable '{paths.label(i)}'")), None)
    if it is None or "ontact" not in text:
        return text
    ws = paths._wheels(it)
    names = [w.name for w in ws]

    def said(m):
        k = int(m[1]) - 1
        if not 0 <= k < len(names):
            return m[0]
        return f"'{names[k]}'" + (f" ({k + 1})" if names.count(names[k]) > 1 else "")
    if "lies inside the circle of" in text:
        k = re.search(r"[Cc]ontact (\d+)", text)
        return (f"Cable '{paths.label(it)}' cannot come from {said(k)} to the guide: the guide's top or the ground lies inside that wheel. "
                "Click a wheel that stands before the guide's top.")
    if "overlap: no straight run" in text:
        return re.sub(r"[Cc]ontact (\d+)", said, text).split(". ")[0] + ". " + " and ".join(
            said(m) for m in re.finditer(r"[Cc]ontact (\d+)", text)) + (" are too near each other: the cable cannot go from one to the other. "
                                                                        "Click wheels further apart, from the front to the back.")
    return re.sub(r"[Cc]ontact (\d+)", said, text)


def _order(lay, its):
    """The cables' numbers from left to right (bottom to top) when the user set it, else None."""
    if not lay.own_order:
        return None
    names = [it.name for it in its]
    out = [names.index(r.cable) for r in lay.order if r.cable in names]
    return out + [i for i in range(len(its)) if i not in out]


def _write_order(lay, its, laid) -> None:
    """The list shows how they lie; its own rows stay when the user set the order."""
    if lay.own_order:
        have = [r.cable for r in lay.order]
        want = [n for n in have if n in {it.name for it in its}]
        want += [it.name for it in its if it.name not in want]
    else:
        at = sorted(range(len(its)), key=lambda i: (round(laid.cables[i].up, 4) if lay.arrange == "OVER" else 0.0,
                                                    -laid.cables[i].left))
        want = [its[i].name for i in at]
        have = [r.cable for r in lay.order]
    if want != have:
        lay.order.clear()
        for n in want:
            lay.order.add().cable = n


def _say(scene, lay, its, laid, first) -> list:
    """The cables' problems and the lay's notes written down; the warnings for Build."""
    from . import paths_sea
    out = []
    for it, c in zip(its, laid.cables):
        r, f, metres, _place, words = c.tightest
        limit = paths_sea.min_bend(it)
        low = float(r) < (1.0 - BEND_SLACK) * float(limit)
        frame = None if first is None else int(first) + int(f)
        problem, at = "", 0
        if not c.ok.all():
            k = int(np.argmin(c.ok))
            problem, at = "finds no way over its wheels " + ("in this pose" if first is None else f"at frame {first + k}"), \
                0 if first is None else first + k
        elif low:
            rule = f"{limit / max(float(it.diameter), 1e-9):.0f} {paths_sea.DEFAULT_MBR_MARK}" if paths_sea.mbr_default(it) \
                else "its smallest bend"
            problem = (f"bends to R {ut.m(float(r), 2)} {words} " + ("in this pose" if first is None else f"at frame {frame}")
                       + f"; it may take R {ut.m(limit, 2)} ({rule})")
            at = frame or 0
        one = {"label": words, "name": "", "kind": KIND, "r": round(float(r), 5) if math.isfinite(r) else None, "frame": frame,
               "limit": round(float(limit), 5), "s": round(float(metres), 3)}
        text = json.dumps({"mbr": round(float(limit), 5), "default": paths_sea.mbr_default(it),
                           "tightest": one if one["r"] is not None else None, "low": [one] if low else []}, sort_keys=True)
        with paths._quiet(it):
            if it.along_info != text:
                it.along_info = text
            if it.problem != problem or it.problem_frame != at:
                it.problem, it.problem_frame = problem, at
            if abs(it.length - c.length) > 1e-4:
                it.length = c.length
        if problem:
            out.append(f"Cable '{paths.label(it)}' {problem}")
    notes, most = [], None
    for n in laid.notes:                                    # (a tight bend is said by its cable; what is drawn in: the most of it)
        got = DRAWN_IN.match(n)
        if got is not None and (most is None or float(got[2]) > most[0]):
            most = float(got[2]), n
        elif got is None and " bends to a radius of " not in n:
            notes.append(G.frames_in(n, first))
    out += notes
    if most is not None:                                    # (as it should be: for the panel, no warning)
        notes.append(G.frames_in(most[1], first))
    text = json.dumps(notes)
    with paths._quiet(lay):
        if lay.problem:
            lay.problem = ""
        if lay.notes != text:
            lay.notes = text
    return out


def notes_of(lay) -> list:
    try:
        return [str(t) for t in json.loads(lay.notes)] if lay.notes else []
    except ValueError:
        return []


def _work(scene, lay, its, mats, first, keep_ground: bool = False) -> list:
    """Work the lay out for these places and draw its cables. ``first``: the frame of the first place, None for the pose shown."""
    t0 = time.perf_counter()
    try:
        seats = seats_of(scene, its)
        laid = _solve(scene, lay, its, mats, keep_ground, seats=seats)
    except L.LayError as exc:                               # they stay as they were drawn last
        why = G.frames_in(str(exc), first)
        with paths._quiet(lay):
            if lay.problem != why:
                lay.problem = why
            if lay.notes:
                lay.notes = ""
        for it in its:
            with paths._quiet(it):
                if it.problem != why:
                    it.problem, it.problem_frame = why, 0
            sync(scene, it)
        return [f"Cables into the ground '{lay.name}': {why}"]
    out = _say(scene, lay, its, laid, first)
    _write_order(lay, its, laid)
    from . import cable_lift
    for it, c in zip(its, laid.cables):
        pack = G.pack(c)
        if first is not None and len(c.middle) > 1:             # (task 0870d: a crane lifts it over first)
            pack = cable_lift.drawn(scene, it, pack, first, out)
        _write(scene, it, pack, first)
        _wraps(it, c, seats)
        if first is not None and len(c.middle) > 1:
            _key_joint(scene, it, c, first, seats)
        sync(scene, it)
    _STATE["took"] = time.perf_counter() - t0
    return out


def _wraps(item, c, seats) -> None:
    """How far it lies round each wheel at the first picture, for the contacts' rows."""
    pts, s = c.middle[0], c.middle_s[0]
    for k, w in enumerate(paths._wheels(item)):
        m = np.array(paths._world(w.carrier))
        local, R = seats[w.as_pointer()]
        centre = m[:3, :3] @ local + m[:3, 3]
        axis = P._unit(m[:3, :3] @ np.array(w.axis))
        r = pts - centre
        off = np.linalg.norm(r - (r @ axis)[:, None] * axis, axis=1)
        on = np.flatnonzero(np.abs(off - R) < 0.002 + 0.002 * R)
        wrap = float(s[on[-1]] - s[on[0]]) / R if len(on) > 1 else 0.0
        if abs(w.wrap - wrap) > 1e-4:
            with paths._quiet(w):
                w.wrap, w.s = wrap, float(s[on].mean()) if len(on) else 0.0


def joint_values(scene, item, c, seats=None) -> np.ndarray:
    """(F,) the metres that have run through the machine since the first picture: its speed joint's value, which its wheels
    follow. Read from the first wheel that turns with it, so their turning is the core's to the last digit."""
    sign = -1.0 if item.reverse else 1.0
    for k, w in enumerate(paths._wheels(item)):
        if w.kind == "SHEAVE" and w.turns and w.joint and joints.find(scene, w.joint) is not None:
            radius = (seats or seats_of(scene, [item]))[w.as_pointer()][1]
            return sign * (1.0 if w.side >= 0 else -1.0) * np.asarray(c.turn[:, k]) * radius
    return sign * (np.asarray(c.lies) - float(c.lies[0]))


def _key_joint(scene, item, c, first: int, seats) -> None:
    v = joint_values(scene, item, c, seats)
    j = joints.find(scene, item.joint) if item.joint else None
    if j is None or j.motion is None or j.follows:
        return                                              # (its speed was put behind another joint: the user's choice)
    if float(np.ptp(v)) > 1e-7 or paths.TIGHT in j.motion:
        paths._write_tight(scene, item, v, first)


# ------------------------------------------------------------------------------------------------- places: now, and at Build

def _mats_now(scene, lay, its) -> dict:
    return {n: np.array(paths._world(o))[None] for n, o in _objects(scene, lay, its).items()}


def _key_of(obs: dict) -> str:
    return json.dumps(sorted(obs))


def _store(lay, obs: dict, mats: dict, first: int) -> None:
    names = sorted(obs)
    idprops.store_array(lay, PLACES, np.stack([mats[n][:, :3] for n in names], axis=1), dtype=np.float64)
    lay[PLACES_OF], lay[PLACES_FIRST] = _key_of(obs), int(first)


def _heights(scene, xy):
    from . import maker_terrain
    t = maker_terrain.current(scene)
    return None if t is None else np.asarray(t.height(xy[:, 0], xy[:, 1]), float)


def _store_ground(scene, lay, places: np.ndarray) -> None:
    """The terrain under the machine's way and round it, as this Build saw it."""
    at = places[::max(len(places) // 80, 1), :2, 3]
    way = P._unit(at[-1] - at[0] + (1e-9, 0.0))
    ends = [at[0] - k * way for k in range(4, 41, 4)] + [at[-1] + k * way for k in range(4, 41, 4)]
    around = [at + np.array([r * math.cos(a), r * math.sin(a)]) for r in (1.0, 3.0) for a in np.arange(6) * math.pi / 3.0]
    xy = np.concatenate([at, np.array(ends), *around])
    h = _heights(scene, xy)
    if h is not None:
        idprops.store_array(lay, GROUND_WAS, np.column_stack([xy, h]), dtype=np.float64)
    elif GROUND_WAS in lay:
        del lay[GROUND_WAS]


def _ground_changed(scene, lay) -> bool:
    """Is the terrain another one than at the last Build? (Opening and saving a project write its tiles again too.)"""
    if GROUND_WAS not in lay:
        return _heights(scene, np.zeros((1, 2))) is not None
    was = np.array(lay[GROUND_WAS], dtype=float).reshape(-1, 3)
    now = _heights(scene, was[:, :2])
    return now is None or bool(np.nanmax(np.abs(now - was[:, 2])) > 0.005)


def _drop(lay) -> None:
    for key in (PLACES, PLACES_OF, PLACES_FIRST, GROUND_WAS):
        if key in lay:
            del lay[key]


def _stored(scene, lay, its):
    """(places, first frame) the last Build read, or None when they are for other objects."""
    obs = _objects(scene, lay, its)
    if PLACES not in lay or lay.get(PLACES_OF) != _key_of(obs):
        return None
    data = np.array(lay[PLACES], dtype=float)
    if not len(data) or data.size % (len(obs) * 12):
        return None
    data = data.reshape(-1, len(obs), 3, 4)
    full = np.zeros((len(data), len(obs), 4, 4))
    full[:, :, :3], full[:, :, 3, 3] = data, 1.0
    return {n: full[:, k] for k, n in enumerate(sorted(obs))}, int(lay.get(PLACES_FIRST, 1))


def rebuild(scene, lay, keep_ground: bool = False) -> list:
    """The cables of a lay again for how it is set now: the pose shown, or every frame read at the last Build."""
    if lay is None:
        return []
    lname = lay.name
    paths._STATE["busy"] += 1
    try:
        its = _usable(scene, lay)
        for it in cables_of(scene, lay):
            if it not in its:
                sync(scene, it)
        if not its:
            return []
        got = _stored(scene, lay, its) if paths._baked(scene) else None
        if got is not None:
            from . import animation
            mine = animation.edited_keys(scene)
            out = _work(scene, lay, its, got[0], got[1], keep_ground)
            animation.refresh_prints(scene, mine)           # (the new keys of its joints are Build's, not the user's)
            return out
        if not paths._baked(scene):
            _drop(lay)
        elif PLACES in lay:                                 # another drive or joint moves it now: its film was read for the old one
            from . import animation
            animation.clear_keys(scene)
            scene.fresing.last_message = "Another part moves the machine now: press Build & play again"
            lay = get(scene, lname)
            its = _usable(scene, lay)
        mats = _mats_now(scene, lay, its)
        _STATE["last"][scene.name, lay.name] = mats
        return _work(scene, lay, its, mats, None, keep_ground)
    finally:
        paths._STATE["busy"] -= 1


def changed(scene, lay) -> None:
    """A setting of the lay changed (props.py calls this)."""
    if paths._STATE["busy"] or lay is None or get(scene, lay.name) is None:
        return
    rebuild(scene, lay, keep_ground=True)
    for it in cables_of(scene, lay):
        moving = bool(it.enabled) if not paths._baked(scene) else it.moving
        if it.moving != moving:
            with paths._quiet(it):
                it.moving = moving


def _all(scene, fn) -> list:
    out = []
    for i in range(len(lays(scene))):
        out += fn(lays(scene)[i]) or []
    return out


def rebuild_all(scene) -> list:
    return _all(scene, lambda lay: rebuild(scene, lay))


# ---- live

def _moved(scene, lay, its) -> bool:
    last = _STATE["last"].get((scene.name, lay.name))
    now = _mats_now(scene, lay, its)
    if last is None or set(last) != set(now):
        return True
    return any(float(np.abs(now[n] - last[n]).max()) > paths.MOVE_TOL for n in now)


def live(scene, force: bool = False) -> bool:
    """The cables for where the machine stands now. True when something was written. In the window an update that takes long
    waits until it rests (nothing is drawn wrong meanwhile: the cables lie where they lay)."""
    wrote = False
    for i in range(len(lays(scene))):
        lay = lays(scene)[i]
        its = _usable(scene, lay)
        if not its or not (force or any(it.moving for it in its)) or not (force or _moved(scene, lay, its)):
            continue
        if not force and not bpy.app.background and _STATE["took"] > SLOW:
            _later()
            continue
        _drop(lay)
        rebuild(scene, lay, keep_ground=not force)
        wrote = True
    return wrote


def _later() -> None:
    _STATE["due"] = time.monotonic() + REST
    if not bpy.app.timers.is_registered(_rested):
        bpy.app.timers.register(_rested, first_interval=REST)


def _rested():
    left = _STATE["due"] - time.monotonic()
    if left > 0.0:
        return left
    scene = bpy.context.scene
    try:
        if scene is None or not hasattr(scene, "fresing") or flex.undoing():
            return None
        if paths._STATE["busy"]:
            return REST
        flex._STATE["live"] += 1
        try:
            for i in range(len(lays(scene))):
                lay = lays(scene)[i]
                its = _usable(scene, lay)
                if its and not paths._baked(scene) and _moved(scene, lay, its):
                    rebuild(scene, lay, keep_ground=True)
        finally:
            flex._STATE["live"] -= 1
        flex._redraw_views()
        flex._step_after_live()
    except Exception as exc:                                # never break the app's update loop
        print("Fresing Render: cables into the ground not worked out:", exc)
    return None


# ---- Build

def _varies(ob) -> bool:
    n = 0
    while ob is not None and n < 400:
        if paths._varies(ob):
            return True
        ob, n = ob.parent, n + 1
    return False


def objects(scene) -> list:
    """Build's pass through the frames reads these places too (``paths._read_hook``, ``paths._bake_steps``); nothing when no lay's
    machine moves along the animation."""
    out = {}
    for lay in lays(scene):
        its = _usable(scene, lay)
        obs = _objects(scene, lay, its) if its else {}
        if any(_varies(o) for o in obs.values()):
            out.update(obs)
    return list(out.values())


_SAME = ((re.compile(r"^Cable '.*' bends to R ([\d.,]+)"), -1.0, "bend tighter than they may too"),
         (re.compile(r"^Cable '.*' lies ([\d.,]+) .*first wheel"), 1.0, "are picked up from beside it too"))


def grouped(notes: list) -> list:
    """Build's warnings with what three cables or more have in common said once: the worst of them, and how many more (task 0879b)."""
    out = list(notes)
    for find, way, words in _SAME:
        got = [(way * float(m[1].replace(",", ".")), n) for n in out if (m := find.match(n)) is not None]
        if len(got) > 2:
            worst = max(got, key=lambda q: q[0])[1]
            rest = {n for _v, n in got} - {worst}
            out = [n if n != worst else f"{n.rstrip('.')}. {len(got) - 1} more cables {words}: their rows say how much" for n in out if n not in rest]
    return out


def bake(scene, first: int, frames: int, mats: dict) -> list:
    """Build: every frame of every lay. ``mats``: the places the cables' pass read already."""
    from . import cable_lift
    _STATE["ground"].clear()
    notes = []
    for i in range(len(lays(scene))):
        lay = lays(scene)[i]
        for it in cables_of(scene, lay):
            if it.enabled and broken(scene, it):
                notes.append(f"Cable '{paths.label(it)}': {broken(scene, it)}")
        its = _usable(scene, lay)
        if not its:
            continue
        obs = _objects(scene, lay, its)
        n = frames if any(_varies(o) for o in obs.values()) else 1
        if not all(k in mats and len(mats[k]) >= n for k in obs):
            mats = {**mats, **flex.read_places(scene, list(obs.values()), first, n, keep_shown=False)}
        got = {k: np.asarray(mats[k], float)[:n] for k in obs}
        moving = n > 1 and any(float(np.abs(m - m[0]).max()) > paths.MOVE_TOL for m in got.values())
        if not moving and frames > 1 and cable_lift.lifts(scene, its):      # (task 0870d: the machine only waits for its cables)
            got, moving = {k: np.repeat(m[:1], frames, axis=0) for k, m in got.items()}, True
        if moving:
            _store(lay, obs, got, first)
            _store_ground(scene, lay, got[lay.guide.name])
        else:
            _drop(lay)
            got = {k: m[:1] for k, m in got.items()}
        for it in its:
            if it.moving != moving:
                with paths._quiet(it):
                    it.moving = moving
        _STATE["last"].pop((scene.name, lay.name), None)
        notes += _work(scene, lay, its, got, first)
    return grouped(notes)


def after_clear(scene) -> None:
    """'Clear keys': the cables follow the machine live again."""
    for i in range(len(lays(scene))):
        lay = lays(scene)[i]
        _drop(lay)
        for it in _usable(scene, lay):
            if not it.moving:
                with paths._quiet(it):
                    it.moving = True
        rebuild(scene, lay)


# ------------------------------------------------------------------------------------------------- the drawing

def _write(scene, item, pack: G.Pack, first) -> None:
    """The pack into the cable's shapes mesh: its table as the first three points per frame, then the cable's points."""
    if paths._shapes(scene, item) is None:
        flex._made_live()
    sh = paths._shapes(scene, item, create=True)
    me, F, n = sh.data, len(pack.table), len(pack.co)
    inv = np.linalg.inv(np.array(paths._world(item.part)))
    co = np.concatenate([pack.table.reshape(-1, 3), pack.co @ inv[:3, :3].T + inv[:3, 3]])
    flex.fit_points(me, 3 * F + n, ((paths.S_ATTR, "FLOAT"), (N_ATTR, "FLOAT_VECTOR")))
    me.vertices.foreach_set("co", np.ascontiguousarray(co, np.float32).reshape(-1))
    me.attributes[paths.S_ATTR].data.foreach_set("value", np.concatenate([np.zeros(3 * F), pack.s]).astype(np.float32))
    side = np.concatenate([np.zeros((3 * F, 3)), pack.n @ inv[:3, :3].T]).astype(np.float32)
    me.attributes[N_ATTR].data.foreach_set("vector", np.ascontiguousarray(side).reshape(-1))
    me.update_tag()
    for key, value in ((paths._FRAMES, F), (paths._PER, 0), (paths._FIRST, 0 if first is None else int(first))):
        if sh.get(key) != value:
            sh[key] = value
    if sh.matrix_basis != Matrix.Identity(4):
        sh.matrix_basis = Matrix.Identity(4)
    paths._STATE["arrays"].pop(paths._k(scene, item), None)
    _STATE["packs"][paths._k(scene, item)] = pack


def pack_of(scene, item):
    """What is drawn (a ``ground_cable.Pack``, world), read back from the shapes mesh when it is not at hand; None: nothing."""
    k = paths._k(scene, item)
    got = _STATE["packs"].get(k)
    if got is not None:
        return got
    sh = paths._shapes(scene, item)
    F = paths._layout_of(sh)[0]
    if sh is None or F < 1 or len(sh.data.vertices) <= 3 * F or N_ATTR not in sh.data.attributes:
        return None
    n = len(sh.data.vertices)
    co, s, side = np.empty(3 * n, np.float32), np.empty(n, np.float32), np.empty(3 * n, np.float32)
    sh.data.vertices.foreach_get("co", co)
    sh.data.attributes[paths.S_ATTR].data.foreach_get("value", s)
    sh.data.attributes[N_ATTR].data.foreach_get("vector", side)
    co = co.reshape(-1, 3).astype(float)
    m = np.array(paths._world(item.part))
    got = G.Pack(co[:3 * F].reshape(F, 9), co[3 * F:] @ m[:3, :3].T + m[:3, 3], s[3 * F:].astype(float),
                 side.reshape(-1, 3)[3 * F:].astype(float) @ m[:3, :3].T)
    _STATE["packs"][k] = got
    return got


def shape_now(scene, item) -> tuple:
    """(points (n, 3) world, metres (n,)) of the cable at the frame shown."""
    p = pack_of(scene, item) if paths._alive(scene, item.part) else None
    if p is None:
        return np.zeros((0, 3)), np.zeros(0)
    return p.at(paths._moment_now(scene, item))


def _build_tree(ng) -> None:
    b = flex._Nodes(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    shapes = flex._shapes_geometry(b, gin)

    def whole(op, x, y):
        n = b.new("FunctionNodeIntegerMath", operation=op)
        for k, v in enumerate((x, y)):
            if isinstance(v, int):
                n.inputs[k].default_value = v
            else:
                b.link(v, n.inputs[k])
        return n.outputs[0]

    def test(op, x, y):
        n = b.new("FunctionNodeCompare", data_type="INT", operation=op)
        for name, v in (("A", x), ("B", y)):
            s = flex._sock(n.inputs, name)
            if isinstance(v, int):
                s.default_value = v
            else:
                b.link(v, s)
        return n.outputs[0]

    def both(x, y):
        n = b.new("FunctionNodeBooleanMath", operation="AND")
        b.link(x, n.inputs[0])
        b.link(y, n.inputs[1])
        return n.outputs[0]

    def switch(kind, on, no, yes):
        n = b.new("GeometryNodeSwitch", input_type=kind)
        b.link(on, n.inputs["Switch"])
        for name, v in (("False", no), ("True", yes)):
            s = flex._sock(n.inputs, name)
            if isinstance(v, (int, float)):
                s.default_value = v
            else:
                b.link(v, s)
        return flex._sock(n.outputs, "Output")

    # the row of the table for the frame shown
    row = whole("MULTIPLY", flex._moment(b, gin), 3)
    cells = []
    for k in range(3):
        xyz = b.new("ShaderNodeSeparateXYZ")
        b.link(flex._sample(b, shapes, whole("ADD", row, k)), xyz.inputs[0])
        cells += [xyz.outputs[i] for i in range(3)]

    def as_int(x):
        n = b.new("FunctionNodeFloatToInt", rounding_mode="ROUND")
        b.link(x, n.inputs[0])
        return n.outputs[0]
    own, count, a0, na, l0, nl = (as_int(c) for c in cells[:6])

    line = b.new("GeometryNodeMeshLine")
    b.link(count, line.inputs["Count"])
    line.inputs["Offset"].default_value = (0.0, 0.0, 0.0)
    i = b.new("GeometryNodeInputIndex").outputs[0]
    last = whole("SUBTRACT", count, 1)
    start = whole("SUBTRACT", last, nl)                     # the first point that lies in the slot
    ahead = both(test("GREATER_EQUAL", i, 1), test("LESS_EQUAL", i, na))
    laid = both(test("GREATER_EQUAL", i, start), test("LESS_THAN", i, last))
    k = whole("ADD", own, i)
    k = whole("SUBTRACT", k, switch("INT", test("GREATER_THAN", i, na), 0, na))
    k = whole("SUBTRACT", k, switch("INT", test("EQUAL", i, last), 0, nl))
    k = switch("INT", ahead, k, whole("ADD", a0, whole("SUBTRACT", i, 1)))
    k = switch("INT", laid, k, whole("ADD", l0, whole("SUBTRACT", i, start)))
    index = whole("ADD", k, whole("MULTIPLY", gin.outputs["Frames"], 3))
    off = switch("FLOAT", laid, switch("FLOAT", ahead, 0.0, cells[6]), cells[7])

    place = b.new("GeometryNodeSetPosition")
    b.link(line.outputs["Mesh"], place.inputs["Geometry"])
    b.link(flex._sample(b, shapes, index), place.inputs["Position"])
    curve = b.new("GeometryNodeMeshToCurve")
    b.link(place.outputs[0], curve.inputs["Mesh"])
    side = b.new("GeometryNodeSetCurveNormal")
    b.link(curve.outputs[0], side.inputs["Curve"])
    side.inputs["Mode"].default_value = "Free"
    b.link(flex._sample(b, shapes, index, N_ATTR), side.inputs["Normal"])
    metres = b.new("ShaderNodeMath", operation="ADD")
    b.link(paths._float_at(b, shapes, index, paths.S_ATTR), metres.inputs[0])
    b.link(off, metres.inputs[1])
    path, along = paths._capture(b, side.outputs[0], metres.outputs[0])
    circle = b.new("GeometryNodeCurvePrimitiveCircle")
    circle.inputs["Resolution"].default_value = paths.SIDES
    b.link(gin.outputs["Radius"], circle.inputs["Radius"])
    profile, share = paths._capture(b, circle.outputs["Curve"], b.new("GeometryNodeSplineParameter").outputs["Factor"])
    tube = b.new("GeometryNodeCurveToMesh")
    b.link(path, tube.inputs["Curve"])
    b.link(profile, tube.inputs["Profile Curve"])
    tube.inputs["Fill Caps"].default_value = True
    b.link(flex._slot(b, flex._shade(b, paths.store_look_attribute(b, tube.outputs[0], share, along))), gout.inputs[0])


_INPUTS = (("Shapes", "NodeSocketObject"), ("First", "NodeSocketInt"), ("Frames", "NodeSocketInt"),
           ("Per frame", "NodeSocketInt"), ("Offset", "NodeSocketInt"), ("Radius", "NodeSocketFloat"))


def _tree():
    ng = bpy.data.node_groups.get(TREE)
    if ng is not None and ng.get(paths.PART) == paths.VERSION:
        return ng
    if ng is not None:
        ng.name = TREE + " old"
    ng = bpy.data.node_groups.new(TREE, "GeometryNodeTree")
    ng[paths.PART] = paths.VERSION
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for name, kind in _INPUTS:
        ng.interface.new_socket(name, in_out="INPUT", socket_type=kind)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    _build_tree(ng)
    paths._STATE["inputs"].pop(ng.name, None)
    return ng


def sync(scene, item) -> None:
    """The cable's object has its modifier with the inputs of its shapes mesh (``paths._sync``); off or broken: its plain tube."""
    part = item.part
    if not paths._alive(scene, part):
        return
    sh = paths._shapes(scene, item)
    F, _per, first = paths._layout_of(sh)
    on = paths._usable(scene, item) and sh is not None and F >= 1 and len(sh.data.vertices) > 3 * F
    mod = part.modifiers.get(paths.MOD)
    if not on:
        if mod is not None and (mod.show_viewport or mod.show_render):
            mod.show_viewport = mod.show_render = False
        return
    if mod is None or mod.type != "NODES":
        if mod is not None:
            part.modifiers.remove(mod)
        mod = part.modifiers.new(paths.MOD, "NODES")
        if len(part.modifiers) > 1:
            part.modifiers.move(len(part.modifiers) - 1, 0)
    tree, wrote = _tree(), False
    if mod.node_group != tree:
        mod.node_group, wrote = tree, True
    ins = paths._tree_inputs(tree)
    for name, value in {"Shapes": sh, "First": first, "Frames": F, "Per frame": 1, "Offset": 0,
                        "Radius": 0.5 * float(item.diameter) / paths._scale(paths._world(part))}.items():
        wrote |= flex._put(mod, ins[name], value)
    if not (mod.show_viewport and mod.show_render):
        mod.show_viewport = mod.show_render = True
    if wrote:
        part.update_tag()


def status(scene, item) -> tuple:
    """(words, state) of the list row: ``paths.status`` for a cable into the ground."""
    if pack_of(scene, item) is None:
        return (item.problem or "it cannot be laid"), "ERROR"
    lay = lay_of(scene, item)
    if lay.problem:
        return lay.problem, "ERROR"
    if item.problem:
        return item.problem, "WARN"
    return f"{ut.m(item.length, 1)} from the ground into the ground" + \
        (", a shape per frame" if item.moving and paths._baked(scene) else ""), "OK"


# ------------------------------------------------------------------------------------------------- setting them up

def guide_bodies(scene, ob, lift=None) -> list:
    """The parts that make the clicked guide: the part itself, and the plates beside it in the same assembly that stand as high
    and as far along (a guide drawn as two side plates)."""
    out = [ob]
    home = build.logical_parent(ob)
    if home is None or home.get(build.PROP_ROOT):
        return out

    def box(o):
        m = np.array(paths._world(o))
        c = np.array([tuple(v) for v in o.bound_box]) @ m[:3, :3].T + m[:3, 3]
        return c.min(axis=0), c.max(axis=0)
    a, b = box(ob)
    size = b - a
    thin = int(np.argmin(size[:2]))                         # across the way it drives
    for o in scene.objects:
        if o is ob or o.type != "MESH" or o.get(build.PROP_KIND) != "part" or build.logical_parent(o) != home:
            continue
        c, d = box(o)
        same = np.minimum(b, d) - np.maximum(a, c) > 0.6 * np.maximum(size, d - c)
        gap = max(float(c[thin] - b[thin]), float(a[thin] - d[thin]))
        if same[2] and same[1 - thin] and -0.02 < gap < 1.5:    # (beside it, not in one line with it: the blade before it)
            out.append(o)
    return out


def _guide_mesh(scene, ob) -> tuple:
    """(points (world), triangles) of the parts that make the guide."""
    v, t, n = [], [], 0
    for o in guide_bodies(scene, ob):
        verts, tris = flex._mesh_arrays(o.data)
        m = np.array(paths._world(o))
        v.append(verts @ m[:3, :3].T + m[:3, 3])
        t.append(np.asarray(tris) + n)
        n += len(verts)
    return np.concatenate(v), np.concatenate(t)


def read_guide(scene, ob, top, foot, forward):
    """(entry, mouth, width) world, from the two clicks (``ground_cable.inside``)."""
    return G.inside(*_guide_mesh(scene, ob), top, foot, forward)


def guide_line(scene, lay, its, forward, up) -> np.ndarray:
    """(k, 3) in the guide's own numbers, from its top to its foot: the way the cables take through it, read from its shape
    (``ground_cable.floor_line``); a guide of two side plates gives a straight run and an arc. ``forward`` and ``up``
    (the machine's, at the first picture) in its own numbers: the same line wherever the machine stands. Kept until the guide, its clicks or the cables' stack change."""
    from . import paths_sea
    ob = lay.guide
    thick = [float(it.diameter) for it in its]
    try:
        place, _n = L.lanes(thick, float(lay.width), lay.arrange.lower(), _order(lay, its), float(lay.gap))
        need = float((place[:, 1] + 0.5 * np.array(thick)).max())
        bend = max(paths_sea.min_bend(it) for it in its)
    except L.LayError:                                      # (said by the lay itself)
        need, bend = max(thick), L.BEND * max(thick)
    key = (build.mesh_id(ob.data), tuple(round(v, 5) for v in (*lay.entry, *lay.mouth)), tuple(np.round((*forward, *up), 3)), round(need, 4),
           round(float(lay.radius) or bend, 3))
    have = _STATE["lines"].get((scene.name, lay.name))
    if have is not None and have[0] == key:
        return have[1]
    m = np.array(paths._world(ob))
    turn = _rigid(m[None])[0, :3, :3]
    z = P._unit(np.round(up, 3))
    x = np.round(forward, 3)
    x = P._unit(x - (x @ z) * z)
    U = np.stack([x, np.cross(z, x), z], axis=1)            # the guide stood upright, its way forward along x

    def upright(p):
        return np.round((np.asarray(p, float) - m[:3, 3]) @ turn @ U, 5)
    verts, tris = _guide_mesh(scene, ob)
    entry, mouth = (upright(m[:3, :3] @ np.array(v) + m[:3, 3]) for v in (lay.entry, lay.mouth))
    line = G.floor_line(upright(verts), tris, entry, mouth, np.array([1.0, 0.0, 0.0]), need)
    if line is None:
        line = G.arc_line(entry, mouth, np.array([1.0, 0.0, 0.0]), float(lay.radius) or bend)
    line = line @ U.T @ turn.T @ np.linalg.inv(m[:3, :3]).T
    _STATE["lines"][(scene.name, lay.name)] = key, line
    return line


def foot_radius(scene, ob, mouth, forward) -> float:
    """The radius of the arc the guide's foot was drawn with, as the cables run on it (0: it has none)."""
    best = 0.0, 0.05
    for o in guide_bodies(scene, ob):
        axes = np.array(o.data.get("fr_axes", ()), float).reshape(-1, 7)
        m = np.array(paths._world(o))
        for row in axes:
            c, d = m[:3, :3] @ row[:3] + m[:3, 3], P._unit(m[:3, :3] @ row[3:6])
            up, along = float(c[2] - mouth[2]), float((c - mouth) @ forward)
            if abs(float(d[2])) < 0.1 and abs(float(d @ forward)) < 0.1 and 0.3 < up and abs(along) < best[1] * up:
                best = up, abs(along) / up
    return round(best[0], 4)


def _box_of(ob) -> list:
    c = np.array([tuple(v) for v in ob.bound_box])
    return [*c.min(axis=0), *c.max(axis=0)]


def _free_name(scene, base: str) -> str:
    names, name, n = {x.name for x in lays(scene)}, base, 2
    while name in names:
        name, n = f"{base} {n}", n + 1
    return name


def wheel_at(scene, ob, hit, thickness: float) -> dict:
    """``paths._wheel_at``, in the middle of the groove – also when the rim beside it was clicked (what one sees of a wheel from
    the side) or the groove is wider than the cable."""
    d = paths._wheel_at(scene, ob, hit, 0.5 * thickness)
    e, k = paths._axis_k(ob, hit)
    if d["radius"] - 0.5 * thickness > 1.02 * float(e.axes[k, 6]) * paths._scale(paths._world(ob)) + 0.002:
        # (a frame with a pin or a stub axle on it: the round face lies deep inside what goes round)
        raise paths.PathError(f"'{paths._part_name(ob)}' is not round where you clicked it: click a wheel or quadrant, on its groove or "
                              "its side.")
    verts, tris = flex._mesh_arrays(ob.data)
    m = np.array(paths._world(ob))
    at = float((np.asarray(hit, float) - d["centre"]) @ d["axis"])
    got = G.groove(verts @ m[:3, :3].T + m[:3, 3], tris, d["centre"], d["axis"], at, 0.5 * thickness)
    if got is None or got[1] < 0.8 * d["radius"]:
        return d
    return {**d, "centre": d["centre"] + got[0] * d["axis"], "radius": got[1]}


def _row(scene, ob, hit, thickness: float, forward, first: bool) -> dict:
    """A clicked wheel or quadrant as a contact row (places in the CAD pose)."""
    d = wheel_at(scene, ob, hit, thickness)
    axis = d["axis"]
    radial = np.asarray(hit, float) - d["centre"]
    radial -= (radial @ axis) * axis
    over = first or float(radial[2]) > -0.5 * float(np.linalg.norm(radial))
    way = np.cross(axis, (0.0, 0.0, 1.0 if over else -1.0))
    memo: dict = {}
    to = paths._cad(ob, memo) @ np.linalg.inv(np.array(paths._world(ob)))
    return {"kind": "SHEAVE" if d["full"] else "CHUTE", "name": paths._part_name(ob), "part": ob,
            "centre": to[:3, :3] @ d["centre"] + to[:3, 3], "axis": P._unit(to[:3, :3] @ axis), "radius": d["radius"],
            "surface": d["radius"] - 0.5 * thickness, "side": 1 if float(way @ -np.asarray(forward)) > 0.0 else -1,
            "wrap": 0.0, "gap": 0.0, "s": 0.0, "full": d["full"], "turns": True, "user": True}


def _local(ob, p) -> list:
    m = np.linalg.inv(np.array(paths._world(ob)))
    return [round(float(x), 6) for x in m[:3, :3] @ np.asarray(p, float) + m[:3, 3]]


def hits_of(item) -> list:
    try:
        return json.loads(item.get(HITS, "[]"))
    except (TypeError, ValueError):
        return []


def _forward_now(scene, picks, mouth, thickness: float) -> np.ndarray:
    w = wheel_at(scene, picks[0][0], picks[0][1], thickness)
    return forward_of([(w["centre"], w["axis"])], mouth)


def add(scene, picks, guide, top, foot, thickness: float, kind: str = "LAND", name: str = "") -> tuple:
    """The first cable of a machine: ``picks`` = [(part, the point clicked (world))] of its wheels or quadrants from the front to
    the back, ``guide`` = the part it goes down through, clicked at its ``top`` and its ``foot``. Returns (cable, notes). Raises
    ``paths.PathError``, a sentence; nothing stays then."""
    if not picks:
        raise paths.PathError("Click the wheel or quadrant the cable comes up over first.")
    used = next((x for x in lays(scene) if x.guide == guide and cables_of(scene, x)), None)
    if used is not None:
        raise paths.PathError(f"Cables go down '{used.name}' already: press Next cable… for another one through it.")
    picks, (top, foot) = _unbuilt(scene, picks, guide, [top, foot], thickness)
    try:
        f = _forward_now(scene, picks, foot, thickness)
    except L.LayError as exc:
        raise paths.PathError(str(exc)) from None
    got = read_guide(scene, guide, top, foot, f)
    if got is None or got[0][2] - got[1][2] < 0.02:
        raise paths.PathError(f"'{paths._part_name(guide)}' cannot be read as a guide: click its top and then its foot, where the "
                              "cables come out.")
    entry, mouth, width = got
    z = _guide_mesh(scene, guide)[0][:, 2]
    tall = float(z.max() - z.min())
    if entry[2] - mouth[2] < 0.3 * tall or mouth[2] > z.min() + 0.5 * tall or np.linalg.norm(np.subtract(top, foot)) < 0.3 * tall:
        raise paths.PathError(f"The two clicks on '{paths._part_name(guide)}' are too near each other: click its top, where the cables go in, "
                              "and then its foot, where they come out.")
    lay = lays(scene).add()
    with paths._quiet(lay):
        lay.name = _free_name(scene, paths._part_name(guide) or "Guide")
        lay.guide, lay.guide_uid = guide, paths._uid(guide)
        lay.entry, lay.mouth, lay.guide_box = _local(guide, entry), _local(guide, mouth), _box_of(guide)
        lay.width = max(math.floor(width * 1000.0) / 1000.0, 0.01)
        lay.radius = foot_radius(scene, guide, mouth, f)
    lname = lay.name
    try:
        return _make(scene, lname, picks, thickness, kind, name)
    except Exception:
        i = lays(scene).find(lname)
        if i >= 0:
            lays(scene).remove(i)
        raise


def _unbuilt(scene, picks, guide, points, thickness: float) -> tuple:
    """A built film is taken off before a cable is laid: the clicks, made where the parts stand in the film, go along with their
    parts. Returns (picks, points on the guide). What cannot be a wheel is refused first, with the film left on."""
    for ob, hit in picks:
        wheel_at(scene, ob, hit, thickness)
    if not paths._baked(scene):
        return picks, points
    from . import animation
    own = [(ob, _local(ob, hit)) for ob, hit in picks]
    on = [_local(guide, p) for p in points]
    animation.clear_keys(scene)
    bpy.context.view_layer.update()

    def world(ob, p):
        m = np.array(paths._world(ob))
        return m[:3, :3] @ np.array(p) + m[:3, 3]
    return [(ob, world(ob, p)) for ob, p in own], [world(guide, p) for p in on]


def _groove_of(c) -> tuple:
    return c.part.name, np.array(c.centre)


def _same_groove(a, b, thickness: float) -> bool:
    return a[0] == b[0] and float(np.linalg.norm(a[1] - b[1])) < 0.4 * thickness


def _make(scene, lname: str, picks, thickness: float, kind: str, name: str) -> tuple:
    from ..core import flex_kinds as K
    from . import drawn
    lay = get(scene, lname)
    if len(cables_of(scene, lay)) >= L.MOST:
        raise paths.PathError(f"{L.MOST} cables go down this guide already: the app lays no more through one.")
    g = np.array(paths._world(lay.guide))
    mouth = g[:3, :3] @ np.array(lay.mouth) + g[:3, 3]
    old = next(iter(_usable(scene, lay)), None)
    try:
        f = _forward_now(scene, picks, mouth, thickness)
        if old is not None:                                 # as the first cable drives: a turned quadrant does not turn it
            w = paths._wheels(old)[0]
            m = np.array(paths._world(w.carrier))
            f = forward_of([(m[:3, :3] @ np.array(w.centre) + m[:3, 3], P._unit(m[:3, :3] @ np.array(w.axis)))], mouth)
    except L.LayError as exc:
        raise paths.PathError(str(exc)) from None
    if len(picks) > 1:                                      # clicked from the back to the front: the other way round
        along = np.diff([float(wheel_at(scene, ob, hit, thickness)["centre"] @ f) for ob, hit in picks])
        if (along > 0.0).all():
            picks = list(reversed(picks))
    rows = [_row(scene, ob, hit, thickness, f, k == 0) for k, (ob, hit) in enumerate(picks)]
    taken = [_groove_of(c) for x in lays(scene) for it in cables_of(scene, x) for c in it.contacts if c.part is not None]
    k = K.get(kind) or K.get("LAND")
    size = next((s for s in k.sizes if abs(s.od - thickness) < 1e-6), None)
    item = paths.add_cable(scene, name or "Cable")
    index = paths.index_of(scene, item)
    try:
        with paths._quiet(item):
            item.look, item.drawn, item.cable_kind, item.kind_colour = "PLAIN", True, k.id, k.colours[0].id
            item.diameter = item.cad_diameter = thickness
            item.mbr = BENDS.get(k.id, 15.0) * thickness
            item.size_id = size.id if size is not None else ""
            item.a_kind = item.b_kind = KIND
            item.a_part = item.b_part = lay.guide
            item.a_uid = item.b_uid = lay.guide_uid
            item.ground = lname
        item["look_was"] = item.look
        item[HITS] = json.dumps([_local(ob, hit) for ob, hit in picks])
        iname = item.name
        part = drawn.make_object(scene, "CABLE", iname, np.array([mouth, mouth + (0.0, 0.0, 0.1)]), 0.5 * thickness)
        item = paths._cable(scene, index)
        with paths._quiet(item):
            item.part, item.part_uid = part, paths._uid(part)
        memo: dict = {}
        paths._make_joints(scene, item, rows, memo)
        item = paths._cable(scene, index)
        for d in rows:
            d.setdefault("carrier", d["part"])
            paths._write_contact(item.contacts.add(), d, memo)
        if any(_same_groove(_groove_of(c), x, thickness) for c in item.contacts if c.part is not None for x in taken):
            raise paths.PathError("Another cable runs through this groove already: click the next quadrant or another groove.")
        part[paths.PART] = True
        paths._STATE["busy"] += 1
        try:
            paths._couple(scene, paths._cable(scene, index))
            item = paths._cable(scene, index)
            paths._apply_look(scene, item)
            paths._pay_driver(scene, item)
            with paths._quiet(item):
                item.moving = True
        finally:
            paths._STATE["busy"] -= 1
        lay = get(scene, lname)
        bpy.context.view_layer.update()
        notes = rebuild(scene, lay)
        if lay.problem:
            raise paths.PathError(lay.problem)
        item = paths._cable(scene, index)
        pts, _s = shape_now(scene, item)
        drawn.set_tube(item.part, pts[G.simple(pts, 0.01)], 0.5 * thickness)       # (what shows when the cable is switched off)
        item.part.update_tag()
        try:                                                # its joint's arrow stands on the machine, where the cable comes up
            m = np.array(paths._world(rows[0]["carrier"]))
            c = paths._wheels(item)[0]
            p = m[:3, :3] @ np.array(c.centre) + m[:3, 3] + (0.0, 0.0, paths.radius_of(item, c))
            paths.place_joint(scene, item, np.array([p, p - f]))
        except Exception as exc:                            # noqa: BLE001 - the cable lies; its joint stays where it was made
            print("Fresing Render: the cable's joint not placed:", exc)
        return paths._cable(scene, index), notes
    except Exception:
        i = next((i for i, it in enumerate(scene.fresing.cables) if i == index), None)
        if i is not None:
            paths.remove(scene, i)
        raise


def twins(scene, item, ob, hit, thickness: float) -> tuple:
    """The next cable's wheels from its first one and the wheels of ``item``: ([(part, point)], the name of the wheel that has no
    twin beside it, '' when all have)."""
    ws, hits = paths._wheels(item), hits_of(item)
    now = wheel_at(scene, ob, hit, thickness)
    m = np.array(paths._world(ws[0].carrier))
    shift = now["centre"] - (m[:3, :3] @ np.array(ws[0].centre) + m[:3, 3])
    picks = [(ob, np.asarray(hit, float))]
    for k, c in enumerate(ws[1:], 1):
        m = np.array(paths._world(c.carrier))
        axis = P._unit(m[:3, :3] @ np.array(c.axis))
        if c.part is None or k >= len(hits):
            return picks, c.name
        w = np.array(paths._world(c.part))
        want = w[:3, :3] @ np.array(hits[k]) + w[:3, 3] + shift
        best = None
        for o in paths._parts_near(scene, want - 0.3, want + 0.3):
            if not o.visible_get() or o.get("fr_drawn"):
                continue
            inv = o.matrix_world.inverted_safe()
            ok, loc, _n, _i = o.closest_point_on_mesh(inv @ Vector(want))
            if not ok:
                continue
            p = np.array(o.matrix_world @ loc)
            d = float(np.linalg.norm(p - want))
            if d > 0.3 or (best is not None and d >= best[0]):
                continue
            try:
                got = wheel_at(scene, o, p, thickness)
            except paths.PathError:
                continue
            surface = got["radius"] - 0.5 * thickness
            if abs(float(got["axis"] @ axis)) > math.cos(math.radians(5.0)) and abs(surface - c.surface) < 0.25 * c.surface + 0.01:
                best = d, o, p
        if best is None:
            return picks, c.name
        picks.append(best[1:])
    return picks, ""


def add_next(scene, lay, picks, thickness: float, kind: str = "LAND", name: str = "") -> tuple:
    """Another cable through the same guide. ``picks``: its first wheel alone (the others are found beside those of the first
    cable) or all of them. Returns (cable, notes); raises ``paths.PathError``."""
    lname = lay.name
    picks, _on = _unbuilt(scene, picks, lay.guide, [], thickness)
    lay = get(scene, lname)
    have = _usable(scene, lay)
    if len(picks) == 1 and have:
        picks, missing = twins(scene, have[0], *picks[0], thickness)
        if missing:
            raise MissingWheel(f"There is no wheel for this cable beside '{missing}': click its other wheels too, from the front to "
                               "the back.")
    return _make(scene, lname, picks, thickness, kind, name or (have[0].name if have else ""))


class MissingWheel(paths.PathError):
    """The next cable's other wheels were not found: the user clicks them."""


# ---- changes to a cable's wheels (paths.flip_contact / remove_contact / add_contact end here)

def _try(scene, item, change, back) -> None:
    lay = lay_of(scene, item)
    change()
    rebuild(scene, lay)
    if lay.problem:
        why = lay.problem
        back()
        rebuild(scene, lay)
        raise paths.PathError(why)


def flip(scene, item, index: int) -> None:
    c = item.contacts[index]

    def turn():
        with paths._quiet(c):
            c.side = -int(c.side)
        paths._couple(scene, item)
    _try(scene, item, turn, turn)


def remove_wheel(scene, item, index: int) -> None:
    if len(paths._wheels(item)) < 2:
        raise paths.PathError("A cable into the ground needs a wheel or quadrant to come up over: this is its last one.")
    k = paths.index_of(scene, item)
    c, hits = item.contacts[index], hits_of(item)
    gone = c.joint if c.made_joint else ""
    if index < len(hits):
        del hits[index]
    item[HITS] = json.dumps(hits)
    item.contacts.remove(index)
    if gone and not any(x.joint == gone for it in scene.fresing.cables for x in it.contacts):
        paths._STATE["busy"] += 1
        try:
            paths._remove_joints(scene, [gone])
        finally:
            paths._STATE["busy"] -= 1
    rebuild(scene, lay_of(scene, paths._cable(scene, k)))


def add_wheel(scene, item, ob, hit) -> int:
    """Another wheel the cable runs over, put in its place from the front to the back; its number."""
    lay, k = lay_of(scene, item), paths.index_of(scene, item)
    g = np.array(paths._world(lay.guide))
    w = paths._wheels(item)[0]
    m = np.array(paths._world(w.carrier))
    f = forward_of([(m[:3, :3] @ np.array(w.centre) + m[:3, 3], P._unit(m[:3, :3] @ np.array(w.axis)))],
                   g[:3, :3] @ np.array(lay.mouth) + g[:3, 3])
    d = _row(scene, ob, hit, float(item.diameter), f, False)
    d["surface"] = d["radius"] - 0.5 * float(item.diameter)
    d["radius"] = d["surface"] + 0.5 * float(item.cad_diameter)
    memo: dict = {}

    def ahead(c, part):
        q = np.array(paths._world(part)) @ np.linalg.inv(paths._cad(part, memo)) if part is not None else np.eye(4)
        return float((q[:3, :3] @ np.asarray(c) + q[:3, 3]) @ f)
    x = ahead(d["centre"], ob)
    memo = {}
    paths._make_joints(scene, item, [d], memo)
    item = paths._cable(scene, k)
    d.setdefault("carrier", d["part"])
    at = sum(1 for c in item.contacts if float((np.array(paths._world(c.carrier)) @ np.array([*c.centre, 1.0]))[:3] @ f) > x)
    paths._write_contact(item.contacts.add(), d, memo)
    item.contacts.move(len(item.contacts) - 1, at)
    hits = hits_of(item)
    hits.insert(at, _local(ob, hit))
    item[HITS] = json.dumps(hits)
    paths._couple(scene, item)
    lay = lay_of(scene, paths._cable(scene, k))
    rebuild(scene, lay)
    if lay.problem:
        why = lay.problem
        remove_wheel(scene, paths._cable(scene, k), at)
        raise paths.PathError(why)
    return at


def move_in_order(scene, lay, index: int, up: bool) -> bool:
    """A cable one place up or down in the guide's order; from then on the order is the user's."""
    to = index + (-1 if up else 1)
    if not (0 <= index < len(lay.order) and 0 <= to < len(lay.order)):
        return False
    with paths._quiet(lay):
        lay.own_order = True
        lay.order.move(index, to)
        lay.order_index = to
    changed(scene, lay)
    return True


# ------------------------------------------------------------------------------------------------- what happens to a project

def cable_renamed(scene, item, old: str, new: str) -> None:
    from . import cable_lift
    cable_lift.cable_renamed(scene, old, new)               # (task 0870d)
    lay = lay_of(scene, item)
    for r in (lay.order if lay is not None else ()):
        if r.cable == old:
            r.cable = new


def joint_renamed(scene, old: str, new: str) -> None:
    for lay in lays(scene):
        if lay.mover == old:
            lay["mover"] = new


def after_remove(scene, name: str) -> None:
    """A cable of this lay was taken off the list: the others close up, the last one takes the lay with it."""
    lay = get(scene, name)
    if lay is None:
        return
    if not cables_of(scene, lay):
        lays(scene).remove(lays(scene).find(name))
        return
    names = {it.name for it in cables_of(scene, lay)}
    for k in reversed(range(len(lay.order))):
        if lay.order[k].cable not in names:
            lay.order.remove(k)
    rebuild(scene, lay)


def before_update(scene, by_uid, mapping) -> list:
    """A model update brought new parts: each guide is found again, its top and foot where they were on it (a guide drawn longer
    or wider: at the same share of its box)."""
    notes = []
    for lay in lays(scene):
        uid = lay.guide_uid
        if not uid or not (uid in mapping or uid in by_uid):
            continue
        ob = flex._new_object(scene, uid, by_uid, mapping)
        with paths._quiet(lay):
            lay.guide = ob
            if ob is None:
                notes.append(f"Cables into the ground '{lay.name}': their guide is gone in the new revision")
                continue
            a, b = np.array(lay.guide_box), np.array(_box_of(ob))
            if float(np.abs(a - b).max()) > 1e-5 and (a[3:] - a[:3] > 1e-6).all():
                for key in ("entry", "mouth"):
                    share = (np.array(getattr(lay, key)) - a[:3]) / (a[3:] - a[:3])
                    setattr(lay, key, tuple(b[:3] + share * (b[3:] - b[:3])))
                lay.guide_box = tuple(b)
    return notes


def after_update(scene, item) -> list:
    """The cable's wheels read again on the new parts where they were clicked (a bigger quadrant, a moved groove)."""
    notes, memo = [], {}
    r = 0.5 * float(item.cad_diameter or item.diameter)
    for c, hit in zip(item.contacts, hits_of(item)):
        if c.part is None or not paths._alive(scene, c.carrier):
            continue
        cad = paths._cad(c.part, memo)
        try:
            m = np.array(paths._world(c.part))
            p = Vector(hit)
            ok, loc, _n, _i = c.part.closest_point_on_mesh(p)
            d = wheel_at(scene, c.part, m[:3, :3] @ np.array(loc if ok else p) + m[:3, 3], 2.0 * r)
        except paths.PathError as exc:
            notes.append(f"Cable '{paths.label(item)}': {exc}")
            continue
        to = np.linalg.inv(paths._cad(c.carrier, memo)) @ cad @ np.linalg.inv(m)
        axis = P._unit(to[:3, :3] @ d["axis"])
        with paths._quiet(c):
            if float(axis @ np.array(c.axis)) < 0.0:
                axis = -axis
            c.centre, c.axis = tuple(to[:3, :3] @ d["centre"] + to[:3, 3]), tuple(axis)
            c.radius, c.surface = d["radius"], d["radius"] - r
    return notes


def on_tiles(*_args, **_kw) -> None:
    """The terrain changed: the cables on it lie again on it, once the brush rests."""
    scene = bpy.context.scene
    if scene is None or not hasattr(scene, "fresing") or not len(lays(scene)):
        return
    _STATE["ground"].clear()
    for key in [k for k in _STATE["last"] if k[0] == scene.name]:
        del _STATE["last"][key]
    if paths._baked(scene):                                 # (the machine was driven over the ground as it was: Build again)
        for lay in lays(scene):
            its = _usable(scene, lay) if PLACES in lay and _ground_changed(scene, lay) else []
            for it in its:
                with paths._quiet(it):
                    if not it.problem:
                        it.problem, it.problem_frame = OLD_GROUND, 0
    elif not bpy.app.background:
        _later()


# ------------------------------------------------------------------------------------------------- the 3D page

WEB_TOL = 0.004                         # m: the page's line lies this near the cable


def web_count(scene, ob) -> int:
    """How many rings the 3D page draws this cable with, the same in every picture (0: it is no such cable, or never moves)."""
    it = next((it for it in scene.fresing.cables if is_ground(it) and it.part == ob), None)
    p = pack_of(scene, it) if it is not None and paths._usable(scene, it) else None
    if p is None or len(p.table) < 2:
        return 0
    return max(len(G.simple(p.at(f)[0], WEB_TOL)) for f in range(0, len(p.table), 4)) + 4


def web_rows(points, n: int) -> np.ndarray:
    """Which ``n`` of a picture's points the page draws (the last one again and again when fewer are enough)."""
    tol = WEB_TOL
    k = G.simple(points, tol)
    while len(k) > n:
        tol *= 1.5
        k = G.simple(points, tol)
    return np.concatenate([k, np.full(n - len(k), len(points) - 1)])


# ------------------------------------------------------------------------------------------------- the clash check

def _line_distance(body, line, grow, clash_at, near_at):
    """Least signed distance to the part along the cable in part coordinates. Only refine segments near its box."""
    a, b = line[:-1], line[1:]
    keep = ((np.minimum(a, b) <= body.hi + grow) & (np.maximum(a, b) >= body.lo - grow)).all(axis=1)
    if not keep.any():
        return math.inf

    mesh = body.mesh
    nearest = mesh.ptree.find_nearest

    def distance(p):
        loc, normal, _, d = nearest(p)
        return -d if mesh._inside(p, loc, normal, d) else d

    # Work in the same centred space as MeshBody.distance. Adjacent segments share their endpoint queries.
    points = (line - mesh.c).tolist()
    ds = {i: distance(points[i]) for i in np.flatnonzero(np.r_[keep, False] | np.r_[False, keep])}
    best = min(ds.values())
    stack = [(points[i], points[i + 1], ds[i], ds[i + 1]) for i in np.flatnonzero(keep)]
    while stack:
        p, q, dp, dq = stack.pop()
        length = math.dist(p, q)
        # Refine the reported depth to 0.05 mm, but never round across a clash or near-miss threshold.
        limit = best - 0.00005
        if best >= near_at:
            limit = near_at
        elif best >= clash_at:
            limit = max(limit, clash_at)
        # Signed distance changes by at most the length travelled from either end. Outside, a closer
        # surface point would project onto this segment, leaving at least sqrt(d² - limit²) at each end.
        if length <= 1e-7 or dp + dq - length >= 2.0 * limit:
            continue
        if limit > 0 and math.sqrt(dp * dp - limit * limit) + math.sqrt(dq * dq - limit * limit) >= length:
            continue
        mid = tuple((x + y) * 0.5 for x, y in zip(p, q))
        d = distance(mid)
        best = min(best, d)
        stack.extend(((p, mid, dp, d), (mid, q, d, dq)))
    return best


def clash_rows(check) -> list:
    """Every cable over its machine in the clash check: a row for each stretch of frames in which its middle runs through a part
    that is not one of its wheels nor its guide (6 Animation > Clash check > Check hoses)."""
    from ..core import clash as CC
    from . import cable_lift, clash, flex_avoid
    scene = check.scene
    if not getattr(clash.settings(scene), "check_hoses", True) or not paths._baked(scene) or not len(lays(scene)) \
            or not len(check.names):
        return []
    s_lo, s_hi = flex._swept_boxes(check)
    times = np.asarray(check.times, float)
    out = []
    for lay in lays(scene):
        its = _usable(scene, lay)
        got = _stored(scene, lay, its) if its else None
        if got is None:
            continue
        try:
            laid = _solve(scene, lay, its, got[0], True)
        except L.LayError:
            continue
        first = got[1]
        F = len(next(iter(got[0].values())))
        guide = {o.name for o in guide_bodies(scene, lay.guide)}
        for it, c in zip(its, laid.cables):
            r = 0.5 * float(it.diameter)
            grow = r + max(check.near, 0.0) + 0.002
            skip = guide | {it.part.name} | {k.part.name for k in it.contacts if k.part is not None}
            want = first + np.arange(F, dtype=float)
            kt = np.clip(np.searchsorted(times, want), 0, len(times) - 1)
            have = np.abs(times[kt] - want) < 1e-6
            line = cable_lift.lifted_lines(scene, it, first, c.middle)       # (task 0870d: as it is lifted, until it is let go)
            if line is not c.middle:
                skip |= cable_lift.rack_names(scene, it)
            frames = np.flatnonzero(have)
            if not len(frames):
                continue
            f_lo = np.array([line[f].min(axis=0) for f in frames]) - grow
            f_hi = np.array([line[f].max(axis=0) for f in frames]) + grow
            near = np.flatnonzero(np.all(s_lo <= f_hi.max(axis=0), axis=1) & np.all(s_hi >= f_lo.min(axis=0), axis=1))
            for p in near:
                ob = scene.objects.get(check.names[p])
                if ob is None or ob.name in skip:
                    continue
                # Check all frame boxes together before building the mesh or looking at individual segments.
                mats = check.mats[kt[frames], int(p)]
                b_lo, b_hi = CC.world_boxes(mats, check.lo[p:p + 1], check.hi[p:p + 1])
                close = check.vis[kt[frames], p] & ((b_lo <= f_hi) & (b_hi >= f_lo)).all(axis=1)
                if not close.any():
                    continue
                body = flex_avoid.body_of(ob)
                if body is None:
                    continue
                hits, close_ = [], []
                clash_at = r - check.depth
                near_at = r + check.near if check.near > 0 else clash_at
                for f, inv in zip(frames[close], np.linalg.inv(flex_avoid._rigid(mats[close]))):
                    q = line[f] @ inv[:3, :3].T + inv[:3, 3]
                    depth = r - _line_distance(body, q, grow, clash_at, near_at)
                    if depth > check.depth:
                        hits.append(CC.Hit(float(first + f), depth, depth))
                    elif check.near > 0.0 and -depth < check.near:
                        close_.append(CC.Hit(float(first + f), -depth, 0.0))
                for kind, found in (("CLASH", hits), ("NEAR", close_)):
                    for row in (CC.merge(found, kind, paths.label(it), clash.label(ob)) if found else ()):
                        row.names = (it.part.name, ob.name)
                        out.append(row)
    return out


def forget() -> None:
    for key in ("last", "packs", "ground"):
        _STATE[key].clear()


def register() -> None:
    from . import clash, maker_terrain
    if clash_rows not in clash.ROW_HOOKS:
        clash.ROW_HOOKS.append(clash_rows)
    if on_tiles not in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.append(on_tiles)


def unregister() -> None:
    from . import clash, maker_terrain
    while clash_rows in clash.ROW_HOOKS:
        clash.ROW_HOOKS.remove(clash_rows)
    while on_tiles in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.remove(on_tiles)
    if bpy.app.timers.is_registered(_rested):
        bpy.app.timers.unregister(_rested)
    forget()
