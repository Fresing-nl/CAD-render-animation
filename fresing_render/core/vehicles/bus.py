"""Buses and coaches: put together from modules, every one of them (task 0888a). What they can be made with: ``bus_frame.py``.
(Not ``buses.py``: the folder ``buses/`` with the types has that name.)"""
from __future__ import annotations

from .spec import Kind

KINDS = (Kind("bus", "Bus", "bus", (), weight=1.0),)
