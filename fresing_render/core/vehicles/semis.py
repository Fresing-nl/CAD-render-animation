"""Trailers: one kind per job (task 0836d1, 0884a). What each can be chosen with comes from the frame they are all put together on
(``trailer_frame.py``); the kind says what it is called, how often it is seen and which starts it has (``designs/semi_*.py``, ``designs/trailer_*.py``).

(Not called ``trailers.py``: that name is ``vehicles.trailers(sp)``, the function.)
"""
from __future__ import annotations

from .spec import Kind
from .trailer_frame import pose


def _kind(i, title, weight, zones=False):
    return Kind(i, title, "trailer", (), weight=weight, zones=lambda sp: zones, waist=lambda sp: 1.6, pose=pose)


KINDS = (
    _kind("semi_curtain", "Curtain-side semi-trailer", 6, zones=True),
    _kind("semi_box", "Box semi-trailer", 3, zones=True),
    _kind("semi_reefer", "Refrigerated semi-trailer", 3, zones=True),
    _kind("semi_livestock", "Livestock semi-trailer", .8, zones=True),
    _kind("semi_walking", "Walking-floor semi-trailer", 1, zones=True),
    _kind("semi_race", "Race team's semi-trailer", .3, zones=True),
    _kind("semi_flat", "Flat-bed semi-trailer", 1.5),
    _kind("semi_container", "Container semi-trailer", 2.5, zones=True),
    _kind("semi_tipper", "Tipping semi-trailer", 2.5, zones=True),
    _kind("semi_tank", "Tank semi-trailer", 1.5, zones=True),
    _kind("semi_timber", "Timber semi-trailer", .8),
    _kind("semi_upright", "Semi-trailer for glass and walls", .4),
    _kind("semi_low", "Low loader", 1),
    _kind("semi_long", "Extendable semi-trailer", .6),
    _kind("semi_heavy", "Modular heavy-load trailer", .3),
    _kind("semi_cars", "Car transporter, semi-trailer", .4, zones=True),
    _kind("trailer_cars", "Car transporter, trailer", .3, zones=True),
    _kind("semi_trucks", "Semi-trailer for trucks and buses", .2),
    _kind("trailer_machine", "Machine trailer", .4),
    _kind("semi_boat", "Boat semi-trailer", .3, zones=True),
    _kind("trailer_boat", "Boat trailer for the yard and the slipway", .2, zones=True),
    _kind("semi_wind", "Wind turbine transport", .05),
    _kind("trailer_drawbar", "Drawbar trailer", 1, zones=True),
    _kind("trailer_car", "Trailer behind a car", 1),
    _kind("trailer_site", "Site trailer: power, light, cables, huts", .4),
    _kind("trailer_caravan", "Caravan", .5),
    _kind("trailer_farm", "Farm trailer", .3),
    _kind("trailer_link", "Link trailer for a long combination", .1, zones=True),
)
