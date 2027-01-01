"""Frozen in front, fresh behind: a wall between them, a second cooler under the roof, a side door. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_reefer_two", "Refrigerated, two rooms", "semi_reefer", {
    "frame": "ladder", "body": "reefer", "body_rooms": "two", "body_side": "door", "length": 13.25, "ahead": 1.35, "width": 2.6, "axles": 3,
    "rear": ("tail_lift",)},
    weight=1, colour="RAL 9010", offered=False, about="Frozen in front, fresh behind: a wall between them, a second cooler under the roof, a side door.")
