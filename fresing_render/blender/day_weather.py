"""0863h. The report is a scratch pad on the window, never a live link to the weather."""
from __future__ import annotations

from dataclasses import asdict, fields, replace
from datetime import datetime, timezone
from pathlib import Path

import bpy
from bpy.props import BoolProperty, FloatProperty, StringProperty

from ..core import place_store, weather_map as met
from . import compat, place_fetch as fetch, place_sun, sea_settings, weather

KEY = "weather"


class FRDayWeather(bpy.types.PropertyGroup):
    shown: BoolProperty(name="Weather of that day", description="Show a report for this time. Only Get forecast goes online")
    cloud: FloatProperty(name="Cloud (%)", min=0, max=100, default=25, description="How much sky is covered, from clear to overcast")
    speed: FloatProperty(name="Wind (m/s)", min=0, max=150, default=4.4, description="Wind at ten metres, converted to Beaufort below")
    wind_from: FloatProperty(name="Wind from (°)", min=0, max=360, default=225, description="Compass bearing the wind comes from, north 0°, east 90°")
    rain: FloatProperty(name="Rain (mm/h)", min=0, max=2000, description="Millimetres in an hour. At 20 the rain looks like a downpour")
    snow: FloatProperty(name="Snow (cm/h)", min=0, max=1400, description="Centimetres of fresh snow in an hour. At 4 the snow looks heavy")
    sight: FloatProperty(name="Sight (km)", min=0.05, max=100, default=40, description="How far you can see. Below one kilometre is fog")
    waves: BoolProperty(name="Include waves", description="Ask for waves too or type them below. Untick to leave the sea controls alone")
    height: FloatProperty(name="Height (m)", min=0, max=20, default=1, description="Significant wave height, including swell")
    period: FloatProperty(name="Period (s)", min=0.5, max=25, default=5.5, description="Peak period in seconds. Replace the estimate if you know it")
    wave_from: FloatProperty(name="Waves from (°)", min=0, max=360, default=270, description="Compass bearing waves come from. Converted to degrees from the bow below")
    source: StringProperty(options={"HIDDEN"})
    note: StringProperty(options={"HIDDEN"})
    message: StringProperty(options={"HIDDEN"})


def target(scene):
    real = place_sun.active(scene)
    if real is None or place_sun.question(scene.fresing.weather):
        raise fetch.Refused("Enter a place for the real sun first.")
    return met.coordinates(real.lat, real.lon), real.moment(scene.fresing.weather.real_hour)


def identity(point, when):
    return f"{point[0]}_{point[1]}_{when:%Y%m%dT%H%M%SZ}"


def folder():
    if not bpy.data.filepath:
        raise fetch.Refused("Save the project first so the forecast can be kept beside it.")
    path = Path(bpy.data.filepath)
    return path.with_name(path.stem + "_weather")


def may_ask(policy):
    if policy.use == "off" or (policy.servers and not policy.own(KEY)):
        raise fetch.Refused("Your organisation keeps online weather off, so type the weather instead.")
    if not fetch._online():
        raise fetch.Refused("Online access is off, so type the weather or read a saved forecast.")
    return (KEY, policy.base(KEY)) in fetch.agreed()


def _unpack(record, point, when):
    try:
        if record["point"] != list(point):
            raise met.Invalid(met.BROKEN)
        report, note = met.forecast(when, record["air"], record["ocean"])
        stamp = datetime.fromtimestamp(record["fetched"], timezone.utc)
        return report, f"Fetched {stamp:%d %b %Y %H:%M} UTC. {note} {record.get('warning', '')}"
    except met.Invalid:
        raise
    except (KeyError, OSError, TypeError, ValueError, OverflowError):
        raise met.Invalid(met.BROKEN) from None


class Forecast(fetch.Job):
    """Use the map fetcher's single background slot, timeout, cancellation and main-thread handover."""
    def __init__(self, scene, policy, point, when, waves, path):
        super().__init__(scene, None, (), "", policy, "", False, True, _preview)
        self.point, self.when, self.waves, self.path = point, when, waves, path
        self.cache = Path(fetch._yes_path()).parent / "weather_cache"

    def _work(self):
        try:
            self._say("Getting the forecast…")
            air = fetch.forecast(self, "locationforecast", self.point, self.cache)
            record = dict(point=list(self.point), air=air["answer"], ocean=None, fetched=air["fetched"],
                          credit=met.CREDIT)
            met.forecast(self.when, record["air"])
            if self.waves:
                lat, lon = map(float, self.point)
                if 45 <= lat <= 90 and -45 <= lon <= 65:
                    self._sleep(0.25, "Getting the waves…")
                    try:
                        record["ocean"] = fetch.forecast(self, "oceanforecast", self.point, self.cache)["answer"]
                    except fetch.Refused as exc:
                        record["warning"] = str(exc)
                else:
                    record["warning"] = met.NO_WAVES
            self.preview = _unpack(record, self.point, self.when)
            if self._commit():
                met.write(self.path, record)
        except met.Invalid as exc:
            raise fetch.Refused(str(exc)) from None
        except OSError:
            raise fetch.Refused("The forecast could not be saved, so check the folder permissions.") from None
        except (ValueError, KeyError, TypeError, RecursionError):
            raise fetch.Refused(met.BROKEN) from None


def _fill(form, report, note="", source=""):
    for name, value in asdict(report).items():
        setattr(form, name, value)
    form.source, form.note, form.message = source, note, ""


def _preview(job):
    if bpy.context.scene.session_uid == job.scene_uid:
        _fill(bpy.context.window_manager.fresing_day, *job.preview, identity(job.point, job.when))


def report_of(form):
    return met.Report(**{f.name: getattr(form, f.name) for f in fields(met.Report)})


def changes(scene, report):
    return met.to_app(report, scene.fresing.weather.real_north, weather.bow_az(scene))


def apply(scene, report):
    """Write all values in one go. Keep the real sun, clock, north and existing ocean type where possible."""
    if why := compat.blocked(scene):
        raise fetch.Refused(why)
    target(scene)
    s = scene.fresing
    sky, waves = changes(scene, report)
    weather.put_state(scene, replace(weather.state(scene), **sky))
    s.weather.preset = "CUSTOM"
    s.weather["fr_started"] = True
    if waves:
        with sea_settings.quiet():
            if s.sea.type == "CUSTOM":
                s.sea.type = sea_settings.NEW_TYPE
            sea_settings.set_values(scene, waves)
    weather.changed(scene)


class FRESING_OT_day_forecast(bpy.types.Operator):
    """Read the forecast for this place and time into the report. The scene stays as it is until Use this weather"""
    bl_idname = "fresing.day_forecast"
    bl_label = "Get forecast"
    bl_options = {"INTERNAL"}

    action: StringProperty(default="get", options={"HIDDEN"}, description="Read a saved forecast, get one online or type the values")
    consent: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The address shown for your approval")

    @classmethod
    def description(cls, context, properties):
        return {"saved": "Read the forecast kept beside this project, without using the internet",
                "manual": "Clear the forecast and type another report. The scene stays as it is",
                "stop": "Stop downloading the forecast. Keep the report you had",
                "withdraw": "Ask for permission again next time. Keep saved forecasts and your map permissions"}.get(
                    properties.action, "Get the forecast for the place shown. Check it before applying it to the scene")

    def execute(self, context):
        scene = context.scene
        form = context.window_manager.fresing_day
        form.message = ""
        try:
            if self.action == "stop":
                if isinstance(fetch.job(), Forecast):
                    fetch.cancel()
                return {"FINISHED"}
            if self.action == "withdraw":
                fetch._keep_yes({row for row in fetch.agreed() if row[0] != KEY})
                form.message = "The next forecast will ask for your agreement again."
                return {"FINISHED"}
            if self.action == "manual":
                _fill(form, met.Report())
                return {"FINISHED"}
            point, when = target(scene)
            key = identity(point, when)
            path = folder() / (key + ".json")
            if self.action == "saved":
                if not path.is_file():
                    raise fetch.Refused("There is no saved forecast for this place and time.")
                _fill(form, *_unpack(met.read(path), point, when), key)
                return {"FINISHED"}
            if self.action != "get" or not met.can_fetch(when, datetime.now(timezone.utc)):
                raise fetch.Refused(met.OUTSIDE)
            if why := compat.blocked(scene):
                raise fetch.Refused(why)
            if fetch.busy():
                raise fetch.Refused("Wait for the current download to finish.")
            policy = fetch.policy()
            if not may_ask(policy):
                if self.consent != policy.base(KEY):
                    raise fetch.Refused("Nothing is sent until you agree to the weather request.")
                fetch.agree((KEY,))
            fetch._go(Forecast(scene, policy, point, when, form.waves, path))
        except (fetch.Refused, met.Invalid) as exc:
            form.message = str(exc)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_day_weather(bpy.types.Operator):
    """Use the values shown below the real sun. Change them later in Weather & time and the sea controls"""
    bl_idname = "fresing.day_weather"
    bl_label = "Use this weather"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        form = context.window_manager.fresing_day
        try:
            if form.source and form.source != identity(*target(context.scene)):
                raise fetch.Refused("The place or time changed, so read another forecast or start a typed report.")
            apply(context.scene, report_of(form))
        except fetch.Refused as exc:
            form.message = str(exc)
            return {"CANCELLED"}
        form.message = "Weather applied. You can still change it in Weather & time."
        return {"FINISHED"}


CLASSES = (FRDayWeather, FRESING_OT_day_forecast, FRESING_OT_day_weather)


def draw(layout, context):
    from .ui import hint, wrap
    scene, form = context.scene, context.window_manager.fresing_day
    layout.prop(form, "shown")
    if not form.shown:
        return
    box = layout.box()
    try:
        point, when = target(scene)
    except fetch.Refused as exc:
        hint(box, context, str(exc))
        return
    job = fetch.job()
    ours = isinstance(job, Forecast) and job.scene_uid == scene.session_uid
    if ours and job.running:
        box.operator("fresing.day_forecast", text="Cancel forecast", icon="CANCEL").action = "stop"
        hint(box, context, job.words)
        return
    hint(box, context, f"{point[0]}°, {point[1]}° · {when:%d %b %Y %H:%M} UTC")
    box.prop(form, "waves")
    if met.can_fetch(when, datetime.now(timezone.utc)):
        policy = fetch.policy()
        try:
            known = may_ask(policy)
            if not known:
                row = place_store.table(policy, (KEY,))[0]
                wrap(box, context, f"Send {row['sends']} to {row['to']} for {row['why']}? The server records your IP "
                     "and coordinates. No model or project is sent.")
                hint(box, context, "Only agree if authorised to accept the terms at api.met.no/doc/TermsOfService. "
                     "You can withdraw here afterwards.")
            button = box.operator("fresing.day_forecast", text="Get forecast" if known else "I agree, get forecast", icon="WORLD")
            if not known:
                button.consent = policy.base(KEY)
            else:
                box.operator("fresing.day_forecast", text="Withdraw weather permission").action = "withdraw"
        except fetch.Refused as exc:
            hint(box, context, str(exc))
    else:
        hint(box, context, "Outside the forecast. Type the weather from a report or read a saved forecast.")
    box.operator("fresing.day_forecast", text="Read saved forecast", icon="FILE_FOLDER").action = "saved"
    if form.source:
        box.operator("fresing.day_forecast", text="Start a typed report").action = "manual"
        hint(box, context, met.CREDIT)
        if form.source != identity(point, when):
            wrap(box, context, form.message or "The place or time changed. Read another forecast or start a typed report.")
            return
        wrap(box, context, form.note)
    r = report_of(form)
    words = met.words(r)
    sky, waves = changes(scene, r)
    inputs = ("cloud", "speed", "wind_from", "rain", "snow", "sight")
    if r.waves:
        inputs += ("height", "period", "wave_from")
    for name in inputs:
        row = box.row(align=True)
        row.prop(form, name)
        if name in words:
            row.label(text=words[name])
    hint(box, context, f"Wind {sky['wind']:.1f} Bft by compass · Low clouds {sky['low_clouds']:.2f} · "
         f"Rain {sky['rain']:.2f} · Snow {sky['snow']:.2f} · Wet {sky['wet']:.2f}" +
         (f" · Drops {sky['drop_size']:g} mm" if r.rain else "") +
         ". Own settings, no ground snow, sea mist, lightning, hail or heat.")
    if waves:
        hint(box, context, ("North Sea replaces Custom. " if scene.fresing.sea.type == "CUSTOM" else "") +
             f"Waves from {waves['from_deg']:.1f}° from the bow · {waves['beaufort']:.1f} Bft · no extra swell.")
    box.operator("fresing.day_weather", icon="CHECKMARK")
    if form.message or (ours and job.error):
        wrap(box, context, form.message or job.error)
