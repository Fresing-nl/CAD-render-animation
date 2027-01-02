"""Arches of brick, their rings of bricks on edge."""

from .. import rail_bridge_arches as A
from ..rail_work_row import Kind

KIND = Kind("brick_arch", "Brick arch", "Arches of brick with stone copings, as they stand in every old town and over country lanes.", "bridge",
            (("brick", "Red brick"), ("yellow", "Yellow brick"), ("blue", "Dark blue brick")), 10.0, "Between piers", (4.0, 20.0), least=5.0, years=(1840, 1910),
            countries=("uk", "de", "nl", "be"), for_what=("road", "brook"), wall="brick")
piers = ends = STEEP = True
beside = A.beside


def style(s):
    span = s.span or 10.0
    return A.Style("brick", 0.42, 0.115 * max(4, round(span / 2.2)), 0.0, 0.16)


def under(s, span):
    return s.base + 0.30 + 0.115 * max(4, round((s.span or span) / 2.2))


def beam(s, span):
    return under(s, span) - s.base


def soffit(s, u, at):
    return A.soffit(s, u, at, style(s))


def build(m, s, at, under, ground):
    A.build(m, s, at, ground, style(s))
