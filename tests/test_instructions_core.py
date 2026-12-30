"""Prep 0534 (prototype, prep branch only): assembly-instruction steps from a take-apart, and the PDF sheet."""

import numpy as np

from fresing_render.core import instructions as I, instructions_sheet as S

Z = (np.zeros(3), np.array((0.0, 0.0, 1.0)))


def spindle():
    """The spindle unit's take-apart as 0480i gives it (boxes at the CAD place, m; axes with their point at z 0)."""
    P = I.Piece
    out = [P("h", "HOUSING", lo=(-.075, -.075, 0), hi=(.075, .075, .1), status="base"),
           P("b1", "BEARING 6205", lo=(-.026, -.026, .019), hi=(.026, .026, .034), axis=Z, window=(5 / 6, 1)),
           P("s", "SPACER", lo=(-.02, -.02, .035), hi=(.02, .02, .075), axis=Z, window=(4 / 6, 5 / 6)),
           P("b2", "BEARING 6205", lo=(-.026, -.026, .076), hi=(.026, .026, .091), axis=Z, window=(3 / 6, 4 / 6)),
           P("sh", "SHAFT", lo=(-.012, -.012, .015), hi=(.012, .012, .15), axis=Z, window=(2 / 6, 3 / 6)),
           P("c", "COVER", lo=(-.06, -.06, .094), hi=(.06, .06, .119), axis=Z, window=(2 / 6, 3 / 6)),
           P("p", "PULLEY", lo=(-.032, -.032, .125), hi=(.032, .032, .145), axis=Z, window=(1 / 6, 2 / 6)),
           P("n", "KM 5 Locknut", fastener=True, lo=(-.019, -.019, .145), hi=(.019, .019, .152), axis=Z,
             window=(0, 1 / 6))]
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        out.append(P(f"bolt{i}", "ISO 4762 M8x30", fastener=True, lo=(.035 * x - .0065, .035 * y - .0065, .085),
                     hi=(.035 * x + .0065, .035 * y + .0065, .123),
                     axis=(np.array((.035 * x, .035 * y, 0.0)), np.array((0.0, 0.0, 1.0))), window=(0, 1 / 6)))
    return out


def test_steps_are_the_take_apart_backwards_with_fasteners_on_what_they_hold():
    steps = I.plan(spindle())
    got = [(s.title, sorted(s.uids), sorted(s.fasteners)) for s in steps]
    assert got[0] == ("Start with", ["h"], [])
    assert [g[0] for g in got[1:]] == ["Fit BEARING 6205", "Fit SPACER", "Fit BEARING 6205", "Fit SHAFT",
                                       "Fit COVER and fasten", "Fit PULLEY and fasten"]
    assert got[5][2] == ["bolt0", "bolt1", "bolt2", "bolt3"]        # the cover's bolts, not the housing's step
    assert got[6][2] == ["n"]                                       # the locknut holds the pulley
    assert [ln.count for ln in steps[5].lines if ln.name.startswith("ISO")] == [4]


def test_identical_pieces_of_one_round_are_one_step():
    P = I.Piece
    ps = [P("base", "FRAME", lo=(0, 0, 0), hi=(1, 1, .1), status="base")]
    ps += [P(f"w{i}", "WHEEL", lo=(i * .3, 0, .1), hi=(i * .3 + .1, .1, .2), window=(.5, 1)) for i in range(4)]
    steps = I.plan(ps)
    assert [s.title for s in steps] == ["Start with", "Fit 4 x WHEEL"]
    assert steps[1].lines[0].count == 4


def test_a_fastener_that_holds_nothing_found_gets_a_fasten_step_and_many_steps_are_joined():
    P = I.Piece
    ps = [P("base", "FRAME", lo=(0, 0, 0), hi=(1, 1, .1), status="base"),
          P("f", "ISO 4017 M6x10", fastener=True, lo=(5, 5, 5), hi=(5.01, 5.01, 5.02), window=(0, .5))]
    ps += [P(f"p{i}", f"PLATE {i}", lo=(i, 0, .1), hi=(i + .5, .5, .2), window=(.5, 1)) for i in range(10)]
    steps = I.plan(ps, max_steps=5)
    assert len(steps) <= 5 and steps[-1].title == "Fasten"
    assert sum(len(s.uids) for s in steps) == 11


def test_state_of_a_step_picture():
    steps = I.plan(spindle())
    st = I.state_at(steps, 6)
    assert st["h"] == st["sh"] == "placed" and st["c"] == st["bolt0"] == "new" and st["p"] == "hidden"


def test_the_pdf_has_a_cover_page_and_a_page_per_step():
    steps = I.plan(spindle())
    bill = I.bill(steps)
    assert [ln.count for _, ln, _ in bill if ln.name == "BEARING 6205"] == [2]
    pic = (bytes(40 * 30 * 3), 40, 30)
    info = S.Info(project="Test", assembly="SPINDLE", cover=pic, pictures={s.number: pic for s in steps})
    data = S.build(steps, bill, info).to_bytes()
    assert data.startswith(b"%PDF") and data.count(b"/Type /Page ") == 1 + len(steps)
    data2 = S.build(steps, bill, info, per_page=2).to_bytes()
    assert data2.count(b"/Type /Page ") == 1 + (len(steps) + 1) // 2


def test_parts_list_keeps_long_identifiers():
    bill = [(i, I.Line(1, "X" * 100 + str(i)), [1]) for i in range(1, 61)]
    doc = S.build([], bill, S.Info())
    names = []
    for page in doc.pages:
        for op in page.ops:
            if op.endswith(") Tj") and "X" in op:
                row = op[1:-4].removeprefix("1 x ")
                assert S.pdf.text_width(row, 8.5) <= page.w - 2 * S.M - 22
                names.append(row)
    assert "".join(names) == "".join(line.name for _, line, _ in bill)
