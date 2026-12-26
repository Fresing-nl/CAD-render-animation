"""The five built-in cranes for ships on the app's own work vessel (task 0858c): where they stand, and what the tour, the PC check and
the tests want of each. Every crane and number is invented."""

from __future__ import annotations

import math
import os

import numpy as np

from .deck_example import FLOOR, hook_place, set_to

NAMES = ("SC-10", "SC-50", "SC-150", "SK-100", "AF-25")
# on the app's own vessel: (m; + x to the stern), heading (degrees). A pedestal crane's boom lies along the ship in its rest.
PLACES = {"SC-10": ((-14.0, 6.0, 0.0), 0.0), "SC-50": ((-14.0, 5.6, 0.0), 0.0), "SC-150": ((-14.0, 5.4, 0.0), 0.0),
          "SK-100": ((-14.0, 5.6, 0.0), 0.0), "AF-25": ((8.6, 0.0, 0.0), 0.0)}


def item(name: str) -> str:
    from ..core import lifting_library as LL
    return os.path.join(LL.BUILTIN_DIR, name, name + ".json")


def on_own_vessel(scene, names=("SK-100", "AF-25")) -> list:
    """The cranes put on the background "Vessel deck", each as with a click on her deck."""
    import bpy

    from . import lifting
    scene.fresing.background = "DECK"
    bpy.context.view_layer.update()
    got = []
    for n in names:
        at, heading = PLACES[n]
        got.append(lifting.place(bpy.context, item(n), at, math.radians(heading), on=bpy.data.objects.get(FLOOR)).name)
    bpy.context.view_layer.update()
    return [lifting.crane_named(scene, n) for n in got]


def check(scene, crane) -> str:
    """One of them, standing on the vessel: hers, its rope reeved, a load at its pose, less in waves; the A-frame's hook level while it
    tilts. ValueError in words."""
    from . import lifting, lifting_deck as LDK, lifting_rope
    name = crane.name
    if LDK.on(scene, crane).key != LDK.OWN:
        raise ValueError(f"{name} stands on {LDK.on(scene, crane).name}, not on the vessel")
    if not lifting_rope.is_reeved(crane):
        raise ValueError(f"{name}: its rope is not reeved")
    was, sea = lifting.values(scene, crane), crane.hs
    try:
        still = _capacity(scene, crane)
        crane.hs = 1.5
        waves = _capacity(scene, crane)
        if not waves < still:
            raise ValueError(f"{name}: {still / 1000:g} t in still water and {waves / 1000:g} t in waves of 1.5 m")
        words = f"{name} {still / 1000:g} t, in waves of 1.5 m {waves / 1000:g} t"
        if crane.item_name.startswith("AF"):
            set_to(scene, crane, Hoist=3000.0, Tilt=-20.0)
            z0 = hook_place(scene, crane)
            for tilt in (0.0, 20.0, 45.0):
                set_to(scene, crane, Tilt=tilt)
                d = hook_place(scene, crane) - z0
                if abs(d[2]) > 2e-3:
                    raise ValueError(f"{name}: the hook rose {d[2] * 1000:.0f} mm at {tilt:g}° with Hold the hook's height on")
            words += f", hook level over 65° of tilt, {np.hypot(d[0], d[1]):.1f} m out"
        return words
    finally:
        crane.hs = sea
        set_to(scene, crane, **{k: v for k, v in was.items()})


def _capacity(scene, crane) -> float:
    from . import lifting
    ro = lifting.readout(scene, crane, None)
    if isinstance(ro, str) or not ro.capacity:
        raise ValueError(f"{crane.name}: no load for its pose ({ro if isinstance(ro, str) else ro.reason})")
    return float(ro.capacity)
