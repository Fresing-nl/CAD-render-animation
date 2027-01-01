"""Hand controls and storage share an aisle but have separate fixings."""
from functools import partial
from .. import kit
from . import _console_bin, _console_cups, _console_stack, _console_table, _console_tray
from ._front import finish, fitting, menu
from .driver_controls import box, mm, rod

CONSOLES = {"cups": _console_cups, "tray": _console_tray, "bin": _console_bin,
            "stack": _console_stack, "table": _console_table}


def selector(key, title, draw):
    fields = (finish("plastic leather wood metal", "pebble", label="Grip"),
              menu("console", "Centre console", ("none", "Open aisle"), ("cups", "Twin cups"),
                   ("tray", "Low tray"), ("bin", "Tall bin"), ("stack", "Angled stack"),
                   ("table", "Dinette pedestal")),
              finish("plastic wood metal carbon", "fine", "trim", "Console finish"))
    return fitting("levers", key, title, partial(make, draw=draw), fields, ("hand",))


def make(v, draw):
    ps, doors = [], {}
    draw(ps, doors, v)
    # A separate electric parking brake with room for a finger underneath.
    park = 210 if v._got.get("on_pan") else -55
    ps.extend([box("PARK HOUSING", "black", (park, 0, 39), (73, 89, 78), 11, 3),
               rod("PARK PIVOT", "steel", [(park, -35, 77), (park, 35, 77)], 6),
               box("PARK PADDLE", "case_red", (park, 0, 88), (44, 55, 18), 7, 2, "park")])
    doors["park"] = kit.Door((park*.001, 0, .077), "y", 18)
    if v.console in CONSOLES:
        fittings, hinges = [], {}
        CONSOLES[v.console].build(fittings, hinges, v.trim)
        shift = mm(v._got.get("console_at", (40, -300*v.hand, 0)))
        ps.extend(p.moved(t=shift) for p in fittings)
        for key, d in hinges.items():
            d.pivot = tuple(d.pivot+shift)
            doors[key] = d
    return kit.Model(ps, doors=doors)
