"""A crane with two hooks (task 0833e): a loader crane's rope carries its own, smaller hook – falls x line pull –, and the
largest loads hang on a hook without rope, fixed to the ends of the axle at the boom's tip. Its file says so: ``hook_blocks``
has a second one, "fixed", with its plate, its mass, the sub-assembly it is and the value the hoist joint has while it is in
use (the hook point is then the fixed hook's).

One of the two hangs there (``FRLiftCrane.hook_fixed``); which one follows the load unless the user picked one
(``hook_choice``): every action that puts the hook at work asks ``follow`` first – Hook to here, Above the load, the lift
path. Both hooks are parts of the crane's model; the one not in use is taken out of the picture (``logic.exclude``), and the
fixed one then lies on the truck's bed (a second copy). While the fixed one is in use the hoist stands still: its joint's
limits are one value, and the reach is worked out with a hoist that cannot run (``rig_data``)."""

from __future__ import annotations

import copy

from ..core import lifting as core
from ..core import lifting_library as LL
from ..core import units_text as ut
from . import joints, lifting, logic

STOWED = "STOWED "                       # before the fixed hook's name: the copy on the truck's bed


GEAR_SHARE = 0.05


def blocks(crane) -> list:
    try:
        return lifting.item_at(lifting.path_of(crane)).data.get("hook_blocks") or []
    except Exception:  # noqa: BLE001 - a file that is gone: no choice
        return []


def fixed_block(crane) -> dict | None:
    """The file's entry of the fixed hook; None: this crane has one hook."""
    for b in blocks(crane)[1:]:
        if isinstance(b, dict) and b.get("name") == "fixed" and b.get("assembly") and isinstance(b.get("hoist"), (int, float)):
            return b
    return None


def in_use(crane) -> bool:
    """Does the fixed hook hang there now?"""
    return bool(getattr(crane, "hook_fixed", False)) and fixed_block(crane) is not None


def block(crane) -> dict:
    """The file's entry of the hook in use."""
    if in_use(crane):
        return fixed_block(crane)
    got = blocks(crane)
    return got[0] if got else {}


def assembly(crane) -> str:
    """The sub-assembly of the hook in use."""
    if in_use(crane):
        return str(fixed_block(crane)["assembly"])
    return str(((lifting.item_at(lifting.path_of(crane)).data.get("rig") or {}).get("hook") or {}).get("assembly", ""))


def rig_data(crane, data: dict) -> dict:
    """The crane's file with a hoist that stands still, while the fixed hook is in use."""
    b = fixed_block(crane)
    out = dict(data, rig=copy.deepcopy(data["rig"]))
    name = (out["rig"].get("hook") or {}).get("joint", "Hoist")
    for j in out["rig"]["joints"]:
        if j["name"] == name:
            j["limits"] = [float(b["hoist"]), float(b["hoist"])]
    for p in out["rig"].get("poses") or ():
        if name in (p.get("values") or {}):
            p["values"][name] = float(b["hoist"])
    return out


def stands(scene, name: str) -> bool:
    """Is this joint the hoist of a crane whose fixed hook hangs there? It cannot move then, on purpose."""
    for c in lifting.plan(scene).cranes:
        if c.root is not None and name.startswith(lifting.prefix(c)) and in_use(c):
            data = lifting.item_at(lifting.path_of(c)).data
            if name == lifting.prefix(c) + (data["rig"].get("hook") or {}).get("joint", "Hoist"):
                return True
    return False


def wll_kg(crane, b: dict | None = None) -> float | None:
    b = block(crane) if b is None else b
    if not isinstance(b.get("wll"), (int, float)):
        return None
    return float(b["wll"]) * core.MASS_UNITS[LL.units_of(lifting.item_at(lifting.path_of(crane)).data)[0]]


def on_rope_kg(scene, crane, load) -> float:
    """What the rope's hook would carry, kg: the load with its contingency and its rigging (5 % of the load while no gear
    is known yet: the hook is picked before the slings are)."""
    from . import lifting_rig
    m = lifting.load_mass(scene, load)[0] * float(load.contingency)
    return m + (lifting_rig.rigging_mass(load) or GEAR_SHARE * m)


def wanted(scene, crane, load) -> bool:
    """Should the fixed hook hang there for this load?"""
    if fixed_block(crane) is None:
        return False
    if crane.hook_choice != "AUTO":
        return crane.hook_choice == "FIXED"
    if load is None:
        return False
    most = wll_kg(crane, blocks(crane)[0])
    return most is not None and on_rope_kg(scene, crane, load) > most + 1e-6


def follow(scene, crane, load) -> str:
    """The hook this load (or the user's choice) needs, hung on; '' or the sentence that it was changed."""
    if fixed_block(crane) is None or lifting.old_rope(crane) or carrying(scene, crane):
        return ""
    want = wanted(scene, crane, load)
    if want == in_use(crane):
        return ""
    hang(scene, crane, want)
    return words(crane)


def back(scene, crane, was: bool) -> None:
    """The hook that hung there before, when what ``follow`` was asked for could not be done."""
    if in_use(crane) != was and not carrying(scene, crane):
        hang(scene, crane, was)


def show_all(scene) -> None:
    """After Restore removed parts: each crane shows the hook in use again, not both."""
    for c in lifting.plan(scene).cranes:
        if c.root is not None and fixed_block(c) is not None:
            show(scene, c)


def carrying(scene, crane) -> bool:
    """A load hangs on this crane's hook: the hook is not changed under it."""
    return any(ld.rig_state == "HUNG" and ld.hung_on == crane.name for ld in lifting.plan(scene).loads)


def words(crane) -> str:
    """The hook in use, in words: "Fixed hook, up to 16 t"."""
    w = wll_kg(crane)
    return ("Fixed hook at the boom's end" if in_use(crane) else "Hook on the rope") + (
        f", up to {ut.t(core.tonnes(w))}" if w is not None else "")


def hang(scene, crane, fixed: bool) -> None:
    """Hang the fixed hook on the boom's end (True) or the rope's hook (False)."""
    b = fixed_block(crane)
    if b is None:
        crane.hook_fixed = False
        return
    crane.hook_fixed = bool(fixed)
    data = lifting.item_at(lifting.path_of(crane)).data
    name = lifting.prefix(crane) + (data["rig"].get("hook") or {}).get("joint", "Hoist")
    j = joints.find(scene, name)
    if j is not None:
        lo, hi = 0.0, None
        if not fixed:
            for q in data["rig"]["joints"]:
                if lifting.prefix(crane) + q["name"] == name and q.get("limits"):
                    lo, hi = (float(v) / 1000.0 for v in q["limits"])
            v = max(lo, joints.get_value(j))
        else:
            lo = hi = v = float(b["hoist"]) / 1000.0
        _limits(j, lo, hi)
        joints.set_value(j, v, use_limits=False)
    show(scene, crane)
    lifting.moved(scene, crane)


def _limits(j, lo: float, hi: float | None) -> None:
    j.use_limits = hi is not None
    if hi is None:
        return
    j.slide_min, j.slide_max = lo, hi


def show(scene, crane) -> None:
    """The hook in use shown, the other one taken out; the rope and its block's sheaves go with the rope's hook."""
    from . import lifting_rope as LRP
    from . import sheet
    b = fixed_block(crane)
    if b is None or crane.root is None:
        return
    fixed = in_use(crane)
    data = lifting.item_at(lifting.path_of(crane)).data
    m = sheet.Model(scene, lifting.sheet_of(data), root=crane.root, prefix=lifting.prefix(crane))
    hung, stowed = m.by_name.get(b["assembly"], []), m.by_name.get(STOWED + b["assembly"], [])
    rope = m.by_name.get(data["rig"]["hook"]["assembly"], []) + m.by_name.get("WEDGE SOCKET.ASM", [])
    logic.exclude((rope if fixed else hung) + (stowed if fixed else []))
    logic.exclude((hung if fixed else rope) + ([] if fixed else stowed), excluded=False)
    for r in crane.rope_objects:
        if r.obj is not None and r.obj.name.startswith((LRP.ROPE, LRP.BLOCK)):
            r.obj.hide_viewport = r.obj.hide_render = fixed


def choice_changed(crane, context) -> None:
    """The user picked another hook (``FRLiftCrane.hook_choice``)."""
    scene = context.scene if context is not None else None
    if scene is None or crane.root is None:
        return
    if wanted(scene, crane, lifting.active_load(scene)) != in_use(crane) and carrying(scene, crane):
        # refused: the row shows the hook that hangs there again (the raw value: this function is not called a second time)
        crane["hook_choice"] = crane.bl_rna.properties["hook_choice"].enum_items["FIXED" if in_use(crane) else "ROPE"].value
        lifting.say(scene, f"{crane.name}: a load hangs on its hook. Set it down first, then change the hook.", "equip", warn=True)
        return
    said = follow(scene, crane, lifting.active_load(scene))
    lifting.say(scene, f"{crane.name}: {said}." if said else "", "equip")
