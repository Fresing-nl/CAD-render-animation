"""One load from pick to release. Check the printed plan as well as the live rows."""
import pytest

bpy = pytest.importorskip("bpy")

import test_cable_lift_app as C
import test_lifting_mixed_0926_app as M
import test_lifting_plan_app as P
import test_lifting_rigging as T

from fresing_render.core import lifting as L

registered, files, model = T.registered, C.files, M.model


def _by(rows):
    return {r.id: r for r in rows}


def _cable(files):
    scene, item, a = C.opened(files)
    while len(item.rows) > 1:
        C.CB.remove_row(scene, item, 1)
    item.gear = "TWO"
    crane = C.CB.crane_of(scene, item)
    crane.counterweight, crane.spread_from_pose, crane.outriggers = 8, False, 6
    cable = C.paths.find(scene, "Cable 1")
    C.animation.bake(scene, a)
    scene.frame_set(185)
    return scene, crane, cable, a


def test_cable_on_two_slings(files):
    BL, LP, PL, Z = P._mods()
    sc, c, cable, _ = _cable(files)
    cases = []
    for weight in (0, 10, 3000):
        cable.sea_weight = weight
        ro = BL.readout(sc, c)
        pull = BL.line_pull(sc, c, ro.gross)
        live = _by(LP.live_rows(sc, c, force=True))
        info = PL.info(sc, c, None, "Now")
        assert "cable" in info.load
        sheet = _by(info.rows)
        if not weight:
            from fresing_render.core import lift_place
            assert live["C5"].status == L.NOT_CHECKED
            assert not Z.view_data(sc, c)["rings"]
            spot = lift_place.at_pose(LP.checks(sc, c, None, clearance=False), BL.values(sc, c))
            assert "cable" in spot.why and spot.use is None
        step = PL.steps(sc, c)[0][0]
        cases.append((ro, pull, live, sheet, step))
    for ro, pull, live, sheet, step in cases:
        for rows in live, sheet:
            assert rows["C1"].status == ro.status and rows["C1"].use == ro.use
            assert rows["C10"].status == pull.status and rows["C10"].use == pull.use
        assert step.readout["gross"] == ro.gross and step.readout["status"] == ro.status
    assert cases[0][0].gross is None and cases[1][0].gross == pytest.approx(884.3, abs=1)
    assert cases[2][0].use == pytest.approx(4.74, abs=0.01)
    # A separate load adds its own contingency once. It does not multiply the cable.
    ld = BL.new_box(sc, (1, 1, 1), 2, name="Separate load")
    ld.contingency = 1.2
    ro = BL.readout(sc, c, ld)
    assert ro.gross == pytest.approx(cases[2][0].gross + 2400)
    assert _by(LP.live_rows(sc, c, ld, force=True))["C1"].use == ro.use


def test_cable_worst_frame(files):
    BL, LP, PL, _ = P._mods()
    sc, c, cable, a = _cable(files)
    cable.sea_weight = 3000
    LP.use_animation(sc, a.name)
    sc.frame_set(1)
    assert BL.readout(sc, c).gross == 450
    out = LP.check(sc, c, reference=True)
    rows = _by(LP.rows(sc))
    assert rows["C1"].use >= 4.73 and rows["C10"].status == L.RED
    assert sc.frame_current == 1 and not LP.stale(sc)
    assert _by(PL.info(sc, c, None, "Path").rows)["C1"].use == rows["C1"].use
    for cid in ("C1", "C10"):
        row = rows[cid]
        ref = next(x for x in out["every"]["rows"] if x["id"] == cid)
        assert row.use >= ref["use"] - 1e-6 and 1 < row.t < sc.frame_end
        sc.frame_set(int(row.t), subframe=row.t % 1)
        BL._update()
        ro = BL.readout(sc, c)
        got = ro.use if cid == "C1" else BL.line_pull(sc, c, ro.gross).use
        assert got == pytest.approx(row.use, rel=0.001), (row, ro)
        assert not LP.stale(sc)
    cable.sea_weight = 10
    assert LP.stale(sc)


def test_hole_after_hang(model):
    from fresing_render.blender import gear_window as GW, lifting_rig as RG
    BL, LP, PL, _ = P._mods()
    sc, c, ld, _ = M.A.rig(model, M.A.mixed_set("builtin:SB-10"), -2.0, [(2.0, 0.0)])
    ld[RG.SET_KEY] = ld[RG.SET_KEY].replace("builtin:SB-10", M._kept_beam(sc))
    GW.set_load(ld)
    GW.put_on(bpy.context, ld)
    M.A._hang(sc, c, ld)

    def row():
        return _by(LP.live_rows(sc, c, ld, force=True))["C4"]

    p = ld.points[0]
    p.hole = 0.010
    live = row()
    stale = RG.stale(sc, ld)
    sheet = _by(PL.info(sc, c, ld, "Now").rows)
    M.A._hang(sc, c, ld)
    assert stale and "Hang on the hook again" in live.words and live.status == sheet["C4"].status == L.NOT_CHECKED
    assert row().status == L.RED and "14 mm" in row().words and "10 mm" in row().words
    assert not RG.stale(sc, ld)
    old = p.plate
    p.plate += 0.001
    assert RG.stale(sc, ld)
    p.plate = old
    assert not RG.stale(sc, ld)
    # The shackle size selects the pin from the table.
    g = RG.set_of(ld)
    text = ld[RG.SET_KEY]
    next(n for n in g.nodes if n["kind"] == "shackle")["wll"] = 3.25
    ld[RG.SET_KEY] = g.to_json()
    assert RG.stale(sc, ld)
    ld[RG.SET_KEY] = text
    assert not RG.stale(sc, ld)
    p.obj.data.vertices[0].co.x += 0.001
    assert RG.stale(sc, ld)


def test_hook_fit_on_the_sheet(registered, tmp_path):
    from fresing_render.blender import lifting_rig as RG
    BL, LP, PL, _ = P._mods()
    sc = T._new(None)
    c = T._crane(sc, "AT-500", (-10, 0, 0))
    ld = BL.new_box(sc, (2.6, 4.2, 3), 90, location=(0.012, 0, 1.2), name="Transformer")
    BL._update()
    for x, y in ((-1, -1.7), (1, -1.7), (1, 1.7), (-1, 1.7)):
        RG.add_point(sc, ld, ld.box, (x + 0.012, y, 4.2))
    ld.sling, ld.shackle, ld.leg_length = "builtin:WR-4L-52", "builtin:SH-55", 6
    T._above(sc, c, ld, 6.3)
    RG.hang(sc, c, ld)
    live = _by(LP.live_rows(sc, c, ld, force=True))
    from test_lifting_0982 import _check
    _check(sc, c)
    path = tmp_path / "lift.pdf"
    PL.write_pdf(sc, str(path), with_picture=False)
    text = P._pdf_text(path.read_bytes())
    for rows in live, _by(LP.rows(sc)), _by(PL.info(sc, c, ld, "Path").rows):
        fit = rows["FIT"]
        assert fit.status == L.RED and "483 x 270" in fit.words and "630 x 353" in fit.words
        assert rows["C4"].status == L.OK and "WLL" in rows["C4"].words
    for word in ("483", "270", "630", "353", "Hook fit"):
        assert word in text


def test_load_set_down(registered):
    from fresing_render.blender import lifting_landing as LG
    import test_lifting_ground_independent as G
    BL, LP, PL, _ = P._mods()
    lift, point = G.cad_beam_onto_a_bed()
    lift.propose(point)
    sc, c, ld = lift.sc, lift.c, lift.ld
    LP.check(sc)
    _, last = LG.span(sc, c)
    assert last < sc.frame_end
    sc.frame_set(sc.frame_end)
    BL._update()
    empty = BL.readout(sc, c, ld)
    assert empty.load == 0
    assert _by(LP.live_rows(sc, c, ld, force=True))["C1"].use == pytest.approx(empty.use)
    LP.check(sc, build=False)
    peak = _by(LP.rows(sc))["C10"]
    assert peak.t <= last
    assert _by(PL.info(sc, c, ld, "Path").rows)["C10"].use == peak.use
    sc.frame_set(int(peak.t), subframe=peak.t % 1)
    BL._update()
    full = BL.readout(sc, c, ld)
    assert full.gross > empty.gross
    assert peak.use == pytest.approx(BL.line_pull(sc, c, full.gross).use)
