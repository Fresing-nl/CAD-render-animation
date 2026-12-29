"""Real sorts of machines that look after the track as sets of choices (task 0907b). Sizes and weights: ``tasks/0907/REF-work.md`` part 2 and ``tasks/0907/REF-looks.md``. No maker, no name of a type,
no railway company."""
from __future__ import annotations

from ..train_frame import Start


def work(i, label, usual, tare, about="", **kw):
    return Start(i, label, kind="rail_work", usual=usual, tare=tare, about=about, **{"colour": "RAL 1021", **kw})


MODULES = (
    work("tamper", "Tamper", {"body": "tamper", "length": 30.4, "pivots": 20.0, "speed": 80, "power": 386}, 88.0, "packs the ballast under three sleepers at a time", weight=5, bend=150),
    work("regulator", "Ballast regulator", {"body": "regulator", "length": 17.2, "pivots": 9.0, "speed": 75, "power": 250}, 38.0, "ploughs the stones into shape and brushes the sleepers", weight=4, bend=120, colour="RAL 2011"),
    work("crane", "Rail crane", {"body": "rail_crane", "length": 15.0, "pivots": 8.4, "speed": 100, "power": 235}, 111.0, "sets track panels, points and sleepers", weight=2, bend=90, colour="RAL 1007"),
    Start("ballast", "Ballast wagon that empties itself", kind="rail_wagon", usual={"body": "ballast", "length": 15.64, "pivots": 9.8}, tare=24.5, about="four streams of stones beside the rails, while it drives", weight=2, colour="RAL 7037"),
    work("grinder", "Rail grinder", {"body": "grinder", "length": 26.1, "pivots": 17.2, "speed": 100, "power": 750}, 82.0, "24 turning stones give the rail's head its shape again", weight=3, bend=150, colour="RAL 9003"),
    work("wire_car", "Overhead-line car", {"body": "wire_car", "length": 18.4, "pivots": 11.2, "speed": 100, "power": 480}, 52.0, "lifts people to the wire on a platform and in a basket", weight=3, bend=100, colour="RAL 1023"),
)
