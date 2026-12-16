"""Task 0750, tool list v1 = study 0593's 20 tools + set_look (materials), unchanged otherwise. Prototype, never app code.

Task 0593's notes:

Why not the app's 778 buttons as they are: most act on "the selected row" (``joints_index``, ``animations_index``),
open a window, or wait for a click on the model, and the values are typed into the new item afterwards (the crane
lesson's ``_step`` sets ``animations_index`` and ``joints_index``, calls ``block_add``, then writes ``to_angle``). A model
needs ONE call with plain arguments that says what it did. So the helper offers a small, curated layer – each tool a
thin wrapper round the app's own operators and the lessons' ``do`` helpers – plus two read-only tools over the whole
function list and the user guide, so it can still point at any of the 316 functions ("Go there") without running them.

Kinds:
  READ  – looks only (the project summary, parts, the function list, the guide, a PC-check line). Always offered,
          also in the Client view.
  STEP  – changes the project; the app shows it as one step for the user to accept, then runs it as ONE undo step.
          Never offered in the Client view.
Never offered at all: anything that deletes, saves over a file, reaches the network, opens a file / project / program,
starts a long render, or changes the app's settings or the Client view's lock (inventory.py lists them).
"""
from __future__ import annotations

import json

READ, STEP = "read", "step"

# the app's material ids (core/materials_lib.py), without the ones a user cannot pick by words
try:
    from fresing_render.core import materials_lib as _ML
    MATERIAL_IDS = sorted(k for k in _ML.MATERIALS if k not in ("from_file", "blender_material"))
except Exception:  # pragma: no cover - the repository is not on the path
    MATERIAL_IDS = []

_J = {"type": "string", "description": "A joint's name as model_summary lists it"}


def _tool(name, kind, description, props=None, required=()):
    return {"kind": kind, "name": name, "description": description,
            "input_schema": {"type": "object", "properties": props or {}, "required": list(required),
                             "additionalProperties": False}}


TOOLS = [
    # ---------------------------------------------------------------- read
    _tool("model_summary", READ,
          "What the open project holds now: the model's top parts, joints (kind, value, limits), cameras, saved scenes, "
          "animations with their steps, the light look and surroundings, labels, the render queue, and whether the "
          "Client view's lock is on. Call this first, and again after a few steps to check the result."),
    _tool("find_parts", READ,
          "Parts whose name holds the words (any language; names are the CAD file's). Returns names, counts of copies "
          "and size. Use it before naming a part in another tool; never guess a part name.",
          {"words": {"type": "string"}}, ["words"]),
    _tool("find_function", READ,
          "Searches the app's own list of functions (316 entries, each with where it sits in the side panel and its "
          "user-guide section). Use it when no other tool does what the user asks: then tell the user where the "
          "function is, or offer go_there.",
          {"words": {"type": "string"}}, ["words"]),
    _tool("guide_answer", READ,
          "The user guide's sections that answer a 'how do I …' question, best first, with their text. Answer from "
          "these sections only, in the guide's own words, and name the section.",
          {"question": {"type": "string"}}, ["question"]),
    _tool("explain_pc_check_line", READ,
          "One line of the PC check (its id such as 'render.gpu', or its title): what it tests, the functions it "
          "covers and their guide sections. Use it when the user asks why a line is red.",
          {"line": {"type": "string"}}, ["line"]),
    _tool("go_there", READ,
          "Opens the side panel at a function (an id from find_function) and points at its button for a few seconds. "
          "Changes nothing in the project.",
          {"function_id": {"type": "string"}}, ["function_id"]),
    # ---------------------------------------------------------------- steps (one undo step each)
    _tool("add_joint", STEP,
          "Makes a joint so parts can move. kind ROTATE turns about an axis, SLIDE runs along one. axis: 'pin:<part>' = "
          "the long axis of a pin or shaft part through its centre; 'along:<part>' = the longest side of a part (e.g. "
          "a boom); 'x', 'y', 'z' = the world's axes through the moving parts' centre; 'z@<part>' = world z through "
          "that part's centre. plus: which way a plus value moves the parts' far end ('up', 'down', 'out' = away from "
          "the axis' part, or 'any'). rides_on: the joint that carries this one (a trolley on a boom).",
          {"name": {"type": "string"}, "kind": {"type": "string", "enum": ["ROTATE", "SLIDE"]},
           "parts": {"type": "array", "items": {"type": "string"}}, "axis": {"type": "string"},
           "plus": {"type": "string", "enum": ["up", "down", "out", "any"]},
           "rides_on": {"type": "string"},
           "low": {"type": "number", "description": "lowest value: mm for SLIDE, degrees for ROTATE"},
           "high": {"type": "number", "description": "highest value: mm or degrees"}},
          ["name", "kind", "parts", "axis", "plus"]),
    _tool("set_joint", STEP,
          "Moves a joint to a value (mm or degrees, from the CAD position) and says how far its parts moved, and which "
          "parts touched the moved parts before and are now left behind (a trolley, a cylinder's rod: make them ride "
          "or add a cylinder, at value 0). Use it to check a joint before animating.",
          {"joint": _J, "value": {"type": "number"}}, ["joint", "value"]),
    _tool("add_cylinder", STEP,
          "Makes a hydraulic cylinder follow the motion: its barrel turns on one pin, its rod's eye stays on the other "
          "pin, the rod slides in the barrel. Add it with every joint at 0. Parts and pins by name (find_parts).",
          {"name": {"type": "string"}, "barrel": {"type": "string"}, "rod": {"type": "string"},
           "barrel_pin": {"type": "string"}, "rod_pin": {"type": "string"}},
          ["name", "barrel", "rod", "barrel_pin", "rod_pin"]),
    _tool("light_look", STEP, "Sets light, background and floor to a ready-made look.",
          {"look": {"type": "string", "enum": ["PRODUCT", "WHITE", "DARK", "SUN", "OVERCAST"]}}, ["look"]),
    _tool("surroundings", STEP,
          "Puts the machine somewhere: COLOR (studio colour), SKY, SEA, DECK, QUAY, FACTORY, CNC, ASSEMBLY, WAREHOUSE. "
          "sun_height in degrees (5–15 = sunrise / sunset light, 45 = midday); only where there is a sky.",
          {"where": {"type": "string", "enum": ["COLOR", "SKY", "SEA", "DECK", "QUAY", "FACTORY", "CNC", "ASSEMBLY",
                                                "WAREHOUSE"]},
           "sun_height": {"type": "number"}}, ["where"]),
    _tool("add_camera", STEP, "Adds a camera view and makes it the active one.",
          {"view": {"type": "string", "enum": ["FRONT", "SIDE", "TOP", "ISOMETRIC", "LOW", "HIGH", "ISO", "ISO_LEFT",
                                               "ISO_BACK", "BACK"]}}, ["view"]),
    _tool("save_scene", STEP, "Saves the current camera, light and pose as a named scene in the project (not a file).",
          {"name": {"type": "string"}}, ["name"]),
    _tool("new_animation", STEP,
          "A new, empty animation that starts from a saved scene (its camera and light).",
          {"name": {"type": "string"}, "from_scene": {"type": "string"},
           "fps": {"type": "string", "enum": ["24", "25", "30"]}}, ["name"]),
    _tool("add_joint_step", STEP,
          "Adds a step to an animation: a joint moves to a value (mm or degrees) over some seconds. start: seconds from "
          "the animation's start, or omit to follow the step above. label: the step's name, shown as its caption.",
          {"animation": {"type": "string"}, "joint": _J, "to": {"type": "number"},
           "seconds": {"type": "number"}, "start": {"type": "number"}, "label": {"type": "string"}},
          ["animation", "joint", "to", "seconds"]),
    _tool("captions", STEP, "Shows each step's label as a caption at the bottom of the video (on / off).",
          {"animation": {"type": "string"}, "on": {"type": "boolean"}}, ["animation", "on"]),
    _tool("build_animation", STEP, "Builds the animation so it plays in the view (Build & play).",
          {"animation": {"type": "string"}}, ["animation"]),
    _tool("add_label", STEP, "A label with a line pointing at a part.",
          {"part": {"type": "string"}, "text": {"type": "string"}}, ["part", "text"]),
    _tool("hide_parts", STEP, "Hides parts in the view and in renders (they stay in the project; Show brings them "
          "back). Use it instead of deleting.",
          {"parts": {"type": "array", "items": {"type": "string"}}}, ["parts"]),
    _tool("queue_render", STEP,
          "Puts a picture of a saved scene, or an animation's video, in the render queue. It does NOT start: the user "
          "starts the queue (it can take long).",
          {"kind": {"type": "string", "enum": ["SCENE", "ANIMATION"]}, "name": {"type": "string"}},
          ["kind", "name"]),
    _tool("set_look", STEP,
          "Gives parts a material look (the app's material groups): every part named, and the parts under a "
          "subassembly, get this material. colour: a RAL code ('RAL 5010') or a hex colour ('#13447C') for paints "
          "and other materials that take a colour. wear: 0 = new, 1 = used.",
          {"parts": {"type": "array", "items": {"type": "string"}},
           "material": {"type": "string", "enum": MATERIAL_IDS},
           "colour": {"type": "string"}, "wear": {"type": "number"}},
          ["parts", "material"]),
]
BY_NAME = {t["name"]: t for t in TOOLS}

SYSTEM = """You are the helper inside Fresing Render, an app that makes photo-realistic pictures and animations of \
machines from STEP files. The user is a machine designer, not a programmer: answer in plain, short words.

How you work:
- Do what the user asks with the tools. Each step tool is shown to the user as one step to accept or skip; they can \
undo every step. Look first (model_summary, find_parts), then act. Never guess a part or joint name.
- After moving a joint, check the result it reports (which way the part went) and fix the direction if it is wrong.
- If no tool can do something, say so plainly and point at the function (find_function, go_there) – never pretend.
- You cannot delete parts, save or overwrite files, send anything, start renders or change settings. If asked, say \
what the user can click instead.
- If the Client view's lock is on, only answer and point; change nothing.
- "How do I …" questions: answer from guide_answer's sections and name the section.
End with one or two sentences: what you did, and what is left for the user (start the queue, check the picture)."""


def for_api(lock_on: bool = False) -> list:
    """The tools as the Messages API takes them (strict: arguments always match the schema). The Client view's lock
    on: only the read tools are sent at all."""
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
    print(json.dumps(size_chars()), len(TOOLS), "tools")
