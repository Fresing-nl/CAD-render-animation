"""Task 0746: surroundings first, the machine later – ONE answer to "is there something to work with".

A project with only surroundings (a workshop, a terrain, a house, a background with something in it) is not empty.
Three questions, each asked the same way everywhere:

* ``machine`` – a model the user imported (1 Import counts these): not the workshop's own doors and cranes
  (``maker_workshop.NOT_MACHINE``). 2 Structure, 3 Looks and 8 Lifting plan need one, and so do the outputs made of
  the machine (product video, turntable, 3D page, instructions, exploded views).
* ``model`` – any model root, the doors and the cranes too (they have joints and lead motions): 4 Motion and
  6 Animation (``scene.fresing.model_count``, which ``tree.rebuild`` / ``tree.count_models`` keep). Railway tracks count
  too (task 0905e2): a train drives on them with no machine in the project.
* ``anything`` – a model or a place: 5 Scene & Render, 7 Render queue, Make > Picture, Animation and Queue.

Nothing here is saved in the project; every answer is read from what is there (cheap: kept roots, marks)."""

from __future__ import annotations

import numpy as np

MACHINE, MODEL, ANYTHING = "machine", "model", "anything"

# section -> what it needs (a section not named here: 1 Import, always there)
SECTION_NEEDS = {
    "FRESING_PT_structure": MACHINE,
    "FRESING_PT_looks": MACHINE,
    "FRESING_PT_motion": MODEL,
    "FRESING_PT_scene": ANYTHING,
    "FRESING_PT_animation": MODEL,
    "FRESING_PT_queue": ANYTHING,
    "FRESING_PT_lifting": MACHINE,
}
# Make's outputs (``ui_top.OUTPUTS`` keys) that work on the place alone; every other one needs a machine
PLACE_OUTPUTS = ("still", "anim", "queue")

NO_MODEL = "Import a model first (1 Import)."
EMPTY_TABS = "Import a model first – 1 Import. Then tabs 2–8 light up."
PLACE_TABS = "No machine yet – 1 Import brings it in. 2 Structure, 3 Looks and 8 Lifting plan need one."
NEXT_PLACE = "Next: 1 Import – bring in the machine, or render the place as it is."


def machines(scene) -> list:
    """The model roots that are machines (the workshop's doors and cranes left out), kept per file state."""
    from . import maker_workshop, panel_cache
    return [r for r in panel_cache.model_roots(scene) if "fr_bridge" not in r and not any(t in r for t in maker_workshop.NOT_MACHINE)]


def machine_count(scene) -> int:
    if scene is None or not hasattr(scene, "fresing"):
        return 0
    return len(machines(scene))


def place_kinds(scene) -> list:
    """What the place is made of: "workshop", "terrain", "house", "rails", "background" (in that order; [] = none)."""
    if scene is None or not hasattr(scene, "fresing"):
        return []
    out = []
    try:
        from . import maker_workshop
        if maker_workshop.has_workshop(scene):
            out.append("workshop")
    except Exception:  # noqa: BLE001 – a question the panel asks never breaks it
        pass
    try:
        from . import maker_terrain
        if maker_terrain.collection(scene) is not None:
            out.append("terrain")
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import house_import
        if house_import.has_house(scene):
            out.append("house")
    except Exception:  # noqa: BLE001
        pass
    if has_rails(scene):
        out.append("rails")
    s = scene.fresing
    from ..core import surroundings as env
    if s.background in env.BUILT or (s.background == "HDRI" and s.hdri_path):
        out.append("background")
    return out


def has_rails(scene) -> bool:
    """Task 0905e2: tracks a train can drive on, or a train."""
    try:
        from . import rails
        return len(scene.fresing.trains) > 0 or bool(rails.text(scene))
    except Exception:  # noqa: BLE001 – a question the panel asks never breaks it
        return False


def has_place(scene) -> bool:
    return bool(place_kinds(scene))


def has(scene, need: str) -> bool:
    """Is there what ``need`` (MACHINE, MODEL, ANYTHING) asks for?"""
    if scene is None or not hasattr(scene, "fresing"):
        return False
    if need == MACHINE:
        return machine_count(scene) > 0
    if scene.fresing.model_count > 0:
        return True
    return has_rails(scene) if need == MODEL else has_place(scene)


def section_ok(scene, sec: str) -> bool:
    need = SECTION_NEEDS.get(sec)
    return need is None or has(scene, need)


def output_ok(scene, key: str) -> bool:
    return has(scene, ANYTHING if key in PLACE_OUTPUTS else MACHINE)


def output_why(scene, key: str) -> str:
    """'' when the output can be made, else the sentence why not."""
    if output_ok(scene, key):
        return ""
    if key in PLACE_OUTPUTS:
        return NO_MODEL
    if has(scene, ANYTHING):
        return "This one is made of the machine: import a model first (1 Import). Picture and Animation can show " \
               "the place as it is."
    return NO_MODEL


def tabs_hint(scene) -> str:
    """The grey line under the section tabs ('' = none)."""
    if machine_count(scene) > 0:
        return ""
    return PLACE_TABS if has(scene, ANYTHING) else EMPTY_TABS


def import_status(scene) -> str:
    """1 Import's header: the machines only (never the doors or cranes); '' in an empty project."""
    roots = machines(scene)
    if len(roots) == 1:
        from . import project_name
        return project_name.label(roots[0], scene)
    if roots:
        from ..core.words import plural
        return plural(len(roots), "model")
    return "no model yet" if has(scene, ANYTHING) else ""


# ------------------------------------------------------------------------------------------- what a camera frames

def _box_points(obs) -> list:
    pts = []
    for ob in obs:
        if ob.type != "MESH" or ob.data is None or ob.hide_render:
            continue
        mw = np.array(ob.matrix_world)
        bb = np.array([list(c) + [1.0] for c in ob.bound_box])
        pts.append((mw @ bb.T).T[:, :3])
    return pts


def place_points(scene) -> np.ndarray | None:
    """Box corners of the place for a camera with no machine to frame: the workshop (with its doors and cranes), else
    the terrain, else the doors and cranes alone; None when there is nothing of these (the camera keeps its default)."""
    from . import build, maker_workshop
    pts: list = []
    coll = maker_workshop.collection(scene, make=False) if maker_workshop.has_workshop(scene) else None
    if coll is not None:
        pts += _box_points(coll.all_objects)
    roots = set(build.model_roots(scene))
    if roots:
        memo: dict = {}
        pts += _box_points(ob for ob in build.iter_parts(scene) if build.model_root_of(ob, memo) in roots)
    if not pts:
        from . import maker_terrain
        tcoll = maker_terrain.collection(scene)
        if tcoll is not None:
            pts += _box_points(tcoll.all_objects)
    return np.concatenate(pts) if pts else None


# ------------------------------------------------------------------------------------------- after the first import

def _room_of(scene, roots) -> str | None:
    """The name of the workshop room the machines stand in wholly (their parts' box, seen from above), else None."""
    from ..core import workshop as W
    from . import build, maker_workshop as MW
    ws = MW.get(scene)
    if ws is None or not roots:
        return None
    want, memo = set(roots), {}
    parts = [ob for ob in build.iter_parts(scene) if build.model_root_of(ob, memo) in want]
    if not parts:
        return None
    mn, mx = build.world_bounds(parts)
    corners = [(mn[0], mn[1]), (mx[0], mn[1]), (mx[0], mx[1]), (mn[0], mx[1])]
    for r in sorted(W.layout(ws), key=lambda r: r.area):         # the smallest room that holds it
        if all(MW._inside(c, r.outline) for c in corners):
            return r.room.name or "the workshop"
    return None


def after_import(scene, first: bool) -> str:
    """Task 0746: after the first machine came into a project that has a place. A terrain without a pad gets one under
    the machine (in the import's own undo step); a pad the user has is left alone. Returns the words to add to the
    import's message ('' = nothing to say)."""
    if not first or machine_count(scene) == 0:
        return ""
    words = []
    from . import maker_terrain as MT
    if MT.current(scene) is not None:
        if not MT.pad_settings(scene):
            if MT.fit_pad(scene):
                words.append("The terrain has a level pad under it now.")
        elif MT.pad_off(scene):
            words.append("It is not on the terrain's level pad: Fit the pad moves the pad under it.")
    from . import maker_workshop as MW
    if MW.has_workshop(scene):
        room = _room_of(scene, machines(scene))
        from . import maker_site                      # task 0630b: its building's floor goes under it
        try:
            said = maker_site.machine_placed(scene)
        except Exception:  # noqa: BLE001 – the import never stops for it
            said = ""
        if said:
            words.append(said)
        if room:
            words.append(f"It stands inside {room}.")
        else:
            words.append("It does not stand inside the workshop: Place the machine (Surroundings maker, Workshop) "
                         "puts it in a room.")
    return " ".join(words)


def pad_line(scene) -> tuple:
    """(text, is a problem) for the terrain page's pad line: what is true now."""
    from . import maker_terrain as MT
    if not MT.pad_settings(scene):
        from . import maker_area                         # task 0860h: a generated yard, quay or field has its own
        r = maker_area.record(scene)
        if r is not None and machine_count(scene):
            return "The machine stands on the level ground of its " + r["kind"], False
        if machine_count(scene) == 0:
            return "No level pad yet – the first machine you import gets one", False
        return "No level pad yet – Fit the pad makes one under the machine", False
    if MT.pad_off(scene):
        up = MT.pad_step(scene)                       # task 0834c: over or under it, not only beside it
        if up:
            from ..core import units
            return (f"The machine stands {units.show(abs(up), 'distance')} {'over' if up > 0 else 'under'} its pad: "
                    "fit it"), True
        return "The machine has moved off its pad", True
    if machine_count(scene) == 0:
        return "A level pad, no machine on it yet", False
    return "The machine stands on its level pad", False
