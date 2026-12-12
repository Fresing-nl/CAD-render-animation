"""Task 0553b: tests set the header's level row through here (it was a scene field, ``pick_mode``, before)."""
OLD = {"PART": "PART", "SUBASSEMBLY": "L1"}


def set_level(ident: str) -> None:
    """Put the row on a ``core.pick.ROW`` id (or the old "PART" / "SUBASSEMBLY"); makes the preferences entry."""
    from fresing_render.blender import pick
    pick.set_row(OLD.get(ident, ident), create=True)
