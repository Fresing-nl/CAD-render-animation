"""Study 0749 – links to things in the project (DESIGN.md section 2). No Blender in this file's top half.

A ``Link`` is plain data: {"kind", "id", "name"[, "in", "field"]}. ``Project`` is the small face the pure code needs
of a project (what things there are); ``things_bpy.SceneProject`` gives it from a real scene, tests may give a fake.
"""
from __future__ import annotations

import uuid

KINDS = ("part", "assembly", "joint", "cylinder", "mechanism", "lead", "animation", "step", "camera", "scene", "pose",
         "group", "label", "function")
KIND_WORDS = {"part": "part", "assembly": "sub-assembly", "joint": "joint", "cylinder": "cylinder",
              "mechanism": "mechanism", "lead": "lead motion", "animation": "animation", "step": "animation step",
              "camera": "camera", "scene": "saved scene", "pose": "pose", "group": "material group", "label": "label",
              "function": "function"}
FOUND, RENAMED, GONE = "found", "renamed", "gone"


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def link(kind: str, id: str, name: str, inside: dict | None = None, field: str = "") -> dict:
    assert kind in KINDS, kind
    out = {"kind": kind, "id": id or "", "name": name}
    if inside:
        out["in"] = inside
    if field:
        out["field"] = field
    return out


def words(lk: dict) -> str:
    """A link as a person reads it, with or without the app: 'joint "Boom"'."""
    s = f'{KIND_WORDS.get(lk.get("kind"), lk.get("kind"))} "{lk.get("name", "")}"'
    if lk.get("in"):
        s += f' in {words(lk["in"])}'
    return s


class Thing:
    """One thing as a project reports it: kind, lasting id ('' = none yet), name, and whatever the caller wants to
    carry (``ref``: the scene's own object – never stored)."""
    __slots__ = ("kind", "id", "name", "ref", "inside")

    def __init__(self, kind, id, name, ref=None, inside=None):
        self.kind, self.id, self.name, self.ref, self.inside = kind, id or "", name, ref, inside


def resolve(things, lk: dict) -> dict:
    """Rule L2: by id, then by name. ``things`` = every Thing of ``lk``'s kind (and, for a step, of its animation).

    -> {"state": found | renamed | gone, "thing": Thing | None, "name": the name to show, "was": old name or '',
        "says": '' or the honest line, "write_id": True when the thing was found by name and should get lk's id,
        "how": "id" | "name" | "" – version 3 (the independent tester, A10 / A12 / C5): a thing found by its NAME only
        may be shown, never written or removed through without a question (rule L2b)}"""
    same = [t for t in things if t.kind == lk["kind"]]
    if lk.get("id"):
        hit = [t for t in same if t.id == lk["id"]]
        if len(hit) >= 1:
            t = hit[0]
            if t.name != lk.get("name", ""):
                return {"state": RENAMED, "thing": t, "name": t.name, "was": lk.get("name", ""), "says": "",
                        "write_id": False, "how": "id"}
            return {"state": FOUND, "thing": t, "name": t.name, "was": "", "says": "", "write_id": False, "how": "id"}
    named = [t for t in same if t.name == lk.get("name", "") and (not t.id or not lk.get("id") or t.id == lk["id"])]
    # a thing that carries ANOTHER id is another thing, even with the same name (a new joint called "Boom" again)
    if len(named) == 1:
        return {"state": FOUND, "thing": named[0], "name": named[0].name, "was": "", "says": "",
                "write_id": bool(lk.get("id")) and not named[0].id, "how": "name" if lk.get("id") else "id"}
    kind = KIND_WORDS.get(lk["kind"], lk["kind"])
    if len(named) > 1:
        says = f'Two {kind}s are called "{lk.get("name", "")}" – the link cannot tell which was meant'
    else:
        says = f'The {kind} "{lk.get("name", "")}" is no longer in the project'
    return {"state": GONE, "thing": None, "name": lk.get("name", ""), "was": "", "says": says, "write_id": False,
            "how": ""}
