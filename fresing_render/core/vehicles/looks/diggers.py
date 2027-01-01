"""Excavators (task 0908b): paint and iron that go bare where they slide or dig (how far is a number of ``wear.py``: brand new, they are painted as the rest), a weld's lumpy skin, what shines on a screen."""

LOOKS = {
    "bodywear": ((.8, .42, .02), .4, 0, .5, 1.0), "ironwear": ((.05, .05, .052), .52, .35, .1, .8), "weld": ((.8, .42, .02), .42, 0, .6, 1.0),
    "undergrey": ((.056, .058, .061), .48, 0, .25, 1.2), "blackweld": ((.0155, .016, .0165), .42, 0, .3, .9), "greyweld": ((.056, .058, .061), .46, 0, .3, 1.2), "cloth_red": ((.42, .02, .015), .8, 0, 0, .4),
    "lit_white": ((.75, .82, .85), .3, 0, 0, 0), "lit_blue": ((.012, .045, .085), .15, 0, 0, 0), "lit_green": ((.05, .55, .16), .3, 0, 0, 0), "lit_amber": ((.85, .36, .02), .3, 0, 0, 0)}
GRAIN = {"weld": (70.0, .22, .004, 1.0), "blackweld": (70.0, .22, .004, 1.0), "greyweld": (70.0, .22, .004, 1.0)}
COLOURED = ("bodywear", "weld")
EMIT = {"lit_white": 2.2, "lit_blue": 1.2, "lit_green": 2.0, "lit_amber": 2.0}
