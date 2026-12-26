"""The checked format list (task 0416a): every setting a project stores and every ``fr_`` key the code writes, each
marked as a **choice** (the user's work: upgraded by a chain step when it changes), **derived** (worked out again from
the choices: bakes, caches, tags, UI state – never upgraded), **stamp** (a version mark: the format stamp, a look's
version) or **name** (a literal that is no stored key: a fold's id, a node's or a datablock's name).

The list is ``tests/data/compat/fields.json``; ``tools/compat_fields.py --record`` writes it from the code (new lines
come in unmarked, a person marks them), ``tests/test_compat_fields.py`` fails for a field or key without a line, a line
whose field is gone, and a changed **enum number** or **default**: Blender stores an enum as the item's number (not its
name) and does not store a setting left at its default, so either change silently changes old projects (0416 (a)).
Before the baseline such a change is re-recorded; from the baseline on only with a chain step (CLAUDE.md section 6).

No Blender here: the fields are read in Blender by ``blender/compat.saved_fields``; the keys are read from the source
(``scan_keys``: every string constant ``fr_…`` in ``fresing_render/``; keys made with an f-string are not seen).
"""

from __future__ import annotations

import ast
import json
import math
import os
import re

KINDS = ("choice", "derived", "stamp", "name")
LIST = os.path.join("tests", "data", "compat", "fields.json")
RECORD = "python3 tools/compat_fields.py --record"

# What a person wrote on a line and ``record`` keeps: ``why`` (a note), ``json`` (task 0671a: a choice stored as JSON
# text – the guard sees only the string, so some kept test project must hold one that is not empty:
# ``json_marked`` / ``tests/test_compat_projects.py``).
KEEP = ("why", "json")

_KEY = re.compile(r"^fr_[A-Za-z0-9_]+$")

# Function names whose string argument is a UI id (a fold, a panel), never a stored key: ``fold(layout, "fr_x", …)``,
# ``layout.panel("fr_x")``, ``steps(…, key="fr_how_x")``.
_UI_CALLS = {"fold": 1, "panel": 0, "panel_prop": 1}
_NAME_CALLS = {"new"}            # bpy.data.<kind>.new("fr_x", …): a datablock's name


def scan_keys(root: str) -> dict:
    """Every string constant ``fr_…`` in the package at ``root`` (the folder that holds ``fresing_render``):
    key -> {"files": [package-relative paths], "seen": set of how it is used}. ``seen`` holds "ui" (a fold / panel
    id), "new" (a datablock's name) or "key" (anything else) – a hint for marking a new line, nothing more."""
    pkg = os.path.join(root, "fresing_render")
    out: dict = {}
    for folder, dirs, files in os.walk(pkg):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(files):
            if not f.endswith(".py"):
                continue
            path = os.path.join(folder, f)
            rel = os.path.relpath(path, pkg).replace(os.sep, "/")
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read(), filename=path)
            how: dict = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    fn = node.func
                    name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                    at = _UI_CALLS.get(name)
                    if at is not None and len(node.args) > at:
                        _note(how, node.args[at], "ui")
                    for kw in node.keywords:
                        if (kw.arg == "key" and name == "steps") or kw.arg == "fold":
                            _note(how, kw.value, "ui")
                    if name in _NAME_CALLS and node.args:
                        _note(how, node.args[0], "new")
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and _KEY.match(node.value):
                    row = out.setdefault(node.value, {"files": set(), "seen": set()})
                    row["files"].add(rel)
                    row["seen"].add(how.get(id(node), "key"))
    return {k: {"files": sorted(v["files"]), "seen": v["seen"]} for k, v in sorted(out.items())}


def _note(how: dict, node, what: str) -> None:
    if isinstance(node, ast.IfExp):                    # fold(layout, "fr_a" if go else "fr_b", …)
        _note(how, node.body, what)
        _note(how, node.orelse, what)
    elif isinstance(node, ast.Constant) and isinstance(node.value, str):
        how[id(node)] = what


def suggest_key(key: str, seen) -> str:
    """A first guess for an unmarked key (``--record`` writes it as ``"guess"``; a person decides)."""
    seen = set(seen)
    if seen and seen <= {"ui", "new"}:
        return "name"
    if key in ("fr_format", "fr_app_version", "fr_saved_by") or key.endswith(("_version", "_ver")):
        return "stamp"
    return "derived"


def suggest_field(name: str, info: dict, not_choice) -> str:
    group, _, prop = name.partition(".")
    if not_choice(group, prop) or prop.endswith("_index") or info.get("skip_save"):
        return "derived"
    return "choice"


# ---------------------------------------------------------------------------
# the list: read, compare, record
# ---------------------------------------------------------------------------

def load(path: str) -> dict:
    if not os.path.isfile(path):
        return {"fields": {}, "keys": {}}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data.setdefault("fields", {})
    data.setdefault("keys", {})
    return data


def dump(data: dict, path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def _same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-6, abs_tol=1e-9)
        except (TypeError, ValueError):
            return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _frozen_rule(baseline) -> str:
    if baseline is None:
        return f"before the baseline: re-record it ({RECORD})"
    return ("from the baseline on only with a chain step (core/compat.py STEPS, CLAUDE.md section 6) – old projects "
            f"store the old one; then re-record ({RECORD})")


def problems(listed: dict, fields: dict, keys: dict, baseline=None) -> list[str]:
    """What is wrong between the list and the code: an unlisted or unmarked field / key, a line whose field or key is
    gone, a changed enum number, a removed enum item, a new enum item not recorded, a changed default or type."""
    out: list[str] = []
    lf, lk = listed.get("fields", {}), listed.get("keys", {})
    rule = _frozen_rule(baseline)
    for name, info in fields.items():
        row = lf.get(name)
        if row is None:
            out.append(f"add {name} to {LIST} as choice / derived / stamp – {RECORD}, then mark it")
            continue
        if row.get("kind") not in KINDS:
            out.append(f"{name} in {LIST}: mark it as choice / derived / stamp (now {row.get('kind')!r})")
        if row.get("type") != info.get("type"):
            out.append(f"{name}: its type changed from {row.get('type')} to {info.get('type')} – {rule}")
        old_items, new_items = row.get("items"), info.get("items")
        if isinstance(old_items, dict) and isinstance(new_items, dict):
            for item, num in old_items.items():
                if item not in new_items:
                    out.append(f"{name}: the item '{item}' (number {num}) is gone – a project that stored it reads "
                               f"something else – {rule}")
                elif new_items[item] != num:
                    out.append(f"{name}: the item '{item}' changed its number {num} -> {new_items[item]} (Blender "
                               f"stores the number: new items only at the end or with a fixed number) – {rule}")
            for item in new_items:
                if item not in old_items:
                    out.append(f"{name}: a new item '{item}' – {RECORD}")
        elif old_items != new_items:
            out.append(f"{name}: its items changed from {old_items!r} to {new_items!r} – {rule}")
        if "default" in row or "default" in info:
            if not _same(row.get("default"), info.get("default")):
                out.append(f"{name}: its default changed {row.get('default')!r} -> {info.get('default')!r} (Blender "
                           f"does not store a default: old projects would read the new one) – {rule}")
    for name, row in lf.items():
        if name not in fields:
            why = rule if row.get("kind") == "choice" else RECORD
            out.append(f"{name} is in {LIST} but no longer in the code – {why}")
    for key in keys:
        row = lk.get(key)
        if row is None:
            out.append(f"add {key} to {LIST} as choice / derived / stamp – {RECORD}, then mark it")
        elif row.get("kind") not in KINDS:
            out.append(f"{key} in {LIST}: mark it as choice / derived / stamp / name (now {row.get('kind')!r})")
    for key, row in lk.items():
        if key not in keys:
            why = rule if row.get("kind") == "choice" else RECORD
            out.append(f"{key} is in {LIST} but no longer in the code – {why}")
    return out


def record(listed: dict, fields: dict, keys: dict, not_choice=lambda g, p: False) -> tuple[dict, list[str]]:
    """The list as the code has it now: kinds kept, new lines added with ``"kind": "guess:<kind>"`` (the test fails
    until a person removes ``guess:``), gone lines dropped, enum numbers / defaults / files as the code has them.
    Returns (new list, plain lines of what changed)."""
    said: list[str] = []
    lf, lk = listed.get("fields", {}), listed.get("keys", {})
    nf, nk = {}, {}
    for name, info in sorted(fields.items()):
        row = dict(info)
        row.pop("skip_save", None)
        old = lf.get(name)
        if old is None:
            row["kind"] = "guess:" + suggest_field(name, info, not_choice)
            said.append(f"new field {name} ({row['kind']})")
        else:
            row["kind"] = old.get("kind", "guess:" + suggest_field(name, info, not_choice))
            for k in KEEP:
                if k in old:
                    row[k] = old[k]
            if old.get("items") != info.get("items") or not _same(old.get("default"), info.get("default")):
                said.append(f"re-recorded {name}")
        nf[name] = row
    for name in lf:
        if name not in fields:
            said.append(f"dropped field {name}")
    for key, info in keys.items():
        old = lk.get(key)
        row = {"files": list(info["files"])}
        if old is None:
            row["kind"] = "guess:" + suggest_key(key, info.get("seen", ()))
            said.append(f"new key {key} ({row['kind']})")
        else:
            row["kind"] = old.get("kind", "guess:" + suggest_key(key, info.get("seen", ())))
            for k in KEEP:
                if k in old:
                    row[k] = old[k]
        nk[key] = row
    for key in lk:
        if key not in keys:
            said.append(f"dropped key {key}")
    out = {k: v for k, v in listed.items() if k not in ("fields", "keys")}
    out["fields"], out["keys"] = nf, nk
    return out, said


def json_marked(listed: dict) -> tuple[list, list]:
    """(settings, ``fr_`` keys) marked ``"json": true``: choices stored as JSON text (task 0671a)."""
    return (sorted(n for n, r in listed.get("fields", {}).items() if r.get("json")),
            sorted(k for k, r in listed.get("keys", {}).items() if r.get("json")))


def json_problems(listed: dict) -> list[str]:
    """A ``json`` mark only on a choice (derived data is never upgraded, so its inside needs no kept example)."""
    out = []
    for part in ("fields", "keys"):
        for name, row in listed.get(part, {}).items():
            if row.get("json") and row.get("kind") != "choice":
                out.append(f"{name} in {LIST} is marked json but is no choice: take the mark off")
    return out


def kind_problems(listed: dict, not_choices) -> list[str]:
    """The list and ``core/compat.NOT_CHOICES`` agree: a setting the summary leaves out is never a choice."""
    out = []
    for name, row in listed.get("fields", {}).items():
        group, _, prop = name.partition(".")
        if row.get("kind") == "choice" and (f"{group}.{prop}" in not_choices or prop in not_choices):
            out.append(f"{name} is marked choice in {LIST} but core/compat.py NOT_CHOICES leaves it out of the "
                       "summary: mark it derived, or take it out of NOT_CHOICES")
    return out
