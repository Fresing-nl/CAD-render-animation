from ._fascia import dashboard, wing


PROJECTION = 160


def build(v, m):
    wing(v, m, PROJECTION, 560)


MODULE = dashboard("radio_dash", "Angled radio wing", build, "walnut", projection=PROJECTION)
