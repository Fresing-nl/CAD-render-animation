"""Task 0577: a draft of a proposed scene made by the site render kit itself (site/render_kit/make_site_pictures.py)
on the app of v0.2.403, with the small kit changes the report proposes patched in for the run:

- WEATHER gets the app's newer presets (Sunset, Sunrise, Thunderstorm, Sea mist, Hot and calm) – one dict in the kit;
- ``ocean = <type id>`` (e.g. SEVERE_STORM) sets the sea's ocean type after the weather – three lines in set_weather;
- ``explode = <0-100>`` makes one exploded view of the whole model (the app's own guess of the kind, as the
  Exploded views window's Explode button) and shows it at that % for the stills – a few lines after the pose.

    ~/venv/bin/python tasks/0577/kit_draft.py <app folder (v0.2.403)> <models dir> <models.ini> <out> <section>

The ini's [settings] give 2560 x 1440 at quality draft: the app renders 50 % = 1280 x 720, 48 samples, on the processor.
"""
import os
import sys

APP, MODELS, INI, OUT, ONLY = sys.argv[1:6]
sys.path.insert(0, APP)
REPO = APP          # the kit next to the app it loads (its load_app puts the folder above the kit first on sys.path)
sys.path.insert(0, os.path.join(REPO, "site", "render_kit"))
import importlib  # noqa: E402

import bpy  # noqa: E402,F401
import make_site_pictures as msp  # noqa: E402

msp.WEATHER.update({"SUNRISE": "Sunrise", "SUNSET": "Sunset", "THUNDERSTORM": "Thunderstorm", "SEA_MIST": "Sea mist",
                    "HOT_CALM": "Hot and calm"})
_set_weather = msp.set_weather
_EXTRA = {}


def set_weather(pkg, scene, preset):
    _set_weather(pkg, scene, preset)
    if _EXTRA.get("ocean"):
        scene.fresing.sea.type = _EXTRA["ocean"]
        print("  ocean:", _EXTRA["ocean"])


msp.set_weather = set_weather
_set_scene = msp.set_scene


def set_scene(pkg, scene, m, size):
    _EXTRA.clear()
    _EXTRA.update({k: m[k] for k in ("ocean", "explode", "explode_kind") if m.get(k)})
    _set_scene(pkg, scene, m, size)
    if m.get("explode") and not m.get("project"):
        _explode(pkg, scene)


def _explode(pkg, scene):
    """After the start scene is stored (states.save_shot puts a shown exploded view back – task 0480f), before the
    cameras are made, so they frame the parts taken apart."""
    xviews = importlib.import_module(pkg.__name__ + ".blender.xviews")
    v = scene.fresing.exploded_views.add()
    v.name = "Site: apart"
    v.target = ""
    v.kind = _EXTRA.get("explode_kind") or xviews.guess_kind(scene, "")
    n = xviews.explode(scene, v)
    xviews.show_view(scene, v, float(_EXTRA["explode"]) / 100.0)
    bpy.context.view_layer.update()
    print("  exploded view:", v.kind, _EXTRA["explode"], "%,", n, "pieces")


_refresh = msp.refresh_start_shot


def refresh_start_shot(pkg, scene, m):
    _refresh(pkg, scene, m)
    if _EXTRA.get("explode"):
        _explode(pkg, scene)


msp.refresh_start_shot = refresh_start_shot
msp.set_scene = set_scene
os.makedirs(OUT, exist_ok=True)
code = msp.run(MODELS, OUT, INI, small=False, only=ONLY, cpu=True)
print("KIT EXIT", code)
