"""Study 0749 – links on a real scene (DESIGN.md section 2): give ids late, list things, resolve. Branch only.

Calls only the app's own data; changes nothing but the id properties (rule L1).
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from review import things as T  # noqa: E402

FR_ID = "fr_id"                    # the new lasting id (list items and cameras)
JOINT_ID = "fr_joint_id"           # animation.JOINT_ID, on the joint's motion helper
STEP_ID = "fr_step_id"             # core/hand_keys.STEP_ID, on the step
PART_UID = "fr_uid"                # build.PROP_UID
LISTS = {"cylinder": "cylinders", "mechanism": "mechanisms", "lead": "lead_motions", "animation": "animations",
         "scene": "shots", "pose": "poses", "group": "groups", "label": "callouts"}


def _holder(kind: str, ref):
    """(the datablock or list item that carries the id, the property's name)."""
    if kind == "joint":
        return ref.motion, JOINT_ID
    if kind == "step":
        return ref, STEP_ID
    if kind in ("part", "assembly"):
        return ref, PART_UID
    return ref, FR_ID


def id_of(kind: str, ref) -> str:
    h, key = _holder(kind, ref)
    if h is None:
        return ""
    v = h.get(key)
    return v if isinstance(v, str) else ""


def give_id(kind: str, ref, wanted: str = "") -> str:
    """Rule L1: the thing's id, made now when it has none (``wanted``: the id a link already holds for it)."""
    h, key = _holder(kind, ref)
    v = id_of(kind, ref)
    if not v and h is not None and kind not in ("part", "assembly"):
        v = wanted or T.new_id()
        h[key] = v
    return v


def _name(kind: str, ref) -> str:
    if kind in ("part", "assembly"):
        return ref.get("fr_name") or ref.name
    if kind == "label":
        return ref.text
    if kind == "step":
        return ref.name or step_words(ref)
    return ref.name


def step_words(b) -> str:
    return f"{b.kind.title()} {b.joint}".strip() if getattr(b, "joint", "") else b.kind.title()


def things(scene, kind: str, inside=None) -> list:
    """Every thing of ``kind`` in the scene as review.things.Thing (``inside``: the animation item, for steps)."""
    s = scene.fresing
    out = []
    if kind == "joint":
        refs = list(s.joints)
    elif kind == "step":
        anims = [inside] if inside is not None else list(s.animations)
        for a in anims:
            for b in a.blocks:
                out.append(T.Thing("step", id_of("step", b), _name("step", b), b, a))
        return _unique(out)
    elif kind in ("part", "assembly"):
        refs = [o for o in scene.objects if o.get(PART_UID) and
                ((o.type == "MESH") == (kind == "part"))]
    elif kind == "camera":
        refs = [o for o in scene.objects if o.type == "CAMERA"]
    elif kind == "function":
        from fresing_render.core import functions
        return [T.Thing("function", f.id, f.title, f) for f in functions.FUNCTIONS] if hasattr(functions, "FUNCTIONS") \
            else []
    else:
        refs = list(getattr(s, LISTS[kind]))
    out = [T.Thing(kind, id_of(kind, r), _name(kind, r), r) for r in refs]
    return _unique(out)


def _unique(ts: list) -> list:
    """Two things with one id (a copy): the later one counts as having none (it gets its own when next linked)."""
    seen = set()
    for t in ts:
        if t.id and t.id in seen:
            t.id = ""
        elif t.id:
            seen.add(t.id)
    return ts


def link_to(scene, kind: str, ref, inside=None, field: str = "") -> dict:
    """A link to the scene's thing ``ref``; gives it its id (rule L1)."""
    ins = None
    if kind == "step":
        if inside is None:
            inside = next(a for a in scene.fresing.animations if any(b == ref for b in a.blocks))
        ins = T.link("animation", give_id("animation", inside), inside.name)
    return T.link(kind, give_id(kind, ref), _name(kind, ref), ins, field)


def resolve(scene, lk: dict) -> dict:
    """Rule L2 on the scene (review.things.resolve); writes the id back when the thing was found by name."""
    inside = None
    if lk["kind"] == "step" and lk.get("in"):
        r = resolve(scene, lk["in"])
        if r["thing"] is None:
            return {"state": T.GONE, "thing": None, "name": lk.get("name", ""), "was": "",
                    "says": r["says"], "write_id": False, "how": ""}
        inside = r["thing"].ref
    r = T.resolve(things(scene, lk["kind"], inside), lk)
    if r["write_id"] and r["thing"] is not None:
        give_id(lk["kind"], r["thing"].ref, wanted=lk["id"])
    return r


# ---------------------------------------------------------------------------------------------------------------------
# Version 3 (the independent tester: B10, C5, and half of A10): a model update makes a joint's and a cylinder's id new,
# and every later look by a remembered NAME can then land on another thing. The repair belongs in the app's own update
# (proposed task RV0: the joint's spec carries its id). Here it is EMULATED from outside, so the study can prove what
# that change gives: the app's ``reimport.update_model`` is wrapped – the ids are read by name right before the update
# (the names at that moment are the truth) and written back onto the same-named things right after it.
CARRIED = ("joint", "cylinder", "mechanism", "lead")


def _ids_now(scene) -> dict:
    out = {}
    for kind in CARRIED:
        for t in things(scene, kind):
            if t.id:
                out[(kind, t.name)] = t.id
    return out


def _write_ids(scene, ids: dict) -> int:
    n = 0
    for kind in CARRIED:
        ts = things(scene, kind)
        used = {t.id for t in ts if t.id}
        for t in ts:
            want = ids.get((kind, t.name))
            if want and not t.id and want not in used:
                give_id(kind, t.ref, wanted=want)
                used.add(want)
                n += 1
    return n


def install_carry() -> None:
    """Wrap the app's model update once (prototype only – no file of the app is changed)."""
    from fresing_render.blender import reimport
    if getattr(reimport.update_model, "fr_0749_carry", False):
        return
    inner = reimport.update_model

    def update_model(context, old_root, cache_dir, copies=True):
        ids = _ids_now(context.scene)
        try:
            return inner(context, old_root, cache_dir, copies)
        finally:
            _write_ids(context.scene, ids)

    update_model.fr_0749_carry = True
    update_model.fr_0749_inner = inner
    reimport.update_model = update_model


def remove_carry() -> None:
    """Take the wrapper off again (to measure what the app does today)."""
    from fresing_render.blender import reimport
    inner = getattr(reimport.update_model, "fr_0749_inner", None)
    if inner is not None:
        reimport.update_model = inner


try:
    install_carry()
except ImportError:                 # no Blender: the plain-Python tests
    pass
