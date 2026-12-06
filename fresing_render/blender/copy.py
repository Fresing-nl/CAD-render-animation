"""Copy and paste a model, a subassembly or parts with its joints and mechanisms (task 0293; the Place lane).

**Copy** (right-click > Copy, 2 Structure > Place > Copy, Ctrl+C outside Full access) remembers what is selected;
**Paste** (right-click > Paste here, Place > Paste, Ctrl+V) makes the copy – one undo step – puts it beside the
original (or, with Paste here, where the mouse was) and opens Place (0292) for it, with a line of what came along and
what was left out.

**What comes along** (all built again on the copy by the same code a model update uses):

* the parts – their meshes are *shared* with the original (linked data: the project hardly grows), their looks,
  groups, hidden / cleaned-up state and locks;
* joints whose moving parts are all in the copy, with their limits, values and couplings to joints that are also in
  the copy (``joints.to_specs`` -> ``joints.rebuild_from_specs`` with every part ID mapped to its copy's);
* cylinders whose barrel, rod and both pins' parts are in the copy; mechanisms whose links and base are in it;
* way covers whose axis and section joints came along; hoses and drag chains whose part and both ends are in the copy
  (read again from the copied part, as a model update does); labels on its parts; logos and stickers; welds whose
  two parts are both in the copy (task 0320; a weld with one part outside is left out and said).

**The rule for what reaches outside the copy** (said in the Place window after a paste): it is *left out* – the copy
moves by itself. A joint that also moves parts outside the copy, a cylinder or hose with a pin or end outside, and a
coupling to a joint outside the copy are not copied (the copied joint then moves by itself). A joint that sat on a
part or joint outside the copy sits on the copy itself. A cable read from CAD whose parts, wheels and ends are all in
the copy comes along with its drum (task 0374: read again on the copied parts); drawn cables, cables into the sea,
tracks, trail lines, animation steps and cameras stay with the original (add them again on the copy).

**Names**: the copy of a model, subassembly or parts is "<name> (2)", "(3)" …; so are its joints, cylinders,
mechanisms, way covers and hoses. Its part IDs get a scope of their own (``~N/…``, as a second import of the same STEP,
task 0056), so material rules and part-name rules treat it as the original.

**A model update** (the rule of the brief, point 3): a copy of a **whole model** is a second instance of the same
model: it keeps the original's STEP file and import (``fr_source``, ``fr_cache``), and when either of them is updated
to a new revision the others of its copy group (``GROUP``) are updated too, each keeping its own work and place. A
copy of a **subassembly or parts** becomes a model of its own (a new top row in 2 Structure) with its own parts: it is
*frozen* (``FROZEN``) – a model update of the original leaves it as it is, and it cannot be updated itself.
"""

from __future__ import annotations

import json
import re
import uuid

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core.words import plural
from . import build, joints, logic, own_chain

CLIP = {"names": [], "uids": [], "scene": ""}   # what Copy remembered (object names, their part IDs)
LAST: dict = {}                        # the last paste's result (tests, the PC check, the Place window's note)
NOTE = [""]                            # the last Copy / Paste message
GROUP = "fr_copy_group"                # on model roots: a whole model and its copies (a model update updates them all)
FROZEN = "fr_copy_frozen"              # on the root of a copied subassembly / parts: frozen, no model update
COPY_OF = "fr_copy_of"                 # on a copy's root: the name of what it was copied from
UNSAVED = "an unsaved project"         # task 0524: where a Copy came from when its project was never saved
_NUM = re.compile(r"^(.*?) \((\d+)\)$")

# object properties that tie an object to the original's set-up: never on a copy (made again where it comes along)
_STRIP = (build.PROP_CAD_PARENT, "fr_cable", "fr_track", "fr_spool", "fr_mill_hid", "fr_cnc_carry", "fr_cv_hide",
          "fr_place_frame")
_FLEX_TAGS = ("fr_flex", "fr_flex_local", "fr_flex_guide_a", "fr_flex_guide_b")   # kept where the hose comes along
_ROOT_STRIP = ("fr_lift_groups", "fr_lifting")


def remember(scene, objs) -> None:
    """Copy: remember these objects (by name) for Paste. Opening a project or a new one forgets them (``_on_load``),
    so a Paste never takes objects of the same name in another project; Ctrl+Z keeps them."""
    CLIP["names"] = [o.name for o in objs]
    CLIP["uids"] = [_uid(o) for o in objs]      # a model update makes new objects: found again by their part IDs
    CLIP["scene"] = scene.name


@persistent
def _on_load(_dummy=None):
    CLIP["names"], CLIP["uids"], CLIP["scene"] = [], [], ""
    LAST.clear()


def register():
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister():
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def _uid(ob) -> str:
    return str(ob.get(build.PROP_UID, "") or "")


def next_name(base: str, taken) -> str:
    """``base`` numbered: "Boom" -> "Boom (2)"; "Boom (2)" -> "Boom (3)" – the lowest number not in ``taken``."""
    m = _NUM.match(base or "")
    stem = m.group(1) if m else (base or "Copy")
    taken = set(taken)
    n = 2
    while f"{stem} ({n})" in taken:
        n += 1
    return f"{stem} ({n})"


# ---------------------------------------------------------------------------
# what is copied
# ---------------------------------------------------------------------------

def groups(scene, objs) -> list:
    """The chosen things per model: [{"root": the original's model root, "whole": a whole model, "top": the chosen
    objects}]. A whole model and parts of another model give two copies."""
    from . import remove
    top = remove.chosen(scene, [o for o in objs if o is not None])
    out: list = []
    for ob in top:
        root = build.model_root_of(ob)
        if root is None:
            continue
        if ob is root:
            out.append({"root": root, "whole": True, "top": [ob]})
            continue
        g = next((x for x in out if x["root"] is root and not x["whole"]), None)
        if g is None:
            g = {"root": root, "whole": False, "top": []}
            out.append(g)
        g["top"].append(ob)
    return out


def _objects(scene, g, tree) -> list:
    """Every model object of a group, parents before children."""
    out, seen = [], set()
    for t in g["top"]:
        for o in [t] + tree.descendants(t):
            if o.name not in seen and o.get(build.PROP_KIND) in build.MODEL_KINDS:
                seen.add(o.name)
                out.append(o)

    def depth(o):
        d, p = 0, build.logical_parent(o)
        while p is not None:
            d, p = d + 1, build.logical_parent(p)
        return d
    return sorted(out, key=depth)


def _refs(coll) -> list:
    return [r.obj for r in coll if getattr(r, "obj", None) is not None]


def _inside(ob, names) -> bool:
    """``ob`` is one of the copied objects (or a joint empty of a joint that comes along: never – those are made)."""
    return ob is not None and ob.name in names


def _select(scene, objs_in, names, out: dict) -> None:
    """Which items of the set-up come along (their names / indices in ``out``) and the lines of what is left out."""
    from . import cylinders, linkages
    s = scene.fresing
    left = out["left"]
    uids_in = {_uid(o) for o in objs_in if _uid(o)}
    remade = {it.name for it in s.cables if _cable_stays(it, uids_in) is None}       # (task 0374: read again)
    remade_j = {it.joint for it in s.cables if it.name in remade and it.joint}
    # joints: every moving part in the copy; a joint made by a cable or track belongs to it (not copied with it)
    j_in = []
    for j in s.joints:
        if not joints.is_valid(j):
            continue
        mem = joints.members(j)
        if not mem:
            continue
        inside = [m for m in mem if m.name in names]
        if len(inside) == len(mem):
            if j.motion is not None and (j.motion.get("fr_cable") or j.motion.get("fr_track")):
                if j.motion.get("fr_cable") not in remade:          # (a cable read again makes its own)
                    left.append(f"Joint '{j.name}' belongs to a cable or track, which is not copied")
                continue
            j_in.append(j.name)
        elif inside:
            left.append(f"Joint '{j.name}' also moves parts outside the copy: not copied (the copied "
                        f"{'part stands' if len(inside) == 1 else 'parts stand'} still)")
    changed = True                          # a joint that moves nothing itself but carries joints of the copy
    while changed:
        changed = False
        for j in s.joints:
            if j.name in j_in or joints.members(j) or not joints.is_valid(j):
                continue
            riders = joints.all_riders(scene, j)
            if riders and all(r.name in j_in for r in riders):
                j_in.append(j.name)
                changed = True
    out["_joints"] = [j.name for j in s.joints if j.name in j_in]          # in the list's order
    for name in out["_joints"]:
        j = joints.find(scene, name)
        if j.follows and j.follows not in j_in and j.follows not in remade_j:   # (a cable read again couples it)
            left.append(f"Joint '{name}' follows '{j.follows}', which is not in the copy: its copy moves by itself")
    # cylinders: barrel, rod, stages and both pins' parts in the copy
    cyl = []
    for c in s.cylinders:
        if not cylinders.is_valid(c):
            continue
        parts = cylinders.barrel_objs(c) + cylinders.rod_objs(c) + cylinders.stage_objs(c)
        carriers = [c.frame.parent, c.pin.parent]
        if parts and all(o.name in names for o in parts) and all(_inside(o, names) for o in carriers):
            cyl.append(c.name)
        elif any(o.name in names for o in parts) or any(_inside(o, names) for o in carriers):
            left.append(f"Cylinder '{c.name}' has a part or pin outside the copy: not copied")
    out["_cylinders"] = cyl
    mech = []
    for m in s.mechanisms:
        if not linkages.is_valid(m):
            continue
        objs = linkages.all_link_objs(m) + ([m.base] if m.base is not None else [])
        if objs and all(o.name in names for o in objs):
            mech.append(m.name)
        elif any(o.name in names for o in objs):
            left.append(f"Mechanism '{m.name}' has links outside the copy: not copied")
    out["_mechanisms"] = mech
    covers = []
    for i, w in enumerate(getattr(s, "waycovers", ())):
        secs = [sec.joint for sec in w.sections if sec.joint]
        carriage = [o for sec in w.sections if sec.carriage for o in _refs(sec.parts)]
        if w.axis and w.axis in j_in and secs and all(n in j_in for n in secs) and all(o.name in names
                                                                                       for o in carriage):
            covers.append(i)
        elif any(n in j_in for n in secs):
            left.append(f"Way cover '{w.name}': its axis or some sections are outside the copy: not copied")
    out["_covers"] = covers
    flex = []
    for i, it in enumerate(s.flex):
        parts = [it.part] if (it.kind == "HOSE" or it.made_links) else _refs(it.links)
        ends = [it.a_part, it.b_part]
        touch = [o for o in parts + ends if o is not None and o.name in names]
        if not touch:
            continue
        if not it.drawn and parts and all(_inside(o, names) for o in parts + ends):
            flex.append(i)
        else:
            left.append(f"{'Drag chain' if it.kind == 'CHAIN' else 'Hose'} '{it.name}': "
                        + ("drawn in the app – not copied" if it.drawn else "an end is outside the copy – not copied"))
    out["_flex"] = flex
    out["_labels"] = [i for i, c in enumerate(s.callouts) if c.part is not None and c.part.name in names]
    from . import welds                     # task 0320: welds whose two parts are both in the copy
    out["_welds"], weld_left = welds.for_copy(scene, names)
    left += weld_left
    uids = {_uid(o) for o in objs_in if _uid(o)}
    out["_cables"], out["_spools"] = [], []
    copied = set()
    for i, it in enumerate(s.cables):           # task 0374: a cable read from CAD comes along when all of it does
        why = _cable_stays(it, uids)
        if why is None:
            out["_cables"].append(i)
            copied.add(it.name)
        elif why:
            left.append(f"Cable '{it.name}' is not copied ({why}): add it again on the copy")
    for i, it in enumerate(s.spools):
        used = {it.part_uid, it.coil_uid} - {""}
        if not used & uids:
            continue
        if it.cable in copied and used <= uids:
            out["_spools"].append(i)
        else:
            left.append(f"Drum '{it.name}' is not copied ({'its cable stays' if it.cable not in copied else 'a part of it is outside the copy'}): add it again on the copy")
    for it in s.tracks:
        used = {getattr(it, "part_uid", ""), getattr(it, "chain_uid", "")}
        used |= {getattr(w, "part_uid", "") for w in getattr(it, "wheels", ())}
        if used & uids:
            left.append(f"Track '{it.name}' is not copied: add it again on the copy")


def _cable_stays(it, uids: set):
    """Why the cable ``it`` is not copied with parts ``uids`` (a few words), '' when it has nothing in the copy, None
    when it comes along: read from CAD, its part, every part it runs over and both ends' parts in the copy, not into
    the sea (task 0374)."""
    used = {it.part_uid} | {c.part_uid for c in it.contacts} | {it.a_uid, it.b_uid}
    used -= {""}
    if not used & uids:
        return ""
    if it.drawn:
        return "drawn in the app"
    if it.b_kind == "SEA":
        return "it hangs into the sea"
    if not it.part_uid or not used <= uids:
        return "a part it runs over or ends on is outside the copy"
    return None


def plan(scene, objs) -> dict:
    """What a paste of ``objs`` makes: per copy its name, parts and set-up, and the lines of what is left out."""
    tree = logic.cached_tree(scene)                # task 0488a: the kept part tree (no walk of the whole scene)
    out = {"copies": [], "left": [], "parts": 0, "joints": 0, "cylinders": 0, "mechanisms": 0, "way_covers": 0,
           "hoses": 0, "labels": 0, "welds": 0, "cables": 0, "drums": 0}
    for g in groups(scene, objs):
        objs_in = _objects(scene, g, tree)
        names = {o.name for o in objs_in}
        one = {"left": [], "root": g["root"].name, "whole": g["whole"],
               "top": [o.name for o in g["top"]], "objects": [o.name for o in objs_in],
               "parts": sum(1 for o in objs_in if o.get(build.PROP_KIND) == "part" and o.type == "MESH")}
        if g["root"].get("fr_lifting"):
            out["left"].append(f"'{_name(g['root'])}' is a crane of the lifting plan: add another in 8 Lifting plan")
            continue
        _select(scene, objs_in, names, one)
        out["copies"].append(one)
        out["left"] += one["left"]
        out["parts"] += one["parts"]
        for k, key in (("joints", "_joints"), ("cylinders", "_cylinders"), ("mechanisms", "_mechanisms"),
                       ("way_covers", "_covers"), ("hoses", "_flex"), ("labels", "_labels"), ("welds", "_welds"),
                       ("cables", "_cables"), ("drums", "_spools")):
            out[k] += len(one[key])
    return out


def summary(p: dict) -> list:
    """The lines a paste says: what came along, what was left out (the rule) and that it moves by itself."""
    bits = [plural(p.get("parts", 0), "part")]
    for key, word in (("joints", "joint"), ("cylinders", "cylinder"), ("mechanisms", "mechanism"),
                      ("way_covers", "way cover"), ("hoses", "hose"), ("labels", "label"), ("welds", "weld"),
                      ("cables", "cable"), ("drums", "drum")):
        n = int(p.get(key, 0) or 0)
        if n:
            bits.append(plural(n, word))
    names = p.get("names") or [c.get("name", "") for c in p.get("copies", ())]
    shown = f"{', '.join(repr(n) for n in names[:2])}{' …' if len(names) > 2 else ''}"
    if p.get("from"):                       # task 0523: brought from another project
        if p.get("pasted"):                 # task 0524: Paste of a Copy made in another project
            where = p["from"] if p["from"] == UNSAVED else f"project {p['from']}"
            lines = [(f"Pasted {shown} from {where}: " if names else f"Pasted from {where}: ") + ", ".join(bits)]
        else:
            lines = [(f"Brought {shown} from {p['from']}: " if names else f"From {p['from']}: ") + ", ".join(bits)]
        left = list(dict.fromkeys(p.get("left", ())))
        if left:
            lines.append("Left out (things that reach outside what was brought – it moves by itself): "
                         + "; ".join(left))
        if p.get("looks"):
            lines.append("; ".join(p["looks"]))
        lines.append(f"It is a copy: a later change in {p['from']} does not reach it"
                     + ("; Update to new revision… follows its own STEP file" if any(c.get("whole") for c in
                                                                                     p.get("copies", ())) else ""))
        if any(not c.get("whole") for c in p.get("copies", ())):
            lines.append("A subassembly or parts brought alone is a model of its own: a model update leaves it as it is")
        if p.get("built"):
            lines.append("The built animation was taken off: Build again")
        return lines
    head = f"Copied {shown}: " if names else "Copy: "
    lines = [head + ", ".join(bits)]
    left = list(dict.fromkeys(p.get("left", ())))
    if left:
        lines.append("Left out (things that reach outside the copy – the copy moves by itself): " + "; ".join(left))
    if any(c.get("whole") for c in p.get("copies", ())):
        lines.append("A copy of a whole model follows a model update of the original (and the other way round)")
    if any(not c.get("whole") for c in p.get("copies", ())):
        lines.append("A copy of a subassembly or parts is a model of its own: a model update leaves it as it is")
    if p.get("built"):
        lines.append("The built animation was taken off: Build again")
    return lines


# ---------------------------------------------------------------------------
# making the copy
# ---------------------------------------------------------------------------

def _clean(c) -> None:
    """A copied object: nothing of the original's set-up on it (keys, constraints, the app's modifiers, tags)."""
    c.animation_data_clear()
    for con in list(c.constraints):
        c.constraints.remove(con)
    for mod in list(getattr(c, "modifiers", ())):
        if mod.name.startswith("FR "):
            c.modifiers.remove(mod)
    for k in _STRIP:
        if k in c:
            del c[k]


def _taken_names(scene) -> set:
    return {o.get(build.PROP_NAME, "") for o in scene.objects if o.get(build.PROP_ROOT)} | set(bpy.data.objects.keys())


def _make_objects(scene, g, objs_in, worlds: dict, scope: str, name: str) -> tuple:
    """The copied objects in the CAD pose. Returns (copy root, {original name: copy}, {original uid: copy uid})."""
    root = g["root"]
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    copies: dict = {}
    uids: dict = {}

    def new_uid(u: str) -> str:
        return build.scoped(build.unscoped(u), scope)

    if g["whole"]:
        new_root = None
    else:                                   # a model of its own round the copied subassemblies / parts
        new_root = bpy.data.objects.new(name, None)
        new_root.empty_display_type = "PLAIN_AXES"
        new_root.empty_display_size = 0.05
        col.objects.link(new_root)
        new_root[build.PROP_KIND] = "assembly"
        new_root[build.PROP_UID] = new_uid(_uid(root))
        new_root[build.PROP_NAME] = name
        new_root[build.PROP_INSTANCE] = ""
        new_root[build.PROP_COLOR] = ""
        new_root[build.PROP_CAD_MATERIAL] = ""
        new_root[build.PROP_ROOT] = True
        new_root[build.PROP_UID_SCOPE] = scope
        new_root[build.PROP_LOCKED] = True
        new_root[FROZEN] = True
        new_root[COPY_OF] = _name(root)
        if g.get("fresh"):                  # task 0523: the stored note says where it came from
            new_root[COPY_OF] = f"{_name(root)} ({g['fresh']})"
        for key in ("fr_up_axis",):
            if key in root:
                new_root[key] = root[key]
        for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
            build.set_mat(new_root, k, Matrix.Identity(4))
        new_root.lock_location = new_root.lock_rotation = new_root.lock_scale = (True,) * 3
        uids[_uid(root)] = new_root[build.PROP_UID]
    for o in objs_in:
        c = o.copy()                        # shares the mesh: the project hardly grows
        _clean(c)
        c.parent = None
        col.objects.link(c)
        if o.hide_get():
            c.hide_set(True)
        copies[o.name] = c
        if _uid(o):
            c[build.PROP_UID] = new_uid(_uid(o))
            uids[_uid(o)] = c[build.PROP_UID]
    for o in objs_in:
        c = copies[o.name]
        p = build.logical_parent(o)
        if o is root:                       # a whole model: the root where the original stands
            basis = o.matrix_basis.copy()
            c.parent = None
        elif p is not None and p.name in copies:
            basis = build.cad_basis(o)
            c.parent = copies[p.name]
        else:                               # the top of a copied subassembly / part: its CAD place in the world
            basis = worlds[o.name]
            c.parent = new_root
            if place_file() in c:
                del c[place_file()]
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = basis
        if o is not root:
            build.set_mat(c, build.PROP_CAD_BASIS, basis)
            build.set_mat(c, build.PROP_REST_BASIS, basis)
        for d in getattr(c, "fresing_decals", ()):        # a decal on this copy only: its own key
            d.key = "d-" + uuid.uuid4().hex[:10]
    top = new_root if new_root is not None else copies[root.name]
    if g["whole"]:
        for k in _ROOT_STRIP:
            if k in top:
                del top[k]
        top[build.PROP_UID_SCOPE] = scope
        top[build.PROP_NAME] = name
        if g.get("fresh"):                  # task 0523: brought from another project – a model of its own here
            for k in (GROUP, COPY_OF):
                if k in top:
                    del top[k]
        else:
            top[COPY_OF] = _name(root)
            group = root.get(GROUP) or uuid.uuid4().hex[:12]
            root[GROUP] = group
            top[GROUP] = group
        removed = root.get("fr_removed")
        if removed:
            try:
                top["fr_removed"] = json.dumps(sorted(new_uid(u) for u in json.loads(removed)))
            except ValueError:
                del top["fr_removed"]
    top.name = name
    return top, copies, uids


def place_file() -> str:
    from . import place
    return place.FILE


def _free_name(one, base: str, taken) -> str:
    """A copy's name: "<base> (2)" … – or, brought from another project (task 0523), ``base`` itself when it is free."""
    return base if one.get("_fresh") and base and base not in taken else next_name(base, taken)


def _joint_specs(scene, one, uids) -> tuple:
    """The joints that come along as specs on the copy (read in the CAD pose): parts, names, what they sit on and
    follow mapped."""
    s = scene.fresing
    taken = {j.name for j in s.joints}
    names_j = {}
    for n in one["_joints"]:
        names_j[n] = _free_name(one, n, taken)
        taken.add(names_j[n])
    out = []
    for sp in one["_jspecs"]:
        sp = dict(sp)
        sp["name"] = names_j[sp["name"]]
        sp["members"] = [uids.get(u, "@-") for u in sp["members"]]
        sp["base"] = uids.get(sp["base"]) if sp.get("base") else None
        if sp.get("base_joint"):
            sp["base_joint"] = names_j.get(sp["base_joint"])
        if sp.get("follows"):
            if sp["follows"] in names_j:
                sp["follows"] = names_j[sp["follows"]]
            else:
                sp["follows"] = ""
                sp["table_owner"], sp["table"] = "", None
        if sp.get("follows") and sp.get("table_owner") and sp.get("table"):
            sp["table_owner"] = next_name(sp["table_owner"], ())     # its own owner: the original's never rewrites it
        tags = dict(sp.get("tags") or {})
        tags.pop("fr_cable", None)
        tags.pop("fr_track", None)
        sp["tags"] = tags
        out.append(sp)
    return out, names_j


def paste(scene, objs, at=None) -> dict:
    """Copy ``objs`` (models, subassemblies, parts) with what comes along; each copy beside its original, or with its
    box's middle over the world point ``at`` (standing on it). Returns the plan with ``"roots"`` (the copies' root
    names), ``"names"`` and ``"notes"``. One undo step is the operator's. A paste that fails half-way takes back what it
    made and raises RuntimeError."""
    p = plan(scene, objs)
    p["roots"], p["names"], p["notes"] = [], [], []
    if not p["copies"]:
        return p
    before = _snapshot(scene, p)
    try:
        return _paste(scene, p, at)
    except Exception as exc:
        try:
            _roll_back(scene, before)
        except Exception as exc2:  # noqa: BLE001
            raise RuntimeError(f"the paste failed ({exc or type(exc).__name__}) and could not be undone "
                               f"({exc2 or type(exc2).__name__}): reopen the project without saving") from exc
        raise RuntimeError(f"the paste failed ({exc or type(exc).__name__}); nothing was added") from exc


def _reading(scene, src):
    """Where step 1 of a paste reads: nothing to change for a paste; for a bring (task 0523) the appended scene of the
    other project in its own context (its view layer is the one Blender updates) and its vessel motion at rest."""
    import contextlib
    if src is scene:
        return contextlib.nullcontext()
    from . import vessel_motion
    stack = contextlib.ExitStack()
    stack.enter_context(bpy.context.temp_override(scene=src, view_layer=src.view_layers[0]))
    stack.enter_context(vessel_motion.at_rest(src))
    return stack


def _own_objects() -> list:
    """This project's objects while a bring has another project's scene appended (its objects carry ``TMP``)."""
    return [o for o in bpy.data.objects if not o.name.startswith(TMP)]


def _snapshot(scene, p) -> dict:
    s = scene.fresing
    return {"objects": set(bpy.data.objects.keys()), "collections": set(bpy.data.collections.keys()),
            "joints": [j.name for j in s.joints], "cylinders": [c.name for c in s.cylinders],
            "mechanisms": [m.name for m in s.mechanisms], "flex": len(s.flex), "callouts": len(s.callouts),
            "waycovers": len(s.waycovers), "welds": [it.key for it in scene.fresing_welds.items],
            "cables": len(s.cables), "spools": len(s.spools),
            "groups": {c["root"]: bpy.data.objects[c["root"]].get(GROUP) for c in p["copies"]}}


def _roll_back(scene, before: dict) -> None:
    """A paste failed half-way: everything it made goes again (an operator that fails pushes no undo step)."""
    from . import cylinders, flex, linkages
    s = scene.fresing
    for c in [c for c in s.cylinders if c.name not in before["cylinders"]]:
        cylinders.remove(scene, cylinders.find(scene, c.name))
    for m in [m.name for m in s.mechanisms if m.name not in before["mechanisms"]]:
        linkages.remove(scene, linkages.find(scene, m))
    for name in reversed([j.name for j in s.joints if j.name not in before["joints"]]):
        j = joints.find(scene, name)
        if j is not None:
            joints.remove(scene, j)
    from . import paths, spool
    for i in reversed(range(before.get("spools", len(s.spools)), len(s.spools))):
        spool.remove(scene, i)
    for i in reversed(range(before.get("cables", len(s.cables)), len(s.cables))):
        paths.remove(scene, i)
    for i in reversed(range(before["flex"], len(s.flex))):
        flex.remove(scene, i)
    for coll, n in ((s.callouts, before["callouts"]), (s.waycovers, before["waycovers"])):
        for i in reversed(range(n, len(coll))):
            coll.remove(i)
    from . import welds
    for key in [it.key for it in welds.items(scene) if it.key not in before.get("welds", ())]:
        welds.remove(scene, welds.find_item(scene, key))
    new = [o for o in bpy.data.objects if o.name not in before["objects"]]
    if new:
        bpy.data.batch_remove(new)
    for c in [c for c in bpy.data.collections if c.name not in before["collections"]]:
        if not len(c.objects) and not len(c.children):
            bpy.data.collections.remove(c)
    for name, g in before["groups"].items():
        ob = bpy.data.objects.get(name)
        if ob is not None and not g and GROUP in ob:
            del ob[GROUP]
    _tidy(scene)


def _pose_objs(scene, p):
    """Task 0488a: what step 1 of a paste reads – every copied object and the arrows of the joints that come along –
    for ``own_chain.cad_pose``; None (the whole model) when a cylinder or a mechanism comes along (their empties carry
    the parts; their own code poses the whole model to build them again anyway)."""
    objs = []
    for one in p["copies"]:
        if one["_cylinders"] or one["_mechanisms"]:
            return None
        objs += [bpy.data.objects[n] for n in one["objects"]]
        for n in one["_joints"]:
            j = joints.find(scene, n)
            if j is not None:
                objs += [j.motion, j.frame]
    return objs


def _paste(scene, p, at, src=None, land: str = "beside", after_make=None) -> dict:
    """Make the copies of the plan ``p`` in ``scene``. ``src`` is the scene the originals are in: ``scene`` itself (a
    paste), or a scene of another project appended for the moment (task 0523, ``bring``: its set-up is read there –
    in that scene's own context – and made here). ``land``: "beside" (beside the original, or at ``at``), "own" (where
    it stands in its own project). ``after_make(p)`` runs once everything but the cables is made (a bring takes the
    appended project away there, before the cables are read on the copied parts)."""
    from . import animation, cylinders, linkages, sequence, vessel_motion
    src = scene if src is None else src
    s = scene.fresing
    sequence.end_preview(scene)
    p["built"] = animation.has_keys(scene)
    animation.clear_keys(scene)
    p["_groups_before"] = {g.name for g in s.groups}
    with vessel_motion.at_rest(scene):
        with _reading(scene, src):
            own_chain.ensure_bases(src)
            values = {j.name: joints.get_value(j) for j in src.fresing.joints}
            # 1. in the CAD pose: where the tops stand and the set-up as plain data (task 0488a: only the chains of
            # what is copied – a copy with a cylinder or a mechanism, or on a joint not at 0 …, goes the old
            # whole-model way)
            with own_chain.cad_pose(src, _pose_objs(src, p)) as chained:
                if not chained:
                    bpy.context.view_layer.update()
                for one in p["copies"]:
                    one["_worlds"] = {n: bpy.data.objects[n].matrix_world.copy() for n in one["objects"]}
                    one["_cspecs"] = [cylinders.to_spec(cylinders.find(src, n)) for n in one["_cylinders"]]
                    one["_mspecs"] = [linkages.to_spec(src, linkages.find(src, n)) for n in one["_mechanisms"]]
                    one["_jspecs"] = joints.to_specs(src, values, only=set(one["_joints"]))
        used = build.used_uids(None if src is scene else _own_objects())
        for one in p["copies"]:
            root = bpy.data.objects[one["root"]]
            objs_in = [bpy.data.objects[n] for n in one["objects"]]
            g = {"root": root, "whole": one["whole"], "top": [bpy.data.objects[n] for n in one["top"]],
                 "fresh": p.get("from", "") if src is not scene else ""}
            one["_fresh"] = src is not scene
            base = [build.unscoped(_uid(o)) for o in objs_in if _uid(o)] + [build.unscoped(_uid(root))]
            scope = build.free_scope(base, used)
            if one["whole"]:
                label = _name(root)
            elif len(g["top"]) == 1:
                label = _name(g["top"][0])
            else:
                label = f"Parts of {_name(root)}"
            name = _free_name(one, label, _taken_names(scene))
            top, copies, uids = _make_objects(scene, g, objs_in, one["_worlds"], scope, name)
            used |= set(uids.values())
            bpy.context.view_layer.update()
            by_uid = joints.PartLookup({uids[_uid(o)]: copies[o.name] for o in objs_in if _uid(o)})
            if not one["whole"]:
                by_uid[top[build.PROP_UID]] = top
            notes = p["notes"]
            # 2. joints, mechanisms, cylinders on the copy (the model update's own code)
            jspecs, names_j = _joint_specs(scene, one, uids)
            one["names_j"] = names_j
            if jspecs:                      # (its batch poses the whole model: only when there are joints to copy)
                notes += joints.rebuild_from_specs(scene, jspecs, by_uid)
            taken = {m.name for m in s.mechanisms}
            mspecs = []
            for sp in one["_mspecs"]:
                sp = dict(sp)
                sp["name"] = _free_name(one, sp["name"], taken)
                taken.add(sp["name"])
                sp["base"] = uids.get(sp["base"]) if sp.get("base") else None
                sp["links"] = [[uids.get(u, "@-") for u in ln] for ln in sp["links"]]
                sp["joint"] = names_j.get(sp.get("joint") or "", "")
                mspecs.append(sp)
            notes += linkages.rebuild_from_specs(scene, mspecs, by_uid)
            taken = {c.name for c in s.cylinders}
            cspecs = []
            for sp in one["_cspecs"]:
                sp = dict(sp)
                sp["name"] = _free_name(one, sp["name"], taken)
                taken.add(sp["name"])
                for k in ("barrel", "rod", "stages"):
                    sp[k] = [uids.get(u, "@-") for u in sp.get(k, [])]
                for k in ("barrel_carrier", "rod_carrier"):
                    sp[k] = uids.get(sp[k]) if sp.get(k) else None
                cspecs.append(sp)
            notes += cylinders.rebuild_from_specs(scene, cspecs, by_uid)
            # 3. way covers, hoses and drag chains, labels, logos
            notes += _covers(scene, one, names_j, copies, uids, src)
            notes += _flex(scene, one, copies, uids, by_uid, src)
            _labels(scene, one, copies, src)
            _decals(copies)
            from . import welds             # task 0320: the welds on the copied parts
            one["weld_keys"] = welds.copy_to(scene, one.get("_welds", []), copies, src=src)
            one["copy_root"] = top.name
            one["name"] = name
            one["_map"] = {n: c.name for n, c in copies.items()}
            one["_csrc"] = _cable_sources(src, one)          # (read now: a bring takes ``src`` away before step 5)
            p["roots"].append(top.name)
            p["names"].append(name)
        try:
            vessel_motion.sync(scene)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Paste: vessel motion not synced:", exc)
    logic.apply_rules(scene)
    if src is not scene:
        _keep_looks(scene, src, p)          # task 0523: the parts look as they did in their own project
    if after_make is not None:
        after_make(p)
    _tidy(scene)
    # 4. beside the original (or where the mouse was), or where it stands in its own project; Back to where it was
    # imported = here
    from . import place
    placed: list = []
    for one in p["copies"]:
        top = bpy.data.objects[one["copy_root"]]
        D = _landing(scene, top, at, placed) if land == "beside" else None
        if D is not None:
            place.move(scene, [top], D)
        build.set_mat(top, build.PROP_REST_BASIS, top.matrix_basis)
        placed.append(place.bounds(scene, top))
    # 5. cables and drums (task 0374): read again on the copied parts once the copy stands beside the original (the
    # reading looks for the round parts near the cable: on top of the original it would find the original's too)
    for one in p["copies"]:
        p["notes"] += _cables(scene, one, p)
    p["cables"], p["drums"] = p.get("cables_made", 0), p.get("drums_made", 0)
    _tidy(scene)
    LAST.clear()
    LAST.update(p)
    NOTE[0] = " ".join(summary(p))
    return p


def _covers(scene, one, names_j, copies, uids, from_scene=None) -> list:
    s = scene.fresing
    ss = (from_scene or scene).fresing
    taken = {w.name for w in s.waycovers}
    for i in one["_covers"]:
        dst = s.waycovers.add()                 # (an item held across add() is no longer valid: CLAUDE.md 8)
        src = ss.waycovers[i]
        _copy_raw(src, dst)
        dst["name"] = _free_name(one, src.name, taken)
        taken.add(dst.name)
        dst["axis"] = names_j.get(src.axis, src.axis)
        for sec in dst.sections:
            if sec.joint:
                sec["joint"] = names_j.get(sec.joint, sec.joint)
            for r in sec.parts:
                if r.obj is not None and r.obj.name in copies:
                    r.obj = copies[r.obj.name]
            if sec.uids:
                sec["uids"] = "\n".join(uids.get(u, u) for u in sec.uids.split("\n"))
        for r in getattr(dst, "parts", ()):
            if r.obj is not None and r.obj.name in copies:
                r.obj = copies[r.obj.name]
    return []


def _flex(scene, one, copies, uids, by_uid, from_scene=None) -> list:
    """Hoses and drag chains: a copy of the item on the copied parts. The parts' shapes and the ends' places in their
    parts are the original's (shared meshes), so what was read stays true: only the parts change; the shapes are
    worked out again. A copied part whose hose did not come along shows its CAD shape."""
    from . import flex
    s = scene.fresing
    ss = (from_scene or scene).fresing
    taken = {it.name for it in s.flex}
    keep = set()
    for i in one["_flex"]:
        dst = s.flex.add()                      # (an item held across add() is no longer valid: CLAUDE.md 8)
        src = ss.flex[i]
        _copy_raw(src, dst)
        dst["name"] = _free_name(one, src.name, taken)
        taken.add(dst["name"])
        for key in ("part", "a_part", "b_part"):
            ob = getattr(src, key)
            if ob is not None and ob.name in copies:
                dst[key] = copies[ob.name]
        for key in ("part_uid", "a_uid", "b_uid"):
            if dst.get(key):
                dst[key] = uids.get(dst[key], dst[key])
        if dst.get("link_uids"):
            dst["link_uids"] = "\n".join(uids.get(u, u) for u in dst["link_uids"].split("\n"))
        for r in dst.links:
            if r.obj is not None and r.obj.name in copies:
                r.obj = copies[r.obj.name]
        keep.update(o.name for o in flex.parts_of(scene, dst))
    for c in copies.values():
        if c.name not in keep and any(k in c for k in _FLEX_TAGS):
            flex._strip(c)
    if one["_flex"]:
        flex.forget()
        return flex._rebuild(scene) or []
    return []


def _cable_sources(src, one) -> dict:
    """What ``_cables`` makes again, read from the originals' scene ``src`` with the copies' object names."""
    if not one.get("_cables"):
        return {"cables": [], "drums": []}
    ss = src.fresing
    m = one.get("_map", {})

    def copy_of(ob):
        return m.get(ob.name, "") if ob is not None else ""

    srcs = []
    for i in one["_cables"]:
        it = ss.cables[i]
        srcs.append({"name": it.name, "part": copy_of(it.part), "look": it.look, "pitch": float(it.pitch),
                     "diameter": float(it.diameter), "cad": float(it.cad_diameter), "reverse": bool(it.reverse),
                     "enabled": bool(it.enabled)})
    drums = []
    for i in one.get("_spools", ()):
        sp = ss.spools[i]
        drums.append({"name": sp.name, "kind": sp.kind, "cable": sp.cable, "part": copy_of(sp.part),
                      "coil": copy_of(sp.coil)})
    return {"cables": srcs, "drums": drums}


def _cables(scene, one, p) -> list:
    """The cables and drums that come along (``_select``): made again on the copy with their own create functions –
    the cable read from its copied part (its own speed joint, sheaves' joints, couplings), its look, typed diameter
    and stripe pitch as the original's; a drum added on the copied barrel and coil. One that cannot be made is said."""
    got = one.get("_csrc") or {}
    if not got.get("cables"):
        return []
    from . import paths, spool
    s = scene.fresing

    def ob_of(name):
        return bpy.data.objects.get(one.get("_names", {}).get(name, name)) if name else None

    srcs = [dict(d, part=ob_of(d["part"])) for d in got["cables"]]
    drums = [dict(d, part=ob_of(d["part"]), coil=ob_of(d["coil"])) for d in got.get("drums", ())]
    notes, new_names = [], {}
    taken = {it.name for it in s.cables}
    for d in srcs:
        if d["part"] is None:
            p["left"].append(f"Cable '{d['name']}' is not copied (its part did not come along): add it again on the copy")
            continue
        name = _free_name(one, d["name"], taken)
        taken.add(name)
        try:
            item = paths.add_cable(scene, name)
            name = item.name
            with paths._quiet(item):
                item.look = d["look"]
                item.reverse = d["reverse"]
            item["look_was"] = d["look"]
            notes += paths.read_cad(scene, paths.find(scene, name), d["part"])
            item = paths.find(scene, name)
            with paths._quiet(item):
                if d["pitch"] > 0.0:
                    item.pitch = d["pitch"]
            if abs(d["diameter"] - d["cad"]) > paths.USER_CHANGE:
                item.diameter = d["diameter"]
            if not d["enabled"]:
                item.enabled = False
            new_names[d["name"]] = name
            p["cables_made"] = p.get("cables_made", 0) + 1
        except Exception as exc:  # noqa: BLE001 - a cable that cannot be read again never stops a paste
            it = paths.find(scene, name)
            if it is not None:
                paths.remove(scene, paths.index_of(scene, it))
            p["left"].append(f"Cable '{d['name']}' could not be copied ({exc}): add it again on the copy")
    taken = {sp.name for sp in s.spools}
    for d in drums:
        cable = new_names.get(d["cable"])
        if cable is None or d["part"] is None:
            p["left"].append(f"Drum '{d['name']}' is not copied (its cable did not come along): add it again on the copy")
            continue
        name = _free_name(one, d["name"], taken)
        taken.add(name)
        try:
            spool.add(scene, d["kind"], d["part"], cable, name=name, coil=d["coil"])
            p["drums_made"] = p.get("drums_made", 0) + 1
        except Exception as exc:  # noqa: BLE001
            p["left"].append(f"Drum '{d['name']}' could not be copied ({exc}): add it again on the copy")
    return notes


def _labels(scene, one, copies, from_scene=None) -> None:
    s = scene.fresing
    ss = (from_scene or scene).fresing
    for i in one["_labels"]:
        dst = s.callouts.add()                  # (an item held across add() is no longer valid: CLAUDE.md 8)
        src = ss.callouts[i]
        _copy_raw(src, dst)
        dst.part = copies[src.part.name]


def _decals(copies) -> None:
    from . import decals
    parts = [c for c in copies.values() if c.type == "MESH" and c.get(build.PROP_KIND) == "part"]
    try:
        decals.sync(parts)
    except Exception as exc:  # noqa: BLE001 - a logo that cannot be drawn never stops a paste
        print("Fresing Render: Paste: logos not drawn:", exc)


def _copy_raw(src, dst) -> None:
    """Every stored setting of a list item onto another, without update callbacks (nested lists too)."""
    for k in src.keys():
        v = src[k]
        if hasattr(v, "to_dict"):
            v = v.to_dict()
        elif hasattr(v, "to_list"):
            v = v.to_list()
        dst[k] = v


def _landing(scene, top, at, placed) -> Matrix | None:
    """The move that puts the copy beside the original (+X, past the original, the other models and earlier copies,
    a gap of a tenth of its width between – task 0523) or – ``at`` – its box's middle over that point, standing on
    it."""
    from . import place
    lo, hi = place.bounds(scene, top)
    if at is not None:
        at = Vector(at)
        mid = (lo + hi) / 2.0
        return Matrix.Translation(Vector((at.x - mid.x, at.y - mid.y, at.z - lo.z)))
    width = max(hi.x - lo.x, 0.01)
    gap = max(0.1 * width, 0.1)
    boxes = [place.bounds(scene, r) for r in build.model_roots(scene) if r is not top] + placed
    for k in range(1, 200):
        dx = k * (width + gap)
        a, b = lo + Vector((dx, 0, 0)), hi + Vector((dx, 0, 0))
        if not any(a.x < bh.x and b.x > bl.x and a.y < bh.y and b.y > bl.y and a.z < bh.z and b.z > bl.z
                   for bl, bh in boxes):
            return Matrix.Translation(Vector((dx, 0.0, 0.0)))
    return Matrix.Translation(Vector((width + gap, 0.0, 0.0)))


def _tidy(scene) -> None:
    from . import hover
    hover.clear()
    bpy.context.view_layer.update()
    logic.drop_tree_cache()
    logic.rebuild_tree(scene)
    logic.update_bounds(scene)
    scene.fresing.bounds_valid = False


# ---------------------------------------------------------------------------
# task 0523: bring a model from another project (1 Import > Add model from project…)
# ---------------------------------------------------------------------------
#
# Blender has one project open at a time. A bring appends the other project's scene into this file for a moment –
# every datablock it brings is renamed with ``TMP`` in front at once, so nothing of this project is found by name
# instead of it (and nothing of it instead of this project's) –, reads its set-up there with the paste's own code
# (``_paste(src=…)``: the specs in the CAD pose in that scene's own context), makes the copies here, and takes the
# appended scene and every appended datablock nothing uses away again. What the copies use (meshes, materials,
# pictures) stays – appended, never linked – and gets its own name back. One operator, one undo step.

TMP = "~fr0523~"                          # in front of an appended datablock's name while a bring runs
_ID_KINDS = ("objects", "meshes", "materials", "node_groups", "images", "collections", "cameras", "lights", "worlds",
             "actions", "curves", "textures", "lattices", "grease_pencils", "fonts", "particles", "armatures",
             "speakers", "sounds", "movieclips", "masks", "linestyles", "texts", "volumes", "pointclouds",
             "hair_curves", "metaballs", "lightprobes", "cache_files", "palettes", "paint_curves", "shape_keys",
             "annotations", "scenes")
_READ: dict = {}                          # path -> (mtime, size, listing): what read_project found
_ORIG: dict = {}                          # pointer -> its name in its own project, while appended
LAST_BRING: dict = {}                     # the last bring's result (tests, the PC check, the window's note)


def _kinds():
    for k in _ID_KINDS:
        coll = getattr(bpy.data, k, None)
        if coll is not None and hasattr(coll, "keys"):
            yield k, coll


def _ids_now() -> dict:
    return {k: {i.as_pointer() for i in coll} for k, coll in _kinds()}


class _Appended:
    """The scenes of another project appended for a moment (``with _Appended(path, names) as got``: ``got.scenes``).
    Leaving it takes them away with every appended datablock nothing uses; what is used gets its own name back."""

    def __init__(self, path: str, names=None):
        self.path, self.names, self.scenes, self.new = path, names, [], {}
        self.extra: list = []              # objects a bring made from appended ones that must go too

    def __enter__(self):
        before = _ids_now()
        with bpy.data.libraries.load(self.path, link=False) as (data_from, data_to):
            want = list(data_from.scenes) if self.names is None else [n for n in data_from.scenes if n in self.names]
            data_to.scenes = list(want)       # (Blender puts the IDs into the list it is given)
            obs = list(data_from.objects)   # asked by name too: the same objects, but we learn each one's own name
            data_to.objects = list(obs)     # (Blender numbers one whose name this project has: "BOOM.001")
        self.scenes = [sc for sc in data_to.scenes if sc is not None]
        for name, i in list(zip(want, data_to.scenes)) + list(zip(obs, data_to.objects)):
            if i is not None:
                _ORIG[i.as_pointer()] = name
        for k, coll in _kinds():
            self.new[k] = [i for i in coll if i.as_pointer() not in before.get(k, set())]
        for k, ids in self.new.items():
            for i in ids:
                if not i.name.startswith(TMP):
                    try:
                        i.name = TMP + i.name
                    except (AttributeError, RuntimeError):
                        pass
        from . import compat
        for sc in self.scenes:              # the stamp read, then taken off: this project never reads it as its own
            sc["fr_0523_format"] = compat.core.as_format(sc.get(compat.core.STAMP)) or 0
            sc["fr_0523_by"] = str(sc.get(compat.core.STAMP_APP, "") or sc.get(compat.core.STAMP_APP_OLD, "") or "")
            for key in (compat.core.STAMP, compat.core.STAMP_APP, compat.core.STAMP_APP_OLD):
                if key in sc:
                    del sc[key]
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def close(self) -> None:
        from . import hover
        hover.clear()
        objs = [o for o in self.new.get("objects", ()) if _alive(o)] + [o for o in self.extra if _alive(o)]
        if objs:
            bpy.data.batch_remove(objs)
        for sc in self.new.get("scenes", ()):
            if _alive(sc):
                bpy.data.scenes.remove(sc)
        alive = [i for ids in self.new.values() for i in ids if _alive(i)]
        while True:                         # unused ones, until nothing more goes (a material unused once its mesh went)
            gone = [i for i in alive if i.users == 0 and not getattr(i, "use_fake_user", False)]
            if not gone:
                break
            bpy.data.batch_remove(gone)
            alive = [i for i in alive if _alive(i)]
        for i in alive:                     # what the copies use: its own name back (Blender numbers a taken one)
            if i.name.startswith(TMP):
                try:
                    i.name = i.name[len(TMP):]
                except (AttributeError, RuntimeError):
                    pass
        self.new = {}
        _ORIG.clear()
        logic.drop_tree_cache()


def _alive(i) -> bool:
    try:
        i.name                              # noqa: B018 – a removed datablock raises
        return True
    except ReferenceError:
        return False


def _plain_name(name: str) -> str:
    return name[len(TMP):] if name.startswith(TMP) else name


def _orig_name(i) -> str:
    """An appended scene's or object's name in its own project."""
    return _ORIG.get(i.as_pointer()) or _plain_name(i.name)


def _check_path(path: str) -> str:
    """'' when ``path`` can be brought from, else why not (plain words)."""
    import os
    if not path:
        return "Pick a project file (.blend) first"
    if not os.path.isfile(path):
        return f"There is no file {path}"
    if not path.lower().endswith(".blend"):
        return f"{os.path.basename(path)} is no project (.blend) file: import a STEP file with Import STEP…"
    if bpy.data.filepath and os.path.normcase(os.path.abspath(bpy.data.filepath)) == \
            os.path.normcase(os.path.abspath(path)):
        return "That is the project that is open: use Copy and Paste to copy a model inside it"
    return ""


def _newer(sc) -> str:
    from . import compat
    found = sc.get("fr_0523_format", 0)
    if compat.core.is_newer(found):
        import os
        return (f"{os.path.basename(LAST_BRING.get('path', '') or '')} was made by a newer Fresing Render "
                f"({sc.get('fr_0523_by', '') or 'a newer version'}): Update now first (Fresing > Check for updates)")
    return ""


def _model_name(r) -> str:
    return str(r.get(build.PROP_NAME) or "") or _orig_name(r)


def _models_of(sc) -> list:
    """The models of an appended scene as rows: name, part ID, part count, its first subassemblies."""
    memo: dict = {}
    counts: dict = {}
    subs: dict = {}
    for ob in sc.objects:
        kind = ob.get(build.PROP_KIND)
        if kind not in build.MODEL_KINDS:
            continue
        r = build.model_root_of(ob, memo)
        if r is None:
            continue
        if kind == "part" and ob.type == "MESH":
            counts[r.name] = counts.get(r.name, 0) + 1
        if kind == "assembly" and ob is not r and build.logical_parent(ob) is r:
            subs.setdefault(r.name, []).append(ob)
    rows = []
    for r in sorted((o for o in sc.objects if o.get(build.PROP_ROOT)), key=lambda o: _model_name(o).lower()):
        if r.get("fr_lifting"):
            continue                        # a crane of the lifting plan: 8 Lifting plan places another
        try:
            stats = json.loads(r.get("fr_stats", "{}") or "{}")
        except ValueError:
            stats = {}
        rows.append({"name": _model_name(r), "uid": _uid(r), "parts": int(stats.get("placed_parts") or
                                                                                counts.get(r.name, 0)),
                     "subs": [{"name": _name(o), "uid": _uid(o)} for o in sorted(subs.get(r.name, ()),
                                                                                key=lambda o: _name(o).lower())]})
    return rows


def read_project(path: str, again: bool = False) -> dict:
    """What a project file holds for Add model from project…: {"scenes": [{"name", "models": [{"name", "uid", "parts",
    "subs"}]}], "error": why not, "path"}. Read once per file version (the file is appended for a moment)."""
    import os
    why = _check_path(path)
    if why:
        return {"path": path, "scenes": [], "error": why}
    st = os.stat(path)
    key = os.path.normcase(os.path.abspath(path))
    kept = _READ.get(key)
    if kept and not again and kept[0] == st.st_mtime and kept[1] == st.st_size:
        return kept[2]
    out = {"path": path, "scenes": [], "error": ""}
    try:
        with _Appended(path) as got:
            LAST_BRING["path"] = path
            for sc in got.scenes:
                why = _newer(sc)
                if why:
                    out["error"] = why
                    break
                models = _models_of(sc)
                if models:
                    out["scenes"].append({"name": _orig_name(sc), "models": models})
    except (OSError, RuntimeError) as exc:
        out["error"] = f"The file could not be read ({exc})"
    if not out["error"] and not out["scenes"]:
        out["error"] = f"{os.path.basename(path)} has no models: it was not made with Fresing Render, or is empty"
    _READ[key] = (st.st_mtime, st.st_size, out)
    return out


def bring(scene, path: str, uids=None, scene_name: str = "", beside: bool = False, at=None, label: str = "",
          pasted: bool = False) -> dict:
    """Task 0523: bring models, subassemblies or parts (their part IDs ``uids``; None = every model) of the scene
    ``scene_name`` (or the first with models) of the project ``path`` into ``scene`` – with what a copy brings (the
    top of this file), their looks and the paint schemes that name their groups. They stand at their own coordinates
    (modules cut from one ship line up), or with ``beside`` beside what is here. Returns the plan with ``"roots"``,
    ``"names"`` and ``"notes"`` (as ``paste``); raises RuntimeError with a plain reason (nothing was added then).
    Task 0524 (Paste from another project): ``at`` = Paste here, ``label`` = the project's name, ``pasted`` = the
    note says "Pasted from project <name>"."""
    import os
    why = _check_path(path)
    if why:
        raise RuntimeError(why)
    with bpy.data.libraries.load(path, link=False) as (data_from, _data_to):
        names = list(data_from.scenes)
    if scene_name and scene_name not in names:
        raise RuntimeError(f"{os.path.basename(path)} has no scene '{scene_name}' (any more)")
    want = [scene_name] if scene_name else None
    LAST_BRING.clear()
    LAST_BRING["path"] = path
    label = label or os.path.basename(path)
    before = None
    got = _Appended(path, want)
    got.__enter__()
    try:
        src = next((sc for sc in got.scenes if any(o.get(build.PROP_ROOT) for o in sc.objects)), None)
        if src is None:
            raise RuntimeError(f"{label} has no models: it was not made with Fresing Render, or is empty")
        why = _newer(src)
        if why:
            raise RuntimeError(why)
        roots = [o for o in src.objects if o.get(build.PROP_ROOT) and not o.get("fr_lifting")]
        if uids is None:
            objs = roots
        else:
            by = {}
            for o in src.objects:
                if _uid(o) and o.get(build.PROP_KIND) in build.MODEL_KINDS:
                    by.setdefault(_uid(o), o)
            objs = [by[u] for u in uids if u in by]
            missing = [u for u in uids if u not in by]
            if missing:
                raise RuntimeError(f"{label} no longer has {plural(len(missing), 'model')} you picked: read it again")
        if not objs:
            raise RuntimeError(f"Nothing to bring from {label}: pick a model")
        with bpy.context.temp_override(scene=src, view_layer=src.view_layers[0]):
            logic.drop_tree_cache()
            p = plan(src, objs)
        logic.drop_tree_cache()
        p["roots"], p["names"], p["notes"], p["from"], p["path"] = [], [], [], label, path
        p["pasted"] = bool(pasted)
        if not p["copies"]:
            raise RuntimeError("; ".join(p["left"]) or f"Nothing could be brought from {label}")
        before = _snapshot(scene, p)

        def take_away(p):                    # before the cables are read on the copies (they look for parts nearby)
            kept = {}
            for one in p["copies"]:
                kept.update(one.get("_map", {}))
            own = {}
            for orig in kept:
                o = bpy.data.objects.get(orig)
                own[orig] = _orig_name(o) if o is not None else _plain_name(orig)
            got.close()
            ren = {}
            for orig, made in kept.items():  # the copied objects take their own names back ("BOOM", not "BOOM.001")
                ob = bpy.data.objects.get(made)
                if ob is not None and made.startswith(TMP):
                    ob.name = own[orig]
                    ren[made] = ob.name
            for one in p["copies"]:
                one["_names"] = ren
                if one.get("copy_root") in ren:
                    one["copy_root"] = ren[one["copy_root"]]
            p["roots"] = [ren.get(n, n) for n in p["roots"]]
            for ob in bpy.data.objects:      # made from a copied one's name (a logo …): its own name too
                if ob.name.startswith(TMP):
                    ob.name = _plain_name(ob.name)
            p["_taken_away"] = True

        _paste(scene, p, at, src=src, land="beside" if (beside or at is not None) else "own", after_make=take_away)
    except Exception as exc:
        try:
            if before is not None:
                _roll_back(scene, before)
        finally:
            got.close()
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError(f"bringing the model failed ({exc or type(exc).__name__}); nothing was added") from exc
    if got.new:                              # (a plan without copies never reached take_away)
        got.close()
    p["beside"] = bool(beside)
    LAST_BRING.update(p)
    NOTE[0] = " ".join(summary(p))
    return p


def _look_key(g) -> tuple:
    """A group's look (what its parts look like), to compare two projects' groups of the same name."""
    out = []
    for k in ("material", "color", "mat_key", "wear", "rust", "fin_size", "fin_angle", "fin_amount", "fin_base",
              "fin_kind", "adj_shine", "adj_metal", "adj_dirt", "adj_relief", "adj_coat"):
        v = getattr(g, k, None)
        out.append(round(v, 5) if isinstance(v, float) else v)
    return tuple(out)


def _keep_looks(scene, src, p) -> None:
    """Task 0523: a brought part keeps its look. Sorted by this project's rules, a part lands in a group: when that
    group looks as the part's group did in its own project, nothing changes; else the part is put by hand in a group
    with its own project's look – that group by its name when this project has none of that name, else "<name> (2)".
    The groups' own materials come along (``project_materials``), and the paint schemes that name those groups get
    their looks (a scheme of this project of the same name gets the looks it lacks)."""
    s, ss = scene.fresing, src.fresing
    before = p.get("_groups_before", set())
    made: dict = {}                          # source group -> the group here with its look
    used_src = set()
    changed = 0
    for one in p["copies"]:
        for orig, made_name in one.get("_map", {}).items():
            o, c = bpy.data.objects.get(orig), bpy.data.objects.get(made_name)
            if o is None or c is None or o.get(build.PROP_KIND) != "part":
                continue
            gs = o.get(build.PROP_GROUP)
            sg = ss.groups.get(gs) if gs else None
            if sg is None:
                continue
            used_src.add(gs)
            dg = s.groups.get(c.get(build.PROP_GROUP, ""))
            if dg is not None and _look_key(dg) == _look_key(sg):
                continue
            target = made.get(gs)
            if target is None:
                here = s.groups.get(gs)
                if here is not None and _look_key(here) == _look_key(sg):
                    target = gs
                else:
                    new_here = here is None or gs not in before   # (a group the bring's own sorting just made)
                    target = gs if new_here else next_name(gs, {g.name for g in s.groups})
                    if here is None or not new_here:
                        s.groups.add()      # (a group held across add() is no longer valid: CLAUDE.md 8)
                        g = s.groups[len(s.groups) - 1]
                    else:
                        g = here
                    _copy_raw(sg, g)
                    g["name"] = target
                    g["_old_name"] = target
                    _bring_material(s, ss, sg.mat_key)
                    if not new_here:
                        p.setdefault("looks", []).append(
                            f"Group '{gs}' looks different here: its parts went to '{target}' with their own look")
                made[gs] = target
            c["fr_group_manual"] = target
            changed += 1
    for gs in used_src:
        g = ss.groups.get(gs)
        if g is not None and s.groups.get(made.get(gs, gs)) is not None:
            _bring_material(s, ss, g.mat_key)
    _bring_schemes(s, ss, used_src, made)
    if changed:
        logic.apply_rules(scene)


def _bring_material(s, ss, key: str) -> None:
    """An own material a brought group uses (``project_materials``, task 0273): its entry comes along when missing."""
    if not key or s.project_materials.get(key) is not None:
        return
    src = ss.project_materials.get(key)
    if src is None:
        return
    dst = s.project_materials.add()
    _copy_raw(src, dst)


def _bring_schemes(s, ss, groups: set, made: dict) -> None:
    for sch in ss.schemes:
        looks = [lk for lk in sch.looks if lk.group in groups]
        if not looks:
            continue
        dst = s.schemes.get(sch.name)
        if dst is None:
            dst = s.schemes.add()
            dst["name"] = sch.name
            dst["_old_name"] = sch.name
            dst["queue_on"] = bool(sch.queue_on)
            dst = s.schemes.get(sch.name)
        have = {lk.group for lk in dst.looks}
        for lk in looks:
            name = made.get(lk.group, lk.group)
            if name in have:
                continue
            new = dst.looks.add()
            new.group, new.material, new.color, new.key = name, lk.material, lk.color, lk.key
            have.add(name)


# ---------------------------------------------------------------------------
# task 0523: a second import of the same file lands beside the first
# ---------------------------------------------------------------------------

def same_file(scene, root) -> list:
    """The other models of ``scene`` imported from the same file as ``root``."""
    import os
    src = str(root.get(build.PROP_SOURCE, "") or "")
    if not src:
        return []
    key = os.path.normcase(os.path.abspath(bpy.path.abspath(src)))
    out = []
    for r in build.model_roots(scene):
        if r is root or r.get("fr_lifting"):
            continue
        other = str(r.get(build.PROP_SOURCE, "") or "")
        if other and os.path.normcase(os.path.abspath(bpy.path.abspath(other))) == key:
            out.append(r)
    return out


def land_beside(scene, root) -> bool:
    """A model just imported from a file another model here came from: moved beside what is here (+X, clear of every
    model's box, a tenth of its width between), its import place there. True when it moved."""
    if not same_file(scene, root):
        return False
    from . import place
    bpy.context.view_layer.update()
    D = _landing(scene, root, None, [])
    if D is None:
        return False
    place.move(scene, [root], D)
    build.set_mat(root, build.PROP_REST_BASIS, root.matrix_basis)
    return True


# ---------------------------------------------------------------------------
# model updates (reimport.py)
# ---------------------------------------------------------------------------

def refused_update(root) -> str:
    """Why a model update of this root is refused ('' when it is not): a copy of a subassembly or parts is frozen."""
    if root is not None and root.get(FROZEN):
        return (f"'{_name(root)}' is a copy of a subassembly or parts: it has its own parts and does not follow "
                "model updates. Update the original, then copy it again")
    return ""


def carry_root(old_root, new_root) -> dict:
    """A model update of a copy (or of an original with copies): the new revision stays in the copy group and keeps
    the copy's name. Returns what to put back once the old root is gone (``after_root``)."""
    for k in (GROUP, COPY_OF):
        if old_root.get(k):
            new_root[k] = old_root[k]
    if old_root.get(COPY_OF):
        new_root[build.PROP_NAME] = old_root.get(build.PROP_NAME, new_root.get(build.PROP_NAME, ""))
        return {"name": old_root.name}
    return {}


def after_root(new_root, kept: dict) -> None:
    if kept.get("name") and kept["name"] not in bpy.data.objects:
        new_root.name = kept["name"]


def others(scene, root) -> list:
    """The other models of ``root``'s copy group (a whole model and its copies)."""
    g = root.get(GROUP) if root is not None else None
    if not g:
        return []
    return [r for r in build.model_roots(scene) if r is not root and r.get(GROUP) == g and not r.get(FROZEN)]
