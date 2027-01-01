"""The user's own model on a trailer (task 0884k): measured, stood on the bed, tied down, taken off again.

``which(scene, root)`` = the trailers that suit it (``core/vehicles/loads.which``), ``put_on(scene, root, offer)`` = a new trailer under it – the model is
only lifted –, ``put_on(scene, root, trailer=ob)`` = onto one that stands in the scene, ``turn``, ``tie``, ``take_off`` = back to where it stood.

A model on a trailer is held by the constraint ``build.HOLD`` (as a library part on a machine, 0859a): moving the trailer moves it. What a project keeps of
it: ``fr_load_on`` (the trailer) and ``fr_trailer_load`` (its choices and the place it came from) on the model's top; the straps and chains are drawn again from them.
Nothing runs while a film plays."""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix

from . import build


class _Later:
    """A module read at its first use: this one is read at every start of the app for its settings, the vehicles' shapes are not."""

    def __init__(self, name):
        self.__dict__["_name"] = name

    def __getattr__(self, what):
        import importlib
        return getattr(importlib.import_module(self._name, __package__), what)


V, core, vehicles = _Later("..core.vehicles"), _Later("..core.vehicles.loads"), _Later(".vehicles")
HOWS = (("auto", "By itself"), ("straps", "Straps"), ("chains", "Chains"), ("net", "A net"), ("cover", "A cover"), ("none", "Nothing"))      # as loads.HOWS_SEEN

ON, TEXT, TIES, TRUCK = "fr_load_on", "fr_trailer_load", "fr_load_ties", "fr_load_truck"
HEAVY = 3.0                         # tonnes: from here on "By itself" is chains
SLAB = .05                          # m each side of a strap in which nothing may stand through it
OFFERS: dict = {}                   # {(scene, model): [Offer]}: this session's answer to "Which trailer?"


class LoadError(RuntimeError):
    """Why it cannot be done, in plain words."""


def name_of(root) -> str:
    return str(root.get(build.PROP_NAME, "") or root.name)


def target(context):
    """The model that is meant: what is picked, or the only one there is. A trailer is no model."""
    scene = context.scene
    for ob in [context.active_object, *getattr(context, "selected_objects", [])]:
        root = build.model_root_of(ob) if ob is not None and vehicles.of(ob) is None else None
        if root is not None and (ob.select_get() or root.select_get()):
            return root
    roots = [r for r in build.model_roots(scene) if not vehicles.is_vehicle(r)]
    return roots[0] if len(roots) == 1 else None


def trailer_picked(context):
    """A trailer among what is picked, or None."""
    for ob in getattr(context, "selected_objects", []):
        v = vehicles.of(ob)
        if v is not None and _layout(vehicles.spec(v)) is not None:
            return v
    return None


def loaded(scene) -> list:
    """The models that stand on a trailer."""
    return [r for r in build.model_roots(scene) if TEXT in r]


def on(root):
    """The trailer it stands on, or None (it was deleted)."""
    t = root.get(ON)
    return t if isinstance(t, bpy.types.Object) and t.name in bpy.data.objects and vehicles.is_vehicle(t) else None


def title(trailer) -> str:
    """What kind of trailer it is, without its load."""
    return V.title({**vehicles.spec(trailer), "load": "none"})


def kept(root) -> dict:
    try:
        got = json.loads(root.get(TEXT, "{}"))
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def _layout(sp):
    d = V.design_of(sp)
    if d is None or d.frame is None or V.spec.trait(sp, "hitch") is None:
        return None
    return d.frame.layout(sp)


# --------------------------------------------------------------------------------------------- the model, measured
class Reading:
    """A model's shown parts: their points along (u), across (v) and up (z) of its own heading, its weight and centre of gravity."""

    def __init__(self, scene, root):
        from . import floaters, lifting, logic
        from ..core import lifting_load as LD
        parts = [o for o in floaters._parts(scene, root) if not o.hide_render and not o.get("fr_anim_hide")] or floaters._parts(scene, root)
        W = np.array(logic.world(root), float)
        x = W[:2, 0] if np.linalg.norm(W[:2, 0]) > .5 * np.linalg.norm(W[:3, 0]) else W[:2, 1]
        self.heading = math.atan2(x[1], x[0])
        self.parts, items, dens = [], [], {}
        for k in range(2):
            c, s = math.cos(self.heading), math.sin(self.heading)
            R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])
            if k:                                                     # (its long side is what lies along the trailer)
                self.parts = [(P @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]]), T) for P, T in self.parts]
                break
            for ob in parts:
                P, T = floaters._arrays(ob.data)
                if not len(T):
                    continue
                M = np.array(logic.world(ob), float)
                self.parts.append(((P @ M[:3, :3].T + M[:3, 3]) @ R.T, T))
                g = lifting._group_material(scene, ob)[1]
                rho = dens.setdefault(g, LD.density_of(g))
                sol = lifting._solid_of(ob)
                if not sol.closed:
                    B = np.array([list(q) for q in ob.bound_box])
                    sol = LD.box_solid(B.min(0), B.max(0))
                items.append((sol.volume * abs(np.linalg.det(M[:3, :3])) * rho, (M @ np.r_[sol.centroid, 1.0])[:3]))
            if not self.parts:
                raise LoadError(f"'{name_of(root)}' has no parts that show: there is nothing to put on a trailer")
            self._box()
            size = self.hi - self.lo
            if size[0] >= size[1] - 1e-6:
                break
            self.heading += math.pi / 2
        self._box()
        mass, cog = LD.combine(items)
        c, s = math.cos(self.heading), math.sin(self.heading)
        self.tonnes = float(mass) / 1000.0
        cog = np.asarray(cog, float)
        self.cog = float(cog[0] * c + cog[1] * s) if mass > 0 else float(self.lo[0] + self.hi[0]) / 2

    def _box(self):
        self.los = np.array([P[T].reshape(-1, 3).min(0) for P, T in self.parts])
        self.his = np.array([P[T].reshape(-1, 3).max(0) for P, T in self.parts])
        self.lo, self.hi = self.los.min(0), self.his.max(0)

    @property
    def size(self) -> tuple:
        return tuple(float(c) for c in self.hi - self.lo)

    def section(self, u: float) -> np.ndarray:
        """Everything (across, up) within ``SLAB`` of ``u``: the points there and where edges pass its two sides."""
        out = []
        for k in np.nonzero((self.los[:, 0] < u + SLAB) & (self.his[:, 0] > u - SLAB))[0]:
            P, T = self.parts[k]
            Q = P[T]
            Q = Q[(Q[:, :, 0].min(1) < u + SLAB) & (Q[:, :, 0].max(1) > u - SLAB)]
            flat = Q.reshape(-1, 3)
            out.append(flat[np.abs(flat[:, 0] - u) <= SLAB][:, 1:])
            A, B = flat, np.roll(Q, -1, 1).reshape(-1, 3)
            for at in (u - SLAB, u + SLAB):
                cut = (A[:, 0] - at) * (B[:, 0] - at) < 0
                a, b = A[cut], B[cut]
                out.append((a + (b - a) * ((at - a[:, 0]) / (b[:, 0] - a[:, 0]))[:, None])[:, 1:])
        S = np.concatenate(out) if out else np.zeros((0, 2))
        return S if len(S) < 3 else _outline(S)

    def grips(self) -> tuple:
        """Where a chain takes hold: at each end on each side the outermost point of the lower half; ((left …), (right …)) as (u, v, z)."""
        n, _w, h = self.size
        z0 = self.lo[2]
        P = np.concatenate([P[np.unique(T)] for (P, T), lo in zip(self.parts, self.los) if lo[2] < z0 + .55 * h])
        P = P[(P[:, 2] < z0 + max(.12, .55 * h)) & (P[:, 2] > z0 + min(.10, .3 * h))]
        mid = (self.lo[1] + self.hi[1]) / 2
        out = []
        for side in (1, -1):
            row = []
            for end, way in ((self.hi[0], 1), (self.lo[0], -1)):
                Q = P[(np.abs(P[:, 0] - end) < .25 * n) & (side * (P[:, 1] - mid) > 0)]
                if len(Q):
                    row.append(tuple(float(c) for c in Q[np.argmax(side * (Q[:, 1] - mid) + .6 * way * (Q[:, 0] - end))]))
            out.append(tuple(row))
        return tuple(out)


def _outline(S):
    H = core.hull(S)
    return np.asarray(H if len(H) >= 3 else S, float)


def reading(scene, root) -> Reading:
    bpy.context.view_layer.update()
    return Reading(scene, root)


def tonnes_of(scene, got: Reading) -> float:
    typed = float(scene.fresing.vehicle_load.tonnes)
    return typed if typed > 0 else got.tonnes


# --------------------------------------------------------------------------------------------- which trailer
def which(scene, root, got: Reading | None = None) -> list:
    """The offers for this model as it stands, the best first; kept for the panel."""
    got = got or reading(scene, root)
    out = core.which(*got.size, tonnes_of(scene, got))
    why = "" if out else none_words(scene, got.size, tonnes_of(scene, got))
    OFFERS[scene.name, root.name] = (got.size, tonnes_of(scene, got), out, float(scene.fresing.vehicle_load.tonnes), why)
    return out


def none_words(scene, size, tonnes) -> str:
    """Why nothing carries it; a weight worked out from solid shapes is the usual reason."""
    if float(scene.fresing.vehicle_load.tonnes) <= 0 and core.which(*size, min(tonnes, .15 * float(np.prod(size)))):
        return f"Its shapes weigh {tonnes:.0f} t, too heavy for every trailer. A machine drawn solid comes out much too heavy: type its real weight"
    return "No trailer in the app can carry it as it stands: it is too large or too heavy"


def offers(scene, root):
    """(size, tonnes, offers, why there are none) of the last "Which trailer?" for this model, or None (never asked, or another weight was typed since)."""
    got = OFFERS.get((scene.name, root.name)) if root is not None else None
    return (*got[:3], got[4]) if got is not None and got[3] == float(scene.fresing.vehicle_load.tonnes) else None


# --------------------------------------------------------------------------------------------- on and off
def _place(lay, got: Reading) -> float:
    """Where the model's low end (u) comes to lie along the trailer (x), its centre of gravity where the load's middle is meant to be."""
    n = lay.L.size(lay.load_v())[0]
    x = lay.first - lay.load_at[0] - n / 2                            # (the middle of the load's place)
    mid = (got.lo[0] + got.hi[0]) / 2
    front, back = lay.slack
    play = max(0.0, n - got.size[0]) / 2
    x += min(front + play, max(-back - play, mid - got.cog))
    return x - got.size[0] / 2


def put_on(scene, root, offer=None, trailer=None, truck: bool | None = None, turned: bool = False) -> str:
    """Stand the model on a trailer. Returns what to say."""
    from . import parts, place
    if vehicles.is_vehicle(root):
        raise LoadError("Pick a model, not a trailer")
    if TEXT in root:
        take_off(scene, root)
    if build.held_on(root) is not None:
        raise LoadError(f"'{name_of(root)}' is fixed to a part of a machine: let it go first")
    if any(on(r) is trailer for r in loaded(scene)) and trailer is not None:
        raise LoadError("Another model stands on this trailer: take that off first")
    got = reading(scene, root)
    weight = tonnes_of(scene, got)
    try:
        choices = core.own(*got.size, weight)
        if trailer is None:
            if offer is None:
                raise LoadError("Press 'Which trailer?' first")
            sp = V.change(offer.spec, **choices)
        else:
            sp = _with(vehicles.spec(trailer), choices)
        bad = V.problems(sp)
        if bad:
            raise ValueError(bad[0])
    except ValueError as exc:
        raise LoadError(f"It does not fit: {exc}") from None
    pull = offer.truck if trailer is None and (scene.fresing.vehicle_load.truck if truck is None else truck) else None
    if pull is not None:
        sp = core.on_the_road(V, sp, {"legs": "up"})
    lay = _layout(sp)
    before = None if trailer is None else V.write(vehicles.spec(trailer))
    x0, z = _place(lay, got), lay.load_at[1]
    head = got.heading + (math.pi if turned else 0.0)
    # the model in the trailer's own axes: its low end at x0 (its high end when it is turned round), its middle on the middle line, its lowest point on the bed
    c, s = math.cos(got.heading), math.sin(got.heading)
    A = np.eye(4)
    A[:2, :2] = ((c, s), (-s, c))
    A[:3, 3] = -got.lo[0], -(got.lo[1] + got.hi[1]) / 2, -got.lo[2]
    if turned:
        x0 = _place(lay, _Mirror(got))
        A = np.diag([-1, -1, 1, 1]) @ A
        A[0, 3] += got.size[0]
    A[0, 3] += x0
    A[2, 3] += z
    made = trailer is None
    if made:
        # the trailer goes under the model: it is only lifted
        c, s = math.cos(head), math.sin(head)
        T = np.eye(4)
        T[:2, :2] = ((c, -s), (s, c))
        T[:2, 3] = -(T[:2, :2] @ A[:2, 3])
        T[2, 3] = got.lo[2]
        T[:3, 3] = [float(q) for q in T[:3, 3]]
        trailer = vehicles.add(scene, sp, at=tuple(T[:3, 3]), heading=head, name=V.title({**sp, "load": "none"}))
        if pull is not None:
            _add_truck(scene, trailer, pull, sp, T, head)
    else:
        T = np.array(trailer.matrix_world, float)
        T[:3, :3] /= np.linalg.norm(T[:3, :3], axis=0)
        vehicles.change(scene, trailer, **{k: sp[k] for k in sp if k in choices or k in ("permit", "load")})
    was = [list(r) for r in root.matrix_world]
    note = place.move(scene, [root], Matrix(T @ A))
    bpy.context.view_layer.update()
    parts._hold(root, trailer)
    root[ON] = trailer
    root[TEXT] = json.dumps({"how": scene.fresing.vehicle_load.how, "from": was, "made": made, "turned": turned, "tonnes": round(weight, 3),
                             **({"before": before} if before else {})})
    bpy.context.view_layer.update()
    tie(scene, root)
    return core_say(f"'{name_of(root)}' stands on: {title(trailer)}", note)


class _Mirror:
    """A reading seen from its other end."""

    def __init__(self, got):
        self.lo, self.hi, self.size = -got.hi * (1, 1, 0) + got.lo * (0, 0, 1), -got.lo * (1, 1, 0) + got.hi * (0, 0, 1), got.size
        self.cog = -got.cog


def core_say(*notes) -> str:
    return ". ".join(n.rstrip(".") for n in notes if n)


def _with(sp, choices):
    """A trailer of the scene with the model as its load; over the legal size it gets its permit."""
    for more in ({}, {"permit": "yes"}):
        try:
            got = V.change(sp, **more, **choices)
        except ValueError:
            if more:
                raise
            continue
        if got.get("load") == "own" and all(got.get(k) == v for k, v in choices.items()) and not V.problems(got):
            return got
    V.change(sp, **choices)
    raise ValueError("this trailer is too small or too light for it")


def _add_truck(scene, trailer, truck, sp, T, head) -> None:
    rows = V.spec.train({**truck, "trailer": sp})
    x = rows[1][1] if len(rows) > 1 else 0.0                          # (the trailer's own 0 in the truck's coordinates)
    alone = {k: v for k, v in truck.items() if k != "trailer"}
    at = (T @ np.array([-x, 0, 0, 1]))[:3]
    trailer[TRUCK] = vehicles.add(scene, alone, at=tuple(float(c) for c in at), heading=head)


def take_off(scene, root) -> str:
    """Back to where it stood; a trailer that was put under it goes, one that was there stays and gets its old load back."""
    from . import place
    text, t = kept(root), on(root)
    now = root.matrix_world.copy()
    c = root.constraints.get(build.HOLD)
    if c is not None:
        root.constraints.remove(c)
    root.matrix_basis = now
    bpy.context.view_layer.update()
    note = ""
    try:
        note = place.move(scene, [root], Matrix(text["from"]) @ now.inverted())
    except (KeyError, TypeError, ValueError):
        pass
    for k in (ON, TEXT):
        if k in root:
            del root[k]
    if t is not None:
        _untie(t)                    # remove our straps before the vehicle releases its user objects
        if text.get("made"):
            truck = t.get(TRUCK)
            for v in (truck, t):
                if isinstance(v, bpy.types.Object) and vehicles.is_vehicle(v):
                    vehicles.remove(scene, v)
        else:
            old = V.spec.read(text.get("before", ""))
            if old is not None and vehicles.spec(t).get("load") == "own":
                try:
                    vehicles.change(scene, t, **{k: v for k, v in old.items() if k.startswith("load") or k == "permit"})
                except ValueError:
                    pass
    bpy.context.view_layer.update()
    return core_say(f"'{name_of(root)}' stands where it stood before", note)


def turn(scene, root) -> str:
    """The model's other end to the front; a trailer that was put under it stays under it."""
    text, t = kept(root), on(root)
    if t is None:
        raise LoadError("Its trailer is no longer in the project: take the model off and put it on another")
    sp, made, turned = vehicles.spec(t), text.get("made"), not text.get("turned")
    truck = t.get(TRUCK)
    pull = {**vehicles.spec(truck), "trailer": sp} if isinstance(truck, bpy.types.Object) and vehicles.is_vehicle(truck) else None
    keep = scene.fresing.vehicle_load.how
    try:
        scene.fresing.vehicle_load["how"] = _hows().index(text.get("how", "auto"))
        take_off(scene, root)
        if made:
            return put_on(scene, root, core.Offer(sp, "", [], (0, 0, 0), 0.0, [], pull), truck=pull is not None, turned=turned)
        return put_on(scene, root, trailer=t, turned=turned)
    finally:
        scene.fresing.vehicle_load["how"] = _hows().index(keep)


def _hows() -> list:
    return [i for i, _t in HOWS]


# --------------------------------------------------------------------------------------------- tied down
def _untie(t) -> None:
    gone = [o for o in t.children if TIES in o]
    meshes = {o.data for o in gone}
    bpy.data.batch_remove(gone)
    bpy.data.batch_remove([m for m in meshes if m.users == 0])


def plan(scene, root) -> tuple:
    """Straps, chains, boards for a model on its trailer as it stands now: ``loads.lash``'s plan."""
    t, text = on(root), kept(root)
    lay = _layout(vehicles.spec(t))
    got = _on_bed(scene, root, t, lay)
    d = lambda u: -u                                                  # noqa: E731  (d counts backwards from the load's front)
    n, w, h = got.size
    left, right = (tuple((d(u), v, z) for u, v, z in row) for row in got.grips())
    S = _outline(np.concatenate([P[T].reshape(-1, 3)[:, 1:] for P, T in got.parts]))
    d0, d1 = -float(got.hi[0]), -float(got.lo[0])
    how = text.get("how", "auto")
    tonnes = float(text.get("tonnes", 1.0))
    edge = lay.edge_for()
    block = core.Block(d0, d1, tuple(map(tuple, S)), left, right)
    if how == "auto":
        how = "chains" if tonnes >= HEAVY and core.room_for_chains((block,), **edge) else "straps"

    def section(at):
        for off in (0, .06, -.06, .15, -.15, .3, -.3, .6, -.6):
            got_there = got.section(-(at + off))
            if len(got_there) >= 3:
                return got_there
        return S
    return core.lash((block,), how, tonnes=tonnes, section=section, whole=None, behind=max(0.0, d1 - edge["bed"][1]), wider=2 * float(np.abs(S[:, 0]).max()) > V.spec.LEGAL["width"], **edge)


def _on_bed(scene, root, t, lay) -> Reading:
    """The model read in its load's place: u = forward from the load's front, z = up from the bed."""
    got = reading(scene, root)
    c, s = math.cos(got.heading), math.sin(got.heading)
    back = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])             # (heading axes -> world is its transpose)
    M = np.linalg.inv(np.array(t.matrix_world, float))
    at = np.array((lay.first - lay.load_at[0], 0.0, lay.load_at[1]))
    off = got.cog - float(got.lo[0])
    got.parts = [((P @ back) @ M[:3, :3].T + M[:3, 3] - at, T) for P, T in got.parts]
    got._box()
    got.cog = float(got.hi[0]) - off if kept(root).get("turned") else float(got.lo[0]) + off
    return got


def tie(scene, root, how: str | None = None) -> int:
    """Draw how it is tied down (again). Returns how many straps, chains and boards."""
    t = on(root)
    if t is None:
        raise LoadError("Its trailer is no longer in the project: take the model off and put it on another")
    if how is not None:
        root[TEXT] = json.dumps({**kept(root), "how": how})
    _untie(t)
    got = plan(scene, root)
    if not got:
        return 0
    from ..core.vehicles import bake, kit, trailer_frame as F
    from ..core.vehicles.modular import Values
    lay = _layout(vehicles.spec(t))
    m = F.module("shape", "lashing")
    with kit.at_level("near"):
        model = m.make(Values(m, {"ties": got}, "near"))
    model.parts = kit.within(model.parts, F.BUDGET["lashing"][1])
    a, names = bake._arrays(model.parts, model, {})
    me = vehicles._mesh("FR load ties", a, names, [])
    ob = bpy.data.objects.new(f"Lashing of {name_of(root)}", me)
    for col in t.users_collection:
        col.objects.link(ob)
    ob.parent = t
    ob.location = (lay.first - lay.load_at[0], 0.0, lay.load_at[1])
    ob[TIES] = True
    return len(got)


TEST_TONNES = 8.0                   # the test truck is drawn solid: its shapes weigh 420 t


def set_up_test(scene, root) -> str:
    """The test truck on the first trailer the app proposes, as the buttons do (the tour, the PC check, the guide's picture)."""
    scene.fresing.vehicle_load.tonnes = TEST_TONNES
    return put_on(scene, root, which(scene, root)[0])


def test_check(scene) -> str:
    """What the tour and the PC check measure: it stands on the bed, in the middle, tied down, and says so."""
    its = loaded(scene)
    if len(its) != 1 or on(its[0]) is None:
        raise RuntimeError("no model stands on a trailer")
    root, t = its[0], on(its[0])
    lay = _layout(vehicles.spec(t))
    got = _on_bed(scene, root, t, lay)
    low, side = abs(float(got.lo[2])) * 1000, abs(float(got.lo[1] + got.hi[1])) * 500
    if low > 3 or side > 3:
        raise RuntimeError(f"it stands {low:.1f} mm off the bed and {side:.1f} mm beside its middle")
    n = sum(1 for what, _p in plan(scene, root) if what in ("strap", "chain"))
    if n < 2 or not [o for o in t.children if TIES in o]:
        raise RuntimeError(f"only {n} straps or chains hold it")
    return f"{title(t)}: {low:.1f} mm off the bed, {n} straps or chains"


@bpy.app.handlers.persistent
def _forget(*_a) -> None:
    OFFERS.clear()


class FRVehicleLoad(bpy.types.PropertyGroup):
    """Task 0884k: how the next model is put on a trailer."""
    tonnes: bpy.props.FloatProperty(name="Weight", default=0.0, min=0.0, max=500.0, soft_max=100.0, precision=1, step=50,
                                    description="What the model weighs, in tonnes. 0: worked out from its shapes and materials. A hollow machine drawn solid comes "
                                                "out too heavy: type the real weight")
    how: bpy.props.EnumProperty(name="Tied down with", default="auto",
                                items=[("auto", "By itself", f"Chains from {HEAVY:.0f} tonnes on when there is room for them beside it, else straps", 0),
                                       ("straps", "Straps", "Woven straps over it, with a ratchet and corner guards", 1),
                                       ("chains", "Chains", "Chains with a tensioner from its corners to the rings in the bed", 2),
                                       ("net", "A net", "A net over all of it, held by straps", 3),
                                       ("cover", "A cover", "A tarpaulin over all of it, held by straps", 4),
                                       ("none", "Nothing", "It stands loose on the bed", 5)],
                                description="How the model is tied down on the trailer")
    truck: bpy.props.BoolProperty(name="With a truck in front", default=True,
                                  description="Also puts a truck that can pull it in front of the trailer, as a vehicle of its own")


SCENE_PROPS = {"vehicle_load": bpy.props.PointerProperty(type=FRVehicleLoad)}


def register() -> None:
    if _forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget)


def unregister() -> None:
    if _forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget)
