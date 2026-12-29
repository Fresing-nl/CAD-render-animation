"""The overhead crane as an app-made model (task 0617, Surroundings C1; shapes and rig: ``core/workshop_crane.py``).

``make(scene, crane, at=…)`` builds a crane from its choices and returns its root; ``remake(scene, root, crane)``
changes one in place. The Workshop maker (0623), the ready-made workshop (0570) and later Lifting L8 call these.

**What is made.** A model like an imported one, so everything that works on a model works on it – joints, lead
motions, the animation, the clash check, 3 Looks, hide / show:

* a **root** (an empty marked as a model root, in a collection of its own) with the crane's choices on it
  (``TAG`` = the JSON of ``Crane.to_data()`` – all a project stores of the crane; the meshes are made again);
* under it the sub-assemblies **Runway**, **Bridge** → **Trolley** → **Hook block** (empties, all at the root's own
  place: every size is in the meshes, so a change of span or height moves no object and no joint);
* under those about twenty **parts** (meshes, one per ``Piece``), each in a material group of the scene ("Crane
  paint", "Crane rails" … – its first material slot, so the user repaints a crane in 3 Looks) with fixed small looks
  in further slots (the capacity plate's picture, the stops' red, the beacon);
* three **joints** made by ``joints.create``: bridge along the runway, trolley across (it rides on the bridge's),
  hoist down (it rides on the trolley's), with their limits; value 0 everywhere = the parked crane;
* the **hoist rope**: a part under the Trolley whose lower ends hang on the hoist joint by a Hook modifier (task 0803c,
  as the placed cranes' ropes) – no Python and no driver, so it works with scripts off, and no transform on the object.
  The falls go down with the hook and lean with it when the load swings (``swing.py``: a new crane starts on Calm). The
  rope is left out of the clash check (``clash.leave_out``): it touches the sheaves by design.

``remake`` writes the meshes again into the same objects (objects are added or removed only when a piece comes or goes:
one girder ↔ two, pendant ↔ radio, a walkway, own columns), sets the limits, hangs the rope on the hoist joint again, and keeps the
joints, their values (brought inside the new limits), lead motions and animation steps.

**Jib and gantry cranes** (task 0626a, ``Crane.kind``) are made by the same functions: their "bridge" joint is a jib's
slew (a Rotate joint, radians) or a gantry's travel, their sub-assemblies are called Pillar / Brackets / Track and Arm /
Gantry – the keys and tags stay "runway" and "bridge". ``remake`` also changes the kind (or moves a wall jib's axis):
the joints are then made again, under their names where they still mean the same.

Nothing here walks the scene: a crane's objects are found through its own collection.
"""

from __future__ import annotations

import collections
import json

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import build, joints
from ..core import workshop_crane as core
from ..core import workshop_crane_kinds as core_kinds

TAG = "fr_wcrane"                        # on a crane's root: its choices (JSON)
PART = "fr_wcrane_part"                  # on every object of a crane: "runway" … (sub-assembly) or "bridge/Girders" (part)
ASSEMBLIES = {"runway": "Runway", "bridge": "Bridge", "trolley": "Trolley", "hook": "Hook block"}
KEYS = ("side", "bridge", "trolley", "hoist")               # the joints a crane may have, each on the one before
ROPE = "rope/Hoist rope"
ROPE_NAMES = ("Hoist rope", "Load chain")                    # what that part is called: a rope hoist's, a chain hoist's
ROPE_HOOK, ROPE_GROUP = "FR hook block", "block"     # the rope's Hook modifier, and the points it holds
OLD_ROPE_KEY = "Lower"                   # the shape key of a rope made before task 0803c (hung on the hook at Build)
LIFT_AND_MOVE = "Lift and move"
NEW_SWING = "CALM"                       # a crane made from task 0803c on: its load swings a little (0803, the owner)


# ----------------------------------------------------------------------------------------------------------------------
# finding
# ----------------------------------------------------------------------------------------------------------------------

def is_crane(ob) -> bool:
    return ob is not None and TAG in ob


def cranes(scene) -> list:
    """The roots of the scene's overhead cranes."""
    return [r for r in build.model_roots(scene) if TAG in r]


def crane_of(root) -> core.Crane:
    """The choices stored on a crane's root."""
    try:
        data = json.loads(root.get(TAG) or "{}")
    except (TypeError, ValueError):
        data = {}
    return core.Crane.from_data(data)                            # (no dict, NaN, a text for a number: start values)


def objects(root) -> dict:
    """{"bridge": the Bridge sub-assembly, "bridge/Girders": that part, …} – from the crane's own collection."""
    out = {}
    for col in root.users_collection:
        for ob in col.objects:
            key = ob.get(PART)
            if key and ob is not root:
                out[key] = ob
    return out


def joint(scene, root, key: str):
    """The crane's joint "bridge" (a jib's "slew", a gantry's "travel") / "trolley" / "hoist" (found by what it moves:
    the user may rename it); "side": a gantry on castors rolling across. None: this kind has no such joint (a single
    track: no "bridge")."""
    ob = objects(root).get({"side": "runway", "bridge": "bridge", "slew": "bridge", "travel": "bridge", "trolley": "trolley", "hoist": "hook"}[key])
    return joints.joint_of_object(scene, ob) if ob is not None else None


def hook_point(scene, root) -> Vector:
    """The hook's seat (where a sling lies) in the world, at the joints' present values."""
    c = crane_of(root)
    v = {k: (joints.get_value(j) if j is not None else 0.0)
         for k, j in ((k, joint(scene, root, k)) for k in KEYS)}
    return root.matrix_world @ Vector(core.hook_point(c, v["bridge"], v["trolley"], v["hoist"], v["side"]))


# ----------------------------------------------------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------------------------------------------------

def _group_name(look: str, c: core.Crane) -> str:
    name = core.LOOKS[look][0]
    col = core.colour_of(c, look)
    if col != core.start_colour(look):                           # a section in another colour: a group of its own
        name = f"{name} {col}"
    return name


def _group_look(scene, look: str, c: core.Crane):
    """(the group's name, its material) of a look that is a material group of the scene; the group is made with the
    crane's start look when it is new, and left as the user set it when it is there."""
    from . import logic, materials
    _n, mat, _col, wear, rust = core.LOOKS[look]
    name = _group_name(look, c)
    col = core.colour_of(c, look)
    s = scene.fresing
    g = s.groups.get(name)
    if g is None:
        g = logic.ensure_group(s, name)
        g.material = mat
        if col:
            g.color = col
        g.wear = wear
        g.rust = rust
    return name, materials.group_material(g)


def _plain(name: str, rgb, rough: float, metal: float = 0.0, glow: float = 0.0):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat["fr_material"] = "crane"                                 # the app's, not the user's own
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if glow:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = glow
    mat.diffuse_color = (*rgb, 1.0)
    return mat


def plate_pixels(text: str, width: int = 520, height: int = 200) -> np.ndarray:
    """The capacity plate's picture: the text in black on white with a thin black edge – (height, width) grey
    values 0 … 1, row 0 at the top. Drawn with the app's own decal code; no maker's name, no logo."""
    from . import decals
    from ..core import decal_art as art
    masks = art.canvas(width, height)
    size = 0.6 * height / 0.72                                   # a capital letter is about 0.72 x size high
    polys, _w = art.text_triangles(decals.glyph_source(), text, width / 2.0, 0.8 * height, size,
                                   max_width=0.82 * width, align="CENTER")
    if polys:
        art.paint(masks, art.INK, polys)
    grey = 0.93 - 0.9 * masks[..., art.INK]
    e = max(3, height // 28)
    grey[:e, :] = grey[-e:, :] = 0.03
    grey[:, :e] = grey[:, -e:] = 0.03
    return grey


def _plate(text: str):
    name = f"FR crane plate {text}"
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    grey = plate_pixels(text)
    h, w = grey.shape
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = (grey[::-1] ** 2.2)[..., None]               # the picture is kept as screen values
    img.pixels.foreach_set(rgba.reshape(-1))
    img.update()
    img.file_format = "PNG"
    img.pack()
    mat = _plain(name, (0.85, 0.85, 0.85), 0.45)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (bsdf.location.x - 320, bsdf.location.y)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _tidy_plates() -> None:
    """Capacity plates no crane shows any more (a remake to another capacity, a crane removed) leave the project."""
    for mat in [m for m in bpy.data.materials if m.name.startswith("FR crane plate ") and m.users == 0]:
        img = bpy.data.images.get(mat.name)
        bpy.data.materials.remove(mat)
        if img is not None and img.users == 0:
            bpy.data.images.remove(img)


def _fixed(look: str, c: core.Crane):
    if look == "plate":
        return _plate(core.capacity_text(c.capacity_t))
    if look == "red":
        return _plain("FR crane red", (0.52, 0.02, 0.015), 0.4)
    if look == "pendant":
        return _plain("FR crane yellow plastic", (0.78, 0.5, 0.02), 0.5)
    return _plain("FR crane beacon", (1.0, 0.32, 0.0), 0.25, glow=1.5)


# ----------------------------------------------------------------------------------------------------------------------
# objects
# ----------------------------------------------------------------------------------------------------------------------

def _uid(scene) -> str:
    taken = {r.get(build.PROP_UID) for r in cranes(scene)}
    n = 1
    while f"fr-crane/{n}" in taken:
        n += 1
    return f"fr-crane/{n}"


def _mark(ob, kind: str, uid: str, name: str, key: str) -> None:
    ob[build.PROP_KIND] = kind
    ob[build.PROP_UID] = uid
    ob[build.PROP_NAME] = name
    ob[build.PROP_INSTANCE] = ""
    ob[build.PROP_COLOR] = ""
    ob[build.PROP_CAD_MATERIAL] = ""
    ob[PART] = key
    for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(ob, k, Matrix.Identity(4))
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3


def _write(me, piece: core.Piece) -> None:
    """The piece's triangles into the mesh ``me`` (what was in it goes)."""
    m, slot = piece.mesh, piece.slots
    me.clear_geometry()
    n_v, n_t = len(m.v), len(m.t)
    me.vertices.add(n_v)
    me.loops.add(n_t * 3)
    me.polygons.add(n_t)
    if n_t:
        me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(m.v, dtype=np.float32).reshape(-1))
        me.attributes[".corner_vert"].data.foreach_set("value", np.ascontiguousarray(m.t, dtype=np.int32).reshape(-1))
        me.polygons.foreach_set("loop_start", np.arange(0, n_t * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if n_t:
        me.polygons.foreach_set("use_smooth", np.ascontiguousarray(m.s, dtype=bool))
        me.polygons.foreach_set("material_index", np.ascontiguousarray(slot, dtype=np.int32))
        if m.uv is not None:
            uv = me.uv_layers.new(name="UVMap")
            uv.uv.foreach_set("vector", np.ascontiguousarray(m.uv, dtype=np.float32).reshape(-1))
    me.update()


def _materials(scene, ob, piece: core.Piece, c: core.Crane, was: core.Crane | None = None) -> None:
    """Slot 0: the look of the piece's material group (on the object, as every part has it); the further slots: the
    other looks its triangles use (on the mesh). ``was``: the crane's choices before a remake – a part still in the
    group those gave it follows a new colour; a part the user moved to another group stays there."""
    from . import materials
    me = ob.data
    want = []
    group = ""
    for i, look in enumerate(piece.looks):
        if look in core.LOOKS:
            name, mat = _group_look(scene, look, c)
            if i == 0:
                group = name
        else:
            mat = _fixed(look, c)
        want.append(mat)
    while len(me.materials) > len(want):
        me.materials.pop(index=len(me.materials) - 1)
    for i, mat in enumerate(want):
        if i >= len(me.materials):
            me.materials.append(mat)
        elif me.materials[i] is not mat and i > 0:
            me.materials[i] = mat
    for i in range(1, len(ob.material_slots)):
        if ob.material_slots[i].link != "DATA":
            ob.material_slots[i].link = "DATA"
    cur = ob.get("fr_group_manual")
    first = piece.looks[0] if piece.looks and piece.looks[0] in core.LOOKS else ""
    if group and (not cur or (was is not None and first and cur == _group_name(first, was))):
        ob["fr_group_manual"] = group
        ob[build.PROP_GROUP] = group
    g = scene.fresing.groups.get(ob.get("fr_group_manual", "") or "")
    materials.assign(ob, materials.group_material(g) if g is not None else want[0])


def _rope_ends(ob, v: np.ndarray, low: np.ndarray) -> None:
    """The rope's points as at the rig's zero; its lower ends (``low``) in the vertex group the Hook modifier holds."""
    me = ob.data
    if me.shape_keys is not None:                                # (a crane made before task 0803c)
        ob.shape_key_clear()
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(v, dtype=np.float32).reshape(-1))
    me.update()
    vg = ob.vertex_groups.get(ROPE_GROUP) or ob.vertex_groups.new(name=ROPE_GROUP)
    vg.remove(range(len(v)))
    vg.add([int(i) for i in np.nonzero(low)[0]], 1.0, "REPLACE")


def rope_hooked(ob) -> bool:
    """Do the rope's lower ends hang on a joint by its Hook modifier (task 0803c)?"""
    m = ob.modifiers.get(ROPE_HOOK) if ob.type == "MESH" else None
    return m is not None and m.type == "HOOK" and m.object is not None and ROPE_GROUP in ob.vertex_groups


def _hang_rope(scene, ob, j, top: float | None = None) -> bool:
    """The falls' lower ends hang on the hoist joint's motion: they go down with the hook and lean with it when it
    swings (task 0803c). No Python and no driver runs. ``top``: how far above the joint's start the falls come off the
    trolley (``FRJoint.swing_top``). True when something changed."""
    if j is None or not joints.is_valid(j) or ob.data is None:
        return False
    changed = False
    if ob.data.shape_keys is not None:                           # made before task 0803c: a shape key took them down
        keys = [np.empty(len(ob.data.vertices) * 3, np.float32) for _ in range(2)]
        for kb, co in zip(ob.data.shape_keys.key_blocks, keys):
            kb.data.foreach_get("co", co)
        base, far = (k.reshape(-1, 3).copy() for k in keys)
        low = np.abs(far - base).max(axis=1) > 1e-6
        base[low, 2] -= core.ROPE_SHORT
        if ob.data.users > 1:                                    # (a copy of the crane shows the same mesh)
            ob.data = ob.data.copy()
        _rope_ends(ob, base, low)
        changed = True
    if ob.vertex_groups.get(ROPE_GROUP) is None:
        return changed
    from . import swing
    with swing.straight(scene), swing.set_by_app():
        inverse = joints.world_of(scene, j.frame).inverted() @ joints.world_of(scene, ob)
        m = ob.modifiers.get(ROPE_HOOK)
        if m is None or m.type != "HOOK":
            m = ob.modifiers.new(ROPE_HOOK, "HOOK")
            m.show_in_editmode = m.show_expanded = False
        if (m.object is not j.motion or m.vertex_group != ROPE_GROUP
                or max(abs(x - y) for a, b in zip(m.matrix_inverse, inverse) for x, y in zip(a, b)) > 1e-5):
            m.object, m.vertex_group, m.falloff_type, m.strength = j.motion, ROPE_GROUP, "NONE", 1.0
            m.matrix_inverse = inverse
            changed = True
        if top is not None and abs(j.swing_top - top) > 1e-6:
            j.swing_top = top
    return changed


def hang_rope(scene, root) -> bool:
    """The rope (the load chain) of the crane under ``root`` on its hoist joint, its trailing cable on the trolley's (the
    bridge's): ``crane_chain``."""
    from . import crane_chain
    have = objects(root)
    ob = have.get(ROPE)
    changed = ob is not None and _hang_rope(scene, ob, joint(scene, root, "hoist"), core.sizes(crane_of(root)).block_gap)
    for ob in have.values():
        if crane_chain.TAG in ob:
            changed = crane_chain.hang(scene, ob, lambda key: joint(scene, root, key)) or changed
    return changed


def ropes_for_build(scene) -> None:
    """Build, for a load that swings: the crane's rope hangs on the hoist joint as it is now – a crane of an older
    project gets the rope that can lean, one whose hoist joint was changed by hand is hung on it again."""
    for root in cranes(scene):
        j = joint(scene, root, "hoist")
        if j is not None and j.swing != "NONE":
            hang_rope(scene, root)


def hang_copied(scene, copies) -> None:
    """After a copy (``copy.py`` takes the app's modifiers off): a copied rope on the copied hoist joint, a trailing cable
    on the copied trolley's (the bridge's)."""
    from . import crane_chain
    copies = list(copies)
    hook = next((o for o in copies if o.get(PART) == "hook"), None)
    if hook is None:
        return
    for ob in copies:
        if ob.get(PART) == ROPE:
            _hang_rope(scene, ob, joints.joint_of_object(scene, hook))
        if crane_chain.TAG in ob:
            group = {o.get(PART): o for o in copies if o.get(PART) in ("bridge", "trolley")}
            crane_chain.hang(scene, ob, lambda key: joints.joint_of_object(scene, group[key]) if key in group else None)


def _under(ob, owner) -> None:
    """``ob`` directly under ``owner``, at its own place (every size is in the meshes)."""
    if ob.parent is not owner:
        ob.parent = owner
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)


def _sync(scene, root, c: core.Crane, was: core.Crane | None = None) -> dict:
    from . import props
    with props.held_looks():         # task 0639a: a new crane's paint groups reach the parts in one walk (beside
        return _sync_parts(scene, root, c, was)      # 11,000 parts 3.5 s → 0.8 s: every value set walked them all)


def _sync_parts(scene, root, c: core.Crane, was: core.Crane | None = None) -> dict:
    """Make the crane's objects agree with ``c``: meshes written again, pieces that came made, pieces that went
    removed. Returns ``objects(root)``."""
    from . import clash, crane_chain, logic, maker_workshop
    col = root.users_collection[0]
    uid = root[build.PROP_UID]
    have = objects(root)
    parts = core.parts(c)
    titles = core.group_names(c)
    keep = set()
    for group in core.GROUPS:                                    # the sub-assemblies, parents first – all four,
        if group not in ASSEMBLIES:                              # also "Runway" of a crane without its runway: the
            continue                                             # bridge's joint sits on it
        keep.add(group)
        owner = have.get(core.ON[group]) if core.ON[group] in ASSEMBLIES else root
        ob = have.get(group)
        if ob is None:
            ob = bpy.data.objects.new(titles[group], None)
            ob.empty_display_type = "PLAIN_AXES"
            ob.empty_display_size = 0.05
            col.objects.link(ob)
            _mark(ob, "assembly", f"{uid}/{group}", titles[group], group)
            ob[build.PROP_LOCKED] = True
            have[group] = ob
            _under(ob, owner or root)
        elif joints.joint_of_object(scene, ob) is None and ob.parent is not (owner or root):
            _under(ob, owner or root)                            # (a joint's member hangs on the joint)
        if was is not None and was.kind != c.kind and ob.get(build.PROP_NAME) == core.group_names(was)[group]:
            ob.name = ob[build.PROP_NAME] = titles[group]        # another kind of crane (a name the user gave stays)
    for group, pieces in parts.items():
        owner = have.get(group if group in ASSEMBLIES else core.ON[group]) or root
        for piece in pieces:
            key = f"{group}/{piece.name}"
            title = getattr(piece, "title", None) or piece.name  # (a load chain is the rope's part under its own name)
            keep.add(key)
            ob = have.get(key)
            if ob is None:
                me = bpy.data.meshes.new(f"FR crane {piece.name}")
                ob = bpy.data.objects.new(title, me)
                col.objects.link(ob)
                ob.parent = owner
                _mark(ob, "part", f"{uid}/{key}", title, key)
                have[key] = ob
            elif ob.parent is not owner:                         # (its sub-assembly was deleted by hand and made again)
                _under(ob, owner)
            if key == ROPE and ob.get(build.PROP_NAME) != title and ob.get(build.PROP_NAME) in ROPE_NAMES:
                ob.name = ob[build.PROP_NAME] = title            # another hoist (a name the user gave stays)
            _own_place(ob, piece)
            if ob.data.users > 1:                                # (a copy of the crane shares its meshes)
                ob.data = ob.data.copy()
            _write(ob.data, piece)
            _materials(scene, ob, piece, c, was)
            if piece.moves is not None:
                _rope_ends(ob, piece.mesh.v, np.asarray(piece.moves, dtype=bool))
                clash.leave_out(ob)
            if crane_chain.wanted(piece) or crane_chain.TAG in ob:
                crane_chain.shape(ob, piece)
                if crane_chain.TAG in ob:                        # (loops, links and the wheels in the track touch by design)
                    clash.leave_out(ob)
    for key in [k for k in have if k not in keep]:               # a piece that went (never a joint's member)
        ob = have.pop(key)
        me = ob.data
        if clash.NO_CLASH in ob:
            clash.leave_out(ob, False)
        maker_workshop.throw_away([ob] + ([me] if me is not None and me.users == 1 else []))
    logic.SORT_GEN[0] += 1                                       # the parts' groups changed: the group index is made again
    return have


def _own_place(ob, piece: core.Piece) -> None:
    """A piece with a place of its own (the radio remote): its object sits there and the user may move it. Made
    again (another span), it goes to its new place only when the user left it where it was."""
    if piece.at is None:
        return
    at = Matrix(piece.at.tolist())
    rest = build.get_mat(ob, build.PROP_REST_BASIS)
    unmoved = rest is None or all(abs(a - b) < 1e-6 for ra, rb in zip(ob.matrix_basis, rest) for a, b in zip(ra, rb))
    if rest is None or any(abs(a - b) > 1e-9 for ra, rb in zip(rest, at) for a, b in zip(ra, rb)):
        for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
            build.set_mat(ob, k, at)
    if unmoved:
        ob.matrix_basis = at
    if piece.loose:
        ob.lock_location = ob.lock_rotation = (False,) * 3


def _limits(scene, root, c: core.Crane) -> None:
    lim = core.sizes(c).limits
    for key in KEYS:
        j = joint(scene, root, key)
        if j is None or key not in lim:
            continue
        lo, hi = lim[key]
        _set_limits(j, lo, hi)
        v = joints.get_value(j)
        if not lo <= v <= hi:
            joints.set_value(scene_joint(scene, j), min(max(v, lo), hi))


def _set_limits(j, lo: float, hi: float) -> None:
    j.use_limits = True
    if j.kind == "ROTATE":
        j.rot_min, j.rot_max = lo, hi
    else:
        j.slide_min, j.slide_max = lo, hi


def scene_joint(scene, j):
    """The joint item again by its name (items go stale when the joint list changes)."""
    return joints.find(scene, j.name)


def _rig(scene, root, c: core.Crane, have: dict, names: dict | None = None) -> None:
    """The crane's joints, in the order (side,) bridge, trolley, hoist: each rides on the one before. ``names``: the
    names joints had that are made again ({"bridge": …})."""
    world = root.matrix_world.copy()
    rot = world.to_3x3()
    for spec in core.rig(c):
        ob = have.get(spec["moves"])
        if ob is None or joints.joint_of_object(scene, ob) is not None:
            continue
        j = joints.create(scene, spec["kind"], [ob], world @ Vector(spec["origin"]), rot @ Vector(spec["direction"]),
                          name=(names or {}).get(spec["key"]) or spec["name"])
        name = j.name
        _set_limits(joints.find(scene, name), *spec["limits"])


# ----------------------------------------------------------------------------------------------------------------------
# make, remake, remove
# ----------------------------------------------------------------------------------------------------------------------

def _free_name(scene, name: str) -> str:
    taken = {r.get(build.PROP_NAME) for r in cranes(scene)} | {j.name.rsplit(" ", 1)[0] for j in scene.fresing.joints}
    if name not in taken:
        return name
    n = 2
    while f"{name} {n}" in taken:
        n += 1
    return f"{name} {n}"


def _place(at) -> Matrix:
    """``at`` as the root's matrix: a point, or a 4 x 4 matrix (mathutils, NumPy, nested lists) of which the place
    and the turn are taken – never a scale: the crane's sizes are its choices."""
    a = np.asarray(at, dtype=float)
    if a.shape == (3,) and np.isfinite(a).all():
        return Matrix.Translation(Vector(a.tolist()))
    if a.shape != (4, 4) or not np.isfinite(a).all():
        raise ValueError("at: a point (x, y, z) or a 4 x 4 matrix")
    loc, rot, _scale = Matrix(a.tolist()).decompose()
    return Matrix.LocRotScale(loc, rot, None)


def make(scene, crane: core.Crane | None = None, at=None):
    """A new crane in ``scene`` from its choices; ``at``: where its origin goes (a point or a 4 x 4 matrix; an overhead
    or gantry crane's origin is the floor under the start of its track, halfway between the rails, x along the track; a
    pillar jib's its pillar's middle, a wall jib's the floor at the wall's face, x out of the wall). Returns the crane's
    root. The choices are brought inside what can be made (``core.fitted``). A scale in ``at`` is left
    out."""
    c = core.fitted(crane or core.Crane())
    c.name = _free_name(scene, c.name)
    col = bpy.data.collections.new(c.name)
    scene.collection.children.link(col)
    root = bpy.data.objects.new(c.name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.3
    col.objects.link(root)
    _mark(root, "assembly", _uid(scene), c.name, "root")
    del root[PART]
    root[build.PROP_ROOT] = True
    root[build.PROP_UID_SCOPE] = ""
    root[build.PROP_LOCKED] = True
    root[TAG] = json.dumps(c.to_data())
    if at is not None:
        root.matrix_basis = _place(at)
    have = _sync(scene, root, c)
    bpy.context.view_layer.update()                              # the new objects' places, once
    _rig(scene, root, c, have)
    hang_rope(scene, root)
    from . import swing
    with swing.set_by_app():
        joint(scene, root, "hoist").swing = NEW_SWING
    return root


def remake(scene, root, crane: core.Crane):
    """Change the crane under ``root`` to these choices, in place: the same objects with new meshes, the same joints
    with new limits (their values brought inside them). The crane keeps its name. Another kind of crane, or a wall jib
    whose axis moves, gets the axes of its joints moved (``_new_axes``): what the user hung on them stays there. The bridge's
    joint starts at 0 when it turned and now slides, or the other way round; a joint the new kind does not have goes, one it
    has and the old one had not is made (task 0831a). Returns the root."""
    c = core.fitted(crane)
    c.name = root.get(build.PROP_NAME) or c.name
    was = crane_of(root)
    new, before = ({s["key"]: s for s in core.rig(x)} for x in (c, was))
    first, old = new.get("bridge"), before.get("bridge")
    turned = first is None or old is None or first["kind"] != old["kind"]
    other = c.kind != was.kind or (not turned and first["kind"] == "ROTATE"
                                   and abs(first["origin"][0] - old["origin"][0]) > 1e-9)
    kept = _unrig(scene, root) if any(g not in objects(root) for g in ASSEMBLIES) else None
    if kept is not None and turned:                              # a slew is no travel: a joint of its own, at 0
        for k in kept[:2]:
            k.pop("bridge", None)
    root[TAG] = json.dumps(c.to_data())
    from . import crane_chain
    if kept is None:
        _joints_gone(scene, root, [k for k in before if k not in new])
    have = _sync(scene, root, c, was)
    if kept is not None:
        bpy.context.view_layer.update()                          # the objects made again: their places, once
    elif other:
        _new_axes(scene, root, c, was, have)
    _rig(scene, root, c, have, kept and kept[0])                 # (a joint the user removed comes back)
    for key, v in (kept[1] if kept else {}).items():
        j = joint(scene, root, key)
        if j is not None:
            joints.set_value(j, v, use_limits=False)
    _limits(scene, root, c)
    if kept is None and any(not ob.modifiers for k, ob in have.items() if k == ROPE or crane_chain.TAG in ob):
        bpy.context.view_layer.update()                          # a rope (a cable) made again: its place, once
    hang_rope(scene, root)                                       # (the hoist joint may be a new one)
    if kept is not None:
        j = joint(scene, root, "hoist")
        if j is not None and j.swing != kept[2]:
            from . import swing
            with swing.set_by_app():
                j.swing = kept[2]
    _tidy_plates()
    return root


def _new_axes(scene, root, c: core.Crane, was: core.Crane, have: dict) -> None:
    """The crane's joints on the axes of ``c``: each one's kind, axis and – when it still had the app's name – name. The
    joints themselves stay, so do the joints, followers, poses and steps the user made with them. A built animation is
    taken off first (as for every change to the joints)."""
    from . import animation
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    before = {s["key"]: s for s in core.rig(was)}
    for spec in core.rig(c):
        j, old = joint(scene, root, spec["key"]), before.get(spec["key"])
        if j is None or old is None or not joints.is_valid(j):
            continue
        name = j.name
        if j.kind != spec["kind"]:
            joints.set_kind(scene, j, spec["kind"])
            if name.startswith(old["name"]):                     # (also "… slew 2")
                j.name = spec["name"] + name[len(old["name"]):]
                if j.name == name:                               # (the name is taken: number it)
                    j.name = joints.unique_name(scene, spec["name"])
                name = j.name
        bpy.context.view_layer.update()
        owner = {"side": root, "bridge": have["runway"], "trolley": have["bridge"], "hoist": have["trolley"]}[spec["key"]]
        at = owner.matrix_world.copy()                           # what it sits on, where the joints below hold it now
        joints.set_axis(scene, joints.find(scene, name), at @ Vector(spec["origin"]), at.to_3x3() @ Vector(spec["direction"]))
    bpy.context.view_layer.update()


def _joints_gone(scene, root, keys) -> None:
    """The joints of a crane that its new kind does not have (a single track: no "bridge") come off. A built animation is
    taken off first (as for every change to the joints)."""
    from . import animation
    names = [j.name for j in (joint(scene, root, k) for k in keys) if j is not None]
    if not names:
        return
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    for name in names:
        joints.set_value(joints.find(scene, name), 0.0, use_limits=False)
        joints.remove(scene, joints.find(scene, name))
    bpy.context.view_layer.update()


def _own_joints(scene, root) -> list:
    """The names of the crane's joints, also broken ones (their arrows are in the crane's own collection), in the
    order they were made. A joint the user hung on the crane has its arrow there too: it moves something else."""
    mine = {ob for col in root.users_collection for ob in col.objects}
    have = objects(root)
    own = {have.get(k) for k in ASSEMBLIES} - {None}
    return [j.name for j in scene.fresing.joints if (j.motion in mine or j.frame in mine) and
            (not joints.members(j) or own.intersection(joints.members(j)))]


def _unrig(scene, root):
    """Before a crane whose sub-assembly was deleted by hand is made again: its joints come off (the top of the
    stack first) and every object goes back under its owner. Returns ({key: the joint's name}, {key: its value}, how the
    load swings) so the joints made again keep them."""
    have = objects(root)
    keys = {"runway": "side", "bridge": "bridge", "trolley": "trolley", "hook": "hoist"}
    swings = next((j.swing for j in (joints.find(scene, n) for n in _own_joints(scene, root)) if j.swing != "NONE"), "NONE")
    names, values, unknown = {}, {}, []
    for name in _own_joints(scene, root):
        j = joints.find(scene, name)
        key = next((keys[k] for k in keys if have.get(k) is not None and have[k] in joints.members(j)), None)
        if key is None:
            unknown.append(name)
        else:
            names[key] = name
            values[key] = joints.get_value(j)
    for key, name in zip([s["key"] for s in core.rig(crane_of(root)) if s["key"] not in names], unknown):
        names[key] = name                                        # (made in this order: the gaps are theirs)
        j = joints.find(scene, name)
        if j.motion is not None:
            values[key] = joints.get_value(j)
    for name in reversed(_own_joints(scene, root)):
        j = joints.find(scene, name)
        try:
            joints.remove(scene, j)
        except Exception:                                        # a joint too broken to take out the usual way
            j = joints.find(scene, name)                         # (again: the try may have changed the list)
            if j is None:
                continue
            for ob in (j.motion, j.frame):
                if ob is not None:
                    bpy.data.objects.remove(ob, do_unlink=True)
            idx = next(i for i, x in enumerate(scene.fresing.joints) if x.name == name)
            scene.fresing.joints.remove(idx)
    have = objects(root)
    for key, ob in have.items():
        if build.PROP_CAD_PARENT in ob:
            del ob[build.PROP_CAD_PARENT]
        group = key.split("/")[0]
        if "/" in key:
            owner = have.get(group if group in ASSEMBLIES else core.ON[group])
        else:
            owner = have.get(core.ON[group]) if core.ON[group] in ASSEMBLIES else root
        _under(ob, owner or root)
        for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
            build.set_mat(ob, k, Matrix.Identity(4))
    return names, values, swings


def _let_go(scene, root) -> None:
    """The joints the user made on the crane come off (the last made first); what they moved stays where it is."""
    gone = {ob for col in root.users_collection for ob in col.objects}
    own = set(_own_joints(scene, root))
    theirs = [j.name for j in scene.fresing.joints if j.name not in own and (j.frame in gone or j.motion in gone)]
    if not theirs:
        return
    bpy.context.view_layer.update()
    kept = [(ob, ob.matrix_world.copy()) for n in theirs for ob in joints.members(joints.find(scene, n)) if ob not in gone]
    joints.remove_many(scene, theirs[::-1])
    bpy.context.view_layer.update()
    for ob, world in kept:
        if ob.parent in gone:
            ob.parent = None
        ob.matrix_world = world


def remove(scene, root) -> None:
    """Take a crane out of the project: its joints, its objects and its collection. What the user hung on it by a joint
    of their own loses that joint and stays where it is. Task 0639a: together – a joint and an object at a time took 10 s
    beside 11,000 parts (each updated the whole project)."""
    _let_go(scene, root)
    from . import clash
    have = objects(root)
    cols = list(root.users_collection)
    obs = [ob for col in cols for ob in col.objects]
    own = [joints.joint_of_object(scene, have[k]) for k in list(ASSEMBLIES)[::-1] if have.get(k) is not None]
    joints.remove_many(scene, [j.name for j in own if j is not None], gone=obs)
    obs = [ob for col in cols for ob in col.objects]             # (the joints' own empties are gone)
    for ob in obs:
        if clash.NO_CLASH in ob:
            clash.leave_out(ob, False)
    meshes = {ob.data for ob in obs if ob.type == "MESH" and ob.data is not None}
    from . import maker_workshop
    held, mine = collections.Counter(ob.data for ob in obs if ob.data is not None), set(obs)
    maker_workshop.throw_away(obs + [me for me in meshes if me.users <= held[me]]
                              + [col for col in cols if not col.children and all(ob in mine for ob in col.objects)])
    _tidy_plates()


# ----------------------------------------------------------------------------------------------------------------------
# a lead motion
# ----------------------------------------------------------------------------------------------------------------------

def lift_and_move(scene, root, pick, place, clear: float = 0.5, name: str = LIFT_AND_MOVE, seconds: float = 12.0):
    """A lead motion that brings the hook from over ``pick`` to over ``place`` (world points where the hook's seat
    should be): the hook goes up from ``pick`` to its travel height, the bridge and the trolley take it across, it comes
    down to ``place``. ``clear``: how far below its highest point the hook travels. Returns the lead motion."""
    from . import lead_motions
    rows = lift_rows(scene, root, pick, place, clear)
    return lead_motions.add(scene, name, rows, seconds=seconds, description=LIFT_WORDS)


LIFT_WORDS = "The crane lifts its hook, takes it across the hall and lowers it."


def lift_rows(scene, root, pick, place, clear: float = 0.5) -> list:
    """The rows of ``lift_and_move`` without making a lead motion (task 0748: to compare with one that stands)."""
    from ..core import lead_motions as lm_core
    from ..core.crane_lift import WINDOWS as win
    c = crane_of(root)
    if not (np.isfinite(np.asarray(pick, dtype=float)).all() and np.isfinite(np.asarray(place, dtype=float)).all()
            and np.isfinite(float(clear))):
        raise ValueError("Lift and move needs two points and a height that are numbers")
    inv = root.matrix_world.inverted()
    a, b = inv @ Vector(pick), inv @ Vector(place)
    side = joint(scene, root, "side")                            # (a gantry on castors: where it was rolled to across)
    side = joints.get_value(side) if side is not None else 0.0
    (b0, t0, h0), (b1, t1, h1) = core.joint_values(c, a, side), core.joint_values(c, b, side)
    up = min(clear, h0, h1)
    s = core.sizes(c)
    if c.kind in core_kinds.JIBS:                                # the arm goes the short way round when it may
        lo, hi = s.limits["bridge"]
        turns = [v for v in (b1, b1 - 2.0 * np.pi, b1 + 2.0 * np.pi) if lo - 1e-9 <= v <= hi + 1e-9]
        b1 = float(min(turns or [b1], key=lambda v: abs(v - b0)))
    elif abs(t0) < c.span / 2.0 < abs(t1) or abs(t1) < c.span / 2.0 < abs(t0) or t0 * t1 < -(c.span / 2.0) ** 2:
        up = max(0.0, min(up, s.hook_high - core.hook_clear(c)))  # between a gantry's legs: over the sill
    names = {k: joint(scene, root, k).name for k in (spec["key"] for spec in core.rig(c)) if k != "side"}
    return [lm_core.Row(names[key], v0, v1, *win[when], "SMOOTH", n) for key, v0, v1, when, n in
            (("hoist", h0, up, "up", 1), ("bridge", b0, b1, "bridge", 2), ("trolley", t0, t1, "trolley", 2),
             ("hoist", up, h1, "down", 3)) if key in names]      # (a single track has no bridge that travels)


# ----------------------------------------------------------------------------------------------------------------------
# the example of the test tour and the PC check
# ----------------------------------------------------------------------------------------------------------------------

EXAMPLE = {"span": 8.0, "length": 10.0, "rail_z": 5.0, "capacity_t": 10.0, "girders": 2, "supports": "COLUMNS",
           "bay": 5.0}


def _others_box(scene):
    """(low corner, high corner) of the parts of the project's other models, in the world; a 2 m box on the floor
    when there are none."""
    lo, hi = None, None
    for ob in build.iter_parts(scene):
        if PART in ob or ob.type != "MESH":
            continue
        m = np.array(ob.matrix_world)
        v = np.array(ob.bound_box) @ m[:3, :3].T + m[:3, 3]
        lo = v.min(axis=0) if lo is None else np.minimum(lo, v.min(axis=0))
        hi = v.max(axis=0) if hi is None else np.maximum(hi, v.max(axis=0))
    if lo is None:
        return Vector((-1.0, -1.0, 0.0)), Vector((1.0, 1.0, 2.0))
    return Vector(lo.tolist()), Vector(hi.tolist())


def set_up_example(scene, **choices):
    """The test tour's and the PC check's crane: a 10 t double-girder crane on its own columns over the machine that
    is in the project (the test mill), and the lead motion "Lift and move" – the hook goes up beside the machine,
    over it and down on its other side. The slider is left at 0 %. Returns (root, lead motion, pick, place)."""
    lo, hi = _others_box(scene)
    c = core.Crane(**{**EXAMPLE, **choices})
    mid = (lo + hi) / 2.0
    root = make(scene, c, at=(mid.x - c.length / 2.0, mid.y, lo.z))
    bpy.context.view_layer.update()
    pick = Vector((lo.x - 1.6, mid.y - 2.0, lo.z + 1.0))
    place = Vector((hi.x + 1.6, mid.y + 1.5, lo.z + 1.0))
    lm = lift_and_move(scene, root, pick, place)
    lm.position = 0.0
    bpy.context.view_layer.update()
    return root, lm, pick, place


def rope_reach(root) -> tuple[float, float]:
    """(the lowest point of the rope as drawn, the height of the hook block's sheave axis) in the world: the two are
    the same when the rope follows the hook – measured square to the block, so also while it swings. For checks."""
    have = objects(root)
    rope = have.get("rope/Hoist rope")
    c = crane_of(root)
    s = core.sizes(c)
    from . import crane_chain
    with crane_chain.plain([rope]):                              # (a chain: as its tubes, whether links are drawn or not)
        ev = rope.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        ev.to_mesh_clear()
    hook = have["hook"].matrix_world
    m = np.array(hook.inverted() @ rope.matrix_world)
    z = (v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])[:, 2].min()
    axis = s.z_rope - s.block_gap
    at = (hook @ Vector((s.park, 0.0, axis))).z
    return float(at + z - axis), float(at)
