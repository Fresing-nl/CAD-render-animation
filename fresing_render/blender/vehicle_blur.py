"""Motion blur for a drive (task 0847e, study 0598 V9): one tick in the Drive step's box, off.

At 25 pictures a second a rim with five spokes is turned by more than half a spoke from picture to picture from about 20 km/h on: it seems to
stand still, then to turn backwards. A camera does not show that, because its shutter is open for half the time. The tick opens it: while
that step drives, every picture of the film – and Render image at such a frame – is worked out over half a picture's time.

* **Build** notes the frames of the ticked drives on the scene (``BLUR``); ``apply`` puts Blender's own motion blur on for those frames and
  off for the others, so the rest of the film costs nothing more;
* the shutter opens **at** the picture and closes before the next one: a cut to another camera or a thing that jumps never smears;
* motion blur the user switched on in Blender's own render settings is never touched (``WAS`` = what to put back)."""

from __future__ import annotations

import json

from bpy.props import BoolProperty

from ..core import vehicle_rig as V
from ..core import vehicle_tyres as T

BLUR = "fr_drive_blur"              # on the scene: JSON [[first, last frame], …] of the ticked drives of the built animation
WAS = "fr_drive_blur_was"           # on the scene, while blur is on because of them: [position, shutter] before
COST = 0.35                         # a picture takes this much longer (measured: the test car, 960 x 540, Preview, processor: 23.1 -> 31.4 s)
SHUTTER = 0.5                       # of the time from picture to picture: a film camera's 180°


def _on(self, _context) -> None:
    from . import animation
    animation.timing_changed(self.id_data, self)


STEP_PROPS = {
    "drive_blur": BoolProperty(
        name="Motion blur for this drive", default=False, update=_on,
        description="Works out every picture of this drive over half a picture's time, as a camera's shutter does: turning wheels and what "
                    "goes past get soft along their way, and rims do not seem to turn backwards. The film's pictures and Render image show "
                    "it, the 3D view does not. Pictures of this drive take longer; the rest of the film does not"),
}


def note(k, b, f0: int, last: int) -> None:
    """In a running Build: this drive is ticked (``drive.bake``)."""
    if b.drive_blur:
        mine = k.__dict__.setdefault("blur", [])
        mine.append([int(f0), int(last)])
        k.scene[BLUR] = json.dumps(mine)


def frames(scene) -> list:
    try:
        return [q for q in json.loads(scene.get(BLUR) or "[]") if len(q) == 2]
    except (TypeError, ValueError):
        return []


def apply(scene, f: int) -> bool:
    """Before frame ``f`` is rendered: Blender's motion blur as that frame needs it. True = on because of a drive."""
    from .render import _set
    r = scene.render
    want = any(a <= f < z for a, z in frames(scene))                   # (after the last one it stands)
    if want and WAS not in scene and not r.use_motion_blur:
        scene[WAS] = json.dumps([r.motion_blur_position, round(float(r.motion_blur_shutter), 4)])
        _set(r, "motion_blur_position", "START")
        _set(r, "motion_blur_shutter", SHUTTER)
        _set(r, "use_motion_blur", True)
    elif want and WAS in scene:
        _set(r, "use_motion_blur", True)
    elif not want:
        off(scene, forget=False)
    return want


def longer(scene) -> float:
    """How much longer the built film takes because of it (1 = no longer): for the time said before a film is made."""
    n = max(scene.frame_end - scene.frame_start + 1, 1)
    return 1.0 + COST * min(sum(z - a for a, z in frames(scene)) / n, 1.0)


def off(scene, forget: bool = True) -> None:
    """Blender's settings as they were; ``forget``: Stop, the frames go too."""
    r = scene.render
    if WAS in scene:
        try:
            where, shutter = json.loads(scene[WAS])
            r.use_motion_blur, r.motion_blur_position, r.motion_blur_shutter = False, where, float(shutter)
        except (TypeError, ValueError):
            r.use_motion_blur = False
        del scene[WAS]
    if forget and BLUR in scene:
        del scene[BLUR]


def why(scene, item, fps: float) -> str:
    """The reason beside the tick, with this vehicle's own wheels."""
    from . import drive, vehicle_ride
    from . import vehicle_rig as VR
    ob = drive.thing_of(scene, item) if item is not None else None
    rig = vehicle_ride.vehicle_of(scene, ob) if ob is not None else None
    r = max((V.radius(d) for _i, _s, d in V.stations(VR.spec(rig))), default=0.0) if rig is not None else 0.0
    cost = "Its pictures take about a third longer."
    if r <= 0.0:
        return "Soft along the way, as a camera sees what goes fast. " + cost
    return (f"At {fps:g} pictures a second five spokes of these wheels seem to turn backwards from {T.backwards_from(r, fps) * 3.6:.0f} km/h "
            "on; blur takes that away. " + cost)
