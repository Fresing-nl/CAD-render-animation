"""Which modules' classes the app registers, found by name (task 0585e).

Every top-level module of ``fresing_render/blender/`` whose source has a line starting with ``CLASSES =`` (or
``PANELS =``) is found here: its ``CLASSES`` and then its ``PANELS`` are registered. A new module needs no edit of
``fresing_render/__init__.py`` – give it a ``CLASSES`` tuple and it is registered at the next start.

- **Opting out:** a module whose own ``register()`` registers its classes says ``REGISTERS_ITSELF = True`` (props,
  decals, welds, measure, gear_window, ops_gear_nodes).
- **Order:** the modules of ``BEFORE_0585E`` first, in that order – the chain ``__init__.py`` had until 0.2.451, kept so
  nothing moved –, then every other module sorted by name. A class two modules list is registered once, at its first
  place. Where it shows is decided after this, in ``fresing_render._all_classes``: the Fresing tab's panels by
  ``core/places.py``, the left panel's in its own order. So a new module never needs a place in this list; only a
  module that must come before an older one (it defines a property group an older module's class uses) is put in.
- The module is found by its text, not imported, so nothing is imported only to ask whether it registers something.
"""

from __future__ import annotations

from functools import lru_cache
import importlib
import os
import re

# The chain of ``__init__.py`` up to 0.2.451 (task 0585e): the module that listed each class, in the chain's order
# (``ui`` with ui_vessel_motion / ui_weather / ui_house right after it, as its Looks list had them; the Fresing tab's
# panels are placed by core/places.py whatever their place here). Do not add to it: a module not in it comes after it,
# by name. A name whose module is gone is simply skipped.
BEFORE_0585E = (
    "updates", "ui_header", "ui_topbar", "editors", "quiet", "context_menu", "pick", "place", "ops_place", "ops_copy",
    "ui_place", "welcome", "gpu_choice", "ui_tour", "ui_lesson", "ops_tour", "prefs", "ops_import", "ops_main",
    "ops_motion", "ops_cylinders", "joint_show", "part_show", "ops_part_show", "ops_linkages", "ops_panels",
    "ops_rule_sets", "ops_surroundings", "ops_scene", "ops_machining", "ops_gcode", "ops_doublearm", "ops_coolant",
    "ops_waycover", "ops_flex", "ops_drawn", "ops_route", "ops_paths", "ops_paths_sea", "ops_spool", "ops_tracks",
    "ops_decals", "ops_video", "ops_callouts", "ops_clash", "ops_fade", "ops_section", "ui_section", "ops_toolpath",
    "ops_web3d", "ops_product_video", "ui", "ui_decals", "ui_vessel_motion", "ui_weather",
    "ui_house", "ui_web3d", "ui_motion", "ui_machining", "ui_gcode", "ui_coolant", "ui_waycover", "ui_flex", "ui_paths",
    "ui_spool", "ui_tracks", "ui_video", "ui_callouts", "ops_people", "ui_people", "ui_clash", "ui_fade", "ops_queue_schemes",
    "ops_queue_pc", "ops_vessel_motion", "ops_vessel_work", "ops_weather", "ops_demo", "ops_house", "ops_toolbox",
    "ops_tc_person", "ops_lifting", "ops_lifting_rig", "ui_lifting", "ui_lifting_make", "ops_lifting_make", "ops_usage",
    "ui_usage", "about", "apptools", "ops_backups", "project_name", "ui_left", "app_layout", "ui_app_layout",
    "ops_make", "ops_render_view", "ops_settings", "ui_settings", "ops_assets", "assets_install", "ops_libraries",
    "ops_library_keep", "online", "travel_check", "lib_blendkit", "ops_locations", "form_window", "first_setup",
    "view_start", "ops_welds", "ui_welds", "import_settings", "ops_lead_motions", "ui_lead_motions", "ops_material_picker",
    "ui_material_picker", "ops_asset_picker", "lib_polyhaven", "ops_texture_folder", "ops_measure", "ui_measure",
    "ops_export_mesh", "keys", "ops_liquid", "ops_sea", "ui_sea", "app_colour", "side_look", "ops_xviews", "ui_xviews",
    "freeways", "xview_client", "render_pace", "parts_list", "ops_anim_bars", "ops_from_project", "ops_camera_path",
    "ops_anim_presets", "ops_gear", "view_nav", "search_window", "ops_sales", "ops_setup", "ops_setup_crane",
    "ui_setup",
)

_DECLARES = re.compile(r"^(CLASSES|PANELS)\s*[:=]", re.M)
_OPTS_OUT = re.compile(r"^REGISTERS_ITSELF\s*=\s*True\b", re.M)
_TEXTS: dict = {}          # folder -> {module name: its text}, read once a start (task 0585f)


def texts(folder: str | None = None) -> dict:
    """{module name: source text} of every top-level module of ``folder`` (``blender/`` by default), read ONCE and
    kept: the scans for ``CLASSES``, ``SETTINGS_SECTIONS`` and ``PREFS`` share it (one read of ~400 files a start)."""
    folder = os.path.abspath(folder or os.path.dirname(os.path.abspath(__file__)))
    got = _TEXTS.get(folder)
    if got is None:
        got = {}
        for entry in sorted(os.listdir(folder)):
            if not entry.endswith(".py") or entry.startswith("_"):
                continue
            try:
                with open(os.path.join(folder, entry), encoding="utf-8") as f:
                    got[entry[:-3]] = f.read()
            except OSError:
                continue
        _TEXTS[folder] = got
    return got


def declaring(pattern, folder: str | None = None, word: str = "") -> list[str]:
    """The module names (sorted) whose text has a match of ``pattern`` (a compiled regex or a string, ``re.M``) – e.g.
    ``^SETTINGS_SECTIONS\\s*[:=]`` (ui_settings) or ``^PREFS\\s*[:=]`` (prefs.gather). ``word``: a word every match
    holds – looked for first, which spares most texts the slow pattern (77 -> 8 ms a scan, task 0880b)."""
    rx = re.compile(pattern, re.M) if isinstance(pattern, str) else pattern
    return [name for name, text in sorted(texts(folder).items()) if word in text and rx.search(text)]


def found(folder: str) -> list[str]:
    """The module names in ``folder`` (top level only) that declare ``CLASSES`` or ``PANELS`` and do not opt out,
    in registration order: ``BEFORE_0585E`` first, then the rest by name."""
    return list(_found(os.path.abspath(folder)))


@lru_cache(maxsize=8)
def _found(folder: str) -> tuple:
    # The source snapshot is fixed for the session. Registration asks twice and
    # unregister once more. Keep only the names, never the classes themselves.
    names = [name for name, text in sorted(texts(folder).items())
             if ("CLASSES" in text or "PANELS" in text) and _DECLARES.search(text)
             and not ("REGISTERS_ITSELF" in text and _OPTS_OUT.search(text))]
    known = [n for n in BEFORE_0585E if n in names]
    return tuple(known + sorted(n for n in names if n not in BEFORE_0585E))


def classes(package: str | None = None, folder: str | None = None) -> list:
    """Every class of the found modules, in order, each once (``CLASSES`` then ``PANELS`` of each module)."""
    package = package or __package__
    folder = folder or os.path.dirname(os.path.abspath(__file__))
    out, seen = [], set()
    for name in found(folder):
        mod = importlib.import_module(f"{package}.{name}")
        for attr in ("CLASSES", "PANELS"):
            for cls in getattr(mod, attr, ()) or ():
                if cls not in seen:
                    seen.add(cls)
                    out.append(cls)
    if package == __package__:
        from . import prefs, props
        held = set(props.all_classes())       # task 0880b: a module's groups for the project, registered by props
        out = [c for c in out if c not in held]
        prefs.gather()        # task 0585f: every module's PREFS onto FRESING_AP_prefs, before anything is registered
    return out
