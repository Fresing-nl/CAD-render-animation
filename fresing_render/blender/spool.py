"""Drums and carousels: the cable comes off a spool layer by layer (task 0080).

A **spool** is a winch or reel drum, or a carousel, that holds the start of a cable of 4 Motion > Cables and paths
(task 0078). The rope on it is one **wound path** from its anchor (the innermost turn) outwards, layer by layer
(``core/spool.py`` has the maths). With W0 metres on it when the cable's speed joint is at 0 and p metres paid out
since, the rope on the spool runs from 0 to ``W0 - p`` along that path, and its end there is where the cable leaves
the spool. Everything follows from p alone, so it is written once as tables and costs no Python per frame:

* **The spool turns by table.** Its rotate joint follows the cable's joint "by table" (``joints.set_table``): one
  straight piece per layer on a drum (and per crossover on a Lebus drum), a few per turn on a carousel, where the
  radius changes with every turn. The turn keeps the leave point where the cable runs off towards its first sheave
  or guide (the tangent from that point to the layer's circle).
* **Followers of the layer** (``FRSpoolFollower``) follow the cable's joint by table too: a level wind slides along
  the drum with the wrap being paid out (ACROSS), a loading arm swings so its guide stays over the turn being paid
  out (ARM), a guide's swivel keeps the guide along that turn (ALONG). A guide carried by such an arm moves with it,
  and so does the point the spool's turn is worked out from.
* **The rope on the spool is drawn by the app** on an object of its own ("FR spool <name>", a child of the part that
  was clicked, so it turns with the spool): Geometry Nodes make a tube along the whole wound path (a hidden polyline
  mesh "FR spool shapes <name>", in that object's coordinates) and trim it by two driven lengths – the end at
  ``W0 - p`` (a simple expression on the cable's joint), the start at the layer being paid out (a table that steps
  at each layer). **Every full layer below it is rope too** (task 0174; before, one solid stood for them): one static
  object per layer ("FR spool layer <k> <name>", role ``layer``) whose own mesh is that layer's stretch of the same
  polyline and whose Geometry Nodes ("FR spool layer") sweep it into the same tube once – nothing in it changes with
  the frame. A simple-expression driver on its visibility shows it while the leave point lies above it
  (``core/spool.layer_shows``: a hair before the moving rope gives it up, so the two always meet). One continuous
  cable from the anchor to the leave point, its look's pattern running on across every seam (s = L - W0 everywhere).
  The CAD coil or wire solid is hidden by an empty Geometry Nodes modifier; switching the spool off shows it again.
* **The cable starts where the rope leaves the spool** (``FRCable.a_kind = "SPOOL"``): ``blender/paths.py`` asks
  ``starts`` for that point at every moment it solves. It reads the spool's turned place and the payout like any
  other carrier (the spool's motion empty and the cable joint's arrow and motion are "live" slots of the cable), so
  the free span always begins exactly where the drawn rope ends – also with a cable that stays as drawn.

The rope on the spool shows the cable's look; its pattern stands still on the spool (``fr_cable_pay`` stays at
nothing paid out, the point attribute ``fr_s`` = L - W0), and joins the moving pattern of the free cable where it
leaves. Units: metres, radians; the spool's numbers are in its joint's arrow coordinates (z = the turning axis).
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix

from ..core import spool as S, units_text as ut
from ..core.words import plural
from . import build, cable_looks, flex, idprops, joints

TAG = "fr_spool"                    # on the objects this module made: the spool's name
KIND = "spool"                      # their fr_kind (logic.Tree leaves them out of the CAD tree)
MOD = "FR spool"                    # the modifier that draws the rope on the spool's own object
HIDE = "FR spool hides"             # the modifier that hides the CAD coil
TREE = "FR spool rope"
HIDE_TREE = "FR spool nothing"
VERSION = 2
LAYER_TREE = "FR spool layer"       # the tree of a full layer's static tube (task 0174)
LAYER_MOD = "FR spool layer"
LAYER_VERSION = 1
S_ATTR = "fr_L"                     # on the shapes' points: the metres from the anchor (the look's s = L - Wound)
OFF = "fr_off"                      # on a made object: 1 hides it (the spool is off)
SIDES = {"DRUM": 12, "CAROUSEL": 8}
DRAWN = {"DRUM": 1, "CAROUSEL": 1}  # layers drawn by the moving rope (the full ones below: static layer objects)
GROOVE = 1.06                       # a spiral groove's pitch in rope diameters, when none was typed
COIL_WORDS = ("COIL", "WIRE", "ROPE", "CABLE", "SPOOL", "WOUND")
_INPUTS = (("Shapes", "NodeSocketObject"), ("Wound", "NodeSocketFloat"), ("Start", "NodeSocketFloat"),
           ("End", "NodeSocketFloat"),
           ("Radius", "NodeSocketFloat"), ("Sides", "NodeSocketInt"))
_LAYER_INPUTS = (("Wound", "NodeSocketFloat"), ("Radius", "NodeSocketFloat"), ("Sides", "NodeSocketInt"))

_STATE = {"busy": 0, "path": {}, "poly": {}, "inputs": {}}


class SpoolError(RuntimeError):
    """A spool cannot be made or changed: the message says why, in plain words."""


# ---------------------------------------------------------------------------
# lookups
# ---------------------------------------------------------------------------

def items(scene):
    return scene.fresing.spools


def active(scene):
    s = scene.fresing
    return s.spools[s.spools_index] if 0 <= s.spools_index < len(s.spools) else None


def find(scene, name: str):
    for sp in scene.fresing.spools:
        if sp.name == name:
            return sp
    return None


def index_of(scene, sp) -> int:
    for i, x in enumerate(scene.fresing.spools):
        if x == sp:
            return i
    return -1


def _spool(scene, i: int):
    return scene.fresing.spools[i]


def label(sp) -> str:
    return sp.name or ("Carousel" if sp.kind == "CAROUSEL" else "Drum")


def of_cable(scene, item):
    """The spool (switched on) that cable ``item`` comes off, or None."""
    if item is None or not len(scene.fresing.spools):
        return None
    for sp in scene.fresing.spools:
        if sp.enabled and sp.cable == item.name:
            return sp
    return None


def joint_renamed(scene, old: str, new: str) -> None:
    """A joint was renamed (``joints.rename``): the drums and carousels that turn with it, or have it as a follower,
    name it by its new name (task 0160; before, a model update switched the drum off). Written without the update
    callbacks: nothing else changed."""
    if not old or old == new:
        return
    for sp in scene.fresing.spools:
        if sp.joint == old:
            sp["joint"] = new
        for f in sp.followers:
            if f.joint == old:
                f["joint"] = new


def cable_renamed(scene, old: str, new: str) -> None:
    """A cable was renamed: the drums and carousels it comes off name it by its new name (task 0160)."""
    if not old or old == new:
        return
    for sp in scene.fresing.spools:
        if sp.cable == old:
            sp["cable"] = new


def _unique_name(scene, base: str) -> str:
    names = {x.name for x in scene.fresing.spools}
    name, n = base, 2
    while name in names:
        name, n = f"{base} {n}", n + 1
    return name


def renamed(scene, sp) -> None:
    """``sp`` was renamed: its drawn objects (tagged with its name) and the joints that follow it by table
    ("spool:<name>") take the new name (task 0174; before, a rename left the old drawing standing – with every layer
    drawn, the whole coil twice). Written without the update callbacks."""
    new = sp.name
    if not new.strip():                          # task 0216 (bug hunt 7 row 29): an empty name is refused – two spools
        was = sp.get("name_was", "") or (sp.owner.get(TAG, "") if sp.owner is not None else "")    # named "" shared
        sp.name = _unique_name(scene, was or "Spool")        # their tag; the callback runs again with the name back
        return
    if new and any(x.name == new for x in scene.fresing.spools if x != sp):
        sp.name = _unique_name(scene, new)       # (task 0187, bug hunt 6 row 15: two drums of one name found each
        return                                   # other's layers; the callback runs again with the free name)
    old = sp.get("name_was", "") or (sp.owner.get(TAG, "") if sp.owner is not None else "")
    if old and old != new and not any(x.name == old for x in scene.fresing.spools if x != sp):
        for ob in bpy.data.objects:
            if ob.get(TAG) == old:
                ob[TAG] = new
                ob.name = ob.name.replace(old, new) if old in ob.name else ob.name
        for j in scene.fresing.joints:
            if j.couple_table == f"spool:{old}":
                j["couple_table"] = f"spool:{new}"
    sp["name_was"] = new


def _cable(scene, sp):
    from . import paths
    return paths.find(scene, sp.cable) if sp.cable else None


def _joint(scene, sp):
    j = joints.find(scene, sp.joint) if sp.joint else None
    return j if j is not None and j.frame is not None and j.motion is not None else None


def _alive(scene, ob) -> bool:
    return flex._alive(scene, ob)


def _unique(scene, base: str) -> str:
    names = {x.name for x in scene.fresing.spools}
    name, n = base, 2
    while name in names:
        name, n = f"{base} {n}", n + 1
    return name


def _mmu(metres: float) -> str:
    """A length in the user's Sizes unit; "12 mm" / "4.5 mm" on the Metric standard (task 0536f)."""
    return ut.mm(metres, 1 if abs(metres * 1000.0) < 10.0 else 0)


def _mu(metres: float) -> str:
    """A cable length in the user's Distances unit; "4.25 m" / "125.5 m" / "2880 m" on the Metric standard (task 0536f)."""
    return ut.m(metres, 2 if abs(metres) < 10.0 else 1 if abs(metres) < 1000.0 else 0)


# ---------------------------------------------------------------------------
# the numbers: the core's spool and wound path
# ---------------------------------------------------------------------------

def diameter(scene, sp) -> float:
    it = _cable(scene, sp)
    return float(it.diameter) if it is not None else 0.02


def pitch_of(scene, sp) -> float:
    d = diameter(scene, sp)
    return float(sp.pitch) if sp.pitch > 0.0 else GROOVE * d


TIGHT_PITCH = 1.01                  # a Lebus groove narrower than this many rope diameters is warned about (task 0501)


def pitch_warning(scene, sp) -> str:
    """The line for a Lebus groove nearly as narrow as the rope (task 0501; 0489 open point 3): the wraps of a crossover
    lean, so their true distance is the pitch times the cosine of the lean – below the rope's diameter. A plain warning,
    nothing is refused. "" when the groove is wide enough (or a spiral one: its wraps do not lean)."""
    if sp.kind != "DRUM" or sp.groove != "LEBUS" or sp.pitch <= 0.0:
        return ""
    d = diameter(scene, sp)
    if d <= 0.0 or float(sp.pitch) >= TIGHT_PITCH * d - 1e-6:   # (stored in 32 bits)
        return ""
    return (f"A groove pitch of {ut.mm(float(sp.pitch), 1)} is nearly as narrow as the cable ({ut.mm(d, 1)}): "
            f"the wraps lean in the crossovers and come a little closer than the cable's diameter. "
            f"Use at least {ut.mm(TIGHT_PITCH * d, 1)}")


RIDE = "fr_spool_ride"  # on a spool item: 1 = its drum is wound with layers riding over each other (task 0409)


def rides(sp) -> bool:
    """A drum drawn since task 0409 lies with its layers riding over the turns below (``core.spool._Ride``); one drawn
    before keeps every layer on one radius – its tables, rope and layers as they were – until it is set up again (a
    setting changed, Read it again): derived, so rebuilt then, never upgraded on its own."""
    return bool(sp.get(RIDE, 0))


def first_layer(sp, d: float, clamp: bool = True) -> tuple[float, float]:
    """(r1, r_max) of a drum for the cable diameter ``d`` (task 0492): the rope's middle lies half a diameter over the
    barrel, the largest radius is the flanges' edge less half a diameter – both follow a new diameter. A radius typed
    and not taken in yet, or an old project (no barrel stored), is used as it is."""
    r1, r_max, barrel = float(sp.r1), float(sp.r_max), float(sp.barrel)
    if barrel > 0.0 and abs(r1 - float(sp.r1_was)) < 1e-7:
        d0 = 2.0 * (r1 - barrel)
        new = max(barrel + 0.5 * d, 0.5 * d)
        far = r_max + 0.5 * d0 - 0.5 * d
        return new, (max(far, new) if clamp else far)    # (too thick: drawn as it is; status says so)
    return r1, r_max


def too_thick(sp, d: float) -> bool:
    """A drum whose barrel and flanges leave no room for the cable's diameter (first layer past the largest radius)."""
    if sp.kind != "DRUM" or float(sp.barrel) <= 0.0 or abs(float(sp.r1) - float(sp.r1_was)) >= 1e-7:
        return False
    d0 = 2.0 * (float(sp.r1) - float(sp.barrel))
    return float(sp.r_max) + 0.5 * d0 - 0.5 * d < float(sp.barrel) + 0.5 * d - 1e-9


def core_spool(scene, sp, hand: int | None = None) -> S.Spool:
    """The core's description of this spool (its arrow's coordinates, metres)."""
    d = diameter(scene, sp)
    start = -1 if sp.other_side else 1
    h = int(sp.hand if hand is None else hand) or 1
    if sp.kind == "CAROUSEL":
        # (the core's r_in / r_out are the coil's inner and outer edge: its spiral runs between the rope middles)
        return S.Spool(kind="CAROUSEL", d=d, r_in=float(sp.r_in) - 0.5 * d, r_out=float(sp.r_out) + 0.5 * d,
                       a_bot=float(sp.a_bot),
                       a_top=float(sp.a_top), start=start, hand=h)
    r1, r_max = first_layer(sp, d)
    return S.Spool(kind="DRUM", d=d, r1=r1, a_lo=float(sp.a_lo), a_hi=float(sp.a_hi),
                   pitch=pitch_of(scene, sp), start=start, hand=h, r_max=r_max, groove=sp.groove,
                   crossover=float(sp.crossover), ride=rides(sp))


def _key(scene, sp) -> tuple:
    """The spool's numbers (what its drawing is made from; ``ride`` left out: a project drawn before task 0409 keeps
    its key, and so its drawing, until it is set up again – ``_cache_key`` tells the two apart)."""
    c = core_spool(scene, sp)
    return tuple((k, round(v, 9) if isinstance(v, float) else v) for k, v in sorted(vars(c).items()) if k != "ride")


def _cache_key(scene, sp) -> tuple:
    return _key(scene, sp) + (("ride", rides(sp)),)


def path_of(scene, sp):
    """The wound path (cached by the spool's numbers)."""
    key = _cache_key(scene, sp)
    hit = _STATE["path"].get(key)
    if hit is None:
        hit = S.wind(core_spool(scene, sp))
        if len(_STATE["path"]) > 16:
            _STATE["path"].clear()
        _STATE["path"][key] = hit
    return hit


def sag_of(scene, sp) -> float:
    d = diameter(scene, sp)
    if sp.kind == "CAROUSEL":
        return min(max(d / 60.0, 0.001), 0.005)
    return min(max(d / 40.0, 0.0003), 0.002)


def polyline_of(scene, sp):
    """(points (n, 3) in the spool frame before its phase, L (n,)): the whole wound path as drawn."""
    key = _cache_key(scene, sp) + (("sag", round(sag_of(scene, sp), 9)),)
    hit = _STATE["poly"].get(key)
    if hit is None:
        path = path_of(scene, sp)
        hit = S.polyline(path, 0.0, float(path.total), sag_of(scene, sp))
        if len(_STATE["poly"]) > 8:
            _STATE["poly"].clear()
        _STATE["poly"][key] = hit
    return hit


def _rz(angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    m = np.eye(4)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def _flip(sp) -> np.ndarray:
    """The spool frame in its joint's arrow coordinates: the same, or turned over (z the other way) when the
    arrow points away from the side the layers grow to (a carousel whose joint axis points down)."""
    m = np.eye(4)
    if int(sp.zsign) < 0:
        m[1, 1] = m[2, 2] = -1.0
    return m


def frame_cad(scene, sp, memo: dict) -> np.ndarray:
    """The spool frame (z = its axis, the layers grow along +z on a carousel), world, CAD pose."""
    return _np_cad(_joint(scene, sp).frame, memo) @ _flip(sp)


def rope_point(scene, sp, L) -> np.ndarray:
    """The drawn rope's point at L (the polyline's, as the Trim Curve cuts it), spool frame with its phase, (..., 3)."""
    pts, Ls = polyline_of(scene, sp)
    L = np.clip(np.asarray(L, dtype=float), Ls[0], Ls[-1])
    out = np.stack([np.interp(L, Ls, pts[:, k]) for k in range(3)], axis=-1)
    return out @ (_flip(sp) @ _rz(float(sp.phase)))[:3, :3].T


def _pay_map(scene, sp):
    """(top joint, k, c, sign): metres paid out = sign x (k x top's value + c)."""
    it = _cable(scene, sp)
    j = joints.find(scene, it.joint) if it is not None and it.joint else None
    if j is None:
        return None, 1.0, 0.0, 1.0
    top, k, c = joints.chain_affine(scene, j)
    return top, k, c, (-1.0 if it.reverse else 1.0)


def payout(scene, sp) -> float:
    """Metres paid out now (the cable joint's value x direction)."""
    top, k, c, sign = _pay_map(scene, sp)
    if top is None:
        return 0.0
    return sign * (k * joints.get_value(top) + c)


# ---------------------------------------------------------------------------
# the cable's start (blender/paths.py asks)
# ---------------------------------------------------------------------------

def _off(item, p):
    """Metres off the spool when ``p`` are paid out: no more once the cable's second end came off (task 0532g)."""
    from . import second_end
    return second_end.spool_pay(item, p)


def slot_objects(scene, item) -> list:
    """[(object, role)]: what the cable's start reads – the spool's motion empty (its turn), the cable joint's arrow
    and motion empty (the payout is the motion's place along its arrow)."""
    sp = of_cable(scene, item)
    j = _joint(scene, sp) if sp is not None else None
    top = _pay_map(scene, sp)[0] if sp is not None else None
    if j is None or top is None or top.frame is None or top.motion is None:
        ob = item.a_part if _alive(scene, item.a_part) else item.part
        return [(ob, "spool")]
    return [(j.motion, "spool"), (top.frame, "pay_frame"), (top.motion, "pay_motion")]


def live_carriers(scene, item) -> set:
    """Names of the carriers of ``item``'s contacts that a layer follower moves (read where they are, also when the
    cable stays as drawn)."""
    sp = of_cable(scene, item)
    if sp is None or not len(sp.followers):
        return set()
    motions = set()
    for f in sp.followers:
        j = joints.find(scene, f.joint)
        if j is not None and j.motion is not None:
            motions.add(j.motion.name)
    out = set()
    for c in item.contacts:
        ob = c.carrier
        if ob is None:
            continue
        p = ob
        while p is not None:
            if p.name in motions:
                out.add(ob.name)
                break
            p = p.parent
    return out


def starts(scene, item, rel: np.ndarray, slots, scale: float) -> np.ndarray:
    """(F, 3): where the cable leaves its spool at each of F moments, in the cable part's coordinates. ``rel``
    (F, K, 4, 4): the slots as the cable part sees them; the spool's three slots are found by their roles."""
    roles = {sl.role: k for k, sl in enumerate(slots) if sl.role}
    sp = of_cable(scene, item)
    F = rel.shape[0]
    if sp is None or "spool" not in roles:
        return np.zeros((F, 3))
    ks = roles["spool"]
    if "pay_frame" in roles and "pay_motion" in roles:
        local = np.linalg.inv(rel[:, roles["pay_frame"]]) @ rel[:, roles["pay_motion"]]
        x = local[:, 2, 3]
    else:
        x = np.zeros(F)
    _top, k, c, sign = _pay_map(scene, sp)
    p = _off(item, sign * (k * x + c))
    path = path_of(scene, sp)
    L = np.clip(float(sp.wound) - p, 0.0, float(path.total))
    pt = rope_point(scene, sp, L)                                          # (F, 3) metres, spool frame
    return np.einsum("fij,fj->fi", rel[:, ks, :3, :3], pt) + rel[:, ks, :3, 3]


def wound_at(scene, item, res: dict) -> np.ndarray:
    """(F,) metres still wound on the cable's spool at each moment of a solve (task 0532d): from the slots' places the
    solve was given (``res["rel"]``, as ``starts`` reads them); the pose shown when there are none."""
    sp = of_cable(scene, item)
    F = len(res["ok"])
    if sp is None:
        return np.zeros(F)
    path = path_of(scene, sp)
    rel = res.get("rel")
    from . import paths as _paths
    slots = _paths._inputs_of(item)[1]
    roles = {sl.role: k for k, sl in enumerate(slots) if sl.role}
    if rel is not None and "pay_frame" in roles and "pay_motion" in roles:
        local = np.linalg.inv(rel[:, roles["pay_frame"]]) @ rel[:, roles["pay_motion"]]
        _top, k, c, sign = _pay_map(scene, sp)
        p = sign * (k * local[:, 2, 3] + c)
    else:
        p = np.full(F, payout(scene, sp))
    p = _off(item, p)
    return np.clip(float(sp.wound) - p, 0.0, float(path.total))


def tightest_wound(scene, sp, on) -> np.ndarray:
    """(F,) m: the tightest radius of the rope still wound on the spool when ``on`` (F,) metres are on it – its inner
    turns (task 0532d, study 0532 note n1; a carousel's core, a drum's first layer). ``inf`` when nothing is on it."""
    path = path_of(scene, sp)
    on = np.atleast_1d(np.asarray(on, dtype=float))
    n = len(path.L0)
    if not n:
        return np.full(on.shape, math.inf)
    R = 1.0 / np.maximum(np.asarray(S._curvature(path, np.arange(n)), dtype=float), 1e-12)
    order = np.argsort(path.L0, kind="stable")
    L0 = np.asarray(path.L0, dtype=float)[order]
    worst = np.minimum.accumulate(R[order])        # the tightest of every piece wound from the anchor up to here
    k = np.searchsorted(L0, on, side="left")       # pieces with L0 < on are (partly) still on the spool
    return np.where(k > 0, worst[np.maximum(k - 1, 0)], math.inf)


def start_ease(scene, item, rel: np.ndarray, slots, scale: float) -> tuple:
    """(dirs (F, 3), radius (F,)) for ``starts``' moments (task 0409): the way the wound rope runs off the spool where
    it leaves (in the cable part's coordinates) and its radius there (part units) – the free span eases from that
    direction into its own (``core.paths.ease_curve``), as off a wheel, with no kink of the fleet angle. (None, None)
    when the cable does not start on a spool."""
    roles = {sl.role: k for k, sl in enumerate(slots) if sl.role}
    sp = of_cable(scene, item)
    F = rel.shape[0]
    if sp is None or "spool" not in roles:
        return None, None
    ks = roles["spool"]
    if "pay_frame" in roles and "pay_motion" in roles:
        local = np.linalg.inv(rel[:, roles["pay_frame"]]) @ rel[:, roles["pay_motion"]]
        x = local[:, 2, 3]
    else:
        x = np.zeros(F)
    _top, k, c, sign = _pay_map(scene, sp)
    p = _off(item, sign * (k * x + c))
    path = path_of(scene, sp)
    L = np.clip(float(sp.wound) - p, 0.0, float(path.total))
    t = np.asarray(S.tangent(path, L), dtype=float).reshape(F, 3) @ (_flip(sp) @ _rz(float(sp.phase)))[:3, :3].T
    _phi, _a, r, _k = S.at(path, L)
    dirs = np.einsum("fij,fj->fi", rel[:, ks, :3, :3], t)
    dirs = dirs / np.maximum(np.linalg.norm(dirs, axis=1, keepdims=True), 1e-300)
    return dirs, np.asarray(r, dtype=float).reshape(F) / max(float(scale), 1e-300)


# ---------------------------------------------------------------------------
# reading the spool from the model
# ---------------------------------------------------------------------------

def _turning_joint(scene, part):
    """The rotate joint that turns ``part`` (directly or through an assembly above it), or None."""
    chain = []
    p = part
    while p is not None:
        chain.append(p)
        p = p.parent
    best = None
    for j in scene.fresing.joints:
        if j.kind != "ROTATE" or j.motion is None:
            continue
        if j.motion in chain:
            k = chain.index(j.motion)
            if best is None or k < best[0]:
                best = (k, j.name)
    return joints.find(scene, best[1]) if best is not None else None


def _turning_parts(scene, j) -> list:
    """The parts that turn with the spool's joint."""
    out = []
    for m in joints.members(j):
        if m.get(build.PROP_KIND) == "part":
            out.append(m)
        out += [o for o in m.children_recursive if o.get(build.PROP_KIND) == "part"]
    return list({o.name: o for o in out}.values())


def _mesh_in(ob, m_inv: np.ndarray, memo: dict):
    """(points, triangles) of a part's mesh in the coordinates ``m_inv`` maps the world to, in the CAD pose."""
    from . import paths
    if ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    v, t = flex._mesh_arrays(ob.data)
    return flex._at(m_inv @ paths._cad(ob, memo), v), t


def _is_coil(ob) -> bool:
    name = (ob.get(build.PROP_NAME, ob.name) or "").upper()
    return any(w in name for w in COIL_WORDS)


def _on_spool(scene, item, j, turning: set) -> list[int]:
    """The cable's contacts that lie on the spool (indices): on a part that turns with it, or carried by its joint."""
    out = []
    for i, c in enumerate(item.contacts):
        if (c.part is not None and c.part.name in turning) or c.carrier in (j.frame, j.motion):
            out.append(i)
    return out


def leave_direction(line: np.ndarray, a0: int, i0: int) -> np.ndarray:
    """The unit direction the cable leaves its spool at ``line[i0]``: the end of the spool's arc ``line[a0 … i0]``.

    Task 0184: taken from the arc itself (a second-order backward difference over its last three points, its last
    chord with two), never from the straight after it. When the next guide touches the coil, that straight is a
    fraction of a millimetre long or nothing, and its direction is rounding noise: on one kind of processor (AMD
    EPYC 7763) it pointed outwards and the carousel was read as wound the other way round – its turn, the arm and
    every leave point mirrored, and the tour's spool stop failed there only. With no arc on the spool (an end drawn
    on it), the first piece of the line."""
    def unit(v):
        n = float(np.linalg.norm(v))
        return v / n if n > 1e-9 else None

    p = np.asarray(line, dtype=float)
    if i0 - a0 >= 2:
        t = unit(3.0 * p[i0] - 4.0 * p[i0 - 1] + p[i0 - 2])
        if t is not None:
            return t
    if i0 - a0 >= 1:
        t = unit(p[i0] - p[i0 - 1])
        if t is not None:
            return t
    for k in range(i0 + 1, len(p)):             # (no arc: the first piece of the line that has a length)
        t = unit(p[k] - p[i0])
        if t is not None:
            return t
    return np.array([1.0, 0.0, 0.0])


def _leave_cad(scene, item, on: list[int], memo: dict):
    """Where and which way the CAD cable leaves the spool (world, CAD pose), and the point it runs to next (where it
    comes onto the first contact after the spool, else its end) with the object that carries that point."""
    from . import paths
    line, _s, res = paths._cad_path(scene, item, memo)
    if not len(line):
        raise SpoolError("The cable has no path in the CAD pose: use 'From CAD cable' in Cables and paths first")
    wheels = paths._wheels(item)
    wi = [k for k, c in enumerate(wheels) if any(item.contacts[i] == c for i in on)]
    if wi:
        last = max(wi)
        a0 = int(res["first"][last])
        i0 = a0 + int(res["counts"][last]) - 1
    else:
        last, a0, i0 = -1, 0, 0
    i0 = min(max(i0, 0), len(line) - 2)
    leave = line[i0]
    t = leave_direction(line, min(max(a0, 0), i0) if wi else i0, i0)
    after = last + 1
    if 0 <= after < len(wheels):                # where the cable comes onto it: what an arm holds over the turn
        k = int(res["first"][after])
        q, q_on = line[min(k, len(line) - 1)], wheels[after].carrier
    else:
        q, q_on = line[-1], item.b_part
    if float(np.linalg.norm(q - leave)) < 1e-6:            # (no free span: a hair further on, so it has a way)
        q = leave + 1e-4 * t
    return leave, t, q, q_on


def _read(scene, sp, item, j, memo: dict, hit=None) -> dict:
    """The spool's numbers from the meshes and the CAD cable (arrow coordinates). Returns a dict for the item."""
    from ..core import paths as P
    from . import winch
    A = _np_cad(j.frame, memo)
    zsign = 1
    if sp.kind == "CAROUSEL":                   # the layers grow away from the turntable: z that way
        inv0 = np.linalg.inv(A)
        coil0 = sp.coil if _alive(scene, sp.coil) else next(
            (item.contacts[i].part for i in _on_spool(scene, item, j, {o.name for o in _turning_parts(scene, j)})
             if item.contacts[i].part is not None and item.contacts[i].part != sp.part), None)
        v_t, _t = _mesh_in(sp.part, inv0, memo)
        if coil0 is not None and len(v_t):
            v_c, _t = _mesh_in(coil0, inv0, memo)
            if len(v_c) and float(v_c[:, 2].mean()) < float(v_t[:, 2].mean()):
                zsign = -1
    with flex._quiet(sp):
        sp.zsign = zsign
    A = A @ _flip(sp)
    inv = np.linalg.inv(A)
    turning = _turning_parts(scene, j)
    names = {o.name for o in turning}
    on = _on_spool(scene, item, j, names)
    on_start = bool(on) and on[0] == 0 or (item.a_part is not None and item.a_part.name in names)
    on_end = bool(on) and on[-1] == len(item.contacts) - 1 and not on_start
    both = bool(on) and on[0] == 0 and on[-1] == len(item.contacts) - 1 and \
        not (item.a_part is not None and item.a_part.name in names)
    if both:                                    # (task 0768: its only contacts are on the spool – which end is it?)
        on_start = on_end = False
    if not on_start and not on_end:             # an end drawn on the spool without a wrap: by where it is
        from . import paths
        line, _s, _res = paths._cad_path(scene, item, memo)
        if len(line):
            box = _turning_box(scene, turning, sp.coil, inv, memo)
            on_start = _near_box(flex._at(inv, line[0]), box, float(item.diameter))
            on_end = not on_start and _near_box(flex._at(inv, line[-1]), box, float(item.diameter))
    if on_end:
        return {"flip": True}                   # read from its other end (paths.read_cad asks wants_flip)
    if not on_start:
        raise SpoolError(f"The cable '{item.name}' does not start on this {sp.kind.lower()}: pick the cable that "
                         "comes off it, or click the drum or turntable it is wound on")
    leave, t, q, q_on = _leave_cad(scene, item, on, memo)
    L = flex._at(inv, leave)
    T = inv[:3, :3] @ t
    Q = flex._at(inv, q)
    rho_L, a_L = float(math.hypot(L[0], L[1])), float(L[2])
    hand = 1 if (L[0] * T[1] - L[1] * T[0]) >= 0.0 else -1
    d = float(item.diameter)
    coil = sp.coil if _alive(scene, sp.coil) else None
    if coil is None:
        cand = [item.contacts[i].part for i in on if item.contacts[i].part is not None]
        wound = winch.named_wire if sp.kind == "DRUM" else _is_coil
        cand += [o for o in turning if wound(o)]
        cand = [o for o in cand if o != sp.part and o.name in names and wound(o)]
        coil = cand[0] if cand else None
    out = {"hand": hand, "coil": coil, "leave": L, "q": Q, "q_on": q_on, "on": on}
    if sp.kind == "CAROUSEL":
        if coil is not None:
            v, _t = _mesh_in(coil, inv, memo)
            rho = np.hypot(v[:, 0], v[:, 1])
            out.update(r_in=float(rho.min()) + 0.5 * d, r_out=float(rho.max()) - 0.5 * d, a_bot=float(v[:, 2].min()))
        else:
            v, _t = _mesh_in(sp.part, inv, memo)
            rho = np.hypot(v[:, 0], v[:, 1])
            out.update(r_in=0.3 * float(rho.max()), r_out=0.9 * float(rho.max()), a_bot=float(v[:, 2].max()))
        top = -np.inf
        for o in turning:
            if o == coil:
                continue
            v, _t = _mesh_in(o, inv, memo)
            if len(v):
                top = max(top, float(v[:, 2].max()))
        out["a_top"] = top if np.isfinite(top) and top > out["a_bot"] + 2 * d else out["a_bot"] + 50.0 * d
        out["r_out"] = max(out["r_out"], out["r_in"] + d)
        return out
    # drum: the first layer's middle from the barrel, the flanges from what turns with it
    v, tr = _mesh_in(sp.part, inv, memo)
    if not len(v):
        raise SpoolError(f"'{sp.part.name}' has no shape to read the drum from")
    _place, seat = P.seat(v, tr, np.zeros(3), np.array([0.0, 0.0, 1.0]), a_L, 0.5 * d)
    if seat <= 0.0:
        surf = P.surface_radius(v, tr, np.zeros(3), np.array([0.0, 0.0, 1.0]), a_L, 2.0 * d)
        seat = surf + 0.5 * d if surf > 0.0 else max(rho_L - 0.5 * d, 0.5 * d)
    # a spiral or Lebus groove: the outline read all round shows its lands; the rope lies in the groove's bottom
    land = P.surface_radius(v, tr, np.zeros(3), np.array([0.0, 0.0, 1.0]), a_L, 2.0 * d)
    if land > 0.0:
        near = np.abs(v[:, 2] - a_L) < 2.0 * d
        rho = np.hypot(v[near, 0], v[near, 1])
        outer = rho[rho > land - 0.6 * d]
        if len(outer):
            bottom = float(outer.min())
            if land - bottom > 0.1 * d:
                seat = bottom + 0.5 * d
    seat = min(seat, rho_L) if rho_L > 0.0 else seat
    lo, hi, flange = -np.inf, np.inf, np.inf
    for o in turning:
        if o == coil:
            continue
        vv, _t = _mesh_in(o, inv, memo)
        if not len(vv):
            continue
        rho = np.hypot(vv[:, 0], vv[:, 1])
        big = rho > seat + 1.5 * d
        if not big.any():
            continue
        a = vv[big, 2]
        below, above = a[a < a_L], a[a > a_L]
        if len(below):
            lo = max(lo, float(below.max()))
            flange = min(flange, float(rho[big][a < a_L].max()))
        if len(above):
            hi = min(hi, float(above.min()))
            flange = min(flange, float(rho[big][a > a_L].max()))
    if not (np.isfinite(lo) and np.isfinite(hi)):
        if float(sp.barrel) > 0.0 and _flanges_over(scene, turning, coil, inv, memo, float(sp.barrel) + 0.005, a_L):
            raise SpoolError(f"The cable is too thick for this drum: its diameter ({ut.mm(d, 0)}) leaves no room "
                             "between the barrel and the flanges' edge – set a smaller Diameter in 4 Motion > Cables "
                             "and paths")
        raise SpoolError(f"No flanges found on both sides of where the cable leaves '{sp.part.name}': is it the "
                         "drum's barrel, and does its joint turn the flanges too?")
    out.update(r1=float(seat), a_lo=lo, a_hi=hi, r_max=float(flange) - 0.5 * d if np.isfinite(flange) else
               float(seat) + 20.0 * d)
    return out


def _flanges_over(scene, turning, coil, inv, memo, radius: float, a_L: float) -> bool:
    """Are there turning parts above and below ``a_L`` that reach beyond ``radius`` (flanges for a thin cable)?"""
    below = above = False
    for o in turning:
        if o == coil:
            continue
        vv, _t = _mesh_in(o, inv, memo)
        if not len(vv):
            continue
        big = np.hypot(vv[:, 0], vv[:, 1]) > radius
        if big.any():
            a = vv[big, 2]
            below = below or bool((a < a_L).any())
            above = above or bool((a > a_L).any())
    return below and above


def wants_flip(scene, item, line) -> bool:
    """paths.read_cad: should this cable's reading (``line``, world, CAD pose) be turned round so that it starts on
    the spool it comes off? (Its last point is on the spool and its first is not.)"""
    sp = of_cable(scene, item)
    j = _joint(scene, sp) if sp is not None else None
    if j is None or line is None or len(line) < 2:
        return False
    memo: dict = {}
    inv = np.linalg.inv(_np_cad(j.frame, memo))
    box = _turning_box(scene, _turning_parts(scene, j), None, inv, memo)
    d = float(item.diameter)
    return not _near_box(flex._at(inv, line[0]), box, d) and _near_box(flex._at(inv, line[-1]), box, d)


def _turning_box(scene, turning, coil, inv, memo) -> tuple:
    """(largest radius, lowest and highest place along the axis) of what turns with the spool (arrow coordinates)."""
    rmax, lo, hi = 0.0, np.inf, -np.inf
    for o in turning:
        v, _t = _mesh_in(o, inv, memo)
        if len(v):
            rmax = max(rmax, float(np.hypot(v[:, 0], v[:, 1]).max()))
            lo, hi = min(lo, float(v[:, 2].min())), max(hi, float(v[:, 2].max()))
    return rmax, lo, hi


def _near_box(p, box, d: float) -> bool:
    rmax, lo, hi = box
    return float(math.hypot(p[0], p[1])) <= rmax + d and lo - d <= float(p[2]) <= hi + d


def _np_cad(ob, memo: dict) -> np.ndarray:
    from . import paths
    return paths._cad(ob, memo)


# ---------------------------------------------------------------------------
# tables: the spool's turn and its followers against the cable's joint
# ---------------------------------------------------------------------------

def _follower_joint(scene, f):
    j = joints.find(scene, f.joint) if f.joint else None
    return j if j is not None and j.frame is not None and j.motion is not None else None


def _rides_on(ob, motion) -> bool:
    p = ob
    while p is not None:
        if p == motion:
            return True
        p = p.parent
    return False


def _axis_in(scene, sp, j, memo) -> tuple:
    """A joint's axis in the spool's frame: (origin (3,), direction (3,))."""
    inv = np.linalg.inv(frame_cad(scene, sp, memo))
    m = inv @ _np_cad(j.frame, memo)
    return m[:3, 3].copy(), m[:3, 2] / max(float(np.linalg.norm(m[:3, 2])), 1e-12)


def _keys(scene, sp, path, W0: float) -> np.ndarray:
    lo, hi = W0 - float(path.total), W0
    p = np.asarray(S.breaks(path, W0, lo, hi), dtype=float)
    return np.unique(np.concatenate([p, [lo, 0.0, hi]]))


def tables(scene, sp) -> dict:
    """{joint name: (p keys, values)} for the spool's turn and each follower (internal units: rad / m), and
    "psi" (p, the leave angle) for the tests. Raises SpoolError."""
    j = _joint(scene, sp)
    if j is None:
        raise SpoolError("Its turning joint is gone: make the drum or carousel again")
    memo: dict = {}
    path = path_of(scene, sp)
    W0 = float(sp.wound)
    p = _keys(scene, sp, path, W0)
    _phi, a, r, _layer = S.at(path, W0 - p)
    _phi0, a0, r0, _l0 = S.at(path, np.array([W0]))
    a0, r0 = float(a0[0]), float(r0[0])
    Q = np.array(sp.q, dtype=float)
    q_on = bpy.data.objects.get(sp.q_on) if sp.q_on else None
    out = {}
    arm_turns = {}                                  # joint name -> its turn about the spool's +z at each key
    q_xy = np.repeat(Q[None, :2], len(p), axis=0)
    for f in sp.followers:
        fj = _follower_joint(scene, f)
        if fj is None or f.mode != "ARM":
            continue
        c, n = _axis_in(scene, sp, fj, memo)
        if abs(abs(float(n[2])) - 1.0) > 1e-3:
            raise SpoolError(f"'{fj.name}' does not turn about an axis parallel to the {sp.kind.lower()}'s: it "
                             "cannot follow the layer as an arm")
        A0 = np.array(f.point[:2], dtype=float) if any(abs(x) > 0 for x in f.point) else Q[:2]
        h2 = max(float(A0 @ A0) - r0 * r0, 0.0)
        target = np.sqrt(r * r + h2)
        turn = np.zeros(len(p))
        k0 = int(np.argmin(np.abs(p)))
        prev = 0.0
        for idx in list(range(k0, len(p))) + list(range(k0 - 1, -1, -1)):
            if idx == k0 - 1:
                prev = float(turn[k0])
            ang = S.arm_angle(np.zeros(2), c[:2], A0, float(target[idx]), prefer=prev)
            turn[idx] = prev if not np.isfinite(ang) else float(ang)
            prev = turn[idx]
        arm_turns[fj.name] = turn
        out[fj.name] = (p, turn * float(np.sign(n[2])))
        if q_on is not None and _rides_on(q_on, fj.motion):
            cs, sn = np.cos(turn), np.sin(turn)
            rel = Q[:2] - c[:2]
            q_xy = c[None, :2] + np.stack([cs * rel[0] - sn * rel[1], sn * rel[0] + cs * rel[1]], axis=1)
    rho = np.hypot(q_xy[:, 0], q_xy[:, 1])
    alpha = np.unwrap(np.arctan2(q_xy[:, 1], q_xy[:, 0]))
    psi = np.asarray(S.tangency(rho, alpha, r, int(sp.hand)), dtype=float)
    k0 = int(np.argmin(np.abs(p)))
    psi = np.unwrap(psi)
    theta = np.asarray(S.angle_table(path, W0, psi, p), dtype=float)
    out[j.name] = (p, theta * float(sp.zsign))         # (the joint turns about its arrow's z)
    out["psi"] = (p, psi)
    for f in sp.followers:
        fj = _follower_joint(scene, f)
        if fj is None or f.mode == "ARM":
            continue
        c, n = _axis_in(scene, sp, fj, memo)
        if f.mode == "ACROSS":
            if fj.kind != "SLIDE":
                raise SpoolError(f"'{fj.name}' is a rotate joint: only a slide joint can follow across the drum")
            out[fj.name] = (p, (a - float(sp.leave[2])) * float(n[2]))     # (CAD: it stands over the CAD leave)
        else:
            if fj.kind != "ROTATE" or abs(abs(float(n[2])) - 1.0) > 1e-3:
                raise SpoolError(f"'{fj.name}' must be a rotate joint with an axis parallel to the "
                                 f"{sp.kind.lower()}'s to follow along the turn")
            turn = psi - psi[k0]
            for name, at in arm_turns.items():
                aj = joints.find(scene, name)
                if aj is not None and _rides_on(fj.frame, aj.motion):
                    turn = turn - at
            out[fj.name] = (p, turn * float(np.sign(n[2])))
    return out


THIN = 0.0005     # m: a drum's table keeps the leave point (and a follower) within this of exact (task 0409, ``thin``)


def thin(x, y, tol: float, fixed=None):
    """The keys of a piecewise-straight table (x rising) that are needed to stay within ``tol`` of every key
    (Ramer-Douglas-Peucker on the values, measured up and down): a drum riding over its crossings (task 0409) has
    a key every 15° of turn or less, and Blender's driver curves cost per key (the public demo's crane drum: 3,011 keys,
    the frame +22 %; kept to ``THIN`` at the leave point: ~500 keys). Gives the indices kept (the first and the last
    always). ``fixed`` (bool mask, task 0501) marks keys that stay whatever the tolerance: where the eased move of a
    crossover starts or stops, so a level wind stands exactly still in the parallel runs between."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    n = len(x)
    if n <= 2:
        return np.arange(n)
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    todo = [(0, n - 1)]
    if fixed is not None:
        keep |= np.asarray(fixed, dtype=bool)
        at = np.flatnonzero(keep)
        todo = [(int(i), int(j)) for i, j in zip(at[:-1], at[1:])]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        xs, ys = x[i + 1:j], y[i + 1:j]
        line = y[i] + (y[j] - y[i]) * (xs - x[i]) / (x[j] - x[i])
        err = np.abs(ys - line)
        k = int(np.argmax(err))
        if err[k] > tol:
            m = i + 1 + k
            keep[m] = True
            todo += [(i, m), (m, j)]
    return np.flatnonzero(keep)


def _edge_keys(path, W0: float, sign: float, x) -> np.ndarray:
    """Bool mask of the table keys ``x`` (the cable joint's values) that lie where the path's pieces change kind – a
    Lebus crossover zone's edges, a climb (task 0501): ``thin`` keeps them, or a parallel run's level wind creeps."""
    kinds = np.asarray(path.kind)
    if len(kinds) < 2 or path.c is None:
        return np.zeros(len(x), dtype=bool)
    change = kinds[:-1] != kinds[1:]
    pay = sign * (W0 - np.asarray(path.L1)[:-1][change])
    if not len(pay):
        return np.zeros(len(x), dtype=bool)
    x = np.asarray(x, dtype=float)
    idx = np.clip(np.searchsorted(x, pay), 1, len(x) - 1)
    near = np.where(np.abs(x[idx - 1] - pay) <= np.abs(x[idx] - pay), idx - 1, idx)
    fixed = np.zeros(len(x), dtype=bool)
    fixed[near[np.abs(x[near] - pay) < 1e-6]] = True
    return fixed


def _write_tables(scene, sp, tab=None) -> list[str]:
    it = _cable(scene, sp)
    _top, k, c, sign = _pay_map(scene, sp)
    if it is None or _top is None or abs(k) < 1e-300:
        raise SpoolError("The cable's speed joint is gone: check the cable in Cables and paths")
    tab = tab if tab is not None else tables(scene, sp)
    owner = f"spool:{sp.name}"
    path = path_of(scene, sp)
    reach = max(float(np.max(path.r1)), float(np.max(path.r0)), 1e-3)
    W0 = float(sp.wound)
    notes = []
    for name, (p, y) in tab.items():
        if name == "psi":
            continue
        j = joints.find(scene, name)
        if j is None:
            continue
        from . import second_end                        # (task 0532g: it stands still once the end came off)
        off = second_end.off_at(it)
        if off < float(np.max(p)):
            y = np.append(np.asarray(y, dtype=float)[p < off], np.interp(off, p, y))
            y = np.append(y, y[-1])
            p = np.concatenate([p[p < off], [off, off + 1e4]])
        x = sign * p                                    # the cable joint's own value at each key
        order = np.argsort(x)
        x, y = x[order], np.asarray(y, dtype=float)[order]
        keep = np.r_[True, np.diff(x) > 1e-9]
        x, y = x[keep], y[keep]
        if sp.kind == "DRUM":       # (a turn: THIN along the outermost layer's circle; a slide: THIN)
            keep = thin(x, y, THIN / reach if j.kind == "ROTATE" else THIN, fixed=_edge_keys(path, W0, sign, x))
            keep = np.union1d(keep, [int(np.argmin(np.abs(x)))])      # (the CAD pose, nothing paid out: exact)
            x, y = x[keep], y[keep]
        joints.set_table(scene, j, it.joint, x, y, owner)
    return notes


def _drop_tables(scene, sp, names=None) -> None:
    owner = f"spool:{sp.name}"
    for name in [x.name for x in scene.fresing.joints]:       # (a coupling may change the list)
        j = joints.find(scene, name)
        if j is not None and j.couple_table == owner and (names is None or name in names):
            joints.set_follows(scene, j, "")


# ---------------------------------------------------------------------------
# drawing the rope on the spool
# ---------------------------------------------------------------------------

def _math(b, op: str, x, y=None, z=None):
    n = b.new("ShaderNodeMath", operation=op)
    for k, v in enumerate((x, y, z)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = float(v)
        else:
            b.link(v, n.inputs[k])
    return n.outputs[0]


def _build_tree(ng) -> None:
    """The rope on the spool: the wound path's points (attribute ``fr_L``, metres from the anchor) from Start to End.
    Each point is kept or dropped by its own length (Trim Curve adds the pieces' lengths up in 32-bit numbers: on a
    rope of 60 m its cut came out 1.7 mm too far); the first point beyond End is moved back onto End along its piece,
    so the rope ends exactly there."""
    from . import paths
    b = flex._Nodes(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(gin.outputs["Shapes"], info.inputs["Object"])
    geo = flex._sock(info.outputs, "Geometry")
    src = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
    src.inputs["Name"].default_value = S_ATTR
    L = flex._sock(src.outputs, "Attribute")
    idx = b.new("GeometryNodeInputIndex").outputs[0]
    prev = _math(b, "MAXIMUM", _math(b, "SUBTRACT", idx, 1.0), 0.0)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    sp_ = b.new("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT")
    b.link(geo, sp_.inputs["Geometry"])
    b.link(pos, flex._sock(sp_.inputs, "Value"))
    b.link(prev, sp_.inputs["Index"])
    p_prev = flex._sock(sp_.outputs, "Value")
    sl = b.new("GeometryNodeSampleIndex", data_type="FLOAT", domain="POINT")
    b.link(geo, sl.inputs["Geometry"])
    b.link(L, flex._sock(sl.inputs, "Value"))
    b.link(prev, sl.inputs["Index"])
    l_prev = flex._sock(sl.outputs, "Value")
    end = gin.outputs["End"]
    # t = (End - L_prev) / (L - L_prev), the first point past End goes back to there
    t = _math(b, "DIVIDE", _math(b, "SUBTRACT", end, l_prev), _math(b, "MAXIMUM", _math(b, "SUBTRACT", L, l_prev), 1e-9))
    mix = b.new("ShaderNodeMix", data_type="VECTOR", clamp_factor=True)
    b.link(t, mix.inputs["Factor"])
    b.link(p_prev, mix.inputs[4])
    b.link(pos, mix.inputs[5])
    past = b.new("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN")
    b.link(L, past.inputs[0])
    b.link(end, past.inputs[1])
    setp = b.new("GeometryNodeSetPosition")
    b.link(geo, setp.inputs["Geometry"])
    b.link(past.outputs[0], setp.inputs["Selection"])
    b.link(mix.outputs[1], setp.inputs["Position"])
    store_l = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    store_l.inputs["Name"].default_value = S_ATTR
    b.link(setp.outputs[0], store_l.inputs["Geometry"])
    b.link(past.outputs[0], store_l.inputs["Selection"])
    b.link(end, flex._sock(store_l.inputs, "Value"))
    # drop: before Start, and every point whose piece starts past End (only the first one past it stays)
    gone_after = b.new("FunctionNodeCompare", data_type="FLOAT", operation="GREATER_THAN")
    b.link(l_prev, gone_after.inputs[0])
    b.link(end, gone_after.inputs[1])
    gone_before = b.new("FunctionNodeCompare", data_type="FLOAT", operation="LESS_THAN")
    b.link(L, gone_before.inputs[0])
    b.link(gin.outputs["Start"], gone_before.inputs[1])
    gone = b.new("FunctionNodeBooleanMath", operation="OR")
    b.link(gone_after.outputs[0], gone.inputs[0])
    b.link(gone_before.outputs[0], gone.inputs[1])
    cut = b.new("GeometryNodeDeleteGeometry", domain="POINT")
    b.link(store_l.outputs[0], cut.inputs["Geometry"])
    b.link(gone.outputs[0], cut.inputs["Selection"])
    _tube(b, gin, gout, cut.outputs[0])


def _tube(b, gin, gout, mesh) -> None:
    """The tube along a polyline mesh whose points carry ``fr_L``: the cable look's attribute (cos, sin of the
    profile's angle, s = L - Wound), the material slot. Shared by the moving rope and the full layers."""
    from . import paths
    curve = b.new("GeometryNodeMeshToCurve")
    b.link(mesh, curve.inputs["Mesh"])
    src2 = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
    src2.inputs["Name"].default_value = S_ATTR
    s_val = _math(b, "SUBTRACT", flex._sock(src2.outputs, "Attribute"), gin.outputs["Wound"])   # the look's s
    path, along = paths._capture(b, curve.outputs[0], s_val)
    circle = b.new("GeometryNodeCurvePrimitiveCircle")
    b.link(gin.outputs["Sides"], circle.inputs["Resolution"])
    b.link(gin.outputs["Radius"], circle.inputs["Radius"])
    profile, share = paths._capture(b, circle.outputs["Curve"], b.new("GeometryNodeSplineParameter").outputs["Factor"])
    tube = b.new("GeometryNodeCurveToMesh")
    b.link(path, tube.inputs["Curve"])
    b.link(profile, tube.inputs["Profile Curve"])
    tube.inputs["Fill Caps"].default_value = True
    phi = b.new("ShaderNodeMath", operation="MULTIPLY")
    b.link(share, phi.inputs[0])
    phi.inputs[1].default_value = 2.0 * math.pi
    cos, sin = b.new("ShaderNodeMath", operation="COSINE"), b.new("ShaderNodeMath", operation="SINE")
    b.link(phi.outputs[0], cos.inputs[0])
    b.link(phi.outputs[0], sin.inputs[0])
    xyz = b.new("ShaderNodeCombineXYZ")
    b.link(cos.outputs[0], xyz.inputs["X"])
    b.link(sin.outputs[0], xyz.inputs["Y"])
    b.link(along, xyz.inputs["Z"])
    store = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
    store.inputs["Name"].default_value = cable_looks.ATTR
    b.link(tube.outputs[0], store.inputs["Geometry"])
    b.link(xyz.outputs[0], flex._sock(store.inputs, "Value"))
    b.link(flex._slot(b, flex._shade(b, store.outputs[0])), gout.inputs[0])


def _tree():
    ng = bpy.data.node_groups.get(TREE)
    if ng is not None and ng.get(TAG) == VERSION:
        return ng
    if ng is not None:
        ng.name = TREE + " old"
    ng = bpy.data.node_groups.new(TREE, "GeometryNodeTree")
    ng[TAG] = VERSION
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for name, kind in _INPUTS:
        ng.interface.new_socket(name, in_out="INPUT", socket_type=kind)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    _build_tree(ng)
    _STATE["inputs"].pop(TREE, None)
    return ng


def _build_layer_tree(ng) -> None:
    """A full layer: its own polyline (points with ``fr_L``) swept into the tube – no time, nothing driven."""
    b = flex._Nodes(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    _tube(b, gin, gout, gin.outputs[0])


def _layer_tree():
    ng = bpy.data.node_groups.get(LAYER_TREE)
    if ng is not None and ng.get(TAG) == LAYER_VERSION:
        return ng
    if ng is not None:
        ng.name = LAYER_TREE + " old"
    ng = bpy.data.node_groups.new(LAYER_TREE, "GeometryNodeTree")
    ng[TAG] = LAYER_VERSION
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for name, kind in _LAYER_INPUTS:
        ng.interface.new_socket(name, in_out="INPUT", socket_type=kind)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    _build_layer_tree(ng)
    _STATE["inputs"].pop(LAYER_TREE, None)
    return ng


def _hide_tree():
    """A tree that gives nothing: the CAD coil's shape is gone while the spool draws the rope."""
    ng = bpy.data.node_groups.get(HIDE_TREE)
    if ng is not None and ng.get(TAG) == VERSION:
        return ng
    ng = bpy.data.node_groups.new(HIDE_TREE, "GeometryNodeTree")
    ng[TAG] = VERSION
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.new("NodeGroupInput")
    ng.nodes.new("NodeGroupOutput")
    return ng


def _inputs(ng) -> dict:
    out = _STATE["inputs"].get(ng.name)
    if out is None:
        out = {s.name: s.identifier for s in ng.interface.items_tree
               if getattr(s, "item_type", "SOCKET") == "SOCKET" and s.in_out == "INPUT"}
        _STATE["inputs"][ng.name] = out
    return out


def _made(scene, sp, what: str):
    """The object this spool made for ``what`` ("rope", "shapes"; "solid" in projects before task 0174), or None."""
    for ob in bpy.data.objects:
        if ob.get(TAG) == sp.name and ob.get("fr_spool_role") == what:
            return ob
    return None


def layer_objects(scene, sp) -> list:
    """The static objects of the full layers (task 0174), by layer: [layer 1, layer 2 …]."""
    out = [ob for ob in bpy.data.objects if ob.get(TAG) == sp.name and ob.get("fr_spool_role") == "layer"]
    return sorted(out, key=lambda ob: int(ob.get("fr_spool_layer", 0)))


def _remove_object(ob) -> None:
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def _remove_made(scene, sp) -> None:
    for what in ("rope", "shapes", "solid"):
        ob = _made(scene, sp, what)
        if ob is not None:
            _remove_object(ob)
    for ob in layer_objects(scene, sp):
        _remove_object(ob)


COLLECTION = "FR spools"


def _own_collection(scene):
    """The collection the drawn ropes and layers are in: their own, so a model update (which sets aside the
    collections that hold only the old model) is not held up by them."""
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _hide_driver(ob, part, prop: str) -> None:
    try:
        ob.driver_remove(prop)
    except TypeError:
        pass
    drv = ob.driver_add(prop).driver
    drv.type = "MAX"
    for name, target, path in (("part", part, "hide_render"), ("off", ob, f'["{OFF}"]')):
        var = drv.variables.new()
        var.name = name
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "OBJECT"
        var.targets[0].id = target
        var.targets[0].data_path = path


def _new_made(scene, sp, what: str, parent, mesh=None):
    me = mesh or bpy.data.meshes.new(f"FR spool {what} {label(sp)}")
    ob = bpy.data.objects.new(f"FR spool {what} {label(sp)}" if what != "rope" else f"FR spool {label(sp)}", me)
    ob[TAG] = sp.name
    ob["fr_spool_role"] = what
    ob[build.PROP_KIND] = KIND
    ob[OFF] = 0
    if what == "shapes":
        flex._collection(scene).objects.link(ob)
        ob.hide_viewport = ob.hide_render = ob.hide_select = True
        return ob
    _own_collection(scene).objects.link(ob)    # (not the model's: a model update sets the model's aside)
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.hide_select = True
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3
    _hide_driver(ob, parent, "hide_render")
    _hide_driver(ob, parent, "hide_viewport")
    return ob


def _driver(ob, path: str, source, expr: str, index: int = -1):
    try:
        ob.driver_remove(path, index)
    except TypeError:
        pass
    fc = ob.driver_add(path, index) if index >= 0 else ob.driver_add(path)
    joints._scripted(fc, source, expr)
    return fc


def _step_driver(ob, path: str, source, xs, ys, index: int = -1) -> None:
    """A driver whose value steps: ys[i] from xs[i] on (CONSTANT keys), read from ``source``'s value + 2.0."""
    xs, ys, k = joints.table_keys(xs, ys)
    fc = _driver(ob, path, source, joints.expression(k, joints.BIAS), index)
    kp = fc.keyframe_points
    kp.clear()
    n = len(xs)
    kp.add(n)
    co = np.empty(2 * n, dtype=np.float32)
    co[0::2] = np.asarray(xs, dtype=float) + joints.BIAS
    co[1::2] = ys
    kp.foreach_set("co", co)
    const = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["CONSTANT"].value
    kp.foreach_set("interpolation", np.full(n, const, dtype=np.int32))
    fc.extrapolation = "CONSTANT"


def _steps(scene, sp, path, W0: float, value) -> tuple:
    """(x keys of the cable joint, values) of a quantity that steps with the layers: ``value(L_low, solid)``."""
    _top, k, c, sign = _pay_map(scene, sp)
    lo, hi = W0 - float(path.total), W0
    pb = np.unique(np.concatenate([np.asarray(S.stack_breaks(path, W0, lo, hi, DRAWN[sp.kind]), dtype=float),
                                   [lo, hi]]))
    xb = np.sort((sign * pb - c) / k)
    edges = np.concatenate([[xb[0] - 1e6], xb, [xb[-1] + 1e6]])
    mids = 0.5 * (edges[:-1] + edges[1:])
    pm = _off(_cable(scene, sp), sign * (k * mids + c))
    L_low, solid = S.stack(path, W0, pm, DRAWN[sp.kind])
    vals = np.asarray(value(np.asarray(L_low, dtype=float), np.asarray(solid, dtype=float)), dtype=float)
    keys = edges[:-1].copy()
    keep = np.r_[True, np.abs(np.diff(vals)) > 1e-9]
    return keys[keep], vals[keep]


def _owner_matrix(scene, sp, memo: dict) -> np.ndarray:
    """Spool frame (with its phase) -> the coordinates of the clicked part (what the rope object hangs on)."""
    j = _joint(scene, sp)
    return np.linalg.inv(_np_cad(sp.part, memo)) @ frame_cad(scene, sp, memo) @ _rz(float(sp.phase))


def _layer_driver(ob, path: str, part, source, A: float, B: float, T: float, W_left: float = -1e9) -> None:
    """``ob``'s ``path`` (hide_viewport / hide_render) = max(the part hidden in renders, the spool off,
    W0 - p <= T): a simple expression of the cable joint's value (``a``), W0 - p = A a + B."""
    try:
        ob.driver_remove(path)
    except TypeError:
        pass
    fc = ob.driver_add(path)
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    drv = fc.driver
    drv.type = "SCRIPTED"
    for name, target, data_path in (("a", source, joints.COUPLING_PATH), ("h", part, "hide_render"),
                                    ("o", ob, f'["{OFF}"]')):
        var = drv.variables.new()
        var.name = name
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "OBJECT"
        var.targets[0].id = target
        var.targets[0].data_path = data_path
    e = joints.expression(A, B)
    if W_left > T:
        e = f"{float(T) + 1.0!r}"               # (task 0532g: this layer never empties)
    drv.expression = f"max(h, o, {e} <= {float(T)!r})"


def _hide_static(ob, part) -> None:
    """A layer object with no cable joint to read: shown with its part (as the rope)."""
    for prop in ("hide_viewport", "hide_render"):
        _hide_driver(ob, part, prop)


def _write_layers(scene, sp, path, M, scale: float, top, k: float, c: float, sign: float) -> None:
    """The full layers' static objects: one per layer below the top one, its own mesh that layer's stretch of the
    drawing polyline (in the clicked part's coordinates, ``fr_L`` = metres from the anchor), the tube made once by
    "FR spool layer", shown by a driver while the leave point lies above it (``S.layer_shows``)."""
    n = int(path.layer_count) - 1
    have = {int(ob.get("fr_spool_layer", -1)): ob for ob in layer_objects(scene, sp)}
    for kk, ob in list(have.items()):
        if not 0 <= kk < n:
            _remove_object(ob)
            have.pop(kk)
    if n <= 0:
        return
    pts, Ls = polyline_of(scene, sp)
    spans = S.layer_spans(path)
    shows = S.layer_shows(path)
    W0 = float(sp.wound)
    tree = _layer_tree()
    ins = _inputs(tree)
    key = repr((_cache_key(scene, sp), round(sag_of(scene, sp), 9), [round(v, 9) for v in M.reshape(-1)]))
    for kk in range(n):
        ob = have.get(kk)
        if ob is None:
            ob = _new_made(scene, sp, "layer", sp.part, bpy.data.meshes.new(f"FR spool layer {kk + 1} {label(sp)}"))
            ob.name = f"FR spool layer {kk + 1} {label(sp)}"
            ob["fr_spool_layer"] = kk
        if ob.parent != sp.part:
            ob.parent = sp.part
            ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)
        if ob.get("fr_layer_key") != key:               # its stretch of the polyline (exactly the moving rope's points)
            i0 = max(int(np.searchsorted(Ls, spans[kk, 0] - 1e-9, side="left")), 0)
            i1 = min(int(np.searchsorted(Ls, spans[kk, 1] + 1e-9, side="right")), len(Ls))
            i1 = max(i1, i0 + 2)
            p_, l_ = pts[i0:i1], Ls[i0:i1]
            m = len(p_)
            me = bpy.data.meshes.new(ob.name)
            me.vertices.add(m)
            me.vertices.foreach_set("co", np.ascontiguousarray(flex._at(M, p_), np.float32).reshape(-1))
            me.edges.add(m - 1)
            me.edges.foreach_set("vertices", np.c_[np.arange(m - 1), np.arange(1, m)].astype(np.int32).reshape(-1))
            me.attributes.new(S_ATTR, "FLOAT", "POINT").data.foreach_set("value", l_.astype(np.float32))
            me.update()
            old = ob.data
            ob.data = me
            if old is not None and old.users == 0:
                bpy.data.meshes.remove(old)
            ob["fr_layer_key"] = key
        mod = ob.modifiers.get(LAYER_MOD)
        if mod is None or mod.type != "NODES":
            mod = ob.modifiers.new(LAYER_MOD, "NODES")
        if mod.node_group != tree:
            mod.node_group = tree
        flex._put(mod, ins["Radius"], 0.5 * diameter(scene, sp) / scale)
        flex._put(mod, ins["Sides"], SIDES[sp.kind])
        flex._put(mod, ins["Wound"], W0)
        ob[OFF] = 0 if sp.enabled else 1
        if top is not None and top.motion is not None:
            for prop in ("hide_viewport", "hide_render"):
                _layer_driver(ob, prop, sp.part, top.motion, -sign * k, W0 - sign * c, float(shows[kk]),
                              W0 - float(_off(_cable(scene, sp), 1e9)))
        else:
            _hide_static(ob, sp.part)
        _materials(scene, sp, ob)


def _solid_mesh(sp, path, scene) -> bpy.types.Mesh:
    """(The web page's stand-in for the full layers, task 0174; the app drew it until 0.2.13x.) A unit sleeve (drum: radius 1 between the flanges) or a unit ring (carousel: height 1 from the coil's
    bottom), in its own frame: scaling it in x, y (drum) or z (carousel) gives the full layers' solid."""
    d = diameter(scene, sp)
    n = 96
    t = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    if sp.kind == "DRUM":
        z0, z1 = float(sp.a_lo), float(sp.a_hi)
        rings = [(1.0, z0), (1.0, z1)]
        inner = 0.0
    else:
        z0, z1 = 0.0, 1.0
        r_lo, r_hi = S.ring_radii(core_spool(scene, sp))      # (an Archimedean spiral leaves half a band free)
        rings = [(r_hi, z0), (r_hi, z1)]
        inner = r_lo
    verts = []
    for r, z in rings:
        verts += [(r * math.cos(a), r * math.sin(a), z) for a in t]
    if inner > 0.0:
        for z in (z1, z0):
            verts += [(inner * math.cos(a), inner * math.sin(a), z) for a in t]
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((k, k2, n + k2, n + k))                     # outside
    if inner > 0.0:
        for k in range(n):
            k2 = (k + 1) % n
            faces.append((n + k, n + k2, 2 * n + k2, 2 * n + k))         # top
            faces.append((2 * n + k, 2 * n + k2, 3 * n + k2, 3 * n + k))  # inside
            faces.append((3 * n + k, 3 * n + k2, k2, k))                   # bottom
    else:
        faces.append(tuple(range(n - 1, -1, -1)))
        faces.append(tuple(range(n, 2 * n)))
    me = bpy.data.meshes.new(f"FR spool solid {label(sp)}")
    me.from_pydata(verts, [], faces)
    me.shade_flat()
    me.update()
    return me


# ---------------------------------------------------------------------------
# the web 3D model (task 0174): the moving top layer + a solid for the full layers below
# ---------------------------------------------------------------------------

def web_begin(scene) -> list:
    """For a web 3D export: the full layers' static objects would be the whole coil in the file (the demo's carousel:
    over a million points, tens of MB), so the page shows the moving rope on its layer and, below it, one solid for
    the full layers as they are at the frame shown (a sleeve on a drum, a ring on a carousel) – as the app drew them
    before task 0174. Makes those solids (role "solid", shown) and returns their names; ``web_end`` removes them."""
    made = []
    for ob in [o for o in bpy.data.objects if o.get(TAG) and o.get("fr_spool_role") == "solid"]:
        _remove_object(ob)                          # (one left from an export before)
    for sp in scene.fresing.spools:
        if not sp.enabled or _joint(scene, sp) is None or not _alive(scene, sp.part) or _made(scene, sp, "rope") is None:
            continue
        path = path_of(scene, sp)
        W0 = float(sp.wound)
        _L_low, size = S.stack(path, W0, np.array([payout(scene, sp)]), DRAWN[sp.kind])
        size = float(np.asarray(size).reshape(-1)[0])
        if size <= 0.0:
            continue
        memo: dict = {}
        M = _owner_matrix(scene, sp, memo)
        scale = float(np.cbrt(abs(np.linalg.det(M[:3, :3])))) or 1.0
        ob = _new_made(scene, sp, "solid", sp.part, _solid_mesh(sp, path, scene))
        for prop in ("hide_viewport", "hide_render"):
            try:
                ob.driver_remove(prop)
            except TypeError:
                pass
        F = M.copy()
        if sp.kind == "CAROUSEL":
            F = M @ np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, float(sp.a_bot)], [0, 0, 0, 1.0]])
        loc, rot, _sc = Matrix([list(r) for r in F]).decompose()
        ob.matrix_basis = Matrix.LocRotScale(loc, rot, None)
        if sp.kind == "DRUM":
            ob.scale = (size / scale, size / scale, 1.0 / scale)
        else:
            ob.scale = (1.0 / scale, 1.0 / scale, size / scale)
        ob.hide_viewport = ob.hide_render = bool(sp.part.hide_render)
        _materials(scene, sp, ob)
        made.append(ob.name)
    if made:
        bpy.context.view_layer.update()
    return made


def web_end(scene, made: list) -> None:
    """The export is done: its solids are hidden at once and removed a moment later (the export's own lists still
    name them while it finishes); a solid left over (a file saved meanwhile) goes at the next drawing or opening."""
    for name in made or ():
        ob = bpy.data.objects.get(name)
        if ob is not None and ob.get("fr_spool_role") == "solid":
            ob.hide_viewport = ob.hide_render = True
    names = list(made or ())

    def later():
        for name in names:
            ob = bpy.data.objects.get(name)
            if ob is not None and ob.get("fr_spool_role") == "solid":
                _remove_object(ob)
        return None
    if names and not bpy.app.background:
        bpy.app.timers.register(later, first_interval=0.5)
    # (a script has no timer to wait for, and the export's own lists still name the solids when it ends: they go at the
    # next save – ``web_sweep``, task 0187 bug hunt 6 row 11 – or the next drawing)


def web_sweep() -> int:
    """Before a save: the hidden solids a web export left behind (``web_end`` hid them; without a window no timer
    removes them) are removed, so they never reach the file. Returns how many."""
    gone = [ob for ob in bpy.data.objects if ob.get(TAG) and ob.get("fr_spool_role") == "solid" and ob.hide_viewport]
    for ob in gone:
        _remove_object(ob)
    return len(gone)


def follow_look(scene, item) -> None:
    """The cable's look changed (paths.py): its spool's rope and full layers take it at once (task 0158)."""
    sp = of_cable(scene, item)
    if sp is None:
        return
    for ob in [_made(scene, sp, "rope")] + layer_objects(scene, sp):
        if ob is not None:
            _materials(scene, sp, ob)
            ob.update_tag()


def _materials(scene, sp, ob) -> None:
    it = _cable(scene, sp)
    part = it.part if it is not None else None
    mats = [s.material for s in part.material_slots] if _alive(scene, part) else []
    me = ob.data
    # on the object, as the cable part has it: a shape made by nodes brings an empty slot of its own (flex._slot)
    # that only an object's material fills
    while len(me.materials) < max(len(mats), 1):
        me.materials.append(None)
    for k, slot in enumerate(ob.material_slots):
        if slot.link != "OBJECT":
            slot.link = "OBJECT"
        m = mats[k] if k < len(mats) else None
        if slot.material != m:
            slot.material = m
    for key in cable_looks.PROPS:               # the look and (served cable, task 0158) its yarn and bands
        if _alive(scene, part) and key in part:
            idprops.store_array(ob, key, np.asarray(part[key], dtype=float))
        elif key in ob:
            del ob[key]
    ob[cable_looks.PAY] = cable_looks.PAY_BIAS


def _window(scene, sp, p_lo: float, p_hi: float) -> tuple:
    """(first, last + 1): the stretch of the whole drawing polyline that payouts from p_lo to p_hi can show, with a
    layer more at each end (the Geometry Nodes pass over every stored point at every frame: a carousel holds tens of
    kilometres)."""
    path = path_of(scene, sp)
    pts, Ls = polyline_of(scene, sp)
    W0 = float(sp.wound)
    L_low = float(np.min(np.atleast_1d(S.stack(path, W0, np.array([p_hi]), DRAWN[sp.kind])[0])))
    L_top = W0 - p_lo
    _phi, _a, _r, k = S.at(path, np.array([min(max(L_top, 0.0), float(path.total))]))
    k = int(np.asarray(k).reshape(-1)[0])
    margin = max(float(S.layer_end(path, k) - S.layer_start(path, k)), 1.0)
    a, b = max(L_low - margin, 0.0), min(L_top + margin, float(path.total))
    i0 = max(int(np.searchsorted(Ls, a, side="right")) - 1, 0)
    i1 = min(int(np.searchsorted(Ls, b, side="left")) + 1, len(Ls))
    return i0, max(i1, i0 + 2)


def _write_window(scene, sp, p_lo: float, p_hi: float, M=None) -> None:
    """The shapes mesh: the stretch of the polyline for payouts p_lo … p_hi (with edges), in the clicked part's
    coordinates, fr_L = metres from the anchor. Exactly the whole polyline's points, so the drawn rope ends where
    ``rope_point`` says."""
    if M is None:
        M = _owner_matrix(scene, sp, {})
    pts, Ls = polyline_of(scene, sp)
    i0, i1 = _window(scene, sp, p_lo, p_hi)
    pts, Ls = pts[i0:i1], Ls[i0:i1]
    sh = _made(scene, sp, "shapes")
    if sh is None:
        sh = _new_made(scene, sp, "shapes", None)
        flex._made_live()                       # (made by a live update: an undo step follows it, task 0682)
    n = len(pts)
    me = sh.data                                # the same mesh, rewritten in place: the cable's live update writes it
    if me is None:                              # after the last undo step (task 0682, crash hunt 0670 C3 / C4)
        me = bpy.data.meshes.new(sh.name)
        sh.data = me
        flex._made_live()
    flex.fit_points(me, n, ((S_ATTR, "FLOAT"),), edges=max(n - 1, 0))
    me.vertices.foreach_set("co", np.ascontiguousarray(flex._at(M, pts), np.float32).reshape(-1))
    e = np.c_[np.arange(n - 1), np.arange(1, n)].astype(np.int32)
    me.edges.foreach_set("vertices", e.reshape(-1))
    me.attributes[S_ATTR].data.foreach_set("value", Ls.astype(np.float32))
    me.update()
    sh["fr_window"] = [float(Ls[0]), float(Ls[-1])]
    sh["fr_window_key"] = repr(_cache_key(scene, sp))


def _window_holds(scene, sp, p: float) -> bool:
    sh = _made(scene, sp, "shapes")
    if sh is None or "fr_window" not in sh or sh.get("fr_window_key") != repr(_cache_key(scene, sp)):
        return False
    a, b = (float(v) for v in sh["fr_window"])
    path = path_of(scene, sp)
    W0 = float(sp.wound)
    L_low = float(np.min(np.atleast_1d(S.stack(path, W0, np.array([p]), DRAWN[sp.kind])[0])))
    L_on = min(max(W0 - p, 0.0), float(path.total))
    return a <= L_low + 1e-9 and L_on <= b + 1e-9


def _draw(scene, sp) -> None:
    """The rope object, its shapes, its drivers; the full layers' objects; the CAD coil hidden."""
    j = _joint(scene, sp)
    it = _cable(scene, sp)
    if j is None or it is None or not _alive(scene, sp.part):
        return
    memo: dict = {}
    path = path_of(scene, sp)
    W0 = float(sp.wound)
    M = _owner_matrix(scene, sp, memo)
    scale = float(np.cbrt(abs(np.linalg.det(M[:3, :3])))) or 1.0
    p_now = payout(scene, sp)
    _write_window(scene, sp, p_now, p_now, M)
    sh = _made(scene, sp, "shapes")
    # the rope object and its modifier
    rope = _made(scene, sp, "rope") or _new_made(scene, sp, "rope", sp.part)
    if rope.parent != sp.part:
        rope.parent = sp.part
        rope.matrix_parent_inverse = Matrix.Identity(4)
    rope.matrix_basis = Matrix.Identity(4)
    with flex._quiet(sp):
        sp.owner = rope
    tree = _tree()
    ins = _inputs(tree)
    mod = rope.modifiers.get(MOD)
    if mod is None or mod.type != "NODES":
        mod = rope.modifiers.new(MOD, "NODES")
    if mod.node_group != tree:
        mod.node_group = tree
    flex._put(mod, ins["Shapes"], sh)
    flex._put(mod, ins["Radius"], 0.5 * diameter(scene, sp) / scale)
    flex._put(mod, ins["Sides"], SIDES[sp.kind])
    flex._put(mod, ins["Wound"], W0)
    top, k, c, sign = _pay_map(scene, sp)
    base = f'modifiers["{MOD}"].properties.inputs.'
    if top is not None and top.motion is not None:
        # End = W0 - p = W0 - sign (k x + c);  Start = the first layer still drawn as rope (steps)
        from . import second_end
        off = second_end.off_at(it)
        expr = joints.expression(-sign * k, W0 - sign * c)
        _driver(rope, base + ins["End"] + ".value", top.motion,
                expr if math.isinf(off) else f"max({expr}, {W0 - off!r})")          # (metres: the points' own fr_L)
        xs, ys = _steps(scene, sp, path, W0, lambda lo, _s: lo)
        _step_driver(rope, base + ins["Start"] + ".value", top.motion, xs, ys)
    rope[OFF] = 0 if sp.enabled else 1
    _materials(scene, sp, rope)
    rope.update_tag()
    rope["fr_draw_key"] = repr(_key(scene, sp))     # (a cable's new diameter: ``after_draw`` draws it again)
    # every full layer below: a static object each (task 0174); a solid of an older project goes
    old = _made(scene, sp, "solid")
    if old is not None:
        _remove_object(old)
    _write_layers(scene, sp, path, M, scale, top, k, c, sign)
    # the CAD coil: hidden while the spool draws it
    coil = sp.coil if _alive(scene, sp.coil) else None
    if coil is not None and coil.type == "MESH":
        h = coil.modifiers.get(HIDE)
        if h is None:
            h = coil.modifiers.new(HIDE, "NODES")
            h.node_group = _hide_tree()
        if h.show_viewport != bool(sp.enabled) or h.show_render != bool(sp.enabled):
            h.show_viewport = h.show_render = bool(sp.enabled)


def _undraw(scene, sp) -> None:
    _remove_made(scene, sp)
    coil = sp.coil if _alive(scene, sp.coil) else None
    if coil is not None:
        h = coil.modifiers.get(HIDE)
        if h is not None:
            coil.modifiers.remove(h)
    with flex._quiet(sp):
        sp.owner = None


# ---------------------------------------------------------------------------
# the cable: its start on the spool
# ---------------------------------------------------------------------------

def _attach(scene, sp) -> list[str]:
    """The cable starts where it leaves the spool: its contacts on the spool go, its start becomes the spool's."""
    from . import paths
    it = _cable(scene, sp)
    j = _joint(scene, sp)
    if it is None or j is None:
        return []
    names = {o.name for o in _turning_parts(scene, j)}
    on = _on_spool(scene, it, j, names)
    iname = paths.index_of(scene, it)
    with paths._quiet(it):
        for i in reversed(on):
            it.contacts.remove(i)
        it.a_kind = "SPOOL"
        it.a_part = j.motion
        it.a_uid = ""
        it.a_point = (0.0, 0.0, 0.0)
        it.a_free_end = False
    it = paths._cable(scene, iname)
    _recarry(scene, sp, it)
    it = paths._cable(scene, iname)
    paths.forget()
    paths._set_cad_wraps(scene, it)
    with paths._quiet(it):
        it.moving = True
    return []


def _moved_parts(scene, j) -> list:
    out = []
    for m in joints.moved_objects(scene, j):
        if m.get(build.PROP_KIND) == "part":
            out.append(m)
        out += [o for o in m.children_recursive if o.get(build.PROP_KIND) == "part"]
    return list({o.name: o for o in out}.values())


def _recarry(scene, sp, it) -> int:
    """Bends of the cable that lie on what an arm or swivel following the layer moves are carried by that joint
    from now on (a bend in the air is carried by the cable part's parent: it would stay behind when the arm swings).
    The deepest such joint takes a bend. Returns how many. (Reading the cable again puts them back.)"""
    from . import paths
    fl = []
    for f in sp.followers:
        fj = _follower_joint(scene, f)
        if fj is not None and f.mode in ("ARM", "ALONG"):
            fl.append((joints.depth(scene, fj), fj))
    if not fl:
        return 0
    fl.sort(key=lambda t: -t[0])
    memo: dict = {}
    line, _s, _res = paths._cad_path(scene, it, memo)
    if not len(line):
        return 0
    boxes = []
    for _depth, fj in fl:
        corners = []
        for o in _moved_parts(scene, fj):
            bb = np.array([list(v) for v in o.bound_box], dtype=float)
            corners.append(flex._at(paths._cad(o, memo), bb))
        if corners:
            c = np.concatenate(corners)
            boxes.append((fj, c.min(axis=0), c.max(axis=0)))
    n = 0
    for c in it.contacts:
        if c.kind != "BEND" or c.carrier is None:
            continue
        m_old = paths._cad(c.carrier, memo)
        centre = flex._at(m_old, np.array(c.centre, dtype=float))
        p = line[int(np.argmin(np.linalg.norm(line - centre, axis=1)))]       # on the arc, nearest its centre
        for fj, lo, hi in boxes:
            if np.all(p >= lo) and np.all(p <= hi):
                m_new = np.linalg.inv(paths._cad(fj.motion, memo))
                axis = m_old[:3, :3] @ np.array(c.axis, dtype=float)
                with paths._quiet(c):
                    c.centre = tuple(flex._at(m_new, centre))
                    a = m_new[:3, :3] @ axis
                    c.axis = tuple(a / max(float(np.linalg.norm(a)), 1e-12))
                    c.carrier = fj.motion
                    c.carrier_uid = ""
                n += 1
                break
    return n


def _detach(scene, sp) -> list[str]:
    """The cable as 0078 reads it again (its CAD start), the spool no longer holds it."""
    from . import paths
    it = _cable(scene, sp)
    if it is None or it.a_kind != "SPOOL":
        return []
    with paths._quiet(it):
        it.a_kind = "FIXED"
        if _alive(scene, it.part):
            it.a_part = it.part
    if not _alive(scene, it.part):
        return []
    _STATE["busy"] += 1                         # (read_cad asks after_read: this spool no longer takes it)
    try:
        return paths.read_cad(scene, it, it.part)
    except paths.PathError as exc:
        return [f"Cable '{it.name}': {exc}"]
    finally:
        _STATE["busy"] -= 1


def after_same_update(scene, item) -> list[str]:
    """The model update brought the same model back (task 0192): the spool the cable comes off takes its start again
    and is drawn again on the new parts, nothing read again."""
    sp = of_cable(scene, item)
    if sp is None or not sp.enabled:
        return []
    j = _joint(scene, sp)
    if j is None:
        return []
    from . import paths
    with paths._quiet(item):
        item.a_kind = "SPOOL"
        item.a_part = j.motion
        item.a_uid = ""
        item.a_point = (0.0, 0.0, 0.0)
        item.a_free_end = False
    try:
        return _setup(scene, sp)
    except SpoolError as exc:
        return [f"Drum or carousel '{label(sp)}': {exc}"]


def after_read(scene, item) -> list[str]:
    """paths.read_cad read the cable again: a spool it comes off takes its start again (and its tables, which
    depend on the cable's first contact)."""
    if _STATE["busy"]:
        return []
    sp = of_cable(scene, item)
    if sp is None:
        return []
    try:
        return _setup(scene, sp, read=True)
    except SpoolError as exc:
        return [f"Drum or carousel '{label(sp)}': {exc}"]


# ---------------------------------------------------------------------------
# making, changing, removing
# ---------------------------------------------------------------------------

def _holder(part):
    """The sub-assembly a made drum joint turns: the one the barrel sits in (not the model's root), else the part."""
    p = build.logical_parent(part)              # (task 0845b: also when a joint's empty stands between them)
    if p is not None and p.get(build.PROP_KIND) == "assembly" and not p.get(build.PROP_ROOT):
        return p
    return part


ROUND_CHECK_MOST = 300          # task 0767: parts looked at for "is it the drum's" (a bigger sub-assembly: not asked)


def drum_parts(scene, part, axis):
    """Task 0767 (0757 point 9): (the sub-assembly Add drum would turn, the things in it that are the drum's – round all
    the way about the drum's axis: barrel, flanges, coil, shaft –, the things that are not – frame, motor, gearbox).
    Things = the sub-assembly's own parts and sub-assemblies (a sub-assembly counts as the drum's when every part in
    it is round). The clicked barrel is always the drum's. Nothing to ask (no sub-assembly, or all of it round): the
    last list is empty."""
    from ..core import paths as P
    from . import flex, tree_maps
    hold = _holder(part)
    if hold is part or axis is None:
        return hold, [part], []
    origin = np.asarray(axis[0], dtype=float)
    direction = np.asarray(axis[1], dtype=float)
    maps = tree_maps.Maps()
    looked = [0]

    def round_part(ob) -> bool:
        if ob is part:
            return True
        if ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
            return False
        looked[0] += 1
        verts, tris = flex._mesh_arrays(ob.data)
        m = np.asarray(ob.matrix_world, dtype=float)
        return bool(P.is_round(verts @ m[:3, :3].T + m[:3, 3], origin, direction, tris))

    def parts_in(ob) -> list:
        out, todo = [], [ob]
        while todo:
            c = todo.pop()
            if c.get(build.PROP_KIND) == "part":
                out.append(c)
            todo.extend(maps.children(c))
        return out

    things = []
    todo = list(maps.children(hold))
    while todo:                                        # (through the empties a joint inserts)
        c = todo.pop()
        kind = c.get(build.PROP_KIND)
        if kind in build.MODEL_KINDS:
            things.append(c)
        elif kind in build.JOINT_KINDS:
            todo.extend(maps.children(c))
    if sum(len(parts_in(t)) for t in things) > ROUND_CHECK_MOST:
        return hold, [part], [t for t in things if t is not part]      # (too big to look at: the barrel alone)
    drum, other = [], []
    for t in things:                                   # (the barrel is one of them: it is the sub-assembly's child)
        inside = parts_in(t)
        (drum if inside and all(round_part(x) for x in inside) else other).append(t)
    return hold, drum, other


def _make_joint(scene, part, axis):
    """The drum's joint the app makes (task 0768, 0757 gap 4): it turns only the drum's parts of the barrel's
    sub-assembly (``drum_parts``: barrel, flanges, shaft, coil – never the winch's frame or motor above them); the
    whole sub-assembly only when all of it is the drum's. Several parts get a sub-assembly of their own, as any joint
    on several parts does (Remove and undo take it away again)."""
    origin, direction = axis
    p = _holder(part)
    members = [p]
    if p is not part:
        _h, drum, other = drum_parts(scene, part, axis)
        if other and drum:
            members = drum
    name = joints.unique_name(scene, f"{part.get(build.PROP_NAME, part.name)} turn")
    j = joints.create(scene, "ROTATE", members, origin, direction, name=name)
    return j


def barrel_of(scene, part, axis):
    """Task 0768 (0764): the barrel a click on a drum means – the clicked part when it is the barrel, else the part
    beside it (in the same sub-assembly) that is round all the way about the drum's axis and has the most surface
    round it (length along the axis x radius: the barrel, not a thin flange or the shaft inside it), never a coil or a
    wound wire (``_is_coil``). None when none is found (or the sub-assembly is too big to look at)."""
    from ..core import paths as P
    from . import flex, tree_maps
    if axis is None:
        return None
    o = np.asarray(axis[0], dtype=float)
    d = np.asarray(axis[1], dtype=float)
    d = d / max(float(np.linalg.norm(d)), 1e-12)
    hold = _holder(part)
    maps = tree_maps.Maps()
    cands, todo = [], [hold] if hold is not part else [part]
    while todo:
        c = todo.pop()
        if c.get(build.PROP_KIND) == "part":
            cands.append(c)
        todo.extend(maps.children(c))
        if len(cands) > ROUND_CHECK_MOST:
            return None
    best = None
    for ob in cands:
        if _is_coil(ob) or ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
            continue
        verts, tris = flex._mesh_arrays(ob.data)
        m = np.asarray(ob.matrix_world, dtype=float)
        w = verts @ m[:3, :3].T + m[:3, 3]
        if not P.is_round(w, o, d, tris):
            continue
        along = (w - o) @ d
        r = float(np.linalg.norm((w - o) - np.outer(along, d), axis=1).max())
        score = float(np.ptp(along)) * r
        if best is None or score > best[0]:
            best = (score, ob)
    return best[1] if best is not None else None


def _joint_axis(j):
    """(origin, direction) world of a rotate joint's axis."""
    m = j.frame.matrix_world
    return tuple(m.translation), tuple(m.to_3x3().col[2].normalized())


def no_layers(scene, part, why) -> str:
    """The note when a cable was drawn from ``part`` and its layers could not be set up (task 0845b): what can be done
    about it – the barrel often lies under the wire, out of reach of a click."""
    name = part.get(build.PROP_NAME, part.name)
    how = str(why).rstrip(".")
    if "press Add drum" in how:
        return f"'{name}' turns with the cable; its layers could not be set up. {how}"
    return (f"'{name}' turns with the cable; its layers could not be set up ({how}). To try again: 4 Motion > Drums and "
            f"carousels > Add drum, and click '{name}'")


def _cad_axis(scene, j) -> tuple:
    m = _np_cad(j.frame, {})
    return tuple(m[:3, 3]), tuple(m[:3, 2] / max(float(np.linalg.norm(m[:3, 2])), 1e-12))


class _Before:
    """What Add drum may change, as it was (task 0845b): the cable, the joints – what they move, what they follow –, the
    built animation. ``back`` puts it all there again."""

    def __init__(self, scene, item):
        from . import paths
        self.cable, self.snap = item.name, paths._snapshot(item)
        self.joints = {}
        for j in scene.fresing.joints:
            raw = {k: j[k] for k in ("follows", "couple_table", "couple_ratio", "couple_offset_angle", "couple_offset_dist")
                   if k in j}
            raw["more"] = joints.more_of(j)              # task 0857b
            table = list(j.motion[joints.TABLE]) if j.motion is not None and joints.TABLE in j.motion else None
            tag = j.motion.get(paths.TAG) if j.motion is not None else None
            self.joints[j.name] = (raw, table, tag, joints.members(j), joints.get_value(j) if j.motion is not None else 0.0)
        self.built = scene.fresing.anim_baked
        self.spools, self.index = len(scene.fresing.spools), scene.fresing.spools_index
        self.spool = ""                         # the item made meanwhile

    def back(self, scene) -> None:
        from . import animation, paths
        s = scene.fresing
        _STATE["busy"] += 1
        paths._STATE["busy"] += 1
        try:
            sp = find(scene, self.spool) if self.spool else None
            if sp is not None:
                _undraw(scene, sp)
                _drop_tables(scene, sp)
                s.spools.remove(index_of(scene, find(scene, self.spool)))
            s.spools_index = min(self.index, len(s.spools) - 1)
            paths._remove_joints(scene, [j.name for j in s.joints if j.name not in self.joints])
            for name, (_raw, _table, _tag, was, _v) in self.joints.items():
                j = joints.find(scene, name)
                if j is not None:
                    extra = [ob for ob in joints.members(j) if ob not in was]
                    if extra:
                        joints.remove_members(scene, j, extra)
            for name, (_raw, _table, _tag, was, _v) in self.joints.items():
                j = joints.find(scene, name)
                if j is not None:
                    lost = [ob for ob in was if ob not in joints.members(j)]
                    if lost:
                        joints.add_members(scene, j, lost)
            for name, (raw, table, tag, _was, value) in self.joints.items():
                j = joints.find(scene, name)
                if j is None or j.motion is None:
                    continue
                if tag is not None:
                    j.motion[paths.TAG] = tag
                more = raw.pop("more")
                now = {k: j[k] for k in raw if k in j}
                have = list(j.motion[joints.TABLE]) if joints.TABLE in j.motion else None
                if now == raw and have == table and j.get("follows", "") == raw.get("follows", "") \
                        and joints.more_of(j) == more:
                    continue
                joints._drop_table(j)
                joints.put_more(j, more)
                joints._set_raw(j, **{"follows": "", "couple_table": "", **raw})
                if table is not None:
                    from . import idprops
                    idprops.store_array(j.motion, joints.TABLE, np.asarray(table), dtype=np.float64)
                joints.write_coupling(scene, j)
                if not raw.get("follows"):
                    joints.set_value(j, value, use_limits=False)
                joints.apply_limits(j, joints._model_size(scene), clamp=False)
            it = paths.find(scene, self.cable)
            paths._restore(it, self.snap)
            it = paths.find(scene, self.cable)
            lost = any(c.joint and joints.find(scene, c.joint) is None for c in it.contacts)
        finally:
            _STATE["busy"] -= 1
            paths._STATE["busy"] -= 1
        joints._update(scene)
        paths.forget()
        it = paths.find(scene, self.cable)
        if lost and _alive(scene, it.part):         # (a joint of its own went with a reading: it is made again)
            paths.read_cad(scene, it, it.part)
        else:
            paths._couple(scene, it)
            paths._rebuild(scene, paths.find(scene, self.cable))
        anim = s.animations.get(self.built) if self.built else None
        if anim is not None and not s.anim_baked:   # the film it took off is built again
            animation.bake(scene, anim)


def add(scene, kind: str, part, cable: str, axis=None, name: str = "", coil=None):
    """A drum or carousel the cable called ``cable`` comes off. ``part``: the barrel or turntable (it, or an
    assembly it is in, must turn with a rotate joint – else ``axis`` = (origin, direction) world makes one).
    ``coil``: the CAD coil or wire solid (found by itself when None).

    A drum turns with ONE joint (task 0845b): what turns with it is found by the shared axis (``winch.look``: barrel,
    flanges, shaft, the wire on it – never the winch's frame or motor); a drum that has its joint keeps it; the joint
    the cable made for the part it was drawn from becomes the whole drum's. A click on a flange or on the wire finds
    the barrel under it. Returns the new item. Raises SpoolError – whatever went wrong, everything is as before then."""
    from . import paths
    if kind not in ("DRUM", "CAROUSEL"):
        raise SpoolError("Pick a drum or a carousel")
    if part is None or part.get(build.PROP_KIND) not in build.MODEL_KINDS:
        raise SpoolError("Click the drum's barrel or the carousel's turntable")
    it = paths.find(scene, cable)
    if it is None:
        raise SpoolError(f"There is no cable called '{cable}': add it in 4 Motion > Cables and paths first")
    if not paths._usable(scene, it):
        raise SpoolError(f"The cable '{cable}' has no path yet (or is switched off): use 'From CAD cable' first")
    other = of_cable(scene, it)
    if other is not None:
        raise SpoolError(f"The cable '{cable}' already comes off '{label(other)}'")
    was = _Before(scene, it)
    try:
        return _add(scene, kind, part, cable, axis, name, coil, was)
    except Exception as exc:
        try:
            was.back(scene)
        except Exception as worse:              # noqa: BLE001 - said with the reason, never in its place
            print("Fresing Render: Add drum not put back completely:", repr(worse))
            exc = SpoolError(f"{exc} (not everything could be put back: press Ctrl+Z)")
        if isinstance(exc, (SpoolError, paths.PathError, RuntimeError)) and str(exc):
            raise exc if isinstance(exc, SpoolError) else SpoolError(str(exc)) from exc
        import traceback
        traceback.print_exc()                   # (a fault of the app: the window's console has the details)
        raise SpoolError("The drum could not be set up (a fault in the app; the details are in the console, Window > "
                         "Toggle System Console). Nothing was changed") from exc


def _true_axis(part, m, o, d) -> tuple:
    """The axis a click on a drum means (task 0845b): a click on a flange's flat side gives the way it faces and the
    place clicked, not the drum's middle. The part's own axis that way about which it is round (``m``: its place)."""
    from . import round_parts
    if part.type != "MESH" or part.data is None or "fr_axes" not in part.data:
        return o, d
    e = round_parts.of(part.data)
    way = np.asarray(d, dtype=float) / max(float(np.linalg.norm(d)), 1e-12)
    best = None
    for k in range(len(e.axes)):
        dk = m[:3, :3] @ e.d[k]
        dk = dk / max(float(np.linalg.norm(dk)), 1e-12)
        if abs(float(dk @ way)) < math.cos(math.radians(2.0)):
            continue
        ok = m[:3, :3] @ np.asarray(e.axes[k, :3], dtype=float) + m[:3, 3]
        if not round_parts.full_about(part, k, m, ok, dk):
            continue
        rel = np.asarray(o, dtype=float) - ok
        off = float(np.linalg.norm(rel - dk * float(rel @ dk)))
        if best is None or off < best[0] - 1e-6:
            best = (off, ok, dk)
    return (best[1], best[2]) if best is not None else (o, d)


def _drum(scene, part, it, axis, coil) -> tuple:
    """(barrel, wire, joint name, the app made the joint, the cable's own joint that gives way or "") of the drum that
    ``part`` belongs to – its joint made, or given the drum's parts."""
    from . import paths, winch
    memo: dict = {}
    names = paths._joint_names(scene)

    def cad(ob):
        return paths._cad(ob, memo)

    def seen(ob, o, d) -> tuple:
        got = winch.look(scene, ob, o, d, cad)
        return got, got.barrel
    j = _turning_joint(scene, part)
    if axis is not None:                        # (clicked in the pose shown: into the CAD pose, as the shapes are read)
        m = cad(part) @ np.linalg.inv(np.asarray(part.matrix_world, dtype=float))
        axis = (m[:3, :3] @ np.asarray(axis[0], dtype=float) + m[:3, 3], m[:3, :3] @ np.asarray(axis[1], dtype=float))
        axis = _true_axis(part, cad(part), *axis)
    if j is not None:                           # (its own joint says it exactly – unless that is the slewing crane's)
        o, d = _cad_axis(scene, j)
        if axis is None or abs(float(np.dot(d, axis[1]))) > math.cos(math.radians(5.0)) * np.linalg.norm(axis[1]):
            axis = o, d
    found = barrel = None
    if axis is not None and part != it.part:
        found, barrel = seen(part, *axis)
    first = next((c for c in it.contacts if c.part is not None and c.part != it.part), None)
    wire = part == it.part or winch.named_wire(part)
    if barrel is None and wire:                 # (the cable itself clicked: the drum at one of its ends)
        on = [c for c in it.contacts if c.kind != "BEND"]
        ends = ([on[0]] if on and it.a_kind == "WHEEL" else []) + ([on[-1]] if on and it.b_kind == "WHEEL" else [])
        for c in ends + [c for c in on if c.part == part]:
            if c.part is None or c.part == it.part or not _alive(scene, c.carrier):
                continue
            m = cad(c.carrier)
            ax = (flex._at(m, np.array(c.centre, dtype=float)), m[:3, :3] @ np.array(c.axis, dtype=float))
            got, b = seen(c.part, *ax)
            if b is not None:
                found, barrel, axis = got, b, ax
                break
    if barrel is None and not wire:             # (its shape says nothing: the clicked part is the barrel)
        barrel = part
        if found is not None:
            found.barrel = part
    if barrel is None:
        name = part.get(build.PROP_NAME, part.name)
        raise SpoolError(f"'{name}' is the wire, not the drum, and no drum was found under it. Hide the wire (right-click it "
                         "> Hide), then press Add drum in 4 Motion > Drums and carousels and click the drum's barrel (the "
                         "round part the wire is wound on)")
    if axis is None:
        raise SpoolError(f"'{barrel.get(build.PROP_NAME, barrel.name)}' has no rotate joint that turns it: click its "
                         "round face so the app can make one, or make the joint in 4 Motion > Joints first")
    o, d = np.asarray(axis[0], dtype=float), np.asarray(axis[1], dtype=float)
    d = d / max(float(np.linalg.norm(d)), 1e-12)
    if found is None:
        found, _b = seen(barrel, o, d)
        found.barrel = barrel
    radius = max(float(first.radius) if first is not None else 0.0, 0.01)

    def turning(ob) -> str:
        return paths._own_joint(scene, ob, o, d, radius, memo, names)
    # the part whose joint gives way or grows: what the cable was drawn or read from, when it lies on this drum
    group = found.guess()
    own = first.part if first is not None and first.part in group else found.wire or barrel
    jname, members, gone, _undo, _notes = winch.take(scene, own, found, turning, it.name)
    if jname:
        jj = joints.find(scene, jname)
        return barrel, coil or found.wire, jname, jj.motion.get(paths.TAG) == it.name, gone
    base = winch.name_of(barrel)
    jj = joints.create(scene, "ROTATE", members, _posed(scene, barrel, cad, o), _posed(scene, barrel, cad, d, True),
                       name=joints.unique_name(scene, f"{base} turn"))
    return barrel, coil or found.wire, jj.name, True, ""


def _posed(scene, ob, cad, v, way: bool = False) -> tuple:
    """A point (or, ``way``, a direction) of the CAD pose where ``ob`` stands now."""
    m = np.asarray(ob.matrix_world, dtype=float) @ np.linalg.inv(cad(ob))
    return tuple(m[:3, :3] @ v + (0.0 if way else m[:3, 3]))


def _add(scene, kind: str, part, cable: str, axis, name: str, coil, was: _Before):
    from . import paths, winch
    it = paths.find(scene, cable)
    gone = ""
    if kind == "DRUM":
        part, coil, jname, made, gone = _drum(scene, part, it, axis, coil)
        if coil == it.part:
            coil = None
        j = joints.find(scene, jname)
    else:
        j = _turning_joint(scene, part)
        if j is not None and j.motion.get(paths.TAG) == it.name:    # the cable's own joint for it as a sheave
            axis, gone, j = axis or _joint_axis(j), j.name, None
        made = j is None
        if j is None:
            if axis is None:
                raise SpoolError(f"'{part.get(build.PROP_NAME, part.name)}' has no rotate joint that turns it: click its "
                                 "round face so the app can make one, or make the joint in 4 Motion > Joints first")
            j = _make_joint(scene, part, axis)
        jname = j.name
    if made and paths.TAG in j.motion:
        del j.motion[paths.TAG]                 # (the drum's from now on, no longer the cable's)
    it = paths.find(scene, cable)
    again = bool(gone)
    with paths._quiet(it):
        for c in it.contacts:                   # its contacts go onto the drum's joint: read again there
            if c.joint and c.joint in (gone, jname):
                again = True
                c.joint, c.made_joint, c.coupled = "", False, False
    if again:
        paths.read_cad(scene, it, it.part, update=True)
        it = paths.find(scene, cable)
        if gone:
            paths._remove_joints(scene, [gone])
    s = scene.fresing
    sp = s.spools.add()
    i = len(s.spools) - 1
    with flex._quiet(sp):
        sp.name = _unique(scene, name or ("Carousel" if kind == "CAROUSEL" else "Drum"))
        sp["name_was"] = sp.name
        sp.kind = kind
        sp.cable = it.name
        sp.part = part
        sp.part_uid = part.get(build.PROP_UID, "")
        if coil is not None:
            sp.coil = coil
            sp.coil_uid = coil.get(build.PROP_UID, "")
        sp.joint = jname
        sp.made_joint = made
        sp.enabled = True
    was.spool = sp.name
    s.spools_index = i
    _setup(scene, _spool(scene, i), read=True)
    sp = _spool(scene, i)
    wanted = f"{winch.name_of(part)} turn"
    j = joints.find(scene, sp.joint)
    if kind == "DRUM" and made and j is not None and j.name != wanted and j.name in was.joints:
        j.name = joints.unique_name(scene, wanted)      # (it was "<wire> rotate", the cable's)
    return _spool(scene, i)


def _setup(scene, sp, read: bool = False) -> list[str]:
    """Read (with ``read``), take the cable's start, write the tables, draw. Returns notes."""
    from . import paths
    i = index_of(scene, sp)
    it = _cable(scene, sp)
    j = _joint(scene, sp)
    if it is None or j is None:
        raise SpoolError("its cable or its turning joint is gone")
    sp[RIDE] = 1                                        # (task 0409: set up again = the layers ride from now on)
    _STATE["busy"] += 1
    try:
        if read:
            memo: dict = {}
            if it.a_kind == "SPOOL":                    # read from the CAD cable as 0078 drew it
                with paths._quiet(it):
                    it.a_kind = "FIXED"
                    it.a_part = it.part
                try:
                    paths.read_cad(scene, it, it.part)
                except paths.PathError as exc:
                    raise SpoolError(str(exc)) from exc
                sp = _spool(scene, i)                   # (task 0845b: the joint list was made longer or shorter
                it, j = _cable(scene, sp), _joint(scene, sp)    # meanwhile – the joint looked up before is not it)
                if j is None:
                    raise SpoolError("its turning joint is gone")
            geo = _read(scene, sp, it, j, memo)
            if geo.get("flip"):                         # the cable was read from its other end: again from here
                try:
                    paths.read_cad(scene, it, it.part)
                except paths.PathError as exc:
                    raise SpoolError(str(exc)) from exc
                sp = _spool(scene, i)
                it, j = _cable(scene, sp), _joint(scene, sp)
                if j is None:
                    raise SpoolError("its turning joint is gone")
                memo = {}
                geo = _read(scene, _spool(scene, i), it, j, memo)
                if geo.get("flip"):
                    raise SpoolError(f"The cable '{it.name}' could not be read from the "
                                     f"{_spool(scene, i).kind.lower()}'s end")
            sp = _spool(scene, i)
            with flex._quiet(sp):
                for key in ("r1", "a_lo", "a_hi", "r_max", "r_in", "r_out", "a_bot", "a_top"):
                    if key in geo:
                        setattr(sp, key, float(geo[key]))
                sp.hand = int(geo["hand"])
                if sp.kind == "DRUM":
                    sp.barrel = float(geo["r1"]) - 0.5 * diameter(scene, sp)
                    sp.r1_was = float(sp.r1)
                if geo["coil"] is not None and not _alive(scene, sp.coil):
                    sp.coil = geo["coil"]
                    sp.coil_uid = geo["coil"].get(build.PROP_UID, "")
                sp.q = tuple(float(v) for v in geo["q"])
                sp.q_on = geo["q_on"].name if geo["q_on"] is not None else ""
            path = path_of(scene, sp)
            L = geo["leave"]
            with flex._quiet(sp):
                sp.leave = tuple(float(v) for v in L)
            if not sp.wound_user:
                W0 = float(S.wound_at(path, float(L[2]), float(math.hypot(L[0], L[1]))))
                with flex._quiet(sp):
                    sp.wound = W0
            sp["wound_was"] = float(sp.wound)          # (a length typed from now on is the user's)
            _attach(scene, sp)
            sp = _spool(scene, i)
        # the rope's end at W0 leaves where the tangent to the first contact touches its layer (as the CAD cable
        # does; with a length that was typed, on that length's layer)
        path = path_of(scene, sp)
        if not read and not sp.wound_user and any(abs(float(v)) > 0.0 for v in sp.leave):
            # (task 0501: a groove switch – or any other change of the wound path – reads the wound amount again from
            # where the CAD rope leaves: the amount stood for the old groove's layers)
            with flex._quiet(sp):
                sp.wound = float(S.wound_at(path, float(sp.leave[2]), float(math.hypot(sp.leave[0], sp.leave[1]))))
                sp["wound_was"] = float(sp.wound)
        tab = tables(scene, sp)
        kp, psi = tab["psi"]
        phi, _a, _r, _k = S.at(path, np.array([float(sp.wound)]))
        with flex._quiet(sp):
            sp.phase = float(np.interp(0.0, kp, psi) - float(np.asarray(phi).reshape(-1)[0]))
            sp.capacity = float(path.total)
        notes = _write_tables(scene, sp, tab)
        sp = _spool(scene, i)
        _draw(scene, sp)
        status(scene, sp, write=True)
    finally:
        _STATE["busy"] -= 1
    it = _cable(scene, sp)
    if it is not None:
        paths.forget()
        notes += paths._rebuild(scene, it)
    return notes


def _setup_noting_build(scene, sp, read: bool = False) -> list[str]:
    """``_setup``; when it takes a built animation off (the joint tables changed), the message line says so (0492)."""
    was = bool(scene.fresing.anim_baked)
    try:
        return _setup(scene, sp, read=read)
    except ValueError as exc:                           # the core's refusal: the numbers no longer fit the drum
        if "largest radius" in str(exc) or "narrower" in str(exc):
            raise SpoolError("The cable is too thick for this drum: set a smaller Diameter (4 Motion > Cables and "
                             "paths)") from exc
        raise SpoolError(str(exc)) from exc
    finally:
        if was and not scene.fresing.anim_baked:
            scene.fresing.last_message = "The Build was taken off: Build again"


def _keep_first_layer(scene, sp) -> None:
    """The first layer's radius follows the cable's diameter (task 0492): the barrel's surface is what is stored, the
    rope's middle is half a diameter over it. A typed radius sets the barrel from it (an old project's r1 is converted
    this way once); no radius goes below half the diameter."""
    if sp.kind != "DRUM":
        return
    d = diameter(scene, sp)
    with flex._quiet(sp):
        if abs(float(sp.r1) - float(sp.r1_was)) > 1e-7 or float(sp.barrel) <= 0.0:
            if float(sp.r1) < 0.5 * d:                  # a plain refusal: the cable cannot sit lower than the axis
                sp.r1 = 0.5 * d
            sp.barrel = max(float(sp.r1) - 0.5 * d, 0.0)
        else:
            sp.r1, sp.r_max = first_layer(sp, d, clamp=False)
        sp.r1_was = float(sp.r1)


def changed(scene, sp) -> None:
    """A setting changed (props.py calls this): tables, drawing, the cable's start."""
    if _STATE["busy"] or index_of(scene, sp) < 0:
        return
    i = index_of(scene, sp)
    with flex._quiet(sp):
        if sp.get("wound_was", sp.wound) != sp.wound:
            sp.wound_user = True
        sp["wound_was"] = sp.wound
    _keep_first_layer(scene, sp)
    if not sp.enabled:
        _STATE["busy"] += 1
        try:
            _drop_tables(scene, sp)
            _detach(scene, sp)
            sp = _spool(scene, i)
            _undraw(scene, sp)
            with flex._quiet(sp):
                sp.problem = ""
        finally:
            _STATE["busy"] -= 1
        return
    it = _cable(scene, sp)
    try:
        _setup_noting_build(scene, sp, read=it is not None and it.a_kind != "SPOOL")
    except (SpoolError, RuntimeError) as exc:
        sp = _spool(scene, i)
        with flex._quiet(sp):
            sp.problem = str(exc)


def remove(scene, index: int) -> None:
    """Take the drum or carousel off the list: the cable starts as drawn in CAD again, the coil shows its CAD shape,
    the joints that followed by its tables move by themselves (a joint the app made goes)."""
    s = scene.fresing
    if not 0 <= index < len(s.spools):
        return
    sp = s.spools[index]
    _STATE["busy"] += 1
    try:
        _drop_tables(scene, sp)
        _detach(scene, _spool(scene, index))
        sp = _spool(scene, index)
        _undraw(scene, sp)
        again = None
        if sp.made_joint:
            j = joints.find(scene, sp.joint)
            if j is not None:
                from . import paths
                it = paths.find(scene, sp.cable)
                if it is not None and paths._usable(scene, it) and \
                        any(c.joint == j.name or c.carrier in (j.frame, j.motion) for c in it.contacts):
                    again = it.name             # (its contacts sat on the joint: read again once it is gone)
                joints.remove(scene, j)
    finally:
        _STATE["busy"] -= 1
    s.spools.remove(index)
    s.spools_index = min(s.spools_index, len(s.spools) - 1)
    if again:                                   # task 0768: the cable as before Add drum (a barrel it turns as a sheave)
        from . import paths
        it = paths.find(scene, again)
        try:
            paths.read_cad(scene, it, it.part)
        except paths.PathError as exc:
            print("Fresing Render: the cable not read again after Remove:", exc)


def add_follower(scene, sp, joint_name: str, mode: str = "") -> str:
    """``joint_name`` follows the layer (a level wind, a loading arm, a guide swivel). ``mode`` '' = worked out
    from the joint. Returns the mode used. Raises SpoolError."""
    j = joints.find(scene, joint_name)
    if j is None:
        raise SpoolError(f"There is no joint called '{joint_name}'")
    sj = _joint(scene, sp)
    if sj is None:
        raise SpoolError("Its turning joint is gone")
    if j == sj:
        raise SpoolError("That is the drum's or carousel's own joint: it follows already")
    if any(f.joint == j.name for f in sp.followers):
        raise SpoolError(f"'{j.name}' follows the layer already")
    memo: dict = {}
    c, n = _axis_in(scene, sp, j, memo)
    if not mode:
        if j.kind == "SLIDE":
            mode = "ACROSS"
        else:
            # a swivel rides on an arm that follows already, or stands right at the cable's guide: along the turn
            arms = [_follower_joint(scene, f) for f in sp.followers if f.mode == "ARM"]
            on_arm = any(a is not None and _rides_on(j.frame, a.motion) for a in arms)
            q = np.array(sp.q, dtype=float)
            near = float(np.hypot(*(c[:2] - q[:2]))) < 0.25 * max(float(np.hypot(*q[:2])), 1e-6)
            mode = "ALONG" if on_arm or near else "ARM"
    if mode == "ACROSS" and j.kind != "SLIDE":
        raise SpoolError(f"'{j.name}' is a rotate joint: only a slide joint can follow across the drum")
    if mode in ("ARM", "ALONG") and (j.kind != "ROTATE" or abs(abs(float(n[2])) - 1.0) > 1e-3):
        raise SpoolError(f"'{j.name}' must be a rotate joint whose axis is parallel to the {sp.kind.lower()}'s")
    i = index_of(scene, sp)
    f = sp.followers.add()
    with flex._quiet(sp):
        f.joint, f.mode = j.name, mode
        f.point = (0.0, 0.0, 0.0)
        sp.followers_index = len(sp.followers) - 1
    try:
        _setup(scene, _spool(scene, i))
    except Exception:
        sp = _spool(scene, i)
        sp.followers.remove(len(sp.followers) - 1)
        raise
    return mode


def remove_follower(scene, sp, index: int) -> None:
    if not 0 <= index < len(sp.followers):
        return
    i = index_of(scene, sp)
    name = sp.followers[index].joint
    _STATE["busy"] += 1
    try:
        _drop_tables(scene, sp, {name})
        sp = _spool(scene, i)
        sp.followers.remove(index)
        sp.followers_index = min(sp.followers_index, len(sp.followers) - 1)
    finally:
        _STATE["busy"] -= 1
    _setup(scene, _spool(scene, i))


# ---------------------------------------------------------------------------
# what the panel shows; warnings for Build
# ---------------------------------------------------------------------------

def fleet(scene, sp) -> tuple:
    """(angle at the a_lo flange, at the a_hi flange) in rad, drum only; with a level wind the point it runs to moves
    along with the wrap."""
    if sp.kind != "DRUM":
        return 0.0, 0.0
    path = path_of(scene, sp)
    q = np.array(sp.q, dtype=float)
    across = next((f for f in sp.followers if f.mode == "ACROSS" and _follower_joint(scene, f) is not None), None)
    if across is None:
        lo, hi = S.fleet_angles(path, q)
        return float(lo), float(hi)
    d = diameter(scene, sp)
    out = []
    for a_end in (float(sp.a_lo) + 0.5 * d, float(sp.a_hi) - 0.5 * d):
        qq = q.copy()
        qq[2] += a_end - float(sp.leave[2])         # (the level wind stands over the CAD leave place at its 0)
        out.append(float(np.asarray(S.fleet_angles(path, qq))[0 if a_end < 0.5 * (sp.a_lo + sp.a_hi) else 1]))
    return out[0], out[1]


def flange_name(sp, at_lo: bool) -> str:
    """Which flange, in the panel's words: the one the first layer starts from, or the other."""
    starts_lo = not sp.other_side
    return "at the flange the first layer starts from" if at_lo == starts_lo else "at the other flange"


def _fleet_over(sp, lo: float, hi: float) -> bool:
    """The fleet angle is past the warning (0 = no warning; rounding noise never counts, task 0492)."""
    limit = float(sp.fleet_limit)
    return limit > 1e-6 and max(lo, hi) > limit + 1e-6


def fleet_text(sp, lo: float, hi: float) -> str:
    return f"fleet angle {ut.deg(math.degrees(max(lo, hi)), 1)} {flange_name(sp, lo >= hi)}"


def status(scene, sp, write: bool = True) -> tuple[str, str]:
    """(text, icon) for the panel, also written into the item's state when Blender lets it (not while a panel
    draws: the panel shows the text, the state follows at the next change)."""
    if not sp.enabled:
        return "Off: the coil shows as in the CAD file", "HIDE_ON"
    it = _cable(scene, sp)
    if it is None:
        return "Its cable is gone: remove it", "ERROR"
    if _joint(scene, sp) is None:
        return "Its turning joint is gone: remove it", "ERROR"
    path = path_of(scene, sp)
    p = payout(scene, sp)
    W = float(sp.wound)
    on = W - p
    st = S.status(path, W, p)
    _phi, _a, _r, layer = S.at(path, np.array([min(max(on, 0.0), float(path.total))]))
    lo, hi = fleet(scene, sp)
    problem = ""
    if too_thick(sp, diameter(scene, sp)):
        problem = "the cable is too thick for this drum: its first layer would lie past the flanges – set a smaller Diameter"
    elif st == "empty":
        problem = f"runs empty: {_mu(-on)} more is paid out than it held"
    elif st == "full":
        problem = f"overfills: {_mu(on - float(path.total))} more than it holds ({_mu(path.total)})"
    elif sp.kind == "DRUM" and _fleet_over(sp, lo, hi):
        problem = (f"{fleet_text(sp, lo, hi)} (more than "
                   f"{ut.deg(math.degrees(sp.fleet_limit), 1)}): the cable may not spool well – add a level wind, or move "
                   "the sheave further away")
    k, n = int(np.asarray(layer).reshape(-1)[0]) + 1, int(path.layer_count)
    if write:
        try:
            with flex._quiet(sp):
                if sp.problem != problem:
                    sp.problem = problem
                if sp.layer != k or sp.layers != n:
                    sp.layer, sp.layers = k, n
                if abs(sp.on_spool - on) > 1e-6 or abs(sp.capacity - float(path.total)) > 1e-6:
                    sp.on_spool, sp.capacity = float(on), float(path.total)
                if abs(sp.fleet_lo - lo) > 1e-9 or abs(sp.fleet_hi - hi) > 1e-9:
                    sp.fleet_lo, sp.fleet_hi = lo, hi
        except AttributeError:                  # (drawing: "Writing to ID classes in this context is not allowed")
            pass
    if problem:
        return problem[0].upper() + problem[1:], "ERROR"
    return (f"{_mu(on)} on it, layer {k} of {n}; holds {_mu(path.total)}", "CHECKMARK")


def after_draw(scene, item) -> None:
    """paths.py drew the cable again (a pose, a frame of a built animation): its spool's state follows."""
    sp = of_cable(scene, item)
    if sp is not None and not _STATE["busy"]:
        rope = _made(scene, sp, "rope")
        if rope is not None and rope.get("fr_draw_key", "") != repr(_key(scene, sp)) and sp.enabled:
            # its numbers changed outside the spool's own settings (the cable's diameter, task 0174): the tables,
            # the rope and every layer again (paths draws the cable again once more from there)
            try:
                _keep_first_layer(scene, sp)
                _setup_noting_build(scene, sp)
            except (SpoolError, RuntimeError) as exc:
                with flex._quiet(sp):
                    sp.problem = str(exc)
            return
        try:
            status(scene, sp)
            p = payout(scene, sp)
            if not _window_holds(scene, sp, p):     # posed beyond what the shapes hold: the stretch round here
                _write_window(scene, sp, p, p)
        except Exception:                           # (never in the way of drawing the cable)
            pass


def bake(scene, anim) -> list[str]:
    """Warnings for Build: a spool that runs empty or overfills along the animation, a fleet angle."""
    if not len(scene.fresing.spools):
        return []
    out = []
    for sp in scene.fresing.spools:
        if not sp.enabled:
            continue
        try:
            top, k, c, sign = _pay_map(scene, sp)
            if top is None:
                continue
            path = path_of(scene, sp)
            vals = [joints.get_value(top)]
            ad = top.motion.animation_data if top.motion is not None else None
            if ad is not None and ad.action is not None:
                from bpy_extras import anim_utils
                cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot) if ad.action_slot else None
                fc = cb.fcurves.find(f'["{joints.VALUE}"]') if cb is not None else None
                if fc is not None:
                    co = np.empty(2 * len(fc.keyframe_points), np.float32)
                    fc.keyframe_points.foreach_get("co", co)
                    vals += list(co[1::2])
            p = sign * (k * np.asarray(vals, dtype=float) + c)
            _write_window(scene, sp, float(p.min()), float(p.max()))     # what the animation shows (no Python later)
            on = float(sp.wound) - p
            if (on < -1e-6).any():
                out.append(f"Drum or carousel '{label(sp)}' runs empty in this animation: {_mu(-on.min())} "
                           "more is paid out than it holds")
            elif (on > float(path.total) + 1e-6).any():
                out.append(f"Drum or carousel '{label(sp)}' overfills in this animation")
            lo, hi = fleet(scene, sp)
            if sp.kind == "DRUM" and _fleet_over(sp, lo, hi):
                out.append(f"Drum '{label(sp)}': {fleet_text(sp, lo, hi)} (more than "
                           f"{ut.deg(math.degrees(sp.fleet_limit), 1)})")
        except Exception as exc:                    # a Build never fails over a spool
            out.append(f"Drum or carousel '{label(sp)}' could not be checked ({exc or type(exc).__name__})")
    return out


def coil_parts(scene) -> list:
    return [sp.coil for sp in scene.fresing.spools if sp.enabled and _alive(scene, sp.coil)]


def _clash_hook(scene):
    """The clash check leaves the CAD coils out (the app draws the rope on the spool: it lies on its drum)."""
    if not len(scene.fresing.spools):
        return [], []
    return [], coil_parts(scene)


# ---------------------------------------------------------------------------
# model update
# ---------------------------------------------------------------------------

def after_model_update(scene, by_uid: dict, mapping: dict) -> list[str]:
    """The model was replaced: every spool goes to the matching new parts (by part ID) before the cables are read
    again (paths.after_model_update then reads each cable, and ``after_read`` sets its spool up again)."""
    s = scene.fresing
    if not len(s.spools):
        return []
    notes = []
    forget()
    from . import paths

    def concerned(sp) -> bool:                  # a drum of another model stays as it is (0119, row 2)
        return any(u and (u in mapping or u in by_uid) for u in (sp.part_uid, sp.coil_uid))

    for i in range(len(s.spools)):
        if not concerned(s.spools[i]):
            continue
        sp = s.spools[i]
        _STATE["busy"] += 1
        try:
            _drop_tables(scene, sp)                 # (the cables are read as plain CAD cables; _setup writes them again)
        finally:
            _STATE["busy"] -= 1
        sp = s.spools[i]
        it = _cable(scene, sp)
        same = paths.same_model(scene, by_uid) or (      # (the same model: the cable is not read again, task 0192;
            it is not None and paths.cable_kept(scene, by_uid, it))     # nor one whose parts are the same, 0216)
        if it is not None and it.a_kind == "SPOOL" and not same:   # read again as the plain CAD cable; after_read
            #                                                          takes it again
            with paths._quiet(it):
                it.a_kind = "FIXED"
                it.a_part = None
                it.a_uid = ""
        _remove_made(scene, sp)                     # (they hung on the old parts)
        part = flex._new_object(scene, sp.part_uid, by_uid, mapping) if sp.part_uid else None
        coil = flex._new_object(scene, sp.coil_uid, by_uid, mapping) if sp.coil_uid else None
        with flex._quiet(sp):
            sp.part, sp.coil, sp.owner = part, coil, None
            sp.part_uid = part.get(build.PROP_UID, "") if part is not None else sp.part_uid   # (0119, row 3: the new IDs)
            sp.coil_uid = coil.get(build.PROP_UID, "") if coil is not None else sp.coil_uid
        if part is None:
            notes.append(f"Drum or carousel '{label(sp)}': its part is gone in the new revision")
            with flex._quiet(sp):
                sp.enabled = False
        elif _joint(scene, sp) is None:
            notes.append(f"Drum or carousel '{label(sp)}': its turning joint is gone in the new revision")
            with flex._quiet(sp):
                sp.enabled = False
    return notes


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------

def forget() -> None:
    _STATE["path"].clear()
    _STATE["poly"].clear()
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


def summary(scene, sp) -> str:
    """One line for a report: kind, layers, length."""
    return (f"{label(sp)}: {sp.kind.lower()}, {plural(int(sp.layers), 'layer')}, {_mu(sp.on_spool)} on it, "
            f"holds {_mu(sp.capacity)}")


# ---------------------------------------------------------------------------
# the test model (tests, the test tour, the PC check)
# ---------------------------------------------------------------------------

TEST_ANIMATION = "Spooling"


TEST_MBR = 0.08                         # m: the test cables' smallest bend, as typed from a data sheet (task 0693)


def set_up_test_model(scene) -> dict:
    """The set-up of the spooling test model (test_spool.step, tools/make_test_spool.py), already imported: the
    joints "Drum turn" (about the drum's axis), "Level wind" (along it), "Carousel turn" and "Arm slew"; the cables
    "Wire" (steel wire rope) and "Power cable" read from the CAD; the drum "Drum" with its level wind following the
    layer, the carousel "Carousel" with its arm following; the animation "Spooling" (8 s: 6 m of wire, 6 m of cable).
    Not built. Returns the names of what was made."""
    from mathutils import Vector

    from . import paths

    def named(name):
        for ob in scene.objects:
            if ob.get(build.PROP_NAME) == name:
                return ob
        raise SpoolError(f"The model has no part '{name}'.")

    root = build.model_root_of(named("DRUM.ASM")) or named("DRUM.ASM")
    m = root.matrix_world
    mm = 0.001

    def at(x, y, z):
        return m @ Vector((x * mm, y * mm, z * mm))

    def way(x, y, z):
        return (m.to_3x3() @ Vector((x, y, z))).normalized()

    with joints._batch(scene, objs=[named(n) for n in ("DRUM.ASM", "LEVEL WIND.ASM", "CAROUSEL.ASM", "ARM.ASM")]):
        joints.create(scene, "ROTATE", [named("DRUM.ASM")], at(0, 0, 450), way(0, 1, 0), name="Drum turn")
        joints.create(scene, "SLIDE", [named("LEVEL WIND.ASM")], at(800, 0, 300), way(0, 1, 0), name="Level wind")
        joints.create(scene, "ROTATE", [named("CAROUSEL.ASM")], at(4000, 0, 0), way(0, 0, 1), name="Carousel turn")
        joints.create(scene, "ROTATE", [named("ARM.ASM")], at(6600, 0, 0), way(0, 0, 1), name="Arm slew")
    bpy.context.view_layer.update()
    out = {"joints": ["Drum turn", "Level wind", "Carousel turn", "Arm slew"], "notes": []}
    for cname, part, look in (("Wire", "WIRE ROPE", "ROPE"), ("Power cable", "POWER CABLE", "POWER")):
        item = paths.add_cable(scene, cname)
        with paths._quiet(item):
            item.look = look
            item.mbr = TEST_MBR                 # task 0693: its sheaves are drawn tighter than 10 x Ø (the default)
        item["look_was"] = look
        out["notes"] += paths.read_cad(scene, item, named(part))
        out["joints"].append(paths.find(scene, cname).joint)
    drum = add(scene, "DRUM", named("WINCH DRUM"), "Wire", name="Drum", coil=named("WIRE ON DRUM"))
    add_follower(scene, find(scene, drum.name), "Level wind")
    car = add(scene, "CAROUSEL", named("TURNTABLE"), "Power cable", name="Carousel", coil=named("CABLE COIL"))
    add_follower(scene, find(scene, car.name), "Arm slew")
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = TEST_ANIMATION, 0.0, "25"
    for cname in ("Wire", "Power cable"):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", paths.find(scene, cname).joint, 0.0, 8.0, "LINEAR"
        b.use_from = True
        b.to_dist = 6.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    out.update(spools=["Drum", "Carousel"], cables=["Wire", "Power cable"], animation=TEST_ANIMATION)
    return out


FULL_RANGE_SECONDS = 4.0


def add_full_range_steps(scene, anim_name: str = TEST_ANIMATION) -> dict:
    """Task 0174 (the test tour's stop and the PC check): after the 8 s of ``set_up_test_model``'s animation, the drum
    winds its wire fully in (full: every layer) and pays it all out again (empty: its anchor), and the carousel pays its
    cable all out and winds it back to where it started – ``FULL_RANGE_SECONDS`` each, fast. (The test carousel is
    not filled past its start: its guide sheave does not lift over a higher coil.) Returns {cable: [the joint's value
    at each step's end]}."""
    from . import paths
    a = scene.fresing.animations[anim_name]
    end = max((b.start + b.duration for b in a.blocks), default=0.0)
    out = {}
    plan = (("Drum", "Wire", lambda W0, total: (W0 - total + 0.05, W0 - 0.05)),
            ("Carousel", "Power cable", lambda W0, total: (W0 - 0.05, 0.0)))
    for name, cable, ends in plan:
        sp = find(scene, name)
        it = paths.find(scene, cable)
        if sp is None or it is None:
            continue
        sign = -1.0 if it.reverse else 1.0
        total = float(path_of(scene, sp).total)
        at = [sign * p for p in ends(float(sp.wound), total)]
        prev = None
        for k, to in enumerate(at):
            b = a.blocks.add()
            b.kind, b.joint, b.easing = "JOINT", it.joint, "LINEAR"
            b.start, b.duration = end + k * FULL_RANGE_SECONDS, FULL_RANGE_SECONDS
            b.use_from = prev is None
            if prev is not None:
                b.from_dist = prev
            b.to_dist = to
            prev = to
        out[cable] = at
    return out
