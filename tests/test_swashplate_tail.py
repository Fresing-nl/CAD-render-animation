"""Task 0857g: the second invented model (tools/make_test_swash.py) – a tail rotor: its mast lies, no cylinders, scissor links in
place of the pin, two of them for the upper ring, a hub, grips and blades as parts of their own, links of three parts. Made
when the test runs, with two, three, five and eight blades."""

import os
import random
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import make_test_swash as M  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, loops, same_setup, swashplate as SW  # noqa: E402
from test_swashplate import N, fresh, update  # noqa: E402

PARTS = {"house": "GEARBOX", "mast": "MAST", "tilt": "LOWER.RING", "turn": "UPPER.RING", "blade": "BLADE.1"}


@pytest.fixture(scope="module", autouse=True)
def _registered():
    yield
    if hasattr(bpy.types.Scene, "fresing"):
        fresing_render.unregister()


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    d = tmp_path_factory.mktemp("tail")

    def path(which):
        p = str(d / f"test_{which}.step")
        if not os.path.exists(p):
            M.G.write_step(M.make(which), p)
        return p
    return path


def errors(sc, item, n=3, horn=50.0) -> float:
    """The worst link and scissor ball (mm), from the parts' own places."""
    update()
    rest, num = loops.Rest(), M.numbers(n, horn)

    def now(ob):
        return logic.world(ob) @ rest.of(ob).inverted()
    ring, out = now(N(sc, "UPPER.RING")), []
    for k in range(n):
        a, b = (Vector(num[f"link_{e}"][k]) / 1000 for e in "ab")
        grip = now(N(sc, f"GRIP.{k + 1}"))
        out.append(abs((ring @ a - grip @ b).length - (a - b).length))
        out.append(np.abs(np.array(grip) - np.array(now(N(sc, f"BLADE.{k + 1}")))).max())
    by, W = SW._objects(sc), rest.of(item.house)
    scissors = SW.used(SW.made(item), "SCISSOR", "HOLD")
    for r in scissors:
        low, high = (by[u] for u in r["on"])
        p = W @ Vector(r["p"])
        far = (now(low) @ p - now(high) @ p).length
        out.append(far * (0.2 if r is scissors[1] else 1.0))        # (the second one goes along: nothing holds it that way)
    return max(out) * 1000


def shake(sc, item, times, n=3, horn=50.0, seed=1) -> float:
    rnd, worst = random.Random(seed), 0.0
    for _ in range(times):
        item.height, item.rotor = rnd.uniform(-0.02, 0.02), rnd.uniform(-7, 7)
        item.tilt_x, item.tilt_y = rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25)
        worst = max(worst, errors(sc, item, n, horn))
    return worst


def test_the_tail_rotor_from_five_clicks(files):
    sc = fresh(files("tail"))
    item = SW.example(sc, PARTS, "Tail")
    d = SW.made(item)
    assert [r["k"] for r in d["rows"]] == ["BALL"] + ["LINK"] * 3 + ["SCISSOR"] * 2 + ["HOLD"]
    assert all(r["use"] and not r["why"] for r in d["rows"])
    names = {SW._uid(o): o.name for o in sc.objects}
    assert [{names[u] for u in r["blade"]} for r in d["rows"] if r["k"] == "LINK"] == [{f"GRIP.{k}", f"BLADE.{k}"} for k in (1, 2, 3)]
    assert {names[u] for u in d["move"]["mast"]} == {"MAST", "HUB"}
    assert shake(sc, item, 60) < 0.01
    item.height = 1.0
    assert SW.state_words(sc, item)[0].startswith("Stops here: '") and SW.margin(sc, item) == (None, "")


@pytest.mark.parametrize("n", [2, 5, 8])
def test_other_numbers_of_blades(files, n):
    sc = fresh(files(f"round{n}"))
    item = SW.example(sc, PARTS)
    assert len(SW.used(SW.made(item), "LINK")) == n and not SW.problem(sc, item)
    assert shake(sc, item, 12, n) < 0.01


def test_the_next_revision_is_set_up_where_its_links_are_now(files):
    sc = fresh(files("tail"))
    item = SW.example(sc, PARTS, "Tail")
    item.height, item.tilt_x = 0.01, 0.1
    names = {k: j.name for k, j in SW.joints_of(sc, item).items()}
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=files("tail_b"), quality="normal", update_root=root.name) == {"FINISHED"}
    sc = bpy.context.scene
    item = SW.active(sc)
    said = [t.text for t in sc.fresing.report_notes]
    assert any(t.startswith("Swashplate 'Tail': its balls or hinges moved") for t in said), said
    assert not SW.problem(sc, item) and {k: j.name for k, j in SW.joints_of(sc, item).items()} == names
    assert item.height == pytest.approx(0.01, abs=1e-6) and item.tilt_x == pytest.approx(0.1, abs=1e-6)
    assert shake(sc, item, 15, 3, 56.0) < 0.01


def test_the_same_file_again_leaves_it_alone(files):
    sc = fresh(files("tail"))
    SW.example(sc, PARTS, "Tail")
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=files("tail"), quality="normal", update_root=root.name) == {"FINISHED"}
    sc = bpy.context.scene
    item = SW.active(sc)
    assert not [t.text for t in sc.fresing.report_notes if "Swashplate" in t.text]
    assert not SW.problem(sc, item) and shake(sc, item, 8) < 0.01


def test_no_scissor_no_hold_no_ball_still_goes(files):
    """What is not found: said, and the rings simply turn with the rotor / are kept from turning."""
    sc = fresh(files("tail"))
    from fresing_render.blender import remove
    remove.remove(sc, [N(sc, n) for n in ("SLIDE.BALL", "HOLD.LOW", "HOLD.HIGH", "DRIVE.LOW.1", "DRIVE.LOW.2", "DRIVE.HIGH.1",
                                          "DRIVE.HIGH.2")] + [sc.objects["PITCH.LINK.001"]])
    item = SW.example(sc, PARTS)
    d = SW.made(item)
    assert [(r["k"], r["use"]) for r in d["rows"]] == [("BALL", False), ("LINK", True), ("LINK", True)]
    assert "tilts about its own middle" in d["rows"][0]["why"]
    assert len(d["notes"]) == 2 and "turns with the rotor" in d["notes"][0] and "kept from turning" in d["notes"][1]
    item.tilt_x, item.rotor = 0.1, 2.0
    turn = SW.joints_of(sc, item)["turn"]
    assert turn.follows == SW.joints_of(sc, item)["rotor"].name and not SW.problem(sc, item)
    assert item.tilt_x == pytest.approx(0.1, abs=1e-6)


def test_use_this_set_up_on_the_same_unit(files, tmp_path):
    G = M.G
    unit = M.tail().children[0].node
    root = G.Asm("UNITS")
    for k, deg in enumerate((0, 90)):
        root.add(unit, G.T(2000 * k) @ G.Rot((0, 0, 1), deg), instance=f"UNIT {k + 1}")
    path = str(tmp_path / "units.step")
    G.write_step(root, path)
    sc = fresh(path)
    one = next(o for o in sc.objects if o.get(build.PROP_INSTANCE) == "UNIT 1")
    kids = {o.get(build.PROP_NAME): o for o in one.children_recursive}
    item = None
    for k in SW.PICKS:
        item = SW.pick(sc, item, k, [kids[PARTS[k]]])
    SW.set_up(sc, item)
    found = same_setup.find(sc, one)
    same_setup.apply(sc, one, [d["name"] for d in found["same"]])
    its = list(SW.swashplates(sc))
    assert len(its) == 2 and not any(SW.problem(sc, i) for i in its)
    for i in its:
        i.height, i.tilt_x, i.tilt_y, i.rotor = 0.01, 0.1, -0.1, 2.0
        assert i.tilt_y == pytest.approx(-0.1, abs=1e-6)
    assert max(loops.plan(sc).ring_of(SW.joints_of(sc, i)["height"].name).lp.errors()[t] for i in its
               for t in loops.plan(sc).ring_of(SW.joints_of(sc, i)["height"].name).lp.errors()) < 1e-6
