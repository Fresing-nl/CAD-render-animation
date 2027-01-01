"""The slings of a multi-crane lift, drawn (task 0813): per crane what its legs hang in – the hook, its link –, each
leg, and a shackle at each lift point (and at a spreader's padeyes).

A single crane's load is still against its hook, so its slings are too. Here the hooks and the load move against each
other, so (nothing runs per frame, scripts off):

* **what hangs in the hook** (the link, a double hook's shackle) is a child of the crane's hoist empty;
* **a leg** is a mesh whose origin is its upper end, a child of the hoist empty (or of the hang empty of the spreader
  it hangs under); a **Stretch To** turns it to the lift point. The hang keeps a tight leg's length, so it stretches
  by nothing then; a leg let slack (a hook that has let go comes down) is drawn straight and shorter;
* **a shackle** is a child of its body's hang empty with its pin at the lift point; a **Locked Track** turns it about
  that pin after the leg.

**The sums:** a leg's length starts under what hangs in the hook, as for one crane (``lifting_inhook``). The core
counts it as ``MM.Crane.drop`` – how far under the hook point the legs start –, kept with the lift at Propose
(``FRMultiLiftCrane.drop``): a lift made before has 0 and plays as it was until it is proposed again.

``before`` reads the places before Propose moves anything, ``draw`` makes the objects: no scene update of its own.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix

from ..core import lifting_hook as LH
from ..core import lifting_set as LS
from . import gear_lug, lifting
from . import lifting_inhook as HK

KEY = "fr_multi_gear"               # on every drawn piece: "link" | "leg" | "shackle" | "pin" (the empty a leg turns to)
WIDE = "fr_multi_wide"              # on a leg: how thick it looks from afar (m), for the page
OF = "fr_multi_of"                  # on the load's hang empty: the slings, lengths and points they were drawn for (``made_for``)
NAME = "FR multi gear "


def _tag() -> str:
    from . import lifting_multi_table as T
    return T.TAG


def objects(it) -> list:
    """What ``draw`` made for this lift."""
    tag = _tag()
    return [o for o in bpy.data.objects if KEY in o and o.get(tag) == it.uid]


def remove(it) -> None:
    gone = objects(it)
    meshes = {o.data for o in gone if o.type == "MESH"}
    bpy.data.batch_remove(gone)
    bpy.data.batch_remove([m for m in meshes if m is not None and m.users == 0])


# ---------------------------------------------------------------------------------------------------------------------
# which gear

def made_for(it, load) -> str:
    """What the drawn slings depend on: the load's gear, leg lengths and lift points. Not its place."""
    from . import lifting_rig as RG
    d = [load.sling, load.shackle, load.get(RG.SET_KEY, ""), round(float(load.leg_length), 4), round(float(load.top_length), 4),
         [(p.name, [round(x, 4) for x in p.co], round(float(p.length), 4)) for p in load.points],
         sorted((h.point, h.crane) for h in it.holds)]
    # A shared spreader has no direct hold rows. Its starts still decide which leg goes where.
    starts = sorted((r.crane, r.start) for r in it.cranes if r.start)
    if starts:
        d.append(starts)
    if load.get(RG.SET_KEY):
        d.append([(p.name, p.node) for p in load.points])
    if gear_lug.any_on(load):
        d.append("lugs")                                 # task 0825a: a lift from before it ended in the box's face
    return hashlib.sha1(json.dumps(d, default=str).encode()).hexdigest()[:12]


def changed(it, load) -> bool:
    """Are the drawn slings not the load's slings any more? (A lift with none drawn – an older one: no.)"""
    from . import lifting_multi as ML
    ob = ML._hang_empty_of_load(load)
    return ob is not None and OF in ob and ob[OF] != made_for(it, load)


def _path_gear(g, path, load) -> tuple:
    """(material, sizes, colour, shackle sizes) of one way down the load's set: its first sling and last shackle."""
    from ..core import sling_standard as SS
    from . import lifting_rig as RG
    look = RG.lookup()
    nodes = [g.node(k) for k in path if g.node(k)]
    leg = next((n for n in nodes if n.get("kind") in LS.LEGS), None)
    sh = next((n for n in reversed(nodes) if n.get("kind") == "shackle"), None)
    size = HK.shackle_size(None)
    if sh is not None:
        num = LS.numbers(sh, look)
        size = HK.shackle_for((num.wll or 0.0) / 1000.0)
    if leg is None:
        return "wire", HK.size_of("wire", 0.0, 0.016), "", size
    num = LS.numbers(leg, look)
    mat = {"web_sling": "web", "round_sling": "round", "chain": "chain"}.get(leg.get("kind"), "wire")
    own = leg.get("colour")
    colour = own if SS.is_colour(own) else SS.en_colour(round((num.wll or 1000.0) / 1000.0, 3))
    return mat, HK.size_of(mat, num.wll or 0.0, num.diameter or 0.016), colour, size


def _gear(scene, it, load, lift) -> tuple:
    """(per hold, per link) the gear of its leg, the spreaders' nodes and the way their padeyes' holes run (at rest)."""
    from . import lifting_multi_sets as S
    from . import lifting_rig as RG
    if S.uses_set(scene, it):
        p = S.parts(scene, it, load)
        g = S._set(load)
        return ([_path_gear(g, w, load) for w in p.hold_paths], [_path_gear(g, w, load) for w in p.link_paths],
                p.nodes, [np.asarray(M, float)[:3, 1] for M in p.rest])
    one = (*HK.legs_of(load), HK.shackle_size(RG.shackle_of(load)))
    return [one] * len(lift.holds), [one] * len(lift.links), [], []


# ---------------------------------------------------------------------------------------------------------------------
# before anything moves

def before(scene, it, lift, load) -> dict | None:
    """What ``draw`` needs from the scene as it stands: per crane its hook's frame against the hoist empty, what its
    legs hang in and the way its boom points; per lift point its hole's axis. None = nothing to draw."""
    from . import lifting_multi as ML
    from . import lifting_rig as RG
    try:
        holds, links, nodes, eyes = _gear(scene, it, load, lift)
    except (ValueError, ML.MM.LiftError):
        return None
    out = {"holds": holds, "links": links, "nodes": nodes, "eyes": [None, *eyes], "cranes": {}, "axes": {}, "lugs": {},
           "tag": HK.tag_colour(load)}
    for c in lift.cranes:
        mine = [i for i, h in enumerate(lift.holds) if h.crane == c.key]
        crane = ML._crane(scene, c.key)
        if not mine or crane is None:
            continue
        mat, size, _col, _sh = holds[mine[0]]
        try:
            h = HK.held(scene, crane, load, len(mine), mat, size, middle=True)
            ob = RG._hook_motion(scene, crane)
        except ValueError:
            continue
        W = np.array(ob.matrix_world)
        out["cranes"][c.key] = {"held": h, "motion": ob, "F": np.linalg.inv(W) @ h.F, "az": _azimuth(c, c_now(scene, c)),
                                "holds": mine}
    inv = ML._rest_inv(load)                             # a moving ship's lean off too (task 0817)
    Ri = np.array(inv)[:3, :3] if inv is not None else np.eye(3)
    for p in load.points:
        a = HK.hole_axis(p)
        out["axes"][p.name] = None if a is None else Ri @ a
        n = gear_lug.normal(load, p)
        out["lugs"][p.name] = None if n is None else Ri @ n
    return out


def c_now(scene, c) -> dict:
    from . import lifting_multi as ML
    return lifting.values(scene, ML._crane(scene, c.key))


def _azimuth(c, values: dict) -> float:
    d = c.to_world(c.rig.point(c.rig.role["hoist"], values)) - c.to_world(c.rig.slew_centre(values))
    return math.atan2(d[1], d[0])


def drops(got: dict | None, lift) -> dict:
    """{crane: m its legs start under its hook point}."""
    got = got["cranes"] if got else {}
    return {c.key: got[c.key]["held"].plan.drop if c.key in got else 0.0 for c in lift.cranes}


# ---------------------------------------------------------------------------------------------------------------------
# drawing

def _object(scene, it, name: str, kind: str, parts, mats, parent, M):
    """One piece: ``parts`` [(level, slot, Mesh)] (None: an empty), its place ``M`` (4 x 4) against ``parent``."""
    from . import gear_looks, lifting_wrap, props_scale
    if parts is None:
        ob = bpy.data.objects.new(name, None)
        ob.empty_display_size = 0.01
        ob.hide_render = True
    else:
        parts = gear_looks.by_slot(parts, HK.SH_SLOT)
        used = sorted({s for _lv, s, _m in parts})
        me = lifting_wrap.mesh_of(name, [(lv, used.index(s), m) for lv, s, m in parts])
        for s in used:
            me.materials.append(mats[s])
        ob = bpy.data.objects.new(name, me)
        gear_looks.rope(ob, parts)
    scene.collection.objects.link(ob)
    ob.parent = parent
    ob.matrix_basis = Matrix(np.asarray(M, float).tolist())
    ob[_tag()] = it.uid
    ob[KEY] = kind
    ob.hide_select = True
    if parts is not None and any(lv == LH.FAR for lv, _s, _m in parts):
        props_scale.ensure_modifier(ob, scene)
    return ob


def _along_y(d) -> np.ndarray:
    """A turn whose y axis is ``d`` (Stretch To points y at its target)."""
    y = np.asarray(d, float) / np.linalg.norm(d)
    x = np.cross(y, [0.0, 0.0, 1.0])
    x = x / np.linalg.norm(x) if np.linalg.norm(x) > 1e-4 else np.array([1.0, 0.0, 0.0])
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, y, np.cross(x, y)
    return M


def _turned(parts, M) -> list:
    return [(lv, s, m.moved(M)) for lv, s, m in parts]


def _leg(scene, it, name, parts, mats, parent, top, pin, F, target, size):
    """A leg from ``top`` to ``pin`` (both in the frame its ``parts`` are in, which lies at ``F`` against ``parent``)."""
    A = _along_y(np.asarray(pin, float) - top)
    A[:3, 3] = top
    ob = _object(scene, it, name, "leg", _turned(parts, np.linalg.inv(A)), mats, parent, F @ A)
    ob[WIDE] = float(1.8 * size["d"] if "kind" not in size else size["d"])
    c = ob.constraints.new("STRETCH_TO")
    c.target = target
    c.rest_length = float(np.linalg.norm(np.asarray(pin, float) - top))
    c.volume = "NO_VOLUME"
    c.keep_axis = "SWING_Y"
    return ob


def _shackle(scene, it, name, sh, mats, parent, to):
    """A shackle (its place in ``parent``'s coordinates) that turns about its pin towards ``to``."""
    M = np.eye(4)
    M[:3, 0], M[:3, 2] = sh.axis, sh.up
    M[:3, 1] = np.cross(M[:3, 2], M[:3, 0])
    M[:3, 3] = sh.pin_at
    ob = _object(scene, it, name, "shackle", _turned(HK.both(sh.mesh), np.linalg.inv(M)), mats, parent, M)
    c = ob.constraints.new("LOCKED_TRACK")
    c.target = to
    c.track_axis, c.lock_axis = "TRACK_Z", "LOCK_X"
    return ob


def _lug(scene, it, name, n, sh, mats, parent) -> None:
    """The lug the shackle's pin goes through on a box without eyes (task 0825a): it stands still on the load."""
    if n is not None:
        _object(scene, it, name, "lug", gear_lug.parts(sh.size, gear_lug.place(sh.pin_at, n, sh.axis, sh.size)), mats,
                parent, np.eye(4))


def _at(p) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = p
    return M


def draw(scene, it, lift, got: dict | None, start: dict) -> list:
    """The lift's slings, made at the lift's start (``start``: {crane: its joint values there}): the bodies at rest, the
    hooks over them. Returns the objects."""
    from . import lifting_multi_table as T
    from . import lifting_rig as RG
    remove(it)
    if not got or not got["cranes"]:
        return []
    sm = HK.shackle_mats()
    name = NAME + it.name + " "
    lug = {}
    for b, d in enumerate(got["nodes"], 1):
        w = d.get("wll")
        lug[b] = HK.lug_shackle(0.6 * float(w) if isinstance(w, (int, float)) and w > 0 else 3.0)
    for c in lift.cranes:
        q = got["cranes"].get(c.key)
        if q is None:
            continue
        h, mine = q["held"], q["holds"]
        a = _azimuth(c, start[c.key]) - q["az"]          # the hook block turns with the boom
        R = np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0, 0, 1.0]]) @ h.F[:3, :3]
        under = c.hook(start[c.key]) + np.array([0.0, 0.0, h.plan.drop])       # the hook point at the start
        pins = [R.T @ (np.asarray(lift.holds[i].point, float) - under) for i in mine]
        sizes = [lug[lift.holds[i].body] if lift.holds[i].body in lug else got["holds"][i][3] for i in mine]
        axes = [got["eyes"][hd.body] if hd.body else got["axes"].get(hd.name) for hd in (lift.holds[i] for i in mine)]
        axes = [None if x is None else R.T @ x for x in axes]
        links, bars = LH.upper(h.hook, h.plan, pins)
        links = links + LH.tag_on(h.plan, HK.set_tag(got["holds"][mine[0]][1], len(mine)), pins)
        for k, hd in enumerate(lift.holds[i] for i in mine):
            n = None if hd.body else got["lugs"].get(hd.name)
            if n is not None:
                axes[k] = gear_lug.axis(R.T @ n, bars[k].top - pins[k])
        if links:
            _object(scene, it, name + c.key, "link", links, sm if h.plan.how == "hole" else HK.link_mats(got.get("tag", "")),
                    q["motion"], q["F"])
        shs = [LH.shackle_at(p, b.top, z, x) for p, b, z, x in zip(pins, bars, sizes, axes)]
        own = LH.own_sizes([got["holds"][i][0] for i in mine], [got["holds"][i][1] for i in mine], bars, [x.crown() for x in shs])
        for k, i in enumerate(mine):
            hold = lift.holds[i]
            mat, size, colour, _sh = got["holds"][i]
            sh = shs[k]
            parts = HK.leg_parts(mat, bars[k], sh.crown(), own[k])
            body = T.hang_empty(scene, it, hold.body)
            word = f"{name}{c.key} {hold.name or k + 1}"
            pin = _object(scene, it, word + " pin", "pin", None, None, body, _at(hold.point))
            leg = _leg(scene, it, word, parts, HK.leg_mats(mat, colour), q["motion"], np.asarray(bars[k].top, float),
                       pins[k], q["F"], pin, size)
            sh.pin_at, sh.axis, sh.up = np.asarray(hold.point, float), R @ sh.axis, R @ sh.up
            _shackle(scene, it, word + " shackle", sh, sm, body, leg)
            if not hold.body:
                _lug(scene, it, word + " lug", got["lugs"].get(hold.name), sh, sm, body)
    for i, ln in enumerate(lift.links):                 # from a spreader's bottom padeye down
        (ba, pa), (bb, pb) = ln.top, ln.bottom
        mat, size, colour, own = got["links"][i]
        A = LH.shackle_at(pa, pb, lug.get(ba, own), got["eyes"][ba])
        n = None if bb else got["lugs"].get(ln.name)
        ax = gear_lug.axis(n, np.asarray(pa, float) - pb) if n is not None else \
            got["eyes"][bb] if bb else got["axes"].get(ln.name)
        B = LH.shackle_at(pb, pa, lug.get(bb, own), ax)
        parts = HK.leg_parts(mat, A.crown(), B.crown(), size)
        ea, eb = T.hang_empty(scene, it, ba), T.hang_empty(scene, it, bb)
        word = f"{name}{ln.name or i + 1}"
        pin = _object(scene, it, word + " pin", "pin", None, None, eb, _at(pb))
        leg = _leg(scene, it, word, parts, HK.leg_mats(mat, colour), ea, np.asarray(pa, float), pb, np.eye(4), pin, size)
        _shackle(scene, it, word + " shackle", B, sm, eb, leg)
        if not bb:
            _lug(scene, it, word + " lug", n, B, sm, eb)
        _shackle(scene, it, word + " upper shackle", A, sm, ea, pin)
    from . import lifting_multi as ML
    load = ML._load(scene, it)
    T.hang_empty(scene, it, 0)[OF] = made_for(it, load)
    return objects(it)


# ---------------------------------------------------------------------------------------------------------------------
# the web 3D page: a leg is a line between two parts that move against each other (``web3d_rope``)

@dataclass
class WebLeg:
    ob: object                      # the drawn leg
    points: np.ndarray              # (4, 3) world, now: near its top twice, near its pin twice
    group: np.ndarray               # which of ``on`` holds each point
    on: tuple                       # (the empty its top hangs on, the hang empty of the body its pin is on)
    r: float                        # m


def web_legs(scene) -> list:
    """The legs of the multi-crane lifts the view shows."""
    from . import web3d
    out = []
    for ob in scene.objects:
        if ob.get(KEY) != "leg" or not web3d._visible(ob) or not ob.constraints:
            continue
        c = ob.constraints[0]
        if c.target is None or c.target.parent is None or ob.parent is None:
            continue
        a, b = np.array(ob.matrix_world.translation), np.array(c.target.matrix_world.translation)
        u = (b - a) * 0.02
        out.append(WebLeg(ob, np.array([a, a + u, b - u, b]), np.array([0, 0, 1, 1]), (ob.parent, c.target.parent),
                          0.5 * float(ob.get(WIDE, 0.02))))
    return out
