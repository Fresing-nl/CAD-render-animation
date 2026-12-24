"""Task 0866a: a wire or cable on the 3D page of a moving ship lies on its wheels, its fittings and the seabed as in the
app – every kind, with the page's vessel motion on, off and switched off by the visitor, with the project's on and off, in
the animation's first loop and later, when the ship has gone on. Before, the page moved a drawn one with the ship twice
(a hoist wire up to 589 mm off, a lay cable 709 mm, at the seabed 7 m). The limit is 2 mm on what holds it."""

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import ride_page as R  # noqa: E402
import test_paths_at_sea_0845 as H  # noqa: E402

from fresing_render.blender import animation, paths, spool, vessel_motion as VM  # noqa: E402

registered = H.registered
hoist_step = H.hoist_step
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MM = 2.0


def check(kind, got):
    rows = {f"page {k[0]}, project {k[1]}": v for k, v in got.items() if k != "pages"}
    print("RIDE", kind, json.dumps(rows))
    assert len(rows) >= 3 and max(rows.values()) <= MM, (kind, rows)


def rough(sc, on=True, background="SEA"):
    s = sc.fresing
    s.background, s.env_detail, s.sea_state = background, "SIMPLE", "ROUGH"
    s.vessel.enabled = on
    VM.sync(sc)
    R.update()


def rebuilt(sc, background="SEA"):
    def still(project):
        animation.clear_keys(sc)
        rough(sc, project, background)
        animation.bake(sc, sc.fresing.animations[sc.fresing.animations_index])
    return still


@pytest.mark.parametrize("load", ["on the ship", "stands still"])
def test_a_hoist_wire(tmp_path, hoist_step, load):
    """From the winch over two sheaves to a load on the ship, and to one that stands still (on the quay)."""
    sc = H.hoist(tmp_path, hoist_step)
    if load == "stands still":
        rough(sc)
        VM.add_marks(sc, [H.named(sc, "LOAD")], "STILL")

    def error(page, f, later, on):
        it = paths.find(sc, "Hoist")
        return R.seen(sc, page, it.part, R.cable_holds(sc, it, f), f, later, on)
    got = R.table(sc, tmp_path, error, (1, 60, 126, 200), still=rebuilt(sc))
    check("hoist wire, the load " + load, got)
    assert bool(got["pages"][0].st.get("ride")) == (load == "stands still")


@pytest.mark.parametrize("built", [True, False])
def test_a_lay_cable_with_its_sea_end(tmp_path, built):
    """The lay line drawn in the app (test_lay.step), its end on the seabed."""
    sc = H.load(tmp_path, os.path.join(DATA, "test_lay.step"))
    made = paths.set_up_lay_line(sc, depth=20.0)
    sc.fresing.sea_depth = 20.0

    def error(page, f, later, on):
        it = paths.find(sc, made["cable"])
        holds = R.cable_holds(sc, it, f, True)
        got = R.seen(sc, page, it.part, holds, f, later, on, moving=built)
        assert sum(c is None for c, _q, _k in R.spots(R.app_line(it.part), holds)) == 1        # it does lie on the seabed
        return got

    def pose(project):
        animation.clear_keys(sc)
        rough(sc, project)
    got = R.table(sc, tmp_path, error, (1, 70, 126) if built else (41,), built, still=rebuilt(sc) if built else pose)
    check("lay cable, built" if built else "lay cable, not built", got)


def test_the_second_end_over_the_quadrant(tmp_path):
    import second_end_job as J
    sc = J.start(tmp_path)
    made = J.line(sc, depth=20.0)
    J.fasten(sc, made)
    bpy.ops.fresing.anim_add()
    J.animate(sc, made)
    sc.fresing.sea_depth = 20.0

    def still(project):
        animation.clear_keys(sc)
        rough(sc, project)
        J.build(sc, made)

    def error(page, f, later, on):
        it = J.cable(sc, made)
        holds = R.cable_holds(sc, it, f, True)
        return R.seen(sc, page, it.part, holds, f, later, on)
    let = made["let_go"]
    got = R.table(sc, tmp_path, error, (1, 150, 300, let - 3, let + 3, sc.frame_end), still=still)
    check("second end over the quadrant", got)
    # let go while the page's ship is somewhere else: the end sinks from where it was, it does not jump to the ground's place
    rough(sc)
    still(True)
    page, fps = got["pages"][0], sc.render.fps / sc.render.fps_base
    ob = J.cable(sc, made).part
    for later in (7.3, 31.7):
        a, b = (page.line(ob, page.start + (f - sc.frame_start) / fps + later, (f - sc.frame_start) / fps)[0][0]
                for f in (let - 1, let + 1))
        assert R.np.linalg.norm(b - a) < 0.15, (later, a, b)


def test_the_rope_on_a_drum_and_a_cable_from_cad(tmp_path):
    """test_spool.step: the wire on its drum and the coil on the carousel turn with them; the free wire and the power cable
    are parts from CAD."""
    from fresing_render.blender import web3d_drawn
    sc = H.load(tmp_path, os.path.join(DATA, "test_spool.step"))
    spool.set_up_test_model(sc)

    def error(page, f, later, on):
        worst = [R.seen(sc, page, it.part, R.cable_holds(sc, it, f), f, later, on)
                 for it in sc.fresing.cables]
        worst += [seen_rope(sc, page, ob, f, later, on) for ob in web3d_drawn.spool_objects(sc)
                  if ob.get("fr_spool_role") == "rope"]
        return max(worst)
    got = R.table(sc, tmp_path, error, (1, 60, 120), still=rebuilt(sc))
    check("rope on a drum, CAD cable", got)


def seen_rope(sc, page, ob, f, later, on):
    """The wound rope hangs under the drum's own part: its line, taken along with that part."""
    R.frame(sc, f)
    fps = sc.render.fps / sc.render.fps_base
    t = (f - sc.frame_start) / fps
    line = R.app_line(ob)
    on_ob = page.stands_for(ob.parent)
    M = page.ship(on_ob, page.start + t + later, on) @ page.place(on_ob, t) \
        @ R.np.linalg.inv(R.np.array(R.logic.world(on_ob), float))
    return float(R.beside(page.line(ob, page.start + t + later, t, on)[0], R.put(M, line)).max())


def test_a_cable_from_cad_over_sheaves(tmp_path):
    sc = H.load(tmp_path, os.path.join(DATA, "test_paths_a.step"))
    paths.set_up_test_model(sc)

    def error(page, f, later, on):
        return max(R.seen(sc, page, it.part, R.cable_holds(sc, it, f), f, later, on) for it in sc.fresing.cables)
    got = R.table(sc, tmp_path, error, (1, 75, 150), still=rebuilt(sc))
    check("CAD wire over sheaves", got)
    assert not any(p.st.get("ride") for p in got["pages"])           # nothing for it on the page: as before
