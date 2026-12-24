"""Small boats (task 0837c1): RIBs, landing craft, work boats, and the choices they share."""
from .spec import Field, Kind, Option

KINDS = (
    Kind("small", "Small boat", "small",
         (Field("load", "On board", (Option("clear", "Nothing", 2), Option("gear", "Boxes and gear", 1))),), weight=1.0),
)
