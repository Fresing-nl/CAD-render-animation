"""A long row of high round arches over a valley."""

from .. import rail_bridge_arches as A
from ..rail_work_row import Kind

KIND = Kind("viaduct", "Viaduct of many arches", "A long row of high half-round arches on tall piers over a valley, every fifth pier thicker than the others.", "bridge",
            (("stone", "Natural stone"), ("pale", "Pale stone"), ("brick", "Red brick"), ("dark", "Dark stone")), 14.0, "Between piers", (8.0, 28.0), least=45.0,
            years=(1840, 1920), countries=("ch", "uk", "de", "at"), for_what=("dip",), wall="stone")
piers = ends = STEEP = True
beside = A.beside


def style(s):
    span = s.span or 14.0
    brick = s.look == "brick"
    return A.Style("brick" if brick else "stone", 0.5, 0.60 if brick else max(0.55, span / 22.0), 0.0 if brick else 0.66, 0.17, 0.022, 5)


def under(s, span):
    return s.base + 0.35 + style(s).ring


def beam(s, span):
    return under(s, span) - s.base


def soffit(s, u, at):
    return A.soffit(s, u, at, style(s))


def build(m, s, at, under, ground):
    A.build(m, s, at, ground, style(s))
