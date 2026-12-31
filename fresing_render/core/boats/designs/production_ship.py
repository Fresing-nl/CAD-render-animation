"""0890e5 · oil production and storage offshore. Drawing sets and sources in tasks/1024/i/REF.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "production_ship", "Offshore production ship", "offshore", (215, 322, 270),
    ((215, 35, 18, 9.9), (270, 52, 27, 14.5), (322, 56, 29.5, 15.6)),
    usual={"hull": "storage", "house": "none", "deck": "none", "load": "none", "drive": "none",
           "funnel": "none", "cranes": [], "top": [], "ends": [],
           "stands": ["oil_cells", "offload", "refuge", "process", "flare"]},
    slim=(4.4, 6.2), flat=(1.9, 3.6), free=.18, vessel="CLV", knots=6, scheme="RED", version=2,
    about="Oil comes up through a turning tower or over the side. She separates it, stores it and delivers it over the stern."))
