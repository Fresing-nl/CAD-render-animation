"""The project's colour view and its start light (task 0855a; the rules without Blender: ``core/view_colours.py``).

Two settings of the project, both unset in an older one – so it looks as it did, to the last bit, and nothing converts it:
``true_colours`` ("Use the new colours") and ``exposure_auto`` = the Exposure the app put there (``OLDER``: none).
``start`` writes them, and the Product studio's light, into a project that is new: empty and never saved.

``apply`` is the ONE place that sets a scene's view transform for its pictures.
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, FloatProperty

from ..core import view_colours as core

START_LIGHT = "PRODUCT"


def is_true(scene) -> bool:
    return bool(scene.fresing.true_colours)


def apply(scene) -> None:
    from .render import _set
    transform, look = core.view(is_true(scene))
    _set(scene.view_settings, "view_transform", transform)
    try:
        _set(scene.view_settings, "look", look)
    except TypeError:
        pass


def changed(self, context) -> None:
    """The tick: the scene it belongs to shows its other colours at once."""
    scene = self.id_data
    apply(scene)
    if self.background == "SHOWROOM":            # the stand sends light that shows the brand's own colours
        from . import props
        props._world_changed(self, context)


SCENE_PROPS = {                                  # scene.fresing.… (task 0880b), both unset in an older project
    "true_colours": BoolProperty(
        name="Use the new colours", default=False, update=changed,
        description="Paint comes out in its own colour: a yellow of the CAD file is that yellow in the picture. Off: "
                    "the paler colours of before. New projects have it on; an older one keeps its colours until you "
                    "tick this, and gets them back when you untick it"),
    "exposure_auto": FloatProperty(default=core.OLDER, options={"HIDDEN"},
                                   description="The Exposure the app gave this place; one you set yourself stays"),
}


# ---------------------------------------------------------------------------
# the Exposure of a sunny place
# ---------------------------------------------------------------------------

def manages(s) -> bool:
    return s.exposure_auto != core.OLDER


def _put(s, exposure: float, auto: float) -> None:
    live = s.live_update
    s.live_update = False
    try:
        if s.exposure != exposure:
            s.exposure = exposure
        if s.exposure_auto != auto:
            s.exposure_auto = auto
    finally:
        s.live_update = live


def settle(scene, s) -> None:
    """The place may have changed (``world.apply``): a new project's Exposure follows, unless the user set one."""
    if not manages(s):
        return
    from . import weather
    timed = weather.sky_on(scene)
    if timed and s.exposure_auto == 0.0:         # Weather & time took the glare off already: the slider adds to it
        return
    want = core.start_exposure(s.background, s.sky_weather, timed)
    exposure, auto = core.settle(s.exposure, s.exposure_auto, want)
    if (exposure, auto) != (s.exposure, s.exposure_auto):
        _put(s, exposure, auto)


def by_the_app(s) -> None:
    """A light look, a brochure or a proposal just set the Exposure: it counts as the app's, not the user's."""
    if manages(s) and s.exposure_auto != s.exposure:
        s.exposure_auto = s.exposure


def takes_glare(s) -> bool:
    """Weather & time takes the sun's glare off: a new project whose Exposure was not the user's when it came on."""
    return s.exposure_auto not in (core.OLDER, core.OWN)


def glare(scene, ch: dict) -> dict:
    """Weather & time's channels with the sun's glare taken off in a new project."""
    if takes_glare(scene.fresing) and ch["sun_el"] > 0.0:
        from . import weather
        if weather.place(scene) == "sky":
            ch["exposure"] += core.sun_glare(ch["sun"], ch["sun_el"])
    return ch


# ---------------------------------------------------------------------------
# a new project
# ---------------------------------------------------------------------------

def start_scene(scene) -> None:
    """The new look in one scene; what is set already stays."""
    s = scene.fresing
    live = s.live_update
    s.live_update = False
    try:
        if not s.is_property_set("lighting"):
            s.lighting = START_LIGHT
        if not s.is_property_set("exposure_auto"):
            s.exposure_auto = s.exposure if s.is_property_set("exposure") else 0.0
        if not s.is_property_set("true_colours"):
            s.true_colours = True
    finally:
        s.live_update = live


def like(scene, other) -> None:
    """A scene the app makes beside ``other`` shows its colours the same way."""
    if is_true(other):
        scene.fresing.true_colours = True


def is_new() -> bool:
    """Nothing opened, nothing made: File > New, the app's start, an empty scene of a script."""
    if bpy.data.filepath:
        return False
    from . import compat
    return not compat._has_app_data()


def start() -> bool:
    if not is_new():
        return False
    for scene in bpy.data.scenes:
        if scene.library is None:
            start_scene(scene)
    return True


@persistent
def _after_load(_dummy=None):
    try:
        start()
    except Exception as exc:  # noqa: BLE001 - never stop a start over the look
        print("Fresing Render: the new project's look was not set:", exc)


def _handlers():
    h = bpy.app.handlers
    return h.load_post, h.load_factory_startup_post


def register() -> None:
    for lst in _handlers():
        if _after_load not in lst:
            lst.append(_after_load)
    from . import compat
    if compat.data_readable():                   # switched on in an open, empty Blender (a script, a test)
        _after_load()


def unregister() -> None:
    for lst in _handlers():
        while _after_load in lst:
            lst.remove(_after_load)
