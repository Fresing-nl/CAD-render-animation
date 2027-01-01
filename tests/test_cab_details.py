"""1017s. Check the meshes, including features hidden in a frontal view."""

SECS = 66      # until a run has recorded it (task 1022)
from types import SimpleNamespace

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_things as C, kit
from fresing_render.core.vehicles.cab_things_list import _plates as P


def board(form, name="Rêva", style="block"):
    data = P.values("driver", dict(name=name, form=form, style=style), 0)
    return P.make(SimpleNamespace(**data, rise=111))


@pytest.mark.parametrize("style", P.STYLES)
def test_curves_and_counters(style):
    ink = P.letters([P.rows("O")], style, 230, 44, 32)
    assert ink.num_vert() >= 24
    assert (ink ^ kit.cross(kit.circle(0, .032, .002))).is_empty()


def test_physical_lettering():
    for form, feature in [("neon", "TUBE CLIP"), ("wood", "ROUTED FACE"), ("pennant", "SATIN STITCH")]:
        m = board(form)
        assert any(p.name == feature for p in m.parts)
    for form in ("wood", "engraved"):
        face = next(q for q in board(form, "O").parts if q.name.endswith("ED FACE"))
        assert kit.manifold(face).volume() < kit.manifold(
            next(q for q in board(form, ".").parts if q.name == face.name)).volume()


def test_extra_kit():
    assert len(C.catalogue()) >= 53


@pytest.mark.parametrize("style", P.STYLES)
def test_complete_alphabet_and_accent_spacing(style):
    from fresing_render.core.vehicles.cab_things_list._type import glyph
    for char in P.TEXT.letters:
        width, contours = glyph(style, *P.rows(char))
        assert width > 0 and bool(contours) == (char != " ")
    if style != "slanted":  # script has intentional joins
        ink = P.letters([P.rows("ï")]*48, style, 132, 44, 32)
        assert ink.num_contour() == 3*48
        assert np.allclose(ink.bounds()[::2], (-.066, .066), atol=.0005)


@pytest.mark.parametrize("style,form", [("slanted", "neon"), ("dotted", "neon"), ("slanted", "pennant")])
def test_many_small_outlines(style, form):
    data = P.values("driver", dict(name="Ÿ"*48, form=form, style=style, size="large"), 0)
    model = P.make(SimpleNamespace(**data, rise=111))
    assert kit.triangles(model.parts) < 28000
    assert all(np.isfinite(p.N).all() for p in model.parts)
    assert max(np.abs(p.V[:, 1]).max() for p in model.parts) <= .1761


def test_new_items_through_the_page_and_lower_levels():
    from fresing_render.core.vehicles import modular, page, spec, truck_frame
    keys = "travel_mug food_tub navigation adapter cord reading_lamp spots wash_bag towel pens"
    for key in keys.split():
        vehicle = page.Page(spec.new("truck", design="truck_long_round", quality="full"))
        assert vehicle.add("cab_items", key)
        saved = spec.read(spec.write(vehicle.sp))
        lay = truck_frame.FRAME.layout(saved)
        assert [q.key for q in lay.cab_fittings] == [key]
        for level in ("close", "near", "light"):
            assert all(not p.module.id.startswith("cab_item_") for p in modular.pieces_at(lay, level))


def test_paper_curl_and_contact_finishes():
    from fresing_render.core.vehicles import looks

    def draw(key):
        d = C.Drawing("cab_honey")
        C.catalogue()[key].draw(d)
        return {p.name: p for p in d.parts}

    note = draw("papers")["DELIVERY NOTE"]
    assert np.ptp(note.V[:, 2]) > .005
    for key, name, protected in (("tray", "CUP STAIN", "CUP REST"), ("radio", "RUBBED EDGE", "FASCIA")):
        parts = draw(key)
        exposed = parts[name]
        assert exposed.zone == 0
        assert looks.PLAIN[exposed.mat][-1] > looks.PLAIN[parts[protected].mat][-1]


def test_crowded_sleeper():
    """Fill the available strips with the most triangle-heavy mix found in 1017s."""
    from fresing_render.core.vehicles import cab_room, modular, truck_frame

    room = cab_room.room("long_round", "high")
    loads = dict(dash=["wallet"]*7, centre=["phone", "clock"], outer=["model", "clock"],
                 visor=["curtain"]*2, header=["curtain"]*3, pillar=["curtain"],
                 console=["wallet"]+["bottle"]*4, floor=["slippers"], pocket=["wallet"],
                 wall=["first_aid"]*2, bunk=["wallet"]+["bottle"]*12, roof=["strip", "spots"])
    items = [[key, dict(place=place)] for place, keys in loads.items() for key in keys]
    boards = [[who, dict(form="neon", style="slanted", size="large", name="Ÿ"*48)] for who in P.PERSON]
    done, bad = C.fit(room, dict(cab_items=items, cab_plates=boards))
    assert not bad and len(done) == len(items)+4
    lay = SimpleNamespace(room=room, one=lambda _: "standard", cab_fittings=done,
                          cab=SimpleNamespace(stands=None), cab_values=lambda: SimpleNamespace(_got={}))
    cab = SimpleNamespace(kind="cab", at=(0, 0, 0), prefix="")
    def inside(style):
        return sum((2 if st.place.pair else 1)*kit.triangles(st.part.make(st.v.at("full", True)).parts)
                   for st in cab_room.filled(room, style=style)[0] if st.place.slot in cab_room.INSIDE)

    total = max(inside("standard"), inside("show"))
    counts = {}
    for p in C.pieces(lay, [cab])[1:]:
        if p.key not in counts:
            counts[p.key] = kit.triangles(modular.model_of(p, "full", True, truck_frame.BUDGET).parts)
        total += counts[p.key]
    assert total <= 350000
