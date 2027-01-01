"""The weather lesson (task 0299): the test crane on the quay – Weather & time on, a preset from its picture, a change
to a thunderstorm in a video at the playhead. 5 steps, including a typed weather report.

The test tour's set "Weather and time of day" runs these steps first (``tour.build_weather``): its stop "Thunderstorm
in a video" plays the animation the lesson made. Each ``do`` is the button's own call.
"""

from __future__ import annotations

import bpy

from ...core import weather as core_weather
from ..lesson import Lesson, Step, import_model, lesson

PRESET = "GREY_NORTH_SEA"
PRESET_TEXT = "Grey sea"               # its button's text under the picture (ui_weather.SHORT)
CHANGE_TO = "THUNDERSTORM"
CHANGE_SECONDS = 4.0
ANIM = "Weather"                       # the animation Add at playhead makes (weather.CHANGE_ANIM)


def _on(scene):
    """Tick Weather & time, on the Quayside (the weather shows outdoors)."""
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = "QUAY"
    s.weather.enabled = True


def _weather_on(scene) -> bool:
    """Weather & time ticked, outdoors (task 0766, helper B: ticked over a Solid colour background, nothing shows)."""
    s = scene.fresing
    return bool(s.weather.enabled) and s.background in core_weather.OUTDOOR


def _weather_why(scene) -> str:
    s = scene.fresing
    if s.weather.enabled and s.background not in core_weather.OUTDOOR:
        return ("Not yet: the weather shows only outdoors – set Background (5 Scene & Render > Background & "
                "surroundings) to Quayside")
    return ""


def _report(scene):
    from .. import day_weather, place_sun
    from ...core.weather_map import Report
    place_sun.set_up_example(scene)
    scene.fresing.weather.real_film = False
    form = bpy.context.window_manager.fresing_day
    form.shown = True
    day_weather._fill(form, Report(cloud=90, sight=0.3, wind_from=135))
    if bpy.ops.fresing.day_weather() != {"FINISHED"}:
        raise RuntimeError(form.message)


def _preset(scene):
    res = bpy.ops.fresing.weather_preset(name=PRESET)
    if res != {"FINISHED"}:
        raise RuntimeError(f"the preset button returned {res}")


def _change(scene):
    w = scene.fresing.weather
    w.change_to = CHANGE_TO
    w.change_seconds = CHANGE_SECONDS
    scene.frame_set(scene.frame_start)
    res = bpy.ops.fresing.weather_change()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add at playhead returned {res}")


def _has_change(scene) -> bool:
    return any(b.kind == "WEATHER" and b.wx_lightning > 0.0 for a in scene.fresing.animations for b in a.blocks)


WEATHER = lesson(Lesson(
    "weather", "Weather: a storm rolls in",
    "Weather & time on the quay, a ready-made weather from its picture, a change to a thunderstorm at the playhead",
    [
        Step("import.step", "Import the model",
             "Import STEP… read the test crane. It stands still, every part in its CAD place.",
             more="The weather works outdoors: on the Open sea, the Vessel deck, the Quayside and Sky.",
             do=import_model("weather"), done=lambda sc: sc.fresing.model_count > 0),
        Step("scene.weather", "Weather & time on",
             "Set Background to Quayside (5 Scene & Render > Background & surroundings), then tick Weather & time. "
             "The crane stands on the quay; the sky follows the clock.",
             more="Unticked, everything looks exactly as without it. The first time it starts from your own sky, so "
                  "nothing jumps.",
             do=_on, done=_weather_on, why=_weather_why),
        Step("scene.day_weather", "Fog from a report",
             "Under Background & surroundings tick Real sun for this place, type 51.95 N 4.13 E and tick Weather of "
             "that day. Set Sight to 0.3 km and Wind from to 135°. Click Use this weather.",
             more="That is 300 metres of sight and a south-east wind. No forecast is needed.",
             do=_report, done=lambda sc: sc.fresing.weather.real_sun and sc.fresing.weather.wind_from == 135 and
             (sc.fresing.weather.visibility == 300 or sc.fresing.weather.preset != "CUSTOM"),
             point={"panel": "FRESING_PT_scene", "prop": "real_sun"}),
        Step("scene.weather_presets", "Pick a weather",
             "Under Presets, click Grey sea: overcast, a strong breeze, drizzle; the crane gets wet.",
             more="A preset sets every value below it (clock, clouds, rain, wind …). Change any of them afterwards: "
                  "the preset then reads Own settings.",
             do=_preset, done=lambda sc: _weather_on(sc) and sc.fresing.weather.preset != "CUSTOM",
             # task 0446 (B1 "seen once"): the glow sat on Clear day, the first picture of the function's button
             point={"panel": "FRESING_PT_weather", "fold": "fr_weather_presets", "button": "fresing.weather_preset",
                    "text": PRESET_TEXT}),
        Step("animation.weather_change", "A storm rolls in, in a video",
             f"With the playhead at the start: Change to Thunderstorm, Over {CHANGE_SECONDS:g} s, then Add at "
             "playhead. Build & play shows the storm coming, lightning flashing.",
             more="Add at playhead puts a Weather & time step in the animation (it makes one when there is none). "
                  "Move the playhead later and add another change: the storm can pass again.",
             do=_change, done=_has_change,
             point={"panel": "FRESING_PT_weather", "button": "fresing.weather_change", "text": "Add at playhead"}),
    ]))
