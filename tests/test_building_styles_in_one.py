"""1018u. Exercise the public drawing call after generation, growth and replay."""
import numpy as np
import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_rows as R
from fresing_render.core import building_shape as S
from fresing_render.core.building_styles import layout

CASES = (
    ("nl_seventies", "row", 9), ("nl_today", "row", 4), ("gb_byelaw", "row", 1),
    ("it_old_town", "row", 6), ("es_andalucia", "row", 0), ("pt_azulejo", "row", 1),
    ("town_campus", "office", 6), ("town_gallery", "gallery", 6), ("town_ribbon", "office", 6),
    ("field_shed", "cart_shed", 29), ("coast_light", "lighthouse", 1), ("round_store", "silo", 37),
    ("liquid_store", "silo", 17), ("sheet_depot", "industry", 17), ("quay_office", "office", 17),
)


@pytest.mark.parametrize("style,kind,seed", CASES)
def test_close_with_growth(style, kind, seed):
    b = H.grow(G.make(kind, seed, style))
    assert not C.check(b) and not H.check(b)
    before = B.to_data(b)
    d = D.draw(b, "close")
    assert not d.said and d.level == D.CLOSE
    assert 0 < d.mesh.triangles() <= D.MOST[D.CLOSE]
    assert all(put.pack.triangles() <= D.SHARED_MOST for put in d.puts)
    assert np.isfinite(d.mesh.V).all() and np.isfinite(d.mesh.UV).all()
    full = D.draw(b, "full")
    if kind == "silo":
        assert all(len(p.outline) >= 48 and not p.roof.chimneys for p in b.parts)
        assert not H.items(b) or not set(H.ROOF_EXCLUSIONS).intersection(t["id"] for t in H.items(b))
    else:
        assert d.triangles() > full.triangles()
    assert before == B.to_data(b)


@pytest.mark.parametrize("style", ["gb_byelaw", "nl_seventies"])
def test_one_owner_per_joint(style):
    houses = R.row(0, "row", style, count=4)
    for i, b in enumerate(houses):
        p = b.parts[0]
        assert len(p.roof.chimneys) == 1 - i % 2
        if not i % 2:
            x, y, w, d, _ = p.roof.chimneys[0]
            assert x + b.at[0] == pytest.approx(houses[i+1].at[0])
            for neighbour in houses[i:i+2]:
                grown = H.grow(neighbour).parts[0]
                u = x + b.at[0] - neighbour.at[0]
                keep = S.rect(u-w/2-.30, y-d/2-.30, u+w/2+.30, y+d/2+.30)
                assert not any(S.overlap(keep, G.dormer_space(grown, t)) for t in grown.roof.dormers)
                if style == "gb_byelaw":
                    assert all(grown.walls[t["wall"]].role == "back" for t in grown.roof.dormers)


def test_lobby_and_end_wall():
    for width in (30, 36, 42):
        b = G.make("office", 6, "town_campus", fixed={"w": width, "plan": "rect"})
        p = b.parts[0]
        door, = [o for o in B.openings(b, p, 0) if o.kind == "door"]
        assert (door.u0 + door.u1) / 2 == pytest.approx(width / 2)
        assert door.u1-door.u0 > 4.8 and layout.of(b, p)["fins"]
    slab = G.make("office", 6, "town_ribbon")
    assert layout.of(slab, slab.parts[0])["cladding"] == [{"wall": 1, "finish": "brick brown"}]


@pytest.mark.parametrize("mirror", [False, True])
def test_deck_reaches_stair_door(mirror):
    b = G.make("gallery", 6, "town_gallery", mirror=mirror)
    p, stairs = b.parts[:2]
    decks = layout.of(b, p)["runs"]
    doors = [o for o in B.openings(b, stairs, 0) if o.letter == "a"]
    assert len(doors) == len(decks) == len(p.heights)-1
    d = D.draw(b, "light")
    for door in doors:
        tag = d.slots.index(f"main/0/{door.storey}") * D.STEP + D.WHAT["balcony"]
        points = d.mesh.V[np.repeat(d.mesh.tag == tag, d.mesh.N)]
        assert points[:, 0].min() < stairs.outline[0][0]+door.u0
        assert points[:, 0].max() > stairs.outline[0][0]+door.u1
        assert points[:, 1].min() == pytest.approx(-1.45)


def test_continuous_balcony_and_glazed_bay():
    b = G.make("row", 0, "es_andalucia")
    p = b.parts[0]
    assert p.walls[0].rows[1] == "BvB"
    run, = layout.of(b, p)["runs"]
    assert (run["first"], run["last"], run["d"]) == (0, 2, .35)
    assert b.openings["v"].w == 1.6


def test_porto_sill_is_a_tile_joint():
    b = G.make("row", 1, "pt_azulejo")
    sill = min(o.z0 for o in B.openings(b, b.parts[0], 0) if o.kind == "window")
    d = D.draw(b, "full")
    m = d.mesh
    tiled = [d.place(tag)[0] == "main/0" and m.looks[look][1].startswith("azulejo ")
             for tag, look in zip(m.tag, m.look)]
    vertices = np.repeat(tiled, m.N)
    assert vertices.any()
    assert np.allclose(m.V[vertices, 2] - m.UV[vertices, 1], sill, atol=.0001)


def test_again_waits_for_a_landing():
    path = "main/0/3/0"
    shop = G.change(G.make("shop", 10, "it_old_town"), path, "D")
    b = G.again(G.change(shop, "style", "es_andalucia"), 11)
    assert len(b.parts[0].heights) >= 4
    assert b.dropped[path] == "D" and path not in b.edits
    assert not C.check(b)
