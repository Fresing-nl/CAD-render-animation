"""Lasting ids and links to things in a project (task 0776, review RV0; study 0749 DESIGN sections 2, 11, 12). No Blender.

A **link** is plain data that still finds its thing after a rename, a model update, a copy and an undo, and says so
in words when the thing is gone – it never guesses::

    {"kind": "joint", "id": "e3fce449aa1e", "name": "Boom"[, "in": Link][, "field": "rot_max"]}
    {"kind": "part", "id": "<fr_uid>", "pid": "<late id>", "cad": [x, y, z], "name": "Boom"}   # a part or sub-assembly

The rules (DESIGN v3 holds where it differs from v1):

* **L1 – ids are given late:** the first time something links to a thing, or at the first save of a project
  (``blender/review_things.give_all``). A copy that carries its original's id (a paste, Blender's duplicate) counts
  as having none: the earlier thing keeps it (``unique``).
* **L2 – by id, then by name**; never a guess: two things by one name, or two holding one id, = ``gone`` with the
  reason in words.
* **L2b – a name is enough to show, never to write.** ``resolve`` says how it found the thing (``how`` = ``"id"`` /
  ``"uid"`` / ``"name"``); a caller writes or removes only through a link found by ``id`` or ``uid`` (``writable``),
  until the user said "yes, this one" (``blender/review_things.confirm`` writes the id then).
* **L3 – readable without the app:** a link always carries the kind and the name it had (``words``).
* A link never names a thing by its place in a list or by a text that is split again: kind, id and field are separate
  items (``address``).
"""

from __future__ import annotations

import math
import uuid

KINDS = ("part", "assembly", "joint", "cylinder", "mechanism", "lead", "lead_row", "animation", "step", "camera",
         "scene", "pose", "group", "label", "function")
KIND_WORDS = {"part": "part", "assembly": "sub-assembly", "joint": "joint", "cylinder": "cylinder",
              "mechanism": "mechanism", "lead": "lead motion", "lead_row": "lead motion row",
              "animation": "animation", "step": "animation step", "camera": "camera", "scene": "saved scene",
              "pose": "pose", "group": "material group", "label": "label", "function": "function"}
INSIDE = {"step": "animation", "lead_row": "lead"}     # kinds that live inside another thing (its link's "in")
PART_KINDS = ("part", "assembly")
FOUND, RENAMED, GONE = "found", "renamed", "gone"
WRITABLE = ("id", "uid")                       # how a thing must be found before anything is written through a link
CAD_TOL = 0.005                                # m: "the same place" for a part found by its CAD path (fr_uid) only
ID_LEN = 12


def new_id() -> str:
    return uuid.uuid4().hex[:ID_LEN]


def is_id(v) -> bool:
    """A lasting id as this app writes it (a short text of letters and digits; '' is none)."""
    return isinstance(v, str) and 0 < len(v) <= 64 and v.isascii() and v.replace("-", "").replace("_", "").isalnum()


def link(kind: str, id: str, name: str, inside: dict | None = None, field: str = "") -> dict:
    if kind not in KINDS:
        raise ValueError(f"no kind of thing {kind!r}")
    # Function ids come from the catalogue (e.g. scene.world_ai), not from new_id().
    valid = is_id(id.replace(".", "_")) if kind == "function" and isinstance(id, str) else is_id(id)
    out = {"kind": kind, "id": id if valid else "", "name": str(name)}
    if inside:
        out["in"] = inside
    if field:
        out["field"] = str(field)
    return out


def part_link(kind: str, uid: str, pid: str, cad, name: str) -> dict:
    """A link to a part or sub-assembly: its CAD path (``fr_uid``), its late id and its CAD place (m)."""
    out = link(kind, "", name)
    out["id"] = str(uid or "")                 # (a CAD path, not a short id: kept as it is)
    if is_id(pid):
        out["pid"] = pid
    if cad is not None:
        out["cad"] = [round(float(x), 5) for x in cad]
    return out


def is_link(lk) -> bool:
    """A link as this app writes it (a line from a file is checked with this before it is used)."""
    if not isinstance(lk, dict) or lk.get("kind") not in KINDS:
        return False
    if not isinstance(lk.get("id", ""), str) or not isinstance(lk.get("name", ""), str):
        return False
    if "pid" in lk and not is_id(lk["pid"]):
        return False
    if "cad" in lk:
        c = lk["cad"]
        if not (isinstance(c, list) and len(c) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                          and math.isfinite(x) for x in c)):
            return False
    if "field" in lk and not isinstance(lk["field"], str):
        return False
    if "in" in lk and not (lk["kind"] in INSIDE and is_link(lk["in"]) and lk["in"]["kind"] == INSIDE[lk["kind"]]):
        return False
    return True


def words(lk: dict) -> str:
    """A link as a person reads it, with or without the app: 'joint "Boom"', 'animation step "Up" in animation "A"'."""
    s = f'{KIND_WORDS.get(lk.get("kind"), lk.get("kind"))} "{lk.get("name", "")}"'
    if isinstance(lk.get("in"), dict):
        s += f' in {words(lk["in"])}'
    return s


def address(lk: dict, field: str = "") -> dict:
    """One value of one thing as separate items (a try's stamp, a record's key) – never a list place or a joined
    text: {kind, id, name, field[, in]}."""
    out = {"kind": lk["kind"], "id": lk.get("id", ""), "name": lk.get("name", ""), "field": field or lk.get("field", "")}
    if isinstance(lk.get("in"), dict):
        out["in"] = {"kind": lk["in"]["kind"], "id": lk["in"].get("id", ""), "name": lk["in"].get("name", "")}
    return out


class Thing:
    """One thing as a project reports it: kind, lasting id ('' = none yet), name, ``ref`` (the scene's own object –
    never stored) and ``order`` (which of two copies came first: smaller = earlier)."""
    __slots__ = ("kind", "id", "name", "ref", "inside", "order")

    def __init__(self, kind, id, name, ref=None, inside=None, order=0):
        self.kind, self.id, self.name, self.ref, self.inside, self.order = kind, id or "", name, ref, inside, order


class Part:
    """A part or sub-assembly as the resolver needs it: its late id, CAD path, CAD place, name."""
    __slots__ = ("kind", "pid", "uid", "cad", "name", "ref", "order")

    def __init__(self, kind, pid, uid, cad, name, ref=None, order=0):
        self.kind, self.pid, self.uid, self.cad, self.name, self.ref, self.order = (
            kind, pid or "", uid or "", cad, name, ref, order)


def unique(things: list) -> list:
    """Two things holding one id (a copy): the EARLIER one (smallest ``order``) keeps it, every later one counts as
    having none – it gets its own when it is next given one. Changes the Things in place, returns them."""
    first: dict = {}
    for t in sorted(things, key=lambda t: t.order):
        key = t.id if isinstance(t, Thing) else t.pid
        if not key:
            continue
        if key in first:
            if isinstance(t, Thing):
                t.id = ""
            else:
                t.pid = ""
        else:
            first[key] = t
    return things


def _answer(state, thing, name, was="", says="", how="", write_id=False) -> dict:
    return {"state": state, "thing": thing, "name": name, "was": was, "says": says, "how": how, "write_id": write_id}


def gone(lk: dict, says: str = "") -> dict:
    word = KIND_WORDS.get(lk.get("kind"), lk.get("kind"))
    where = "model" if lk.get("kind") in PART_KINDS else "project"
    return _answer(GONE, None, lk.get("name", ""),
                   says=says or f'The {word} "{lk.get("name", "")}" is no longer in the {where}')


def _found(lk, thing, name, how) -> dict:
    same = name == lk.get("name", "")
    return _answer(FOUND if same else RENAMED, thing, name, "" if same else lk.get("name", ""), how=how)


def resolve(things, lk: dict) -> dict:
    """Rule L2 / L2b. ``things`` = every Thing of the link's kind (for a step / row: of its animation / lead motion),
    already made ``unique``.

    -> {"state": found | renamed | gone, "thing": Thing | None, "name": the name to show, "was": the old name or '',
        "says": '' or the honest line, "how": "id" | "name" | "", "write_id": always False here – a thing found by
        its name gets the link's id only when the user said "yes, this one" (``confirm``)}"""
    kind = lk.get("kind")
    word = KIND_WORDS.get(kind, kind)
    same = [t for t in things if t.kind == kind]
    lid = lk.get("id", "")
    if lid:
        hit = [t for t in same if t.id == lid]
        if len(hit) == 1:
            return _found(lk, hit[0], hit[0].name, "id")
        if len(hit) > 1:
            return gone(lk, f'{len(hit)} {word}s hold the mark of "{lk.get("name", "")}" – the link cannot tell '
                            "which was meant")
    # a thing that carries ANOTHER id is another thing, even with the same name (a new joint called "Boom" again)
    named = [t for t in same if t.name == lk.get("name", "") and (not t.id or not lid)]
    if len(named) == 1:
        return _found(lk, named[0], named[0].name, "name")
    if len(named) > 1:
        return gone(lk, f'{len(named)} {word}s are called "{lk.get("name", "")}" – the link cannot tell which was '
                        "meant")
    return gone(lk)


def _near(a, b, tol: float = CAD_TOL) -> bool:
    return a is not None and b is not None and len(a) == len(b) and max(abs(x - y) for x, y in zip(a, b)) <= tol


def resolve_part(parts, lk: dict) -> dict:
    """A part link: by its late id (``pid``); then by its CAD path (``fr_uid``) only where the CAD place agrees
    within 5 mm and the part holds no other late id (how = "uid": the CAD path and place together – writable); a
    link by name only (a page without the app) is shown, never written. ``parts`` made ``unique`` by the caller."""
    kind = lk.get("kind")
    same = [p for p in parts if p.kind == kind]
    name = lk.get("name", "")
    pid, uid, cad = lk.get("pid", ""), lk.get("id", ""), lk.get("cad")
    if pid:
        hit = [p for p in same if p.pid == pid]
        if len(hit) == 1:
            return _found(lk, hit[0], hit[0].name, "id")
        if len(hit) > 1:
            return gone(lk, f'{len(hit)} parts carry the mark of "{name}" (copies) – the link cannot tell which was '
                            "meant")
    if uid:
        hit = [p for p in same if p.uid == uid and (not pid or not p.pid)]
        if len(hit) == 1:
            p = hit[0]
            if cad is None or _near(cad, p.cad):
                return _found(lk, p, p.name, "uid")
            return gone(lk, f'The part "{name}" was replaced or moved in the model – the link cannot tell whether the '
                            "one there now is the one meant")
        if len(hit) > 1:
            return gone(lk, f'{len(hit)} parts have the CAD path of "{name}" – the link cannot tell which was meant')
    if not uid and not pid:
        named = [p for p in same if p.name == name]
        if len(named) == 1:
            return _found(lk, named[0], name, "name")
        if len(named) > 1:
            return gone(lk, f'{len(named)} parts are called "{name}" – the link cannot tell which was meant')
    return gone(lk)


def writable(answer: dict) -> bool:
    """L2b: may a value be written or a thing removed through this answer without asking the user first?"""
    return answer.get("thing") is not None and answer.get("how") in WRITABLE


def says(answer: dict) -> str:
    """The one line a list shows under a link's answer ('' = nothing to say)."""
    if answer.get("thing") is None:
        return answer.get("says", "")
    word = KIND_WORDS.get(answer["thing"].kind, answer["thing"].kind)
    if answer.get("was"):
        return f'The {word} "{answer["was"]}" is now called "{answer["name"]}"'
    if answer.get("how") == "name":
        return f'The {word} "{answer["name"]}" was found by its name only – check it is the one meant'
    return ""
