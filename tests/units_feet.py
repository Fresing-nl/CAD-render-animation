"""Imperial with distances in decimal feet (task 0705): the Imperial preset before 0663's pick 4 (distances in feet +
inches). The text tests of task 0536 were written for it and keep checking each text's feet; feet + inches have their
own checks (``test_units_0705.py``)."""

from fresing_render.core import units as U

FEET_UNITS = dict(U.IMPERIAL_UNITS, distance="ft")
FEET = U.Choice(U.Preset("Imperial", "builtin", FEET_UNITS), decimal=".")
