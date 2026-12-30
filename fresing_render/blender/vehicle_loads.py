"""What the user put on a vehicle of the app is his (task 0931): a load, a machine, a lamp, a camera, another vehicle – never deleted with it.

``split(root)`` tells the vehicle's own objects from his. Whoever deletes objects of a vehicle goes through here: ``let_go`` when the vehicle goes (his
things stay where they stand), ``aside`` round a change that makes its objects anew (they hang on it again afterwards, where they were)."""
from __future__ import annotations

from contextlib import contextmanager

import bpy
from mathutils import Matrix

from ..core import lamps as core_lamps
from . import build, lamps, logic, tree_maps, vehicles as B

OWN = (B.PART, B.LOGO, lamps.GLOW, lamps.LIGHT, lamps.BEAM)
MOVES = ("location", "rotation", "scale", "delta_")
ON_FACES = ("SHRINKWRAP", "FOLLOW_PATH", "CLAMP_TO", "GEOMETRY_ATTRIBUTE")     # constraints that need a shape to point at


def _is_own(o) -> bool:
    return B.TEXT not in o and (any(k in o for k in OWN) or o.get(build.PROP_KIND) in (lamps.HELPER_KIND, *build.JOINT_KINDS))


def split(root, maps=None) -> tuple:
    """(the vehicle's own objects, itself first; the top ones of what others hung on it or on a part of it)."""
    maps = maps or tree_maps.reading()
    own, others, todo = [], [], [root]
    while todo:
        o = todo.pop()
        own.append(o)
        for c in maps.children(o):
            (todo if _is_own(c) else others).append(c)
    return own, others


def held(objects) -> list:
    """[(object, its constraint)] of everything outside ``objects`` that is fixed to, follows or looks at one of them."""
    mine = set(objects)
    return [(o, c) for o in bpy.data.objects if len(o.constraints) and o not in mine for c in o.constraints if getattr(c, "target", None) in mine]


def _animated(o) -> bool:
    """User animation on a vehicle or one of its own objects. Lamps supply their own drivers even on a new vehicle."""
    if getattr(o.data, "shape_keys", None) is not None:              # (the app gives a vehicle none: 0999b)
        return True
    for owner in (o, o.data):
        ad = getattr(owner, "animation_data", None)
        if ad is None:
            continue
        if ad.action is not None or len(ad.nla_tracks):
            return True
        for curve in ad.drivers:
            path = curve.data_path
            if lamps.LIGHT in o:
                if owner == o.data and path == "energy":
                    continue
                if path == "rotation_euler" and curve.array_index == 2 and "fmod(" in curve.driver.expression:  # beacon
                    continue
            if lamps.BEAM in o and path in ("hide_render", "hide_viewport", f'["{core_lamps.prop(o[lamps.BEAM])}"]'):
                continue
            return True
    return False


def carrying(roots) -> set:
    """Those of ``roots`` that carry a load, a joint or the user's animation. One look through the project."""
    with tree_maps.operation(reads=True) as maps:
        parts = {r: split(r, maps) for r in roots}
    of = {o: r for r, (own, _others) in parts.items() for o in own}
    return {r for r, (own, others) in parts.items() if others or any(o.get(build.PROP_KIND) in build.JOINT_KINDS or _animated(o) for o in own)} \
        | {of[c.target] for _o, c in held(of)}


# ---------------------------------------------------------------------------
# the vehicle goes
# ---------------------------------------------------------------------------

def _keyed(o) -> bool:
    """Is its place keyed or driven (numbers that count from what it hangs on)?"""
    ad = o.animation_data
    return ad is not None and (bool(ad.nla_tracks) or any(c.data_path.startswith(MOVES) for c in (*lamps._curves(o), *ad.drivers)))


def _own_place_says_it(o, leaving) -> bool:
    """Is one place enough for ``o`` once the constraints ``leaving`` are gone – at every frame? Not with a parent, keys or another constraint left."""
    from .vessel_motion import CON
    ad = o.animation_data
    return o.parent is None and not _keyed(o) and all(c in leaving or c.name == CON for c in o.constraints) \
        and not (ad is not None and any(c.data_path.startswith("constraints[") for c in (*lamps._curves(o), *ad.drivers)))


def _carry(o):
    """What its own place is counted from because of its parent; None = not to be said so simply (it hangs on a corner of a mesh, or on a bone)."""
    return logic.world(o.parent) @ o.matrix_parent_inverse if o.parent_type == "OBJECT" else None


def _free(o, at: Matrix | None, world: Matrix) -> None:
    """Its place from now on without anything above it: ``at`` @ what it was, or simply ``world``."""
    rest = build.PROP_REST_BASIS
    if o.get(build.PROP_KIND) in build.MODEL_KINDS and rest in o:
        build.set_mat(o, rest, at @ build.get_mat(o, rest) if at is not None else world)
    o.matrix_basis = at @ o.matrix_basis if at is not None else world


def _stand(o, at: Matrix, like=None):
    """An empty at ``at`` that takes the place of what ``o`` was on. ``like``: an object whose faces or curve ``o`` needs there: a hidden copy of it instead."""
    stand = bpy.data.objects.new(f"{o.name} stand", None) if like is None else like.copy()
    if like is not None:
        stand.name, stand.parent = f"{o.name} stand", None
        stand.animation_data_clear()
        stand.constraints.clear()
        for k in list(stand.keys()):                                      # (no part of a vehicle any more)
            del stand[k]
        stand.display_type, stand.hide_render = "BOUNDS", True
    stand.empty_display_size = .5
    for col in o.users_collection:
        col.objects.link(stand)
    stand.matrix_basis = at
    return stand


def _stand_for(o, c):
    """What ``o``'s constraint ``c`` points at from now on: it stands where its target stands, so ``c`` gives the same at every frame."""
    t = c.target
    like = t if c.type in ON_FACES or getattr(c, "subtarget", "") else None
    on = _carry(t) if t.parent is not None and getattr(c, "target_space", "WORLD") != "WORLD" else None
    if on is None:
        return _stand(o, logic.world(t), like)
    stand = _stand(o, t.matrix_basis.copy(), like)                        # (its place is read from its parent on)
    stand.parent = _stand(o, on)
    stand.matrix_parent_inverse = Matrix.Identity(4)
    return stand


def _on_a_stand(o, at: Matrix) -> None:
    """Keep the former parent or hold transform separate from the channels that keys and drivers rewrite each frame."""
    stand = _stand(o, at)
    was = o.matrix_basis.copy()
    o.parent = stand
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = was


def let_go(scene, roots) -> tuple:
    """The vehicles ``roots`` are about to be deleted: everything of others stays where it stands, let loose. Returns (the objects that go,
    the names of what was let loose)."""
    roots = list(dict.fromkeys(roots))
    going, others = [], []
    with tree_maps.operation(reads=True) as maps:
        for r in roots:
            own, more = split(r, maps)
            going += own
            others += more
    others = [o for o in others if o not in roots]                       # (a vehicle on a vehicle, and both go)
    tied = held(going)
    if not others and not tied:
        return going, []
    from . import vessel_motion
    bpy.context.view_layer.update()
    with vessel_motion.at_rest(scene):                                   # (on a moving ship: where they stand on a still sea)
        return going, _loosen(scene, others, tied)


def _loosen(scene, others: list, tied: list) -> list:
    rows = [(o, _carry(o), logic.world(o)) for o in others]
    ties = [(o, c, logic.world(c.target) @ c.inverse_matrix if c.name == build.HOLD else None, logic.world(o)) for o, c in tied]
    for o, at, world in rows:
        if at is not None and _keyed(o):
            _on_a_stand(o, at)
            continue
        was = o.matrix_basis.copy()
        o.parent = None
        o.matrix_basis = was
        _free(o, at, world)
    kept, stands, leaving = [], {}, {}
    for o, c, _at, _world in ties:
        leaving.setdefault(o, []).append(c)
    plain = {o for o, cs in leaving.items() if _own_place_says_it(o, cs)}
    for o, c, at, world in ties:
        if at is None and o not in plain or at is not None and o.parent is not None:
            # What it follows comes on top of its keys, its own parent and its other constraints: no place of its own says all that (0999b, 1000e). It stays
            # tied, to a stand where the vehicle was.
            row = o, c.target, getattr(c, "target_space", "WORLD") != "WORLD", c.type in ON_FACES or getattr(c, "subtarget", "")
            c.target = stands[row] = stands.get(row) or _stand_for(o, c)
            if c.name == build.HOLD:                                     # (that name is for a part of a machine; the ship takes this one along)
                c.name = f"{build.HOLD} (stand)"
            kept.append(o)
            continue
        o.constraints.remove(c)
        if at is None:
            _free(o, None, world)
        elif _keyed(o):
            _on_a_stand(o, at)
        else:
            _free(o, at, world)
    if ties:
        from . import parts
        parts._ride(scene)
    return [o.name for o in dict.fromkeys([*others, *(o for o, c, at, _w in ties if at is not None or o in kept)])]


def words(names) -> str:
    """The one line about what was let loose ("" = nothing)."""
    from ..core.words import plural
    from .drive import shown_name
    if not names:
        return ""
    ob = bpy.data.objects.get(names[0])
    first = f"'{shown_name(ob) if ob is not None else names[0]}'"
    if len(names) == 1:
        if ob is not None and any(c.type != "CHILD_OF" and getattr(getattr(c, "target", None), "name", "").startswith(f"{ob.name} stand") for c in ob.constraints):
            return f"{first} followed a vehicle that is gone: it stays where it was"
        return f"{first} was on a vehicle that is gone: it stays where it was"
    return f"{first} and {plural(len(names) - 1, 'more thing', 'more things')} were on vehicles that are gone: they stay where they were"


SAID = [""]                          # the last such line (tests)


def tell(names) -> None:
    """Show that line at the mouse, once the button that deleted the vehicle is done."""
    SAID[0] = line = words(names)
    if not line:
        return
    print(f"Fresing Render: {line}")
    if bpy.app.background:
        return

    def show():
        wm = bpy.context.window_manager
        win = bpy.context.window or (wm.windows[0] if wm and wm.windows else None)
        if win is not None:
            with bpy.context.temp_override(window=win, screen=win.screen):
                wm.popup_menu(lambda menu, _context: menu.layout.label(text=line), title="Vehicle removed", icon="INFO")
        return None
    bpy.app.timers.register(show, first_interval=.1)


# ---------------------------------------------------------------------------
# the vehicle is made anew
# ---------------------------------------------------------------------------

def _there(o) -> bool:
    try:
        return bpy.data.objects.get(o.name) == o
    except ReferenceError:
        return False


@contextmanager
def aside(*roots):
    """While it lasts nothing of others hangs on these vehicles: their parts can be deleted and made anew, their lamps are theirs alone. Afterwards
    everything hangs on them again and stands where it stood – on the same part, or on the vehicle when it has no such part any more. Give the
    objects that replace a top object to what this hands out: ``new[old's name] = root``."""
    new: dict = {}
    with tree_maps.operation(reads=True) as maps:
        parts = {r: split(r, maps) for r in dict.fromkeys(roots)}
    at_all = {o: r for r, (own, _others) in parts.items() for o in own}
    ties = held(at_all)
    if not ties and not any(others for _own, others in parts.values()):
        yield new
        return
    bpy.context.view_layer.update()
    rows = []
    for r, (_own, others) in parts.items():
        for o in others:
            p = o.parent
            rows.append((o, r, r.name, p, p.get(B.PART, ""), logic.world(p), o.parent_type, o.parent_bone, tuple(o.parent_vertices), o.matrix_parent_inverse.copy(),
                         o.matrix_basis.copy(), logic.world(o)))
    links = [(o, c.name, at_all[c.target], at_all[c.target].name, c.target, c.target.get(B.PART, ""), logic.world(c.target)) for o, c in ties]
    for o, *_x, world in rows:
        o.parent = None
        o.matrix_basis = world
    try:
        yield new
    finally:
        def now(r, name, p, part):
            """(what it hangs on now, is that the very same object)"""
            if _there(p):
                return p, True
            top = new.get(name) or (r if _there(r) else bpy.data.objects.get(name))
            return next((o for o in split(top)[0] if part and o.get(B.PART) == part), top) if top is not None else None, False
        bpy.context.view_layer.update()
        for o, r, name, p, part, was, how, bone, corners, inverse, basis, world in rows:
            on, same = now(r, name, p, part)
            if on is None:
                continue
            is_at = logic.world(on)
            put = o.matrix_basis.copy()                                  # (a vehicle on a vehicle, both changed: it may stand a little else by now)
            o.parent = on
            if same and how != "OBJECT":
                o.parent_type, o.parent_bone, o.parent_vertices = how, bone, corners
                o.matrix_parent_inverse = inverse
            else:
                o.matrix_parent_inverse = inverse if same and is_at == was else is_at.inverted() @ was @ inverse
            o.matrix_basis = basis
            if not same and how != "OBJECT":
                o.matrix_parent_inverse = Matrix.Identity(4)
                o.matrix_basis = is_at.inverted() @ world
            elif how == "OBJECT" and max(abs(a - b) for u, v in zip(put, world) for a, b in zip(u, v)) > 1e-4:
                o.matrix_basis = (is_at @ o.matrix_parent_inverse).inverted() @ put
        for o, cname, r, name, p, part, was in links:
            c, (on, same) = o.constraints.get(cname), now(r, name, p, part)
            if c is None or on is None:
                continue
            is_at = logic.world(on)
            c.target = on
            if hasattr(c, "inverse_matrix") and is_at != was:
                c.inverse_matrix = is_at.inverted() @ was @ c.inverse_matrix
        bpy.context.view_layer.update()
