"""PROTOTYPE (prep P0639, branch ``prep/0639-workshop-crane`` – never merged): the one-click background "Workshop with
overhead crane" (5 Scene & Render > Background & surroundings).

**One hall, not two** (owner's pick 0570, 10 Dec): the background writes a **maker workshop** – the same settings text,
objects, looks (0621), doors (0622) and runway crane (0623, prototype ``maker_cranes``) as the Surroundings maker's
Workshop tab – sized round the machine by ``core/bg_workshop.plan``. So the user can open the maker and change it.
What only the background adds – the contents (welding bays, racks, steel, bottles, benches) and the yard outside the
open door – lies in the background's own collection (``surroundings.COLLECTION``) as role "contents" / "floor", rebuilt
from the choice like every other background.

* ``build(scene, s, root, col, lo, hi)`` – from ``surroundings._build`` for this kind;
* ``clear(scene)`` – from ``surroundings.clear``: a background workshop the user did not change goes with the
  background; one he changed in the maker stays (``core.bg_workshop.touched``);
* the **camera's side**: the workshop's objects get the halls' cut-away keys (``fr_cut_c`` / ``fr_cut_r``), and every
  maker look ends in the node group "FR cut-away" (``maker_looks.OUTPUT``, opt-in per object: an object without the
  keys is never cut) – a camera outside the hall sees the machine through the wall in front of it.
"""

from __future__ import annotations

import time

import bpy
from mathutils import Vector

from ..core import bg_workshop as core
from ..core import workshop as W

KIND = "WORKSHOP_CRANE"
GROUP = "FR cut-away"
TIMES: dict = {}
SAID: dict = {"line": ""}


# ---------------------------------------------------------------------------------------------- the cut-away group

def cut_group():
    """The halls' cut-away (``surroundings._cutaway``) as one shader node group: 1 where the camera must not see the
    surface. Made once."""
    g = bpy.data.node_groups.get(GROUP)
    if g is not None:
        return g
    from . import surroundings as SB
    g = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    g.interface.new_socket("Cut", in_out="OUTPUT", socket_type="NodeSocketFloat")
    t = SB._NT(None, g)
    cut = SB._cutaway(t)
    out = t.node("NodeGroupOutput")
    t.link(cut, out.inputs[0])
    return g


def _with_cut(t, shader):
    """``maker_looks.OUTPUT`` hook: the look mixed to transparent where the cut-away says so."""
    node = t.n("ShaderNodeGroup")
    node.node_tree = cut_group()
    tr = t.n("ShaderNodeBsdfTransparent").outputs[0]
    return t.mix_shader(node.outputs[0], shader, tr)


def _hook() -> None:
    from . import maker_looks as ML
    out = getattr(ML, "OUTPUT", None)
    if out is not None and _with_cut not in out:
        out.append(_with_cut)
    from . import maker_cranes
    maker_cranes.register()


# ------------------------------------------------------------------------------------------------------- the build

def _cut_keys(obs, centre_world, radius: float) -> None:
    for ob in obs:
        if ob.type not in ("MESH", "CURVE"):
            continue
        if str(ob.get("fr_ws_part", "")).startswith("floor") or ob.get("fr_env") == "floor":
            continue                                    # (a floor is never cut: the machine stands on it)
        ob["fr_cut_c"] = tuple(c - v for c, v in zip(centre_world, ob.matrix_world.translation))
        ob["fr_cut_r"] = radius


def _workshop_objects(scene) -> list:
    from . import maker_workshop as MW
    from . import maker_doors as MD
    out = list(MW.objects(scene).values())
    col = MD.collection(scene, make=False)
    if col is not None:
        out += list(col.all_objects)
    return out


def _crane_root(scene):
    from . import maker_cranes
    return next(iter(maker_cranes.roots(scene).values()), None)


def build(scene, s, root, col, lo, hi) -> dict:
    """Make the background round the machine (box ``lo`` … ``hi``, world). Returns the plan's numbers."""
    from . import maker_workshop as MW
    from . import maker_doors as MD
    from . import surroundings as SB
    from . import workshop_crane as WC
    _hook()
    t0 = time.perf_counter()
    have = MW.get(scene)
    state = core.touched(have) if have is not None else None
    plan = core.plan(lo, hi, {})
    if have is not None and state is not False and state is not None:
        SAID["line"] = "Your workshop was changed in the Surroundings maker: it stays as you made it."
        made = False
    elif have is not None and state is None:
        SAID["line"] = "The Surroundings maker's workshop stays: the background adds its contents."
        made = False
    else:
        MW.state(scene).detail = "FULL"
        MW.new_from(scene, plan.ws)
        made = True
        SAID["line"] = ""
    t1 = time.perf_counter()
    # the open end door (0622's joint at its upper limit)
    door = next((o for o in MW.get(scene).openings if o.kind == "roller" and o.wall == "wDA"), None)
    if door is not None:
        j = MD.joint(scene, door.id)
        if j is not None:
            from . import joints
            joints.set_value(j, joints.limits(j)[1])                 # (a roller door: its curtain fully up)
    # the crane's lead motion: from the load bay inside the open door to over the machine
    croot = _crane_root(scene)
    lm = None
    if croot is not None and made:
        bpy.context.view_layer.update()
        lm = WC.lift_and_move(scene, croot, Vector(plan.pick), Vector(plan.place))
        lm.position = 0.0
    t2 = time.perf_counter()
    # the contents and the yard: the background's own objects (rebuilt with it)
    made_obs = []
    if plan.contents:
        made_obs.append(SB._shapes_object("FR Workshop: contents", "contents", plan.contents, col, root))
    made_obs.append(SB._shapes_object("FR Workshop: yard", "floor", plan.yard, col, root))
    # the cut-away: the machine's middle and its size, as the halls have it
    centre = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    radius = (Vector(hi) - Vector(lo)).length / 2
    bpy.context.view_layer.update()
    _cut_keys(_workshop_objects(scene) + made_obs, centre, radius)
    if croot is not None:
        _cut_keys([ob for c in croot.users_collection for ob in c.objects], centre, radius)
    root["fr_ws_made"] = made
    TIMES.clear()
    TIMES.update(workshop=t1 - t0, crane_and_motion=t2 - t1, contents=time.perf_counter() - t2,
                 hall=plan.hall, capacity_t=plan.capacity_t, notes=plan.notes)
    return {"plan": plan, "lead_motion": lm, "crane": croot}


def clear(scene) -> bool:
    """The background's workshop goes with it when the user did not change it in the maker. True when it went."""
    from . import maker_workshop as MW
    from . import maker_cranes
    from . import workshop_crane as WC
    ws = MW.get(scene)
    if ws is None or core.touched(ws) is not False:
        return False
    for r in list(maker_cranes.roots(scene).values()):
        WC.remove(scene, r)
    MW.remove(scene)
    return True
