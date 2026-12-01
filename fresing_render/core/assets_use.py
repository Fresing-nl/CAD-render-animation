""""Use the new Fresing looks" (task 0359, study 0344 P6) – the plain rules and words, no Blender.

``blender/ops_assets.py`` asks ``blender/assets.changes`` what would change and shows it here as a list by what it is
(groups, world, environment, props, newer pack versions); the two Draft pictures come from a background Blender
(``fresing_render/assets_preview_runner.py``) that opens a COPY of the project – the project itself changes only at OK.

* ``rows(changes)`` – the list: ``Row(title, count, names)`` in a fixed order.
* ``offer(...)`` – whether the action is offered and, when not, the one plain line why.
* ``look_name(full_id)`` – "paint_satin" -> "Paint satin" for the list.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import words

TITLE = "Use the new Fresing looks"
#: the 3 Looks panel's hint (one line, only when a project with code looks is open and a pack is there)
HINT = "New Fresing looks are there for this project"
HINT_NEWER = "Newer Fresing looks are there for this project"
SETTINGS_NOTE = ("Shows what changes, with two small pictures, and changes the open project only when you press OK "
                 "(a backup first).")
NOTHING = "Nothing to change: this project already uses the Fresing assets pack's looks of this version."
NOTHING_CODE = ("Nothing in this project has a Fresing look yet. From now on it takes the pack's looks where it makes "
                "a new one.")
NO_PACK = "No Fresing assets pack was found on this PC."
SWITCH_OFF = "The pack is switched off in Fresing Settings > Assets."
CLIENT = "Not in the Client view."
BLOCKED = "{why}"
KEEP = "Every group keeps its own colour, wear, rust, Adjust and finish settings."
BACKUP = "OK first saves a backup of the project; Ctrl+Z after OK brings the old looks back."
WORKING = "Saving a backup, then using the new Fresing looks …"
PICTURES_WAIT = "Making the two pictures …"
PICTURES_FAILED = "The pictures could not be made ({why}) – the list says what changes."
NO_CAMERA = "No camera in the project – no pictures; the list says what changes."
NOW, AFTER = "Now", "With the new looks"
DONE = "The project uses the new Fresing looks ({n} changed). A backup was saved first; Ctrl+Z brings the old back."
DONE_SOURCE = "The project now takes the Fresing assets pack's looks where it makes a new one."

# the list's order and titles; a kind not named here goes under "Other"
ORDER = ("newer", "groups", "world", "environment", "props", "other")
TITLES = {"newer": "Newer version", "groups": "Groups", "world": "World", "environment": "Environment",
          "props": "Props", "other": "Other"}
KIND_SECTION = {"material": "groups", "finish": "groups", "effect": "groups", "light": "world", "hdri": "world",
                "environment": "environment", "prop": "props", "person": "props"}


@dataclass
class Row:
    key: str
    title: str
    count: int
    names: list = field(default_factory=list)

    @property
    def text(self) -> str:
        """One line: "Groups (2): Frame, Boom"."""
        return f"{self.title} ({self.count}): {', '.join(self.names)}" if self.names else f"{self.title} ({self.count})"


def look_name(full_id: str) -> str:
    """ "material:paint_satin" -> "Paint satin" (the list shows names, not ids)."""
    code = str(full_id).split(":", 1)[-1].replace("_", " ").strip()
    return code[:1].upper() + code[1:].lower() if code.isupper() or code.islower() else code


def section(change) -> str:
    """Which part of the list a change goes into."""
    if getattr(change, "what", "") == "newer":
        return "newer"
    return KIND_SECTION.get(getattr(change, "kind", ""), "other")


def _name(change) -> str:
    if getattr(change, "what", "") == "newer":
        return look_name(change.id)
    return change.text or look_name(change.id)


def rows(changes) -> list[Row]:
    """The list of what changes, by part, each name once, in ``ORDER``."""
    by: dict = {}
    for ch in changes:
        key = section(ch)
        names = by.setdefault(key, [])
        n = _name(ch)
        if n not in names:
            names.append(n)
    return [Row(k, TITLES[k], len(by[k]), list(by[k])) for k in ORDER if by.get(k)]


def newer_line(changes) -> str:
    """ "3 looks have a newer version" (the pack project's case), or ""."""
    n = len({c.id for c in changes if getattr(c, "what", "") == "newer"})
    return f"{words.plural(n, 'look')} {'has' if n == 1 else 'have'} a newer version" if n else ""


def summary(changes) -> str:
    """One line for the window's top and the PC check: what OK does."""
    newer = newer_line(changes)
    code = [c for c in changes if getattr(c, "what", "") != "newer"]
    n = len({_name(c) for c in code})
    parts = ([newer] if newer else []) + ([f"{words.plural(n, 'thing')} {words.verb(n, 'takes', 'take')} the pack's "
                                           "look"] if code else [])
    return "; ".join(parts)


def offer(has_pack: bool, switch_on: bool, locked: bool, blocked: str = "") -> str:
    """"" when the action can run, else the one line why not (greyed button's tooltip, the window's line)."""
    if locked:
        return CLIENT
    if blocked:
        return BLOCKED.format(why=blocked)
    if not has_pack:
        return NO_PACK
    if not switch_on:
        return SWITCH_OFF
    return ""


def hint(source: str, has_pack: bool, switch_on: bool, version: str, pack_version: str, newer: bool) -> str:
    """The 3 Looks panel's one line, or "": a code project with a pack there, or a pack project with newer looks."""
    if not has_pack or not switch_on:
        return ""
    if source != "pack":
        return HINT
    if newer and pack_version and version != pack_version:
        return HINT_NEWER
    return ""


def preview_size(width: int, height: int, longest: int = 320) -> tuple[int, int]:
    """The Draft pictures' size: the camera's shape, ``longest`` px on its long side (at least 16 px a side)."""
    w, h = max(int(width), 1), max(int(height), 1)
    if w >= h:
        return longest, max(16, round(longest * h / w))
    return max(16, round(longest * w / h)), longest
