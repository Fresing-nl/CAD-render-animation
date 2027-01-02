"""Small redraw requests for overlays and controls that have no effect on the scene."""


def regions(area, *kinds):
    """Include every WINDOW in a quad view. Never tag a sibling region by accident."""
    for region in area.regions:
        if region.type in kinds:
            region.tag_redraw()
