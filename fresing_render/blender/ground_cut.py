"""The earth cut open: a look into the ground beside a machine (task 0869b).

``scene.fresing.ground_cut`` holds the choices: the machine the cut goes along with, the part that digs, how far beside it
the face stands, how long and wide the opening is, the slot, the layers, the water, the marks. From them ``refresh`` works
out the numbers (``core/ground_cut.py``) and puts them on three small objects in the collection "FR ground cut": the line
(all the numbers, as points), the window (how far it is open and how far the slot is finished: the only thing with keys),
the body (the bench under the slot and the pit's floor); with the marks' and the digging part's shape. Every surface of
the ground near by gets one modifier that reads the line (``ground_cut_draw``): terrain, live ground, bed, floors, seabed,
sea, ponds, roads, plants. Nothing runs in Python while a film plays or is rendered, but the live ground itself.

- **When it is worked out again:** a choice changed, Build & play and Stop, a background or terrain made anew, new tiles of
  the live ground (``dress`` puts the modifier on them).
- **One look into the ground costs one picture:** what lies under the ground (``_under``) is read at the picture in which the
  digging part is deepest.
- It explains; it is no calculation (``core.ground_cut.SAY``)."""

from __future__ import annotations

import json
import math

import bpy
import numpy as np

from ..core import ground_cut as G, places
from . import build, ground_cut_draw as D, live_made, soil, soil_draw

LINE, WINDOW, BODY, SHAPE, MARKS = "line", "window", "body", "shape", "marks"
FLAT = 9.0                           # m: a pit that had to be wider for the camera is no pit: everything in front goes
BY_HAND = 40.0                       # m the line goes on both ways without a film: the machine can be dragged that far
AWAY = 400.0                         # m: "everything in front of it"
EDGE = 0.1                           # m between two places that are asked along a long edge of a part
GRID = 0.125                         # m between the points of the ground's height round the line
REACH = 6.0                          # m beside the line the ground's height is read at least
_PLANS: dict = {}                    # scene.session_uid -> Plan
_STATE = {"guard": 0}


def settings(scene):
    return getattr(getattr(scene, "fresing", None), "ground_cut", None)


def wanted(scene) -> bool:
    s = settings(scene)
    return s is not None and s.on


def _alive(scene, ob) -> bool:
    return soil.alive(scene, ob)


def digger(scene):
    """The part that digs: the one picked, else the first part ticked in Live ground that cuts."""
    s = settings(scene)
    if _alive(scene, s.digger):
        return s.digger
    return next((ob for row, ob in soil.entries(scene) if not row.press), None)


def machine(scene):
    """What the opening travels with: the one picked, else the machine the digging part belongs to. That is the nearest thing over
    the part that goes over the ground (a drive, keys, a level slide; a carriage on a ship: the carriage) – never a boom, which only
    turns or slides out under it."""
    s = settings(scene)
    if _alive(scene, s.part):
        return s.part
    ob = digger(scene)
    if ob is None:
        return None
    joints = {j.motion.name: j for j in scene.fresing.joints if j.motion is not None}
    driven = {d.thing.name for d in scene.fresing.drives if d.thing is not None}
    way, up = [], ob
    while up is not None:
        way.append(up)
        up = build.above(up)
    root, still, found, goes = build.model_root_of(ob), None, None, False
    for up in reversed(way):                                          # (from the outside in)
        j = joints.get(up.name)
        if j is not None:
            z = _axis(j)
            if z is not None and j.kind == "ROTATE" and z < 0.7:       # a boom: what hangs on it is not the machine
                break
            goes = goes or (z is not None and j.kind == "SLIDE" and z < 0.7)
        elif up.get(build.PROP_KIND) not in build.JOINT_KINDS and (up.name in driven or soil._moves(up)):
            goes = goes or up != ob or up.get(build.PROP_KIND) in build.MODEL_KINDS
        if up.get(build.PROP_KIND) in build.MODEL_KINDS:
            if goes and (up != ob or found is None):
                found = up
            goes = False
            if still is None and up not in (root, ob):
                still = up
    return found or still or root or ob


def _axis(j):
    """How upright a joint's axis stands (0 level … 1 upright), or None."""
    from . import logic
    if j.frame is None:
        return None
    z = np.array(logic.world(j.frame), float)[:3, 2]
    return abs(float(z[2])) / max(float(np.linalg.norm(z)), 1e-9)


class Plan:
    """What was worked out for a scene."""
    line = at = us = ref = rows = shape = follow = tool = reached = None
    follow_point = tool_point = (0.0, 0.0, 0.0)
    slide = None                      # a ``soil.Slide``: the part gets longer (a boom that slides out)
    tool_share = 0.0                  # how much of that its lowest point goes along
    first = 1
    auto = None                       # u of the far side of what is under the ground (None: nothing is)
    near = far = 0.0                  # u of the slot's two walls
    deep = 0.0                        # m the slot goes down at most
    nose = 0.0                        # m the digging part's front leaves the ground ahead of its lowest point
    kind = "FLOOR"
    words: tuple = ()
    travel = None                     # (tool relative to follow point along the cut, tool across it), per picture
    outside = ()
    about = middle = whole = low = 0.0   # m along the line: where it digs deepest, its middle, its length; z of the deepest
    top = lows = height = None        # per station: z of the ground and of the slot; height(x, y)
    found: tuple = ()                 # what is under the ground: (least u, most u, lowest z, name)
    by_hand = False                   # no film: the slot is as deep as the part is now


# ---------------------------------------------------------------------------------------------------- reading the scene

def film(scene):
    """The animation that is built, or None."""
    s = scene.fresing
    a = s.animations.get(s.anim_baked) if s.anim_baked else None
    return a if a is not None and scene.frame_end > scene.frame_start else None


def ground(scene) -> tuple:
    """(height(x, y) of the ground before anything is dug, what it is)."""
    from . import maker_terrain, surroundings
    live = soil.wanted(scene)
    kind = soil.ground_kind(scene) if live else None
    lift = soil.LIFT if live else 0.0
    t = maker_terrain.current(scene) if maker_terrain.collection(scene) is not None else None
    if t is not None and kind != "BED":
        return (lambda x, y: np.asarray(t.height(x, y), float)), "TERRAIN"
    bed = surroundings.seabed_z(scene)
    if bed is not None and kind != "BED":
        return (lambda x, y: np.full(np.shape(x), float(bed) + lift)), "SEABED"
    if not live and any(ob.get("fr_ws_part") and not ob.hide_render for ob in soil_draw._floors(scene)):
        return (lambda x, y: np.zeros(np.shape(x))), "FLOOR"          # (the workshop drawn in the maker stands on 0)
    z = float(soil.settings(scene).level) + lift if live else surroundings.floor_height(scene)
    return (lambda x, y: np.full(np.shape(x), float(z))), "BED" if live else "FLOOR"


def _worlds(scene, obs, whole: bool) -> dict:
    """{name: (n, 4, 4)}: where these objects are in every picture of the film, or now."""
    from . import flex, logic
    if not whole:
        return {ob.name: np.array(logic.world(ob), float)[None] for ob in obs}
    first, n = int(scene.frame_start), int(scene.frame_end) - int(scene.frame_start) + 1
    got = soil._from_keys(scene, obs, first, n)
    if got is None:
        soil._STATE["guard"] += 1
        _STATE["guard"] += 1
        try:
            with live_made.updating():
                got = flex.read_places(scene, obs, first, n)
        finally:
            soil._STATE["guard"] -= 1
            _STATE["guard"] -= 1
    return got


def _mover(ob, root):
    """What carries the part when it moves: the joint nearest above it, or itself."""
    top, _rel = soil._chain(ob, root)
    return top


def _hull_of(scene, ob, root) -> tuple:
    """(mover, points, triangles, share, slide): the convex shape of the digging part in the axes of what carries it. On a boom that
    slides out (``slide``) a point goes along with ``share`` of it (0 … 1); a chain the app made is the simple body that the live
    ground digs with, not a thousand teeth."""
    from . import logic
    pts, made, seen = [], [], set()
    for o in soil._meshes(scene, ob):
        item = soil.made_of(scene, o)
        if item is None:
            pts.append(o)
        elif item.name not in seen and item.enabled:
            seen.add(item.name)
            made += soil._made(scene, item)
    if not pts and not made:
        raise ValueError(f"{soil.shown_name(ob)} has no shape that is shown")
    mover = made[0][0] if made and not pts else _mover(ob, root)
    inv = np.linalg.inv(np.array(logic.world(mover), float))
    out, slide = [], None
    if pts:
        v = []
        for o in pts:
            M = inv @ np.array(logic.world(o), float)
            v.append(soil._arrays(o)[0] @ M[:3, :3].T + M[:3, 3])
        out.append((*soil._hull(np.concatenate(v)), 0.0))
    for top, (v, t), sl, _side in made:
        M = np.eye(4) if top == mover else inv @ np.array(logic.world(top), float)
        share = 0.0
        if sl is not None:
            way = M[:3, :3] @ sl.way
            own = soil.Slide(sl.frame, way, sl.rest + float(M[:3, 3] @ way), sl.far, 1.0)
            slide = slide or own
            share = float(sl.share) if slide.frame == own.frame else 0.0
        out.append((np.asarray(v, float) @ M[:3, :3].T + M[:3, 3], np.asarray(t), share))
    n = np.cumsum([0] + [len(v) for v, _t, _s in out])
    return (mover, np.concatenate([v for v, _t, _s in out]), np.concatenate([t + k for (_v, t, _s), k in zip(out, n)]),
            np.concatenate([np.full(len(v), q) for v, _t, q in out]), slide)


def _slid(hull, share, slide, W, worlds) -> np.ndarray:
    """The part's points in every picture (n, points, 3), in its mover's axes; just ``hull`` when it never changes."""
    if slide is None:
        return hull
    at = np.linalg.inv(W) @ worlds[slide.frame.name]
    e = np.clip(at[:, :3, 3] @ slide.way - slide.rest, 0.0, slide.far)
    return hull[None] + (e[:, None] * share[None])[..., None] * slide.way


def _middle(scene, ob) -> np.ndarray:
    """The middle of the machine's feet, in the world."""
    from . import logic
    b = [np.array([tuple(c) for c in o.bound_box]) @ np.array(logic.world(o), float)[:3, :3].T
         + np.array(logic.world(o), float)[:3, 3] for o in soil._meshes(scene, ob)]
    if not b:
        return np.array(logic.world(ob), float)[:3, 3]
    p = np.concatenate(b)
    return np.array([*(0.5 * (p.min(0) + p.max(0)))[:2], p[:, 2].min()])


def _laid(scene) -> set:
    """The names of the cables and hoses the app made: they lie in the ground too, and belong to no model."""
    fs = scene.fresing
    return {it.part.name for it in (*fs.cables, *fs.flex) if it.part is not None}


def _under(scene, plan: Plan, height, middle: float, reach: float) -> list:
    """(least u, most u, lowest z, name) of every part that is under the ground within ``reach`` of ``middle`` (m along the line), now."""
    dg = bpy.context.evaluated_depsgraph_get()
    out, laid = [], _laid(scene)
    way = plan.line.at(np.linspace(middle - reach, middle + reach, max(int(4.0 * reach), 1) + 1))
    for ob in scene.objects:
        if ob.type != "MESH" or ob.hide_render or ob.data is None or not len(ob.data.polygons) or ob.get(D.TAG):
            continue
        if ob.name not in laid and build.model_root_of(ob) is None:
            continue
        ev = ob.evaluated_get(dg) if any(m.type == "NODES" for m in ob.modifiers) else ob
        M = np.array(ob.matrix_world, float)
        b = np.array([tuple(c) for c in ev.bound_box]) @ M[:3, :3].T + M[:3, 3]
        lo, hi = b.min(0), b.max(0)
        mid = 0.5 * (lo + hi)
        if lo[2] > float(height(mid[:1], mid[1:2])[0]) - G.LEAST + 3.0 and lo[2] > plan.low:
            continue
        if np.hypot(*(np.clip(way, lo[:2], hi[:2]) - way).T).min() > G.BESIDE:
            continue
        me = ev.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        w = v.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
        e = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get("vertices", e)
        e = e.reshape(-1, 2)
        # a long part has corners far off only: ask along its edges too, where they come near
        p, q = w[e[:, 0]], w[e[:, 1]]
        far = np.linalg.norm(q - p, axis=1) > EDGE
        near = reach + G.BESIDE + EDGE
        far &= ((np.minimum(p, q)[:, :2] < way.max(0) + near) & (np.maximum(p, q)[:, :2] > way.min(0) - near)).all(1)
        if far.any():
            w = np.concatenate([w, G.along_edges(p[far], q[far], EDGE)])
        su = plan.line.to_su(w[:, :2])
        w = w[(np.abs(su[:, 0] - middle) <= reach) & (np.abs(su[:, 1]) < G.BESIDE)]
        if len(w):
            got = G.under(w, plan.line, height(w[:, 0], w[:, 1]))
            if got is not None:
                out.append((*got, soil.shown_name(ob)))
    return out


def _right_side(scene, line, about: float) -> bool:
    """Does one look from the right of the line? As chosen, else from where the camera is."""
    s = settings(scene)
    if s.side != "AUTO":
        return s.side == "RIGHT"
    cam = scene.camera
    if cam is None:
        return True
    from . import logic
    at = np.array(logic.world(cam), float)[:3, 3]
    p = line.at([about])[0]
    k = int(line.piece([p])[0])
    return float((at[:2] - p) @ line.left[k]) < 0.0


def _ahead(scene, p: Plan) -> float:
    """How far the opening's middle lies ahead of the place under the digging part."""
    s = settings(scene)
    return float(s.shift) + (p.nose - 0.5 * float(s.length) if p.tool is not None else 0.0)


def opening(scene, p: Plan) -> tuple:
    """(middle, length) of the whole opening, m along the line; one that goes along: at the picture in which the part is deepest."""
    s = settings(scene)
    if s.window == "WHOLE":
        return p.middle + (float(s.shift) if s.where == "LINE" else 0.0), float(p.whole + s.length)
    return (p.middle + float(s.shift) if s.where == "LINE" else p.about + _ahead(scene, p)), float(s.length)


def solve(scene) -> Plan:
    """Everything worked out from the choices and the film."""
    s = settings(scene)
    p = Plan()
    height, p.kind = ground(scene)
    dig, mac = digger(scene) if s.slot == "DUG" else None, machine(scene)
    whole = film(scene) is not None
    words = []
    mover = root = None
    hull = None
    if dig is not None:
        root = build.model_root_of(dig)
        mover, hull, tris, share, p.slide = _hull_of(scene, dig, root)
        p.shape = (hull, tris, share)
    obs = [o for o in (mover, mac, p.slide.frame if p.slide is not None else None) if o is not None]
    worlds = _worlds(scene, list(dict.fromkeys(obs)), whole) if obs else {}
    deepest = 0
    if mover is not None:
        W = worlds[mover.name]
        body = _slid(hull, share, p.slide, W, worlds)
        body = np.broadcast_to(body, (len(W), len(hull), 3))
        z = np.einsum("nj,nkj->nk", W[:, 2, :3], body) + W[:, 2, 3:4]
        c = np.einsum("nij,nj->ni", W[:, :2, :3], body.mean(1)) + W[:, :2, 3]
        deepest = int(np.argmin(z.min(1) - height(c[:, 0], c[:, 1])))
        w = body[deepest] @ W[deepest][:3, :3].T + W[deepest][:3, 3]
        one = int(np.argmin(w[:, 2]))
        low = w[one]
        # (the lowest point in the middle of its width: the line runs through the slot's middle)
        near_low = w[w[:, 2] < low[2] + 0.02]
        low = np.array([*(0.5 * (near_low[:, :2].min(0) + near_low[:, :2].max(0))), low[2]])
        foot = (np.linalg.inv(W[deepest]) @ np.array([*low, 1.0]))[:3] - (body[deepest] - hull)[one]
        p.tool, p.tool_point, p.tool_share = mover, tuple(float(v) for v in foot), float(share[one])
    # the line: where the place under the digging part (fixed to the machine) goes
    facing = np.array([1.0, 0.0])
    if mac is not None:
        M = worlds[mac.name]
        here = low if mover is not None else _middle(scene, mac)
        own = np.linalg.inv(M[deepest]) @ np.array([*here, 1.0])
        facing = M[0][:2, 0] * (-1.0 if s.other_way else 1.0)
        path = np.einsum("nij,j->ni", M[:, :2], own)
        p.follow, p.follow_point = mac, tuple(float(v) for v in own[:3])
    if s.where == "LINE" or mac is None:
        a, b = np.array(s.start[:]), np.array(s.end[:])
        if np.hypot(*(b - a)) < 0.05:
            b = a + (10.0, 0.0)
            words.append("The cut's line has no length yet: type its start and its end")
        line = G.straight(*a, *b)
        about = 0.5 * line.length
    else:
        line = G.way(path, facing)
        about = float(line.to_su(path[deepest:deepest + 1])[0, 0])
    long_ = max(float(s.length), 0.1)
    spare = long_ + abs(float(s.shift)) + (4.0 if whole else BY_HAND)
    whole_line = line.length
    line = line.stretched(spare, spare)
    about += spare
    p.middle = spare + 0.5 * whole_line
    p.whole = whole_line
    line = line.facing(_right_side(scene, line, about))
    p.line, p.about = line, about
    p.at = at = G.stations(line, step=GRID)
    near = line.at(at)
    top = height(near[:, 0], near[:, 1])
    # the slot
    p.low = float(top.min()) - 1.0
    typed = max(float(s.slot_deep), 0.0)
    low = top.copy()
    p.by_hand = False
    if mover is not None:
        W = worlds[mover.name]
        if whole:
            low, reached = G.digging(line, at, top, body if p.slide is not None else hull, W)
            p.reached, p.first = reached, int(scene.frame_start)
        if not (low < top - 0.02).any():
            z = float((body[-1] @ W[-1][:3, :3].T + W[-1][:3, 3])[:, 2].min())
            here = float(np.interp(about, at, top))
            p.reached, p.by_hand = None, True
            low = top - max(here - z, 0.0)
            if here - z < 0.02:
                text = f"{soil.shown_name(dig)} is not under the ground" + (" anywhere in this film" if whole else " now")
                if p.kind == "FLOOR":
                    text += (". The floor lies at the machine's lowest point: hide what lies in the ground, make a terrain and "
                             f"show it again, or tick what the machine stands on in {places.where('soil')}")
                elif p.kind == "TERRAIN":                              # (task 0834c: made at the machine's lowest point)
                    text += (". The terrain lies at the machine's lowest point: hide what lies in the ground, press Fit the pad "
                             "to the machine and show it again")
                words.append(text)
        w = body[deepest] @ W[deepest][:3, :3].T + W[deepest][:3, 3]
        su = line.to_su(w[:, :2])
        p.near, p.far = float(su[:, 1].max()) + 0.02, float(su[:, 1].min()) - 0.02
        x, z = G.underside(su[:, 0], w[:, 2])
        p.nose = G.nose(x, z, float(np.interp(about, at, top)), about)
        if whole and mac is not None and s.where == "WAY":
            # Use the same two points as the drawing, including a sliding boom.
            # The foot may swing as the tool goes down. It does not steer the cut.
            tip = foot + (body[:, one] - hull[one])
            xy = np.einsum("nij,nj->ni", W[:, :2, :3], tip) + W[:, :2, 3]
            along, across = line.to_su(xy).T
            p.travel = along - line.to_su(path)[:, 0], across
            # At a hairpin another leg can be nearer a corner of the tool.
            # Its station is not a measure of how far the nose sticks out.
            reach = float(np.max(np.linalg.norm(w[:, :2] - path[deepest], axis=1)))
            p.nose = min(max(p.nose, 0.0), reach)
    elif s.slot != "NONE" and typed > 0.0:
        low = top - typed
        p.near, p.far = 0.5 * float(s.slot_wide), -0.5 * float(s.slot_wide)
    p.deep = float((top - low).max())
    p.low = float(low.min())
    # what is under the ground, at the picture it is deepest in
    keep = (scene.frame_current, scene.frame_subframe)
    want = int(scene.frame_start) + deepest
    try:
        if whole and keep[0] != want:
            soil._STATE["guard"] += 1
            _STATE["guard"] += 1
            scene.frame_set(want)
        middle, long_ = opening(scene, p)
        found = _under(scene, p, height, middle, 0.5 * long_)
    finally:
        if whole and keep[0] != want:
            scene.frame_set(keep[0], subframe=keep[1])
            soil._STATE["guard"] -= 1
            _STATE["guard"] -= 1
    if found:
        p.auto = min(q[0] for q in found)
        p.found = found
    p.top, p.lows = top, low
    p.height = height
    p.words = tuple(words)
    return p


# ---------------------------------------------------------------------------------------------------- the objects

def home(scene, new: bool = True):
    """The scene's own collection (a copied scene gets one of its own)."""
    for c in scene.collection.children:
        if c.get(D.TAG) == scene.name and c.library is None:
            return c
    old = next((c for c in scene.collection.children if isinstance(c.get(D.TAG), str) and c.library is None), None)
    if old is not None and bpy.data.scenes.get(old[D.TAG]) in (None, scene):
        old[D.TAG] = scene.name
        return old
    if not new:
        return None
    if old is not None:
        scene.collection.children.unlink(old)
    c = live_made.made("collections", bpy.data.collections.new(D.COLL))
    c[D.TAG], c.color_tag = scene.name, "COLOR_06"
    scene.collection.children.link(c)
    return c


def part(scene, what: str, new: bool = True):
    c = home(scene, new)
    if c is None:
        return None
    ob = next((o for o in c.objects if o.get(D.TAG) == what), None)
    if ob is None and new:
        name = f"{D.COLL} {what}"
        me = None if what == WINDOW else live_made.made("meshes", bpy.data.meshes.new(name))
        ob = live_made.made("objects", bpy.data.objects.new(name, me))
        ob[D.TAG] = what
        ob.hide_select = True
        if what in (LINE, SHAPE):
            ob.hide_render = True
            ob.display_type = "BOUNDS"
        if what == WINDOW:
            ob.empty_display_size = 0.01
        c.objects.link(ob)
    return ob


def _mod(ob, group, values: dict, name: str = D.MOD, last: bool = True):
    m = ob.modifiers.get(name)
    if m is None:
        m = ob.modifiers.new(name, "NODES")
        m.show_expanded = False
    soil_draw.give(m, group, values)
    k = ob.modifiers.find(name)
    want = len(ob.modifiers) - 1 if last else 0
    if k != want:
        ob.modifiers.move(k, want)
    return m


def cut_at(scene, p: Plan) -> float:
    """u of the cut face: behind all that is under the ground, or as typed."""
    s = settings(scene)
    if s.beside == "TYPED":
        return -float(s.beside_at)
    back = min([v for v in (p.auto, p.far if p.near > p.far else None) if v is not None], default=0.0)
    return back - (G.MARGIN if back < 0.0 or p.auto is not None else 0.0)


def pit(scene, p: Plan) -> float:
    """How deep the opening is (m under the ground)."""
    s = settings(scene)
    if s.deep_on:
        return max(float(s.deep), 0.1)
    return round(max(p.deep + max(0.45 * p.deep, 0.7), 2.0), 2)


def in_front(scene) -> str:
    s = settings(scene)
    if s.front != "AUTO":
        return s.front
    return "AWAY" if water_over(scene) or _seen_from(scene) > FLAT else "PIT"


def _seen_from(scene) -> float:
    """How wide a pit must be for the camera to look down to the slot's bottom (m; 0: no camera)."""
    p = _PLANS.get(scene.session_uid)
    if p is None or scene.camera is None:
        return 0.0
    from . import logic
    at = np.array(logic.world(scene.camera), float)[:3, 3]
    top = float(np.interp(p.about, p.at, p.top))
    s, u = p.line.to_su(at[None, :2])[0]
    s = min(max(s, p.about - 0.5 * settings(scene).length), p.about + 0.5 * settings(scene).length)
    far = float(np.hypot(*(at[:2] - p.line.at([s], [cut_at(scene, p)])[0])))
    return 1e6 if at[2] < top + 0.2 or u < 0 else (p.deep + 0.6) * far / (at[2] - top + p.deep + 0.6)


def width(scene) -> float:
    """How wide the pit is: as typed, or as wide as the camera needs to look down to the slot's bottom."""
    s = settings(scene)
    return float(s.wide) if s.front == "PIT" else min(max(_seen_from(scene) + 0.4, 2.0), FLAT + 0.4)


def water_over(scene) -> bool:
    """Is there water over the place that is cut?"""
    p = _PLANS.get(scene.session_uid)
    if p is None:
        return False
    from . import maker_water, surroundings
    level = surroundings.waterline(scene) if getattr(scene.fresing, "background", "") in maker_water.SEA_KINDS else None
    return level is not None and float(np.min(p.top)) < level


def first_layers(scene) -> tuple:
    """The layers before any is chosen: under grass and mud top soil first, else sand."""
    from . import maker_terrain
    p = _PLANS.get(scene.session_uid)
    t = maker_terrain.current(scene) if p is None or p.kind == "TERRAIN" else None
    if t is None or maker_terrain.collection(scene) is None:
        return G.LAYERS
    if p is None:                                                     # (just opened: nothing is worked out yet)
        return G.LAND if t.slots[int(t.shares.sum((1, 2)).argmax())].kind in ("grass", "mud") else G.LAYERS
    q = np.concatenate([p.line.at(p.at, np.full(len(p.at), u)) for u in (-4.0, 4.0)])
    from ..core.terrain import TILE
    tx0, ty0 = t.tiles[0] * TILE * t.step, t.tiles[1] * TILE * t.step
    i = np.clip(np.rint((q[:, 0] - tx0) / t.step).astype(int), 0, t.shape[1] - 1)
    j = np.clip(np.rint((q[:, 1] - ty0) / t.step).astype(int), 0, t.shape[0] - 1)
    most = int(t.shares[:, j, i].sum(1).argmax())
    return G.LAND if t.slots[most].kind in ("grass", "mud") else G.LAYERS


def layers(scene) -> list:
    """(kind, metres, colour) from the surface down."""
    s = settings(scene)
    out = [(it.kind, max(float(it.thick), 0.02), tuple(it.colour) if it.own_colour else G.BY_ID[it.kind].colour)
           for it in s.layers][:G.MOST_LAYERS]
    return out or [(k, t, G.BY_ID[k].colour) for k, t in first_layers(scene)]


def layer_names(scene) -> list:
    """What the picture calls each layer: the user's own name, else its kind's."""
    s = settings(scene)
    return [it.name.strip() or G.BY_ID[it.kind].name for it in s.layers][:G.MOST_LAYERS] \
        or [G.BY_ID[k].name for k, _t in first_layers(scene)]


def _outside(p: Plan, ahead, length, back, front) -> tuple:
    """First picture that misses even with the opening fully open. No second pass through Blender."""
    along, across = p.travel
    behind = along < ahead - length / 2
    beyond = along > ahead + length / 2
    side = (across < back) | (across > front)
    missed = np.flatnonzero(behind | beyond | side)
    if not len(missed):
        return ()
    k = int(missed[0])
    action = "increase Length" if behind[k] else "increase Ahead" if beyond[k] else "check Cut and In front"
    return (f"The digging part is outside the opening from frame {p.first + k}. Under More, {action}",)


def _show(scene, p: Plan) -> None:
    """Writes the plan onto the objects."""
    s = settings(scene)
    back = cut_at(scene, p)
    deep = pit(scene, p)
    slot = max(p.near - back, 0.0) if p.near > p.far else 0.0
    others = [q[1] for q in getattr(p, "found", ())]
    ledge = max([slot] + [u + 0.02 - back for u in others]) if slot > 0.0 else 0.0
    front = AWAY if in_front(scene) == "AWAY" else back + max(width(scene), 0.05)
    step = float(p.at[1] - p.at[0])
    smooth = G.smooth(p.top, step, 6.0)
    bench = G.bench(p.lows, p.top) if slot > 0.0 else p.top - deep
    bottom = np.minimum(smooth - deep, bench - 0.3)
    lo, hi = min(back - 1.0, -REACH), min(max(front + 1.0, REACH), 30.0)
    # Keep the existing sample budget. A coarse cross-section missed ridges
    # directly above a cable even when the terrain mesh showed them clearly.
    columns = max(3, min(int((hi - lo) / GRID) + 1, max(400_000 // len(p.at), int((hi - lo) / 0.5) + 1)))
    us = np.linspace(lo, hi, columns)
    k = max(1, len(p.at) * len(us) // 400_000 + 1)
    at, rows = p.at, {"gc_top": p.top, "gc_low": p.lows, "gc_bot": bottom, "gc_bench": bench}
    side, most = G.fan(p.line, p.at, front)
    rows.update(gc_side_x=side[:, 0], gc_side_y=side[:, 1], gc_most=most)
    if k > 1:                                                        # a very long line: fewer stations
        n = len(at) // k + 2
        new = np.linspace(at[0], at[-1], n)
        rows = {a: np.interp(new, at, v) for a, v in rows.items()}
        at = new
    grid = p.line.at(np.repeat(at, len(us)), np.tile(us, len(at)))
    ref = p.height(grid[:, 0], grid[:, 1]).reshape(len(at), len(us))
    line = part(scene, LINE)
    travels = s.window == "TRAVELS" and p.follow is not None and s.where != "LINE"
    # On a return leg the straight end planes of a wide cut can cross
    # behind the tool. Use metres along the line for its ends there too.
    turns_back = travels and np.ptp(np.unwrap(np.arctan2(p.line.dir[:, 1], p.line.dir[:, 0]))) >= math.pi / 2 - 1e-4
    D.line_mesh(line.data, p.line, at, rows, us, ref, {"back": back, "front": front, "bench": ledge,
                                                       "away": float(front >= AWAY and not turns_back)})
    shape = part(scene, SHAPE)
    if p.shape is not None:
        v, t, share = p.shape
        shape.data.clear_geometry()
        shape.data.from_pydata([tuple(q) for q in v.tolist()], [], t.tolist())
        shape.data.attributes.new("gc_share", "FLOAT", "POINT").data.foreach_set("value", share.astype(np.float32))
    slide = p.slide
    window = part(scene, WINDOW)
    ahead = _ahead(scene, p)
    p.outside = _outside(p, ahead, float(s.length), back, front) if travels and p.travel is not None else ()
    middle, long_ = opening(scene, p)
    _mod(line, D.now_group(), {
        "Follow": p.follow, "Follow Point": p.follow_point, "Tool": p.tool, "Tool Point": p.tool_point,
        "Has Tool": p.tool is not None, "Tool Share": p.tool_share, "Slide": slide.frame if slide is not None else None,
        "Slide Way": tuple(float(v) for v in slide.way) if slide is not None else (0.0, 0.0, 1.0),
        "Slide Rest": float(slide.rest) if slide is not None else 0.0, "Slide Far": float(slide.far) if slide is not None else 0.0, "Shape": shape if p.tool is not None else None, "Film": p.reached is not None,
        "By Hand": p.by_hand, "Window": window, "Travels": travels, "Middle": float(middle), "Ahead": ahead,
        "Length": long_, "Back": float(back), "Front": float(front)})
    _keys(scene, p, window)
    wet = float(np.median(p.top)) - float(s.water) if s.water_on else None
    face = D.face_material(scene, layers(scene), slot, back, wet, s.borders)
    body = part(scene, BODY)
    if len(body.data.vertices) == 0:
        D.body_mesh(body.data)
    _mod(body, D.body_group(), {"Line": line, "Face": face})
    dress(scene, everything=True)
    from . import ground_cut_marks
    p.mark_args = back, ledge, deep, face.name, wet
    ground_cut_marks.write(scene, p, line, back, ledge, deep, face, wet)


def move_marks(scene):
    """The scale and depth line read the existing cut, even with live ground under it."""
    from . import ground_cut_marks
    if _STATE["guard"] or not wanted(scene):
        return
    p = _PLANS.get(scene.session_uid)
    line = part(scene, LINE, new=False)
    if line is not None and getattr(p, "mark_args", None):
        back, ledge, deep, name, wet = p.mark_args
        face = bpy.data.materials.get(name)
        if face is not None:
            ground_cut_marks.write(scene, p, line, back, ledge, deep, face, wet)
            part(scene, MARKS).update_tag(refresh={"DATA"})
            return
    changed(scene, solve_again=False)


# ---------------------------------------------------------------------------------------------------- the film

def own_keys(ob) -> bool:
    """Are this object's keys the window's? They are written anew whenever the cut is worked out: no hand edit to keep."""
    return ob.get(D.TAG) == WINDOW


def _steps(scene) -> list:
    a = film(scene)
    return sorted((b for b in a.blocks if b.kind == "GROUND" and b.enabled), key=lambda b: b.start) if a is not None else []


def _keys(scene, p: Plan, window) -> None:
    """The window's keys: how far it is open (the film's own steps), how far the slot is finished."""
    from ..core import thin_keys
    from . import animation
    if window.animation_data is not None:
        act = window.animation_data.action
        window.animation_data_clear()
        if act is not None and act.users == 0:
            bpy.data.actions.remove(act)
    window.location = (float(settings(scene).open) / 100.0, G.NOWHERE, 0.0)
    a = film(scene)
    steps = _steps(scene)
    if a is None or (not steps and p.reached is None):
        return
    cb = animation._channelbag(window, "OBJECT")
    if steps:
        keys = [(float(scene.frame_start), steps[0].ground_from / 100.0, "CONSTANT", "AUTO")]
        for b in steps:
            f0 = animation.frame_of(a, b.start)
            f1 = max(animation.frame_of(a, b.start + b.duration), f0 + 1)
            how, ease = animation.EASING.get(b.easing, animation.EASING["SMOOTH"])
            keys = [q for q in keys if q[0] < f0 - 1e-6]
            keys += [(f0, b.ground_from / 100.0, how, ease), (f1, b.ground_to / 100.0, "CONSTANT", "AUTO")]
        animation._write(cb, "location", 0, keys)
    if p.reached is not None:
        r = np.asarray(p.reached, float)
        f = p.first + np.arange(len(r))
        keep = set(int(k) for k in thin_keys.thin(f, r, 0.01))
        jump = np.flatnonzero(np.abs(np.diff(r)) > 100.0)             # (from "nothing yet" to the first place: at once)
        keep |= {int(k) for k in jump} | {int(k) + 1 for k in jump}
        on = set(int(k) for k in jump)
        animation._write(cb, "location", 1, [(float(f[k]), float(r[k]), "CONSTANT" if k in on else "LINEAR", "AUTO")
                                             for k in sorted(keep)])


# ---------------------------------------------------------------------------------------------------- what is cut

LOOSE = ("crumbs", "finds")            # ``soil_draw.TAG`` of what lies loose on the live ground (task 0861c)


def surfaces(scene) -> list:
    """(object, how) of everything that is ground or water here: FINE, LEVEL (a sheet of a few big
    faces: a seabed, a bed, a floor), COARSE (big faces that stand up too: a hall), WATER, FLAT (no cut face of
    its own: a road on the ground), POINTS (plants)."""
    from . import maker_extras, maker_roads, maker_scatter, maker_terrain, maker_water, surroundings
    out = []
    for ob in maker_terrain.tiles(scene):
        out.append((ob, "FINE"))
    if maker_terrain.collection(scene) is not None:
        out += [(ob, "FLAT") for ob in maker_roads.ribbons(scene) + maker_extras.objects(scene)]
        out += [(ob, "WATER") for ob in maker_water.objects(scene).values()]
        out += [(ob, "POINTS") for ob in maker_scatter.layer_objects(scene).values()]
        from . import ground_pieces
        ob = ground_pieces.find(scene)
        out += [(ob, "PIECES")] if ob is not None else []
    c = soil_draw.home(scene, new=False)
    for ob in c.objects if c is not None else ():
        if isinstance(ob.get(soil_draw.TAG), int):
            out.append((ob, "FINE"))
        elif ob.get(soil_draw.TAG) == "bed":
            out.append((ob, "LEVEL"))
        elif ob.get(soil_draw.TAG) in LOOSE:
            out.append((ob, "PIECES"))
    from . import moving_water
    ob = moving_water.objects(scene).get("spray")                     # (the splash hung in the hole where the water was cut away)
    out += [(ob, "PIECES")] if ob is not None else []
    for ob in soil_draw._floors(scene):
        out.append((ob, "FINE" if len(ob.data.polygons) > 5000 else "LEVEL" if _level(ob) else "COARSE"))
    c = bpy.data.collections.get(surroundings.COLLECTION)
    for ob in c.objects if c is not None and scene.collection.children.get(c.name) is not None else ():
        if ob.get(surroundings.TAG) in ("sea", "hull_foam", "sea_cut"):
            out.append((ob, "WATER" if ob.get(surroundings.TAG) == "sea" else "FLAT"))
        elif ob.get(surroundings.TAG) == "stones":                    # (the ocean floor's shells, pebbles and stones)
            out.append((ob, "PIECES"))
    return [(ob, how) for ob, how in out if ob is not None and ob.type == "MESH"]


def _level(ob) -> bool:
    """A sheet without a thickness or anything that stands up."""
    if any(m.type != "NODES" for m in ob.modifiers) or not len(ob.data.polygons):
        return False
    n = np.empty(len(ob.data.polygons) * 3, np.float32)
    ob.data.polygons.foreach_get("normal", n)
    n = n.reshape(-1, 3) @ np.linalg.inv(soil_draw._stands(ob)[:3, :3])
    z = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    return bool((z > 0.5).all() or (z < -0.5).all())


def _near(p: Plan, ob, how: str, reach: float) -> bool:
    """Can the opening ever reach this object? (Only what stays where it is, and is small, is left out.)"""
    if not len(ob.data.vertices) or any(m.type == "NODES" and m.name != D.MOD for m in ob.modifiers) or ob.constraints:
        return True
    M = soil_draw._stands(ob)
    b = np.array([tuple(c) for c in ob.bound_box]) @ M[:3, :3].T + M[:3, 3]
    if b[:, 2].min() > float(p.top.max()) + D.OVER + 0.05 * reach and how in ("COARSE", "LEVEL"):
        return False                                                  # (a lamp, a roof)
    lo, hi = b[:, :2].min(0), b[:, :2].max(0)
    q = np.clip(p.line.at(p.at), lo, hi)
    return bool((np.hypot(*(q - p.line.at(p.at)).T) < reach).any())


def dress(scene, obs=None, everything: bool = False) -> int:
    """The modifier on every surface near the line, as the last of its own; off those that are far. How many have it."""
    from . import surroundings, weather_look
    s = settings(scene)
    p = _PLANS.get(scene.session_uid)
    line = part(scene, LINE, new=False)
    if p is None or line is None or not wanted(scene):
        return 0
    face = D.face_material(scene, *_face_args(scene, p))
    water = D.water_material(float(getattr(scene.fresing, "sea_clarity", 10.0) or 10.0))
    front = AWAY if in_front(scene) == "AWAY" else width(scene)
    reach = 2.0 + min(front + abs(cut_at(scene, p)), AWAY)
    n = 0
    for ob, how in surfaces(scene):
        if obs is not None and ob not in obs:
            continue
        if not _near(p, ob, how, reach):
            _off(ob)
            continue
        if how in ("POINTS", "PIECES"):
            _mod(ob, D.points_group(), {"Line": line}, last=how == "PIECES")
        else:
            _open_mod(ob, how, line, water if how == "WATER" else face)
        n += 1
    return n


def _face_args(scene, p) -> tuple:
    s = settings(scene)
    back = cut_at(scene, p)
    slot = max(p.near - back, 0.0) if p.near > p.far else 0.0
    return layers(scene), slot, back, float(np.median(p.top)) - float(s.water) if s.water_on else None, s.borders


def _off(ob) -> None:
    m = ob.modifiers.get(D.MOD)
    if m is not None:
        ob.modifiers.remove(m)


def new_tiles(scene, obs) -> None:
    """``soil_draw.DRESS``: objects of the live ground were made, or their modifiers changed. Runs while a film plays or
    renders too, so nothing is worked out here: they get what the scene holds."""
    line = part(scene, LINE, new=False) if wanted(scene) else None
    face = next((m for m in bpy.data.materials if m.get(D.TAG) == scene.name and m.library is None), None)
    if line is None or face is None or not len(line.data.vertices):
        return
    names = {ob.name for ob in obs}
    for ob, how in surfaces(scene):
        if ob.name in names and how in ("FINE", "COARSE", "LEVEL"):
            _open_mod(ob, how, line, face)
        elif ob.name in names and how == "PIECES":
            _mod(ob, D.points_group(), {"Line": line})


def _open_mod(ob, how: str, line, face) -> None:
    wet = how == "WATER"
    _mod(ob, D.open_group(), {"Line": line, "Face": face, "Walls": how != "FLAT", "Water": wet, "Coarse": how == "COARSE", "Level": how == "LEVEL",
                              "Lip": D.LIP if wet else 0.0})


def said(scene) -> tuple:
    """What the user should know, as last worked out."""
    p = _PLANS.get(scene.session_uid)
    return p.words + p.outside if p is not None and wanted(scene) else ()


# ---------------------------------------------------------------------------------------------------- when

def refresh(scene, solved: bool = False) -> tuple:
    """Works the cut out and draws it; off: everything is whole again. Returns the notes for the user."""
    if not wanted(scene):
        remove(scene)
        return ()
    if _STATE["guard"]:
        return ()
    p = _PLANS.get(scene.session_uid) if solved else None
    if p is None or p.line is None:
        p = solve(scene)
        _PLANS[scene.session_uid] = p
    _show(scene, p)
    return p.words + p.outside


def remove(scene) -> None:
    """Everything of it taken away; the choices stay."""
    _PLANS.pop(scene.session_uid, None)
    c = home(scene, new=False)
    if c is None:
        return
    for ob, _how in surfaces(scene):
        _off(ob)
    obs = list(c.objects)
    datas = [ob.data for ob in obs if ob.data is not None]
    acts = [ob.animation_data.action for ob in obs if ob.animation_data is not None and ob.animation_data.action is not None]
    bpy.data.batch_remove(obs)
    bpy.data.batch_remove([d for d in (*datas, *acts) if d.users == 0])
    bpy.data.collections.remove(c)


def changed(scene, solve_again: bool = True) -> None:
    """A choice changed."""
    if _STATE["guard"] or scene is None or not isinstance(scene, bpy.types.Scene):
        return
    refresh(scene, solved=not solve_again)


def after_build(scene) -> list:
    if not wanted(scene):
        return []
    return [f"Cut through the ground: {w}" for w in refresh(scene)]


def after_clear(scene) -> None:
    if wanted(scene):
        refresh(scene)


def after_world(scene) -> None:
    """A background was made anew: its floor, seabed and sea are other objects."""
    if wanted(scene):
        refresh(scene)


def on_terrain(scene, _ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the terrain was changed, made or taken away."""
    if not wanted(scene):
        return
    if bpy.app.background:
        refresh(scene)
        return
    _STATE["scene"] = scene.name
    if not bpy.app.timers.is_registered(_later):
        bpy.app.timers.register(_later, first_interval=0.3)


def _later():
    from . import maker_terrain
    scene = bpy.data.scenes.get(_STATE.get("scene", ""))
    if scene is None or not wanted(scene):
        return None
    if maker_terrain.__dict__.get("_stroking") and maker_terrain._stroking():
        return 0.3
    with live_made.updating():
        refresh(scene)
    return None


@bpy.app.handlers.persistent
def _on_load(*_args) -> None:
    """Another project, or an undo: what was worked out belongs to a state that is gone."""
    _PLANS.clear()


HANDLERS = ("load_post", "undo_post", "redo_post")


def register():
    from . import maker_terrain
    if new_tiles not in soil_draw.DRESS:
        soil_draw.DRESS.append(new_tiles)
    if on_terrain not in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.append(on_terrain)
    for name in HANDLERS:
        getattr(bpy.app.handlers, name).append(_on_load)


def unregister():
    from . import maker_terrain
    if new_tiles in soil_draw.DRESS:
        soil_draw.DRESS.remove(new_tiles)
    if on_terrain in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.remove(on_terrain)
    for name in HANDLERS:
        hooks = getattr(bpy.app.handlers, name)
        while _on_load in hooks:
            hooks.remove(_on_load)


def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the new part has the old one's place in the choices."""
    s = settings(scene)
    if s is None or ob_old is ob_new:
        return
    for key in ("digger", "part", "mark_part"):
        if getattr(s, key) == ob_old:
            setattr(s, key, ob_new)


def web_left_out(scene) -> list:
    """The web 3D model's page shows the machine without the ground (said under Export…)."""
    return ["the look into the ground"] if wanted(scene) else []


WEB_LEFT = web_left_out
