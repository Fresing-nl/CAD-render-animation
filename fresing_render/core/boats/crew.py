"""Crew transfer vessels (task 0837c1): the choices all their designs share."""
from .spec import Field, Kind, Option

KINDS = (
    Kind("ctv", "Crew transfer vessel", "wind",
         (Field("load", "On deck", (Option("crane", "A small crane", 3), Option("clear", "Clear deck", 2),
                                    Option("container", "A container", 1.5), Option("both", "A crane and a container", 1.5))),),
         weight=1.0),
)
