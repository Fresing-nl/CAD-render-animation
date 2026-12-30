"""What a model update would lose, worked out before anything changes (task 1000g; review 0996i).

``preview(scene, root, cache_dir, answers)`` reads the new revision's tree from its stored import – no mesh and no object
is made –, pairs it with the parts in the project by the very rules of the update (``reimport.match``) and lists what
hangs on the old parts nothing was found for: joints, animation steps, hidden parts, material groups, cables, labels, saved
scenes … (``losses``: the lists are found by ``bodies._pointing_at``, which reads every saved field that can name a part,
so a list added later is in it too). Its ``rows`` are the choices for the user: old parts that carry work and either fit
two new ones equally well (``own_place``) or have a look-alike in the new file. ``update_ask.py`` shows both.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import bpy
import numpy as np

from ..core.words import plural
from . import bodies, build, logic, own_place

NAMES = 6                        # names in one line before "… and N more"
CHOICES = 8                      # new parts offered for one old one at most


@dataclass
class Row:
    """One old part (or assembly) the user can decide."""
    uid: str                     # its part ID without the scope
    name: str
    where: str                   # the assembly it is in, "" = right in the model
    what: list                   # what of the user's work is on it, in words
    new: list = field(default_factory=list)          # [(new part ID without scope, name, how it fits)]
    equal: bool = False          # two of them fit equally well (else: look-alikes only)


@dataclass
class Preview:
    lines: list = field(default_factory=list)        # what is lost, in words
    rows: list = field(default_factory=list)
    gone: int = 0                # parts of the old model without a new one
    new: int = 0

    @property
    def quiet(self) -> bool:
        """Nothing to say and nothing to ask."""
        return not self.lines and not self.rows


def some(names, most: int = NAMES) -> str:
    names = list(dict.fromkeys(names))
    return ", ".join(names[:most]) + (f" … and {len(names) - most} more" if len(names) > most else "")


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME, "") or ob.name)


# ---------------------------------------------------------------------------------------------------------------------
# what is on a part
# ---------------------------------------------------------------------------------------------------------------------

def own_work(scene, obs, moved=None) -> list:
    """[(words, object)] of what the user did to the parts themselves: hidden, left out, moved by hand, a material group
    picked by hand, painted faces, logos, screens, review notes."""
    from . import faces, joints, place
    if moved is None:
        moved = joints.free_moves(scene, objs=obs)
    out = []
    seen: set = set()
    for ob in obs:
        if ob.get(build.PROP_EXCLUDED):
            out.append(("Left out", ob))
        elif logic.is_hidden(ob):
            out.append(("Hidden", ob))
        if ob.name in moved or build.get_mat(ob, place.FILE) is not None:
            out.append(("Moved by hand", ob))
        if ob.get("fr_group_manual"):
            out.append((f"Material group \"{ob['fr_group_manual']}\"", ob))
        me = ob.data if ob.type == "MESH" else None
        if any(st.get("kind") != "cad" for st in (faces.get_sets(me) if me is not None else [])) or faces.get_copy(ob):
            out.append(("Painted faces", ob))
        for word, attr in (("Logos and stickers", "fresing_decals"), ("Screens", "fresing_screens")):
            if len(getattr(ob, attr, ())) or (me is not None and len(getattr(me, attr, ()))):
                out.append((word, ob))
        if ob.get("fr_id") and ob.name not in seen:
            out.append(("Review notes", ob))
        seen.add(ob.name)
    return out


OWN_AFTER = {"Hidden": "shows again under its new name", "Left out": "shows again under its new name",
             "Moved by hand": "back at its place in the file", "Material group": "the sorting rules decide again"}


SAID = {"Painted faces", "Logos and stickers", "Screens"}      # the report has lines of its own for these


def own_lines(work) -> list:
    """``own_work`` as lines, one per kind."""
    by: dict = {}
    for words, ob in work:
        by.setdefault(words, []).append(_name(ob))
    out = []
    for words, names in by.items():
        after = next((v for k, v in OWN_AFTER.items() if words.startswith(k)), "")
        if after and len(names) > 1:
            after = after.replace("shows again under its new name", "show again under their new names").replace(
                "back at its place", "back at their places")
        out.append(f"{words}: {some(names)}" + (f" ({after})" if after else ""))
    return out


def lost_joints(scene, gone: set) -> tuple:
    """({name: its parts} of the joints that go – none of what they move is there any more –, the same of those that
    lose some of their parts). ``gone``: object names."""
    from . import joints
    all_ = [j for j in scene.fresing.joints if joints.is_valid(j)]
    stays: dict = {}
    for j in all_:
        obs = joints.members(j)
        stays[j.name] = [o for o in obs if o.name not in gone]
    carried: set = set()
    for j in all_:                                  # a joint that carries another one that stays, stays too
        if stays[j.name]:
            x, n = joints.rides_on(scene, j), 0
            while x is not None and n < len(all_):
                carried.add(x.name)
                x, n = joints.rides_on(scene, x), n + 1
    away, less = {}, {}
    for j in all_:
        obs = joints.members(j)
        hit = [o for o in obs if o.name in gone]
        if hit:
            (less if stays[j.name] or j.name in carried else away)[j.name] = hit
    return away, less


def step_lines(scene, uids: dict, joints_gone) -> list:
    """The animation steps that lose what they are about. ``uids``: {part ID: name} of the parts that go."""
    from . import animation
    out = []
    for anim in scene.fresing.animations:
        for b in anim.blocks:
            why = ""
            if b.kind in ("JOINT", "MOTOR") and b.joint in joints_gone:
                why = f"it moves the joint \"{b.joint}\""
            elif b.target_uid in uids:
                why = f"it is about {uids[b.target_uid]}"
            elif b.aim_uid in uids or b.far_uid in uids:
                why = f"its camera aims at {uids.get(b.aim_uid) or uids[b.far_uid]}"
            if why:
                try:
                    label = animation.block_label(b, scene)
                except Exception:  # noqa: BLE001 – a label never stops the check
                    label = b.name if hasattr(b, "name") else b.kind.capitalize()
                out.append(f"Step \"{label}\" of \"{anim.name}\": {why}")
    return out


def _hanging(scene, obs) -> list:
    """[(words, object name)] of everything else that names one of the parts: cylinders, cables, hoses, labels, sets,
    saved scenes, milling, cameras …"""
    called = {o.name: o.name for o in obs}

    def name(ob):
        return called.get(ob.name, ob.name)
    out = [(w, n) for w, n in bodies._pointing_at(scene, obs, set(), name)
           if not w.startswith((bodies.WORDS["joints"] + " ", bodies.WORDS["animations"] + " "))]
    out += bodies._objects_on(obs, name)
    for c in scene.fresing.callouts:
        if c.part is not None and c.part.name in called:
            out.append((f"Label \"{c.text.strip() or 'Label'}\"", c.part.name))
    uids = {o.get(build.PROP_UID): o.name for o in obs if o.get(build.PROP_UID)}
    for pose in scene.fresing.poses:
        out += [(f"Pose \"{pose.name}\"", uids[p.uid]) for p in pose.places if p.uid in uids]
    return out


def losses(scene, gone, replaced: bool) -> tuple:
    """(the lines, {object name: [words]} of the parts that carry work). ``gone``: the old objects without a new one.
    ``replaced``: the new file has parts nothing was found for either – only then is a hidden part "lost": a part that is
    really gone needs no hiding any more."""
    names = {o.name for o in gone}
    on: dict = {}
    away, less = lost_joints(scene, names)
    lines = [f"Joint \"{j}\" goes: it moves {some(_name(o) for o in obs)}" for j, obs in away.items()]
    lines += [f"Joint \"{j}\" stays without {some(_name(o) for o in obs)}" for j, obs in less.items()]
    for j, obs in [*away.items(), *less.items()]:
        for o in obs:
            on.setdefault(o.name, []).append(f"joint \"{j}\"")
    uids = {o.get(build.PROP_UID): _name(o) for o in gone if o.get(build.PROP_UID)}
    lines += step_lines(scene, uids, away)
    of_uid = {o.get(build.PROP_UID): o.name for o in gone if o.get(build.PROP_UID)}
    for anim in scene.fresing.animations:
        for b in anim.blocks:
            for u in {b.target_uid, b.aim_uid, b.far_uid} & set(of_uid):
                on.setdefault(of_uid[u], []).append(f"a step of \"{anim.name}\"")
    by: dict = {}
    for words, ob_name in _hanging(scene, gone):
        ob = bpy.data.objects.get(ob_name)
        by.setdefault(words, []).append(_name(ob) if ob is not None else ob_name)
        on.setdefault(ob_name, []).append(words[:1].lower() + words[1:])
    lines += [f"{words}: on {some(ns)}" for words, ns in by.items()]
    if replaced:
        work = own_work(scene, gone)
        lines += own_lines(work)
        for words, ob in work:
            on.setdefault(ob.name, []).append(words[:1].lower() + words[1:])
    return lines, {k: list(dict.fromkeys(v)) for k, v in on.items()}


# ---------------------------------------------------------------------------------------------------------------------
# the pairs, without building anything
# ---------------------------------------------------------------------------------------------------------------------

def new_nodes(cache_dir: str, root) -> list:
    """Stand-ins for the new revision's parts (``reimport._NodeOb``), with the import settings the update will use."""
    from . import hidden_check, import_settings, reimport
    hidden_check.confirm(cache_dir)
    split = import_settings.split_for(cache_dir, import_settings.stored_dict(root),
                                      old_cache=str(root.get("fr_cache", "") or ""))
    prep = build.prepare(cache_dir, scope=build.uid_scope(root), taken=build.used_uids(but=root), split=split,
                         merge=import_settings.merge_for(cache_dir, import_settings.stored_dict(root)), outlines=True)
    nodes, top = reimport._node_obs(prep)
    if prep.plan is not None:                        # sub-assemblies made one object: their parts are inside it
        inside = {k for mem in prep.plan.members.values() for k in mem}
        nodes = [n for n in nodes if n is top or n.index not in inside]
        for n in nodes:
            if n.index in prep.plan.members:         # one object now, a part of its own
                n.props[build.PROP_KIND], n.props["fr_merged"] = "part", True
    return nodes


def _same_place(o, n, fo, fn, pair_of) -> bool:
    """Is ``n`` where ``o`` was inside the assembly (whatever its size)?"""
    a, b = fo.up[id(o)], fn.up[id(n)]
    if (a is None) != (b is None) or (a is not None and pair_of.get(id(a)) != id(b)):
        return False
    m = own_place.mat(b) @ np.linalg.inv(own_place.mat(a))
    p = m[:3, :3] @ np.array(tuple(o["pos"])) + m[:3, 3]
    return float(np.linalg.norm(p - np.array(tuple(n["pos"])))) <= own_place.TOL


def look_alikes(o, free_new, fo, fn, pair_of) -> list:
    """[(new record, how it fits)]: new parts nothing was found for that could be the old one, the likeliest first."""
    out = []
    for n in free_new:
        if n["kind"] != o["kind"]:
            continue
        if o["kind"] == "assembly":
            a, b = {r["shape"] for r in fo.parts(o)[0]}, {r["shape"] for r in fn.parts(n)[0]}
            if a and b and 2 * len(a & b) >= max(len(a), len(b)):
                out.append((2, n, "holds mostly the same parts"))
            continue
        spot = _same_place(o, n, fo, fn, pair_of)
        if o.get("shape") and o["shape"] == n.get("shape"):
            out.append((0 if spot else 1, n, "the same shape" + (", the same place" if spot else ", somewhere else")))
        elif spot and o.get("shape") and n.get("shape"):
            out.append((2, n, "another shape in the same place"))
        elif o["leaf"] and o["leaf"] == n["leaf"]:
            out.append((3, n, "the same name, another shape"))
    out.sort(key=lambda t: t[0])
    return [(n, how) for _k, n, how in out[:CHOICES]]


def preview(scene, root, cache_dir: str, answers: dict | None = None) -> Preview:
    """What a model update of ``root`` to the stored import ``cache_dir`` would lose, and what the user can decide."""
    from . import copy as copy_mod
    from . import reimport
    fresh = reimport.records(new_nodes(cache_dir, root))
    first = _preview(scene, root, fresh, answers)
    for other in copy_mod.others(scene, root):       # task 0293: a copied model's copies get the update too
        for r in fresh:                              # (match marks what it renames on the records)
            r.pop("renamed", None)
        more = _preview(scene, other, fresh, answers)
        name = other.get(build.PROP_NAME, other.name)
        first.lines += [f"Copy '{name}': {t}" for t in more.lines if t not in first.lines]
        have = {r.uid for r in first.rows}
        first.rows += [r for r in more.rows if r.uid not in have]
    return first


def _preview(scene, root, fresh, answers) -> Preview:
    from . import merged, reimport
    tree = logic.Tree(scene)
    old = reimport.records(reimport._model_objects_of(root, tree))
    new = [dict(r) for r in fresh]                   # (a rule may change a record's kind)
    ask: list = []
    pairs = reimport.match(old, new, answers=answers, ask=ask)
    done_o, done_n = {id(o) for o, _n in pairs}, {id(n) for _o, n in pairs}
    inside = {build.unscoped(u) for r in old if r.get("merged") for u in merged.member_uids(r["ob"])}
    came = [n for n in new if id(n) not in done_n and build.unscoped(n["uid"] or "") not in inside]
    gone = [o for o in old if id(o) not in done_o]
    split_up = {o["ob"].name for o, _n in pairs if o.get("from_bodies")}
    gone = [o for o in gone if not (o["ob"].parent is not None and o["ob"].parent.name in split_up)]
    parts_came = any(n["kind"] == "part" for n in came)
    lines, on = losses(scene, [o["ob"] for o in gone], parts_came)
    out = Preview(lines=lines, gone=sum(1 for o in gone if o["kind"] == "part"),
                  new=sum(1 for n in came if n["kind"] == "part"))
    if not on:
        return out
    fo, fn = own_place.Family(old), own_place.Family(new)
    pair_of = {id(o): id(n) for o, n in pairs}
    asked = {id(q["old"]): q["new"] for q in ask}
    under: dict = {}                                 # work on parts inside an assembly that is asked: on the assembly's row
    for o in gone:
        words = on.get(o["ob"].name)
        if not words:
            continue
        top, up = o, fo.up[id(o)]
        while up is not None:
            if id(up) in asked:
                top = up
            up = fo.up[id(up)]
        said = words if top is o else [f"{o['name']}: {w}" for w in words]
        under.setdefault(id(top), (top, []))[1].extend(said)
    free = [n for n in came if n["kind"] in ("part", "assembly")]
    for top, words in under.values():
        news = [(n, "fits just as well") for n in asked.get(id(top), ())]
        equal = len(news) > 1
        have = {id(n) for n, _h in news}
        news += [(n, h) for n, h in look_alikes(top, free, fo, fn, pair_of) if id(n) not in have]
        if not news:
            continue
        p = fo.up[id(top)]
        out.rows.append(Row(build.unscoped(top["uid"] or ""), top["name"], p["name"] if p is not None else "", words,
                            [(build.unscoped(n["uid"] or ""), _where(n, fn), h) for n, h in news[:CHOICES]], equal))
    out.rows.sort(key=lambda r: not r.equal)
    return out


def _where(n, fn) -> str:
    p = fn.up[id(n)]
    return n["name"] + (f" in {p['name']}" if p is not None else "")


def counted(p: Preview) -> str:
    found = f"{plural(p.gone, 'part')} of the model not found in the new file" if p.gone else \
        "Every part of the model is found in the new file"
    return f"{found}, {plural(p.new, 'part')} new" if p.new else found
