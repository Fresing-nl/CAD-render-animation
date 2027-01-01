"""Things for the land (1028b). Ask through core.garden_things."""


def gate_style(region):
    """Match the fence in a 1020d region dict when the map has no gate details."""
    return {"timber": "five_bar", "iron": "rails", "mesh": "mesh"}.get(region.get("fence"), "five_bar")
