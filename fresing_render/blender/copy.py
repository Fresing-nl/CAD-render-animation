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
          "fr_place_frame", "fr_id")       # task 0776: a copy is another thing – it gets its own lasting id later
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
    if _before_save not in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.append(_before_save)
    from . import clip_file
    clip_file.register()                    # task 0708: a waiting Copy is written when another project opens
    from . import ops_copy                  # task 0769: the rows of "Use this set-up on…" (never saved)
    bpy.types.WindowManager.fresing_same = bpy.props.CollectionProperty(type=ops_copy.FRSameRow)


def unregister():
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    while _before_save in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(_before_save)
    from . import clip_file
    clip_file.unregister()
    if hasattr(bpy.types.WindowManager, "fresing_same"):
        del bpy.types.WindowManager.fresing_same


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def _uid(ob) -> str:
    return str(ob.get(build.PROP_UID, "") or "")


def next_name(base: str, taken) -> str:
    """``base`` numbered: "Boom" -> "Boom (2)"; "Boom (2)" -> "Boom (3)" – the lowest number not in ``taken``."""
    m = _NUM.match(base or "")
    stem = m.group(1) if m else (base or "Copy")
    taken = taken if isinstance(taken, (set, frozenset, dict)) else set(taken)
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


def _select(scene, objs_in, names, out: dict, onto: bool = False) -> None:
    """Which items of the set-up come along (their names / indices in ``out``) and the lines of what is left out.
    ``onto`` (task 0769, "Use this set-up on…"): the set-up goes onto identical parts of the same project – a coupling
    to a joint outside them stays (they turn with the same cable or drive)."""
    from . import cylinders, linkages
    s = scene.fresing
    left = out["left"]
    uids_in = {_uid(o) for o in objs_in if _uid(o)}
    remade = {it.name for it in s.cables if _cable_stays(it, uids_in) is None}       # (task 0374: read again)
    remade_j = {it.joint for it in s.cables if it.name in remade and it.joint}
    # joints: every moving part in the copy; a joint made by a track belongs to it (not copied with it). A cable's
    # roller or sheave joint comes along as a joint of its own (task 0769, 0757 gap 5) – unless the cable is read
    # again on the copy, which makes its own
    j_in = []
    for j in s.joints:
        if not joints.is_valid(j):
            continue
        mem = joints.members(j)
        if not mem:
            continue
        inside = [m for m in mem if m.name in names]
        if len(inside) == len(mem):
            if j.motion is not None and j.motion.get("fr_track"):
                left.append(f"Joint '{j.name}' belongs to a track, which is not copied")
                continue
            if j.motion is not None and j.motion.get("fr_cable") and j.motion.get("fr_cable") in remade:
                continue                                            # (a cable read again makes its own)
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
    from . import vehicle_rig               # task 0847a: a vehicle whose parts are all in the copy, with its Steer
    out["_rigs"] = vehicle_rig.for_copy(scene, names, j_in, left, onto)
    from . import track_ride                # task 0868a: a machine on track sets whose parts are all in the copy
    out["_machines"] = track_ride.for_copy(scene, names, j_in, left, onto)
    from . import platforms                 # task 0857e: a platform on cylinders, its base, its cylinders all in the copy
    out["_platforms"] = platforms.for_copy(scene, names, j_in, left)
    from . import swashplate                # task 0857g
    out["_swash"] = swashplate.for_copy(scene, names, j_in, left)
    out["_joints"] = [j.name for j in s.joints if j.name in j_in]          # in the list's order
    for name in out["_joints"]:
        j = joints.find(scene, name)
        # (a cable read again couples it; "onto" keeps the coupling to the same leader)
        if j.follows and j.follows not in j_in and j.follows not in remade_j and not onto:
            left.append(f"Joint '{name}' follows '{j.follows}', which is not in the copy: its copy moves by itself")
        elif j.follows and j.follows2 and j.follows2 not in j_in and not onto:              # task 0857b
            left.append(f"Joint '{name}' also follows '{j.follows2}', which is not in the copy: its copy follows only "
                        f"'{j.follows}'")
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
            left.append(f"{'Rod' if c.one_part else 'Cylinder'} '{c.name}' has a part or "
                        f"{'ball end' if c.ends == 'BALLS' else 'pin'} outside the copy: not copied")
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
    from . import loops                     # task 0857f: a ring's places whose two parts are both in the copy
    out["_loops"] = loops.for_copy(scene, names, cyl, left)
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
    for it in getattr(s, "drives", ()):          # task 0846c
        if it.thing is not None and it.thing.name in names:
            left.append(f"Drive '{it.name}' is not copied: the copy stands still – draw it a path of its own")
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
    soil = getattr(s, "soil", None)              # task 0861b: a copy of a part that moves the ground does so too
    out["_soil"] = [i for i, it in enumerate(soil.parts if soil is not None else ()) if it.part is not None and it.part.name in names]
    out["_carried"] = [i for i, it in enumerate(s.carried.parts) if it.part is not None and it.part.name in names]     # task 0898b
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
           "hoses": 0, "labels": 0, "welds": 0, "cables": 0, "drums": 0, "vehicles": 0, "machines": 0}
    for g in groups(scene, objs):
        objs_in = _objects(scene, g, tree)
        names = {o.name for o in objs_in}
        one = {"left": [], "root": g["root"].name, "whole": g["whole"],
               "top": [o.name for o in g["top"]], "objects": [o.name for o in objs_in],
               "parts": sum(1 for o in objs_in if o.get(build.PROP_KIND) == "part" and o.type == "MESH"),
               # task 0551c: the objects themselves – a bring reads a project linked in for a moment, whose objects
               # may have the names of this project's (a name lookup would find this project's)
               "_obs": objs_in, "_root_ob": g["root"], "_top_obs": list(g["top"])}
        if g["root"].get("fr_lifting"):
            out["left"].append(f"'{_name(g['root'])}' is a crane of the lifting plan: add another in 8 Lifting plan")
            continue
        _select(scene, objs_in, names, one)
        from . import pattern                      # task 0798: here and in another project
        for pt in pattern.patterns(scene):
            n = pattern.tally(pt)[pattern.LIGHT]
            if n and pt.source is not None and any(o == pt.source for o in objs_in):
                one["left"].append(f"Pattern '{pt.name}': its {plural(n, 'light copy', 'light copies')} "
                                   f"{'stays' if n == 1 else 'stay'} with the original")
        out["copies"].append(one)
        out["left"] += one["left"]
        out["parts"] += one["parts"]
        for k, key in (("joints", "_joints"), ("cylinders", "_cylinders"), ("mechanisms", "_mechanisms"),
                       ("way_covers", "_covers"), ("hoses", "_flex"), ("labels", "_labels"), ("welds", "_welds"),
                       ("cables", "_cables"), ("drums", "_spools"), ("vehicles", "_rigs"),
                       ("machines", "_machines")):
            out[k] += len(one[key])
    return out


def summary(p: dict, short: bool = False) -> list:
    """The lines a paste says: what came along, what was left out (the rule) and that it moves by itself. ``short``
    (the Move / turn window, task 0551c: its text was cut at the bottom): without the lines that only explain."""
    bits = [plural(p.get("parts", 0), "part")]
    for key, word in (("joints", "joint"), ("cylinders", "cylinder"), ("mechanisms", "mechanism"),
                      ("way_covers", "way cover"), ("hoses", "hose"), ("labels", "label"), ("welds", "weld"),
                      ("cables", "cable"), ("drums", "drum"), ("vehicles", "vehicle on its wheels"),
                      ("machines", "machine on track sets")):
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
        if not short:
            lines.append(f"It is a copy: a later change in {p['from']} does not reach it"
                         + ("; Update to new revision… follows its own STEP file" if any(c.get("whole") for c in
                                                                                         p.get("copies", ())) else ""))
        if any(not c.get("whole") for c in p.get("copies", ())) and not short:
            lines.append("A subassembly or parts brought alone is a model of its own: a model update leaves it as it is")
        if p.get("built"):
            lines.append("The built animation was taken off: Build again")
        return lines
    head = f"Copied {shown}: " if names else "Copy: "
    lines = [head + ", ".join(bits)]
    left = list(dict.fromkeys(p.get("left", ())))
    if left:
        lines.append("Left out (things that reach outside the copy – the copy moves by itself): " + "; ".join(left))
    if any(c.get("whole") for c in p.get("copies", ())) and not short:
        lines.append("A copy of a whole model follows a model update of the original (and the other way round)")
    if any(not c.get("whole") for c in p.get("copies", ())) and not short:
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
    # (this project's own objects only: a bring's other project is linked in meanwhile – task 0551c)
    own = {o.name for o in bpy.data.objects if o.library is None} if bpy.data.libraries else set(bpy.data.objects.keys())
    return {o.get(build.PROP_NAME, "") for o in build.model_roots(scene)} | own


def _make_objects(scene, g, objs_in, worlds: dict, scope: str, name: str, layer=None, pool=None) -> tuple:
    """The copied objects in the CAD pose. Returns (copy root, {original name: copy}, {original uid: copy uid}).
    ``layer``: the view layer the originals are hidden in (a bring's other project's). ``pool``: ``_pool``'s copies."""
    root = g["root"]
    col = bpy.data.collections.new(name)    # (into the scene once it holds the copies: linking 1,700 objects into a
    copies: dict = {}                       # collection the scene shows cost 2.4 ms each on a 25k model – task 0551c)
    hidden: list = []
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
        c = pool[o.name].pop() if pool else o.copy()        # shares the mesh: the project hardly grows
        _clean(c)
        c.parent = None
        col.objects.link(c)
        if o.hide_get(view_layer=layer):
            hidden.append(c)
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
    scene.collection.children.link(col)
    logic.set_eyes(hidden, True)
    top = new_root if new_root is not None else copies[root.name]
    if g["whole"]:
        for k in _ROOT_STRIP:
            if k in top:
                del top[k]
        top[build.PROP_UID_SCOPE] = scope
        top[build.PROP_NAME] = name
        if build.PROP_IMPORTED in top:      # task 0551c (0550 row 8): the time it was made here – a model brought
            import time                     # from a project made earlier never counts as this project's first one
            top[build.PROP_IMPORTED] = time.time()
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
    """A copy's name: "<base> (2)" … – or, brought from another project (task 0523), ``base`` itself when it is free;
    ``one["_rename"](base, taken)`` when the caller names them itself (task 0769: "Drum (WINCH 2)")."""
    rename = one.get("_rename")
    if rename is not None:
        return rename(base, taken)
    return base if one.get("_fresh") and base and base not in taken else next_name(base, taken)


def _joint_specs(scene, one, uids, taken=None) -> tuple:
    """The joints that come along as specs on the copy (read in the CAD pose): parts, names, what they sit on and
    follow mapped. ``taken``: the joint names in use (kept up to date: the joints are made after every copy's
    objects, task 0551c)."""
    s = scene.fresing
    taken = {j.name for j in s.joints} if taken is None else taken
    from . import joint_sets
    names_j = joint_sets.copied_names(scene, one["_jspecs"], lambda base, t: _free_name(one, base, t), taken)   # 0857c
    for n in one["_joints"]:
        if n not in names_j:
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
        if sp.get("more"):                       # task 0857b: a curve, a second leader, a stop
            sp["more"] = more = dict(sp["more"])
            if not sp.get("follows"):
                sp["more"] = {"hold": True} if more.get("hold") else {}
            elif more.get("follows2"):
                more["follows2"] = names_j.get(more["follows2"], "")
        if sp.get("follows") and sp.get("table_owner") and sp.get("table"):
            sp["table_owner"] = next_name(sp["table_owner"], ())     # its own owner: the original's never rewrites it
        tags = dict(sp.get("tags") or {})
        tags.pop("fr_cable", None)
        tags.pop("fr_track", None)
        sp["tags"] = tags
        out.append(sp)
    joint_sets.new_ids(out, uids)
    return out, names_j


def paste(scene, objs, at=None, places=None) -> dict:
    """Copy ``objs`` (models, subassemblies, parts) with what comes along; each copy beside its original, or with its
    box's middle over the world point ``at`` (standing on it). ``places`` (task 0798, a pattern): world matrices – one
    copy per matrix, moved by it from where the original stands; read once, built together. Returns the plan with ``"roots"`` (the copies' root
    names), ``"names"`` and ``"notes"``. One undo step is the operator's. A paste that fails half-way takes back what it
    made and raises RuntimeError."""
    p = plan(scene, objs)
    p["roots"], p["names"], p["notes"] = [], [], []
    if not p["copies"] or (places is not None and not len(places)):
        return _public(p)
    before = _snapshot(scene, p)
    if places is not None:
        p["_places"] = [Matrix(m) for m in places]
    try:
        return _paste(scene, p, at)
    except Exception as exc:
        try:
            _roll_back(scene, before)
        except Exception as exc2:  # noqa: BLE001
            raise RuntimeError(f"the paste failed ({exc or type(exc).__name__}) and could not be undone "
                               f"({exc2 or type(exc2).__name__}): reopen the project without saving") from exc
        raise RuntimeError(f"the paste failed ({exc or type(exc).__name__}); nothing was added") from exc


_REFS = ("_held", "_obs", "_root_ob", "_top_obs", "_copies", "_top", "_by_uid", "_csrc", "_worlds", "_jspecs", "_cspecs",
         "_mspecs", "_uids", "_place")


def _public(p: dict) -> dict:
    """The plan without the objects it held while it ran (``LAST``, ``LAST_BRING`` and the caller keep it: a bring's
    other project is gone by then)."""
    for one in p.get("copies", ()):
        for k in _REFS:
            one.pop(k, None)
    for k in ("_looks", "_local", "_places"):
        p.pop(k, None)
    return p


def _reading(scene, src):
    """Where step 1 of a paste reads: nothing to change for a paste; for a bring (task 0523) the linked scene of the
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
    """This project's own objects while a bring has another project's scene linked in (task 0551c)."""
    return [o for o in bpy.data.objects if o.library is None]


def _snapshot(scene, p) -> dict:
    s = scene.fresing
    return {"objects": {o.name for o in bpy.data.objects if o.library is None},
            "collections": {c.name for c in bpy.data.collections if c.library is None},
            "joints": [j.name for j in s.joints], "cylinders": [c.name for c in s.cylinders],
            "loops": [t.name for t in s.loops], "mechanisms": [m.name for m in s.mechanisms], "flex": len(s.flex), "callouts": len(s.callouts), "soil": len(s.soil.parts),
            "carried": len(s.carried.parts),
            "waycovers": len(s.waycovers), "welds": [it.key for it in scene.fresing_welds.items],
            "cables": len(s.cables), "spools": len(s.spools), "rigs": len(s.vehicle_rigs),
            "machines": len(s.track_rides), "platforms": len(s.platforms), "swash": len(s.swashplates),
            "groups": [(c["_root_ob"], c["_root_ob"].get(GROUP)) for c in p["copies"]]}


def _roll_back(scene, before: dict, local=None) -> None:
    """A paste failed half-way: everything it made goes again (an operator that fails pushes no undo step).
    ``local``: the datablocks a bring made of the other project's (task 0551c)."""
    from . import cylinders, flex, linkages, loops
    s = scene.fresing
    for i in reversed([i for i, t in enumerate(s.loops) if t.name not in before.get("loops", ())]):
        loops.remove(scene, i)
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
    for coll, n in ((s.callouts, before["callouts"]), (s.soil.parts, before.get("soil", len(s.soil.parts))), (s.waycovers, before["waycovers"]),
                    (s.carried.parts, before.get("carried", len(s.carried.parts))),
                    (s.vehicle_rigs, before.get("rigs", len(s.vehicle_rigs))),
                    (s.track_rides, before.get("machines", len(s.track_rides))),
                    (s.platforms, before.get("platforms", len(s.platforms))),
                    (s.swashplates, before.get("swash", len(s.swashplates)))):
        for i in reversed(range(n, len(coll))):
            coll.remove(i)
    from . import welds
    for key in [it.key for it in welds.items(scene) if it.key not in before.get("welds", ())]:
        welds.remove(scene, welds.find_item(scene, key))
    new = [o for o in bpy.data.objects if o.library is None and o.name not in before["objects"]]
    if new:
        bpy.data.batch_remove(new)
    for c in [c for c in bpy.data.collections if c.library is None and c.name not in before["collections"]]:
        if not len(c.objects) and not len(c.children):
            bpy.data.collections.remove(c)
    gone = [i for i in (local or ()) if _alive(i) and i.users == 0]
    if gone:
        bpy.data.batch_remove(gone)
    for ob, g in before["groups"]:
        try:
            if ob.library is None and not g and GROUP in ob:
                del ob[GROUP]
        except ReferenceError:              # (the other project's root: gone already)
            pass
    _tidy(scene)


def _pose_objs(scene, p):
    """Task 0488a: what step 1 of a paste reads – every copied object and the arrows of the joints that come along –
    for ``own_chain.cad_pose``; None (the whole model) when a cylinder or a mechanism comes along (their empties carry
    the parts; their own code poses the whole model to build them again anyway)."""
    objs = []
    for one in p["copies"]:
        if one["_cylinders"] or one["_mechanisms"]:
            return None
        objs += one["_obs"]
        for n in one["_joints"]:
            j = joints.find(scene, n)
            if j is not None:
                objs += [j.motion, j.frame]
    return objs


def _replicate(p: dict) -> bool:
    """Task 0798: the plan's copies once per place of ``p["_places"]`` (what was read of the original is shared: it is
    only read from here on). True when there are places."""
    places = p.get("_places")
    if places is None:
        return False
    p["copies"] = [dict(one, _place=D) for D in places for one in p["copies"]]
    for k in ("parts", "joints", "cylinders", "mechanisms", "way_covers", "hoses", "labels", "welds", "cables",
              "drums", "vehicles", "machines"):
        p[k] *= len(places)
    return True


def _pool(p: dict) -> dict:
    """{original's name: its copies, one per place} for a batch, made part by part in name order: Blender keeps the
    objects in one list sorted by name and a new one walks from the end to its place – past all the copies made
    before it when they are made machine by machine (99 copies of 1,000 parts: minutes)."""
    out: dict = {}
    n: dict = {}
    obs: dict = {}
    for one in p["copies"]:
        for o in one["_obs"]:
            n[o.name] = n.get(o.name, 0) + 1
            obs[o.name] = o
    for k in sorted(obs, key=str.lower):
        out[k] = [obs[k].copy() for _i in range(n[k])][::-1]
    return out


def _mechanism_specs(one, taken: set) -> list:
    out = []
    uids, names_j = one["_uids"], one["names_j"]
    for sp in one["_mspecs"]:
        sp = dict(sp)
        sp["name"] = _free_name(one, sp["name"], taken)
        taken.add(sp["name"])
        sp["base"] = uids.get(sp["base"]) if sp.get("base") else None
        sp["links"] = [[uids.get(u, "@-") for u in ln] for ln in sp["links"]]
        sp["joint"] = names_j.get(sp.get("joint") or "", "")
        out.append(sp)
    return out


def _cylinder_specs(one, taken: set) -> list:
    out = []
    uids = one["_uids"]
    for sp in one["_cspecs"]:
        sp = dict(sp)
        was = sp["name"]
        sp["name"] = one.setdefault("names_c", {})[was] = _free_name(one, was, taken)
        taken.add(sp["name"])
        for k in ("barrel", "rod", "stages"):
            sp[k] = [uids.get(u, "@-") for u in sp.get(k, [])]
        for k in ("barrel_carrier", "rod_carrier"):
            sp[k] = uids.get(sp[k]) if sp.get(k) else None
        out.append(sp)
    return out


def _paste(scene, p, at, src=None, land: str = "beside", after_make=None) -> dict:
    """Make the copies of the plan ``p`` in ``scene``. ``src`` is the scene the originals are in: ``scene`` itself (a
    paste), or a scene of another project linked in for the moment (task 0523, ``bring``: its set-up is read there –
    in that scene's own context – and made here). ``land``: "beside" (beside the original, or at ``at``), "own" (where
    it stands in its own project). ``after_make(p)`` runs once the copies' objects and the set-up's data are here and
    before anything is built on them (a bring takes the other project away there: task 0551c – nothing of this
    project may find a datablock of the other one by its name).

    Task 0551c, the big-model rule: everything after step 1 works on the copied objects only – one map from the
    originals to their copies, the sorting into groups and the looks on the copies' parts alone."""
    from . import animation, cylinders, flex, linkages, loops, parts, sequence, vessel_motion, welds
    src = scene if src is None else src
    s = scene.fresing
    sequence.end_preview(scene)
    p["built"] = animation.has_keys(scene)
    if p["built"]:                          # (task 0551c: 1.2 s at 100,000 objects even with nothing built)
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
                    one["_worlds"] = {o.name: o.matrix_world.copy() for o in one["_obs"]}
                    one["_cspecs"] = [cylinders.to_spec(cylinders.find(src, n)) for n in one["_cylinders"]]
                    one["_mspecs"] = [linkages.to_spec(src, linkages.find(src, n)) for n in one["_mechanisms"]]
                    one["_jspecs"] = joints.to_specs(src, values, only=set(one["_joints"]))
                    for sp in one["_cspecs"] + one["_mspecs"] + one["_jspecs"]:
                        sp.pop("id", None)      # task 0776: a pasted joint / cylinder / mechanism is another one
                    one["_lspecs"] = loops.specs_of(src, only=set(one["_loops"])) if one["_loops"] else None
        if src is not scene:
            logic.drop_tree_cache()         # (a part tree kept while reading was the other project's)
        batch = _replicate(p)               # task 0798: one ``one`` per place, all read above only once
        taken_n = _taken_names(scene) if batch else None
        pool = _pool(p) if batch else None
        used = build.used_uids(None if src is scene else _own_objects())
        taken_j = {j.name for j in s.joints}
        # 2. the copies' objects, and the set-up that comes along as data (way covers, hoses, labels, welds, cables)
        for one in p["copies"]:
            root = one["_root_ob"]
            objs_in = one["_obs"]
            g = {"root": root, "whole": one["whole"], "top": one["_top_obs"],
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
            name = _free_name(one, label, _taken_names(scene) if taken_n is None else taken_n)
            top, copies, uids = _make_objects(scene, g, objs_in, one["_worlds"], scope, name,
                                              None if src is scene else src.view_layers[0], pool)
            used |= set(uids.values())
            if taken_n is not None:
                taken_n.add(name)
                taken_n.update(o.name for o in copies.values())
            by_uid = joints.PartLookup({uids[_uid(o)]: copies[o.name] for o in objs_in if _uid(o)})
            if not one["whole"]:
                by_uid[top[build.PROP_UID]] = top
            one["_copies"], one["_uids"], one["_top"], one["_by_uid"] = copies, uids, top, by_uid
            one["_jspecs_made"], one["names_j"] = _joint_specs(scene, one, uids, taken_j)
            _covers(scene, one, one["names_j"], copies, uids, src)
            _flex(scene, one, copies, uids, by_uid, src, build_now=False)
            _labels(scene, one, copies, src)
            from . import moving_water                       # task 0862b: a copy moves the water as its original does
            moving_water.add(scene, [copies[o.name] for o in moving_water.names_in(src, copies)])
            one["weld_keys"] = welds.copy_to(scene, one.get("_welds", []), copies, src=src, rebuild_now=False)
            one["copy_root"] = top.name
            one["name"] = name
            _soil(scene, one, copies, src)
            _carried(scene, one, copies, src)
            one["_map"] = {n: c.name for n, c in copies.items()}
            one["_held"] = parts.hold_of(root) if one["whole"] else None      # task 0859a: fixed to a part of a machine
            one["_csrc"] = _cable_sources(src, one)          # (read now: a bring takes ``src`` away before step 5)
            p["roots"].append(top.name)
            p["names"].append(name)
        if after_make is not None:
            after_make(p)
        made = [c for one in p["copies"] for c in one["_copies"].values()]
        # the looks and the groups before the view is updated: one update for the new objects and their materials
        # (task 0551c: each update after such a change costs ~5 s at 100,000 objects)
        if p.get("_looks"):
            _keep_looks(scene, p, made)     # task 0523: the parts look as they did in their own project
        sort_parts(scene, made)             # task 0551c: the copies' parts only – the rest keeps its groups
        bpy.context.view_layer.update()
        # 3. joints, mechanisms, cylinders, hoses, logos and welds built on the copy (the model update's own code)
        notes = p["notes"]
        hoses = False
        taken_m, taken_c = {m.name for m in s.mechanisms}, {c.name for c in s.cylinders}
        for lot in ([p["copies"]] if batch else [[one] for one in p["copies"]]):
            by_uid, jspecs, mspecs, cspecs = joints.PartLookup(), [], [], []
            for one in lot:
                by_uid.update(one["_by_uid"])
                jspecs += one.pop("_jspecs_made")
                mspecs += _mechanism_specs(one, taken_m)
                cspecs += _cylinder_specs(one, taken_c)
            if jspecs:                      # (its batch poses the whole model: only when there are joints to copy)
                notes += joints.rebuild_from_specs(scene, jspecs, by_uid)
            notes += linkages.rebuild_from_specs(scene, mspecs, by_uid)
            notes += cylinders.rebuild_from_specs(scene, cspecs, by_uid)
            for one in lot:
                from . import workshop_crane        # task 0803c: a copied overhead crane's rope on its own hoist
                workshop_crane.hang_copied(scene, one["_copies"].values())
                if one.get("_lspecs"):      # task 0857f
                    notes += loops.copy_to(scene, one["_lspecs"], one["_uids"], one["_by_uid"], one["names_j"], one.get("names_c", {}))
                hoses = hoses or bool(one["_flex"])
                if one.get("_rigs"):        # task 0847a
                    from . import vehicle_rig
                    vehicle_rig.copy_to(scene, one["_rigs"], one["_uids"], one["_by_uid"], one["names_j"])
                if one.get("_machines"):    # task 0868a
                    from . import track_ride
                    track_ride.copy_to(scene, one["_machines"], one["_uids"], one["_by_uid"], one["names_j"])
                if one.get("_platforms"):   # task 0857e
                    from . import platforms
                    platforms.copy_to(scene, one["_platforms"], one["_uids"], one["_by_uid"], one["names_j"])
                if one.get("_swash"):       # task 0857g
                    from . import swashplate
                    swashplate.copy_to(scene, one["_swash"], one["_uids"], one["_by_uid"], one["names_j"])
            _decals([c for one in lot for c in one["_copies"].values()])     # (each pass walks the whole file: one a lot)
            welds.rebuild_copied(scene, [k for one in lot for k in one["weld_keys"]])   # task 0320: the welds on the copied parts
        if hoses:
            flex.forget()
            notes += flex._rebuild(scene) or []
        try:
            vessel_motion.sync(scene)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Paste: vessel motion not synced:", exc)
    _tidy(scene, structure=False)
    # 4. beside the original (or where the mouse was), or where it stands in its own project; Back to where it was
    # imported = here
    from . import place
    boxes = _boxes(scene) if land == "beside" and at is None and not batch else None  # every model's box once (0708)
    for one in p["copies"]:
        top = one["_top"]
        if batch:                           # task 0798: straight to its place, the view updated once below
            up = place._pw(top)
            top.matrix_basis = up.inverted() @ one["_place"] @ up @ top.matrix_basis
            build.set_mat(top, build.PROP_REST_BASIS, top.matrix_basis)
            continue
        D = _landing(scene, top, at, boxes) if land == "beside" else None
        if D is not None:
            place.move(scene, [top], D)
            if boxes is not None and top.name in boxes:
                lo, hi = boxes[top.name]
                boxes[top.name] = (lo + D.translation, hi + D.translation)
        build.set_mat(top, build.PROP_REST_BASIS, top.matrix_basis)
    parts.held_copies(scene, p["copies"])   # task 0859a: copied with the machine it is fixed to: on that one's copy
    if batch:
        place._after(scene)
    # 5. cables and drums (task 0374): read again on the copied parts once the copy stands beside the original (the
    # reading looks for the round parts near the cable: on top of the original it would find the original's too)
    for one in p["copies"]:
        p["notes"] += _cables(scene, one, p)
    p["cables"], p["drums"] = p.get("cables_made", 0), p.get("drums_made", 0)
    _tidy(scene, new_roots=[one["_top"] for one in p["copies"]])
    _public(p)
    LAST.clear()
    LAST.update(p)
    NOTE[0] = " ".join(summary(p))
    return p


def sort_parts(scene, objs) -> dict:
    """``logic.apply_rules`` for the parts among ``objs`` only (task 0551c, the big-model rule: a paste or a bring
    sorts and paints what it made – the rest of the project keeps its groups and looks): each part sorted by the
    project's rules (or its hand-picked group), the groups' counts raised by what was added, their looks on the
    parts."""
    from . import faces, import_settings, materials, merged, rule_sets
    from .house_import import TAG
    from .props import held_looks
    parts = [o for o in objs if o.get(build.PROP_KIND) == "part" and o.type == "MESH" and o.get(TAG) != "part"]
    if not parts:
        return {"parts": 0}
    s = scene.fresing
    rule_sets.ensure(scene)
    plan_ = logic.sort_plan(scene, logic.rules_from_scene(s), {a.source: a.target for a in s.group_aliases},
                            parts=parts)
    per_group, per_face_group, by_rules = plan_["per_group"], plan_["per_face_group"], plan_["by_rules"]
    s.unmatched = s.unmatched + plan_["unmatched"]
    for ob, g in zip(plan_["parts"], plan_["groups"]):
        ob[build.PROP_GROUP] = g
    owners = {ob.name: ob for ob in plan_["owners"]}
    for name, g in plan_["owner_groups"].items():           # task 0341: a merged object: its first part's group
        ob = owners.get(name)
        if ob is not None:
            ob[build.PROP_GROUP] = g
    objects = plan_["objects"]
    faces.write_groups(objects, plan_["face_groups"])
    for i, c in enumerate(plan_["counts"]):
        if c:
            s.rules[i].count = s.rules[i].count + c
    looks = plan_["looks"]
    kept = rule_sets.saved_looks(s) if looks else {}
    with held_looks():
        for name in list(per_group) + list(per_face_group):
            new = s.groups.get(name) is None
            g = logic.ensure_group(s, name)
            if new and name in looks and (looks[name][2] or name not in kept):
                import_settings.give_look(g, looks[name])
    for name in set(per_group) | set(per_face_group):
        g = s.groups.get(name)
        if g is None:
            continue
        g.count = g.count + per_group.get(name, 0)
        g.faces = g.faces + per_face_group.get(name, 0)
        if name in by_rules and not g.by_rules:
            g.by_rules = True
    mats = {g.name: materials.group_material(g) for g in s.groups
            if g.name in per_group or g.name in per_face_group}
    for ob in objects:
        if materials.own_material_of(ob) is not None:        # task 0526: the user's own Blender material stays
            continue
        g = ob.get(build.PROP_GROUP)
        if g not in mats and s.groups.get(g) is not None:
            mats[g] = materials.group_material(s.groups[g])
        if g in mats:
            materials.assign(ob, mats[g])
        faces.assign(ob, mats)
    merged.assign_all(plan_["owners"], mats)
    return {"parts": len(plan_["parts"])}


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


def _flex(scene, one, copies, uids, by_uid, from_scene=None, build_now: bool = True, strip: bool = True) -> list:
    """Hoses and drag chains: a copy of the item on the copied parts. The parts' shapes and the ends' places in their
    parts are the original's (shared meshes), so what was read stays true: only the parts change; the shapes are
    worked out again (``build_now`` False: by the caller, once for every copy – task 0551c). A copied part whose hose
    did not come along shows its CAD shape."""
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
    for c in (copies.values() if strip else ()):      # (task 0769: parts already there keep what they have)
        if c.name not in keep and any(k in c for k in _FLEX_TAGS):
            flex._strip(c)
    if one["_flex"] and build_now:
        flex.forget()
        return flex._rebuild(scene) or []
    return []


def _cable_sources(src, one) -> dict:
    """What ``_cables`` makes again, read from the originals' scene ``src`` with the copies' object names."""
    if not one.get("_cables"):
        return {"cables": [], "drums": []}
    ss = src.fresing
    m = one.get("_copies", {})

    def copy_of(ob):                        # (task 0551c: the copy itself – a bring's other project goes first)
        return m.get(ob.name) if ob is not None else None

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

    def ob_of(ob):
        try:
            return ob if ob is not None and ob.name else None
        except ReferenceError:
            return None

    srcs = [dict(d, part=ob_of(d["part"])) for d in got["cables"]]
    drums = [dict(d, part=ob_of(d["part"]), coil=ob_of(d["coil"])) for d in got.get("drums", ())]
    got["cables"], got["drums"] = [], []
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
        if "fr_id" in dst:                      # task 0776: a pasted label is another label – its own id later
            del dst["fr_id"]
        dst.part = copies[src.part.name]


def _soil(scene, one, copies, from_scene=None) -> None:
    """Task 0861b: the copies of parts that move the ground."""
    from . import soil
    s, ss = scene.fresing.soil, (from_scene or scene).fresing.soil
    first = not len(s.parts)
    for i in one.get("_soil", ()):
        dst = s.parts.add()                      # (an item held across add() is no longer valid)
        src = ss.parts[i]
        _copy_raw(src, dst)
        dst.part = copies[src.part.name]
        dst.name = soil.shown_name(dst.part)
    if one.get("_soil"):
        if first:
            s["level"] = soil.measured_level(scene)
        soil.changed(scene)


def _carried(scene, one, copies, from_scene=None) -> None:
    """Task 0898b: the copies of parts that carry material carry the same."""
    import uuid

    from . import carried, soil
    s, ss = scene.fresing.carried, (from_scene or scene).fresing.carried
    first = not len(s.parts)
    for i in one.get("_carried", ()):
        dst = s.parts.add()                      # (an item held across add() is no longer valid)
        src = ss.parts[i]
        _copy_raw(src, dst)
        dst.uid = uuid.uuid4().hex[:8]           # (the steps of the first one stay the first one's)
        dst.part = copies[src.part.name]
        dst.gate = copies.get(src.gate.name) if src.gate is not None else None
        dst.name = soil.shown_name(dst.part)
    if one.get("_carried"):
        if first:
            from .carried_alone import measured_level
            s["level"] = measured_level(scene)
        carried.changed(scene)


def _decals(copies) -> None:
    from . import decals
    parts = [c for c in copies if c.type == "MESH" and c.get(build.PROP_KIND) == "part"]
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


def _boxes(scene) -> dict:
    """{model root's name: (lowest, highest corner)} of every model here, read in one pass (task 0708)."""
    from . import place
    roots = list(build.model_roots(scene))
    return {r.name: b for r, b in zip(roots, place.bounds_many(scene, roots))}


def _landing(scene, top, at, boxes=None) -> Matrix | None:
    """The move that puts the copy beside the original (+X, past the original, the other models and earlier copies,
    a gap of a tenth of its width between – task 0523) or – ``at`` – its box's middle over that point, standing on
    it. ``boxes``: ``_boxes`` read once for several copies (kept up to date by the caller as they move)."""
    from . import place
    if boxes is None:
        boxes = _boxes(scene) if at is None else {}
    lo, hi = boxes.get(top.name) or place.bounds(scene, top)
    if at is not None:
        at = Vector(at)
        mid = (lo + hi) / 2.0
        return Matrix.Translation(Vector((at.x - mid.x, at.y - mid.y, at.z - lo.z)))
    width = max(hi.x - lo.x, 0.01)
    gap = max(0.1 * width, 0.1)
    others = [b for n, b in boxes.items() if n != top.name]
    for k in range(1, 200):
        dx = k * (width + gap)
        a, b = lo + Vector((dx, 0, 0)), hi + Vector((dx, 0, 0))
        if not any(a.x < bh.x and b.x > bl.x and a.y < bh.y and b.y > bl.y and a.z < bh.z and b.z > bl.z
                   for bl, bh in others):
            return Matrix.Translation(Vector((dx, 0.0, 0.0)))
    return Matrix.Translation(Vector((width + gap, 0.0, 0.0)))


def _tidy(scene, structure: bool = True, new_roots=None) -> None:
    """After a paste: the view updated, the part tree (2 Structure) made again once – ``structure`` False: not yet –,
    the model's size worked out again when it is next asked (task 0551c: never a pass over every part here)."""
    from . import hover
    hover.clear()
    bpy.context.view_layer.update()
    logic.drop_tree_cache()
    if structure:
        logic.rebuild_tree(scene, new_roots)
    scene.fresing.bounds_valid = False


# ---------------------------------------------------------------------------
# task 0523: bring a model from another project (1 Import > Add model from project…)
# ---------------------------------------------------------------------------
#
# Blender has one project open at a time. Task 0551c (the big-model rule): a bring LINKS the other project's scene in
# for a moment (``_Linked``: nothing of it is copied into this project yet), reads its set-up there with the paste's
# own code (``_paste(src=…)``: the specs in the CAD pose in that scene's own context), copies only the chosen models'
# objects, makes local copies of exactly what those copies use (meshes, materials, pictures, node groups – ``_localize``)
# and takes the link away again before anything of this project is built on them (nothing of this project may find a
# datablock of the other one by its name). One operator, one undo step. The time grows with what is brought, not with
# this project: no pass over this project's objects.
#
# The model list of the window comes from the list a save writes into the project (``models_listing``): read in a
# fraction of a second, without opening the project.

TMP = "~fr0523~"                          # (no longer made: task 0551c links instead of appending – tests look for it)
_ID_KINDS = ("objects", "meshes", "materials", "node_groups", "images", "collections", "cameras", "lights", "worlds",
             "actions", "curves", "textures", "lattices", "grease_pencils", "fonts", "particles", "armatures",
             "speakers", "sounds", "movieclips", "masks", "linestyles", "texts", "volumes", "pointclouds",
             "hair_curves", "metaballs", "lightprobes", "cache_files", "palettes", "paint_curves", "shape_keys",
             "annotations", "scenes")
_NOT_LOCAL = ("objects", "scenes", "collections", "shape_keys", "worlds")   # never copied over: made or left out
_READ: dict = {}                          # path -> (mtime, size, listing): what read_project found
LAST_BRING: dict = {}                     # the last bring's result (tests, the PC check, the window's note)


def _kinds():
    for k in _ID_KINDS:
        coll = getattr(bpy.data, k, None)
        if coll is not None and hasattr(coll, "keys"):
            yield k, coll


def _same_file(a: str, b: str) -> bool:
    import os
    return os.path.normcase(os.path.abspath(bpy.path.abspath(a))) == os.path.normcase(os.path.abspath(b))


class _Linked:
    """A scene of another project linked in for a moment (``with _Linked(path, scene_name) as got``: ``got.scene`` –
    the named one, or the first with models). Leaving it takes the link away with all of it; what the copies use was
    made local before (``localize``)."""

    def __init__(self, path: str, scene_name: str = ""):
        self.path, self.scene_name = path, scene_name
        self.libs: list = []
        self.scene = None

    def __enter__(self):
        import os
        if any(_same_file(lib.filepath, self.path) for lib in bpy.data.libraries):
            raise RuntimeError(f"This project already uses {os.path.basename(self.path)} as a library: open it and "
                               "use Copy and Paste instead")
        before = set(bpy.data.libraries)
        with bpy.data.libraries.load(self.path, link=True) as (data_from, data_to):
            names = list(data_from.scenes)
            if self.scene_name and self.scene_name not in names:
                raise RuntimeError(f"{os.path.basename(self.path)} has no scene '{self.scene_name}' (any more)")
            data_to.scenes = [self.scene_name] if self.scene_name else names
        self.libs = [lib for lib in bpy.data.libraries if lib not in before]
        # (the file's own library first: removing it leaves the libraries it linked from unused)
        self.libs.sort(key=lambda lib: not _same_file(lib.filepath, self.path))
        scenes = [sc for sc in data_to.scenes if sc is not None]
        self.scene = next((sc for sc in scenes if any(o.get(build.PROP_ROOT) for o in sc.objects)), None)
        logic.drop_tree_cache()
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def linked(self, kinds=None) -> list:
        """Every datablock of the link (``kinds``: only these collections of ``bpy.data``)."""
        libs = set(self.libs)
        return [i for k, coll in _kinds() if kinds is None or k in kinds for i in coll
                if i.library is not None and i.library in libs]

    def link_materials(self, names) -> dict:
        """{name: the material of that name of the linked project} – linked too when nothing in the scene used it."""
        if not names or not self.libs:
            return {}
        with bpy.data.libraries.load(self.path, link=True) as (data_from, data_to):
            data_to.materials = [n for n in data_from.materials if n in set(names)]
        got = [m for m in data_to.materials if m is not None]
        for m in got:
            if m.library not in self.libs:
                self.libs.append(m.library)
        return {m.name: m for m in got}

    def localize(self, also=()) -> list:
        """Local copies of the link's datablocks that this project's own data uses now (the copies' meshes,
        materials, pictures, node groups …) and of ``also`` (with what they use), every use here moved onto the copy.
        Objects and scenes never: the copies were made of what was chosen, the rest goes. Returns the new
        datablocks."""
        if not self.libs:
            return []
        kinds = [k for k, _c in _kinds() if k not in _NOT_LOCAL]
        ids = self.linked(kinds)
        if not ids:
            return []
        users = bpy.data.user_map(subset=ids)
        same = {}                           # task 0708 (review 0668 H 7): the app's looks this project has already
        meshes = _Meshes()
        for i in ids:
            here = _same_look_here(i) or meshes.same(i)
            if here is not None:
                same[i] = here
        keep = {i for i, us in users.items() if i not in same and any(u.library is None for u in us)} | \
            {i for i in also if i in users and i not in same}
        grown = True
        while grown:                        # what a kept one uses (a material's pictures, a mesh's materials …)
            grown = False
            for i, us in users.items():
                if i not in keep and i not in same and any(u in keep for u in us):
                    keep.add(i)
                    grown = True
        if not keep and not same:
            return []
        new = {i: i.copy() for i in keep}
        for i, c in new.items():
            if getattr(c, "use_fake_user", False):
                c.use_fake_user = False
        swap = dict(new)
        swap.update(same)
        local_users = {u for i in list(keep) + list(same) for u in users[i] if u.library is None} | set(new.values())
        for u in local_users:
            _rewire(u, swap)
        left = bpy.data.user_map(subset=list(keep) + list(same))
        for i, us in left.items():          # a use the rewiring does not know (rare): Blender's own remap
            if any(u.library is None for u in us):
                i.user_remap(swap[i])
        self.made = {i.as_pointer(): c for i, c in swap.items()}
        return list(new.values())          # (only what was made: a roll-back never removes this project's own)

    def close(self) -> None:
        from . import hover
        hover.clear()
        if self.libs:
            # one removal of every linked datablock and the libraries: each removal costs a pass over this project
            # (~0.4 s at 100,000 objects), ``libraries.remove`` makes several (measured 6.0 s against 8.4–11.7 s)
            try:
                bpy.data.batch_remove(self.linked() + list(self.libs))
            except ReferenceError:
                for lib in self.libs:
                    try:
                        bpy.data.libraries.remove(lib)
                    except ReferenceError:  # (gone with the one before it)
                        pass
        self.libs, self.scene = [], None
        logic.drop_tree_cache()


def _same_look_here(i):
    """Task 0708 (review 0668 H 7): this project's own copy of the app's look ``i`` (a material "FR …" of the other
    project) when it is exactly the same – the same name and the same stored look (every custom property: the
    material id, colour, wear, rust, finish, adjustments, look version, cut / fade wraps) – else None. A Paste or a bring
    of the crane into a project with the crane made "FR Colour #333333.001", ".002" … before: the same look two or three
    times in the Materials list."""
    if not isinstance(i, bpy.types.Material) or not i.name.startswith("FR ") or "fr_material" not in i:
        return None
    here = bpy.data.materials.get((i.name, None))
    if here is None or here.library is not None:
        return None
    a, b = set(i.keys()), set(here.keys())
    if a != b:
        return None
    try:
        if any(_plain(i[k]) != _plain(here[k]) for k in a):
            return None
    except (TypeError, ValueError):
        return None
    return here


class _Meshes:
    """Task 0708 (review 0668 H 7): this project's own part meshes by their content key (``build.MESH_KEY``), so a
    Paste or a bring of a model this project has too shares its meshes instead of a copy of each (the crane pasted
    twice: 14 -> 27 -> 40 meshes). Only a mesh exactly as the import made it on both sides: the same key, made under its
    own name (not a copy the app changed – milling's), the same stored settings (painted faces …), the same faces and
    material slots, no logos on it."""

    def __init__(self):
        self.by_key = None

    def same(self, i):
        if not isinstance(i, bpy.types.Mesh) or not _plain_mesh(i):
            return None
        if self.by_key is None:
            self.by_key = {}
            for me in bpy.data.meshes:
                if me.library is None and _plain_mesh(me):
                    self.by_key.setdefault(me[build.MESH_KEY], []).append(me)
        for here in self.by_key.get(i[build.MESH_KEY], ()):
            if _same_mesh(i, here):
                return here
        return None


def _plain_mesh(me) -> bool:
    return isinstance(me.get(build.MESH_KEY), str) and bool(me.get(build.MESH_KEY)) and me.get(build.MESH_OF) == me.name


def _same_mesh(a, b) -> bool:
    import numpy as np
    if len(a.vertices) != len(b.vertices) or len(a.polygons) != len(b.polygons) or len(a.loops) != len(b.loops):
        return False
    if len(getattr(a, "fresing_decals", ())) or len(getattr(b, "fresing_decals", ())):
        return False
    ka = set(a.keys()) - {build.MESH_OF}
    if ka != set(b.keys()) - {build.MESH_OF}:
        return False
    try:
        if any(_plain(a[k]) != _plain(b[k]) for k in ka):
            return False
    except (TypeError, ValueError):
        return False
    if [m.name if m else "" for m in a.materials] != [m.name if m else "" for m in b.materials]:
        return False
    ia, ib = np.empty(len(a.polygons), np.int32), np.empty(len(b.polygons), np.int32)
    a.polygons.foreach_get("material_index", ia)
    b.polygons.foreach_get("material_index", ib)
    return bool(np.array_equal(ia, ib))


def _plain(v):
    return v.to_dict() if hasattr(v, "to_dict") else v.to_list() if hasattr(v, "to_list") else v


def _swap(owner, attr: str, new: dict) -> None:
    v = getattr(owner, attr, None)
    if v is not None and v in new:
        setattr(owner, attr, new[v])


def _rewire(u, new: dict) -> None:
    """Every place in ``u`` (a datablock of this project) that names one of ``new``'s keys now names its copy."""
    if isinstance(u, bpy.types.Object):
        _swap(u, "data", new)
        for sl in u.material_slots:
            if sl.link == "OBJECT":
                _swap(sl, "material", new)
        for md in getattr(u, "modifiers", ()):
            if md.type == "NODES":
                _swap(md, "node_group", new)
    if isinstance(u, (bpy.types.Mesh, bpy.types.Curve)):
        for k, m in enumerate(u.materials):
            if m is not None and m in new:
                u.materials[k] = new[m]
    for d in getattr(u, "fresing_decals", ()):
        for attr in ("picture", "mesh", "material"):
            _swap(d, attr, new)
    tree = u if isinstance(u, bpy.types.NodeTree) else getattr(u, "node_tree", None)
    if tree is not None:
        for n in tree.nodes:
            for attr in ("image", "node_tree", "texture"):
                _swap(n, attr, new)
    for k in list(u.keys()):
        v = u[k]
        if isinstance(v, bpy.types.ID) and v in new:
            u[k] = new[v]


def _alive(i) -> bool:
    try:
        i.name                              # noqa: B018 – a removed datablock raises
        return True
    except ReferenceError:
        return False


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


def _newer_note(path: str, found, by: str) -> str:
    from . import compat
    if compat.core.is_newer(found):
        import os
        return (f"{os.path.basename(path)} was made by a newer Fresing Render ({by or 'a newer version'}): Update now "
                "first (Fresing > Check for updates)")
    return ""


def _stamp_of(sc) -> tuple:
    from . import compat
    return (compat.core.as_format(sc.get(compat.core.STAMP)) or 0,
            str(sc.get(compat.core.STAMP_APP, "") or sc.get(compat.core.STAMP_APP_OLD, "") or ""))


def _models_of(sc) -> list:
    """The models of a scene as rows: name, part ID, part count, its first subassemblies."""
    from . import models_listing
    return models_listing.models(sc)


def _cached(path: str):
    import os
    try:
        st = os.stat(path)
    except OSError:
        return None, None
    key = os.path.normcase(os.path.abspath(path))
    kept = _READ.get(key)
    return key, (kept[2] if kept and kept[0] == st.st_mtime and kept[1] == st.st_size else None)


def keep_listing(path: str, got: dict) -> dict:
    """``got`` (a listing as ``models_listing`` gives it) as what ``read_project`` found for ``path``."""
    import os
    out = {"path": path, "scenes": [], "error": "", "older": False}
    if got is None:
        out["older"] = True
    else:
        out["error"] = _newer_note(path, got.get("format", 0), got.get("app", ""))
        if not out["error"]:
            # (task 0625c: a scene with only a maker workshop is listed too – Add model from project… brings it)
            out["scenes"] = [sc for sc in got.get("scenes", ()) if sc.get("models") or sc.get("workshop")]
            if not out["scenes"]:
                out["error"] = (f"{os.path.basename(path)} has no models: it was not made with Fresing Render, or "
                                "is empty")
    try:
        st = os.stat(path)
        _READ[os.path.normcase(os.path.abspath(path))] = (st.st_mtime, st.st_size, out)
    except OSError:
        pass
    return out


BIG_HERE = 8000          # objects in this project from which even the saved list is read in the background


def big_here() -> bool:
    """Task 0551c: reading anything into this project costs a pass over it (0.3 s at 11,000 objects, 0.6 s at 25,000,
    1.7 s at 100,000 – measured): from ``BIG_HERE`` objects on the window reads in a background Blender."""
    return len(bpy.data.objects) >= BIG_HERE


def read_project(path: str, again: bool = False, quick: bool = False) -> dict:
    """What a project file holds for Add model from project…: {"scenes": [{"name", "models": [{"name", "uid", "parts",
    "subs"}]}], "error": why not, "path", "older"}. Task 0551c: from the list its last save wrote into it (a fraction
    of a second, nothing of it comes into this project); a project saved by an older version has none – then its
    scenes are linked in for a moment (seconds on a big one). With ``quick`` nothing slow is done here: ``"older"`` is
    True when the project has no list or this project is big (``big_here``) – the window then reads it in the
    background. Read once per file version."""
    why = _check_path(path)
    if why:
        return {"path": path, "scenes": [], "error": why, "older": False}
    _key, kept = _cached(path)
    if kept is not None and not again and not (kept["older"] and not quick):
        return kept
    if quick and big_here():
        return {"path": path, "scenes": [], "error": "", "older": True}
    from . import models_listing
    try:
        got = models_listing.read(path)
        if got is None and not quick:
            got = models_listing.read_slowly(path)
    except (OSError, RuntimeError) as exc:
        return {"path": path, "scenes": [], "error": f"The file could not be read ({exc})", "older": False}
    return keep_listing(path, got)


def listing_key() -> tuple:
    """Scene identity and order. The listing checks the structure independently of the panel tree."""
    return tuple((sc.session_uid, sc.name) for sc in bpy.data.scenes if sc.library is None)


@persistent
def _before_save(*_args):
    """Task 0551c: every save writes the project's model list into it (after the format stamp) – task 0708: only when
    the models may have changed since the last save (``listing_key``)."""
    try:
        from . import ai_level, models_listing
        models_listing.write(key=(listing_key(), ai_level.for_listing()))
    except Exception as exc:  # noqa: BLE001 - never stop a save
        print("Fresing Render: the project's model list was not written:", exc)


def _upgrade(src) -> None:
    """An older project's scene through the format chain (``core/compat.STEPS``) before anything is read from it – in
    memory only: its file stays as it is."""
    from . import compat
    found = compat.core.as_format(src.get(compat.core.STAMP))
    todo = compat.core.plan(found)
    if not todo:
        return
    _done, failed = compat.core.run(todo, lambda step: compat._resolve(step)([src]))
    if failed:
        raise RuntimeError(f"its upgrade step '{failed[0]}' failed: open it once in this version and save it")


def _raw(pg) -> dict:
    """A list item's stored settings as plain values (no datablocks: the other project goes)."""
    out = {}
    for k in pg.keys():
        v = pg[k]
        if isinstance(v, bpy.types.ID):
            continue
        if hasattr(v, "to_dict"):
            v = v.to_dict()
        elif hasattr(v, "to_list"):
            v = v.to_list()
        out[k] = v
    return out


def _set_raw(dst, raw: dict) -> None:
    for k, v in raw.items():
        dst[k] = v


def _looks_of(src, p) -> dict:
    """What ``_keep_looks`` needs of the other project, as plain values: every brought part with the group it was in
    there, those groups' looks, the paint schemes naming them, and the own materials' entries of the groups and of
    **every** scheme (task 0881d: not only of the one that shows)."""
    ss = src.fresing
    pairs, names = [], set()
    for one in p["copies"]:
        copies = one["_copies"]
        for o in one["_obs"]:
            if o.get(build.PROP_KIND) != "part":
                continue
            gs = o.get(build.PROP_GROUP)
            c = copies.get(o.name)
            if gs and c is not None and ss.groups.get(gs) is not None:
                pairs.append((c, gs))
                names.add(gs)
    groups = {}
    for gs in names:
        sg = ss.groups[gs]
        groups[gs] = {"key": _look_key(sg), "raw": _raw(sg), "mat_key": sg.mat_key}
    schemes = []
    for sch in ss.schemes:
        looks = [{"group": lk.group, "material": lk.material, "color": lk.color, "key": lk.key}
                 for lk in sch.looks if lk.group in names]
        if looks:
            schemes.append({"name": sch.name, "queue_on": bool(sch.queue_on), "looks": looks})
    used = [("", gs, g["mat_key"]) for gs, g in groups.items()]
    used += [(sch["name"], lk["group"], lk["key"]) for sch in schemes for lk in sch["looks"]]
    mats = {}
    for _scheme, _group, key in used:
        pm = ss.project_materials.get(key) if key else None
        if pm is not None:
            mats[pm.name] = {"raw": _raw(pm), "blend_mat": pm.blend_mat, "title": pm.title}
    return {"pairs": pairs, "groups": groups, "materials": mats, "schemes": schemes, "used": used}


def bring(scene, path: str, uids=None, scene_name: str = "", beside: bool = False, at=None, label: str = "",
          pasted: bool = False) -> dict:
    """Task 0523: bring models, subassemblies or parts (their part IDs ``uids``; None = every model) of the scene
    ``scene_name`` (or the first with models) of the project ``path`` into ``scene`` – with what a copy brings (the
    top of this file), their looks and the paint schemes that name their groups. They stand at their own coordinates
    (modules cut from one ship line up), or with ``beside`` beside what is here. Returns the plan with ``"roots"``,
    ``"names"`` and ``"notes"`` (as ``paste``); raises RuntimeError with a plain reason (nothing was added then).
    Task 0524 (Paste from another project): ``at`` = Paste here, ``label`` = the project's name, ``pasted`` = the
    note says "Pasted from project <name>". Task 0551c: the other project is linked in, never appended – only the
    chosen models' objects are copied; nothing passes over this project's objects."""
    import os
    why = _check_path(path)
    if why:
        raise RuntimeError(why)
    LAST_BRING.clear()
    LAST_BRING["path"] = path
    label = label or os.path.basename(path)
    if not scene_name:                      # the first scene with models, from the saved list (one scene to link)
        _key, kept = _cached(path)
        listed = kept if kept is not None and not kept["older"] and not kept["error"] else None
        if listed is None:
            from . import models_listing
            try:
                got = models_listing.read(path)
            except (OSError, RuntimeError):
                got = None
            listed = keep_listing(path, got) if got is not None else None
        if listed is not None and listed["scenes"]:
            scene_name = listed["scenes"][0]["name"]
    before = None
    got = _Linked(path, scene_name)
    got.__enter__()
    try:
        src = got.scene
        if src is None:
            raise RuntimeError(f"{label} has no models: it was not made with Fresing Render, or is empty")
        why = _newer_note(path, *_stamp_of(src))
        if why:
            raise RuntimeError(why)
        _upgrade(src)
        from . import ai_level
        ai = ai_level._stored(src)          # task 0781: what that project's customer allowed comes along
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

        def take_away(p):                    # once the copies are made: what they use made local, the link taken away
            looks = _looks_of(src, p)
            # the own Blender materials ("FRM …": kept by name only, so the scene's link does not hold them) – those
            # whose entry this project lacks (its own of the same key stays, and a second bring makes no copy)
            wanted = {k: m for k, m in looks["materials"].items()
                      if m["blend_mat"] and scene.fresing.project_materials.get(k) is None}
            linked = got.link_materials([m["blend_mat"] for m in wanted.values()])
            own = []
            for k, m in wanted.items():
                mat = linked.get(m["blend_mat"])
                if mat is None:              # an entry without its Blender material could not be used: left out
                    looks["materials"].pop(k)
                    looks.setdefault("titles", {})[k] = m["title"]
                else:
                    own.append(mat)
                    m["_mat"] = mat
            p["_local"] = got.localize(also=own)
            made = getattr(got, "made", {})
            for m in looks["materials"].values():
                mat = m.pop("_mat", None)
                if mat is not None:
                    c = made.get(mat.as_pointer())
                    if c is not None:
                        c.use_fake_user = True          # (no object uses it: kept as the picker keeps it)
                        m["raw"]["blend_mat"] = c.name
            p["_looks"] = looks
            for one in p["copies"]:          # (the other project's objects: gone in a moment)
                one["_obs"] = []
                one["_root_ob"] = one["_top_obs"] = None
            got.close()
            p["_taken_away"] = True

        _paste(scene, p, at, src=src, land="beside" if (beside or at is not None) else "own", after_make=take_away)
    except Exception as exc:
        try:
            if before is not None:
                _roll_back(scene, before, p.get("_local") if before is not None else None)
        finally:
            got.close()
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError(f"bringing the model failed ({exc or type(exc).__name__}); nothing was added") from exc
    got.close()                              # (a plan without copies never reached take_away)
    p["beside"] = bool(beside)
    said = ai_level.bring_along(path, ai)
    if said:
        p["notes"].append(said)
    LAST_BRING.update(p)
    NOTE[0] = " ".join(summary(p))
    return p


def _look_key(g) -> tuple:
    """A group's look (what its parts look like), to compare two projects' groups of the same name."""
    out = []
    for k in ("material", "color", "mat_key", "wear", "rust", "fin_size", "fin_angle", "fin_amount", "fin_base",
              "fin_kind", "adj_shine", "adj_metal", "adj_dirt", "adj_relief", "adj_coat"):
        v = getattr(g, k, None)
        if hasattr(v, "__len__") and not isinstance(v, str):
            v = tuple(round(x, 5) if isinstance(x, float) else x for x in v)
        out.append(round(v, 5) if isinstance(v, float) else v)
    return tuple(out)


def _keep_looks(scene, p, parts) -> None:
    """Task 0523: a brought part keeps its look. Sorted by this project's rules, a part lands in a group: when that
    group looks as the part's group did in its own project, nothing changes; else the part is put by hand in a group
    with its own project's look – that group by its name when this project has none of that name, else "<name> (2)".
    The groups' own materials come along (``project_materials``), and the paint schemes that name those groups get
    their looks (a scheme of this project of the same name gets the looks it lacks). Task 0551c: from the plain values
    ``_looks_of`` kept (the other project is gone by now), over the brought ``parts`` only."""
    s = scene.fresing
    looks = p["_looks"]
    before = p.get("_groups_before", set())
    pred = _sorted_into(scene, parts)        # where this project's rules put each part (its groups made)
    made: dict = {}                          # source group -> the group here with its look
    used_src = set()
    for c, gs in looks["pairs"]:
        if not _alive(c):
            continue
        sg = looks["groups"].get(gs)
        if sg is None:
            continue
        used_src.add(gs)
        dg = s.groups.get(pred.get(c.name, c.get(build.PROP_GROUP, "")) or "")
        if dg is not None and _look_key(dg) == sg["key"]:
            continue
        target = made.get(gs)
        if target is None:
            here = s.groups.get(gs)
            if here is not None and _look_key(here) == sg["key"]:
                target = gs
            else:
                new_here = here is None or gs not in before   # (a group the bring's own sorting just made)
                target = gs if new_here else next_name(gs, {g.name for g in s.groups})
                if here is None or not new_here:
                    s.groups.add()          # (a group held across add() is no longer valid: CLAUDE.md 8)
                    g = s.groups[len(s.groups) - 1]
                else:
                    g = here
                _set_raw(g, sg["raw"])
                g["name"] = target
                g["_old_name"] = target
                if not new_here:
                    p.setdefault("looks", []).append(
                        f"Group '{gs}' looks different here: its parts went to '{target}' with their own look")
            made[gs] = target
        c["fr_group_manual"] = target
    for key in looks["materials"]:
        _bring_material(s, looks, key)
    _bring_schemes(s, looks, used_src, made)
    _say_lost(scene, p, looks, used_src)


def _sorted_into(scene, parts) -> dict:
    """{part name: the group this project's rules put it in} – nothing sorted yet; the groups it would make are made
    (with the looks ``sort_parts`` gives them), so a look can be compared."""
    from . import import_settings, rule_sets
    from .house_import import TAG
    from .props import held_looks
    parts = [o for o in parts if o.get(build.PROP_KIND) == "part" and o.type == "MESH" and o.get(TAG) != "part"]
    if not parts:
        return {}
    s = scene.fresing
    rule_sets.ensure(scene)
    plan_ = logic.sort_plan(scene, logic.rules_from_scene(s), {a.source: a.target for a in s.group_aliases},
                            parts=parts)
    looks = plan_["looks"]
    kept = rule_sets.saved_looks(s) if looks else {}
    with held_looks():
        for name in set(plan_["per_group"]) | set(plan_["per_face_group"]):
            new = s.groups.get(name) is None
            g = logic.ensure_group(s, name)
            if new and name in looks and (looks[name][2] or name not in kept):
                import_settings.give_look(g, looks[name])
    out = {}
    for ob, g in zip(plan_["parts"], plan_["groups"]):
        out[getattr(ob, "name", "")] = g
    out.update(plan_["owner_groups"])
    return out


def _say_lost(scene, p, looks: dict, groups: set) -> None:
    """Task 0881d: name the own materials that could not come along – not in this project (nor its folders) now."""
    from . import material_picker
    lost: dict = {}                          # key -> [where it was used]
    for scheme, group, key in looks["used"]:
        if group in groups and key.startswith("own:") and material_picker.find(scene, key) is None:
            where = f"paint scheme '{scheme}'" if scheme else f"group '{group}'"
            lost.setdefault(key, {})[where] = None
    for key, where in lost.items():
        title = looks["materials"].get(key, {}).get("title") or looks.get("titles", {}).get(key, "")
        what = f"The material '{title}'" if title else "A material of your own"
        p.setdefault("looks", []).append(f"{what} of {', '.join(where)} could not come along: the other project has "
                                         "no copy of it")


def _bring_material(s, looks: dict, key: str) -> None:
    """An own material a brought group or paint scheme uses (``project_materials``, task 0273): its entry comes along
    when missing."""
    if not key or s.project_materials.get(key) is not None:
        return
    src = looks["materials"].get(key)
    if src is None:
        return
    dst = s.project_materials.add()
    _set_raw(dst, src["raw"])


def _bring_schemes(s, looks: dict, groups: set, made: dict) -> None:
    for sch in looks["schemes"]:
        got = [lk for lk in sch["looks"] if lk["group"] in groups]
        if not got:
            continue
        dst = s.schemes.get(sch["name"])
        if dst is None:
            dst = s.schemes.add()
            dst["name"] = sch["name"]
            dst["_old_name"] = sch["name"]
            dst["queue_on"] = bool(sch["queue_on"])
            dst = s.schemes.get(sch["name"])
        have = {lk.group for lk in dst.looks}
        for lk in got:
            name = made.get(lk["group"], lk["group"])
            if name in have:
                continue
            new = dst.looks.add()
            new.group, new.material, new.color, new.key = name, lk["material"], lk["color"], lk["key"]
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
    D = _landing(scene, root, None)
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
    from . import pattern
    pattern.repoint(old_root, new_root)              # task 0798: the original or a working copy of a pattern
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
