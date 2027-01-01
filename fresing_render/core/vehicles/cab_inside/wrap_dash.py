from ._fascia import dashboard, wing


PROJECTION = 340


def build(v, m):
    wing(v, m, PROJECTION, 700)


MODULE = dashboard("wrap_dash", "Deep wrap", build, "walnut", projection=PROJECTION)
