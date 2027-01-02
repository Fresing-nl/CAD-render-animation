"""The helper's tool layer (task 0774; study 0593's A1 in study 0749's shape, from study 0750's tool list v2).

ONE list of checked actions that the user's own AI app (through MCP, tasks 0781 / 0782), later a key, and the app's own
buttons can all use. Plain Python: no Blender, no network, no saved data. ``tasks/0774/TOOLS.md`` lists every tool in
one line.

What a tool is: a name, a description (the words the model reads – they steer it strongly, study 0750 section 3), an
input schema (strict: unknown or missing arguments, NaN, infinity and control characters are refused here, whatever
the client checked), its kind and the project AI level it needs:

  READ    – looks only; answered at once. Also in the Client view.
  TRY     – a test move (``set_joint``): the joint moves, the app measures, the joint goes back before the answer. No
            record (0749 section 9: "a proposal for a pose is never a record"). Not in the Client view.
  CHANGE  – changes the project, but never by itself: it hands over **proposals** (``propose(run, [proposal, …])``)
            and answers ``{"card": …, "state": "waiting for the user"}``. The app (0776 / 0780) fills ``before``,
            ``parts``, ``checks`` and the ids, shows the card, and applies it at Accept (or by the run's level).

A proposal holds exactly what 0749 section 9 names: ``title`` (plain words, with the unit), ``thing`` (by name),
``field`` (the app's own name of the value; "" for a make), ``value`` (in the app's own units – radians, metres,
seconds; for a make the thing's plain description, a dict with ``"make"``), ``why`` (one line).

The project is read through ``Project`` (0780 gives the real one, the tests a fake); the proposals go to a
``ProposalSink`` (0780 plugs in the review list; ``MemorySink`` here for the tests). ``Session.call`` is the one door:
it asks the gate (``allowed``: the project's AI level and the Client view), checks the arguments, runs the tool.
"""
from __future__ import annotations

import math
import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

from . import fasteners

VERSION = 1   # of this tool list (study 0750's "v2" + four fixes + 0749's tools)

# ------------------------------------------------------------------------------------------------ kinds and levels
READ, TRY, CHANGE = "read", "try", "change"

NO_AI, TEXT, PICTURES = "no_ai", "text", "pictures"           # the project's AI level (owner's pick 2)
AI_LEVELS = (NO_AI, TEXT, PICTURES)
AI_LEVEL_WORDS = {NO_AI: "No AI", TEXT: "Text only", PICTURES: "Text and pictures"}

EVERY_STEP, STOPS_IN_DOUBT = "each_step", "stop_at_doubt"     # a run's level (owner's pick 7; 0749 section 3 A6)


@dataclass(frozen=True)
class RunLevel:
    key: str
    words: str
    explain: str


RUN_LEVELS = {
    EVERY_STEP: RunLevel(EVERY_STEP, "Every step",
                         "Every change waits on its card for Accept (Accept all takes a plan you have seen)."),
    STOPS_IN_DOUBT: RunLevel(STOPS_IN_DOUBT, "Stops when in doubt",
                             "A change whose checks all say fine is applied by itself; the run stops at the first one "
                             "in doubt and waits for you."),
}

# 0749 section 3 A6: what "in doubt" means; and what always waits, whatever the level.
IN_DOUBT = (
    "a check says something about it",
    "it has two candidates to choose from",
    "the value it changes is the user's own (typed after a helper wrote it)",
)
ALWAYS_ASK = (
    "it makes or removes a thing others hang on",
    "it removes anything",
    "it writes or sends a file",
    "it reaches outside the project",
)


def waits(level: str, *, checks_say_something: bool = False, choose: bool = False, users_value: bool = False,
          always_ask: bool = False) -> tuple[bool, str]:
    """(does this card wait for the user, why in words) – the card's rule at a run's level (0749 3 A6)."""
    if level not in RUN_LEVELS:
        raise ValueError(f"unknown run level {level!r}")
    if always_ask:
        return True, "always asks: " + "; ".join(ALWAYS_ASK)
    if level == EVERY_STEP:
        return True, "Every step: waits for Accept"
    for flag, words in zip((checks_say_something, choose, users_value), IN_DOUBT):
        if flag:
            return True, "in doubt: " + words
    return False, "all checks fine: applied by itself"


# ------------------------------------------------------------------------------------------------ the tools
@dataclass(frozen=True)
class Tool:
    name: str
    kind: str                 # READ / TRY / CHANGE
    level: str                # TEXT or PICTURES: the lowest project AI level that may use it
    description: str
    props: dict = field(default_factory=dict)
    required: tuple = ()

    @property
    def schema(self) -> dict:
        return {"type": "object", "properties": self.props, "required": list(self.required),
                "additionalProperties": False}

    def for_client(self) -> dict:
        """The tool as an MCP ``tools/list`` entry (also the Messages API's shape, with ``input_schema``)."""
        return {"name": self.name, "description": self.description, "inputSchema": self.schema}


_S = {"type": "string"}
_N = {"type": "number"}
_NAMES = {"type": "array", "items": {"type": "string"}}
_JOINT = {"type": "string", "description": "A joint's name as model_summary lists it"}
_LOOKS = ("PRODUCT", "WHITE", "DARK", "SUN", "OVERCAST")
_WHERE = ("COLOR", "SKY", "SEA", "DECK", "QUAY", "FACTORY", "CNC", "ASSEMBLY", "WAREHOUSE", "SHOWROOM")
_VIEWS = ("FRONT", "SIDE", "TOP", "ISOMETRIC", "LOW", "HIGH", "ISO", "ISO_LEFT", "ISO_BACK", "BACK")
_CHANGE_STATES = ("all", "waiting", "applied", "changed", "taken_back", "skipped")
_NOTE_STATES = ("all", "open", "to_fix", "later", "ignored", "being_fixed", "fixed", "closed")


def _materials() -> list:
    from . import materials_lib
    return sorted(k for k in materials_lib.MATERIALS if k not in ("from_file", "blender_material"))


def _t(name, kind, description, props=None, required=(), level=TEXT):
    return Tool(name, kind, level, description, props or {}, tuple(required))


TOOLS = (
    # ---------------------------------------------------------------- read
    _t("model_summary", READ,
       "What the open project holds now: the model's top parts, joints (kind, value, limits), cameras, saved scenes, "
       "animations with their steps, the light look and surroundings, labels, the render queue, and whether the "
       "Client view's lock is on. Call this first, and again after a few steps to check the result."),
    _t("find_parts", READ,
       "Parts whose name holds the words (any language; names are the CAD file's), and fasteners by kind: 'bolt', "
       "'screw', 'nut', 'washer' (also bout / schroef / moer, Schraube / Mutter) find the standard parts such as "
       "'ISO 4017 M30 x 120'. Returns names, counts of copies, what each sits in, and size. Use it before naming a "
       "part in another tool; never guess a part name.",
       {"words": _S}, ["words"]),
    _t("find_function", READ,
       "Searches the app's own list of functions (each with where it sits in the side panel and its user-guide "
       "section). Use it when no other tool does what the user asks: then tell the user where the function is, or "
       "offer go_there.",
       {"words": _S}, ["words"]),
    _t("guide_answer", READ,
       "The user guide's sections that answer a 'how do I …' question, best first, with their text. Answer from these "
       "sections only, in the guide's own words, and name the section.",
       {"question": _S}, ["question"]),
    _t("explain_pc_check_line", READ,
       "One line of the PC check (its id such as 'render.gpu', or its title): what it tests, the functions it covers "
       "and their guide sections. Use it when the user asks why a line is red.",
       {"line": _S}, ["line"]),
    _t("go_there", READ,
       "Opens the side panel at a function (an id from find_function) and points at its button for a few seconds. "
       "Changes nothing in the project.",
       {"function_id": _S}, ["function_id"]),
    _t("list_changes", READ,
       "The review list: the changes helpers made or proposed in this project, newest first, each with its title, "
       "its state (waiting, applied, changed by the user, taken back, skipped) and, when it waits, what it asks.",
       {"state": {"type": "string", "enum": list(_CHANGE_STATES)}}, ["state"]),
    _t("list_notes", READ,
       "Notes on the model or the film (by the user, a colleague, a rule of the app): their text, writer, state and "
       "what they point at, in words.",
       {"state": {"type": "string", "enum": list(_NOTE_STATES)}}, ["state"]),
    _t("note", READ,
       "One note: its text, its links with their values now, and its moment in words (the step and how far into it).",
       {"id": _S}, ["id"]),
    _t("card_state", READ,
       "What became of a card a changing tool handed over: 'waiting for the user', 'accepted' (with the values the "
       "project now holds and what its checks said), 'changed by the user', 'skipped'.",
       {"card": _S}, ["card"]),
    _t("view_picture", READ,
       "A small picture of the 3D view, or of a camera's view when camera is given – to check a result by eye.",
       {"camera": _S}, level=PICTURES),
    _t("film_still", READ,
       "A small still of an animation at a moment (seconds from its start), as it plays after Build.",
       {"animation": _S, "seconds": _N}, ["animation", "seconds"], level=PICTURES),
    # ---------------------------------------------------------------- a test move
    _t("set_joint", TRY,
       "A test move: moves a joint to a value (mm or degrees, from the CAD position), measures and puts it back. Says "
       "how far its parts moved, where it stopped if the value is past the joint's limits, which parts touched the "
       "moved parts before and are now left behind (with what to do about each), and when the moving parts leave the "
       "part they slide along. Use it to check a joint before animating.",
       {"joint": _JOINT, "value": _N}, ["joint", "value"]),
    # ---------------------------------------------------------------- changes (each one card)
    _t("add_joint", CHANGE,
       "Makes a joint so parts can move. kind ROTATE turns about an axis, SLIDE runs along one.\n"
       "axis: 'pin:<part>' = the long axis of that pin or shaft part, through the pin's centre; 'along:<part>' = the "
       "longest side of that part (e.g. a boom), through the moving parts' centre; 'x', 'y', 'z' = the world's axes "
       "through the moving parts' own centre (a carousel turning about its own middle: axis 'z'); 'z@<part>' = world z "
       "through THAT part's centre (only when the moving parts turn about another part).\n"
       "plus: which way a plus value moves the parts' far end: 'up', 'down', 'out' (a slide: away from where the part "
       "it runs along is held – needs that part's own joint, or rides_on), 'away:<part>' (a slide: away from a part at "
       "the other end, e.g. away:BOOM.PIN), 'toward:<part>' (towards a part that sits at that end), or 'any'.\n"
       "rides_on: the joint that carries this one (a trolley on a boom). low / high: the limits (mm or degrees). "
       "Check the result with set_joint.",
       {"name": _S, "kind": {"type": "string", "enum": ["ROTATE", "SLIDE"]}, "parts": _NAMES, "axis": _S,
        "plus": {"type": "string", "description": "'up', 'down', 'out', 'away:<part>', 'toward:<part>' or 'any'"},
        "rides_on": _S, "low": {"type": "number", "description": "lowest value: mm for SLIDE, degrees for ROTATE"},
        "high": {"type": "number", "description": "highest value: mm or degrees"}},
       ["name", "kind", "parts", "axis", "plus"]),
    _t("add_parts_to_joint", CHANGE,
       "Adds parts to an existing joint so they move with it (a rail or a motor that set_joint left behind). Not for a "
       "cylinder's barrel or rod (add_cylinder) or a sub-assembly that moves on its own (its own joint, rides_on).",
       {"joint": _JOINT, "parts": _NAMES}, ["joint", "parts"]),
    _t("add_cylinder", CHANGE,
       "Makes a hydraulic cylinder follow the motion: its barrel turns on one pin, its rod's eye stays on the other "
       "pin, the rod slides in the barrel. The arm it drives then stops where the rod is fully in or out – the tighter "
       "of that and the stops the user set is kept, and the answer says which. Parts and pins by name (find_parts).",
       {"name": _S, "barrel": _S, "rod": _S, "barrel_pin": _S, "rod_pin": _S},
       ["name", "barrel", "rod", "barrel_pin", "rod_pin"]),
    _t("light_look", CHANGE,
       "Sets light, background and floor to a ready-made look. SUN and OVERCAST also set the surroundings to sky (the "
       "sea stays) and SUN the sun height: call it BEFORE surroundings.",
       {"look": {"type": "string", "enum": list(_LOOKS)}}, ["look"]),
    _t("surroundings", CHANGE,
       "Puts the machine somewhere: COLOR (studio colour), SKY, SEA, DECK, QUAY, FACTORY, CNC, ASSEMBLY, WAREHOUSE, "
       "SHOWROOM (an exhibition stand in the company's colours). "
       "sun_height in degrees (5–15 = sunrise / sunset light, 45 = midday); only where there is a sky.",
       {"where": {"type": "string", "enum": list(_WHERE)}, "sun_height": _N}, ["where"]),
    _t("add_camera", CHANGE, "Adds a camera view and makes it the active one.",
       {"view": {"type": "string", "enum": list(_VIEWS)}}, ["view"]),
    _t("save_scene", CHANGE, "Saves the current camera, light and pose as a named scene in the project (not a file).",
       {"name": _S}, ["name"]),
    _t("new_animation", CHANGE, "A new, empty animation that starts from a saved scene (its camera and light).",
       {"name": _S, "from_scene": _S, "fps": {"type": "string", "enum": ["24", "25", "30"]}}, ["name"]),
    _t("add_joint_step", CHANGE,
       "Adds a step to an animation: a joint moves to a value (mm or degrees) over some seconds. A value past the "
       "joint's limits is refused (say so to the user). start: seconds from the animation's start, or omit to follow "
       "the step above. label: the step's name, shown as its caption.",
       {"animation": _S, "joint": _JOINT, "to": _N, "seconds": _N, "start": _N, "label": _S},
       ["animation", "joint", "to", "seconds"]),
    _t("captions", CHANGE, "Shows each step's label as a caption at the bottom of the video (on / off).",
       {"animation": _S, "on": {"type": "boolean"}}, ["animation", "on"]),
    _t("build_animation", CHANGE, "Builds the animation so it plays in the view (Build & play).",
       {"animation": _S}, ["animation"]),
    _t("add_label", CHANGE, "A label with a line pointing at a part.", {"part": _S, "text": _S}, ["part", "text"]),
    _t("hide_parts", CHANGE,
       "Hides parts in the view and in renders (they stay in the project; Show brings them back). Use it instead of "
       "deleting.",
       {"parts": _NAMES}, ["parts"]),
    _t("queue_render", CHANGE,
       "Puts a picture of a saved scene, or an animation's video, in the render queue (an animation is built first if "
       "needed). It does NOT start: the user starts the queue (it can take long).",
       {"kind": {"type": "string", "enum": ["SCENE", "ANIMATION"]}, "name": _S}, ["kind", "name"]),
    _t("set_look", CHANGE,
       "Gives parts a material look (the app's material groups): every part named, and the parts under a "
       "sub-assembly, get this material. colour: a RAL code ('RAL 5010') or a hex colour ('#13447C') for paints and "
       "other materials that take a colour. wear: 0 = new, 1 = used.",
       {"parts": _NAMES, "material": {"type": "string", "enum": "materials"}, "colour": _S, "wear": _N},
       ["parts", "material"]),
    _t("propose_fix", CHANGE,
       "Proposes changes that answer a note: each record names a thing, the app's field of it, the new value (in mm, "
       "degrees or seconds as the field shows) and why. The user accepts them on the card.",
       {"note": _S, "records": {"type": "array", "items": {
           "type": "object", "properties": {"thing": _S, "field": _S, "value": {"type": ["number", "string", "boolean"]},
                                            "unit": {"type": "string", "enum": ["mm", "deg", "s", "%", ""]},
                                            "why": _S},
           "required": ["thing", "field", "value"], "additionalProperties": False}}},
       ["note", "records"]),
    _t("answer_note", CHANGE,
       "Proposes an answer to a note – fix, later or ignore (with a reason in a few words) – for the person to give. "
       "A helper never answers a note itself.",
       {"note": _S, "what": {"type": "string", "enum": ["fix", "later", "ignore"]},
        "who": {"type": "string", "enum": ["me", "colleague", "ai", ""]}, "reason": _S},
       ["note", "what"]),
)


def _fill_enums():
    for t in TOOLS:
        for p in t.props.values():
            if p.get("enum") == "materials":
                p["enum"] = _materials()


_fill_enums()
BY_NAME = {t.name: t for t in TOOLS}


def family(name: str):
    """A further set of tools in this form, in a module of its own: ``"world"`` = ``core/world_tools.py`` (task 1021a)."""
    from importlib import import_module
    return import_module({"world": ".world_tools"}[name], __package__)


SYSTEM = """You are the helper inside Fresing Render, an app that makes photo-realistic pictures and animations of \
machines from STEP files. The user is a machine designer, not a programmer: answer in plain, short words.

How you work:
- Do what the user asks with the tools. A changing tool hands the user a card to accept; nothing changes before \
that. Look first (model_summary, find_parts), then act. Never guess a part or joint name.
- After making a joint, check it with set_joint: which way the parts went, left_behind (empty = fine; else do what its \
'fix' says for each part, and tell the user what you added) and whether the parts left the part they slide along.
- A clip: new_animation, add_joint_step for each motion, captions if asked, build_animation; queue_render only if the \
user asks for the video.
- If no tool can do something, say so plainly and point at the function (find_function, go_there) – never pretend.
- You cannot delete parts, save or overwrite files, send anything, start renders or change settings. If asked, say \
what the user can click instead.
- If the Client view's lock is on, only answer and point; change nothing.
- "How do I …" questions: answer from guide_answer's sections and name the section.
End with one or two sentences: what you did, and what is left for the user (accept the cards, start the queue)."""


# ------------------------------------------------------------------------------------------------ never offered
NEVER = (   # (words in a tool name a model may try, the plain sentence) – 0593's refusal list
    (("delete", "remove", "erase", "destroy"),
     "Nothing is deleted by the helper: hide_parts hides parts (they stay in the project, Show brings them back)."),
    (("save", "overwrite", "export", "write_file"),
     "The helper never saves or writes a file: the user saves with File > Save (or Save As for a new name)."),
    (("send", "mail", "upload", "post", "share", "youtube", "network", "download", "update"),
     "The helper never sends or uploads anything: the user does that outside the app (for e-mail: Make > Short clip "
     "for e-mail makes a small file to attach)."),
    (("open", "import", "load", "file", "folder", "path"),
     "The helper never opens or imports files: the user does that with File > Import STEP or Open."),
    (("script", "python", "code", "exec", "run_"),
     "The helper never runs a script or code – only its own checked tools."),
    (("unlock", "lock", "client_view", "setting", "preference", "key", "workspace"),
     "The helper never changes settings, keys, workspaces or the Client view's lock: the user does that from the "
     "Fresing menu (Unlock… for the Client view)."),
    (("start_queue", "render_now", "start_render", "render"),
     "The helper never starts a render: queue_render puts the job in the queue; the user starts the queue."),
)


def refusal_for(name: str) -> str:
    """The sentence for a call to a tool that is not on the list (a model trying something never offered)."""
    low = (name or "").lower()
    for words, sentence in NEVER:
        if any(w in low for w in words):
            return f"There is no tool '{name}'. {sentence}"
    return f"There is no tool '{name}'. Use only the tools listed; find_function finds where a function sits."


# ------------------------------------------------------------------------------------------------ the gate
@dataclass(frozen=True)
class Gate:
    ok: bool
    why: str = ""


def allowed(tool: Tool | str, ai_level: str, client_view: bool) -> Gate:
    """May a helper call ``tool`` on a project at ``ai_level``, with the Client view on or off? (pure, owner's picks
    2 and 3; 0749 section 9.) No AI refuses every call; Text only refuses the picture tools; the Client view gets the
    reading tools only."""
    t = BY_NAME.get(tool) if isinstance(tool, str) else tool
    if ai_level not in AI_LEVELS:
        return Gate(False, f"This project's AI level is not known ({ai_level!r}): the helper does nothing until the "
                           "user sets it.")
    if ai_level == NO_AI:
        return Gate(False, "This project is set to No AI (the customer's choice): the helper can neither read nor "
                           "change it. Only the user can change the project's AI level, with the customer's written OK.")
    if t is None:
        return Gate(False, refusal_for(tool if isinstance(tool, str) else ""))
    if t.level == PICTURES and ai_level != PICTURES:
        return Gate(False, f"'{t.name}' sends a picture, and this project is set to Text only: no picture of it may "
                           "leave this PC. Check by the numbers instead (model_summary, set_joint).")
    if client_view and t.kind != READ:
        return Gate(False, "The Client view's lock is on: the helper may only answer and point, not change or move "
                           "anything. The user unlocks it from the Fresing menu (Unlock…).")
    return Gate(True)


def offered(ai_level: str, client_view: bool) -> list:
    """The tools an AI app is offered at this level (tools/list): only those the gate lets through."""
    return [t for t in TOOLS if allowed(t, ai_level, client_view).ok]


# ------------------------------------------------------------------------------------------------ arguments
# (half a character cannot be written to any file; the marks that turn the reading order would make a card read otherwise)
_CTRL = re.compile("[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff\u200e\u200f\u202a-\u202e\u2066-\u2069]")
MAX_TEXT = 400


def _check_value(name: str, spec: dict, v: Any) -> str:
    kinds = spec.get("type")
    kinds = kinds if isinstance(kinds, list) else [kinds]
    ok = False
    for k in kinds:
        if k == "string" and isinstance(v, str):
            ok = True
        elif k in ("number", "integer") and isinstance(v, (int, float)) and not isinstance(v, bool):
            if not math.isfinite(v):
                return f"'{name}' must be a plain number, not {v!r}"
            ok = k == "number" or float(v).is_integer()
        elif k == "boolean" and isinstance(v, bool):
            ok = True
        elif k == "array" and isinstance(v, list):
            if len(v) > 200:
                return f"'{name}' holds too many items ({len(v)})"
            for i, x in enumerate(v):
                e = _check_value(f"{name}[{i}]", spec["items"], x)
                if e:
                    return e
            ok = True
        elif k == "object" and isinstance(v, dict):
            e = check_args(spec, v, where=f"{name}: ")
            if e:
                return e
            ok = True
        if ok:
            break
    if not ok:
        return f"'{name}' must be {' or '.join(kinds)}"
    if isinstance(v, str):
        if _CTRL.search(v):
            return f"'{name}' holds a control character"
        if len(v) > MAX_TEXT:
            return f"'{name}' is longer than {MAX_TEXT} characters"
    if "enum" in spec and v not in spec["enum"]:
        return f"'{name}' must be one of {', '.join(map(str, spec['enum']))}"
    return ""


def check_args(schema: dict, args: Any, where: str = "") -> str:
    """'' when ``args`` fit the schema (strict: every required key, no other key, right types, finite numbers);
    else what is wrong, in words."""
    if not isinstance(args, dict):
        return f"{where}the arguments must be an object"
    props = schema.get("properties", {})
    for k in schema.get("required", ()):
        if k not in args:
            return f"{where}'{k}' is missing"
    for k, v in args.items():
        if k not in props:
            return f"{where}there is no argument '{k}'"
        e = _check_value(k, props[k], v)
        if e:
            return where + e
    return ""


# ------------------------------------------------------------------------------------------------ proposals
PROPOSAL_KEYS = ("title", "thing", "field", "value", "why")


def _plain(v) -> bool:
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return not (isinstance(v, str) and _CTRL.search(v))
    if isinstance(v, (int, float)):
        return math.isfinite(v)
    if isinstance(v, list):
        return all(_plain(x) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and _plain(x) for k, x in v.items())
    return False


def proposal(title: str, thing: str, field_: str, value, why: str) -> dict:
    """One proposed record (0749 section 9): only these five keys; plain JSON only (no NaN, no infinity)."""
    if not title or not thing:
        raise ValueError("a proposal needs a title and a thing")
    if not _plain(value):
        raise ValueError(f"{title}: the value is not plain JSON ({value!r})")
    return {"title": title, "thing": thing, "field": field_, "value": value, "why": why}


@dataclass
class Run:
    """One request of a helper (0749 section 3): what was asked, where it came from, its level."""
    ask: str
    helper: str = "mcp:unknown"          # "mcp:<client>", "model:<name>", "rules", "lesson", "note:<id>"
    level: str = EVERY_STEP
    id: str = field(default_factory=lambda: "r-" + uuid.uuid4().hex[:12])

    def __post_init__(self):
        if self.level not in RUN_LEVELS:
            raise ValueError(f"unknown run level {self.level!r}")


class ProposalSink(Protocol):
    """Where a changing tool hands its proposals (0780 plugs in the review list's cards)."""

    def propose(self, run: Run, proposals: list) -> str:
        """Takes the proposals as one card; returns the card's id at once."""

    def state(self, card: str) -> dict:
        """{"state": "waiting for the user" | "accepted" | "changed by the user" | "skipped", …}."""


class MemorySink:
    """The in-memory sink of the tests (and the reference for 0780): a card per call, nothing applied by itself."""

    def __init__(self):
        self.cards: dict = {}

    def propose(self, run: Run, proposals: list) -> str:
        for p in proposals:
            if tuple(p) != PROPOSAL_KEYS:
                raise ValueError(f"a proposal holds only {PROPOSAL_KEYS}: {sorted(p)}")
        card = f"card-{len(self.cards) + 1}"
        self.cards[card] = {"run": run.id, "helper": run.helper, "level": run.level, "proposals": list(proposals),
                            "state": "waiting for the user"}
        return card

    def accept(self, card: str, result: dict | None = None):
        self.cards[card]["state"] = "accepted"
        self.cards[card]["result"] = result or {}

    def skip(self, card: str):
        self.cards[card]["state"] = "skipped"

    def state(self, card: str) -> dict:
        c = self.cards.get(card)
        if c is None:
            return {"state": "no such card"}
        out = {"card": card, "state": c["state"]}
        if c.get("result"):
            out["result"] = c["result"]
        return out

    def all(self) -> list:
        return [p for c in self.cards.values() for p in c["proposals"]]


# ------------------------------------------------------------------------------------------------ the project, read
class Project(Protocol):
    """What the tools read (0780: the open Blender project; the tests: a fake). Values in the app's own units:
    radians for a ROTATE joint, metres for a SLIDE, seconds."""

    def parts(self) -> list:
        """[{"name", "copies", "parent" (the sub-assembly it sits in, "" at the top), "kind" ("part" |
        "assembly"), "size_mm": [x, y, z]}]."""

    def joints(self) -> list:
        """[{"name", "kind" ROTATE | SLIDE, "parts": [names], "limits": [low, high] | None, "value", "rides_on"}]."""

    def summary(self) -> dict:
        """The rest of model_summary: cameras, scenes, animations (name, steps, captions, built), look, surroundings,
        labels, queue, client_view_lock."""

    def try_joint(self, joint: str, value: float) -> dict:
        """A test move in app units, put back afterwards: {"moved_mm": [x, y, z], "left_behind": [part names],
        "off_rail": {"part", "by_mm"} | None}."""

    def cylinder_stroke(self, barrel: str, rod: str, barrel_pin: str, rod_pin: str) -> dict | None:
        """The joint the cylinder would drive and its range where the rod is fully in / out:
        {"joint", "low", "high"} (app units), or None when no joint drives it."""

    def find_function(self, words: str) -> list: ...
    def guide_answer(self, question: str) -> list: ...
    def pc_check_line(self, line: str) -> dict | None: ...
    def go_there(self, function_id: str) -> dict | None: ...
    def changes(self, state: str) -> list: ...
    def notes(self, state: str) -> list: ...
    def note(self, note_id: str) -> dict | None: ...
    def picture(self, camera: str = "", animation: str = "", seconds: float | None = None) -> dict: ...


class Refused(Exception):
    """A call the tool layer refuses, with the plain sentence the model (and the user) reads."""


# ------------------------------------------------------------------------------------------------ words
FASTENER_WORDS = {   # a word the user says -> the families core/fasteners.parse gives (study 0750 v2)
    "bolt": ("screw",), "bolts": ("screw",), "screw": ("screw",), "screws": ("screw",), "bout": ("screw",),
    "bouten": ("screw",), "schroef": ("screw",), "schroeven": ("screw",), "schraube": ("screw",),
    "schrauben": ("screw",), "nut": ("nut",), "nuts": ("nut",), "moer": ("nut",), "moeren": ("nut",),
    "mutter": ("nut",), "muttern": ("nut",), "washer": ("washer",), "washers": ("washer",), "ring": ("washer",),
    "fastener": ("screw", "nut", "washer", "pin", "rivet"), "fasteners": ("screw", "nut", "washer", "pin", "rivet"),
}

_CYLINDER = re.compile(r"cylinder|cilinder|zylinder|\brod\b|barrel|\.rod\b|\.barrel\b|piston|stang", re.I)


def _unit(kind: str) -> str:
    return "°" if kind == "ROTATE" else " mm"


def _to_user(kind: str, v: float) -> float:
    return math.degrees(v) if kind == "ROTATE" else 1000.0 * v


def _to_app(kind: str, v: float) -> float:
    return math.radians(v) if kind == "ROTATE" else v / 1000.0


def _fmt(x: float) -> str:
    return f"{round(x, 1):g}"


def part_kind(part: dict, parts_by_name: dict) -> str:
    """What sort of part was left behind, for the fix sentence (study 0750's first trap): 'cylinder' (a barrel or a
    rod – add_cylinder), 'assembly' (a sub-assembly that moves on its own – its own joint), 'fastener', or 'part'."""
    name = part["name"]
    chain = [name]
    p = part.get("parent") or ""
    while p and p in parts_by_name and len(chain) < 20:
        chain.append(p)
        p = parts_by_name[p].get("parent") or ""
    if any(_CYLINDER.search(n) for n in chain):
        return "cylinder"
    if part.get("kind") == "assembly":
        return "assembly"
    info = fasteners.parse(name)
    if info is not None:
        return "fastener"
    return "part"


def fix_sentence(name: str, kind: str, joint: str) -> str:
    """ONE right next step per kind of part (study 0750: a generic remedy made every model add a cylinder unasked)."""
    if kind == "cylinder":
        return (f"{name} belongs to a cylinder: add the cylinder with add_cylinder (barrel, rod and their two pins, "
                "every joint at 0) so the rod stays on its pin – not with add_parts_to_joint. It keeps the tighter of "
                "the user's stops and the rod's stroke; tell the user which.")
    if kind == "assembly":
        return (f"{name} is a sub-assembly that moves on its own: give it its own joint with rides_on '{joint}' (as a "
                "trolley rides on a boom) when the user wants it to move; else add_parts_to_joint.")
    return f"{name} should move with '{joint}': add it with add_parts_to_joint (joint '{joint}'), then set_joint again."


# ------------------------------------------------------------------------------------------------ the session
@dataclass
class Session:
    """One helper's conversation with one project: the gate, the arguments, the tool."""
    project: Project
    sink: ProposalSink
    run: Run
    ai_level: str = TEXT
    client_view: bool = False
    log: list = field(default_factory=list)

    # ---------------------------------------------------------------- the door
    def call(self, name: str, args: dict | None = None) -> dict:
        """Runs one tool call; always returns a dict. A refusal is {"refused": "<sentence>"} and changes nothing."""
        args = {} if args is None else args
        try:
            out = self._call(name, args)
        except Refused as exc:
            out = {"refused": str(exc)}
        self.log.append({"tool": name, "args": args, "out": out})
        return out

    def _call(self, name: str, args: dict) -> dict:
        gate = allowed(name, self.ai_level, self.client_view)
        if not gate.ok:
            raise Refused(gate.why)
        tool = BY_NAME[name]
        err = check_args(tool.schema, args)
        if err:
            raise Refused(f"{name}: {err}.")
        return getattr(self, "t_" + name)(**args)

    def _propose(self, proposals: list, said: str, notes: list | None = None, *, run: Run | None = None) -> dict:
        card = self.sink.propose(run or self.run, proposals)
        now = self.sink.state(card)              # task 0780: applied by itself (the run's level), the app's checks
        out = {"card": card, "state": now.get("state", "waiting for the user"),
               "proposed": [p["title"] for p in proposals], "text": said}
        for k in ("checks", "result", "app_notes", "why"):
            if now.get(k):
                out[k] = now[k]
        if notes:
            out["notes"] = notes
        return out

    # ---------------------------------------------------------------- lookups
    def _parts(self) -> dict:
        return {p["name"]: p for p in self.project.parts()}

    def _part(self, name: str) -> dict:
        p = self._parts().get(name)
        if p is None:
            raise Refused(f"No part named '{name}': look it up with find_parts first – never guess a name.")
        return p

    def _joints(self) -> dict:
        return {j["name"]: j for j in self.project.joints()}

    def _joint(self, name: str) -> dict:
        j = self._joints().get(name)
        if j is None:
            raise Refused(f"No joint named '{name}': model_summary lists the joints.")
        return j

    def _summary(self) -> dict:
        return self.project.summary()

    def _anim(self, name: str) -> dict:
        a = next((a for a in self._summary().get("animations", []) if a["name"] == name), None)
        if a is None:
            raise Refused(f"No animation named '{name}': make it with new_animation first.")
        return a

    def _limits_words(self, j) -> str:
        lo, hi = j["limits"]
        return f"{_fmt(_to_user(j['kind'], lo))} … {_fmt(_to_user(j['kind'], hi))}{_unit(j['kind'])}"

    def _ancestors(self, name: str, parts: dict) -> list:
        out, p = [], parts.get(name, {}).get("parent") or ""
        while p and p in parts and len(out) < 50:
            out.append(p)
            p = parts[p].get("parent") or ""
        return out

    def _moving_joint(self, part: str, parts: dict, kind: str | None = None):
        """The joint that moves this part (it or one of its sub-assemblies is a member), or None."""
        chain = {part, *self._ancestors(part, parts)}
        for j in self.project.joints():
            if (kind is None or j["kind"] == kind) and chain & set(j["parts"]):
                return j
        return None

    # ---------------------------------------------------------------- read
    def t_model_summary(self) -> dict:
        parts = self.project.parts()
        tops = [p["name"] for p in parts if p.get("kind") == "assembly" or not p.get("parent")]
        js = []
        for j in self.project.joints():
            js.append({"name": j["name"], "kind": j["kind"], "parts": j["parts"][:6],
                       "value": _fmt(_to_user(j["kind"], j.get("value") or 0.0)) + _unit(j["kind"]),
                       "limits": self._limits_words(j) if j.get("limits") else "none",
                       "rides_on": j.get("rides_on") or ""})
        out = {"parts": sum(p.get("copies", 1) for p in parts if p.get("kind") != "assembly"),
               "assemblies": tops[:40], "joints": js}
        out.update(self._summary())
        return out

    def t_find_parts(self, words: str) -> dict:
        ws = [w.lower() for w in re.split(r"[\s,]+", words) if w]
        fams = set()
        for w in ws:
            fams |= set(FASTENER_WORDS.get(w, ()))
        found = []
        for p in self.project.parts():
            n = p["name"].lower()
            hit = any(w in n or (len(w) > 3 and w.rstrip("s") in n) for w in ws)
            if not hit and fams and p.get("kind") != "assembly":
                info = fasteners.parse(p["name"])
                hit = info is not None and info.family in fams
            if hit:
                found.append({"name": p["name"], "copies": p.get("copies", 1), "sits_in": p.get("parent") or "",
                              "kind": p.get("kind", "part"), "size_mm": p.get("size_mm")})
        return {"parts": found[:30], "found": len(found)}

    def t_find_function(self, words: str) -> dict:
        return {"functions": self.project.find_function(words)[:6]}

    def t_guide_answer(self, question: str) -> dict:
        return {"sections": self.project.guide_answer(question)[:3]}

    def t_explain_pc_check_line(self, line: str) -> dict:
        r = self.project.pc_check_line(line)
        if r is None:
            raise Refused(f"No PC-check line '{line}': give its id as the PC check's report shows it.")
        return r

    def t_go_there(self, function_id: str) -> dict:
        r = self.project.go_there(function_id)
        if r is None:
            raise Refused(f"No function '{function_id}': find_function gives the ids.")
        return r

    def t_list_changes(self, state: str) -> dict:
        return {"changes": self.project.changes(state)}

    def t_list_notes(self, state: str) -> dict:
        return {"notes": self.project.notes(state)}

    def t_note(self, id: str) -> dict:   # noqa: A002 - the schema's name
        n = self.project.note(id)
        if n is None:
            raise Refused(f"No note '{id}': list_notes gives the ids.")
        return n

    def t_card_state(self, card: str) -> dict:
        return self.sink.state(card)

    def t_view_picture(self, camera: str = "") -> dict:
        if camera and camera not in self._summary().get("cameras", []):
            raise Refused(f"No camera named '{camera}': model_summary lists the cameras.")
        return self.project.picture(camera=camera)

    def t_film_still(self, animation: str, seconds: float) -> dict:
        self._anim(animation)
        return self.project.picture(animation=animation, seconds=seconds)

    # ---------------------------------------------------------------- a test move
    def t_set_joint(self, joint: str, value: float) -> dict:
        j = self._joint(joint)
        unit = _unit(j["kind"])
        asked = value
        if j.get("limits"):
            lo, hi = (_to_user(j["kind"], x) for x in j["limits"])
            value = min(max(value, lo), hi)
        raw = self.project.try_joint(joint, _to_app(j["kind"], value))
        out = {"did": f"Test move: '{joint}' to {_fmt(value)}{unit}, then back where it stood (nothing kept).",
               "parts_moved_mm": raw.get("moved_mm")}
        if asked != value:
            out["limited"] = (f"{_fmt(asked)}{unit} is beyond the joint's limits {self._limits_words(j)}: it stopped "
                              f"at {_fmt(value)}{unit}. Tell the user; do not animate past it.")
        names = list(raw.get("left_behind") or [])
        out["left_behind"] = names
        if names:
            parts = self._parts()
            out["fix"] = [fix_sentence(n, part_kind(parts.get(n, {"name": n}), parts), joint) for n in names]
        rail = raw.get("off_rail")
        if rail:
            out["off_rail"] = (f"At {_fmt(value)}{unit} the moving parts have left {rail['part']} by "
                               f"{_fmt(rail['by_mm'])} mm – they run off the part they slide along. Check the axis "
                               f"(along the rail they run on) and the limits; tell the user.")
        return out

    # ---------------------------------------------------------------- changes
    def _check_new_name(self, name: str, existing, what: str):
        if not name.strip():
            raise Refused(f"The {what} needs a name.")
        if name in existing:
            raise Refused(f"There is already a {what} named '{name}': pick another name, or use the one there.")

    def t_add_joint(self, name, kind, parts, axis, plus, rides_on="", low=None, high=None) -> dict:
        self._check_new_name(name, self._joints(), "joint")
        if not parts:
            raise Refused("add_joint: name at least one part that moves.")
        known = self._parts()
        for p in parts:
            self._part(p)
        notes = []
        # the axis
        m = re.fullmatch(r"(pin|along):(.+)|([xyz])(?:@(.+))?", axis)
        if not m:
            raise Refused(f"axis '{axis}' is not one of pin:<part>, along:<part>, x, y, z, z@<part>.")
        ref = m.group(2) or m.group(4)
        if ref:
            self._part(ref)
            if ref in parts:
                raise Refused(f"axis '{axis}': the axis part {ref} is one of the moving parts – name the part it "
                              "turns on or runs along, not one that moves.")
        # which way plus goes
        if plus.startswith(("toward:", "away:")):
            if kind != "SLIDE":
                raise Refused(f"plus '{plus}' is for a slide; for a ROTATE joint use 'up', 'down' or 'any'.")
            self._part(plus.split(":", 1)[1])
        elif plus == "out":
            if kind != "SLIDE":
                raise Refused("plus 'out' is for a slide; for a ROTATE joint use 'up', 'down' or 'any'.")
            held = None
            if not rides_on and axis.startswith("along:"):
                held = self._moving_joint(axis[6:], known, "ROTATE")
            if not rides_on and held is None:
                raise Refused("plus 'out' needs to know where the part it runs along is held, and nothing holds it yet: "
                              "say the end by a part instead – 'away:<part at the other end>' (e.g. away:BOOM.PIN, the "
                              "boom's hinge) or 'toward:<part at that end>' – or give rides_on.")
            if held is not None:
                rides_on = held["name"]
                notes.append(f"'out' is judged from joint '{held['name']}', which holds {axis[6:]}: rides_on set to it.")
        elif plus not in ("up", "down", "any"):
            raise Refused(f"plus '{plus}' is not one of up, down, out, away:<part>, toward:<part>, any.")
        if rides_on:
            self._joint(rides_on)
        if (low is None) != (high is None):
            raise Refused("Give both limits (low and high), or neither.")
        if low is not None and low >= high:
            raise Refused(f"low ({_fmt(low)}) must be below high ({_fmt(high)}).")
        # "X.ASM sits on Y.ASM" (study 0750's fourth trap): a moving part whose sub-assembly stays put
        for p in parts:
            parent = known[p].get("parent") or ""
            if not parent or parent in parts or not known.get(parent, {}).get("parent"):
                continue          # at the model's top, or its sub-assembly moves too
            if any(a in parts for a in self._ancestors(p, known)):
                continue
            if self._moving_joint(parent, known) is None:
                notes.append(f"{p} sits on {parent}, which no joint moves yet. Right if only {p} moves on this axis; "
                             f"if all of {parent} should move, put the joint on {parent} instead.")
        spec = {"make": "joint", "kind": kind, "parts": list(parts), "axis": axis, "plus": plus,
                "rides_on": rides_on or ""}
        how = "Turns" if kind == "ROTATE" else "Slides"
        props = [proposal(f"New joint '{name}': {how.lower()} {', '.join(parts)} ({axis}, plus {plus})", name, "",
                          spec, "asked: " + self.run.ask[:120])]
        if low is not None:
            u, f0, f1 = (("°", "rot_min", "rot_max") if kind == "ROTATE" else (" mm", "slide_min", "slide_max"))
            props.append(proposal(f"'{name}': lowest {_fmt(low)}{u}", name, f0, _to_app(kind, low), "the user's stop"))
            props.append(proposal(f"'{name}': highest {_fmt(high)}{u}", name, f1, _to_app(kind, high),
                                  "the user's stop"))
        return self._propose(props, f"Proposed joint '{name}'. Check it with set_joint once accepted.", notes)

    def t_add_parts_to_joint(self, joint, parts) -> dict:
        j = self._joint(joint)
        known = self._parts()
        props = []
        for p in parts:
            self._part(p)
            if p in j["parts"]:
                raise Refused(f"{p} already moves with '{joint}'.")
            k = part_kind(known[p], known)
            if k == "cylinder":
                raise Refused(f"{p} belongs to a cylinder: add the cylinder with add_cylinder, not to the joint.")
            props.append(proposal(f"'{joint}': {p} moves with it", joint, "parts", p, "it was left behind"))
        return self._propose(props, f"Proposed: {', '.join(parts)} move with '{joint}'.")

    def t_add_cylinder(self, name, barrel, rod, barrel_pin, rod_pin) -> dict:
        for p in (barrel, rod, barrel_pin, rod_pin):
            self._part(p)
        if len({barrel, rod, barrel_pin, rod_pin}) < 4:
            raise Refused("Barrel, rod and the two pins must be four different parts.")
        moved = [j["name"] for j in self.project.joints() if abs(j.get("value") or 0.0) > 1e-9]
        if moved:
            raise Refused(f"Put every joint back to 0 first ({', '.join(moved)}): a cylinder is made in the CAD pose.")
        spec = {"make": "cylinder", "barrel": barrel, "rod": rod, "barrel_pin": barrel_pin, "rod_pin": rod_pin}
        props = [proposal(f"New cylinder '{name}': {barrel} turns on {barrel_pin}, {rod} stays on {rod_pin}", name, "",
                          spec, "asked: " + self.run.ask[:120])]
        said = f"Proposed cylinder '{name}'."
        stroke = self.project.cylinder_stroke(barrel, rod, barrel_pin, rod_pin)
        if stroke:
            j = self._joint(stroke["joint"])
            kind, u = j["kind"], _unit(j["kind"])
            f0, f1 = ("rot_min", "rot_max") if kind == "ROTATE" else ("slide_min", "slide_max")
            s_lo, s_hi = stroke["low"], stroke["high"]
            u_lo, u_hi = j["limits"] if j.get("limits") else (None, None)
            kept = []
            for f, s, mine, tighter, end in ((f0, s_lo, u_lo, max, "in"), (f1, s_hi, u_hi, min, "out")):
                if mine is None or tighter(s, mine) == s and abs(s - mine) > 1e-9:
                    props.append(proposal(f"'{j['name']}': {'lowest' if f == f0 else 'highest'} "
                                          f"{_fmt(_to_user(kind, s))}{u}", j["name"], f, s,
                                          f"the rod is fully {end} there"
                                          + (f" (the user's {_fmt(_to_user(kind, mine))}{u} is beyond it)"
                                             if mine is not None else "")))
                    kept.append(f"{'lowest' if f == f0 else 'highest'} {_fmt(_to_user(kind, s))}{u} (the stroke)")
                else:
                    kept.append(f"{'lowest' if f == f0 else 'highest'} {_fmt(_to_user(kind, mine))}{u} (the user's "
                                f"stop, inside the stroke)")
            said += (f" '{j['name']}' then stops at the tighter of the user's stops and the stroke: "
                     + ", ".join(kept) + ". Tell the user which.")
        return self._propose(props, said)

    def t_light_look(self, look) -> dict:
        notes = []
        if look in ("SUN", "OVERCAST"):
            notes.append("This look also sets the surroundings to sky (the sea stays)" +
                         (" and the sun's height" if look == "SUN" else "") + ": call surroundings after it to put "
                         "yours back.")
        return self._propose([proposal(f"Light look: {look.title()}", "scene", "light_look", look,
                                       "asked: " + self.run.ask[:120])], f"Proposed light look {look.title()}.", notes)

    def t_surroundings(self, where, sun_height=None) -> dict:
        props = [proposal(f"Surroundings: {where.title()}", "scene", "background", where,
                          "asked: " + self.run.ask[:120])]
        if sun_height is not None:
            if not -10 <= sun_height <= 90:
                raise Refused("sun_height is degrees above the horizon: -10 … 90.")
            if where in ("COLOR", "FACTORY", "CNC", "ASSEMBLY", "WAREHOUSE", "SHOWROOM"):
                raise Refused(f"{where.title()} has no sky: leave sun_height out.")
            props.append(proposal(f"Sun {_fmt(sun_height)}° high", "scene", "sun_elevation", float(sun_height),
                                  "asked: " + self.run.ask[:120]))
        return self._propose(props, f"Proposed surroundings {where.title()}.")

    def t_add_camera(self, view) -> dict:
        return self._propose([proposal(f"New camera: {view.title()} view", view.title(), "",
                                       {"make": "camera", "view": view}, "asked: " + self.run.ask[:120])],
                             f"Proposed a {view.title()} camera; it becomes the active one.")

    def t_save_scene(self, name) -> dict:
        self._check_new_name(name, self._summary().get("scenes", []), "saved scene")
        return self._propose([proposal(f"Saved scene '{name}'", name, "", {"make": "scene"},
                                       "asked: " + self.run.ask[:120])], f"Proposed saved scene '{name}'.")

    def t_new_animation(self, name, from_scene="", fps="25") -> dict:
        self._check_new_name(name, [a["name"] for a in self._summary().get("animations", [])], "animation")
        if from_scene and from_scene not in self._summary().get("scenes", []):
            raise Refused(f"No saved scene '{from_scene}': save_scene first, or leave from_scene out.")
        return self._propose([proposal(f"New animation '{name}'" + (f" from '{from_scene}'" if from_scene else ""),
                                       name, "", {"make": "animation", "from_scene": from_scene, "fps": fps},
                                       "asked: " + self.run.ask[:120])], f"Proposed animation '{name}'.")

    def t_add_joint_step(self, animation, joint, to, seconds, start=None, label="") -> dict:
        self._anim(animation)
        j = self._joint(joint)
        u = _unit(j["kind"])
        if seconds <= 0 or seconds > 600:
            raise Refused("seconds must be above 0 and at most 600.")
        if start is not None and start < 0:
            raise Refused("start is seconds from the animation's start: 0 or more.")
        if j.get("limits"):
            lo, hi = (_to_user(j["kind"], x) for x in j["limits"])
            if not lo - 1e-6 <= to <= hi + 1e-6:
                raise Refused(f"'{joint}' can only go from {_fmt(lo)} to {_fmt(hi)}{u} (its limits): {_fmt(to)}{u} is "
                              "beyond them. Ask the user, or use the limit and say so.")
        spec = {"make": "step", "animation": animation, "joint": joint, "to": _to_app(j["kind"], to),
                "seconds": float(seconds), "start": None if start is None else float(start), "label": label}
        title = f"Step in '{animation}': {joint} to {_fmt(to)}{u} in {_fmt(seconds)} s"
        return self._propose([proposal(title, label or joint, "", spec, "asked: " + self.run.ask[:120])],
                             "Proposed: " + title + ".")

    def t_captions(self, animation, on) -> dict:
        self._anim(animation)
        return self._propose([proposal(f"Captions {'on' if on else 'off'} in '{animation}'", animation,
                                       "fin_captions", bool(on), "asked: " + self.run.ask[:120])],
                             f"Proposed captions {'on' if on else 'off'}.")

    def t_build_animation(self, animation) -> dict:
        a = self._anim(animation)
        if not a.get("steps"):
            raise Refused(f"'{animation}' has no steps yet: add_joint_step first.")
        return self._propose([proposal(f"Build '{animation}'", animation, "built", True,
                                       "so it plays in the view")], f"Proposed: build '{animation}'.")

    def t_add_label(self, part, text) -> dict:
        self._part(part)
        if not text.strip():
            raise Refused("The label needs a text.")
        return self._propose([proposal(f"Label '{text}' on {part}", f"Label {text}", "",
                                       {"make": "label", "part": part, "text": text},
                                       "asked: " + self.run.ask[:120])], f"Proposed label '{text}'.")

    def t_hide_parts(self, parts) -> dict:
        known = self._parts()
        for p in parts:
            self._part(p)
        props = [proposal(f"Hide {p} ({known[p].get('copies', 1)} {'copy' if known[p].get('copies', 1) == 1 else 'copies'})",
                          p, "hide_render", True, "hidden, not deleted: Show brings it back") for p in parts]
        return self._propose(props, f"Proposed hiding {len(parts)} part name(s) – hidden, not deleted: Show brings them "
                                    "back.")

    def t_queue_render(self, kind, name) -> dict:
        props = []
        if kind == "SCENE":
            if name not in self._summary().get("scenes", []):
                raise Refused(f"No saved scene '{name}': save_scene first.")
        else:
            a = self._anim(name)
            if not a.get("steps"):
                raise Refused(f"'{name}' has no steps yet: add_joint_step first.")
            if not a.get("built"):
                props.append(proposal(f"Build '{name}'", name, "built", True, "a queued video needs it built"))
        props.append(proposal(f"In the render queue: {name} (not started)", name, "", {"make": "queue_job",
                              "kind": kind}, "asked: " + self.run.ask[:120]))
        return self._propose(props, f"Proposed: {name} in the render queue. The user starts the queue.")

    def t_set_look(self, parts, material, colour="", wear=None) -> dict:
        for p in parts:
            self._part(p)
        if colour and not re.fullmatch(r"(RAL\s?\d{4}.*|#[0-9A-Fa-f]{6})", colour.strip()):
            raise Refused(f"colour '{colour}' is not a RAL code ('RAL 5010') or a hex colour ('#13447C').")
        if wear is not None and not 0 <= wear <= 1:
            raise Refused("wear goes from 0 (new) to 1 (used).")
        value = {"material": material}
        if colour:
            value["colour"] = colour.strip()
        if wear is not None:
            value["wear"] = float(wear)
        name = material.replace("_", " ") + (f" {colour.strip()}" if colour else "")
        props = [proposal(f"{p}: {name}", p, "material", value, "asked: " + self.run.ask[:120]) for p in parts]
        return self._propose(props, f"Proposed the look {name} on {len(parts)} part name(s).")

    def _note_or_refuse(self, note: str) -> dict:
        n = self.project.note(note)
        if n is None:
            raise Refused(f"No note '{note}': list_notes gives the ids.")
        return n

    def t_propose_fix(self, note, records) -> dict:
        self._note_or_refuse(note)
        if not records:
            raise Refused("propose_fix: give at least one record.")
        props = []
        for r in records:
            u = r.get("unit", "")
            v = r["value"]
            app_v = math.radians(v) if u == "deg" and isinstance(v, (int, float)) else (
                v / 1000.0 if u == "mm" and isinstance(v, (int, float)) else v)
            shown = f"{_fmt(v)}{' ' + u if u not in ('', 'deg') else ('°' if u == 'deg' else '')}" \
                if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)
            props.append(proposal(f"{r['thing']}: {r['field']} {shown}", r["thing"], r["field"], app_v,
                                  r.get("why") or f"for note {note}"))
        # A fix is its own request. Never infer a note from the words of a proposal.
        fix = Run(self.run.ask, helper="note:" + note, level=EVERY_STEP)
        return self._propose(props, f"Proposed {len(props)} change(s) for note {note}.", run=fix)

    def t_answer_note(self, note, what, who="", reason="") -> dict:
        self._note_or_refuse(note)
        if what == "ignore" and not reason.strip():
            raise Refused("An ignore needs a reason in a few words.")
        value = {"what": what, "who": who, "reason": reason}
        return self._propose([proposal(f"Proposed answer to note {note}: {what}" + (f" – {reason}" if reason else ""),
                                       note, "answer", value, "a helper only proposes: the person gives the answer")],
                             "Proposed an answer: the person gives it (or not) on the card.")
