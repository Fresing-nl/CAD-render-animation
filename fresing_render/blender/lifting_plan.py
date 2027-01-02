"""The printed lift plan (PDF) and the 2D drawings (DXF) of a lift (task 0412, Lifting lane L7): 8 Lifting plan > Plan and
drawings. The drawing and the measuring are ``core/lifting_drawing``'s, the pages ``core/lifting_sheet``'s, the files
``core/pdf`` / ``core/dxf``; this module reads the project.

* **The steps.** Checked along the path (and not out of date): the pick, then the end of every step of the path's
  animation (the proposed "Lift · …" steps, or the steps of your own animation), each at its frame; the crane's joint
  values are read from their keys (``lifting_path.reader``) – no frame is set. Not checked: one step, the pose shown.
* **What a step draws.** The crane's mesh parts shown, one outline per joint (the joint's parts – carrier, outriggers,
  superstructure, counterweight, boom sections, jib, hook block – sorted by the crane file's mass groups, else by the
  joint's role), each part's points read once in its joint's frame at zero and moved by the crane's own kinematics to
  every step (``lifting_zones.motion_of``); the load and its rigging; the obstacles the clearance looks at (the same
  set, ``lifting_zones.clearance_for``); the pads, the reach rings and the exclusion zone as ``lifting_zones`` works
  them out; the nearest obstacle and the two points of the gap.
* **Derived only.** Nothing here is saved in the project but the paper size (``FRLifting.sheet_paper``); the drawings
  are made on demand. The files go next to the project's outputs: "<project> – lift plan.pdf" and a folder
  "<project> – lift drawings" with one DXF per view per step (mm, R12).
"""

from __future__ import annotations

import datetime
import math
import os
import re

import bpy
import numpy as np
from mathutils import Vector

from ..core import lifting as core
from ..core import lifting_drawing as LD
from ..core import lifting_reach as LR
from ..core import lifting_sheet as LS
from ..core import lifting_zones as Z
from . import build, lifting, logic, swing

MOST_STEPS = 24                       # pages: the pick + at most this many steps
SUPPORT_DIRECTIONS = 2048             # a part's outline points: the furthest in this many directions (3-D)
PICTURE_WIDTH = 1400                  # px: the 3D picture is made at most this wide for the sheet

ROLE_KIND = {"slew": "superstructure", "luff": "boom", "telescope": "boom", "extension": "boom", "knuckle": "boom",
             "jib": "jib", "hoist": "hook", "swing": "hook", "outrigger": "outrigger", "jack": "outrigger",
             "track": "carrier", "travel": "carrier"}
GROUP_KIND = {"carrier": "carrier", "superstructure": "superstructure", "upper": "superstructure",
              "counterweight": "counterweight", "boom": "boom", "jib": "jib", "hook_block": "hook", "hook": "hook"}
_CW = re.compile(r"counter\s*weight|ballast|\bcw\b", re.I)
PIECE = re.compile(r"\s+\d+\s*/\s*\d+(\s+[a-z]+)?$")  # the pieces of one proposed movement (+ its joint's word)


def units(scene):
    """The units the plan sheets, drawings and DXF files are written in (a ``core.units.Choice``; task 0536k): the
    project's Units for outputs (task 0350d: the older ``fr_plan_length`` mark is no longer read)."""
    from ..core import units as U
    from . import units_choice as UC
    try:
        return UC.output_choice(scene)
    except Exception:  # noqa: BLE001
        return U.METRIC_CHOICE


def stored_rows(scene, out) -> list:
    """The checked path's rows in the sheet's units ``out``: written in the screen units of the moment the path was
    checked (``units`` in the result; before 0536k: the screen units now) and written again (``units_text.retext``)."""
    from ..core import units as U
    from ..core import units_text as UT
    from . import lifting_path as LP
    from . import units_choice as UC
    rows = LP.rows(scene)
    r = LP.result(scene) or {}
    src = UC.screen_choice()
    if isinstance(r.get("units"), dict):
        src = U.output_choice(r["units"], src)
    if U.same(src, out):
        return rows
    for row in rows:
        row.value, row.limit, row.words = (UT.retext(row.value, src, out, row.title),
                                           UT.retext(row.limit, src, out, row.title), UT.retext(row.words, src, out))
    return rows


def _sphere(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    th = math.pi * (1.0 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], axis=1)


_DIRS = _sphere(SUPPORT_DIRECTIONS)


SUPPORT_BLOCK = 1 << 22               # numbers worked out at once in ``support`` (32 MB): the memory stays small


def support(points) -> np.ndarray:
    """The points of a set that are furthest in one of ``SUPPORT_DIRECTIONS`` directions: what its outline needs.
    Task 0661: the directions are the rows (each direction's numbers lie side by side, so its furthest point is read
    in one pass) and a block of directions at a time – the same points, ~25 x faster than the points as rows (an
    engine's 1,600 parts beside a crane: 10.4 s -> 0.43 s on the web machine)."""
    p = np.asarray(points, float).reshape(-1, 3)
    if len(p) <= SUPPORT_DIRECTIONS // 2:
        return p
    q = (p - p.mean(axis=0)).T
    step = max(1, SUPPORT_BLOCK // len(p))
    idx = np.empty(SUPPORT_DIRECTIONS, np.int64)
    for a in range(0, SUPPORT_DIRECTIONS, step):
        idx[a:a + step] = np.argmax(_DIRS[a:a + step] @ q, axis=1)
    return p[np.unique(idx)]


def _verts(ob) -> np.ndarray:
    n = len(ob.data.vertices)
    v = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", v)
    M = np.array(logic.world(ob))            # task 0381a: also a part disabled in viewports
    v = v.reshape(-1, 3).astype(np.float64)
    return v @ M[:3, :3].T + M[:3, 3]


_SUPPORT: dict = {}                      # task 0661: mesh -> (its vertex count, its support points in its own space)


def _support_of(ob, M: np.ndarray | None = None) -> np.ndarray:
    """``support`` of a part's points, world: worked out once per mesh in the mesh's own space (a bolt used 400 times
    once) and put in place (``M``; None: where it is) – the corners of its outline stay corners when it is moved, turned or scaled."""
    me = ob.data
    key = build.mesh_id(me)
    n = len(me.vertices)
    got = _SUPPORT.get(key)
    if got is None or got[0] != n:
        if len(_SUPPORT) > 20000:
            _SUPPORT.clear()
        v = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", v)
        got = (n, support(v.reshape(-1, 3).astype(np.float64)))
        _SUPPORT[key] = got
    M = np.array(logic.world(ob)) if M is None else M        # task 0381a: also a part disabled in viewports
    return got[1] @ M[:3, :3].T + M[:3, 3]


def _ancestry(ob):
    o = ob
    while o is not None:
        yield o
        o = o.parent


def _kind_of(ob, joint: str | None, rig, groups: dict) -> str:
    role = LR.role_of(rig.by[joint]) if joint and joint in rig.by else None
    if role in ("outrigger", "jack"):
        return "outrigger"
    for o in _ancestry(ob):
        g = groups.get(str(o.get(build.PROP_NAME, o.name)))
        if g is not None and g in GROUP_KIND:
            return GROUP_KIND[g]
    kind = ROLE_KIND.get(role, "carrier") if joint else "carrier"
    if kind == "superstructure" and any(_CW.search(str(o.get(build.PROP_NAME, o.name))) for o in _ancestry(ob)):
        return "counterweight"
    return kind


class Parts:
    """The crane's (and the load's) mesh parts, read once: points in their joint's frame at zero, so that any joint
    values put them in place (``groups``)."""

    def __init__(self, scene, crane, load):
        from . import lifting_zones as LZ
        self.crane_name = crane.name                # no Blender references kept: undo replaces the data
        self.rig = lifting.rig_of(crane)
        self.motion = LZ.motion_of(crane, self.rig)
        vals = lifting.values(scene, crane)
        pre = lifting.prefix(crane)
        data = lifting.item_at(lifting.path_of(crane)).data
        groups = {}
        for key, g in ((data.get("rig") or {}).get("groups") or {}).items():
            for nm in g.get("parts") or ():
                groups[str(nm)] = key
        upright = swing.Still(scene)            # task 0803b; also a part disabled in viewports (0381a)
        self.items = []                         # (name, kind, joint, points at zero)
        for ob in lifting.crane_objects(scene, crane):
            if ob.type != "MESH" or not LZ._visible(ob) or ob.get(build.PROP_KIND) not in ("part", None):
                continue
            if "ROPE" in str(ob.get(build.PROP_NAME, ob.name)).upper():
                continue
            j = LZ.carrier_joint(scene, ob)
            jn = j.name[len(pre):] if (j is not None and j.name.startswith(pre)) else None
            if jn is not None and jn not in self.rig.by:
                jn = None
            if not len(ob.data.vertices):
                continue
            pw = _support_of(ob, upright(ob))
            G = self.motion(jn, vals) if jn else np.eye(4)
            z = (pw - G[:3, 3]) @ G[:3, :3]
            self.items.append((str(ob.get(build.PROP_NAME, ob.name)), _kind_of(ob, jn, self.rig, groups), jn, z))
        if load is not None:
            hung = load.rig_state == "HUNG" and load.hung_on == crane.name
            hoist = self.rig.role.get("hoist") if hung else None
            G = self.motion(hoist, vals) if hoist else np.eye(4)
            parts = [(ob, "load") for ob in lifting.load_parts(load) if LZ._visible(ob)]
            parts += [(ob, "rigging") for ob in scene.objects if ob.type == "MESH"
                      and ob.get(LZ.RIGGING_TAG) == load.name and LZ._visible(ob)]
            for ob, kind in parts:
                if not len(ob.data.vertices):
                    continue
                pw = _support_of(ob, upright(ob))
                z = (pw - G[:3, 3]) @ G[:3, :3]
                self.items.append((load.name if kind == "load" else "Rigging", kind, hoist, z))
        self.items = _merged(self.items)

    def groups(self, vals) -> list:
        """[LD.Group] at the joint values ``vals``: one per (kind, joint)."""
        by: dict = {}
        mats: dict = {}
        for name, kind, jn, z in self.items:
            if jn not in mats:
                mats[jn] = self.motion(jn, vals) if jn else np.eye(4)
            M = mats[jn]
            key = (kind, jn if kind not in ("load", "rigging") else kind)
            by.setdefault(key, [name, []])[1].append(z @ M[:3, :3].T + M[:3, 3])
        out = []
        for (kind, jn), (name, pts) in by.items():
            label = {"load": name, "rigging": "Rigging"}.get(kind) or (jn or kind)
            out.append(LD.Group(label, kind, np.vstack(pts)))
        return out


MERGE_KINDS = ("load", "rigging")


def _merged(items) -> list:
    """Task 0661: the load's parts (and the rigging's) as ONE item – the support of their points together, which is
    all their outline needs (an engine of 1,752 parts as the load: one outline of ~1,000 points instead of 270,000
    points read again at every pose). The crane's parts keep one item each (a boom's outline stays exact)."""
    by: dict = {}
    for i, (name, kind, jn, z) in enumerate(items):
        key = (kind, jn) if kind in MERGE_KINDS else i
        if key in by:
            by[key][3].append(z)
        else:
            by[key] = [name, kind, jn, [z]]
    return [(name, kind, jn, zs[0] if len(zs) == 1 else support(np.vstack(_reaching(zs))))
            for name, kind, jn, zs in by.values()]


def _reaching(zs) -> list:
    """The point sets of ``zs`` that can hold a furthest point of their union in one of the ``SUPPORT_DIRECTIONS``
    directions: a set whose box does not reach as far as another set's own points in ANY direction (a piston inside
    the engine block) cannot, and is left out – the same support, without reading it."""
    zs = [np.asarray(z, float).reshape(-1, 3) for z in zs if len(z)]
    if len(zs) <= 2:
        return zs
    P = np.concatenate(zs)                                                       # every set at once (11,000 sets: one pass)
    starts = np.r_[0, np.cumsum([len(z) for z in zs])[:-1]]
    lo = np.minimum.reduceat(P, starts, axis=0)
    hi = np.maximum.reduceat(P, starts, axis=0)
    # the sets' own points furthest along +-x, +-y, +-z: where the points really reach at least
    seg = np.repeat(np.arange(len(zs)), np.diff(np.r_[starts, len(P)]))
    own = P[np.any((P == lo[seg]) | (P == hi[seg]), axis=1)]
    reach = (own @ _DIRS.T).max(axis=0)                                          # (directions,) reached for sure
    # how far each set's box reaches along each direction: its middle's + its half size's along |d| (= its furthest
    # corner, exactly)
    mid, half, absd = (lo + hi) / 2.0, (hi - lo) / 2.0, np.abs(_DIRS).T
    keep = np.empty(len(zs), bool)
    for i in range(0, len(zs), 1024):                                            # (sets, directions) a block at a time
        up = mid[i:i + 1024] @ _DIRS.T + half[i:i + 1024] @ absd
        keep[i:i + 1024] = np.any(up >= reach[None, :] - 1e-9, axis=1)
    return [z for z, k in zip(zs, keep) if k]


_OBST: dict = {}                         # task 0661: an obstacle's (name, points) -> its support points


def _flat(v) -> np.ndarray:
    """The corners of a still part's outline seen from above (x, y and its lowest z): Blender's own 2-D convex hull
    (C), exact – what the 3D view's outlines draw of an obstacle (0.07 s for 1,600 parts against 10 s for the 3-D
    support)."""
    xy = v[:, :2]
    try:
        from mathutils.geometry import convex_hull_2d
        idx = np.asarray(convex_hull_2d(xy.tolist()), np.int64)
    except Exception:  # noqa: BLE001 - no Blender (a test of the module): the outline's own corners
        o = np.asarray(LD.outline(xy), float).reshape(-1, 2)
        return np.c_[o, np.full(len(o), float(v[:, 2].min()))]
    return np.c_[xy[idx], np.full(len(idx), float(v[:, 2].min()))]


def _obstacles(clr, flat: bool = False) -> list:
    """The obstacles as outline groups. Obstacles stand still: each one's points are worked out once and kept while
    its points are the same (a crane moved, a joint dragged, a load picked: the 1,600 parts beside it are not read
    again). ``flat``: only what the outline from above needs (``_flat``) – the 3D view; the drawings' side views need
    the 3-D support."""
    ob = getattr(clr, "obstacles", None)
    pieces = getattr(clr, "pieces", None)
    out = []
    for i, (name, v, _t) in enumerate(getattr(ob, "parts", []) or []):
        if pieces is not None and not _outlined(pieces[i]):
            continue
        v = np.ascontiguousarray(v, dtype=float).reshape(-1, 3)
        key = (name, v.shape, hash(v.tobytes()), flat)
        got = _OBST.get(key)
        if got is None:
            if len(_OBST) > 20000:
                _OBST.clear()
            got = _OBST[key] = _flat(v) if flat else support(v)
        out.append(LD.Group(name, "obstacle", got))
    return out


def _outlined(p) -> bool:
    """A piece round the lift that the plan view draws as an outline (task 0852l): not the ground (its edge is drawn, not
    a block over everything), the ship's hull once."""
    return p.family != "ground" and not (p.own and p.family == "ship" and p.level is None)


def _surround(clr) -> list:
    """[LD.Cut]: the ground, the ship, what carries the load and the app's surroundings – the plan view shows the
    quay's edge of them, the side view where the boom's plane cuts them."""
    return [LD.Cut(p.name, p.tris, "ground" if p.family == "ground" else "carrier" if p.level is not None else "")
            for p in getattr(clr, "pieces", None) or []
            if p.own or p.level is not None or p.source.startswith("FR ")]


def _obstacle_names(scene, crane, load) -> list:
    """The names of the obstacles the clearance looks at (for the words on what the distance stands on)."""
    from . import lifting_zones as LZ
    try:
        return list(LZ.clearance_for(scene, crane, load).obstacles.names)
    except Exception:  # noqa: BLE001 - no clearance: no obstacles named
        return []


def _nearest(clr, vals) -> dict | None:
    """The nearest obstacle at ``vals``: its distance and the two points of the gap."""
    try:
        n = clr.nearest(vals)
    except Exception:  # noqa: BLE001 - the row says why it is grey
        return None
    if n.distance >= Z.FAR / 2 or not n.points:
        return None
    a = np.asarray(n.points[0], float)
    b = None
    ob = clr.obstacles
    tree = getattr(ob, "tree", None)
    if tree is not None:
        co, _nrm, _i, _d = tree.find_nearest(Vector(a - ob.origin))
        if co is not None:
            b = np.array(co) + ob.origin
    return {"distance": float(n.distance), "a": tuple(map(float, a)), "b": None if b is None else tuple(map(float, b)),
            "body": n.body, "obstacle": n.obstacle}


def _required(clr, vals, L) -> float:
    """The distance needed from the obstacle that matters most at ``vals`` (its kind's, task 0533)."""
    try:
        n = clr.nearest(vals) if clr is not None else None
    except Exception:  # noqa: BLE001
        n = None
    k = getattr(n, "kind_of", "") if n is not None else ""
    if k and hasattr(clr, "required_of"):
        return float(clr.required_of[k])
    return float(max(L.clearance_m, getattr(L, "clear_machine_m", 0.0), getattr(L, "clear_structure_m", 0.0)))


# ---------------------------------------------------------------------------------------------------------------------
# the moments drawn

def moments(scene, crane, load=None) -> tuple:
    """([(title, frame | None)], values at a frame, words): the pick and the end of every step of the checked path,
    or the pose shown."""
    from . import animation
    from . import lifting_path as LP
    r = LP.result(scene)
    a = LP.path_anim(scene)
    reason = LP.stale_reason(scene, crane, load)
    if r is None or reason or a is None or scene.fresing.anim_baked != a.name:
        vals = lifting.values(scene, crane)
        why = ("the path is not checked" if r is None else
               "checks out of date – " + reason if reason else "the path's animation is not the one built")
        return [("The pose shown", None)], (lambda _f, v=vals: v), f"The pose shown ({why})."
    at, _keys, (f0, f1) = LP.reader(scene, crane)
    from . import lifting_landing
    free = lifting_landing.clipped(scene, crane)    # task 0962: the frame at which the hook stands where it is drawn
    ends: dict = {}
    for b in a.blocks:
        if not b.enabled:
            continue
        label = animation.block_label(b, scene)
        if label.startswith(LP.PREFIX):
            label = label[len(LP.PREFIX):]
        label = PIECE.sub("", label)                   # "Luff / telescope 3/6": one step, drawn where it ends
        if LP.is_proposed(a) and label in (LP.P.TAKE, LP.P.PUT):
            continue                                   # task 0852m: drawn already, as Pick and as the end of Lower
        e = animation.block_end(b)
        key = label if LP.is_proposed(a) else (label, round(e, 3))
        if key not in ends or e > ends[key][1]:
            ends[key] = (label, e)
    out = [("Pick", free(float(f0)))]
    for label, e in sorted(ends.values(), key=lambda x: x[1])[:MOST_STEPS]:
        f = free(min(float(animation.frame_of(a, e)), float(f1)))
        out.append((label[:1].upper() + label[1:], f))
    n = len(out) - 1
    words = (f"Along '{a.name}', frames {f0:.0f}–{f1:.0f}: the pick{', as the load comes off the ground' if out[0][1] > f0 else ''} (page 1) and the end of each of its {n} "
             f"step{'s' if n != 1 else ''} (steps 1 to {n}; a long luff or telescope done in pieces counts as one step).")
    return out, at, words


def steps(scene, crane=None, load=None) -> tuple:
    """``_steps``, at sea as on a still sea (task 0833d): the crane stands level on the sheet, whatever frame is shown."""
    from . import lifting_sea
    with lifting_sea.level(scene):
        return _steps(scene, crane, load)


def _steps(scene, crane=None, load=None) -> tuple:
    """([LD.Step], words on where they come from) of the active crane and load."""
    from . import lifting_path as LP
    from . import lifting_zones as LZ
    crane = crane if crane is not None else lifting.active_crane(scene)
    load = load if load is not None else lifting.active_load(scene)
    if crane is None or crane.root is None:
        raise ValueError("No crane yet: place one under Equipment.")
    rig = lifting.rig_of(crane)
    parts = Parts(scene, crane, load)
    mom, at, words = moments(scene, crane, load)
    try:
        clr = LZ.clearance_for(scene, crane, load)
    except Exception:  # noqa: BLE001 - no clearance: no obstacles drawn
        clr = None
    obstacles = _obstacles(clr) if clr is not None else []
    surround = _surround(clr) if clr is not None else []
    path = None
    r = LP.result(scene)
    if r is not None and mom[0][1] is not None:
        path = [np.array(p) for p in (r.get("view") or {}).get("path_world", [])] or None
    ck = LP.checks(scene, crane, load, clearance=False)
    L = lifting.plan(scene)
    out = []
    for i, (title, frame) in enumerate(mom):
        vals = at(frame)
        d = LZ.view_data(scene, crane, load, values=vals, path=path, frame=frame)
        ro, _ = LP.at_frame(scene, crane, load, ck, frame).use(vals)
        hook = lifting.to_world(crane, rig.hook(vals))
        sheave = lifting.to_world(crane, rig.point(rig.role["hoist"], vals)) if rig.role.get("hoist") else None
        st = LD.Step(title=title, frame=frame, slew=tuple(d["slew"]), ground=float(d["z"]) - LZ.LIFT_GAP,
                     hook=tuple(map(float, hook)), sheave=None if sheave is None else tuple(map(float, sheave)),
                     groups=parts.groups(vals), obstacles=obstacles, surround=surround,
                     nearest=_nearest(clr, vals) if clr is not None else None, required=_required(clr, vals, L),
                     searched=float(clr.need) if clr is not None else None,
                     kind="pose" if frame is None else ("pick" if i == 0 else "step"),
                     pads=d["patches"], zone=d["zone"], rings=d["rings"], sectors=d.get("sectors"),
                     path=[tuple(map(float, p)) for p in (path or [])],
                     readout={"radius": ro.radius, "height": ro.height, "use": ro.use, "status": ro.status,
                              "capacity": ro.capacity, "gross": ro.gross, "boom": ro.boom,
                              "boom_angle": ro.boom_angle, "row": ro.row,
                              "chart": ro.chart.name if ro.chart is not None else None})
        out.append(st)
    return out, words


# ---------------------------------------------------------------------------------------------------------------------
# the files

def _base(scene) -> str:
    return os.path.splitext(os.path.basename(bpy.data.filepath or ""))[0] or "lift"


def pdf_path(scene) -> str:
    from . import render
    return os.path.join(render.default_output_dir(scene), f"{_base(scene)} – lift plan.pdf")


def dxf_dir(scene) -> str:
    from . import render
    return os.path.join(render.default_output_dir(scene), f"{_base(scene)} – lift drawings")


def picture(scene, width: int = PICTURE_WIDTH):
    """(rgb bytes, w, h) of the project's last rendered picture (Make > Render image), or (None, why)."""
    s = scene.fresing
    path = getattr(s, "last_render", "") or ""
    if not path or not os.path.exists(path):
        return None, "No 3D picture: Render image (Make) puts the last picture of the project on the plan's first page."
    img = None
    try:
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        if w <= 0 or h <= 0:
            return None, "The last rendered picture could not be read."
        px = np.empty(w * h * img.channels, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, img.channels)
        rgb = px[:, :, :3]
        if img.channels == 4:                          # over white where the picture is see-through
            a = px[:, :, 3:4]
            rgb = rgb * a + (1.0 - a)
        if img.is_float:                               # 16-bit / float pictures load as linear values
            rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(np.clip(rgb, 0, None), 1 / 2.4) - 0.055)
        step = max(1, int(math.ceil(w / float(width))))
        rgb = rgb[::-1][::step, ::step]                # rows top first
        out = (np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
        return (out.tobytes(), out.shape[1], out.shape[0]), os.path.basename(path)
    except Exception as exc:  # noqa: BLE001
        return None, f"The last rendered picture could not be read ({exc})."
    finally:
        if img is not None:
            bpy.data.images.remove(img)


def gear_of(load):
    """Task 0547: the load's set from the Lifting gear window as the sheet's ``Gear`` (name + list), or None."""
    if load is None:
        return None
    if hasattr(load, "get") and load.get("fr_foundation"):
        from . import lifting_foundation as foundation
        return foundation.gear_list(foundation.job(load))
    from . import gear_window as GW
    if not GW.has_set(load):
        return None
    from ..core import lifting_gear_list as GL
    try:
        g = GW.graph(load)
        if not g.nodes:
            return None
        from . import gear_rating as RT      # task 0833a: the window's own input – mass × contingency, the hang's angles,
        inp = RT.of(load, g)                 # hitches, side pulls and spreader mass
        if inp.assumed == RT.SEVERAL:
            gr = GL.gear(g, load_kg=None, lookup=inp.lookup)
            gr.problem, gr.summary, gr.over = RT.SEVERAL, "", False
            return gr
        return GL.gear(inp.graph, load_kg=inp.kg, lookup=inp.lookup, hitch=inp.hitch, rating=inp.rate,
                       words=lambda r: RT.verdict(inp, r))
    except Exception:  # noqa: BLE001 – the sheet still prints, with the old words
        return None


def rigging_words(load, gear=None) -> str:
    """The load's rigging in a few words: a set from the Lifting gear window by its name (task 0547); else named as in
    the panel (Sling / Shackles / Spreader with their labels, no codes) and the legs taut."""
    if load is None:
        return "none"
    from ..core import lifting_gear_list as GL
    gear = gear if gear is not None else gear_of(load)
    if gear is not None and gear.items:
        return GL.words(gear)
    import json
    from . import lifting_rig as RG
    from . import ui_lifting
    parts = []
    for attr, title in (("sling", "Sling"), ("shackle", "Shackles"), ("spreader", "Spreader")):
        path = str(getattr(load, attr, "") or "")
        if not path:
            continue
        g = RG.gear(path)
        label = ui_lifting.gear_label(g) if g is not None else ""
        parts.append((label if label.lower().startswith(title.lower()[:5]) else f"{title}: {label}") if g is not None else
                    f"{title} " + GL.clean(path))
    try:
        got = json.loads(load.rig_result) if load.rig_result else {}
    except ValueError:
        got = {}
    legs = [] if RG.stale(load.id_data, load) else got.get("legs") or []
    words = "; ".join(parts)
    from ..core import units as U
    from ..core import units_text as UT
    words = UT.retext(words, U.METRIC_CHOICE, U.current())   # task 0536k: the gear's labels are written in t
    if legs:
        taut = sum(1 for lg in legs if lg.get("taut", True))
        words += ("; " if words else "") + f"{len(legs)} legs ({taut} taut)"
    if not words:
        words = "hung on the hook" if load.rig_state == "HUNG" else "not rigged"
    return words


def chart_line(rows, steps, ro, units: str, read=None) -> str:
    """The chart the worst crane-use moment used: its name, the boom there and the chart row (not the pose shown's: a
    luffing crane has another chart per boom length – 0483 B7 row 6). ``read``: frame -> the readout there (task 0691,
    0664 row 21: the chart is read AT the Crane use row's frame, so the sheet names one worst moment; without it the
    nearest step's readout, named by that step's frame)."""
    c1 = next((r for r in rows if r.id == "C1" and r.t is not None), None)
    timed = [st for st in steps if st.frame is not None]
    rd, frame = None, None
    if c1 is not None and read is not None:
        try:
            rd, frame = read(float(c1.t)) or {}, float(c1.t)
        except Exception:  # noqa: BLE001 – the nearest step's readout instead
            rd, frame = None, None
    if rd is None:
        st = min(timed, key=lambda x: abs(x.frame - c1.t)) if (c1 is not None and timed) else (steps[0] if steps else None)
        rd = (st.readout if st is not None else None) or {}
        frame = st.frame if st is not None else None
        if st is None:
            rd = {"chart": ro.chart.name if ro.chart is not None else None}
    name = rd.get("chart")
    if not name:
        return "none applies"
    boom, row = rd.get("boom"), rd.get("row")
    bits = [f"boom {LD.length_text(boom, units)}"] if boom else []
    if row:
        bits.append(f"chart row {LD.length_text(row, units)} radius")
    at = f"frame {frame:.0f}" if frame is not None else "the pose shown"
    worst = c1 is not None and (timed or read is not None) and frame is not None
    return f"{name} – at {'the worst moment, ' if worst else ''}{at}" + (": " + ", ".join(bits) if bits else "")


def chart_reader(scene, crane, load, ck):
    """frame -> the crane's readout there (chart name, boom, chart row) from the built animation's keys (task 0691)."""
    from . import lifting_path as LP
    at, _keys, _span = LP.reader(scene, crane)

    def read(frame: float) -> dict:
        ro, _ = LP.at_frame(scene, crane, load, ck, frame).use(at(frame))
        return {"chart": ro.chart.name if ro.chart is not None else None, "boom": ro.boom, "row": ro.row}
    return read


def leg_info(scene, crane, load) -> tuple:
    """(hung, legs, note) for the sheet (task 0691, 0664 choice 4): the hang's legs – name, force N, angle from
    vertical, length, the force its check is planned for, taut – when the load hangs on this crane's hook."""
    if load is None:
        return None, [], ""
    hung = load.rig_state == "HUNG" and load.hung_on == crane.name
    if not hung:
        return False, [], ""
    from . import lifting_rig as RG
    r = RG.result(load) or {}
    legs = [{k: lg.get(k) for k in ("name", "force", "angle", "length", "planned", "taut")}
            for lg in r.get("legs") or []]
    reason = RG.changed_reason(scene, load)
    if reason:
        return True, [], reason + " – Hang on the hook again."
    return True, legs, ""


def load_words(scene, crane, load, rows, u, contingency=False):
    """The selected load is named even on an empty trip. Give the hanging cable at C1's own moment."""
    from . import cable_lift
    parts = []
    if load is not None:
        m = lifting.load_mass(scene, load)[0]
        words = f"{load.name}, {LD.mass_text(core.tonnes(m), u)}"
        if contingency and float(load.contingency) != 1.0:
            words += f" x {float(load.contingency):g} contingency"
        parts.append(words)
    if cable_lift.load_key(scene, crane):
        t = next((r.t for r in rows if r.id == "C1"), None)
        s = lifting.load_at(scene, crane, load, t).suspended
        when = f" at frame {t:g}" if t is not None else ""
        if s.missing:
            parts.append(s.missing + when)
        else:
            parts.append(f"hanging cable and gear{when}, {LD.mass_text(core.tonnes(s.cable + s.gear), u)} (estimate)")
    return " + ".join(parts) or "none"


def info(scene, crane, load, words: str, steps: list | None = None) -> LS.Info:
    """The sheet's words about the lift."""
    from .. import __version__ as version
    from . import lifting_path as LP
    from . import lifting_zones as LZ
    from . import lifting_ship_rows as SHIP
    L = lifting.plan(scene)
    vals = lifting.values(scene, crane)
    ck = LP.checks(scene, crane, load, clearance=False)
    ro, _ = ck.use(vals)
    r = LP.result(scene)
    fresh = r is not None and not LP.stale(scene, crane, load)
    u = units(scene)
    rows = sheet_rows(scene, crane, load, u, fresh)
    load_line = load_words(scene, crane, load, rows, u)
    gear = gear_of(load)
    rig_words = rigging_words(load, gear)
    try:
        read = chart_reader(scene, crane, load, ck) if fresh else None
    except Exception:  # noqa: BLE001 – the nearest step's readout instead
        read = None
    chart_words = chart_line(rows, steps or [], ro, u, read=read)
    hung, legs, legs_note = leg_info(scene, crane, load)
    lines = [("Crane", f"{crane.name} – {lifting.boom_words(crane)}"), ("Chart", chart_words),
             ("Load", load_words(scene, crane, load, rows, u, contingency=True)),
             ("Rigging", rig_words),
             ("Steps drawn", words),
             ("Checked", (f"along '{r.get('anim')}', frames {r['frames'][0]:g}–{r['frames'][1]:g} "
                          f"({r['evaluations']} moments)") if fresh else "the pose shown"),
             *([("At sea", SHIP.said(scene, crane).removeprefix("At sea: "))] if LZ.SEA.on(scene) else []),
             *([("The ship", off)] if (off := SHIP.line(scene, crane)) and not LZ.SEA.on(scene) else []),
             ("Clearance needed", LZ.needed_line(scene, u)),
             ("Not checked for clearance", LZ.unseen_line(scene, crane, load)),
             ("Exclusion zone margin", LD.length_text(float(L.zone_margin), u)),
             ("Allowable ground pressure", LD.pressure_text(L.allowable_kpa, u) if L.allowable_kpa > 0 else "not entered"),
             ("Mat", (f"{LD.length_text(L.mat_size[0], u)} x {LD.length_text(L.mat_size[1], u)}"
                      if min(L.mat_size) > 0 else "none (the pad)"))]
    notes = [core.NOT_CHECKED_BY_APP[0].upper() + core.NOT_CHECKED_BY_APP[1:] + ": this plan is a planning aid.",
             f"Clearance needed: {LZ.needed_words(scene, crane, load)}. A clearance is measured from points 5 cm apart on the "
             "moving parts to the obstacles' faces: the true gap, or up to about 3 cm more. " + LZ.RULE,
             "Exclusion zone: the crane's tail swing (OSHA 29 CFR 1926.1424(a): mark the swing radius of the rotating "
             "superstructure), its outriggers or tracks and the load's path, widened by the margin.",
             "The views: outlines of the parts as seen from above and from the side, one per joint; measured from the "
             "model (the crane's own kinematics at each step). " + LD.legend(u) + "."]
    if legs_note:
        notes.insert(1, "Rigging forces not shown – " + legs_note)
    if LZ.SEA.on(scene):
        notes.insert(1, ("At sea: the Clearance row counts the ship's motion along the path. " if fresh else
                         "At sea: the Clearance row is for the ship as she lies at the pose shown. ")
                     + "The drawings and the distances in them are for a still sea.")
    if swing.swings(scene, crane):                      # task 0803b
        notes.insert(1, LS.SWINGS)
    sample = bool(ro.sample)
    if load is not None and load.get("fr_foundation"):
        from . import lifting_foundation as foundation
        from ..core.lifting_path import Row
        sample = True
        notes[1:1] = foundation.report(scene, load).splitlines()
        notes.insert(1, "The crane rows use the full suspended load. C9 below is at the pose shown.")
        rows = [*rows, *(Row("foundation_"+str(i), name, value="not checked", words=name+" not checked")
                         for i, name in enumerate(("Hinge structure", "Gripper", "Water on pile", "Ovalisation")))]
    if sample:
        notes.insert(0, core.SAMPLE_MARK)
    proj = _base(scene) if bpy.data.filepath else "not saved yet"
    lift = (f"Lift {load.name}" if load is not None else f"Crane {crane.name}")
    if fresh and r.get("anim") and r.get("anim") != lift:
        lift += f" ('{r.get('anim')}')"
    return LS.Info(title=f"Lift plan – {load.name if load else crane.name}", project=proj, lift=lift,
                   crane=crane.name, load=load_line,
                   rigging=rig_words, date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), version=version,
                   lines=lines, rows=rows, notes=notes, sample=sample, units=u, signoff=signoff(scene), gear=gear,
                   hung=hung, legs=legs, legs_note=legs_note, at_sea=SHIP.said(scene, crane), ship=SHIP.sheet(scene, crane, load, rows,
                                                                                 _ship_how(scene, r, u, fresh)))


def _ship_how(scene, r, out, fresh: bool) -> dict:
    """How the ship's rows came about (task 0858e), in the sheet's units ``out``."""
    from ..core import units as U
    from ..core import units_text as UT
    from . import lifting_ship_rows as SHIP
    from . import units_choice as UC
    if fresh:
        src, how = UC.screen_choice(), (r.get("ship") or {}).get("how") or {}
        if isinstance(r.get("units"), dict):
            src = U.output_choice(r["units"], src)
    else:
        src, how = UC.screen_choice(), SHIP.live_how()
    return how if U.same(src, out) else {k: UT.retext(v, src, out) for k, v in how.items()}


def sheet_rows(scene, crane, load, out, fresh: bool) -> list:
    """The check rows a sheet prints, in its units ``out``: the checked path's (``stored_rows``) or the pose shown's –
    worked out (or kept, ``lifting_path``'s live rows) in the screen units and written again in ``out``."""
    from ..core import units as U
    from ..core import units_text as UT
    from . import lifting_path as LP
    from . import units_choice as UC
    if fresh and not LP.stale(scene, crane, load):
        return stored_rows(scene, out)
    src = UC.screen_choice()
    with U.using(src):
        rows = LP.live_rows(scene, crane, load, force=True)
    rows = rows if isinstance(rows, list) else []
    if U.same(src, out):
        return rows
    from ..core import lifting_path as P
    return [P.Row(**{**{k: getattr(x, k) for k in ("id", "title", "status", "use", "amber_at", "t", "measure")},
                     "value": UT.retext(x.value, src, out, x.title), "limit": UT.retext(x.limit, src, out, x.title),
                     "words": UT.retext(x.words, src, out)}) for x in rows]


def signoff(scene) -> list:
    """[(role, name, date)] of the plan's three sign-off boxes (task 0533, user tests L5)."""
    L = lifting.plan(scene)
    return [(role, str(getattr(L, f"{k}_by", "") or "").strip(), str(getattr(L, f"{k}_on", "") or "").strip())
            for role, k in zip(LS.SIGN_ROLES, ("prepared", "checked", "approval"))]


def write_pdf(scene, path: str | None = None, paper: str | None = None, with_picture: bool = True) -> dict:
    """Write the printed lift plan. Returns {"path", "pages", "steps", "seconds", "picture"}."""
    import time
    from . import lifting_multi_plan as MP
    it = MP.lift_of(scene)
    if it is not None:                      # task 0612: a load in a multi-crane lift gets that lift's set
        return MP.write_pdf(scene, it, paper=paper, folder=os.path.dirname(path) if path else None)
    t0 = time.perf_counter()
    crane, load = lifting.active_crane(scene), lifting.active_load(scene)
    if crane is None:
        raise ValueError("No crane yet: place one under Equipment.")
    from ..core import units as U
    st, words = steps(scene, crane, load)
    with U.using(units(scene)):             # task 0536k: every text in the project's Units for outputs
        inf = info(scene, crane, load, words, st)
    pic, note = picture(scene) if with_picture else (None, "")
    inf.picture = pic
    inf.picture_note = "" if pic is not None else note
    paper = paper or getattr(lifting.plan(scene), "sheet_paper", "A4") or "A4"
    data = LS.sheet_pdf(inf, st, paper)
    path = path or pdf_path(scene)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    from ..core.picture_file import write_whole
    write_whole(path, data)
    return {"path": path, "pages": data.count(b"/Type /Page "), "steps": len(st), "n_steps": _count(st), "picture": pic is not None,
            "seconds": round(time.perf_counter() - t0, 3), "bytes": len(data)}


def _count(st: list) -> int:
    """The steps of the path (the pick, page 1 of the path, is no step; the pose shown counts as one)."""
    return sum(1 for s in st if s.kind != "pick")


def count_words(got: dict) -> str:
    """"4 steps and the pick" / "1 step" (the pose shown) – one wording for every message about the files."""
    if got.get("multi"):
        from . import lifting_multi_plan as MP
        return MP.count_words(got)
    n = got["n_steps"]
    return f"{n} step{'s' if n != 1 else ''}" + (" and the pick" if got["steps"] > n else "")


def _safe(s: str) -> str:
    """A step's title as part of a file name: no character Windows refuses, at most 60 long."""
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s)[:60].strip(" .") or "step"


def write_dxf(scene, folder: str | None = None, paper: str | None = None) -> dict:
    """Write one DXF per view per step into ``folder`` (made; its old DXF files of this kind replaced). Returns
    {"folder", "files", "steps", "seconds"}."""
    import time
    from . import lifting_multi_plan as MP
    it = MP.lift_of(scene)
    if it is not None:                      # task 0612: the multi-crane lift's drawings, one pair per event
        return MP.write_dxf(scene, it, folder=folder, paper=paper)
    t0 = time.perf_counter()
    crane, load = lifting.active_crane(scene), lifting.active_load(scene)
    if crane is None:
        raise ValueError("No crane yet: place one under Equipment.")
    st, _words = steps(scene, crane, load)
    paper = paper or getattr(lifting.plan(scene), "sheet_paper", "A4") or "A4"
    W, H = LS.PAPERS.get(paper, LS.PAPERS["A4"])
    u = units(scene)
    folder = folder or dxf_dir(scene)
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):                      # the drawings of an earlier export (never another file)
        if re.match(r"^\d\d .* – (plan|side) view\.dxf$", f):
            try:
                os.remove(os.path.join(folder, f))
            except OSError:
                pass
    files = []
    plan_box = ((W - 20.0) * 0.58, H - 70.0)
    side_box = ((W - 20.0) * 0.42 - 4.0, H - 70.0)
    for i, s in enumerate(st):
        for view, make, box in (("plan", LD.plan_view, plan_box), ("side", LD.side_view, side_box)):
            dr = make(s, box, u)
            name = f"{i + 1:02d} {_safe(s.title)} – {view} view.dxf"
            p = os.path.join(folder, name)
            tmp = p + ".part"
            with open(tmp, "w", encoding="ascii", newline="\r\n") as fh:
                fh.write(LD.to_dxf(dr, f"{s.title} – {view} view"))
            os.replace(tmp, p)
            files.append(p)
    return {"folder": folder, "files": files, "steps": len(st), "n_steps": _count(st), "seconds": round(time.perf_counter() - t0, 3)}


def summary(scene) -> dict:
    """For tests and the PC check: the steps' numbers (no files)."""
    from . import lifting_multi_plan as MP
    it = MP.lift_of(scene)
    if it is not None:                      # task 0612
        return MP.summary(scene, it)
    st, words = steps(scene)
    return {"words": words, "steps": [LD.measures(s) for s in st]}


# ---------------------------------------------------------------------------------------------------------------------
# the outlines in the 3D view (8 Lifting plan > Clearance & zones > Outlines from above)

_LIVE: dict = {"pkey": None, "parts": None, "root": None, "key": None, "data": None, "at": 0.0, "obs": None,
               "groups": {}}
THIN = 32                              # directions of the first, cheap look at a point set (task 0660)


def _thin(points2d) -> np.ndarray:
    """Task 0660: the points that can be on the convex outline – those not strictly inside the polygon of the
    furthest points in ``THIN`` directions (Akl–Toussaint). ``LD.outline`` of what is left is the outline of all of
    them, exactly: a point strictly inside the polygon is never the furthest in any direction. A crane's groups have
    tens of thousands of points; the outline's 1,440 directions over all of them cost ~0.3 s a look."""
    p = np.asarray(points2d, float).reshape(-1, 2)
    p = p[np.isfinite(p).all(axis=1)]
    if len(p) <= 4 * THIN:
        return p
    a = np.linspace(0.0, 2.0 * math.pi, THIN, endpoint=False)
    idx = np.argmax(p @ np.stack([np.cos(a), np.sin(a)]), axis=0)
    keep = []
    for i in idx:                                 # in turn round the outline: drop repeats
        if not keep or keep[-1] != i:
            keep.append(int(i))
    if len(keep) > 1 and keep[0] == keep[-1]:
        keep.pop()
    if len(keep) < 3:
        return p
    poly = p[keep]
    inside = np.ones(len(p), bool)
    for k in range(len(poly)):                    # counter-clockwise: inside = left of every edge
        q0, q1 = poly[k], poly[(k + 1) % len(poly)]
        e = q1 - q0
        inside &= (e[0] * (p[:, 1] - q0[1]) - e[1] * (p[:, 0] - q0[0])) > 1e-9 * (1.0 + float(np.abs(p).max()))
    return p[~inside]


def outline(points2d) -> list:
    """``LD.outline`` of the points, thinned first (the same outline, ~100 x quicker on a crane's boom)."""
    return LD.outline(_thin(points2d))


def outlines(scene, crane, load, vals=None) -> dict:
    """The plan view's outlines at ``vals`` (default: now) as world x-y polygons: {"z": the ground, "crane": [...],
    "load": [...], "obstacles": [...]} – what the 3D view draws on the ground. Task 0660: the crane's parts are read
    once per scene state (a crane moved as a whole carries them along), the obstacles' outlines are made once per
    clearance (they do not move) and kept while the crane moves."""
    from . import lifting_zones as LZ
    pkey = LZ.fingerprint(scene, crane, load)
    R = np.array(crane.root.matrix_world, float)
    if _LIVE["pkey"] is None or _LIVE["parts"] is None or _LIVE["pkey"][:-1] != pkey[:-1]:
        _LIVE.update(parts=Parts(scene, crane, load), root=R)
    _LIVE["pkey"] = pkey
    parts = _LIVE["parts"]
    D = R @ np.linalg.inv(_LIVE["root"])          # the crane moved as a whole since its parts were read
    moved = not np.allclose(D, np.eye(4), atol=1e-9)
    vals = vals if vals is not None else lifting.values(scene, crane)
    rig = parts.rig
    ground = float(LZ._flat_to_world(crane, rig, (0.0, 0.0))[2])
    out = {"z": ground + LZ.LIFT_GAP, "crane": [], "load": [], "obstacles": []}
    seen = _LIVE.setdefault("groups", {})
    for g in parts.groups(vals):
        pts = np.asarray(g.points, float)
        if moved:
            pts = pts @ D[:3, :3].T + D[:3, 3]
        gk = (g.kind, g.name, len(pts), np.round(pts[::max(1, len(pts) // 8)], 6).tobytes())
        o = seen.get(gk)
        if o is None:                         # this group moved (or is new): its outline again
            o = outline(pts[:, :2])
            if len(seen) > 256:
                seen.clear()
            seen[gk] = o
        if len(o) >= 3:
            out["load" if g.kind in LD.LOAD_KINDS else "crane"].append(o)
    kept = _LIVE["obs"]
    if kept is not None and LZ.moving():
        out["obstacles"] = kept[1]                # the crane is moving: the obstacles as they were
        return out
    try:
        clr = LZ.clearance_for(scene, crane, load)
        if kept is not None and kept[0] is clr:
            out["obstacles"] = kept[1]
        else:
            obs = []
            for g in _obstacles(clr, flat=True):          # task 0661: from above only (exact, C)
                o = outline(np.asarray(g.points)[:, :2])
                if len(o) >= 3:
                    obs.append(o)
            _LIVE["obs"] = (clr, obs)            # the clearance held: its id stays its own
            out["obstacles"] = obs
    except Exception:  # noqa: BLE001 - no clearance: no obstacles drawn
        pass
    return out


def live_outlines(scene):
    """``outlines`` at the pose shown, looked at most every ``lifting_path.LIVE_EVERY`` s and worked out only on a
    change; None without a crane."""
    import time
    from . import lifting_path as LP
    from . import lifting_zones as LZ
    now = time.perf_counter()
    if _LIVE["data"] is not None and now - _LIVE["at"] < LP.LIVE_EVERY:
        return _LIVE["data"]
    crane, load = lifting.active_crane(scene), lifting.active_load(scene)
    if crane is None or crane.root is None:
        return None
    with LZ.live_look():
        try:
            key = LP._live_key(scene, crane, load)
        except Exception:  # noqa: BLE001
            return None
        _LIVE["at"] = now
        if key == _LIVE["key"] and _LIVE["data"] is not None:
            return _LIVE["data"]
        try:
            data = outlines(scene, crane, load)
        except Exception:  # noqa: BLE001 - a crane being set up, a broken file: nothing drawn
            data = None
        LZ.COUNT["outlines"] += 1
    _LIVE.update(key=key, data=data)
    return data


def forget() -> None:
    _LIVE.update(pkey=None, parts=None, root=None, key=None, data=None, at=0.0, obs=None, groups={})


def forget_meshes() -> None:
    """Task 0661: the points kept per mesh and per obstacle – at a load, undo or redo (``lifting.forget``): another
    project's mesh may have the same name and size."""
    _SUPPORT.clear()
    _OBST.clear()
