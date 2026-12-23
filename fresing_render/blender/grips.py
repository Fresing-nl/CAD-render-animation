"""A tensioner that grips the cable (task 0532c; study 0532 pick 2 ★, notes n4 two tensioners in a row, n5 the pads
close on the cable).

A **grip** is a contact of a cable (``FRCableContact.kind`` "GRIP", 4 Motion > Cables and paths): a tensioner whose
two tracks (4 Motion > Tracks and belts) have gripping runs that face each other across the cable. Along the overlap
of the two rows of pad faces the cable is a straight piece held in the tensioner (``core.paths.solve_frames(grips=)``
through ``paths.grips_of``): its middle half a diameter off the pad faces of the track that stands still. The pads
close on the cable's diameter by a slide joint (the **squeeze**: the user's own – a slide joint that moves one track's
wheels and not the other's, along the grip's normal – else one the app makes on the largest assembly that holds the
moving track and not the other, tagged ``TAG``). The tracks run with the cable's joint. The tension steps at each grip
(``tensions``: the cable's top tension down to its Back tension, shared evenly).

**Three ways, one result** (``find_on`` does the work for all three):

1. *Add track along a cable* (``track_added``): when a new track's run faces another track's across a cable that runs
   through them, the cable gets the GRIP.
2. *A cable drawn or read after its tracks* (``paths.read_cad`` calls ``find_on``).
3. *A click on a track's part in Draw cable route* (``station``): the route is solved through the grip, then read as
   in 2.

A grip row is the user's (``user``): a new reading of the cable keeps it; Remove takes it off (and a squeeze joint the
app made). Everything else on the row (centre, axis, normal, length, gap) is worked out again from the tracks at every
reading. The tensioner's own in- and outlet rollers (round parts of the same tensioner on the grip's line beyond its
ends) join the route by themselves (owner's answer 4), unless the user took them off.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Vector

from ..core import grip as G
from ..core import paths as P
from ..core.words import plural
from . import build, flex, joints

TAG = "fr_grip"                         # on a squeeze joint's motion empty the app made: the grip's tracks' keys
SQUEEZE_ANGLE = math.radians(10.0)      # a slide joint along the grip's normal within this closes its pads
MOUTH = 0.3                             # m: a bend read this close to a grip's ends is its mouth (dropped)
INLET = 1.5                             # m: a tensioner's own roller this far beyond a grip's end joins the route …
INLET_TOL = 0.02                        # … when its surface lies within this of the cable's skin
KINK_NOTE = math.radians(1.0)           # a kink at a grip's mouth wider than this is reported


def _paths():
    from . import paths
    return paths


def _tracks():
    from . import tracks
    return tracks


def _alive(scene, ob) -> bool:
    return flex._alive(scene, ob)


def _np(m) -> np.ndarray:
    return np.array(m, dtype=float)


def is_grip(c) -> bool:
    return c.kind == "GRIP"


def grips_of_item(item) -> list:
    """The cable's GRIP rows, in order along it."""
    return [c for c in item.contacts if c.kind == "GRIP"]


def track_keys(c) -> list:
    return [k for k in (c.tracks or "").split("\n") if k]


def _track(scene, key: str):
    T = _tracks()
    return next((t for t in scene.fresing.tracks if T.key_of(t) == key), None)


def _wheels(scene, tr) -> list:
    return [w.part for w in tr.wheels if _alive(scene, w.part)]


def _home(scene, a, b):
    """The smallest assembly that holds both tracks' wheels (the tensioner), or None."""
    obs = _wheels(scene, a) + _wheels(scene, b)
    if not obs:
        return None
    p = build.logical_parent(obs[0])
    while p is not None:
        if all(flex._above(p, o) for o in obs):
            return p
        p = build.logical_parent(p)
    return None


def _name_of(ob) -> str:
    raw = str(ob.get(build.PROP_NAME, ob.name) if ob is not None else "Tensioner")
    return raw.replace(".ASM", "").strip().title() or "Tensioner"


# ---------------------------------------------------------------------------
# the squeeze joint
# ---------------------------------------------------------------------------

def _moves(j, tr, scene) -> bool:
    """Does joint ``j`` move every wheel of track ``tr``?"""
    if j.motion is None:
        return False
    ws = _wheels(scene, tr)
    return bool(ws) and all(j.motion.name in flex._movers(w) for w in ws)


def _user_squeezes(scene, fixed, moving, normal) -> dict:
    """{track key: (joint name, sign)} of the slide joints that move one track's wheels and not the other's, along
    the grip's normal within ``SQUEEZE_ANGLE`` (sign: + when the joint's + moves that track towards the cable)."""
    T = _tracks()
    out = {}
    n = np.asarray(normal, dtype=float)
    for j in scene.fresing.joints:
        if j.kind != "SLIDE" or j.frame is None or j.motion is None or TAG in j.motion:
            continue
        for tr, other, toward in ((moving, fixed, -n), (fixed, moving, n)):
            if _moves(j, tr, scene) and not any(j.motion.name in flex._movers(w) for w in _wheels(scene, other)):
                _o, d = joints.axis_world(j)
                d = np.array(d, dtype=float)
                c = float(d @ toward)
                if abs(c) >= math.cos(SQUEEZE_ANGLE) and T.key_of(tr) not in out:
                    out[T.key_of(tr)] = (j.name, 1.0 if c > 0.0 else -1.0)
    return out


def _made_squeeze(scene, keys: str):
    for j in scene.fresing.joints:
        if j.motion is not None and j.motion.get(TAG) == keys:
            return j
    return None


def _squeeze_asm(scene, moving, fixed):
    """The largest assembly that holds all of ``moving``'s wheels and none of ``fixed``'s (a top carriage)."""
    ws, others = _wheels(scene, moving), _wheels(scene, fixed)
    if not ws:
        return None
    best = None
    p = build.logical_parent(ws[0])
    while p is not None and p.get(build.PROP_KIND) == "assembly":
        if all(flex._above(p, o) for o in ws):
            if any(flex._above(p, o) for o in others):
                break
            best = p
        p = build.logical_parent(p)
    return best


def _make_squeeze(scene, keys: str, moving, fixed, normal, gap: float, label: str):
    """A slide joint on the moving track's carriage, + towards the cable, limits 0 … the CAD gap. Its name or ''."""
    asm = _squeeze_asm(scene, moving, fixed)
    if asm is None:
        return ""
    name = joints.unique_name(scene, f"{label} squeeze")
    with joints._batch(scene, objs=[asm]):
        w = joints.world_of(scene, asm)
        j = joints.create(scene, "SLIDE", [asm], w.translation.copy(), Vector(tuple(-np.asarray(normal, float))),
                          name=name)
        j.motion[TAG] = keys
        name = j.name
    j = joints.find(scene, name)
    j.slide_min, j.slide_max = min(0.0, -0.001), max(float(gap), 0.001)
    j.use_limits = True
    return name


def _set_squeeze(scene, c, diameter: float) -> None:
    """The squeeze joint(s) of grip ``c`` at the cable's diameter: value = (CAD gap - Ø) towards the cable (half each
    when both tracks close)."""
    names = [n for n in (c.squeeze or "").split("\n") if n]
    if not names:
        return
    amount = float(c.gap_cad) - float(diameter)
    if len(names) == 2:
        amount *= 0.5
    for entry in names:
        jn, _sep, sign = entry.partition("|")
        j = joints.find(scene, jn)
        if j is None:
            continue
        v = amount * (float(sign) if sign else 1.0)
        if c.squeeze_made and v < j.slide_min:
            j.slide_min = v
        if abs(joints.get_value(j) - v) > 1e-7:
            joints.set_value(j, v, use_limits=False)


def squeeze(scene, item, contact) -> None:
    """Close the pads of grip ``contact`` on the cable's diameter (its squeeze joint's value)."""
    if contact.kind == "GRIP" and contact.grips:
        _set_squeeze(scene, contact, float(item.diameter))


def diameter_changed(scene, item) -> None:
    """The cable's diameter changed: every grip closes on the new one."""
    for c in grips_of_item(item):
        squeeze(scene, item, c)


# ---------------------------------------------------------------------------
# finding the grips of a cable
# ---------------------------------------------------------------------------

def _cad_runs(scene, tr, memo: dict) -> list:
    return _tracks().gripping_runs(scene, tr, _paths()._cad(tr.carrier, memo))


def _forward(pts: np.ndarray, k) -> np.ndarray:
    k2 = min(int(k) + 1, len(pts) - 1)
    k1 = max(k2 - 1, 0)
    d = pts[k2] - pts[k1]
    n = float(np.linalg.norm(d))
    return d / n if n > 0.0 else np.array([1.0, 0.0, 0.0])


def _pairs(scene, item, pts: np.ndarray, memo: dict) -> list:
    """[(track a, track b, the grip, index of the cable point at its middle)] of every two tracks whose runs face
    each other across the cable (``pts``: its path in the CAD pose), each track in one grip at most (the closest
    pairs first)."""
    T = _tracks()
    trs = [t for t in scene.fresing.tracks if t.enabled and _alive(scene, t.carrier) and T.loop_object(scene, t)]
    if len(trs) < 2 or len(pts) < 2:
        return []
    runs = {T.key_of(t): _cad_runs(scene, t, memo) for t in trs}
    found = []
    for i, a in enumerate(trs):
        for b in trs[i + 1:]:
            g = G.best_grip(runs[T.key_of(a)], runs[T.key_of(b)])
            if g is None:
                continue
            k = G.passes(g, pts, float(item.diameter))      # (a place along the path: point + share)
            if k >= 0.0:
                found.append((g.gap, a, b, g, k))
    found.sort(key=lambda x: x[0])
    used, out = set(), []
    for _gap, a, b, g, k in found:
        ka, kb = T.key_of(a), T.key_of(b)
        if ka in used or kb in used:
            continue
        used |= {ka, kb}
        out.append((a, b, g, k))
    return out


def _sides(scene, a, b, g, old=None) -> tuple:
    """(the standing track, the one whose pads close, the closing track's key – '' = both –, the user's squeeze joints)
    of tracks ``a`` and ``b`` facing each other in grip ``g`` (normal a → b): the choice there was (``old``), else the
    user's slide joints, else the track whose pads face down (the upper one), else ``b``."""
    T = _tracks()
    ka, kb = T.key_of(a), T.key_of(b)
    users = _user_squeezes(scene, a, b, g.normal)
    if old is not None and old.get("closes") in (ka, kb) or (old is not None and old.get("closes") == ""
                                                             and len(users) == 2):
        moving_key = old["closes"]                      # (as it was: found then, or switched by the user)
    elif len(users) == 1:
        moving_key = next(iter(users))
    elif len(users) == 2:
        moving_key = ""
    elif abs(float(g.normal[2])) > 0.3:
        moving_key = kb if g.normal[2] > 0.0 else ka    # (the normal runs from a to b: b is the upper one when it is up)
    else:
        moving_key = kb
    fixed, moving = (b, a) if moving_key == ka else (a, b)
    if moving_key == "":
        fixed, moving = a, b
    return fixed, moving, moving_key, users


GRIP_WORDS = ("TRACK", "PAD", "CATERPILLAR", "CRAWLER", "TENSIONER", "RUPS", "SPANNER", "KETTING", "SCHAKEL",
              "KETTE", "GLIED", "RAUPE", "SPANNVORRICHTUNG", "CHAIN LINK")   # a part of a tensioner's track


def is_track_part(scene, ob) -> bool:
    """Is ``ob`` a link or pad of a track that is made (4 Motion > Tracks and belts)?"""
    T = _tracks()
    return ob is not None and ob.get(T.ROLE) in ("link", "rider") and _track(scene, ob.get(T.TAG, "")) is not None


def looks_like_track(ob) -> bool:
    """A part of a tensioner's track that is not made yet: it, or an assembly above it, is named like one."""
    p = ob
    while p is not None and p.get(build.PROP_KIND) in ("part", "assembly"):
        name = str(p.get(build.PROP_NAME, p.name) or "").upper()
        if any(w in name for w in GRIP_WORDS):
            return True
        p = p.parent
    return False


ADD_TRACKS_FIRST = ("Add its tracks first: 4 Motion > Tracks and belts > Add track (click its wheels, a link, a pad)")


def route_station(scene, ob, before, cable_r: float) -> tuple:
    """Draw cable route (the third way): a click on a track's link or pad is a grip station – (entry, exit, the
    tensioner's inlet rollers, its outlet rollers) of the cable's middle through the grip as it stands now (world),
    entry on the side of ``before`` (the stop before it); the rollers as [(part, point on it under the cable)], in
    the order the cable meets them (owner's answer 4: they join the route, so the cable comes in without a kink).
    Raises ValueError in plain words: the tracks are not made, or no second track faces this one."""
    T = _tracks()
    tr = _track(scene, ob.get(T.TAG, "")) if ob.get(T.ROLE) in ("link", "rider") else None
    name = flex._part_name(ob) or "Nothing"
    if tr is None:
        raise ValueError(f"'{name}' is part of a tensioner's track, which is not made yet. {ADD_TRACKS_FIRST}.")
    runs = T.gripping_runs(scene, tr)
    best = None
    for other in scene.fresing.tracks:
        if other == tr or not other.enabled:
            continue
        g = G.best_grip(runs, T.gripping_runs(scene, other))
        if g is not None and (best is None or g.gap < best[0].gap):
            best = (g, other)
    if best is None:
        raise ValueError(f"Track '{tr.name}' has no second track facing it across the cable. {ADD_TRACKS_FIRST} – "
                         "the other track of its tensioner.")
    g, other = best
    fixed, _moving, _key, _users = _sides(scene, tr, other, g)
    if fixed is not tr:
        g = G.best_grip(T.gripping_runs(scene, fixed), runs)
    mid = g.face_a + g.normal * float(cable_r)
    u = g.direction
    if float((mid - np.asarray(before, float)) @ u) < 0.0:
        u = -u                                          # (the way the cable runs: from the stop before it)
    half = 0.5 * float(g.length)
    rollers = _mouth_rollers(scene, [tr, other], mid, u, half, float(cable_r), lambda o: _np(o.matrix_world))
    return mid - u * half, mid + u * half, [(ob, hit) for ob, hit, t in rollers if t < 0.0], \
        [(ob, hit) for ob, hit, t in rollers if t > 0.0]


def _new_label(scene, a, b, names: dict) -> str:
    """A new grip's name: its tensioner's ("Tensioner"); two tensioners of one name are numbered along the cable
    ("Tensioner 1", "Tensioner 2"). ``names``: {base name: [the names taken]} for this cable."""
    base = _name_of(_home(scene, a, b))
    taken = names.setdefault(base, [])
    n = len(taken) + 1
    while f"{base} {n}" in taken:
        n += 1
    label = f"{base} {n}" if (taken or names.get("_many", {}).get(base, 0) > 1) else base
    taken.append(label)
    return label


def _row(scene, item, a, b, pts, s_line, k: int, old, memo: dict, names: dict, notes: list):
    """A GRIP row (a dict as ``paths._write_contact`` takes it: places in the CAD pose, world) for tracks ``a`` and
    ``b``, or None when their runs no longer face each other. ``old``: the row there was (its choices are kept)."""
    T = _tracks()
    ra, rb = _cad_runs(scene, a, memo), _cad_runs(scene, b, memo)
    g = G.best_grip(ra, rb)
    if g is None:
        return None
    ka, kb = T.key_of(a), T.key_of(b)
    keys = "\n".join(sorted((ka, kb)))
    fixed, moving, moving_key, users = _sides(scene, a, b, g, old)
    if fixed is not a:
        g = G.best_grip(rb, ra)
        if g is None:
            return None
    fwd = _forward(pts, k) if k >= 0 else (np.array(old["axis"], float) if old is not None else g.direction)
    axis = g.direction if float(fwd @ g.direction) >= 0.0 else -g.direction
    label = old["name"] if old is not None else _new_label(scene, a, b, names)
    # the squeeze joint(s)
    squeezes = []
    if moving_key == "" and len(users) == 2:
        squeezes = [f"{users[ka][0]}|{users[ka][1]:+.0f}", f"{users[kb][0]}|{users[kb][1]:+.0f}"]
    elif T.key_of(moving) in users:
        jn, sign = users[T.key_of(moving)]
        squeezes = [f"{jn}|{sign:+.0f}"]
    made = False
    if not squeezes:
        j = _made_squeeze(scene, keys)
        jn = j.name if j is not None else _make_squeeze(scene, keys, moving, fixed, g.normal, g.gap, label)
        if jn:
            squeezes, made = [f"{jn}|+1"], True
            memo.clear()                                    # (the carriage has a new parent)
        else:
            notes.append(f"'{label}': no joint closes its pads and none could be made (its tracks' wheels share "
                         "their assemblies) – add a slide joint to one track's carriage along the grip")
    pad = next((bpy.data.objects.get(r["name"]) for r in T._rows_of_data(fixed) if r.get("kind") == "rider"), None) \
        or next((bpy.data.objects.get(r["name"]) for r in T._rows_of_data(fixed)), None)
    return {"kind": "GRIP", "name": label, "part": pad, "carrier": fixed.carrier,
            "centre": g.face_a, "axis": axis, "radius": 0.0, "surface": 0.0, "side": 1,
            "s": float(np.interp(k, np.arange(len(s_line)), s_line)) if k >= 0 else
            (old["s"] if old is not None else 0.0), "wrap": 0.0,
            "gap": 0.0, "full": False, "turns": False, "user": True, "note": "",
            "normal": g.normal, "length": float(g.length), "tracks": f"{T.key_of(fixed)}\n{T.key_of(moving)}",
            "closes": moving_key, "squeeze": "\n".join(squeezes), "squeeze_made": made, "gap_cad": float(g.gap),
            "grips": bool(old["grips"]) if old is not None else True}


def _mouth_rollers(scene, trs, centre, u, half: float, r_cable: float, world, skip=()) -> list:
    """The round parts of the tensioner that holds tracks ``trs`` on the grip's line beyond its ends (its in- and
    outlet rollers): [(part, the point on its surface under the cable's middle (world), t along ``u``)]. ``centre``:
    the cable's middle mid-grip, ``u`` the way it runs, ``half`` the grip's half length; ``world(ob)``: a part's place
    (4 x 4); ``skip``: parts left out."""
    paths = _paths()
    T = _tracks()
    home = _home(scene, *trs)
    if home is None:
        return []
    wheels = {w.part for t in trs for w in t.wheels}
    parts_ = {ob.name for t in trs for ob in T.parts_of(scene, t)}
    out = []
    for ob in scene.objects:
        if ob.type != "MESH" or ob.get(build.PROP_KIND) != "part" or ob in skip or ob in wheels \
                or ob.name in parts_ or not flex._above(home, ob):
            continue
        found = paths._axis_of(ob, None)
        if found is None:
            continue
        w = world(ob)
        origin = w[:3, :3] @ found[0] + w[:3, 3]
        ax = paths._unit(w[:3, :3] @ found[1])
        if abs(float(ax @ u)) > 0.1:
            continue                                    # (its axis must lie across the cable)
        t = float((origin - centre) @ u)
        if not half < abs(t) <= half + INLET:
            continue
        p = centre + u * t                              # the cable's middle over it
        rel = p - origin
        at = float(rel @ ax)
        rho = float(np.linalg.norm(rel - ax * at))
        verts, tris = flex._mesh_arrays(ob.data)
        vw = verts @ w[:3, :3].T + w[:3, 3]
        here = float(P.surface_radius(vw, tris, origin, ax, at, 0.5 * r_cable))
        if here <= 0.0 or abs(rho - (here + r_cable)) > INLET_TOL:
            continue
        out.append((ob, origin + ax * at + paths._unit(rel - ax * at) * here, t))
    out.sort(key=lambda x: x[2])
    return out


def _roller_rows(scene, item, rows: list, memo: dict) -> list:
    """The rows (as ``paths._write_contact`` takes them, CAD pose) of the tensioners' own rollers that join the route
    (``_rollers``): a sheave the cable bends over, at its place along the cable, with the joint that turns it."""
    paths = _paths()
    r_cable = 0.5 * float(item.diameter)
    out = []
    for d in rows:
        if d.get("kind") != "GRIP":
            continue
        trs = [_track(scene, k) for k in d["tracks"].split("\n") if k]
        if len(trs) != 2 or any(t is None for t in trs):
            continue
        u = np.asarray(d["axis"], float)
        centre = np.asarray(d["centre"], float) + np.asarray(d["normal"], float) * r_cable
        have = {c.part for c in item.contacts if c.part is not None} | {e["part"] for e in out}
        gone = {r.get("uid") for r in paths.removed_of(item) if r.get("uid")}
        for ob, hit, t in _mouth_rollers(scene, trs, centre, u, 0.5 * float(d["length"]), r_cable,
                                         lambda o: flex._cad_world(o, memo), have):
            if ob.get(build.PROP_UID, "") in gone:
                continue
            found = paths._axis_of(ob, None)
            w = flex._cad_world(ob, memo)
            origin = w[:3, :3] @ found[0] + w[:3, 3]
            ax = paths._unit(w[:3, :3] @ found[1])
            at = float((hit - origin) @ ax)
            c0 = origin + ax * at
            here = float(np.linalg.norm(hit - c0))
            out.append({"kind": "SHEAVE", "name": paths._part_name(ob), "part": ob, "centre": c0, "axis": ax,
                        "radius": here + r_cable, "surface": here, "side": P._side(hit, c0, ax, u) or 1,
                        "s": float(d["s"]) + t, "wrap": 0.0, "gap": 0.0, "full": True, "turns": True,
                        "user": False, "note": ""})   # (a read contact: Remove keeps it off)
    if out:
        paths._make_joints(scene, item, out, memo)
        for e in out:
            e.setdefault("carrier", e["part"])
    return out


def find_on(scene, item) -> list[str]:
    """The grips of a cable as its tracks and route are now: new GRIP rows where two tracks face each other across
    it, the rows there were brought up to date (a row whose tracks are gone or no longer face each other goes, with a
    squeeze joint the app made), bends read at a grip's mouth dropped, the squeeze joints set to the cable's
    diameter, the tracks' speed the cable's joint, the tensioner's own rollers added. The cable is drawn again when
    anything changed. Returns notes."""
    paths = _paths()
    T = _tracks()
    if item is None or not item.enabled or not paths._usable(scene, item):
        return []
    iname = item.name
    memo: dict = {}
    try:
        pts, s_line, _res = paths._cad_path(scene, item, memo)     # (contacts keep their places in the CAD pose)
    except Exception:                                   # noqa: BLE001 - a cable that cannot be drawn has no grips yet
        pts, s_line = np.zeros((0, 3)), np.zeros(0)
    old_rows = {}
    for c in grips_of_item(item):
        old_rows["\n".join(sorted(track_keys(c)))] = paths._row_of(c, memo)
    was = {}                                            # (a model update: the choices of the grips there were)
    if paths.GRIPS_WAS in item:
        try:
            was = {"\n".join(sorted(k for k in d["tracks"].split("\n") if k)): d
                   for d in json.loads(item[paths.GRIPS_WAS])}
        except (TypeError, ValueError, KeyError):
            was = {}
        if len(scene.fresing.tracks) >= 2:
            del item[paths.GRIPS_WAS]
    if not old_rows and len(scene.fresing.tracks) < 2:
        return []
    notes: list[str] = []
    names: dict = {}
    for d in old_rows.values():
        base = d["name"].rsplit(" ", 1)[0] if d["name"].rsplit(" ", 1)[-1].isdigit() else d["name"]
        names.setdefault(base, []).append(d["name"])
    want: dict = {}
    off = _off(item)
    for a, b, _g, k in _pairs(scene, item, pts, memo):
        keys = "\n".join(sorted((T.key_of(a), T.key_of(b))))
        if keys not in off:
            want[keys] = (a, b, k)
    for keys, d in old_rows.items():
        if keys in want:
            continue
        trs = [_track(scene, k) for k in keys.split("\n")]
        if all(t is not None for t in trs):
            want[keys] = (trs[0], trs[1], -1)
    many: dict = {}
    for keys, (a, b, _k) in want.items():
        if keys not in old_rows and keys not in was:
            base = _name_of(_home(scene, a, b))
            many[base] = many.get(base, 0) + 1
    names["_many"] = many
    rows, gone = [], []
    route = paths.route_order(scene, item, {})          # (task 0762: the order follows the route, see _place)
    for keys, (a, b, k) in sorted(want.items(), key=lambda kv: kv[1][2]):
        if k < 0 and len(pts) >= 2:                     # (an old grip: where the cable passes it now)
            d = old_rows.get(keys)
            if d is not None:
                g = G.Grip("", "", np.asarray(d["centre"], float), np.asarray(d["centre"], float),
                           np.asarray(d["normal"], float), np.asarray(d["axis"], float), float(item.diameter),
                           max(float(d["length"]), 1e-3))
                k = G.passes(g, pts, float(item.diameter), reach=10.0, along=math.pi / 2)
        old = old_rows.get(keys)
        if old is None and keys in was:                 # (kept through a model update: its name and choices)
            w = was[keys]
            old = {"name": w["name"], "closes": w["closes"], "grips": w["grips"], "axis": _forward(pts, max(k, 0)),
                   "s": 0.0}
        row = _row(scene, item, a, b, pts, s_line, k, old, memo, names, notes)
        if row is None:
            gone.append(keys)
            continue
        _place(row, route, float(item.diameter))
        rows.append(row)
    for base, taken in names.items():                   # ("Tensioner" + "Tensioner 2": the first is "Tensioner 1")
        if base != "_many" and base in taken and len(taken) > 1 and f"{base} 1" not in taken:
            for row in rows:
                if row["name"] == base:
                    row["name"] = f"{base} 1"
    for keys, d in old_rows.items():
        if keys not in want:
            gone.append(keys)
    for keys in gone:
        d = old_rows.get(keys)
        if d is not None and d.get("squeeze_made"):
            _drop_made(scene, d.get("squeeze", ""))
    item = paths.find(scene, iname)
    extra = _roller_rows(scene, item, rows, memo)       # (owner's answer 4: the tensioner's own rollers join)
    for d in extra:
        notes.append(f"'{d['name']}' joins the route: the cable comes into its tensioner over it")
    changed = _write(scene, item, rows + extra, memo, None if route is None else route[0])
    item = paths.find(scene, iname)
    if extra:
        paths._couple(scene, item)
        item = paths.find(scene, iname)
    for c in grips_of_item(item):
        squeeze(scene, item, c)
        _speed(scene, item, c)
    item = paths.find(scene, iname)
    if changed:
        paths._STATE["rest"].clear()
        paths._set_cad_wraps(scene, item)
        paths.forget()
        notes += paths._rebuild(scene, paths.find(scene, iname))
    n = len(grips_of_item(paths.find(scene, iname)))
    if n and changed:
        notes.append(f"{plural(n, 'tensioner')} {'grips' if n == 1 else 'grip'} the cable: the cable runs straight "
                     "between the pads, the pads close on its diameter")
    return notes


def _place(row: dict, route, diameter: float) -> None:
    """Task 0762 (item 7): a grip row's place along the cable is where the cable's ROUTE (``paths.route_order``: the
    path in the CAD pose without the grips) passes its middle, on a piece that runs along it – its ``s`` and the way
    it runs (``axis``) are taken from there. Two tensioners in a row so stay in the order the route meets them, and a
    grip once out of order (its path looping back over the tensioner) is put back. No route: as read."""
    if route is None:
        return
    mid = np.asarray(row["centre"], float) + np.asarray(row["normal"], float) * (0.5 * diameter)
    s, head = route[1](mid, row["axis"])
    row["s"] = s
    axis = np.asarray(row["axis"], float)
    if abs(float(head @ axis)) >= _paths().ROUTE_ALONG and float(head @ axis) < 0.0:
        row["axis"] = -axis


def _drop_made(scene, squeeze: str) -> None:
    for entry in (squeeze or "").split("\n"):
        jn = entry.partition("|")[0]
        j = joints.find(scene, jn) if jn else None
        if j is not None and j.motion is not None and TAG in j.motion:
            joints.remove(scene, j)


def _write(scene, item, rows: list, memo: dict, places=None) -> bool:
    """The cable's contacts with these GRIP rows (in their places along the cable; the bends read at a grip's mouth
    dropped). ``places`` (task 0762): one number per contact there is now, where it lies along the route
    (``paths.route_order``) – the rows go in by those, not by the contacts' ``s`` (written at the last draw, in
    whatever pose). True when anything changed."""
    paths = _paths()
    before = [paths._row_of(c, memo) for c in item.contacts]
    if places is not None and len(places) == len(before):
        for d, at in zip(before, places):
            d["_at"] = float(at)
    keep = [d for d in before if d["kind"] != "GRIP"]
    mouths = []
    for d in rows:
        if d["kind"] != "GRIP":
            continue
        r = 0.5 * float(item.diameter)
        c = np.asarray(d["centre"], float) + np.asarray(d["normal"], float) * r
        u = np.asarray(d["axis"], float) * (0.5 * float(d["length"]))
        mouths += [c - u, c + u]
    out = []
    for d in keep:
        if d["kind"] == "BEND" and not d["user"]:
            p = np.asarray(d["centre"], float)          # (a bend's centre lies its radius off the cable)
            if any(float(np.linalg.norm(p - m)) <= float(d["radius"]) + MOUTH for m in mouths):
                continue                                # (a bend read where the cable comes into a grip)
        out.append(d)
    for d in sorted(rows, key=lambda r: r["s"]):
        k = next((i for i, e in enumerate(out) if e.get("_at", e["s"]) > d["s"]), len(out))
        out.insert(k, d)
    sig = [(d["kind"], d["name"], round(float(d["s"]), 4)) for d in out]
    old = [(d["kind"], d["name"], round(float(d["s"]), 4)) for d in before]
    old_grips = [_grip_sig(d) for d in before if d["kind"] == "GRIP"]
    new_grips = [_grip_sig(d) for d in out if d["kind"] == "GRIP"]
    if sig == old and old_grips == new_grips:
        return False
    with paths._quiet(item):
        item.contacts.clear()
        for d in out:
            paths._write_contact(item.contacts.add(), d, memo)
        item.contacts_index = min(item.contacts_index, max(len(out) - 1, 0))
    return True


def _grip_sig(d: dict) -> tuple:
    return (tuple(np.round(np.asarray(d["centre"], float), 6)), tuple(np.round(np.asarray(d["axis"], float), 6)),
            tuple(np.round(np.asarray(d["normal"], float), 6)), round(float(d["length"]), 6), d["tracks"],
            d["closes"], d["squeeze"], round(float(d["gap_cad"]), 6), d["carrier"].name if d["carrier"] else "")


def _speed(scene, item, c) -> None:
    """The grip's tracks run with the cable's joint, the way that moves their pads with the cable."""
    paths = _paths()
    T = _tracks()
    if not item.joint or joints.find(scene, item.joint) is None:
        return
    try:
        pts = np.asarray(paths.shape_now(scene, item), dtype=float)
    except Exception:                                   # noqa: BLE001
        return
    if len(pts) < 2:
        return
    mid = np.asarray(paths._row_of(c, {})["centre"], float)
    k = int(np.argmin(np.linalg.norm(pts - mid, axis=1)))
    cdir = _forward(pts, k) * (-1.0 if item.reverse else 1.0)
    for key in track_keys(c):
        tr = _track(scene, key)
        if tr is None:
            continue
        runs = T.gripping_runs(scene, tr)
        if not runs:
            continue
        run = min(runs, key=lambda r: float(np.linalg.norm(r.points - pts[k], axis=1).min()))
        flip = 1.0 if float(cdir @ run.direction) >= 0.0 else -1.0
        if tr.joint == item.joint and float(tr.flip) == flip and not tr.drive:
            continue
        old, made = tr.joint, bool(tr.made_joint) and tr.joint != item.joint
        with flex._quiet(tr):
            tr.joint = item.joint
            tr.flip = flip
            if made:
                tr.made_joint = False
        T.changed(scene, tr)
        if made and joints.find(scene, old) is not None:
            j = joints.find(scene, old)
            if j.motion is not None and j.motion.get(T.TAG) == key:
                paths._remove_joints(scene, [old])


# ---------------------------------------------------------------------------
# hooks: a track added or removed, a model update, the tension
# ---------------------------------------------------------------------------

def track_added(scene, track) -> list[str]:
    """Add track along a cable: every cable a new track's run grips (with another track's) gets its GRIP."""
    notes = []
    key = _tracks().key_of(track)
    for it in list(_paths().items(scene)):
        off = _off(it)
        if any(key in k.split("\n") for k in off):          # (a track added again: its grip may come back)
            _set_off(it, {k for k in off if key not in k.split("\n")})
        if it.enabled and len(scene.fresing.tracks) >= 2:
            notes += find_on(scene, _paths().find(scene, it.name))
    return notes


def track_removed(scene, key: str) -> list[str]:
    """A track goes: every grip it was half of goes too (and a squeeze joint the app made for it)."""
    paths = _paths()
    notes = []
    for it in list(paths.items(scene)):
        idx = [i for i, c in enumerate(it.contacts) if c.kind == "GRIP" and key in track_keys(c)]
        if not idx:
            continue
        iname = it.name
        for i in reversed(idx):
            item = paths.find(scene, iname)
            c = item.contacts[i]
            cname = c.name                       # task 0809: not read from ``c`` after the remove
            if c.squeeze_made:
                _drop_made(scene, c.squeeze)
            item = paths.find(scene, iname)
            with paths._quiet(item):
                item.contacts.remove(i)
            notes.append(f"Cable '{iname}': its grip in '{cname}' is gone with the track")
        item = paths.find(scene, iname)
        paths._STATE["rest"].clear()
        paths._set_cad_wraps(scene, item)
        paths.forget()
        paths._rebuild(scene, paths.find(scene, iname))
    return notes


OFF = "fr_grips_off"                    # on a cable: the grips the user took off the list (their tracks' keys)


def _off(item) -> set:
    return {k for k in str(item.get(OFF, "") or "").split("|") if k}


def _set_off(item, keys: set) -> None:
    if keys:
        item[OFF] = "|".join(sorted(keys))
    elif OFF in item:
        del item[OFF]


def grip_removed(scene, item, tracks: str, made_squeeze: str) -> None:
    """The user took a GRIP row off the list: it stays off (a new reading of the cable does not bring it back; adding
    one of its tracks again does), and a squeeze joint the app made for it goes."""
    if made_squeeze:
        _drop_made(scene, made_squeeze)
    keys = "\n".join(sorted(k for k in tracks.split("\n") if k))
    if item is not None and keys:
        _set_off(item, _off(item) | {keys})


def made_squeezes(scene, item) -> list:
    """The squeeze joints the app made for this cable's grips (a cable taken off the list takes them along)."""
    out = []
    for c in grips_of_item(item):
        if c.squeeze_made:
            out += [e.partition("|")[0] for e in c.squeeze.split("\n") if e]
    return [n for n in out if joints.find(scene, n) is not None]


def after_model_update(scene) -> list[str]:
    """After a model update (tracks and cables made again on the new parts): every cable's grips found again."""
    notes = []
    for it in list(_paths().items(scene)):
        if any(c.kind == "GRIP" for c in it.contacts) or len(scene.fresing.tracks) >= 2:
            notes += find_on(scene, _paths().find(scene, it.name))
    return notes


def toggled(scene, contact) -> None:
    """"Grips the cable" switched on or off: the pads close on the cable again (on), the cable is drawn with or
    without the grip."""
    paths = _paths()
    if paths._STATE["busy"]:
        return
    item, _i = paths._owner(scene, contact)
    if item is None:
        return
    squeeze(scene, item, contact)
    paths._STATE["rest"].clear()
    paths.forget()
    paths._set_cad_wraps(scene, item)
    paths._rebuild(scene, paths.find(scene, item.name))


def switch_side(scene, item, contact) -> None:
    """"Closes": the other track's pads close (its squeeze joint), the first one's stand still."""
    keys = track_keys(contact)
    if len(keys) != 2:
        return
    paths = _paths()
    iname = item.name
    i = next(k for k, c in enumerate(item.contacts) if c == contact)
    new = keys[0] if contact.closes == keys[1] else keys[1]
    if contact.squeeze_made:
        _drop_made(scene, contact.squeeze)
    with paths._quiet(contact):
        contact.closes = new
        contact.squeeze = ""
        contact.squeeze_made = False
    find_on(scene, paths.find(scene, iname))


def tensions(scene, item) -> list:
    """The tension at each grip that grips the cable, from the carousel's side: [(contact name, carousel side, sea
    side, held)] in kN, from the hanging cable's top tension (``paths_sea.numbers``) down to the Back tension; []
    for a cable that does not hang into the sea (no top tension known)."""
    gs = [c for c in grips_of_item(item) if c.grips]
    if not gs or item.b_kind != "SEA":
        return []
    from . import paths_sea
    try:
        top = paths_sea.numbers(scene, item).get("top")
    except Exception:                                   # noqa: BLE001 - no numbers yet
        top = None
    if top is None:
        return []
    try:                                                # task 0532d: the stations' pulls, with the height term –
        from . import lay_stations                      # the same numbers as the fold Along the cable
        row = lay_stations.now(scene, item)
    except Exception:                                   # noqa: BLE001
        row = None
    rows = [r for r in (row or {}).get("stations", ()) if r["kind"] == "GRIP"]
    if len(rows) == len(gs) and all(r.get("past") or r["pull"] is not None and r["pull_in"] is not None for r in rows):
        return [(c.name, 0.0, 0.0, 0.0) if r.get("past") else       # (task 0532g: the second end has run out of it)
                (c.name, r["pull_in"], r["pull"], r["held"] if r["held"] is not None else r["pull"] - r["pull_in"])
                for c, r in zip(gs, rows)]
    steps = G.tension_steps(float(top), float(item.back_tension), len(gs))
    return [(c.name, a, b, h) for c, (a, b, h) in zip(gs, steps)]


def kinked(item, res: dict, shown=None) -> list:
    """[(grip contact, words, moment)] for each mouth of a grip the cable comes into or goes out of with a kink wider
    than ``KINK_NOTE`` (its in- or outlet roller is not in the route): "the cable bends 17° into 'Tensioner 1' at its
    first pads – its inlet roller is not in the route". ``shown``: the moments to look at (F,) bool."""
    gk = np.asarray(res.get("grip_kink", np.zeros((0, 0, 2))), dtype=float)
    if gk.ndim == 2:
        gk = gk[None]
    if not gk.size:
        return []
    if shown is not None:
        shown = np.asarray(shown, dtype=bool)
        if not shown.any():
            return []
        gk = np.where(shown[:, None, None], gk, 0.0)
    gs = [c for c in grips_of_item(item) if c.grips]
    out = []
    for g, c in enumerate(gs[:gk.shape[1]]):
        for side, (where, roller) in enumerate((("into", "inlet"), ("out of", "outlet"))):
            k = int(np.argmax(gk[:, g, side]))
            a = float(gk[k, g, side])
            if a > KINK_NOTE:
                pads = "first" if side == 0 else "last"
                out.append((c, f"bends {math.degrees(a):.0f}° {where} '{c.name}' at its {pads} pads – its {roller} "
                               "roller is not in the route", k))
    return out


def kinks(scene, item, res: dict) -> list[str]:
    """The kink notes of ``kinked`` as plain sentences ("the cable bends 17° into …")."""
    return [f"the cable {w}" for _c, w, _k in kinked(item, res)]


def measure(scene, item) -> list:
    """[(contact name, pad gap (m), the cable's widest distance off the grip line between the pads (m), points)] for
    each grip that grips the cable, at the frame shown: the pads as the tracks stand now, the cable as drawn now
    (``paths.shape_now``). For the PC check, the tests and the panel's numbers."""
    from . import tracks
    pts = np.asarray(_paths().shape_now(scene, item), dtype=float)
    if len(pts) > 1:                                    # (each piece cut in 16: a piece may be longer than the pads)
        u = np.linspace(0.0, 1.0, 17)[:-1, None]
        pts = np.concatenate([a + (b - a) * u for a, b in zip(pts[:-1], pts[1:])] + [pts[-1:]])
    out = []
    for c in grips_of_item(item):
        if not c.grips:
            continue
        trs = [_track(scene, k) for k in track_keys(c)]
        if len(trs) != 2 or None in trs:
            continue
        g = G.best_grip(tracks.gripping_runs(scene, trs[0]), tracks.gripping_runs(scene, trs[1]))
        if g is None:
            continue
        mid = g.face_a + g.normal * 0.5 * g.gap
        t = (pts - mid) @ g.direction
        inside = np.abs(t) < 0.5 * g.length - 0.01
        off = pts[inside] - mid - np.outer(t[inside], g.direction)
        worst = float(np.linalg.norm(off, axis=1).max()) if inside.any() else float("inf")
        out.append((c.name, float(g.gap), worst, int(inside.sum())))
    return out
