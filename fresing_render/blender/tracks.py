"""Tracks and belts (task 0079): a chain of CAD links, pads and plates runs round its wheels.

A **track** (``scene.fresing.tracks``, 4 Motion > Tracks and belts) is a closed chain of separate CAD links – each
hinging on two pins one pitch apart – round two or more wheels (sprockets, idlers, support rollers), with parts that
ride on the links (pads, back plates). The owner clicks the wheels, one link and, if he likes, a pad and a plate; the
app finds their copies, reads the chain's pins from the links' round hinge faces and lays the loop round the wheels
(``core/tracks.py`` has the maths). Then:

* **Every link, pad and plate moves round the loop by itself, with no Python per frame.** Each gets a Geometry Nodes
  modifier "FR track" (tree "FR track part") that moves its own geometry: its first hinge goes to the loop's point at
  ``c = Phase + Travel`` (taken round the loop), its second hinge exactly one pitch further along the loop (the
  chord). The loop is a hidden mesh "FR track loop <name>" whose points are the loop sampled every 2 mm of chain, in
  the coordinates of the **carrier** (the first wheel's joint arrow): a track carried by joints (a tensioner's lift
  and tilt) moves with them and costs nothing more. ``Travel`` is a driver on the speed joint (a simple expression,
  no scripts): metres of chain, kept to 0 … loop length, + 2. So the parts' visibility, materials, paint schemes,
  fades, selection and hiding with their subassembly keep working (their objects stay where the CAD file has them).
* **The wheels turn with the chain** one tooth per pitch (``core.tracks.Loop.rate``): their own rotate joint when
  they have one on that axis (coupled to the speed joint if it moves by itself; a coupling of its own that is off by
  more than 0.5 % is reported and kept), else a joint the app makes (tagged ``fr_track``).
* **The speed** is a joint: by default the cable of 4 Motion > Cables and paths that runs nearest the track's runs,
  in the direction that moves the pads on that run with the cable; any slide joint (metres) or a rotate joint of one
  of the track's wheels. Without a cable the app makes a slide joint "Track <name>".
* **Follows** (task 0529, ``FRTrack.drive``): the track can follow another joint the user picks – a turning joint
  (a drive sprocket's motor: metres of chain = angle x radius, the radius of the wheel it turns, else the one typed,
  ``drive_radius``), a cable's joint (its pay-out, the direction read from where the cable passes the loop,
  ``drive_flip``) or any slide joint. Its own speed joint (``joint``) stays and is used again when Follows is
  cleared. ``lead_name`` is the joint the track runs on now.

A track keeps its parts by part ID (model updates: ``after_model_update``) and is left out of the clash check (its
parts are moved by their modifiers, which the check does not see: ``_clash_hook``).
"""

from __future__ import annotations

import contextlib
import json
import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import tracks as T, units_text as ut
from ..core.words import plural
from . import build, chain_make, flex, joints, track_chain

TAG = "fr_track"                    # on a moving part, the loop object and an app-made wheel joint: the track's name
ROLE = "fr_track_role"              # on a moving part: "link" / "rider"; on the loop object: "loop"
MOD = "FR track"
TREE = "FR track part"
RUN_TREE = "FR track run"
GROUND_TREE = "FR track run on ground"      # task 0922a: the same with every pin where the ground puts it
RUN_MOD = "FR track run"            # on a track's run object
LOOP = "FR track loop"              # + the track's name: the hidden table of the loop
RUN = "FR track run"                # + the track's name: its run (one point per part, where it is drawn now)
VERSION = 2                         # of the node trees
BIAS = 2.0                          # Travel = metres of chain (0 … length) + BIAS: never a small number (CLAUDE.md 8)
RATIO_TOL = 0.005                   # a wheel's own coupling this far off is reported
NEAR_CABLE = 0.6                    # m: a cable this close to a run is the track's default speed
NEAR_OFFER = 2.0                    # m: a cable this close to a track with a speed of its own is named (task 0851d)
_STATE = {"inputs": {}, "busy": 0}


class TrackError(RuntimeError):
    """A track cannot be made or changed: the message says why, in plain words."""


# ---------------------------------------------------------------------------
# lookups
# ---------------------------------------------------------------------------

def items(scene):
    return scene.fresing.tracks


def active(scene):
    s = scene.fresing
    return s.tracks[s.tracks_index] if 0 <= s.tracks_index < len(s.tracks) else None


def find(scene, name: str):
    for it in scene.fresing.tracks:
        if it.name == name:
            return it
    return None


def index_of(scene, item) -> int:
    for i, x in enumerate(scene.fresing.tracks):
        if x == item:
            return i
    return -1


def label(item) -> str:
    return item.name or "Track"


def _alive(scene, ob) -> bool:
    return flex._alive(scene, ob)


def _unique(scene, base: str) -> str:
    names = {x.name for x in scene.fresing.tracks}
    name, n = base, 2
    while name in names:
        name, n = f"{base} {n}", n + 1
    return name


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME, "") or ob.name) if ob is not None else ""


def joint_renamed(scene, old: str, new: str) -> None:
    """A joint was renamed (``joints.rename``): the tracks that run on it and the wheels it turns name it by its new
    name (task 0160; before, a model update made a new speed joint at 0 and the wheels stood still). Written without
    the update callbacks: nothing else changed."""
    if not old or old == new:
        return
    for it in scene.fresing.tracks:
        if it.joint == old:
            it["joint"] = new
        if it.drive == old:
            it["drive"] = new
        if it.make.boom == old:                      # task 0868b: the slide that makes a made chain longer
            it.make["boom"] = new
            chain_make.renamed(it, old, new)
        for w in it.wheels:
            if w.joint == old:
                w["joint"] = new


def key_of(item) -> str:
    """What the track's parts, loop and app-made joints are tagged with: fixed when it is made (a renamed track keeps
    its parts)."""
    return item.key or item.name


def _new_key(scene) -> str:
    keys = {key_of(x) for x in scene.fresing.tracks}
    keys.update(j.motion.get(TAG) for j in scene.fresing.joints if j.motion)
    n = 1
    while f"track {n}" in keys:
        n += 1
    return f"track {n}"


def parts_of(scene, item) -> list:
    """The CAD parts the track moves (links, pads, plates)."""
    return [ob for ob in scene.objects if ob.get(TAG) == key_of(item) and ob.get(ROLE) in ("link", "rider")]


def track_parts(scene) -> list:
    """Every part a track moves (any track)."""
    if not len(scene.fresing.tracks):
        return []
    return [ob for ob in scene.objects if ob.get(ROLE) in ("link", "rider") and ob.get(TAG)]


def wheel_parts(scene, item) -> list:
    return [w.part for w in item.wheels if _alive(scene, w.part)]


def loop_object(scene, item):
    ob = item.loop
    return ob if _alive(scene, ob) else None


def _mmu(m: float) -> str:
    """A length in the user's Sizes unit; "12 mm" / "4.5 mm" on the Metric standard (task 0536f)."""
    return ut.mm(m, 0 if abs(m) >= 0.01 else 1)


# ---------------------------------------------------------------------------
# reading parts
# ---------------------------------------------------------------------------

def _np(m) -> np.ndarray:
    return np.array(m, dtype=float)


def _at(m: np.ndarray, p) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    return p @ m[:3, :3].T + m[:3, 3]


def _axes(ob) -> np.ndarray:
    """The part's round-face axes (K, 7: point, unit direction, radius), in its own coordinates."""
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is None or "fr_axes" not in me:
        return np.zeros((0, 7))
    a = np.array(me["fr_axes"], dtype=float).reshape(-1, 7)
    n = np.linalg.norm(a[:, 3:6], axis=1)
    a = a[n > 1e-9]
    a[:, 3:6] /= np.linalg.norm(a[:, 3:6], axis=1, keepdims=True)
    return a


def _centre(ob) -> np.ndarray:
    return np.array([tuple(c) for c in ob.bound_box], dtype=float).mean(axis=0)


def wheel_axis(ob):
    """(a point on the axis, direction, radius) of a wheel in its own coordinates: of its round faces, the axis
    that runs nearest its middle (a sprocket's bore and hub, not a tooth gap); radius = the largest round face on
    that axis (0 when none says). None when it has no round face."""
    a = _axes(ob)
    if not len(a):
        return None
    mid = _centre(ob)
    rel = mid - a[:, :3]
    off = np.linalg.norm(rel - a[:, 3:6] * np.einsum("ij,ij->i", rel, a[:, 3:6])[:, None], axis=1)
    k = int(np.argmin(off + 1e-6 * -a[:, 6]))
    d = a[k, 3:6]
    on = (off <= off[k] + 1e-4) & (np.abs(a[:, 3:6] @ d) > 0.9999)
    r = float(a[on, 6].max()) if on.any() else 0.0
    point = a[k, :3] + d * float((mid - a[k, :3]) @ d)       # level with the wheel's middle
    return point, d, r


def wheel_round(ob) -> bool:
    """Task 0453 (row 13): is the part round all the way about its wheel axis (as cables use ``is_round``)? A click
    through a pulley's hole lands on the plate behind it: it has a round face (the hole) but is no wheel, so
    Add track refuses it with a plain reason."""
    from . import round_parts
    ax = wheel_axis(ob)
    if ax is None:
        return False
    e = round_parts.of(ob.data)                     # task 0761: kept per mesh (the same axis, moved along itself)
    k = int(np.argmin(np.linalg.norm(e.d - ax[1], axis=1) + np.linalg.norm(np.cross(e.axes[:, :3] - ax[0], ax[1]),
                                                                        axis=1)))
    return bool(e.full[k])


def link_hinges(ob, normal=None):
    """A link's two hinge points in its own coordinates: on the two farthest-apart round axes parallel to each other
    (and to ``normal``, the wheels' axis in the link's coordinates, when given), level with the link's middle. None
    when it has no such pair."""
    a = _axes(ob)
    if len(a) < 2:
        return None
    if normal is not None:
        nrm = np.asarray(normal, dtype=float)
        nrm = nrm / np.linalg.norm(nrm)
        a = a[np.abs(a[:, 3:6] @ nrm) > math.cos(math.radians(2.0))]
        if len(a) < 2:
            return None
        d = nrm
    else:
        d = a[0, 3:6]
        a = a[np.abs(a[:, 3:6] @ d) > math.cos(math.radians(2.0))]
    mid = _centre(ob)
    pts = a[:, :3] + np.outer((mid - a[:, :3]) @ d, d)             # each axis level with the middle
    best, pair = 0.0, None
    for i in range(len(pts)):
        dist = np.linalg.norm(pts - pts[i], axis=1)
        j = int(np.argmax(dist))
        if dist[j] > best:
            best, pair = float(dist[j]), (i, j)
    if pair is None or best <= 1e-6:
        return None
    return pts[pair[0]], pts[pair[1]]


def copies(scene, ob, near=None) -> list:
    """The parts of the same kind as ``ob``: the parts of the same name in its subassembly (or one or two levels up
    when it holds fewer than 3), else of the same mesh. ``near`` (centre, reach): only those whose middle lies within
    reach of the centre (world)."""
    taken = {o.name for o in track_parts(scene)} | {o.name for o in flex.flex_parts(scene)}
    name = _name(ob)
    home = build.logical_parent(ob)
    out = []
    for _level in range(3):
        same = [o for o in build.iter_parts(scene) if o.name not in taken and not o.get(build.PROP_EXCLUDED)
                and (o == ob or (_name(o) == name and _under(o, home)))]
        if len(same) < 3:
            same = [o for o in build.iter_parts(scene) if o.name not in taken and (o == ob or (o.data == ob.data
                                                                                              and _under(o, home)))]
        out = same
        if len(out) >= 3 or home is None:
            break
        home = build.logical_parent(home)
    if near is not None:
        centre, reach = near
        memo: dict = {}
        out = [o for o in out if o == ob or np.linalg.norm(_at(flex._cad_world(o, memo), _centre(o)) - centre) <= reach]
    return out


def _under(ob, home) -> bool:
    if home is None:
        return True
    p = build.logical_parent(ob)
    while p is not None:
        if p == home:
            return True
        p = build.logical_parent(p)
    return False


def _wheel_list(wheels: list, chain, memo: dict) -> list:
    """The clicked wheels in the CAD pose (world): part, centre, axis, radius. TrackError in plain words."""
    wl = []
    for ob in wheels:
        if ob == chain:
            raise TrackError(f"'{_name(ob)}' is the chain link: click it as the link, not as a wheel.")
        ax = wheel_axis(ob)
        if ax is None:
            raise TrackError(f"'{_name(ob)}' has no round face: click a sprocket, idler or roller of the track.")
        M = flex._cad_world(ob, memo)
        p, d, r = ax
        scale = float(np.cbrt(abs(np.linalg.det(M[:3, :3])))) or 1.0
        wl.append({"part": ob, "centre": _at(M, p), "axis": T._unit(M[:3, :3] @ d), "radius": r * scale})
    return wl


def _no_link(chain, why: str) -> "TrackError":
    """The refusal of a click that is not a link (task 0851d: it names what was clicked and what was wanted)."""
    e = TrackError(f"'{_name(chain)}' is no link: {why}. Click one link of the chain.")
    e.short = why
    return e


def _links(scene, wl: list, chain, memo: dict):
    """(every part like the clicked link, their hinges, those that hinge together with it, the wheels' middle,
    the reach searched). TrackError (with ``short``) when the click was on no link."""
    n = wl[0]["axis"]
    centre = np.mean([w["centre"] for w in wl], axis=0)
    span = max(float(np.linalg.norm(w["centre"] - centre)) for w in wl)
    MC = flex._cad_world(chain, memo)
    h = link_hinges(chain, np.linalg.inv(MC[:3, :3]) @ n)
    if h is None:
        raise _no_link(chain, "it has no two hinge pins or holes parallel to the wheels' axes")
    pitch = float(np.linalg.norm(MC[:3, :3] @ (h[1] - h[0])))
    reach = span + 4.0 * max(w["radius"] for w in wl) + 4.0 * pitch
    hinges, kept = [], []
    for o in copies(scene, chain, (centre, reach)):
        M = flex._cad_world(o, memo)
        hh = link_hinges(o, np.linalg.inv(M[:3, :3]) @ n)
        if hh is None:
            continue
        hinges.append([_at(M, hh[0]), _at(M, hh[1])])
        kept.append(o)
    if chain not in kept:
        raise _no_link(chain, "no parts like it are links")
    if len(kept) < 3:
        raise _no_link(chain, "only one part like it" if len(kept) == 1 else f"only {len(kept)} parts like it")
    sel = T.loop_of(hinges, next(i for i, o in enumerate(kept) if o == chain))
    if len(sel) < 3:
        raise _no_link(chain, f"the {len(kept)} parts like it do not hinge together")
    return kept, hinges, sel, centre, reach


def links_of_click(scene, wheels: list, chain) -> list:
    """The links a click on ``chain`` would take, between these wheels (the picker's hover text): their names.
    TrackError, with ``short`` for the hover, when it is no link."""
    memo: dict = {}
    wl = _wheel_list(wheels, chain, memo)
    kept, hinges, sel, _c, _r = _links(scene, wl, chain, memo)
    try:
        T.chain_of([hinges[i] for i in sel])
    except T.TrackError as exc:
        e = TrackError(str(exc))
        e.short = str(exc)
        raise e from exc
    return [kept[i].name for i in sel]


def _read(scene, wheels: list, chain, riders) -> dict:
    """Everything the loop needs, in the CAD pose (world): wheels, the chain, every part's place."""
    memo: dict = {}
    if chain is None or chain.type != "MESH":
        raise TrackError("Click one link of the chain (a part with its two hinge pins or holes).")
    wl = _wheel_list([ob for ob, _hit in wheels], chain, memo)
    if len(wl) < 2:
        raise TrackError("A track runs round at least 2 wheels: click them round the loop.")
    if len({w["part"].name for w in wl}) < len(wl):
        raise TrackError("A wheel was clicked twice: click each wheel once.")
    taken = {o.name: o.get(TAG) for o in track_parts(scene)}
    for ob in [chain] + [w for w, _h in wheels] + [r for r in riders or () if r is not None]:
        if ob.name in taken:
            other = next((t for t in scene.fresing.tracks if key_of(t) == taken[ob.name]), None)
            raise TrackError(f"'{_name(ob)}' runs in track '{label(other) if other else '?'}' already: remove that "
                             "track first, or click the parts of another chain.")
    n = wl[0]["axis"]
    kept, hinges, sel, centre, reach = _links(scene, wl, chain, memo)
    kept = [kept[i] for i in sel]
    try:
        ch = T.chain_of([hinges[i] for i in sel])
        loop = T.fit(ch, [w["centre"] for w in wl], [w["axis"] for w in wl], [_name(w["part"]) for w in wl])
    except T.TrackError as exc:
        raise TrackError(str(exc)) from exc
    # each link's first hinge (along the loop) is pin i of its pair
    link_rows = []
    hz = np.asarray([hinges[i] for i in sel])
    for li, o in enumerate(kept):
        a, b = ch.link_pins[li]
        link_rows.append({"part": o, "pin": int(a)})
    c_pins, _d = loop.locate(ch.pins)
    del hz
    # riders: their copies, each on its nearest link
    rider_rows = []
    taken = {o.name for o in kept} | {w["part"].name for w in wl}
    link_mid = np.array([0.5 * (ch.pins[r["pin"]] + ch.pins[(r["pin"] + 1) % len(ch.pins)]) for r in link_rows])
    for rider in riders or ():
        if rider is None or rider.name in taken:
            continue
        group = [o for o in copies(scene, rider, (centre, reach)) if o.name not in taken]
        for o in group:
            m = _at(flex._cad_world(o, memo), _centre(o))
            k = int(np.argmin(np.linalg.norm(link_mid - m, axis=1)))
            rider_rows.append({"part": o, "pin": link_rows[k]["pin"]})
            taken.add(o.name)
    return {"wheels": wl, "chain": ch, "loop": loop, "links": link_rows, "riders": rider_rows, "c_pins": c_pins,
            "memo": memo, "n": loop.n}


# ---------------------------------------------------------------------------
# the node trees: one "run" per track works out every part's place at once; each part picks up its own
# ---------------------------------------------------------------------------

def _math(b, op, x, y=None):
    n = b.new("ShaderNodeMath", operation=op)
    for k, v in enumerate((x, y)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            b.link(v, n.inputs[k])
    return n.outputs[0]


def _imath(b, op, x, y):
    n = b.new("FunctionNodeIntegerMath", operation=op)
    for k, v in enumerate((x, y)):
        if isinstance(v, int):
            n.inputs[k].default_value = v
        else:
            b.link(v, n.inputs[k])
    return n.outputs[0]


def _attr(b, name: str, kind: str):
    n = b.new("GeometryNodeInputNamedAttribute", data_type=kind)
    n.inputs["Name"].default_value = name
    return flex._sock(n.outputs, "Attribute")


def _sample(b, geometry, index, value, kind: str):
    s = b.new("GeometryNodeSampleIndex", data_type=kind, domain="POINT")
    b.link(geometry, s.inputs["Geometry"])
    b.link(index, s.inputs["Index"])
    b.link(value, flex._sock(s.inputs, "Value"))
    return flex._sock(s.outputs, "Value")


def _build_run(ng, ground: bool = False) -> None:
    """On the run object's points (one per part, ``fr_c0`` its phase, ``fr_local`` its local matrix): ``fr_m`` = the
    world matrix the part is drawn with now: carrier · F(c) · local, c = floored_mod(Travel - BIAS + c0, Length), F
    from the table (linear between its two samples round c). All parts of a track in one go (fields). ``ground`` (task
    0922a): each pin stands where the ground under it puts it (``track_chain``), and the link goes from its pin to the next."""
    b = chain_make._B(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    c = _math(b, "FLOORED_MODULO", _math(b, "ADD", _math(b, "SUBTRACT", gin.outputs["Travel"], BIAS),
                                         _attr(b, "fr_c0", "FLOAT")), gin.outputs["Length"])
    f = _math(b, "MULTIPLY", _math(b, "DIVIDE", c, gin.outputs["Length"]), gin.outputs["Count"])
    fl = _math(b, "FLOOR", f)
    t = _math(b, "SUBTRACT", f, fl)
    i0f = b.new("FunctionNodeFloatToInt", rounding_mode="FLOOR")
    b.link(fl, i0f.inputs[0])
    i0 = _imath(b, "FLOORED_MODULO", i0f.outputs[0], gin.outputs["Count"])
    i1 = _imath(b, "FLOORED_MODULO", _imath(b, "ADD", i0, 1), gin.outputs["Count"])
    table = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(gin.outputs["Table"], table.inputs["Object"])
    geo = table.outputs["Geometry"]

    def mixed(value):
        mix = b.new("ShaderNodeMix", data_type="VECTOR", clamp_factor=False)
        b.link(t, mix.inputs["Factor"])
        b.link(_sample(b, geo, i0, value(), "FLOAT_VECTOR"), flex._sock(mix.inputs, "A"))
        b.link(_sample(b, geo, i1, value(), "FLOAT_VECTOR"), flex._sock(mix.inputs, "B"))
        return flex._sock(mix.outputs, "Result")

    place = b.new("FunctionNodeCombineTransform")
    pin, along = mixed(lambda: b.new("GeometryNodeInputPosition").outputs[0]), mixed(lambda: _attr(b, "fr_x", "FLOAT_VECTOR"))
    if ground:
        G = gin.outputs
        nr = b.f("DIVIDE", b.f("SUBTRACT", _attr(b, "fr_c0", "FLOAT"), G["Start"]), G["Step"])
        d0, d1 = track_chain.offsets(b, G, b.floor(b.f("ADD", nr, 0.5)))
        pin = b.v("ADD", pin, d0)
        along = b.v("ADD", b.v("SCALE", along, G["Step"]), b.v("SUBTRACT", d1, d0))
    b.link(pin, place.inputs["Translation"])
    b.link(flex._rotation(b, along,
                          mixed(lambda: _attr(b, "fr_z", "FLOAT_VECTOR"))), place.inputs["Rotation"])
    carrier = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(gin.outputs["Carrier"], carrier.inputs["Object"])
    m1 = b.new("FunctionNodeMatrixMultiply")
    b.link(place.outputs[0], m1.inputs[0])
    b.link(_attr(b, "fr_local", "FLOAT4X4"), m1.inputs[1])
    m2 = b.new("FunctionNodeMatrixMultiply")
    b.link(carrier.outputs["Transform"], m2.inputs[0])
    b.link(m1.outputs[0], m2.inputs[1])
    store = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT4X4", domain="POINT")
    store.inputs["Name"].default_value = "fr_m"
    b.link(gin.outputs["Geometry"], store.inputs["Geometry"])
    b.link(m2.outputs[0], flex._sock(store.inputs, "Value"))
    b.link(store.outputs[0], gout.inputs[0])


def _build_part(ng) -> None:
    """A part's own geometry moved to where its point of the run says: inverse(own world) · fr_m[Index]."""
    b = flex._Nodes(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    run = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(gin.outputs["Run"], run.inputs["Object"])
    W = _sample(b, run.outputs["Geometry"], gin.outputs["Index"], _attr(b, "fr_m", "FLOAT4X4"), "FLOAT4X4")
    m = b.new("FunctionNodeMatrixMultiply")
    b.link(flex._to_own_space(b), m.inputs[0])
    b.link(W, m.inputs[1])
    b.link(flex._move(b, gin.outputs["Geometry"], m.outputs[0]), gout.inputs[0])


TREES = {"run": (RUN_TREE, (("Table", "NodeSocketObject"), ("Carrier", "NodeSocketObject"),
                            ("Length", "NodeSocketFloat"), ("Count", "NodeSocketInt"), ("Travel", "NodeSocketFloat")),
                 _build_run),
         "ground": (GROUND_TREE, (("Table", "NodeSocketObject"), ("Carrier", "NodeSocketObject"),
                                  ("Length", "NodeSocketFloat"), ("Count", "NodeSocketInt"), ("Travel", "NodeSocketFloat"),
                                  *track_chain.INPUTS), lambda ng: _build_run(ng, True)),
         "part": (TREE, (("Run", "NodeSocketObject"), ("Index", "NodeSocketInt")), _build_part)}


def _tree(which: str = "part"):
    name, inputs, builder = TREES[which]
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get(TAG) == VERSION:
        return ng
    if ng is not None:
        ng.name = name + " old"
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng[TAG] = VERSION
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for label_, kind_ in inputs:
        ng.interface.new_socket(label_, in_out="INPUT", socket_type=kind_)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    builder(ng)
    _STATE["inputs"].pop(name, None)
    return ng


def _inputs(ng) -> dict:
    out = _STATE["inputs"].get(ng.name)
    if out is None:
        out = {s.name: s.identifier for s in ng.interface.items_tree
               if getattr(s, "item_type", "SOCKET") == "SOCKET" and s.in_out == "INPUT"}
        _STATE["inputs"][ng.name] = out
    return out


def _drop_unused_tree() -> None:
    for name in (TREE, TREE + " old", RUN_TREE, RUN_TREE + " old", GROUND_TREE, GROUND_TREE + " old"):
        ng = bpy.data.node_groups.get(name)
        if ng is not None and ng.users == 0:
            bpy.data.node_groups.remove(ng)


# ---------------------------------------------------------------------------
# the loop table and the run
# ---------------------------------------------------------------------------

def _loop_mesh(name: str, A: np.ndarray, X: np.ndarray, Z: np.ndarray):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(A))
    me.vertices.foreach_set("co", A.astype(np.float32).reshape(-1))
    for attr, vals in (("fr_x", X), ("fr_z", Z)):
        at = me.attributes.new(attr, "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", vals.astype(np.float32).reshape(-1))
    me[TAG] = True
    me.update()
    return me


def _run_mesh(name: str, rows: list):
    """One point per part (in ``rows`` order): its phase and its local matrix (Blender keeps a 4 x 4 attribute
    column by column)."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(rows))
    c0 = me.attributes.new("fr_c0", "FLOAT", "POINT")
    c0.data.foreach_set("value", np.array([r["c0"] for r in rows], dtype=np.float32))
    loc = me.attributes.new("fr_local", "FLOAT4X4", "POINT")
    m = np.array([np.array(r["local"]).reshape(4, 4).T.reshape(-1) for r in rows], dtype=np.float32)
    loc.data.foreach_set("value", m.reshape(-1))
    me[TAG] = True
    me.update()
    return me


def _made_object(scene, item, role: str, me, hidden: bool):
    """The track's table ("loop", hidden) or run ("run": points only, so it draws nothing but is worked out)."""
    name = f"{LOOP if role == 'loop' else RUN} {label(item)}"
    ob = getattr(item, role)
    if ob is not None and not _alive(scene, ob):
        ob = None
    if ob is None:
        ob = bpy.data.objects.new(name, me)
        ob[TAG] = key_of(item)
        ob[ROLE] = role
        ob[build.PROP_KIND] = "track"
        flex._collection(scene).objects.link(ob)
        ob.hide_select = True
        if hidden:
            ob.hide_viewport = ob.hide_render = True
    else:
        old = ob.data
        ob.data = me
        if old is not None and old.users == 0:
            bpy.data.meshes.remove(old)
    with flex._quiet(item):
        setattr(item, role, ob)
    return ob


def _set_loop(scene, item, A, X, Z):
    return _made_object(scene, item, "loop", _loop_mesh(f"{LOOP} {label(item)}", A, X, Z), True)


def _set_run(scene, item, rows: list, count: int):
    ob = _made_object(scene, item, "run", _run_mesh(f"{RUN} {label(item)}", rows), False)
    tree = _tree("run")
    ins = _inputs(tree)
    mod = ob.modifiers.get(RUN_MOD)
    if mod is None or mod.type != "NODES":
        mod = ob.modifiers.new(RUN_MOD, "NODES")
    if mod.node_group != tree:
        mod.node_group = tree
    flex._put(mod, ins["Table"], item.loop)
    flex._put(mod, ins["Carrier"], item.carrier)
    flex._put(mod, ins["Length"], float(item.length))
    flex._put(mod, ins["Count"], int(count))
    if ob.animation_data is None or not ob.animation_data.drivers:
        flex._put(mod, ins["Travel"], BIAS)
    return ob


def _remove_loop(scene, item) -> None:
    track_chain.forget(scene, item)
    if chain_make.is_made(item):
        chain_make.undraw(scene, item)
    for role in ("run", "loop"):
        ob = getattr(item, role)
        if ob is not None:
            try:
                me = ob.data
                bpy.data.objects.remove(ob)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)
            except ReferenceError:
                pass
        with flex._quiet(item):
            setattr(item, role, None)
    if chain_make.is_made(item):
        chain_make.drop_unused_trees()


# ---------------------------------------------------------------------------
# set-up: wheels' joints, the loop, every part's modifier
# ---------------------------------------------------------------------------

def _own_joint(scene, part, centre, axis, radius, memo):
    from . import paths
    return paths._own_joint(scene, part, centre, axis, max(radius, 0.01), memo, paths._joint_names(scene))


def _make_wheel_joints(scene, item, geo: dict) -> None:
    """Each wheel's rotate joint: its own on its axis, else a new one (inside a batch: one CAD pose)."""
    memo = geo["memo"]
    for k, w in enumerate(geo["wheels"]):
        row = item.wheels[k]
        own = _own_joint(scene, w["part"], w["centre"], w["axis"], w["radius"], memo)
        j = joints.find(scene, own) if own else None
        if j is not None and j.motion is not None and any(
                j.motion.name in flex._movers(o["part"]) for o in geo["wheels"] if o is not w):
            own = ""                            # task 0868b: a boom that tilts about the wheel's shaft turns them all
        if own:
            mine = j is not None and j.motion is not None and j.motion.get(TAG) == key_of(item)
            with flex._quiet(row):
                row.joint, row.made_joint = own, mine           # (one it made before a model update is still its own)
                row.coupled = row.coupled or mine
            continue
        try:
            j = joints.create(scene, "ROTATE", [w["part"]], Vector(w["centre"]), Vector(w["axis"]))
        except RuntimeError as exc:
            with flex._quiet(row):
                row.note = f"it cannot turn: {exc}"
            continue
        j.motion[TAG] = key_of(item)
        with flex._quiet(row):
            row.joint, row.made_joint, row.coupled = j.name, True, True
        memo.clear()


def _axis_sign(scene, item, j) -> float:
    """+1 when joint ``j`` turns about the loop's normal, -1 about the other way (read in the carrier's coordinates,
    so in any pose)."""
    if j is None or j.frame is None or not _alive(scene, item.carrier):
        return 1.0
    rel = np.linalg.inv(_np(joints.world_of(scene, item.carrier))) @ _np(joints.world_of(scene, j.frame))
    return 1.0 if float(T._unit(rel[:3, 2]) @ np.array(item.normal)) >= 0.0 else -1.0


def _carrier(scene, item):
    """The first wheel's joint arrow (it moves with what carries the wheels, but does not turn)."""
    for w in item.wheels:
        j = joints.find(scene, w.joint) if w.joint else None
        if j is not None and j.frame is not None:
            return j.frame
    return None


def _check_carrier(scene, item) -> None:
    frames = [joints.find(scene, w.joint).frame for w in item.wheels
              if w.joint and joints.find(scene, w.joint) is not None]
    if len(frames) < 2:
        return
    ref = flex._movers(frames[0])
    for w, f in zip(item.wheels[1:], frames[1:]):
        if flex._movers(f) != ref:
            raise TrackError(f"'{w.name}' moves against '{item.wheels[0].name}' (another joint carries it): a track "
                             "whose wheels move against each other (a tension idler on a joint) is not done yet.")


def add(scene, wheels, chain, riders=(), joint: str = "", name: str = "", key: str = "", grip: bool = True):
    """A new track. ``wheels``: the wheel parts round the loop (or (part, hit point) pairs), at least 2; ``chain``:
    one link; ``riders``: one pad, one plate … (their copies ride along). ``joint``: its speed ('' = the nearest
    cable's, else a new slide joint). ``grip``: when its pads face another track's across a cable, the cable gets a
    grip (task 0532c, ``grips.track_added``). Raises TrackError in plain words and leaves nothing behind then."""
    s = scene.fresing
    pairs = [(w if isinstance(w, tuple) else (w, None)) for w in wheels]
    if joint:
        j = joints.find(scene, joint)
        if j is None:
            raise TrackError(f"There is no joint called '{joint}'.")
    geo = _read(scene, pairs, chain, riders)
    key = key if key and key not in {key_of(x) for x in s.tracks} else _new_key(scene)
    item = s.tracks.add()
    with flex._quiet(item):
        item.key = key
        item.name = _unique(scene, name or _default_name(chain))
        item.chain_uid = str(chain.get(build.PROP_UID, ""))
        item.rider_uids = "\n".join(str(r.get(build.PROP_UID, "")) for r in riders or () if r is not None)
    s.tracks_index = len(s.tracks) - 1
    seen: dict = {}
    for w in geo["wheels"]:
        row = item.wheels.add()
        base = _name(w["part"])
        seen[base] = seen.get(base, 0) + 1
        with flex._quiet(row):
            row.name = base if seen[base] == 1 else f"{base} {seen[base]}"       # two support rollers told apart
            row.part = w["part"]
            row.part_uid = str(w["part"].get(build.PROP_UID, ""))
    try:
        notes = _setup(scene, item, geo, joint)
    except Exception:
        remove(scene, len(s.tracks) - 1)
        raise
    item = s.tracks[len(s.tracks) - 1]
    if grip and len(s.tracks) >= 2:                 # (task 0532c: a tensioner's second track grips the cable)
        from . import grips
        key = key_of(item)
        notes += grips.track_added(scene, item)
        item = next(t for t in s.tracks if key_of(t) == key)
    near = own_speed_beside(scene, item)             # (after the grip: a gripped track runs with the cable)
    if near is not None:
        notes.insert(0, f"Grips no cable: nearest one, '{_cable_label(near[0])}', is {ut.mm(near[1], 0)} away. "
                     "'Follow this cable' in the panel makes it run with it")
    with flex._quiet(item):
        item.notes = "\n".join(notes)
    return item


def _default_name(chain) -> str:
    home = build.logical_parent(chain)
    base = _name(home) if home is not None and home.get(build.PROP_KIND) == "assembly" else "Track"
    return base.replace(".ASM", "").strip().title() or "Track"


def _setup(scene, item, geo: dict, joint: str = "") -> list[str]:
    """Wheels' joints, the speed, the loop, the parts' modifiers and drivers. Returns notes."""
    notes = []
    loop, ch = geo["loop"], geo["chain"]
    # task 0532a: the CAD pose of the wheels' chains only (the whole model's when one is not in it)
    with joints._batch(scene, objs=[w["part"] for w in geo["wheels"]]):
        _make_wheel_joints(scene, item, geo)
        carrier = _carrier(scene, item)
        if carrier is None:
            raise TrackError("None of the wheels could get a joint to turn on, so the track has nothing to run on.")
        Cw = _np(joints.world_of(scene, carrier))
        data = _parts_data(scene, item, geo, Cw)
    item = find(scene, item.name)
    _check_carrier(scene, item)
    # wheels: radius, side, rate (rad about the loop's normal per metre of chain)
    for k, wf in enumerate(loop.wheels):
        row = item.wheels[wf.index]
        w = geo["wheels"][wf.index]
        rate = loop.rate(k, w["radius"])
        with flex._quiet(row):
            row.radius, row.side, row.wrapped, row.rate = float(wf.radius), int(wf.side), bool(wf.wrapped), rate
            row.wrap = float(wf.wrap)
    note = T.length_note(loop, len(geo["links"]))
    if note:
        notes.append(note)
    with flex._quiet(item):
        item.pitch = float(ch.pitch)
        item.links = len(geo["links"])
        item.parts = len(geo["links"]) + len(geo["riders"])
        item.length = float(loop.length)
        item.chain_length = float(len(geo["links"]) * ch.pitch)
        item.normal = tuple(float(v) for v in T._unit(np.linalg.inv(Cw)[:3, :3] @ loop.n))   # carrier coordinates
        item.carrier = carrier
        item.data = json.dumps(data["rows"])
    # the speed
    if not joint:
        joint, sign, why = _default_speed(scene, loop)
        if joint:
            notes.append(why)
        else:
            joint = _new_speed_joint(scene, item).name
            sign = 1.0
            with flex._quiet(item):
                item.made_joint = True
            notes.append(f"No cable runs through it: it got its own speed joint '{joint}' (metres of chain). Pick "
                         "a cable's joint as its speed in the panel, or give it a Run motor step")
        with flex._quiet(item):
            item.flip = -1.0 if sign < 0.0 else 1.0
    with flex._quiet(item):
        item.joint = joint
    _set_loop(scene, item, data["A"], data["X"], data["Z"])
    _attach(scene, item, data)                        # (the run object and every part's modifier)
    notes += couple(scene, item)
    _write_drivers(scene, item)
    return notes


def _parts_data(scene, item, geo: dict, Cw: np.ndarray) -> dict:
    """The loop table and every part's phase and local matrix, in the carrier's coordinates (CAD pose)."""
    loop = geo["loop"]
    Ci = np.linalg.inv(Cw)
    A, X, Z, m = loop.table()
    Ac = _at(Ci, A)
    R = Ci[:3, :3]
    Xc = X @ R.T
    Zc = Z @ R.T
    Xc /= np.linalg.norm(Xc, axis=1, keepdims=True)
    Zc /= np.linalg.norm(Zc, axis=1, keepdims=True)
    c_pins = geo["c_pins"]
    memo = {}
    rows = []
    frames = {}
    for kind, group in (("link", geo["links"]), ("rider", geo["riders"])):
        for r in group:
            ob = r["part"]
            c0 = float(c_pins[r["pin"]])
            F = frames.get(r["pin"])
            if F is None:
                Fw = loop.matrices([c0])[0]
                F = Ci @ Fw
                F[:3, :3] /= np.linalg.norm(F[:3, :3], axis=0, keepdims=True)
                frames[r["pin"]] = F
            local = np.linalg.inv(F) @ Ci @ flex._cad_world(ob, memo)
            rows.append({"name": ob.name, "uid": str(ob.get(build.PROP_UID, "")), "kind": kind, "c0": c0,
                         "local": [float(v) for v in local.reshape(-1)]})
    return {"A": Ac, "X": Xc, "Z": Zc, "M": m, "rows": rows}


def _attach(scene, item, data: dict) -> None:
    """The run object, then each part's modifier "FR track" pointing at its point of the run."""
    run = _set_run(scene, item, data["rows"], data["M"])
    tree = _tree("part")
    ins = _inputs(tree)
    for k, r in enumerate(data["rows"]):
        ob = bpy.data.objects.get(r["name"])
        if ob is None:
            continue
        ob[TAG] = key_of(item)
        ob[ROLE] = r["kind"]
        mod = ob.modifiers.get(MOD)
        if mod is None or mod.type != "NODES":
            mod = ob.modifiers.new(MOD, "NODES")
        if mod.node_group != tree:
            mod.node_group = tree
        flex._put(mod, ins["Run"], run)
        flex._put(mod, ins["Index"], k)
        mod.show_viewport = mod.show_render = bool(item.enabled)


def _strip(ob) -> None:
    try:
        mod = ob.modifiers.get(MOD)
        if mod is not None:
            ad = ob.animation_data
            if ad is not None:
                for fc in list(ad.drivers):
                    if fc.data_path.startswith(f'modifiers["{MOD}"]'):
                        ad.drivers.remove(fc)
            ob.modifiers.remove(mod)
        for key in (TAG, ROLE):
            if key in ob:
                del ob[key]
    except ReferenceError:
        pass


# ---------------------------------------------------------------------------
# the speed: which joint, how many metres of chain per unit of it
# ---------------------------------------------------------------------------

def _new_speed_joint(scene, item):
    roots = build.model_roots(scene)
    if not roots:
        raise TrackError("There is no model yet: import one first (1 Import).")
    base = roots[0]
    jname = joints.unique_name(scene, f"{label(item)} speed" if chain_make.is_made(item) else f"Track {label(item)}")
    with joints._batch(scene, objs=[base]):
        w = joints.world_of(scene, base)
        j = joints.create(scene, "SLIDE", [], w.translation.copy(),
                          (w.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized(), name=jname, base=base,
                          allow_empty=True)
        j.motion[TAG] = key_of(item)
        jname = j.name
    j = joints.find(scene, jname)
    if j.use_limits:
        j.use_limits = False
    joints.apply_limits(j, joints._model_size(scene))
    return j


def _default_speed(scene, loop) -> tuple:
    """(the joint of the cable that runs nearest one of the loop's runs, the direction sign, a note) or ('', 1, '')."""
    from . import paths
    best = None
    runs = loop.runs()
    if not runs:
        return "", 1.0, ""
    for it in paths.items(scene):
        if not it.enabled or not it.joint or joints.find(scene, it.joint) is None:
            continue
        try:
            pts = paths.shape_now(scene, it)
        except Exception:                                  # noqa: BLE001 - a cable that cannot be read is no candidate
            continue
        if len(pts) < 2:
            continue
        pts = _dense(np.asarray(pts, dtype=float), 0.02)
        for a, b, c_start in runs:
            seg = b - a
            L2 = float(seg @ seg)
            if L2 <= 0.0:
                continue
            t = np.clip(((pts - a) @ seg) / L2, 0.0, 1.0)
            d = np.linalg.norm(pts - (a + np.outer(t, seg)), axis=1)
            k = int(np.argmin(d))
            if d[k] > NEAR_CABLE or not (0.0 < t[k] < 1.0):
                continue
            if best is None or d[k] < best[0]:
                k2 = min(k + 1, len(pts) - 1)
                k1 = max(k2 - 1, 0)
                cdir = T._unit(pts[k2] - pts[k1]) * (-1.0 if it.reverse else 1.0)
                sign = 1.0 if float(cdir @ T._unit(seg)) >= 0.0 else -1.0
                best = (float(d[k]), it, sign)
    if best is None:
        return "", 1.0, ""
    _d, it, sign = best
    return it.joint, sign, f"Its speed: cable '{paths.label(it)}' (joint '{it.joint}'), the pads on the run it " \
        "passes move with it"


def _dense(pts: np.ndarray, step: float) -> np.ndarray:
    """A polyline with extra points so that no piece is longer than ``step`` (same shape, same order)."""
    out = [pts[:1]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(float(np.linalg.norm(b - a)) / step)))
        t = (np.arange(1, n + 1) / n)[:, None]
        out.append(a + t * (b - a))
    return np.concatenate(out)


def nearest_cable(scene, item):
    """(the cable that runs nearest the track, the gap in metres between its surface and the pads) or None
    (task 0851d): only a cable with a joint, within ``NEAR_OFFER``."""
    from . import paths
    if loop_object(scene, item) is None or not _alive(scene, item.carrier):
        return None
    A, _X, _Z = table_of(scene, item)
    C = _np(flex._world(item.carrier))
    loop = (A @ C[:3, :3].T + C[:3, 3])[::10]                  # (the table has a point every 2 mm)
    pads = pad_height(scene, item)
    best = None
    for it in paths.items(scene):
        if not it.enabled or not it.joint or joints.find(scene, it.joint) is None:
            continue
        try:
            pts = np.asarray(paths.shape_now(scene, it), dtype=float)
        except Exception:                                      # noqa: BLE001 - a cable that cannot be read is none
            continue
        if len(pts) < 2:
            continue
        pts = _dense(pts, 0.02)
        d = min(float(np.linalg.norm(pts - p, axis=1).min()) for p in loop)
        gap = max(0.0, d - pads - 0.5 * float(it.diameter))
        if best is None or gap < best[1]:
            best = (it, gap)
    return best if best is not None and best[1] <= NEAR_OFFER else None


def own_speed_beside(scene, item):
    """``nearest_cable`` for a track that runs on a speed joint of its own, else None."""
    from . import paths
    if not item.made_joint or item.drive or any(c.joint == item.joint for c in paths.items(scene)):
        return None
    return nearest_cable(scene, item)


def lead_name(item) -> str:
    """The joint the track runs on now: the one it follows (task 0529), else its own speed joint."""
    return item.drive or item.joint


def _cable_label(cable) -> str:
    from . import paths
    return paths.label(cable)


def drive_wheel(item, j):
    """The wheel of this track that joint ``j`` turns (its own joint), or None."""
    return next((w for w in item.wheels if j is not None and w.joint == j.name and w.rate != 0.0), None)


def _metres_per(scene, item, j) -> tuple:
    """(metres of chain per unit of joint ``j``'s own value, a reason when it cannot). A slide joint: 1 (its direction:
    "Runs the other way" and, for the track's own default cable or a followed cable, the way it passes the loop). A
    rotate joint of one of its wheels: 1 / the wheel's rate, the way that wheel turns. Another rotate joint: its radius
    (``drive_radius``), the way the joint turns about the loop's normal."""
    rev = -1.0 if item.reverse else 1.0
    if j.kind == "SLIDE":
        flip = (item.drive_flip or 1.0) if item.drive and j.name == item.drive else (item.flip or 1.0)
        return rev * flip, ""
    w = drive_wheel(item, j)
    if w is not None:                  # a wheel's own turn: the chain runs the way that wheel turns (no reverse)
        return _axis_sign(scene, item, j) / float(w.rate), ""
    if item.drive and j.name == item.drive and item.drive_radius > 0.0:
        return rev * _axis_sign(scene, item, j) * float(item.drive_radius), ""
    if item.drive and j.name == item.drive:
        return 0.0, f"'{j.name}' turns none of its wheels: type the radius of its sprocket"
    return 0.0, f"'{j.name}' turns none of its wheels: pick a slide joint or a wheel's joint"


def speed_map(scene, item):
    """(top joint, K, C): metres of chain the track has run = K x top's value + C (None when it has no usable
    speed joint), and a reason when not."""
    name = lead_name(item)
    j = joints.find(scene, name) if name else None
    if j is None or j.motion is None:
        if item.drive:
            return None, 1.0, 0.0, f"the joint it follows, '{item.drive}', is gone"
        return None, 1.0, 0.0, f"its speed joint '{item.joint}' is gone" if item.joint else "it has no speed joint"
    top, k, c = joints.chain_affine(scene, j)
    if top is None or top.motion is None:
        return None, 1.0, 0.0, f"'{j.name}' follows by a table, a curve, two joints or a stop: pick a joint with a plain speed"
    g, why = _metres_per(scene, item, j)
    if why:
        return None, 1.0, 0.0, why
    return top, g * k, g * c, ""


def wheel_ratio(scene, item, w) -> float:
    """The ratio (as typed in the joints panel) a wheel's joint follows the track's speed joint with: ° per mm for
    a slide speed joint, turns per turn for a rotate one. 0.0 when it cannot."""
    j = joints.find(scene, w.joint) if w.joint else None
    name = lead_name(item)
    lead = joints.find(scene, name) if name else None
    if j is None or lead is None or j.frame is None or w.rate == 0.0:
        return 0.0
    s_w = _axis_sign(scene, item, j)
    g, why = _metres_per(scene, item, lead)            # metres of chain per unit of the lead (m, or rad)
    if why or g == 0.0:
        return 0.0
    if lead.kind == "SLIDE":
        return math.degrees(g * w.rate * s_w) / 1000.0
    return w.rate * s_w * g


def couple(scene, item) -> list[str]:
    """The wheels' joints follow the speed joint at their ratios (the ones the app made or coupled; a wheel joint that
    moves by itself is coupled; one that follows the speed joint at another ratio is reported and kept)."""
    notes = []
    lname = lead_name(item)
    lead = joints.find(scene, lname) if lname else None
    todo = []
    for w in item.wheels:
        j = joints.find(scene, w.joint) if w.joint else None
        if j is None:
            continue
        if lead is not None and j.name == lead.name:      # this wheel drives the track now: it moves by itself
            if j.follows and (w.coupled or w.made_joint):
                todo.append((j.name, "", None))
            continue
        ratio = wheel_ratio(scene, item, w)
        with flex._quiet(w):
            w.ratio = ratio
        want = bool(item.enabled and lead is not None and ratio != 0.0)
        if not want:
            if (w.coupled or w.made_joint) and j.follows in (item.joint, item.drive):
                todo.append((j.name, "", None))
            continue
        if j.follows == lname and not j.couple_table:
            if abs(j.couple_ratio - ratio) <= RATIO_TOL * abs(ratio):
                continue
            if not (w.coupled or w.made_joint):
                text = (f"'{w.name}' follows '{lname}' at {j.couple_ratio:.5g} by its own coupling, the chain "
                        f"needs {ratio:.5g}: kept (its teeth will drift through the links)")
                with flex._quiet(w):
                    w.note = text
                notes.append(text)
                continue
            todo.append((j.name, lname, ratio))
        elif j.follows and not (w.coupled or w.made_joint):
            text = f"'{w.name}' follows '{j.follows}' by its own coupling: kept"
            with flex._quiet(w):
                w.note = text
            notes.append(text)
        else:
            todo.append((j.name, lname, ratio))
            with flex._quiet(w):
                w.coupled = True
    # task 0532a: one scene update for all the wheels (each ``set_follows`` alone updates the whole scene: 0.85 s
    # beside the stress model); a coupling reads no place, so nothing is posed
    with joints._batch(scene, objs=[]) if len(todo) > 1 else contextlib.nullcontext():
        for name, follows, ratio in todo:
            j = joints.find(scene, name)
            try:
                if follows:
                    joints.set_follows(scene, j, follows, ratio=ratio, offset_value=0.0)
                else:
                    joints.set_follows(scene, j, "")
            except RuntimeError as exc:
                notes.append(f"'{name}' cannot follow '{follows}': {exc}")
    return notes


def _write_drivers(scene, item) -> None:
    """The run's Travel: a driver on the speed joint (or the plain bias when the track has no speed)."""
    if chain_make.is_made(item):
        return chain_make.write_drivers(scene, item)
    top, k, c, why = speed_map(scene, item)
    with flex._quiet(item):
        item.problem = why if item.enabled else ""
    ob = item.run if _alive(scene, item.run) else None
    if ob is None or ob.modifiers.get(RUN_MOD) is None:
        return
    mod = ob.modifiers[RUN_MOD]
    ins = _inputs(_tree("run"))
    path = f'modifiers["{RUN_MOD}"].properties.inputs.{ins["Travel"]}.value'
    ad = ob.animation_data
    fc = ad.drivers.find(path) if ad is not None else None
    if top is None:
        if fc is not None:
            ob.driver_remove(path)
        getattr(mod.properties.inputs, ins["Travel"]).value = BIAS
        return
    expr = T.drive_expression(k, c, float(item.length), BIAS)
    if fc is not None and fc.driver.expression == expr and len(fc.driver.variables) == 1 and \
            fc.driver.variables[0].targets[0].id == top.motion:
        return
    if fc is not None:
        ob.driver_remove(path)
    joints._scripted(ob.driver_add(path), top.motion, expr)
    ob.update_tag()


# ---------------------------------------------------------------------------
# changes, removal
# ---------------------------------------------------------------------------

def changed(scene, item) -> None:
    """A setting of the track changed (on/off, speed joint, direction)."""
    if _STATE["busy"]:
        return
    _STATE["busy"] += 1
    try:
        if chain_make.is_made(item):
            chain_make.switched(scene, item)
        for ob in parts_of(scene, item):
            mod = ob.modifiers.get(MOD)
            if mod is not None and (mod.show_viewport != bool(item.enabled) or mod.show_render != bool(item.enabled)):
                mod.show_viewport = mod.show_render = bool(item.enabled)
        _find_drive_flip(scene, item)
        couple(scene, item)
        _write_drivers(scene, item)
    finally:
        _STATE["busy"] -= 1


def _find_drive_flip(scene, item) -> None:
    """Task 0529: a followed cable's joint pays out along the cable; the chain on the run it passes moves with it.
    The sign is read from the loop table (points in the order of growing travel) against the cable's shape now."""
    flip = 1.0
    j = joints.find(scene, item.drive) if item.drive else None
    if j is not None and j.kind == "SLIDE":
        from . import paths
        cab = next((c for c in paths.items(scene) if c.joint == j.name), None)
        ob = loop_object(scene, item)
        if cab is not None and ob is not None and _alive(scene, item.carrier):
            try:
                pts = np.asarray(paths.shape_now(scene, cab), dtype=float)
            except Exception:                              # noqa: BLE001 - a cable that cannot be read: +1
                pts = np.zeros((0, 3))
            if len(pts) >= 2:
                A = table_of(scene, item)[0]
                C = _np(joints.world_of(scene, item.carrier))
                Aw = A @ C[:3, :3].T + C[:3, 3]
                pts = _dense(pts, 0.02)
                d = np.linalg.norm(pts[:, None, :] - Aw[None, ::max(1, len(Aw) // 400), :], axis=2)
                k, m = np.unravel_index(int(np.argmin(d)), d.shape)
                m *= max(1, len(Aw) // 400)
                t_loop = Aw[(m + 1) % len(Aw)] - Aw[m]
                k2 = min(k + 1, len(pts) - 1)
                k1 = max(k2 - 1, 0)
                cdir = (pts[k2] - pts[k1]) * (-1.0 if cab.reverse else 1.0)
                flip = 1.0 if float(cdir @ t_loop) >= 0.0 else -1.0
    if float(item.drive_flip) != flip:
        with flex._quiet(item):
            item.drive_flip = flip


def remove(scene, index: int) -> None:
    """Take a track off the list: its parts show as in the CAD file, the joints the app made go."""
    s = scene.fresing
    if not 0 <= index < len(s.tracks):
        return
    item = s.tracks[index]
    gone_key = key_of(item)
    for ob in parts_of(scene, item):
        _strip(ob)
    _remove_loop(scene, item)
    made = [w.joint for w in item.wheels if w.made_joint and w.joint]
    coupled = [w.joint for w in item.wheels if w.coupled and not w.made_joint and w.joint]
    if item.made_joint and item.joint:
        made.append(item.joint)
    item = s.tracks[index]
    for jn in coupled:
        j = joints.find(scene, jn)
        if j is not None and j.follows:
            try:
                joints.set_follows(scene, j, "")
            except RuntimeError:
                pass
    from . import paths
    paths._remove_joints(scene, [n for n in made if joints.find(scene, n) is not None])
    s.tracks.remove(index)
    s.tracks_index = max(0, min(s.tracks_index, len(s.tracks) - 1))
    if not len(s.tracks):
        _drop_unused_tree()
    from . import grips                             # its grips go with it (task 0532c)
    grips.track_removed(scene, gone_key)


# ---------------------------------------------------------------------------
# what it shows now (tests, the panel, the PC check)
# ---------------------------------------------------------------------------

def travel_now(scene, item) -> float:
    """Metres of chain the track has run, as the drivers have it now (0 … length)."""
    top, k, c, _why = speed_map(scene, item)
    if top is None or item.length <= 0.0:
        return 0.0
    u = k * joints.get_value(top) + c
    return u - item.length * math.floor(u / item.length)


def _row(item, ob_name: str):
    for r in _rows_of_data(item):
        if r["name"] == ob_name:
            return r
    return None


def _rows_of_data(item) -> list:
    try:
        return json.loads(item.data or "[]")
    except ValueError:
        return []


def table_of(scene, item):
    """(A, X, Z) of the loop table in the carrier's coordinates, as stored."""
    ob = loop_object(scene, item)
    me = ob.data
    n = len(me.vertices)
    A = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", A)
    out = [A.reshape(-1, 3).astype(float)]
    for attr in ("fr_x", "fr_z"):
        v = np.empty(n * 3, np.float32)
        me.attributes[attr].data.foreach_get("vector", v)
        out.append(v.reshape(-1, 3).astype(float))
    return tuple(out)


def pad_height(scene, item) -> float:
    """Task 0532c: how far the pads' faces stand out from the chain's pin line (m, along the loop's outward normal):
    the furthest a pad (else a link) reaches out of its own link frame – read from the first one's mesh."""
    if chain_make.is_made(item):
        return float(item.make.reach)
    rows = _rows_of_data(item)
    for kind in ("rider", "link"):
        best = None
        for r in rows:
            if r.get("kind") != kind:
                continue
            ob = bpy.data.objects.get(r["name"])
            if ob is None or ob.type != "MESH":
                continue
            verts, _tris = flex._mesh_arrays(ob.data)
            if not len(verts):
                continue
            L = np.array(r["local"], dtype=float).reshape(4, 4)
            best = float((verts @ L[:3, :3].T + L[:3, 3])[:, 2].max())
            break
        if best is not None:
            return best
    return 0.0


def pad_reach(scene, item):
    """Task 0532c: (from, to) – how far along its link (m, from the link's first hinge, along the travel) the face of
    a pad (else a link) reaches, read from the first one's mesh as ``pad_height``; None when there is none."""
    if chain_make.is_made(item):
        return 0.0, float(item.pitch)
    rows = _rows_of_data(item)
    for kind in ("rider", "link"):
        for r in rows:
            if r.get("kind") != kind:
                continue
            ob = bpy.data.objects.get(r["name"])
            if ob is None or ob.type != "MESH":
                continue
            verts, _tris = flex._mesh_arrays(ob.data)
            if not len(verts):
                continue
            L = np.array(r["local"], dtype=float).reshape(4, 4)
            v = verts @ L[:3, :3].T + L[:3, 3]
            face = v[v[:, 2] > v[:, 2].max() - 1e-4]          # (the face that touches the cable)
            return float(face[:, 0].min()), float(face[:, 0].max())
    return None


def gripping_runs(scene, item, carrier=None) -> list:
    """Task 0532c: the track's straight runs as its pads face out (``core.grip.Run``: the pad faces' points, the
    outward normal, the way the chain runs as its travel grows), in world coordinates with the carrier where it is
    now, or with ``carrier`` (4 x 4) as its place (the CAD pose). [] when the track has no loop yet."""
    from ..core import grip as G
    if loop_object(scene, item) is None or not _alive(scene, item.carrier):
        return []
    A, X, Z = table_of(scene, item)
    C = _np(flex._world(item.carrier)) if carrier is None else np.asarray(carrier, dtype=float)
    R = C[:3, :3] / np.linalg.norm(C[:3, :3], axis=0, keepdims=True)
    return G.runs_of(key_of(item), A @ C[:3, :3].T + C[:3, 3], X @ R.T, Z @ R.T, pad_height(scene, item),
                     reach=pad_reach(scene, item))


def frame_at(scene, item, c: float) -> np.ndarray:
    """The 4 x 4 frame (carrier coordinates) the node tree gives a link whose first hinge is at chain parameter c."""
    A, X, Z = table_of(scene, item)
    m = len(A)
    f = (c % item.length) / item.length * m
    i0 = int(math.floor(f)) % m
    i1 = (i0 + 1) % m
    t = f - math.floor(f)
    a = A[i0] * (1 - t) + A[i1] * t
    x = T._unit(X[i0] * (1 - t) + X[i1] * t)
    z = Z[i0] * (1 - t) + Z[i1] * t
    y = T._unit(np.cross(z, x))
    z = np.cross(x, y)
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = x, y, z, a
    return F


def matrix_now(scene, item, ob) -> np.ndarray:
    """Where the modifier draws part ``ob`` now (world, 4 x 4) – the same sum the node tree does, in Python."""
    r = _row(item, ob.name)
    if r is None:
        return _np(ob.matrix_world)
    c = r["c0"] + travel_now(scene, item)
    local = np.array(r["local"]).reshape(4, 4)
    F = frame_at(scene, item, c)
    off = track_chain.offsets_now(scene, item)
    if off is not None:                                    # (task 0922a: on the ground under it)
        i = int(round((r["c0"] - track_chain.start_of(item)) / (item.length / len(off))))
        d = off[(i + 1) % len(off)] - off[i % len(off)]
        x = T._unit(F[:3, 0] * item.length / len(off) + d)
        y = T._unit(np.cross(F[:3, 2], x))
        F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = x, y, np.cross(x, y), F[:3, 3] + off[i % len(off)]
    return _np(item.carrier.matrix_world) @ F @ local


def hinge_world(scene, item, ob) -> tuple:
    """A link's two hinge points now (world), from the evaluated mesh: the CAD hinges moved by the modifier."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3).astype(float)
    finally:
        ev.to_mesh_clear()
    h = link_hinges(ob, None)
    # the modifier moves the geometry rigidly: fit that move from the original points to the evaluated ones
    verts, _tris = flex._mesh_arrays(ob.data)
    R, t = _rigid(verts, co)
    W = _np(ob.matrix_world)
    return _at(W, h[0] @ R.T + t), _at(W, h[1] @ R.T + t)


def _rigid(a: np.ndarray, b: np.ndarray):
    """The rigid move (R, t) with b ≈ a R^T + t (Kabsch)."""
    ca, cb = a.mean(axis=0), b.mean(axis=0)
    H = (a - ca).T @ (b - cb)
    U, _S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1.0, 1.0, d])
    R = Vt.T @ D @ U.T
    return R, cb - ca @ R.T


def status(scene, item) -> tuple[str, str]:
    """(a few words, "OK" | "WARN" | "ERROR" | "OFF")."""
    if not item.enabled:
        return "Off: as in the CAD file", "OFF"
    if item.problem:
        return item.problem, "ERROR"
    if loop_object(scene, item) is None or not _alive(scene, item.run) or not _alive(scene, item.carrier):
        return "Its loop is gone: remove it and add it again", "ERROR"
    if chain_make.is_made(item):
        return chain_make.status(scene, item)
    if any(w.note for w in item.wheels):
        return f"{plural(item.parts, 'part')} on {lead_name(item)}; see the notes", "WARN"
    if item.drive:
        return f"{plural(item.parts, 'part')} follow '{item.drive}'", "OK"
    return f"{plural(item.parts, 'part')} run on '{item.joint}'", "OK"


def summary(scene, item) -> str:
    return (f"{label(item)}: {plural(item.links, 'link')} of {_mmu(item.pitch)}, {plural(item.parts, 'part')} "
            f"moving, {plural(len(item.wheels), 'wheel')}, loop {ut.m(item.length, 3)}, speed '{lead_name(item)}'")


# ---------------------------------------------------------------------------
# model update
# ---------------------------------------------------------------------------

def leftovers(scene, wheels):
    """Only orphan maker tags on the clicked wheels. Names and coupling alone never prove ownership."""
    live = {key_of(t) for t in items(scene)}
    orphan = [j for j in scene.fresing.joints if j.motion and j.motion.get(TAG) and j.motion[TAG] not in live]
    keys = {j.motion[TAG] for j in orphan if j.kind == "ROTATE" and any(o.name in wheels for o in joints.members(j))}
    return [j.name for j in orphan if j.motion[TAG] in keys]


def after_model_update(scene, by_uid: dict, mapping: dict) -> list[str]:
    """The model was replaced: every track is set up again on the new parts (found by part ID), keeping its name,
    speed joint, direction and on/off."""
    s = scene.fresing
    if not len(s.tracks):
        return []
    notes = []
    keep = []
    for it in s.tracks:
        keep.append({"name": it.name, "key": key_of(it), "joint": it.joint, "reverse": bool(it.reverse),
                     "flip": float(it.flip), "enabled": bool(it.enabled),
                     "made_joint": bool(it.made_joint), "drive": it.drive,
                     "drive_radius": float(it.drive_radius),
                     "wheels": [w.part_uid for w in it.wheels], "chain": it.chain_uid,
                     "coupled": [w.part_uid for w in it.wheels if w.coupled],
                     "riders": [u for u in it.rider_uids.split("\n") if u],
                     "make": chain_make.keep(it) if chain_make.is_made(it) else None})
    while len(s.tracks):
        it = s.tracks[0]
        for ob in parts_of(scene, it):
            _strip(ob)
        _remove_loop(scene, it)
        s.tracks.remove(0)
    for k in keep:
        def ob_of(uid):
            return flex._new_object(scene, uid, by_uid, mapping) if uid else None
        wheels = [ob_of(u) for u in k["wheels"]]
        chain = ob_of(k["chain"])
        riders = [ob_of(u) for u in k["riders"]]
        lost = sum(1 for r in riders if r is None)       # (0119, row 17: said, not dropped silently)
        if lost:
            notes.append(f"Track '{k['name']}': {plural(lost, 'pad or plate')} gone in the new revision")
        if k["make"] is not None:                         # task 0868b: made round the new wheels, or for the new block
            lost_it = any(w is None for w in wheels) or (not wheels and chain is None)
            if lost_it:
                notes.append(f"Track '{k['name']}': {'a wheel' if wheels else 'its block'} is gone in the new revision; "
                             "make it again")
                continue
        elif chain is None or any(w is None for w in wheels):
            notes.append(f"Track '{k['name']}': its link or a wheel is gone in the new revision; add it again")
            continue
        joint = k["joint"] if joints.find(scene, k["joint"]) is not None else ""
        try:
            it = chain_make.make(scene, k["make"]["what"], wheels, chain, name=k["name"], key=k["key"], joint=joint,
                                 settings=k["make"]) if k["make"] is not None else \
                add(scene, wheels, chain, [r for r in riders if r is not None], joint=joint, name=k["name"],
                     key=k["key"], grip=False)
        except TrackError as exc:
            notes.append(f"Track '{k['name']}' could not be rebuilt. {exc} Make it again on the new wheels.")
            continue
        with flex._quiet(it):
            it.reverse = k["reverse"]
            it.flip = k["flip"] if joint == k["joint"] else it.flip
            it.enabled = k["enabled"]
            it.made_joint = it.made_joint or (k["made_joint"] and joint == k["joint"])
            it.drive = k["drive"] if joints.find(scene, k["drive"]) is not None else ""
            it.drive_radius = k["drive_radius"]
        coupled = {mapping.get(u, u) for u in k["coupled"]}      # (the wheels' new IDs)
        for w in it.wheels:
            if w.part_uid in coupled:
                with flex._quiet(w):
                    w.coupled = True
        changed(scene, it)
    from . import grips                             # the cables' grips found again on the new tracks (task 0532c)
    notes += grips.after_model_update(scene)
    return notes


# ---------------------------------------------------------------------------
# handlers, clash hook
# ---------------------------------------------------------------------------

def _clash_hook(scene):
    """The clash check leaves the track parts out: their modifiers move them round the loop (the check reads the
    objects' places, which stand still), and the links hinge on each other and on the sprockets' teeth."""
    return [], track_parts(scene)


def forget() -> None:
    _STATE["inputs"].clear()


@persistent
def _on_load(_dummy=None):
    forget()


def _handlers():
    h = bpy.app.handlers
    return ((h.load_post, _on_load), (h.undo_post, _on_load), (h.redo_post, _on_load))


def register() -> None:
    from . import clash
    for lst, fn in _handlers():
        if fn not in lst:
            lst.append(fn)
    if _clash_hook not in clash.HOOKS:
        clash.HOOKS.append(_clash_hook)


def unregister() -> None:
    from . import clash
    for lst, fn in _handlers():
        while fn in lst:
            lst.remove(fn)
    while _clash_hook in clash.HOOKS:
        clash.HOOKS.remove(_clash_hook)
    forget()


# ---------------------------------------------------------------------------
# the test model (tests, the test tour, the PC check)
# ---------------------------------------------------------------------------

TEST_ANIMATION = "Tracks"
TEST_TRACKS = ("Bottom track", "Top track", "Belt")
TEST_CABLE = "Cable"
TEST_LIFT = "Top track lift"
TEST_TILT = "Tensioner tilt"            # task 0229: the whole tensioner tilts on a hinge, a cylinder pushes it
TEST_TILT_CYL = "Tilt cylinder"
TEST_TILT_DEG = 6.0


TEST_MOTOR = "Belt motor"               # task 0529: a motor on a shaft of its own the belt can follow


def add_test_motor(scene):
    """Task 0529: a rotate joint "Belt motor" that turns none of the belt's pulleys (a motor on a shaft of its own,
    parallel to them, 0.5 m above the first pulley), no limits. Returns the joint."""
    it = find(scene, "Belt")
    C = _np(joints.world_of(scene, it.carrier))
    n = C[:3, :3] @ np.array(it.normal)
    with joints._batch(scene, objs=[build.model_roots(scene)[0]]):
        joints.create(scene, "ROTATE", [], Vector(C[:3, 3]) + Vector((0.0, 0.0, 0.5)), Vector(n), name=TEST_MOTOR,
                      base=build.model_roots(scene)[0], allow_empty=True)
    j = joints.find(scene, TEST_MOTOR)
    j.use_limits = False
    return j


def set_up_test_model(scene) -> dict:
    """The set-up of the tracks test model (test_tracks.step, tools/make_test_tracks.py), already imported: the
    joint "Tensioner tilt" (task 0229: the whole tensioner on its hinge at +X, + lifts its -X end) driven by the
    cylinder "Tilt cylinder" under the deck, the joint "Top track lift" (+Z, the top carriage, riding on the tilt), the
    cable "Cable" read from the CAD (its joint is the tracks' speed), the tracks "Bottom track" and "Top track" (two
    sprockets, two support rollers, the links, the pads) and "Belt" (three pulleys, its links; its own speed joint);
    the animation "Tracks" (8 s: 2 m of cable, 1 m of belt, the top track lifts 150 mm and comes back to squeeze the
    cable 2 mm, the tensioner tilts 6° and back meanwhile). Not built. Returns the names."""
    from mathutils import Vector

    from . import paths

    def uid(u):
        for ob in scene.objects:
            if ob.get(build.PROP_UID) == u:
                return ob
        raise TrackError(f"The model has no part '{u}'.")

    base = "TEST.TRACKS#1/"
    carriage = uid(base + "TOP CARRIAGE.ASM#1")
    root = uid("TEST.TRACKS#1")
    m = root.matrix_world
    m3 = m.to_3x3()
    tilting = [carriage] + [uid(base + n) for n in (
        "BASE FRAME#1", "CABLE#1", "CABLE ROLLER#1", "CABLE ROLLER#2", "BOTTOM TRACK.ASM#1", "PORTAL FRAME#1",
        "HYDRAULIC CYLINDER BARREL#1", "HYDRAULIC CYLINDER BARREL#2")] + [
        uid(base + f"ISO 4017 M20 x 40 - 8.8 HDG#{k}") for k in range(1, 5)]
    with joints._batch(scene, objs=[*tilting, uid(base + "TILT PIN#1")]):
        joints.create(scene, "ROTATE", tilting, m @ Vector((0.86, 0.0, -0.04)), (m3 @ Vector((0.0, 1.0, 0.0))).normalized(),
                      ref=uid(base + "TILT PIN#1"), name=TEST_TILT)
        joints.create(scene, "SLIDE", [carriage], m @ Vector((0.0, 0.0, 1.2)),
                      (m3 @ Vector((0.0, 0.0, 1.0))).normalized(), name=TEST_LIFT)
    lift = joints.find(scene, TEST_LIFT)
    lift.slide_min, lift.slide_max, lift.use_limits = -0.005, 0.3, True
    bpy.context.view_layer.update()
    from . import cylinders
    y = (m3 @ Vector((0.0, 1.0, 0.0))).normalized()
    barrel, rod = uid(base + "TILT CYLINDER BARREL#1"), uid(base + "TILT CYLINDER ROD#1")
    cyl, cyl_notes = cylinders.create(scene, [barrel], [rod], (m @ Vector((-0.1, 0.0, -0.3)), y, barrel),
                                      (m @ Vector((-0.7, 0.0, -0.06)), y, rod), name=TEST_TILT_CYL)
    if cyl is None:
        raise TrackError(f"The tilt cylinder could not be made: {cyl_notes}")
    bpy.context.view_layer.update()
    tilt = joints.find(scene, TEST_TILT)
    tilt.rot_min, tilt.rot_max, tilt.use_limits = 0.0, math.radians(10.0), True
    bpy.context.view_layer.update()
    out = {"joints": [TEST_TILT, TEST_LIFT], "notes": [], "cylinder": TEST_TILT_CYL}
    cab = paths.add_cable(scene, TEST_CABLE)
    out["notes"] += paths.read_cad(scene, cab, uid(base + "CABLE#1"))
    for end in ("A", "B"):              # task 0229: its ends ride with the tensioner (they touch nothing in the CAD)
        paths.set_end(scene, paths.find(scene, TEST_CABLE), end, uid(base + "BASE FRAME#1"))
    cable_joint = paths.find(scene, TEST_CABLE).joint
    out["joints"].append(cable_joint)
    for name, asm in (("Bottom track", "BOTTOM TRACK.ASM#1/"), ("Top track", "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")):
        p = base + asm
        wheels = [uid(p + "DRIVE SPROCKET#1"), uid(p + "SUPPORT ROLLER#1"), uid(p + "SUPPORT ROLLER#2"),
                  uid(p + "IDLER SPROCKET#1")]
        it = add(scene, wheels, uid(p + "TRACK CHAIN LINK#2"), [uid(p + "TRACK PAD#2")], name=name)
        out["notes"] += [n for n in it.notes.split("\n") if n]
    p = base + "BELT DRIVE.ASM#1/"
    belt = add(scene, [uid(p + f"BELT PULLEY {k}#1") for k in "ABC"], uid(p + "BELT LINK#1"), name="Belt")
    out["joints"].append(belt.joint)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = TEST_ANIMATION, 0.0, "25"
    for jn, start, secs, to in ((cable_joint, 0.0, 8.0, 2.0), (belt.joint, 0.0, 8.0, 1.0), (TEST_LIFT, 1.0, 2.0, 0.15),
                                (TEST_TILT, 3.0, 1.5, math.radians(TEST_TILT_DEG)), (TEST_LIFT, 4.0, 2.0, -0.002),
                                (TEST_TILT, 6.0, 1.5, 0.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", jn, start, secs, "LINEAR"
        b.use_from = True                     # from where the joint is (task 0229: the lift jumped 150 mm at 4 s)
        if jn == TEST_TILT:
            b.to_angle = to
        else:
            b.to_dist = to
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    out.update(tracks=list(TEST_TRACKS), cable=TEST_CABLE, animation=TEST_ANIMATION)
    return out


def off_loop(scene, item, points) -> np.ndarray:
    """How far each world point is from the track's loop as drawn now (the table's polyline, carried by the
    carrier): for tests, the tour and the PC check."""
    A, _X, _Z = table_of(scene, item)
    C = _np(item.carrier.matrix_world)
    a = A @ C[:3, :3].T + C[:3, 3]
    seg = np.roll(a, -1, axis=0) - a
    g = np.maximum((seg * seg).sum(axis=1), 1e-18)
    out = []
    for p in np.atleast_2d(np.asarray(points, dtype=float)):
        t = np.clip(((p - a) * seg).sum(axis=1) / g, 0.0, 1.0)
        out.append(float(np.linalg.norm(a + seg * t[:, None] - p, axis=1).min()))
    return np.array(out)
