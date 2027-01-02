"""The user's own model on a heavy transporter (task 0889d): supports under it, lashing on it, back to where it stood.

``carry(scene, root)`` = a transporter under the model (the model is only lifted), beams, stools or saddles between, chains. ``carry(scene, root, item)`` = onto a
transporter that stands there. ``fit`` = every support worked out again after something was moved, ``add_piece``, ``stands``, ``lash``, ``take_off``.

**What a project keeps:** one empty per carried load ("Supports under X", ``TEXT`` = the choices and where the load came from, ``LOAD`` = the load), under it an object per piece
(``PIECE`` = its kind and sizes, and – round 2 – what the user chose for it, see ``core/vehicles/heavy_edit.Sup``) and per line (``TIE``). A piece is moved with G, taken away
with Delete: there is no other list of it. **What the user moved, added or typed stays**: ``carry`` once more, ``fit`` after the load or the lines changed place only the others anew. The load and this empty are held to
the transporter's bed by the constraint ``build.HOLD`` and stand in its list of loads, so the film lifts them, carries them and sets them down (``transporter._carry``).

Places are the bed object's own coordinates = ``spmt_frame.Layout``'s: x = 0 its first line, z = 0 the ground at the height it is drawn at."""
from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix

from . import build


class _Later:
    """A module read at its first use: the shapes are not needed when the app starts."""

    def __init__(self, name):
        self.__dict__["_name"] = name

    def __getattr__(self, what):
        import importlib
        return getattr(importlib.import_module(self._name, __package__), what)


S, SH, LA, HL, E, M = (_Later("..core.vehicles." + n) for n in ("heavy_supports", "support_shapes", "heavy_lashing", "heavy_loads", "heavy_edit", "heavy_materials"))
T, W, V, GD = (_Later("." + n) for n in ("transporter", "transporter_ways", "vehicles", "ground_drag"))

TEXT, LOAD, STANDS = "fr_supports", "fr_supports_load", "fr_supports_stands"        # on the empty
PIECE, TIE = "fr_support", "fr_support_tie"                                          # on a piece, on a chain, wire or strap
OWN = "fr_heavy_load"                                                                # on a load of our own: its numbers
SHAPE = "fr_support_shape"                                                           # on a mesh: what it was drawn from


def name_of(ob) -> str:
    return str(ob.get(build.PROP_NAME, "") or ob.name)


# ------------------------------------------------------------------------------------------- finding things
SEEN: dict = {}                                                       # {a load's name: its supports' empty's name}, for what may not look through the scene (support_tags)


def tops(scene) -> list:
    out = [o for o in scene.objects if TEXT in o]
    SEEN.clear()
    SEEN.update((o[LOAD].name, o.name) for o in out if isinstance(o.get(LOAD), bpy.types.Object))
    return out


def top_of(ob):
    """The supports' empty an object belongs to: a piece, a chain, a stand or the load itself."""
    q = ob
    while q is not None:
        if TEXT in q:
            return q
        q = q.parent
    if ob is None:
        return None
    root = W._whole(ob)
    for o in ob.users_scene[0].objects if ob.users_scene else ():
        if TEXT in o and (o.get(LOAD) == root or o.get(STANDS) == root):
            return o
    return None


def load_of(scene, top):
    ob = top.get(LOAD)
    return ob if isinstance(ob, bpy.types.Object) and scene.objects.get(ob.name) == ob else None


def item_of(scene, top):
    """The transporter it stands on, or None (it was deleted)."""
    bed = build.held_on(top)
    return T.of(scene, bed) if bed is not None else None


def kept(top) -> dict:
    try:
        got = json.loads(top.get(TEXT, "{}"))
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def _keep(top, /, **more) -> None:
    top[TEXT] = json.dumps({**kept(top), **more})


def current(context):
    """The carried load that is meant: what is selected, else the active transporter's, else the only one."""
    scene = context.scene
    for ob in [context.active_object, *getattr(context, "selected_objects", [])]:
        if ob is not None and ob.name in scene.objects:
            top = top_of(ob)
            if top is not None:
                return top
            it = T.of(scene, ob)
            if it is not None:
                got = on_item(scene, it)
                if got is not None:
                    return got
    got = tops(scene)
    return got[0] if len(got) == 1 else None


def on_item(scene, item):
    return next((t for t in tops(scene) if item_of(scene, t) == item), None)


def target(context) -> tuple:
    """(what is to be carried, the transporter that is selected with it or None)."""
    scene, item, thing = context.scene, None, None
    for ob in [context.active_object, *getattr(context, "selected_objects", [])]:
        if ob is None or not ob.select_get():
            continue
        if V.of(ob) is not None:
            item = item or T.of(scene, ob)
        elif thing is None and ob.type in ("MESH", "EMPTY"):
            top = top_of(ob)
            thing = load_of(scene, top) if top is not None else W._whole(ob)
    if thing is None:
        roots = [r for r in build.model_roots(scene) if not V.is_vehicle(r)]
        thing = roots[0] if len(roots) == 1 else None
    return thing, item


def pieces_of(top) -> list:
    """[(object, ``heavy_supports.Piece`` where it is now)]"""
    out = []
    for ob in top.children:
        if PIECE in ob:
            out.append((ob, _piece(ob, json.loads(ob[PIECE]))))
    return out


def _piece(ob, q):
    m = ob.matrix_local
    turn = 0.0 if q["kind"] == "stairs" else math.atan2(m[1][0], m[0][0])
    return S.Piece(q["kind"], tuple(float(v) for v in m.translation), q["size"], turn if abs(turn) > 1e-5 else 0.0)


def sup_of(ob):
    """A support with what the user chose for it. One that no longer stands where the app put it was moved by hand: it is his."""
    q = json.loads(ob[PIECE])
    p, was = _piece(ob, q), q.get("at")
    mine = bool(q.get("mine"))
    if was is not None and not mine:
        d = (p.turn - q.get("turn", 0.0) + math.pi) % (2 * math.pi) - math.pi
        mine = math.dist(p.at[:2], was[:2]) > 2e-3 or abs(d) > 2e-3
    home = q.get("home")
    can = q.get("can")
    return E.Sup(p, mine, dict(q.get("set", {})), dict(q.get("auto", {})), tuple(home) if home else None, q.get("said", ""), float(q.get("share", 0.0)), math.inf if can is None else float(can), ob)


def sups_of(top) -> list:
    return [sup_of(ob) for ob in top.children if PIECE in ob and json.loads(ob[PIECE])["kind"] != "stairs"]


def listed(top) -> list:
    """The supports as the panel lists them, from the front to the back: [(title, object, what is stored on it)]"""
    rows = []
    for ob in top.children:
        if PIECE in ob:
            q = json.loads(ob[PIECE])
            if q["kind"] not in ("stairs",):
                rows.append((q["kind"] not in ("cross", "along"), -round(ob.matrix_local.translation.x, 1), -ob.matrix_local.translation.y, ob, q))
    rows.sort(key=lambda v: v[:3])
    count, out = {}, []
    for *_k, ob, q in rows:
        n = count[q["kind"]] = count.get(q["kind"], 0) + 1
        out.append((f"{E.TITLES[q['kind']]} {n}", ob, q))
    return out


def ties_of(top) -> list:
    return [(ob, LA.Tie((q := json.loads(ob[TIE]))["what"], tuple(map(tuple, q["points"])))) for ob in top.children if TIE in ob]


# ------------------------------------------------------------------------------------------- the load, read
class Reading:
    """What a thing shows, in the coordinates ``F`` (4, 4): its ``shape`` (``heavy_supports.Shape``), its weight and where that came from."""

    def __init__(self, scene, root, F, typed: float = 0.0):
        from . import lifting
        from ..core import lifting_load as LD
        own = root.get(OWN)
        inv, parts, items, dens = np.linalg.inv(np.array(F, float)), [], [], {}
        for ob, M, _lo, _hi, ev in GD._shapes(scene, GD.members(scene, [root]).values()):
            P, tri = GD._mesh_arrays(ob, ev)
            if not len(tri):
                continue
            M = inv @ np.array(M, float)
            P, tri = np.asarray(P, float), np.asarray(tri).reshape(-1, 3)
            Q = P @ M[:3, :3].T + M[:3, 3]
            if own:
                kg, at = 1.0, Q.mean(0)
            else:
                g = lifting._group_material(scene, ob)[1]
                sol = LD.solid(P, tri) if ev else lifting._solid_of(ob)
                if not sol.closed:
                    sol = LD.box_solid(P.min(0), P.max(0))
                kg, at = sol.volume * abs(np.linalg.det(M[:3, :3])) * dens.setdefault(g, LD.density_of(g)), (M @ np.r_[sol.centroid, 1.0])[:3]
            parts.append((Q[tri], kg / 1000))
            items.append((kg, at))
        if not parts:
            raise ValueError(f"'{name_of(root)}' shows nothing to carry: show it first")
        mass, cog = LD.combine(items)
        if own:                                                       # drawn as thin shells: its faces say where its weight lies
            t = parts[0][0]
            a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
            cog, mass = (a[:, None] * t.mean(1)).sum(0) / a.sum(), 1000 * HL.tonnes(json.loads(own))
        self.source = "typed" if typed > 0 else "own" if own else "shapes"
        self.tonnes = typed or max(.01, mass / 1000)
        self.shape = S.Shape(parts, self.tonnes, cog)


def heading_of(scene, root) -> tuple:
    """(the way its long side lies – as near to its own front as that allows –, its middle (x, y))."""
    P = T.outline(scene, [root])
    if not len(P):
        raise ValueError(f"'{name_of(root)}' shows nothing to carry: show it first")
    M = np.array(root.matrix_world, float)
    own = math.atan2(M[1, 0], M[0, 0])
    mid, h, _long, _wide = T.lies(P, (own, own + math.pi / 2))
    if math.cos(h - own) < -1e-6:
        h += math.pi
    return h, mid


# ------------------------------------------------------------------------------------------- on
def choices(scene) -> dict:
    q = scene.fresing.vehicle_support
    return {k: getattr(q, k) for k in ("style", "how", "top", "body", "colour", "lines", "trains", "higher", "tonnes")}


def carry(scene, root, item=None, **over):
    """Put ``root`` on a transporter: ``item``, or a new one under it. Returns the supports' empty. ValueError in words.
    One that is carried already: transporter and automatic supports come anew, the user's own ones stay under the load."""
    from . import drive as DR
    if root is None:
        raise ValueError("Select your model first")
    if V.is_vehicle(root):
        raise ValueError("Select a model or a thing, not a vehicle")
    DR.still(scene)
    old = next((t for t in tops(scene) if t.get(LOAD) == root), None)
    own, gone, level, was_made = [], [], "NEW", False
    q = {**choices(scene), **over}
    if old is not None:
        text, mine, here = kept(old), sups_of(old), item_of(scene, old)
        at = text.get("at")
        gone = text.get("gone", [])
        level = _condition().level_of(old)
        if at is not None:
            own = [(o, o.piece.at[0] - at[0], o.piece.at[1] - at[1]) for o in mine if o.mine]
        if here is not None and item in (None, here) and text.get("made"):
            lay = T.machine(here.top)[0]
            item, was_made = None, any(d.thing == here.top for d in DR.items(scene)) or text.get("lines") not in (None, lay.count)
            if was_made:                                             # it drives, or he changed it himself: the same one carries it again
                item = here
        take_off(scene, old)
        if item is not None and T.top_of(scene, item) is None:
            item = None
    if build.held_on(root) is not None:
        raise ValueError(f"'{name_of(root)}' is fixed to a part of a machine: let it go first")
    if item is not None and on_item(scene, item) is not None:
        raise ValueError(f"'{item.name}' carries '{name_of(load_of(scene, on_item(scene, item)) or item.top)}' already: take that off first")
    bpy.context.view_layer.update()
    h, _mid = heading_of(scene, root)
    F = Matrix.Rotation(h, 4, "Z")
    got = Reading(scene, root, F, q["tonnes"])
    if got.shape.wide > .75 * got.shape.long and got.shape.tube() is None:       # a short tube, wider than it is long, still lies along the bed
        other = Reading(scene, root, Matrix.Rotation(h + math.pi / 2, 4, "Z"), q["tonnes"])
        if other.shape.tube() is not None:
            got, h = other, h + math.pi / 2
            F = Matrix.Rotation(h, 4, "Z")
    sp = None if item is None else V.spec(item.top)
    try:
        plan = S.plan(got.shape, sp, q["style"], q["top"], lines=q["lines"], trains=q["trains"], higher=q["higher"])
    except ValueError as exc:
        if got.source == "shapes" and " t" in str(exc) and got.tonnes > .25 * float(np.prod([got.shape.long, got.shape.wide, got.shape.high])):
            raise ValueError(f"Its shapes weigh {got.tonnes:.0f} t. A machine drawn solid comes out much too heavy: type its real weight. ({exc})") from None
        raise
    pieces = _new_sups(plan, got, own, gone, q)
    made, was = item is None, [list(r) for r in root.matrix_world]
    if made:
        zero = np.array([*got.shape.zero, 1.0])
        spot = np.array(F) @ (zero - np.array([*plan.at, 0.0]))
        ground = GD.Ground(scene, set(GD.members(scene, [root, *T.not_ground(scene)])))
        P = T.outline(scene, [root])
        z, _who = ground.under(P, np.full(len(P), float((np.array(F) @ zero)[2]) + .02))
        z = np.asarray(z, float)
        item = T.add(scene, plan.spec, (float(spot[0]), float(spot[1]), float(np.median(z[np.isfinite(z)])) if np.isfinite(z).any() else 0.0), h, f"Transporter under {name_of(root)}")
    W.add_loads(scene, item, [root])                                    # (a thing it carries is no ground for its wheels)
    T.stand(scene, item)
    bed = T.part_of(item.top, "body")
    bpy.context.view_layer.update()
    D = bed.matrix_world @ Matrix.Translation([a - z for a, z in zip(plan.at, got.shape.zero)]) @ F.inverted()
    _move(scene, root, D)
    top = bpy.data.objects.new(f"Supports under {name_of(root)}", None)
    top.empty_display_size = .3
    V._collection(scene).objects.link(top)
    top[LOAD] = root
    top.matrix_world = bed.matrix_world
    top[TEXT] = json.dumps({"from": was, "made": made or was_made, "top": q["top"], "body": q["body"], "colour": q["colour"], "how": q["how"], "style": plan.style, "tonnes": round(got.tonnes, 3),
                            "source": got.source, "lines": plan.lay.count, "gone": gone, "placed": _placed(plan, got.shape)})
    bpy.context.view_layer.update()
    for one in pieces:
        one.key = None
        _write(scene, top, one)
    plan.pieces = [one.piece for one in pieces]
    for ob in (root, top):
        _hold(ob, bed)
    W.add_loads(scene, item, [top])
    bpy.context.view_layer.update()
    for t in LA.ties(got.shape, plan, q["how"]):
        _tie_object(scene, top, t)
    _found(scene, top, plan, got.shape)
    SEEN[root.name] = top.name
    if level != "NEW":
        _condition().set_machine(scene, top, level)
    bpy.context.view_layer.update()
    return top


def _condition():
    from . import condition
    return condition


def _new_sups(plan, got, own, gone, text) -> list:
    """The proposal with the user's own supports in it, every one as high as it has to be."""
    from dataclasses import replace
    mine = []
    for one, dx, dy in own:
        one.piece = replace(one.piece, at=(plan.at[0] + dx, plan.at[1] + dy, one.piece.at[2]))
        mine.append(one)
    return E.work(got.shape, plan.at, plan.lay, E.merge(plan.pieces, mine, gone, plan.at), text.get("top", "timber"), text.get("body", "steel"), got.tonnes, got.shape.cog)


def _placed(plan, shape) -> list:
    """What the automatic supports were worked out for: when it is another, they are placed anew."""
    return [*(round(float(v), 3) for v in plan.at), round(plan.lay.count, 2), round(plan.lay.x0, 2), round(plan.lay.x1, 2), round(plan.tonnes, 2), *(round(v, 2) for v in (shape.long, shape.wide, shape.high))]


def _write(scene, top, one, keep=()) -> bool:
    """A support into its object (a new one when it has none). True when something changed."""
    p = one.piece
    r_ = lambda d: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()}      # noqa: E731
    text = {"kind": p.kind, "size": p.size, "at": [round(float(v), 4) for v in p.at], "turn": round(p.turn, 5), "mine": one.mine, "set": r_(one.set), "auto": r_(one.auto),
            "home": list(one.home) if one.home else None, "said": one.said, "share": round(one.share, 2), "can": None if math.isinf(one.can) else round(one.can, 1)}
    text = json.dumps(text)
    ob = one.key
    if ob is not None and ob[PIECE] == text and math.dist(ob.matrix_local.translation, p.at) < 1e-5:
        return False
    one.key = _piece_object(scene, top, p, one.set.get("colour"), ob, keep)
    one.key[PIECE] = text
    return True


def _move(scene, root, D) -> None:
    from . import place
    if root.get(build.PROP_KIND) in build.MODEL_KINDS:
        place.move(scene, [root], D)
    else:
        root.matrix_world = D @ root.matrix_world
    bpy.context.view_layer.update()


def _hold(ob, bed) -> None:
    from . import parts
    here = ob.matrix_world.copy()
    parts.hold_by(ob, bed, bed.matrix_world.inverted())
    ob.matrix_basis = here


def _let_go(ob) -> None:
    c = ob.constraints.get(build.HOLD)
    if c is not None:
        here = ob.matrix_world.copy()
        ob.constraints.remove(c)
        ob.matrix_basis = here


def _mesh(what: str, draw, name: str):
    """The mesh drawn from ``what``: an equal one is shared."""
    me = next((m for m in bpy.data.meshes if m.get(SHAPE) == what and m.library is None), None)
    if me is None:
        me = V._mesh(name, *SH.arrays(draw()), [])
        me[SHAPE] = what
    return me


NAMES = {"cross": "Beam across", "along": "Beam along", "stool": "Stool", "tower": "Jacking tower", "saddle": "Saddle", "cradle": "Cradle", "trestle": "Stand", "stairs": "Steps"}
STACKS = {"hard": "Timber stack", "soft": "Timber stack", "mats": "Timber mats", "blocks": "Block stack", "concrete": "Concrete blocks", "rubber": "Rubber blocks"}
TIES = {"chain": "Chain", "wire": "Wire", "strap": "Strap"}


def _piece_object(scene, top, p, colour: str | None = None, ob=None, keep=()):
    colour = colour or kept(top).get("colour", "blue")
    title = STACKS.get(p.size.get("body")) if p.kind == "stool" else None
    title = title or ("Timber" if p.kind == "stool" and p.size["high"] < .2 else NAMES[p.kind])
    what = json.dumps([p.kind, p.size, colour], sort_keys=True)
    me = ob.data if ob is not None and ob.data.get(SHAPE) == what else _mesh(what, lambda: SH.draw(p, "near", colour), title)
    if ob is None:
        ob = bpy.data.objects.new(title, me)
        V._collection(scene).objects.link(ob)
        ob.parent = top
    else:
        old = ob.data
        if old != me:
            ob.data = me
            if not keep and ob.name.split(".")[0] != title:         # (not while it is pulled: it is known by its name)
                ob.name = title
            if old.users == 0 and old not in keep:
                bpy.data.meshes.remove(old)
    turn = math.pi if p.kind == "stairs" and p.at[1] < 0 else p.turn
    ob.matrix_local = Matrix.Translation(p.at) @ Matrix.Rotation(turn, 4, "Z")
    ob[PIECE] = json.dumps({"kind": p.kind, "size": p.size, "at": [round(float(v), 4) for v in p.at], "turn": round(p.turn, 5)})
    return ob


def _tie_object(scene, top, tie, ob=None):
    text = json.dumps({"what": tie.what, "points": [[round(float(v), 4) for v in p] for p in tie.points]})
    me = V._mesh(TIES[tie.what], *SH.arrays(LA.draw(tie)), [])
    if ob is None:
        ob = bpy.data.objects.new(TIES[tie.what], me)
        V._collection(scene).objects.link(ob)
        ob.parent = top
    else:
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)
    ob.matrix_local = Matrix.Translation(tie.points[0])
    ob[TIE] = text
    return ob


def _gone(obs) -> None:
    """Take objects out, and the meshes only they used."""
    meshes = {o.data for o in obs if o.type == "MESH"}
    bpy.data.batch_remove(list(obs))
    bpy.data.batch_remove([m for m in meshes if m.users == 0])


def _found(scene, top, plan, shape) -> None:
    """What the panel says about it: the tonnes on a line, the centre of gravity, the outline from above, what is wrong."""
    t, _said = plan.per_line()
    ok = np.isfinite(shape.low)
    rim = [(float(shape.lo[0] + (i + .5) * shape.step + plan.at[0]), float(shape.lo[1] + (j + e) * shape.step + plan.at[1]))
           for i in np.unique(np.linspace(0, shape.n[0] - 1, 40).astype(int)) if ok[i].any() for j, e in ((np.nonzero(ok[i])[0][0], 0), (np.nonzero(ok[i])[0][-1], 1))]
    _keep(top, line=round(t, 2), cog=[round(float(plan.at[0] + shape.cog[0]), 3), round(float(plan.at[1] + shape.cog[1]), 3)], rim=[[round(x, 2), round(y, 2)] for x, y in rim],
          mid=round(float(plan.lay.middle[0]), 4), at=[round(float(v), 4) for v in plan.at], said=list(plan.said), extra=round(sum(S.weight(p) for p in plan.pieces), 2))


# ------------------------------------------------------------------------------------------- changing it
_READ: dict = {}                                                        # the last load that was read: (what tells it is the same, the reading)


def _read_again(scene, root, F, tonnes):
    """``Reading``, or the last one when nothing of the load has changed: a size is typed or a support pulled many times over."""
    inv = F.inverted()
    text = [(o.name, o.data.name, len(o.data.vertices), tuple(round(v, 5) for row in inv @ M_ for v in row)) for o, M_, _a, _b, _e in GD._shapes(scene, GD.members(scene, [root]).values()) if o.data is not None and hasattr(o.data, "vertices")]
    key = (bpy.data.filepath, scene.name, root.name, str(root.get(OWN, "")), round(tonnes, 4), hash(tuple(text)))
    if _READ.get("key") != key:
        _READ.update(key=key, got=Reading(scene, root, F, tonnes))
    return _READ["got"]


def _now(scene, top) -> tuple:
    """(reading, plan as it stands now, the transporter). ValueError in words when a part of it is gone."""
    from . import drive as DR
    DR.still(scene)
    bpy.context.view_layer.update()
    root, item = load_of(scene, top), item_of(scene, top)
    if root is None:
        raise ValueError("What it carried is no longer in the scene: press 'Take it off'")
    if item is None or T.top_of(scene, item) is None:
        raise ValueError("Its transporter is no longer in the scene: press 'Take it off' and carry it again")
    text = kept(top)
    got = _read_again(scene, root, T.part_of(item.top, "body").matrix_world, float(text.get("tonnes", 0)))
    lay = T.machine(item.top)[0]
    plan = S.Plan(V.spec(item.top), lay, tuple(float(v) for v in got.shape.zero), [p for _o, p in pieces_of(top)], text.get("style", "beams"), [], got.tonnes)
    return got, plan, item


def _done(scene, top, got, plan, sups, lines=False, keep=()) -> list:
    """Every support as high as it has to be, what each carries, into the scene. ``lines``: the lashing drawn anew too. Returns what is wrong, in words."""
    text, shape = kept(top), got.shape
    E.work(shape, plan.at, plan.lay, sups, text.get("top", "timber"), text.get("body", "steel"), got.tonnes, shape.cog)
    for one in sups:
        _write(scene, top, one, keep)
    have = {one.key for one in sups}
    _gone([ob for ob, p in pieces_of(top) if p.kind != "stairs" and ob not in have])
    bpy.context.view_layer.update()
    plan.pieces = [p for _o, p in pieces_of(top)]
    said = []
    if lines or not keep:                                             # (not at every step while one is pulled)
        loose = []
        for ob, t in ties_of(top):
            if not lines and not LA.in_the_way(plan, t):
                continue
            new = LA.again(shape, plan, t)
            if new is None:
                loose.append(ob)
            else:
                _tie_object(scene, top, new, ob)
        if loose:
            said.append(f"{len(loose)} of its lines had no free way up to the load any more and {'was' if len(loose) == 1 else 'were'} taken off")
            _gone(loose)
    plan.said = [*said, *_tips(shape, plan, sups)]
    _found(scene, top, plan, shape)
    if _condition().level_of(top) != "NEW":
        _condition().follow(scene, top)
    return plan.said


def fit(scene, top) -> list:
    """After something was moved, added or taken away: every support reaches the load again, every line is drawn anew. When the load itself, its weight or the lines are other ones, the
    automatic supports are placed anew; the user's own stay. Returns what to say."""
    got, plan, _item = _now(scene, top)
    text, sups = kept(top), sups_of(top)
    now = _placed(plan, got.shape)
    was = text.get("placed")
    if was is not None and any(abs(a - b) > .02 for a, b in zip(was, now)):
        sups = _proposed(got, plan, text, [q for q in sups if q.mine], text.get("gone", []), text.get("at") or plan.at) or sups
        _keep(top, placed=now)
    return _done(scene, top, got, plan, sups, True)


def _proposed(got, plan, text, own, gone, at) -> list | None:
    """The automatic supports anew under the load where it stands, the user's own with them. None = there is no way to: they stay as they are."""
    try:
        new = S.plan(got.shape, plan.spec, text.get("style", "auto"), text.get("top", "timber"), place=plan.at)
    except ValueError:
        return None
    return _new_sups(new, got, [(o, o.piece.at[0] - at[0], o.piece.at[1] - at[1]) for o in own], gone, text)


def _tips(shape, plan, sups=None) -> list:
    out = []
    holds = [q.piece for q in sups if q.share > 0 and q.kind in E.HOLDS] if sups is not None else [p for p in plan.pieces if p.kind in E.HOLDS]
    feet = [q for p in holds for q in S._feet(p)]
    if not feet or not S._hull_holds(feet, np.array([plan.at[0] + shape.cog[0], plan.at[1] + shape.cog[1]])):
        out.append("Its centre of gravity lies outside its supports: it would tip. Add a stool beside it")
    return out


# ------------------------------------------------------------------------------------------- one support, by hand (round 2)
def chosen(top, obs) -> list:
    return [o for o in obs if PIECE in o and o.parent == top and json.loads(o[PIECE])["kind"] != "stairs"]


def set_one(scene, top, obs, /, **values) -> list:
    """Sizes, a material or a kind for these supports only; None = by itself again. ``long`` … ``cap`` in metres, ``section``, ``body``, ``top``, ``colour``, ``kind``, and
    ``x`` / ``y`` (from the middle of the bed), ``turn`` (radians). Returns what cannot be, in words."""
    from dataclasses import replace
    got, plan, _item = _now(scene, top)
    sups, said, names = sups_of(top), [], {o.name for o in obs}
    mid = plan.lay.middle[0]
    for q in [q for q in sups if q.key.name in names]:
        q.mine = True
        for k, v in values.items():
            if k == "kind":
                if v == "stool" or v in E.TITLES:
                    E.convert(q, v)
            elif k in ("x", "y"):
                _carry_riders(sups, [q], (mid + v - q.piece.at[0], 0.0) if k == "x" else (0.0, v - q.top_y()))
            elif k == "turn":
                q.piece = replace(q.piece, turn=float(v))
            elif k == "body" and v is not None and not M.may(q.kind, v):
                said.append(f"A {E.TITLES[q.kind].lower()} is not made of {M.BODIES[v].label.lower()}")
            elif v is None or v == 0:
                q.set.pop(k, None)
            else:
                q.set[k] = v
                if k == "section":
                    q.set.pop("high", None), q.set.pop("wide", None)
                elif k in ("high", "wide") and q.kind in E.BEAMS:
                    q.set.pop("section", None)
    _done(scene, top, got, plan, sups, any(q.kind in (*E.BEAMS, *E.TUBES) for q in sups if q.key.name in names))
    return said


def set_all(scene, top, /, **values) -> list:
    """``top``, ``body`` or ``colour`` for every support, also for those that had one of their own. Returns what stays of steel, in words."""
    got, plan, _item = _now(scene, top)
    sups = sups_of(top)
    for q in sups:
        for k in values:
            q.set.pop(k, None)
    _keep(top, **values)
    _done(scene, top, got, plan, sups)
    if "colour" in values:
        paint(scene, top, values["colour"])
    b = values.get("body")
    stay = sorted({E.TITLES[q.kind].lower() + "s" for q in sups if b and not M.may(q.kind, b)})
    return [f"The {' and '.join(stay)} stay steel"] if stay else []


def automatic(scene, top, obs=None) -> list:
    """The app's own places, sizes and materials again: for these supports, or (None) for all of them. Returns what to say."""
    got, plan, _item = _now(scene, top)
    sups, said = sups_of(top), []
    if obs is None:
        _keep(top, gone=[], **{k: v for k, v in choices(scene).items() if k in ("top", "body")})
        text = kept(top)
        new = _proposed(got, plan, text, [], [], plan.at)
        if new is None:
            sups = [q for q in sups if not q.mine or E.automatic(q, plan.at)]
        else:
            sups = new
        _keep(top, gone=[], placed=_placed(plan, got.shape))
    else:
        names = {o.name for o in obs}
        for q in [q for q in sups if q.key.name in names]:
            if not E.automatic(q, plan.at):
                said.append("You added it yourself: it stays there, with its sizes by themselves")
    _done(scene, top, got, plan, sups, True)
    return said


def _carry_riders(sups, moved, d, turn=0.0, about=None) -> list:
    """Move supports by ``d`` (and turn them round ``about``); what stands on a moved beam goes along. Returns all that moved."""
    from dataclasses import replace
    out = list(moved)
    for q in moved:
        for k in (E.riders(sups, q) if q.kind in E.BEAMS else ()):
            if not any(k is o for o in out):
                out.append(k)
    c, s = math.cos(turn), math.sin(turn)
    for q in out:
        x, y = q.piece.at[0], q.piece.at[1]
        if turn and about is not None:
            x, y = about[0] + (x - about[0]) * c - (y - about[1]) * s, about[1] + (x - about[0]) * s + (y - about[1]) * c
        q.piece = replace(q.piece, at=(x + d[0], y + d[1], q.piece.at[2]), turn=(q.piece.turn + turn + math.pi) % (2 * math.pi) - math.pi if turn else q.piece.turn)
        q.mine = True
    return out


class Pull:
    """Supports that follow the mouse: ``to(dx, dy, turn)`` as often as it moves, then ``done()`` or ``back()``. Every one keeps the height it needs all the way."""

    def __init__(self, scene, top, obs, new=()):
        self.scene, self.top = scene, top
        self.got, self.plan, _item = _now(scene, top)
        self.names = {o.name for o in obs}
        self.new = [o.name for o in new]
        self.was = {ob.name: (ob.data, ob.matrix_basis.copy(), ob[PIECE]) for ob in top.children if PIECE in ob}
        self.text = top[TEXT]
        self.start = sups_of(top)
        self.keep = {v[0] for v in self.was.values()}
        P = [q.piece.at for q in self.start if q.key.name in self.names]
        self.about = tuple(np.mean(np.array(P)[:, :2], 0)) if P else (0.0, 0.0)

    def to(self, dx: float, dy: float, turn: float = 0.0) -> None:
        import copy
        sups = [copy.copy(q) for q in self.start]
        _carry_riders(sups, [q for q in sups if q.key.name in self.names], (dx, dy), turn, self.about)
        self.said = _done(self.scene, self.top, self.got, self.plan, sups, False, self.keep)

    def done(self) -> None:
        sups = sups_of(self.top)
        beams = any(q.kind in (*E.BEAMS, *E.TUBES) for q in sups if q.key.name in self.names)
        _done(self.scene, self.top, self.got, self.plan, sups, beams)
        for me in self.keep:
            if me.users == 0:
                bpy.data.meshes.remove(me)

    def back(self) -> None:
        """As if nothing had been pulled: the same shapes, the same words."""
        for name, (me, basis, text) in self.was.items():
            ob = self.scene.objects.get(name)
            if ob is None or name in self.new:
                continue
            old = ob.data
            ob.data, ob.matrix_basis, ob[PIECE] = me, basis, text
            if old != me and old.users == 0 and old not in self.keep:
                bpy.data.meshes.remove(old)
        self.top[TEXT] = self.text
        if self.new:
            _gone([self.scene.objects[n] for n in self.new if n in self.scene.objects])
        bpy.context.view_layer.update()


def copy_pieces(scene, top, obs) -> list:
    """The same supports once more, a little to the back. What stands on a copied beam comes along."""
    import copy
    from dataclasses import replace
    got, plan, _item = _now(scene, top)
    sups, names = sups_of(top), {o.name for o in obs}
    take = [q for q in sups if q.key.name in names]
    for q in list(take):
        take += [k for k in (E.riders(sups, q) if q.kind in E.BEAMS else ()) if not any(k is o for o in take)]
    new = []
    for q in take:
        k = copy.deepcopy(replace(q, key=None))
        k.key, k.home, k.mine = None, None, True
        k.piece = replace(k.piece, at=(k.piece.at[0] - .7, k.piece.at[1], k.piece.at[2]))
        new.append(k)
    _done(scene, top, got, plan, [*sups, *new])
    return [k.key for k in new]


def add_piece(scene, top, kind: str, x: float, y: float) -> list:
    """One piece more at (x, y) of the bed. Returns its objects. ValueError in words."""
    got, plan, item = _now(scene, top)
    lay, shape = plan.lay, got.shape
    x0, x1, half, z = lay.free()
    wood = kept(top).get("top", "timber")
    beams = [p for p in plan.pieces if p.kind in ("cross", "along")]
    if kind in ("chain", "wire"):
        t = LA.one_more(shape, plan, x, y, kind, [q.points[-1] for _o, q in ties_of(top)])
        if t is None:
            raise ValueError("There is no free way from the bed up to the load there: click beside the load, where it has a side")
        out = [_tie_object(scene, top, t)]
    elif kind == "stairs":
        s = 1.0 if y >= 0 else -1.0
        out = [_piece_object(scene, top, S.Piece("stairs", (round(min(max(x, x0), x1), 3), s * (lay.wide / 2 + .42), 0.0), {"high": round(lay.height, 3)}))]
    elif kind == "cross":
        free = [q for q in S.cross_places(lay) if all(abs(q - b.at[0]) > .5 for b in beams if b.kind == "cross")]
        if not free:
            raise ValueError("There is a beam on every cross member already")
        q = min(free, key=lambda v: abs(v - x))
        like = next((b for b in beams if b.kind == "cross"), None)
        size = dict(like.size) if like else {"long": round(lay.wide + .6, 3), "high": .40, "wide": .30, "wood": S.WOOD}
        z = like.at[2] if like else z
        z0 = z + size["high"] + size["wood"]
        if plan.at[2] < z0 + S.TOP - .01:
            raise ValueError("There is no room for a beam under it: carry it again with 'Beams across'")
        row = S._row(shape, plan.at, q, z0, size["long"] / 2, 2, wood, False)
        out = _add(scene, top, got, plan, [S.Piece("cross", (q, 0.0, z), size), *row])
    elif kind in ("saddle", "cradle"):
        like = next((p for p in plan.pieces if p.kind in ("saddle", "cradle")), None)
        u, v = x - plan.at[0], y - plan.at[1]
        across = E.round_at(shape, u, v, True) is not None or shape.tube() is not None
        if not across and E.round_at(shape, u, v, False) is None:
            raise ValueError(f"A {kind} holds a tube: click where the load is round below, or add a stool")
        if any(p.kind in ("saddle", "cradle") and abs(p.at[0] - x) < p.size["long"] / 2 + .3 and abs(p.at[1] - y) < p.size["wide"] / 2 for p in plan.pieces):
            raise ValueError("A saddle stands there already: click beside it")
        size = {k: v for k, v in like.size.items() if k in ("long", "wide", "wood")} if like else {"wood": S.WOOD}
        out = _add(scene, top, got, plan, [S.Piece(kind, (round(x, 3), round(y, 3), z), {"r": 1.0, "up": 1.5, **size}, 0.0 if across else math.pi / 2)])
    else:
        z0, on = S.carrier_under(beams, x, y, z)
        if on is None and not (x0 - .3 < x < x1 + .3 and abs(y) < half + .1):
            raise ValueError("Click on the bed or on a beam: it has to stand on something")
        if kind == "along":
            out = _add(scene, top, got, plan, [S.Piece("along", (round(x, 3), round(y, 3), z), {"long": 3.0, "high": .40, "wide": .30, "wood": S.WOOD})])
        else:
            p = S.stool(shape, plan.at, x, y, z0, wood, force=True)
            if p is None:
                raise ValueError("The load has no face above that place, or no room under it")
            least = {"tower": .7, "trestle": .35}.get(kind, 0.0)
            if p.size["high"] < least:
                raise ValueError(f"A {E.TITLES[kind].lower()} needs {least:g} m or more under the load")
            out = _add(scene, top, got, plan, [S.Piece(kind, (p.at[0], y if kind != "stool" else p.at[1], p.at[2]), dict(p.size))])
    if kind in ("chain", "wire", "stairs"):
        bpy.context.view_layer.update()
        plan.pieces = [p for _o, p in pieces_of(top)]
        plan.said = _tips(shape, plan, sups_of(top))
        _found(scene, top, plan, shape)
    return out


def _add(scene, top, got, plan, pieces) -> list:
    new = [E.Sup(p, True) for p in pieces]
    _done(scene, top, got, plan, [*sups_of(top), *new])
    return [q.key for q in new]


def only_pieces(obs) -> bool:
    """Is what is selected nothing but supports and lines? (The Delete key asks: they have no Remove window.)"""
    obs = list(obs)
    return bool(obs) and all(PIECE in o or TIE in o for o in obs)


def remove_pieces(scene, obs) -> int:
    """Take pieces and lines away (Delete does the same)."""
    todo = [o for o in obs if PIECE in o or TIE in o]
    its = {o.parent for o in todo if o.parent is not None and TEXT in o.parent}
    for top in its:                                                   # (the next proposal leaves them out as well)
        homes = [q.home for q in sups_of(top) if q.key in todo and q.home]
        if homes:
            _keep(top, gone=[*kept(top).get("gone", []), *map(list, homes)])
    n = len(todo)
    _gone(todo)
    for top in its:
        try:
            got, plan, _item = _now(scene, top)
        except ValueError:
            continue
        _done(scene, top, got, plan, sups_of(top))                    # what stood on a beam stands on the bed now
    return n


def lash(scene, top, how: str) -> int:
    """Tie it down anew."""
    got, plan, _item = _now(scene, top)
    _gone([o for o, _t in ties_of(top)])
    _keep(top, how=how)
    new = LA.ties(got.shape, plan, how)
    for t in new:
        _tie_object(scene, top, t)
    return len(new)


def paint(scene, top, colour: str) -> None:
    _keep(top, colour=colour)
    for one in sups_of(top):
        _piece_object(scene, top, one.piece, one.set.get("colour"), one.key)
        _write(scene, top, one)
    for ob, p in [*((o, p) for o, p in pieces_of(top) if p.kind == "stairs"), *(pieces_of(top[STANDS]) if isinstance(top.get(STANDS), bpy.types.Object) else [])]:
        _piece_object(scene, top, p, colour, ob)


def stands(scene, top) -> list:
    """Stands on the ground under the ends of its beams, where the film brings it (without a film: where it is). Returns their objects."""
    _got, plan, item = _now(scene, top)
    old = top.get(STANDS)
    if isinstance(old, bpy.types.Object):
        _gone([*old.children, old])
    _lay, m = T.machine(item.top)
    got, longer = S.stands_under(plan.pieces, plan.lay, m.t.low + .16)
    sups = sups_of(top)
    for q in sups:
        new = next((n for o, n in longer if o == q.piece), None)
        if new is not None:
            k = "long" if q.kind == "cross" else "wide"
            q.auto[k] = new.size[k]
            if k in q.set:
                q.set[k] = new.size[k]
    if longer:
        _done(scene, top, _got, plan, sups)
    a = scene.fresing.animations
    if len(a):
        x, y, z, h, _high = W.last(scene, item)
    else:
        M = item.top.matrix_world
        (x, y, z), h = M @ Matrix.Translation([*m.middle, 0]).translation, math.atan2(M[1][0], M[0][0])
    col = V._collection(scene)
    base = bpy.data.objects.new(f"Stands for {name_of(load_of(scene, top))}", None)
    base.empty_display_size = .3
    col.objects.link(base)
    base.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(h, 4, "Z") @ Matrix.Translation([-v for v in m.middle] + [0])
    top[STANDS] = base
    colour = kept(top).get("colour", "blue")
    out = [_piece_object(scene, base, p, colour) for p in got]
    bpy.context.view_layer.update()
    return out


def take_off(scene, top) -> str:
    """The load back to where it stood; supports, lashing and stands go, and a transporter that was put under it when it has no film of its own."""
    from . import drive as DR
    DR.still(scene)
    text, root, item = kept(top), load_of(scene, top), item_of(scene, top)
    if item is not None:
        for i in reversed([i for i, q in enumerate(item.loads) if q.thing in (root, top)]):
            item.loads.remove(i)
    note = ""
    if root is not None:
        _let_go(root)
        bpy.context.view_layer.update()
        if text.get("from"):
            _move(scene, root, Matrix(text["from"]) @ root.matrix_world.inverted())
        note = f"'{name_of(root)}' stands where it stood before"
    base = top.get(STANDS)
    _gone([*top.children, top, *([*base.children, base] if isinstance(base, bpy.types.Object) else [])])
    if item is not None and text.get("made") and not any(d.thing == item.top for d in DR.items(scene)):
        T.remove(scene, item)
    bpy.context.view_layer.update()
    return note


# ------------------------------------------------------------------------------------------- what the transporter calls
def held(scene, bed) -> list:
    """What is held to a bed."""
    return [o for o in scene.objects if len(o.constraints) and build.held_on(o) == bed]


def before_change(scene, root) -> list:
    """What stands on the bed, before the bed is made anew: [(object, its place over the bed's top)]."""
    bed = T.part_of(root, "body")
    if bed is None:
        return []
    lift = Matrix.Translation((0, 0, -T.machine(root)[1].drawn))
    return [(o, lift @ bed.matrix_world.inverted() @ o.matrix_world) for o in held(scene, bed)]


def after_change(scene, root, was) -> None:
    """The new bed carries what the old one carried, as high over its top as before."""
    if not was:
        return
    bed = T.part_of(root, "body")
    bpy.context.view_layer.update()
    up = Matrix.Translation((0, 0, T.machine(root)[1].drawn))
    for o, P in was:
        c = o.constraints.get(build.HOLD) or o.constraints.new("CHILD_OF")
        c.name, c.set_inverse_pending, c.target = build.HOLD, False, bed
        c.inverse_matrix = bed.matrix_world.inverted()
        o.matrix_basis = bed.matrix_world @ up @ P
    bpy.context.view_layer.update()
    for top in tops(scene):
        if build.held_on(top) == bed:
            try:
                fit(scene, top)
            except ValueError:
                pass


def lines_of(objs) -> list:
    """The chains, wires and straps among what a transporter carries."""
    return [c for o in objs if TEXT in o for c in o.children if TIE in c]


# ------------------------------------------------------------------------------------------- loads of our own
def add_load(scene, kind: str, at=(0.0, 0.0, 0.0), heading: float = 0.0, **sizes):
    """One of ``core/vehicles/heavy_loads``: one object, standing on ``at``."""
    got = HL.new(kind, **sizes)
    ob = bpy.data.objects.new(HL.loads()[kind].label, _mesh(json.dumps(got, sort_keys=True), lambda: HL.draw(got), HL.loads()[kind].label))
    ob[OWN] = json.dumps(got)
    V._collection(scene).objects.link(ob)
    ob.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    bpy.context.view_layer.update()
    return ob
