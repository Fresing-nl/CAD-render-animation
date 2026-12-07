"""Task 0364 (assets pack P12, owner's pick 13 "half"): an output never carries a full-size pack file.

In the 3D page a Fresing assets pack 360° photo is sent at most ``PHOTO_PX`` px wide and a pack look is baked at most
``LOOK_PX`` px per 0.2 m, whatever the export asks. Pictures of other makers (CC0 libraries) and the user's own are
not capped. No Blender here: the callers say whether a datablock is a pack item (it carries the ``fr_asset`` stamp).
"""
from __future__ import annotations

PHOTO_PX = 2048          # a pack 360° photo: width in px
LOOK_PX = 1024           # a pack look: px per 0.2 m tile

CAPS = {"photo": PHOTO_PX, "look": LOOK_PX}


def pack_cap(is_pack: bool, asked_px: int, kind: str = "photo") -> int:
    """The size to use: ``asked_px`` for anything that is not a pack item, else at most the cap of its ``kind``
    ("photo" or "look")."""
    asked = int(asked_px)
    if not is_pack:
        return asked
    return min(asked, CAPS[kind])


def lowered(is_pack: bool, asked_px: int, kind: str = "photo") -> bool:
    """True when the cap makes the size smaller than asked."""
    return pack_cap(is_pack, asked_px, kind) < int(asked_px)


def line(photo: bool, looks: bool) -> str:
    """The one grey line of the export window ('' when nothing was lowered)."""
    parts = []
    if photo:
        parts.append(f"the 360° photo is sent at {PHOTO_PX:,} px")
    if looks:
        parts.append(f"the looks are baked at {LOOK_PX:,} px per 0.2 m")
    if not parts:
        return ""
    return "Fresing assets pack: " + " and ".join(parts) + " (licence)"
