"""The small looks and the learning projects of the Fresing assets pack (task 0363, study 0344 P10) – plain rules, no Blender.

``blender/assets_looks.py`` asks the registry (``blender/assets.py``) for a pack look under the id a code look has and
falls back to today's code look; this module holds what both sides agree on:

* **Effects** (kind ``effect``): the small looks that are no material of the library –
  ``effect:toolmarks`` (the node group "FR tool marks": a pack group must have every socket of the code group, by
  name), ``effect:weld_bead`` and ``effect:weld_heat`` (the weld's two materials), ``effect:chips_<FAMILY>`` (a chip
  material per workpiece family) – and the **marine** looks, which are library materials (``material:paint_marine_*``,
  ``material:paint_blade_eroded``, so 0360's picker and this plug-in ask the same id).
  A *material-style* effect group takes ``Colour`` (the colour the code look worked out) and gives ``Colour``,
  ``Metallic``, ``Roughness`` and ``Normal`` – the same contract as a library material (``SOCKETS["material"]``) – and
  never holds a BSDF or an Output (the app keeps its own, so Web 3D, the coolant sheen and the welds' paint still find
  the BSDF).
* **Decals**: ``decal:<STICKER KEY>`` is a PNG whose red / green / blue channels are the sticker's three masks (ink,
  field, edge – ``core/decal_art.Art.masks``); it replaces the drawn masks of the sticker with that key.
* **Learning projects**: a ``project:<id>`` row whose id is none of the test tour's sets or lessons. The Learn window
  lists them as "Fresing projects" (hidden without the pack) and opens a COPY of the file; a row that is a code id
  (a tour set) is not listed here – the hub lists those already.
"""

from __future__ import annotations

from . import assets_pack as ap

#: names of the toolmarks group's sockets (``blender/toolmarks.INPUTS`` / ``OUTPUTS``; ``tests/test_assets_small.py``
#: compares them) – a pack group needs all of them
TOOLMARKS_INPUTS = ("Size", "Strength", "Roughness", "Marks roughness", "Normal", "Tangent", "Anisotropic",
                    "Ridge tilt", "Rough change", "Sheen", "Hatch", "Pixel angle", "Metallic", "Satin")
TOOLMARKS_OUTPUTS = ("Has marks", "Ridge", "Roughness", "Normal", "Tangent", "Anisotropic", "Fade", "Metallic", "Level")

WELDS = ("weld_bead", "weld_heat")
#: a marine look is a library material of that id (the same ids as ``materials.build_nodes`` knows them by)
MARINE = {"GROWTH": "paint_marine_growth", "STREAKS": "paint_marine_streaks", "EROSION": "paint_blade_eroded"}

NOTE_NOT_USED = "The pack's look could not be used – the app uses its built-in look."


def effect_ids() -> list[str]:
    """Every code effect id: the tool marks, the two weld materials and one chip material per workpiece family."""
    from . import chips
    return ["toolmarks", *WELDS, *(f"chips_{fam}" for fam in chips.LOOKS)]


def chips_id(family: str) -> str:
    return f"effect:chips_{family}"


def sockets_of(full_id: str) -> dict | None:
    """What a pack node group for ``full_id`` must have (``inputs`` / ``outputs`` socket names), or None when the id
    has no such rule. Material-style effects and the marine looks take 0354's material contract."""
    kind, _, code = full_id.partition(":")
    if kind == "effect" and code == "toolmarks":
        return dict(inputs=TOOLMARKS_INPUTS, outputs=TOOLMARKS_OUTPUTS)
    if (kind == "effect" and code != "toolmarks") or (kind == "material" and code in MARINE.values()):
        s = ap.SOCKETS["material"]
        return dict(inputs=s["inputs"], outputs=s["outputs"])
    if kind in ("material", "finish"):          # task 0360: every library material and finish (0344 2.3's contract)
        s = ap.SOCKETS[kind]
        return dict(inputs=s["inputs"], outputs=s["outputs"])
    return None


def missing_sockets(full_id: str, inputs, outputs) -> list[str]:
    """Plain lines for what a group lacks (empty = it fits). ``inputs`` / ``outputs``: the group's socket names."""
    need = sockets_of(full_id)
    if need is None:
        return [f"{full_id} has no contract for a node group"]
    out = [f"input {n}" for n in need["inputs"] if n not in inputs]
    out += [f"output {n}" for n in need["outputs"] if n not in outputs]
    return out


# ---------------------------------------------------------------------------
# learning projects
# ---------------------------------------------------------------------------

def learning_projects(items, code_projects) -> list:
    """The pack's own learning projects: its usable ``project`` rows whose id is no code project (tour set / lesson),
    sorted by title (the row's id as the title is made from it). ``items``: ``Registry.items("project")``;
    ``code_projects``: the code ids of that kind."""
    code = set(code_projects)
    rows = [a for a in items if a.id.split(":", 1)[1] not in code]
    return sorted(rows, key=lambda a: (a.id.split(":", 1)[1].lower(), a.id))


def title_of(asset) -> str:
    """"learn_first_steps" -> "Learn first steps": the title of a pack project in the list."""
    code = asset.id.split(":", 1)[1].replace("_", " ").replace("-", " ").strip()
    return (code[:1].upper() + code[1:]) if code else asset.id


def copy_name(asset) -> str:
    """The file name of the project's copy ("Fresing project <id>.blend"), plain characters only."""
    code = "".join(c if c.isalnum() or c in "-_" else "_" for c in asset.id.split(":", 1)[1])
    return f"Fresing project {code}.blend"


def numbered_name(name: str, taken) -> str:
    """``name`` if it is free, else "Fresing project x (2).blend", "(3)" … ``taken``: the names already in the folder
    (compared without capitals, as Windows does). A copy never takes the place of a file the user saved."""
    low = {t.lower() for t in taken}
    if name.lower() not in low:
        return name
    stem, dot, ext = name.rpartition(".")
    if not dot:
        stem, ext = name, ""
    n = 2
    while True:
        cand = f"{stem} ({n}){'.' + ext if ext else ''}"
        if cand.lower() not in low:
            return cand
        n += 1


def decal_masks_ok(shape) -> bool:
    """A pack decal's picture must be at least 16 x 16 and at most 4096 x 4096 (as the drawn stickers)."""
    try:
        h, w = int(shape[0]), int(shape[1])
    except (TypeError, ValueError, IndexError):
        return False
    return 16 <= h <= 4096 and 16 <= w <= 4096
