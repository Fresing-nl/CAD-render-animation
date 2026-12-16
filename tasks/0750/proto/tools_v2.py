"""Task 0750 part 2: tool list v2 = v1 after ONE round of changes from the mistakes of round 1 (prototype, never app
code). Same 21 tools + add_parts_to_joint; the changed behaviour is in helper.py behind ``v2()``.

What changed and why (round-1 mistake -> change):
  1. "out" for a slide judged from the middle of the part it runs along (the trolley went 984 mm towards the pin):
     plus 'out' without rides_on now finds the joint that holds that part, or refuses with a sentence; new plus
     'toward:<part>' says the end by a part that sits there.
  2. find_parts('bolt') found nothing (the names are ISO 4017 / ISO 4762 …): it now also finds fasteners by kind
     (bolt / screw / nut / washer, in English, Dutch and German).
  3. queue_render took an animation that was never built (the video would show nothing moving): it builds it first.
  4. A joint step past the joint's limits (80° when the cylinder stops the boom at 37.6°) was taken silently: the step
     is refused with the limits; set_joint says where it stopped; model_summary lists every joint's limits.
  5. light_look silently changed the surroundings and the sun height that surroundings had set: it says what else it
     changed, and its text says to call it first.
  6. set_joint's left_behind list was read past: it now comes with a 'fix' sentence, and add_parts_to_joint exists.
  7. 'z@<part>' was read as "about that part" for the wrong part: the axis text says plainly which centre is used.
  8. The instructions say the order of a clip and that a step tool's result is final once accepted.
"""
from __future__ import annotations

import copy
import json

import tools_v1 as V1

VERSION = 2
READ, STEP = V1.READ, V1.STEP
MATERIAL_IDS = V1.MATERIAL_IDS
_tool = V1._tool
_J = V1._J

TOOLS = copy.deepcopy(V1.TOOLS)
BY_NAME = {t["name"]: t for t in TOOLS}


def _desc(name, text):
    BY_NAME[name]["description"] = text


_desc("model_summary",
      "What the open project holds now: the model's top parts, joints (kind, value, limits), cameras, saved scenes, "
      "animations with their steps, the light look and surroundings, labels, the render queue, and whether the "
      "Client view's lock is on. Call this first, and again after a few steps to check the result.")
_desc("find_parts",
      "Parts whose name holds the words (any language; names are the CAD file's), and fasteners by kind: 'bolt', "
      "'screw', 'nut', 'washer' (also bout / schroef / moer, Schraube / Mutter) find the standard parts such as "
      "'ISO 4017 M30 x 120'. Returns names, counts of copies and size. Use it before naming a part in another tool; "
      "never guess a part name.")
_desc("add_joint",
      "Makes a joint so parts can move. kind ROTATE turns about an axis, SLIDE runs along one.\n"
      "axis: 'pin:<part>' = the long axis of that pin or shaft part, through the pin's centre; 'along:<part>' = the "
      "longest side of that part (e.g. a boom), through the moving parts' centre; 'x', 'y', 'z' = the world's axes "
      "through the moving parts' own centre (a carousel turning about its own middle: axis 'z'); 'z@<part>' = world "
      "z through THAT part's centre (only when the moving parts turn about another part).\n"
      "plus: which way a plus value moves the parts' far end: 'up', 'down', 'out' (a slide: away from where the part "
      "it runs along is held – needs that part's own joint, or rides_on), 'toward:<part>' (a slide: towards a part "
      "that sits at that end, found with find_parts), or 'any'. Check the result with "
      "set_joint.\n"
      "rides_on: the joint that carries this one (a trolley on a boom). low / high: the limits.")
BY_NAME["add_joint"]["input_schema"]["properties"]["plus"] = {
    "type": "string", "description": "'up', 'down', 'out', 'toward:<part name>' or 'any'"}
_desc("set_joint",
      "Moves a joint to a value (mm or degrees, from the CAD position) and says how far its parts moved, where it "
      "stopped if the value is past the joint's limits, and which parts touched the moved parts before and are now "
      "left behind (with what to do about them). Use it to check a joint before animating, and put it back to 0 "
      "after.")
_desc("add_joint_step",
      "Adds a step to an animation: a joint moves to a value (mm or degrees) over some seconds. A value past the "
      "joint's limits is refused (say so to the user). start: seconds from the animation's start, or omit to follow "
      "the step above. label: the step's name, shown as its caption.")
_desc("light_look",
      "Sets light, background and floor to a ready-made look. SUN and OVERCAST also set the surroundings to sky "
      "(the sea stays) and SUN the sun height: call it BEFORE surroundings, and read what else it changed.")
_desc("queue_render",
      "Puts a picture of a saved scene, or an animation's video, in the render queue (an animation is built first "
      "if needed). It does NOT start: the user starts the queue (it can take long).")
TOOLS.insert([t["name"] for t in TOOLS].index("add_cylinder"), _tool(
    "add_parts_to_joint", STEP,
    "Adds parts to an existing joint so they move with it (a rail or a motor that set_joint left behind). The joint "
    "must be at 0.",
    {"joint": _J, "parts": {"type": "array", "items": {"type": "string"}}}, ["joint", "parts"]))
BY_NAME = {t["name"]: t for t in TOOLS}

SYSTEM = V1.SYSTEM.replace(
    "- After moving a joint, check the result it reports (which way the part went) and fix the direction if it is "
    "wrong.",
    "- After making a joint, check it with set_joint: which way the parts went, and left_behind (empty = fine; else "
    "fix it as its 'fix' says before going on). Put it back to 0.\n"
    "- A clip: new_animation, add_joint_step for each motion, captions if asked, build_animation; queue_render only "
    "if the user asks for the video.\n"
    "- A step tool's result is final: the user has already accepted it.")
assert SYSTEM != V1.SYSTEM


def for_api(lock_on: bool = False) -> list:
    out = []
    for t in TOOLS:
        if lock_on and t["kind"] != READ:
            continue
        out.append({"name": t["name"], "description": t["description"], "input_schema": t["input_schema"],
                    "strict": True})
    return out


def size_chars() -> dict:
    return {"system": len(SYSTEM), "tools": len(json.dumps(for_api())),
            "tools_locked": len(json.dumps(for_api(lock_on=True)))}


if __name__ == "__main__":
    print(json.dumps(size_chars()), len(TOOLS), "tools", json.dumps(V1.size_chars()), "v1")
