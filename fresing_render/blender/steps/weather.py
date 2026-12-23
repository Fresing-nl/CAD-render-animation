"""Weather & time (task 0585g; number 12; task 0109): keyed after the loop over the steps (``weather.bake``)."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    from .. import weather
    return weather.step_label(b)


def bake(k, b, f0, f1) -> None:
    k.wx_blocks.append(b)


def draw(context, box, col, scene, a, b) -> None:
    """The settings of a Weather & time step (task 0109): the weather at its end."""
    from ...core import weather as wx_core
    from .. import units_fields as UF
    from .. import weather
    from ..ui import hint, split_props, where, wrap
    if not weather.enabled(scene):
        wrap(box, context, f"Weather & time is off ({where('weather')}): Build & play switches it on.", icon="INFO",
             inset=12)
    st = weather.state_before(scene, a, b)
    hint(box, context, "From " + wx_core.words(st, weather.place(scene)) + ". To:", inset=12)
    col = split_props(box)
    col.prop(b, "wx_preset", text="To")
    col.prop(b, "wx_hour", text=f"Time ({wx_core.clock(b.wx_hour)})")
    col.prop(b, "wx_clouds", text="Clouds")
    col.prop(b, "wx_low_clouds", text="Low clouds")
    col.prop(b, "wx_visibility", text="Visibility (m)")
    col.prop(b, "wx_rain", text="Rain")
    col.prop(b, "wx_wet", text="Wet")
    col.prop(b, "wx_snow", text="Snow")
    col.prop(b, "wx_snow_cover", text="Snow layer")
    col.prop(b, "wx_wind", text="Wind (Bft)")
    col.prop(b, "wx_wind_from", text="Wind from")
    UF.prop(col, b, "wx_drop_size", text="Drop size")       # task 0299
    col.prop(b, "wx_hail", text="Hail")
    col.prop(b, "wx_mist", text="Sea mist")
    col.prop(b, "wx_heat", text="Heat")
    col.prop(b, "wx_lightning", text="Lightning")
    col.prop(b, "wx_flash_at", text="Flash at (s)")



def add(context, a, b) -> None:
    from .. import weather
    b.duration = 5.0
    b.easing = "SMOOTH"                       # task 0299: no kink where the change starts and ends
    weather.step_init(context.scene, a, b)


TIME_LINE = OnTimeLine(STATE, ("weather",))

KINDS = (Kind("WEATHER", 12, "Weather & time", "Changes the weather and the time of day over the step: day to dusk, the "
              "rain starting, the fog lifting (5 Scene & Render > Weather & time)", "OUTLINER_DATA_LIGHTPROBE",
              label_of=label, bake=bake, draw=draw, add=add, time_line=TIME_LINE),)
