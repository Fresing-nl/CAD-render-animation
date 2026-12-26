"""Task 0880b: an invented module's own settings (``blender/module_props.py``) through a project's life, in a program
of its own (the settings stay on the app's classes for as long as the program runs). Started by
``tests/test_module_props.py``::

    python tests/module_props_child.py -- <repo> <work folder> <mode>
    blender -b --factory-startup --python tests/module_props_child.py -- <repo> <work folder> undo

``before``   the app as an earlier version had it: the same settings written in props.py itself -> before.blend
``without``  the app without them -> without.blend; with a second start it opens with.blend (``without2``)
``with``     the module found by name: opens both, sets, saves, opens, copies, updates the model -> with.blend;
             with a second start it opens what ``without2`` saved
``undo``     (a real Blender: as a Python module it keeps no undo stack) with.blend, changes, undo and redo

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import json
import os
import sys
import traceback
import types

REPO, WORK, MODE = sys.argv[sys.argv.index("--") + 1:][:3]
sys.path.insert(0, REPO)

import bpy  # noqa: E402
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty,  # noqa: E402
                       IntProperty, PointerProperty, StringProperty)
from mathutils import Vector  # noqa: E402

from fresing_render.blender import props, registry, units_fields  # noqa: E402

FAILED = []
CALLS = []
CRANE_A, CRANE_B = (os.path.join(REPO, "tests", "data", f"test_crane_{x}.step") for x in "ab")


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


# --- the invented feature ---------------------------------------------------------------------------------------------

class FRTryPoint(bpy.types.PropertyGroup):
    at: FloatVectorProperty(size=3, unit="LENGTH")
    look: EnumProperty(items=[("A", "A", ""), ("B", "B", ""), ("C", "C", "")], default="B")


class FRTryThing(bpy.types.PropertyGroup):
    part: PointerProperty(type=bpy.types.Object)
    points: CollectionProperty(type=FRTryPoint)
    first: PointerProperty(type=FRTryPoint)
    reach: FloatProperty(default=2.0, unit="LENGTH")


def _touched(self, _context):
    CALLS.append("touched")


SCENE = {"try_things": CollectionProperty(type=FRTryThing), "try_one": PointerProperty(type=FRTryThing),
         "try_pace": FloatProperty(name="Pace", default=1.5, unit="LENGTH", description="How far (m)")}
MAKER = {"try_walls": IntProperty(default=4)}
JOINT = {"try_soft": FloatProperty(default=0.25, update=_touched), "try_word": StringProperty(),
         "try_kind": EnumProperty(items=[("X", "X", ""), ("Y", "Y", ""), ("Z", "Z", "")], default="X", update=_touched),
         "try_on": BoolProperty(default=True), "try_dir": FloatVectorProperty(size=3)}
STEP = {"try_push": FloatProperty(default=3.0), "try_say": StringProperty()}

if MODE in ("with", "undo"):
    mod = types.ModuleType("fresing_render.blender.zz_try")
    mod.SCENE_PROPS = {**SCENE, "try_pace": units_fields.shown_in(SCENE["try_pace"], "distance")}
    mod.MAKER_PROPS, mod.JOINT_PROPS, mod.STEP_PROPS = MAKER, JOINT, STEP
    sys.modules[mod.__name__] = mod
    registry.texts()["zz_try"] = "SCENE_PROPS = {}\nMAKER_PROPS = {}\nJOINT_PROPS = {}\nSTEP_PROPS = {}\n"
elif MODE == "before":
    for cls, new in ((props.FRSceneSettings, SCENE), (props.FRMaker, MAKER), (props.FRJoint, JOINT),
                     (props.FRAnimBlock, STEP)):
        cls.__annotations__.update(new)
    k = props.CLASSES.index(props.FRMaterialGroup)
    props.CLASSES = props.CLASSES[:k] + (FRTryPoint, FRTryThing) + props.CLASSES[k:]

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import build, compat, copy, joints, module_props, workspaces  # noqa: E402


def sc():
    return bpy.context.scene


def path(name):
    return os.path.join(WORK, name + ".blend")


def fresh():
    bpy.ops.wm.read_homefile(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    workspaces.switch(sc(), "All functions")
    cover = next(o for o in build.iter_parts(sc()) if o.get(build.PROP_NAME) == "COVER")
    bpy.context.view_layer.update()
    joints.create(sc(), "SLIDE", [cover], cover.matrix_world.translation.copy(), Vector((0, 0, 1)), name="Lift")
    s = sc().fresing
    if not s.animations:
        s.animations.add().name = "Film"
    s.animations[0].blocks.add().kind = "WAIT" if "WAIT" in kinds() else kinds()[0]
    s.props_far, s.sea_depth, s.maker.water_level = 77.0, 33.0, 1.25           # (settings that are there already)


def kinds():
    return [i.identifier for i in props.FRAnimBlock.bl_rna.properties["kind"].enum_items]


def fill():
    """Every new setting away from its default."""
    s = sc().fresing
    for n in range(3):
        t = s.try_things.add()
        t.name, t.reach = f"thing {n}", 5.0 + n
        t.part = next(iter(build.iter_parts(sc())))
        for i in range(2):
            p = t.points.add()
            p.at, p.look = (n, i, 0.5), "AC"[i]
        t.first.look = "C"
    s.try_one.reach, s.try_pace, s.maker.try_walls = 9.0, 12.5, 7
    fill_joint(joints.find(sc(), "Lift"))
    b = s.animations[0].blocks[0]
    b.try_push, b.try_say = 8.0, "wörd"


def fill_joint(j):
    j.try_soft, j.try_word, j.try_kind, j.try_on, j.try_dir = 0.75, "soft", "Z", False, (1.0, 2.0, 3.0)


JOINT_SET = [0.75, "soft", "Z", False, [1.0, 2.0, 3.0]]
JOINT_NEW = [0.25, "", "X", True, [0.0, 0.0, 0.0]]


def joint_state(j):
    return [round(j.try_soft, 5), j.try_word, j.try_kind, j.try_on, list(j.try_dir)]


def state():
    s = sc().fresing

    def thing(t):
        return [t.name, t.part.name if t.part else None, round(t.reach, 5), t.first.look,
                [[list(p.at), p.look] for p in t.points]]
    b = s.animations[0].blocks[0]
    j = joints.find(sc(), "Lift")
    return json.loads(json.dumps(
        {"things": [thing(t) for t in s.try_things], "one": thing(s.try_one), "pace": round(s.try_pace, 5),
         "walls": s.maker.try_walls, "joint": joint_state(j), "step": [b.try_push, b.try_say]}))


def rest():
    """Everything else the project holds, as the format's own summary reads it."""
    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if not str(k).startswith("try_")}
        return [strip(v) for v in x] if isinstance(x, list) else x
    return json.loads(json.dumps(strip(compat.summary()), default=str))


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=path(name))
    with open(path(name) + ".json", "w", encoding="utf-8") as f:
        json.dump({"state": state() if MODE != "without" else None, "rest": rest()}, f)


def open_(name):
    bpy.ops.wm.open_mainfile(filepath=path(name))
    with open(path(name) + ".json", encoding="utf-8") as f:
        return json.load(f)


def undo_steps():
    s = sc().fresing
    bpy.ops.ed.undo_push(message="Ready")
    first = state()
    s.try_things.remove(1)
    s.try_pace = 3.0
    joints.find(sc(), "Lift").try_kind = "Y"
    bpy.ops.ed.undo_push(message="Changed")
    second = state()
    bpy.ops.ed.undo()
    check("undo", state() == first != second, state())
    bpy.ops.ed.redo()
    check("redo", state() == second, state())
    bpy.ops.ed.undo()


def run():
    if MODE == "before":
        fresh()
        fill()
        save("before")
        return
    if MODE == "without":
        if not os.path.exists(path("with")):
            fresh()
            save("without")
            return
        was = open_("with")
        check("an app without the module opens the project", rest() == was["rest"])
        check("… and shows none of its settings", not hasattr(sc().fresing, "try_things"))
        bpy.ops.wm.save_as_mainfile(filepath=path("back"))
        return
    if MODE == "undo":
        open_("with")
        undo_steps()
        return
    if os.path.exists(path("back")):
        bpy.ops.wm.open_mainfile(filepath=path("back"))
        with open(path("with") + ".json", encoding="utf-8") as f:
            was = json.load(f)
        check("saved by an app without the module and back: nothing lost", state() == was["state"], state())
        return
    order = [c.__name__ for c in props.all_classes()]
    check("groups just before the class that holds them",
          order.index("FRTryPoint") + 1 == order.index("FRTryThing") == order.index("FRSceneSettings") - 1)
    check("props.py's own classes keep their order", [c for c in props.all_classes() if c in props.CLASSES]
          == list(props.CLASSES))
    was = open_("before")
    check("the same settings written in props.py read the same", state() == was["state"], state())
    check("… and all others", rest() == was["rest"])
    was = open_("without")
    check("a project from before them: all others the same", rest() == was["rest"])
    check("… the new ones at their defaults", joint_state(joints.find(sc(), "Lift")) == JOINT_NEW
          and len(sc().fresing.try_things) == 0 and sc().fresing.try_pace == 1.5, state())
    fill()
    now, others = state(), rest()
    save("with")
    open_("with")
    check("save and open", state() == now, state())
    check("… all others too", rest() == others)
    f = compat.saved_fields()
    check("the list of saved fields sees them", {"FRSceneSettings.try_things", "FRTryThing.reach", "FRTryPoint.look",
          "FRJoint.try_soft", "FRAnimBlock.try_push", "FRMaker.try_walls"} <= set(f))
    check("… with the module's file", f["FRSceneSettings.try_pace"]["file"] == "blender/zz_try.py"
          and f["FRSceneSettings.props_far"]["file"] == "blender/props.py", f["FRSceneSettings.try_pace"])
    check("… not the shown twins", "FRSceneSettings.try_pace_u" not in f)
    check("the shown twin", abs(sc().fresing.try_pace_u - 12.5) < 1e-5 and
          units_fields.name_of(sc().fresing, "try_pace") == "try_pace_u")

    part = joints.members(joints.find(sc(), "Lift"))[0]
    CALLS.clear()
    top = joints._root(part)
    out = copy.paste(sc(), [top])
    twins = [j for j in sc().fresing.joints if j.name != "Lift"]
    check("a copy's joint has them", len(twins) == 1 and joint_state(twins[0]) == JOINT_SET,
          (out.get("notes"), [joint_state(j) for j in twins]))
    check("… and the original", joint_state(joints.find(sc(), "Lift")) == JOINT_SET)
    check("made again without the settings' own callbacks", not CALLS, CALLS)
    twins[0].try_word = "its own"
    check("the copy's settings are its own", joints.find(sc(), "Lift").try_word == "soft")
    before = state()
    roots = [r.name for r in build.model_roots(sc())]
    for r in roots[:1]:
        assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=r) == {"FINISHED"}
    check("a model update keeps the joint's", joint_state(joints.find(sc(), "Lift")) == JOINT_SET,
          joint_state(joints.find(sc(), "Lift")))
    after = state()
    check("… and the project's, maker's and step's", all(after[k] == before[k] for k in
                                                         ("one", "pace", "walls", "step")), after)
    check("every one of them is in the joint's plain data",
          module_props.joint_values(joints.find(sc(), "Lift")).keys() == JOINT.keys())
    j = joints.find(sc(), "Lift")
    for k in JOINT:
        j.property_unset(k)
    spec = next(x for x in joints.to_specs(sc()) if x["name"] == "Lift")
    check("at their defaults: nothing in the joint's plain data", "module" not in spec, spec.get("module"))

    s = sc().fresing
    src = s.animations[0]
    s.animations_index, src.blocks_index = 0, 0
    bpy.ops.fresing.block_duplicate()
    b = s.animations[0].blocks[1]
    check("a duplicated step has them", (b.try_push, b.try_say) == (8.0, "wörd"), (b.try_push, b.try_say))
    bpy.ops.scene.new(type="FULL_COPY")
    check("a full copy of the scene", state()["things"] and sc().fresing.maker.try_walls == 7)
    fresing_render.unregister()
    fresing_render.register()
    check("the app switched off and on", sc().fresing.maker.try_walls == 7 and len(sc().fresing.try_things) == 3)


try:
    run()
except Exception:  # noqa: BLE001
    traceback.print_exc()
    FAILED.append("stopped")
print(f"DONE {len(FAILED)}", flush=True)
