"""Close-up forms: the ones a picture needs are made for it, shown in it and taken out again (task 0918).

Hand-over note for whoever draws one: ``tasks/0918/CLOSE-API.md``. The rule which thing gets one: ``core/close_up.py``.

**A kind** says ``CLOSE_UP = (Source("shackle", make),)`` in its own module of ``blender/`` (found by name). ``make(recipe,
have)`` gives a Blender mesh; ``recipe`` is what was written on the drawn mesh with ``mark`` (or what the source's ``things``
works out from the object). Things with the same kind, recipe and materials share one form.

**While modelling nothing of it is there.** A render's preparation (``still``: Render image, Render this view, the queue's
pictures, the instructions; ``film`` … ``at(frame)``: the queue's and Quick look's films) looks which things come close, makes
their forms – mesh objects no scene holds – and gives each of these things one more modifier, "FR close-up": in a render it
shows the form in the thing's place, in the 3D view the thing as it is (``Is Viewport``). ``drop`` takes all of it out: when
the render ended, before a save, before an undo. A file that was saved while a picture rendered is swept when it is opened.

Never from ``render_init`` (objects made inside a render's own start stopped Blender 5.2.3): a render Blender starts by
itself shows Normal."""

from __future__ import annotations

import contextlib
import functools
import hashlib
import importlib
import json
import time
from dataclasses import dataclass, field

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import EnumProperty

from ..core import close_up as C

MARK = "fr_close"                   # on a mesh: what its Close-up form is made from (JSON, ``mark``)
PIECE = "fr_piece"                  # face attribute: which piece of the mesh a face belongs to (when it holds several things)
AS_DRAWN = "fr_close_is"            # on a marked mesh: what it looked like when it was marked (``print_of``)
MODIFIER = "FR close-up"
TAG = "fr_close_up"                 # on what this module makes: groups, forms
ALONG = "fr_close_with"             # on what a form's ``make`` made along: materials, node groups, pictures
FORMS = "FR close-up forms"         # the collection of the forms, in no scene
SHOWN = "FR close-up shown"         # the group that says where the forms show
DETAIL = "fresing_detail"           # Object.fresing_detail: the thing's own choice
RIGHT = ("FR prop detail", "FR float")      # modifiers that leave a thing what it is

LEVELS = [("AUTO", "Automatic", "By its size in the picture: Close-up where the camera comes near, Normal, Light far away", 0),
          ("CLOSE", "Close-up", "Everything a photo from 1 m shows, in every render – however far away it is", 1),
          ("NORMAL", "Normal", "As from 5 m and further: nothing more is made for a render", 2),
          ("LIGHT", "Light", "The version for far away: quickest", 3)]


@dataclass
class Thing:
    """One thing that has a Close-up form. ``M`` (4 x 4): the form's frame in the object's own; ``box`` (2, 3) its lowest
    and highest corner in the form's frame (m); ``piece``: its number in the face attribute ``fr_piece`` (None: the whole
    object); ``instance``: it is one of the copies the object's nodes make (a plant of a layer); ``slots``: which of the
    object's materials ``make`` gets, in this order (None: all)."""
    kind: str
    recipe: dict
    M: np.ndarray = field(default_factory=lambda: np.eye(4))
    box: np.ndarray | None = None
    piece: int | None = None
    instance: bool = False
    slots: list | None = None
    context: object = None           # transient builder data, never in the saved recipe or key
    other: tuple | None = None       # matching (object, piece) to hide only if this form succeeds


@dataclass(frozen=True)
class Source:
    """A kind of thing with a Close-up form. ``make(recipe, have)`` → mesh; ``have`` = the drawn thing's materials (``Thing.slots``).

    ``tag`` + ``things(ob, near)``: instead of ``mark``, the things of an object that carries the custom property ``tag``.
    ``many``: they are thousands (a layer of plants): ``things`` is asked once a shot, and ``near(places (n, 4, 4) in the
    object's frame, box)`` → (n,) bool says which of them come close; else ``near`` is None. ``choice(scene, ob)``: the level chosen by hand when it is
    not on the object. ``share``: how much coarser it may be seen (``core.close_up.wanted``). ``modifiers``: names of
    modifiers it may have and still be exchanged."""
    id: str
    make: object
    tag: str = ""
    things: object = None
    choice: object = None
    share: float = 1.0
    modifiers: tuple = ()
    many: bool = False


# ---------------------------------------------------------------------------------------------------------------------
# who has one

@functools.lru_cache(maxsize=None)
def _modules() -> tuple:
    from . import registry
    return tuple(registry.declaring(r"^CLOSE_UP\s*=", word="CLOSE_UP"))


def sources() -> dict:
    """{id: Source} of every module of ``blender/`` that says ``CLOSE_UP = (Source(…), …)``."""
    out = {}
    for name in _modules():
        for s in importlib.import_module(f"{__package__}.{name}").CLOSE_UP:
            out[s.id] = s
    return out


def mark(me, kind: str, recipe: dict, M=None, piece: int | None = None, box=None, slots=None) -> None:
    """Write on a drawn mesh that it – or its faces with ``fr_piece`` = ``piece`` – has a Close-up form. Call it again
    for the next piece. ``recipe``: plain numbers and texts; equal ones share one form, so round what comes from a drag.
    ``M``: the form's frame in the mesh's; ``box``: its corners there (None: read from the faces); ``slots``:
    which of the mesh's material slots ``make`` gets, in this order (None: all)."""
    rows = marks(me)
    if not rows:
        me[AS_DRAWN] = print_of(me)
    M = np.eye(4) if M is None else np.asarray(M, float)
    row = {"k": kind, "r": recipe}
    if not np.allclose(M, np.eye(4), atol=1e-9):
        row["m"] = [round(float(x), 7) for x in M[:3].reshape(-1)]
    if piece is not None:
        row["p"] = int(piece)
    if slots is not None:
        row["s"] = [int(x) for x in slots]
    if box is None:
        box = _box(me, M, piece)
    row["b"] = [round(float(x), 5) for x in np.asarray(box, float).reshape(-1)]
    me[MARK] = json.dumps([*rows, row], separators=(",", ":"))


def unmark(me) -> None:
    """Before a mesh is written again in place."""
    for k in (MARK, AS_DRAWN):
        if k in me:
            del me[k]


def print_of(me) -> list:
    """Seven numbers that tell whether a mesh was edited: how many points, their middle, how far they lie from it."""
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return print_of_points(co.reshape(-1, 3))


def print_of_points(co) -> list:
    co = np.asarray(co, float).reshape(-1, 3)
    if not len(co):
        return [0.0] * 7
    mid = co.mean(0)
    return [float(len(co)), *map(float, mid), *map(float, np.abs(co - mid).mean(0))]


def same_print(a, b) -> bool:
    return len(a) == len(b) and a[0] == b[0] and bool(np.allclose(a[1:], b[1:], atol=1e-4))


def marks(me) -> list:
    text = me.get(MARK)
    if not text:
        return []
    try:
        rows = json.loads(text)
        return [r for r in rows if isinstance(r, dict) and "k" in r and isinstance(r.get("r"), dict)
                and _numbers(r.get("b", [0] * 6), 6) and _numbers(r.get("m", [0] * 12), 12)]
    except (TypeError, ValueError):
        return []


def _numbers(x, n: int) -> bool:
    return isinstance(x, list) and len(x) == n and all(isinstance(v, (int, float)) and np.isfinite(v) for v in x)


def _box(me, M, piece) -> np.ndarray:
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    if piece is not None:
        tot, vi = np.empty(len(me.polygons), np.int32), np.empty(len(me.loops), np.int32)
        me.polygons.foreach_get("loop_total", tot)
        me.loops.foreach_get("vertex_index", vi)
        val = np.empty(len(me.polygons), np.int32)
        me.attributes[PIECE].data.foreach_get("value", val)
        co = co[vi[np.repeat(val == piece, tot)]]
    if not len(co):
        return np.zeros((2, 3))
    inv = np.linalg.inv(M)
    co = co @ inv[:3, :3].T + inv[:3, 3]
    return np.stack([co.min(0), co.max(0)])


def _marked(me) -> list:
    out = []
    for r in marks(me):
        M = np.eye(4)
        if "m" in r:
            M[:3] = np.asarray(r["m"], float).reshape(3, 4)
        out.append(Thing(r["k"], r["r"], M, np.asarray(r.get("b", [0] * 6), float).reshape(2, 3), r.get("p"),
                         slots=r.get("s")))
    return out


def _free(ob, src: Source) -> bool:
    """May the thing be exchanged? Not one with a modifier or a colour of the user's own on it, nor one with the X-ray look or
    a Fade step (``fade``: its materials know how to, the form's do not)."""
    from . import fade
    if ob.get(fade.LOOK) or ob.get(fade.ANIM) or ob.get(fade.FADE, 0.0) > 0.0 or ob.data.shape_keys is not None:
        return False
    for m in ob.modifiers:
        if m.show_render and m.name not in RIGHT and m.name != MODIFIER and m.name not in src.modifiers:
            return False
    return not any(s.link == "OBJECT" and s.material is not None for s in ob.material_slots)


@dataclass
class _Host:
    """An object with things on it, as a look at the scene found it."""
    ob: object
    things: list
    choice: str
    shares: np.ndarray
    many: object = None               # its source when the things are worked out per eye (plants)


def _choice(scene, ob, src: Source | None) -> str:
    """The level chosen by hand: the thing's own, else its source's, else that of what it hangs on."""
    got = getattr(ob, DETAIL, "AUTO")
    if got != "AUTO":
        return got
    got = (src.choice(scene, ob) or "AUTO") if src is not None and src.choice is not None else "AUTO"
    if got == "AUTO" and scene.fresing.props_detail == "LIGHT":           # "Light" for everything: a slow PC
        return "LIGHT"
    return got


def hosts(scene) -> list:
    """Every object of the scene with something that has a Close-up form."""
    S = sources()
    if not S:
        return []
    tagged = [s for s in S.values() if s.tag and s.things is not None]
    kept: dict = {}
    out = []
    for ob in scene.view_layers[0].objects:
        if ob.type != "MESH" or ob.data is None or ob.library is not None:
            continue
        me = ob.data
        took = False
        for src in tagged:
            if src.tag not in ob or not _free(ob, src):
                continue
            things = [] if src.many else src.things(ob, None)
            if things or src.many:
                out.append(_Host(ob, things, _choice(scene, ob, src), np.full(len(things), src.share), src if src.many else None))
                took = True
                break
        if took:
            continue
        if MARK not in me:
            continue
        if me not in kept:
            was = me.get(AS_DRAWN)                              # (edited since – scaled and applied, cut, joined –: his shape)
            kept[me] = [t for t in _marked(me) if t.kind in S] if was is None or same_print(list(was), print_of(me)) else []
        things = kept[me]
        if things and all(_free(ob, S[t.kind]) for t in things):
            out.append(_Host(ob, things, _choice(scene, ob, S[things[0].kind]), np.array([S[t.kind].share for t in things])))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# what the camera sees

def eye_of(cam, wide: float, high: float, dg=None) -> C.Eye:
    """A camera object as ``core.close_up.Eye`` for a picture of ``wide`` x ``high`` points."""
    dg = dg or bpy.context.evaluated_depsgraph_get()
    P = np.array(cam.calc_matrix_camera(dg, x=int(wide), y=int(high)))
    return C.Eye(np.linalg.inv(np.array(cam.matrix_world.normalized())), P, float(wide))


def picture(scene) -> tuple:
    r = scene.render
    k = r.resolution_percentage / 100.0
    return max(16.0, r.resolution_x * k), max(16.0, r.resolution_y * k)


def _place(ob) -> np.ndarray:
    from . import logic
    return np.array(logic.world(ob))


def _look(hosts_, moments_) -> tuple:
    """(per host the finest view of each thing, its length there; per crowd the things near enough). ``moments_`` =
    [(eye, [the hosts' places])] in time order, all of one shot."""
    best = [(np.full(len(h.things), np.inf), np.zeros(len(h.things))) for h in hosts_]
    own = [[] for _ in hosts_]
    rows = [(i, t) for i, h in enumerate(hosts_) for t in range(len(h.things))]
    Ms = np.array([hosts_[i].things[t].M for i, t in rows]).reshape(-1, 4, 4)
    Bs = np.array([hosts_[i].things[t].box for i, t in rows]).reshape(-1, 2, 3)
    who = np.array([i for i, _t in rows], int)
    F, L = np.full(len(rows), np.inf), np.zeros(len(rows))
    crowds = [i for i, h in enumerate(hosts_) if h.many is not None]

    def at(eye, places, there):
        if len(rows):
            f, n = C.seen(eye, places[who] @ Ms, Bs)
            f, n = np.where(there[who], f, np.inf), np.where(there[who], n, 0.0)
            np.minimum(F, f, out=F)
            np.maximum(L, n, out=L)
        for i in crowds:
            if there[i]:
                own[i].append((eye, places[i]))

    last = None
    for eye, places, there in moments_:
        places = np.asarray(places, float).reshape(-1, 4, 4)
        there = np.asarray(there, bool)
        if last is not None:
            for k in range(1, C.STEPS):
                t = k / C.STEPS
                at(C.between(last[0], eye, t), (1 - t) * last[1] + t * places, last[2] | there)
        at(eye, places, there)
        last = (eye, places, there)
    for (i, t), f, n in zip(rows, F, L):
        best[i][0][t], best[i][1][t] = f, n
    for i in crowds:
        src = hosts_[i].many

        def near(places, box, i=i, src=src):
            """(n,) bool: which of the places (in the object's frame) come close in this shot."""
            P = np.asarray(places, float).reshape(-1, 4, 4)
            B = np.broadcast_to(np.asarray(box, float).reshape(-1, 2, 3), (len(P), 2, 3))
            f, n = np.full(len(P), np.inf), np.zeros(len(P))
            for eye, W in own[i]:
                a, b = C.seen(eye, W @ P, B)
                f, n = np.minimum(f, a), np.maximum(n, b)
            near.fine = f
            return C.wanted(f, n, src.share)
        things = src.things(hosts_[i].ob, near) if own[i] else []
        hosts_[i] = _Host(hosts_[i].ob, things, hosts_[i].choice, np.full(len(things), src.share), src)
        best[i] = (np.zeros(len(things)), np.full(len(things), 1e9))
    return hosts_, best


def plan(scene, hosts_, moments_) -> list:
    """[(object, [Thing …])] that show their Close-up form in this shot, the largest in the picture first."""
    if getattr(scene.fresing, "close_best", "CLOSE") == "NORMAL":
        return []
    hosts_, best = _look(list(hosts_), moments_)
    out = []
    for h, (f, n) in zip(hosts_, best):
        want = C.wanted(f, n, h.shares)
        on = [t for t, w in zip(h.things, want) if C.level(h.choice, "CLOSE", bool(w)) == "CLOSE"]
        if on:
            out.append((float(n.max()), h.ob, on))
    out.sort(key=lambda r: (-r[0], r[1].name))
    return [(ob, on) for _n, ob, on in out]


# ---------------------------------------------------------------------------------------------------------------------
# the forms

_KINDS = ("materials", "node_groups", "images", "textures")
_STATE: dict = {"bad": {}, "held": []}      # what could not be made, what stays Normal for a shot


def _mats(t: Thing, ob) -> list:
    all_ = list(ob.data.materials)
    return all_ if t.slots is None else [all_[i] if i < len(all_) else None for i in t.slots]


def _key(t: Thing, ob) -> str:
    from . import close_looks
    mats = [[m.name, m.session_uid, close_looks.painted(m)] if m is not None else "" for m in _mats(t, ob)]
    return hashlib.sha1(json.dumps([t.kind, t.recipe, mats], sort_keys=True).encode()).hexdigest()[:16]


def _collection():
    col = next((c for c in bpy.data.collections if TAG in c and c.library is None), None)
    if col is None:
        col = bpy.data.collections.new(FORMS)
        col[TAG] = "forms"
    return col


def forms() -> dict:
    """{key: form object} there are now."""
    col = next((c for c in bpy.data.collections if TAG in c and c.library is None), None)
    if col is not None:
        return {ob[TAG]: ob for ob in col.objects}
    if _groups():                  # a file saved while a picture rendered: the forms came with the modifiers, the collection not
        return {ob[TAG]: ob for ob in bpy.data.objects if TAG in ob and ob.library is None}
    return {}


def _strays() -> list:
    """Copies of forms that came into the project another way: things pasted or appended that showed one."""
    mine = {ob.session_uid for ob in forms().values()}
    return [ob for ob in bpy.data.objects if TAG in ob and ob.library is None and ob.session_uid not in mine]


def _triangles(me) -> int:
    return len(me.loops) - 2 * len(me.polygons)


def _form(t: Thing, ob, have: dict):
    """The form's object, made when it is not there; None when it cannot be made (the thing stays as it is)."""
    key = _key(t, ob)
    got = have.get(key)
    if got is not None or key in _STATE["bad"]:
        return got
    was = {k: {i.session_uid for i in getattr(bpy.data, k)} for k in (*_KINDS, "objects", "meshes")}
    try:
        recipe = dict(t.recipe)
        if t.context is not None:
            recipe["context"] = t.context
        me = sources()[t.kind].make(recipe, _mats(t, ob))
        if me is None or not len(me.polygons):
            raise RuntimeError("no faces")
    except Exception as exc:  # noqa: BLE001 – a picture with the Normal form rather than none
        print(f"Fresing Render: no Close-up form of '{t.kind}' ({ob.name}): {exc!r}")
        _STATE["bad"][key] = str(exc)
        me = None
    for k in _KINDS:
        for i in getattr(bpy.data, k):
            if i.session_uid not in was[k]:
                i[ALONG] = 1
    if me is None:                                               # (what it had made by then)
        half = [i for k in ("objects", "meshes", *_KINDS) for i in getattr(bpy.data, k) if i.session_uid not in was[k]]
        if half:
            bpy.data.batch_remove(half)
        return None
    me.name = f"FR close-up {t.kind}"
    form = bpy.data.objects.new(me.name, me)
    form[TAG] = key
    _collection().objects.link(form)
    have[key] = form
    return form


# ---------------------------------------------------------------------------------------------------------------------
# the modifier

def _shown_group(in_view: bool | None = None):
    """The group that says where the forms show: in renders, and in the view too while ``in_view``."""
    ng = next((g for g in bpy.data.node_groups if g.get(TAG) == "shown" and g.library is None), None)
    if ng is None:
        ng = bpy.data.node_groups.new(SHOWN, "GeometryNodeTree")
        ng[TAG] = "shown"
        ng.interface.new_socket("Shown", in_out="OUTPUT", socket_type="NodeSocketBool")
        N, L = ng.nodes, ng.links
        out, view, ask = N.new("NodeGroupOutput"), N.new("GeometryNodeIsViewport"), N.new("FunctionNodeInputBool")
        ask.name = "in view"
        ask.boolean = False
        imply = N.new("FunctionNodeBooleanMath")
        imply.operation = "IMPLY"
        L.new(view.outputs[0], imply.inputs[0])
        L.new(ask.outputs[0], imply.inputs[1])
        L.new(imply.outputs[0], out.inputs[0])
    if in_view is not None and ng.nodes["in view"].boolean != in_view:
        ng.nodes["in view"].boolean = in_view
    return ng


def _build(ng, rows) -> None:
    """``rows`` = [(Thing, form object)]: the object without these things, and their forms in their places."""
    from mathutils import Matrix
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    shown = N.new("GeometryNodeGroup")
    shown.node_tree = _shown_group()
    join = N.new("GeometryNodeJoinGeometry")

    def any_of(socks):
        while len(socks) > 1:
            up = []
            for i in range(0, len(socks) - 1, 2):
                n = N.new("FunctionNodeBooleanMath")
                n.operation = "OR"
                L.new(socks[i], n.inputs[0])
                L.new(socks[i + 1], n.inputs[1])
                up.append(n.outputs[0])
            socks = up + ([socks[-1]] if len(socks) % 2 else [])
        return socks[0]

    rest = gin.outputs[0]
    pieces = sorted({t.piece for t, _f in rows if t.piece is not None})
    if pieces:
        at = N.new("GeometryNodeInputNamedAttribute")
        at.data_type = "INT"
        at.inputs["Name"].default_value = PIECE
        hits = []
        for p in pieces:
            c = N.new("FunctionNodeCompare")
            c.data_type, c.operation = "INT", "EQUAL"
            L.new(at.outputs["Attribute"], c.inputs["A"])
            next(s for s in c.inputs if s.name == "B" and s.enabled).default_value = p
            hits.append(c.outputs[0])
        cut = N.new("GeometryNodeDeleteGeometry")
        cut.domain = "FACE"
        L.new(rest, cut.inputs[0])
        L.new(any_of(hits), cut.inputs["Selection"])
        rest = cut.outputs[0]
    copies = [t for t, _f in rows if t.instance]
    if copies:
        pos = N.new("GeometryNodeInputPosition")
        hits = []
        for t in copies:
            d = N.new("ShaderNodeVectorMath")
            d.operation = "DISTANCE"
            L.new(pos.outputs[0], d.inputs[0])
            d.inputs[1].default_value = tuple(t.M[:3, 3])
            c = N.new("FunctionNodeCompare")
            c.data_type, c.operation = "FLOAT", "LESS_THAN"
            L.new(d.outputs["Value"], c.inputs["A"])
            next(s for s in c.inputs if s.name == "B" and s.enabled).default_value = 0.002
            hits.append(c.outputs[0])
        cut = N.new("GeometryNodeDeleteGeometry")
        cut.domain = "INSTANCE"
        L.new(rest, cut.inputs[0])
        L.new(any_of(hits), cut.inputs["Selection"])
        rest = cut.outputs[0]
    if pieces or copies:
        L.new(rest, join.inputs[0])
    for t, form in rows:
        if form is None:
            continue
        info = N.new("GeometryNodeObjectInfo")
        info.transform_space = "ORIGINAL"
        info.inputs["Object"].default_value = form
        info.inputs["As Instance"].default_value = True
        put = N.new("GeometryNodeTransform")
        made = info.outputs["Geometry"]
        if not t.instance and len(rows) <= 4:           # in the view a shape of its own: Convert to Mesh there keeps it
            real, pick, view = N.new("GeometryNodeRealizeInstances"), N.new("GeometryNodeSwitch"), N.new("GeometryNodeIsViewport")
            pick.input_type = "GEOMETRY"
            L.new(made, real.inputs[0])
            L.new(view.outputs[0], next(s for s in pick.inputs if s.name == "Switch" and s.enabled))
            L.new(made, next(s for s in pick.inputs if s.name == "False" and s.enabled))
            L.new(real.outputs[0], next(s for s in pick.inputs if s.name == "True" and s.enabled))
            made = next(s for s in pick.outputs if s.enabled)
        L.new(made, put.inputs["Geometry"])
        loc, rot, size = Matrix(t.M.tolist()).decompose()
        put.inputs["Translation"].default_value = loc
        put.inputs["Rotation"].default_value = rot.to_euler()
        put.inputs["Scale"].default_value = size
        L.new(put.outputs[0], join.inputs[0])
    sw = N.new("GeometryNodeSwitch")
    sw.input_type = "GEOMETRY"
    L.new(shown.outputs[0], next(s for s in sw.inputs if s.name == "Switch" and s.enabled))
    L.new(gin.outputs[0], next(s for s in sw.inputs if s.name == "False" and s.enabled))
    L.new(join.outputs[0], next(s for s in sw.inputs if s.name == "True" and s.enabled))
    L.new(next(s for s in sw.outputs if s.enabled), gout.inputs[0])


def _groups() -> list:
    return [g for g in bpy.data.node_groups if TAG in g and g.library is None]


def _hosts_now(groups) -> list:
    """[(object, its modifier)] that show a form now – also a copy the user made meanwhile."""
    if not groups:
        return []
    users = bpy.data.user_map(subset=set(groups), key_types={"NODETREE"}, value_types={"OBJECT"})
    out = []
    for ob in {o for us in users.values() for o in us if isinstance(o, bpy.types.Object)}:
        out += [(ob, m) for m in ob.modifiers if m.type == "NODES" and m.node_group is not None and TAG in m.node_group]
    return out


def _hold(obs) -> None:
    """These things stay Normal whatever their distance (``props_scale``'s modifier), all others go by it again: what shows
    a form keeps the rest of its Normal shape, and what would turn from Normal to Light within a shot does not."""
    from . import props_scale as PS
    was, _STATE["held"] = _STATE["held"], list(obs)
    now = {ob.session_uid for ob in obs}
    for ob in was:
        try:
            if ob.session_uid not in now and ob.modifiers.get(PS.MODIFIER) is not None:
                PS.ensure_modifier(ob)
        except ReferenceError:                                    # deleted meanwhile
            pass
    for ob in obs:
        PS.hold_normal(ob)
    if not now:
        PS.heal()                              # (a copy made meanwhile, a file saved meanwhile, an undo)


def show(rows, in_view: bool = False, steady=()) -> int:
    """Make the scene show exactly these: ``rows`` = [(object, [Thing …])]; ``steady``: things that stay Normal. Returns how
    many things show their form."""
    old = {ob: m for ob, m in _hosts_now(_groups())}
    have, wanted, used, tris, left, n = forms(), {}, set(), 0, 0, 0
    cuts = {}
    for ob, things in rows:
        got = []
        for t in things:
            key = _key(t, ob)
            if key not in used and tris >= C.MOST_TRIANGLES:
                left += 1
                continue
            form = _form(t, ob, have)
            if form is None:
                continue
            if key not in used:
                used.add(key)
                tris += _triangles(form.data)
            got.append((t, form, key))
            if t.other is not None:
                carrier, piece = t.other
                cuts.setdefault(carrier, []).append(piece)
        if got:
            sig = hashlib.sha1(json.dumps([[k, np.round(t.M, 6).tolist(), t.piece, t.instance] for t, _f, k in got])
                               .encode()).hexdigest()[:16]
            wanted[ob] = (sig, [(t, f) for t, f, _k in got])
            n += len(got)
    for carrier, pieces in cuts.items():
        wanted[carrier] = ("cut " + str(pieces), [(Thing("cut", {}, piece=i), None) for i in pieces])
    if left:
        print(f"Fresing Render: {left} more things would come close: they stay Normal (the picture has enough)")
    by_sig = {g[TAG]: g for g in _groups()}
    if wanted:
        _shown_group(in_view)
    for ob, m in old.items():
        if ob not in wanted:
            ob.modifiers.remove(m)
    for ob, (sig, got) in wanted.items():
        ng = by_sig.get(sig)
        if ng is None:
            ng = bpy.data.node_groups.new(MODIFIER, "GeometryNodeTree")
            ng[TAG] = sig
            _build(ng, got)
            by_sig[sig] = ng
        m = old.get(ob)
        if m is None:
            m = ob.modifiers.new(MODIFIER, "NODES")
            m.show_expanded = False
        if m.node_group is not ng:
            m.node_group = ng
    _hold([*wanted, *(ob for ob in steady if ob not in wanted)])
    _tidy({s for s, _g in wanted.values()}, used)
    return n


def _tidy(sigs: set, keys: set) -> None:
    """What no thing shows any more goes: groups, forms, and what ``make`` made along for them."""
    old = [ob for k, ob in forms().items() if k not in keys] + _strays()
    gone = [g for g in _groups() if g[TAG] not in sigs and (g[TAG] != "shown" or not sigs)]
    if gone:
        bpy.data.batch_remove(gone)
    meshes = [ob.data for ob in old if ob.data is not None]
    if old:
        bpy.data.batch_remove(old)
    meshes = [me for me in meshes if me.users == 0]
    if meshes:
        bpy.data.batch_remove(meshes)
    if not keys:
        cols = [c for c in bpy.data.collections if TAG in c and c.library is None]
        if cols:
            bpy.data.batch_remove(cols)
        for _ in range(3):                                        # (a material's own groups and pictures after it)
            free = [i for k in _KINDS for i in getattr(bpy.data, k) if ALONG in i and i.library is None and i.users == 0]
            if not free:
                break
            bpy.data.batch_remove(free)


def drop(*_args) -> None:
    """Everything of it out of the project."""
    groups = _groups()
    _STATE["bad"].clear()
    _hold([])
    if not groups and not any(TAG in c for c in bpy.data.collections):
        return
    for ob, m in _hosts_now(groups):
        ob.modifiers.remove(m)
    _tidy(set(), set())


def counts() -> dict:
    """How many datablocks of the kinds a form makes there are (tests, PC check: the same before and after)."""
    return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "collections", *_KINDS)}


def in_view() -> bool:
    """Do the forms show in the 3D view now (the button *Show Close-up in the view*)?"""
    ng = next((g for g in bpy.data.node_groups if g.get(TAG) == "shown" and g.library is None), None)
    return ng is not None and ng.nodes["in view"].boolean


@contextlib.contextmanager
def swept():
    """``with close_up.swept():`` – several pictures one after another, each with its own ``still``: all out at the end."""
    try:
        yield
    finally:
        drop()


# ---------------------------------------------------------------------------------------------------------------------
# a picture, a film

@contextlib.contextmanager
def _framed(scene, mode: str = "", shape: str = ""):
    """The scene's camera framed for an upright or square film as ``video.apply_shape_fit`` does it, and back again."""
    from ..core import brand
    d = scene.camera.data if mode and scene.camera is not None and scene.camera.type == "CAMERA" else None
    if d is None or shape == "presentation" or d.get("fr_shaped") == mode:
        yield
        return
    was = d.sensor_fit, d.sensor_height, d.ortho_scale
    if mode == brand.FIT_CROP:
        d.sensor_fit, d.sensor_height = "VERTICAL", d.sensor_width * brand.CROP_ASPECT
        d.ortho_scale *= brand.CROP_ASPECT
    else:
        d.sensor_fit = "HORIZONTAL"
    try:
        yield
    finally:
        d.sensor_fit, d.sensor_height, d.ortho_scale = was


def _moment(hosts_, eye) -> tuple:
    return eye, [_place(h.ob) for h in hosts_], [not h.ob.hide_render for h in hosts_]


def still(scene, size=None, in_view: bool = False) -> int:
    """Before a picture of the active camera as the scene stands. Never stops a render: without a form it shows Normal."""
    try:
        bpy.context.view_layer.update()                       # (a thing just added is in the view layer's list from here on)
        found = hosts(scene) if scene.camera is not None else []
        if not found:
            drop()
            return 0
        eye = eye_of(scene.camera, *(size or picture(scene)))
        return show(plan(scene, found, [_moment(found, eye)]), in_view)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the Close-up forms are left out of this render:", repr(exc))
        try:
            drop()
        except Exception as again:  # noqa: BLE001
            print("Fresing Render: … and not taken out:", repr(again))
        return 0


def cuts(scene, anim, last: int) -> list:
    """The frames at which the film cuts to another view: its Cut steps, cameras bound to markers, jumps of the film's
    camera nobody named."""
    from . import animation, steps
    out = [m.frame for m in scene.timeline_markers if m.camera is not None]
    if anim is not None:
        out += [animation.frame_of(anim, b.start) for b in animation._camera_steps(anim, by_time=False)
                if steps.camera_mode(b) == "CUT"]
    cam = scene.camera
    if cam is not None and cam.parent is None and cam.animation_data is not None and cam.animation_data.action is not None:
        curves = [c for c in _curves(cam) if c.data_path == "location"]
        if curves:
            P = np.zeros((last, 3))
            P[:] = np.array(cam.location)
            for c in curves:
                P[:, c.array_index] = [c.evaluate(f) for f in range(1, last + 1)]
            out += [i + 1 for i in C.jumps(P)]
    return out


def _curves(ob) -> list:
    from bpy_extras import anim_utils
    ad = ob.animation_data
    try:
        bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    except Exception:  # noqa: BLE001 – an action without a slot moves nothing
        bag = None
    return list(bag.fcurves) if bag is not None else []


class Film:
    """The levels of a whole film, worked out once: ``at(frame)`` before each frame's render, ``end()`` after it. The
    choice hangs on the film alone – not on the piece that is rendered –, so every card and every piece shows the same."""

    def __init__(self, scene, anim, last: int, size, in_view: bool = False, fit: tuple = ()):
        """``fit`` = (Crop or Extend, the film's shape): the camera is not framed for it yet (``video.apply_shape_fit``)."""
        self.scene, self.in_view, self.now, self.seconds = scene, in_view, -1, 0.0
        self.shots, self.plans, self.steady = [(1, last)], [], []
        t0 = time.perf_counter()
        try:
            with _framed(scene, *fit):
                self._work_out(anim, last, size)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the Close-up forms are left out of this film:", repr(exc))
            self.plans, self.steady = [], []
        self.seconds = time.perf_counter() - t0

    def _work_out(self, anim, last, size) -> None:
        scene = self.scene
        bpy.context.view_layer.update()
        found = hosts(scene) if getattr(scene.fresing, "close_best", "CLOSE") != "NORMAL" else []
        swap = _switching(scene)
        if scene.camera is None or not (found or swap):
            return
        self.shots = C.shots(1, last, cuts(scene, anim, last))
        far = float(scene.fresing.props_far)
        here = scene.frame_current
        try:
            for frames in C.moments(self.shots):
                rows, near = [], np.full(len(swap), np.inf)
                away = np.zeros(len(swap))
                for f in frames:
                    scene.frame_set(f)
                    rows.append(_moment(found, eye_of(scene.camera, *size)))
                    if swap:
                        c = np.array(scene.camera.matrix_world.translation)
                        d = np.array([np.linalg.norm(np.array(ob.matrix_world.translation) - c) for ob in swap])
                        near, away = np.minimum(near, d), np.maximum(away, d)
                self.plans.append(plan(scene, found, rows))
                self.steady.append([ob for ob, a, b in zip(swap, near, away) if a <= far < b])
        finally:
            scene.frame_set(here)

    def at(self, frame: int) -> None:
        """The forms of the shot ``frame`` is in."""
        if not self.plans:
            return
        k = next((i for i, (a, b) in enumerate(self.shots) if a <= frame <= b), len(self.shots) - 1)
        if k == self.now and (not self.plans[k] or _groups()):      # (a save or another picture may have taken them out)
            return
        self.now = k
        try:
            n = show(self.plans[k], self.in_view, self.steady[k])
            if n:
                print(f"shot {k + 1} of {len(self.shots)}: {n} things in Close-up", flush=True)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the Close-up forms are left out of this shot:", repr(exc))
            self.plans = []
            drop()

    def end(self) -> None:
        """The film ended (or was stopped)."""
        self.now = -1
        drop()

    def words(self) -> str:
        """For the job's log: "3 things in 2 of 5 shots"."""
        n = len({(ob.name, t.piece, str(t.M[:3, 3])) for rows in self.plans for ob, on in rows for t in on})
        return f"{n} {'thing' if n == 1 else 'things'} in {sum(1 for p in self.plans if p)} of {len(self.shots)} shots"


def _switching(scene) -> list:
    """The things that switch between Normal and Light by the distance (``props_scale``'s modifier on Automatic)."""
    from . import props_scale as PS
    if scene.fresing.props_detail != "AUTO":
        return []
    return [ob for ob in scene.view_layers[0].objects if ob.type == "MESH" and getattr(ob, DETAIL, "AUTO") == "AUTO"
            and ob.modifiers.get(PS.MODIFIER) is not None]


# ---------------------------------------------------------------------------------------------------------------------
# keeping it out of the file and of the undo steps

@persistent
def _before_save(*_args) -> None:
    if not bpy.app.is_job_running("RENDER"):                       # (a picture that renders needs them: swept at the next opening)
        drop()


@persistent
def _out(*_args) -> None:
    drop()


def _clean_up_paste():
    if bpy.app.is_job_running("RENDER"):
        return 1.0
    drop()
    return None


@persistent
def _came_in(*_args) -> None:
    """Something was pasted or appended: when it brought a form along, all of them go (from a timer: not inside the paste)."""
    if (any(TAG in ob for ob in _strays()) or len([g for g in _groups() if g[TAG] == "shown"]) > 1
            or (_groups() and not any(TAG in c for c in bpy.data.collections))) and not bpy.app.timers.is_registered(_clean_up_paste):
        bpy.app.timers.register(_clean_up_paste, first_interval=0.05)


def outside_write() -> None:
    """Before ``bpy.data.libraries.write`` (no save handler runs there)."""
    _before_save()


_HANDLERS = (("blend_import_post", _came_in), ("save_pre", _before_save), ("undo_pre", _out), ("redo_pre", _out), ("undo_post", _out), ("redo_post", _out),
             ("load_post", _out))


def _detail_changed(ob, context) -> None:
    from . import props_scale as PS
    if ob.modifiers.get(PS.MODIFIER) is not None:
        PS.ensure_modifier(ob, context.scene)


SCENE_PROPS = {
    "close_best": EnumProperty(
        name="Nothing better than", default="CLOSE",
        items=[("CLOSE", "Close-up", "Things beside the machine show everything a photo shows where the camera comes near", 0),
               ("NORMAL", "Normal", "No Close-up forms in this project's pictures and films: for a slow PC or a quick look", 1)],
        description="The best quality that lifting gear, a workshop's things, fittings, props and trees get in this project's "
                    "pictures and films. Close-up forms are only made while a picture renders; the 3D view shows Normal"),
    "close_plants": EnumProperty(
        name="Plants from near", items=[LEVELS[0], LEVELS[2]], default="AUTO",
        description="Trees and plants the camera comes near to: Automatic draws them with their bark, buds and every leaf in "
                    "pictures and films; Normal leaves them as the 3D view has them"),
}


def register() -> None:
    setattr(bpy.types.Object, DETAIL, EnumProperty(
        name="Detail", items=LEVELS, default="AUTO", update=_detail_changed,
        description="How much of this thing is drawn. Automatic goes by its size in the picture, for a whole shot of a film; the "
                    "others hold it there. Its size and place never change"))
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    if hasattr(bpy.types.Object, DETAIL):
        delattr(bpy.types.Object, DETAIL)
