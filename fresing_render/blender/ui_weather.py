"""Side panel: 5 Scene & Render > Weather & time (task 0109). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import units_text as ut
from . import units_fields as UF
from ..core import weather as core
from . import build, weather
from .ui import _has_project, _Panel, fold, gap, header_status, hint, plural, split_props, steps, wrap

PLACE_WORDS = {
    "photo": "With a 360° photo the photo keeps its own sun and sky: the time of day and the clouds are not used. Rain, "
             "snow, wind and the wet look work.",
    "indoor": "Indoors (studios, halls, a plain background) nothing falls and the sky is not seen: only work lights "
              "are used. Pick the Open sea, the Vessel deck, the Quayside or Sky under Background & surroundings for "
              "the weather.",
}


# the presets' pictures (task 0299): drawn once from their numbers (core/weather_thumbs.py), kept as preview icons.
# task 0452 (B4 row 19): one name per preset – the word under a picture is the list's (core.PRESETS)
GRID_COLUMNS = 3
_THUMBS: dict = {}


def thumb(name: str) -> int:
    """The icon number of a preset's picture (0 when it cannot be made: a background Blender)."""
    try:
        coll = _THUMBS.get("coll")
        if coll is None:
            from bpy.utils import previews
            from ..core import weather_thumbs
            coll = previews.new()
            for key, img in weather_thumbs.presets().items():
                pv = coll.new(key)
                h, w = img.shape[:2]
                flat = weather_thumbs.for_blender(img)
                pv.image_size = (w, h)
                pv.image_pixels_float = flat
                pv.icon_size = (w, h)
                pv.icon_pixels_float = flat
            _THUMBS["coll"] = coll
        return coll[name].icon_id if name in coll else 0
    except Exception:  # noqa: BLE001 - a picture never stops the panel
        return 0


def free_thumbs() -> None:
    coll = _THUMBS.pop("coll", None)
    if coll is not None:
        from bpy.utils import previews
        previews.remove(coll)


_PICK_ITEMS: list = []                 # (kept: Blender needs the items of a dynamic list to stay alive)


def _pick_items(self, context):
    _PICK_ITEMS[:] = [(k, core.PRESETS[k][0], core.PRESETS[k][1], thumb(k), core.PRESET_NUMBER[k])
                      for k in core.PRESET_ORDER]
    return _PICK_ITEMS


def _pick_get(self) -> int:
    try:
        return core.PRESET_NUMBER.get(bpy.context.scene.fresing.weather.preset, 0)
    except AttributeError:
        return 0


def _use_later(name: str):
    """The picture's click runs the preset button's own operator (its undo step), from a timer: a property's setter
    may not run an operator."""
    def run():
        wm = bpy.context.window_manager
        win = wm.windows[0] if wm is not None and len(wm.windows) else None
        try:
            if win is not None:
                with bpy.context.temp_override(window=win):
                    bpy.ops.fresing.weather_preset("EXEC_DEFAULT", True, name=name)
            else:
                bpy.ops.fresing.weather_preset(name=name)
        except Exception:  # noqa: BLE001 - a click never breaks the app
            pass
        return None
    return run


def _pick_set(self, value: int) -> None:
    name = next((k for k, n in core.PRESET_NUMBER.items() if n == value), None)
    if name is not None:
        bpy.app.timers.register(_use_later(name), first_interval=0.0)


def register_props() -> None:
    from .day_weather import FRDayWeather
    bpy.types.WindowManager.fresing_day = bpy.props.PointerProperty(type=FRDayWeather, options={"SKIP_SAVE"})
    bpy.types.WindowManager.fresing_weather_pick = bpy.props.EnumProperty(
        name="Weather", items=_pick_items, get=_pick_get, set=_pick_set,
        description="Click the picture to see every ready-made weather as a picture; click one to use it (every "
                    "control below follows)")


def unregister_props() -> None:
    if hasattr(bpy.types.WindowManager, "fresing_day"):
        del bpy.types.WindowManager.fresing_day
    if hasattr(bpy.types.WindowManager, "fresing_weather_pick"):
        del bpy.types.WindowManager.fresing_weather_pick


def draw_presets(layout, context, w) -> None:
    """The weather in use as a big picture you click (task 0452: every preset as a picture to pick from), then one
    button per preset with its name (the one in use pressed)."""
    wm = context.window_manager
    if hasattr(wm, "fresing_weather_pick") and thumb(core.PRESET_ORDER[0]):
        layout.template_icon_view(wm, "fresing_weather_pick", show_labels=True, scale=6.0, scale_popup=4.0)
    flow = layout.grid_flow(row_major=True, columns=GRID_COLUMNS, even_columns=True, even_rows=True, align=True)
    for name in core.PRESET_ORDER:
        op = flow.operator("fresing.weather_preset", text=core.PRESETS[name][0], depress=w.preset == name)
        op.name = name


def draw_change(layout, context) -> None:
    """Change to ▸ [preset] over [N s] at the playhead (task 0299): a Weather & time step in two clicks."""
    from . import weather
    scene = context.scene
    s = scene.fresing
    w = s.weather
    box = layout.box()
    box.label(text="Change in a video", icon="TIME")
    col = split_props(box)
    col.prop(w, "change_to", text="Change to")
    col.prop(w, "change_seconds", text="Over")
    box.operator("fresing.weather_change", text="Add at playhead", icon="ADD")
    anim = s.animations[s.animations_index] if 0 <= s.animations_index < len(s.animations) else None
    at = weather.seconds_at(anim, scene.frame_current) if anim is not None else (scene.frame_current - 1) / 25.0
    n = sum(1 for b in anim.blocks if b.kind == "WEATHER") if anim is not None else 0
    where_ = f"'{anim.name}'" if anim is not None else "a new animation 'Weather'"
    hint(box, context, f"At {at:.1f} s of {where_}" + (f" ({plural(n, 'weather change')})" if n else "") +
         ". Then Build & play.", inset=12)
    both = weather.overlaps(anim)            # task 0452 (B4 row 19): changes that run at the same time
    if both:
        wrap(box, context, f"Overlap: {'; '.join(both[:2])} – they blend while both run. Move one if each should "
                           f"finish first", icon="INFO")


_LIGHTS: dict = {"key": None, "n": 0, "at": 0.0}
LIGHTS_AGE = 2.0                       # s: kept between redraws (an undo can change it behind our back)


def light_count(scene) -> int:
    """How many work lights, for the fold's title. Looking walks every object (0.76 ms on the demo) and the panel
    redraws every frame while playing (bug hunt 0118 row 18a): kept until objects come or go, at most 2 s."""
    import time
    from . import weather_sky
    key = (scene.name, len(scene.objects))
    now = time.monotonic()
    if _LIGHTS["key"] != key or now - _LIGHTS["at"] > LIGHTS_AGE:
        _LIGHTS.update(key=key, n=len(weather_sky.work_lights(scene)), at=now)
    return _LIGHTS["n"]


def _work_lights(layout, context) -> None:
    from . import panel_cache
    scene = context.scene
    n = light_count(scene)
    body = fold(layout, "fr_weather_work", f"Work lights ({n})" if n else "Work lights", "LIGHT_SPOT")
    if not body:
        return
    lights = panel_cache.work_lights(scene)            # the fold is open: the lights themselves (kept: task 0875a)
    wrap(body, context, "Select a part (a lamp on the machine), then make it a light:")
    row = body.row(align=True)
    row.operator("fresing.work_light_add", text="Spot", icon="LIGHT_SPOT").kind = "SPOT"
    row.operator("fresing.work_light_add", text="Flood", icon="LIGHT_AREA").kind = "FLOOD"
    for ob in lights[:12]:
        box = body.box()
        row = box.row(align=True)
        part = ob.parent
        row.label(text=(part.get(build.PROP_NAME) or part.name) if part is not None else ob.name,
                  icon="LIGHT_SPOT" if ob.data.type == "SPOT" else "LIGHT_AREA")
        row.operator("fresing.work_light_remove", text="", icon="X").light = ob.name
        row = box.row(align=True)
        row.prop(ob.data, "color", text="")
        row.prop(ob.data, "energy", text="Power")
        if ob.data.type == "SPOT":
            box.prop(ob.data, "spot_size", text="Beam")
    if len(lights) > 12:
        body.label(text=f"… and {len(lights) - 12} more", icon="BLANK1")


def _lamps(layout, context) -> None:
    """Task 0836a: how many lamps of the vehicles here throw real light (a row only when there are any)."""
    scene = context.scene
    if not scene.get("fr_lamps_here"):
        return
    gap(layout)
    layout.label(text="Vehicle lamps that light the ground", icon="LIGHT_SPOT")
    layout.row(align=True).prop(scene.fresing, "lamp_lights", expand=True)


class FRESING_PT_weather(_Panel, bpy.types.Panel):
    bl_label = "Weather & time"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon="OUTLINER_DATA_LIGHTPROBE")

    def draw_header_preset(self, context):
        header_status(self.layout, weather.short(context.scene))

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        w = s.weather
        steps(layout, context, ["Tick 'Weather & time'",
                                "Click a picture: a ready-made weather (sunrise, storm, sea mist, thunderstorm …)",
                                "Change the clock and any value; Live preview shows it",
                                "For a video: put the playhead where the weather should change, pick 'Change to' "
                                "and click Add at playhead; Build & play"],
              key="fr_how_weather", used=bool(w.enabled))
        gap(layout)
        layout.prop(w, "enabled", text="Weather & time")
        from .ops_scene import draw_start_scene             # Build puts the start scene's weather back (task 0160)
        draw_start_scene(layout, context, ["weather"])
        if not w.enabled:
            gap(layout)
            _work_lights(layout, context)
            _lamps(layout, context)
            return
        where = weather.place(scene)
        col = split_props(layout)
        col.prop(w, "preset", text="Preset")
        body = fold(layout, "fr_weather_presets", "Presets", "IMAGE_DATA", closed=False,
                    state=core.PRESETS[w.preset][0] if w.preset in core.PRESETS else "Own settings")
        if body:
            draw_presets(body, context, w)
        layout.operator("fresing.queue_weathers", icon="RENDER_STILL")      # task 0517 (V6)
        gap(layout)
        draw_change(layout, context)
        if where in PLACE_WORDS:
            wrap(layout, context, PLACE_WORDS[where], icon="INFO")
        st = weather.state(scene)

        # -- time of day
        if where == "sky":
            gap(layout)
            el, _az = core.sun_of(st)
            wrap(layout, context, f"Time  {core.clock(st.hour)}  ({core.part_now(st)}, sun {ut.deg(el, 0)})",
                 icon="TIME")
            col = split_props(layout)
            col.prop(w, "real_hour" if st.real else "hour", text="Time")
            col.prop(w, "real_north" if st.real else "north", text="North")
            if st.real is not None:              # task 0863e
                from . import day_weather
                hint(layout, context, "Set the real sun's place and date under Background & surroundings.")
                day_weather.draw(layout, context)
            body = st.real is None and fold(layout, "fr_weather_date", "Date and place", "WORLD")
            if body:
                col = split_props(body)
                col.prop(w, "use_date", text="Real sun path")
                sub = col.column(align=True)
                sub.active = w.use_date
                sub.prop(w, "day", text="Day of the year")
                sub.prop(w, "latitude", text="Latitude")
                rs = core.sunrise_sunset(st.day if st.use_date else core.EQUINOX_DAY, st.latitude)
                text = (f"Sunrise {core.clock(rs[0])}, sunset {core.clock(rs[1])} (sun time)" if rs else
                        "The sun does not rise or set on this day here")
                wrap(body, context, text, icon="BLANK1")

            # -- sky
            gap(layout)
            layout.label(text="Sky", icon="OUTLINER_DATA_VOLUME")
            col = split_props(layout)
            col.prop(w, "clouds", text="Clouds")
            col.prop(w, "low_clouds", text="Low clouds")
            col.prop(w, "visibility", text="Visibility (m)")
            col.prop(w, "mist", text="Sea mist")
            col.prop(w, "heat", text="Heat")
            hides = weather.air_hides(scene)                # task 0452 (B2 row 10): the air hides the model
            if hides is None:
                layout.label(text=core.visibility_words(w.visibility).capitalize(), icon="BLANK1")
            else:                                           # (the same line: the panel stays still)
                row = layout.row()
                row.label(text=core.visibility_words(w.visibility).capitalize(), icon="ERROR")
                row.operator("fresing.weather_see_model", text="Clear the air")
        if where == "indoor":
            gap(layout)
            _work_lights(layout, context)
            return

        # -- rain and snow
        gap(layout)
        layout.label(text="Rain, snow, hail, lightning", icon="MOD_FLUIDSIM")
        hint(layout, context, "Preview uses fewer drops and splashes.")
        col = split_props(layout)
        col.prop(w, "rain", text="Rain")
        sub = col.column(align=True)
        sub.active = w.rain > 0.0
        UF.prop(sub, w, "drop_size", text="Drop size")
        col.prop(w, "wet", text="Wet")
        col.prop(w, "snow", text="Snow")
        col.prop(w, "snow_cover", text="Snow layer")
        col.prop(w, "hail", text="Hail")
        if where == "sky":
            col.prop(w, "lightning", text="Lightning")
            sub = col.column(align=True)
            sub.active = w.lightning > 0.0
            sub.prop(w, "flash_still", text="Flash in the picture")

        # -- wind
        gap(layout)
        wrap(layout, context, f"Wind  Bft {w.wind:.0f} {core.bft_name(w.wind).lower()}, "
                              f"{ut.like(core.bft_to_ms(w.wind), 'speed', 0)}", icon="FORCE_WIND")
        col = split_props(layout)
        col.prop(w, "wind", text="Beaufort")
        col.prop(w, "wind_from", text="From")
        col.prop(w, "wind_ref", text="Measured")
        row = layout.row(align=True)
        row.prop(w, "spray", text="Spray")
        row.prop(w, "flag", text="Flag")
        if s.background in ("SEA", "DECK", "QUAY") and s.sea_state != "WIND":
            wrap(layout, context, "The sea has its own state (Calm / Rough): pick 'From the wind' under Background & "
                 "surroundings so the waves and white caps follow this wind.", icon="INFO")
        if s.background in ("SEA", "DECK"):
            col = split_props(layout)
            UF.prop(col, w, "vessel_speed", text="Vessel")         # "Vessel speed (kn)" was cut off
            col.prop(w, "bow", text="Bow")

        # -- night
        gap(layout)
        if where == "sky":
            body = fold(layout, "fr_weather_night", "Night lights", "LIGHT_SUN")
            if body:
                col = split_props(body)
                col.prop(w, "floodlights", text="Floodlights")
                col.prop(w, "flood_strength", text="Strength")
                if s.background not in ("SEA", "DECK", "QUAY"):
                    wrap(body, context, "Floodlights are set up on the Open sea, the Vessel deck and the Quayside.",
                         icon="INFO")
        _work_lights(layout, context)
        _lamps(layout, context)
        gap(layout)
        hint(layout, context, "A video can change the weather: Change in a video above, or 6 Animation > a Weather "
                              "& time step.")


PANELS = (FRESING_PT_weather,)
CLASSES = PANELS
