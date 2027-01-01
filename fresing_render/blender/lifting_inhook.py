"""Task 0813: how the rigging hangs IN the crane's hook, in the scene – the hook block's own steel measured
(``core/lifting_hook.measure``, kept per mesh), what hangs in it for the picked gear (``held``), the hang on a double
hook's two horns (``on_horns``) and the meshes: links, legs and shackles at both detail levels.

Everything drawn stands still against the hook (the links and legs are children of the hoist's motion object, the
shackles of the load's empty), as before: nothing is worked out per frame."""
from __future__ import annotations

from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Matrix

from ..core import lifting_gear as GR
from ..core import lifting_hang as HG
from ..core import lifting_hook as LH
from ..core import lifting_shapes as SH
from . import build, gear_looks, gear_lug, lifting

_HOOK: dict = {}               # the block's meshes and their places -> the measured hook
LINK_KG = 1.0e-3               # kg: a link's lower end as a body of the hang (the rigging's mass is counted on its own)
SETTLE = 1.0e-5                # m: the horns' tops have come to rest
HOLE_NEAR = 0.005              # m: a lift point this close to a round hole's axis is that hole's


@dataclass
class Held:
    """What hangs in the hook of one hang: the hook (its own frame), the plan, that frame in the world (4 x 4, m)."""
    hook: LH.Hook
    plan: LH.Plan
    F: np.ndarray
    size: dict
    sides: list | None = None      # a double hook: each leg's horn, where its length begins, how the links hang
    tops: list | None = None
    feet: dict | None = None
    legs: list = field(default_factory=list)      # the names of the legs that hang in it, in order
    unit: float = 0.0              # task 0858g: m, a passive heave unit between the hook point and the legs
    swell: object = None           # its ``gear_swell.Unit``

    @property
    def point(self) -> np.ndarray:
        return self.F[:3, 3]

    @property
    def apex(self) -> np.ndarray:
        """Where the legs' lengths begin (world) – on a double hook's horns each leg has its own (``tops``)."""
        return self.point - np.array([0.0, 0.0, self.plan.drop + self.unit])

    @property
    def G(self) -> np.ndarray:
        """The frame the legs' steel is drawn in: the hook's, moved down under a heave unit."""
        out = self.F.copy()
        out[2, 3] -= self.unit
        return out

    def low(self, p) -> np.ndarray:
        """A world point in ``G``."""
        return self.G[:3, :3].T @ (np.asarray(p, float) - self.G[:3, 3])

    def local(self, p) -> np.ndarray:
        return self.F[:3, :3].T @ (np.asarray(p, float) - self.point)


def forget() -> None:
    _HOOK.clear()


# ---------------------------------------------------------------------------------------------------------------------
# the hook

def hook_of(scene, crane, F) -> LH.Hook:
    """The crane's hook, measured from its block's own mesh (any crane: built in, made, a supplier's)."""
    from . import lifting_wrap, logic, sheet
    data = lifting.item_at(lifting.path_of(crane)).data
    from . import lifting_hook_choice as HC
    name = HC.assembly(crane)                  # task 0833e: the rope's hook or the one fixed to the boom's end
    m = sheet.Model(scene, lifting.sheet_of(data), root=crane.root, prefix=lifting.prefix(crane))
    blocks = m.by_name.get(name, [])
    if not blocks:
        return LH.plain()
    obs = [o for o in blocks[0].children_recursive if o.type == "MESH" and o.data is not None and len(o.data.polygons)]
    mine = [o for o in obs if "HOOK" in str(o.get(build.PROP_NAME, "")).upper().replace("HOOK BLOCK", "", 1)
            and "LATCH" not in str(o.get(build.PROP_NAME, "")).upper()]
    obs = mine or obs
    if not obs:
        return LH.plain()
    Fi = np.linalg.inv(F)
    rows = [(o, Fi @ np.array(logic.world(o))) for o in obs]
    key = tuple((build.mesh_id(o.data), len(o.data.vertices), len(o.data.polygons), tuple(np.round(M, 4).ravel().tolist()))
                for o, M in rows)
    got = _HOOK.get(key)
    if got is None:
        Vs, Ts, off = [], [], 0
        for o, M in rows:
            V, T = lifting_wrap.mesh_local(o)
            Vs.append(np.asarray(V, float) @ M[:3, :3].T + M[:3, 3])
            Ts.append(np.asarray(T, np.int64) + off)
            off += len(V)
        V, T = np.vstack(Vs), np.vstack(Ts)
        got = LH.measure(V, T, LH.horn_size(V))
        if len(_HOOK) > 50:
            _HOOK.clear()
        _HOOK[key] = got
    return got


# ---------------------------------------------------------------------------------------------------------------------
# the gear

def size_of(material: str, wll: float, d: float) -> dict:
    """A leg's own sizes for ``lifting_hook.hang_on`` (m, ``wll`` in kg)."""
    t = max(0.1, float(wll or 0.0) / 1000.0)
    if material == "web":
        q = GR.web_sling_sizes(t)
        return {"kind": "web_sling", "wll": t * 1000.0, "strand": q["width"], "thick": q["thickness"], "d": q["width"]}
    if material == "round":
        q = GR.round_sling_lay(t)
        return {"kind": "round_sling", "wll": t * 1000.0, "strand": q["strand_width"], "thick": q["thickness"],
                "d": q["diameter"]}
    return {"d": float(d) if d and d > 0 else 0.016, "wll": float(wll or 0.0)}


def legs_of(load) -> tuple:
    """(material "chain" | "wire" | "web" | "round", its sizes, its colour) of the legs the load hangs on."""
    from . import lifting_rig as RG
    s = RG.sling_of(load)
    if s is None or s.problems:
        return "chain", size_of("chain", 0.0, 0.016), ""
    mat = "web" if RG._legs_are_web(load) or s.material == "web" else s.material
    mat = mat if mat in ("chain", "wire", "round", "web") else "chain"
    size = size_of(mat, s.wll or 0.0, s.diameter)
    size["tag"] = set_tag(size, len(load.points))      # task 0825b
    return mat, size, s.colour


def set_tag(size: dict, n: int) -> str:
    """The words on a chain or wire rope set's tag: how many legs of which WLL ("" for a web or round sling, which has a
    label of its own, and for a set without a WLL)."""
    wll = float(size.get("wll") or 0.0)
    if "kind" in size or wll <= 0:
        return ""
    t = f"{wll / 1000.0:.3g} t"
    return f"{n} x {t}" if n > 1 else t


def shackle_size(g) -> tuple:
    """(pin, jaw, inside length, bow bar) of a shackle, m."""
    pin = g.pin if g is not None and g.pin > 0 else 0.03
    return (pin, g.inside_width if g is not None and g.inside_width > 0 else 1.6 * pin,
            g.inside_length if g is not None and g.inside_length > 0 else 3.9 * pin,
            g.bow if g is not None and g.bow > 0 else 0.85 * pin)


def shackle_for(wll_t: float) -> tuple:
    """The sizes of the app's bow shackle of a WLL (t)."""
    from . import lifting_rig as RG
    it = GR.shackle_for(1000.0 * wll_t) if wll_t > 0 else None
    return shackle_size(RG.gear(it.path) if it is not None else None)


def hole_axis(p) -> np.ndarray | None:
    """The axis (world, where the part stands) of the round hole a lift point lies in: the picked one's own, else the
    nearest hole's of its part whose axis runs through the point; None = no hole there."""
    from . import gear_window, logic
    ob = p.obj
    if ob is None or ob.type != "MESH":
        return None
    a = np.array(p.axis, float)
    if np.linalg.norm(a) < 1e-9:
        rows = gear_window._holes_of(ob)
        if rows is None or not len(rows):
            return None
        c = np.array(p.co, float)
        o, d, lo, hi = rows[:, 1:4], rows[:, 4:7], rows[:, 8], rows[:, 9]
        s = np.einsum("ij,ij->i", c - o, d)
        off = np.linalg.norm((c - o) - s[:, None] * d, axis=1)
        ok = (off < HOLE_NEAR) & (s > lo - 0.05) & (s < hi + 0.05)
        if not ok.any():
            return None
        a = d[int(np.argmin(np.where(ok, off, np.inf)))]
    w = np.array(logic.world(ob))[:3, :3] @ a
    n = float(np.linalg.norm(w))
    return w / n if n > 1e-12 else None


# ---------------------------------------------------------------------------------------------------------------------
# what hangs in the hook

def held(scene, crane, load, n: int, material=None, size=None, middle: bool = False) -> Held:
    """What ``n`` legs hang in on this crane's hook (ValueError in words: no hook block)."""
    F = lifting._hook_frame_world(scene, crane)
    if F is None:
        raise ValueError(f"{crane.name} has no hook block.")
    if material is None:
        material, size, _c = legs_of(load)
    swell, long = heave_unit(scene, load)
    # task 0858g: under a heave unit the legs hang in its eye (a plain bar), not in the hook's steel
    hk = LH.plain(max(0.06, 3.0 * size["d"])) if long else hook_of(scene, crane, F)
    pl = LH.arrange(hk, n, material, size["d"], size.get("strand", 0.0), size.get("wll", 0.0), middle,
                    size.get("thick", 0.0))
    if long:
        pl.words = ""                                   # (the words for a hook not measured are not about an eye)
    return Held(hk, pl, F, size, unit=long, swell=swell)


def heave_unit(scene, load) -> tuple:
    """(the set's ``gear_swell.Unit``, its length under this load, m) – (None, 0.0) without one."""
    from ..core import gear_swell as SW
    from ..core import lifting_set as LS
    from . import lifting_rig as RG
    g = RG.set_of(load)
    if g is None:
        return None, 0.0
    g = LS.flatten(g)
    units = SW.find(g)
    if not units:
        return None, 0.0
    look = RG.lookup(scene)
    u = SW.unit_of(units[0], look)
    if u.problems:
        raise ValueError(f"The passive heave unit: {u.problems[0]}.")
    m, _src = lifting.load_mass(scene, load)
    return u, SW.position(u, SW.carried(g, units[0]["id"], float(m), look)).length


def hang(h: Held, bodies, legs) -> HG.Hang:
    """``lifting_hang.solve`` for legs whose ``top`` None is this hook: from the one point under what hangs in it – or,
    on a double hook, from both horns: each leg's (link's) place slides along its horn until it stands square to what
    pulls in it, so hang and places are worked out in turn until they agree."""
    names = [lg.name for lg in legs if lg.top is None]
    h.legs = names
    if h.plan.how != "horns":
        return HG.solve(bodies, legs, h.apex, exact=True)
    R, o = h.F[:3, :3], h.point
    mine = [i for i, lg in enumerate(legs) if lg.top is None]
    h.sides = LH.share(np.round([R.T @ np.asarray(legs[i].bottom[1], float) for i in mine], 4), h.hook.seat.ax)
    down = np.array([0.0, 0.0, -1.0])
    h.tops, h.feet = LH.horn_tops(h.hook, h.plan, h.sides, [down] * len(mine), [1.0] * len(mine))
    linked = sorted(h.feet)                             # the horns whose legs hang in a link: its lower end is a body
    own = len(bodies)
    at = {s: own + k for k, s in enumerate(linked)}
    q = {s: R @ next(t for t, x in zip(h.tops, h.sides) if x == s) + o for s in linked}
    all_bodies = list(bodies) + [HG.Body(LINK_KG, tuple(q[s]), "link", True) for s in linked]
    poses, out = None, None
    for _ in range(12):
        ls = list(legs)
        for i, s, t in zip(mine, h.sides, h.tops):
            lg = legs[i]
            ls[i] = HG.Leg(lg.name, (at[s], q[s]) if s in at else HG.fixed(R @ t + o), lg.bottom, lg.length)
        ls += [HG.Leg(f"{HG.LINK}{s}", HG.fixed(R @ h.feet[s][0] + o), (at[s], q[s]), h.plan.link[1]) for s in linked]
        out = HG.solve(all_bodies, ls, o, start=poses, hold=LH.YAW, exact=True)
        poses = out.poses
        way = {s: _unit(R.T @ (out.legs[len(legs) + k].bottom - out.legs[len(legs) + k].top))
               for k, s in enumerate(linked)}
        pulls = [way[s] if s in way else _unit(R.T @ (out.legs[i].bottom - out.legs[i].top))
                 for i, s in zip(mine, h.sides)]
        was = [h.feet[s][0] if s in at else t for s, t in zip(h.sides, h.tops)]
        h.tops, h.feet = LH.horn_tops(h.hook, h.plan, h.sides, pulls, [1.0] * len(mine))
        now = [h.feet[s][0] if s in at else t for s, t in zip(h.sides, h.tops)]
        if max(float(np.linalg.norm(a - b)) for a, b in zip(was, now)) < SETTLE:
            break
    return HG.on_tops(out, o, names, own)


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / max(1e-12, float(np.linalg.norm(v)))


# ---------------------------------------------------------------------------------------------------------------------
# the scene's objects

def piece(scene, name, parts, mats, F, coll, parent, load):
    """One drawn piece: ``parts`` [(level, slot, Mesh)] in the frame ``F`` (4 x 4, world), a material per slot, a child
    of ``parent`` where it stands now; both detail levels in one mesh, the far one shown from far away."""
    from . import lifting_rig as RG
    from . import lifting_wrap, props_scale
    parts = gear_looks.by_slot(parts, SH_SLOT)
    used = sorted({s for _lv, s, _m in parts})
    me = lifting_wrap.mesh_of(name, [(lv, used.index(s), m) for lv, s, m in parts])
    for s in used:
        me.materials.append(mats[s])
    ob = bpy.data.objects.new(name, me)
    gear_looks.rope(ob, parts)
    coll.objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob.matrix_basis = Matrix(np.asarray(F, float).tolist())
    ob[RG.TAG] = load.name
    ob.hide_select = True
    if any(lv == LH.FAR for lv, _s, _m in parts):
        props_scale.ensure_modifier(ob, scene)
    r = load.rig_objects.add()
    r.obj = ob
    return ob


def SH_SLOT(s) -> int:
    return LH.SLOTS.index(s) if isinstance(s, str) else int(s)


def leg_parts(material: str, a, b, size: dict) -> list:
    """[(level, slot, Mesh)] of one leg between two bars, near and far."""
    return [(lv, s, m) for lv in (LH.NEAR, LH.FAR) for s, m in LH.leg(material, a, b, size, lv)]


def free_leg(material: str, a, b, size: dict) -> list:
    """[(level, slot, Mesh)] of a leg by itself from the place ``a`` (above) to ``b``: where nothing says what steel it
    lies on, a plain bar as thick as its own stands in."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = _unit(a - b)
    ax = np.cross(u, [0.0, 0.0, 1.0])
    ax = _unit(ax) if np.linalg.norm(ax) > 1e-3 else np.array([1.0, 0.0, 0.0])
    r = 0.4 * size["d"] if "kind" in size else 0.7 * size["d"]
    return leg_parts(material, LH.Bar(a, u, ax, r), LH.Bar(b, -u, ax, r), size)


def both(fn) -> list:
    """[(level, slot, Mesh)] of ``fn(level)`` for near and far."""
    return [(lv, "steel", fn(lv)) for lv in (LH.NEAR, LH.FAR)]


def shackle_mats() -> list:
    """A material per slot of a shackle: the painted bow, the bright pin (slot "fittings"), the lug under it ("pads") and
    its weld ("welds")."""
    from . import lifting_rig as RG
    m, pad = RG._mat("shackle"), RG._mat("spreader")
    return [m, m, gear_looks.fitting(), pad, gear_looks.weld(pad)]


def leg_mats(material: str, colour: str) -> list:
    """A material per slot of a leg."""
    from . import lifting_rig as RG
    from . import lifting_wrap
    if material in ("web", "round"):
        m = lifting_wrap._materials({"kind": material + "_sling", "colour": colour}, only=("textile",))
        return [m[0], RG._mat("chain"), m[0], m[0], m[0]]
    m = RG._mat(material)
    if material == "wire":                             # the rope, its thimbles, its pressed ferrules
        return [m, m, gear_looks.fitting(), gear_looks.ferrule(), m]
    return [m, m, gear_looks.fitting(), m, m]


def tag_colour(load) -> str:
    """The colour of the set's tag (task 0657e): what a company's table gave its first chain or wire rope leg, "" = plain."""
    from ..core import lifting_set as LS
    from . import lifting_rig as RG
    g = RG.set_of(load)
    if g is None:
        return ""
    return next((str(n.get("colour") or "") for n in LS.flatten(g).nodes if n.get("kind") in ("chain", "wire")), "")


def link_mats(tag: str = "") -> list:
    """A material per slot of the links in the hook and the set's tag on them (``tag``: its colour)."""
    from . import lifting_rig as RG
    m = RG._mat("chain")
    return [m, m, gear_looks.fitting(), gear_looks.tag(tag), gear_looks.ink()]


def draw(scene, load, h: Held, pins, shackles, axes, names, coll, hook_ob, pin_parent, legs_as, shackle_as, link_as,
         material=None, colour=None, wire_link=None, lugs=None) -> list:
    """The links in the hook, the legs and their shackles, for the legs that hang in it (``pins``: world, as hung).
    ``lugs``: per leg the way out of the face its lug is welded on (world, as hung), None = the load has its own eye."""
    from . import lifting_rig as RG
    if material is None:
        material, _s, colour = legs_of(load)
    R = h.F[:3, :3]
    links, legs, shs = LH.hang_on(h.hook, h.plan, [h.low(p) for p in pins], h.size, shackles,
                                  [None if a is None else R.T @ np.asarray(a, float) for a in axes],
                                  h.sides, h.tops, h.feet)
    out = []
    mats = leg_mats(material, colour)
    for nm, parts in zip(names, legs):
        out.append(piece(scene, legs_as(nm), parts, mats, h.G, coll, hook_ob, load))
    sm = shackle_mats()
    for nm, s, n in zip(names, shs, lugs or [None] * len(shs)):
        lug = [] if n is None else gear_lug.parts(s.size, gear_lug.place(s.pin_at, R.T @ n, s.axis, s.size))
        out.append(piece(scene, shackle_as(nm), both(s.mesh) + lug, sm, h.G, coll, pin_parent, load))
    if links:
        lm = sm if h.plan.how == "hole" else link_mats(tag_colour(load))
        out.append(piece(scene, link_as, links, lm, h.G, coll, hook_ob, load))
    return out


def draw_between(scene, load, a, b, sa, sb, ax_a, ax_b, size, material, colour, coll, hook_ob, pin_parent, leg_name,
                 name_a, name_b, lug=None, low_hook=None) -> list:
    """A leg between two lugs (a spreader's bottom padeye ``a``, the lift point ``b``; world), a shackle at each. ``lug``:
    as in ``draw``, for ``b``. ``low_hook``: (name, (bar, towards) -> (bar, level -> mesh or None)) of a hook between the
    leg and the shackle at ``b`` (task 0930b)."""
    from . import lifting_rig as RG
    F = np.eye(4)
    F[:3, 3] = a
    a0, b0 = np.zeros(3), np.asarray(b, float) - np.asarray(a, float)
    A, B = LH.shackle_at(a0, b0, sa, ax_a), LH.shackle_at(b0, a0, sb, ax_b)
    low, hook = low_hook[1](B.crown(), A.crown().top) if low_hook is not None else (B.crown(), None)
    parts = leg_parts(material, A.crown(), low, size)
    sm = shackle_mats()
    extra = [] if hook is None else [piece(scene, low_hook[0], both(hook), sm, F, coll, pin_parent, load)]
    return extra + [piece(scene, leg_name, parts, leg_mats(material, colour), F, coll, hook_ob, load),
            piece(scene, name_a, both(A.mesh), sm, F, coll, hook_ob, load),
            piece(scene, name_b, both(B.mesh) + ([] if lug is None else gear_lug.parts(
                B.size, gear_lug.place(B.pin_at, lug, B.axis, B.size))), sm, F, coll, pin_parent, load)]


def lug_shackle(wll_t: float) -> tuple:
    """The shackle that goes through ``lifting_shapes.padeye(wll_t)``: its pin in the hole, its jaw over the cheeks."""
    s = SH._wll_scale(wll_t)
    return (1.25 * s, 2.75 * s, 4.9 * s, 1.1 * s)
