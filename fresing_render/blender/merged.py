"""Merged sub-assemblies (task 0341, the import's "One object per sub-assembly"): several parts in one object.

What such an object is (for the tasks that come after: 0468 T2 / T4, 0345)
------------------------------------------------------------------------
* ONE mesh object of kind "part" (``build.PROP_KIND``), named and placed as the sub-assembly it replaces: its
  ``fr_uid`` is the sub-assembly's, its ``fr_instance`` the sub-assembly's occurrence name. ``fr_merged`` = how many
  parts are in it. ``build.iter_parts`` yields it like any part, so hiding, joints on the whole object, the clash
  check, Place / Copy and renders treat it as one rigid part.
* Its mesh holds every member's triangles in the sub-assembly's coordinates. Copies of an identical sub-assembly share
  that mesh (as copies of a part share theirs). The mesh carries the usual face data: ``fr_face_starts`` (every
  member's CAD faces after each other), ``fr_axes`` / ``fr_axis_faces`` (round faces, turned into the sub-assembly's
  coordinates), and ``fr_face_sets``:
  - one set of kind "member" per member (key "m:<k>", ``member`` = k, its CAD faces), and
  - one set of kind "cad" per colour a member's faces are painted in (key "cad:#RRGGBB:<k>", ``member`` = k).
  Set k uses material slot k + 1 (slot 0 is never shown); every slot is linked to the object, so each copy can show
  its members in other groups.
* ``fr_members`` on the OBJECT (per copy – their IDs differ): a JSON list, one record per member slot – "uid" (the
  part's own ID with the model's scope: what a non-merged import would give that part), "name", "color" (#RRGGBB),
  "mat" (CAD material), "inst" (occurrence name), "asm" (the name of the assembly it was in). The sorting reads them
  through ``Member`` (a stand-in with ``get`` like an object's), so rules, the import settings' paint layer, groups
  and 3 Looks give every member its own look: the member's group is written as the group of its face set
  (``fr_face_groups``), and its painted faces follow it ("=part" means its member's group).
* Its material slots are one per GROUP, not one per member (a slot is a draw call: 3,000 slots would cost what
  3,000 objects did): the polygon attribute ``fr_set`` keeps each polygon's set, and ``assign_all`` lays out the
  slots (``material_index``) after every sorting – the first slot is the object's own group (its first member's). Copies
  sharing a mesh whose members came out in other groups get a copy of the mesh.
* What it cannot do: a joint, a pose, Take apart or a move on one member alone – the object moves as a whole. A model
  update matches the object as one part (by the sub-assembly's ID); one with the switch off pairs it with the
  sub-assembly it was made from (``reimport.match``).
"""

from __future__ import annotations

import json

import numpy as np

from . import build, mesh_same

MERGED = "fr_merged"            # on a merged object: how many parts it holds
SET_ATTR = "fr_set"             # on a merged mesh: the face set of each polygon + 1 (0: none), a FACE attribute
SLOT_KEY = "fr_slot_key"        # on a merged mesh: the groups its slots were last laid out for
MEMBERS = "fr_members"          # on a merged object: JSON list of the member records (see above)
KIND = "member"                 # the face sets of the members

_CACHE: dict = {}               # (object pointer, text) -> records: parsed once per text


def is_merged(ob) -> bool:
    return ob is not None and bool(ob.get(MERGED)) and getattr(ob, "type", "") == "MESH"


def set_members(ob, records: list) -> None:
    ob[MEMBERS] = json.dumps(records, separators=(",", ":"))
    ob[MERGED] = len(records)


def members_of(ob) -> list:
    """The member records of a merged object ([] for any other)."""
    text = ob.get(MEMBERS) if ob is not None else None
    if not isinstance(text, str) or not text:
        return []
    key = (ob.as_pointer(), text)
    got = _CACHE.get(key)
    if got is None:
        try:
            got = json.loads(text)
        except ValueError:
            got = []
        if len(_CACHE) > 4096:
            _CACHE.clear()
        _CACHE[key] = got
    return got


def member_uids(ob) -> list:
    return [r.get("uid", "") for r in members_of(ob)]


class Member:
    """One part of a merged object, standing in for a part object in the sorting (``logic.sort_plan``,
    ``import_settings.adjust``): ``get`` answers as the part's object would, ``name`` is unique per member."""

    type = KIND
    data = None

    def __init__(self, ob, k: int, rec: dict, group: str = "", every: str = ""):
        self.ob = ob
        self.k = k
        self.rec = rec
        self.name = f"{ob.name}\x1f{k}"
        self.group = group
        self.every = every                    # every CAD face of it painted in this one colour ('' when not)

    def get(self, key, default=None):
        rec = self.rec
        if key == build.PROP_NAME:
            return rec.get("name", default)
        if key == build.PROP_COLOR:
            return rec.get("color", "")
        if key == build.PROP_CAD_MATERIAL:
            return rec.get("mat", "")
        if key == build.PROP_UID:
            return rec.get("uid", default)
        if key == build.PROP_KIND:
            return "part"
        if key == build.PROP_INSTANCE:
            return rec.get("inst", "")
        if key == build.PROP_CAD_PARENT:
            return self.ob                    # (``build.logical_parent``: the model root is found through it)
        if key == build.PROP_GROUP:
            return self.group or default
        if key == "fr_group_manual":
            return rec.get("manual") or default
        if key == "fr_cad_base":
            return rec.get("base") or default
        return default

    def __contains__(self, key) -> bool:
        return self.get(key) is not None

    def __setitem__(self, key, value) -> None:
        if key == build.PROP_GROUP:
            self.group = value


def facts(m: Member):
    """The sorting's facts of a member (``logic.facts_for_object`` for a part): name, path, colour, the assembly it
    was in, CAD material; no shape hint (washers and nuts are found by their names)."""
    from ..core import rules as R
    rec = m.rec
    return R.facts_for(rec.get("name", ""), path=build.unscoped(rec.get("uid", "")), color=rec.get("color", ""),
                       assembly=rec.get("asm", ""), cad_material=rec.get("mat", ""))


def expand(parts) -> tuple:
    """(parts with every merged object replaced by its members, the merged objects): the sorting decides each member's
    group as it would a part's."""
    from . import faces
    out, owners = [], []
    for ob in parts:
        if not is_merged(ob):
            out.append(ob)
            continue
        owners.append(ob)
        recs = members_of(ob)
        sets = faces.get_sets(ob.data) if ob.data is not None else []
        now = faces.groups_on(ob)
        groups, size, painted = {}, {}, {}
        for k, st in enumerate(sets):
            m = st.get("member")
            if st.get("kind") == KIND:
                size[m] = len(st.get("faces") or ())
                if k < len(now):
                    groups[m] = now[k]
            elif st.get("kind") == "cad" and m is not None:
                painted.setdefault(m, []).append(st)
        for k, r in enumerate(recs):
            cad = painted.get(k) or []
            every = (cad[0].get("color", "") if len(cad) == 1 and size.get(k)
                     and len(cad[0].get("faces") or ()) == size[k] else "")
            out.append(Member(ob, k, r, groups.get(k, ""), every))
    return out, owners


def write_sets(me, idx) -> None:
    """``faces._write`` for a merged mesh: the set of each polygon (+ 1) in ``SET_ATTR``; the slots follow at the next
    ``assign_all``."""
    attr = me.attributes.get(SET_ATTR)
    if attr is None or attr.domain != "FACE" or attr.data_type != "INT":
        if attr is not None:
            me.attributes.remove(attr)
        attr = me.attributes.new(SET_ATTR, "INT", "FACE")
    attr.data.foreach_set("value", np.ascontiguousarray(idx, dtype=np.int32))
    if SLOT_KEY in me:
        del me[SLOT_KEY]
    me.update()


def _sets_of(me) -> np.ndarray:
    attr = me.attributes.get(SET_ATTR)
    out = np.zeros(len(me.polygons), dtype=np.int32)
    if attr is not None and len(attr.data) == len(out):
        attr.data.foreach_get("value", out)
    return out


def _layout(ob) -> tuple:
    """(slot groups – the object's own group first –, group of each set) of a merged copy."""
    from . import faces
    groups = faces.groups_on(ob)
    first = ob.get(build.PROP_GROUP) or (groups[0] if groups else "")
    order = [first]
    for g in groups:
        if g not in order:
            order.append(g)
    return order, groups


def _write_slots(me, order: list, groups: list) -> None:
    mesh_same.forget(me)                     # (task 0861f: see ``faces._write``)
    lut = np.array([0] + [order.index(g) for g in groups], dtype=np.int32)
    sets = _sets_of(me)
    mi = lut[np.clip(sets, 0, len(lut) - 1)]
    old = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("material_index", old)
    if not np.array_equal(old, mi):
        me.polygons.foreach_set("material_index", mi)
        me.update()
    while len(me.materials) < len(order):
        me.materials.append(None)
    while len(me.materials) > len(order):
        me.materials.pop()
    me[SLOT_KEY] = json.dumps([order, groups])


def assign_all(objs, mats: dict) -> None:
    """Lay out the slots of merged objects (one per group) and give each its group's material. A mesh its copies
    share is laid out for most of them; copies whose parts came out in other groups get a mesh of their own."""
    from . import faces
    by_mesh: dict = {}
    for ob in objs:
        if is_merged(ob) and ob.data is not None:
            by_mesh.setdefault(ob.data.name, []).append(ob)
    for _name, obs in by_mesh.items():
        me = obs[0].data
        lay = {}
        for ob in obs:
            order, groups = _layout(ob)
            lay.setdefault(json.dumps([order, groups]), []).append((ob, order, groups))
        keys = sorted(lay, key=lambda k: -len(lay[k]))
        for n, key in enumerate(keys):
            target = me
            if n:                                         # copies whose parts are in other groups: their own mesh
                target = me.copy()
                for ob, _o, _g in lay[key]:
                    ob.data = target
            if target.get(SLOT_KEY) != key:
                _ob, order, groups = lay[key][0]
                _write_slots(target, order, groups)
        for ob in obs:
            order, _groups = _layout(ob)
            faces.link_slots(ob)
            for k, g in enumerate(order):
                mat = mats.get(g)
                if mat is not None and mat.get("fr_finish"):
                    from . import finishes
                    if finishes.needs_faces(mat):
                        finishes.ensure_faces(ob.data)
                if k < len(ob.material_slots) and mat is not None and ob.material_slots[k].material is not mat:
                    ob.material_slots[k].material = mat
