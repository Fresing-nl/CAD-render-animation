"""Task 0863e: the row "Real sun for this place" in 5 Scene & Render > Background & surroundings (what it does: place_sun.py)."""

from __future__ import annotations

from ..core import geo
from ..core import place_sun as core
from . import place_sun, weather


def draw(layout, context) -> None:
    """The row in Background & surroundings; ticked, its settings under it."""
    from .ui import fold, hint, split_props, wrap
    scene = context.scene
    if weather.place(scene) != "sky":
        return
    w = place_sun.settings(scene)
    layout.prop(w, "real_sun")
    if not w.real_sun:
        return
    from .ops_scene import draw_start_scene
    box = layout.box()
    real = core.from_settings(w)
    col = split_props(box)
    col.prop(w, "real_place")
    row = col.row(align=True)
    row.prop(w, "real_day", text="Date")
    row.prop(w, "real_month", text="")
    col.prop(w, "real_year", text="Year")
    row = col.row(align=True)
    row.prop(w, "real_clock", text="Time")
    row.prop(w, "real_hour", text="", slider=True)
    if real is None:
        hint(box, context, "Paste a map link or type the coordinates. Until then the sun stays as it is.", inset=12)
    else:
        wrap(box, context, core.words(real, w.real_hour), icon="LIGHT_SUN", inset=12)
        hint(box, context, core.day_words(real), inset=12)
    col = split_props(box)
    col.prop(w, "real_film")
    row = col.row(align=True)
    row.active = w.real_film
    row.prop(w, "real_to_clock", text="Until")
    row.prop(w, "real_to_hour", text="", slider=True)
    if w.real_film and real is not None:
        hint(box, context, core.run_words(place_sun.film_run(scene)) + ("" if not scene.get(weather.STEP_TAG) else
                                                             " again after a change"), inset=12)
    body = fold(box, "fr_real_sun_more", "Clock and north", "TIME")
    if body:
        col = split_props(body)
        col.prop(w, "real_zone", text="Clock")
        if w.real_zone == "OTHER":
            col.prop(w, "real_offset", text="Ahead of UTC")
        if real is not None:
            guess = core.zone_for(w.real_lat, w.real_lon)
            unsure = not guess[2] and w.real_zone == guess[0] and abs(w.real_offset - guess[1]) < 1e-3
            hint(body, context, core.clock_words(real, w.real_hour) +
                 (". A guess from the longitude: check it" if unsure else ""), inset=12)
        col = split_props(body)
        col.prop(w, "real_north", text="North")
        col.prop(w, "real_arrow", text="North arrow")
    from . import day_weather
    day_weather.draw(box, context)
    draw_start_scene(box, context, ["weather"])
    # what is wrong comes last: nothing above it moves
    if place_sun.STATE["said"]:
        wrap(box, context, place_sun.STATE["said"], icon="ERROR", inset=12)
    ask = place_sun.question(w)
    if ask is not None:
        wrap(box, context, ask.message, icon="QUESTION" if ask.status == "ask" else "ERROR", inset=12)
        for i, (lat, lon) in enumerate(ask.choices):
            box.operator("fresing.sun_place", text=geo.in_words(lat, lon)).choice = i
