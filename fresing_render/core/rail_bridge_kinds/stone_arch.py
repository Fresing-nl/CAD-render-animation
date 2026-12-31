"""Arches of cut stone with ground on them."""

from .. import rail_bridge_arches as A
from ..rail_work_row import Kind

KIND = Kind("stone_arch", "Stone arch", "Arches of cut stone between thick piers, with earth and stones on them and a low wall on both sides.", "bridge",
            (("stone", "Natural stone"), ("pale", "Pale stone"), ("dark", "Dark stone")), 14.0, "Between piers", (5.0, 26.0), least=6.0, years=(1840, 1910),
            countries=("uk", "ch", "fr"), for_what=("water", "road"), wall="stone")
piers = ends = STEEP = True
beside = A.beside


def style(s):
    span = s.span or 14.0
    return A.Style("stone", 0.36, max(0.42, span / 24.0), 0.62, 0.15, round_=True)


def under(s, span):
    return s.base + 0.30 + max(0.42, (s.span or span) / 24.0)


def beam(s, span):
    return under(s, span) - s.base


def soffit(s, u, at):
    return A.soffit(s, u, at, style(s))


def build(m, s, at, under, ground):
    A.build(m, s, at, ground, style(s))
